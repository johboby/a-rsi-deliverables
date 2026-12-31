"""A-RSI 原型 v7 · 自检（python test_v7.py）"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER, validate_paper
from experiments_v7 import (
    ROUND8_FIRST_HAND as R8, _replay_three, _six_replay,
    e21_sigma_anchor, e22_dual_stream, e23_phase_diagram,
    e24_pool_size, run_all_v7)
from experiments_v4 import DEFAULT_SEED

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== config_lock / 第八轮一手事实 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("Q.3 four seeds locked",
          PAPER["q3_plateau_seeds"].value == [0.45, -0.27, -0.38, -0.63])
    check("initial 500 / replacement 400",
          PAPER["initial_pool_size"].value == 500
          and PAPER["replacement_pool_size"].value == 400)
    check("S0 < St < S32", PAPER["baseline_S0"].value < PAPER["baseline_St"].value < 61.05)
    check("gain_from_St = 3.27", PAPER["gain_from_St"].value == 3.27)
    check("gain_from_S0 = 4.40", PAPER["gain_from_S0"].value == 4.40)
    check("appendix A–V / 22", PAPER["appendix_range"].value == ("A", "V", 22))
    check("n_min = 3 / lag = 2",
          PAPER["controller_settings"].value["n_min"] == 3
          and PAPER["controller_settings"].value["lag"] == 2)
    check("Table 13 hr 1922/1927", PAPER["table13_hr"].value == (1922, 1927))
    check("App.G 800 + 200", PAPER["app_g_render_audit"].value["exact_whole_image"] == 800
          and PAPER["app_g_render_audit"].value["plot_region"] == 200)
    check("Table 18 MiMo 13.90 → 1.30",
          PAPER["table18_format_gap"].value["MiMo"] == (13.90, 1.30))
    check("Table 11 A-RSI S32 = 58.16 (MM-Zero 口径)",
          PAPER["table11_arsi_s32"].value == 58.16)
    check("Table 14 has six rows", len(R8["table14"]) == 6)
    check("Table 20 three versions", len(PAPER["table20_evolution"].value) == 3)
    check("App.U timing quote", "fixed three-window schedule" in R8["app_u_timing"])
    check("MM-Vet license is dataset-only",
          "MM-Vet dataset" in R8["mmvet_license"])
    check("practical recommendation mentions truncation",
          "truncation rate" in R8["practical_recommendation"])

    print("== E21 σ_train 一手锚定 ==")
    e = e21_sigma_anchor()
    check("Q.3 sample sd ≈ 0.4635", abs(e["q3_sd_sample"] - 0.4635) < 1e-3)
    check("Q.3 population sd ≈ 0.4014", abs(e["q3_sd_population"] - 0.4014) < 1e-3)
    check("mean = -0.2075", abs(e["q3_mean"] + 0.2075) < 1e-9)
    check("σ 95% CI is wide", e["sigma_95_ci"][0] < 0.30 and e["sigma_95_ci"][1] > 1.5)
    check("t(df=3) ≈ 3.182", abs(e["t_crit_df3"] - 3.1824) < 1e-3)
    check("App.P ladder sd ≈ 0.5209", abs(e["app_p_ladder_sd"] - 0.5209) < 1e-3)
    check("decoding-only diff = 0.17", e["app_p_decoding_only"] == 0.17)
    check("scenario 0.52 still present", e["scenarios"]["v5_v6_scenario_0.52"] == 0.52)
    pt = e["power_table"]
    check("power table has 12 effects", len(pt) == 12)
    check("main gain detectable in all scenarios",
          all(r["v5_v6_scenario_0.52"] <= 2 and r["Q3_anchor_sample_sd"] <= 2
              for r in pt[:1]))
    check("small margins require huge n",
          pt[3]["v5_v6_scenario_0.52"] > 10000)
    check("t-correction inflates required n",
          all(r["Q3_anchor_t_df3"] >= r["Q3_anchor_sample_sd"] - 1 for r in pt))
    check("reinterpretation explicitly limits Q.3 scope",
          "plateau check" in e["reinterpretation"]["new"])

    print("== E22 双流信号 ==")
    x = e22_dual_stream()
    check("full stream fires", x["full_stream"]["replay"]["fired"] is True)
    check("correctness-only does NOT fire",
          x["correctness_only_stream"]["replay"]["fired"] is False)
    check("full retention ≤ 0.85", x["full_stream"]["retention"] <= 0.85)
    check("corr retention > 0.85", x["correctness_only_stream"]["retention"] > 0.85)
    check("Δa = 0.0946875", abs(x["observed_acc_delta"] - 0.0946875) < 1e-9)
    check("aux contribution collapses 30 → 8",
          x["full_stream"]["U_first"] - x["correctness_only_stream"]["U_first"] == 30
          and x["full_stream"]["U_last"] - x["correctness_only_stream"]["U_last"] == 8)
    check("observed point (30,8) fires", x["observed_point"]["replay"]["fired"] is True)
    check("aux grid has both outcomes",
          0 < x["aux_grid"]["n_fire"] < x["aux_grid"]["n_cells"])
    check("three streams documented",
          len(x["three_streams"]) == 3
          and "excludes" in x["resampling_quote"])
    check("paper quote mentions auxiliary-reward variation",
          "auxiliary-reward variation" in x["paper_quote"])

    print("== E23 Table 14 相图 ==")
    y = e23_phase_diagram()
    check("6/6 matches paper Action", y["matches_table14"] == "6/6")
    dr = y["default_replay"]
    check("Qwen all U-only", all(r["by_u"] and not r["by_acc"] for r in dr[:3]))
    check("MiMo first two both conditions",
          all(r["by_u"] and r["by_acc"] for r in dr[3:5]))
    check("MiMo last keeps", not dr[5]["fired"] and dr[5]["paper_action"] == "Keep")
    check("phase grid 70 cells", y["n_cells"] == 70)
    check("some divergent cells", 0 < y["n_divergent_cells"] < y["n_cells"])
    check("mimo-last fires equals all-six-refresh cells",
          y["n_mimo_last_fires"] == y["n_all_six_refresh"])
    check("rho boundary 150/152", abs(y["analytic_boundaries"]["rho_for_mimo_last_U_fire"]
                                      - 150 / 152) < 1e-4)
    check("eta boundary 6.63/100", abs(y["analytic_boundaries"]["eta_for_mimo_last_acc_fire"]
                                       - 0.0663) < 1e-4)
    check("_six_replay deterministic",
          _six_replay(0.85, 0.10) == y["default_replay"])

    print("== E24 池规模相图 ==")
    seeds = [DEFAULT_SEED + i * 101 for i in range(3)]
    z = e24_pool_size(seeds)
    check("32 cells", z["n_cells"] == 32)
    check("sizes 300/400/500/600", z["sizes"] == [300, 400, 500, 600])
    check("all identical to Fixed-3",
          z["n_identical_to_fixed3"] == z["n_cells"])
    check("no nonzero endpoint diff", z["n_nonzero_diff"] == 0)
    check("first refresh always window 3", z["first_refresh_values"] == [3])
    check("paper default cell is size 500 / cr 0.08",
          z["paper_default_cell"]["initial_pool_size"] == 500
          and z["paper_default_cell"]["base_collapse_rate"] == 0.08)
    check("structural lower bound recorded",
          z["structural_lower_bound"]["earliest_possible_refresh_window"] == 3)
    check("Table 12 three confounds",
          len(z["table12_confound"]["changed_simultaneously"]) == 3)
    check("prototype limitation disclosed",
          "原型" in z["prototype_limitation"])
    check("_replay_three fires on zero signal",
          _replay_three([0, 0, 0], [0.0, 0.0, 0.0])["fired"] is True)

    print("== full matrix + artifacts ==")
    d = run_all_v7(n_seeds=2)
    check("run_all_v7 returns four experiments",
          all(k in d for k in ("e21_sigma_anchor", "e22_dual_stream",
                               "e23_phase_diagram", "e24_pool_size")))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results", "v7")
    if os.path.isdir(out):
        for fn in ("figure_sigma_anchor.png", "figure_dual_stream.png",
                   "figure_phase_diagram.png", "figure_pool_size.png",
                   "figure_round8_evidence.png", "metrics_v7.json",
                   "summary_v7.md", "dashboard_v7.html"):
            check(f"artifact exists: {fn}",
                  os.path.exists(os.path.join(out, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
