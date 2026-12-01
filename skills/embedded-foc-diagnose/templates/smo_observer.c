/**
 * @file    smo_observer.c
 * @brief   SMO 实现：sigmoid 边界层抑抖振 + PLL 提角
 */
#include "smo_observer.h"
#include <math.h>

#define SMO_TWO_PI 6.28318530718f

bool smo_init(smo_t *s, float k_smo, float rs_over_ls, float inv_ls,
              float fcutoff, float ts, float pll_kp, float pll_ki)
{
    if (s == NULL || k_smo <= 0.0f || rs_over_ls <= 0.0f || inv_ls <= 0.0f ||
        fcutoff <= 0.0f || ts <= 0.0f) {
        return false;
    }
    s->k_smo      = k_smo;
    s->rs_over_ls = rs_over_ls;
    s->inv_ls     = inv_ls;
    s->lp_alpha   = SMO_TWO_PI * fcutoff * ts;   /* 离散 LP 系数 */
    s->pll_kp     = pll_kp;
    s->pll_ki     = pll_ki;
    s->i_a_est    = 0.0f;
    s->i_b_est    = 0.0f;
    s->emf_a_f    = 0.0f;
    s->emf_b_f    = 0.0f;
    s->theta_e    = 0.0f;
    s->omega_e    = 0.0f;
    s->integ      = 0.0f;
    return true;
}

/* sigmoid 边界层：|x|<=phi 时线性过渡，>phi 时饱和到 ±1——抑抖振 */
static float sigmoid_sat(float x, float phi)
{
    if (x > phi)  return 1.0f;
    if (x < -phi) return -1.0f;
    return x / phi;
}

void smo_update(smo_t *s, float valpha, float vbeta,
                float ialpha, float ibeta, float ts)
{
    if (s == NULL) {
        return;
    }

    /* 1. 电流估计误差 → 滑模切换项（sigmoid 边界层，phi 取 k_smo 的 5%） */
    const float phi = s->k_smo * 0.05f;
    const float z_a = s->k_smo * sigmoid_sat(s->i_a_est - ialpha, phi);
    const float z_b = s->k_smo * sigmoid_sat(s->i_b_est - ibeta, phi);

    /* 2. 电流观测器（电机电压方程的估计模型）
     * 离散化用半隐式（对 i_est 项隐式、对输入显式）——小电感电机
     * TS·(1/Ls) >> 1 时前向欧拉会发散（Ls=8.5µH、TS=50µs 时该值≈5.9）。
     * 半隐式解：i_est[n+1] = (i_est[n] + ts·inv_Ls·(v - z)) / (1 + ts·rs_over_ls) */
    s->i_a_est = (s->i_a_est + ts * s->inv_ls * (valpha - z_a))
                 / (1.0f + ts * s->rs_over_ls);
    s->i_b_est = (s->i_b_est + ts * s->inv_ls * (vbeta - z_b))
                 / (1.0f + ts * s->rs_over_ls);

    /* 3. 切换项低通 = 反电动势估计（开关噪声滤除） */
    s->emf_a_f += s->lp_alpha * (z_a - s->emf_a_f);
    s->emf_b_f += s->lp_alpha * (z_b - s->emf_b_f);

    /* 4. PLL 提角：emf 相位 → theta/omega（比 arctan 抗噪，且顺带出速度）
     * 相位补偿：EMF 低通在电角频率 w_e 处滞后 atan(w_e/w_c)——
     * 正转时 theta 偏小、反转时偏大，按实测 w_e 前馈补偿掉 */
    const float lp_lag = atan2f(s->omega_e, 2.0f * 3.14159265f *
                                (s->lp_alpha / (2.0f * 3.14159265f * ts)));
    const float emf_theta = atan2f(-s->emf_a_f, s->emf_b_f) + lp_lag;
    float err = emf_theta - s->theta_e;
    while (err >  (float)3.14159265f) err -= SMO_TWO_PI;
    while (err < -(float)3.14159265f) err += SMO_TWO_PI;

    s->integ   += s->pll_ki * err * ts;
    s->omega_e  = s->integ + s->pll_kp * err;
    s->theta_e += s->omega_e * ts;
    while (s->theta_e >= SMO_TWO_PI) s->theta_e -= SMO_TWO_PI;
    while (s->theta_e < 0.0f)        s->theta_e += SMO_TWO_PI;
}
