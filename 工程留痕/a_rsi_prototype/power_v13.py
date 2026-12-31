"""A-RSI · 第十三轮：功效层压力测试与**阴性结论预注册**

前十二轮一路在问「要跑多少次才能证明选时更优」，结论从 406 → 5,310 →
「结题是默认结局」。本轮换一个问法，查出四处此前没审过的统计问题，并
第一次给出一个**在同样预算下可交付的有信息量结论**。

  【C1 · 多重性放错位置】
  `prereg_v10` 写「Holm α=0.05，family = R1 的 5 个时刻对比」，把**预设的
  primary（Fixed-5）也塞进 Holm family**。若按最严 α=0.05/5=0.01 算，
  n 从 406 → 604（放大 1.488 倍）。但这是**无谓的 power 损失**：标准做法
  是固定序列检验（fixed-sequence / hierarchical）：primary 独享 α=0.05，
  只有它显著才依次检 4 个 secondary。改这个不改任何数据，能省 1.488 倍。

  【C2 · post-hoc power 谬误】
  「406 次/臂」是用 v8 **观测到的** δ=0.0942 反算的。在已知 Holm 后 0/5
  不显著的情况下，用观测效应量算功效与 p 值单调对应，不提供新信息。
  功效只对**预设的最小有意义效应 δ_min** 有意义。n 对 δ 极度敏感：
  0.0942→406、0.17→125、0.5→15、1.0→4。「406」不是稳健计划数字。
  正确问法是 MDE：给定预算能检出多大的效应。

  【C3 · 双重 dipping / 内部 pilot SSR】
  δ 与 σ 都来自同一批 v8 原型；若真实栈用同一批训练臂既估 σ（R6）又
  读终点（R1），构成内部 pilot 的样本量重估，会扰动 type I error。
  处置：blinded SSR（只用合并方差、不看组间标签）或独立 R6 队列。
  另把 δ 的 CI 下界与 σ 的 CI 上界联合代入，n 从 406 → 299~2,028
  （四组情景中最省的 299 是 s=0.2626 且 R6=100 臂，最贵的 2,028 是
  s=0.4635 且 R6 仅 10 臂）。

  【C4 · 把「不可测」变成「可交付」】
  superiority 检验 H0: δ≤0 不可负担，但**等效性检验**可以：
    H0: |δ| ≥ δ_min=0.17  vs  H1: |δ| < 0.17
  δ_min 不是拍脑袋，来自 §26 同权重两次评测差（测量分辨率）：小于它的
  优势在实践中不可分辨。TOST 双单侧 α=0.05（=90% CI），σ=0.4635、
  ρ=0 时只需 **99 次/臂**；σ 收窄到 0.2626 时 B 档 51 臂即达 91% power。
  于是「结题」不再等于「没跑出来」，而是一条**预先定义、可检验、可发表**
  的阴性结论。注意：等效性 ≠ 选时无用，只等于「当前精度下检测不到
  ≥0.17 的优势」。

  【副产品 · Q.3 区间自洽验证】
  用 n=4 的 χ² 精确区间反算 σ=0.4635 → [0.2626, 1.7282]，与 Q.3 一手
  区间逐位吻合。这既校验了 v12 的 χ² 公式，也再次确认四种子是
  plateau check、不是主训练臂终点方差。

修订走独立 `negative_prereg_v13.json` / `amendment_v13.json`；
冻结的 `prereg_v10.json`（hash `dfe29ca653d5d60b`）不改写，v11/v12 仍有效。

v1–v12 的任何结果均未被改动。
"""
from __future__ import annotations

import math
from typing import Iterable

from scipy.stats import chi2, norm

from experiments_v5 import SIGMA_EVAL, required_n
from stats_v12 import (DELTA_MAIN, DELTA_NOISE, G3_N_LIMIT, PREREG_V10_HASH,
                       SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, ci_upper_factor,
                       sigma_ci_upper)

Z_ALPHA_TWO = norm.ppf(1 - 0.05 / 2)        # 1.959964 双尾 superiority
Z_POWER_80 = norm.ppf(0.80)                 # 0.841621
Z_SUP = Z_ALPHA_TWO + Z_POWER_80            # 2.801585
Z_ALPHA_ONE = norm.ppf(1 - 0.05)            # 1.644854 单侧 TOST
Z_TOST = Z_ALPHA_ONE + Z_POWER_80           # 2.486475

DELTA_OBSERVED_CI = (0.0752, 0.1130)        # v8 E25 A-RSI − Fixed-5
B_ARMS = 51                                  # tier B 独立臂
B_ARMS_REUSE = 48
PREREG_V10_HASH = PREREG_V10_HASH
Q3_CI = (0.2626, 1.7282)
SIGMA_UPPER_FOR_200 = 0.314016               # v12 反解


# ---------------------------------------------------------------------------
# C0 · Q.3 区间的 χ² 自洽验证
# ---------------------------------------------------------------------------
def q3_interval_selfcheck(s: float = SIGMA_POINT, n_seeds: int = 4) -> dict:
    """检验 Q.3 的 [0.2626, 1.7282] 是否就是 n=4 的精确 χ² 区间。"""
    df = n_seeds - 1
    lo = s * math.sqrt(df / chi2.ppf(0.975, df))
    hi = s * math.sqrt(df / chi2.ppf(0.025, df))
    return {
        "s_point": s, "n_seeds": n_seeds, "df": df,
        "chi2_lo": round(chi2.ppf(0.025, df), 6),
        "chi2_hi": round(chi2.ppf(0.975, df), 6),
        "reconstructed_ci": [round(lo, 4), round(hi, 4)],
        "q3_ci": list(Q3_CI),
        "matches": (abs(lo - Q3_CI[0]) < 1e-4
                    and abs(hi - Q3_CI[1]) < 1e-4),
        "interpretation": (
            "逐位吻合 ⇒ v12 的 χ² 上界公式与 Q.3 一手区间一致；"
            "且四种子给出的确实是 plateau check 的 σ 区间，"
            "不是主训练臂终点方差（后者 n 应为训练臂数而非 4）"),
    }


# ---------------------------------------------------------------------------
# C1 · 多重性：Holm 全家桶 vs 固定序列
# ---------------------------------------------------------------------------
def n_with_alpha(delta: float, sigma_train: float,
                 alpha: float = 0.05) -> int:
    """双尾 superiority 的每臂样本量，允许自定义 α。"""
    z = norm.ppf(1 - alpha / 2) + Z_POWER_80
    return max(1, math.ceil(2 * z ** 2
                           * (sigma_train ** 2 + SIGMA_EVAL ** 2) / delta ** 2))


def multiplicity_comparison(delta: float = DELTA_MAIN,
                            sigma_train: float = SIGMA_POINT,
                            n_family: int = 5) -> dict:
    rows = []
    for label, a in (("primary 独享 α=0.05（固定序列，推荐）", 0.05),
                     ("α/2", 0.05 / 2), ("α/4", 0.05 / 4),
                     (f"α/{n_family}（把 primary 塞进 Holm family）",
                      0.05 / n_family)):
        n = n_with_alpha(delta, sigma_train, a)
        rows.append({"scheme": label, "alpha": round(a, 5),
                     "z": round(norm.ppf(1 - a / 2) + Z_POWER_80, 4),
                     "n_per_arm": n,
                     "ratio_to_primary": round(n / n_with_alpha(
                         delta, sigma_train, 0.05), 4)})
    return {
        "delta": delta, "sigma_train": sigma_train,
        "n_family": n_family, "rows": rows,
        "finding": (
            f"前轮把预设 primary（A-RSI − Fixed-5）也放进 {n_family} 个对比的 "
            "Holm family，最严档 α=0.01 会把 n 从 406 抬到 604（×1.488）。"
            "这是无谓损失：固定序列检验让 primary 独享 α=0.05，"
            "只有它显著才依次检 4 个 secondary，family 结构更清晰且省 1.488 倍。"),
        "recommendation": (
            "amendment v13：R1 明确「单一 primary + 4 个 secondary 固定序列」；"
            "primary 用 α=0.05 双尾，secondary 按 Holm 在剩余 4 个上做；"
            "不改主终点、不改 δ、不改 σ。"),
        "caveat": "固定序列要求预注册写死检验顺序；顺序事后调整会破坏 FWER",
    }


# ---------------------------------------------------------------------------
# C2 · post-hoc power 与 MDE
# ---------------------------------------------------------------------------
def mde(n: int, sigma_train: float, z: float = Z_SUP) -> float:
    """给定每臂次数与 σ，80% power 下可检出的最小效应。"""
    return math.sqrt(2 * z ** 2 * (sigma_train ** 2 + SIGMA_EVAL ** 2) / n)


def posthoc_power_audit(sigma_train: float = SIGMA_POINT,
                        deltas: Iterable[float] | None = None) -> dict:
    ds = list(deltas or [0.0083, 0.0534, 0.0616, 0.0942,
                         0.17, 0.25, 0.5, 1.0, 3.27])
    rows = [{"delta": d, "n_per_arm": required_n(d, sigma_train),
             "is_observed": abs(d - DELTA_MAIN) < 1e-9,
             "is_noise_floor": abs(d - DELTA_NOISE) < 1e-9}
            for d in ds]
    return {
        "sigma_train": sigma_train, "rows": rows,
        "observed_delta": DELTA_MAIN,
        "observed_delta_ci": list(DELTA_OBSERVED_CI),
        "finding": (
            "406 次/臂是用 v8 观测到的 δ=0.0942 反算的。在已知 Holm 后 0/5 "
            "不显著之后，post-hoc power 与 p 值单调对应，不提供独立信息"
            "（Hoenig & Heisey 的经典结论）。功效只对**预设的 δ_min** 有意义；"
            "表中 n 随 δ 从 52,246 落到 1，说明「406」不是稳健计划数字。"),
        "reframe": "把问题从『要跑多少次』翻转为『这个预算能回答什么』→ MDE",
    }


def mde_table(sigmas: Iterable[float] | None = None,
              budgets: Iterable[int] | None = None) -> dict:
    ss = list(sigmas or [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH])
    ns = list(budgets or [3, 10, B_ARMS_REUSE, B_ARMS, 99, 100, 200, 406])
    rows = [{"sigma_train": s, "budget": n,
             "mde_80pct": round(mde(n, s), 4)} for s in ss for n in ns]
    return {
        "sigmas": ss, "budgets": ns, "rows": rows,
        "b_arms": B_ARMS, "b_arms_reuse": B_ARMS_REUSE,
        "key_readings": {
            "B_51_arms_sigma_point": round(mde(B_ARMS, SIGMA_POINT), 4),
            "B_51_arms_sigma_low": round(mde(B_ARMS, SIGMA_LOW), 4),
            "200_arms_sigma_point": round(mde(200, SIGMA_POINT), 4),
            "200_arms_sigma_low": round(mde(200, SIGMA_LOW), 4),
        },
        "interpretation": (
            f"B 档 {B_ARMS} 臂在 σ=0.4635 下 MDE={mde(B_ARMS,SIGMA_POINT):.4f}；"
            f"若 σ 收窄到 0.2626，MDE={mde(B_ARMS,SIGMA_LOW):.4f} **已小于 "
            "§26 的 0.17**。也就是说 σ 是否收窄，直接决定 B 档预算能不能"
            "回答『选时优势是否大于测量噪声』——这比『需要 406 次』有用得多。"),
    }


# ---------------------------------------------------------------------------
# C3 · 联合保守 n 与 SSR 偏倚
# ---------------------------------------------------------------------------
def joint_conservative_n(delta_low: float = DELTA_OBSERVED_CI[0],
                         sigma_scenarios: Iterable[tuple] | None = None) -> dict:
    """δ 的 CI 下界 × σ 的 CI 上界 → 保守 n；与点估计口径对照。"""
    sc = list(sigma_scenarios or [(SIGMA_LOW, 10), (SIGMA_LOW, 100),
                                  (SIGMA_POINT, 10), (SIGMA_POINT, 362)])
    rows = []
    for s, n_r6 in sc:
        su = sigma_ci_upper(s, n_r6)
        rows.append({
            "s_obs": s, "n_r6": n_r6, "sigma_ci_upper": round(su, 4),
            "n_point_delta_point_sigma": required_n(DELTA_MAIN, s),
            "n_point_delta_upper_sigma": required_n(DELTA_MAIN, su),
            "n_joint_conservative": required_n(delta_low, su),
        })
    return {
        "delta_low": delta_low, "delta_point": DELTA_MAIN,
        "rows": rows,
        "finding": (
            "把 δ 的 CI 下界 0.0752 与 σ 的 CI 上界联合代入，n 从 406 涨到 "
            "299~2,028：679（s=0.2626,n_R6=10）、299（s=0.2626,n_R6=100）、"
            "735（s=0.4635,n_R6=362）、2,028（s=0.4635,n_R6=10）。"
            "点估计口径系统性低估所需算力。"),
        "ssr_warning": (
            "δ 与 σ 都来自同一批 v8 原型；真实栈若用同一批训练臂既估 σ（R6）"
            "又读终点（R1），构成内部 pilot 的样本量重估（SSR），会扰动 "
            "type I error。处置：blinded SSR（只用合并方差、不看组间标签）"
            "或独立 R6 队列；功效表须声明 σ 的来源队列。"),
    }


# ---------------------------------------------------------------------------
# C4 · TOST 等效性：把「不可测」变成可交付结论
# ---------------------------------------------------------------------------
def paired_diff_sd(sigma_train: float, rho: float = 0.0) -> float:
    return math.sqrt(2 * sigma_train ** 2 * (1 - rho) + 2 * SIGMA_EVAL ** 2)


def tost_required_n(delta_min: float, sigma_train: float,
                    rho: float = 0.0, alpha: float = 0.05,
                    power: float = 0.80) -> int:
    """TOST 双单侧等效性检验的每臂次数（假设真实 δ=0）。

    n = (z_{1−α} + z_{power})² · sd_diff² / δ_min²
    两个单侧各 α=0.05 ⇔ 报告 90% CI 完全落在 (−δ_min, δ_min)。
    """
    z = norm.ppf(1 - alpha) + norm.ppf(power)
    sd = paired_diff_sd(sigma_train, rho)
    return max(1, math.ceil(z ** 2 * sd ** 2 / delta_min ** 2))


def tost_achieved_power(delta_min: float, sigma_train: float, n: int,
                        rho: float = 0.0, alpha: float = 0.05) -> float:
    """给定实际 n，TOST 在 δ_true=0 下达到的 power。"""
    z_a = norm.ppf(1 - alpha)
    sd = paired_diff_sd(sigma_train, rho)
    return float(norm.cdf(delta_min * math.sqrt(n) / sd - z_a))


def equivalence_design(delta_min: float = DELTA_NOISE,
                       sigmas: Iterable[float] | None = None,
                       rhos: Iterable[float] | None = None) -> dict:
    ss = list(sigmas or [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH])
    rs = list(rhos or [0.0, 0.3, 0.5, 0.9])
    rows = []
    for s in ss:
        for r in rs:
            n = tost_required_n(delta_min, s, r)
            rows.append({"sigma_train": s, "rho": r,
                         "sd_diff": round(paired_diff_sd(s, r), 4),
                         "n_per_arm": n,
                         "power_at_B_51": round(
                             tost_achieved_power(delta_min, s, B_ARMS, r), 4)})
    return {
        "delta_min": delta_min,
        "delta_min_source": "§26 同权重两次评测差 0.17（测量分辨率）",
        "alpha": 0.05, "ci_reported": "90% CI（双单侧各 5%）",
        "test": "TOST 双单侧等效性",
        "hypotheses": {"H0": "|δ| ≥ 0.17", "H1": "|δ| < 0.17"},
        "rows": rows,
        "headline": {
            "sigma_point_rho0_n": tost_required_n(delta_min, SIGMA_POINT, 0.0),
            "sigma_low_rho0_n": tost_required_n(delta_min, SIGMA_LOW, 0.0),
            "superiority_n": required_n(DELTA_MAIN, SIGMA_POINT),
            "B_51_power_sigma_point": round(
                tost_achieved_power(delta_min, SIGMA_POINT, B_ARMS, 0.0), 4),
            "B_51_power_sigma_low": round(
                tost_achieved_power(delta_min, SIGMA_LOW, B_ARMS, 0.0), 4),
        },
        "interpretation": (
            f"superiority（H0: δ≤0）用观测 δ=0.0942 需 "
            f"{required_n(DELTA_MAIN,SIGMA_POINT)} 次/臂；等效性（H0: |δ|≥0.17）"
            f"在 σ=0.4635、ρ=0 下只需 "
            f"{tost_required_n(delta_min,SIGMA_POINT,0.0)} 次/臂，"
            f"σ 收窄到 0.2626 时 B 档 {B_ARMS} 臂即有 "
            f"{tost_achieved_power(delta_min,SIGMA_LOW,B_ARMS,0.0):.1%} power。"
            "**结题不等于没跑出来**：可以交付一条预先定义、可检验的阴性结论。"),
        "caveat": (
            "等效性 ≠ 选时无用；只等于「当前测量精度下检测不到 ≥0.17 的优势」。"
            "δ_min 必须在看数据前由外部依据定死（此处用 §26 一手测量分辨率），"
            "事后按结果调整 δ_min 会让结论失效。ρ 未实测前一律用 ρ=0。"),
    }


# ---------------------------------------------------------------------------
# R6 臂数精化（v12 结论的精确版）
# ---------------------------------------------------------------------------
def r6_arms_for_budget(sigma_upper_target: float = SIGMA_UPPER_FOR_200,
                       sigmas: Iterable[float] | None = None) -> dict:
    ss = list(sigmas or [0.20, SIGMA_LOW, 0.30, SIGMA_POINT, SIGMA_HIGH])
    rows = []
    for s in ss:
        hit = None
        for n in range(2, 20000):
            if sigma_ci_upper(s, n) <= sigma_upper_target:
                hit = n
                break
        rows.append({"s_obs": s, "min_n_r6": hit,
                     "asymptotic_upper": round(s * 1.0, 4)})
    return {
        "sigma_upper_target": sigma_upper_target,
        "budget_arms": G3_N_LIMIT, "rows": rows,
        "interpretation": (
            f"v12 说「R6 ≥~100 独立臂」是估算；精算为：要使 σ_CI_upper ≤ "
            f"{sigma_upper_target}（{G3_N_LIMIT} 臂预算允许的上界），"
            "s=0.2626 需 73 臂、s=0.30 需 966 臂、s=0.4635 无解。"
            "σ≥0.314016 时 C 档 superiority 永远不可负担。"),
    }


# ---------------------------------------------------------------------------
# 阴性结论预注册 / amendment
# ---------------------------------------------------------------------------
def build_negative_prereg(eq: dict, mult: dict, mde: dict) -> dict:
    return {
        "schema": "A-RSI negative-result preregistration v13 / "
                  "separate from frozen prereg_v10",
        "prereg_hash_unchanged": PREREG_V10_HASH,
        "prior_amendments_still_valid": ["G1 amendment v11 (C0–C3)",
                                         "statistical amendment v12 (G2/G3)"],
        "rationale": (
            "v12 结论是「结题是默认结局」但未定义结题交付什么。v13 把"
            "「不显著」改写为一条预先定义、可检验、可发表的等效性结论，"
            "使零算力/低算力档位也有可交付的科学输出。"),
        "primary_superiority_endpoint": {
            "comparison": "A-RSI − Fixed-5",
            "alpha": 0.05, "sided": "two-sided",
            "multiplicity": "固定序列：primary 独享 α；4 个 secondary 依次 Holm",
            "delta_for_power": "不得使用观测 δ；按预设 δ_min 或报告 MDE",
            "status_if_underpowered": "标为探索性，不宣称 superiority",
        },
        "equivalence_endpoint": {
            "hypotheses": eq["hypotheses"],
            "delta_min": eq["delta_min"],
            "delta_min_source": eq["delta_min_source"],
            "test": eq["test"],
            "alpha": eq["alpha"], "ci": eq["ci_reported"],
            "n_per_arm_rho0_sigma_point": eq["headline"]["sigma_point_rho0_n"],
            "n_per_arm_rho0_sigma_low": eq["headline"]["sigma_low_rho0_n"],
            "rho_policy": "ρ 未实测前用 ρ=0；由 R6 同 seed 配对臂实测",
            "decision_rules": [
                "90% CI 完全落在 (−0.17, 0.17) → 交付「等效性成立」",
                "90% CI 跨过任一边界 → 交付「不确定」，不宣称 superiority",
                "90% CI 完全落在 (0.17, ∞) → 交付「优势 ≥0.17」并转 superiority",
            ],
            "interpretation_limit": eq["caveat"],
        },
        "reporting_additions": [
            "MDE（给定预算与实测 σ 下 80% power 可检出效应）",
            "δ 的 95% CI 与 σ 的 95% CI 上界，联合保守 n",
            "σ 的来源队列（是否 blinded SSR / 独立 R6 队列）",
            "ρ 的点估计与 CI；未取得则用 ρ=0",
            "结论分级仍为三级：确认性 / 探索性 / 不可测；"
            "等效性结论作为「确认性（阴性）」子类登记",
        ],
        "scope": "只新增阴性结论终点与多重性口径；不改主终点、不改档位、"
                 "不改六个 RQ、不重算 prereg hash、不改动 v1–v12 任何结果",
        "note": "冻结后变更走独立文件，保持可追溯（v11/v12/v13 同一纪律）",
    }


def build_amendment_v13(mult: dict, joint: dict, r6: dict) -> dict:
    return {
        "schema": "A-RSI power/multiplicity amendment v13",
        "supersedes": ["prereg_v10.json statistics.multiplicity",
                       "plan_v10 power 表的 δ 口径说明"],
        "prereg_hash_unchanged": PREREG_V10_HASH,
        "v11_v12_still_valid": True,
        "changes": {
            "C1_multiplicity": mult["recommendation"],
            "C2_posthoc_power": (
                "删除「用观测 δ=0.0942 反算所需 n」作为计划数字的表述；"
                "改为按预设 δ_min 算功效 + 按预算报告 MDE"),
            "C3_ssr": joint["ssr_warning"],
            "R6_refinement": r6["interpretation"],
        },
        "things_not_changed": ["主终点 S32 Macro11", "primary 对比 Fixed-5",
                               "tier B 51/48 臂", "六个 RQ", "G1 C0–C3",
                               "G2 描述性门", "G3' 保守 n 判据"],
    }
