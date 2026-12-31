"""A-RSI · 第十四轮自检：python test_v14.py"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER, validate_paper
from experiments_v5 import SIGMA_EVAL, required_n
from power_v13 import tost_required_n
from protocol_v14 import (BUDGET_ARMS, DELTA_MIN_BASES,
                          PREREG_V10_HASH, REPORTING_CHECKS_V14, TIER_ARMS,
                          abs_page_crosscheck, circularity_audit,
                          consolidated_protocol, conservative_tost,
                          decision_flow, delta_min_sensitivity,
                          demo_report_v14, lint_report_v14, tier_matrix)
from stats_v12 import SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, sigma_ci_upper

HERE = os.path.dirname(os.path.abspath(__file__))
V14 = os.path.join(HERE, "results", "v14")
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== 基础一致性 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("143 locked facts unchanged", len(PAPER) == 143)
    check("冻结 hash 与 v12/v13 一致",
          PREREG_V10_HASH == "dfe29ca653d5d60b")

    print("== D1 · δ_min / σ_eval 口径循环 ==")
    c = circularity_audit()
    check("σ_eval = 0.17/√2 精确",
          abs(SIGMA_EVAL - 0.17 / math.sqrt(2)) < 1e-15
          and abs(c["sigma_eval"] - 0.12020815280171308) < 1e-12)
    check("σ_eval×√2 = δ_min = 0.17",
          c["identity_check"]["equals_delta_min"] is True)
    check("2σ_eval²/δ_min² ≡ 1",
          c["identity_check"]["is_exactly_one"] is True
          and c["identity_check"]["two_se2_over_dmin2"] == 1.0)
    check("TOST n 地板 = z_TOST² = 6.1826 → 7 次/臂",
          abs(c["consequences"]["tost_n_floor"] - 6.182557) < 1e-5
          and c["consequences"]["tost_n_floor_ceiled"] == 7)
    check("地板被标注为恒等式而非经验结论",
          "恒等式" in c["consequences"]["statement"])
    check("概念风险写明「不可分辨 ≠ 无意义」",
          "统计不可分辨" in c["consequences"]["conceptual_risk"])
    check("修订四条纪律齐备",
          all(k in c["fix"] for k in
              ("declare_basis", "pre_register_grid", "no_post_hoc_choice",
               "separate_claims")))
    check("5 个 δ_min 基准，只有 0.17 与 σ_eval 同源",
          len(DELTA_MIN_BASES) == 5
          and sum(1 for v in DELTA_MIN_BASES.values()
                  if not v["independent_of_sigma_eval"]) == 1)

    sens = delta_min_sensitivity()
    hl = sens["headline"]
    check("敏感性网格 30 格", sens["n_cells"] == 30)
    check("δ_min=0.17,0.18,0.25,0.52,0.02 → 99/88/46/11/7,088",
          [hl[k]["s=0.4635,r=0"] for k in DELTA_MIN_BASES]
          == [99, 88, 46, 11, 7088])
    check("δ_min 越小 n 单调增大",
          all(hl[a]["s=0.4635,r=0"] > hl[b]["s=0.4635,r=0"]
              for a, b in (("smallest_reported_0.02", "resolvability_0.17"),
                           ("resolvability_0.17", "cross_model_0.18"),
                           ("cross_model_0.18", "scientific_0.25"),
                           ("scientific_0.25", "single_run_sd_0.52"))))
    check("等效性不是免费的结论被写明",
          "不是免费" in sens["interpretation"])

    print("== D5 · 保守 TOST（σ 上界传播）==")
    cons = conservative_tost()
    h = cons["headline"]
    check("v13 点估计口径 = 99 次/臂",
          cons["v13_point_estimate_n"] == 99)
    check("代入 σ 上界（R6=73）：49 / 138 / 1,831",
          h["s_0.2626_R6_73"] == 49 and h["s_0.4635_R6_73"] == 138
          and h["s_1.7282_R6_73"] == 1831)
    check("前两格 ≤200、上界格 >200",
          h["s_0.2626_R6_73"] <= BUDGET_ARMS
          and h["s_0.4635_R6_73"] <= BUDGET_ARMS
          and h["s_1.7282_R6_73"] > BUDGET_ARMS)
    check("同一格 superiority 569 次/臂，差 4.1 倍",
          "569" in cons["comparison"] and "4.1" in cons["comparison"])
    check("R6 越多保守 TOST n 越小（s=0.4635）",
          all(a["n_tost_conservative"] > b["n_tost_conservative"]
              for a, b in zip(
                  [r for r in cons["rows"] if r["s_obs"] == SIGMA_POINT],
                  [r for r in cons["rows"] if r["s_obs"] == SIGMA_POINT][1:])))
    check("保守 TOST 与 tost_required_n(δ_min,σ_upper) 一致",
          h["s_0.4635_R6_73"] == tost_required_n(
              0.17, sigma_ci_upper(SIGMA_POINT, 73), 0.0))
    check("s=1.7282 时任何 R6 都超预算",
          all(not r["equivalence_within_200"] for r in cons["rows"]
              if r["s_obs"] == SIGMA_HIGH))

    print("== D2 · 决策流与互斥拒绝域 ==")
    flow = decision_flow()
    ids = [s["id"] for s in flow["steps"]]
    check("六步决策流 R6→G_eq",
          ids == ["R6", "G0", "G1", "G2", "G3_prime", "G_eq"])
    check("G2 不阻塞", next(s for s in flow["steps"]
                          if s["id"] == "G2")["blocking"] is False)
    check("G3' No-Go 明确『不结题』并转等效性",
          "不结题" in next(s for s in flow["steps"]
                           if s["id"] == "G3_prime")["on_no_go"]
          and "等效性" in next(s for s in flow["steps"]
                              if s["id"] == "G3_prime")["on_no_go"])
    check("G_eq 是 v14 新增的独立门",
          "v14 新增" in next(s for s in flow["steps"]
                             if s["id"] == "G_eq")["name"])
    alpha = flow["multiplicity_and_alpha"]
    check("双终点拒绝域互斥，FWER 不叠加、无需 Bonferroni",
          alpha["no_alpha_splitting"] is True
          and "互斥" in alpha["fwer_proof"]
          and "Bonferroni" in alpha["fwer_proof"])
    check("90%CI ⊂ 95%CI 的推理被写明",
          "90% CI ⊂ 95% CI" in alpha["fwer_proof"])
    check("决策流缺口被明确闭合",
          "没有打通" in flow["closing_logic_gap"]
          and "G_eq" in flow["closing_logic_gap"])

    print("== D4 · 档位决策矩阵 ==")
    m = tier_matrix()
    check("4 档 × 3 σ = 12 格", len(m["rows"]) == 12)
    check("档位臂数 A18 / B51 / B+99 / C200",
          TIER_ARMS == {"A": 18, "B": 51, "B+": 99, "C": 200})
    check("power 上界口径恒 ≤ 点估计口径",
          all(r["power_upper"] <= r["power_point"] for r in m["rows"]))
    check("B 档 σ=0.2626 上界口径 82% → 可交付",
          next(r for r in m["rows"] if r["tier"] == "B"
               and r["sigma_train"] == SIGMA_LOW)["verdict"] == "可交付")
    check("B 档 σ=0.4635 上界口径 45% → power 不足",
          next(r for r in m["rows"] if r["tier"] == "B"
               and r["sigma_train"] == SIGMA_POINT)["verdict"] == "power 不足")
    check("C 档 σ=0.4635 上界口径 91% → 可交付",
          next(r for r in m["rows"] if r["tier"] == "C"
               and r["sigma_train"] == SIGMA_POINT)["verdict"] == "可交付")
    check("σ=1.7282 全档位不可测",
          all(r["verdict"] == "不可测" for r in m["rows"]
              if r["sigma_train"] == SIGMA_HIGH))
    check("建议按 σ 情景自适应选档",
          "自适应" in m["decision_rule"]
          and len(m["recommendation"]) == 3)

    print("== D3 · 统一执行协议 ==")
    p = consolidated_protocol(c, flow, cons, m, sens)
    check("合并 5 份文件", len(p["consolidates"]) == 5)
    check("冻结 hash 不变、既往 amendment 全有效",
          p["prereg_hash_unchanged"] == PREREG_V10_HASH
          and p["all_prior_amendments_still_valid"] is True)
    check("设计：6 臂 / 800 新题 / primary Fixed-5",
          p["design"]["arms"] == 6
          and "800" in p["design"]["equal_budget"]
          and p["design"]["primary"] == "A-RSI − Fixed-5")
    check("明确 δ 只作描述、不作功效输入",
          "禁止观测" in p["endpoints"]["superiority"]["power_basis"])
    check("等效性终点含 5 个 δ_min 基准与三条判定",
          len(p["endpoints"]["equivalence"]["delta_min_bases"]) == 5
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 3)
    check("六道门全部登记", len(p["gates"]) == 6)
    check("scope 不改主终点/六个 RQ/hash",
          "不改主终点" in p["scope"] and "不重算 prereg hash" in p["scope"])

    print("== 报告 lint 8 → 17 条 ==")
    checks = REPORTING_CHECKS_V14
    check("共 17 条，编号唯一", len(checks) == 17
          and len({x["id"] for x in checks}) == 17)
    check("v10 8 / v13 6 / v14 3",
          sum(x["gen"] == "v10" for x in checks) == 8
          and sum(x["gen"] == "v13" for x in checks) == 6
          and sum(x["gen"] == "v14" for x in checks) == 3)
    good = lint_report_v14(demo_report_v14())
    check("示例报告 compliant 且 17 条全过",
          good["status"] == "compliant" and len(good["passed"]) == 17)
    check("resolvability 基准触发 circular_basis 警告",
          any(w["kind"] == "circular_basis" for w in good["warnings"]))
    bad = dict(demo_report_v14())
    for k in ("mde_at_budget", "delta_min_basis", "sigma_cohort",
              "n_conservative_tost"):
        bad.pop(k)
    v = lint_report_v14(bad)
    check("缺 4 项 → noncompliant 且精确定位 V1/V4/V7/V9",
          v["status"] == "noncompliant"
          and {x["id"] for x in v["violations"]}
          == {"V1", "V4", "V7", "V9"})
    bad2 = dict(demo_report_v14()); bad2["conclusion_grade"] = "显著"
    check("非法分级被拦截",
          any(x.get("kind") == "invalid_grade"
              for x in lint_report_v14(bad2)["violations"]))
    bad3 = dict(demo_report_v14()); bad3["gain_by_output_limit"] = {"4096": 3.27}
    check("B3 少于两个预算被拦截",
          any(x.get("kind") == "need_two_limits"
              for x in lint_report_v14(bad3)["violations"]))

    print("== 一手交叉复核（用户本轮 abs 页）==")
    a = abs_page_crosscheck()
    check("57.77→61.05 舍入后 Δ=3.28",
          a["raw_difference"] == 3.28
          and a["start"] == 57.77 and a["end"] == 61.05)
    check("Table 16 的 +3.27 口径被保留",
          a["table16_format_corrected_gain"] == 3.27
          and "不得改成 3.28" in a["verdict"])
    check("明确不是新勘误", a["is_new_erratum"] is False)
    check("800 fresh tasks 锚定等预算设计",
          "800" in a["budget_anchor"])
    check("仍未闭合项如实列出", len(a["still_unresolved"]) >= 3)

    print("== 落盘产物 ==")
    paths = {n: os.path.join(V14, n) for n in
             ("metrics_v14.json", "protocol_v14.json",
              "figure_v14_circular.png", "figure_v14_decision.png",
              "figure_v14_matrix.png", "figure_v14_evidence.png",
              "dashboard_v14.html")}
    for n, pth in paths.items():
        check(f"artifact exists: {n}", os.path.exists(pth))
    with open(paths["metrics_v14.json"], encoding="utf-8") as f:
        d = json.load(f)
    with open(paths["protocol_v14.json"], encoding="utf-8") as f:
        pd_ = json.load(f)
    check("落盘 hash 两处一致",
          d["config"]["prereg_hash"] == pd_["prereg_hash_unchanged"]
          == PREREG_V10_HASH)
    check("落盘恒等式 / 保守 TOST / lint 一致",
          d["circularity"]["identity_check"]["two_se2_over_dmin2"] == 1.0
          and d["conservative_tost"]["headline"]["s_0.4635_R6_73"] == 138
          and d["reporting_lint"]["n_checks"] == 17)
    check("落盘 abs 复核一致",
          d["abs_crosscheck"]["raw_difference"] == 3.28
          and d["abs_crosscheck"]["is_new_erratum"] is False)
    root = os.path.dirname(HERE)
    for fn in ("A_RSI_第十四轮_统一执行协议与口径循环.md",
               "A_RSI_统一执行协议.json", "A_RSI_研究总览与勘误卡.md"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(root, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
