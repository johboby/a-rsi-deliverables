"""A-RSI 原型 v6 · 自检（python test_v6.py）"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER, validate_paper
from experiments_v6 import (
    ROUND7_FIRST_HAND as R7, _fire, _holm, _spearman,
    e17_fixed_schedule, e18_not_mastery, e19_termination_fork,
    e20_multiplicity, run_all_v6)
from experiments_v4 import DEFAULT_SEED

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== 第七轮一手事实 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("§6.1 quote present", "three-window schedule" in R7["sec6_1_quote"])
    check("§6.2 non-independent quote", "not independent replications" in R7["sec6_2_quote"])
    check("§6.3 fixed-schedule quote", "would replace both" in R7["sec6_3_quote"])
    check("Table 4 has 5 arms", len(R7["table4"]) == 5)
    check("Table 4 A-RSI S32 = 61.05", R7["table4"]["A-RSI"]["S32"] == 61.05)
    check("Table 4 No-Refresh S32 absent", R7["table4"]["No-Refresh"]["S32"] is None)
    check("Table 4 Continuous uses 3200 new tasks",
          R7["table4"]["Continuous"]["new"] == 3200)
    check("checker 15,780/16,000", R7["checker_specified"] == (15780, 16000))
    check("candidate checker 16,000/16,000", R7["candidate_checker"] == (16000, 16000))
    check("3,760 / 16,000 choice responses",
          R7["logged_choice_responses"] == (3760, 16000))
    check("pending fork status explicit", "pending" in R7["pending_fork"]["status"])
    check("pending fork eval tokens include 16384",
          16384 in R7["pending_fork"]["eval_tokens"])
    check("not-mastery quote present", "not mastery" in R7["not_mastery_quote"])
    check("difficulty permutation draws = 9999",
          R7["difficulty_calibration"]["permutation_draws"] == 9999)
    check("referring charts adjusted p = 0.3364",
          R7["difficulty_calibration"]["referring_charts_adjusted_p"] == 0.3364)
    check("S5 truncation 88.89%",
          abs(R7["difficulty_calibration"]["S5_truncation"] - 0.8889) < 1e-9)
    check("Eq.6 margin 0.6", R7["eq6_margin"] == 0.6)

    print("== E17 固定窗口对照 ==")
    seeds = [DEFAULT_SEED + i * 101 for i in range(4)]
    e = e17_fixed_schedule(seeds)
    check("four arms present", [a["arm"] for a in e["arms"]] ==
          ["A-RSI", "Fixed-2", "Fixed-3", "Fixed-4"])
    a = next(x for x in e["arms"] if x["arm"] == "A-RSI")
    f3 = next(x for x in e["arms"] if x["arm"] == "Fixed-3")
    check("A-RSI and Fixed-3 refresh identically at [3,6]",
          a["refresh_windows_first_seed"] == [3, 6] ==
          f3["refresh_windows_first_seed"])
    check("A-RSI − Fixed-3 diff is exactly zero",
          e["comparisons"][1]["mean_diff"] == 0.0)
    check("identical_to_fixed3 flagged",
          e["comparisons"][1]["identical_to_fixed3"] is True)
    check("all non-zero diffs inside §26 noise band",
          all(abs(c["mean_diff"]) < 0.17 for c in e["comparisons"]))
    check("Fixed-2 consumes 1200 new tasks",
          next(x for x in e["arms"] if x["arm"] == "Fixed-2")["mean_new_tasks"] == 1200)
    pr = e["paper_sec6_3_replay"]
    check("Qwen replay fires (83.98% retention)",
          pr["Qwen second replacement pool"]["arsi_fires"] is True)
    check("MiMo replay keeps (98.68% retention)",
          pr["MiMo second replacement pool"]["arsi_fires"] is False)
    check("fixed three-window would replace both",
          all(v["fixed_three_window_would_replace"] for v in pr.values()))
    check("decisions diverge across models",
          e["arsi_decisions_diverge_across_models"] is True)
    check("prereg template names Holm", "Holm" in e["prereg_template"])

    print("== E18 触发≠掌握 ==")
    x = e18_not_mastery()
    check("zero accuracy zero signal fires",
          x["cases"]["zero_accuracy_zero_signal"]["fired"] is True)
    check("signal collapse with declining accuracy fires",
          x["cases"]["signal_collapse_with_declining_accuracy"]["fired"] is True)
    check("mastered with intact signal does NOT fire",
          x["cases"]["mastered_signal_intact"]["fired"] is False)
    check("mastered but U collapsed still fires",
          x["cases"]["mastered_but_signal_collapsed"]["fired"] is True)
    check("acc branch alone fires below 80% accuracy",
          x["cases"]["acc_branch_only"]["fired"] is True
          and x["cases"]["acc_branch_only"]["acc_at_fire"] == 0.70)
    check("zero-acc fires in every grid cell",
          x["zero_acc_fires_below_80"] == x["n_cells"])
    check("collapse fires in every grid cell",
          x["collapse_fires"] == x["n_cells"])
    check("mastered-signal-intact keeps in every cell",
          x["mastered_signal_intact_keeps"] == x["n_cells"])
    check("acc-branch fires are eta-dependent (not all 36)",
          0 < x["acc_branch_only_fires"] < x["n_cells"])

    print("== E19 终止系数分叉 ==")
    f = e19_termination_fork()
    check("fork at window 4", f["fork_at_window"] == 4)
    check("three budgets 4096/8192/16384", f["budgets"] == [4096, 8192, 16384])
    check("A−B≡1 structural blind spot documented",
          "A − B" in f["structural_audit"]["finding"])
    check("retain U > remove U in every post-fork window",
          all(u > v for u, v in zip(
              f["forks"]["retain_lambda_stop"]["U_post_fork"],
              f["forks"]["remove_lambda_stop"]["U_post_fork"])))
    ds = list(f["paired_diff_gain"].values())
    check("all three budget diffs positive", all(v > 0 for v in ds))
    check("effect shrinks as budget grows",
          ds[0] > ds[1] > ds[2])
    check("required n rises as budget grows",
          list(f["n_needed_sigma052"].values())[0]
          < list(f["n_needed_sigma052"].values())[2])
    gains = f["forks"]["retain_lambda_stop"]["gains_by_budget"]
    check("gains now budget-sensitive (steps advanced)",
          len({gains["4096"], gains["8192"], gains["16384"]}) == 3)
    check("paper pending status quoted", "pending" in f["paper_pending"]["status"])

    print("== E20 多重比较 ==")
    m = e20_multiplicity()
    check("9999 permutation draws", m["permutation_draws"] == 9999)
    check("four axes", len(m["axes"]) == 4)
    rej = [a["holm_reject"] for a in m["axes"]]
    check("three axes pass Holm, one fails", sum(rej) == 3)
    check("referring charts is the failing axis",
          m["axes"][2]["holm_reject"] is False)
    check("referring charts p is in the 0.2–0.5 band (paper 0.3364)",
          0.20 < m["axes"][2]["holm_adjusted_p"] < 0.50)
    check("12 effects audited", len(m["effects"]) == 12)
    check("only main gain survives Holm",
          m["n_significant_after_holm"] == 1
          and m["effects"][0]["reject"] is True
          and all(not r["reject"] for r in m["effects"][1:]))
    check("Holm helper monotone",
          _holm([0.001, 0.02, 0.04, 0.9])["n_reject"] >= 1)
    check("spearman helper is -1 for perfect reverse order",
          abs(_spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-9)

    print("== full matrix + artifacts ==")
    d = run_all_v6(n_seeds=3)
    check("run_all_v6 returns four experiments",
          all(k in d for k in ("e17_fixed_schedule", "e18_not_mastery",
                               "e19_termination_fork", "e20_multiplicity")))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results", "v6")
    if os.path.isdir(out):
        for fn in ("figure_fixed_schedule.png", "figure_not_mastery.png",
                   "figure_termination_fork.png", "figure_multiplicity.png",
                   "figure_round7_evidence.png", "metrics_v6.json",
                   "summary_v6.md", "dashboard_v6.html"):
            check(f"artifact exists: {fn}",
                  os.path.exists(os.path.join(out, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
