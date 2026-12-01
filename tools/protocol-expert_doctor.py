#!/usr/bin/env python3
"""嵌入式联调专家 - 包内自检（只读、离线，不发报文/不开串口/不执行用户代码）。

用法：
    python tools/expert_doctor.py
    python tools/expert_doctor.py --verbose

它会检查 3 个 skill 是否在位，并跑每个工具自带的 demo/最小功能用例。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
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
    "embedded-protocol-parser",
    "embedded-protocol-consistency",
    "embedded-driver-templates",
]
verbose = "--verbose" in sys.argv
problems = []


def run(args, cwd=None, timeout=90):
    # 子进程输出编码必须钉死 UTF-8：默认随运行环境漂（GBK 终端 → 子进程 GBK 输出），
    # 而本脚本按 UTF-8 解码，中文期望词全部 miss（2026-11-05 发布审查实证，7/7 用例假 FAIL）
    _env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable] + args, capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          cwd=str(cwd) if cwd else None, timeout=timeout, env=_env)


def main():
    print("== 嵌入式联调专家 包内自检 ==")
    # 1) skill 目录在位
    for s in SKILLS:
        p = ROOT / "skills" / s
        ok = (p / "SKILL.md").is_file() and (p / "scripts").is_dir()
        print(("  OK  " if ok else "  MISS") + f" skills/{s}")
        if not ok:
            problems.append(f"skills/{s} 缺失")

    # 2) plugin.json 字段
    pj_path = ROOT / ".qoder-plugin" / "plugin.json"
    if pj_path.is_file():
        data = json.loads(pj_path.read_text(encoding="utf-8"))
        n = len(data.get("displayDescription", {}).get("zh", ""))
        tail = ("version=%s skills=%d tags=%d prompts=%d desc=%d"
                % (data.get("version"), len(data.get("skills") or []),
                   len(data.get("tags") or []), len(data.get("quickPrompts") or []), n))
        print("  OK   plugin.json " + tail)
        skills = data.get("skills") or []
        _declared = {str(x).strip("./").split("/")[-1] for x in skills}
        for s in SKILLS:
            if s not in _declared:
                problems.append("plugin.json 未声明 skill %s" % s)
        if not (60 <= n <= 100):
            problems.append("displayDescription zh %d 字 (应为 60-100，平台实测上限 100)" % n)
        ag = data.get("agentName") or ""
        if data.get("expertType") == "team":
            ti = data.get("teamInfo") or {}
            if data.get("name") != data.get("plugin") or ti.get("leadAgent") != ag:
                problems.append("team 铁律1 name/plugin 或 leadAgent/agentName 不一致")
            if "embedded-protocol-expert" not in (ti.get("memberAgents") or []):
                problems.append("teamInfo.memberAgents 未含联调岗")
        elif data.get("name") != data.get("plugin") or data.get("plugin") != ag:
            problems.append("name/plugin/agentName 不一致：%s / %s / %s" % (data.get("name"), data.get("plugin"), ag))
        if not (ROOT / "agents" / (ag + ".md")).is_file():
            problems.append("agents/%s.md 缺失" % ag)
        if len(data.get("tags") or []) != 3:
            problems.append("tags != 3")
        if len(data.get("quickPrompts") or []) != 3:
            problems.append("quickPrompts != 3")
        qp = data.get("quickPrompts") or []
        dip = data.get("defaultInitPrompt") or {}
        if not qp or qp[0].get("zh") != dip.get("zh"):
            problems.append("quickPrompts[0] != defaultInitPrompt")
    else:
        problems.append("plugin.json 缺失")

    # 3) 头像
    av = ROOT / "avatars" / "expert.png"
    if not av.is_file():
        av = ROOT / "avatars" / "embedded-protocol-expert" / "expert.png"
    if not av.is_file():
        _pj = ROOT / ".qoder-plugin" / "plugin.json"
        if _pj.is_file():
            _a = (json.loads(_pj.read_text(encoding="utf-8")).get("avatar") or "").lstrip("./")
            if _a:
                av = ROOT / _a
    if av.is_file():
        sz = av.stat().st_size
        print(f"  {'OK  ' if sz <= 500000 else 'BIG '} avatars/expert.png {sz} bytes")
        if sz > 500000:
            problems.append("头像 >500KB")
    else:
        problems.append("头像缺失")

    # 4) 各 skill 最小功能用例
    # 一致性条数动态取自资产（避免加条目后断言漂移）
    _cj = json.load(open(r"skills\embedded-protocol-consistency\assets\consistency.json", encoding="utf-8"))
    _CONSISTENCY_TOTAL = sum(len(c["items"]) for c in _cj["chapters"])
    checks = [
        ("protocol-parser: frame", "skills/embedded-protocol-parser/scripts/protocol_parser.py",
         ["frame", "AA 55 04 01 02 03 04 AA 55 02 05 06", "--header", "AA55"], "切出 2 帧"),
        ("protocol-parser: crc", "skills/embedded-protocol-parser/scripts/protocol_parser.py",
         ["crc", "01 03 04 00 0A 00 0B 9B F6", "--check"], "校验通过"),
        ("protocol-parser: ecode", "skills/embedded-protocol-parser/scripts/protocol_parser.py",
         ["ecode", "modbus_exception", "2"], "非法数据地址"),
        ("consistency: search", "skills/embedded-protocol-consistency/scripts/consistency.py",
         ["search", "CRC 老错"], "命中"),
        ("consistency: stats", "skills/embedded-protocol-consistency/scripts/consistency.py",
         ["stats"], f"{_CONSISTENCY_TOTAL} 条检查项"),
        ("driver-templates: list", "skills/embedded-driver-templates/scripts/driver_templates.py",
         ["list"], "9 个预验证驱动"),
        ("driver-templates: api", "skills/embedded-driver-templates/scripts/driver_templates.py",
         ["api"], "外设用法"),
    ]
    for label, script, args, expect in checks:
        r = run([str(ROOT / script)] + args)
        hit = r.returncode == 0 and expect in (r.stdout or "")
        print(("  OK  " if hit else "  FAIL") + f" {label}")
        if not hit:
            problems.append(f"{label} 期望『{expect}』未命中 rc={r.returncode}")
            if verbose:
                print("    stdout:", (r.stdout or "")[:300])
                print("    stderr:", (r.stderr or "")[:300])

    print()
    if problems:
        print("自检未通过：")
        for p in problems:
            print("  -", p)
        return 1
    print("自检全部通过：3 skills / 字段 / 头像 / 7 用例。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
