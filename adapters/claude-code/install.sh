#!/usr/bin/env bash
set -eu

repo="$(cd "$(dirname "$0")/../.." && pwd)"
claude="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
skills="$claude/skills"
share="$claude/embedded-team"

mkdir -p "$skills" "$share" "$claude/agents" "$claude/commands"

link_dir() {
  link="$1"
  target="$2"
  if [ -e "$link" ] || [ -L "$link" ]; then
    if [ -L "$link" ]; then
      rm -f "$link"
    else
      echo "跳过：$link 已存在且不是符号链接，先移走它" >&2
      return 0
    fi
  fi
  ln -s "$target" "$link" 2>/dev/null || true
  if [ ! -L "$link" ] && command -v cygpath >/dev/null 2>&1; then
    # Git Bash 无开发者模式时 ln -s 会退化为复制；改用 Windows 联接保持可更新
    [ -e "$link" ] && rm -rf "$link"
    MSYS2_ARG_CONV_EXCL='mklink;/J' "${COMSPEC:-cmd.exe}" //c mklink /J \
      "$(cygpath -w "$link")" "$(cygpath -w "$target")" >/dev/null
  fi
}

for dir in "$repo"/skills/*/; do
  link_dir "$skills/$(basename "$dir")" "${dir%/}"
done

for name in tools resources samples; do
  link_dir "$share/$name" "$repo/$name"
done

copy_markdown() {
  source_dir="$1"
  dest_dir="$2"
  for src in "$source_dir"/*.md; do
    [ -e "$src" ] || continue
    dest="$dest_dir/$(basename "$src")"
    if [ -f "$dest" ] && ! cmp -s "$dest" "$src"; then
      cp "$dest" "$dest.bak"
    fi
    cp "$src" "$dest"
  done
}

copy_markdown "$repo/adapters/claude-code/agents" "$claude/agents"
copy_markdown "$repo/adapters/claude-code/commands" "$claude/commands"

echo "Claude Code adapter installed under $claude"
echo "Restart Claude Code, then run: /embedded-team <problem>"
