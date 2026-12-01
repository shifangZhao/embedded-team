/**
 * @file    foc_transform.h
 * @brief   FOC 坐标变换模块（Clarke / Park / 逆变换，浮点版）
 *
 * 适用：FOC 电流环的坐标变换链（三相电流 → αβ → dq → αβ → 三相电压）。
 * 设计约定：
 *  - 无动态内存、无查表依赖，可直接在 ISR 中调用（纯计算）；
 *  - Clarke 采用等幅值变换（power-invariant：α = (2a - b - c)/3）——
 *    与 SVPWM 模板的电压口径一致；用等功率变换的话 Kp/Ki 要按 √(3/2) 重算；
 *  - Park/逆 Park 的 sin/cos 由调用方传入（来自编码器角度或观测器），
 *    本模块不负责角度来源——解耦后无感/有感切换不用改这里；
 *  - 依赖 libm 的 sinf/cosf；主频紧张可在调用方做查表（注释见 .c）；
 *  - 符号约定：q 轴超前 d 轴 90°（电角度），正 iq 出正 torque（PMSM 常规）。
 *
 * 使用示例：
 * @code
 *      // 电流环中断里（theta 为电角度 rad，来自编码器或观测器）：
 *      float alpha, beta, id, iq, valpha, vbeta;
 *      clarke(ia, ib, ic, &alpha, &beta);
 *      park(alpha, beta, theta, &id, &iq);
 *      // ... PI 控制，输出 vd / vq ...
 *      ipark(vd, vq, theta, &valpha, &vbeta);
 *      svpwm_update(valpha, vbeta, vbus, duty);   // 接 SVPWM 模板
 * @endcode
 */
#ifndef FOC_TRANSFORM_H
#define FOC_TRANSFORM_H

#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * @brief  Clarke 变换（等幅值）：三相 → αβ 静止两相
 * @param  ia/ib/ic  三相电流（A）；ic 可传 0 并配合 foc_clarke_2phase 用两相重构
 * @param  out_alpha/out_beta  αβ 分量
 */
void clarke(float ia, float ib, float ic, float *out_alpha, float *out_beta);

/** @brief 两相简化 Clarke（三电阻/双电阻采样：已知 ia、ib，ic = -ia-ib 推出） */
void clarke_2phase(float ia, float ib, float *out_alpha, float *out_beta);

/** @brief Park 变换：αβ（静止）→ dq（旋转，随转子）；theta 为电角度（rad） */
void park(float alpha, float beta, float theta, float *out_d, float *out_q);

/** @brief 逆 Park 变换：dq（旋转）→ αβ（静止）——电压环输出侧 */
void ipark(float d, float q, float theta, float *out_alpha, float *out_beta);

#ifdef __cplusplus
}
#endif

#endif /* FOC_TRANSFORM_H */
