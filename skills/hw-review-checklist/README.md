# hw-review-checklist —— 硬件审查清单

硬件工程师的"判断力"：9 大类 34 项审查清单，每项带严重级别（必改/待确认/提示）、
具体查法（schematic-reader/hw-calc 命令）与依据出处。附审查报告三档模板。

## 快速上手

```bash
python scripts/checklist.py stats            # 全貌
python scripts/checklist.py show power       # 通读某类
python scripts/checklist.py search 晶振      # 关键词检索
python scripts/checklist.py report           # 审查报告模板
```

## 配合

schematic-reader（取事实）+ hw-calc（算数值）+ 本清单（下判断）= 完整审查链。

## 详细文档

9 大类明细、审查工作流、级别口径见 [SKILL.md](SKILL.md)。

---
license: MIT | author: fangcun