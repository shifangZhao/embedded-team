#!/usr/bin/env python3
"""嵌入式固件体积 / map 分析：GNU ld、Keil/ARMCC、IAR 三类 .map。

只读文本、不编译、不执行用户代码；所有“超限”判断都以用户给的容量或
map 里的 Memory Configuration 为准，不内置芯片容量。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

__version__ = "1.0.0"

_SIZE_UNITS = {
    "": 1,
    "B": 1,
    "K": 1024,
    "KB": 1024,
    "KIB": 1024,
    "M": 1024 * 1024,
    "MB": 1024 * 1024,
    "MIB": 1024 * 1024,
    "G": 1024 ** 3,
    "GB": 1024 ** 3,
    "GIB": 1024 ** 3,
}


class MapError(Exception):
    """map 无法识别或数据不足；调用方应返回 2，而不是猜一个数字。"""


def human_size(n: int) -> str:
    n = int(n)
    if n >= 1024 * 1024:
        return "%.2f MiB" % (n / 1024.0 / 1024.0)
    if n >= 1024:
        return "%.1f KiB" % (n / 1024.0)
    return "%d B" % n


def parse_size(text: str) -> int:
    """把 256K / 1M / 64KiB / 0x40000 / 65536 统一成字节数。"""
    if text is None:
        return 0
    s = str(text).strip().replace("_", "")
    if not s:
        raise MapError("容量为空")
    if s.lower().startswith("0x"):
        try:
            return int(s, 16)
        except ValueError:
            raise MapError("容量不是合法十六进制：%s" % text)
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([A-Za-z]*)$", s)
    if not m:
        raise MapError("容量格式不认识：%s（例：256K / 1M / 65536）" % text)
    value = float(m.group(1))
    unit = m.group(2).upper()
    if unit not in _SIZE_UNITS:
        raise MapError("容量单位不认识：%s（可用 B/K/KB/KiB/M/MB/MiB）" % m.group(2))
    return int(round(value * _SIZE_UNITS[unit]))


def _hex(text: str) -> int:
    return int(text, 16)


def _is_gnu_loadable(name: str) -> bool:
    """GNU map 的顶层段里混有调试/元数据/占位段，不能计入固件体积。

    真实 Zephyr map 里 `.debug_info` 的地址是 0，会覆盖整个 `text`；
    如果先做“被包含段剔除”，真实段会被调试段吃掉，Flash 反而变成
    debug_info 的大小。ESP32 的 `.dram0.dummy` / `.ext_ram.dummy`
    则是占位段，不是实际代码/数据。
    """
    low = name.lower()
    if low == "dummy" or low.endswith(".dummy") or ".dummy." in low:
        return False
    prefixes = (
        ".debug", ".zdebug", ".stab", ".gdb_index", ".comment",
        ".arm.attributes", ".note", ".rel", ".rela", ".symtab",
        ".strtab", ".shstrtab", ".llvm", ".gnu.",
    )
    return not low.startswith(prefixes)


def _seg_contains(outer: dict, inner: dict) -> bool:
    oa = outer.get("addr")
    ia = inner.get("addr")
    osz = outer.get("size", 0)
    isz = inner.get("size", 0)
    return (oa is not None and ia is not None and osz > 0 and isz > 0
            and oa <= ia and ia + isz <= oa + osz
            and (oa != ia or osz != isz or outer["name"] != inner["name"]))


def _top_segments(segments: dict) -> list:
    """去掉被更大段完整包含的子段（如 .isr_vector 在 .text 内），避免重复计数。"""
    vals = [dict(v, name=k) for k, v in segments.items()
            if _is_gnu_loadable(k)]
    out = []
    for s in vals:
        if any(_seg_contains(o, s) for o in vals if o is not s):
            continue
        out.append(s)
    return sorted(out, key=lambda x: (x.get("addr") or 0, x["name"]))


def _infer_sizes(symbols: list, segments: dict) -> None:
    """GNU map 的符号行通常不带 size，用同段内下一符号地址差推断。

    边界：
      - 最后一个符号不推断（没有下一个，不能猜）
      - 同址多符号是别名，不推断
      - 跨段不推断（否则会把下一段首地址当年大小）
      - 推断值不得超过所属段大小
    """
    spans = []
    for nm, info in segments.items():
        a = info.get("addr")
        sz = info.get("size", 0)
        if a is not None and sz:
            spans.append((a, a + sz, nm))
    spans.sort()

    def seg_of(addr):
        for a, end, nm in spans:
            if a <= addr < end:
                return nm
        return None

    by_addr = {}
    for s in symbols:
        by_addr.setdefault(s["addr"], []).append(s)
    addrs = sorted(by_addr)
    for i, addr in enumerate(addrs):
        group = by_addr[addr]
        if len(group) > 1:
            continue
        if i + 1 >= len(addrs):
            continue
        nxt = addrs[i + 1]
        gap = nxt - addr
        if gap <= 0:
            continue
        sa, sn = seg_of(addr), seg_of(nxt)
        if spans and (sa is None or sa != sn):
            continue
        if spans:
            end = next((e for a, e, _ in spans if a <= addr < e), None)
            if end is not None and gap > (end - addr):
                continue
        s = group[0]
        if s.get("size", 0) == 0:
            s["size"] = gap
            s["inferred"] = True


def parse_gnu(text: str) -> dict:
    mem = []
    segments = {}
    symbols = []
    in_mem = False
    in_map = False

    region_re = re.compile(
        r"^\s*(\S+)\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s*(\S*)\s*$")
    # 段名通常以 . 开头，但 GNU map 里的 COMMON / heap / stack 可能不带点
    seg_re = re.compile(
        r"^\s*([A-Za-z_.][\w.$]*)\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)"
        r"(?:\s+load address\s+(0x[0-9a-fA-F]+))?\s*$")
    sym_re = re.compile(
        r"^\s*(0x[0-9a-fA-F]+)\s+(?:(0x[0-9a-fA-F]+)\s+)?([A-Za-z_$][\w.$]*)\s*$")

    for line in text.splitlines():
        if line.startswith("Memory Configuration"):
            in_mem = True
            continue
        if line.startswith("Linker script and memory map"):
            in_mem = False
            in_map = True
            continue
        if in_mem:
            m = region_re.match(line)
            if m and m.group(1) != "Name" and not m.group(1).startswith("*"):
                name, origin, length, attrs = m.group(1), _hex(m.group(2)), _hex(m.group(3)), m.group(4)
                low = (name + " " + attrs).lower()
                if "x" in attrs.lower() and "w" not in attrs.lower():
                    kind = "flash"
                elif "w" in attrs.lower() or "ram" in low:
                    kind = "ram"
                elif "flash" in low or "rom" in low:
                    kind = "flash"
                else:
                    kind = "unknown"
                mem.append({"name": name, "origin": origin, "length": length,
                            "attrs": attrs, "kind": kind})
            continue
        if not in_map:
            continue

        m = seg_re.match(line)
        if m:
            name, addr, size = m.group(1), _hex(m.group(2)), _hex(m.group(3))
            lma = _hex(m.group(4)) if m.group(4) else None
            old = segments.get(name)
            # 同名汇总行只应出现一次；若重复，取更大的 size，避免输入段行干扰
            if old is None or size > old["size"]:
                segments[name] = {"addr": addr, "size": size, "lma": lma}
            continue

        m = sym_re.match(line)
        if m:
            addr = _hex(m.group(1))
            size = _hex(m.group(2)) if m.group(2) else 0
            name = m.group(3)
            if name.startswith(".") or name in ("fill", "BYTE", "LONG", "PROVIDE", "ALIGN"):
                continue
            symbols.append({"name": name, "addr": addr, "size": size})

    # 调试/元数据/占位段不参与体积和符号推断；否则 .debug_info 的 0 地址
    # 会覆盖真实 text 段，符号也会被误归到调试段。
    segments = {k: v for k, v in segments.items() if _is_gnu_loadable(k)}
    _infer_sizes(symbols, segments)
    return {"format": "gnu", "memory_regions": mem, "segments": segments,
            "symbols": symbols}


def parse_keil(text: str) -> dict:
    symbols = []
    segments = {}
    in_sym = False

    # Keil/ARMCC 的 Image Symbol Table 行；大小是十进制，不是十六进制。
    sym_re = re.compile(
        r"^\s*(\S+)\s+(0x[0-9a-fA-F]{8})\s+"
        r"(?:Thumb Code|ARM Code|Code|Data|Zero|Section)\s+(\d+)\s+\S+\s*$")
    total_re = re.compile(
        r"^\s*Total\s+(RO|RW|ROM|ZI)\s+Size\s*(?:\([^)]*\))?\s+([\d,]+)")

    for line in text.splitlines():
        if "Image Symbol Table" in line:
            in_sym = True
            continue
        if in_sym and line.startswith("Memory Map of the image"):
            in_sym = False
        if in_sym:
            m = sym_re.match(line)
            if m:
                name = m.group(1)
                if name.startswith("."):
                    continue
                symbols.append({"name": name, "addr": _hex(m.group(2)),
                                "size": int(m.group(3))})
        m = total_re.match(line)
        if m:
            key = "Total_%s" % m.group(1)
            segments[key] = {"addr": None, "size": int(m.group(2).replace(",", ""))}

    return {"format": "keil", "memory_regions": [], "segments": segments,
            "symbols": symbols}


def parse_iar(text: str) -> dict:
    symbols = []
    segments = {}
    in_entry = False
    entry_data_seen = False
    pending_name = None

    sym_re = re.compile(
        r"^\s*(\S+)\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+\S+")
    # IAR 会把长符号名折到下一行，地址/大小/类型从行首缩进开始：
    #   ADC_ExternalTrigInjectedConvConfig
    #                         0x08005a77     0xe  Code  Gb  ...
    cont_re = re.compile(
        r"^\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+\S+")
    name_only_re = re.compile(r"^(\S.*?)\s*$")
    # IAR 真实输出带千位空格，如 "7 566 bytes of readonly code memory"。
    total_re = re.compile(
        r"^\s*((?:\d[ \d]*\d|\d))\s+bytes\s+of\s+(readonly|readwrite)\s+(\S+)")

    for line in text.splitlines():
        if "ENTRY LIST" in line:
            in_entry = True
            entry_data_seen = False
            pending_name = None
            continue
        if in_entry and line.strip().startswith("***"):
            # IAR 在 *** ENTRY LIST 后紧跟一行 *** 作为分隔；只有已经
            # 读到符号行后，*** 才表示 ENTRY LIST 结束。
            if entry_data_seen:
                in_entry = False
                pending_name = None
            continue
        if in_entry:
            m = sym_re.match(line)
            if m:
                name = m.group(1)
                if not name.startswith("."):
                    symbols.append({"name": name, "addr": _hex(m.group(2)),
                                    "size": _hex(m.group(3))})
                pending_name = None
                entry_data_seen = True
            else:
                c = cont_re.match(line)
                if c and pending_name:
                    name = pending_name
                    if not name.startswith("."):
                        symbols.append({"name": name, "addr": _hex(c.group(1)),
                                        "size": _hex(c.group(2))})
                    pending_name = None
                    entry_data_seen = True
                elif line and not line[0].isspace() and not line.startswith(("Entry", "-----")):
                    pending_name = name_only_re.match(line).group(1)
        m = total_re.match(line)
        if m:
            key = "%s_%s" % (m.group(2), m.group(3))
            segments[key] = {"addr": None,
                             "size": int(m.group(1).replace(" ", ""))}

    return {"format": "iar", "memory_regions": [], "segments": segments,
            "symbols": symbols}


def sniff_format(text: str):
    # 不要只看文件头：真实 Keil map 的 Image Symbol Table 常在几十 KB
    # 的 Section Cross References 之后，只扫 head 会误判成未知格式。
    if ("Image Symbol Table" in text or "Image component sizes" in text
            or "Component: ARM Compiler" in text or "Tool: armlink" in text):
        return "keil"
    if "ENTRY LIST" in text or "*** MODULE SUMMARY" in text:
        return "iar"
    if "Linker script and memory map" in text or "Memory Configuration" in text:
        return "gnu"
    return None


def _limits(parsed: dict, flash_arg, ram_arg):
    flash_limit = parse_size(flash_arg) if flash_arg else 0
    ram_limit = parse_size(ram_arg) if ram_arg else 0
    for r in parsed.get("memory_regions", []):
        if r["kind"] == "flash" and not flash_limit:
            flash_limit = r["length"]
        elif r["kind"] == "ram" and not ram_limit:
            ram_limit = r["length"]
    return flash_limit, ram_limit


def _usage(used: int, limit: int):
    if not limit:
        return {"used": used, "limit": 0, "percent": None, "status": "unknown"}
    pct = used / float(limit) * 100.0
    status = "FAIL" if used > limit else ("WARN" if pct >= 90.0 else "PASS")
    return {"used": used, "limit": limit, "percent": round(pct, 2), "status": status}


def _derive_totals(parsed: dict):
    fmt = parsed["format"]
    segs = parsed["segments"]
    if fmt == "keil":
        ro = segs.get("Total_RO", {}).get("size", 0)
        rw = segs.get("Total_RW", {}).get("size", 0)
        zi = segs.get("Total_ZI", {}).get("size", 0)
        rom = segs.get("Total_ROM", {}).get("size", 0)
        flash = rom or (ro + rw)
        # ARMCC 的 Total RW 已经是 "RW Data + ZI Data" 的总和；
        # 再叠加 Total ZI 会把 ZI 算两遍。只有缺 Total RW 时才用 ZI。
        ram = rw or zi
        basis = "Keil: Flash = Total ROM（缺省 RO+RW），RAM = Total RW（已含 ZI；缺省用 Total ZI）"
        return flash, ram, basis

    if fmt == "iar":
        code = segs.get("readonly_code", {}).get("size", 0)
        rodata = segs.get("readonly_data", {}).get("size", 0)
        rwdata = segs.get("readwrite_data", {}).get("size", 0)
        zero = segs.get("readwrite_zero", {}).get("size", 0)
        flash = code + rodata + rwdata
        ram = rwdata + zero
        basis = "IAR: Flash = readonly code + readonly data + readwrite data，RAM = readwrite data（有独立 zero 行再叠加）"
        return flash, ram, basis

    # GNU：按顶层段的地址/装载地址归类，.data 同时计入 Flash（装载）和 RAM（运行）
    top = _top_segments(segs)
    regions = parsed.get("memory_regions", [])

    def region_kind(addr):
        for r in regions:
            if r["origin"] <= addr < r["origin"] + r["length"]:
                return r["kind"]
        return None

    flash_names = {".text", ".rodata", ".data", ".isr_vector", ".init", ".fini"}
    ram_names = {".data", ".bss", ".heap", ".stack", "COMMON", ".noinit"}
    flash = ram = 0
    for s in top:
        nm = s["name"]
        addr = s.get("addr") or 0
        lma = s.get("lma")
        size = s.get("size", 0)
        k_addr = region_kind(addr)
        k_lma = region_kind(lma) if lma is not None else None
        if (k_addr == "flash" or nm in flash_names
                or (k_lma == "flash") or (lma is not None and k_lma is None and nm == ".data")):
            flash += size
        if k_addr == "ram" or nm in ram_names or (k_addr is None and nm in ram_names):
            ram += size
    basis = "GNU: 顶层段；.data 计入 Flash（装载）和 RAM（运行），.bss/heap/stack 计入 RAM"
    return flash, ram, basis


def parse_text(text: str, name: str = "<memory>", top_n: int = 15,
               flash_arg=None, ram_arg=None) -> dict:
    if not text.strip():
        raise MapError("文件是空的：%s" % name)
    fmt = sniff_format(text)
    if fmt is None:
        raise MapError("认不出这个 .map 的格式（支持 GNU ld / Keil / IAR）；"
                       "没有猜，避免给出错误的体积结论。")
    parsed = {"gnu": parse_gnu, "keil": parse_keil, "iar": parse_iar}[fmt](text)
    if not parsed["segments"] and not parsed["symbols"]:
        raise MapError("识别为 %s 格式，但没有解析出段或符号；可能是裁剪过的 map。" % fmt.upper())

    flash_used, ram_used, basis = _derive_totals(parsed)
    flash_limit, ram_limit = _limits(parsed, flash_arg, ram_arg)
    flash = _usage(flash_used, flash_limit)
    ram = _usage(ram_used, ram_limit)

    symbols = sorted(parsed["symbols"], key=lambda s: (-s.get("size", 0), s["name"]))
    top = symbols[:max(0, top_n)]
    sections = []
    for s in _top_segments(parsed["segments"]):
        sections.append({"name": s["name"], "addr": s.get("addr"),
                         "lma": s.get("lma"), "size": s.get("size", 0)})

    warnings = []
    notes = []
    if flash["status"] == "FAIL":
        warnings.append("Flash 超限：%d > %d 字节" % (flash_used, flash_limit))
    elif flash["status"] == "WARN":
        warnings.append("Flash 已用 %.1f%%，余量不足 10%%" % flash["percent"])
    if ram["status"] == "FAIL":
        warnings.append("RAM 超限：%d > %d 字节" % (ram_used, ram_limit))
    elif ram["status"] == "WARN":
        warnings.append("RAM 已用 %.1f%%，余量不足 10%%" % ram["percent"])
    if any(s.get("inferred") for s in symbols):
        notes.append("GNU 符号 size 为 0，带 * 的 Top 符号大小由同段相邻地址差推断，不是链接器给的精确值")
    if not any(s["name"].lower() in (".stack", ".heap", "stack", "heap") for s in sections):
        notes.append("map 未给出独立的 .stack/.heap 段；栈/堆实际余量需查链接脚本与启动文件，不能从 map 反推栈深")
    if not flash_limit or not ram_limit:
        notes.append("未给 --flash/--ram 且 map 无 Memory Configuration：只报占用，不判断超限")

    return {
        "tool": "embedded-firmware-size",
        "version": __version__,
        "file": name,
        "format": fmt,
        "memory_regions": parsed["memory_regions"],
        "sections": sections,
        "top_symbols": [{"name": s["name"], "addr": s["addr"], "size": s.get("size", 0),
                         "inferred": bool(s.get("inferred"))} for s in top],
        "flash": flash,
        "ram": ram,
        "basis": basis,
        "warnings": warnings,
        "notes": notes,
    }


def render_text(report: dict) -> str:
    fmt_name = {"gnu": "GNU ld", "keil": "Keil/ARMCC", "iar": "IAR"}.get(report["format"], report["format"])
    lines = ["%s（格式：%s）" % (report["file"], fmt_name), ""]

    if report["memory_regions"]:
        lines.append("内存区域：")
        for r in report["memory_regions"]:
            lines.append("  %-10s 0x%08X  %s  [%s]"
                         % (r["name"], r["origin"], human_size(r["length"]), r["kind"]))
        lines.append("")

    for key, label in (("flash", "Flash"), ("ram", "RAM")):
        u = report[key]
        if u["limit"]:
            lines.append("%s 占用：%s / %s = %.2f%%（%s，余量 %s）"
                         % (label, human_size(u["used"]), human_size(u["limit"]),
                            u["percent"], u["status"],
                            human_size(max(0, u["limit"] - u["used"]))))
        else:
            lines.append("%s 占用：%s（未给容量，不判超限）" % (label, human_size(u["used"])))
    lines.append("口径：%s" % report["basis"])
    lines.append("")

    if report["sections"]:
        lines.append("段占用（顶层段）：")
        for s in report["sections"]:
            addr = "0x%08X" % s["addr"] if s["addr"] is not None else "-"
            lma = ("  LMA 0x%08X" % s["lma"]) if s.get("lma") is not None else ""
            lines.append("  %-14s %s  %s%s" % (s["name"], addr, human_size(s["size"]), lma))
        lines.append("")

    if report["top_symbols"]:
        lines.append("Top %d 符号（按大小）：" % len(report["top_symbols"]))
        for i, s in enumerate(report["top_symbols"], 1):
            mark = " *推断" if s["inferred"] else ""
            lines.append("  %2d. %-36s %10s%s" % (i, s["name"], human_size(s["size"]), mark))
        lines.append("")

    for w in report["warnings"]:
        lines.append("WARN：%s" % w)
    for n in report["notes"]:
        lines.append("注意：%s" % n)
    if not report["warnings"]:
        lines.append("结论：未发现容量超限（栈/堆仍需按链接脚本与实测确认）。")
    return "\n".join(lines)


# ----------------------------- demo ---------------------------------

_DEMO_GNU = """
Memory Configuration

Name             Origin             Length             Attributes
FLASH            0x08000000         0x00010000         xr
RAM              0x20000000         0x00004000         xrw

Linker script and memory map

.text           0x08000000     0x1000
                0x08000000                main
                0x08000040                big_buf
.rodata         0x08001000      0x200
.data           0x20000000      0x100 load address 0x08001200
.bss            0x20000100      0x300
                0x20000100                raw_buf
"""

_DEMO_KEIL = """
Image Symbol Table
    main                            0x08000000   Thumb Code   256  main.o(.text)
    raw_buf                         0x20000000   Data         512  main.o(.bss)

Total RO  Size (Code + RO Data)                 4096 ( 4.00kB)
Total RW  Size (RW Data + ZI Data)              1024 ( 1.00kB)
Total ROM Size (Code + RO Data + RW Data)       4352 ( 4.25kB)
"""

_DEMO_IAR = """
ENTRY LIST
    main                    0x08000000   0x100  Code  Gb  main.o [1]
    raw_buf                 0x20000000   0x200  Data  Gb  main.o [1]

*** MODULE SUMMARY
    4096 bytes of readonly code memory
     512 bytes of readonly data memory
     256 bytes of readwrite data memory
    1024 bytes of readwrite zero
"""


def demo() -> int:
    cases = [
        ("GNU", _DEMO_GNU, "gnu", 0x1300, 0x400),
        ("Keil", _DEMO_KEIL, "keil", 4352, 1024),
        ("IAR", _DEMO_IAR, "iar", 4864, 1280),
    ]
    failed = []
    for label, text, fmt, flash, ram in cases:
        try:
            r = parse_text(text, label)
        except MapError as exc:
            print("%-5s parse error: %s" % (label, exc))
            failed.append(label)
            continue
        ok = (r["format"] == fmt and r["flash"]["used"] == flash and r["ram"]["used"] == ram)
        if not ok:
            failed.append(label)
        print("%-5s format=%-4s flash=%-5d ram=%-5d expect=%d/%d %s"
              % (label, r["format"], r["flash"]["used"], r["ram"]["used"],
                 flash, ram, "PASS" if ok else "FAIL"))
    if failed:
        print("自检失败：%s" % ", ".join(failed))
        return 1
    print("自检通过：GNU/Keil/IAR 三类 map 的段占用口径全部命中。")
    return 0


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        prog="firmware_size.py",
        description="嵌入式固件体积 / map 分析（GNU ld、Keil、IAR），只读文本、离线。",
        epilog="""示例:
  python firmware_size.py analyze firmware.map --flash 256K --ram 64K
  python firmware_size.py analyze firmware.map --top 20 --json
  python firmware_size.py demo
""",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("analyze", help="分析一个 .map 文件")
    p.add_argument("map", help="GNU ld / Keil / IAR 生成的 .map 路径")
    p.add_argument("--top", type=int, default=15, help="列出最大的前 N 个符号（默认 15）")
    p.add_argument("--flash", help="Flash 容量，如 256K / 1M / 65536（覆盖 map 内存区域）")
    p.add_argument("--ram", help="RAM 容量，如 64K / 128K / 65536（覆盖 map 内存区域）")
    p.add_argument("--json", action="store_true", help="输出 JSON")

    sub.add_parser("demo", help="用内置 GNU/Keil/IAR 样例自检")

    args = parser.parse_args(argv)
    if args.cmd is None:
        parser.print_help()
        return 0
    if args.cmd == "demo":
        return demo()

    try:
        path = args.map
        if not os.path.isfile(path):
            raise MapError("文件不存在：%s" % path)
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        report = parse_text(text, os.path.basename(path), args.top, args.flash, args.ram)
    except MapError as exc:
        print("E_MAP：%s" % exc)
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_text(report))
    bad = report["flash"]["status"] == "FAIL" or report["ram"]["status"] == "FAIL"
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
