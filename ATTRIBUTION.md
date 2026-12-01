# 归属说明

本仓库的内容分三层。逐路径归属如下；有争议时以许可原文和 `THIRD_PARTY_NOTICES.md` 为准。

## 上游内容（MIT，fangcun）

| 路径 | 内容 | 状态 |
| --- | --- | --- |
| `adapters/opencode/agents/*.md` | 路由与四位专家定义（OpenCode 参考实现） | 内容来自上游；命令路径、subagent 权限按 OpenCode 改写 |
| `skills/embedded-team/` | 路由技能与交接契约、取证清单、记录模板 | 内容来自上游；调度规则有 2 处调整（`9507339`、`1c18976`） |
| `skills/embedded-*/`（19 个工具技能） | 脚本、知识库、模板、testdata | 技能正文中的命令路径改为宿主无关写法；工具脚本与知识库正文未改 |
| `tools/` | 专家自检脚本 | 原样带入 |
| `resources/`、`samples/` | 工作方法与样例输出 | 随上游包带入，未改内容 |
| `licenses/LICENSE-*.txt` | 上游许可原文 | 原样保留 |

## 本项目新增（MIT，shifangZhao）

| 路径 | 内容 |
| --- | --- |
| `core/router.md`、`core/experts/*.md` | 宿主无关提示词 |
| `adapter.json` | 专家元数据与各宿主路径映射 |
| `adapters/opencode/agents/`、`adapters/opencode/commands/` | OpenCode 外壳；`agents/` 正文为上游内容，frontmatter、权限与斜杠命令为本项目适配 |
| `adapters/claude-code/` | Claude Code 的 agents、commands 与安装脚本 |
| `adapters/qoder/` | Qoder 插件 agent 与安装说明 |
| `adapters/cursor/` | Cursor 项目规则模板与安装脚本 |
| `adapters/codex/` | Codex `AGENTS.md` 块模板与安装脚本 |
| `.qoder-plugin/plugin.json` | Qoder 本地插件清单 |
| `scripts/export_core.py`、`build_adapters.py`、`check_adapters.py` | 提示词抽取、适配器生成、结构校验 |
| `README.md`、`LICENSE`、`THIRD_PARTY_NOTICES.md`、`ATTRIBUTION.md`、`.gitignore` | 仓库文档与许可声明 |

多宿主适配本身属于本项目新增：宿主目录映射、frontmatter 字段、安装与卸载脚本、占位符解析、单代理降级规则。

## 第三方素材（不适用 MIT）

`skills/schematic-reader/testdata/` 下的真实工程样本归各自权利人所有，清单与义务见 `licenses/THIRD_PARTY_NOTICES-hardware-design-expert.md`。这些文件只作解析器回归输入，原样未改。

## 对上游的修改记录

- `9507339`：路由技能允许主 agent 自动调用。
- `1c18976`：具体嵌入式问题必须派发专家。
- 全局：命令路径改为 `$HOME/.config/opencode/...`，agent 权限字段改为 OpenCode 格式，清理 `__pycache__` 并补 `.gitignore`。
- 发布前整理：去掉本机绝对路径，安装说明改用动态路径；技能根目录改为“本文件所在目录”，不再写死安装位置。
- 多宿主重构：OpenCode 外壳移入 `adapters/opencode/`；提示词抽取到 `core/`；新增 Claude Code、Qoder、Cursor、Codex 适配器与校验脚本。技能与工具脚本内容未改。

除以上改动外，未对上游脚本、知识库和第三方样例做内容修改。
