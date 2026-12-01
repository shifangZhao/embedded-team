#!/usr/bin/env python3
"""协议一致性检查清单检索器：按症状/关键词检索协议一致性检查项，或按协议章通读。

用法：
  python consistency.py search "CRC 老错" [--chapter modbus] [--format json]
  python consistency.py show modbus [--format json]        # 通读某协议章
  python consistency.py item mb-crc-scope                  # 查单条
  python consistency.py list [--format json]               # 列出协议章
  python consistency.py stats                              # 条目统计
  python consistency.py demo

与 embedded-foc-diagnose / embedded-debug-trees 的检索脚本同源同构
（数据结构/检索算法一致），协议域独立成库：
9 章 61 条覆盖 Modbus/AT/自定义帧/NMEA/BLE/MQTT-TCP/CAN/I2C-SPI/OTA 报文。
每条 = 检查项 + 判据 + 两侧对照法 + source 出处。

边界：本工具只做协议一致性判定与对照指引。链路参数计算（波特率/位时序/上拉）
→ embedded-timing-calc（同源暴露）；实机抓包取证 → 调试域工具；报文逐字段拆解
→ embedded-protocol-parser。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

__version__ = "1.0.0"

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "assets", "consistency.json")

SYNONYMS = {
    "校验": ["crc", "checksum", "校验和", "sum8", "crc16"],
    "粘包": ["半包", "凑帧", "sticky", "拆包"],
    "丢数据": ["丢帧", "丢包", "缺字节", "截断"],
    "不响应": ["没反应", "不应答", "无应答", "不回复", "超时"],
    "乱码": ["编码", "utf", "gbk", "garbled"],
    "连不上": ["连接失败", "配对失败", "握手失败"],
    "断连": ["断开", "掉线", "disconnect", "频繁断"],
    "地址": ["addr", "寻址"],
    "注网": ["注册", "附着", "creg", "cgatt", "驻网"],
    "采样点": ["sample point", "位时序", "bit timing"],
    "重传": ["重发", "retry", "retransmit"],
    "去重": ["重复", "幂等", "duplicate"],
    "帧间隔": ["静默", "3.5字符", "t35", "idle"],
    "方向切换": ["de", "re引脚", "收发切换", "半双工"],
    "回环": ["透传", "环回"],
    "字节序": ["大端", "小端", "endian", "高低字节", "字序"],
    "上拉": ["pullup", "pull-up"],
    "心跳": ["keepalive", "保活"],
    "联调": ["对不上", "对接", "一致性", "两边", "通信失败", "通不上", "联试"],
    "报文": ["帧", "hex", "十六进制", "拆包", "解析"],
    "错误码": ["error", "异常码", "返回码", "错误"],
    "配网": ["配对", "连接参数", "绑定", "组网"],
    "收不到": ["没收到", "未收到", "丢消息", "订阅不到", "收不到消息"],
}


class ConsistencyError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _load():
    if not os.path.exists(DATA):
        raise ConsistencyError("E_DATA_NOT_FOUND", f"数据文件不存在: {DATA}")
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def _expand(text):
    """小写化 + 同义词扩展，返回用于匹配的词集合。"""
    low = text.lower()
    words = set(re.split(r"[\s,，。;；/]+", low)) - {""}
    for key, syns in SYNONYMS.items():
        if key in low or any(s in low for s in syns):
            words.add(key)
            words.update(syns)
    return words


def _flatten_items(data):
    """产出 (chapter, item) 对。"""
    for ch in data["chapters"]:
        for it in ch["items"]:
            yield ch, it


def _item_hits(ch, it, words):
    """给条目打分：命中字段越多分越高。"""
    hay_parts = [
        it.get("title", ""), it.get("check", ""), it.get("verdict", ""),
        it.get("pitfall", ""), " ".join(it.get("keywords", [])),
        ch.get("title", ""),
    ]
    hay = " ".join(hay_parts).lower()
    return sum(1 for w in words if w and w in hay)


def cmd_search(data, query, chapter=None, fmt=None):
    words = _expand(query)
    scored = []
    for ch, it in _flatten_items(data):
        if chapter and ch["id"] != chapter:
            continue
        s = _item_hits(ch, it, words)
        if s > 0:
            scored.append((s, ch, it))
    scored.sort(key=lambda x: (-x[0], x[1]["id"], x[2]["id"]))
    if not scored:
        return {"note": "未命中检查项。建议：换关键词（如『校验』『超时』『地址』）"
                         "或用 list 查看协议章后 show 通读；本工具不编造检查项。",
                "query": query, "results": []}
    results = [
        {"chapter": ch["id"], "chapter_title": ch["title"], "score": s, **it}
        for s, ch, it in scored
    ]
    if fmt == "json":
        return {"query": query, "count": len(results), "results": results}
    lines = [f"检索『{query}』命中 {len(results)} 条一致性检查项：", ""]
    for r in results[:8]:
        lines.append(f"【{r['chapter_title']}】{r['title']} ({r['id']})")
        lines.append(f"  检查：{r['check']}")
        lines.append(f"  判据：{r['verdict']}")
        lines.append(f"  两侧对照：{r.get('both_sides', '—')}")
        lines.append(f"  出处：{r['source']}")
        lines.append("")
    if len(results) > 8:
        lines.append(f"（另有 {len(results) - 8} 条未显示，--format json 查看全部）")
    return "\n".join(lines)


def cmd_show(data, chapter_id, fmt=None):
    ch = next((c for c in data["chapters"] if c["id"] == chapter_id), None)
    if ch is None:
        raise ConsistencyError("E_CHAPTER_NOT_FOUND",
                               f"协议章不存在: {chapter_id}（用 list 查看可用章）")
    if fmt == "json":
        return ch
    lines = [f"# {ch['title']}（{len(ch['items'])} 条）", f"出处：{ch['source']}", ""]
    for it in ch["items"]:
        lines.append(f"## {it['title']} ({it['id']})")
        lines.append(f"- 检查：{it['check']}")
        lines.append(f"- 判据：{it['verdict']}")
        if it.get("pitfall"):
            lines.append(f"- 陷阱：{it['pitfall']}")
        lines.append(f"- 两侧对照：{it.get('both_sides', '—')}")
        lines.append(f"- 出处：{it['source']}")
        lines.append("")
    return "\n".join(lines)


def cmd_item(data, item_id, fmt=None):
    for ch, it in _flatten_items(data):
        if it["id"] == item_id:
            if fmt == "json":
                return {"chapter": ch["id"], **it}
            lines = [f"【{ch['title']}】{it['title']} ({it['id']})",
                     f"检查：{it['check']}", f"判据：{it['verdict']}"]
            if it.get("pitfall"):
                lines.append(f"陷阱：{it['pitfall']}")
            lines.append(f"两侧对照：{it.get('both_sides', '—')}")
            lines.append(f"出处：{it['source']}")
            return "\n".join(lines)
    raise ConsistencyError("E_ITEM_NOT_FOUND", f"检查项不存在: {item_id}")


def cmd_list(data, fmt=None):
    if fmt == "json":
        return [{"id": c["id"], "title": c["title"], "count": len(c["items"])}
                for c in data["chapters"]]
    lines = ["协议一致性检查清单（embedded-protocol-consistency）："]
    for c in data["chapters"]:
        lines.append(f"  {c['id']:<12} {c['title']}（{len(c['items'])} 条）"
                     f"  → show {c['id']} 通读")
    return "\n".join(lines)


def cmd_stats(data, fmt=None):
    total = sum(len(c["items"]) for c in data["chapters"])
    result = {"chapters": len(data["chapters"]), "items": total,
              "per_chapter": {c["id"]: len(c["items"]) for c in data["chapters"]}}
    if fmt == "json":
        return result
    lines = [f"共 {result['chapters']} 章 / {total} 条检查项："]
    for cid, n in result["per_chapter"].items():
        lines.append(f"  {cid}: {n}")
    return "\n".join(lines)


def cmd_demo(data):
    out = [cmd_search(data, "CRC 老错"), "", "=" * 60, "",
           cmd_item(data, "mb-addr-0base1base"), "", "=" * 60, "", cmd_stats(data)]
    return "\n".join(out)


def main(argv=None):
    p = argparse.ArgumentParser(description="协议一致性检查清单检索器")
    p.add_argument("command", choices=["search", "show", "item", "list", "stats", "demo"])
    p.add_argument("query", nargs="?", default="")
    p.add_argument("--chapter", help="限定协议章")
    p.add_argument("--format", choices=["json", "text"], default="text")
    a = p.parse_args(argv)

    try:
        data = _load()
        if a.command == "search":
            if not a.query:
                p.error("search 需要关键词")
            out = cmd_search(data, a.query, a.chapter, a.format)
        elif a.command == "show":
            if not a.query:
                p.error("show 需要协议章 id")
            out = cmd_show(data, a.query, a.format)
        elif a.command == "item":
            if not a.query:
                p.error("item 需要条目 id")
            out = cmd_item(data, a.query, a.format)
        elif a.command == "list":
            out = cmd_list(data, a.format)
        elif a.command == "stats":
            out = cmd_stats(data, a.format)
        else:
            out = cmd_demo(data)
    except ConsistencyError as e:
        print(json.dumps({"error": {"code": e.code, "message": str(e)}},
                         ensure_ascii=False))
        return 1
    if a.format == "json" and isinstance(out, (dict, list)):
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print(out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
