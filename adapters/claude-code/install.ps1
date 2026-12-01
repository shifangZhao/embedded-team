$ErrorActionPreference = "Stop"

$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$claude = Join-Path $HOME ".claude"
$skills = Join-Path $claude "skills"
$share  = Join-Path $claude "embedded-team"
$agents = Join-Path $claude "agents"
$commands = Join-Path $claude "commands"

New-Item -ItemType Directory -Force $skills, $share, $agents, $commands | Out-Null

function Link-Directory([string]$Link, [string]$Target) {
    if (Test-Path $Link) {
        $existing = Get-Item $Link -Force
        if ($existing.LinkType -notin @("Junction", "SymbolicLink")) {
            throw "目标已存在且不是联接，先移走它: $Link"
        }
        [System.IO.Directory]::Delete($Link)
    }
    New-Item -ItemType Junction -Path $Link -Target $Target | Out-Null
}

foreach ($dir in Get-ChildItem (Join-Path $repo "skills") -Directory) {
    Link-Directory (Join-Path $skills $dir.Name) $dir.FullName
}

foreach ($name in "tools", "resources", "samples") {
    Link-Directory (Join-Path $share $name) (Join-Path $repo $name)
}

function Copy-Markdown([string]$SourceDir, [string]$DestDir) {
    Get-ChildItem $SourceDir -Filter *.md | ForEach-Object {
        $dest = Join-Path $DestDir $_.Name
        if ((Test-Path $dest) -and ((Get-FileHash $dest).Hash -ne (Get-FileHash $_.FullName).Hash)) {
            Copy-Item $dest "$dest.bak" -Force
        }
        Copy-Item $_.FullName $dest -Force
    }
}

Copy-Markdown (Join-Path $repo "adapters\claude-code\agents") $agents
Copy-Markdown (Join-Path $repo "adapters\claude-code\commands") $commands

Write-Host "Claude Code adapter installed under $claude"
Write-Host "Restart Claude Code, then run: /embedded-team <problem>"
