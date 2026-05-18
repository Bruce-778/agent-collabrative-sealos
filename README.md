# 飞书机器人 (Feishu Bot)

一个基于 FastAPI 的飞书机器人系统，集成 Coze AI 服务，用于处理飞书 Webhook 消息并提供智能回复。

## 项目简介

本项目是一个功能完善的飞书 Webhook 处理服务（Python 3.14+ 和 FastAPI 框架），集成了 Coze AI 服务，可以处理飞书 Webhook 请求并提供智能响应。

## 主要特性

- **FastAPI 框架**：高性能的现代 Web 框架
- **Webhook 处理**：支持飞书 Webhook 接收
  - URL 验证机制
  - 消息事件处理
  - 完善的错误处理
- **配置管理**：基于环境变量的灵活配置
- **数据模型**：使用 Pydantic 进行严格的数据模型验证
- **代码质量**：集成 Ruff 进行 Linting 和格式化
- **CORS 支持**：可配置的跨域资源共享
- **文档生成**：自动生成 API 文档（Swagger UI & ReDoc）

## 技术栈

- **Python**: 3.14+
- **Web 框架**: FastAPI 0.120.4+
- **包管理**: uv (快速的 Python 包管理器)
- **AI 服务**: Coze (cozepy 0.20.0+)
- **代码质量**: Ruff (格式化和 Linting)
- **命令运行**: Just (命令行任务运行器)

## 项目结构

```
feishu-bot/
├── src/
│   ├── api/              # API 路由层
│   │   ├── __init__.py   # 路由模块
│   │   ├── health.py     # 健康检查端点
│   │   └── webhook.py    # 飞书 Webhook 端点
│   ├── core/             # 核心配置
│   │   ├── __init__.py
│   │   └── config.py     # 配置管理
│   ├── models/           # 数据模型
│   │   ├── __init__.py
│   │   ├── health.py     # 健康检查模型
│   │   └── webhook.py    # Webhook 数据模型
│   ├── services/         # 业务逻辑层
│   │   ├── __init__.py
│   │   └── webhook_handler.py  # Webhook 处理器
│   ├── app.py            # FastAPI 应用实例
│   └── bootstrap.py      # 应用启动脚本
├── openspec/             # OpenSpec 变更管理
│   ├── AGENTS.md         # AI 助手指南
│   ├── changes/          # 变更提案
│   ├── project.md        # 项目规范
│   └── specs/            # 规范文档
├── Justfile              # 命令定义
├── pyproject.toml        # 项目配置
├── uv.lock               # 依赖锁定文件
├── AGENTS.md             # 通用 AI 助手指南
├── CLAUDE.md             # Claude AI 项目说明
└── README.md             # 项目说明文档
```

## 快速开始

### 环境要求

- Python 3.14 或更高版本
- [uv](https://github.com/astral-sh/uv) - Python 包管理器
- [Just](https://github.com/casey/just) - 命令行任务运行器（可选）

### 安装 uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 安装 Just

```bash
# macOS
brew install just

# Linux
cargo install just

# 或者从 GitHub 下载预编译二进制
# https://github.com/casey/just/releases
```

### 安装依赖

```bash
# 使用 Just（推荐）
just install

# 或者直接使用 uv
uv sync
```

### 配置环境变量

创建 `.env` 文件（参考以下配置示例）：

```bash
# 应用配置
APP_NAME=Feishu Bot
APP_VERSION=0.1.0
APP_DESCRIPTION=基于 Coze AI 的飞书机器人

# 服务器配置
HOST=0.0.0.0
PORT=8000
DEBUG=true

# CORS 配置
CORS_ORIGINS=["*"]
CORS_ALLOW_CREDENTIALS=true

#  AI 配置
_API_BASE_URL=https://api.coze.cn
COZE_ACCESS_TOKEN=你的_coze_access_token
COZE_WORKFLOW_ID=你的_workflow_id
COZE_APP_ID=你的_app_id
COZE_TIMEOUT=30

# 飞书开放平台配置
FEISHU_API_BASE_URL=https://open.feishu.cn
FEISHU_APP_ID=你的_飞书_app_id
FEISHU_APP_SECRET=你的_飞书_app_secret
FEISHU_TIMEOUT=20
```

### 运行应用

```bash
# 开发模式（启用热重载）
just dev

# 或者
uv run python -m src.bootstrap --reload

# 生产模式
just run

# 或者
uv run python -m src.bootstrap --no-reload
```

应用启动后可访问：
- **应用主页**: http://localhost:8000
- **健康检查**: http://localhost:8000/health
- **API 文档 (Swagger UI)**: http://localhost:8000/docs
- **API 文档 (ReDoc)**: http://localhost:8000/redoc

## 部署说明

本项目支持在本地运行并通过 Sealos/FRP 进行内网穿透，或直接部署到云服务器。以下为推荐的部署流程与实践。

### 1. 前置条件
- 已在飞书开放平台创建应用，获取 `FEISHU_APP_ID` 和 `FEISHU_APP_SECRET`。
- 已在 Coze 平台创建工作流，获取 `COZE_ACCESS_TOKEN`、`COZE_WORKFLOW_ID` 和 `COZE_APP_ID`。
- 已安装 `uv` 与 `just`（见上文安装说明）。
- 若需本地暴露公网入口，准备好 Sealos 网关或 FRP（`frps` 公网服务器 + 本地 `frpc`）。

### 2. 配置环境变量
在项目根目录创建并填写 `.env`（示例见上文“配置环境变量”）：
- 服务器运行：`HOST=0.0.0.0`、`PORT=8000`、`DEBUG=true|false`
- Coze：`COZE_API_BASE_URL`、`COZE_ACCESS_TOKEN`、`COZE_WORKFLOW_ID`、`COZE_APP_ID`、`COZE_TIMEOUT`
- 飞书：`FEISHU_API_BASE_URL`、`FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_TIMEOUT`

校验步骤：
- 运行 `just run` 后访问 `http://localhost:8000/health` 应返回状态 `healthy`。
- 若 `.env` 中 Coze/飞书配置缺失，相关 API 调用会失败并在日志中提示。

### 3. 启动应用（开发/生产）
- 开发模式（热重载）：`just dev`
- 生产模式（不重载）：`just run`
- Uvicorn 直接运行（可自定义）：`uv run python -m src.bootstrap --no-reload --host 0.0.0.0 --port 8000`

生产建议：
- 在云主机或容器中以非 `DEBUG` 运行。
- 使用系统服务守护（示例 `systemd`）：
  - 创建 `/etc/systemd/system/feishu-bot.service`：
    ```
    [Unit]
    Description=Feishu Bot FastAPI Service
    After=network.target

    [Service]
    WorkingDirectory=/opt/coze-feishu-bot
    ExecStart=/usr/local/bin/uv run python -m src.bootstrap --no-reload
    Restart=always
    EnvironmentFile=/opt/coze-feishu-bot/.env

    [Install]
    WantedBy=multi-user.target
    ```
  - 执行：`sudo systemctl daemon-reload && sudo systemctl enable --now feishu-bot`

### 4. 配置内网穿透（Sealos 或 FRP）

如果在本地运行，需要将公网入口映射到本地服务 `http://127.0.0.1:8000`：

- Sealos 网关（示例）：
  - 在 Sealos 创建 HTTP 路由：`https://your-domain/webhook/feishu` → `http://<your-ip>:8000/webhook/feishu`
  - 确保开启 HTTPS 与证书，或在外层反向代理提供 TLS。

- FRP 配置示例：
  - `frps.toml`（服务器端）：
    ```toml
    bindAddr = "0.0.0.0"
    bindPort = 38281
    ```
  - `frpc.toml`（本地客户端）：
    ```toml
    serverAddr = "<frps 公网 IP 或域名>"
    serverPort = 38281
    loginFailExit = false

    [[proxies]]
    name = "feishu-webhook"
    type = "tcp"
    localIP = "127.0.0.1"
    localPort = 8000
    remotePort = 8080
    ```
  - 飞书事件订阅 URL：`http://<frps 公网 IP>:8080/webhook/feishu`
  - 若需要 HTTPS，请在外层反向代理（如 Nginx/Caddy/Sealos）提供 TLS。

### 5. 飞书开放平台配置
- 在飞书开发者后台：
  - 设置应用的权限与事件订阅（至少订阅 `im.message.receive_v1`）。
  - 配置事件订阅的回调地址为你的公网 URL：`https://your-domain/webhook/feishu` 或 `http(s)://<frps 公网入口>/webhook/feishu`。
  - 首次将进行 URL 验证（`type=url_verification`），服务会原样返回 `challenge`。
- 验证通过后，用户消息将以 Webhook 事件推送至你的服务。

### 6. 验证与测试
- 健康检查：`GET /health` 返回 `healthy`。
- URL 验证：在飞书后台发起验证，服务返回 `{"challenge": "..."}`。
- 消息收发：向机器人发送消息，服务将通过 Coze 工作流生成回复，并调用飞书 API 使用 `message_id` 原消息回复。

### 7. 故障排查
- FRP 连接失败（`i/o timeout`）：
  - 检查 `frpc` 能否连接 `frps`：`nc -vz <frps IP> 38281`
  - 检查服务端监听与防火墙/安全组规则：`ss -ltnp | grep 38281`
  - 设置 `loginFailExit=false` 以观察重试行为。
- Webhook 不可达：
  - 确认公网入口是否正确映射到本地 `HOST:PORT`。
  - 使用 `curl -i http://<入口>/health` 验证连通性。
- URL 验证失败：
  - 确认回调地址路径为 `/webhook/feishu`。
  - 确认服务端能返回 `challenge`（参见 `src/api/webhook.py`）。
- Coze 失败或超时：
  - 校验 `.env` 中 `COZE_*` 参数是否正确。
  - 检查网络到 `COZE_API_BASE_URL` 是否可达。
- 飞书令牌失败：
  - 校验 `FEISHU_APP_ID` 与 `FEISHU_APP_SECRET`。
  - 查看日志中令牌获取错误信息（`open-apis/auth/v3/tenant_access_token/internal`）。

### 8. 安全与运维建议
- 为公网入口启用 HTTPS 与可信证书。
- 将敏感密钥仅存放在 `.env` 或安全的密钥管理服务，避免提交到仓库。
- 在生产关闭 `DEBUG`，并启用反向代理限流与基础防护。
- 为应用与 FRP 进程设置健康检查与自动重启策略（如 `systemd`）。

## 开发指南

### 可用命令

项目使用 Just 作为命令行任务运行器，查看所有可用命令：

```bash
just
```

#### 运行命令

```bash
just dev          # 启动开发服务器（热重载）
just run          # 启动生产服务器
just start        # 启动服务器（从配置文件读取）
```

#### 代码质量命令

```bash
just fmt          # 格式化代码
just fmt-check    # 检查代码格式（不修改）
just lint         # 运行代码检查
just lint-fix     # 自动修复问题
just check        # 运行所有检查（格式 + Lint）
just fix          # 格式化并自动修复所有问题
```

#### 测试命令

```bash
just test         # 运行测试套件（待实现）
just test-cov     # 运行测试并生成覆盖率报告（待实现）
```

#### 依赖管理

```bash
just install      # 安装依赖
just install-dev  # 安装开发依赖
just update       # 更新依赖
just outdated     # 检查过期依赖
```

#### 清理命令

```bash
just clean        # 清理缓存文件
```

### API 端点

#### 健康检查

```bash
GET /health
```

返回服务健康状态：

```json
{
  "status": "healthy",
  "app_name": "Feishu Bot",
  "version": "0.1.0"
}
```

#### 飞书 Webhook

```bash
POST /webhook/feishu
```

处理飞书 Webhook 请求。

**URL 验证请求：**
```json
{
  "challenge": "ajls384kdjx98XX",
  "token": "xxxxxx",
  "type": "url_verification"
}
```

**响应：**
```json
{
  "challenge": "ajls384kdjx98XX"
}
```

**消息事件请求：**
```json
{
  "schema": "2.0",
  "header": {
    "event_id": "5e3702a84e847582be8db7fb73283c02",
    "event_type": "im.message.receive_v1",
    "create_time": "1608725989000",
    "token": "rvaYgkND1GOiu5MM0E1rncYC6PLtF7JV",
    "app_id": "cli_9f3ca975326d5011",
    "tenant_key": "2ca4d3c5536e3135"
  },
  "event": {
    "sender": {...},
    "message": {...}
  }
}
```

**响应：**
```json
{
  "success": true,
  "message": "消息事件处理成功"
}
```

### 飞书与 Coze 集成说明

- 消息事件到达后，系统会解析 `event.message.content` 的 JSON 字符串，获取其中的 `text` 字段作为用户输入。
- 用户输入会传给 Coze 工作流（需在 `.env` 中配置 `COZE_ACCESS_TOKEN`、`COZE_WORKFLOW_ID`、`COZE_APP_ID`）。
- 成功获取 Coze 工作流的输出后，系统会使用飞书接口自动回复到原始消息（需要 `.env` 中配置 `FEISHU_APP_ID` 与 `FEISHU_APP_SECRET`）。
- 回复使用飞书的 `reply` 接口，消息类型为 `text`，内容以 JSON 字符串形式写入 `content` 字段。

### 配置飞书 Webhook

1. 登录 [飞书开放平台](https://open.feishu.cn/)
2. 创建或选择应用
3. 在"事件订阅"中配置 Webhook URL：
   ```
   https://your-domain.com/webhook/feishu
   ```
4. 订阅需要监听的消息事件类型
5. 保存配置并完成验证流程

## 代码风格

项目使用 Ruff 进行代码格式化和检查：

- **行长度**: 88 字符
- **缩进**: 空格
- **缩进大小**: 4 个空格
- **换行符**: LF (Unix 风格)
- **启用规则集**:
  - Pyflakes (F)
  - Pycodestyle (E, W)
  - isort (I001)

## 架构设计

### 分层架构

```
┌─────────────────────────────────────┐
│     API Layer (api/)                │  路由和请求处理层
├─────────────────────────────────────┤
│   Service Layer (services/)         │  业务逻辑层
├─────────────────────────────────────┤
│   Model Layer (models/)             │  数据模型和验证层
├─────────────────────────────────────┤
│       Core (core/)                  │  配置和核心工具
└─────────────────────────────────────┘
```

### 关键组件

- **app.py**: FastAPI 应用实例配置，包含路由注册
- **bootstrap.py**: 应用启动脚本，负责命令行参数解析
- **config.py**: 使用 Pydantic 管理配置项
- **webhook.py**: 飞书 Webhook 端点实现
- **webhook_handler.py**: Webhook 处理业务逻辑

## 错误处理

项目实现了统一的错误处理：

### 标准错误码

- **400 Bad Request**: 请求数据 JSON 格式错误
- **500 Internal Server Error**: 服务器内部错误

### 错误响应格式

所有异常都会被全局异常处理器捕获，并返回统一的错误响应格式：

```json
{
  "success": false,
  "error": "错误描述",
  "path": "/api/path"
}
```

详细的错误信息会记录在应用日志中，便于调试。

## 日志系统

项目使用 Python 标准库 logging 模块：

- 开发模式：DEBUG 级别
- 生产模式：INFO 级别
- 结构化日志输出，便于日志分析和监控

## 待开发功能

- [ ] Coze AI 服务集成
- [ ] 消息处理业务逻辑
- [ ] 单元测试
- [ ] 集成测试
- [ ] 数据库支持
- [ ] 异步任务
- [ ] 消息队列
- [ ] 性能监控和追踪
- [ ] Docker 容器化部署
- [ ] CI/CD 流水线

## 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: 添加某个新特性'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

### 提交消息规范

使用约定式提交 (Conventional Commits)：

- `feat:` 新功能
- `fix:` 修复问题
- `docs:` 文档变更
- `style:` 代码格式调整（不影响功能逻辑）
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建过程或辅助工具的变动

## 许可证

本项目采用 MIT 许可证，详见 LICENSE 文件。

## 联系方式

如有问题或建议，请联系：

- 提交 Issue
- 创建 Pull Request

## 相关链接

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [Coze](https://www.coze.com/) - AI 服务平台
- [uv](https://github.com/astral-sh/uv) - 快速的 Python 包管理器
- [Ruff](https://github.com/astral-sh/ruff) - 快速的 Python Linter
- [Just](https://github.com/casey/just) - 方便的命令行任务运行器

---

**注意**: 本项目目前处于活跃开发阶段，欢迎贡献和反馈！
