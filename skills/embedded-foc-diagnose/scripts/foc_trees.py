#!/usr/bin/env python3
"""FOC 故障诊断决策树检索器：按症状关键词检索电机域决策树，或展示整树/根因排行。

用法：
  python foc_trees.py search "电机一转就过流" [--tree overcurrent] [--format json]
  python foc_trees.py show overcurrent [--format json]
  python foc_trees.py rootcauses overcurrent
  python foc_trees.py list [--format json]
  python foc_trees.py demo

与 embedded-debug-trees 的 trees.py 同源同构（数据结构/检索算法一致），
电机域独立成库：17 棵树 88 节点覆盖 FOC 开发与排障全故障面
（启动调试/参数辨识/弱磁MTPA/电流环/采样/过流/抖动异响/无感/功率级/编码器霍尔/母线制动/EMC安全/量产一致性/不转/超调稳态/环时序）。
每步先给取证动作再下判断；结论带 source 字段出处。

边界：本工具只做排障诊断与排查路径指引。算 PI 参数/保护阈值数值 → motor-pid-tuner；
生成控制代码 → 电机专家代码生成链路（电机语境）；通用外设寄存器/协议 → embedded-* 域。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

__version__ = "1.1.0"

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "assets", "foc_trees.json")

SYNONYMS = {
    "过流": ["overcurrent", "oc"],
    "炸管": ["直通", "shoot-through", "mos坏"],
    "抖动": ["vibration", "抖", "震动"],
    "异响": ["噪声", "啸叫", "noise"],
    "一顿一顿": ["顿挫", "死区", "爬行"],
    "失步": ["丢步", "step loss"],
    "不转": ["启动失败", "没反应"],
    "无感": ["sensorless", "观测器", "observer"],
    "超调": ["overshoot"],
    "稳态误差": ["稳差", "steady error"],
    "过热": ["温升", "发热", "overheat"],
    "泵升": ["过压", "母线", "回灌"],
    "对齐": ["零点", "标定", "align"],
    "编码器": ["旋变", "磁编码器", "encoder"],
    "高频注入": ["hfi", "injection"],
    "if启动": ["开环", "强拖", "i/f"],
    "切换": ["handover", "开环闭环"],
    "死区": ["dead time", "deadtime"],
    "堵转": ["卡死", "stall"],
    "弱磁": ["field weakening", "高速区"],
    "mtpa": ["磁阻转矩", "最优电流"],
    "惯量比": ["惯量匹配", "负载惯量"],
    "振铃": ["ringing", "米勒", "miller"],
    "自举": ["bootstrap"],
    "偏心": ["气隙", "打滑"],
    "霍尔": ["hall"],
    "温漂": ["温度补偿", "温度漂移"],
    "辨识": ["自学习", "自校准"],
    "带宽": ["bw", "响应速度"],
    "抗饱和": ["anti-windup", "windup", "积分饱和"],
    "共振": ["陷波", "notch", "啸叫"],
    "泵升抖动": ["动作不连贯"],
    "制动电阻": ["刹车电阻", "泄放"],
    "母线跌落": ["晃电", "回沟", "掉电"],
    "过调制": ["overmodulation", "六步"],
    "去磁": ["退磁", "demag"],
    "延迟": ["delay", "滞后"],
    "故障分级": ["跛行", "limp home"],
    "离线": ["丢指令", "掉线"],
    "批量": ["一致性", "离散", "量产"],
    "代码生成": ["模板", "落地代码", "code", "生成代码"],
    "svpwm": ["七段式", "调制"],
}


class TreeError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def load_db():
    if not os.path.isfile(DATA):
        raise TreeError("E_DATA_MISSING", "找不到知识库文件 assets/foc_trees.json")
    with open(DATA, encoding="utf-8") as fh:
        return json.load(fh)


def tokenize(query):
    words = re.findall(r"[A-Za-z0-9_/]+|[\u4e00-\u9fff]+", query.lower())
    out = list(words)
    for w in words:
        out.extend(SYNONYMS.get(w, []))
    return sorted(set(out))


def _bigrams(s):
    out = set()
    for seg in re.findall(r"[\u4e00-\u9fff]+", s):
        n = len(seg)
        for i in range(n - 1):
            out.add(seg[i:i + 2])
    return out


def bigram_boost(text, raw, weight=0.5):
    if len(raw) < 4:
        return 0.0
    rb = _bigrams(raw)
    if not rb:
        return 0.0
    tb = _bigrams(text)
    if not tb:
        return 0.0
    return min(weight, weight * len(rb & tb) / len(rb))


def node_text(node):
    parts = [
        node.get("id", ""), node.get("title", ""),
        node.get("symptom", ""), node.get("action", ""),
        node.get("verdict", ""), " ".join(node.get("fixes", [])),
        " ".join(node.get("keywords", [])),
    ]
    return " ".join(parts).lower()


def hit_count(node, terms, raw=""):
    text = node_text(node)
    score = sum(1 for t in terms if t in text)
    score += bigram_boost(text, raw)
    return score


def walk(node, terms, path, hits, raw=""):
    path = path + [node.get("id", "")]
    s = hit_count(node, terms, raw)
    if s > 0:
        hits.append({"path": path, "node": node, "score": s})
    for c in node.get("children", []):
        walk(c, terms, path, hits, raw)


def rank_hits(hits):
    hits.sort(key=lambda h: (-h["score"], len(h["path"])))
    return hits


def _iter_nodes(node):
    yield node
    for c in node.get("children", []):
        yield from _iter_nodes(c)


def _count_nodes(tree):
    return sum(1 for _ in _iter_nodes(tree))


def cmd_search(args, out):
    db = load_db()
    terms = tokenize(args.query)
    if not terms:
        raise TreeError("E_QUERY_EMPTY", "查询词为空")
    results = []
    for tree in db["trees"]:
        if args.tree and tree["id"] != args.tree:
            continue
        hits = []
        walk(tree, terms, [tree["id"]], hits, args.query.lower())
        rank_hits(hits)
        for h in hits[: args.top]:
            results.append({
                "tree": tree["id"],
                "tree_title": tree["title"],
                "path": " > ".join(h["path"]),
                "score": h["score"],
                "title": h["node"].get("title", ""),
                "symptom": h["node"].get("symptom", ""),
                "action": h["node"].get("action", ""),
                "verdict": h["node"].get("verdict", ""),
                "fixes": h["node"].get("fixes", []),
                "refs": h["node"].get("refs", []) or [tree.get("source", "")],
            })
    results.sort(key=lambda r: -r["score"])
    if not results:
        out.emit({"query": args.query, "hits": [], "note":
                  "检索不到明说：无命中节点。不要编造决策路径；可换关键词或用 list 看树清单。"})
        return
    out.emit({"query": args.query, "hits": results[: args.top * 3]})


def _render(node, depth, lines):
    lines.append("  " * depth + "- " + node.get("title", node.get("id", "?")))
    if node.get("symptom"):
        lines.append("  " * depth + "    现象: " + node["symptom"])
    if node.get("action"):
        lines.append("  " * depth + "    取证: " + node["action"])
    if node.get("verdict"):
        lines.append("  " * depth + "    判定: " + node["verdict"])
    for f in node.get("fixes", []):
        lines.append("  " * depth + "    对策: " + f)
    for c in node.get("children", []):
        _render(c, depth + 1, lines)


def cmd_show(args, out):
    db = load_db()
    tree = next((t for t in db["trees"] if t["id"] == args.tree), None)
    if tree is None:
        raise TreeError("E_TREE_MISSING", f"没有 id 为 {args.tree} 的决策树，用 list 查看全部")
    lines = [f"## {tree['title']}  (id={tree['id']})"]
    if tree.get("source"):
        lines.append(f"来源: {tree['source']}")
    rc = tree.get("rootcauses", [])
    if rc:
        lines.append("高频根因（按实战经验排序）:")
        for i, r in enumerate(rc, 1):
            lines.append(f"  {i}. {r}")
    lines.append("决策树:")
    for c in tree.get("children", []):
        _render(c, 1, lines)
    out.emit("\n".join(lines))


def cmd_rootcauses(args, out):
    db = load_db()
    tree = next((t for t in db["trees"] if t["id"] == args.tree), None)
    if tree is None:
        raise TreeError("E_TREE_MISSING", f"没有 id 为 {args.tree} 的决策树，用 list 查看全部")
    lines = [f"# {tree['title']} 高频根因排行"]
    for i, r in enumerate(tree.get("rootcauses", []), 1):
        lines.append(f"{i}. {r}")
    lines.append("")
    lines.append(f"来源: {tree.get('source', '（见 references）')}")
    out.emit("\n".join(lines))


def cmd_list(args, out):
    db = load_db()
    rows = [{"id": t["id"], "title": t["title"], "nodes": _count_nodes(t),
             "source": t.get("source", "")} for t in db["trees"]]
    if args.format == "json":
        out.emit({"trees": rows})
        return
    lines = ["FOC 故障诊断决策树清单："]
    for r in rows:
        lines.append(f"  {r['id']:<16} {r['title']}（{r['nodes']} 节点）")
    out.emit("\n".join(lines))


def cmd_demo(args, out):
    """自检：知识库加载 + 典型症状检索探针。零配置可跑，rc=0 即工具正常。"""
    db = load_db()
    n = sum(1 for t in db["trees"] for _ in _iter_nodes(t))
    probes = [
        ("电机一转就过流", "overcurrent"),
        ("上电就过流 偏置", "overcurrent"),
        ("电机抖动 异响", "vibration-noise"),
        ("低速一顿一顿", "vibration-noise"),
        ("无感低速失效", "sensorless"),
        ("高频注入没效果", "sl-hfi"),
        ("电机不转 没反应", "not-spinning"),
        ("超调大 回落慢", "steady-state-error"),
        ("电机过热 母线泵升", "oh-pumpup"),
        ("制动电阻怎么选", "bus-braking"),
        ("编码器零点对不准", "encoder-align"),
        ("霍尔斜坡反向", "encoder-align"),
        ("电流环带宽多少", "current-loop"),
        ("Q格式量化震荡", "current-loop"),
        ("单电阻低速重构失败", "current-sampling"),
        ("高速转矩发虚", "fieldweakening-mtpa"),
        ("弱磁去磁", "fieldweakening-mtpa"),
        ("参数辨识 电感不准", "param-id-drift"),
        ("从零调试 开环狂抖", "startup-bringup"),
        ("炸管 自举", "power-stage"),
        ("栅极振铃", "power-stage"),
        ("母线泵升 制动电阻", "bus-braking"),
        ("EMC 辐射超标", "emc-functional-safety"),
        ("量产一批有的抖有的好", "production-consistency"),
    ]
    failed = []
    for query, expect in probes:
        terms = tokenize(query)
        hits = []
        for tree in db["trees"]:
            walk(tree, terms, [], hits, query.lower())
        if not any(h["node"].get("id") == expect or h["path"][-1] == expect or
                   (h["node"] is tree and tree["id"] == expect) for h in hits):
            failed.append("%s → %s" % (query, expect))
    if failed:
        print("自检失败：检索未命中预期树：%s" % "；".join(failed))
        return 2
    print("自检通过：知识库 %d 棵树 / %d 节点；%d 条检索探针全部命中。" % (
        len(db["trees"]), n, len(probes)))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)

    class Out:
        @staticmethod
        def emit(data):
            if isinstance(data, (dict, list)):
                print(json.dumps(data, ensure_ascii=False, indent=2))
            else:
                print(data)

    p = argparse.ArgumentParser(
        prog="foc_trees.py", description="FOC 故障诊断器",
        epilog="""示例:
  python foc_trees.py search "电机一转就过流"   按症状检索（中英文均可）
  python foc_trees.py search "低速一顿一顿" --tree vibration-noise  限定树内检索
  python foc_trees.py show overcurrent         通读整棵决策树
  python foc_trees.py rootcauses overcurrent   高频根因排行
  python foc_trees.py list                     列出全部决策树
  python foc_trees.py demo                     自检
零依赖、离线；检索不到会明说，不编造决策路径。算参数用 motor-pid-tuner，本工具不代算。""",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd")

    def common(sp):
        sp.add_argument("--format", choices=["json", "text"], default="text")

    sp = sub.add_parser("search", help="按症状关键词检索")
    sp.add_argument("query")
    sp.add_argument("--tree", default=None, help="限定某棵树")
    sp.add_argument("--top", type=int, default=5)
    common(sp)
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("show", help="展示整棵决策树")
    sp.add_argument("tree")
    common(sp)
    sp.set_defaults(func=cmd_show)

    sp = sub.add_parser("rootcauses", help="某类故障的高频根因排行")
    sp.add_argument("tree")
    common(sp)
    sp.set_defaults(func=cmd_rootcauses)

    sp = sub.add_parser("list", help="列出全部决策树")
    common(sp)
    sp.set_defaults(func=cmd_list)

    sp = sub.add_parser("demo", help="自检：知识库加载 + 典型症状检索探针")
    common(sp)
    sp.set_defaults(func=cmd_demo)

    args = p.parse_args(argv)
    if args.cmd is None:
        p.print_help()
        return 0
    try:
        rc = args.func(args, Out)
        return rc if isinstance(rc, int) else 0
    except TreeError as e:
        if getattr(args, "format", "text") == "json":
            print(json.dumps({"tool": "embedded-foc-diagnose", "version": __version__,
                              "error": {"code": e.code, "message": str(e)}},
                             ensure_ascii=False))
        else:
            print("%s：%s" % (e.code, e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
