"""A-RSI · 第十五轮自检：python test_v15.py"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER, validate_paper
from equivalence_v15 import (DELTA_MIN_BASES, N_INFLATION, OBSERVED_DELTA,
                             PREREG_V10_HASH, R6_REFERENCE_ARMS, TIER_ARMS,
                             Z_ALPHA_ONE, Z_BETA_HALF, Z_TOST_CORRECT,
                             Z_TOST_WRONG, build_amendment_v15,
                             conclusion_mix, conservative_tost_correct,
                             delta_min_grid_correct, delta_true_sensitivity,
                             formula_audit, monte_carlo_validation,
                             superiority_power, tier_matrix_correct,
                             tost_n_correct, tost_n_wrong,
                             tost_power_correct, tost_power_wrong)
from protocol_v15 import (PREFLIGHT_CHECKS, config_v14_historical,
                          config_v15, preflight_check)
from stats_v12 import SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, sigma_ci_upper

HERE = os.path.dirname(os.path.abspath(__file__))
V15 = os.path.join(HERE, "results", "v15")
ROOT = os.path.dirname(HERE)
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== 基础一致性 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("143 locked facts unchanged", len(PAPER) == 143)
    check("冻结 hash 不变", PREREG_V10_HASH == "dfe29ca653d5d60b")

    print("== E1 · TOST β/2 勘误 ==")
    f = formula_audit()
    check("z_{1−α}=1.644854, z_{1−β/2}=1.281552",
          abs(Z_ALPHA_ONE - 1.644854) < 1e-5
          and abs(Z_BETA_HALF - 1.281552) < 1e-5)
    check("错 z=2.486475 → 对 z=2.926405",
          abs(Z_TOST_WRONG - 2.486475) < 1e-5
          and abs(Z_TOST_CORRECT - 2.926405) < 1e-5)
    check("n 膨胀因子 1.385163",
          abs(N_INFLATION - 1.385163) < 1e-5)
    check("v13 的 99 → 136；36 → 50；1,285 → 1,779",
          [(r["n_wrong_v13"], r["n_correct_v15"]) for r in f["rows"][:1]]
          == [(99, 136)]
          and tost_n_wrong(0.17, SIGMA_LOW) == 36
          and tost_n_correct(0.17, SIGMA_LOW) == 50
          and tost_n_correct(0.17, SIGMA_HIGH) == 1779)
    check("推导写明 β/2 而非 β",
          "z_{1−β/2}" in f["derivation"] and "两个单侧" in f["derivation"])
    check("两个错误互相抵消被写明",
          "互相抵消" in f["finding"])
    check("在正确 n 处 power≈0.80，在错误 n 处仅 0.606",
          abs(tost_power_correct(0.17, SIGMA_POINT, 136) - 0.8004) < 2e-3
          and abs(tost_power_correct(0.17, SIGMA_POINT, 99) - 0.6063) < 2e-3)
    check("前轮单尾公式确实高估",
          tost_power_wrong(0.17, SIGMA_POINT, 99)
          > tost_power_correct(0.17, SIGMA_POINT, 99) + 0.19)
    check("n=required_n 处逐格自洽（三种 σ）",
          all(abs(tost_power_correct(0.17, s, tost_n_correct(0.17, s))
                  - 0.80) < 0.01
              for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH)))
    check("Δ≤z·se 时 power clip 到 0（无负 power）",
          tost_power_correct(0.17, SIGMA_HIGH, 18) == 0.0
          and all(0 <= tost_power_correct(0.17, s, n) <= 1
                  for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH)
                  for n in (3, 18, 51, 99, 200)))

    print("== E3 · Monte Carlo 实证 ==")
    mc = monte_carlo_validation()
    check("400,000 次、固定 seed 20261211",
          mc["n_sim"] == 400000 and mc["seed"] == 20261211)
    check("MC 与闭式最大偏差 <0.005",
          mc["max_abs_mc_minus_analytic"] < 0.005)
    r0 = next(r for r in mc["rows"] if r["delta_true"] == 0.0)
    rb = next(r for r in mc["rows"] if r["delta_true"] == 0.17)
    check("δ=0 → eq≈0.80；δ=δ_min → eq≈0.05（α 边界）",
          abs(r0["mc_equivalence"] - 0.80) < 0.005
          and abs(rb["mc_equivalence"] - 0.05) < 0.005)
    check("四种 δ_true 下两终点同时拒绝率恒为 0",
          mc["all_both_reject_zero"] is True
          and all(r["mc_both_reject"] == 0.0 for r in mc["rows"]))
    check("δ=0 时双尾 superiority 拒绝率≈0.05",
          abs(r0["mc_superiority_two_sided"] - 0.05) < 0.005)

    print("== E2 · δ_true 敏感性 ==")
    dt = delta_true_sensitivity()
    h = dt["headline"]
    check("n=136：δ=0→0.800，δ=0.0942→0.365",
          abs(h["n_136_dt_0"] - 0.8004) < 2e-3
          and abs(h["n_136_dt_observed"] - 0.3653) < 2e-3)
    check("δ_true→δ_min 时 power→α=0.05",
          abs(tost_power_correct(0.17, SIGMA_POINT, 136, 0.17) - 0.05)
          < 1e-3)
    check("power 随 δ_true 单调不增（n=136）",
          all(a >= b for a, b in zip(
              [next(r["p_equivalence"] for r in dt["rows"]
                    if r["n"] == 136 and r["delta_true"] == x)
               for x in dt["deltas"]],
              [next(r["p_equivalence"] for r in dt["rows"]
                    if r["n"] == 136 and r["delta_true"] == x)
               for x in dt["deltas"]][1:])))
    check("σ 上界口径下 80% power 所需 n：67/243、191/692",
          dt["n_for_80pct"]["dt_0_sigma_upper_low"] == 67
          and dt["n_for_80pct"]["dt_obs_sigma_upper_low"] == 243
          and dt["n_for_80pct"]["dt_0_sigma_upper_point"] == 191
          and dt["n_for_80pct"]["dt_obs_sigma_upper_point"] == 692)
    check("结论写明等效性不是稳拿的阴性结论",
          "不是稳拿" in dt["finding"])

    print("== E5 · 结论翻转风险 ==")
    mix = conclusion_mix()
    w = mix["worst"]
    check("最坏点在 δ≈0.0942", abs(w["delta_true"] - OBSERVED_DELTA) < 1e-9)
    check("P(等效)=0.475 / P(优势)=0.503 / 翻转指数≈0.489",
          abs(w["p_equivalence"] - 0.475) < 0.002
          and abs(w["p_superiority"] - 0.503) < 0.002
          and abs(w["flip_index"] - 0.489) < 0.002)
    check("三概率之和 ≈1（不确定分支很小）",
          all(abs(r["p_equivalence"] + r["p_superiority"]
                  + r["p_indeterminate"] - 1.0) < 0.02
              for r in mix["rows"]))
    check("新增 V18 结论稳定性报告项",
          "V18" in mix["reporting_addition"]
          and "禁止只报" in mix["reporting_addition"])

    print("== E4 · 全部数字重算 ==")
    grid = delta_min_grid_correct()
    check("D1 地板 7 → 9",
          grid["floor_wrong"] == 7 and grid["floor_correct"] == 9)
    check("δ_min 网格 15 格", len(grid["rows"]) == 15)
    check("0.02→9,818；0.18→122；0.25→63；0.52→15（σ=0.4635）",
          {r["basis"]: r["n_correct"] for r in grid["rows"]
           if abs(r["sigma_train"] - SIGMA_POINT) < 1e-9}
          == {"resolvability_0.17": 136, "cross_model_0.18": 122,
              "scientific_0.25": 63, "single_run_sd_0.52": 15,
              "smallest_reported_0.02": 9818})
    cons = conservative_tost_correct()
    ch = cons["headline"]
    check("保守 TOST：67 / 191 / 2,536（R6=73）",
          ch["s_0.2626"] == 67 and ch["s_0.4635"] == 191
          and ch["s_1.7282"] == 2536)
    check("前两格 ≤200、上界格 >200",
          ch["s_0.2626"] <= 200 and ch["s_0.4635"] <= 200
          and ch["s_1.7282"] > 200)
    check("R6=73 时 σ 上界仍来自 v12 χ²",
          abs(next(r for r in cons["rows"]
                   if r["s_obs"] == SIGMA_POINT)["sigma_ci_upper"]
              - sigma_ci_upper(SIGMA_POINT, 73)) < 1e-4)
    m = tier_matrix_correct()
    check("5 档 × 3 σ = 15 格", len(m["rows"]) == 15)
    b = next(r for r in m["rows"] if r["tier"] == "B"
             and r["sigma_train"] == SIGMA_LOW)
    check("B 51 臂 σ=0.2626 从 82% 降到 64%（不再可交付）",
          abs(b["power_dt0"] - 0.637) < 0.003
          and b["verdict"] == "需增臂")
    check("B+ 99 臂 σ=0.2626 达 0.944 可交付",
          next(r for r in m["rows"] if r["tier"] == "B+"
               and r["sigma_train"] == SIGMA_LOW)["verdict"] == "可交付")
    check("C 200 臂 σ=0.4635 达 0.825 可交付",
          next(r for r in m["rows"] if r["tier"] == "C"
               and r["sigma_train"] == SIGMA_POINT)["verdict"] == "可交付")
    check("σ=1.7282 全档不可测",
          all(r["verdict"] == "不可测" for r in m["rows"]
              if r["sigma_train"] == SIGMA_HIGH))
    check("δ_true=0.0942 栏全面低于 δ_true=0",
          all(r["power_dt_observed"] <= r["power_dt0"] for r in m["rows"]))
    check("档位建议整体上移一档", "整体上移一档" in m["v15_correction"])

    print("== E6 · pre-flight 启动前校验 ==")
    check("12 条检查，编号唯一",
          len(PREFLIGHT_CHECKS) == 12
          and len({c["id"] for c in PREFLIGHT_CHECKS}) == 12)
    p14 = preflight_check(config_v14_historical())
    p15 = preflight_check(config_v15())
    check("v14 配置 noncompliant 且精确命中 P9/P10/P11",
          p14["status"] == "noncompliant"
          and {v["id"] for v in p14["violations"]}
          == {"P9", "P10", "P11"})
    check("P9/P10/P11 的 kind 精确描述三类错误",
          {v["id"]: v["kind"] for v in p14["violations"]}
          == {"P9": "wrong_quantile", "P10": "single_tailed_approx",
              "P11": "stale_v14_budget"})
    check("v15 配置 compliant 且 12/12 通过",
          p15["status"] == "compliant" and len(p15["passed"]) == 12)
    check("resolvability 基准触发同源 warning",
          any(x["kind"] == "circular_basis" for x in p15["warnings"]))
    bad = dict(config_v15()); bad["r6_arms"] = 3
    check("R6 臂数不足被 P5 拦截",
          any(v["id"] == "P5" for v in preflight_check(bad)["violations"]))
    bad2 = dict(config_v15()); bad2["tost_z_basis"] = "z_(1-a)+z_(1-beta)"
    check("分位数回退被 P9 拦截",
          any(v["id"] == "P9" for v in preflight_check(bad2)["violations"]))

    print("== 修订文件与协议 v15 ==")
    amd = build_amendment_v15(f, mc, cons, m, mix)
    check("冻结 hash 不变、四份既往 amendment 仍有效",
          amd["prereg_hash_unchanged"] == PREREG_V10_HASH
          and len(amd["prior_amendments_still_valid"]) == 4)
    check("作废清单覆盖 v13/v14 全部关键数字",
          len(amd["voided_numbers"]) >= 8
          and "→ 136" in amd["voided_numbers"]["v13_99_per_arm"])
    check("正确公式三要素齐全",
          all(k in amd["correct_formula"] for k in ("z", "n", "power")))
    check("scope 不改主终点/六个 RQ/工程文件",
          "不改主终点" in amd["scope"] and "留痕" in amd["scope"])
    check("纪律写明历史 test 保留旧断言",
          "保留旧断言" in amd["discipline"])

    paths = {n: os.path.join(V15, n) for n in
             ("metrics_v15.json", "amendment_v15.json",
              "protocol_v15.json", "figure_v15_formula.png",
              "figure_v15_deltatrue.png", "figure_v15_matrix.png",
              "figure_v15_evidence.png", "dashboard_v15.html")}
    for n, pth in paths.items():
        check(f"artifact exists: {n}", os.path.exists(pth))
    with open(paths["metrics_v15.json"], encoding="utf-8") as fh:
        d = json.load(fh)
    with open(paths["amendment_v15.json"], encoding="utf-8") as fh:
        af = json.load(fh)
    with open(paths["protocol_v15.json"], encoding="utf-8") as fh:
        pf = json.load(fh)
    root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    # v16 起根目录协议已升级；本断言只验证「v15 的同步机制生效过」，
    # 允许后续版本存在，避免历史自检与当前有效版冲突。
    check("根目录协议已由 v15 同步机制更新（当前为 v16 亦通过）",
          os.path.exists(root_proto)
          and json.load(open(root_proto, encoding="utf-8"))["version"]
          in tuple("v%d" % i for i in range(15, 40)))
    check("三处 hash 一致",
          d["config"]["prereg_hash"] == af["prereg_hash_unchanged"]
          == pf["prereg_hash_unchanged"] == PREREG_V10_HASH)
    check("落盘 MC / 保守 n / preflight 一致",
          d["monte_carlo"]["all_both_reject_zero"] is True
          and d["conservative_tost"]["headline"]["s_0.4635"] == 191
          and d["preflight"]["v14_violations"] == ["P9", "P10", "P11"])
    check("协议合并 6 份、报告 lint 18 条、G_eq 已修正",
          len(pf["consolidates"]) == 6
          and pf["reporting_checklist_count"] == 18
          and "v15 修正" in pf["gates"]["G_eq"]["name"])
    check("协议待拍板四项",
          len(pf["still_pending_decisions"]) == 4)
    for fn in ("A_RSI_第十五轮_TO公式勘误与启动前校验.md",
               "A_RSI_等效性检验修订.json", "A_RSI_统一执行协议.json",
               "A_RSI_研究总览与勘误卡.md"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(ROOT, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
