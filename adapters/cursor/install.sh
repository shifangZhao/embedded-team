#!/usr/bin/env bash
set -eu

repo="$(cd "$(dirname "$0")/../.." && pwd)"
project="${1:-$PWD}"
source_file="$repo/adapters/cursor/.cursor/rules/embedded-team.mdc"
target_dir="$project/.cursor/rules"
target="$target_dir/embedded-team.mdc"

mkdir -p "$target_dir"

if [ -f "$target" ]; then
  cp "$target" "$target.bak"
fi

text="$(cat "$source_file")"
text="${text//\{\{EMBEDDED_TEAM_ROOT\}\}/$repo}"
printf '%s\n' "$text" > "$target"

echo "Installed $target"
echo "Cursor 没有子代理，此规则以单代理降级模式运行。"
echo "重新打开项目后生效；规则里引用的是当前仓库路径 $repo"
