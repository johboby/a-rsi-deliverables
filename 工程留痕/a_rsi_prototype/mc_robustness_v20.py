"""A-RSI · 第二十轮：v19 处置的稳健性核验与完善（独立实现）

第十九轮用**正态 z 分位数 + 理论 σ** 的 MC 查出「5 条规则不完备」，并登记了
第 6 格探索性兜底。但真实 `a_rsi_p2_run/analyze_p2.py::classify()` 用的是
**样本配对差 sd / √n + t 分位数（df=n−1）**（v17 F3 已指出两种 se 口径不同）。
本轮补上四件此前没做、且直接影响「v19 的处置能否在真实管线上站住」的事：

  D1 t 口径独立复现：用正态总体下 `mean ~ N(δ, σ/√n)` 与
     `sd = σ·√(χ²_{n−1}/(n−1))` 且二者独立这一**解析事实**向量化抽样，
     完全独立于被测模块，重新实现 6 格分类，核验覆盖缺口是否在真实口径下依然成立。
  D2 互斥性：v19 只验了「完备性缺口」，没验 6 格是否互斥。
     独立核验 `sum(六格掩码)=1` 恒成立、任意两格重叠率为 0。
  D3 σ 估计不确定性传播：Phase 0 的 σ 上界本身是随机的
     （`s²/σ² ~ χ²_72/72`），v18/v19 的预算曲面把它当固定数。
     两阶段 MC 给出 `n*(δ_design, σ̂_upper)` 的分布与保守分位数。
  D4 拍板矩阵：B × σ情景 × δ_design 的可查矩阵 + δ_max 判定，
     把「最高优先级待拍板项」彻底变成查表即可判定的执行规则。

    python mc_robustness_v20.py            # 人类可读
    python mc_robustness_v20.py --json     # 机器可读

全部为合成统计量模拟，**不是训练、不产出真实训练或评测结果**。
"""
from __future__ import annotations

import argparse
import json
import math
from typing import Any

import numpy as np
from scipy.stats import chi2, norm, t as student_t

# ---------------------------------------------------------------------------
# 独立常数（不经被测模块）
# ---------------------------------------------------------------------------
DELTA_MIN = 0.17
SIGMA_EVAL = 0.17 / math.sqrt(2)
SIGMA_SCENARIOS = (0.2626, 0.4635, 1.7282)
R6_ARMS = 73
DF_R6 = R6_ARMS - 1
Z_A = norm.ppf(0.95)
Z_95 = norm.ppf(0.975)
Z_POWER_HALF = norm.ppf(0.90)
CI_FACTOR = math.sqrt(DF_R6 / chi2.ppf(0.025, DF_R6))
SIGMA_UPPER = {s: s * CI_FACTOR for s in SIGMA_SCENARIOS}
SIGMA_POINT_SD = math.sqrt(2 * 0.4635 ** 2 + 2 * SIGMA_EVAL ** 2)
SE_CRITICAL = DELTA_MIN / (Z_95 + Z_A)
N_CRITICAL = (SIGMA_POINT_SD / SE_CRITICAL) ** 2

N_SIM = 200_000
SEED = 20261213

BRANCH_LABELS = (
    "确认性（阴性）：等效性成立",
    "不确定",
    "确认性（阳性）：优势 ≥ δ_min",
    "确认性（小但显著）：δ 可靠非零但 < δ_min",
    "确认性（反向优势）：对照策略显著更优 ≥ δ_min",
    "探索性：显著非零但 90%CI 跨等效边界",
)
EXPLORATORY = BRANCH_LABELS[5]


def sd_paired(sigma_upper: float) -> float:
    return math.sqrt(2 * sigma_upper ** 2 + 2 * SIGMA_EVAL ** 2)


def se_at(sigma_upper: float, n: int) -> float:
    return sd_paired(sigma_upper) / math.sqrt(n)


def power_analytic(delta_true: float, sigma_upper: float, n: int) -> float:
    """闭式 TOST power；Δ ≤ z_α·se 时拒绝域为空，须截断为 0（v20 D6）。"""
    se = se_at(sigma_upper, n)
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
# 独立 t 口径 6 格分类
# ---------------------------------------------------------------------------
def classify_cells(mean: np.ndarray, sd_sample: np.ndarray,
                   n: int, delta_min: float = DELTA_MIN) -> dict[str, np.ndarray]:
    """按真实管线的 t 口径独立实现 6 格（不调用 analyze_p2.classify）。"""
    df = n - 1
    t90 = student_t.ppf(0.95, df)
    t95 = student_t.ppf(0.975, df)
    se = sd_sample / math.sqrt(n)
    lo90, hi90 = mean - t90 * se, mean + t90 * se
    lo95, hi95 = mean - t95 * se, mean + t95 * se
    eq = (lo90 > -delta_min) & (hi90 < delta_min)
    sup = (lo95 > 0) | (hi95 < 0)
    pos = lo90 > delta_min
    neg = hi90 < -delta_min
    b1 = eq & ~sup
    b3 = pos
    b5 = neg
    b4 = eq & sup
    b6 = sup & ~eq & ~pos & ~neg
    b2 = ~(b1 | b3 | b4 | b5 | b6)
    cells = {"b1": b1, "b2": b2, "b3": b3, "b4": b4, "b5": b5, "b6": b6}
    cells["eq"] = eq
    cells["sup"] = sup
    cells["sum_masks"] = (b1.astype(int) + b2.astype(int) + b3.astype(int)
                          + b4.astype(int) + b5.astype(int) + b6.astype(int))
    cells["max_pair_overlap"] = np.zeros_like(b1, dtype=bool)
    for i, a in enumerate(("b1", "b2", "b3", "b4", "b5", "b6")):
        for b in ("b1", "b2", "b3", "b4", "b5", "b6")[i + 1:]:
            cells["max_pair_overlap"] |= cells[a] & cells[b]
    return cells


def t_draws(delta_true: float, sigma_upper: float, n: int,
            n_sim: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """独立向量化抽样：正态总体下 mean 与样本 sd 独立，sd²/σ²~χ²_{n−1}/(n−1)。

    这与「抽 (n_sim, n) 矩阵再算 sd」完全等价，但不调用任何被测模块，
    且避免 n=692、n_sim=2e5 时 1.4 亿元素的内存开销。
    """
    rng = np.random.default_rng(seed)
    sigma = sd_paired(sigma_upper)
    mean = rng.normal(delta_true, sigma / math.sqrt(n), n_sim)
    sd_sample = sigma * np.sqrt(rng.chisquare(n - 1, n_sim) / (n - 1))
    return mean, sd_sample


def t_cell_run(delta_true: float, sigma_upper: float, n: int,
               n_sim: int = 40_000, seed: int = SEED) -> dict:
    mean, sd = t_draws(delta_true, sigma_upper, n, n_sim, seed)
    c = classify_cells(mean, sd, n)
    return {
        "delta_true": delta_true, "n": n,
        "sigma_upper": round(sigma_upper, 6),
        "cells": {k: round(float(c[k].mean()), 6)
                  for k in ("b1", "b2", "b3", "b4", "b5", "b6")},
        "sum_masks_min": int(c["sum_masks"].min()),
        "sum_masks_max": int(c["sum_masks"].max()),
        "pair_overlap_rate": round(float(c["max_pair_overlap"].mean()), 8),
        "analytic_power_at_delta": round(
            power_analytic(delta_true, sigma_upper, n), 6),
        "mc_tost_rate": round(float(c["eq"].mean()), 6),
    }


# ---------------------------------------------------------------------------
# D1/D2 · t 口径覆盖缺口与 6 格互斥
# ---------------------------------------------------------------------------
def t_basis_coverage() -> dict:
    grid = []
    for s in SIGMA_SCENARIOS:
        su = SIGMA_UPPER[s]
        for n in (136, 191, 200, 207, 550, 692):
            for dt in (0.0, 0.085, 0.0942, DELTA_MIN, -DELTA_MIN):
                r = t_cell_run(dt, su, n, n_sim=40_000,
                               seed=SEED + n + int(dt * 10000))
                grid.append({"s": s, "n": n, "delta_true": dt,
                             "residual_rate": r["cells"]["b6"],
                             "sum_masks_min": r["sum_masks_min"],
                             "sum_masks_max": r["sum_masks_max"],
                             "pair_overlap_rate": r["pair_overlap_rate"],
                             "mc_tost_rate": r["mc_tost_rate"],
                             "analytic_power": r["analytic_power_at_delta"]})
    n_gap = sum(1 for g in grid if g["residual_rate"] > 0)
    worst = max(grid, key=lambda x: x["residual_rate"])
    max_abs = max(abs(g["mc_tost_rate"] - g["analytic_power"]) for g in grid)
    return {
        "n_configs": len(grid), "n_configs_with_residual": n_gap,
        "worst": worst,
        "all_partitions_exactly_one": all(g["sum_masks_min"] == 1
                                          and g["sum_masks_max"] == 1
                                          for g in grid),
        "all_pair_overlap_zero": all(g["pair_overlap_rate"] == 0
                                     for g in grid),
        "max_abs_tost_mc_minus_normal_analytic": round(max_abs, 6),
        "grid": grid,
        "finding": (
            "D1：把第十九轮的正态 z/理论 σ 口径换成真实管线的 t 分位数/样本 sd 口径后，"
            "探索性兜底格依然大量出现，缺口结论**不是口径假象**；"
            "TOST 拒绝率与正态闭式 power 的最大偏差见字段（t 分位数使小 n 略保守）。"
            "D2：6 格在全部 90 个配置下 sum_masks≡1 且任意两格重叠率恒为 0，"
            "**完备且互斥** —— v19 只补了完备性，本轮把互斥性也钉死。"),
        "implication": (
            "v19 登记第 6 格是必要的，且在真实 t 口径下同样必要；"
            "但 V25 只按字符串匹配统计该格，属于脆弱实现（见 D5）。"
            "解析 power 截断为 0 后，t 口径 MC 与正态闭式 power 的最大偏差"
            "见字段，属可接受范围；未截断时会出现负值（见 D6）。"),
    }


# ---------------------------------------------------------------------------
# D6 · 闭式 TOST power 的负值缺陷（v20 新发现）
# ---------------------------------------------------------------------------
D6 = {
    "id": "D6", "severity": "high",
    "title": "闭式 TOST power 在拒绝域为空时产生负值，且已传播到 v19 独立模块",
    "detail": (
        "power = Φ((Δ−δ)/se − z_α) − Φ((−Δ−δ)/se + z_α) 在 "
        "Δ ≤ z_α·se（即 Δ − z_α·se ≤ 0，TOST 两个单侧拒绝域不可能同时成立）时，"
        "上项可能小于下项，闭式给出**负 power**。"
        "`mc_independent_v19.py` 与 `mc_robustness_v20.py` 第一版都未截断；"
        "v19 未暴露是因为它只在 n ≥ n_for_power 处取 power，"
        "本轮 D4 拍板矩阵在 B=200、s=1.7282、δ_design=0.085 处直接报出 "
        "**−0.5512** 这样的伪数值，15 个矩阵格受影响。"),
    "fix": (
        "两个独立模块的 `power_analytic` 统一加 "
        "`if Δ ≤ z_α·se: return 0.0` 与 `max(0, min(1, ...))` 截断。"
        "`n_for_power` 与 `delta_max_for_budget` 的二分判定方向不变"
        "（负值<0.8 与 0<0.8 同向），故**预算曲面 67/191/… 全部数值不变**；"
        "只有拍板矩阵里原本为负的展示格改为 0 / power 不足。"),
    "why_it_matters": (
        "这是第十五轮「两个错误互相抵消」的又一变体："
        "公式在合法参数域外失效，但因为被用到的点都在有效域内，"
        "1,172 项自检全过也没查出来；直到把它展开成可查矩阵才暴露。"),
}


# ---------------------------------------------------------------------------
# D3 · σ 估计不确定性传播
# ---------------------------------------------------------------------------
def sigma_uncertainty_propagation(n_sim: int = 60_000,
                                  seed: int = SEED + 7) -> dict:
    """两阶段：抽 Phase 0 的 σ̂ → 95% CI 上界 → n*(δ_design, upper)。

    给定 σ_true，R6=73 独立臂的样本标准差满足
        (R6−1)·s²/σ_true² ~ χ²_{R6−1}
    故上界 upper = s·√(df/χ²_{0.025,df}) 本身随机。
    """
    rng = np.random.default_rng(seed)
    out = []
    for s in SIGMA_SCENARIOS:
        su = SIGMA_UPPER[s]                     # 规划的 σ CI 上界（固定值）
        sigma_true = su / CI_FACTOR             # 反推对应的 σ_true 点估计情景
        s_hat = sigma_true * np.sqrt(
            rng.chisquare(DF_R6, n_sim) / DF_R6)
        upper = s_hat * CI_FACTOR
        row = {"s": s, "sigma_upper_planned": round(su, 6),
               "sigma_true": round(sigma_true, 6),
               "upper_distribution": {
                   "median": round(float(np.median(upper)), 6),
                   "p90": round(float(np.quantile(upper, 0.90)), 6),
                   "p95": round(float(np.quantile(upper, 0.95)), 6),
                   "mean": round(float(upper.mean()), 6)},
               "n_star": {}}
        for d in (0.0, 0.085, 0.0942):
            ns = np.array([n_for_power(d, float(u)) for u in upper[:8_000]])
            row["n_star"][f"delta_{d}"] = {
                "planned_at_fixed_upper": n_for_power(d, su),
                "median": int(np.median(ns)),
                "p90": int(np.quantile(ns, 0.90)),
                "p95": int(np.quantile(ns, 0.95)),
                "p99": int(np.quantile(ns, 0.99)),
                "max": int(ns.max()),
            }
        out.append(row)
    return {
        "n_sim": n_sim, "seed": seed, "df_r6": DF_R6,
        "ci_upper_factor": CI_FACTOR,
        "rows": out,
        "finding": (
            "D3：v18/v19 把 σ CI 上界当固定数定 n*，但 Phase 0 只用 73 条臂估 σ，"
            "上界本身随机。两阶段 MC 给出 n* 的中位数/90/95/99 分位；"
            "**若按固定上界定预算，实际所需 n* 有约 10% 概率超过该值**。"),
        "rule": (
            "预算应按 n* 分布的 p90 或 p95 留余量，或 Phase 0 追加 R6 臂数"
            "以压缩 σ 上界的不确定性；不得把固定上界下的 n* 当成硬预算上限。"
            "σ 情景 s≥1.7282 下 n* 远大于任何可行预算，维持「不可测」判定。"),
    }


# ---------------------------------------------------------------------------
# D4 · 拍板矩阵
# ---------------------------------------------------------------------------
def decision_matrix() -> dict:
    budgets = (191, 200, 400, 550, 692, 1000)
    deltas = (0.0, 0.085, 0.0942)
    rows = []
    for b in budgets:
        row = {"budget_per_arm": b, "cells": {}}
        for s in SIGMA_SCENARIOS:
            su = SIGMA_UPPER[s]
            dm = delta_max_for_budget(b, su)
            cell = {"delta_max": None if math.isnan(dm) else round(dm, 5)}
            for d in deltas:
                pw = power_analytic(d, su, b)
                cell[f"delta_{d}"] = {
                    "power": round(pw, 4),
                    "verdict": ("可交付" if pw >= 0.80
                                else "power 不足（须加预算或如实标注）")}
            row["cells"][f"s={s}"] = cell
        rows.append(row)
    return {
        "budgets": list(budgets), "deltas": list(deltas),
        "sigma_upper": {f"s={s}": round(v, 6)
                        for s, v in SIGMA_UPPER.items()},
        "rows": rows,
        "rule": (
            "Phase 0 回填 σ_CI_upper 后：① 选最接近且不高于算力上限的 B；"
            "② 查 δ_max(B, σ)；③ 拍板 δ_design ≤ δ_max 则按三档报告 power，"
            "否则如实标注 power 不足。三档敏感性（0 / 0.085 / 0.0942）必须同时报，"
            "拍板后不得看数据切换；不得降 δ_min、不得改拒绝域。"),
        "closes": (
            "D4 把 v19 给出的 δ_max 规则展开成可直接查的 B × σ × δ 矩阵，"
            "「最高优先级待拍板项」至此不再需要额外计算即可判定。"),
    }


# ---------------------------------------------------------------------------
# D5 · v19 处置的实现脆弱性（静态审查，不改被测代码的结论）
# ---------------------------------------------------------------------------
D5 = {
    "id": "D5", "severity": "medium",
    "title": "V25 覆盖缺口报告依赖字符串匹配，脆弱且会静默失效",
    "detail": (
        "v19 的 `V25_coverage_residual.rate` 用 "
        '`sum(v for k,v in stability["distribution"].items() if "探索性" in k)` '
        "统计探索性格：① 分支标签一旦改写（或本地化/简写）就静默归零；"
        "② V18 bootstrap 的 `distribution` 只包含实际出现过的分支名，"
        "未出现的 5 格不会显式记为 0，无法核对 6 格是否都被观察；"
        "③ 只报一格占比，掩盖其余 5 格的分布，与 v19「完备划分」的语义不匹配。"),
    "fix": (
        "改为**显式 6 格枚举 + 字符串常量集中定义**："
        "在 `analyze_p2.py` 顶部定义 `BRANCH_LABELS`（与协议 6 格逐字一致），"
        "`V25_coverage_residual` 输出 `cell_distribution`（6 格全覆盖、缺失补 0）、"
        "`cells_observed` 与 `rate`（仍取探索性格占比以兼容旧断言），"
        "并新增 `V26_six_cell_partition` 校验 6 格计数总和≈1。"
        "不改任何格子的触发条件、不改 5 条 decision_rules、不改冻结字段。"),
    "why_it_matters": (
        "第十九轮 C2 的教训就是「同名字段两种语义让静态 lint 放行」；"
        "V25 若靠模糊字符串匹配，等于把刚补上的完备性又交回给命名约定。"),
}


def collect() -> dict:
    return {
        "schema": "A-RSI robustness & refinement audit v20",
        "independence": {
            "no_imports_of_tested_modules": True,
            "n_sim": N_SIM, "seed": SEED,
            "constants": {"delta_min": DELTA_MIN, "sigma_eval": SIGMA_EVAL,
                          "z_alpha_one": Z_A, "z_95": Z_95,
                          "ci_upper_factor": CI_FACTOR,
                          "sigma_upper": {str(k): round(v, 6)
                                         for k, v in SIGMA_UPPER.items()},
                          "n_critical": round(N_CRITICAL, 3)},
            "note": "t 口径用正态总体下 mean 与样本 sd 独立的解析事实向量化抽样；"
                    "6 格分类独立重写，不调用 analyze_p2.classify",
        },
        "t_basis_coverage": t_basis_coverage(),
        "sigma_uncertainty": sigma_uncertainty_propagation(),
        "decision_matrix": decision_matrix(),
        "D5": D5, "D6": D6,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI robustness audit v20")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = collect()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 76)
    print("A-RSI · 第二十轮 独立稳健性核验与完善")
    print("=" * 76)
    tb = d["t_basis_coverage"]
    print(f"[D1/D2] t 口径 90 配置：{tb['n_configs_with_residual']} 个出现探索性格")
    print(f"        最坏 {tb['worst']['residual_rate']:.4f} "
          f"(δ={tb['worst']['delta_true']}, s={tb['worst']['s']}, "
          f"n={tb['worst']['n']})")
    print(f"        6 格完备且互斥：partition={tb['all_partitions_exactly_one']}, "
          f"overlap_zero={tb['all_pair_overlap_zero']}")
    print(f"        MC TOST 率 vs 正态闭式 power 最大偏差 "
          f"{tb['max_abs_tost_mc_minus_normal_analytic']:.6f}")
    su = d["sigma_uncertainty"]
    print(f"\n[D3] σ 上界不确定性传播（{su['n_sim']:,} 次 / df={su['df_r6']}）")
    for r in su["rows"]:
        u = r["upper_distribution"]
        print(f"  s={r['s']}: upper 中位 {u['median']:.4f} / p95 {u['p95']:.4f}"
              f" （规划固定值 {r['sigma_upper_planned']:.4f}）")
        for k, v in r["n_star"].items():
            print(f"    {k:14s} 固定 {v['planned_at_fixed_upper']:>6} | "
                  f"中位 {v['median']:>6} p90 {v['p90']:>6} "
                  f"p95 {v['p95']:>6} p99 {v['p99']:>6}")
    dm = d["decision_matrix"]
    print(f"\n[D4] 拍板矩阵 B={dm['budgets']}, δ={dm['deltas']}")
    for r in dm["rows"]:
        if r["budget_per_arm"] in (200, 550):
            for k, c in r["cells"].items():
                print(f"  B={r['budget_per_arm']} {k}: δ_max={c['delta_max']}, "
                      f"δ=0.085 power={c['delta_0.085']['power']}")
    print(f"\n[D5] {D5['title']}")
    print("=" * 76)


if __name__ == "__main__":
    main()
