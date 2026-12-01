param(
    [string]$Project = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$source = Join-Path $repo "adapters\cursor\.cursor\rules\embedded-team.mdc"
$targetDir = Join-Path $Project ".cursor\rules"
$target = Join-Path $targetDir "embedded-team.mdc"

New-Item -ItemType Directory -Force $targetDir | Out-Null

if (Test-Path $target) {
    Copy-Item $target "$target.bak" -Force
}

$root = $repo.Replace("\", "/")
$text = [System.IO.File]::ReadAllText($source, [System.Text.Encoding]::UTF8)
$text = $text.Replace("{{EMBEDDED_TEAM_ROOT}}", $root)
[System.IO.File]::WriteAllText($target, $text, (New-Object System.Text.UTF8Encoding $false))

Write-Host "Installed $target"
Write-Host "Cursor 没有子代理，此规则以单代理降级模式运行。"
Write-Host "重新打开项目后生效；规则里引用的是当前仓库路径 $root"
