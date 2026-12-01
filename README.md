# embedded-team

一套嵌入式工程专家提示词与离线工具技能，按宿主拆成适配器：同一份 `skills/`、`core/` 资产，接到 OpenCode、Claude Code、Qoder、Cursor、Codex。

## 宿主矩阵

| 宿主 | 接入方式 | 子代理 | 安装 |
| --- | --- | --- | --- |
| OpenCode | `agents/` + `commands/` + 全局目录联接 | 原生 primary/subagent | [adapters/opencode](adapters/opencode/README.md) |
| Claude Code | 用户级 agents / commands / skills | 原生 Task 子代理 | [adapters/claude-code](adapters/claude-code/README.md) |
| Qoder | 本地插件清单 | 原生插件 agent | [adapters/qoder](adapters/qoder/README.md) |
| Cursor | 项目规则 `.cursor/rules/*.mdc` | 无，单代理降级 | [adapters/cursor](adapters/cursor/README.md) |
| Codex | 项目根 `AGENTS.md` | 无，单代理降级 | [adapters/codex](adapters/codex/README.md) |

有原生子代理的三个宿主保留“专家隔离 + 交叉核验”；Cursor、Codex 退化为按域依次执行，结论单独标注证据等级。

## 结构

```text
core/                       # 宿主无关提示词
  router.md                 # 七步路由流程
  experts/*.md              # 四位专家通用正文
adapter.json                # 专家元数据 + 各宿主路径映射
skills/                     # 20 个 skill：路由 + 19 个离线工具
tools/                      # 专家自检脚本
resources/ samples/         # 工作方法、样例输出
adapters/
  opencode/                 # 参考实现：agents/ commands/ install.*
  claude-code/              # agents/ commands/ install.*
  qoder/                    # agents/
  cursor/.cursor/rules/     # 规则模板 + install.*
  codex/AGENTS.md           # 块模板 + install.*
.qoder-plugin/plugin.json   # Qoder 本地插件清单
scripts/                    # export_core / build_adapters / check_adapters
licenses/                   # 上游与第三方许可原文
LICENSE THIRD_PARTY_NOTICES.md ATTRIBUTION.md
```

## 安装

先克隆仓库，命令里的 `<repo>` 指仓库根目录。安装脚本只删除链接/联接，遇到真实目录会跳过或报错，不会覆盖你的文件。

### OpenCode

```bash
git clone https://github.com/shifangZhao/embedded-team.git
bash embedded-team/adapters/opencode/install.sh
opencode reload
```

Windows 也可以用 `powershell -ExecutionPolicy Bypass -File <repo>/adapters/opencode/install.ps1`。细节见 [adapters/opencode/README.md](adapters/opencode/README.md)。

### Claude Code

```bash
bash <repo>/adapters/claude-code/install.sh
```

Windows：`powershell -ExecutionPolicy Bypass -File <repo>/adapters/claude-code/install.ps1`。重启 Claude Code 后使用 `/embedded-team`。细节见 [adapters/claude-code/README.md](adapters/claude-code/README.md)。

### Qoder

在 Qoder 插件管理里选择本地导入，指向本仓库根目录（含 `.qoder-plugin/`），启用 `embedded-team`。细节见 [adapters/qoder/README.md](adapters/qoder/README.md)。

### Cursor

进入目标项目后执行：

```bash
bash <repo>/adapters/cursor/install.sh
```

脚本把规则写到 `<项目>/.cursor/rules/embedded-team.mdc`，并解析仓库绝对路径。细节见 [adapters/cursor/README.md](adapters/cursor/README.md)。

### Codex

进入目标项目后执行：

```bash
bash <repo>/adapters/codex/install.sh
```

脚本把内容写入 `<项目>/AGENTS.md` 的 `embedded-team:begin/end` 标记块；已有文件先备份，重跑只替换该块。细节见 [adapters/codex/README.md](adapters/codex/README.md)。

### 更新与卸载

更新：`git -C <repo> pull`，再重跑对应安装命令。链接式安装会直接反映仓库改动；复制式安装（Claude 的 agents/commands、Cursor/Codex 规则）需要重跑脚本刷新路径。

卸载：按各适配器 README 的说明删除链接或标记块。

## 使用

有子代理的宿主：

```text
/embedded-team 电机低速一顿一顿，串口日志如下……
/embedded-team 审查这块 I2C 初始化和中断优先级
/embedded-team 帮我核一下 TIM2 的 ARR 和 PSC
```

Cursor / Codex 直接在对话里描述问题，或说“用 embedded-team 流程”。四个专家 ID 在各宿主一致：

- `embedded-firmware-dev-expert`
- `embedded-protocol-expert`
- `motor-control-expert`
- `hardware-design-expert`

## 开发与重新生成

`adapters/opencode/` 是参考实现，`core/` 由它抽取：

```bash
python scripts/export_core.py      # OpenCode 外壳 -> core/（去 frontmatter、路径换占位符）
python scripts/build_adapters.py   # core/ + adapter.json -> Claude/Qoder/Cursor/Codex
python scripts/check_adapters.py   # 结构、frontmatter、路径、占位符校验
```

改提示词时先改 `adapters/opencode/agents/*.md` 和 `skills/embedded-team/SKILL.md`，再依次跑上面三条。`adapter.json` 是专家元数据和各宿主路径映射的唯一来源。

## 校验

```bash
python scripts/check_adapters.py
python skills/embedded-timing-calc/scripts/timing.py uart --pclk 100000000 --baud 115200
```

第二条应输出 `BRR=54 / 误差 0.469% / PASS`。OpenCode 另可用 `opencode api get /api/agent` 确认 `embedded-team` + 4 位专家已加载。

`tools/` 下的自检脚本来自上游包，其中清单类检查针对市场 manifest；本仓库没有该清单，这类检查会报 FAIL，与运行无关。功能自查直接调对应 skill 的 `demo` 子命令。

## 路径约定

各宿主目录不同：OpenCode 是 `~/.config/opencode`，Claude Code 是 `~/.claude`，Qoder 是插件根目录，Cursor/Codex 是项目内文件。提示词里的路径由占位符在生成/安装时解析，源码中不写死任何机器路径。

skill 正文里的 `python scripts/...` 以各 `SKILL.md` 所在目录为基准，不依赖安装位置。

## 来源与许可

本仓库是 Qoder 市场插件 embedded-team（作者 fangcun，MIT）的多宿主发行版。四位专家、19 个工具技能、路由技能及其知识库、`tools/`、`resources/`、`samples/` 随上游包带入；本项目做了提示词抽取与各宿主适配（安装方式、路径映射、agent 字段与调度规则），并补齐仓库文档。

- 逐路径归属：`ATTRIBUTION.md`
- 上游与第三方许可、署名义务：`THIRD_PARTY_NOTICES.md`
- 本项目新增部分：根目录 `LICENSE`（MIT）

本项目与上游作者无隶属或背书关系。
