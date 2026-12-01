# FOC 决策树检索样例（search 过流）

- 复现命令：`python skills/embedded-foc-diagnose/scripts/foc_trees.py search 过流`（在专家包根目录执行）
- 生成：2026-11-05 · 真实工具运行输出（非手写样例）
- 说明：JSON 输出含命中树/路径/取证动作/判定，先取证后调参

## 真实输出

```
{
  "query": "过流",
  "hits": [
    {
      "tree": "overcurrent",
      "tree_title": "电机一转就过流 / 上电即过流",
      "path": "overcurrent > overcurrent > oc-static",
      "score": 3.0,
      "title": "静态就过流（还没转）",
      "symptom": "上电或使能瞬间即报过流，转子未动",
      "action": "示波器单次触发抓相电流 + ADC 原始码；断开功率级量采样电阻压降",
      "verdict": "区分采样链路假信号 vs 功率级真电流",
      "fixes": [],
      "refs": [
        "awesome-FOC 25问 Q13/Q14 + 《炸管是结果，不是原因》"
      ]
    },
    {
      "tree": "overcurrent",
      "tree_title": "电机一转就过流 / 上电即过流",
      "path": "overcurrent > overcurrent",
      "score": 2.0,
      "title": "电机一转就过流 / 上电即过流",
      "symptom": "",
      "action": "",
      "verdict": "",
      "fixes": [],
      "refs": [
        "awesome-FOC 25问 Q13/Q14 + 《炸管是结果，不是原因》"
      ]
    },
    {
      "tree": "overcurrent",
      "tree_title": "电机一转就过流 / 上电即过流",
      "path": "overcurrent > overcurrent > oc-spin",
      "score": 2.0,
      "title": "一转就过流（转起来才触发）",
      "symptom": "静止正常，一使能闭环转动立刻过流",
      "action": "抓相电流波形看对称性 → 查采样时刻 → 查电角度 → 查周期性（偏心）",
      "verdict": "进入采样时序/电角度/偏心分支",
      "fixes": [],
      "refs": [
        "awesome-FOC 25问 Q13/Q14 + 《炸管是结果，不是原因》"
      ]
    },
    {
      "tree": "overcurrent",
      "tree_title": "电机一转就过流 / 上电即过流",
      "path": "overcurrent > overcurrent > oc-static > oc-real-mech",
      "score": 2.0,
      "title": "真过流：机械堵转/绕组问题",
      "symptom": "断开负载过流消失；或相电阻/绝缘异常",
      "action": "量相电阻三相对称性；手转转子感受卡滞",
      "verdict": "机械/绕组侧问题，控制侧无责",
      "fixes": [
        "排查机械卡滞/轴承",
        "铭牌参数与驱动匹配核对（电压/电流等级）"
      ],
      "refs": [
        "awesome-FOC 25问 Q13/Q14 + 《炸管是结果，不是原因》"
      ]
    },
    {
      "tree": "overcurrent",
      "tree_title": "电机一转就过流 / 上电即过流",
      "path": "overcurrent > overcurrent > oc-spin > oc-periodic-ecc",
      "score": 2.0,
      "title": "周期性尖峰过流（编码器偏心）",
      "symptom": "规律性尖峰触发过流，尖峰频率与转角周期相关",
      "action": "尖峰频率对照转角周期；盘车看编码器角度平顺度",
      "verdict": "编码器偏心/打滑——机械安装问题",
      "fixes": [
        "换机加工支架/应力释放/核气隙"
      ],
      "refs": [
        "awesome-FOC 25问 Q13"
      ]
    },
    {
      "tree": "sensorless",
      "tree_title": "无感失效（低速丢步 / 启动失败 / 切换失败）",
      "path": "sensorless > sensorless > sl-handover",
      "score": 1.0,
      "title": "开环→闭环切换失败",
      "symptom": "I/F 平稳，一切闭环就抖动/过流/失步",
      "action": "核对切换瞬间：观测器角度与 I/F 强拖角度的差值是否在收敛范围，电流给定是否连续过渡",
      "verdict": "切换策略缺平滑过渡（角度差太大直接硬切）",
      "fixes": [
        "加切换滞环：角度差收敛阈值内才切，切后给定做斜坡过渡",
        "切换点选在中高速（观测器信噪比可信区）"
      ],
      "refs": [
        "awesome-FOC《两条物理边界，别当参数问题调》"
      ]
    },
    {
      "tree": "loop-timing",
      "tree_title": "电流环跑不完 / 中断时序超预算",
      "path": "loop-timing > loop-timing > lt-budget",
      "score": 1.0,
      "title": "环周期超预算",
      "symptom": "电流环实际执行时间超标，波形毛刺、带宽上不去",
      "action": "用 GPIO 翻转 + 示波器量中断实际占用时间；逐项减法：把中断里的非核心操作全部挪走",
      "verdict": "中断里塞了多少东西，一算就知道环还活不活着",
      "fixes": [
        "中断里只留：读 ADC → Clarke/Park → PI → SVPWM 写出，其余全挪出",
        "日志/浮点打印放低优先级任务或 DMA 后台"
      ],
      "refs": [
        "awesome-FOC《时序预算先算账，再写代码》"
      ]
    },
    {
      "tree": "loop-timing",
      "tree_title": "电流环跑不完 / 中断时序超预算",
      "path": "loop-timing > loop-timing > lt-preempt",
      "score": 1.0,
      "title": "FOC 被其他中断打断（意图=FOC 时机）",
      "symptom": "偶发电流毛刺/角度跳变，与某外设中断时间相关",
      "action": "核对 NVIC 优先级分组：FOC PWM 中断应为最高（或受保护临界区）；量最坏抢占延迟",
      "verdict": "FOC 调度时机被破坏——按意图锚定归电机域",
      "fixes": [
        "FOC 中断优先级拉最高",
        "其他中断统一降级，或用临界区保护 FOC 关键段"
      ],
      "refs": [
        "awesome-FOC《时序预算先算账，再写代码》"
      ]
    },
    {
      "tree": "power-stage",
      "tree_title": "功率级（炸管/自举/栅极振铃/双脉冲/保护设计）",
      "path": "power-stage > power-stage > ps-blowup",
      "score": 1.0,
      "title": "一上使能就过流/炸管",
      "symptom": "使能瞬间过流甚至炸管，机械没卡死",
      "action": "先不通电：查焊接、桥臂短路；低压直流+限流供电别直接上满母线；再按配置层→自举→死区顺序查",
      "verdict": "按顺序查：配置（极对数/sign/Park 符号）→ 自举充电时序 → 死区与逻辑",
      "fixes": [
        "启动先开下桥臂几十~几百 ms 给自举电容充满（自举二极管反向耐压也查）",
        "配置层最先排（成本最低）：极对数、采样 sign、Park 符号",
        "零位角差 180° 的直轴冲击也炸管——先对准再使能",
        "炸管鉴别：G-S 短路=过压击穿；别换管就上电（炸管是结果不是原因）"
      ],
      "refs": [
        "awesome-FOC 25问 Q14",
        "《炸管是结果，不是原因》"
      ]
    },
    {
      "tree": "power-stage",
      "tree_title": "功率级（炸管/自举/栅极振铃/双脉冲/保护设计）",
      "path": "power-stage > power-stage > ps-protection-design",
      "score": 1.0,
      "title": "堵转/过流保护设计（硬件先行）",
      "symptom": "保护怎么设计，软件轮询行不行",
      "action": "先给结论：软件轮询毫秒级太慢，百安级堵转几 ms 热坏管子——不行",
      "verdict": "硬件比较器两级阈值：2~3 倍额定触发软件限流降额；5~8 倍触发独立于 MCU 的硬件瞬间关断",
      "fixes": [
        "过流是急性病：超额定峰值 150%~200% 必须 ms 级保护",
        "保护动作策略分级：重物场景先断电还是先保位按安全要求定",
        "误报漏报权衡：阈值卡极限=误报频发；从没触发过=等于没有",
        "诱因库核对：机械卡阻/相间短路/模块击穿/霍尔漂移误报/加速过短"
      ],
      "refs": [
        "awesome-FOC 25问 Q16"
      ]
    },
    {
      "tree": "encoder-align",
      "tree_title": "编码器/霍尔/位置反馈（对齐/偶发反转/偏心过流/霍尔专项）",
      "path": "encoder-align > encoder-align",
      "score": 1.0,
      "title": "编码器/霍尔/位置反馈（对齐/偶发反转/偏心过流/霍尔专项）",
      "symptom": "",
      "action": "",
      "verdict": "",
      "fixes": [],
      "refs": [
        "awesome-FOC 25问 Q12/Q13 + 《编码器零点对齐：先确认吸没吸反》"
      ]
    },
    {
      "tree": "encoder-align",
      "tree_title": "编码器/霍尔/位置反馈（对齐/偶发反转/偏心过流/霍尔专项）",
      "path": "encoder-align > encoder-align > ea-align-proc",
      "score": 1.0,
      "title": "零点对齐标准流程",
      "symptom": "增量编码器/磁编码器零点标定",
      "action": "注 d 轴电流吸零位 → 读数清零；磁编码器机械对齐后存偏移量",
      "verdict": "对齐电流按能 hold 住最恶劣负载整定（不是 datasheet 最小值）",
      "fixes": [
        "标定前开环强拖 1~2 圈（防卡 180° 反位）",
        "垂直轴/抱闸：先松闸再对齐，时序别反",
        "对齐完用双向小电流验证（正负 iq 都出对称力矩）"
      ],
      "refs": [
        "awesome-FOC《编码器零点对齐》",
        "25问 Q12"
      ]
    },
    {
      "tree": "encoder-align",
      "tree_title": "编码器/霍尔/位置反馈（对齐/偶发反转/偏心过流/霍尔专项）",
      "path": "encoder-align > encoder-align > ea-hall",
      "score": 1.0,
      "title": "霍尔专项（斜坡反向/相角配置）",
      "symptom": "霍尔电机转起来斜坡反向、换相错乱",
      "action": "按根因顺序查：安装相位偏差 → 换相表映射错 → 电角度/机械角度混淆（换相点偏 180°）→ PWM 极性反",
      "verdict": "霍尔 60°/120° 相角先确认：120° 电机中间霍尔反装 180°；三霍尔互差 120° 电角度",
      "fixes": [
        "核对霍尔相角类型（60° vs 120°）与安装",
        "换相表按实测霍尔序列重排",
        "FOC 用霍尔做连续角度：跳变沿做绝对校准，间隔内速度积分外推"
      ],
      "refs": [
        "awesome-FOC 25问 Q12"
      ]
    },
    {
      "tree": "encoder-align",
      "tree_title": "编码器/霍尔/位置反馈（对齐/偶发反转/偏心过流/霍尔专项）",
      "path": "encoder-align > encoder-align > ea-eccentric",
      "score": 1.0,
      "title": "周期性电流尖峰/莫名过流（偏心）",
      "symptom": "运行中有规律尖峰，机械没卡死、参数没动过",
      "action": "尖峰频率对照电机转角周期；手动盘车读编码器角度看单调性与平顺度",
      "verdict": "磁编码器支架偏心/气隙/磁铁打滑——机械安装问题伪装成电气问题",
      "fixes": [
        "3D 打印支架换机加工整体接触支架",
        "电缆做应力释放（拉扯会移磁铁）",
        "核对气隙与垫片固定"
      ],
      "refs": [
        "awesome-FOC 25问 Q13"
      ]
    },
    {
      "tree": "emc-functional-safety",
      "tree_title": "EMC 整改 / 功能安全 / 通信离线（L6 工程交付）",
      "path": "emc-functional-safety > emc-functional-safety > fs-fault-handling",
      "score": 1.0,
      "title": "功能安全与故障分级",
      "symptom": "控制器出故障软件怎么处理，ASIL/FTTI 怎么落",
      "action": "监控框架：10~20kHz 控制循环监控三相电流/母线电压电流/12V/结温/绕组温度/位置信号合理性",
      "verdict": "三级分级：一级立即安全关断（硬件过流/短路/严重超速）；二级降功率+报警；三级限制功能+提示",
      "fixes": [
        "FTTI 量化：从故障发生到进入安全状态的时间窗（例：高压互锁采集周期 ≤10ms）",
        "采样三层防护：隔离放大器+ΣΔ/RC 滤波+TVS/软件交叉验证",
        "安全机制：锁步核/内存保护/时间监控/程序流监控；故障后跛行（limp home）降功率不趴窝",
        "故障注入 FIT 验'出错了会怎样'（四类：内存/通信/时序/软件）"
      ],
      "refs": [
        "awesome-FOC 25问 Q19"
      ]
    }
  ]
}
```