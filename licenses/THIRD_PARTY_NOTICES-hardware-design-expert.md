# THIRD_PARTY_NOTICES —— 第三方素材声明（hardware-design 专家包 v1.0.0）

> 本包自研部分（agents/、skills/ 下的脚本与知识库、README 等）适用根目录 `LICENSE`（MIT）。
> **`skills/schematic-reader/testdata/` 下的真实工程样例不属于自研部分，不适用 MIT**，逐条声明如下。
> 本文件由打包门禁 R11 强制校验（含 testdata 就必须有本文件）。

用途说明：这些文件**只作为解析器回归测试的输入样本**（离线跑解析、统计器件/网络数，验证
"七类格式引脚级解析"不是空话），**不参与任何模型训练，不作为知识库内容对外输出，也未作任何修改**。

---

## 1. `skills/schematic-reader/testdata/cadence_dat/`（pstchip.dat / pstxnet.dat / pstxprt.dat）

| 项 | 内容 |
|---|---|
| 来源 | BeagleBone Black 原理图经 Cadence PSTWRITER 23.1.0 导出的 PST 数据 |
| 证据 | 文件内标识 `BEAGLEBONEBLK_C.BEAGLEBONEBLACK(SCH_1)`、`BEAGLE_P4`、`BEAGLEBONE_P3` |
| 权利人 | BeagleBoard.org（原始设计 Gerald Coley） |
| 许可 | **CC BY-SA 4.0**（BeagleBone Black SRM 明示：design materials 采用 CC BY-SA；历史版本为 CC BY-SA 3.0） |
| 义务 | 再分发需**署名 + 标明许可 + 提供许可全文链接**；若修改并发布衍生作品，须以**相同许可**开放 |
| 本包状态 | 原样附带，未修改；保留原许可 |

- 许可全文：https://creativecommons.org/licenses/by-sa/4.0/
- 设计文件仓库：https://git.beagleboard.org/beaglebone/black

## 2. `skills/schematic-reader/testdata/eagle_sample/Pi_Wedge.sch`

| 项 | 内容 |
|---|---|
| 来源 | SparkFun "Pi Wedge" Eagle 原理图（Eagle 6.5.0） |
| 证据 | 文件内 `<description>` 含 SparkFun Electronics PCB Logo、OSHW Logo 及 SparkFun 署名 |
| 权利人 | SparkFun Electronics |
| 许可 | **CC BY-SA 4.0**（仓库 README 明示：硬件 Creative Commons ShareAlike 4.0 International；代码为 beerware/MIT） |
| 义务 | 署名 + 同许可（ShareAlike） |
| 本包状态 | 原样附带，未修改；仓库已归档（archived） |

- 仓库：https://github.com/sparkfun/Pi_Wedge
- 许可全文：https://creativecommons.org/licenses/by-sa/4.0/

## 3. `skills/schematic-reader/testdata/kicad_cm5/`（CM5_MINIMA_3.kicad_pro / .net）

| 项 | 内容 |
|---|---|
| 来源 | CM5 MINIMA rev 3.1（Raspberry Pi CM5 载板）KiCad 工程，Eeschema 10.0.0 导出网表 |
| 证据 | 网表 title_block：`company "Pierluigi Colangeli"`、`rev "3.1"`、`date "2025-06-04"` |
| 权利人 | Pierluigi Colangeli |
| 许可 | **CERN-OHL-S-2.0（强互惠 / Strongly Reciprocal）** —— 已通过 GitHub API 核实仓库 license 字段 |
| 义务 | 保留许可与署名；**修改后分发的衍生作品必须同样以 CERN-OHL-S 开放并提供来源** |
| 本包状态 | 原样附带，未修改 |

- 仓库：https://github.com/piecol/CM5_MINIMA_REV3 （镜像：IndustryAlpha/CM5_MINIMA_REV3）
- 许可全文：https://cern-ohl.web.cern.ch/ （v2 Strongly Reciprocal）

> ⚠️ 这是本包内互惠性最强的一份素材。若后续本包要对这些文件做**修改并再分发**，
> 触发 CERN-OHL-S 的完整互惠义务；仅作"解析输入、原样附带"不构成衍生作品。

## 4. `skills/schematic-reader/testdata/eprj3-format/examples/`（嘉立创 EDA 专业版 `.eprj3` 示例工程）

| 项 | 内容 |
|---|---|
| 来源 | 上游仓库 `easyeda/easyeda-eprj3-skill` 的 `examples/` 目录，原样带入（含 `blink`、`easyeda-eprj3-project` 两个真实工程） |
| 证据 | GitHub API 核实该仓库 `license.spdx_id = MIT`（main 分支，commit `40c94e1`）；许可全文随附于 `UPSTREAM_LICENSE-MIT.txt` |
| 权利人 | Copyright (c) 2026 easyeda-eprj3-skill contributors（EasyEDA / 嘉立创官方组织下的仓库） |
| 许可 | **MIT**（宽松许可，允许商用、修改、再分发，仅需保留版权声明与许可全文） |
| 义务 | 保留上述版权声明与 MIT 许可全文 |
| 本包状态 | 原样附带，未修改；已逐文件带入 upstream 的 MIT LICENSE，可**逐字节向上游核验** |

- 仓库：https://github.com/easyeda/easyeda-eprj3-skill
- 本目录许可全文：`UPSTREAM_LICENSE-MIT.txt`（与上游根目录 `LICENSE` 一致）

### 4.1 替换记录（2026-10-24）

替换前本目录放的是一份**来源不明**的 `eprj3-example.eprj3`：文件内含 `JLCPCB` 标识与
真实商品器件型号（`CR0201-FW-4701GLF`、`SMMS0850-100M` 等），md5 与所有 easyeda 公开仓库
的示例工程**均不匹配**，且随附不出任何 license —— 属于"许可未明示 = 默认保留所有权利"。

核实过程：intro 引用的 `easyeda/easyeda-pro-file-format` 与 `easyeda/easyeda-pro-format-skill`
均已 301 重定向（→ `easyeda/easyeda-file-format`，**无 license**；→ `easyeda/easyeda-format-skill`，
MIT 但 content 全是 .md 文档、**不含工程文件**），两条路都拿不到授权；而 `easyeda-eprj3-skill`
是本 skill 的同类项目且自带 MIT 授权的真实 eprj3 工程，可直接替代。

覆盖对比（同一解析器实测，未退化）：

| | 替换前（来源不明） | 替换后（MIT 上游） |
|---|---|---|
| 原理图页数 | 3 | 3（`easyeda-eprj3-project` 2 + `blink` 1） |
| 器件数 | 12 | 15 |
| 命名网覆盖 | **0（该分支完全没触发）** | **1（`blink` 触发了 WIRE NET 分支）** |
| `.evar` 变体文件 | 有 | 有（`blink`） |
| PCB `.epcb2` / 拼板 `.epan2` | 有 | 有 |

## 5. `skills/schematic-reader/testdata/beaglebone_black.netlist.json`（Universal Netlist JSON v2 网表）

| 项 | 内容 |
|---|---|
| 来源 | **本包自产**：由本包 `cadence_dat_parse.py export-json` 从第 1 项的 BeagleBone Black PST 三件套（Cadence PSTWRITER 23.1.0 导出数据）转换得到 |
| 证据 | 文件 `metadata.origin.source.vendor = "Cadence"`、`rootDrawing = "BEAGLEBONEBLK_C"`；可由仓库内决定脚本重算复现（确定性导出：排序后 sha256 软哈希） |
| 权利人 | 衍生自 BeagleBoard.org（原始设计 Gerald Coley）的 CC BY-SA 4.0 素材 |
| 许可 | **CC BY-SA 4.0**（随派生关系继承第 1 项的许可与义务） |
| 义务 | 署名 + 标明许可 + 提供许可全文链接；修改后发布衍生作品须同许可开放 |
| 本包状态 | 自产衍生文件，非第三方直接散播 |

- 许可全文：https://creativecommons.org/licenses/by-sa/4.0/
- 重算命令：`python skills/schematic-reader/scripts/cadence_dat_parse.py skills/schematic-reader/testdata/cadence_dat export-json --out <path>`

### 5.1 替换记录（2026-10-24）

替换前本项放的是 `pca10056.netlist.json` —— 源自 Nordic Semiconductor nRF52840 DK（PCA10056）
Altium 参考设计的派生网表。核实结论：Nordic 官网 nRF52840 DK 下载页的 **Hardware files**
下载项旁**未标注任何 license 条款**；Nordic 的 5-clause BSD 风格许可只约束其**软件**
（SDK/示例代码），不适用于硬件参考设计，再分发授权无从取得，是这一轮条款最不明确的一份。

处置：删除该文件的同时，**没有走"合成样例"降质路线**，而是用代码中已有的 CC BY-SA 4.0
数据自导出一份——规模反而更大、且可被 netlist_json.py 全子命令正常查询：

| | 替换前（Nordic PCA10056） | 替换后（BeagleBone Black 自导出） |
|---|---|---|
| 器件数 | 344 | **385** |
| 网络数 | 236 | **312** |
| xnet 串联穿透 | — | **实测命中**（VBUS ⟲ FB7 ⟲ USB1_PWR ⟲ FB8 ⟲ USB1_VBUS） |
| 许可 | 条款未明示 | CC BY-SA 4.0（继承已有合规素材） |

---

## 汇总

| 素材 | 许可 | 可否随 MIT 包分发 | 处理 |
|---|---|---|---|
| cadence_dat（BeagleBone Black） | CC BY-SA 4.0 | 可（署名+同许可，该文件自身不适用 MIT） | 已声明，保留 |
| Pi_Wedge.sch（SparkFun） | CC BY-SA 4.0 | 可（同上） | 已声明，保留 |
| CM5_MINIMA_3（Colangeli） | CERN-OHL-S-2.0 | 可（原样附带不触发互惠；修改分发触发） | 已声明，保留 |
| eprj3 示例工程 | **MIT**（easyeda-eprj3-skill） | 可（保留版权声明即可） | 已完成：替换为可溯源的上游原件 |
| 通用网表样例 | **CC BY-SA 4.0**（自导出） | 可（同上） | 已完成：替换 Nordic 派生网表 |

> 说明：把不同许可的文件放在同一个分发包里，属于"聚合分发（aggregate）"，
> 通行做法是**各文件保留自身许可与署名**，不要求整个包改成同一许可——本文件即按此办理。
>
> **当前包内已无"许可未明示 / 未取得授权"的第三方素材。**
> 上一版遗留的两处"待确认"已通过"换成明确许可的同类素材"闭环，且未损失（多数还提升了）
> 真实工程回归覆盖。
>
> 遗留说明：`run_regression.py` 中有少数路径指向**包内并不存在**的样例
> （Altium `.PrjPCB`、矢量 PDF、`.SchDoc` 等），均为"使用者自备资产"的可选用例，
> 走 skip() 机制记 SKIP 不记 FAIL，本包不分发这些文件。