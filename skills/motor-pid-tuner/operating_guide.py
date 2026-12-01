# -*- coding: utf-8 -*-
"""整定实操指引（operating-guide 模式）：辨识→验算→试转→微调四步实操流程。

桥接"算出参数"到"电机转起来"：每步给可执行命令、观察现象、判据与微调方向。
加入 main.py 模式分发的 operating-guide 分支。"""
import json


def operating_guide(loop_type="current", motor_source="preset", preset_name=None):
    """四步实操流程指引。loop_type: current/speed/position"""
    steps = []

    # ===== 第 0 步：前置确认（通电前）=====
    steps.append({
        "step": "0 前置确认（不上电）",
        "actions": [
            "接线核对：相序（U/V/W 对应关系）、编码器 Z 脉冲对齐记录、母线电压等级",
            "保护先行：过流硬件阈值设为额定 ×2~3（先于软件生效），软件限流 = 额定",
            "确认 driver 板 PWM 死区已配置（互锁死区 ≥ MOS 关断时间 ×1.5）",
        ],
        "pass_criteria": "接线图与实物一致；保护参数已写入并保存",
        "fail_action": "接线不一致 → 先对齐再上电，禁止'先上电看现象'",
    })

    # ===== 第 1 步：参数获取 =====
    if motor_source == "preset" and preset_name:
        steps.append({
            "step": "1 参数获取（preset 库）",
            "cmd": f"python main.py --mode preset --preset-name {preset_name}",
            "note": "preset 库参数作为**初值**——同型号电机的出厂差异（磁链温漂、绕组公差）仍需第 2 步验算",
        })
    else:
        steps.append({
            "step": "1 参数获取（实测辨识）",
            "cmd": "注入法测 Rs/Ls：LCR 表或电压注入法；磁链：反电动势常数反算（Ke → psi_f = Ke/(√3·p·ω)）",
            "note": "离线辨识精度 ±10% 内可用；转动中在线 RLS 需要基础参数先大致正确（鸡生蛋问题，用预设初值起步）",
        })

    # ===== 第 2 步：验算（纸上校验）=====
    loop_cmd = {
        "current": ("python main.py --mode current --rs <Rs> --ls <Ls> --bw <带宽>",
                    "带宽取建议值：python main.py --mode suggest-bw --pwm-freq <kHz>"),
        "speed": ("python main.py --mode speed --j <J> --kt <Kt> --bw <带宽>",
                  "速度环带宽 ≤ 电流环带宽 / 5~10（带宽比校验：python main.py --mode suggest-bw 看 validate）"),
        "position": ("python main.py --mode position --j <J> --kt <Kt> --bw <带宽>",
                     "位置环带宽 ≤ 速度环带宽 / 3~5"),
    }
    cmd, note = loop_cmd.get(loop_type, loop_cmd["current"])
    steps.append({
        "step": "2 验算（先算后转，禁止直接上电调）",
        "cmd": cmd,
        "check": [
            "带宽比：电流/速度/位置三级递减（违反 → 先修带宽分配再继续）",
            "Kp/Ki 数值 sanity：电流环 Kp = Ls·bw（亨利×弧度），Ki = Rs·bw——量级不对说明参数录错",
            "离散化检查：python main.py --mode discretize --kp --ki --ts <PWM 周期>——离散后稳定性",
        ],
        "note": note,
    })

    # ===== 第 3 步：试转（低压小限流）=====
    if loop_type == "current":
        steps.append({
            "step": "3 试转（电流环）",
            "actions": [
                "母线电压降到额定的 30~50%（可编程电源限流）",
                "d 轴给小电流（10% 额定）锁转子——验证电流方向与编码器方向一致",
                "给阶跃指令（10%→50%→100% 额定，逐级），示波器抓相电流",
            ],
            "observe": [
                "阶跃响应：上升沿无超调/振荡 → 参数合适；振铃 → 带宽偏高或 Rs/Ls 误差",
                "稳态误差：直流偏置 → 检查零点漂移/偏置标定（offset 标定重跑）",
                "三相是否对称：不对称 → 采样电阻/运放增益差异（per-phase 校准）",
            ],
            "tune": [
                "响应慢（爬升）→ 带宽提高 20% 重算（回第 2 步）",
                "振铃/超调 > 20% → 带宽降 20%，或 Ki 降 30%（积分拖尾）",
                "稳态有静差 → Ki 增大（但要监测相位裕度）",
            ],
        })
    elif loop_type == "speed":
        steps.append({
            "step": "3 试转（速度环，电流环已稳）",
            "actions": [
                "速度指令斜坡给入（禁止阶跃直给全速——机械冲击+电流环饱和）",
                "从 20% 额定转速起步，逐级上到目标转速",
                "记录转速反馈波形（编码器 M 法测速的量化噪声要先了解）",
            ],
            "observe": [
                "稳态波动：编码器量化噪声是正常的（M 法 ±1 计数），滤掉高频后再判稳",
                "负载突变响应：突加/突卸负载，看恢复时间与最大跌落",
                "低速爬行/抖动 → 检查编码器分辨率与低速端转矩脉动",
            ],
            "tune": [
                "超调大 → 速度环 Kp 降 20% 或加前馈（feedforward 模式）",
                "抗扰恢复慢 → Kp 升 20%（每次只动一个参数）",
                "稳态静差 → Ki 增（注意积分饱和——antiwindup 模式）",
            ],
        })
    else:  # position
        steps.append({
            "step": "3 试转（位置环，速度环已稳）",
            "actions": [
                "小角度阶跃（±10° 量级）验证定位",
                "连续运动轨迹（梯形/S 曲线）验证跟随误差",
            ],
            "observe": ["跟随误差峰值", "到位后有无振荡", "换向点平稳性"],
            "tune": ["跟随误差大 → 位置环 Kp 升或加速度前馈", "到位振荡 → 位置环 Kp 降 + 检查机械间隙"],
        })

    # ===== 第 4 步：微调与固化 =====
    steps.append({
        "step": "4 微调与固化",
        "actions": [
            "每次只动一个参数，记录前后波形（盲调=浪费时间）",
            "参数窗口确认：Kp/Ki 各 ±30% 扫一遍，确认工作点不在稳定边界",
            "温度复验：电机热态（绕组 Rs 升 30%）下重跑阶跃——温漂敏感的环路要留裕量",
            "最终参数写代码：python main.py --mode code --loop <环路> --kp --ki --platform-choice",
        ],
        "pass_criteria": "全工况（空载/负载/温度）阶跃超调 <20%，稳态误差 <1%，无误保护动作",
        "fail_action": "扫参后找不到稳定窗口 → 回第 2 步查参数辨识精度（±10% 误差会让稳定域收窄）",
    })

    return {
        "mode": "operating-guide",
        "loop_type": loop_type,
        "principle": "先算后转、逐级加量、单参数微调、热态复验",
        "steps": steps,
        "cross_check": [
            "诊断：python main.py --mode diagnose --symptom '<现象>'",
            "参数库：python main.py --mode preset --preset-name <型号>",
            "带宽比：python main.py --mode suggest-bw --pwm-freq <kHz>",
        ],
    }
