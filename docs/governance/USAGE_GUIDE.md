# 治理体系使用说明

> 本文件说明 unsober 项目的规则优先级体系如何使用和维护。

---

## 快速上手

### 给 AI 工具的指令

在对话开头加一句：

> 请先阅读 `AGENTS.md` 和 `docs/governance/FORBIDDEN_ACTIONS.md`，然后帮我……

AI 工具会自动加载规则，后续操作遵循优先级模型。

### 各工具的入口文件

| 工具 | 入口文件 | 作用 |
|------|---------|------|
| Claude Code | `CLAUDE.md` | 自动加载，引用 AGENTS.md |
| Cursor | `.cursor/rules` | 自动加载，引用 AGENTS.md |
| Windsurf | `.windsurf/rules` | 自动加载，引用 AGENTS.md |
| 其他工具 | `AGENTS.md` | 直接指向根目录 AGENTS.md |

所有入口文件只引用不复制，**修改规则只改 `AGENTS.md` 和 `FORBIDDEN_ACTIONS.md`**。

---

## 4 层优先级速查

| 层级 | 文件 | 什么时候生效 |
|------|------|------------|
| L1 禁止清单 | `docs/governance/FORBIDDEN_ACTIONS.md` | 任何操作前先检查，违反则立即停止 |
| L2 项目约束 | `AGENTS.md` | 技术选型、架构设计、编码风格、Git 规范 |
| L3 工作流 | `.windsurf/workflows/*.md` | 执行特定任务（内容生产、平台发布）时 |
| L4 AI 判断 | — | 前三层都没覆盖的边缘情况，AI 可自行判断 |

---

## 什么时候改什么文件

| 场景 | 改哪个文件 |
|------|-----------|
| 新增一条安全红线 | `FORBIDDEN_ACTIONS.md` |
| 技术栈变更（如加前端框架） | `AGENTS.md` → 技术栈章节 |
| 新增/修改编码规范 | `AGENTS.md` → 编码规范章节 |
| 新增一个操作流程（如"账号管理"） | `.windsurf/workflows/` 下新建 `.md` |
| 新增子模块需要局部规则 | 子目录下放局部 `AGENTS.md` |

---

## 维护原则

1. **Single source of truth**：规则只写在对应层级的文件里，入口文件不复制内容
2. **精简优先**：单文件 < 300 行，过长则拆分或精简——臃肿会导致 AI 忽略指令
3. **定期清理**：过时的规则及时删除，避免噪音
4. **变更须审核**：修改 L1/L2 文件后，建议在对话中让 AI 复述关键变更确认生效
