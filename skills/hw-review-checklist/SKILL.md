---
name: hw-review-checklist
version: 1.0.0
display_name: 硬件审查清单
display_name_en: HW Review Checklist
description_zh: "硬件审查判断力：9大类34项审查清单，电源树去耦、复位启动、晶振时钟、终端偏置、保护上下拉等，每项带严重级别、具体查法与依据出处，报告按三档输出，与取事实算数值工具成链。"
description_en: Hardware review judgement layer - 9 categories, 34 checklist items covering power tree and decoupling, reset and BOOT, crystal clock, CAN/RS485 termination, USB, ESD protection, IO pull-ups, BOM refdes consistency and debug interfaces. Each item carries severity (must-fix/confirm/info), the exact schematic-reader command to verify it, and the engineering basis. Includes the three-tier review report template. Works with schematic-reader (facts) and hw-calc (numbers) as a complete review chain.
description: "原理图审查 34 项：电源树、复位/BOOT、晶振、CAN/RS485、USB、ESD、IO、BOM。"
author: fangcun
license: MIT
compatibility: 需要 Python 3.9+，仅标准库，离线运行。
---
> 本 skill 根目录：本文件所在目录。下文 `python scripts/...` 以该目录为基准执行。


# 硬件审查清单（hw-review-checklist）

硬件工程师的"判断力"层：schematic-reader 出事实、hw-calc 出数字，**本技能出判断标准**。
9 大类 34 项审查清单，每项 = 检查内容 + 严重级别 + 具体查法（落到 schematic-reader/hw-calc 命令）+ 依据出处。

## 何时使用

- 拿到一张原理图要系统审查 → `stats` 看全貌，逐类别 `show` 过清单
- 审查中怀疑某个具体问题 → `search <关键词>` 定位条目与查法
- 出审查报告 → `report` 生成三档模板（必改/待确认/问 FAE）

## 命令

```bash
python scripts/checklist.py categories          # 9 大类清单
python scripts/checklist.py stats               # 统计（must/should/info 分计）
python scripts/checklist.py show                # 全部 34 项通读
python scripts/checklist.py show power          # 通读某类
python scripts/checklist.py search 上拉         # 关键词检索
python scripts/checklist.py search 晶振
python scripts/checklist.py report              # 审查报告模板
```

## 审查工作流（与另两个 skill 的配合）

1. **定档位**：用户给的文件走 schematic-reader 定 L1/L2/L3 档（扫描版直接拒识）
2. **取事实**：按清单条目的 method 列跑 schematic-reader 查询（xnet/comp/erc）
3. **算数值**：涉及阻容值判定跑 hw-calc（i2c-rp / xtal-cl / decap / divider 等）
4. **下判断**：对照本清单的 severity 定级——must 有证据必改、should 待核实、info 提示
5. **出报告**：按 `report` 模板三档输出，每条带位号/网络名 + 依据出处

## 严重级别口径

| 级别 | 含义 | 处置 |
|---|---|---|
| must | 有明确证据的设计缺陷，不改会出问题 | 必改项，报告置顶 |
| should | 疑似问题，需 datasheet 或实测确认 | 待确认项，给核实方法 |
| info | 设计提示/EMC 建议/可维护性 | 提示项，不阻塞 |

## 覆盖类别（9 大类 34 项）

1. **电源树与去耦**（5）：每脚去耦、域级储能、电压域隔离、稳压器外围、上电时序
2. **复位与 BOOT**（4）：复位源、滤噪、BOOT 电平确定、BOOT 可操作性
3. **晶振与时钟**（3）：CL 匹配、晶振类型、32.768k 表晶
4. **CAN / RS485**（4）：120Ω 终端、分裂终端、RS 脚、失效保护偏置
5. **USB 与高速接口**（3）：DP/DM 串联、VBUS 分压、外壳地
6. **ESD 与接口保护**（3）：对外 TVS、布局位置、电压等级匹配
7. **IO 配置与上下拉**（6）：未用脚、I2C 上拉、CS 默认态、FET 栅极下拉、电平转换、引脚冲突
8. **BOM 与位号**（3）：位号查重、值完备、variant/DNS
9. **测量点与调试接口**（3）：SWD 引出、测试点、调试串口

## 已知边界

- 清单覆盖数字/嵌入式典型设计；射频、模拟前端细节、安规认证不在内
- 每条依据是公开资料口径，具体器件以 datasheet 为准——冲突时 datasheet 优先
- 布局类检查（esd-placement 等）在原理图阶段只做记录，PCB 审查时才可判定