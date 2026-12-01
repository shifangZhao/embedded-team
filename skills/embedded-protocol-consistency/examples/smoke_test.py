#!/usr/bin/env python3
"""embedded-protocol-consistency 冒烟测试：覆盖检索/通读/单条/错误路径/同义词/JSON。"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCRIPT = HERE.parent / "scripts" / "consistency.py"
DATA = HERE.parent / "assets" / "consistency.json"

passed = failed = 0


def run(args):
    r = subprocess.run([sys.executable, str(SCRIPT)] + args,
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  PASS {name}")
    else:
        failed += 1
        print(f"  FAIL {name} {detail}")


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    total = sum(len(c["items"]) for c in data["chapters"])

    print("[数据完整性]")
    check("schema 版本", data["schema"] == "etk-protocol-consistency/1.0")
    check("章节数 >= 9", len(data["chapters"]) >= 9, f"got {len(data['chapters'])}")
    check(f"条目总数 >= 60（实际 {total}）", total >= 60)
    ids = set()
    dup = []
    for c in data["chapters"]:
        for it in c["items"]:
            if it["id"] in ids:
                dup.append(it["id"])
            ids.add(it["id"])
            for field in ("title", "check", "verdict", "source", "keywords"):
                if not it.get(field):
                    check(f"{it['id']} 字段 {field} 非空", False)
    check("条目 id 无重复", not dup, str(dup))
    check("每条都有 source 出处", all(
        it.get("source") for c in data["chapters"] for it in c["items"]))

    print("[CLI 检索]")
    rc, out = run(["search", "CRC 老错"])
    check("search 'CRC 老错' 命中", rc == 0 and "mb-crc-scope" in out)
    rc, out = run(["search", "两边协议对不上 联调"])
    check("search 联调口语命中", rc == 0 and "results\":[]," not in out.replace(" ", ""))
    rc, out = run(["search", "注网失败 SIM"])
    check("search 注网命中 at 章", rc == 0 and "at-cme" in out or "at-sim" in out)
    rc, out = run(["search", "量子力学黑洞"])
    check("search 不相关词返回 note 不编造", rc == 0 and "未命中" in out)
    rc, out = run(["search", "CRC", "--format", "json"])
    j = json.loads(out)
    check("json 输出可解析且带 source", rc == 0 and all(
        r.get("source") for r in j["results"]))

    print("[CLI 通读/单条/列表]")
    rc, out = run(["list"])
    check("list 列 9 章", rc == 0 and out.count("条）") >= 9)
    rc, out = run(["show", "modbus"])
    check("show modbus 通读 10 条", rc == 0 and out.count("## ") == 10)
    rc, out = run(["item", "mb-addr-0base1base"])
    check("item 单条含判据出处", rc == 0 and "0 基 1 基" in out and "出处" in out)
    rc, out = run(["show", "不存在的章"])
    check("show 不存在章报错码", rc == 1 and "E_CHAPTER_NOT_FOUND" in out)
    rc, out = run(["item", "不存在"])
    check("item 不存在报错码", rc == 1 and "E_ITEM_NOT_FOUND" in out)
    rc, out = run(["stats"])
    check("stats 总数一致", rc == 0 and str(total) in out)
    rc, out = run(["demo"])
    check("demo 跑通", rc == 0 and "一致性检查项" in out)

    print("[同义词扩展]")
    for q, expect in [("波特率对不上", "mb-serial-params"), ("字节序", "fr-endian"),
                      ("频繁断开", "ble-"), ("收不到消息", "mq-")]:
        rc, out = run(["search", q])
        check(f"同义词 '{q}' → {expect}", rc == 0 and expect in out)

    print(f"\n结果: {passed} passed / {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
