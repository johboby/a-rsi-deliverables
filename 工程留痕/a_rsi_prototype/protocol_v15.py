"""A-RSI · 第十五轮：pre-flight 启动前校验器 + 统一执行协议 v15

前十四轮的 lint 都是**报告写完之后**检查（v10 8 条 → v14 17 条）。
但本轮查出的 TOST 公式错误属于**配置错误**：它在跑之前就写错了，
跑完之后无论报告多完整都不会自己暴露。所以把防线前移：

  `preflight_check(config)` — 12 条启动前配置检查，其中

    P9  TOST 分位数必须是 z_{1−α}+z_{1−β/2}（不是 +z_{1−β}）
    P10 TOST power 必须用双尾闭式（不是单尾近似）
    P11 G_eq 预算门必须用修正后的 n

  把 v14 的配置喂进去 → `noncompliant` 并精确报 P9/P10/P11。
  **如果上一轮就有这道防线，这次勘误当场就会被拦住。**

统一执行协议 v15 = v14 合并视图 + 本轮勘误，作为根目录
`A_RSI_统一执行协议.json` 的**当前有效版**；工程内
`results/v14/protocol_v14.json` 保持原样留痕。
"""
from __future__ import annotations

import json
import os
from typing import Any

from equivalence_v15 import (DELTA_MIN_BASES, N_INFLATION, OBSERVED_DELTA,
                             R6_REFERENCE_ARMS, TIER_ARMS, Z_TOST_CORRECT,
                             Z_TOST_WRONG, build_amendment_v15,
                             conservative_tost_correct, conclusion_mix,
                             delta_min_grid_correct, delta_true_sensitivity,
                             formula_audit, monte_carlo_validation,
                             tier_matrix_correct, tost_n_correct,
                             tost_power_correct)
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))

PREFLIGHT_CHECKS = [
    {"id": "P1", "field": "delta_min_basis", "label": "δ_min 基准已写死"},
    {"id": "P2", "field": "circularity_declared",
     "label": "δ_min 与 σ_eval 同源性已声明"},
    {"id": "P3", "field": "fixed_sequence_order",
     "label": "primary 与固定序列顺序已冻结"},
    {"id": "P4", "field": "alpha_allocation",
     "label": "双终点互斥、α 不分割"},
    {"id": "P5", "field": "r6_arms", "label": "R6 独立臂数符合 σ 情景表"},
    {"id": "P6", "field": "r6_cohort", "label": "R6 队列（blinded / 独立）已声明"},
    {"id": "P7", "field": "rho_policy", "label": "ρ 策略（未取得用 0）"},
    {"id": "P8", "field": "sigma_upper_propagation",
     "label": "G3' 与 G_eq 都用 σ 上界而非点估计"},
    {"id": "P9", "field": "tost_z_basis",
     "label": "TOST z = z_{1−α}+z_{1−β/2}（β/2 修正）"},
    {"id": "P10", "field": "tost_power_formula",
     "label": "TOST power 用双尾闭式（含下尾）"},
    {"id": "P11", "field": "g_eq_budget_basis",
     "label": "G_eq 预算门用修正后的 n"},
    {"id": "P12", "field": "conclusion_policy",
     "label": "阴性子类 / 不确定分支 / 结论稳定性报告项已预注册"},
]

VALID_COHORTS = {"blinded_ssr", "independent_r6"}


def preflight_check(config: dict[str, Any]) -> dict:
    """启动前的 12 条配置检查；返回 compliant / noncompliant + 精确定位。"""
    ok, violations, warnings = [], [], []

    def req(pid: str, cond: bool, kind: str = "missing_or_invalid") -> None:
        if cond:
            ok.append(pid)
        else:
            c = next(x for x in PREFLIGHT_CHECKS if x["id"] == pid)
            violations.append({"id": pid, "field": c["field"],
                               "label": c["label"], "kind": kind})

    # P1 δ_min 基准
    basis = config.get("delta_min_basis")
    req("P1", basis in DELTA_MIN_BASES)
    if basis == "resolvability_0.17":
        warnings.append({"id": "P2", "kind": "circular_basis",
                         "note": "δ_min≡σ_eval·√2；结论须写『测量分辨率基准下等效』"})

    # P2 同源性声明
    req("P2", config.get("circularity_declared") is True)

    # P3 primary + 顺序
    order = config.get("fixed_sequence_order")
    req("P3", isinstance(order, list) and len(order) >= 5
        and order[0] == "A-RSI − Fixed-5")

    # P4 α 分配
    a = str(config.get("alpha_allocation", ""))
    req("P4", ("互斥" in a or "no_split" in a)
        and ("不分割" in a or "no_split" in a))

    # P5 R6 臂数
    n_r6 = config.get("r6_arms")
    req("P5", isinstance(n_r6, int) and n_r6 >= R6_REFERENCE_ARMS)

    # P6 队列
    req("P6", config.get("r6_cohort") in VALID_COHORTS)

    # P7 ρ
    r = str(config.get("rho_policy", ""))
    req("P7", "ρ=0" in r or "rho=0" in r or "0" in r)

    # P8 σ 上界传播
    req("P8", config.get("sigma_upper_propagation") is True)

    # P9 β/2 修正（本轮关键拦截）
    z = str(config.get("tost_z_basis", ""))
    req("P9", "beta/2" in z or "β/2" in z or "1-beta/2" in z
        or "1−β/2" in z or "z_0.90" in z, kind="wrong_quantile")

    # P10 双尾闭式（本轮关键拦截）
    pf = str(config.get("tost_power_formula", ""))
    req("P10", "two_sided" in pf or "双尾" in pf or "closed_form" in pf,
        kind="single_tailed_approx")

    # P11 G_eq 用修正 n（本轮关键拦截）
    # 注意 "v14_uncorrected_n" 含 "corrected" 子串，必须显式排除
    g = str(config.get("g_eq_budget_basis", ""))
    bad_stale = ("v14" in g or "uncorrected" in g or "z_(1-beta)" in g)
    req("P11", ("corrected" in g or "v15" in g or "z_0.90" in g)
        and not bad_stale, kind="stale_v14_budget")

    # P12 结论政策（阴性子类 + 不确定分支是 v14 已有项；
    # 稳定性报告项是 v15 新增，只作 warning 不阻塞历史配置）
    cp = config.get("conclusion_policy")
    req("P12", isinstance(cp, dict)
        and "确认性（阴性）" in cp.get("grades", [])
        and cp.get("indeterminate_branch") is True)
    if isinstance(cp, dict) and not cp.get("stability_report"):
        warnings.append({"id": "P12", "kind": "stability_report_missing",
                         "note": "v15 新增 V18 结论稳定性报告项；启动前建议预注册"})

    return {
        "n_checks": len(PREFLIGHT_CHECKS),
        "checks": PREFLIGHT_CHECKS,
        "passed": ok, "violations": violations, "warnings": warnings,
        "status": "compliant" if not violations else "noncompliant",
        "note": "warnings 不阻塞；P9/P10/P11 专门拦截 TOST 公式勘误",
    }


def config_v14_historical() -> dict:
    """v14 配置（历史）：正是被本轮勘误命中的配置。"""
    return {
        "delta_min_basis": "resolvability_0.17",
        "circularity_declared": True,
        "fixed_sequence_order": ["A-RSI − Fixed-5", "A-RSI − Fixed-2",
                                 "A-RSI − Fixed-3", "A-RSI − Fixed-4",
                                 "A-RSI − Randomized"],
        "alpha_allocation": "固定序列 + TOST 互斥，α 不分割",
        "r6_arms": 73, "r6_cohort": "independent_r6",
        "rho_policy": "未取得用 ρ=0",
        "sigma_upper_propagation": True,
        "tost_z_basis": "z_(1-a)+z_(1-beta)   # v13 口径",
        "tost_power_formula": "single_tailed_cdf",
        "g_eq_budget_basis": "v14_uncorrected_n",
        "conclusion_policy": {
            "grades": ["确认性（阳性）", "确认性（阴性）", "探索性", "不可测"],
            "indeterminate_branch": True,
            "stability_report": False,
        },
    }


def config_v15() -> dict:
    """v15 配置：修正后应全部通过。"""
    c = dict(config_v14_historical())
    c.update({
        "tost_z_basis": "z_(1-a)+z_(1-beta/2) = 2.926405",
        "tost_power_formula": "two_sided_closed_form",
        "g_eq_budget_basis": "corrected_v15_n",
        "conclusion_policy": {
            "grades": ["确认性（阳性）", "确认性（阴性）", "探索性", "不可测"],
            "indeterminate_branch": True,
            "stability_report": True,
        },
    })
    return c


def build_protocol_v15(d: dict) -> dict:
    """统一执行协议 v15 = v14 合并视图 + 本轮勘误（当前有效版）。"""
    v14_path = os.path.join(HERE, "results", "v14", "protocol_v14.json")
    with open(v14_path, encoding="utf-8") as f:
        base = json.load(f)

    base["schema"] = ("A-RSI consolidated execution protocol v15 / "
                      "当前有效版（合并视图，不替代）")
    base["version"] = "v15"
    base["supersedes_tost_numbers_from"] = ["v13", "v14"]
    base["consolidates"].append(
        "A_RSI_等效性检验修订.json（v15，TOST β/2 勘误）")
    base["prereg_hash_unchanged"] = PREREG_V10_HASH
    base["all_prior_amendments_still_valid"] = True

    cons = d["conservative_tost"]
    base["endpoints"]["equivalence"].update({
        "z_basis": "z_{1−α}+z_{1−β/2} = 2.926405（v15 修正；v13/v14 用 2.486475 作废）",
        "n_formula": "n = z² · sd_diff² / δ_min²",
        "power_formula": "Φ((Δ−δ)/se − z_{1−α}) − Φ((−Δ−δ)/se + z_{1−α})",
        "n_point_estimate_sigma_point": tost_n_correct(0.17, 0.4635),
        "n_conservative_by_sigma": cons["headline"],
        "delta_true_sensitivity": d["delta_true"]["headline"],
        "n_for_80pct": d["delta_true"]["n_for_80pct"],
        "voided_v13_v14_numbers": d["amendment"]["voided_numbers"],
    })
    base["gates"]["G_eq"] = {
        "name": "等效性预算门（v15 修正）",
        "criterion": "n_TOST_correct(δ_min, σ_CI_upper, ρ=0) ≤ 200/臂",
        "values": cons["headline"],
        "on_no_go": "结题为『不可测』，如实报告所需 n 与 σ 情景",
    }
    base["tier_matrix"] = d["tier_matrix"]["recommendation"]
    base["tier_matrix_v15_note"] = d["tier_matrix"]["v15_correction"]
    base["preflight_checks"] = [c["id"] for c in PREFLIGHT_CHECKS]
    base["preflight_demo"] = {
        "v14_config": d["preflight"]["v14_config_status"],
        "v15_config": d["preflight"]["v15_config_status"],
    }
    base["reporting_checklist"] = [
        c["id"] for c in d["protocol_v15_extras"]["reporting_checks_v10_v14"]
    ] + ["V18"]
    base["reporting_checklist_count"] = 18
    base["reporting_addition_v15"] = d["conclusion_mix"]["reporting_addition"]
    base["monte_carlo_evidence"] = {
        "n_sim": d["monte_carlo"]["n_sim"],
        "max_abs_mc_minus_analytic":
            d["monte_carlo"]["max_abs_mc_minus_analytic"],
        "all_both_reject_zero": d["monte_carlo"]["all_both_reject_zero"],
    }
    base["still_pending_decisions"] = [
        "δ_min 基准（须看数据前写死；建议 resolvability_0.17 + cross_model_0.18 敏感性）",
        "档位（v15 整体上移一档：s≤0.2626→B+ 99；s≈0.4635→C 200）",
        "实际启动日（start_date = null）",
        "交付形态",
    ]
    base["scope"] = ("v14 合并视图 + 等效性检验公式勘误；不改主终点、"
                     "不改六个 RQ、不改冻结预注册、不改动 v1–v14 工程文件")
    base["discipline"] = (
        "工程内 results/v14/protocol_v14.json 保留原样留痕；"
        "根目录 A_RSI_统一执行协议.json 已更新为本 v15 当前有效版。")
    return base


def collect_v15() -> dict:
    formula = formula_audit()
    mc = monte_carlo_validation()
    dt = delta_true_sensitivity()
    mix = conclusion_mix()
    grid = delta_min_grid_correct()
    cons = conservative_tost_correct()
    matrix = tier_matrix_correct()
    amd = build_amendment_v15(formula, mc, cons, matrix, mix)

    p14 = preflight_check(config_v14_historical())
    p15 = preflight_check(config_v15())
    preflight = {
        "n_checks": p15["n_checks"],
        "checks": PREFLIGHT_CHECKS,
        "v14_config_status": p14["status"],
        "v14_violations": [v["id"] for v in p14["violations"]],
        "v14_violation_kinds": {v["id"]: v["kind"] for v in p14["violations"]},
        "v15_config_status": p15["status"],
        "v15_passed": p15["passed"],
        "v15_warnings": p15["warnings"],
        "counterfactual": (
            "把 v14 配置喂进 pre-flight → noncompliant，精确命中 "
            f"{[v['id'] for v in p14['violations']]}（"
            f"{ {v['id']: v['kind'] for v in p14['violations']} }）。"
            "**如果上一轮就有这道防线，TOST 公式勘误当场就会被拦住**；"
            "这正是把报告后 lint 前移为启动前配置检查的价值。"),
    }
    extras = {
        "reporting_checks_v10_v14": [
            {"id": x, "gen": "v10/v13/v14"} for x in
            ["B1", "B2", "B3", "S1", "S2", "S3", "S4", "S5",
             "V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9"]],
        "V18": {"id": "V18", "gen": "v15",
                "label": "结论稳定性（两终点 CI 与 bootstrap 一致比例）"},
    }
    d = {
        "formula": formula, "monte_carlo": mc, "delta_true": dt,
        "conclusion_mix": mix, "delta_min_grid": grid,
        "conservative_tost": cons, "tier_matrix": matrix,
        "amendment": amd, "preflight": preflight,
        "protocol_v15_extras": extras,
    }
    d["protocol"] = build_protocol_v15(d)
    return d
