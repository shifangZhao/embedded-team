#!/usr/bin/env python3
"""器件选型库检索器：按类别/MPN/关键词检索 components.json + 替代评估三步框架。"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "references", "components.json")


def load():
    if not os.path.isfile(DATA):
        print("找不到选型库 references/components.json", file=sys.stderr)
        sys.exit(2)
    with open(DATA, encoding="utf-8") as fh:
        return json.load(fh)


def cmd_list(data, cat=None):
    for p in data["parts"]:
        if cat and p["id"] != cat:
            continue
        print("== %s（%s）==" % (p["name"], p["id"]))
        for it in p["items"]:
            print("  %s" % it["mpn"])
            print("    参数: %s" % it["params"])
            print()


def cmd_search(data, kw):
    hits = 0
    for p in data["parts"]:
        for it in p["items"]:
            text = it["mpn"] + " " + it["params"] + " " + it["apps"] + " " + it["notes"] + " " + p["name"]
            if kw.lower() in text.lower():
                hits += 1
                print("[%s] %s" % (p["name"], it["mpn"]))
                print("    参数: %s" % it["params"])
                print("    应用: %s" % it["apps"])
                print("    替代: %s" % " / ".join(it["alts"]))
                print("    注意: %s" % it["notes"])
                if it.get("price_tier"):
                    print("    价格档: %s" % it.get("price_note", it["price_tier"]))
                print()
    if not hits:
        print("无命中（首版库覆盖有限，缺的型号走 datasheet 手工核对）")


def cmd_alt(data, mpn):
    for p in data["parts"]:
        for it in p["items"]:
            if it["mpn"].upper() == mpn.upper():
                print("原器件: %s" % it["mpn"])
                print("参数:   %s" % it["params"])
                print("替代候选:")
                for a in it["alts"]:
                    print("  - %s" % a)
                print("注意点: %s" % it["notes"])
                if it.get("price_tier"):
                    print("价格档: %s" % it.get("price_note", it["price_tier"]))
                print()
                print("替代评估三步框架：")
                print("  1. 引脚兼容：封装/引脚定义逐脚对比（datasheet pinout 表）")
                print("  2. 参数覆盖：关键参数逐项 ≥ 原器件（电压/电流/速率/精度/温度范围）")
                print("  3. 软件影响：寄存器/驱动/固件是否需改（MCU 类必查外设寄存器差异）")
                return
    print("库中无 %s（首版覆盖有限）" % mpn)


def cmd_suggest(data, need):
    """按功能需求推荐候选：内置用途关键词→型号索引（不用扩数据就能按'要什么'查）。"""
    # 用途词典：需求说法 → 匹配关键词组（ OR 匹配 mpn+params+apps+notes+类别名 ）
    NEED_MAP = {
        "usb转串口": ["usb 转 uart", "usb转uart", "串口桥"],
        "串口桥": ["usb 转 uart", "串口桥"],
        "调试串口": ["usb 转 uart", "串口桥"],
        "can收发器": ["can"],
        "canfd": ["can fd", "can-fd"],
        "rs485": ["rs485", "rs-485"],
        "ble": ["ble", "蓝牙"],
        "wifi": ["wi-fi", "wifi"],
        "imu": ["imu", "加速度", "陀螺", "姿态", "运动"],
        "姿态传感器": ["姿态", "四元数", "imu"],
        "ldo": ["ldo"],
        "降压": ["降压", "dcdc", "buck", "同步降压"],
        "esd保护": ["esd", "tvs"],
        "usb保护": ["usb esd"],
        "主控": ["cortex", "mcu"],
        "国产替代": ["兼容", "替代", "克隆"],
        "低功耗mcu": ["m0"],
        "高性能mcu": ["m4", "m33"],
    }
    kws = NEED_MAP.get(need.lower().replace(" ", ""), None)
    if kws is None:
        # 兜底：直接把需求当关键词搜
        kws = [need]
    hits = []
    for p in data["parts"]:
        for it in p["items"]:
            text = (it["mpn"] + " " + it["params"] + " " + it["apps"] + " " + it["notes"] + " " + p["name"]).lower()
            score = sum(1 for k in kws if k.lower() in text)
            if score > 0:
                hits.append((score, p, it))
    if not hits:
        print("库内无匹配「%s」的候选（首版 14 型覆盖有限，缺型号走 datasheet 手工核对）" % need)
        return
    hits.sort(key=lambda x: -x[0])
    print("按需求「%s」推荐（匹配度降序）：" % need)
    print()
    for score, p, it in hits[:5]:
        print("★ %s（%s / %s）" % (it["mpn"], p["name"], it["apps"]))
        print("    参数: %s" % it["params"])
        print("    替代: %s" % " / ".join(it["alts"]))
        print("    注意: %s" % it["notes"])
        if it.get("price_tier"):
            print("    价格档: %s" % it.get("price_note", it["price_tier"]))
        print()
    print("提示：候选最终以 datasheet 原文为准；库外需求明说未收录，不硬编。")


def main():
    ap = argparse.ArgumentParser(description="器件选型库检索器")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("list", help="列选型库（缺省=全部类别）")
    p.add_argument("cat", nargs="?", help="类别 id：mcu-st/mcu-wireless/imu-sensor/transceiver/power-ic/esd-tvs")
    p = sub.add_parser("search", help="关键词检索")
    p.add_argument("kw")
    p = sub.add_parser("alt", help="查某型号的替代候选与评估框架")
    p.add_argument("mpn")
    p = sub.add_parser("suggest", help="按功能需求推荐候选（如：usb转串口 / can收发器 / imu / 降压 / esd保护）")
    p.add_argument("need")
    sub.add_parser("parts", help="列类别")
    args = ap.parse_args()
    data = load()
    if args.cmd == "list":
        cmd_list(data, getattr(args, "cat", None))
    elif args.cmd == "search":
        cmd_search(data, args.kw)
    elif args.cmd == "alt":
        cmd_alt(data, args.mpn)
    elif args.cmd == "suggest":
        cmd_suggest(data, args.need)
    elif args.cmd == "parts":
        for p2 in data["parts"]:
            print("%s  %s（%d 型）" % (p2["id"], p2["name"], len(p2["items"])))
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
