#!/usr/bin/env python3
"""硬件审查清单检索器：按类别/严重级别/关键词检索 checklist.json。"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "references", "checklist.json")

SEV_ORDER = {"must": 0, "should": 1, "info": 2}
SEV_LABEL = {"must": "必改", "should": "待确认", "info": "提示"}


def load():
    if not os.path.isfile(DATA):
        print("找不到清单库 references/checklist.json", file=sys.stderr)
        sys.exit(2)
    with open(DATA, encoding="utf-8") as fh:
        return json.load(fh)


def iter_items(data, cat=None, sev=None):
    for c in data["categories"]:
        if cat and c["id"] != cat:
            continue
        for it in c["items"]:
            if sev and it["severity"] != sev:
                continue
            yield c, it


def cmd_show(data, cat):
    for c in data["categories"]:
        if cat and c["id"] != cat:
            continue
        print("== %s（%s）==" % (c["name"], c["id"]))
        for it in sorted(c["items"], key=lambda x: SEV_ORDER[x["severity"]]):
            print("[%s] %s" % (SEV_LABEL[it["severity"]], it["check"]))
            print("   查法: %s" % it["method"])
            print("   依据: %s" % it["basis"])
            print()


def cmd_search(data, kw):
    hits = []
    for c, it in iter_items(data):
        text = it["check"] + " " + it["method"] + " " + it["basis"] + " " + c["name"]
        if kw.lower() in text.lower():
            hits.append((c, it))
    if not hits:
        print("无命中（换个关键词，或 show <类别> 通读）")
        return
    for c, it in sorted(hits, key=lambda p: (SEV_ORDER[p[1]["severity"]], p[0]["id"])):
        print("[%s|%s] %s" % (SEV_LABEL[it["severity"]], c["name"], it["check"]))
        print("   查法: %s" % it["method"])
        print()


def cmd_stats(data):
    total = 0
    print("类别                  must  should  info")
    for c in data["categories"]:
        n = {s: sum(1 for it in c["items"] if it["severity"] == s) for s in SEV_ORDER}
        total += len(c["items"])
        print("%-20s %4d %6d %5d" % (c["name"], n["must"], n["should"], n["info"]))
    print("共 %d 项检查" % total)


def main():
    ap = argparse.ArgumentParser(description="硬件审查清单检索器")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("show", help="通读某类别（缺省=全部）")
    p.add_argument("cat", nargs="?", help="类别 id：power/reset-boot/clock/bus-can-rs485/usb-interface/esd-protection/io-config/bom-refdes/test-debug")
    p = sub.add_parser("search", help="关键词检索")
    p.add_argument("kw")
    sub.add_parser("stats", help="清单统计")
    p = sub.add_parser("report", help="输出空白审查报告模板（三档）")
    sub.add_parser("categories", help="列类别")
    args = ap.parse_args()
    data = load()
    if args.cmd == "show":
        cmd_show(data, getattr(args, "cat", None))
    elif args.cmd == "search":
        cmd_search(data, args.kw)
    elif args.cmd == "stats":
        cmd_stats(data)
    elif args.cmd == "categories":
        for c in data["categories"]:
            print("%s  %s（%d 项）" % (c["id"], c["name"], len(c["items"])))
    elif args.cmd == "report":
        print("# 原理图审查报告\n")
        print("## 必改（有明确证据的设计缺陷）\n- [ ] ")
        print("\n## 待确认（需 datasheet 或实测核实）\n- [ ] ")
        print("\n## 问 FAE（超出公开资料范围）\n- [ ] ")
        print("\n## 已核对通过项\n（列出核对过的类别与项 id）")
        print("\n## 数据来源档位\n- L1 全量解析（可信）/ L2 PDF 预读（无连通性）/ L3 不可靠")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
