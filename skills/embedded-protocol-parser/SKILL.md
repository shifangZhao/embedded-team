---
name: embedded-protocol-parser
version: 1.0.0
display_name: 嵌入式协议报文解析器
display_name_en: Embedded Protocol Frame Parser
description: "逐字节拆帧：自定义二进制、Modbus RTU、NMEA、AT；sum8/CRC16 与错误码直译。"
description_zh: "报文解析器：二进制帧、卫星定位语句、工业总线报文、车载网络数据库、指令应答五类协议，拆字段、验校验、按错误码表直译，结论定位到具体字节，不猜不编，解析失败明说原因。"
description_en: Parses binary frames, NMEA/GPS, Modbus RTU/TCP, CAN DBC and AT responses — field breakdown, CRC verification, error-code lookup, byte-level conclusions.
author: fangcun
license: MIT
compatibility: 需要 Python 3.9+，仅使用标准库，无需联网。纯解析计算，不执行用户代码、不访问串口。
---
> 本 skill 根目录：本文件所在目录。下文 `python scripts/...` 以该目录为基准执行。


# 嵌入式报文解析器 1.0.0

"这帧报文什么意思"的证据引擎：贴 hex 进来，逐字段拆给你看，切不出来的字节**逐条报出来绝不静默吞**（这类工具最危险的错就是把数据悄悄吞掉）。四件套：

1. **frame**：通用二进制帧切帧——帧头定位 + 长度字段切包 + 可选逐帧校验（sum8 / CRC16-Modbus，★校验字节不计入长度字段），垃圾字节/截断帧/长度越界逐条报出
2. **modbus / crc**：Modbus RTU 帧解析（地址/功能码/数据域/CRC）+ CRC16 计算与帧尾校验（多项式 0xA001 反射、初值 0xFFFF、低字节在前）
3. **nmea**：NMEA 0183 全解析——talker ID 星座识别（GP/BD/GN/GA）、ddmm.mmmm 转十进制、XOR 校验、GGA/RMC 字段语义
4. **ecode**：错误码 6 表 51 条带出处直译——at_common / +CME ERROR(27.007) / +CWJAP / ESP-IDF / Modbus 异常码 / MQTT RC

**引擎与 mcu-debug-mcp v4.5.4 core.py 同源（S2）**：函数原样抽取不改逻辑，与 MCP 版八用例逐字对拍一致（frame/crc/modbus/nmea/ecode/坏帧/sum8/坏 NMEA）。错误码表与 knowledge/error_codes/ 同一份内容。引擎升级跟随上游。

## 何时使用

- 贴出 hex 帧问"什么意思 / 帮我拆一下 / CRC 对不对"
- 粘包半包、帧头找不到、长度字段口径存疑——用 frame 把切帧结果和问题逐条打出来
- Modbus 从机回了帧但看不懂 / 异常码 02 03 什么意思
- GPS 模块输出看不懂 / 坐标换算 / 校验总失败（先 nmea 验一句）
- 模组返回一串 ERROR / +CME ERROR: 10 / MQTT rc=-3——先 ecode 直译再动手

## 何时不用

- 判定"两边协议哪里配得不一致 / 该改哪边"→ embedded-protocol-consistency（本工具给解析事实，它给判定）
- 算波特率/位时序/上拉数值 → embedded-timing-calc
- 实机抓串口/发指令 → 调试域工具（mcu-debug-mcp）
- 寄存器写入核验 → embedded-register-verify

## 命令

```bash
python scripts/protocol_parser.py frame "AA 55 04 01 02 03 04 AA 55 02 05 06" --header AA55
python scripts/protocol_parser.py frame "AA 55 04 01 02 03 04 0A" --header AA55 --checksum sum8
python scripts/protocol_parser.py modbus "01 03 02 00 0A B8 54"
python scripts/protocol_parser.py crc "01 03 04 00 0A 00 0B 9B F6" --check
python scripts/protocol_parser.py nmea "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47"
python scripts/protocol_parser.py ecode modbus_exception 2
python scripts/protocol_parser.py ecode            # 列出 6 张表
python scripts/protocol_parser.py demo
```

## 输出纪律

- 解析结果必须逐字段引用（地址/功能码/数据域/校验值），校验失败时**同时给帧内值与计算值**
- 切帧问题（垃圾字节/截断/越界）逐条列出，附剩余未解析字节
- 错误码直译必须带出处（表内 source 字段）
- 解析完只报事实；"哪边配错了"的判定转 consistency 清单，不越界下结论


## 数据从哪来（抓包/仪器导出指南）

解析器吃文本文件。手上的 CAN 卡、串口助手、逻辑分析仪、Wireshark 怎么导出它能吃的格式——
各工具的导出步骤、十六进制模式注意事项（文本模式会毁掉二进制帧）、导出后自查三步，
见 `references/抓包工具导出指南.md`。CAN/串口/USB/RTT 四类工具全覆盖。
