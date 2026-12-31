"""A-RSI · 第二十二轮：拍板时序、零算力结题与结论等级注册表（独立实现）

前二十一轮把「怎么判定 δ」「判定哪个 estimand」都钉死了，但留下两处
**执行时序**上的回环，都是第十八轮 R1（循环依赖）家族的变体：

  H1 · δ_design 拍板时序回环
    v18 纪律：`δ_design = δ_min/2 = 0.085` **看数据前拍板**，
              `n* = n(δ_design, σ_CI_upper)` 单点选档；
    v20 D4 规则：`Phase 0 回填 σ_CI_upper 后：① 选 B ② 查 δ_max(B,σ)`
              `③ 拍板 δ_design ≤ δ_max 则按三档报告 power`。
    步骤 ③ 把「拍板」放在 Phase 0 数据之后 ⇒ 同一份协议里
    `still_pending_decisions` 说看数据前拍板，D4 说看数据后拍板。
    且 δ_design 一旦冻结，σ 出来后 n* 唯一确定，根本不需要再拍一次板。

  H2 · 零算力结题路径不可执行
    唯一报告「下一步」写：预算不可负担 → **按 G_eq 如实结题为「不可测」**。
    但 G_eq 是 TOST 等效性路径，本身需要算力：
    δ=0 → 67/191/2536 臂，δ_design=0.085 → 194/550/7323 臂（三个 σ 上界情景）。
    「预算不可负担」时 G_eq 同样跑不动 ⇒ 不能声称「已按 G_eq 结题」。

本模块独立复算两处回环的量化后果，并给出**结论等级注册表**：
零算力能合法声明什么、不能声明什么。

    python timing_registry_v22.py [--json]

全部为解析计算与合成统计量模拟，**不是训练、不产出真实训练或评测结果**。
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np
from scipy.stats import chi2, norm

# 独立常数（来源：论文 / 协议文本，不经被测模块）
DELTA_MIN = 0.17
DELTA_DESIGN = 0.085
DELTA_OBS = 0.0942
DELTAS_SENSITIVITY = (0.0, DELTA_DESIGN, DELTA_OBS)
SIGMA_EVAL = 0.17 / math.sqrt(2)
SIGMA_SCENARIOS = (0.2626, 0.4635, 1.7282)   # Q.3 四种子 plateau check 的 s
R6_ARMS = 73
DF_R6 = R6_ARMS - 1
CI_FACTOR = math.sqrt(DF_R6 / chi2.ppf(0.025, DF_R6))
SIGMA_UPPER = {s: s * CI_FACTOR for s in SIGMA_SCENARIOS}
Z_A = norm.ppf(0.95)
Z_95 = norm.ppf(0.975)
Z_SUP = norm.ppf(0.975)
Z_POWER = norm.ppf(0.80)
Z_POWER_HALF = norm.ppf(0.90)
Z_TOST = Z_A + Z_POWER_HALF
N_SIM = 60_000
SEED = 20261215


def sd_paired(sigma_upper: float) -> float:
    return math.sqrt(2 * sigma_upper ** 2 + 2 * SIGMA_EVAL ** 2)


def power_analytic(delta_true: float, sigma_upper: float, n: int) -> float:
    se = sd_paired(sigma_upper) / math.sqrt(n)
    if DELTA_MIN <= Z_A * se:
        return 0.0
    return float(max(0.0, min(1.0,
                             norm.cdf((DELTA_MIN - delta_true) / se - Z_A)
                             - norm.cdf((-DELTA_MIN - delta_true) / se + Z_A))))


def n_for_power(delta_true: float, sigma_upper: float,
                target: float = 0.80) -> int:
    lo, hi = 1, 2_000_000
    while lo < hi:
        mid = (lo + hi) // 2
        if power_analytic(delta_true, sigma_upper, mid) < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def delta_max_for_budget(n: int, sigma_upper: float,
                         target: float = 0.80) -> float:
    if power_analytic(0.0, sigma_upper, n) < target:
        return float("nan")
    lo, hi = 0.0, DELTA_MIN
    for _ in range(80):
        mid = (lo + hi) / 2
        if power_analytic(mid, sigma_upper, n) < target:
            hi = mid
        else:
            lo = mid
    return lo


# ---------------------------------------------------------------------------
# H1 · 看 σ 后重选 δ_design 的设计声明漂移
# ---------------------------------------------------------------------------
def post_sigma_selection(n_sim: int = N_SIM, budget: int = 550,
                         seed: int = SEED) -> dict:
    """若允许按 Phase 0 的 σ̂ 上界重选 δ_design，量化设计声明漂移。

    注意边界：δ_design 只影响**样本量预算**，不进拒绝域（v18 已钉死），
    所以看数据后改它**不会造成 I 类错误膨胀**；它破坏的是预注册纪律与
    设计声明的可复现性，并可能把「power 不足」粉饰成「设计情景取更小值」。
    """
    rng = np.random.default_rng(seed)
    s_true = 0.4635                       # 与 v20 D3 / 曲面口径一致
    upper_planned = SIGMA_UPPER[s_true]
    s_hat = s_true * np.sqrt(rng.chisquare(DF_R6, n_sim) / DF_R6)
    upper = s_hat * CI_FACTOR
    sample = upper[:4_000]
    dmax = np.array([delta_max_for_budget(budget, float(u))
                     if not math.isnan(delta_max_for_budget(budget, float(u)))
                     else 0.0 for u in sample])
    # 规则 ③ 的两种常见读法
    chosen_cap = np.minimum(DELTA_DESIGN, dmax)     # 保守：不超过冻结值
    chosen_free = dmax.copy()                       # 自由：直接取上界
    true_power = power_analytic(DELTA_DESIGN, s_true, budget)
    claimed_power = power_analytic(DELTA_DESIGN, upper_planned, budget)
    return {
        "n_sim": n_sim, "budget_per_arm": budget, "seed": seed,
        "sigma_true": s_true, "upper_planned": round(upper_planned, 6),
        "delta_design_frozen": DELTA_DESIGN,
        "delta_max_at_planned_upper": round(
            delta_max_for_budget(budget, upper_planned), 6),
        "upper_distribution": {
            "median": round(float(np.median(upper)), 6),
            "p10": round(float(np.quantile(upper, 0.10)), 6),
            "p90": round(float(np.quantile(upper, 0.90)), 6)},
        "delta_max_distribution": {
            "median": round(float(np.median(dmax)), 6),
            "p10": round(float(np.quantile(dmax, 0.10)), 6),
            "p90": round(float(np.quantile(dmax, 0.90)), 6),
            "min": round(float(dmax.min()), 6),
            "max": round(float(dmax.max()), 6),
            "pct_below_frozen": round(float((dmax < DELTA_DESIGN).mean()), 4),
            "pct_above_frozen": round(float((dmax > DELTA_DESIGN).mean()), 4)},
        "chosen_delta_design_if_post_sigma": {
            "capped_at_frozen": {
                "median": round(float(np.median(chosen_cap)), 6),
                "p10": round(float(np.quantile(chosen_cap, 0.10)), 6),
                "p90": round(float(np.quantile(chosen_cap, 0.90)), 6),
                "pct_changed": round(float((chosen_cap != DELTA_DESIGN).mean()), 4)},
            "free_at_delta_max": {
                "median": round(float(np.median(chosen_free)), 6),
                "p10": round(float(np.quantile(chosen_free, 0.10)), 6),
                "p90": round(float(np.quantile(chosen_free, 0.90)), 6),
                "pct_changed": 1.0}},
        "claimed_power_by_rule": round(claimed_power, 6),
        "true_power_at_sigma_true": round(true_power, 6),
        "verdict": (
            "H1：B=550、s=0.4635 时，δ_max(B, σ̂ 上界) 随 Phase 0 抽样在 "
            "宽区间内波动（见 p10/p90），并非冻结常量；"
            "若照 D4 步骤 ③ 在 Phase 0 后「拍板 δ_design」，"
            "设计情景就从预注册常量退化为数据依赖的随机变量。"
            "**边界**：δ_design 不进拒绝域，故不造成 I 类错误膨胀；"
            "但会破坏「看数据前拍板、拍板后不得切换」，"
            "并留下把 power 不足粉饰成「设计情景取更小值」的通道。"),
        "minimal_fix": (
            "把 D4 步骤 ③ 从「拍板 δ_design」改为「**核对**已冻结的 δ_design」："
            "δ_design 在 Phase 0 **之前**写入冻结字段（默认 0.085，三档敏感性同时报）；"
            "Phase 0 后只允许查 power / 决定是否追加预算或如实标注，"
            "不得重选 δ_design、不得降 δ_min、不得改拒绝域。"),
    }


# ---------------------------------------------------------------------------
# H2 · G_eq 路径的算力门槛（零算力结题不可执行）
# ---------------------------------------------------------------------------
def geq_cost() -> dict:
    rows = []
    for s in SIGMA_SCENARIOS:
        su = SIGMA_UPPER[s]
        row = {"s": s, "sigma_upper": round(su, 6), "n_by_delta": {}}
        for d in DELTAS_SENSITIVITY:
            n = n_for_power(d, su)
            row["n_by_delta"][f"delta_{d}"] = {
                "n_per_arm": n,
                "total_trainings": n * 6,
                "power": round(power_analytic(d, su, n), 4)}
        rows.append(row)
    return {
        "rows": rows, "arms": 6,
        "verdict": (
            "H2：G_eq 是 TOST 等效性**检验**路径，本身要算力。"
            "在 s=0.4635 情景下，δ_design=0.085 需 550 臂/策略 × 6 = 3,300 次训练；"
            "即便最乐观的 δ=0 也需 191 臂 × 6 = 1,146 次。"
            "所以「预算不可负担 → 按 G_eq 结题」是执行回环："
            "预算不可负担时 G_eq 同样跑不动，不能声称「已按 G_eq 结题」。"),
        "minimal_fix": (
            "把「零算力结题」与「G_eq 阴性结论」分成两个结论等级："
            "前者是 L2「无确认性结论」的如实声明，后者是 L1 需算力检验。"
            "报告措辞改为：预算不足时**按 L2 如实登记「E_timing 在当前预算下未获"
            "确认性结论」**；G_eq 仅在预算足且真实栈跑完后才能给出。"),
    }


# ---------------------------------------------------------------------------
# 结论等级注册表（零算力能合法声明什么）
# ---------------------------------------------------------------------------
CONCLUSION_REGISTRY = {
    "L0_design_and_protocol": {
        "label": "设计 / 协议层结论（零算力可得）",
        "requires_training": False,
        "may_claim": [
            "预算曲面 n(δ,σ) 与拍板矩阵、δ_max(B,σ) 上界",
            "5 条判定规则 + 探索性兜底格 = 6 格完备且互斥（独立 MC）",
            "n_crit=206.191 与 α 方案的独立复核",
            "E_timing / E_headline 分层与 A7 覆盖声明校订",
            "σ 上界不确定性传播与 p90/p95 余量规则",
            "预注册冻结、invariant 15 字段 diffs=0",
        ],
        "must_not_claim": [
            "A-RSI 与 Fixed-5 的相对优劣",
            "等效性成立或优势成立",
            "「选时无用」或「刷新时机无效应」",
            "论文 +3.27 被验收或被否定",
            "任何真实 Macro11 数值或训练结果",
        ],
    },
    "L1_preregistered_result": {
        "label": "预注册确认性结论（需真实栈算力）",
        "requires_training": True,
        "gate": "G3 superiority 或 G_eq TOST 等效性，按 6 格判定分区归类",
        "minimum_cost": "s=0.4635：δ=0 → 191 臂/策略；δ_design=0.085 → 550 臂/策略（×6 臂）",
        "must_report": ["90%/95% CI 双报", "6 格显式分布与 V26 分区校验",
                        "V18–V26 lint", "C1–C6 系统契约", "estimand 分层"],
    },
    "L2_no_confirmatory_conclusion": {
        "label": "无确认性结论（零算力，预算不足时的如实登记）",
        "requires_training": False,
        "may_claim": "E_timing 在当前预算与 σ 上界下未获确认性结论；已交付设计与协议层成果",
        "must_not_claim": [
            "「已按 G_eq 结题」", "等效性成立", "选时无用",
            "「不可测」被解释为论文 headline 不可测",
        ],
        "wording": "预算不足 → 按 L2 如实登记「E_timing 未获确认性结论」，"
                   "不降 δ_min、不改拒绝域、不做事后 power 粉饰；"
                   "G_eq 仅在预算足且真实栈跑完后可用。",
    },
    "why_registry": (
        "第十八轮 R1 拆掉「Phase 0 判定 δ_true」的循环依赖后，"
        "同类回环又在两处出现：v20 D4 把拍板放到 Phase 0 之后（H1），"
        "以及把需算力的 G_eq 写成零算力结题路径（H2）。"
        "结论等级注册表把「能说什么」绑定到「做了什么」，堵住这两个通道。"),
}


TWO_STAGE_RULE = {
    "stage_0_pre_data": (
        "看数据前冻结：δ_design（默认 δ_min/2=0.085，三档 0 / 0.085 / 0.0942 同时报）、"
        "δ_min 基准、先验 DGP、α 方案、固定序列、TOST z、五判定分支、停跑条件、C1–C6。"
        "写入冻结字段后不得因 Phase 0 观测而重选。"),
    "stage_1_post_phase0": (
        "Phase 0 只产出 σ/ρ/τ（不产出 δ、不判定 δ_true）。"
        "用 σ_CI_upper 查 n(δ_design, σ) 与 δ_max(B,σ)，"
        "核对已冻结 δ_design 是否 ≤ δ_max；"
        "只允许三种动作：按 n* 执行 / 追加预算（按 p90/p95 留余量）/ 按 L2 如实登记，"
        "**不得重选 δ_design、不得降 δ_min、不得改拒绝域**。"),
    "note": "两段式把 v18「n* 单点选档」与 v20「拍板矩阵」合并为同一条无回环流程；"
            "δ_design 仍只影响样本量预算，不进拒绝域。",
}


def collect() -> dict:
    return {
        "schema": "A-RSI timing & conclusion registry audit v22",
        "independence": {
            "no_imports_of_tested_modules": True,
            "constants": {"delta_min": DELTA_MIN,
                          "delta_design": DELTA_DESIGN,
                          "delta_obs": DELTA_OBS,
                          "sigma_scenarios": list(SIGMA_SCENARIOS),
                          "ci_upper_factor": CI_FACTOR,
                          "sigma_upper": {str(k): round(v, 6)
                                         for k, v in SIGMA_UPPER.items()},
                          "z_tost": Z_TOST},
            "n_sim": N_SIM, "seed": SEED,
        },
        "H1_post_sigma_selection": post_sigma_selection(),
        "H2_geq_cost": geq_cost(),
        "conclusion_registry": CONCLUSION_REGISTRY,
        "two_stage_rule": TWO_STAGE_RULE,
        "findings": [
            "H1 δ_design 拍板时序回环：v20 D4 步骤③与 v18「看数据前拍板」冲突",
            "H2 零算力结题路径不可执行：G_eq 本身需 191–7323 臂",
            "H3 结论等级注册表：把「能说什么」绑定到「做了什么」",
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI timing registry v22")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = collect()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 76)
    print("A-RSI · 第二十二轮 拍板时序、零算力结题与结论等级注册表")
    print("=" * 76)
    h1 = d["H1_post_sigma_selection"]
    print(f"[H1] B={h1['budget_per_arm']}, s={h1['sigma_true']}, "
          f"冻结 δ_design={h1['delta_design_frozen']}")
    print(f"     规划上界 {h1['upper_planned']} 处 δ_max="
          f"{h1['delta_max_at_planned_upper']}")
    print(f"     δ_max 分布 p10/中位/p90 = "
          f"{h1['delta_max_distribution']['p10']} / "
          f"{h1['delta_max_distribution']['median']} / "
          f"{h1['delta_max_distribution']['p90']}")
    print(f"     低于冻结值比例 {h1['delta_max_distribution']['pct_below_frozen']}")
    print(f"     声称 power {h1['claimed_power_by_rule']} vs "
          f"真实 σ 下 power {h1['true_power_at_sigma_true']}")
    print(f"     ⇒ {h1['verdict'][:150]} ...")
    h2 = d["H2_geq_cost"]
    print(f"\n[H2] G_eq 算力门槛（×6 臂）")
    for r in h2["rows"]:
        cells = ", ".join(f"δ={k[6:]}:{v['n_per_arm']}"
                          for k, v in r["n_by_delta"].items())
        print(f"     s={r['s']}: {cells}")
    print(f"\n[H3] 结论等级：L0 零算力设计层 / L1 需算力确认性 / L2 零算力如实登记")
    print(f"     两段式：{d['two_stage_rule']['note']}")
    print("=" * 76)


if __name__ == "__main__":
    main()
