"""A-RSI 原型 v5 · 自检（python test_v5.py）"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import (AFFILIATIONS, AUTHOR_AFFILIATION_IDS, PAPER,
                         validate_paper)
from experiments_v5 import (SIGMA_EVAL, _fit_half_life, e13_fallback,
                            e14_grid_scan, e15_dual_budget,
                            e16_halflife_estimator, empirical_power,
                            power_grid, prototype_cross_seed_variance,
                            required_n, ReplicaConfig, run_all_v5)
from experiments_v4 import DEFAULT_SEED

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== config_lock: 第六轮一手事实 ==")
    check("paper config self-check passes", validate_paper() == [])
    check(">=85 first-hand facts locked", len(PAPER) >= 85)
    check("9 affiliations exactly cover 1..9",
          sorted(AFFILIATIONS) == list(range(1, 10)))
    check("Harvard is affiliation 5", "Harvard" in AFFILIATIONS[5])
    check("CAS Institute of Information Engineering is affiliation 1",
          "Information Engineering" in AFFILIATIONS[1])
    check("Xiaomi is affiliation 4", "Xiaomi" in AFFILIATIONS[4])
    check("Xi'an Jiaotong is affiliation 9", "Jiaotong" in AFFILIATIONS[9])
    check("20 authors mapped", len(AUTHOR_AFFILIATION_IDS) == 20)
    check("Ziheng Chen spans 7 and 8", AUTHOR_AFFILIATION_IDS["Ziheng Chen"] == (7, 8))
    check("Nicu Sebe at Trento (8)", 8 in AUTHOR_AFFILIATION_IDS["Nicu Sebe"])
    check("Barnabas Poczos at CMU (6)", 6 in AUTHOR_AFFILIATION_IDS["Barnabas Poczos"])
    check("subjects cs.AI closed", PAPER["arxiv_subjects"].value == "cs.AI")
    check("DOI closed", PAPER["arxiv_doi"].value.startswith("10.48550/"))
    check("PDF has 50 pages", PAPER["pdf_pages"].value == 50)
    check("16,000 generated vs 14,482 qualified",
          PAPER["candidates_generated"].value == 16000
          and PAPER["qualified_candidates"].value == 14482)
    check("two preconstructed non-overlapping 400-task pools",
          PAPER["replacement_pools_preconstructed"].value == 2)
    check("six diagnostic ladders", PAPER["diagnostic_ladders"].value == 6)
    check("ladder tier rates strictly decreasing",
          all(a > b for a, b in zip(PAPER["ladder_tier_pass_rates"].value,
                                    PAPER["ladder_tier_pass_rates"].value[1:])))
    check("28 logs / 38 receipts",
          PAPER["controller_replay_logs"].value == 28
          and PAPER["controller_replay_receipts"].value == 38)
    check("508/508 independent solver",
          PAPER["independent_solver_checked"].value == (508, 508))
    check("321,605 cases / 11,935 combinations",
          PAPER["smt_cases"].value == 321605
          and PAPER["smt_valid_combinations"].value == 11935)
    check("FSDP2 + colocated vLLM",
          PAPER["training_stack"].value == ("FSDP2", "colocated vLLM"))
    check("§26 ladder-control used identical seed",
          PAPER["ladder_control_same_seed"].value is True)
    check("10 qualitative cases, 4 visual",
          PAPER["qualitative_cases"].value == 10)

    print("== E12: power analysis ==")
    g = power_grid()
    check("sigma_eval derived from 0.17",
          abs(SIGMA_EVAL - 0.17 / (2 ** 0.5)) < 1e-12)
    check("n decreases as effect grows",
          required_n(3.28, 0.52) < required_n(0.70, 0.52)
          < required_n(0.18, 0.52) < required_n(0.02, 0.52))
    check("n increases as sigma_train grows",
          all(required_n(0.18, a) <= required_n(0.18, b)
              for a, b in zip(g["sigmas_train"], g["sigmas_train"][1:])))
    row = next(r for r in g["rows"] if r["sigma_train"] == 0.52)
    check("main gain needs n=1 per arm",
          row["n_per_arm"]["主增益 57.77→61.05"] == 1)
    check("MiMo +0.18 needs ~139 per arm",
          100 <= row["n_per_arm"]["MiMo A-RSI − periodic"] <= 200)
    check("MiMo +0.02 needs >10,000 per arm",
          row["n_per_arm"]["MiMo A-RSI − every-window"] > 10000)
    check("v3 -0.067 needs >900 per arm",
          row["n_per_arm"]["v3 长复用 rollout − random"] > 900)
    check("grid explicitly warns about identical seed",
          "and seed" in g["sd_052_caveat"])

    seeds = [DEFAULT_SEED + i * 101 for i in range(4)]
    pcsv = prototype_cross_seed_variance(seeds)
    check("prototype cross-seed sd < 0.05",
          pcsv["sd"] < 0.05)
    check("prototype sd is <10% of §26 sd",
          pcsv["ratio_to_paper_sd"] < 0.10)
    curve = [empirical_power(k, ReplicaConfig(n_mc=120))
             for k in (2, 3, 5, 10, 20)]
    check("empirical power rises with n",
          all(a["empirical_power"] <= b["empirical_power"] + 0.03
              for a, b in zip(curve, curve[1:])))
    check("n=10 reaches ~80% power", curve[3]["empirical_power"] > 0.75)
    check("theory and Monte-Carlo agree at n=10",
          abs(curve[3]["empirical_power"] - curve[3]["theoretical_power"]) < 0.08)
    check("n=10 is the theoretical requirement for δ=0.70",
          curve[3]["theoretical_n_for_80pct"] == 10)

    print("== E13: fallback estimands ==")
    f = e13_fallback([DEFAULT_SEED + i * 101 for i in range(3)])
    check("No-Refresh halts in every seed",
          f["no_refresh_halted"] == "3/3")
    no_read = [e["estimand"] for e in f["estimators"]
               if e.get("status") == "NO_READING"]
    check("full-pair S32 and drop-halted both give NO_READING",
          set(no_read) == {"full_pair_S32", "drop_halted_arms"})
    c6 = next(e["mean_diff"] for e in f["estimators"]
              if e["estimand"] == "common_window_6")
    lo = next(e["mean_diff"] for e in f["estimators"]
              if e["estimand"] == "locf_to_endpoint")
    check("LOCF inflates the effect vs common window 6", lo > c6)
    check("estimand spread is positive", f["spread_of_estimands"] > 0)
    check("prereg template names W=6", "W=6" in f["prereg_template"])

    print("== E14: conditional divergence ==")
    gs = e14_grid_scan()
    check("paper point (0.85,0.10) does NOT diverge",
          gs["paper_point"]["same"] is True)
    check("grid has diverging cells", gs["n_differing_cells"] > 0)
    check("diverging cells are a minority",
          gs["n_differing_cells"] < gs["n_cells"])
    check("most diverging cells are at low rho (U branch inactive)",
          sum(c["rho"] <= 0.80 for c in gs["differing_cells"])
          >= 0.6 * gs["n_differing_cells"])

    print("== E15: dual-budget U_w ==")
    b = e15_dual_budget()
    a4, a8 = b["results"]["4096"], b["results"]["8192"]
    check("8192 budget has higher U baseline", b["U_gap_w1"] > 0)
    check("Eq.4 decisions differ across budgets",
          b["same_refresh_decision"] is False)
    check("8192 triggers at least as often as 4096",
          len(a8["eq4_fires"]) >= len(a4["eq4_fires"]))
    check("8192 retention is LOWER (counter-intuitive)",
          a8["min_retention"] < a4["min_retention"])
    check("report explicitly demands budget annotation",
          "预算" in b["verdict"])

    print("== E16: measurable half-life ==")
    h = e16_halflife_estimator()
    check("estimator recovers three windows somewhere",
          len(h["collapses_where_estimator_recovers_3"]) > 0)
    check("collapse=0.08 observed at window 3",
          next(r for r in h["rows"] if r["collapse_rate"] == 0.08)["observed"] == 3)
    c08 = next(r for r in h["rows"] if r["collapse_rate"] == 0.08)
    check("fitted prediction within 1 window of observation",
          abs(c08["post_peak"]["predicted_085_window"] - 3) < 1.0)
    check("lambda rises with collapse rate (early range)",
          all(h["rows"][i]["post_peak"]["lambda"]
              <= h["rows"][i + 1]["post_peak"]["lambda"] + 0.05
              for i in range(4)))
    check("fit rejects zero-variance input",
          "error" in _fit_half_life([0, 0, 0]))

    print("== full matrix + artifacts ==")
    d = run_all_v5(n_seeds=3)
    check("run_all_v5 returns five experiments",
          all(k in d for k in ("e12_power", "e13_fallback", "e14_divergence",
                               "e15_dual_budget", "e16_halflife_estimator")))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results", "v5")
    if os.path.isdir(out):
        for fn in ("figure_power.png", "figure_fallback.png",
                   "figure_divergence.png", "figure_dual_budget.png",
                   "figure_halflife_fit.png", "metrics_v5.json",
                   "summary_v5.md", "dashboard_v5.html",
                   "affiliation_page.png"):
            check(f"artifact exists: {fn}",
                  os.path.exists(os.path.join(out, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
