---
name: hw-component-lib
version: 1.0.0
display_name: 器件选型库
display_name_en: Component Library
description_zh: "常用器件选型与替代评估：主控、无线、姿态传感、收发器、电源、保护六大类16型，每型带关键参数、典型应用、替代候选与实战注意点，附替代评估三步框架，缺型号明说库存边界不硬编。"
description_en: Component selection and substitution for common embedded parts - 6 categories, 16 models (STM32 mainstream and domestic pin-compatible, nRF/ESP wireless SoCs, BNO/LSM IMUs, CAN/RS485/USB transceivers, LDO/DCDC, ESD TVS). Each model carries key parameters, typical applications, substitution candidates and field-tested pitfalls, plus a three-step substitution framework (pinout compatibility, parameter coverage, software impact). Query the library first, then the datasheet; admit coverage gaps honestly.
description: "器件选型/替代库：STM32 兼容、无线 SoC、IMU、收发器、电源、ESD。"
author: fangcun
license: MIT
compatibility: 需要 Python 3.9+，仅标准库，离线运行。
---
> 本 skill 根目录：本文件所在目录。下文 `python scripts/...` 以该目录为基准执行。


# 器件选型库（hw-component-lib）

硬件工程师的"选型与替代"能力：**查候选 → 比参数 → 三步评估**。
首版 6 大类 16 型，覆盖嵌入式设计最常用的器件面；每型带实战注意点（都是高频翻车点）。

## 何时使用

- "这两个器件能不能互相替代" → `alt <型号>` 给候选与三步框架
- "这个功能选什么芯片" → `search <关键词>` 按应用/参数检索
- "列一下常用 CAN 收发器" → `list transceiver` 通读类别

## 命令

```bash
python scripts/complib.py parts                 # 6 大类
python scripts/complib.py list                  # 全部 16 型参数速览
python scripts/complib.py list mcu-st           # 通读某类
python scripts/complib.py search CAN 收发器     # 关键词检索
python scripts/complib.py alt STM32F103C8T6     # 替代候选 + 评估框架
python scripts/complib.py alt BNO080
```

## 替代评估三步框架（核心方法论）

1. **引脚兼容**：封装与引脚定义逐脚对比（datasheet pinout 表）——引脚不兼容直接出局，除非接受改板
2. **参数覆盖**：关键参数逐项 ≥ 原器件（电压范围/电流能力/速率/精度/温度等级）——任何一项低于需求即不合格
3. **软件影响**：寄存器/驱动/固件是否要改——MCU 类必查外设寄存器差异（国产兼容片引脚兼容≠寄存器兼容），收发器类查 IO 电平耐受

**诚实原则**：库中无此型号时明说"首版未收录"，走 datasheet 手工核对，不现场编造参数。

## 覆盖类别（6 大类 16 型）

1. **MCU·STM32 系**（4）：F103C8T6 / F407VGT6 / H563ZIT6 / G071KBT6——含 GD32/CH32/AT32 国产兼容注意点
2. **MCU·无线 SoC**（2）：nRF52840 / ESP32-S3——SDK 选型与 strapping 脚坑
3. **IMU / 运动传感器**（2）：BNO080（PS0/PS1 协议选择脚）/ LSM6DS3TR-C（WHO_AM_I 地址）
4. **收发器**（4）：TJA1051 / TJA1462（CAN-FD）/ MAX3485（偏置必备）/ CH340N（TX-RX 交叉）
5. **电源芯片**（2）：AMS1117（ESR 敏感）/ TLV62569（电感选型与布局）
6. **ESD TVS**（2）：USBLC6（结电容 vs 眼图）/ PESD1CAN（击穿电压 vs 共模范围）

## 已知边界

- 首版 16 型是"最常用面"，不是全量库；扩展按真实审查样本补条目
- 库内参数是选型筛选用的**关键项摘要**，最终设计以器件 datasheet 原文为准
- 价格/供货信息不在库内（时效性强，审查时不做采购建议）