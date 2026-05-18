"""
飞书机器人应用的核心配置模块。

本模块使用 Pydantic 的 BaseSettings 管理所有应用设置，
从环境变量加载配置，并提供合理的默认值。
"""

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    从环境变量加载的应用设置。

    所有设置都可以通过设置相应的环境变量来覆盖
    (例如：APP_NAME, DEBUG, HOST, PORT)。
    """

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False
    )

    # 应用元数据
    APP_NAME: str = "Feishu Bot"
    APP_VERSION: str = "0.1.0"
    APP_DESCRIPTION: str = "集成 Coze AI 的飞书机器人"

    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True

    # CORS 配置
    CORS_ORIGINS: list[str] = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["*"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    # Coze AI 配置
    COZE_API_BASE_URL: str = "https://api.coze.cn"
    COZE_ACCESS_TOKEN: str = ""  # 从环境变量获取
    COZE_WORKFLOW_ID: str = ""  # 从环境变量获取
    COZE_APP_ID: str = ""  # 从环境变量获取
    COZE_TIMEOUT: int = 30  # API 请求超时时间（秒）

    # 飞书开放平台配置
    FEISHU_API_BASE_URL: str = "https://open.feishu.cn"
    FEISHU_APP_ID: str = ""  # 从环境变量获取
    FEISHU_APP_SECRET: str = ""  # 从环境变量获取
    FEISHU_TIMEOUT: int = 20  # 飞书 API 请求超时时间（秒）

    # 触发策略配置（控制在何种条件下触发 AI 回复）
    # TRIGGER_MODE 可选值：always / mention / prefix / keyword / hybrid
    TRIGGER_MODE: str = "always"
    # 前缀触发（例如：以 !、/ 开头的命令）——使用逗号分隔字符串，避免 JSON 解析
    TRIGGER_PREFIXES: str = "!,/,bot:"
    # 关键词触发（包含以下词时触发）——使用逗号分隔字符串，避免 JSON 解析
    TRIGGER_KEYWORDS: str = "bot,机器人,帮忙,帮助"
    # 最小消息长度（过短消息不触发）
    MIN_MESSAGE_LENGTH: int = 3
    # 机器人显示名称（用于 @ 提及检测，可选）
    FEISHU_BOT_NAME: str = ""
    # 机器人别名（逗号分隔），用于更稳健的提及识别
    FEISHU_BOT_ALIASES: str = ""
    # 吃喝玩乐关键词触发（默认关闭）
    TRIGGER_FUN: bool = True
    # 吃喝玩乐关键词列表（逗号分隔）
    FUN_KEYWORDS: str = "吃,喝,玩,乐,吃饭,喝酒,聚餐,聚会,娱乐,游戏,旅游,出游,夜宵,美食,咖啡,奶茶,下午茶,KTV,电影,逛街,蹦迪"
    # 语气词过滤（逗号分隔，命中则不触发）
    FILLER_WORDS: str = "嗯,嗯嗯,啊,哦,唉,呵呵,哈哈,哈哈哈,啊这,哎呀,哇,喔,欸,诶,呃,呃呃,嘿,嗐,唔,哎,哇塞"


@lru_cache
def get_settings() -> Settings:
    """
    获取缓存的应用设置实例。

    此函数被缓存以确保设置只加载一次，
    并在整个应用生命周期中重用同一实例。

    Returns:
        Settings: 应用设置实例
    """
    # 额外加载触发策略配置（不覆盖已存在的环境变量）
    try:
        trigger_env = Path(".env.trigger")
        if trigger_env.exists():
            for line in trigger_env.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                if (
                    key
                    in {
                        "TRIGGER_MODE",
                        "TRIGGER_PREFIXES",
                        "TRIGGER_KEYWORDS",
                        "MIN_MESSAGE_LENGTH",
                        "FEISHU_BOT_NAME",
                        "FEISHU_BOT_ALIASES",
                        "TRIGGER_FUN",
                        "FUN_KEYWORDS",
                        "FILLER_WORDS",
                    }
                    and key not in os.environ
                ):
                    os.environ[key] = value
    except Exception:
        # 静默失败，不影响主配置加载
        pass

    return Settings()
