# 第三方声明

本仓库是 Qoder 市场插件 embedded-team 的多宿主发行版（OpenCode / Claude Code / Qoder / Cursor / Codex）。第三方内容保留原许可与署名；根目录 `LICENSE` 只覆盖本项目新增部分，不改变上游许可。

> `licenses/` 内文件提到的“根目录 LICENSE”指上游专家包自身的许可，不是本仓库根目录的 `LICENSE`。

## 1. 上游专家包

| 项 | 内容 |
| --- | --- |
| 组件 | embedded-team（路由 + 四位专家 + 19 个工具技能），包内标注 v1.0.0 |
| 作者 | fangcun |
| 许可 | MIT |
| 版权声明 | `Copyright (c) 2026 fangcun` |
| 本仓库范围 | `adapters/opencode/`、`skills/`、`tools/`、`resources/`、`samples/`，以及 `licenses/LICENSE-*.txt` |
| 修改 | 拆出 OpenCode 外壳并抽取宿主无关提示词；适配各宿主路径与字段；工具脚本与技能知识库正文未改 |
| 许可原文 | `licenses/LICENSE-embedded-firmware-dev-expert.txt`、`LICENSE-embedded-protocol-expert.txt`、`LICENSE-motor-control-expert.txt`、`LICENSE-hardware-design-expert.txt` |

## 2. 上游包内的第三方素材

以下文件只作解析器回归输入，原样附带、未修改，不适用 MIT，各保留自身许可：

| 素材 | 位置 | 权利人 | 许可 |
| --- | --- | --- | --- |
| BeagleBone Black PST 数据 | `skills/schematic-reader/testdata/cadence_dat/` | BeagleBoard.org（原始设计 Gerald Coley） | CC BY-SA 4.0 |
| Pi Wedge 原理图 | `skills/schematic-reader/testdata/eagle_sample/Pi_Wedge.sch` | SparkFun Electronics | CC BY-SA 4.0 |
| CM5 MINIMA 网表 | `skills/schematic-reader/testdata/kicad_cm5/` | Pierluigi Colangeli | CERN-OHL-S-2.0 |
| 嘉立创 EDA 示例工程 | `skills/schematic-reader/testdata/eprj3-format/examples/` | easyeda-eprj3-skill contributors | MIT |
| BeagleBone 派生网表 | `skills/schematic-reader/testdata/beaglebone_black.netlist.json` | 衍生自 BeagleBoard.org | CC BY-SA 4.0 |

完整条款、证据链与分发义务见 `licenses/THIRD_PARTY_NOTICES-hardware-design-expert.md`。修改后分发上述 CC BY-SA / CERN-OHL-S 素材会触发同许可开放义务。

## 3. 本项目新增部分

`adapters/` 下各宿主外壳、`core/`、`adapter.json`、`scripts/`、README、根许可与声明，按根目录 `LICENSE`（MIT，shifangZhao）发布。逐路径归属见 `ATTRIBUTION.md`。
