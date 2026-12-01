# hw-calc —— 硬件计算器

硬件审查专用：37 项通用时序/电气计算 + 晶振 CL 核算 + 去耦电容配置，共 39 个计算器。
从通用时序计算器复制精简，补齐硬件岗高频两项；每次输出公式 + 判定 + 依据，全离线。

## 快速上手

```bash
python scripts/hw_timing.py list                # 全部计算器
python scripts/hw_timing.py demo                # 42 个已知答案自检

# 硬件岗专属
python scripts/hw_timing.py xtal-cl --cl 12 --c1 18 --c2 18   # 晶振负载电容
python scripts/hw_timing.py decap --i 50                       # 去耦配置

# 审查高频
python scripts/hw_timing.py i2c-rp --bus fast --cb 100
python scripts/hw_timing.py can-bit --clk 42000000 --baud 500000
python scripts/hw_timing.py divider --vin 12 --vout 3.3
```

## 边界

- Hs-mode 电流源上拉不支持（UM10204 人工核对）
- xtal-cl ±10% 为可用口径，更高精度按晶振 datasheet 校
- 电机控制深水区计算转电机控制专家

## 详细文档

命令全集、审查场景表、输出规范见 [SKILL.md](SKILL.md)。
回归自检：`python scripts/hw_timing.py demo`（42 项，改完任何脚本先跑它）。

---
license: MIT | author: fangcun