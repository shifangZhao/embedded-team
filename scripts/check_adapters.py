#!/usr/bin/env python3
"""Validate core prompts and every host adapter before publishing."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "adapter.json").read_text(encoding="utf-8"))
EXPERTS = [expert["id"] for expert in MANIFEST["experts"]]
TEXT_SUFFIXES = {".md", ".mdc", ".py", ".json", ".ps1", ".sh", ".yaml", ".yml", ".txt"}
HOST_LEAKS = ("$HOME/.config/opencode", "~/.config/opencode", ".opencode/")
MACHINE_LEAKS = ("E:\\", "AgentWorkSpace", "Administrator")

failures = []
checks = 0


def check(condition: bool, message: str) -> None:
    global checks
    checks += 1
    if not condition:
        failures.append(message)


def frontmatter(text: str) -> str:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return match.group(1) if match else ""


def has_key(fm: str, key: str) -> bool:
    return re.search(rf"^{re.escape(key)}:", fm, re.M) is not None


def scan_text_files() -> None:
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if ".git" in path.parts or path == Path(__file__).resolve():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        compact = path.relative_to(ROOT).as_posix()
        check(not any(leak in text for leak in MACHINE_LEAKS), f"{compact}: contains machine-specific path")

        if (compact.startswith("core/") or compact.startswith("adapters/")) and "/opencode/" not in compact:
            check(not any(leak in text for leak in HOST_LEAKS), f"{compact}: contains OpenCode host path")


def check_core() -> None:
    for name in ["router", *EXPERTS]:
        path = ROOT / "core" / ("router.md" if name == "router" else f"experts/{name}.md")
        check(path.exists(), f"core: missing {path.relative_to(ROOT)}")
        if path.exists():
            check(len(path.read_text(encoding="utf-8").strip()) > 0, f"core: empty {path.name}")
    router = (ROOT / "core" / "router.md").read_text(encoding="utf-8")
    check("{{" not in router, "core/router.md: unexpected placeholder")
    for expert in EXPERTS:
        path = ROOT / "core" / "experts" / f"{expert}.md"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        check("{{SKILLS_DIR}}" in text, f"core/experts/{expert}.md: missing {{{{SKILLS_DIR}}}}")


def check_skills() -> None:
    skill_dirs = sorted(path.parent for path in (ROOT / "skills").glob("*/SKILL.md"))
    check(len(skill_dirs) == 20, f"skills: expected 20 skills, found {len(skill_dirs)}")
    for directory in skill_dirs:
        fm = frontmatter((directory / "SKILL.md").read_text(encoding="utf-8"))
        check(has_key(fm, "name"), f"skills/{directory.name}: missing name")
        check(has_key(fm, "description"), f"skills/{directory.name}: missing description")


def check_claude() -> None:
    directory = ROOT / "adapters" / "claude-code" / "agents"
    actual = sorted(path.stem for path in directory.glob("*.md"))
    check(actual == sorted(EXPERTS), f"claude-code: agents {actual} != {sorted(EXPERTS)}")
    for expert in EXPERTS:
        path = directory / f"{expert}.md"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        fm = frontmatter(text)
        check(has_key(fm, "name") and has_key(fm, "description"), f"{path.name}: missing name/description")
        check("{{" not in text, f"{path.name}: unresolved placeholder")
        check(f"name: {expert}" in fm, f"{path.name}: name does not match file stem")
    command = ROOT / "adapters" / "claude-code" / "commands" / "embedded-team.md"
    check(command.exists(), "claude-code: missing commands/embedded-team.md")
    if command.exists():
        text = command.read_text(encoding="utf-8")
        check(has_key(frontmatter(text), "description"), "claude command: missing description")
        check("$ARGUMENTS" in text, "claude command: missing $ARGUMENTS")
        for expert in EXPERTS:
            check(expert in text, f"claude command: does not mention {expert}")


def check_qoder() -> None:
    directory = ROOT / "adapters" / "qoder" / "agents"
    actual = sorted(path.stem for path in directory.glob("*.md"))
    check(actual == sorted(EXPERTS), f"qoder: agents {actual} != {sorted(EXPERTS)}")
    for expert in EXPERTS:
        path = directory / f"{expert}.md"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        fm = frontmatter(text)
        for key in ("name", "description", "displayName", "profession", "maxTurns"):
            check(has_key(fm, key), f"{path.name}: missing {key}")
        check("{{" not in text, f"{path.name}: unresolved placeholder")

    manifest_path = ROOT / ".qoder-plugin" / "plugin.json"
    check(manifest_path.exists(), "qoder: missing .qoder-plugin/plugin.json")
    if not manifest_path.exists():
        return
    plugin = json.loads(manifest_path.read_text(encoding="utf-8"))
    check(plugin.get("version") == MANIFEST["plugin_version"], "qoder: version drift vs adapter.json")
    check(len(plugin.get("skills", [])) == 20, "qoder: skill list is not 20 entries")
    for entry in plugin.get("skills", []):
        check((ROOT / entry).is_dir(), f"qoder: missing skill path {entry}")
    check(len(plugin.get("agents", [])) == len(EXPERTS), "qoder: agent list size mismatch")
    for entry in plugin.get("agents", []):
        check((ROOT / entry).is_file(), f"qoder: missing agent path {entry}")


def check_cursor() -> None:
    path = ROOT / "adapters" / "cursor" / ".cursor" / "rules" / "embedded-team.mdc"
    check(path.exists(), "cursor: missing rule file")
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    fm = frontmatter(text)
    check(has_key(fm, "description"), "cursor: missing description")
    check("alwaysApply: false" in fm, "cursor: alwaysApply must be false")
    check("{{EMBEDDED_TEAM_ROOT}}" in text, "cursor: missing root placeholder")
    for expert in EXPERTS:
        check(expert in text, f"cursor: does not mention {expert}")


def check_codex() -> None:
    path = ROOT / "adapters" / "codex" / "AGENTS.md"
    check(path.exists(), "codex: missing AGENTS.md")
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    check("<!-- embedded-team:begin -->" in text, "codex: missing begin marker")
    check("<!-- embedded-team:end -->" in text, "codex: missing end marker")
    check("{{EMBEDDED_TEAM_ROOT}}" in text, "codex: missing root placeholder")
    for expert in EXPERTS:
        check(f"core/experts/{expert}.md" in text, f"codex: dispatch table missing {expert}")


def check_opencode() -> None:
    agents = sorted((ROOT / "adapters" / "opencode" / "agents").glob("*.md"))
    commands = sorted((ROOT / "adapters" / "opencode" / "commands").glob("*.md"))
    check(len(agents) == 5, f"opencode: expected 5 agents, found {len(agents)}")
    check(len(commands) == 1, f"opencode: expected 1 command, found {len(commands)}")
    for path in agents:
        text = path.read_text(encoding="utf-8")
        fm = frontmatter(text)
        check(has_key(fm, "description"), f"{path.name}: missing description")
        check("mode:" in fm, f"{path.name}: missing mode")
    for installer in ("install.ps1", "install.sh"):
        check((ROOT / "adapters" / "opencode" / installer).exists(), f"opencode: missing {installer}")


def check_installers() -> None:
    for host in ("opencode", "claude-code", "cursor", "codex"):
        for name in ("install.ps1", "install.sh", "README.md"):
            check((ROOT / "adapters" / host / name).exists(), f"{host}: missing {name}")


def check_manifest() -> None:
    for host in ("claude-code", "qoder"):
        paths = MANIFEST["paths"].get(host, {})
        for key in ("skills", "tools", "resources", "samples"):
            check(key in paths, f"adapter.json: {host}.{key} missing")
    for expert in MANIFEST["experts"]:
        for key in ("id", "domain", "tools", "description_en", "description_zh", "qoder"):
            check(key in expert, f"adapter.json: expert missing {key}")


def main() -> int:
    scan_text_files()
    check_core()
    check_skills()
    check_claude()
    check_qoder()
    check_cursor()
    check_codex()
    check_opencode()
    check_installers()
    check_manifest()

    if failures:
        print(f"FAIL: {len(failures)} issue(s) across {checks} checks")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(f"OK: {checks} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
