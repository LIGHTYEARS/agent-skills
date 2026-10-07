# Agent Skills · LIGHTYEARS

个人 / 公开的 [Agent Skills](https://agentskills.io) 合集，供 LIGHTYEARS 及相关代理按需安装使用。

A personal/public collection of Agent Skills for LIGHTYEARS.

## 规范

本仓库遵循开放的 Agent Skills 格式：

- 规范站点：https://agentskills.io
- Skill 文件约定：https://agentskills.io/skill.md

每个技能一个顶层文件夹；文件夹名与 `SKILL.md` 前置元数据中的 `name` 一致。详见 [STRUCTURE.md](./STRUCTURE.md)。

## 当前目录（Catalog）

| Skill | 说明 |
| --- | --- |
| [auto-evolve](./auto-evolve/) | 将任意项目变成带自主改进闭环的自进化系统（问卷驱动生成配置与流水线）。 |

`template/` 是复制用的脚手架示例，**不是**可安装的生产技能，故不列入上表。

## 如何使用 / 安装

任选其一：

1. **复制单个技能**：把某个技能文件夹（例如 `auto-evolve/`）复制到代理的 skills 发现路径下。
2. **克隆本仓库后选用**：`git clone https://github.com/LIGHTYEARS/agent-skills.git`，再按需复制所需技能目录。

常见发现路径（视代理而定）：

- `.agents/skills/`
- Cursor：`.cursor/skills/`

安装后，代理会根据各技能 `description` 决定何时触发；无需改动本仓库其它文件。

## 如何新增技能

1. 阅读 [STRUCTURE.md](./STRUCTURE.md) 中的目录与质量要求。
2. 复制 [`template/`](./template/) 为新文件夹，文件夹名 = 技能 `name`。
3. 填写 `SKILL.md` 前置元数据与正文；按需填充 `scripts/`、`references/`、`assets/`。
4. 用 STRUCTURE.md 末尾的检查清单自检后提交。

## 许可证说明

- 本仓库根目录**尚无** `LICENSE` 文件。
- 个别技能可在 `SKILL.md` 前置元数据中自行声明 `license` 字段；以各技能声明为准。
- 使用前请阅读对应技能的说明与许可（若有）。
