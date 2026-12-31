"""A-RSI · 第十六轮自检：python test_v16.py"""
from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audit_v16 import (ABS_CLAIMS, DELTA_MIN, PRIOR_TAUS, SD_DIFF,
                       SYSTEM_CONTRACT_CHECKS, alpha_allocation_options,
                       delta_ci_audit, exclusivity_boundary,
                       joint_rejection_mc, load_v8_primary,
                       prior_transfer_audit, rejection_regions)
from config_lock import PAPER, validate_paper
from protocol_v16 import (PREFLIGHT_CHECKS_V16, config_v15_historical,
                          config_v16, preflight_check_v16)
from stats_v12 import PREREG_V10_HASH, SIGMA_POINT

HERE = os.path.dirname(os.path.abspath(__file__))
V16 = os.path.join(HERE, "results", "v16")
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

    print("== G1 · δ 的 CI 一手溯源 ==")
    c = load_v8_primary()
    ci = delta_ci_audit()
    check("v8 一手 CI = [0.0835, 0.105]",
          c["ci95"] == [0.0835, 0.105]
          and ci["first_hand"]["ci95"] == [0.0835, 0.105])
    check("v8 一手 mean_diff=0.0942 / n_pairs=8 / win_rate=1.0",
          c["mean_diff"] == 0.0942 and c["n_pairs"] == 8
          and c["win_rate"] == 1.0 and c["p_holm"] == 1.0)
    check("一手标注 noise_level=below_same_weight_eval_noise",
          c["noise_level"] == "below_same_weight_eval_noise")
    check("误用 CI = [0.0752, 0.1130]，宽 1.7581 倍",
          ci["wrong_ci_used_since_v13"] == [0.0752, 0.1130]
          and abs(ci["width_ratio"] - 1.7581) < 1e-3)
    check("一手 se=0.004546 / sd_paired=0.012859",
          abs(ci["derived"]["se_v8"] - 0.004546) < 1e-5
          and abs(ci["derived"]["sd_paired_v8"] - 0.012859) < 1e-5)
    check("传播链覆盖 v13/v14/v15 三份协议与报告",
          len(ci["propagated_into"]) >= 6
          and any("v13" in x for x in ci["propagated_into"])
          and any("v15" in x for x in ci["propagated_into"]))
    check("反证来自 A_RSI_后续研究计划.md:99",
          "0.0835, 0.105" in ci["cross_check"])
    check("修正后四组联合保守 n 均收窄约 19%",
          all(18 <= r["reduction_pct"] <= 20 for r in ci["joint_n_rows"]))
    check("679→550 / 299→243 / 2028→1645 / 735→596",
          [(r["n_with_wrong_ci_lower"], r["n_with_first_hand_ci_lower"])
           for r in ci["joint_n_rows"]]
          == [(679, 550), (299, 243), (2028, 1645), (735, 596)])
    check("声明该 CI 属原型层、不可当真实栈先验",
          "原型层" in ci["note"])

    print("== G2 · 互斥性临界样本量 ==")
    e = exclusivity_boundary()
    check("z₁=1.644854 / z₂=1.959964 / 和=3.604818",
          abs(e["z_one_sided"] - 1.644854) < 1e-5
          and abs(e["z_two_sided"] - 1.959964) < 1e-5
          and abs(e["sum"] - 3.604818) < 1e-5)
    check("se_crit=0.047159 / n_crit=206.19 / 首个重叠 n=207",
          abs(e["se_critical"] - 0.047159) < 1e-5
          and abs(e["n_critical"] - 206.19) < 0.02
          and e["n_first_overlap"] == 207)
    check("推导写明两个拒绝域不等式",
          "z_{1−α}+z_{1−α/2}" in e["derivation"]
          and "3.604818" in e["derivation"])
    check("n=136/200/206 互斥，n=207/250/400/692 重叠",
          [r["mutually_exclusive"] for r in e["rows"]]
          == [True, True, True, True, False, False, False, False])
    check("n=200 的重叠宽度为 0，n=400 为 0.0959",
          e["rows"][3]["overlap_width"] == 0.0
          and abs(next(r["overlap_width"] for r in e["rows"]
                       if r["n"] == 400) - 0.09589) < 1e-3)
    check("rejection_regions 在 n=400 给出重叠区间 (0.06636, 0.11431)",
          (lambda r: abs(r["sup_lower"] - 0.06636) < 1e-4
           and abs(r["tost_upper"] - 0.11431) < 1e-4
           and r["mutually_exclusive"] is False)(
               rejection_regions(SD_DIFF / math.sqrt(400))))
    check("结论写明 v14 只在小样本成立、v15 单点外推",
          "只在 n <" in e["finding"] and "单点验证即外推" in e["finding"])

    mc = joint_rejection_mc()
    h = mc["headline"]
    check("MC 400,000 次、固定 seed 20261211",
          mc["n_sim"] == 400000 and mc["seed"] == 20261211)
    check("n=136 both=0；n=400 both=0.5194；n=692 both=0.8581",
          h["n_136_both"] == 0.0
          and abs(h["n_400_both"] - 0.5194) < 0.002
          and abs(h["n_692_both"] - 0.8581) < 0.002)
    check("n=207 首次出现非零 both",
          next(r["p_both"] for r in mc["rows"] if r["n"] == 207) > 0
          and all(r["p_both"] == 0.0 for r in mc["rows"]
                  if r["n"] < 207))
    check("不确定分支随 n 增大趋零",
          all(a["p_indeterminate"] >= b["p_indeterminate"]
              for a, b in zip(mc["rows"], mc["rows"][1:])))
    check("每 n 的四分支概率之和 ≈1",
          all(abs(r["p_both"] + r["p_eq_only"] + r["p_sup_only"]
                  + r["p_indeterminate"] - 1.0) < 0.002
              for r in mc["rows"]))

    a = alpha_allocation_options()
    check("两种 α 方案：现状 n_eq=136 / 分割 n_eq=167",
          [r["n_equivalence"] for r in a["rows"]] == [136, 167])
    check("分割方案新临界 n=280.1",
          abs(a["rows"][1]["n_critical"] - 280.1) < 0.2)
    check("判定规则扩到 4 条，含「小但显著」",
          len(a["decision_rules_v16"]) == 4
          and any("小但显著" in x for x in a["decision_rules_v16"]))
    check("档位 >206 必须声明 α 方案",
          "206" in a["mandate"] and "pre-flight" in a["mandate"])

    print("== G3 · 先验可迁移性与信息增益 ==")
    p = prior_transfer_audit()
    check("v8 sd=0.012859 / 真实栈 sd=0.677174 / 差 52.7 倍",
          abs(p["sd_paired_v8"] - 0.012859) < 1e-5
          and abs(p["sd_diff_real_stack"] - 0.677174) < 1e-5
          and p["ratio"] == 52.7)
    check("n=200 实验 se 是 v8 se 的 10.5 倍",
          abs(p["se_ratio_n200"] - 10.5) < 0.1)
    check("收缩公式 τ²/(τ²+se²)", "τ²/(τ²+se²)" in p["shrinkage_formula"])
    r200 = next(r for r in p["rows"] if r["n"] == 200)
    check("n=200：窄先验收缩 0.89% / v8 sd 6.7% / 匹配先验 52.2%",
          r200["v8_se_narrow"] == 0.0089
          and r200["v8_sd_paired"] == 0.0673
          and r200["experiment_se_scale"] == 0.5216)
    check("窄先验收缩 <1%，匹配先验约 50%",
          r200["v8_se_narrow"] < 0.01
          and 0.48 < r200["experiment_se_scale"] < 0.56)
    check("收缩随 n 单调增（所有先验）",
          all(all(a[k] <= b[k] for k in PRIOR_TAUS)
              for a, b in zip(p["rows"], p["rows"][1:])))
    check("窄先验下先验已认定 P(|δ|<Δ)=1.0",
          p["prior_belief_equivalence"]["v8_se_narrow"] == 1.0)
    check("给出 τ/se 三档判据",
          "≪1" in p["criterion"] and "≈1" in p["criterion"]
          and "R6" in p["criterion"])

    print("== G4 · abs 页一手契约对齐 ==")
    from audit_v16 import abs_contract_alignment
    ct = abs_contract_alignment()
    check("7 条一手声明，仅 1 条完整覆盖，6 条缺口",
          ct["n_claims"] == 7 and ct["n_fully_covered"] == 1
          and ct["n_gaps"] == 6)
    check("A7（800 新题 / 57.77→61.05）是唯一完整覆盖项",
          next(x for x in ABS_CLAIMS if x["id"] == "A7")["covered"] is True)
    check("A4 为部分覆盖（P1 原型层）",
          next(x for x in ABS_CLAIMS if x["id"] == "A4")["covered"]
          == "partial")
    check("新增 6 项系统契约 C1–C6",
          len(ct["new_checks"]) == 6
          and [x["id"] for x in SYSTEM_CONTRACT_CHECKS]
          == ["C1", "C2", "C3", "C4", "C5", "C6"])
    check("C2 明确刷新日志隔离 val/test",
          any("val/test" in x["label"] or "validation/test" in x["label"]
              for x in SYSTEM_CONTRACT_CHECKS))
    check("边界声明：验收 ≠ 承认主增益",
          "不等于承认主增益" in ct["note"])

    print("== G5 · pre-flight 16 条与协议 v16 ==")
    check("16 条检查，编号唯一",
          len(PREFLIGHT_CHECKS_V16) == 16
          and len({x["id"] for x in PREFLIGHT_CHECKS_V16}) == 16)
    check("P13–P16 四个新编号齐备",
          all(x in {c["id"] for c in PREFLIGHT_CHECKS_V16}
              for x in ("P13", "P14", "P15", "P16")))
    v15 = preflight_check_v16(config_v15_historical())
    v16 = preflight_check_v16(config_v16())
    check("v15 配置 noncompliant 且命中 P13/P14/P15/P16",
          v15["status"] == "noncompliant"
          and {x["id"] for x in v15["violations"]}
          == {"P13", "P14", "P15", "P16"})
    check("v15 的 12 条基础检查仍全部通过",
          v15["v15_base_status"] == "compliant")
    check("v16 配置 compliant 且 16/16 通过",
          v16["status"] == "compliant" and len(v16["passed"]) == 16)
    check("v8 原型先验触发 non_transferable_prior 警告",
          any(w["kind"] == "non_transferable_prior" for w in
              preflight_check_v16({**config_v16(),
                                  "prior_dgp": "v8_prototype_only"})["warnings"]))
    bad = dict(config_v16()); bad["exclusivity_policy"] = "none"
    check("未声明 α 方案被 P14 拦截",
          any(x["id"] == "P14" for x in
              preflight_check_v16(bad)["violations"]))
    bad2 = dict(config_v16()); bad2["system_contract"] = {"C1": True}
    check("系统契约缺项被 P16 拦截",
          any(x["id"] == "P16" for x in
              preflight_check_v16(bad2)["violations"]))

    paths = {n: os.path.join(V16, n) for n in
             ("metrics_v16.json", "amendment_v16.json",
              "protocol_v16.json", "figure_v16_provenance.png",
              "figure_v16_exclusivity.png", "figure_v16_contract.png",
              "figure_v16_evidence.png", "dashboard_v16.html")}
    for n, pth in paths.items():
        check(f"artifact exists: {n}", os.path.exists(pth))
    d = json.load(open(paths["metrics_v16.json"], encoding="utf-8"))
    af = json.load(open(paths["amendment_v16.json"], encoding="utf-8"))
    pf = json.load(open(paths["protocol_v16.json"], encoding="utf-8"))
    root_p = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    # v17 起根目录协议已升级；本断言只验证「v16 的同步机制生效过」。
    check("根目录协议已由 v16 同步机制更新（v17 及后续亦通过）",
          os.path.exists(root_p)
          and json.load(open(root_p, encoding="utf-8"))["version"]
          in tuple("v%d" % i for i in range(16, 40)))
    check("三处 hash 一致",
          d["config"]["prereg_hash"] == af["prereg_hash_unchanged"]
          == pf["prereg_hash_unchanged"] == PREREG_V10_HASH)
    check("协议 δ CI 已改为 v8 一手 [0.0835,0.105]",
          pf["design"]["delta_observed_ci"] == [0.0835, 0.105])
    check("协议判定规则 4 条、第四分支已登记",
          len(pf["endpoints"]["equivalence"]["decision_rules"]) == 4
          and pf["endpoints"]["equivalence"]["fourth_branch"]
          == "确认性（小但显著）")
    check("协议 16 preflight / 20 lint / 6 契约项",
          pf["preflight_check_count"] == 16
          and pf["reporting_checklist_count"] == 20
          and len(pf["system_contract"]["checks"]) == 6)
    check("协议待拍板五项（含先验 DGP 与 α 方案）",
          len(pf["still_pending_decisions"]) == 5
          and any("先验" in x for x in pf["still_pending_decisions"]))
    check("作废/修正清单覆盖 G1–G4",
          set(af["corrections"].keys())
          == {"G1_delta_ci", "G2_exclusivity", "G3_prior", "G4_contract"})
    check("既往 5 份 amendment 仍有效",
          len(af["prior_amendments_still_valid"]) == 5)
    for fn in ("A_RSI_第十六轮_一手溯源互斥边界与契约对齐.md",
               "A_RSI_一手溯源与互斥边界修订.json",
               "A_RSI_统一执行协议.json", "A_RSI_研究总览与勘误卡.md"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(ROOT, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
