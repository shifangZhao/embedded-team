/**
 * @file    foc_transform.c
 * @brief   FOC 坐标变换实现（Clarke 等幅值 / Park / 逆 Park）
 */
#include "foc_transform.h"
#include <math.h>

void clarke(float ia, float ib, float ic, float *out_alpha, float *out_beta)
{
    if (out_alpha == NULL || out_beta == NULL) {
        return;
    }
    /* 等幅值 Clarke：alpha = (2a - b - c)/3, beta = (b - c)/√3
     * 与 SVPWM 模板的电压口径一致（相电压幅值口径） */
    *out_alpha = (2.0f * ia - ib - ic) / 3.0f;
    *out_beta  = (ib - ic) * 0.57735027f;   /* 1/√3 */
}

void clarke_2phase(float ia, float ib, float *out_alpha, float *out_beta)
{
    if (out_alpha == NULL || out_beta == NULL) {
        return;
    }
    /* 双电阻采样场景：ic = -ia - ib（基尔霍夫），代入等幅值 Clarke 化简 */
    const float ic = -ia - ib;
    *out_alpha = (2.0f * ia - ib - ic) / 3.0f;
    *out_beta  = (ib - ic) * 0.57735027f;
}

void park(float alpha, float beta, float theta, float *out_d, float *out_q)
{
    if (out_d == NULL || out_q == NULL) {
        return;
    }
    const float c = cosf(theta);
    const float s = sinf(theta);
    /* Park：d = α·cosθ + β·sinθ, q = -α·sinθ + β·cosθ
     * 稳态下 dq 直流量——PI 控制器工作在直流量上（FOC 的核心意义） */
    *out_d =  alpha * c + beta * s;
    *out_q = -alpha * s + beta * c;
}

void ipark(float d, float q, float theta, float *out_alpha, float *out_beta)
{
    if (out_alpha == NULL || out_beta == NULL) {
        return;
    }
    const float c = cosf(theta);
    const float s = sinf(theta);
    /* 逆 Park：α = d·cosθ - q·sinθ, β = d·sinθ + q·cosθ */
    *out_alpha = d * c - q * s;
    *out_beta  = d * s + q * c;
}
