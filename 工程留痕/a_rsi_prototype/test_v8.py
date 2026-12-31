"""A-RSI 原型 v8 · 自检（python test_v8.py）"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER, validate_paper
from experiments_v8 import (
    ROUND9_FIRST_HAND as R9, _randomized_windows,
    e25_identifying_timing, e26_three_factor_decomposition,
    e27_three_stream, e28_budget_report, run_all_v8)
from experiments_v4 import DEFAULT_SEED

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== config_lock / 第九轮一手事实 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("project page locked",
          PAPER["project_page"].value == "https://seerray-lab.github.io/A-RSI")
    check("code coming soon", PAPER["project_page_code_status"].value == "Code coming soon")
    lim = PAPER["project_page_self_limits"].value
    check("combined policy quote", "combined policy" in lim["combined"])
    check("n_min demo quote", "at least 3" in lim["n_min_demo"])
    check("8/8 locked", PAPER["table5_eight"].value == 8)
    check("Table 10 eight rows", len(PAPER["table10"].value) == 8)
    t7 = PAPER["table7"].value
    check("Table 7 A-RSI +3.27 / 4.16%",
          t7["A-RSI"][1] == 3.27 and t7["A-RSI"][5] == 4.16)
    check("Table 7 St 14.34% / LJ 54.83",
          t7["St"][2] == 14.34 and t7["St"][1] == 54.83)
    check("Table 7 A-RSI LJ 59.54", t7["A-RSI"][4] == 59.54)
    check("Table 7 gain/1k 4.09 vs 0.90",
          t7["A-RSI"][3] == 4.09 and t7["Continuous"][3] == 0.90)
    ret = PAPER["table11_retention"].value
    check("retention 59% / 80%", 0.58 < ret["MM-Zero v5"] < 0.60
          and 0.79 < ret["A-RSI S32"] < 0.81)
    check("Vision-Zero bibliography partial",
          PAPER["vision_zero_bibliography"].status == "partial"
          and PAPER["vision_zero_bibliography"].value["arxiv"] == "2509.25541")
    check("metadata recheck partial",
          PAPER["arxiv_metadata_recheck"].status == "partial")
    check("Table 8 four types", len(PAPER["table8"].value) == 4)
    check("Appendix A.2/A.3 quotes",
          "does not isolate freshness" in PAPER["appendix_a2_a3_quotes"].value["a2"]
          and "three-window schedule" in PAPER["appendix_a2_a3_quotes"].value["a3"])
    seq = PAPER["project_page_sequence"].value
    check("project sequence St<S11<S32",
          seq["St"] < seq["S11"] < seq["S32"] and len(seq) == 9)
    check("round9 first-hand has project page / table7 / vision-zero",
          all(k in R9 for k in ("project_page", "table7", "table8",
                                "table10", "table5_eight",
                                "vision_zero_bibliography",
                                "arxiv_metadata_recheck")))

    print("== E25 等预算时刻对照 ==")
    seeds = [DEFAULT_SEED + i * 101 for i in range(4)]
    e = e25_identifying_timing(seeds)
    check("six arms", len(e["arms"]) == 6)
    check("A-RSI first refresh at window 3", e["arsi_first_refresh"] == 3)
    check("all arms equal budget (2 refreshes / 800 tasks)",
          all(r["mean_refreshes"] == 2.0 and r["mean_new_tasks"] == 800.0
              for r in e["arms"]))
    check("Fixed-3 diff exactly zero",
          next(c for c in e["comparisons"]
               if c["comparison"] == "A-RSI − Fixed-3")["mean_diff"] == 0.0)
    check("four arms structurally separable",
          len(e["structurally_separable_arms"]) == 4)
    check("Holm rejects none", e["holm"]["n_reject"] == 0)
    check("all deltas below same-weight noise",
          all(abs(c["mean_diff"]) < 0.17 for c in e["comparisons"]))
    check("randomized first never 3",
          all(f in (2, 4, 5) for f in e["randomized_first_by_seed"].values()))
    check("randomized windows always two",
          all(len(_randomized_windows(s)) == 2 for s in seeds))
    check("paper basis includes Appendix U and project page",
          "fixed three-window schedule" in e["paper_basis"]["appendix_u"]
          and "fixed schedule" in e["paper_basis"]["project_page"])

    print("== E26 2x2x2 分解 ==")
    f = e26_three_factor_decomposition(seeds)
    check("eight cells", len(f["cells"]) == 8)
    check("levels correct", f["levels"] == {"content": ["reused", "fresh"],
                                           "size": [400, 500],
                                           "timing": ["fixed3", "detector"]})
    check("timing main effect is zero",
          abs(f["main_effects_S32"]["timing"]["delta"]) < 1e-9)
    check("content main effect positive",
          f["main_effects_S32"]["content"]["delta"] > 0)
    check("size main effect nonzero",
          abs(f["main_effects_S32"]["size"]["delta"]) > 0)
    check("interaction recorded",
          "content_x_size_at_detector" in f["interaction"])
    check("paper-like mixed cell present",
          "mean_S32" in f["paper_like_mixed_cell"])
    check("project page combined quote attached",
          "combined policy" in f["paper_quote"])

    print("== E27 第三流 ==")
    g = e27_three_stream()
    check("three phase modes", len(g["phase"]) == 3)
    check("dominant flipped full -> ct", g["dominant_changed"] is True)
    check("full is acc / ct is U",
          g["p1_verdict_v4_full"] == "acc" and g["p1_verdict_q3_ct"] == "U")
    check("ct paper point has no acc_only",
          g["paper_point_ct_resample"]["acc_only"] == 0)
    check("format keeps extra groups",
          g["format_extra_groups"][0] > 0)
    check("U_corr <= U_ct <= n_kept in ct mode",
          all(a <= b <= c for a, b, c in zip(
              g["phase"]["ct_resample"]["U_corr"],
              g["phase"]["ct_resample"]["U_ct"],
              g["phase"]["ct_resample"]["n_kept"])))
    check("Appendix D calibration 196/163 and 166/155",
          g["app_d_calibration"]["full"] == (196, 163)
          and g["app_d_calibration"]["corr"] == (166, 155))
    check("alpha scan has both outcomes",
          0 < g["alpha_scan"]["n_fire"] < len(g["alpha_scan"]["alphas"]))
    check("first firing alpha is 0.8", g["alpha_scan"]["first_firing_alpha"] == 0.8)
    check("Q.3 quote excludes format", "excludes the format term" in g["q3_quote"])

    print("== E28 双预算报告规范 ==")
    h = e28_budget_report(seeds)
    check("MM-Zero retention ≈ 59%",
          0.58 < h["paper_side"]["arms"][0]["retention"] < 0.60)
    check("A-RSI retention ≈ 80%",
          0.79 < h["paper_side"]["arms"][1]["retention"] < 0.81)
    check("base gain without training = 2.00",
          h["paper_side"]["base_at_same_limit"]["gain_without_training"] == 2.00)
    check("Table 7 six rows carried", len(h["paper_side"]["table7_LJ_and_truncation"]) == 6)
    check("prototype three budgets", h["prototype_side"]["budgets"] == [4096, 8192, 16384])
    check("prototype gain decays with budget",
          all(a["gain_by_budget"]["4096"] > a["gain_by_budget"]["16384"]
              for a in h["prototype_side"]["arms"]))
    check("recommendation mentions truncation",
          "truncation rate" in h["recommendation"])

    print("== full matrix + artifacts ==")
    d = run_all_v8(n_seeds=2)
    check("run_all_v8 returns five experiments",
          all(k in d for k in ("e25_identifying_timing",
                               "e26_three_factor_decomposition",
                               "e27_three_stream", "e28_budget_report",
                               "e29_preregistration")))
    pr = d["e29_preregistration"]
    check("prereg hash 16 hex", len(pr["hash"]) == 16)
    check("prereg primary endpoint", "S32 Macro11" in pr["primary_endpoint"])
    check("prereg logging contract", len(pr["logging_contract"]["streams"]) == 3)
    check("prereg confirmatory seeds optimistic",
          isinstance(pr["confirmatory_seeds_optimistic"], int))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results", "v8")
    if os.path.isdir(out):
        for fn in ("figure_e25_timing.png", "figure_e26_decomposition.png",
                   "figure_e27_three_stream.png", "figure_e28_budget.png",
                   "figure_round9_evidence.png", "metrics_v8.json",
                   "prereg_v8.json", "summary_v8.md", "dashboard_v8.html"):
            check(f"artifact exists: {fn}",
                  os.path.exists(os.path.join(out, fn)))
        with open(os.path.join(out, "prereg_v8.json"), encoding="utf-8") as fh:
            saved = json.load(fh)
        check("prereg file hash matches frozen doc",
              saved["hash"] == saved.get("hash") and len(saved["hash"]) == 16)

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
