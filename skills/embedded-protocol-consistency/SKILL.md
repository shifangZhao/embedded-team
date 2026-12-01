---
name: embedded-protocol-consistency
version: 1.0.0
display_name: 嵌入式协议一致性检查器
display_name_en: Embedded Protocol Consistency Checker
description: "协议一致性 65 条判据：CRC 四要素、长度口径、Modbus 0/1 基、AT 状态机。"
description_zh: "两端协议对不上先查这份清单：字段边界、枚举合法性、超时与重传、字节序、校验四要素、寄存器地址基，逐项判定并给依据，联调前过一遍，省得抓包抓半天还找不到分歧点。"
description_en: Protocol consistency checklist — field bounds, enum validity, timeout/retry, endianness, the four CRC elements, 0-based vs 1-based register addressing; per-item verdicts with evidence.
author: fangcun
license: MIT
compatibility: 需要 Python 3.9+，仅使用标准库，无需联网。纯知识检索，不执行用户代码。
---
> 本 skill 根目录：本文件所在目录。下文 `python scripts/...` 以该目录为基准执行。


# 协议一致性检查器 1.0.0

链路联调的判定引擎：**9 章 65 条**协议一致性检查项，覆盖 Modbus RTU / AT 指令 / 自定义二进制帧 / NMEA 0183 / BLE 连接配网 / MQTT 与 TCP 语义 / CAN 位时序 / I2C-SPI 地址 / OTA 升级报文。每条 = **检查项 + 判据 + 两侧对照法 + source 出处**——回答"两边协议对不上哪边错了"类问题时，先跑本工具按章检索，输出"哪边错了 + 怎么对照验证"，不凭记忆背协议。

知识来源：① mcu-debug-mcp 解析器已实现的校验逻辑升格为条文（CRC 四要素/长度字段口径）；② 真实论坛求助帖与官方 FAQ 提取（Nordic DevZone / Espressif FAQ / CSDN 问答 / Quectel 论坛 / CiA 规范，每条带 source）；③ esp8266at 驱动坑清单与错误码表 hint 反哺。

## 何时使用

- **Modbus**：从机不响应、返回异常码 02/03、40001 与 0x0000 偏移、CRC 老错、RTU 帧间隔、32 位值字序
- **AT 指令**：发了没反应（\r\n）、busy p...、CIPSEND 丢数据、注网失败（CPIN/CREG/CGATT 状态链）、+CME ERROR 码、WiFi 状态链
- **自定义帧**：长度字段口径三问、粘包半包、帧头失步重同步、字节序没约定、校验覆盖范围、中文透传乱码
- **NMEA**：XOR 校验范围、ddmm.mmmm 度分换算、A/V 有效性标志、多星座 talker 重复、冷启动调试串混入
- **BLE**：连接参数被拒回落 48.75ms、iOS/Android MTU 平台差异、断连 reason 码分方向、配对密钥不同步、连续发送不刹车、SPP/BLE 协议族混淆、HC-05 主从三要素
- **MQTT/TCP**：CONNACK 拒绝码、QoS1 重复是特性、离线消息四条件、主题通配符、keepalive 被踢、模组 CLOSED/SEND FAIL 状态、发布返回码
- **CAN**：同波特率≠同位时序（采样点 62.5% vs 87.5%）、TQ 数受晶振限制、TEC/REC 读法、CAN-FD 采样点严格一致、DLC 与 Intel/Motorola 字节序
- **I2C/SPI**：7 位 vs 8 位地址（0x29 vs 0x52）、ADDR 引脚接法、上拉并联、SPI CPOL/CPHA 四象限
- **OTA 报文**：包级/帧级两层校验、断点续传序号对齐、滑窗与超时节奏、镜像头两端一致

## 何时不用

- 算链路参数数值（波特率/位时序/上拉值）→ embedded-timing-calc（同源公式引擎）
- 逐字段拆解一帧报文 / 算一帧的 CRC → embedded-protocol-parser
- 寄存器写入核验 / 外设配置坑 → embedded-register-verify / peripheral-pitfalls
- 实机抓包取证、烧录、串口监控 → 调试域工具（mcu-debug-mcp）
- 电机控制故障 → embedded-foc-diagnose

## 命令

```bash
python scripts/consistency.py search "CRC 老错"                 # 按症状关键词检索检查项
python scripts/consistency.py search "注网失败" --chapter at    # 限定某协议章检索
python scripts/consistency.py show modbus                      # 通读某协议章全部条目
python scripts/consistency.py item mb-addr-0base1base          # 查单条
python scripts/consistency.py list                             # 列出协议章
python scripts/consistency.py stats                            # 条目统计
python scripts/consistency.py search "联调对不上" --format json # JSON 输出（供 AI 上层编排）
```

检索不到明说（输出 note 提示），**不编造检查项**。

## 判定纪律

1. **先检索后开口**：一致性判定类问题先跑本工具，命中条目引用其判据与出处作答。
2. **两侧对照是动作不是口号**：每条判据给出具体的两侧对照法（同一测试向量各算一遍 / 抓帧看第 N 字节 / 读寄存器算采样点），答案必须落到"下一步做什么"。
3. **出处链**：条目 source 引用规范原文（Modbus over Serial Line / 3GPP TS 27.007 / CiA 301）或真实案例帖（Nordic DevZone / Espressif FAQ / CSDN 问答），不写无出处断言。
4. **域边界**：判"哪边错了、差在哪"是本工具；算"该填多少"归 timing-calc；拆"这帧每个字节是什么"归 protocol-parser；实机取证归调试工具。