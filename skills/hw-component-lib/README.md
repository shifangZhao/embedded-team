# hw-component-lib —— 器件选型库

嵌入式常用器件选型与替代评估：6 大类 16 型，每型带关键参数、替代候选、实战注意点；
附替代评估三步框架（引脚兼容→参数覆盖→软件影响）。缺型号诚实说明，不编参数。

## 快速上手

```bash
python scripts/complib.py parts              # 6 大类
python scripts/complib.py list               # 16 型速览
python scripts/complib.py search IMU         # 关键词检索
python scripts/complib.py alt STM32F103C8T6  # 替代候选 + 三步评估框架
```

## 详细文档

覆盖类别明细、三步评估框架、边界说明见 [SKILL.md](SKILL.md)。

---
license: MIT | author: fangcun