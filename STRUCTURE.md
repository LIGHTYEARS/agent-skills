# 仓库结构规范 · Repository Structure

本文约定 LIGHTYEARS/agent-skills 的目录布局与技能准入标准，对齐 [Agent Skills](https://agentskills.io) / [skill.md](https://agentskills.io/skill.md)。

## 目录布局

技能采用**扁平布局**：每个技能是仓库根下的独立文件夹，与文档并列。不要把技能挪进子目录（例如 `skills/`）。

```text
agent-skills/
├── README.md                 # 仓库说明与目录表
├── STRUCTURE.md              # 本文件：结构与准入规范
├── template/                 # 复制用脚手架（非生产技能）
│   ├── SKILL.md
│   ├── scripts/.gitkeep
│   ├── references/.gitkeep
│   └── assets/.gitkeep
├── auto-evolve/              # 生产技能示例
│   ├── SKILL.md              # 必需
│   ├── scripts/              # 可选
│   └── references/           # 可选
└── <skill-name>/             # 新增技能…
    ├── SKILL.md
    ├── scripts/              # 可选
    ├── references/           # 可选
    └── assets/               # 可选
```

## 单个技能：必需与可选

| 路径 | 必需？ | 说明 |
| --- | --- | --- |
| `SKILL.md` | **必需** | YAML frontmatter（至少 `name`、`description`）+ Markdown 正文 |
| `scripts/` | 可选 | 可执行辅助脚本；由技能正文说明如何调用 |
| `references/` | 可选 | 深入文档、配置样例、机制说明等（把长文放这里） |
| `assets/` | 可选 | 静态资源（图片、模板文件等） |

约定：

- 文件夹名 = frontmatter 的 `name`。
- `SKILL.md` 宜保持精简（建议 < ~500 行）；细节放到 `references/`。
- 不要在仓库根散落与技能无关的实现文件。

## Frontmatter 规则

`SKILL.md` 必须以 YAML frontmatter 开头：

```yaml
---
name: example-skill
description: >
  何时使用本技能的一句话/短段说明（触发面）。
  英文或中英均可；写清场景与关键词。
---
```

### 字段

| 字段 | 必需？ | 规则 |
| --- | --- | --- |
| `name` | **必需** | 小写字母、数字、连字符（`-`）；最长 64；必须与文件夹名一致 |
| `description` | **必需** | 说明**何时使用**；最长 1024；这是代理的主要触发面 |
| `license` | 可选 | 该技能自身的许可说明 |
| `compatibility` | 可选 | 兼容的代理 / 运行时提示 |
| `metadata` | 可选 | 额外结构化元数据 |
| `allowed-tools` | 可选 | 技能允许使用的工具约束（若规范支持） |

**Cursor 等客户端可能还有** `paths`、`disable-model-invocation` 等扩展字段。若技能中已存在这些字段，**保持原样**，不要为「统一风格」而删除或改写。

## 命名

- `name` / 文件夹：`lowercase-with-hyphens`，语义清晰，避免缩写过度。
- 不要使用空格、下划线、大写或路径分隔符。
- 新技能名不得与现有顶层文件夹冲突。

## Progressive disclosure（渐进披露）

按层次暴露信息，避免一次塞满上下文：

1. **元数据（frontmatter）** — 代理扫描目录时只读 `name` / `description` 决定是否加载。
2. **正文（SKILL.md body）** — 加载后的操作说明：流程、检查清单、关键命令。
3. **深层资源** — `references/`、`scripts/`、`assets/` 仅在正文指引下按需打开。

写技能时：触发条件写进 `description`；步骤写进正文；长文档与样例进 `references/`。

## 质量要求（Quality bar）

- **通用可复用配方**：默认写成跨项目可用的 recipe，而不是一次性脚本。
- **无密钥**：禁止提交 API key、token、私钥、cookie、内网地址口令等。
- **避免硬编码助手专属 ID**：不要写死某个 Slack channel、某内部 repo ID、某团队 webhook，除非该技能**有意**绑定特定项目，并在 `description` 中明确说明。
- **描述即触发面**：`description` 应包含使用场景与触发关键词，便于代理匹配。
- **可维护**：脚本有简短用法说明；`references/` 文件名见名知意。

## 新技能准入检查清单

提交前逐项确认：

- [ ] 顶层新建文件夹，名称 = `name`，且符合命名规则
- [ ] 存在 `SKILL.md`，含合法 YAML frontmatter（`name`、`description`）
- [ ] `description` ≤ 1024，写清何时使用；`name` ≤ 64
- [ ] 正文聚焦；超长内容已放入 `references/`
- [ ] 可选目录仅在需要时添加（或从 `template/` 复制后填内容）
- [ ] 无密钥、无无关大文件、无不必要的二进制
- [ ] 若含项目绑定假设，已在 `description` 中声明
- [ ] 已在根 `README.md` 的 Catalog 表中增加一行
- [ ] 未改动其它无关技能的文件

通过后按常规 PR 或直推流程（视仓库约定）合入 `main`。
