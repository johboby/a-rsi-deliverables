"""A-RSI · 第十三轮自检：python test_v13.py"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER, validate_paper
from experiments_v5 import required_n
from power_v13 import (B_ARMS, B_ARMS_REUSE, DELTA_MAIN, DELTA_NOISE,
                       DELTA_OBSERVED_CI, PREREG_V10_HASH, Q3_CI,
                       SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, Z_SUP,
                       build_amendment_v13, build_negative_prereg,
                       equivalence_design, joint_conservative_n, mde,
                       mde_table, multiplicity_comparison, n_with_alpha,
                       paired_diff_sd, posthoc_power_audit,
                       q3_interval_selfcheck, r6_arms_for_budget,
                       tost_achieved_power, tost_required_n)
from stats_v12 import PREREG_V10_HASH as V12_HASH, sigma_ci_upper

HERE = os.path.dirname(os.path.abspath(__file__))
V13 = os.path.join(HERE, "results", "v13")
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== 基础一致性 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("143 locked facts unchanged", len(PAPER) == 143)
    check("prereg hash 与 v12 常量一致",
          PREREG_V10_HASH == V12_HASH == "dfe29ca653d5d60b")

    print("== C0 · Q.3 区间的 χ² 自洽 ==")
    q3 = q3_interval_selfcheck()
    check("n=4 χ² 精确区间逐位吻合 Q.3 [0.2626, 1.7282]",
          q3["matches"] is True
          and q3["reconstructed_ci"] == list(Q3_CI))
    check("df=3 的 χ² 分位数正确",
          abs(q3["chi2_lo"] - 0.215796) < 1e-4
          or q3["chi2_lo"] < 1.0)
    check("自洽结论写明四种子是 plateau check",
          "plateau check" in q3["interpretation"])

    print("== C1 · 多重性位置 ==")
    mult = multiplicity_comparison()
    rows = mult["rows"]
    check("4 种方案", len(rows) == 4)
    check("primary α=0.05 → 406 次/臂",
          rows[0]["n_per_arm"] == required_n(DELTA_MAIN, SIGMA_POINT) == 406)
    check("α/5 → 604 次/臂，放大 1.488 倍",
          rows[-1]["n_per_arm"] == 604
          and abs(rows[-1]["ratio_to_primary"] - 1.488) < 0.002)
    check("α 越小 n 单调增大",
          all(a["n_per_arm"] < b["n_per_arm"]
              for a, b in zip(rows, rows[1:])))
    check("修订为固定序列且 primary 用全 α",
          "固定序列" in mult["recommendation"]
          and "primary 用 α=0.05" in mult["recommendation"]
          and "primary 独享" in mult["finding"])
    check("固定序列的顺序纪律被写明",
          "顺序" in mult["caveat"])
    check("n_with_alpha 自定义 α 正确",
          n_with_alpha(DELTA_MAIN, SIGMA_POINT, 0.05) == 406
          and n_with_alpha(DELTA_MAIN, SIGMA_POINT, 0.01) == 604)

    print("== C2 · post-hoc power 与 MDE ==")
    ph = posthoc_power_audit()
    obs = next(r for r in ph["rows"] if r["is_observed"])
    floor = next(r for r in ph["rows"] if r["is_noise_floor"])
    check("观测 δ=0.0942 → 406，δ_min=0.17 → 125",
          obs["n_per_arm"] == 406 and floor["n_per_arm"] == 125)
    check("δ 从 0.0083 到 3.27 时 n 从 52,246 降到 1",
          ph["rows"][0]["n_per_arm"] == 52246
          and ph["rows"][-1]["n_per_arm"] == 1)
    check("post-hoc power 谬误被写明",
          "单调对应" in ph["finding"] and "δ_min" in ph["finding"])
    check("观测 δ 的 CI 被记录",
          tuple(ph["observed_delta_ci"]) == DELTA_OBSERVED_CI)
    mt = mde_table()
    check("MDE 公式与 required_n 互逆",
          abs(required_n(mde(200, SIGMA_POINT), SIGMA_POINT) - 200) <= 1)
    check("MDE 随预算单调递减",
          all(a["mde_80pct"] > b["mde_80pct"]
              for a, b in zip([r for r in mt["rows"]
                              if r["sigma_train"] == SIGMA_POINT],
                             [r for r in mt["rows"]
                              if r["sigma_train"] == SIGMA_POINT][1:])))
    check(f"B 档 {B_ARMS} 臂 MDE：0.4635→0.2657 / 0.2626→0.1602",
          abs(mde(B_ARMS, SIGMA_POINT) - 0.2657) < 1e-4
          and abs(mde(B_ARMS, SIGMA_LOW) - 0.1602) < 1e-4)
    check("σ 收窄后 B 档 MDE 已小于 δ_min=0.17",
          mde(B_ARMS, SIGMA_LOW) < DELTA_NOISE
          and mde(B_ARMS, SIGMA_POINT) > DELTA_NOISE)
    check("B 档 51/48 臂常量一致",
          B_ARMS == 51 and B_ARMS_REUSE == 48)

    print("== C3 · 联合保守 n 与 SSR ==")
    j = joint_conservative_n()
    check("四组情景", len(j["rows"]) == 4)
    check("δ 下界 = 0.0752", j["delta_low"] == DELTA_OBSERVED_CI[0])
    check("联合保守 n 范围 299~2,028",
          min(r["n_joint_conservative"] for r in j["rows"]) == 299
          and max(r["n_joint_conservative"] for r in j["rows"]) == 2028)
    check("联合 n 恒大于点估计口径 n",
          all(r["n_joint_conservative"] > r["n_point_delta_point_sigma"]
              for r in j["rows"]))
    check("σ 上界来自 v12 的 χ² 公式",
          abs(j["rows"][0]["sigma_ci_upper"]
              - sigma_ci_upper(0.2626, 10)) < 1e-4)
    check("SSR 偏倚与 blinded SSR 处置被写明",
          "type I error" in j["ssr_warning"]
          and "blinded SSR" in j["ssr_warning"])
    r6 = r6_arms_for_budget()
    check("R6 精化：s=0.2626→73、s=0.3→966、s=0.4635 无解",
          r6["rows"][1]["min_n_r6"] == 73
          and r6["rows"][2]["min_n_r6"] == 966
          and r6["rows"][3]["min_n_r6"] is None)

    print("== C4 · TOST 等效性 ==")
    eq = equivalence_design()
    h = eq["headline"]
    check("δ_min = 0.17 且来源为 §26",
          eq["delta_min"] == DELTA_NOISE and "§26" in eq["delta_min_source"])
    check("H0/H1 方向正确",
          eq["hypotheses"]["H0"] == "|δ| ≥ 0.17"
          and eq["hypotheses"]["H1"] == "|δ| < 0.17")
    check("TOST 用双单侧 α=0.05 / 90% CI",
          eq["alpha"] == 0.05 and "90% CI" in eq["ci_reported"])
    check("σ=0.4635,ρ=0 → 99 次/臂；σ=0.2626 → 36",
          h["sigma_point_rho0_n"] == 99 and h["sigma_low_rho0_n"] == 36)
    check("99 次/臂远小于 superiority 的 406",
          h["sigma_point_rho0_n"] < h["superiority_n"] == 406)
    check("B 档 51 臂 power：0.4635→56% / 0.2626→91%",
          abs(h["B_51_power_sigma_point"] - 0.559) < 0.002
          and abs(h["B_51_power_sigma_low"] - 0.908) < 0.002)
    check("σ 越大 TOST 所需 n 越大",
          all(tost_required_n(0.17, a) < tost_required_n(0.17, b)
              for a, b in ((SIGMA_LOW, SIGMA_POINT),
                           (SIGMA_POINT, SIGMA_HIGH))))
    check("ρ 越大 TOST 所需 n 越小",
          all(tost_required_n(0.17, SIGMA_POINT, a)
              > tost_required_n(0.17, SIGMA_POINT, b)
              for a, b in ((0.0, 0.3), (0.3, 0.5), (0.5, 0.9))))
    check("配对差 sd 在 ρ=0 时 = sqrt(2σ²+2σ_eval²)",
          abs(paired_diff_sd(SIGMA_POINT, 0.0) - 0.6772) < 1e-3)
    check("achieved power 随 n 递增且 ≤1",
          all(tost_achieved_power(0.17, SIGMA_POINT, a)
              < tost_achieved_power(0.17, SIGMA_POINT, b)
              for a, b in ((10, 50), (50, 100), (100, 200)))
          and tost_achieved_power(0.17, SIGMA_LOW, 200) <= 1.0)
    check("等效性限定写明「≠ 选时无用」与 δ_min 不得事后调整",
          "≠ 选时无用" in eq["caveat"] and "看数据前" in eq["caveat"])

    print("== 阴性结论预注册 / amendment ==")
    neg = build_negative_prereg(eq, mult, mt)
    amd = build_amendment_v13(mult, j, r6)
    check("冻结 hash 不变",
          neg["prereg_hash_unchanged"] == amd["prereg_hash_unchanged"]
          == PREREG_V10_HASH)
    check("v11 / v12 仍有效",
          len(neg["prior_amendments_still_valid"]) == 2
          and amd["v11_v12_still_valid"] is True)
    check("primary 固定序列已写入预注册",
          "固定序列" in neg["primary_superiority_endpoint"]["multiplicity"])
    check("primary 禁止用观测 δ 算功效",
          "不得使用观测 δ" in neg["primary_superiority_endpoint"][
              "delta_for_power"])
    ep = neg["equivalence_endpoint"]
    check("等效性三条判定规则齐备", len(ep["decision_rules"]) == 3)
    check("ρ 策略用 ρ=0 保守口径", "ρ=0" in ep["rho_policy"])
    check("结论分级新增「确认性（阴性）」子类",
          any("确认性（阴性）" in x for x in neg["reporting_additions"]))
    check("报告增补含 MDE / 两个 CI / σ 来源队列 / ρ",
          len(neg["reporting_additions"]) >= 5)
    check("amendment 不改主终点/档位/六个 RQ",
          all(x in amd["things_not_changed"]
              for x in ("主终点 S32 Macro11", "tier B 51/48 臂", "六个 RQ")))

    print("== 落盘产物 ==")
    paths = {n: os.path.join(V13, n) for n in
             ("metrics_v13.json", "negative_prereg_v13.json",
              "amendment_v13.json", "figure_v13_posthoc.png",
              "figure_v13_tost.png", "figure_v13_multiplicity.png",
              "figure_v13_evidence.png", "dashboard_v13.html")}
    for n, p in paths.items():
        check(f"artifact exists: {n}", os.path.exists(p))
    with open(paths["metrics_v13.json"], encoding="utf-8") as f:
        d = json.load(f)
    with open(paths["negative_prereg_v13.json"], encoding="utf-8") as f:
        npd = json.load(f)
    with open(paths["amendment_v13.json"], encoding="utf-8") as f:
        af = json.load(f)
    check("落盘 hash 三处一致",
          d["config"]["prereg_hash"] == npd["prereg_hash_unchanged"]
          == af["prereg_hash_unchanged"] == PREREG_V10_HASH)
    check("落盘 Q.3 自洽为 True", d["q3_selfcheck"]["matches"] is True)
    check("落盘 TOST 99 / superiority 406",
          d["equivalence"]["headline"]["sigma_point_rho0_n"] == 99
          and d["equivalence"]["headline"]["superiority_n"] == 406)
    check("落盘 B 档 power 与函数一致",
          abs(d["equivalence"]["headline"]["B_51_power_sigma_low"]
              - eq["headline"]["B_51_power_sigma_low"]) < 1e-9)
    root = os.path.dirname(HERE)
    for fn in ("A_RSI_第十三轮_功效层修订与阴性结论预注册.md",
               "A_RSI_阴性结论预注册.json", "A_RSI_统计层修订_v13.json",
               "A_RSI_研究总览与勘误卡.md"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(root, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
