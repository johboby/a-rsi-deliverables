"""A-RSI · P1 阶段自检：python test_p1_v10.py"""
from __future__ import annotations

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audit_v10 import (N_SPECIFIED, N_TASKS, run_all_audit,
                       independent_answer, load_audit_tasks,
                       production_checker, candidate_checker,
                       build_specified_checks)
from config_lock import PAPER, validate_paper
from reporting_v10 import REQUIREMENTS, demo_pair, lint_report, checklist_md
from streams_v10 import (EPSILON, RewardGroup, _cov, _var,
                         build_g1_amendment, check_g1, classify,
                         derive_streams, dimension_contract_scan,
                         nesting_theorem, replay_eq4,
                         synthetic_counterexample)

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.join(HERE, "results", "v10", "p1")
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== 基础代数与方差恒等式 ==")
    rng = random.Random(20261211)
    for _ in range(200):
        n = 8
        c = [float(rng.randrange(2)) for _ in range(n)]
        f = [0.1 * rng.randrange(2) for _ in range(n)]
        s = [0.3 * rng.randrange(2) for _ in range(n)]
        g = RewardGroup(tuple(c), tuple(f), tuple(s))
        residual = g.var_full - (g.var_ct + g.var_fmt + 2 * g.cov_ct_fmt)
        assert abs(residual) < 1e-9
    check("var(full) = var(ct)+var(fmt)+2cov(ct,fmt) 在 200 个随机组上成立", True)
    check("_var / _cov 对常量向量为零",
          _var([1.0] * 8) == 0.0 and _cov([1.0] * 8, [0.1] * 8) == 0.0)

    print("== 嵌套定理（论文量纲）==")
    th = nesting_theorem()
    check("config_lock self-check passes", validate_paper() == [])
    check("143 locked facts unchanged", len(PAPER) == 143)
    check("theorem holds at paper defaults", th["holds"] is True)
    check("Eq.(6) margin = 0.6",
          abs(th["assumptions"]["eq6_auxiliary_margin"] - 0.6) < 1e-9)
    check("lemma1 gap = 1 − λ_stop = 0.7",
          abs(th["lemma1_corr_implies_ct"]["minimum_gap"] - 0.7) < 1e-9)
    l1 = th["lemma1_corr_implies_ct"]["var_ct_lower_bound"]
    l2 = th["lemma2_ct_implies_full"]["var_full_lower_bound"]
    check("var(ct) lower bound = 0.05359375", abs(l1 - 0.05359375) < 1e-9)
    check("var(full) lower bound > ε",
          l2 > EPSILON and abs(l2 - 0.03294343) < 1e-6)
    check("下界比 ε 大 7 个数量级以上",
          th["margin_over_epsilon"]["var_ct"] > 1e7
          and th["margin_over_epsilon"]["var_full"] > 1e7)
    check("新结构联系写入定理对象",
          "嵌套性" in th["new_structural_link"]
          and "Eq.(6)" in th["new_structural_link"])
    check("惩罚式参数化被声明为等价",
          "controller.py" in th["assumptions"]["note"])

    print("== 越界反例 ==")
    ce = synthetic_counterexample(1.0)
    check("反例标注为合成结构反例", "合成结构反例" in ce["kind"])
    check("反例违反 Eq.(6) 契约", ce["eq6_contract_holds"] is False)
    check("反例 ct 有信号而 full 恒定",
          ce["classification"]["ct"] is True
          and ce["classification"]["full"] is False
          and ce["classification"]["var_full"] == 0.0)
    check("反例使嵌套性失效",
          ce["classification"]["nested_ok"] is False
          and ce["streams"]["missed_by_full"] == 1)
    check("反例 fmt 与 ct 完全负相关",
          ce["classification"]["cov_ct_fmt"] < 0)
    check("默认量纲下不产生反例",
          synthetic_counterexample(0.1)["eq6_contract_holds"] is True)

    print("== λ 平面扫描 ==")
    scan = dimension_contract_scan()
    check("35 个格子", scan["n_total"] == 35)
    check("17 个成立", scan["n_holds"] == 17)
    default = next(c for c in scan["cells"]
                   if c["lambda_fmt"] == 0.1 and c["lambda_stop"] == 0.3)
    check("论文默认 (0.1, 0.3) 在成立区", default["holds"] is True)
    over = next(c for c in scan["cells"]
                if c["lambda_fmt"] == 1.0 and c["lambda_stop"] == 0.3)
    check("λ_fmt=1.0 落在失效区", over["holds"] is False)
    check("失效全部伴随 Eq.(6) 余量 ≤ 0 或 λ_fmt 过大",
          all((c["eq6_margin"] <= 0 or c["lambda_fmt"] >= 0.6)
              for c in scan["cells"] if not c["holds"]))

    print("== Eq.(4) 重放 ==")
    logs = [{"U": u, "acc": a} for u, a in
            zip([200, 200, 20], [0.5, 0.5, 0.4])]
    r = replay_eq4(logs)
    check("信号坍缩 + acc 下降触发 U 分支", r["fires"] > 0)
    check("主导分支为 U", r["dominant"] == "U")

    print("== R5 报告规范 lint ==")
    demo = demo_pair()
    bad, good = demo["bad_lint"], demo["good_lint"]
    check("8 条检查项", len(REQUIREMENTS) == 8 and good["n_requirements"] == 8)
    check("坏报告 noncompliant", bad["grade"] == "noncompliant")
    check("规范稿 compliant", good["grade"] == "compliant")
    check("坏报告有硬性缺失", bad["n_violations"] >= 4)
    check("坏报告拦住口径混用",
          any(x["kind"] == "scoring_context_mix" for x in bad["warnings"]))
    check("坏报告拦住单次运行宣称显著",
          any(x["id"] == "S1" and x["field"] == "claims_significance"
              for x in bad["violations"]))
    check("规范稿零违规零告警",
          good["n_violations"] == 0 and good["n_warnings"] == 0)
    check("检查表可输出 Markdown",
          "| 编号 | 一手来源 | 必报项 | 检查方式 |" in checklist_md())

    print("== R7 审计管线 ==")
    tasks = load_audit_tasks(N_TASKS)
    check("1000 题且四族齐备",
          len(tasks) == 1000
          and set(t for t in [x.family for x in tasks]) == set(
              ("geometry", "chart", "table", "counting")))
    check("独立重算不调用 compute_answer",
          "compute_answer" not in independent_answer.__code__.co_names)
    audit = run_all_audit()
    ir, di = audit["independent_recompute"], audit["defect_injection"]
    sc, lr = audit["specified_checks"], audit["logged_response_replay"]
    check("1000 题独立重算零不一致", ir["n_mismatch"] == 0)
    check("4 类缺陷全部检出", di["all_detected"] is True
          and di["detected"]["counting_dot_loss"] > 0)
    check("16,000 个指定检查", sc["n_specified"] == N_SPECIFIED == 16000)
    check("生产 checker 恰好 220 次失败",
          sc["production_failures"] == 220
          and sc["paper_alignment"]["prototype_matches_paper"] is True)
    check("220 次失败来自 110 × 2 两个变体",
          sc["production_failures_by_variant"] == {
              "gold_prefixed_ambiguous": 110, "gold_plus_unrelated": 110})
    check("候选 checker 16,000/16,000",
          sc["candidate_failures"] == 0 and sc["candidate_pass"] == 16000)
    check("logged 16,000 / 5 窗口 / 3,760 choice / 1 改动",
          lr["n_logged_responses"] == 16000 and lr["n_windows"] == 5
          and lr["n_choice_responses"] == 3760
          and lr["candidate_changed_scores"] == 1
          and lr["paper_alignment"]["matches"] is True)
    check("审计明确标注非逐题复刻", "结构对齐" in audit["verdict"])
    # checker 语义逐个核对
    cases = build_specified_checks(tasks)
    check("每个 case 候选判定 == 期望",
          all(candidate_checker(c) == c.expected for c in cases))
    check("生产 checker 只在漏洞变体上偏离",
          all((production_checker(c) != c.expected)
              == (c.variant in ("gold_prefixed_ambiguous",
                                "gold_plus_unrelated") and c.is_choice)
              for c in cases))

    print("== 落盘 P1 产物 ==")
    mp = os.path.join(P1, "metrics_p1.json")
    am = os.path.join(P1, "g1_amendment.json")
    check("metrics_p1.json exists", os.path.exists(mp))
    check("g1_amendment.json exists", os.path.exists(am))
    with open(mp, encoding="utf-8") as f:
        d = json.load(f)
    with open(am, encoding="utf-8") as f:
        amd = json.load(f)
    al, g1 = d["alignment_with_v8"], d["g1"]
    check("新校验器与 v8 E27 三流逐窗口对齐",
          al["full_matches"] and al["ct_matches"] and al["corr_matches"])
    check("v8 主导分支 acc→U 保留",
          al["v8_dominant_full"] == "acc" and al["v8_dominant_ct"] == "U")
    check("8 窗口 missed_by_full 全为 0",
          all(w["missed_by_full"] == 0 and w["missed_by_ct"] == 0
              for w in d["p1_windows"]))
    check("8 窗口嵌套全部成立",
          all(w["nested_ok"] for w in d["p1_windows"]))
    check("方差恒等式残差 < 1e-8",
          all(w["var_identity_max_residual"] < 1e-8
              for w in d["p1_windows"]))
    check("cov(ct,fmt) 量级很小（format 独立）",
          all(abs(w["cov_ct_fmt_mean"]) < 0.01 for w in d["p1_windows"]))
    check("G1 修订版 4/4 通过",
          g1["go"] is True and all(v["pass"] for v in g1["checks"].values()))
    check("G1 含 C0–C3 四条检查", len(g1["checks"]) == 4)
    check("冻结预注册未被改写",
          g1["frozen_prereg_unchanged"] is True
          and amd["prereg_hash_unchanged"] == "dfe29ca653d5d60b")
    check("amendment 不改主终点/档位/功效",
          "不改" in amd["scope"])
    check("报告 lint 落盘等级正确",
          d["reporting"]["bad_lint"]["grade"] == "noncompliant"
          and d["reporting"]["good_lint"]["grade"] == "compliant")
    check("定理与反例已落盘",
          d["nesting_theorem"]["holds"] is True
          and d["counterexample"]["classification"]["var_full"] == 0.0)

    print("== 交付物 ==")
    for fn in ("figure_p1_streams.png", "figure_p1_audit.png",
               "figure_p1_gate.png", "reporting_checklist.md",
               "dashboard_p1.html"):
        check(f"artifact exists: {fn}", os.path.exists(os.path.join(P1, fn)))
    root = os.path.dirname(HERE)
    for fn in ("A_RSI_第十一轮_P1执行与判据修订.md",
               "A_RSI_G1判据修订.json", "A_RSI_后续研究计划.md"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(root, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
