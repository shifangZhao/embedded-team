param(
    [string]$Project = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$source = Join-Path $repo "adapters\codex\AGENTS.md"
$target = Join-Path $Project "AGENTS.md"

$root = $repo.Replace("\", "/")
$block = [System.IO.File]::ReadAllText($source, [System.Text.Encoding]::UTF8)
$block = $block.Replace("{{EMBEDDED_TEAM_ROOT}}", $root).TrimEnd()

$begin = "<!-- embedded-team:begin -->"
$end = "<!-- embedded-team:end -->"

if (Test-Path $target) {
    $existing = [System.IO.File]::ReadAllText($target, [System.Text.Encoding]::UTF8)
    Copy-Item $target "$target.bak" -Force

    $start = $existing.IndexOf($begin)
    $stop = $existing.IndexOf($end)
    if ($start -ge 0 -and $stop -gt $start) {
        $updated = $existing.Substring(0, $start) + $block + $existing.Substring($stop + $end.Length)
    } else {
        $updated = $existing.TrimEnd() + [Environment]::NewLine + [Environment]::NewLine + $block + [Environment]::NewLine
    }
} else {
    $updated = $block + [Environment]::NewLine
}

[System.IO.File]::WriteAllText($target, $updated, (New-Object System.Text.UTF8Encoding $false))

Write-Host "Installed $target"
Write-Host "Codex 没有子代理，此规则以单代理降级模式运行。"
Write-Host "块标记为 embedded-team:begin/end；重跑本脚本只替换该块，保留你自己的 AGENTS.md 内容。"
