#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单专家包通用包级自检（agent 型）——干净解压后可直接跑。

用法：python tools/package_selftest.py [包根]
退出码：0=全过，1=有失败。

检查项（与 team_package_selftest.py 同源，按 agent 型裁剪）：
  [1] plugin.json 必填字段 / 铁律 / tags / quickPrompts / 版本
  [2] 头像 512x512 且 <=500KB / LICENSE / README
  [3] skills 声明 ↔ 目录 ↔ SKILL.md
  [4] MCP 声明 ↔ plugin.dependencies（有 .mcp.json 时）
  [5] 包内文档 skills/ 引用存在性（平台 R12 口径）
  [6] 垃圾文件 / 隐藏工作稿 / Python 语法

背景（2026-11-04）：hardware-design / embedded-fpga / motor-control 三个包
此前完全没有包内自检入口，用户拿到包无法自行验证；本模板由
work/lab/scripts/package_selftest_template.py 统一分发，避免各写一套漂移。
"""
import ast
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED_FIELDS = ["name", "expertType", "version", "description", "author", "agents",
                   "agentName", "displayName", "profession", "displayDescription",
                   "avatar", "categoryId", "defaultInitPrompt", "plugin", "tags", "quickPrompts"]
GARBAGE = ("__MACOSX", ".DS_Store", "__pycache__", ".pyc", ".vcd", ".vvp", "_pack.py")
REF_RE = re.compile(r"`?(skills/[\w\-/]+\.[\w]+)`?")


def find_root(explicit):
    cands = []
    if explicit:
        cands.append(os.path.abspath(explicit))
    for up in range(1, 5):
        cands.append(os.path.abspath(os.path.join(HERE, *([".."] * up))))
    for c in cands:
        if os.path.isfile(os.path.join(c, ".qoder-plugin", "plugin.json")):
            return c
    return cands[0] if cands else os.getcwd()


def png_size(data):
    if len(data) > 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    return None


def main():
    root = find_root(sys.argv[1] if len(sys.argv) > 1 else None)
    print("== 单专家包 包级自检 @ %s ==" % root)
    try:
        pj = json.load(io.open(os.path.join(root, ".qoder-plugin", "plugin.json"), encoding="utf-8"))
    except Exception as e:
        print("  FAIL  plugin.json 解析失败: %s" % e)
        return 1
    names = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__")]
        for f in fn:
            names.append(os.path.relpath(os.path.join(dp, f), root).replace("\\", "/"))
    nset = set(names)
    fail = 0

    def report(label, ok, msg):
        nonlocal fail
        print("  %s  %s: %s" % ("PASS" if ok else "FAIL", label, msg))
        if not ok:
            fail += 1

    # [1] plugin.json
    probs = [k for k in REQUIRED_FIELDS if k not in pj]
    if pj.get("expertType") != "agent":
        probs.append("expertType != agent")
    if not (pj.get("name") == pj.get("plugin") == pj.get("agentName")):
        probs.append("name/plugin/agentName 不一致")
    if len(pj.get("tags") or []) != 3 or len(pj.get("quickPrompts") or []) != 3:
        probs.append("tags/quickPrompts 不是各 3 个")
    qp = pj.get("quickPrompts") or []
    dip = pj.get("defaultInitPrompt") or {}
    if not qp or qp[0].get("zh") != dip.get("zh"):
        probs.append("quickPrompts[0] != defaultInitPrompt")
    if not re.match(r"^\d+\.\d+\.\d+$", str(pj.get("version") or "")):
        probs.append("version 格式非法")
    dd = (pj.get("displayDescription") or {}).get("zh", "")
    if not (60 <= len(dd) <= 100):
        probs.append("displayDescription.zh %d 字（应 60-100）" % len(dd))
    report("[1] plugin.json 字段与铁律", not probs,
           "v%s / %d skills" % (pj.get("version"), len(pj.get("skills") or []))
           if not probs else "; ".join(probs))

    # [2] 头像 / LICENSE / README
    probs = []
    av = str(pj.get("avatar") or "").lstrip("./")
    avp = os.path.join(root, av)
    if not os.path.isfile(avp):
        probs.append("头像缺失 " + av)
    else:
        data = open(avp, "rb").read()
        if png_size(data) != (512, 512):
            probs.append("头像不是 512x512 PNG")
        if len(data) > 500 * 1024:
            probs.append("头像 >500KB")
    for f in ("LICENSE", "README.md"):
        if not os.path.isfile(os.path.join(root, f)):
            probs.append("缺 " + f)
    report("[2] 头像 / LICENSE / README", not probs,
           "%s / %dKB" % (av, len(open(avp, "rb").read()) // 1024)
           if not probs else "; ".join(probs))

    # [3] skills
    decl = sorted(str(x).strip("./").split("/")[-1] for x in (pj.get("skills") or []))
    actual = sorted({n.split("/")[1] for n in names if n.startswith("skills/") and n.count("/") >= 2})
    probs = []
    if decl != actual:
        probs.append("声明 %d / 实际 %d 不一致" % (len(decl), len(actual)))
    noskill = [d for d in actual if "skills/%s/SKILL.md" % d not in nset]
    if noskill:
        probs.append("缺 SKILL.md: " + ",".join(noskill[:4]))
    report("[3] skills 声明与实体", not probs,
           "%d 个 skill 全有 SKILL.md" % len(actual) if not probs else "; ".join(probs))

    # [4] MCP
    mp = os.path.join(root, ".mcp.json")
    if os.path.isfile(mp):
        try:
            servers = json.load(io.open(mp, encoding="utf-8")).get("mcpServers") or {}
            dep = (pj.get("dependencies") or {}).get("mcpServers")
            ok = bool(servers) and dep == "./.mcp.json"
            msg = "%d 个 server，dependencies 正确" % len(servers) if ok else "依赖声明不一致"
        except Exception as e:
            ok, msg = False, str(e)
        report("[4] MCP 声明", ok, msg)
    else:
        report("[4] MCP 声明", (pj.get("dependencies") or {}).get("mcpServers") is None,
               "本包不依赖 MCP" if not (pj.get("dependencies") or {}).get("mcpServers")
               else "声明了 MCP 依赖但缺 .mcp.json")

    # [5] 包内文档引用（skills/ 形态，平台 R12 口径）
    bad = []
    for n in names:
        if not n.endswith((".md", ".json")) or n.startswith("skills/"):
            continue
        txt = io.open(os.path.join(root, n), encoding="utf-8", errors="replace").read()
        for m in REF_RE.finditer(txt):
            ref = m.group(1)
            if ref not in nset and not any(x.startswith(ref.rstrip("/")) for x in names):
                bad.append("%s -> %s" % (n.split("/")[-1], ref))
    report("[5] 包内文档 skills/ 引用", not bad,
           "全部可解析" if not bad else "%d 条断链: %s" % (len(bad), "; ".join(bad[:4])))

    # [6] 卫生
    bad = [n for n in names if any(g in n for g in GARBAGE) or "/." in n.replace(".qoder-plugin", "")]
    pybad = []
    for n in names:
        if n.endswith(".py"):
            try:
                ast.parse(io.open(os.path.join(root, n), encoding="utf-8", errors="replace").read())
            except SyntaxError:
                pybad.append(n)
    probs = ["垃圾:" + x for x in bad] + ["语法错:" + x for x in pybad]
    report("[6] 卫生与 Python 语法", not probs,
           "%d 文件干净" % len(names) if not probs else "; ".join(probs[:4]))

    print("-- 结果: %s --" % ("全部通过" if fail == 0 else "%d 项失败" % fail))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
