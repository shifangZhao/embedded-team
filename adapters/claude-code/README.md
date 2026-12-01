# Claude Code 适配器

把同一套专家提示词和技能接到 Claude Code 的用户级目录。

## 安装

PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File adapters/claude-code/install.ps1
```

Bash：

```bash
bash adapters/claude-code/install.sh
```

脚本做三件事：

- 把 `skills/*` 逐个链接到 `~/.claude/skills/<name>`；
- 把 `tools`、`resources`、`samples` 链接到 `~/.claude/embedded-team/`；
- 把 `adapters/claude-code/agents/*.md` 和 `commands/*.md` 复制到 `~/.claude/agents`、`~/.claude/commands`。

已有同名文件且内容不同时，先备份为 `.bak`。目录只删除符号链接；遇到真实目录会跳过或报错，不会删掉你的东西。

## 使用

重启 Claude Code 后：

```text
/embedded-team 电机一转就过流，相电流波形有尖峰
```

命令会读取 `~/.claude/skills/embedded-team/SKILL.md` 的七步流程，按需用 Task 派发四个专家子代理：

- `embedded-firmware-dev-expert`
- `embedded-protocol-expert`
- `motor-control-expert`
- `hardware-design-expert`

Task 不可用时退化为单代理模式，沿用同一份专家提示词，并在结论里注明该域未经子智能体隔离。

## 目录约定

Claude Code 没有插件清单，安装后的布局是：

```text
~/.claude/
├── skills/<20 个技能>       -> 链接到仓库 skills/
├── embedded-team/
│   ├── tools                -> 链接
│   ├── resources            -> 链接
│   └── samples              -> 链接
├── agents/*.md              -> 复制
└── commands/embedded-team.md -> 复制
```

## 更新与卸载

更新：

```bash
git -C <repo> pull
bash <repo>/adapters/claude-code/install.sh
```

卸载：

```bash
rm -rf ~/.claude/embedded-team
find ~/.claude/skills -maxdepth 1 -type l -delete
rm -f ~/.claude/agents/{embedded-firmware-dev-expert,embedded-protocol-expert,hardware-design-expert,motor-control-expert}.md
rm -f ~/.claude/commands/embedded-team.md
```
