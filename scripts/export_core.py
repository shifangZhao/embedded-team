#!/usr/bin/env python3
"""Extract portable prompt bodies from the OpenCode shell and router skill.

The OpenCode adapter is the reference implementation. This script strips its
frontmatter and resolves install-specific paths to placeholders so that the
other adapters can be generated from one copy.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTE = "> 命令示例中的 `$HOME/.config/opencode` 是 OpenCode 默认全局目录"
PATH_MAP = {
    "skills": "{{SKILLS_DIR}}",
    "tools": "{{TOOLS_DIR}}",
    "resources": "{{RESOURCES_DIR}}",
    "samples": "{{SAMPLES_DIR}}",
}


def strip_frontmatter(text: str) -> str:
    if not text.startswith("---"):
        return text
    match = re.match(r"^---\r?\n.*?\r?\n---\r?\n", text, re.S)
    return text[match.end():] if match else text


def normalize(text: str) -> str:
    lines = [line for line in text.splitlines() if not line.startswith(NOTE)]
    text = "\n".join(lines)
    for name, token in PATH_MAP.items():
        text = text.replace(f"$HOME/.config/opencode/{name}/", f"{token}/")
    text = text.replace("$HOME/.config/opencode", "{{OPENCODE_DIR}}")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def main() -> None:
    src = ROOT / "adapters" / "opencode" / "agents"
    out = ROOT / "core" / "experts"
    out.mkdir(parents=True, exist_ok=True)

    for path in sorted(src.glob("*expert.md")):
        body = normalize(strip_frontmatter(path.read_text(encoding="utf-8")))
        (out / path.name).write_text(body, encoding="utf-8", newline="\n")
        print(f"core/experts/{path.name}")

    router = (ROOT / "skills" / "embedded-team" / "SKILL.md").read_text(encoding="utf-8")
    body = normalize(strip_frontmatter(router))
    (ROOT / "core" / "router.md").write_text(body, encoding="utf-8", newline="\n")
    print("core/router.md")


if __name__ == "__main__":
    main()
