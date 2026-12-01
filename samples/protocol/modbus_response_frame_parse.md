# Modbus RTU 响应帧两侧对照样例（crc 算 CRC → 拼帧 → 解析）

- 复现命令：`python skills/embedded-protocol-parser/scripts/protocol_parser.py crc 01030400060005
python skills/embedded-protocol-parser/scripts/protocol_parser.py modbus 01030400060005DA31`（在专家包根目录执行）
- 生成：2026-11-05 · 真实工具运行输出（非手写样例）
- 说明：读保持寄存器响应帧：01 03 04 0006 0005 + CRC

## 真实输出

```
步骤 1 · 用 crc 子命令算响应帧 CRC：

数据 01030400060005 的 CRC16-Modbus = DA 31（低字节在前；完整帧 = 01030400060005 DA 31）

步骤 2 · 用算出的 CRC 拼完整帧再解析：

帧 01030400060005da31（从站地址 1）
CRC：通过（帧内 DA 31，计算 DA 31，低字节在前）
功能码 03：读保持寄存器
寄存器 0x0000 = 6 (0x0006)
寄存器 0x0001 = 5 (0x0005)
```