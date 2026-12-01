#!/usr/bin/env python3
"""嵌入式软件开发专家 - 包内自检（只读、离线，不编译/不烧录/不执行用户代码）。

用法：
    python tools/expert_doctor.py
    python tools/expert_doctor.py --verbose

它会检查 9 个 skill 是否在位，并跑每个工具自带的 demo/最小功能用例。
reviewer 和 ota_audit 用临时目录里的干净 C 文件做冒烟，不会被用户代码影响。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

def _find_pkg_root():
    """从脚本位置向上找含 .qoder-plugin/plugin.json 的包根。
    单专家包 tools/x.py -> 上 2 层；团队包 tools/<member>/x.py -> 上 3 层。"""
    here = Path(__file__).resolve().parent
    cands = [explicit_root()] if explicit_root() else []
    for up in range(1, 5):
        cands.append(here.joinpath(*([".."] * up)).resolve())
    for c in cands:
        if (c / ".qoder-plugin" / "plugin.json").is_file():
            return c
    return cands[0] if cands else Path.cwd()


def explicit_root():
    for a in sys.argv[1:]:
        if not a.startswith("-"):
            return Path(a).resolve()
    return None


ROOT = _find_pkg_root()
SKILLS = [
    "embedded-register-lookup",
    "embedded-register-verify",
    "embedded-debug-trees",
    "embedded-peripheral-pitfalls",
    "embedded-timing-calc",
    "embedded-firmware-size",
    "embedded-code-reviewer",
    "embedded-code-generator",
    "embedded-ota-toolkit",
]


def _env():
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _run(name, cwd, args, expected=0, timeout=120):
    cmd = [sys.executable] + [str(a) for a in args]
    try:
        p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=_env(),
                           timeout=timeout)
    except Exception as exc:
        return {"name": name, "ok": False, "rc": None,
                "tail": "%s: %s" % (type(exc).__name__, exc)}
    out = (p.stdout or "") + (p.stderr or "")
    tail = " | ".join([x.strip() for x in out.strip().splitlines()[-2:] if x.strip()])
    ok = (p.returncode == expected
          and "Traceback (most recent call last)" not in out
          and "内部错误" not in out)
    return {"name": name, "ok": ok, "rc": p.returncode, "tail": tail}


def _manifest_check():
    p = ROOT / ".qoder-plugin" / "plugin.json"
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"name": "manifest", "ok": False, "rc": None, "tail": str(exc)}
    problems = []
    import re as _re
    ver = str(data.get("version") or "")
    if not _re.match(r"^\d+\.\d+\.\d+$", ver):
        problems.append("version 非法: %r" % ver)
    skills = data.get("skills") or []
    _declared = {str(x).strip("./").split("/")[-1] for x in skills}
    _missing = [s for s in SKILLS if s not in _declared]
    if _missing:
        problems.append("缺 skill: %s" % ",".join(_missing))
    if len(data.get("tags") or []) != 3:
        problems.append("tags=%d" % len(data.get("tags") or []))
    prompts = data.get("quickPrompts") or []
    if len(prompts) != 3:
        problems.append("quickPrompts=%d" % len(prompts))
    if prompts and data.get("defaultInitPrompt") != prompts[0]:
        problems.append("defaultInitPrompt != quickPrompts[0]")
    ag = data.get("agentName") or ""
    if data.get("expertType") == "team":
        ti = data.get("teamInfo") or {}
        if data.get("name") != data.get("plugin") or ti.get("leadAgent") != ag:
            problems.append("team 铁律1 name/plugin 或 leadAgent/agentName 不一致")
        if "embedded-firmware-dev-expert" not in (ti.get("memberAgents") or []):
            problems.append("teamInfo.memberAgents 未含固件岗")
    elif data.get("name") != data.get("plugin") or data.get("plugin") != ag:
        problems.append("name/plugin/agentName 不一致: %s / %s / %s" % (data.get("name"), data.get("plugin"), ag))
    if not (ROOT / "agents" / (ag + ".md")).is_file():
        problems.append("agents/%s.md 缺失" % ag)
    desc = (data.get("displayDescription") or {}).get("zh", "")
    if not (60 <= len(desc) <= 100):
        problems.append("displayDescription zh=%d" % len(desc))
    tail = "version=%s skills=%d tags=%d prompts=%d desc=%d" % (
        data.get("version"), len(skills), len(data.get("tags") or []),
        len(prompts), len(desc))
    return {"name": "manifest", "ok": not problems, "rc": 0,
            "tail": tail + ((" | " + "; ".join(problems)) if problems else "")}


def _generator_check():
    tdir = ROOT / "skills" / "embedded-code-generator" / "templates"
    c_files = list(tdir.glob("*.c")) if tdir.is_dir() else []
    h_files = list(tdir.glob("*.h")) if tdir.is_dir() else []
    ok = len(c_files) == 15 and len(h_files) == 15
    return {"name": "generator-15-pairs", "ok": ok, "rc": 0,
            "tail": "*.c=%d *.h=%d（期望各 15）" % (len(c_files), len(h_files))}


def main(argv=None):
    verbose = "--verbose" in (argv if argv is not None else sys.argv[1:])
    results = []

    missing = [s for s in SKILLS
               if not (ROOT / "skills" / s / "SKILL.md").is_file()]
    results.append({"name": "9-skills-present", "ok": not missing, "rc": 0,
                    "tail": "missing=%s" % (missing or "none")})
    results.append(_manifest_check())

    cases = [
        ("lookup-demo", "embedded-register-lookup", ["scripts/lookup.py", "fields", "GPIOA.MODER", "--demo"], 0),
        ("verify-demo", "embedded-register-verify", ["scripts/verify.py", "demo"], 0),
        ("debug-trees-demo", "embedded-debug-trees", ["scripts/trees.py", "demo"], 0),
        ("pitfalls-demo", "embedded-peripheral-pitfalls", ["scripts/pitfalls.py", "demo"], 0),
        ("timing-demo", "embedded-timing-calc", ["scripts/timing.py", "demo"], 0),
        ("firmware-size-demo", "embedded-firmware-size", ["scripts/firmware_size.py", "demo"], 0),
    ]
    for name, skill, args, expected in cases:
        cwd = ROOT / "skills" / skill
        results.append(_run(name, cwd, args, expected))

    # timing 的计算器数量是专家包相对独立发布版的关键差异，单独断言。
    cwd = ROOT / "skills" / "embedded-timing-calc"
    p = subprocess.run([sys.executable, "scripts/timing.py", "list"],
                       cwd=str(cwd), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=_env())
    out = (p.stdout or "") + (p.stderr or "")
    results.append({"name": "timing-39-calculators",
                    "ok": p.returncode == 0 and "39" in out,
                    "rc": p.returncode,
                    "tail": " | ".join([x for x in out.strip().splitlines()[:2]])})

    results.append(_generator_check())

    with tempfile.TemporaryDirectory(prefix="embedded-expert-doctor-") as td:
        td = Path(td)
        clean_c = td / "clean.c"
        clean_c.write_text("int main(void) { return 0; }\n", encoding="ascii")
        blob = td / "app.bin"
        blob.write_bytes(bytes(range(32)))

        results.append(_run(
            "reviewer-clean",
            ROOT / "skills" / "embedded-code-reviewer",
            ["reviewer.py", clean_c], 0))
        results.append(_run(
            "ota-audit-clean",
            ROOT / "skills" / "embedded-ota-toolkit",
            ["ota_audit.py", clean_c], 0))
        results.append(_run(
            "ota-tool-crc",
            ROOT / "skills" / "embedded-ota-toolkit",
            ["ota_tool.py", "crc", blob], 0))

    print("嵌入式软件开发专家 - 包内自检")
    print("包目录：%s" % ROOT)
    print()
    failed = 0
    for r in results:
        mark = "PASS" if r["ok"] else "FAIL"
        if not r["ok"]:
            failed += 1
        print("[%s] %-24s rc=%s  %s" % (mark, r["name"], r["rc"], r["tail"]))
        if verbose and not r["ok"]:
            print("        请单独运行该 skill 的 demo 查看完整输出。")
    print()
    print("结果：%d passed, %d failed" % (len(results) - failed, failed))
    print("说明：只做只读静态检查/解析，不编译、不烧录、不执行用户代码。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
