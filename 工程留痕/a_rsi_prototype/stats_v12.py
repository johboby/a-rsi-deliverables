"""A-RSI · 第十二轮：统计层压力测试与 G2/G3 判据修订

本模块对冻结的 `prereg_v10.json` 统计层做压力测试，查出**两处内部矛盾**：

  【矛盾 A · G3 自我否决】
  G3 判据是「σ_train 实测 95% CI 上界 < 0.5」。这里有两重障碍：
    A1  **概念错置**：CI 上界 < 0.5 是在检验 σ 的**量级**，不是估计的**精度**。
        计划写「先收窄 σ」是错的——多跑训练臂不会让 σ 变小，只会把它量得更准。
        若真 σ ≥ 0.5，无论多少臂都不可能通过；σ=1.7282 时严格不可能。
    A2  **小样本膨胀**：R6 只要求 ≥3 条独立主训练臂。n=3 时 σ 的 95% 上界
        放大因子 = sqrt(2/χ²_{0.025,2}) = 6.2847。即便点估计恰为 Q.3 下界
        0.2626，上界仍是 1.6504 > 0.5 → **G3 必然 No-Go**。
        要让上界 <0.5：s=0.2626 需 n_R6≥10；s=0.4635 需 n_R6≥362；
        s=1.7282 无解。

  【矛盾 B · 功效口径与设计不匹配】
  计划功效表用**独立双样本** `n = 2(z)²(σ_train²+σ_eval²)/δ²`，而 R1 设计
  是**配对 seeds**（6 臂共享初始池与 seed、报告配对差与 paired CI）。配对
  设计应为 `n_paired = n_indep·(1−ρ)`。ρ 敏感性：0→406、0.5→203、
  0.9→41（δ=0.0942, σ=0.4635）。
  但 v8 原型的配对 CI 极窄是**共享技能初值**造成的人为高相关（第四轮已
  警告「不是训练稳定性证据」）；本模块把它量化为 ρ≈0.998，据此算出的
  n≈1 明显虚假。**不能拿原型 ρ 砍样本量**，真实栈 ρ 必须由 R6 实测。

  【矛盾 C · G2 量纲错配】
  G2 阈值 0.17 来自 §26「同权重两次评测差」，是**评测分辨率**；G2 却拿它
  卡**训练端点**差。通过 |δ|≥0.17 只说明效应大于测量噪声，完全不说明它
  大于训练随机性，因此不能据此升级为确认性主张。G2 应降为描述性门，
  Go/No-Go 的唯一决定权归 G3。

修订走独立 `amendment_v12.json`；冻结的 `prereg_v10.json`（hash
`dfe29ca653d5d60b`）不改写。

v1–P1 的任何结果均未被改动。
"""
from __future__ import annotations

import math
from typing import Iterable

from scipy.stats import chi2

from experiments_v5 import SIGMA_EVAL, Z_ALPHA, Z_POWER, required_n

Z = Z_ALPHA + Z_POWER
SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH = 0.2626, 0.4635, 1.7282
DELTA_MAIN = 0.0942
DELTA_NOISE = 0.17
G3_SIGMA_LIMIT = 0.5
G3_N_LIMIT = 200
PREREG_V10_HASH = "dfe29ca653d5d60b"


# ---------------------------------------------------------------------------
# A. σ 的精确置信上界（χ²，不是正态近似）
# ---------------------------------------------------------------------------
def ci_upper_factor(n: int, alpha: float = 0.05) -> float:
    """s 的 95% 置信上界相对点估计的放大因子。

    (n−1)s²/σ² ~ χ²_{n−1}
    ⇒ P(σ ≤ s·sqrt((n−1)/χ²_{α/2,n−1})) = 1−α
    """
    if n < 2:
        raise ValueError("至少需要 2 条独立臂")
    df = n - 1
    return math.sqrt(df / chi2.ppf(alpha / 2, df))


def sigma_ci_upper(s: float, n: int, alpha: float = 0.05) -> float:
    return s * ci_upper_factor(n, alpha)


def min_r6_arms_for_sigma_limit(s: float, limit: float = G3_SIGMA_LIMIT,
                                n_max: int = 20000,
                                alpha: float = 0.05) -> int | None:
    """满足 σ 上界 < limit 所需的最少独立主训练臂数；无解返回 None。"""
    for n in range(2, n_max + 1):
        if sigma_ci_upper(s, n, alpha) < limit:
            return n
    return None


def conservative_n(delta: float, s_obs: float, n_r6: int,
                   alpha: float = 0.05) -> int:
    """用 σ 的置信上界（而非点估计）算保守样本量。"""
    return required_n(delta, sigma_ci_upper(s_obs, n_r6, alpha))


def sigma_upper_for_n_budget(delta: float, n_budget: int) -> float:
    """反解：使 required_n(delta, σ) ≤ n_budget 的最大 σ。"""
    lo, hi = 0.0, 5.0
    for _ in range(100):
        m = (lo + hi) / 2
        if required_n(delta, m) <= n_budget:
            lo = m
        else:
            hi = m
    return lo


# ---------------------------------------------------------------------------
# B. 四个门的函数化（原判据 vs 修订判据）
# ---------------------------------------------------------------------------
def g3_original(s_obs: float, n_r6: int,
                delta: float = DELTA_MAIN) -> dict:
    """prereg_v10 的 G3：σ 上界 <0.5 且 δ 点估计 n ≤200。"""
    u = sigma_ci_upper(s_obs, n_r6)
    n_point = required_n(delta, s_obs)
    go = (u < G3_SIGMA_LIMIT and n_point <= G3_N_LIMIT)
    return {"gate": "G3", "version": "prereg_v10 (original)",
            "s_obs": s_obs, "n_r6": n_r6,
            "sigma_ci_upper": round(u, 6),
            "ci_factor": round(ci_upper_factor(n_r6), 6),
            "n_point": n_point,
            "criterion": f"σ上界<{G3_SIGMA_LIMIT} 且 n_point≤{G3_N_LIMIT}",
            "go": go,
            "obstruction": (
                "A2 小样本膨胀：上界被 CI 放大，点估计再小也过不了"
                if u >= G3_SIGMA_LIMIT and s_obs < G3_SIGMA_LIMIT else
                "A1 概念错置：真 σ≥0.5，多跑臂不会让 σ 变小"
                if s_obs >= G3_SIGMA_LIMIT else
                "样本量不足") if not go else "无"}


def g3_amended(s_obs: float, n_r6: int, delta: float = DELTA_MAIN,
               n_budget: int = G3_N_LIMIT) -> dict:
    """修订判据：用 σ 上界算**保守 n**，再判断预算是否可承受。

    不再对 σ 的量级设硬阈值；σ 大就老老实实给出更大的 n，
    由预算决定 Go/No-Go，而不是由「σ<0.5」这个与精度无关的门槛决定。
    """
    u = sigma_ci_upper(s_obs, n_r6)
    n_cons = conservative_n(delta, s_obs, n_r6)
    sigma_max = sigma_upper_for_n_budget(delta, n_budget)
    go = n_cons <= n_budget
    return {"gate": "G3", "version": "amendment v12 (conservative-n)",
            "s_obs": s_obs, "n_r6": n_r6,
            "sigma_ci_upper": round(u, 6),
            "sigma_upper_max_for_budget": round(sigma_max, 6),
            "n_conservative": n_cons,
            "n_point": required_n(delta, s_obs),
            "n_budget": n_budget,
            "criterion": f"required_n(δ, σ_CI_upper) ≤ {n_budget}/臂",
            "go": go,
            "why_better": (
                "把判据从『σ 的量级』改成『在 σ 的上界下还跑不跑得起』；"
                "不再把估计精度与参数大小混为一谈，也不再出现"
                "『点估计 0.2626 却因 n=3 的 6.28 倍放大而必然否决』的自我否决")}


def g2_original(max_abs_delta: float,
                threshold: float = DELTA_NOISE) -> dict:
    return {"gate": "G2", "version": "prereg_v10 (original)",
            "max_abs_delta": max_abs_delta, "threshold": threshold,
            "go": max_abs_delta >= threshold,
            "criterion": f"至少一个预设对比 |δ| ≥ {threshold} 且方向一致"}


def g2_amended(max_abs_delta: float, sigma_train: float,
               threshold: float = DELTA_NOISE) -> dict:
    """G2 降为描述性门：只标记是否越过评测分辨率，不再产生 Go/No-Go。"""
    return {"gate": "G2", "version": "amendment v12 (descriptive)",
            "max_abs_delta": max_abs_delta,
            "eval_noise_floor": threshold,
            "sigma_train": sigma_train,
            "above_eval_noise": max_abs_delta >= threshold,
            "delta_over_sigma_train": round(max_abs_delta / sigma_train, 4)
            if sigma_train > 0 else None,
            "decision": "descriptive_only",
            "blocking": False,
            "go": None,
            "criterion": "只报告分级；确认性 Go/No-Go 的唯一决定权归 G3",
            "reason": (
                f"0.17 是 §26 同权重两次**评测**差（测量分辨率），不是"
                f"训练端点效应量。|δ|≥0.17 只说明效应大于测量噪声，"
                f"不说明大于训练随机性 σ_train={sigma_train}；"
                "据此升级为确认性主张是量纲错配。")}


# ---------------------------------------------------------------------------
# C. 可行性前沿与配对功效
# ---------------------------------------------------------------------------
def feasibility_grid(sigmas: Iterable[float] | None = None,
                     n_r6_grid: Iterable[int] | None = None,
                     delta: float = DELTA_MAIN,
                     n_budget: int = G3_N_LIMIT) -> dict:
    """(s_obs, n_R6) → 保守 n 与 Go/No-Go；供热力图使用。"""
    ss = list(sigmas or [0.20, 0.2626, 0.30, 0.35, 0.4635, 0.60,
                         0.80, 1.00, 1.7282])
    ns = list(n_r6_grid or [3, 5, 8, 10, 20, 30, 50, 100, 200, 400, 800])
    rows = []
    for s in ss:
        for n in ns:
            a = g3_amended(s, n, delta, n_budget)
            o = g3_original(s, n, delta)
            rows.append({"s_obs": s, "n_r6": n,
                         "sigma_ci_upper": a["sigma_ci_upper"],
                         "n_conservative": a["n_conservative"],
                         "go_amended": a["go"], "go_original": o["go"]})
    return {"sigmas": ss, "n_r6_grid": ns, "cells": rows,
            "delta": delta, "n_budget": n_budget,
            "n_go_amended": sum(r["go_amended"] for r in rows),
            "n_go_original": sum(r["go_original"] for r in rows),
            "n_cells": len(rows)}


def paired_required_n(delta: float, sigma_train: float, rho: float,
                      sigma_eval: float = SIGMA_EVAL,
                      scale_eval_noise: bool = False) -> int:
    """配对设计的每臂样本量。

    独立：var(mean差) = 2(σ_train²+σ_eval²)/n
    配对：var(配对差) = 2σ_train²(1−ρ) + 2σ_eval²   [保守口径，只缩放 train]
          或         = 2(σ_train²+σ_eval²)(1−ρ)      [乐观口径，全部相关]
    n = (z)²·var(d)/δ²，换算成「每臂次数」与独立公式同量纲。
    """
    if not -1.0 <= rho <= 1.0:
        raise ValueError("rho 必须在 [-1, 1]")
    z2 = Z ** 2
    if scale_eval_noise:
        var_d = 2 * (sigma_train ** 2 + sigma_eval ** 2) * (1 - rho)
    else:
        var_d = 2 * sigma_train ** 2 * (1 - rho) + 2 * sigma_eval ** 2
    return max(1, math.ceil(z2 * var_d / delta ** 2))


def rho_sensitivity(delta: float = DELTA_MAIN,
                    sigma_train: float = SIGMA_POINT,
                    rhos: Iterable[float] | None = None) -> dict:
    rs = list(rhos or [0.0, 0.2, 0.3, 0.5, 0.7, 0.9, 0.95, 0.99])
    rows = []
    for r in rs:
        rows.append({"rho": r,
                     "n_conservative": paired_required_n(
                         delta, sigma_train, r, scale_eval_noise=False),
                     "n_optimistic": paired_required_n(
                         delta, sigma_train, r, scale_eval_noise=True),
                     "n_independent": required_n(delta, sigma_train)})
    return {"delta": delta, "sigma_train": sigma_train,
            "sigma_eval": round(SIGMA_EVAL, 6), "rows": rows,
            "note": ("独立公式每臂 406；配对在 ρ=0 且只缩放 train 噪声时"
                     "仍接近 406（因 σ_eval 不相关），ρ→1 时收敛到"
                     " 2z²σ_eval²/δ² 的地板，不会降到 0")}


def rho_from_paired_sd(sd_diff: float, sigma_train: float) -> float:
    """由配对差标准差反推隐含 ρ：σ_d² = 2σ_train²(1−ρ)。"""
    return 1.0 - sd_diff ** 2 / (2 * sigma_train ** 2)


def prototype_rho_trap(v8_per_seed: dict[str, list[float]],
                       sigma_train: float = SIGMA_POINT,
                       delta: float = DELTA_MAIN) -> dict:
    """把 v8 原型人为高配对相关量化，并展示「照抄会砍出荒谬样本量」。"""
    rows = []
    for name, diffs in v8_per_seed.items():
        n = len(diffs)
        m = sum(diffs) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in diffs) / (n - 1))
        rho = rho_from_paired_sd(sd, sigma_train)
        rows.append({"comparison": name, "n_pairs": n,
                     "mean_diff": round(m, 4), "sd_diff": round(sd, 6),
                     "implied_rho": round(rho, 6),
                     "naive_paired_n": max(1, math.ceil(
                         required_n(delta, sigma_train) * (1 - rho)))})
    return {
        "rows": rows,
        "mean_implied_rho": round(sum(r["implied_rho"] for r in rows)
                                  / len(rows), 6),
        "interpretation": (
            "原型里 8 个配对种子的 sd_diff 只有 0.02–0.03，相对 "
            f"σ_train={sigma_train} 反推出的 ρ≈0.998。若据此按配对功效"
            "砍样本量，每臂会掉到个位数——这显然是**共享技能初值**造成的"
            "人为相关，第四轮已明确警告『极窄 CI 只反映技能初值差异，"
            "不是训练稳定性证据』。真实栈 ρ 必须由 R6 用同 seed 配对臂实测，"
            "在 ρ 未取得前预注册一律用 ρ=0 的保守口径。"),
        "verdict": "不得用原型 ρ 修订功效表",
    }


# ---------------------------------------------------------------------------
# D. 修订文件
# ---------------------------------------------------------------------------
def build_amendment_v12(g3_table: dict, rho: dict,
                        sigmas: Iterable[float] | None = None) -> dict:
    ss = list(sigmas or [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH])
    min_arms = {str(s): min_r6_arms_for_sigma_limit(s) for s in ss}
    return {
        "schema": "A-RSI statistical amendment v12 / separate from frozen prereg_v10",
        "supersedes": ["prereg_v10.json gates[G2]", "prereg_v10.json gates[G3].checks",
                       "prereg_v10.json power.formula scope",
                       "A_RSI_G1判据修订.json (v11, 仍有效)"],
        "prereg_hash_unchanged": PREREG_V10_HASH,
        "g1_amendment_v11_unchanged": True,
        "findings": {
            "A1_conceptual": (
                "G3 的『σ 95% CI 上界<0.5』检验的是 σ 的量级，不是估计精度。"
                "计划写『先收窄 σ』有误：增加训练臂只让估计更准，不会让 σ 变小。"
                f"σ=1.7282 时任何 n_R6 都无解（min_r6_arms=None）。"),
            "A2_small_n": (
                f"R6 只要求 ≥3 臂，n=3 的 CI 放大因子 {ci_upper_factor(3):.4f}。"
                f"即便 s=0.2626，上界 {sigma_ci_upper(0.2626,3):.4f}>0.5 → "
                "G3 结构性必然 No-Go。"),
            "B_paired": (
                "功效表用独立双样本，R1 却是配对 seeds 设计；"
                "配对应为 n·(1−ρ)。ρ 未实测前一律用 ρ=0 保守口径；"
                "原型 ρ≈0.998 是人为相关，禁止用于砍样本量。"),
            "C_g2": (
                "G2 的 0.17 是评测分辨率，不是训练端点效应量；"
                "通过它不授权确认性主张，G2 降为描述性门。"),
        },
        "min_r6_arms_for_sigma_upper_lt_0_5": min_arms,
        "sigma_upper_max_for_200_arm_budget": round(
            sigma_upper_for_n_budget(DELTA_MAIN, G3_N_LIMIT), 6),
        "revised_g2": {
            "role": "descriptive_only", "blocking": False,
            "reports": ["|δ| vs 0.17 评测分辨率", "δ/σ_train", "方向一致性"],
            "no_binary_decision": True,
            "note": "确认性 Go/No-Go 的唯一决定权归 G3"},
        "revised_g3": {
            "criterion": "required_n(δ, σ_CI_upper(s_obs, n_R6)) ≤ 200/臂",
            "inputs": ["σ_train 点估计 s_obs", "独立主训练臂数 n_R6",
                       "δ=0.0942", "σ_eval=0.1202", "预算 200/臂"],
            "decision": "Go 才启动 C 档；否则结题明写所需 n 与 σ 情景",
            "r6_min_arms": "≥10（s=0.2626 时使 σ 上界<0.5 的最小整数）；"
                           "s=0.4635 需 362 臂，s≥0.5 无解——如实报告而非硬凑",
        },
        "power_scope": {
            "design": "R1 为配对 seeds",
            "rho_status": "未实测；预注册用 ρ=0 保守口径",
            "rho_measurement": "R6 的同 seed 配对臂顺便估计 ρ 与配对差 sd",
            "table_recompute": "按 (σ_CI_upper, ρ) 二维网格重算，见 feasibility grid",
        },
        "scope": "只改统计层判据；不改主终点、不改档位、不改六个 RQ、"
                 "不重算 prereg hash、不改动 v1–P1 任何结果",
        "note": "冻结后判据变更走独立 amendment，保持可追溯（与 G1 v11 同纪律）",
    }
