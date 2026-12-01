# .map 格式与体积口径

> 目标：把“体积”说清楚，而不是给一个看起来精确、其实口径不明的数字。所有容量判断都来自 map 的 Memory Configuration 或用户显式参数。

## GNU ld（arm-none-eabi-gcc / ld）

典型结构：

```text
Memory Configuration

Name             Origin             Length             Attributes
FLASH            0x08000000         0x00100000         xr
RAM              0x20000000         0x00020000         xrw

Linker script and memory map

.text           0x08000000     0x1200
 .text          0x08000130       0x40 main.o
                0x08000130                main
.rodata         0x0800043c       0x24 main.o
.data           0x20000000      0x1c8
.bss            0x200001c8      0x5c0
```

### 段

- 顶层段行：`^\s*([A-Za-z_.][\w.$]*)\s+(0xADDR)\s+(0xSIZE)(?: load address 0xLMA)?\s*$`；`COMMON`/`heap`/`stack` 等不带点的段名也识别。
- 带 `main.o` 等尾随文件的是输入段，不当作顶层段（否则会重复计数）。
- 被更大段完整包含的子段会被剔除（例如 `.isr_vector` 在 `.text` 内），避免 `.text + .isr_vector` 双算。
- 调试/元数据/占位段不参与体积和符号推断：`.debug_*`、`.zdebug_*`、`.comment`、`.ARM.attributes`、`.rel*`、`.symtab` 等；`.dummy` 占位段也不算实际占用。真实 Zephyr map 的 `.debug_info` 地址是 0，若不剔除会覆盖整个 `text`，把 Flash 算成 debug 大小。

### 体积口径

- Flash：`.text`、`.rodata`、`.data`（初始化数据装载在 Flash）、`.isr_vector`、`.init`、`.fini`；有 Memory Configuration 时优先按 LMA/地址落在 `flash` 区域判断。
- RAM：`.data`、`.bss`、`.heap`、`.stack`、`COMMON`、`.noinit`；有 Memory Configuration 时优先按地址落在 `ram` 区域判断。
- `.data` **同时**出现在 Flash（装载镜像）与 RAM（运行占用），这是有意口径，不是重复统计错误。
- `Memory Configuration` 的 `xr` 归 Flash，`xrw` 归 RAM；名称含 FLASH/ROM 或 RAM 也作为兜底。

### 符号大小

GNU map 的符号行通常只有地址：

```text
0x08000130                main
0x08000170                mpu6050_read
```

本工具按**同段内下一个符号地址 − 当前地址**推断大小，并标 `*推断`：

- 最后一个符号：不推断（没有下一个）
- 同址多符号：视为别名，不推断
- 跨段：不推断（否则会把下一段首地址当成大小）
- 推断值超过所属段大小：不推断

因此 GNU 的 Top 符号大小只能用于“谁可能是大块头”的排查，不是链接器精确值；精确值用 `.elf` 的 `st_size` 或 `arm-none-eabi-nm -S`。

## Keil / ARMCC

典型结构：

```text
Image Symbol Table
    main                            0x08000000   Thumb Code   256  main.o(.text)
    raw_buf                         0x20000000   Data         512  main.o(.bss)

Total RO  Size (Code + RO Data)                 4096 ( 4.00kB)
Total RW  Size (RW Data + ZI Data)              1024 ( 1.00kB)
Total ROM Size (Code + RO Data + RW Data)       4352 ( 4.25kB)
```

- 符号行：名字 + 8 位十六进制地址 + `Thumb Code/ARM Code/Code/Data/Zero/Section` + 十进制 size + 对象。
- Flash = `Total ROM`；若没有该行，用 `Total RO + Total RW`（此时 RW 含 ZI，是偏大的上界，输出会保留口径说明）。
- RAM = `Total RW`（ARMCC 的 `Total RW Size` 已经是 `RW Data + ZI Data`，不能再加 `Total ZI`；只有缺 `Total RW` 时才用 `Total ZI`）。
- 没有 `Image Symbol Table` 的裁剪 map 仍可读汇总行，但 Top 符号为空；输出会注明。
- 真实 Keil map 的 `Image Symbol Table` 常在几十 KB 的 `Section Cross References` 之后，格式识别不能只看文件头；本工具扫描全文。

## IAR

典型结构：

```text
ENTRY LIST
    main                    0x08000000   0x100  Code  Gb  main.o [1]
    raw_buf                 0x20000000   0x200  Data  Gb  main.o [1]

*** MODULE SUMMARY
    4096 bytes of readonly code memory
     512 bytes of readonly data memory
     256 bytes of readwrite data memory
    1024 bytes of readwrite zero
```

- 真实 IAR 表头是 `*** ENTRY LIST`，下一行还会有一个单独的 `***` 分隔符；不能把第二个 `***` 当成列表结束。
- 长符号名会折行：名字单独一行，下一行缩进给地址/size/类型；解析时用“待定名字 + 续行”拼接。
- 符号行：名字 + 地址 + 十六进制 size + 类型 + 对象；取 `ENTRY LIST` 到真正结束的 `***` 之间。
- 汇总行的千位分隔可能是空格（如 `7 566 bytes`），解析时先去掉空格再转整数。
- Flash = `readonly code + readonly data + readwrite data`。
- RAM = `readwrite data`，有独立 `readwrite zero` 汇总行时再叠加。

## 不做什么

- 不读 `.elf`、不调用 `size/nm/readelf`、不编译。
- 不根据芯片型号自动填容量；必须由 map 或用户给。
- 不把 `_Min_Stack_Size` 当成实际栈使用量，也不估算最坏栈深。
- 认不出格式直接报 `E_MAP`，不猜一个体积数字。