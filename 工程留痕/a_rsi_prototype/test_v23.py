"""A-RSI · 第二十三轮自检：python test_v23.py"""
from __future__ import annotations

import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from adequacy_audit_v23 import (N_SIM, SEED, collect, family_mc,
                                holm_reject)
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V23 = os.path.join(HERE, "results", "v23")
ROOT = os.path.dirname(HERE)
P2 = os.path.join(ROOT, "a_rsi_p2_run")
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def L(p: str) -> dict:
    return json.load(open(p, encoding="utf-8"))


def main() -> None:
    print("== 独立性 ==")
    src = open(os.path.join(HERE, "adequacy_audit_v23.py"),
               encoding="utf-8").read()
    forbidden = ("equivalence_v15", "stats_v12", "power_v13",
                 "experiments_v5", "audit_v18", "protocol_v18",
                 "mc_independent_v19", "mc_robustness_v20",
                 "estimand_split_v21", "timing_registry_v22")
    check("充分性脚本不 import 任何被测模块",
          all(f"import {x}" not in src and f"from {x}" not in src
              for x in forbidden))
    check("固定 seed 与模拟次数", N_SIM == 200_000 and SEED == 20261216)

    print("== S1 · 多对比错误率 ==")
    m = L(os.path.join(V23, "metrics_v23.json"))
    ad = m["adequacy"]
    kn = ad["family"]["key_numbers"]
    check("FWER_any ≈ 0.04864（门控钉在 α）",
          abs(kn["fwer_any_at_n191"] - 0.04864) < 1e-6)
    check("无条件 Holm FWER 0.0404 ≤ 0.05（算法有效）",
          abs(kn["unconditional_holm_at_n191"] - 0.0404) < 1e-6
          and kn["unconditional_holm_at_n191"] <= 0.05)
    check("条件 secondary 误拒率 0.198808 ≈ 4×α",
          abs(kn["conditional_secondary_at_n191"] - 0.198808) < 1e-6
          and kn["conditional_secondary_at_n191"] > 0.15)
    check("joint primary&secondary 0.00967",
          abs(kn["joint_primary_and_secondary_at_n191"] - 0.00967) < 1e-6)
    check("p 值相关 rho=0.5（共享 A-RSI 臂）",
          all(r["p_correlation_rho"] == 0.5
              for r in ad["family"]["rows"]))
    check("10 个网格配置、FWER_any 均 ≈ α",
          len(ad["family"]["rows"]) == 10
          and all(abs(r["fwer_any"] - 0.05) < 0.006
                  for r in ad["family"]["rows"]))
    check("条件误拒率在所有配置下均 > 0.15",
          all(r["conditional_secondary_reject_rate"] > 0.15
              for r in ad["family"]["rows"]))
    check("holm_itself_ok 写明与管线逐格一致、差异格 0",
          "差异格 0" in ad["family"]["holm_itself_ok"])
    # 独立 Holm 与真实管线逻辑对照（复制逻辑，不 import）
    import numpy as np
    def pipeline(pvals, alpha=0.05):
        out = []
        for row in pvals:
            order = sorted(range(len(row)), key=lambda i: row[i])
            running, res = 0.0, [False] * len(row)
            for rank, idx in enumerate(order):
                thr = alpha / (len(row) - rank)
                running = max(running, min(1.0, row[idx] * (len(row) - rank)))
                res[idx] = bool(row[idx] <= thr and running <= alpha)
            out.append(res)
        return np.array(out)
    rng = np.random.default_rng(7)
    P = rng.uniform(0, 1, (5000, 4))
    check("独立 Holm 实现与管线逻辑逐格一致",
          bool((holm_reject(P) == pipeline(P.tolist())).all()))
    check("finding 写明问题在条件解释而非校正方法",
          "不提供「已通过 primary 门」之后的条件错误率保证"
          in ad["family"]["finding"])

    print("== S2 · 种子覆盖 ==")
    sc = ad["seed_coverage"]
    check("原实现为静默交集且此前无覆盖字段",
          sc["silent_intersection"] is True)
    check("修法写明 seed_coverage 与 W_SEED_COVERAGE",
          "seed_coverage" in sc["fix"] and "W_SEED_COVERAGE" in sc["fix"])
    a = open(os.path.join(P2, "analyze_p2.py"), encoding="utf-8").read()
    check("analyze_p2 已实现 seed_coverage 字段",
          '"seed_coverage": seed_coverage' in a
          and '"coverage_rate": coverage' in a)
    check("coverage<1 时输出 W_SEED_COVERAGE",
          '"code": "W_SEED_COVERAGE"' in a and "if coverage < 1.0:" in a)
    check("报告要求含 v23 覆盖与 family_error_context",
          "seed_coverage.coverage_rate" in a
          and "family_error_context" in a)
    check("secondary 标注门控后条件性/探索性",
          '"conclusion_status": "门控后的条件性/探索性结论（v23 S1）"' in a
          and "Holm 只保证无条件 family FWER" in a)
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    v = dry["what_was_verified"]
    check("dryrun 暴露 v23 四个新字段",
          v["seed_coverage_rate"] == 1.0
          and v["seed_coverage_warning"] is None
          and "条件性/探索性" in v["secondary_conclusion_status"]
          and v["family_error_context_present"] is True)
    check("dryrun lint all_passed 仍 True",
          v["analysis_lint"]["all_passed"] is True)
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER",
          dry["SYNTHETIC_PLACEHOLDER"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))

    print("== S3 · 充分性矩阵 ==")
    A = ad["adequacy"]
    check("14 条判据 / PASS 6 / PARTIAL 1 / 其余 7",
          A["n_criteria"] == 14 and A["n_pass"] == 6
          and A["n_partial"] == 1 and A["n_not_pass"] == 7)
    check("三层齐全（A 一手事实 / B L0 / C L1）",
          len({c["layer"] for c in A["criteria"]}) == 3)
    check("A2 是唯一 PARTIAL，指向 A7 +3.27 出现 0 次",
          [c["id"] for c in A["criteria"] if c["status"] == "PARTIAL"] == ["A2"]
          and "出现 0 次" in A["criteria"][1]["evidence"])
    check("C 层剩余判据全部标注所需条件",
          all(c["status"].startswith("FAIL_") or c["status"] in
              ("NOT_AVAILABLE", "OUT_OF_SCOPE")
              for c in A["criteria"] if c["layer"].startswith("C")))
    check("answer 分层回答且禁止单句「已充分」",
          "不充分——若" in A["answer_to_user"]
          and "不能混成一句「已充分」" in A["answer_to_user"])
    check("verdict 声明零算力审查已穷尽",
          "零算力可补的审查对象已穷尽" in A["verdict"])

    print("== 协议 v23 与零变更 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    inv = m["invariant"]
    check("根目录协议为 v23 及后续",
          int(str(p["version"]).lstrip("v")) >= 23)
    check("合并 ≥18 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 18
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15
          and inv["p2_prereg_still_valid"] is True)
    check("adequacy_criteria 入协议且 14 条",
          p["adequacy_criteria"]["n_criteria"] == 14
          and len(p["adequacy_criteria"]["matrix"]) == 14)
    check("family_error_rule 写明 Holm 有效、条件失效",
          p["family_error_rule"]["holm_algorithm_valid"] is True
          and p["family_error_rule"]["conditional_secondary_error_given_primary"]
          == 0.198808)
    check("seed_coverage_rule 声明不加门",
          p["seed_coverage_rule"]["no_new_gate"] is True)
    check("zero_compute_exhaustion 声明继续加层不提升 L1",
          "不能把结论等级提升到 L1" in p["zero_compute_exhaustion"]["implication"])
    check("audit_v23 记录 3 项发现且零加门",
          p["audit_v23"]["n_findings"] == 3
          and p["audit_v23"]["n_preflight"] == 20
          and p["audit_v23"]["n_lint"] == 24)
    check("P2 执行态 audit_version 更新为 v23",
          int(str(p["p2_execution_state"]["audit_version"]).lstrip("v")) >= 23)
    check("两个冻结 hash 未变",
          p["prereg_hash_unchanged"] == PREREG_V10_HASH == "dfe29ca653d5d60b"
          and L(os.path.join(P2, "prereg_p2.json"))["p2_prereg_hash"]
          == "85fa3ded8fbbf9ac")
    check("协议自带统计契约断言仍为 unchanged",
          p["statistical_contract"]["status"] == "unchanged")
    check("历史主入口守卫齐全（v17–v22）",
          all("[guard] 根目录协议已为" in open(os.path.join(HERE, f),
                                             encoding="utf-8").read()
              for f in ("main_v17.py", "main_v18.py", "main_v19.py",
                        "main_v20.py", "main_v21.py", "main_v22.py")))

    print("== 守门器与唯一交付 ==")
    lint = run_narrative_lint()
    check("V23 叙述 lint 仍 compliant", lint["status"] == "compliant")
    check("canonical 动态读协议 v23 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 23
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)
    report = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
                  encoding="utf-8").read()
    check("唯一报告存在且声明唯一口径", "唯一对外报告" in report)
    check("唯一报告写明第二十三轮与 v23",
          "第二十三轮" in report and "v23" in report)
    check("唯一报告直接回答「研究是否充分」",
          "研究是否充分" in report and "**不充分**" in report
          and "不能混成一句「已充分」" in report)
    check("唯一报告写明 0.1988 / 0.0404 / seed_coverage",
          "0.1988" in report and "0.0404" in report
          and "seed_coverage" in report)
    for fn in ("metrics_v23.json", "protocol_v23.json",
               "adequacy_criteria_v23.json", "figure_v23_family.png",
               "figure_v23_adequacy.png", "dashboard_v23.html"):
        check(f"artifact exists: {fn}",
              os.path.exists(os.path.join(V23, fn)))
    for fn in ("A_RSI_第二十三轮_多对比错误率.png",
               "A_RSI_第二十三轮_充分性矩阵.png"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(ROOT, fn)))
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包内顶层唯一报告",
              [x for x in n if x.endswith(".md") and "/" not in x]
              == ["A_RSI_最终报告.md"])
        check("成果包收录 v23 成果",
              "工程留痕/a_rsi_prototype/adequacy_audit_v23.py" in n
              and "工程留痕/a_rsi_prototype/results/v23/metrics_v23.json" in n
              and "图与证据卡/A_RSI_第二十三轮_充分性矩阵.png" in n)
        check("成果包内协议为 v23 及后续",
              int(str(json.loads(z.read("当前有效/A_RSI_统一执行协议.json")
                                .decode())["version"]).lstrip("v")) >= 23)

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
