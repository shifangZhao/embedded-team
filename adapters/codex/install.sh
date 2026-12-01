#!/usr/bin/env bash
set -eu

repo="$(cd "$(dirname "$0")/../.." && pwd)"
project="${1:-$PWD}"
source_file="$repo/adapters/codex/AGENTS.md"
target="$project/AGENTS.md"

mkdir -p "$project"

block="$(mktemp)"
tmp="$(mktemp)"
trap 'rm -f "$block" "$tmp"' EXIT

sed "s|{{EMBEDDED_TEAM_ROOT}}|$repo|g" "$source_file" > "$block"

if [ -f "$target" ]; then
  cp "$target" "$target.bak"
  if grep -q '<!-- embedded-team:begin -->' "$target"; then
    awk -v blockfile="$block" '
      /<!-- embedded-team:begin -->/ { while ((getline l < blockfile) > 0) print l; close(blockfile); skip=1; next }
      /<!-- embedded-team:end -->/ { skip=0; next }
      !skip { print }
    ' "$target" > "$tmp"
    mv "$tmp" "$target"
  else
    { printf '\n'; cat "$block"; } >> "$target"
  fi
else
  cp "$block" "$target"
fi

echo "Installed $target"
echo "Codex 没有子代理，此规则以单代理降级模式运行。"
echo "块标记为 embedded-team:begin/end；重跑本脚本只替换该块，保留你自己的 AGENTS.md 内容。"
