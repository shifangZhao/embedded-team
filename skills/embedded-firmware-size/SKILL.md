---
name: embedded-firmware-size
version: 1.0.0
display_name: 嵌入式固件体积分析器
display_name_en: Embedded Firmware Size Analyzer
description_zh: "固件快满了？把编译产物的映射文件丢进来，算出闪存与内存占用、余量、段分布和最大符号，按你给的容量判超限；缺工具链时按相邻地址推断并标注，栈和堆不瞎猜，全离线可用。"
description_en: Firmware nearly full? Analyze GNU ld, Keil or IAR .map files for Flash/RAM usage, headroom, section breakdown and top symbols, compared against a capacity you provide. GNU symbol sizes are inferred from adjacent addresses and explicitly marked; stack/heap are not guessed. Fully offline.
description: "解析 GNU/Keil/IAR .map：Flash/RAM 占用、余量、段分布、Top 符号。"
author: fangcun
---
> 本 skill 根目录：本文件所在目录。下文 `python scripts/...` 以该目录为基准执行。


# 嵌入式固件体积分析器

链接之后先看体积：**Flash/RAM 用了多少、还剩多少、谁最占空间、有没有超限**。只解析 `.map` 文本，不需要工具链，不执行用户代码。

## 何时使用

- 固件快满了：`region FLASH overflowed`、烧录报 image too large、想确认余量
- 接手工程：快速看 `.text/.rodata/.data/.bss/.heap/.stack` 谁占了大头
- 找大符号：Top N 里发现大数组/大缓冲/误链接的库
- 分区/ Bootloader 规划：APP 实际占用与分区表预留对比
- CI：`--flash 256K --ram 64K`，超限返回非 0

## 何时不用

- 还没链接、只有源码 → 先编译出 `.map`
- 要反汇编/查某个地址对应哪行源码 → 用 `arm-none-eabi-addr2line` / IDE
- 要精确栈深/最坏执行路径 → 用链接脚本 + 栈使用分析（`-fstack-usage`）或静态分析工具；本工具不猜栈深
- 要分析 `.elf` 的符号表（不是 map）→ 本工具只支持 `.map`，不宣称支持 ELF

## 命令

```bash
# 分析 map（容量从 map 的 Memory Configuration 自动取；也可手动覆盖）
python scripts/firmware_size.py analyze firmware.map

# 指定芯片 Flash/RAM 容量，超限返回 1（CI 用）
python scripts/firmware_size.py analyze firmware.map --flash 256K --ram 64K

# 看前 20 个大符号 + JSON
python scripts/firmware_size.py analyze firmware.map --top 20 --json

# 内置 GNU/Keil/IAR 三份样例自检
python scripts/firmware_size.py demo
```

容量写法：`256K`、`1M`、`64KiB`、`0x40000`、`65536` 都可以。

## 输出

- **Flash/RAM 占用**：已用 / 容量 = 百分比、余量；>100% 为 `FAIL`，≥90% 为 `WARN`
- **口径**：GNU 按顶层段（`.data` 同时计 Flash 装载与 RAM 运行）；Keil 按 `Total ROM` / `Total RW`（已含 ZI）；IAR 按 `readonly code + readonly data + readwrite data` / `readwrite data`（有独立 zero 行再叠加）
- **顶层段**：段名、地址、大小、GNU 的 LMA（有就显示）
- **Top N 符号**：按大小降序；GNU 推断值带 `*推断` 标记
- **提示**：未给容量只报占用；无独立 `.stack/.heap` 段时明确说“不能从 map 反推栈深”；GNU 推断大小不是链接器精确值

## 格式支持与口径

| 工具链 | 识别特征 | 体积口径 | 符号大小 |
|---|---|---|---|
| GNU ld（arm-none-eabi-gcc） | `Memory Configuration` / `Linker script and memory map` | 顶层段按地址/装载地址归类；`.data` 计 Flash+RAM | map 常不带 size；按同段相邻地址差推断，标 `*推断`，跨段/别名/末符号不推断 |
| Keil/ARMCC | `Image Symbol Table` / `Image component sizes` | `Total ROM`（缺省 `RO+RW`，偏大上界）；RAM=`Total RW`（已含 ZI） | `Image Symbol Table` 的十进制 size，精确 |
| IAR | `ENTRY LIST` / `*** MODULE SUMMARY` | Flash=`readonly code + readonly data + readwrite data`；RAM=`readwrite data`（有独立 zero 行再叠加） | `ENTRY LIST` 的十六进制 size，精确；支持长符号名折行 |

> 容量判断只认两类证据：map 里的 Memory Configuration，或用户显式给的 `--flash/--ram`。本工具不内置任何芯片型号的 Flash/RAM 容量，避免“以为按型号查过、其实是猜的”。

> 真实工程回归：已用 Keil ARMCC 5.06（nRF52840）、IAR EWARM 7.60（STM32F407）、GNU ld（Zephyr nRF52840 / ESP32-S3）的真实 map 验证，覆盖 `Image Symbol Table` 晚出现、`*** ENTRY LIST` 双分隔符、长符号名折行、空格千位分隔，以及 `.debug_info` 地址 0 覆盖 `text`、`.dummy` 占位段等 GNU 边界。真实 map 不随包分发，避免工程信息泄露。

## 边界（照实说）

- 只解析 `.map` 文本；不编译、不链接、不读 `.elf`、不执行用户代码。
- GNU 的符号 size 是推断值：对齐填充、别名、末符号都会让结果偏大或缺失，已在输出里标注；要精确值请用 `.elf` 的 `st_size` 或 `arm-none-eabi-nm -S`。
- GNU 的 `.debug_*`、`.comment`、`.ARM.attributes`、`.rel*` 等调试/元数据段和 `.dummy` 占位段不计入体积；否则 Zephyr 的 `.debug_info`（地址 0）会把真实 `text` 段覆盖掉。
- `.stack/.heap` 若没有独立段，map 里只有 `_Min_Stack_Size` 之类的链接符号，不能据此断言实际栈深；必须查启动文件/链接脚本，必要时做栈使用分析。
- Keil/IAR 的汇总行按各自工具链口径；不同版本字段可能有差异，认不出会明确报错，不猜。
- 体积不超 ≠ 不会跑飞：栈溢出、堆碎片、DMA 缓冲区对齐仍需单独验证。

## 自检

```text
GNU   format=gnu  flash=4864  ram=1024  expect=4864/1024 PASS
Keil  format=keil flash=4352  ram=1024  expect=4352/1024 PASS
IAR   format=iar  flash=4864  ram=1280  expect=4864/1280 PASS
自检通过：GNU/Keil/IAR 三类 map 的段占用口径全部命中。
```

公式/格式细节见 `references/map-formats.md`。