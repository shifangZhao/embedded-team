---
name: hw-calc
version: 1.0.0
display_name: 硬件计算器
display_name_en: Hardware Calculator
description_zh: "硬件审查专用计算器：37项通用时序电气计算加2项硬件专属，总线上拉、位时序、分压滤波、晶振负载、去耦配置、电池续航等，先算再答不心算不凭记忆，每次给公式判定与依据，全离线。"
description_en: Hardware review calculator with 37 general timing/electrical calculators plus 2 hardware-specific ones (crystal load capacitance check, decoupling capacitor sizing). Whenever a review asks "is this value right / what should it be", run this tool instead of mental math - I2C pull-ups, CAN bit timing, RC filters, dividers, NTC, PLL, crystal CL, decoupling, ADC source impedance and more. Every result shows the formula, a pass/fail verdict with threshold source, and fix guidance when failing. Fully offline, stdlib only.
description: "39 个硬件计算器：晶振 CL、去耦、I2C 上拉、CAN 位时序、分压、USB 48M、续航。"
author: fangcun
license: MIT
compatibility: 需要 Python 3.9+，仅标准库，离线运行，纯计算不执行用户代码。
---
> 本 skill 根目录：本文件所在目录。下文 `python scripts/...` 以该目录为基准执行。


# 硬件计算器（hw-calc）

硬件工程师的"算"能力：**输入参数 → 结果 + 公式回显 + 合法性判定（带依据）**。
从通用时序计算器（embedded-timing-calc 39 项）复制精简而来，补齐硬件审查高频的 2 项：
**晶振负载电容核算**（`xtal-cl`）与**去耦电容配置**（`decap`）。

## 何时使用（审查场景导向）

| 审查场景 | 计算器 | 核什么 |
|---|---|---|
| 晶振电路 | `xtal-cl` | 外接电容与标称 CL 偏差 ±10% 判定 |
| 电源/去耦 | `decap` | 每电源脚 100nF + 域级 10µF 配置与安放依据 |
| I2C 总线 | `i2c-rp` | 上拉电阻上下限（std/fast/fm+，UM10204 公式） |
| CAN 总线 | `can-bit` | 位时序 TQ 分配、采样点 75-87.5% |
| 分压/偏置 | `divider`、`ntc` | 电阻取值、NTC 温度换算 |
| 模拟前端 | `rc`、`rc-settle`、`adc-rad` | 截止频率、建立时间、ADC 源阻抗 |
| 时钟链 | `pll`、`usb-clk`、`ppm`、`rtc-drift` | VCO 窗、48M 推导链、漂移 |
| 电源预算 | `battery`、`flash-wear` | 续航、擦写寿命 |
| 电机板 | `deadtime`、`pwm-dim` | 死区占比、PWM 分辨率 |
| FPGA 板 | `fpga-uart/slack/pwm/i2c/debounce/cdc/fifo` | 7 项 FPGA 专属 |

**纪律**：审查中一切"这个值对不对"的判断，先跑本工具出数字，再下结论；心算不出现在最终报告里。

## 命令

```bash
python scripts/hw_timing.py list                      # 39 个计算器清单
python scripts/hw_timing.py demo                      # 自检：42 个已知答案回归

# 硬件岗专属 2 项
python scripts/hw_timing.py xtal-cl --cl 12 --c1 18 --c2 18 [--cstray 3]
python scripts/hw_timing.py decap --i 50 [--rail 3.3] [--pins 3]

# 高频审查项
python scripts/hw_timing.py i2c-rp --bus fast --cb 100
python scripts/hw_timing.py can-bit --clk 42000000 --baud 500000 --sp 87.5
python scripts/hw_timing.py divider --vin 12 --vout 3.3
python scripts/hw_timing.py rc --r 1000 --c 100e-9
python scripts/hw_timing.py adc-rad --ts 47 --fadc 42000000 --nbits 12
python scripts/hw_timing.py pll --clkin 8000000 --m 4 --n 80 --p 2
python scripts/hw_timing.py ntc --r25 10000 --beta 3950 --temp 50
python scripts/hw_timing.py usb-clk --fclk 72000000
python scripts/hw_timing.py battery --mah 2000 --i 15
python scripts/hw_timing.py flash-wear --freq 100 --cycles 10000
```

`--format json`（放子命令前）输出结构化 JSON。

## 输出规范

每个计算器输出固定结构：**结果值 → 公式回显 → 合法性判定（PASS/FAIL + 阈值出处）→ 提示（高频错误/边界）**。
FAIL 时直接说改哪个参数、往哪边改。阈值全部来自 `assets/thresholds.json`（带 source 字段），不硬编码在输出里。

## 已知边界

- Hs-mode（3.4MHz）电流源上拉不支持，抛 E_UNSUPPORTED，按 UM10204 Hs 章人工核对
- `xtal-cl` 判据 ±10% 是"可用"口径；±20ppm 以上频率精度需求需按晶振 datasheet 逐 pF 校
- `decap` 给配置框架与依据，具体频谱需求（高速/大功率）需电源完整性分析，超出网表审查边界
- 电机控制深水区计算（FOC 环路、SVPWM）不在本工具，转电机控制专家

## 与 schematic-reader 的配合

审查标准打法：schematic-reader 取事实（网表里 C1/C2 实际值、去耦电容数量容值）→ hw-calc 判值（±10% 判定、容量级核算）→ 审查报告落条目（带位号+依据）。


## 电源完整性对照（纹波来源与排查）

`decap` 算去耦配置之后的问题——"纹波从哪来、多大算正常、超了往哪查"：
六类纹波来源量级速查（Buck 开关/振铃/LDO 底噪/瞬态/串扰/工频）、3.3V 数字电源判定线、
排查顺序（探头方法错误是最高频"假纹波"）、估算公式、实测记录表。
见 `references/电源完整性对照表.md`。