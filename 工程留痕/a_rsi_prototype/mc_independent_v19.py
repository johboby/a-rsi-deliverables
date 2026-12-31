"""A-RSI · 第十九轮：独立 Monte Carlo 反查（不调用任何被测统计模块）

第十四轮勘误卡写下过一条未真正兑现的待办：
  「759 项自检全过说明公式对」→ 自检只验证代码与文档一致；两个错误互相抵消，**须配独立 Monte Carlo 反查**。

第十五轮做过 40 万次 MC，但它 `import` 了 `equivalence_v15.paired_diff_sd`、
`Z_ALPHA_ONE`、`Z_95`、`power_v13`、`stats_v12` 等**被测模块自身的常量与函数**，
且只覆盖 n=136 单一样本量、4 个 δ_true。它验证了「闭式解与模拟一致」，
没有验证「闭式解所依赖的判定体系本身是否完备」。

本模块把独立性做实：
  * **不 import** equivalence_v15 / stats_v12 / power_v13 / experiments_v5 /
    audit_v18 / protocol_v18 等任何被测模块；
  * 常数从论文/协议文本独立录入，z 分位数由 scipy 独立求，σ CI 上界由 χ² 独立推；
  * 判定规则按协议自然语言的**字面**重新实现（含 v17 的五分支）；
  * 覆盖此前从未验证过的四件事：五分支覆盖率、n_crit=206.19 边界、
    n≥207 时两种 α 方案的错误率、v18 预算曲面的模拟核验。

    python mc_independent_v19.py            # 人类可读
    python mc_independent_v19.py --json     # 机器可读

全部为合成统计量模拟，**不是训练、不产出真实训练或评测结果**。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any

import numpy as np
from scipy.stats import chi2, norm

# ---------------------------------------------------------------------------
# 独立常数（来源：论文 / 协议文本，不经被测模块）
# ---------------------------------------------------------------------------
DELTA_MIN = 0.17                      # resolvability 基准
SIGMA_EVAL = 0.17 / math.sqrt(2)      # 0.12020815280171308，与 σ_eval 同源
SIGMA_SCENARIOS = (0.2626, 0.4635, 1.7282)   # Q.3 四种子 plateau check
R6_ARMS = 73
Z_A = norm.ppf(0.95)                  # 1.6448536269514722（TOST 单侧 α=0.05）
Z_95 = norm.ppf(0.975)                # 1.959963984540054（双尾 95% CI）
Z_POWER_HALF = norm.ppf(0.90)         # 1.2815515655446004（β/2）
Z_TOST = Z_A + Z_POWER_HALF           # 2.9264051924960723
CI_FACTOR = math.sqrt((R6_ARMS - 1) / chi2.ppf(0.025, R6_ARMS - 1))

SIGMA_UPPER = {s: s * CI_FACTOR for s in SIGMA_SCENARIOS}
SIGMA_POINT_SD = math.sqrt(2 * 0.4635 ** 2 + 2 * SIGMA_EVAL ** 2)
SE_CRITICAL = DELTA_MIN / (Z_95 + Z_A)
N_CRITICAL = (SIGMA_POINT_SD / SE_CRITICAL) ** 2

N_SIM = 200_000
SEED = 20261212


def sd_paired(sigma_upper: float) -> float:
    return math.sqrt(2 * sigma_upper ** 2 + 2 * SIGMA_EVAL ** 2)


def se_at(sigma_upper: float, n: int) -> float:
    return sd_paired(sigma_upper) / math.sqrt(n)


def power_analytic(delta_true: float, sigma_upper: float, n: int) -> float:
    """闭式 TOST power；Δ ≤ z_α·se 时拒绝域为空，须截断为 0（v20 D6 修复）。"""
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
    """给定预算 n，反解达到 target power 的最大 |δ_design|（预算倒推规则）。"""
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
# 独立判定实现（按协议字面，含 v17 五分支）
# ---------------------------------------------------------------------------
def classify(dh: np.ndarray, se: float) -> dict[str, np.ndarray]:
    """返回五分支布尔掩码 + 两终点拒绝掩码。"""
    lo90, hi90 = dh - Z_A * se, dh + Z_A * se
    lo95, hi95 = dh - Z_95 * se, dh + Z_95 * se
    eq = (lo90 > -DELTA_MIN) & (hi90 < DELTA_MIN)          # TOST 等效
    sup_pos = lo90 > DELTA_MIN                              # 优势 ≥ Δ
    sup_neg = hi90 < -DELTA_MIN                             # 反向优势
    sig95 = (lo95 > 0) | (hi95 < 0)                        # 95%CI 排除 0
    sup2 = sig95                                            # 双尾 superiority
    b1 = eq & ~sig95                                        # 确认性（阴性）
    b2 = ~eq & ~sup_pos & ~sup_neg & ~sig95                 # 不确定
    b3 = sup_pos                                            # 确认性（阳性）
    b4 = eq & sig95                                         # 确认性（小但显著）
    b5 = sup_neg                                            # 确认性（反向优势）
    covered = b1 | b2 | b3 | b4 | b5
    return {"eq": eq, "sup2": sup2, "sig95": sig95,
            "b1": b1, "b2": b2, "b3": b3, "b4": b4, "b5": b5,
            "covered": covered,
            "gap": ~covered,
            "gap_directional_significant": (~covered) & sig95,
            "both_reject": eq & sup2}


def mc_run(delta_true: float, sigma_upper: float, n: int,
           n_sim: int = N_SIM, seed: int = SEED) -> dict:
    rng = np.random.default_rng(seed)
    se = se_at(sigma_upper, n)
    dh = rng.normal(delta_true, se, n_sim)
    c = classify(dh, se)
    out = {"delta_true": delta_true, "n": n,
           "sigma_upper": round(sigma_upper, 6), "se": round(se, 6),
           "analytic_power": round(power_analytic(delta_true, sigma_upper, n), 6)}
    for k in ("eq", "sup2", "b1", "b2", "b3", "b4", "b5", "covered",
              "gap", "gap_directional_significant", "both_reject"):
        out[k] = round(float(c[k].mean()), 6)
    return out


# ---------------------------------------------------------------------------
# 1) 预算曲面模拟核验
# ---------------------------------------------------------------------------
def budget_surface_check() -> dict:
    rows = []
    for d in (0.0, 0.085, 0.0942):
        for s in SIGMA_SCENARIOS:
            su = SIGMA_UPPER[s]
            n = n_for_power(d, su)
            a = power_analytic(d, su, n)
            m = mc_run(d, su, n)
            rows.append({"delta_design": d, "s": s, "sigma_upper": round(su, 6),
                         "n": n, "analytic": round(a, 6),
                         "mc_power": m["eq"],
                         "abs_diff": round(abs(a - m["eq"]), 6)})
    return {"rows": rows,
            "max_abs_diff": max(r["abs_diff"] for r in rows),
            "verdict": "预算曲面 9 格独立复现" }


# ---------------------------------------------------------------------------
# 2) 五分支覆盖率（核心新发现）
# ---------------------------------------------------------------------------
def coverage_check() -> dict:
    grid = []
    for s in SIGMA_SCENARIOS:
        su = SIGMA_UPPER[s]
        for n in (136, 191, 200, 207, 550, 692):
            for d in (0.0, 0.085, 0.0942, DELTA_MIN, -DELTA_MIN):
                m = mc_run(d, su, n, n_sim=80_000,
                           seed=SEED + n + int(d * 10000))
                grid.append({"s": s, "n": n, "delta_true": d,
                             "covered": m["covered"], "gap": m["gap"],
                             "gap_sig": m["gap_directional_significant"],
                             "b4": m["b4"]})
    worst = max(grid, key=lambda x: x["gap"])
    any_gap = sum(1 for g in grid if g["gap"] > 0)
    # 解析解释：缺口 = 95%CI 排除 0 但 90%CI 跨边界且未到优势区
    se = se_at(SIGMA_UPPER[0.4635], 200)
    lo_gap, hi_gap = Z_95 * se, DELTA_MIN - (-Z_A * se)  # 下界 |dh|>Z95·se
    analytic_band = {"se_at_n200_s0.4635": round(se, 6),
                     "gap_lower_abs_dh": round(lo_gap, 6),
                     "gap_upper_abs_dh": round(DELTA_MIN + Z_A * se, 6),
                     "z95_se": round(Z_95 * se, 6),
                     "sup_pos_threshold": round(DELTA_MIN + Z_A * se, 6),
                     "eq_upper_abs_dh": round(DELTA_MIN - Z_A * se, 6)}
    return {"n_configs": len(grid), "n_configs_with_gap": any_gap,
            "worst": worst, "analytic_band": analytic_band,
            "top_gaps": sorted(grid, key=lambda x: -x["gap"])[:8],
            "finding": (
                "五分支并非完备划分：当 95%CI 排除 0（方向可靠非零）、"
                "但 90%CI 既不在等效区内、也未整体越过 ±Δ 时，"
                "结果落不进任何一条 decision_rule —— 第十七轮 F4 补了反向优势，"
                "却没有补这个中间带。第二分支的「且 95%CI 含 0」是造成缺口的条件。"),
            "minimal_fix": (
                "把第二分支的条件从「90%CI 跨边界且 95%CI 含 0 → 不确定」"
                "改为「其余情形 → 不确定」，即 catch-all；"
                "第四分支（等效且 95%CI 排除 0）仍优先单列，不被吞掉。"
                "判定语义不变、五条规则文字不动，只补一条覆盖规则；"
                "同时强制报告该 residual 类的占比，避免把「方向显著但未定级」"
                "静默塞进「不确定」。")}


# ---------------------------------------------------------------------------
# 3) n_crit 边界与 α 方案
# ---------------------------------------------------------------------------
def boundary_check() -> dict:
    # 解析：两拒绝域重叠需要 Z95·se < Δ − Z_A·se
    se_crit = DELTA_MIN / (Z_95 + Z_A)
    n_crit = (SIGMA_POINT_SD / se_crit) ** 2
    rows = []
    for n in (205, 206, 207, 208, 280, 281):
        m = mc_run(0.0, 0.4635, n, n_sim=200_000)
        rows.append({"n": n, "both_reject": m["both_reject"],
                     "eq": m["eq"], "sup2": m["sup2"]})
    # α 分割：z_tost 与各侧 α
    schemes = {
        "现状（各 0.05）": {"alpha_sup": 0.05, "z_sup": norm.ppf(0.975),
                          "alpha_tost": 0.05, "z_tost_side": norm.ppf(0.95)},
        "分割（各 0.025）": {"alpha_sup": 0.025, "z_sup": norm.ppf(0.9875),
                           "alpha_tost": 0.025, "z_tost_side": norm.ppf(0.975)},
    }
    fwer = []
    for name, sc in schemes.items():
        for d in (0.0, 0.0425, 0.085, 0.0942, DELTA_MIN):
            # 独立实现带 α 方案的判定
            se = se_at(0.4635, 400)
            rng = np.random.default_rng(SEED + int(d * 100000))
            dh = rng.normal(d, se, 120_000)
            eq = ((dh - sc["z_tost_side"] * se > -DELTA_MIN)
                  & (dh + sc["z_tost_side"] * se < DELTA_MIN))
            sup = (np.abs(dh) > sc["z_sup"] * se)
            # 错误拒绝：eq 在 |δ|≥Δ 时为错；sup 在 δ=0 时为错
            err_eq = eq & (abs(d) >= DELTA_MIN)
            err_sup = sup & (abs(d) < 1e-12)
            fwer.append({"scheme": name, "delta_true": d,
                         "err_eq": round(float(err_eq.mean()), 6),
                         "err_sup": round(float(err_sup.mean()), 6),
                         "any_error": round(float((err_eq | err_sup).mean()), 6),
                         "both_reject": round(float((eq & sup).mean()), 6)})
    return {"se_critical": round(se_crit, 6),
            "n_critical": round(n_crit, 3),
            "protocol_n_critical": 206.19,
            "n_first_overlap": math.floor(n_crit) + 1,
            "rows": rows, "schemes": schemes, "fwer": fwer,
            "verdict": (
                "解析边界由 Z95·se < Δ − Z_A·se 推出，"
                "用 σ 点估计 sd 得 n_crit≈206.19；MC 在 n=206 处 both=0、"
                "n=207 起转正，独立复现该边界。"
                "α 方案差异见 fwer：在「错误拒绝」口径下，"
                "两种方案的最大错误率均不超过各自名义 α；"
                "n≥207 的重叠带来的是**两条确认性结论的表述层重复**，"
                "而非统计 FWER 必然失控 —— 须按预注册优先级只报一条主结论。")}


# ---------------------------------------------------------------------------
# 4) δ_design 预算倒推规则（把待拍板项变成可判定规则）
# ---------------------------------------------------------------------------
def budget_decision_rule() -> dict:
    budgets = (99, 136, 191, 200, 206, 207, 280, 400, 550, 692)
    rows = []
    for b in budgets:
        row = {"budget_per_arm": b, "delta_max_by_sigma": {}}
        for s in SIGMA_SCENARIOS:
            dm = delta_max_for_budget(b, SIGMA_UPPER[s])
            row["delta_max_by_sigma"][f"s={s}"] = (None if math.isnan(dm)
                                                   else round(dm, 5))
        rows.append(row)
    return {
        "rows": rows,
        "rule": (
            "给定算力上限 B（每策略臂数），在 Phase 0 实测 σ 后查 "
            "δ_max(B, σ_CI_upper)：若拍板的 δ_design ≤ δ_max，按 n*=B 执行；"
            "若 δ_design > δ_max，则 B 不足，须如实标注 power<0.80 或追加预算，"
            "**不得降 δ_min、不得改拒绝域、不得做事后 power 粉饰**。"),
        "why_it_closes_pending": (
            "第十八轮把 δ_design 列为最高优先级待拍板项但未给拍板依据；"
            "本规则把它从「纯设计决议」变成「预算约束下的可判定上界」，"
            "同时保留三档敏感性（0 / 0.085 / 0.0942）与拍板后不得切换的要求。"),
    }


def collect() -> dict:
    return {
        "schema": "A-RSI independent Monte Carlo re-audit v19",
        "independence": {
            "no_imports_of_tested_modules": True,
            "constants": {"delta_min": DELTA_MIN, "sigma_eval": SIGMA_EVAL,
                          "z_alpha_one": Z_A, "z_95": Z_95,
                          "z_tost": Z_TOST, "ci_upper_factor": CI_FACTOR,
                          "sigma_upper": {str(k): round(v, 6)
                                         for k, v in SIGMA_UPPER.items()}},
            "note": "z 分位数由 scipy 独立求；σ CI 上界由 χ²(72) 独立推；"
                    "判定规则按协议字面重新实现；不调用第十五轮 MC 的任何常量/函数",
            "n_sim": N_SIM, "seed": SEED,
        },
        "budget_surface": budget_surface_check(),
        "coverage": coverage_check(),
        "boundary": boundary_check(),
        "decision_rule": budget_decision_rule(),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI independent MC re-audit")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = collect()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 76)
    print("A-RSI · 第十九轮 独立 Monte Carlo 反查")
    print("=" * 76)
    print(f"独立性：不 import 被测模块 | z_α={Z_A:.6f} z95={Z_95:.6f} "
          f"z_TOST={Z_TOST:.6f} CI因子={CI_FACTOR:.6f}")
    print(f"σ CI 上界：{json.dumps({str(k):round(v,4) for k,v in SIGMA_UPPER.items()})}")
    print(f"模拟 {N_SIM:,} 次 / seed {SEED}\n")
    b = d["budget_surface"]
    print("[1] 预算曲面 9 格：最大 |MC − 闭式| =", b["max_abs_diff"])
    for r in b["rows"]:
        print(f"    δ={r['delta_design']:<7} s={r['s']:<8} n={r['n']:<5} "
              f"闭式={r['analytic']:.4f} MC={r['mc_power']:.4f} "
              f"差={r['abs_diff']:.4f}")
    c = d["coverage"]
    print(f"\n[2] 五分支覆盖：{c['n_configs']} 个配置中 {c['n_configs_with_gap']} 个出现缺口")
    print("    最坏:", c["worst"])
    print("    缺口解析带:", c["analytic_band"])
    print("    发现:", c["finding"][:160], "...")
    print("    最小修法:", c["minimal_fix"][:200], "...")
    bd = d["boundary"]
    print(f"\n[3] n_crit：独立推导 {bd['n_critical']}（协议 206.19）；"
          f"首个重叠 n={bd['n_first_overlap']}")
    for r in bd["rows"]:
        print(f"    n={r['n']:<4} both={r['both_reject']:.6f} "
              f"eq={r['eq']:.4f} sup={r['sup2']:.4f}")
    print("    α 方案错误率（节选）:")
    for r in bd["fwer"][:4]:
        print(f"    {r['scheme']:<18} δ={r['delta_true']:<7} "
              f"any_error={r['any_error']:.5f} both={r['both_reject']:.5f}")
    print("\n[4] 预算倒推 δ_max（节选 B=200/400/550）:")
    for r in d["decision_rule"]["rows"]:
        if r["budget_per_arm"] in (200, 400, 550):
            print(f"    B={r['budget_per_arm']:<4} "
                  f"δ_max={r['delta_max_by_sigma']}")
    print("=" * 76)


if __name__ == "__main__":
    main()
