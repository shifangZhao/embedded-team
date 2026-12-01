# OpenCode adapter

OpenCode 的外壳在本目录：`agents/`（路由 + 四位专家）和 `commands/`（`/embedded-team`）。共享的 `skills/`、`tools/`、`resources/`、`samples/` 在仓库根目录。

## 安装

Windows PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File adapters/opencode/install.ps1
```

Linux / macOS：

```bash
bash adapters/opencode/install.sh
```

脚本会在 `~/.config/opencode` 建立 6 个目录联接，不复制文件：

| 全局位置 | 指向 |
| --- | --- |
| `agents` | `adapters/opencode/agents` |
| `commands` | `adapters/opencode/commands` |
| `skills` | `skills` |
| `tools` | `tools` |
| `resources` | `resources` |
| `samples` | `samples` |

安装后运行 `opencode reload`。更新用 `git pull`，再 `opencode reload`。

## 卸载

只删联接，不动仓库文件：

```powershell
$cfg = Join-Path $HOME ".config/opencode"
"agents","commands","skills","tools","resources","samples" | ForEach-Object {
  $link = Join-Path $cfg $_
  if (Test-Path $link) {
    $item = Get-Item $link -Force
    if ($item.LinkType -in @("Junction", "SymbolicLink")) {
      [System.IO.Directory]::Delete($link)
    }
  }
}
```

Linux / macOS：

```bash
cfg="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
for n in agents commands skills tools resources samples; do
  [ -L "$cfg/$n" ] && rm "$cfg/$n"
done
```
