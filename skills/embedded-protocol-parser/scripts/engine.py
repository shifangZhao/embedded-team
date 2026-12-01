#!/usr/bin/env python3
"""嵌入式报文解析引擎：从 mcu-debug-mcp v4.5.4 core.py 原样抽取（S2 同源，不改逻辑）。

覆盖：通用二进制帧切帧（frame_parse）/ NMEA 0183（nmea_parse）/
Modbus RTU（modbus_parse + modbus_crc）/ 错误码 6 表查询（error_code_lookup）。
与 MCP 版对拍一致是验收判据；引擎升级跟随 mcu-debug-mcp 上游。

抽函数清单（core.py 行号）：
  _parse_hex_bytes(1342) _crc16_modbus(1225) modbus_crc(1237) modbus_parse(1719)
  nmea_parse(1376) 及 _nmea_*(1355/1368) frame_parse(1486)
  error_code_lookup(1620) errcode_table_get(1699)
"""

from __future__ import annotations

import json
import os
import re

__version__ = "1.0.0"

HERE = os.path.dirname(os.path.abspath(__file__))
ECODE_DIR = os.path.join(os.path.dirname(HERE), "assets", "error_codes")

# ===== 以下函数自 mcu-debug-mcp core.py 原样抽取（S2 同源）=====

def _crc16_modbus(buf):
    crc = 0xFFFF
    for b in buf:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def modbus_crc(hex_frame, check=False):
    clean = hex_frame.replace(" ", "").replace("\n", "")
    if len(clean) < 4 or len(clean) % 2 != 0:
        return "HEX 格式不对：需要偶数个十六进制字符，如 \"010300000002\""
    try:
        data = bytes.fromhex(clean)
    except ValueError:
        return "HEX 解析失败：包含非十六进制字符。"
    if check and len(data) < 3:
        return "校验模式需要完整帧（数据+CRC，至少 3 字节）。"

    if check:
        body, recv = data[:-2], data[-2:]
        calc = _crc16_modbus(body)
        ok = (recv[0] == (calc & 0xFF)) and (recv[1] == ((calc >> 8) & 0xFF))
        return ("帧 %s：%s（帧内 CRC=%02X %02X，计算 CRC=%02X %02X，低字节在前）"
                % (clean, "CRC 校验通过" if ok else "CRC 不匹配！数据或 CRC 抄错",
                   recv[0], recv[1], calc & 0xFF, (calc >> 8) & 0xFF))
    calc = _crc16_modbus(data)
    return ("数据 %s 的 CRC16-Modbus = %02X %02X（低字节在前；完整帧 = %s %02X %02X）"
            % (clean, calc & 0xFF, (calc >> 8) & 0xFF, clean, calc & 0xFF, (calc >> 8) & 0xFF))


# Modbus 异常码表：优先读 knowledge/error_codes/modbus_exception.json（外置可贡献），
# 缺文件时用内置 fallback（Modbus Application Protocol Specification V1.1b3 第 7 章）。
# ★ 文案必须与 knowledge/error_codes/modbus_exception.json **逐字一致**
#   （fallback 是"知识库文件缺失时保底"，若两处释义不同，就会出现
#    "文件在时一套说法、文件丢了另一套说法"的静默脱节）。
#   一致性由 tests/audit_constants.py 机器校验，改这里不改知识库会直接红。
_MODBUS_EXC_FALLBACK = {
    "1": ("非法功能（Illegal Function）", "从机不支持该功能码——查从机型号支持的指令集"),
    "2": ("非法数据地址（Illegal Data Address）", "寄存器地址超范围——对照从机寄存器表，注意 40001 与 0x0000 的偏移约定"),
    "3": ("非法数据值（Illegal Data Value）", "写入值超范围/寄存器数量为 0——查寄存器表的有效值域"),
    "4": ("从站设备故障（Slave Device Failure）", "从机内部执行出错——看从机状态/重试/复位"),
    "5": ("确认（Acknowledge）：请求已受理，处理中", "长耗时操作（如写 EEPROM），稍后轮询"),
    "6": ("从站设备忙（Slave Device Busy）", "从机在处理前一请求——加间隔重发"),
}

def _load_code_table(fname, prefix, fallback):
    """从本 skill assets/error_codes/<fname>.json 加载码表 → {code: "prefix%code = meaning：hint"}

    与 mcu-debug-mcp analyzer._load_code_table 同构（S2）；路径改为本 skill
    assets/error_codes/（与 knowledge/error_codes/ 同一份内容）。
    """
    def _fmt(k, meaning, hint):
        s = "%s = %s" % (prefix % k, meaning)
        if hint:
            s += "：" + hint
        return s
    try:
        path = os.path.join(ECODE_DIR, fname)
        if not os.path.exists(path):
            raise IOError("知识库未找到：assets/error_codes/%s" % fname)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        out = {}
        for k, v in (data.get("entries") or {}).items():
            out[k] = _fmt(k, v.get("meaning", ""), v.get("hint"))
        return out or {k: _fmt(k, m, "") for k, m in fallback.items()}
    except Exception:
        return {k: _fmt(k, m, "") for k, m in fallback.items()}


_MODBUS_EXC = _load_code_table(
    "modbus_exception.json", "Modbus 异常码 %s", _MODBUS_EXC_FALLBACK)

# 标准功能码全表：只列 01-06/15-16 时，标准码 7（读异常状态）等会被说成
# "非标准或请求帧"——那本身也是一种假答案，所以把串行链路常见功能码补齐。
_MODBUS_FC_NAMES = {
    1: "读线圈", 2: "读离散输入", 3: "读保持寄存器", 4: "读输入寄存器",
    5: "写单线圈", 6: "写单个寄存器", 7: "读异常状态", 8: "诊断",
    11: "取通讯事件计数器", 12: "取通讯事件日志",
    15: "写多线圈", 16: "写多个寄存器", 17: "报告从站 ID",
    20: "读文件记录", 21: "写文件记录", 22: "屏蔽写寄存器",
    23: "读/写多寄存器", 24: "读 FIFO 队列", 43: "读设备标识",
}


# ---------------- 错误码查询表（assets/error_codes/*.json 的统一入口）----------------

def _errcode_tables():
    """扫描本 skill 的 error_codes/*.json → {表名: 路径}。

    独立 skill 版：只读本 skill assets/error_codes/（与 mcu-debug-mcp
    knowledge/error_codes/ 同一份内容，S2 同源复制）。
    """
    if not os.path.isdir(ECODE_DIR):
        return {}
    return {name[:-5]: os.path.join(ECODE_DIR, name)
            for name in sorted(os.listdir(ECODE_DIR))
            if name.endswith(".json")}


def _resolve_errcode_table(table):
    """把用户给的表名解析成真实表名 → (key, tables, err)。

    命中：key 是真表名、err 为 None；未命中：key 为 None、err 是可直接
    返回给用户的说明；table 为空：key/err 都是 None（由调用方决定怎么说）。

    ★ 这是**唯一**的表名解析口径——error_code_lookup（问答式）与
      errcode_table_get（整表浏览，供 mcu://errcode/{table} 资源用）共用。
      同一件事写两套是本项目栽过的坑（serial_list 的 VID:PID 两张表脱节）。
    """
    tables = _errcode_tables()
    key = (table or "").strip().lower()
    if not key:
        return None, tables, None
    if key in tables:
        return key, tables, None
    cand = [t for t in tables if t.startswith(key) or key in t]
    if len(cand) == 1:
        return cand[0], tables, None
    return None, tables, ("没有名为 %r 的错误码表。可用：%s"
                          % (table, "、".join(sorted(tables))))


# ---------------------------------------------------------------


# 通用帧解析（G08）：NMEA 与自定义二进制
#
# 为什么单开一块：Modbus 有 modbus_parse，NMEA 有固定字段语义，而**自定义二进制帧**
# 才是嵌入式里最常见的一类（各家一套「帧头 + 长度 + 校验」）。没有通用入口时，
# 用户只能肉眼数字节。这里把「切帧 + 校验」做掉，并且切不出来要**明说**——
# 静默丢数据正是这类工具最容易犯、也最难发现的错。
# ---------------------------------------------------------------

#: NMEA talker ID → 星座/系统名（同一语句由不同系统发出时只差这两位）
_NMEA_TALKERS = {
    "GP": "GPS", "GL": "GLONASS", "GA": "Galileo", "GB": "BeiDou",
    "BD": "BeiDou", "GQ": "QZSS", "GN": "多系统组合",
}


def _parse_hex_bytes(text, what="数据"):
    """把 "AA 55 0D 0A" / "0xAA55" / "AA-55" 这类文本转成 bytes；失败给可读原因。"""
    s = re.sub(r"[\s,:;_\-]", "", str(text or "").lower()).replace("0x", "")
    if not s:
        raise ValueError("没有%s（空）。示例：\"AA 55 04 01 02 03\"。" % what)
    if len(s) % 2:
        raise ValueError("%s的十六进制字符数是奇数（%d）——多半少抄/多抄了一位。"
                         % (what, len(s)))
    if not re.fullmatch(r"[0-9a-f]+", s):
        raise ValueError("%s含非十六进制字符：%r" % (what, str(text)[:40]))
    return bytes.fromhex(s)


def _nmea_deg(dm, hemi):
    """NMEA 的 ddmm.mmmm + 半球字母 → 十进制度数。"""
    try:
        v = float(dm)
    except (TypeError, ValueError):
        return None
    deg = int(v // 100)
    dec = deg + (v - deg * 100) / 60.0
    if hemi in ("S", "W"):
        dec = -dec
    return dec


def _nmea_xor(body):
    """NMEA 校验：``$`` 与 ``*`` 之间所有字符的 XOR。"""
    c = 0
    for ch in body:
        c ^= ord(ch)
    return c


def nmea_parse(text):
    """解析 NMEA 0183 语句（GPS / 北斗模块最常见的输出格式）。

    支持 GGA / RMC / GSA / GSV / VTG / GLL，逐句给**人话解读**：UTC 时间、
    经纬度（原始度分 + 十进制度）、定位质量、卫星数、HDOP、速度、日期。

    ★ 每句都验 XOR 校验和；校验不过会明说「这句不可信」——不会把错帧当对的解。
    ★ 非 NMEA 的行会被单独指出并跳过，不当成数据。
    """
    lines = [l.strip() for l in str(text or "").splitlines()]
    lines = [l for l in lines if l]
    if not lines:
        return ('没有输入。贴一段 GPS 输出，例如：'
                '$GNGGA,012345.00,3112.3456,N,12122.3456,E,1,08,0.9,12.3,M,...*hh')

    out, sentences, bad = [], 0, 0
    for raw in lines:
        if not raw.startswith(("$", "!")):
            out.append("· 跳过（不是 NMEA 语句，应以 $ 或 ! 开头）：%s" % raw[:60])
            continue
        sentences += 1
        body, star, ck = raw.partition("*")
        ck_txt = "（无 *hh 校验段，无法校验）"
        if star:
            want = _nmea_xor(body[1:])
            try:
                got = int((ck or "")[:2], 16)
            except ValueError:
                got = None
            if got == want:
                ck_txt = "✓ 校验通过"
            else:
                bad += 1
                ck_txt = ("✗ 校验不通过（帧内 %s，应为 %02X）——这句数据不可信"
                          % ((ck or "")[:2] or "??", want))
        tag = body[1:]
        parts = tag.split(",")
        head = parts[0]
        talker, stype = (head[:2], head[2:]) if len(head) >= 5 else ("", head)
        f = parts[1:]
        sysname = _NMEA_TALKERS.get(talker, talker or "?")

        def g(i):
            return f[i] if i < len(f) else ""

        desc = []
        if stype == "GGA":
            lat, lon = _nmea_deg(g(1), g(2)), _nmea_deg(g(3), g(4))
            q = {"0": "无效定位", "1": "单点定位(GPS)", "2": "差分定位(DGPS)",
                 "3": "PPS", "4": "RTK 固定解", "5": "RTK 浮点解",
                 "6": "估计值"}.get(g(5), g(5))
            desc.append("时间 %s UTC" % g(0))
            desc.append("纬度 %s %s / 经度 %s %s" % (g(1), g(2), g(3), g(4)))
            if lat is not None and lon is not None:
                desc.append("十进制度 %.6f, %.6f" % (lat, lon))
            desc.append("定位质量 %s" % q)
            desc.append("卫星数 %s / HDOP %s（越小越好）" % (g(6), g(7)))
            desc.append("海拔 %s m" % g(8))
        elif stype == "RMC":
            st = {"A": "有效定位", "V": "无效定位"}.get(g(1), g(1))
            lat, lon = _nmea_deg(g(2), g(3)), _nmea_deg(g(4), g(5))
            desc.append("时间 %s UTC / 日期 %s" % (g(0), g(8)))
            desc.append("状态 %s" % st)
            desc.append("纬度 %s %s / 经度 %s %s" % (g(2), g(3), g(4), g(5)))
            if lat is not None and lon is not None:
                desc.append("十进制度 %.6f, %.6f" % (lat, lon))
            try:
                kn = float(g(6))
                desc.append("地面速度 %.2f 节 = %.2f km/h" % (kn, kn * 1.852))
            except ValueError:
                pass
            desc.append("航向 %s°" % g(7))
        elif stype == "GSA":
            fix = {"1": "未定位", "2": "2D 定位", "3": "3D 定位"}.get(g(1), g(1))
            svs = [x for x in f[2:14] if x]
            desc.append("模式 %s（A=自动/M=手动）" % g(0))
            desc.append("定位类型 %s" % fix)
            desc.append("参与解算卫星 %s（%d 颗）" % ("/".join(svs) or "无", len(svs)))
            desc.append("PDOP %s / HDOP %s / VDOP %s" % (g(14), g(15), g(16)))
        elif stype == "GSV":
            desc.append("第 %s/%s 句，共见 %s 颗星" % (g(1), g(0), g(2)))
            for i in range(0, 16, 4):
                sv = g(3 + i)
                if sv:
                    desc.append("  卫星 %s：仰角 %s° 方位 %s° 信噪比 %s dBHz"
                                % (sv, g(4 + i) or "-", g(5 + i) or "-", g(6 + i) or "-"))
        elif stype == "VTG":
            desc.append("对地航向 %s°（真北）" % g(0))
            desc.append("对地速度 %s 节 / %s km/h" % (g(4), g(6)))
        elif stype == "GLL":
            lat, lon = _nmea_deg(g(0), g(1)), _nmea_deg(g(2), g(3))
            desc.append("纬度 %s %s / 经度 %s %s" % (g(0), g(1), g(2), g(3)))
            if lat is not None and lon is not None:
                desc.append("十进制度 %.6f, %.6f" % (lat, lon))
            desc.append("时间 %s UTC / 状态 %s"
                        % (g(4), "有效" if g(5) == "A" else (g(5) or "-")))
        else:
            desc.append("未内置解读的语句类型（原样保留字段，共 %d 个）" % len(f))
            if f:
                desc.append("  " + ",".join(f[:12]))
        out.append("$%s（%s · %s）%s" % (head, sysname, stype or "?", ck_txt))
        out.extend("    " + d for d in desc)

    head_line = "共 %d 条 NMEA 语句" % sentences
    if bad:
        head_line += "，其中 %d 条校验不通过（★ 这些句子的数据不可信，别拿去算位置）" % bad
    out.insert(0, head_line)
    return "\n".join(out)


def frame_parse(data_hex, header="", length_offset=None, length_size=1,
                endian="big", checksum="none", length_includes_header=False,
                max_frames=200):
    """通用二进制帧解析：按「帧头 + 长度字段」切帧，可选逐帧校验（G08）。

    参数（都有明确默认，能少填就少填）：

        data_hex               形如 ``"AA 55 04 01 02 03 04"``
        header                 帧头字节（如 ``"AA55"``）；不给则必须给 length_offset
        length_offset          长度字段相对**帧首**的偏移
        length_size            长度字段字节数（默认 1）
        endian                 ``"big"``（默认）或 ``"little"``
        length_includes_header 长度字段的值是否含「头 + 长度字段本身」
                               （默认 False：值 = 载荷长度）
        checksum               ``"none"``（默认）/ ``"sum8"``（帧末 1 字节，前 n-1 字节
                               和取低 8 位）/ ``"crc16_modbus"``（帧末 2 字节低字节在前）
        max_frames             最多切多少帧（默认 200，上限 2000）；给 0 或 None 取默认

    ★ 判据：切不出来（帧头找不到 / 长度字段越界 / 帧被截断）会**逐条报出来**，
      并附上剩余字节——**绝不静默丢**。这类工具最危险的错就是把数据悄悄吞掉。
    """
    try:
        raw = _parse_hex_bytes(data_hex)
    except ValueError as e:
        return str(e)
    try:
        hdr = _parse_hex_bytes(header, "帧头") if header else b""
    except ValueError as e:
        return str(e)
    if not hdr and length_offset is None:
        return ("需要至少一个切帧依据：header=\"AA55\" 或 length_offset=<长度字段偏移>。\n"
                "都不给时无法确定帧边界。当前共 %d 字节：%s%s"
                % (len(raw), raw[:16].hex(" ").upper(),
                   " …" if len(raw) > 16 else ""))
    endian = "little" if str(endian).lower().startswith("l") else "big"
    ck = (checksum or "none").lower()
    if ck not in ("none", "sum8", "crc16_modbus"):
        # 不认识的校验方式不能当没写（写错名字会被静默忽略，然后用户以为校验过了）
        return ("checksum 只支持 \"none\" / \"sum8\" / \"crc16_modbus\"，"
                "收到的是 %r。\n改对再试——写错名字时如果装作没看见，"
                "你会以为「校验通过」，其实根本没校验。" % checksum)
    #: 帧尾校验字节数（长度字段一般不含它，但它确实占帧内字节）
    ck_len = {"none": 0, "sum8": 1, "crc16_modbus": 2}[ck]
    try:
        lo = int(length_offset) if length_offset is not None else None
        lsz = max(1, min(int(length_size), 4))
    except (TypeError, ValueError):
        return "length_offset / length_size 必须是整数。"

    frames, issues = [], []
    pos, guard, n = 0, 0, len(raw)
    while pos < n and guard < max(1, min(int(max_frames or 200), 2000)):
        guard += 1
        if hdr:
            i = raw.find(hdr, pos)
            if i < 0:
                issues.append("偏移 %d 起（剩余 %d 字节）找不到帧头——这 %d 字节未解析。"
                              % (pos, n - pos, n - pos))
                break
            if i > pos:
                issues.append("偏移 %d 起跳过 %d 字节垃圾数据（到下一个帧头）。"
                              % (pos, i - pos))
            pos = i
        body, plen = b"", 0
        if lo is not None:
            lp = pos + lo
            if lp + lsz > n:
                issues.append("偏移 %d 的长度字段越界（数据只剩 %d 字节）——停止。"
                              % (pos, n - pos))
                break
            val = int.from_bytes(raw[lp:lp + lsz], endian)
            # 长度字段通常只数到「数据」为止——末尾校验字节不算在内（Modbus 就是这样）。
            # 所以总帧长 = 长度字段推出的边界 + 校验字节数，否则会把 CRC 切掉。
            core_end = val if length_includes_header else (lo + lsz + val)
            flen = core_end + ck_len
            if flen <= 0 or pos + flen > n:
                issues.append("偏移 %d 按长度字段算出帧长 %d（含 %d 字节校验），"
                              "但剩余只有 %d 字节——帧被截断。"
                              % (pos, flen, ck_len, n - pos))
                frames.append({"offset": pos, "len": n - pos, "truncated": True,
                               "hex": raw[pos:].hex(" ").upper()})
                break
            body = raw[pos:pos + flen]
            # 帧长 = 头 + 长度字段 + 载荷 + 校验字节，故载荷长度要扣掉后两者
            plen = flen - lo - lsz - ck_len
        else:
            nxt = raw.find(hdr, pos + len(hdr))
            flen = (nxt - pos) if nxt > 0 else (n - pos)
            body = raw[pos:pos + flen]
            plen = max(0, flen - len(hdr) - ck_len)

        ck_txt = ""
        if ck == "sum8" and len(body) >= 2:
            calc = sum(body[:-1]) & 0xFF
            ck_txt = "｜sum8 %s（帧内 %02X / 计算 %02X）" % (
                "✓" if calc == body[-1] else "✗ 不匹配", body[-1], calc)
        elif ck == "crc16_modbus" and len(body) >= 3:
            calc = _crc16_modbus(body[:-2])
            got = body[-2] | (body[-1] << 8)
            ck_txt = "｜CRC16 %s（帧内 %04X / 计算 %04X）" % (
                "✓" if calc == got else "✗ 不匹配", got, calc)
        elif ck != "none":
            ck_txt = "｜（帧太短，放不下校验字节）"

        pl = body
        if hdr and pl.startswith(hdr):
            pl = pl[len(hdr):]
        frames.append({"offset": pos, "len": flen, "payload_len": plen,
                       "hex": body.hex(" ").upper(), "payload": pl.hex(" ").upper(),
                       "ck": ck_txt})
        pos += max(1, flen)

    lines = ["二进制帧解析（header=%s，length_offset=%s，checksum=%s）"
             % (hdr.hex(" ").upper() if hdr else "无", lo if lo is not None else "无", ck),
             "  输入共 %d 字节，切出 %d 帧。" % (n, len(frames))]
    for idx, fr in enumerate(frames[:40], 1):
        if fr.get("truncated"):
            lines.append("  #%d @%d  ★ 截断：剩 %d 字节 %s"
                         % (idx, fr["offset"], fr["len"], fr["hex"][:60]))
            continue
        lines.append("  #%d @%d  帧长 %d  载荷 %d%s"
                     % (idx, fr["offset"], fr["len"], fr["payload_len"], fr["ck"]))
        lines.append("      %s" % fr["hex"][:96])
    if len(frames) > 40:
        lines.append("  …… 还有 %d 帧未显示" % (len(frames) - 40))
    if issues:
        lines.append("  ⚠ 未能解析的部分（**逐条列出，不静默丢弃**）：")
        for it in issues:
            lines.append("    · %s" % it)
    if not frames and not issues:
        lines.append("  没有任何帧被切出来——检查帧头字节或长度字段偏移是否写对。")
    return "\n".join(lines)


def error_code_lookup(table="", code=""):
    """查错误码释义表（外置知识库 knowledge/error_codes/*.json）。

    table 留空 → 列出所有可查的表；
    只给 table → 列出该表全部码；
    table + code → 给出该码的释义、排查方向与**出处**。

    查不到时明说「未收录」，绝不猜——本项目的铁律是宁可回答「不知道」，
    也不给一个看着合理的假释义。
    """
    tables = _errcode_tables()
    if not tables:
        return "错误码知识库为空（knowledge/error_codes/ 下没有 *.json）。"

    if not table:
        lines = ["可查的错误码表（knowledge/error_codes/*.json）："]
        for name in sorted(tables):
            try:
                with open(tables[name], encoding="utf-8") as fh:
                    d = json.load(fh)
                n = len(d.get("entries") or {})
                lines.append("  %-16s %2d 条  %s" % (name, n, (d.get("desc") or "")[:44]))
            except Exception as e:
                lines.append("  %-16s 读取失败：%s" % (name, e))
        lines.append('')
        lines.append('用法：error_code_lookup(table="esp_idf", code="0x105")')
        return "\n".join(lines)

    key, tables, err = _resolve_errcode_table(table)
    if err:
        return err
    # 2026-10-13：与 errcode_table_get（1653 行起）对齐口径——空表名/空知识库
    # 都要给可用提示，而不是 tables[None] 抛 KeyError（table="  " 实测崩过）。
    if not tables:
        return "错误码知识库为空（knowledge/error_codes/ 下没有 *.json）。"
    if key is None:
        return ('用法：error_code_lookup(table="esp_idf", code="0x105")\n可用：%s'
                % "、".join(sorted(tables)))

    with open(tables[key], encoding="utf-8") as fh:
        d = json.load(fh)
    entries = d.get("entries") or {}
    title = d.get("desc") or key
    fsrc = d.get("source") or ""

    if not code:
        lines = ["%s（表 %s，共 %d 条）：" % (title, key, len(entries))]
        for k, v in entries.items():
            lines.append("  %-12s %s" % (k, (v.get("meaning") or "")[:58]))
        lines.append("")
        lines.append('用法：error_code_lookup(table="%s", code=<码>)' % key)
        return "\n".join(lines)

    def _norm(x):
        x = str(x).strip().lower()
        return x[2:] if x.startswith("0x") else x

    if code in entries:
        hit = code
    else:
        cands = [k for k in entries if _norm(k) == _norm(code)]
        if len(cands) == 1:
            hit = cands[0]
        elif len(cands) > 1:
            return ("码 %r 在表 %s 里对应多条（%s）——请给出更精确的写法，"
                    "我不替你选。" % (code, key, "、".join(cands)))
        else:
            return ("%s 里没有码 %r（未收录）。该表已收录：%s\n"
                    "⚠ 未收录就是查不到，别据此推断释义。"
                    % (title, code, "、".join(str(k) for k in entries.keys())))

    v = entries[hit] or {}
    out = ["%s = %s" % (hit, v.get("meaning") or "(无释义)")]
    if v.get("hint"):
        out.append("排查：%s" % v["hint"])
    out.append("出处：%s" % (v.get("source") or fsrc or "(未标注)"))
    return "\n".join(out)


def errcode_table_get(table):
    """输出指定错误码表的 JSON 原文（条目级 source 一并可见）。

    与 error_code_lookup 的分工：lookup 是「问一个码」的问答式输出；
    本函数是整表浏览，供 MCP 资源 mcu://errcode/{table} 使用——
    AI 想通读某张表、或想逐条看依据（source）时，读原文最省事。
    表名解析复用 _resolve_errcode_table，与 lookup 同一套口径。
    """
    key, tables, err = _resolve_errcode_table(table)
    if not tables:
        return "错误码知识库为空（knowledge/error_codes/ 下没有 *.json）。"
    if err:
        return err
    if key is None:
        return ('用法：errcode_table_get("esp_idf")\n可用：%s'
                % "、".join(sorted(tables)))
    with open(tables[key], encoding="utf-8") as fh:
        return fh.read()


def modbus_parse(hex_frame):
    """解析 Modbus RTU 帧：正常响应拆出寄存器值，异常响应（功能码|0x80）直译异常码。

    异常码 01-06 直译是本工具的核心价值——手册是英文的，AI 现场翻不出来。
    """
    clean = hex_frame.replace(" ", "").replace("\n", "").lower()
    if len(clean) < 8 or len(clean) % 2 != 0:
        return ("HEX 格式不对：Modbus RTU 帧至少 4 字节（addr+fc+crc16）且偶数个十六进制字符，"
                "如 \"01 83 02 C0 F1\"")
    try:
        data = bytes.fromhex(clean)
    except ValueError:
        return "HEX 解析失败：包含非十六进制字符。"

    addr, fc = data[0], data[1]
    body, recv = data[:-2], data[-2:]
    calc = _crc16_modbus(body)
    crc_ok = (recv[0] == (calc & 0xFF)) and (recv[1] == ((calc >> 8) & 0xFF))
    lines = ["帧 %s（从站地址 %d）" % (clean, addr)]
    lines.append("CRC：%s（帧内 %02X %02X，计算 %02X %02X，低字节在前）"
                 % ("通过" if crc_ok else "不匹配！抄错或干扰", recv[0], recv[1], calc & 0xFF,
                    (calc >> 8) & 0xFF))

    if fc & 0x80:
        # 异常响应帧：addr + (fc|0x80) + exception_code + crc = 5 字节
        real_fc = fc & 0x7F
        lines.append("这是【异常响应】：功能码 %02X = %d|0x80，对应主站请求的 %s" %
                     (fc, real_fc, _MODBUS_FC_NAMES.get(real_fc, "功能 %d" % real_fc)))
        if len(data) != 5:
            lines.append("异常帧长度应为 5 字节（addr+fc+异常码+CRC16），当前 %d 字节——"
                         "CRC 或抓帧可能有误" % len(data))
            return "\n".join(lines)
        code = str(data[2])
        lines.append(_MODBUS_EXC.get(code, "Modbus 异常码 %s = 未知异常码（查从站手册）" % code))
        return "\n".join(lines)

    # 正常响应
    fc_name = _MODBUS_FC_NAMES.get(fc, "功能码 %d（0x%02X，非标准或请求帧）" % (fc, fc))
    lines.append("功能码 %02X：%s" % (fc, fc_name))
    if fc not in _MODBUS_FC_NAMES and not crc_ok:
        lines.append("⚠ 功能码非标准、CRC 也对不上：这帧很可能【不是 Modbus RTU 帧】"
                     "（被别的协议或二进制数据当 Modbus 贴进来了）。下面即使有解读也别当结论。")
    payload = data[2:-2]

    # ★ 帧结构校验：长度与功能码对不上时必须【拒绝解读并说清原因】，不能只回一句
    #   "功能码 XX" 就结束——那是本项目最忌讳的"看似成功的假解析"。
    #   真实数据回放已复现：4 字节的 "01 03 00 00" 曾被当成一次正常的"读保持寄存器"。
    if fc in (3, 4):
        if not payload:
            lines.append("⚠ 未解读：功能码 %d 的【响应帧】至少 6 字节"
                         "（addr+fc+字节数N+数据…+CRC16），当前只有 %d 字节、连字节数字段都没有。"
                         "这更像是【请求帧】或被截断的帧，不是响应——别当解析结果用。" % (fc, len(data)))
            return "\n".join(lines)
        n = payload[0]
        regs = payload[1:]
        if n == 0 or n % 2 != 0 or n != len(regs):
            lines.append("字节数 %d 与实际 %d 不一致——帧可能截断/抄错" % (n, len(regs)))
        else:
            for i in range(0, n, 2):
                lines.append("寄存器 0x%04X = %d (0x%04X)"
                             % (i // 2, (regs[i] << 8) | regs[i + 1], (regs[i] << 8) | regs[i + 1]))
    elif fc in (1, 2):
        if not payload:
            lines.append("⚠ 未解读：功能码 %d 的【响应帧】至少 6 字节"
                         "（addr+fc+字节数N+状态字节…+CRC16），当前只有 %d 字节。"
                         "这更像是【请求帧】或被截断的帧，不是响应。" % (fc, len(data)))
            return "\n".join(lines)
        n = payload[0]
        bits = payload[1:]
        if n != len(bits):
            lines.append("字节数 %d 与实际 %d 不一致——帧可能截断/抄错" % (n, len(bits)))
        else:
            for i in range(0, n):
                vals = ["%d=%d" % (i * 8 + b, (bits[i] >> b) & 1) for b in range(8)]
                lines.append("线圈状态字节 %d：%s" % (i, " ".join(vals)))
    elif fc in (5, 6):
        if len(payload) != 4:
            lines.append("⚠ 未解读：功能码 %d 的响应固定 8 字节（addr+fc+地址2+值2+CRC2），"
                         "当前 %d 字节——帧不完整/抄错，或这其实不是响应帧。" % (fc, len(data)))
            return "\n".join(lines)
        lines.append("回显确认：地址 0x%04X，值/数量 %d" % ((payload[0] << 8) | payload[1],
                                                     (payload[2] << 8) | payload[3]))
    elif fc in (15, 16):
        if len(payload) != 4:
            lines.append("⚠ 未解读：功能码 %d 的响应固定 8 字节（addr+fc+地址2+数量2+CRC2），"
                         "当前 %d 字节——帧不完整/抄错。" % (fc, len(data)))
            return "\n".join(lines)
        lines.append("回显确认：地址 0x%04X，值/数量 %d" % ((payload[0] << 8) | payload[1],
                                                     (payload[2] << 8) | payload[3]))
    else:
        lines.append("（功能码 %d 的响应帧本工具暂不拆解——只给了帧头与 CRC 判定，别当"
                     "解析完成。）" % fc)
    return "\n".join(lines)


# ---------------------------------------------------------------
# 探测层
# ---------------------------------------------------------------
