#!/usr/bin/env python3
"""嵌入式报文解析器 CLI：二进制帧切帧 / NMEA / Modbus / 错误码查询。

用法：
  python protocol_parser.py frame "AA 55 04 01 02 03 04 AA 55 02 05 06" --header AA55 [--length-offset 2 --length-size 1 --checksum crc16_modbus]
  python protocol_parser.py frame "AA 55 04 01 02 03 04 0A" --header AA55 --checksum sum8
  python protocol_parser.py modbus "01 03 02 00 0A B8 54"     # 解析 + CRC 校验
  python protocol_parser.py crc "01 03 04 00 0A 00 0B 9B F6" --check
  python protocol_parser.py nmea "$GPGGA,123519,...*47"
  python protocol_parser.py ecode modbus_exception 2          # 错误码直译
  python protocol_parser.py ecode                             # 列出可查表
  python protocol_parser.py ecode cme                         # 整表浏览

引擎与 mcu-debug-mcp v4.5.4 core.py 同源（S2），八用例逐字对拍一致。
"""

from __future__ import annotations

import argparse
import json
import sys

from engine import (frame_parse, modbus_crc, modbus_parse, nmea_parse,
                    error_code_lookup, __version__)

BANNER = f"嵌入式报文解析器 {__version__}（引擎同源 mcu-debug-mcp v4.5.4）\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="嵌入式报文解析器", prog="protocol_parser")
    sub = p.add_subparsers(dest="cmd", required=True)

    pf = sub.add_parser("frame", help="通用二进制帧切帧（帧头+长度字段）")
    pf.add_argument("data", help="hex 字节串，如 'AA 55 04 01 02'")
    pf.add_argument("--header", default="", help="帧头 hex，如 AA55")
    pf.add_argument("--length-offset", type=int, default=None)
    pf.add_argument("--length-size", type=int, default=1)
    pf.add_argument("--endian", default="big", choices=["big", "little"])
    pf.add_argument("--checksum", default="none",
                    choices=["none", "sum8", "crc16_modbus"])
    pf.add_argument("--length-includes-header", action="store_true")

    pm = sub.add_parser("modbus", help="Modbus RTU 帧解析（含 CRC 校验）")
    pm.add_argument("data", help="hex 字节串")

    pc = sub.add_parser("crc", help="Modbus CRC16 计算/校验")
    pc.add_argument("data", help="hex 字节串")
    pc.add_argument("--check", action="store_true", help="校验帧尾 CRC")

    pn = sub.add_parser("nmea", help="NMEA 0183 语句解析")
    pn.add_argument("text", help="NMEA 文本（可多行）")

    pe = sub.add_parser("ecode", help="错误码查询（6 表带出处）")
    pe.add_argument("table", nargs="?", default="")
    pe.add_argument("code", nargs="?", default="")

    sub.add_parser("demo", help="跑内置示例")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)

    if a.cmd == "frame":
        out = frame_parse(a.data, header=a.header, length_offset=a.length_offset,
                          length_size=a.length_size, endian=a.endian,
                          checksum=a.checksum,
                          length_includes_header=a.length_includes_header)
    elif a.cmd == "modbus":
        out = modbus_parse(a.data)
    elif a.cmd == "crc":
        out = modbus_crc(a.data, check=a.check)
    elif a.cmd == "nmea":
        out = nmea_parse(a.text)
    elif a.cmd == "ecode":
        out = error_code_lookup(a.table, a.code)
    else:
        out = (frame_parse("AA 55 04 01 02 03 04 AA 55 02 05 06", header="AA55")
               + "\n\n" + modbus_parse("01 03 02 00 0A B8 54")
               + "\n\n" + nmea_parse("$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47")
               + "\n\n" + error_code_lookup("modbus_exception", "2"))
        print(BANNER)
        print(out)
        return 0
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
