---
name: embedded-foc-diagnose
version: 1.1.0
display_name: FOC故障诊断器
display_name_en: FOC Fault Diagnoser
description: "FOC 故障树 17 棵：过流、抖动、无感、采样、功率级、参数辨识、量产一致性。"
description_zh: "电机一转就过流、抖动异响、低速顿挫、无感失效、编码器读数跳变？17棵排障决策树91个节点，每步先给取证动作再下判断，结论带出处；只做故障诊断，不算参数不生成控制代码。"
description_en: FOC motor fault diagnosis decision trees. 17 trees / 91 nodes covering over-current, vibration/noise, sensorless failure, startup failure, overshoot/steady-state error, overheat/bus pump-up, encoder alignment and loop timing. Evidence-first — each step gives a measurement action before a verdict, with source attribution. Diagnosis only — no PI parameter calculation (motor-pid-tuner), no code generation, no generic peripheral/protocol issues.
author: fangcun
license: MIT
compatibility: 需要 Python 3.9+，仅使用标准库，无需联网。纯知识检索，不执行用户代码。
---
> 本 skill 根目录：本文件所在目录。下文 `python scripts/...` 以该目录为基准执行。


# FOC 故障诊断器 1.1.0

给电机控制排障用的证据链引擎：17 棵决策树、91 个节点覆盖 FOC 调试最高频的故障面（过流/抖动异响/无感/不转/超调稳态/过热/编码器反馈/环时序），**每步都要求先取证据再下判断**，杜绝"直接开药"。知识底座：awesome-FOC《调试与测量经验》9 条实战方法论 +《电机控制七层技能树》L1-L6 分层，每棵树带 source 字段注明出处。

## 何时使用

- 电机一转就过流 / 上电即过流（采样时刻、偏置标定、直通、电角度反、阈值降额）
- 电机抖动 / 异响 / 低速一顿一顿（惯量比、带宽比、死区补偿、反馈假抖）
- 无感失效：零速观测不到位置、I/F 启动失败、开环→闭环切换失败、高频注入无效
- 电机不转 / 启动没反应（功率级 L1 链路、编码器无读数闭环锁死）
- 超调大 / 稳态误差 / 响应慢（积分饱和、反馈滤波太重、摩擦非线性）
- 电机/驱动过热、母线泵升、电容过压（谐波铜损、开关损耗、制动能量泄放）
- 编码器零点对不准、读数自跳、Z 信号/多圈丢失（电机侧判断）
- 电流环执行超时、FOC 中断被抢占（时序预算）

## 何时不用

- 算 PI 参数 / 保护阈值数值 / Q 格式 / 阶跃仿真 → 用 motor-pid-tuner（本工具只诊断不计算）
- 生成 FOC/控制代码 → 电机专家代码生成链路
- 寄存器事实查询 / 写入核验 / 配置坑 / 时序计算 → embedded-register-lookup / verify / peripheral-pitfalls / timing-calc
- 通用 MCU 故障（HardFault/通信/DMA/RTOS 等）→ embedded-debug-trees
- 编码器通信协议本身（ABZ/SSI/SPI 配不通）→ 通用嵌入式域（按词表归 B）

## 命令

```bash
python scripts/foc_trees.py search "电机一转就过流"          # 按症状关键词检索命中节点
python scripts/foc_trees.py search "无感低速" --tree sensorless  # 限定在某棵树内检索
python scripts/foc_trees.py show overcurrent                # 展示整棵决策树
python scripts/foc_trees.py rootcauses vibration-noise      # 某类故障的高频根因（按实战经验排序）
python scripts/foc_trees.py list                            # 列出全部决策树
python scripts/foc_trees.py search "电机过流" --format json  # JSON 输出（供 AI 上层编排）
```

检索不到明说（输出 note 提示），**不编造决策路径**。

## 八棵树总览

| 树 id | 覆盖 | 高频根因数 |
|---|---|---|
| overcurrent | 一转就过流 / 上电即过流 | 5 |
| vibration-noise | 抖动 / 异响 / 顿挫 | 5 |
| sensorless | 无感失效 / 启动失败 / 切换失败 | 4 |
| not-spinning | 不转 / 启动没反应 | 3 |
| steady-state-error | 超调 / 稳态误差 / 响应慢 | 4 |
| overheat | 过热 / 母线泵升 | 4 |
| encoder-align | 编码器/位置反馈（电机侧） | 4 |
| loop-timing | 电流环超时 / 中断抢占 | 3 |

## 输出约定

每个命中节点返回：现象（symptom）→ 取证动作（action）→ 判定（verdict）→ 对策（fixes）→ 出处（refs）。上层对话编排时按此顺序转述，**先取证后结论**；对策里涉及算参数的一律指向 motor-pid-tuner，不代算。

## 代码模板（templates/）

`templates/` 内置 FOC 量产代码三件套（awesome-FOC tools/ 副本，gcc -Wall -Wextra 零警告实测）：

- `pi_controller.c/h`——clamping 抗饱和 PI（ISR 可调用），配 pid-tuner 算出的 Kp/Ki
- `svpwm.c/h`——七段式 SVPWM（线性区比例收缩不过调制），接中心对齐 PWM
- `ring_buffer.c/h`——SPSC 无锁环形缓冲（串口 RX/ADC 数据流）

落地链路与设计取舍见 `templates/量产代码模板使用说明.md`；决策树 `cl-codegen` 节点给"参数→代码"完整路径。

## 边界铁律

- **不碰算参数**：PI 计算/阈值数值是 motor-pid-tuner 的地界，本工具的 fixes 里提到"重算"时只给方向。
- **不碰代码生成**：控制代码（FOC 链路/电流环）由电机专家代码生成链路承载。
- **不碰通用外设**：寄存器写法/RTOS/协议配置转 embedded-* 域工具。
- **物理边界优先**：零速无感、惯量比>10 这类物理无解的问题，明确告知"不是调参问题"，不做虚假承诺。

## 与本专家包的关系

本 skill 承担电机控制专家包内的故障诊断职责，激活 awesome-FOC 调试方法论为可检索的决策树；不碰算参数与生成代码（那是 motor-pid-tuner 的职责边界）。