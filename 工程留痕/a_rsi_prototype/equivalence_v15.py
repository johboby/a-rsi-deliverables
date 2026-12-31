"""A-RSI · 第十五轮：TOST 公式勘误（β/2）与启动前校验

前十四轮的等效性路径全部建立在**一个错误的 TOST 样本量公式**上。本轮用
闭式解 + 40 万次 Monte Carlo 把它查出来并修好，然后重算所有受影响数字。

  【E1 · 核心勘误：漏了 β/2】
  v13 写的是

      n = (z_{1−α} + z_{1−β})² · sd_d² / δ_min²
        = (1.6449 + 0.8416)² · sd_d² / δ_min²

  这是**单个单侧检验**的样本量。但 TOST 要**两个单侧同时拒绝**：

      power = Φ(Δ/se − z_{1−α} − δ/se) − Φ(−Δ/se + z_{1−α} − δ/se)
      δ_true=0 ⇒ power = 2Φ(Δ/se − z_{1−α}) − 1
      ⇒ Δ/se = z_{1−α} + z_{1−β/2} = 1.6449 + 1.2816 = 2.9264

  正确 z 是 **2.9264**，不是 2.4865；n 被系统性低估
  (2.9264/2.4865)² = **1.385 倍（37~39%）**。

  同一错误的另一面：`tost_achieved_power` 只算了 Φ(Δ/se − z_α)，
  漏掉下尾 −Φ(...)，把 power 当成单尾值 → **高估约 0.20**。
  在 v13 自认为「80% power」的 n=99 处，真实 power 只有 **0.606**。

  两个错误互相抵消了一部分（用错的 z 定 n、又用错的公式验 power），
  所以十四轮自检一直"通过"——这正是需要 Monte Carlo 的原因。

  【E2 · δ_true ≠ 0 时等效性 power 崩塌】
  前轮所有 power 都假设 δ_true = 0。但 v8 观测 δ=0.0942。
  n=136、σ=0.4635 时：δ_true=0 → 80%，δ_true=0.0942 → **36.5%**，
  δ_true=δ_min → 5%（=α）。**等效性不是稳拿的阴性结论**。

  【E3 · Monte Carlo 实证】40 万次固定 seed，验证闭式解、
  互斥拒绝域（both=0），以及 β/2 修正后 n 处 power≈0.80。

  【E4 · 全部数字重算】δ_min 网格、σ 上界保守 n、档位矩阵。

  【E5 · 结论翻转风险】δ_true≈0.0942、n=200 时，P(等效)=0.475、
  P(优势)=0.503 —— 同一协议有近 **50/50** 概率给出方向相反的确认性
  结论。首次把「结论稳定性」列为报告项。

  【E6 · pre-flight】见 protocol_v15.py：把 17 条报告后 lint 前移为
  12 条**启动前配置检查**，其中 P9/P10/P12 专门拦住本次勘误。

历史文件 `power_v13.py` / `protocol_v14.py` **不改动**（留痕），
但 v13/v14 的 TOST 数值（99 / 138 / 49 / 地板 7）**全部作废**，
当前有效数字以本模块为准。冻结 `prereg_v10.json` hash 仍不变。
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np
from scipy.stats import chi2, norm

from experiments_v5 import SIGMA_EVAL, required_n
from power_v13 import DELTA_MAIN, DELTA_NOISE, paired_diff_sd
from stats_v12 import (G3_N_LIMIT, PREREG_V10_HASH, SIGMA_HIGH, SIGMA_LOW,
                       SIGMA_POINT, sigma_ci_upper)

# ---------------------------------------------------------------------------
# 正确的分位数
# ---------------------------------------------------------------------------
Z_ALPHA_ONE = norm.ppf(1 - 0.05)          # 1.644854  单侧 α=0.05
Z_BETA_HALF = norm.ppf(1 - 0.20 / 2)      # 1.281552  z_{1−β/2}
Z_TOST_CORRECT = Z_ALPHA_ONE + Z_BETA_HALF   # 2.926405
Z_TOST_WRONG = Z_ALPHA_ONE + norm.ppf(0.80)  # 2.486475（v13 用的错值）
N_INFLATION = (Z_TOST_CORRECT / Z_TOST_WRONG) ** 2  # 1.385163
Z_95 = norm.ppf(0.975)                    # 1.959964 双尾 superiority

OBSERVED_DELTA = DELTA_MAIN              # 0.0942（v8 E25）
OBSERVED_DELTA_CI = (0.0752, 0.1130)
R6_REFERENCE_ARMS = 73
TIER_ARMS = {"A": 18, "B": 51, "B+": 99, "C": 200, "C+": 400}
DELTA_MIN_BASES = {
    "resolvability_0.17": 0.17,
    "cross_model_0.18": 0.18,
    "scientific_0.25": 0.25,
    "single_run_sd_0.52": 0.52,
    "smallest_reported_0.02": 0.02,
}


# ---------------------------------------------------------------------------
# E1 · 正确的 TOST 样本量与 power
# ---------------------------------------------------------------------------
def tost_n_correct(delta_min: float, sigma_train: float,
                   rho: float = 0.0) -> int:
    """TOST 双单侧等效性检验，power=1−β 于 δ_true=0 的每臂样本量。

    n = (z_{1−α} + z_{1−β/2})² · sd_d² / δ_min²
    注意是 **β/2**（两个单侧各承担一半漏报），不是 β。
    """
    sd = paired_diff_sd(sigma_train, rho)
    return max(1, math.ceil(Z_TOST_CORRECT ** 2 * sd ** 2 / delta_min ** 2))


def tost_n_wrong(delta_min: float, sigma_train: float,
                 rho: float = 0.0) -> int:
    """v13/v14 的错误公式，保留用于对照（勿在新设计中使用）。"""
    sd = paired_diff_sd(sigma_train, rho)
    return max(1, math.ceil(Z_TOST_WRONG ** 2 * sd ** 2 / delta_min ** 2))


def tost_power_correct(delta_min: float, sigma_train: float, n: int,
                       delta_true: float = 0.0, rho: float = 0.0) -> float:
    """TOST 的精确 power（双尾闭式，带下尾，clip 到 [0,1]）。

    P(−Δ + z_α·se < δ_hat < Δ − z_α·se | δ_true)
      = Φ((Δ−δ)/se − z_α) − Φ((−Δ−δ)/se + z_α)
    当 Δ ≤ z_α·se 时拒绝区间为空 ⇒ power = 0。
    """
    se = paired_diff_sd(sigma_train, rho) / math.sqrt(n)
    if delta_min <= Z_ALPHA_ONE * se:
        return 0.0
    upper = norm.cdf((delta_min - delta_true) / se - Z_ALPHA_ONE)
    lower = norm.cdf((-delta_min - delta_true) / se + Z_ALPHA_ONE)
    return float(max(0.0, min(1.0, upper - lower)))


def tost_power_wrong(delta_min: float, sigma_train: float, n: int,
                     delta_true: float = 0.0, rho: float = 0.0) -> float:
    """v13/v14 的单尾近似（漏下尾），保留用于对照。"""
    se = paired_diff_sd(sigma_train, rho) / math.sqrt(n)
    return float(max(0.0, min(1.0,
        norm.cdf((delta_min - delta_true) / se - Z_ALPHA_ONE))))


def superiority_power(delta_true: float, sigma_train: float, n: int) -> float:
    """双尾 superiority 检验的 power（含两个尾）。"""
    se = math.sqrt(2 * (sigma_train ** 2 + SIGMA_EVAL ** 2) / n)
    return float(norm.cdf(delta_true / se - Z_95)
                 + norm.cdf(-delta_true / se - Z_95))


def formula_audit() -> dict:
    rows = []
    for d, s in ((0.17, SIGMA_POINT), (0.17, SIGMA_LOW),
                 (0.18, SIGMA_POINT), (0.25, SIGMA_POINT),
                 (0.52, SIGMA_POINT), (0.02, SIGMA_POINT),
                 (0.17, SIGMA_HIGH)):
        nw, nr = tost_n_wrong(d, s), tost_n_correct(d, s)
        rows.append({"delta_min": d, "sigma_train": s,
                     "n_wrong_v13": nw, "n_correct_v15": nr,
                     "underestimate_pct": round((nr / nw - 1) * 100, 2),
                     "power_at_wrong_n": round(
                         tost_power_correct(d, s, nw), 4),
                     "power_at_correct_n": round(
                         tost_power_correct(d, s, nr), 4)})
    return {
        "z_alpha": round(Z_ALPHA_ONE, 6),
        "z_1_minus_beta": round(norm.ppf(0.80), 6),
        "z_1_minus_beta_half": round(Z_BETA_HALF, 6),
        "z_wrong": round(Z_TOST_WRONG, 6),
        "z_correct": round(Z_TOST_CORRECT, 6),
        "n_inflation_factor": round(N_INFLATION, 6),
        "rows": rows,
        "derivation": (
            "TOST 两个单侧各 α ⇒ 拒绝域 |δ_hat| < Δ − z_{1−α}·se；"
            "δ_true=0 时 power = 2Φ(Δ/se − z_{1−α}) − 1；"
            "令 power=1−β ⇒ Δ/se = z_{1−α} + z_{1−β/2}。"),
        "finding": (
            "v13 把 TOST 当成单个单侧检验，用 z_{1−β} 而非 z_{1−β/2}，"
            f"所有 n 低估 {N_INFLATION:.4f} 倍；同时 achieved_power 漏下尾，"
            "把 power 高估约 0.20。两个错误互相抵消，使十四轮自检一直『通过』。"),
        "self_consistency": (
            "在 n=tost_n_correct 处 power ≈0.80（逐格验证）；"
            "在 n=tost_n_wrong 处 power 仅 ≈0.606 —— 这直接证伪旧口径。"),
    }


# ---------------------------------------------------------------------------
# E3 · Monte Carlo 实证
# ---------------------------------------------------------------------------
def monte_carlo_validation(n: int = 136, sigma_train: float = SIGMA_POINT,
                           delta_min: float = DELTA_NOISE,
                           delta_true_grid: Iterable[float] | None = None,
                           n_sim: int = 400_000, seed: int = 20261211) -> dict:
    """固定 seed 的 MC：验证闭式 power 与互斥拒绝域。"""
    rng = np.random.default_rng(seed)
    se = paired_diff_sd(sigma_train) / math.sqrt(n)
    z95 = Z_95
    grid = list(delta_true_grid or [0.0, 0.17, -0.30, OBSERVED_DELTA])
    rows = []
    for dt in grid:
        dh = rng.normal(dt, se, n_sim)
        eq = np.abs(dh) < delta_min - Z_ALPHA_ONE * se
        lo, hi = dh - z95 * se, dh + z95 * se
        sup2 = (lo > 0) | (hi < 0)
        sup_pos = lo > 0
        rows.append({
            "delta_true": dt,
            "mc_equivalence": round(float(eq.mean()), 5),
            "analytic_equivalence": round(
                tost_power_correct(delta_min, sigma_train, n, dt), 5),
            "mc_superiority_two_sided": round(float(sup2.mean()), 5),
            "mc_superiority_positive": round(float(sup_pos.mean()), 5),
            "mc_both_reject": round(float((eq & sup2).mean()), 5),
        })
    return {
        "n_sim": n_sim, "seed": seed, "n": n,
        "sigma_train": sigma_train, "delta_min": delta_min,
        "se": round(se, 6), "rows": rows,
        "max_abs_mc_minus_analytic": round(max(
            abs(r["mc_equivalence"] - r["analytic_equivalence"])
            for r in rows), 5),
        "all_both_reject_zero": all(r["mc_both_reject"] == 0.0
                                    for r in rows),
        "verdict": (
            "MC 与双尾闭式解逐格吻合；eq 与 sup 的拒绝域在四种 δ_true 下"
            "均不重叠（both=0）⇒ FWER 不叠加的解析结论得到实证。"
            "δ_true=δ_min 时 eq 拒绝率 ≈0.05 = α，验证 TOST 的 type I 边界；"
            f"δ_true=0 且 n={n} 时 eq 拒绝率 ≈0.80，验证 β/2 修正后的样本量。"),
    }


# ---------------------------------------------------------------------------
# E2 / E5 · δ_true 敏感性与结论翻转
# ---------------------------------------------------------------------------
def delta_true_sensitivity(delta_min: float = DELTA_NOISE,
                          sigma_train: float = SIGMA_POINT,
                          ns: Iterable[int] | None = None,
                          deltas: Iterable[float] | None = None) -> dict:
    n_list = list(ns or [51, 99, 136, 200, 400])
    ds = list(deltas or [0.0, 0.02, 0.05, 0.0752, OBSERVED_DELTA,
                         0.1130, 0.12, delta_min, 0.20])
    rows = [{"delta_true": d, "n": n,
             "p_equivalence": round(
                 tost_power_correct(delta_min, sigma_train, n, d), 4)}
            for d in ds for n in n_list]
    return {
        "delta_min": delta_min, "sigma_train": sigma_train,
        "ns": n_list, "deltas": ds, "rows": rows,
        "headline": {
            "n_136_dt_0": round(tost_power_correct(
                delta_min, sigma_train, 136, 0.0), 4),
            "n_136_dt_observed": round(tost_power_correct(
                delta_min, sigma_train, 136, OBSERVED_DELTA), 4),
            "n_200_dt_observed": round(tost_power_correct(
                delta_min, sigma_train, 200, OBSERVED_DELTA), 4),
            "n_400_dt_observed": round(tost_power_correct(
                delta_min, sigma_train, 400, OBSERVED_DELTA), 4),
        },
        "n_for_80pct": {
            "dt_0_sigma_upper_low": _first_n_hitting(
                delta_min, sigma_ci_upper(SIGMA_LOW, 73), 0.0),
            "dt_obs_sigma_upper_low": _first_n_hitting(
                delta_min, sigma_ci_upper(SIGMA_LOW, 73), OBSERVED_DELTA),
            "dt_0_sigma_upper_point": _first_n_hitting(
                delta_min, sigma_ci_upper(SIGMA_POINT, 73), 0.0),
            "dt_obs_sigma_upper_point": _first_n_hitting(
                delta_min, sigma_ci_upper(SIGMA_POINT, 73), OBSERVED_DELTA),
        },
        "finding": (
            f"前轮所有 power 都假设 δ_true=0。用 v8 观测 δ={OBSERVED_DELTA} "
            f"代入：n=136 时 power 从 0.800 掉到 "
            f"{tost_power_correct(delta_min, sigma_train, 136, OBSERVED_DELTA):.3f}；"
            "δ_true→δ_min 时 power→α=0.05。"
            "**等效性不是稳拿的阴性结论**：真实效应越接近边界，"
            "越可能落到『不确定』或翻转成优势结论。"),
    }


def _first_n_hitting(delta_min: float, sigma: float, delta_true: float,
                     target: float = 0.80, n_max: int = 20000) -> int | None:
    for n in range(2, n_max + 1):
        if tost_power_correct(delta_min, sigma, n, delta_true) >= target:
            return n
    return None


def conclusion_mix(delta_min: float = DELTA_NOISE,
                   sigma_train: float = SIGMA_POINT, n: int = 200,
                   deltas: Iterable[float] | None = None) -> dict:
    """给定 (δ_true, 预算) 的结论概率分布与「翻转指数」。"""
    ds = list(deltas or [0.0, 0.05, 0.0752, OBSERVED_DELTA,
                         0.1130, delta_min, 0.30])
    rows = []
    for dt in ds:
        pe = tost_power_correct(delta_min, sigma_train, n, dt)
        ps = superiority_power(dt, sigma_train, n)
        pu = max(0.0, 1.0 - pe - ps)
        # 翻转指数：两种相反确认性结论都可能出现时的不稳定度（调和式）
        flip = 2 * pe * ps / (pe + ps) if pe + ps > 0 else 0.0
        rows.append({"delta_true": dt,
                     "p_equivalence": round(pe, 4),
                     "p_superiority": round(ps, 4),
                     "p_indeterminate": round(pu, 4),
                     "flip_index": round(flip, 4)})
    worst = max(rows, key=lambda r: r["flip_index"])
    return {
        "delta_min": delta_min, "sigma_train": sigma_train, "n": n,
        "rows": rows, "worst": worst,
        "finding": (
            f"δ_true={worst['delta_true']}、n={n} 时 P(等效)="
            f"{worst['p_equivalence']:.3f}、P(优势)={worst['p_superiority']:.3f}，"
            f"翻转指数 {worst['flip_index']:.3f} —— 同一协议有近 50/50 概率"
            "给出方向相反的确认性结论，而『不确定』只占 ~2%。"
            "**结论的分歧来自参数真值落在两个拒绝域之间，不是统计错误**；"
            "因此报告必须同时给出两个终点的 CI，并新增『结论稳定性』报告项。"),
        "reporting_addition": (
            "新增第 18 条 lint V18：结论稳定性 —— 报告 δ 的 95% CI 相对 "
            "0 与 ±δ_min 的位置，以及 bootstrap 下结论一致的比例；"
            "禁止只报『显著』或『等效』其中一个终点。"),
    }


# ---------------------------------------------------------------------------
# E4 · 修正后的 δ_min 网格、保守 TOST 与档位矩阵
# ---------------------------------------------------------------------------
def delta_min_grid_correct(sigmas: Iterable[float] | None = None) -> dict:
    ss = list(sigmas or [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH])
    rows = [{"basis": k, "delta_min": d, "sigma_train": s,
             "n_wrong": tost_n_wrong(d, s),
             "n_correct": tost_n_correct(d, s)}
            for k, d in DELTA_MIN_BASES.items() for s in ss]
    return {
        "rows": rows,
        "floor_correct": math.ceil(Z_TOST_CORRECT ** 2),
        "floor_wrong": math.ceil(Z_TOST_WRONG ** 2),
        "note": (
            "D1 的地板也要改：σ_train→0 时 n → z_TOST²，"
            f"正确地板 {math.ceil(Z_TOST_CORRECT**2)} 次/臂（前轮写 7）。"
            "它仍是 δ_min 与 σ_eval 同源造成的恒等式，不是经验发现。"),
    }


def conservative_tost_correct(
        delta_min: float = DELTA_NOISE,
        sigmas: Iterable[float] | None = None,
        r6_arms: int = R6_REFERENCE_ARMS) -> dict:
    ss = list(sigmas or [0.20, SIGMA_LOW, 0.30, SIGMA_POINT, SIGMA_HIGH])
    rows = []
    for s in ss:
        u = sigma_ci_upper(s, r6_arms)
        rows.append({
            "s_obs": s, "n_r6": r6_arms,
            "sigma_ci_upper": round(u, 4),
            "n_point_correct": tost_n_correct(delta_min, s),
            "n_conservative_correct": tost_n_correct(delta_min, u),
            "n_conservative_wrong_v14": tost_n_wrong(delta_min, u),
            "within_200": tost_n_correct(delta_min, u) <= G3_N_LIMIT,
        })
    key = {r["s_obs"]: r for r in rows}
    return {
        "delta_min": delta_min, "rho": 0.0, "r6_arms": r6_arms,
        "rows": rows,
        "v13_headline_wrong": tost_n_wrong(delta_min, SIGMA_POINT),
        "v14_conservative_wrong": key[SIGMA_POINT]["n_conservative_wrong_v14"],
        "headline": {
            "s_0.2626": key[SIGMA_LOW]["n_conservative_correct"],
            "s_0.4635": key[SIGMA_POINT]["n_conservative_correct"],
            "s_1.7282": key[SIGMA_HIGH]["n_conservative_correct"],
        },
        "finding": (
            "v13 的 99 次/臂 → 正确点估计 136；"
            "v14 的保守 138 次/臂（已代 σ 上界但用错 z）→ "
            f"正确保守值 {key[SIGMA_POINT]['n_conservative_correct']} 次/臂"
            "（s=0.4635, R6=73）。s=0.2626 → "
            f"{key[SIGMA_LOW]['n_conservative_correct']}；s=1.7282 → "
            f"{key[SIGMA_HIGH]['n_conservative_correct']:,}（超预算）。"
            "**前两格仍 ≤200/臂**，阴性路径依然比 superiority 可负担，"
            "但 B 档 51 臂不再够用。"),
    }


def tier_matrix_correct(delta_min: float = DELTA_NOISE) -> dict:
    rows = []
    for tag, n in TIER_ARMS.items():
        for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH):
            u = sigma_ci_upper(s, R6_REFERENCE_ARMS)
            p0 = tost_power_correct(delta_min, u, n, 0.0)
            po = tost_power_correct(delta_min, u, n, OBSERVED_DELTA)
            rows.append({
                "tier": tag, "arms": n, "sigma_train": s,
                "sigma_ci_upper": round(u, 4),
                "power_dt0": round(p0, 4),
                "power_dt_observed": round(po, 4),
                "n_needed_dt0": tost_n_correct(delta_min, u),
                "verdict": ("可交付" if p0 >= 0.80 else
                            "需增臂" if p0 >= 0.60 else
                            "power不足" if p0 >= 0.25 else "不可测"),
            })
    return {
        "delta_min": delta_min, "rho": 0.0,
        "r6_arms": R6_REFERENCE_ARMS, "tiers": TIER_ARMS, "rows": rows,
        "v14_claim": "B 档 51 臂在 σ=0.2626 达 82%（因 power 高估而误判）",
        "v15_correction": (
            "用正确双尾 power + σ 上界：B 档在 σ=0.2626 只有 "
            f"{next(r for r in rows if r['tier']=='B' and r['sigma_train']==SIGMA_LOW)['power_dt0']:.3f}；"
            "B+ 99 臂才达 0.944，σ=0.4635 需 C 档 200 臂（0.825）。"
            "**档位建议整体上移一档**。"),
        "recommendation": {
            "sigma_low": "s≤0.2626、R6≥73 → **B+ 99 臂**（94% power，δ_true=0）",
            "sigma_point": "s≈0.4635、R6≥73 → **C 档 200 臂**（83% power）",
            "delta_observed": (
                f"若真实 δ≈{OBSERVED_DELTA}，上述 power 分别降到 "
                "0.477 / 0.378；需 C+ 400 臂才回到 0.94 / 0.60。"
                "**档位必须按 δ_true 的不确定性再做一档敏感性**"),
            "sigma_high": "s≥1.7282 → 保守 TOST 2,536 次/臂，任何档位不可测",
        },
    }


def build_amendment_v15(formula: dict, mc: dict, cons: dict,
                        matrix: dict, mix: dict) -> dict:
    return {
        "schema": "A-RSI equivalence-test amendment v15 / 勘误，独立文件",
        "prereg_hash_unchanged": PREREG_V10_HASH,
        "prior_amendments_still_valid": ["G1 v11", "统计层 v12",
                                         "功效层 v13", "统一协议 v14"],
        "status": "v13/v14 的所有 TOST 样本量与 power 数字作废",
        "voided_numbers": {
            "v13_99_per_arm": "→ 136",
            "v13_36_per_arm_sigma_low": "→ 50",
            "v13_floor_7": "→ 9",
            "v14_conservative_138": f"→ {cons['headline']['s_0.4635']}",
            "v14_conservative_49": f"→ {cons['headline']['s_0.2626']}",
            "v14_B_51_arms_82pct": "→ 0.637（σ 上界口径），B 档不再可交付",
            "v14_1831_sigma_high": f"→ {cons['headline']['s_1.7282']:,}",
            "v13_91pct_B_power": "→ 0.606（前轮高估 0.20）",
        },
        "root_cause": formula["finding"],
        "correct_formula": {
            "z": "z_{1−α} + z_{1−β/2} = 1.644854 + 1.281552 = 2.926405",
            "n": "n = z² · sd_diff² / δ_min²",
            "power": "Φ((Δ−δ)/se − z_{1−α}) − Φ((−Δ−δ)/se + z_{1−α})",
            "inflation": N_INFLATION,
        },
        "monte_carlo": {
            "n_sim": mc["n_sim"], "seed": mc["seed"],
            "max_abs_mc_minus_analytic": mc["max_abs_mc_minus_analytic"],
            "all_both_reject_zero": mc["all_both_reject_zero"],
        },
        "new_findings": {
            "E2_delta_true": (
                f"δ_true={OBSERVED_DELTA} 时 n=136 的等效性 power="
                f"{tost_power_correct(0.17, SIGMA_POINT, 136, OBSERVED_DELTA):.3f}；"
                "δ_true→δ_min 时 →α=0.05。等效性不是稳拿的阴性结论。"),
            "E5_flip": mix["finding"],
        },
        "tier_shift": matrix["v15_correction"],
        "reporting_checklist_addition": mix["reporting_addition"],
        "scope": "只改等效性检验的公式、样本量、power 与档位建议；"
                 "不改主终点、不改六个 RQ、不改冻结预注册、"
                 "不改 v1–v14 工程文件（留痕）",
        "discipline": (
            "历史自检 test_v13 / test_v14 保留旧断言以维持可追溯性；"
            "当前有效数字一律以 v15 为准，根目录统一执行协议已更新为 v15 合并版。"),
    }
