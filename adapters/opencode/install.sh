#!/usr/bin/env bash
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cfg="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
mkdir -p "$cfg"

link() {
    local name="$1" target="$2" dest="$cfg/$1"
    if [ -L "$dest" ]; then
        rm "$dest"
    elif [ -e "$dest" ]; then
        echo "目标已存在且不是符号链接，先移走它: $dest" >&2
        return 1
    fi
    ln -s "$target" "$dest" 2>/dev/null || true
    if [ ! -L "$dest" ] && command -v cygpath >/dev/null 2>&1; then
        # Git Bash 无开发者模式时 ln -s 会退化为复制；改用 Windows 联接保持可更新
        [ -e "$dest" ] && rm -rf "$dest"
        MSYS2_ARG_CONV_EXCL='mklink;/J' "${COMSPEC:-cmd.exe}" //c mklink /J \
            "$(cygpath -w "$dest")" "$(cygpath -w "$target")" >/dev/null
    fi
}

link agents    "$repo/adapters/opencode/agents"
link commands  "$repo/adapters/opencode/commands"
link skills    "$repo/skills"
link tools     "$repo/tools"
link resources "$repo/resources"
link samples   "$repo/samples"

echo "OpenCode adapter linked at $cfg"
echo "Run: opencode reload"
