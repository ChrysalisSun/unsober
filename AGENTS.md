# AGENTS.md — unsober 项目级约束

> **所有 AI 编码工具（Claude Code / Cursor / Codex / Windsurf 等）须先读本文件。**
> 本文件是项目规则的 **唯一来源（single source of truth）**，各工具入口文件仅引用不复制。

---

## 规则优先级模型

本项目采用 4 层决策优先级，从高到低：

| 层级 | 文件 | 优先级 | 说明 |
|------|------|--------|------|
| **L1 禁止清单** | `docs/governance/FORBIDDEN_ACTIONS.md` | 🔴 最高 | 绝不可违反，覆盖一切 |
| **L2 项目级约束** | `AGENTS.md`（本文件） | 🟠 高 | 技术栈、架构、编码规范 |
| **L3 审核通过的工作流** | `.windsurf/workflows/*.md` | 🟡 中 | 特定任务操作规程 |
| **L4 AI 自身判断** | —（无文件） | 🟢 兜底 | 仅在前三层都无覆盖时允许 |

> 优先级参考 aicodingrules.org 规范思路，按个人项目规模精简为 4 层。

### 就近原则

子目录可放置局部 `AGENTS.md` 覆盖上层规则。AI 工具在操作某文件时，应从该文件所在目录向上逐层读取 `AGENTS.md`，最近的有效规则优先。此机制参考 AGENTS.md 开放标准（Linux 基金会，60+ 工具支持）。

---

## 项目概述

- **名称**：unsober（人间不清醒）
- **定位**：生活感觉分享内容号，多平台全流程自动化
- **目标平台**：国内为主（小红书、抖音、B站、视频号、公众号等）
- **内容形态**：图文 + 短视频
- **核心链路**：选题 → 内容生产 → 人工审核 → 多平台发布 → 调度管理

---

## 技术栈

| 层 | 技术 | 说明 |
|----|------|------|
| 后端 | Python 3.13+ / FastAPI | API 服务、调度逻辑 |
| 发布层 | Playwright（Python） | 浏览器自动化，使用本机真实 Chrome |
| 内容生产 | LLM API（OpenAI / Claude / DeepSeek） | 文案生成、选题 |
| 配图/视频 | 待定（DALL-E / SD / TTS / FFmpeg） | 后续按需引入 |
| 调度 | APScheduler / Celery | 定时发布任务 |
| 数据 | SQLite + SQLAlchemy | 发布记录、审核队列、重试队列持久化 |
| 包管理 | pip + venv（pyproject.toml 统一声明依赖） | 虚拟环境隔离 |
| 质量工具 | ruff + mypy + pytest（配置集中在 pyproject.toml） | 风格/类型/测试 |

---

## 架构约定

```
unsober/
├── src/
│   ├── api/             # API 入口层（FastAPI 路由、审核 Web 界面挂载点）
│   ├── production/      # 内容生产层（选题、文案、配图、视频生成）
│   ├── publishing/      # 发布层（Playwright 自动化，复用开源方案）
│   │   └── vendors/     # 引入的开源 uploader（vendor 方式集成）
│   ├── scheduling/      # 调度层（定时任务、发布队列）
│   ├── review/          # 审核层（人工审核卡点：审核队列 + FastAPI 页面/CLI）
│   ├── storage/         # 数据层（SQLite + SQLAlchemy：发布记录、审核/重试队列）
│   └── common/          # 公共模块（配置、日志、安全工具、共享数据模型与层间接口）
├── scripts/             # 辅助脚本（如扫码登录刷新 Cookie）
├── cookies/             # Cookie 存储（gitignore，不入库）
├── content/             # 生成内容存储（gitignore，仅提交 .gitkeep；按日期+平台分文件夹）
├── logs/                # 日志落盘（gitignore，仅提交 .gitkeep）
├── docs/
│   └── governance/      # 治理文件（FORBIDDEN_ACTIONS / USAGE_GUIDE）
├── tests/               # 测试（目录结构镜像 src/，发布层用 mock 不触真实平台）
├── pyproject.toml       # 依赖声明 + ruff/mypy/pytest 配置（single source）
├── .env                 # 环境变量（gitignore）
├── .env.example         # 环境变量模板（可入库）
└── venv/                # 虚拟环境（gitignore）
```

### 分层原则

- **发布层复用开源**：优先集成 `social-auto-upload` / `PostFlow` 等成熟项目，不重写平台适配逻辑
- **生产层自建**：内容调性和生产模板是项目核心差异化，须自主实现
- **层间解耦**：各层通过明确接口通信，不跨层直接调用
- **解耦落地载体**：共享数据模型（如 `ContentItem`、`PublishTask` 的 pydantic schema）与层间接口协议（Protocol/ABC）统一定义在 `src/common/`
- **配置统一加载**：所有配置读取统一走 `src/common/config.py`（pydantic-settings），各层不得自行 dotenv
- **开源复用方式**：发布层开源项目以 vendor 方式置于 `src/publishing/vendors/`（或可 pip 安装时作为依赖引入），不使用 git submodule

---

## 编码规范

- **风格**：遵循 PEP 8
- **类型注解**：所有函数签名须有类型注解，启用 `mypy` 检查
- **异步优先**：Playwright 相关代码须使用 `async/await`
- **Import**：标准库 → 第三方库 → 本地模块，三组之间空行分隔
- **命名**：模块 `snake_case`，类 `PascalCase`，常量 `UPPER_SNAKE`
- **函数长度**：单函数建议 < 80 行，超过则拆分
- **错误处理**：发布层操作须有 try/except + 日志记录，不得静默吞异常

---

## Git 规范

- **Commit message**：`<type>: <description>`（type: feat / fix / refactor / docs / chore / test）
- **分支**：`main`（稳定）+ `dev`（开发），功能分支 `feat/xxx`
- **提交前**：运行 `pytest`（有测试时），确认不违反 L1 禁止清单
- **禁止提交**：`.env`、`cookies/`、`account.json`、`venv/`、`__pycache__/`

---

## 安全惯例

- **密钥管理**：所有 API Key / Token / Cookie 通过 `.env` 读取，使用 `python-dotenv`
- **凭证掩码**：日志中输出凭证时须掩码处理（如 `sk-***ab12`）
- **Cookie 存储**：`cookies/` 目录，权限 600，不入 Git
- **环境隔离**：所有依赖安装在 `venv/` 内，不使用全局 Python

---

## 参考的开源项目

| 项目 | 用途 | 仓库 |
|------|------|------|
| social-auto-upload | 发布层底座 | github.com/a937750307/social-auto-upload |
| PostFlow | 发布层（视频） | github.com/jefftko/PostFlow |
| douyin-image-publisher | 发布层（图文） | github.com/DaBaoAgent/douyin-image-publisher |
| bony-agent | 全流程架构参考 | github.com/phuhao00/bony-agent |

---

*本文件引用了 AGENTS.md 开放标准（就近原则）和 aicodingrules.org（优先级模型）的思路，其余内容针对 unsober 项目定制。*
