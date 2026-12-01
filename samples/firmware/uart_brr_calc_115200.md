# UART 波特率计算样例（100MHz 主频跑 115200）

- 复现命令：`python skills/embedded-timing-calc/scripts/timing.py uart --pclk 100000000 --baud 115200`（在专家包根目录执行）
- 生成：2026-11-05 · 真实工具运行输出（非手写样例）

## 真实输出

```
BRR（分频值）= 54
实际波特率 = 115740.74（期望 115200）
误差 = 0.469%（上限 2.0%）
公式：BRR = round(PCLK/(16×Baud))；Actual = PCLK/(16×BRR)
依据：UART 波特率误差上限（通用嵌入式实践：8N1 帧 10 位累计漂移不越采样窗；与 STM32 手册推荐一致（RM0008 USART 章节））
PASS 合法：误差 0.469% <= 2%——可用
```