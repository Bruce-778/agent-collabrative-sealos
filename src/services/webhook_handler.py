"""
Webhook 事件处理服务。

本模块包含处理飞书 Webhook 事件的业务逻辑，集成 Coze AI 服务。
"""

import json
import logging
import time
from typing import Any, Dict, List, Optional

from ..core import get_settings
from .coze_service import coze_service
from .feishu_service import feishu_service

logger = logging.getLogger(__name__)

# 简单的事件去重缓存（避免飞书重试或循环导致重复回复）
_processed_events: dict[str, float] = {}
_EVENT_TTL_SECONDS = 600  # 10 分钟


def _is_duplicate_event(event_id: str) -> bool:
    """检查事件是否已处理并清理过期记录。"""
    now = time.time()

    # 清理过期的事件记录
    expired = [
        eid for eid, ts in _processed_events.items() if ts + _EVENT_TTL_SECONDS < now
    ]
    for eid in expired:
        _processed_events.pop(eid, None)

    if not event_id:
        return False

    if event_id in _processed_events:
        return True

    _processed_events[event_id] = now
    return False


def extract_message_content(event: Dict[str, Any]) -> Optional[str]:
    """
    从飞书事件中提取消息内容。

    Args:
        event: 飞书 Webhook 事件数据

    Returns:
        str: 提取的消息内容，如果无法提取则返回 None
    """
    try:
        # 获取事件数据
        event_data = event.get("event", {})
        message = event_data.get("message", {})

        # 提取消息内容
        content = message.get("content", "")
        if isinstance(content, str):
            try:
                # 尝试解析 JSON 格式的内容
                content_data = json.loads(content)
                return content_data.get("text", "")
            except json.JSONDecodeError:
                # 如果不是 JSON 格式，直接返回内容
                return content

        return None
    except Exception as e:
        logger.warning(f"提取消息内容失败: {e}")
        return None


def extract_mentions(event: Dict[str, Any]) -> List[str]:
    """
    从消息内容中提取 @ 提及列表（如果存在）。返回提及的名称列表。
    """
    try:
        event_data = event.get("event", {})
        message = event_data.get("message", {})
        content = message.get("content", "")
        if isinstance(content, str) and content:
            try:
                content_data = json.loads(content)
                mentions = content_data.get("mentions", [])
                names: List[str] = []
                for m in mentions:
                    if isinstance(m, dict):
                        name = m.get("name") or m.get("key") or ""
                        if name:
                            names.append(str(name))
                return names
            except json.JSONDecodeError:
                return []
    except Exception:
        pass
    return []


def _to_list(value: Any) -> List[str]:
    """将环境变量值规范化为字符串列表。支持 list 或逗号分隔字符串。"""
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if isinstance(value, str):
        return [x.strip() for x in value.split(",") if x.strip()]
    return []


def _contains_any(text: str, keywords: List[str]) -> bool:
    """检查文本是否包含任一关键词（大小写不敏感）。"""
    if not text:
        return False
    t = text.lower()
    for k in keywords:
        if k and k in t:
            return True
    return False


def is_filler(text: str, filler_words: List[str]) -> bool:
    """判断文本是否为语气词：命中列表或仅由常见语气字符/标点组成。"""
    s = (text or "").strip().lower()
    if not s:
        return True
    # 精确匹配列表
    if s in {w.strip().lower() for w in filler_words if w.strip()}:
        return True
    # 仅由语气字符与标点组成（重复型如 哈哈哈、嗯嗯嗯）
    allowed_chars = set("哈嗯啊哦唉呵嘿嗐喔欸诶呃哎唔~!！?？。.,，、… ")
    if set(s) <= allowed_chars:
        return True
    return False


def _effective_text_for_length(
    text: str, event: Dict[str, Any], prefixes: List[str], bot_names: List[str]
) -> str:
    """
    计算用于长度判断的有效文本：
    - 移除命中的前缀（仅移除一个最前面的匹配）
    - 移除 @ 提及机器人名（基于 mentions 或文本回退）
    - 去除多余空白
    """
    s = (text or "").strip()
    if not s:
        return ""

    s_lower = s.lower()

    # 去除前缀（仅移除最前面的一个匹配）
    prefixes_sorted = sorted(prefixes, key=len, reverse=True)
    for p in prefixes_sorted:
        if p and s_lower.startswith(p.lower()):
            s = s[len(p) :]
            s_lower = s_lower[len(p) :]
            break

    # 去除提及的机器人名
    names = [m.lower() for m in extract_mentions(event)]
    for name in [n.lower() for n in bot_names]:
        if not name:
            continue
        s = s.replace(f"@{name}", " ")
        s = s.replace(name, " ")

    return s.strip()


def should_trigger_ai(message_content: str, event: Dict[str, Any]) -> bool:
    """
    根据配置判断是否触发 AI 回复。

    支持的模式：
    - always：总是触发（默认）
    - mention：仅在有 @ 提及或包含机器人名时触发
    - prefix：以指定前缀开头时触发
    - keyword：包含指定关键词时触发
    - hybrid：上述任一条件满足时触发
    """
    settings = get_settings()

    text = (message_content or "").strip()
    mode = getattr(settings, "TRIGGER_MODE", "always").lower()
    prefixes = [p.lower() for p in _to_list(getattr(settings, "TRIGGER_PREFIXES", ""))]
    keywords = [k.lower() for k in _to_list(getattr(settings, "TRIGGER_KEYWORDS", ""))]
    bot_name = getattr(settings, "FEISHU_BOT_NAME", "").lower().strip()
    bot_aliases = [
        a.lower() for a in _to_list(getattr(settings, "FEISHU_BOT_ALIASES", ""))
    ]
    bot_names = ([bot_name] if bot_name else []) + bot_aliases
    allow_fun = bool(getattr(settings, "TRIGGER_FUN", False))
    fun_keywords = [k.lower() for k in _to_list(getattr(settings, "FUN_KEYWORDS", ""))]
    filler_words = [w.lower() for w in _to_list(getattr(settings, "FILLER_WORDS", ""))]

    text_lower = text.lower()
    mentions = [m.lower() for m in extract_mentions(event)]

    has_prefix = any(text_lower.startswith(p) for p in prefixes)
    has_keyword = any(k in text_lower for k in keywords)

    mentioned = False
    if mentions:
        if bot_names:
            mentioned = any(any(name in m for m in mentions) for name in bot_names)
        else:
            # 如果未配置名称/别名，但存在 mentions，则认为被提及
            mentioned = True
    else:
        if bot_names:
            mentioned = any(
                (f"@{name}" in text_lower or name in text_lower) for name in bot_names
            )
        else:
            mentioned = False

    # 有效文本长度检查（剔除前缀和 @ 提及）
    effective_text = _effective_text_for_length(text, event, prefixes, bot_names)
    # 当明确被 @ 提及时，跳过长度与语气词过滤，避免“仅@机器人”场景被误判
    if not mentioned:
        if len(effective_text) < getattr(settings, "MIN_MESSAGE_LENGTH", 1):
            logger.info(
                f"未触发：有效文本过短 len={len(effective_text)}, mode={mode}, has_prefix={has_prefix}, has_keyword={has_keyword}, mentioned={mentioned}"
            )
            return False
        # 语气词过滤：命中则不触发
        if is_filler(effective_text, filler_words):
            logger.info("未触发：语气词过滤命中")
            return False

    # 吃喝玩乐关键词触发（可选）
    fun_trigger = allow_fun and _contains_any(effective_text, fun_keywords)
    if fun_trigger:
        logger.info("触发：吃喝玩乐关键词命中")

    if mode == "always":
        return True
    if mode == "mention":
        return mentioned or fun_trigger
    if mode == "prefix":
        return has_prefix or fun_trigger
    if mode == "keyword":
        return has_keyword or fun_trigger
    if mode == "hybrid":
        return mentioned or has_prefix or has_keyword or fun_trigger

    return False


def extract_user_info(event: Dict[str, Any]) -> Dict[str, str]:
    """
    从飞书事件中提取用户信息。

    Args:
        event: 飞书 Webhook 事件数据

    Returns:
        Dict[str, str]: 用户信息字典
    """
    try:
        event_data = event.get("event", {})
        sender = event_data.get("sender", {})

        return {
            "user_id": sender.get("sender_id", {}).get("user_id", ""),
            "open_id": sender.get("sender_id", {}).get("open_id", ""),
            "union_id": sender.get("sender_id", {}).get("union_id", ""),
        }
    except Exception as e:
        logger.warning(f"提取用户信息失败: {e}")
        return {}


def extract_sender_type(event: Dict[str, Any]) -> str:
    """提取发送者类型（user/app/bot 等）。"""
    try:
        return event.get("event", {}).get("sender", {}).get("sender_type", "")
    except Exception:
        return ""


def extract_message_meta(event: Dict[str, Any]) -> Dict[str, str]:
    """
    从事件中提取消息元信息（message_id, chat_id）。

    Args:
        event: 飞书 Webhook 事件数据

    Returns:
        Dict[str, str]: 包含 message_id 和 chat_id 的字典
    """
    try:
        event_data = event.get("event", {})
        message = event_data.get("message", {})
        return {
            "message_id": message.get("message_id", ""),
            "chat_id": message.get("chat_id", ""),
        }
    except Exception:
        return {"message_id": "", "chat_id": ""}


def normalize_ai_text(content: Optional[str]) -> str:
    """
    规范化 AI 输出为完整文本：

    - 如果内容是 JSON 串并包含 `output` 字段，则使用该字段
    - 否则原样返回（仅做 strip）
    """
    text = (content or "").strip()
    if not text:
        return ""

    # 如果是 JSON 字符串，尝试取 output
    if text.startswith("{"):
        try:
            data = json.loads(text)
            if (
                isinstance(data, dict)
                and "output" in data
                and isinstance(data["output"], str)
            ):
                return data["output"].strip()
        except json.JSONDecodeError:
            pass

    # 去除尾部追加的 JSON 元数据（如 {"msg_type":"generate_answer_finish", ...}）
    try:
        idx = text.rfind("{")
        while idx != -1:
            suffix = text[idx:].strip()
            try:
                json.loads(suffix)
                # 如果能解析为 JSON，认为是尾部元数据，剔除并结束
                text = text[:idx].rstrip()
                break
            except json.JSONDecodeError:
                # 尝试更靠前的 '{'
                idx = text.rfind("{", 0, idx)
    except Exception:
        pass

    return text


async def handle_feishu_event(event: dict[str, Any]) -> dict[str, Any]:
    """
    处理飞书 Webhook 事件。

    这个函数现在集成了 Coze AI 服务，能够：
    - 解析飞书消息事件
    - 提取用户输入内容
    - 调用 Coze AI 获取智能回复
    - 返回处理结果

    Args:
        event: 已解析的飞书 Webhook 事件数据

    Returns:
        dict: 包含处理结果和 AI 响应的字典

    Example:
        >>> result = await handle_feishu_event({"header": {...}, "event": {...}})
        >>> assert result["success"] is True
        >>> assert "ai_response" in result
    """
    # 提取事件元数据
    header = event.get("header", {})
    event_type = header.get("event_type", "unknown")
    event_id = header.get("event_id", "unknown")

    logger.info(f"正在处理飞书事件: type={event_type}, id={event_id}")

    # 去重：避免重复事件或飞书重试导致的二次处理
    if _is_duplicate_event(event_id):
        logger.info(f"检测到重复事件，忽略: id={event_id}")
        return {
            "success": True,
            "event_type": event_type,
            "event_id": event_id,
            "message": "重复事件已忽略",
        }

    # 处理消息接收事件
    if event_type == "im.message.receive_v1":
        # 忽略机器人/应用自身消息，避免自我回复触发循环
        sender_type = extract_sender_type(event)
        if sender_type and sender_type != "user":
            logger.info(f"忽略非用户消息: sender_type={sender_type}")
            return {
                "success": True,
                "event_type": event_type,
                "event_id": event_id,
                "message": "忽略非用户消息",
            }
        # 提取消息内容
        message_content = extract_message_content(event)
        if not message_content:
            logger.warning("无法提取消息内容")
            return {
                "success": False,
                "event_type": event_type,
                "event_id": event_id,
                "error": "无法提取消息内容",
            }

        # 触发策略判断
        if not should_trigger_ai(message_content, event):
            logger.info("消息未命中触发条件，已忽略")
            return {
                "success": True,
                "event_type": event_type,
                "event_id": event_id,
                "message": "未触发条件，忽略消息",
            }

        # 提取用户信息
        user_info = extract_user_info(event)
        logger.info(f"收到用户消息: {message_content[:100]}...")

        try:
            # 调用 Coze AI 服务
            ai_response = await coze_service.chat_with_workflow(
                user_input=message_content, conversation_name="飞书机器人对话"
            )

            if ai_response.success:
                logger.info("Coze AI 响应成功")
                # 回复飞书消息
                meta = extract_message_meta(event)
                reply_text = normalize_ai_text(ai_response.content) or "(无内容)"
                feishu_result = await feishu_service.reply_to_message(
                    message_id=meta.get("message_id", ""),
                    text=reply_text,
                )

                return {
                    "success": True,
                    "event_type": event_type,
                    "event_id": event_id,
                    "message": "消息已处理，AI 响应已生成并已回复",
                    "user_input": message_content,
                    "ai_response": {
                        "content": ai_response.content,
                        "debug_url": ai_response.debug_url,
                        "conversation_id": ai_response.conversation_id,
                    },
                    "feishu_reply": feishu_result,
                    "user_info": user_info,
                }
            else:
                logger.error(f"Coze AI 响应失败: {ai_response.error_message}")
                return {
                    "success": False,
                    "event_type": event_type,
                    "event_id": event_id,
                    "error": f"AI 处理失败: {ai_response.error_message}",
                    "user_input": message_content,
                    "user_info": user_info,
                }

        except Exception as e:
            logger.error(f"处理 AI 响应时发生错误: {e}")
            return {
                "success": False,
                "event_type": event_type,
                "event_id": event_id,
                "error": f"AI 处理异常: {str(e)}",
                "user_input": message_content,
                "user_info": user_info,
            }

    # 处理其他类型的事件
    else:
        logger.info(f"收到非消息事件: {event_type}")
        return {
            "success": True,
            "event_type": event_type,
            "event_id": event_id,
            "message": f"事件类型 {event_type} 已接收，暂不处理",
        }
