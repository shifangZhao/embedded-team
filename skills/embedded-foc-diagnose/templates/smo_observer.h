/**
 * @file    smo_observer.h
 * @brief   滑模观测器（SMO）+ PLL 提角：无感位置/速度估计（浮点版）
 *
 * 适用：中高速无感 FOC 的角度来源（反电动势可观测区，一般 >5% 额定转速）。
 * 与其他模板的关系：
 *  - 输出 theta_e 直接喂 foc_transform 的 park/ipark（接口解耦，切换有感/无感不改电流环）；
 *  - 增益 K_smo / 滤波截止 / Rs/Ls 常数来自 motor-pid-tuner 的
 *    `--mode observer --observer-type smo` 输出（口径一致，勿手拍）；
 *  - 零速/极低速反电动势为零——本模块物理上无米下锅，盲启动（I/F）+ 切换
 *    是必须流程，见 foc_trees 的 sensorless 树（sl-zero-speed 节点）。
 *
 * 设计约定：
 *  - 符号函数用 sigmoid 边界层平滑（抖振抑制），边界层宽度可调；
 *  - PLL 提角（比 arctan 抗噪）：跟踪 emf 相位，输出 theta + omega_e；
 *  - 全部状态由调用方持有（零静态变量版本提供 init），ISR 可调用；
 *  - 依赖 libm 的 sinf/cosf/atan2f（PLL 内用，主频紧张可查表）。
 *
 * 使用示例：
 * @code
 *      smo_t smo;
 *      smo_init(&smo, K_smo, fcutoff, Rs_over_Ls, inv_Ls);   // 参数来自 pid-tuner
 *
 *      // 电流环中断里（valpha/vbeta 来自 ipark 输出，ialpha/ibeta 来自 Clarke）：
 *      smo_update(&smo, valpha, vbeta, ialpha, ibeta, TS);
 *      // 角度直接进坐标变换：
 *      park(alpha, beta, smo.theta_e, &id, &iq);
 *      // 速度环反馈：
 *      speed_radc_s = smo.omega_e;
 * @endcode
 */
#ifndef SMO_OBSERVER_H
#define SMO_OBSERVER_H

#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/** @brief SMO + PLL 运行时状态 */
typedef struct {
    /* 参数（init 时给定） */
    float k_smo;        /**< 滑模增益：K = omega_e_max * psi_f * 1.5（pid-tuner 口径） */
    float rs_over_ls;   /**< Rs / Ls (1/s) */
    float inv_ls;       /**< 1 / Ls (1/H) */
    float lp_alpha;     /**< EMF 低通系数 = 2π·fcutoff·Ts */
    float pll_kp;       /**< PLL 比例增益 */
    float pll_ki;       /**< PLL 积分增益 */

    /* 状态 */
    float i_a_est;      /**< α 轴电流估计 */
    float i_b_est;      /**< β 轴电流估计 */
    float emf_a_f;      /**< α 轴反电动势（滤波后） */
    float emf_b_f;      /**< β 轴反电动势（滤波后） */
    float theta_e;      /**< 输出：电角度（rad，0~2π） */
    float omega_e;      /**< 输出：电角速度（rad/s） */
    float integ;        /**< PLL 积分器 */
} smo_t;

/**
 * @brief  初始化（清状态 + 设参数）
 * @param  fcutoff  EMF 低通截止频率（Hz），pid-tuner 输出的 f_cutoff_hz
 * @param  ts       控制周期（s），用于预计算 LP 系数
 * @retval true 参数合法
 */
bool smo_init(smo_t *s, float k_smo, float rs_over_ls, float inv_ls,
              float fcutoff, float ts, float pll_kp, float pll_ki);

/**
 * @brief  单步更新（每控制周期调用一次）
 * @param  valpha/vbeta  αβ 电压（V，ipark 输出）
 * @param  ialpha/ibeta  αβ 电流（A，Clarke 输出）
 */
void smo_update(smo_t *s, float valpha, float vbeta,
                float ialpha, float ibeta, float ts);

#ifdef __cplusplus
}
#endif

#endif /* SMO_OBSERVER_H */
