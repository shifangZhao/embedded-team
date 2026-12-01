# Qoder 适配器

Qoder 用插件清单接入四个专家子代理和 20 个技能。清单位于仓库根部：

```text
.qoder-plugin/plugin.json
adapters/qoder/agents/*.md
skills/*/SKILL.md
```

## 安装

在 Qoder 的插件管理里选择“本地导入”，指向本仓库根目录（含 `.qoder-plugin/`）。导入后启用 `embedded-team`。

仓库要放在固定位置；插件清单用相对路径引用 `skills/` 和 `adapters/`，移动仓库后需要重新导入。

## 使用

启用插件后：

- 直接描述问题，Qoder 会按 `embedded-team` 技能（七步流程）路由；
- 也可显式点名专家：`embedded-firmware-dev-expert`、`embedded-protocol-expert`、`motor-control-expert`、`hardware-design-expert`。

每个专家带 `maxTurns: 50`，按需读写文件、跑 `skills/*/scripts/` 下的离线工具。

## 只用技能、不装插件

如果暂时不想装插件，可以把 `skills/*` 复制到：

- 项目级：`<项目>/.qoder/skills/<name>/`
- 用户级：`~/.qoder-cn/skills/<name>/`

技能本身无外部依赖，`SKILL.md` + `scripts/` 即可工作。缺点是拿不到专家子代理，只能单代理按技能文档执行。

## 更新

```bash
git -C <repo> pull
```

然后在插件管理里重新导入或刷新本地插件。`plugin.json` 的 `version` 会随仓库更新。

## 说明

- `skills/` 与 `tools/` 是宿主无关资产，Qoder、Claude Code、OpenCode 共用同一份。
- 专家提示词的通用正文在 `core/experts/`，Qoder 版仅换了 frontmatter 和路径写法。
