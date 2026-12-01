# Codex 适配器

Codex 读取仓库根的 `AGENTS.md`，没有子代理。本适配器把路由流程、四位专家提示词和工具说明写成一个**带边界标记的块**，以单代理降级模式运行。

## 安装

先进入目标项目目录，再执行：

PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File <repo>/adapters/codex/install.ps1
```

Bash：

```bash
bash <repo>/adapters/codex/install.sh
```

也可以显式指定项目路径：

```powershell
powershell -ExecutionPolicy Bypass -File <repo>/adapters/codex/install.ps1 -Project D:\work\my-board
```

```bash
bash <repo>/adapters/codex/install.sh /d/work/my-board
```

## 与已有 AGENTS.md 共存

写入内容用以下标记包住：

```text
<!-- embedded-team:begin -->
...
<!-- embedded-team:end -->
```

- 目标已有 `AGENTS.md`：先备份为 `AGENTS.md.bak`，再把块追加到末尾。
- 已有同名标记块：只替换两个标记之间的内容，你自己的规则原样保留。
- 没有目标文件：直接写入。

模板里的 `{{EMBEDDED_TEAM_ROOT}}` 会替换成当前仓库的绝对路径，规则引用的技能和脚本都从这里取。

## 降级模式说明

- 专家按域依次执行，不经过子智能体隔离；每段结论单独标注证据等级。
- 未交叉核验的结论写明“未交叉核验”。
- 需要多专家隔离与对抗裁决时，换用 OpenCode、Claude Code 或 Qoder 适配器。

## 更新与卸载

更新：`git -C <repo> pull`，再重跑安装脚本。

卸载：删掉 `AGENTS.md` 中 `embedded-team:begin` 到 `embedded-team:end` 的整块；若整份文件都由本适配器生成，直接删除文件。
