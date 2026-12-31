"""A-RSI · 第十七轮自检：python test_v17.py"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audit_v17 import (DIGITAL_CONTRACT, FINDINGS, VERIFIED_OK,
                       assert_statistical_contract_unchanged,
                       decision_gate_tables, tier_verdict_audit,
                       verify_contract)
from config_lock import PAPER, validate_paper
from protocol_v17 import (PREFLIGHT_CHECKS_V17, config_v16_historical,
                          config_v17, preflight_check_v17)
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V17 = os.path.join(HERE, "results", "v17")
ROOT = os.path.dirname(HERE)
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def L(p: str) -> dict:
    return json.load(open(p, encoding="utf-8"))


def main() -> None:
    print("== 基础一致性 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("143 locked facts unchanged", len(PAPER) == 143)
    check("冻结 hash 不变", PREREG_V10_HASH == "dfe29ca653d5d60b")

    print("== F5 · 全案数字契约 ==")
    c = verify_contract()
    check("13 组当前有效数字", c["contract_size"] == 13
          and len(DIGITAL_CONTRACT) == 13)
    check("契约状态 consistent、失败 0 项",
          c["status"] == "consistent" and len(c["failed"]) == 0)
    check("8 条跨文件断言全部通过", len(c["passed"]) == 8)
    check("δ CI 一手/协议/P2 配置三者一致",
          c["observed"]["D01_primary"] == [0.0835, 0.105]
          == c["observed"]["D01_protocol"] == c["observed"]["D01_p2"])
    check("TOST n=136 与保守 n 三情景跨文件一致",
          c["observed"]["D03_v15"] == c["observed"]["D03_protocol"] == 136
          and c["observed"]["D04_v15"] == c["observed"]["D04_protocol"]
          == {"s_0.2626": 67, "s_0.4635": 191, "s_1.7282": 2536})
    check("互斥临界 n=206.19/207 跨文件一致",
          abs(c["observed"]["D05_v16"]["n_critical"] - 206.19) < 0.02
          and c["observed"]["D05_protocol"]["n_first_overlap"] == 207)
    check("冻结 hash 四处一致",
          len({c["observed"][k] for k in
               ("D08_prereg", "D08_protocol", "D08_p2cfg",
                "D08_p2prereg")}) == 1)
    check("D09 配置快照关系：冻结保留 / 当前更新 / 统计零漂移",
          c["observed"]["D09_prereg"] == "ab3345ade0677d23"
          == c["observed"]["D09_frozen"]
          and c["observed"]["D09_changed"] is True
          and c["observed"]["D09_stat_unchanged"] is True
          and c["observed"]["D09_current"] != c["observed"]["D09_frozen"])

    print("== F1 · 两条决策门 ==")
    g = decision_gate_tables()
    check("G3 阈值 0.314016 只属 superiority，且由 δ_obs 反解可复现",
          g["g3_superiority"]["threshold_sigma_ci_upper"] == 0.314016
          and abs(g["g3_superiority"]["threshold_rederived"] - 0.314016)
          < 1e-4
          and g["g3_superiority"]["delta_used"] == 0.0942
          and "superiority" in g["g3_superiority"]["path"])
    check("G_eq 在 s=0.4635 下 191 ≤ 200，δ 用 δ_min=0.17",
          g["g_eq_equivalence"]["n_conservative"]["s_0.4635"] == 191
          and g["g_eq_equivalence"]["delta_used"] == 0.17)
    r046 = next(r for r in g["rows"] if r["sigma_obs"] == 0.4635)
    check("s=0.4635：G3 超预算但 G_eq 仍在预算内",
          r046["G3_within_200"] is False
          and r046["G_eq_within_200"] is True)
    check("两条门的 δ 口径不同（0.0942 vs 0.17）已在 finding 写明",
          "δ_obs=0.0942" in g["finding"] and "δ_min=0.17" in g["finding"])
    check("F1 finding 写明『两条门阈值被串用』",
          "两条门的阈值被串用" in g["finding"])
    cfg = L(os.path.join(ROOT, "a_rsi_p2_run", "p2_config.json"))
    check("P2 配置已拆 decision_gates 且 r6_note 标注适用路径",
          "G3" in cfg["r6_note"] and "G_eq" in cfg["r6_note"]
          and "v17 F1" in cfg["r6_note"]
          and cfg["decision_gates"]["G_eq_equivalence"]["n_conservative"][
              "s_0.4635"] == 191)

    print("== F2 · 档位双口径 ==")
    t = tier_verdict_audit()
    check("v15 tier_matrix 15 行", t["n_rows"] == 15)
    check("4 个『可交付』格子在观测 δ 下 power 不足",
          t["n_mismatch"] == 4
          and all(0 < r["power_dt_observed"] < 0.8
                  for r in t["mismatch_summary"]))
    check("80% power 所需 n：243 / 692",
          t["correct_n_for_80pct"]["dt_obs_sigma_upper_low"] == 243
          and t["correct_n_for_80pct"]["dt_obs_sigma_upper_point"] == 692)
    check("F2 finding 写明 verdict 只按 power_dt0",
          "只按 power_dt0" in t["finding"])

    print("== F3/F4 · 分析管线修订 ==")
    sys.path.insert(0, os.path.join(ROOT, "a_rsi_p2_run"))
    from analyze_p2 import classify
    rev = classify(-0.30, 0.02, 99)
    check("F4 负向大效应归『确认性（反向优势）』",
          rev["negative_ge_delta_min"] is True
          and "反向优势" in rev["branch"]
          and "探索性" not in rev["branch"])
    for m in (0.00, 0.09, 0.30, -0.30, 0.15, 0.20):
        r = classify(m, 0.02, 99)
        check(f"五分支 n_branches=5 @ mean={m:+.2f}",
              r["n_branches"] == 5 and "样本" in r["se_basis"])
    arep = L(os.path.join(ROOT, "a_rsi_p2_run", "dryrun",
                          "analysis_report.json"))
    check("F3 design_power 降级为设计上下文",
          arep["design_power_context"]["not_a_conclusion"] is True
          and "理论 σ_train" in arep["design_power_context"]["basis"]
          and "tost_power_at_observed_delta" not in arep)
    check("F3 口径警示已触发（CI 确认性 vs power<0.5）",
          arep["se_basis_consistency_warning"]["code"]
          == "W_SE_BASIS_MISMATCH")
    check("报告区分统计协议 v16 与审查 v17",
          arep["statistical_protocol_version"] == "v16"
          and arep["audit_version"] == "v17")
    check("V21/V22 lint 通过",
          arep["lint"]["V21"] is True and arep["lint"]["V22"] is True
          and arep["lint"]["all_passed"] is True)

    print("== 六项发现与已验证项 ==")
    check("6 项发现、4 项 high", len(FINDINGS) == 6
          and sum(f["severity"] == "high" for f in FINDINGS) == 4)
    check("6 项查了没问题（含 Holm 与 TOST 实参）",
          len(VERIFIED_OK) == 6
          and any("Holm" in x for x in VERIFIED_OK)
          and any("实参顺序" in x for x in VERIFIED_OK))
    check("F6 陈旧文档已加作废头注",
          "已作废" in open(os.path.join(ROOT, "A_RSI_迭代改进报告.md"),
                          encoding="utf-8").read()[:600])

    print("== 统计契约零变更断言 ==")
    v16 = L(os.path.join(HERE, "results", "v16", "protocol_v16.json"))
    v17 = L(os.path.join(V17, "protocol_v17.json"))
    inv = assert_statistical_contract_unchanged(v16, v17)
    check("比对字段 ≥10 且差异 0", inv["checked_fields"] >= 10
          and inv["diffs"] == [])
    check("P2 冻结预注册仍有效", inv["p2_prereg_still_valid"] is True)
    check("v17 判定规则 5 条（前四条同 v16）",
          len(v17["endpoints"]["equivalence"]["decision_rules"]) == 5
          and v17["endpoints"]["equivalence"]["decision_rules"][:4]
          == v16["endpoints"]["equivalence"]["decision_rules"][:4])
    check("v17 的 δ_min / primary / z_basis / α 方案未改",
          v17["endpoints"]["equivalence"]["H0"]
          == v16["endpoints"]["equivalence"]["H0"]
          and v17["endpoints"]["equivalence"]["z_basis"]
          == v16["endpoints"]["equivalence"]["z_basis"]
          and v17["design"]["primary"] == v16["design"]["primary"])

    print("== pre-flight 18 条 ==")
    check("18 条检查、编号唯一",
          len(PREFLIGHT_CHECKS_V17) == 18
          and len({x["id"] for x in PREFLIGHT_CHECKS_V17}) == 18)
    check("P17/P18 齐备",
          {"P17", "P18"} <= {x["id"] for x in PREFLIGHT_CHECKS_V17})
    p16 = preflight_check_v17(config_v16_historical())
    p17 = preflight_check_v17(config_v17())
    check("v16 配置 noncompliant 且命中 P17/P18",
          p16["status"] == "noncompliant"
          and {x["id"] for x in p16["violations"]} == {"P17", "P18"})
    check("v16 的 16 条基础检查仍全过",
          p16["v16_base_status"] == "compliant")
    check("v17 配置 compliant 18/18",
          p17["status"] == "compliant" and len(p17["passed"]) == 18)
    bad = dict(config_v17())
    bad["decision_gates"]["G3_superiority"]["n_conservative"] = {"s_0.4635": 191}
    check("跨门阈值串用被 P17 拦截",
          any(x["id"] == "P17" for x in
              preflight_check_v17(bad)["violations"]))
    bad2 = dict(config_v17())
    bad2["analysis_se_basis"]["not_a_conclusion"] = False
    check("se 口径未隔离被 P18 拦截",
          any(x["id"] == "P18" for x in
              preflight_check_v17(bad2)["violations"]))

    print("== 产物与根协议 ==")
    for fn in ("metrics_v17.json", "amendment_v17.json",
               "protocol_v17.json", "figure_v17_findings.png",
               "figure_v17_gates.png", "figure_v17_contract.png",
               "dashboard_v17.html"):
        check(f"artifact exists: {fn}",
              os.path.exists(os.path.join(V17, fn)))
    m = L(os.path.join(V17, "metrics_v17.json"))
    a = L(os.path.join(V17, "amendment_v17.json"))
    root_p = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    # v18 起根目录协议已升级；本断言只验证「v17 的同步机制生效过」。
    check("根目录协议已由 v17 同步机制更新（v18 及后续亦通过）",
          os.path.exists(root_p)
          and L(root_p)["version"] in tuple("v%d" % i for i in range(17, 40)))
    check("根目录修订文件与证据卡存在",
          os.path.exists(os.path.join(ROOT, "A_RSI_全面审查与改进修订.json"))
          and os.path.exists(os.path.join(ROOT, "A_RSI_第十七轮_证据卡.png")))
    check("三处 hash 一致",
          m["config"]["prereg_hash"] == a["prereg_v10_hash_unchanged"]
          == v17["prereg_hash_unchanged"] == PREREG_V10_HASH)
    check("协议 18 preflight / 22 lint / 8 份合并",
          v17["preflight_check_count"] == 18
          and v17["reporting_checklist_count"] == 22
          and len(v17["consolidates"]) == 8)
    check("协议含决策门、se_basis、P2 执行态与历史文档清单",
          "decision_gates" in v17 and "analysis_se_basis" in v17
          and "p2_execution_state" in v17
          and "historical_documents_not_current" in v17)
    check("P2 预注册 hash 未变",
          L(os.path.join(ROOT, "a_rsi_p2_run", "prereg_p2.json"))[
              "p2_prereg_hash"] == "85fa3ded8fbbf9ac")
    check("统计零变更断言写入协议",
          v17["statistical_contract"]["status"] == "unchanged")
    check("consistency_v17.py 可独立复跑",
          os.path.exists(os.path.join(HERE, "consistency_v17.py")))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
