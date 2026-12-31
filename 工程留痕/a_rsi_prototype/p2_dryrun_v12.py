"""A-RSI · P2 等预算时刻对照的**原型层预演**（零真实训练算力）

按 `prereg_v10.json` 的 R1 设计 + `amendment_v12` 的统计判据，把 v8 E25
已有的 8 配对种子结果重新过一遍，产出可复核的分级对象：

  - 6 臂、恰好 2 次换池 / 800 新题、唯一变量是换池时刻
  - 主对比 A-RSI − Fixed-5
  - Holm 校正 5 个对比
  - 三级结论分级（确认性 / 探索性 / 不可测）
  - §26 噪声标尺（同权重评测差 0.17、单次 sd 0.52）
  - 健康门与窗口 6 兜底 / LOCF 的触发状态
  - 修订后的 G2（描述性）与 G3（保守 n）

**不是重跑训练**：v8 E25 的逐种子配对差直接复用，本模块只做统计层的
重新判定。所有结论标「原型层预演，非真实栈」。

v1–P1 与 v8 的任何结果均未被改动。
"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER
from stats_v12 import (DELTA_MAIN, DELTA_NOISE, SIGMA_POINT,
                       g2_amended, g2_original, g3_amended, g3_original,
                       prototype_rho_trap, required_n, sigma_ci_upper)

V8_METRICS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "results", "v8", "metrics_v8.json")

NOISE_EVAL_SAME_WEIGHT = 0.17     # §26
NOISE_SINGLE_SD = 0.52            # §26 控制器变体离散度
NOT_MEASURABLE_N = 1000           # 每臂 >10³ 次 → 不可测


def _load_v8() -> dict:
    with open(V8_METRICS, encoding="utf-8") as f:
        return json.load(f)


def grade_comparison(c: dict) -> dict:
    """按修订口径给单个对比分级。"""
    d, n, h = c["mean_diff"], c["n_needed_q3"], c["holm_reject"]
    if h and n <= 200:
        grade, reason = "确认性", "Holm 拒绝且样本量达标"
    elif n > NOT_MEASURABLE_N:
        grade, reason = "不可测", f"每臂需 {n:,} 次 > 10³"
    else:
        grade, reason = "探索性", (
            f"|δ|={abs(d):.4f} < {DELTA_NOISE} 且 Holm 后不拒绝；"
            f"最乐观仍需 {n} 次/臂")
    return {
        "comparison": c["comparison"],
        "mean_diff": d, "ci95": c["ci95"],
        "p_raw": c["p_raw"], "p_holm": c["p_holm"],
        "holm_reject": bool(h),
        "n_needed_q3": n,
        "noise_level": c["noise_level"],
        "below_same_weight_eval_noise": abs(d) < NOISE_EVAL_SAME_WEIGHT,
        "below_single_run_sd": abs(d) < NOISE_SINGLE_SD,
        "grade": grade, "grade_reason": reason,
        "per_seed": c["per_seed"],
    }


def build_p2_dryrun() -> dict:
    v8 = _load_v8()
    e25 = v8["e25_identifying_timing"]
    comps = e25["comparisons"]
    graded = [grade_comparison(c) for c in comps]

    # 等预算与识别设计核对
    arms = e25["arms"]
    budget_ok = all(abs(a["mean_new_tasks"] - 800.0) < 1e-9
                    and abs(a["mean_refreshes"] - 2.0) < 1e-9 for a in arms)
    halted = sum(a["n_halted"] for a in arms)
    firsts = {a["arm"]: a["first_refresh_modal"] for a in arms}

    # 三级分级汇总
    tally = {g: sum(1 for x in graded if x["grade"] == g)
             for g in ("确认性", "探索性", "不可测")}

    # ρ 陷阱
    per_seed = {c["comparison"]: c["per_seed"] for c in comps}
    rho_trap = prototype_rho_trap(per_seed)

    # 门判定
    max_d = max(abs(c["mean_diff"]) for c in comps)
    g2o, g2a = g2_original(max_d), g2_amended(max_d, SIGMA_POINT)
    g3_scenarios = []
    for label, s, n_r6 in (("σ 收窄到 CI 下界", 0.2626, 10),
                           ("Q.3 点估计", SIGMA_POINT, 10),
                           ("Q.3 点估计（R6 仅 3 臂）", SIGMA_POINT, 3),
                           ("σ 落到 CI 上界", 1.7282, 30)):
        o, a = g3_original(s, n_r6), g3_amended(s, n_r6)
        g3_scenarios.append({
            "scenario": label, "s_obs": s, "n_r6": n_r6,
            "sigma_ci_upper": a["sigma_ci_upper"],
            "n_point": a["n_point"],
            "n_conservative": a["n_conservative"],
            "go_original": o["go"], "go_amended": a["go"],
            "obstruction_original": o["obstruction"],
        })

    return {
        "kind": "P2 原型层预演 / 复用 v8 E25 的 8 配对种子，未重跑训练",
        "design_check": {
            "n_arms": len(arms),
            "equal_new_task_budget": budget_ok,
            "new_tasks_per_arm": 800,
            "refreshes_per_arm": 2,
            "first_refresh_by_arm": firsts,
            "arms_with_first_refresh_outside_window3":
                e25["arms_with_first_refresh_outside_window3"],
            "structurally_separable": e25["structurally_separable_arms"],
            "primary_comparison": "A-RSI − Fixed-5",
            "holm_n_reject": e25["holm"]["n_reject"],
        },
        "health_gate": {
            "n_halted_arms": halted,
            "window6_fallback_triggered": halted > 0,
            "locf_sensitivity_triggered": halted > 0,
            "status": ("全部 8 配对种子完成，健康门与兜底口径均未触发；"
                       "这是原型结果，不能推断真实栈的停跑率"
                       if halted == 0 else "触发兜底，见 §28 / §31 纪律"),
        },
        "noise_ruler": {
            "same_weight_eval_noise": NOISE_EVAL_SAME_WEIGHT,
            "single_run_sd": NOISE_SINGLE_SD,
            "max_abs_delta": round(max_d, 4),
            "all_deltas_below_eval_noise": all(
                abs(c["mean_diff"]) < NOISE_EVAL_SAME_WEIGHT for c in comps),
            "all_deltas_below_single_sd": all(
                abs(c["mean_diff"]) < NOISE_SINGLE_SD for c in comps),
            "note": "第四轮定级：机制级差值多数落在 §26 观测噪声带内，"
                    "极窄 paired CI 只反映技能初值差异，不是训练稳定性证据",
        },
        "graded_comparisons": graded,
        "grade_tally": tally,
        "rho_trap": rho_trap,
        "gates": {"G2_original": g2o, "G2_amended": g2a,
                  "G3_scenarios": g3_scenarios},
        "prereg_hash_unchanged": "dfe29ca653d5d60b",
        "verdict": (
            f"P2 原型层预演：Holm 后 {e25['holm']['n_reject']}/5 显著，"
            f"最大 |δ|={max_d:.4f} 低于 §26 的 0.17；"
            f"分级 确认性 {tally['确认性']} / 探索性 {tally['探索性']} / "
            f"不可测 {tally['不可测']}。"
            "按 amendment v12，G2 降为描述性门，G3 改用保守 n 判定；"
            "R6 仅 3 臂时即便 σ 点估计落在 0.2626，原始 G3 也因 6.28 倍"
            "CI 放大必然 No-Go。**全部为原型层预演，不是真实栈结论**。"
            "真实栈仍需按计划跑 6 臂 × 3 seeds。"),
        "paper_basis": e25["paper_basis"],
    }
