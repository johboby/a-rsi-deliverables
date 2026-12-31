"""A-RSI · 第十二轮自检：python test_v12.py"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER, validate_paper
from experiments_v5 import required_n
from p2_dryrun_v12 import build_p2_dryrun
from stats_v12 import (DELTA_MAIN, G3_N_LIMIT, G3_SIGMA_LIMIT,
                       PREREG_V10_HASH, SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT,
                       build_amendment_v12, ci_upper_factor,
                       conservative_n, feasibility_grid, g2_amended,
                       g2_original, g3_amended, g3_original,
                       min_r6_arms_for_sigma_limit, paired_required_n,
                       rho_from_paired_sd, rho_sensitivity, sigma_ci_upper,
                       sigma_upper_for_n_budget)

HERE = os.path.dirname(os.path.abspath(__file__))
V12 = os.path.join(HERE, "results", "v12")
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== 基础一致性 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("143 locked facts unchanged", len(PAPER) == 143)
    check("prereg hash constant", PREREG_V10_HASH == "dfe29ca653d5d60b")

    print("== A1/A2 · σ 的 χ² 置信上界 ==")
    check("n=3 CI factor = 6.2847",
          abs(ci_upper_factor(3) - 6.2847) < 0.001)
    check("n=10 CI factor = 1.8256",
          abs(ci_upper_factor(10) - 1.8256) < 0.001)
    check("CI factor 单调递减并趋于 1",
          all(ci_upper_factor(a) > ci_upper_factor(b)
              for a, b in zip([3, 4, 5, 10, 30, 100],
                             [4, 5, 10, 30, 100, 800])))
    check("upper(0.2626, 3) = 1.6504 > 0.5",
          abs(sigma_ci_upper(0.2626, 3) - 1.6504) < 0.001
          and sigma_ci_upper(0.2626, 3) > G3_SIGMA_LIMIT)
    check("min n_R6: 0.2626→10, 0.4635→362, 1.7282→None",
          min_r6_arms_for_sigma_limit(0.2626) == 10
          and min_r6_arms_for_sigma_limit(0.4635) == 362
          and min_r6_arms_for_sigma_limit(1.7282) is None)
    check("σ≥0.5 时任何臂数都无解",
          min_r6_arms_for_sigma_limit(0.5, n_max=3000) is None)
    check("200 臂预算允许的 σ 上界 = 0.314016",
          abs(sigma_upper_for_n_budget(DELTA_MAIN, G3_N_LIMIT)
              - 0.314016) < 1e-5)
    check("conservative_n(0.2626, 10) = 433",
          conservative_n(DELTA_MAIN, 0.2626, 10) == 433)

    print("== G3 原判据 vs 修订判据 ==")
    o3 = g3_original(0.2626, 3)
    check("原 G3 在 R6=3 臂时必然 No-Go（A2 自我否决）",
          o3["go"] is False and "A2" in o3["obstruction"])
    o10 = g3_original(0.2626, 10)
    a10 = g3_amended(0.2626, 10)
    check("原 G3 在 (s=0.2626, n_R6=10) 判 Go，保守 n 却 433>200",
          o10["go"] is True and o10["n_point"] == 148
          and a10["n_conservative"] == 433 and a10["go"] is False)
    check("原判据自相矛盾：承认 σ 上界 0.4794 却按点估计配预算",
          o10["sigma_ci_upper"] > 0.45 and o10["n_point"] <= G3_N_LIMIT)
    check("σ=1.7282 原判据报 A1 概念错置",
          "A1" in g3_original(1.7282, 30)["obstruction"])
    check("修订判据用 σ 上界而非点估计",
          a10["criterion"].startswith("required_n(δ, σ_CI_upper)"))

    grid = feasibility_grid()
    check("可行性网格 99 格", grid["n_cells"] == 99)
    check("修订 G3 Go 区 11 格，原始 24 格（修订更保守）",
          grid["n_go_amended"] == 11 and grid["n_go_original"] == 24)
    check("所有修订 Go 格子满足 n_conservative ≤ 200",
          all(c["n_conservative"] <= 200 for c in grid["cells"]
              if c["go_amended"]))
    check("原始 Go 但修订 No 的格子确实被上界惩罚",
          any(c["go_original"] and not c["go_amended"]
              for c in grid["cells"]))

    print("== 矛盾 B · 配对功效 ==")
    check("ρ=0 时配对（保守口径）等于独立双样本",
          paired_required_n(DELTA_MAIN, SIGMA_POINT, 0.0)
          == required_n(DELTA_MAIN, SIGMA_POINT) == 406)
    rs = rho_sensitivity()
    check("ρ 敏感性单调递减",
          all(a["n_conservative"] > b["n_conservative"]
              for a, b in zip(rs["rows"], rs["rows"][1:])))
    check("ρ→1 仍有 σ_eval 地板（约 26 次/臂）",
          paired_required_n(DELTA_MAIN, SIGMA_POINT, 1.0) == 26)
    check("乐观口径（train+eval 同等相关）更省",
          paired_required_n(DELTA_MAIN, SIGMA_POINT, 0.9,
                            scale_eval_noise=True)
          < paired_required_n(DELTA_MAIN, SIGMA_POINT, 0.9,
                              scale_eval_noise=False))
    check("ρ 越界报错",
          _raises(lambda: paired_required_n(0.1, 0.5, 1.2)))
    check("rho_from_paired_sd 公式正确",
          abs(rho_from_paired_sd(0.0, 0.4635) - 1.0) < 1e-9
          and abs(rho_from_paired_sd(math.sqrt(2) * 0.4635, 0.4635)) < 1e-9)

    print("== 矛盾 C · G2 量纲 ==")
    g2o, g2a = g2_original(0.0942), g2_amended(0.0942, SIGMA_POINT)
    check("原 G2 在 0.0942 判 No-Go", g2o["go"] is False)
    check("修订 G2 为描述性、不阻塞、无二元决策",
          g2a["decision"] == "descriptive_only" and g2a["blocking"] is False
          and g2a["go"] is None)
    check("修订 G2 报告 δ/σ_train",
          abs(g2a["delta_over_sigma_train"] - 0.0942 / 0.4635) < 1e-4)
    check("0.17 被标注为评测分辨率",
          "评测" in g2a["reason"])

    print("== P2 原型层预演 ==")
    p2 = build_p2_dryrun()
    dc = p2["design_check"]
    check("预演明确标注非真实栈", "原型层预演" in p2["kind"])
    check("6 臂 / 等预算 800 新题 / 2 次换池",
          dc["n_arms"] == 6 and dc["equal_new_task_budget"] is True
          and dc["new_tasks_per_arm"] == 800 and dc["refreshes_per_arm"] == 2)
    check("主对比 Fixed-5", dc["primary_comparison"] == "A-RSI − Fixed-5")
    check("Holm 后 0/5 显著", dc["holm_n_reject"] == 0)
    check("最大 |δ| = 0.0942 < 0.17",
          abs(p2["noise_ruler"]["max_abs_delta"] - 0.0942) < 1e-9
          and p2["noise_ruler"]["all_deltas_below_eval_noise"] is True)
    check("三级分级 确认性 0 / 探索性 2 / 不可测 3",
          p2["grade_tally"] == {"确认性": 0, "探索性": 2, "不可测": 3})
    check("Fixed-3 δ=0 → 不可测",
          next(g for g in p2["graded_comparisons"]
               if g["comparison"] == "A-RSI − Fixed-3")["grade"] == "不可测")
    check("健康门与兜底在原型未触发",
          p2["health_gate"]["n_halted_arms"] == 0
          and p2["health_gate"]["window6_fallback_triggered"] is False)
    check("原型隐含 ρ≈0.9995 且被禁止用于砍样本",
          p2["rho_trap"]["mean_implied_rho"] > 0.999
          and "不得用原型" in p2["rho_trap"]["verdict"])
    check("G3 场景中仅『σ 收窄到 CI 下界』原始判 Go",
          sum(s["go_original"] for s in p2["gates"]["G3_scenarios"]) == 1
          and all(not s["go_amended"]
                  for s in p2["gates"]["G3_scenarios"]))
    check("冻结预注册未改",
          p2["prereg_hash_unchanged"] == PREREG_V10_HASH)

    print("== 修订文件与落盘 ==")
    amd = build_amendment_v12(grid, rs)
    check("amendment 不改主终点/档位/六个 RQ",
          "不改主终点" in amd["scope"] and "不改档位" in amd["scope"])
    check("amendment 不改 prereg hash",
          amd["prereg_hash_unchanged"] == PREREG_V10_HASH)
    check("G1 v11 仍有效", amd["g1_amendment_v11_unchanged"] is True)
    check("R6 最小臂数写入修订",
          amd["min_r6_arms_for_sigma_upper_lt_0_5"] ==
          {"0.2626": 10, "0.4635": 362, "1.7282": None})
    check("功率口径声明 ρ=0 保守",
          "ρ=0" in amd["power_scope"]["rho_status"])
    mp, ap_ = os.path.join(V12, "metrics_v12.json"), os.path.join(
        V12, "amendment_v12.json")
    check("metrics_v12.json exists", os.path.exists(mp))
    check("amendment_v12.json exists", os.path.exists(ap_))
    with open(mp, encoding="utf-8") as f:
        d = json.load(f)
    with open(ap_, encoding="utf-8") as f:
        af = json.load(f)
    check("落盘 hash 与常量一致",
          d["config"]["prereg_hash"] == af["prereg_hash_unchanged"]
          == PREREG_V10_HASH)
    check("落盘网格与函数一致",
          d["feasibility_grid"]["n_go_amended"] == grid["n_go_amended"])
    check("落盘 P2 分级一致",
          d["p2_dryrun"]["grade_tally"] == p2["grade_tally"])
    check("DOI 证据如实标注未取得项",
          "未取得" in d["doi_evidence"]["datacite_api_record"]
          and "解析到" in d["doi_evidence"]["resolution"])

    print("== 交付物 ==")
    for fn in ("figure_v12_ci.png", "figure_v12_frontier.png",
               "figure_v12_paired.png", "figure_v12_gates.png",
               "dashboard_v12.html"):
        check(f"artifact exists: {fn}", os.path.exists(os.path.join(V12, fn)))
    root = os.path.dirname(HERE)
    for fn in ("A_RSI_第十二轮_统计层修订与P2预演.md",
               "A_RSI_统计层修订.json", "A_RSI_研究总览与勘误卡.md"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(root, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


def _raises(fn) -> bool:
    try:
        fn()
        return False
    except ValueError:
        return True


if __name__ == "__main__":
    main()
