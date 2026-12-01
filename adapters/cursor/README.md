# Cursor 适配器

Cursor 没有子代理，本适配器把四位专家的提示词、路由流程和 19 个工具说明压成**一条项目规则**，以单代理降级模式运行。

## 安装

先进入目标项目目录，再执行：

PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File <repo>/adapters/cursor/install.ps1
```

Bash：

```bash
bash <repo>/adapters/cursor/install.sh
```

也可以显式指定项目路径：

```powershell
powershell -ExecutionPolicy Bypass -File <repo>/adapters/cursor/install.ps1 -Project D:\work\my-board
```

```bash
bash <repo>/adapters/cursor/install.sh /d/work/my-board
```

脚本把规则写到 `<项目>/.cursor/rules/embedded-team.mdc`，并把模板里的 `{{EMBEDDED_TEAM_ROOT}}` 换成当前仓库的绝对路径。已有同名规则会先备份为 `.bak`。

## 使用

重新打开项目后，Cursor 按规则描述自动挂载；也可在对话里显式说“用 embedded-team 流程”。规则不强制常驻（`alwaysApply: false`），涉及固件、协议、电机、硬件的任务才触发。

规则里引用的路径：

- 技能：`<repo>/skills/<skill>/SKILL.md`
- 脚本：`<repo>/skills/<skill>/scripts/...`
- 共享工具：`<repo>/tools/`

## 降级模式说明

- 没有子智能体隔离，专家按域依次执行，角色标签写在每段开头。
- 每个域的结论单独标注证据等级，未做交叉核验的写明“未交叉核验”。
- 需要强隔离或多专家对抗时，换用 OpenCode、Claude Code 或 Qoder 适配器。

## 更新与卸载

更新：`git -C <repo> pull`，再重跑安装脚本（路径会重新解析）。

卸载：删除 `<项目>/.cursor/rules/embedded-team.mdc` 即可。
