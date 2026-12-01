$ErrorActionPreference = "Stop"

$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$cfg  = Join-Path $HOME ".config/opencode"
New-Item -ItemType Directory -Force $cfg | Out-Null

$links = @(
    @{ Name = "agents";    Target = Join-Path $repo "adapters\opencode\agents" },
    @{ Name = "commands";  Target = Join-Path $repo "adapters\opencode\commands" },
    @{ Name = "skills";    Target = Join-Path $repo "skills" },
    @{ Name = "tools";     Target = Join-Path $repo "tools" },
    @{ Name = "resources"; Target = Join-Path $repo "resources" },
    @{ Name = "samples";   Target = Join-Path $repo "samples" }
)

foreach ($item in $links) {
    $link = Join-Path $cfg $item.Name
    if (Test-Path $link) {
        $existing = Get-Item $link -Force
        if ($existing.LinkType -notin @("Junction", "SymbolicLink")) {
            throw "目标已存在且不是联接，先移走它: $link"
        }
        [System.IO.Directory]::Delete($link)
    }
    New-Item -ItemType Junction -Path $link -Target $item.Target | Out-Null
}

Write-Host "OpenCode adapter linked at $cfg"
Write-Host "Run: opencode reload"
