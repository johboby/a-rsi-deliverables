"""A-RSI · 第十九轮自检：python test_v19.py"""
from __future__ import annotations

import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mc_independent_v19 import (DELTA_MIN, N_SIM, SEED, SIGMA_EVAL,
                                SIGMA_SCENARIOS, Z_95, Z_A, Z_TOST,
                                CI_FACTOR, SIGMA_UPPER, collect,
                                delta_max_for_budget, n_for_power,
                                power_analytic)
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from protocol_v19 import EXPLORATORY_BRANCH, collect as protocol_collect
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V19 = os.path.join(HERE, "results", "v19")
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
    src = open(os.path.join(HERE, "mc_independent_v19.py"),
               encoding="utf-8").read()
    forbidden = ("equivalence_v15", "stats_v12", "power_v13",
                 "experiments_v5", "audit_v18", "protocol_v18")
    check("独立脚本不 import 任何被测统计模块",
          all(f"import {x}" not in src and f"from {x}" not in src
              for x in forbidden))
    check("独立常数与协议一致（z_α / z95 / z_TOST / CI 因子）",
          abs(Z_A - 1.6448536269514722) < 1e-9
          and abs(Z_95 - 1.959963984540054) < 1e-9
          and abs(Z_TOST - 2.9264051924960723) < 1e-9
          and abs(CI_FACTOR - 1.1948977486624393) < 1e-9)
    check("σ_eval = 0.17/√2 独立录入",
          abs(SIGMA_EVAL - 0.17 / 2 ** 0.5) < 1e-12)
    check("σ CI 上界独立复现 0.3138 / 0.5538 / 2.065",
          [round(SIGMA_UPPER[s], 4) for s in SIGMA_SCENARIOS]
          == [0.3138, 0.5538, 2.065])
    check("固定 seed 与模拟次数", N_SIM == 200_000 and SEED == 20261212)

    print("== 独立 MC 数值 ==")
    m = L(os.path.join(V19, "metrics_v19.json"))
    mc = m["mc"]
    check("预算曲面 9 格最大 |MC−闭式| < 0.002",
          mc["budget_surface"]["max_abs_diff"] < 0.002)
    check("曲面逐位复现 67/191/2536、194/550/7323、243/692/9209",
          [r["n"] for r in mc["budget_surface"]["rows"]]
          == [67, 191, 2536, 194, 550, 7323, 243, 692, 9209])
    check("每格 MC power 与闭式均 ≈0.80",
          all(abs(r["mc_power"] - 0.8) < 0.01
              for r in mc["budget_surface"]["rows"]))
    check("n_crit 独立推导 206.191 ≈ 协议 206.19",
          abs(mc["boundary"]["n_critical"] - 206.19) < 0.01)
    check("首个重叠 n=207", mc["boundary"]["n_first_overlap"] == 207)
    rows = mc["boundary"]["rows"]
    check("MC：n=206 both=0，n=207 起转正",
          rows[1]["both_reject"] == 0 and rows[2]["both_reject"] > 0)
    fwer = mc["boundary"]["fwer"]
    cur = [r for r in fwer if r["scheme"].startswith("现状")]
    spl = [r for r in fwer if r["scheme"].startswith("分割")]
    check("现状方案最大错误率 ≈0.05",
          max(r["any_error"] for r in cur) < 0.055
          and max(r["any_error"] for r in cur) > 0.048)
    check("分割方案最大错误率 ≈0.025",
          max(r["any_error"] for r in spl) < 0.028)
    check("中间 δ 下两终点同时拒绝可达 >0.5",
          any(r["both_reject"] > 0.5 for r in cur))
    check("预算倒推 B=550 时 s=0.4635 的 δ_max≈0.085",
          abs(next(r for r in mc["decision_rule"]["rows"]
                   if r["budget_per_arm"] == 550)
              ["delta_max_by_sigma"]["s=0.4635"] - 0.085) < 0.001)
    check("预算倒推 s=1.7282 全部不可达（None）",
          all(r["delta_max_by_sigma"]["s=1.7282"] is None
              for r in mc["decision_rule"]["rows"]))
    check("B=200 时 s=0.4635 的 δ_max 仅 0.019",
          abs(next(r for r in mc["decision_rule"]["rows"]
                   if r["budget_per_arm"] == 200)
              ["delta_max_by_sigma"]["s=0.4635"] - 0.0192) < 0.002)

    print("== C1/C2 覆盖缺口 ==")
    cov = mc["coverage"]
    check("90 个配置、88 个出现缺口",
          cov["n_configs"] == 90 and cov["n_configs_with_gap"] == 88)
    check("最坏缺口 0.9018（δ_true=δ_min, s=0.2626, n=136）",
          abs(cov["worst"]["gap"] - 0.9018) < 1e-6
          and cov["worst"]["delta_true"] == DELTA_MIN
          and cov["worst"]["n"] == 136)
    check("缺口与「方向显著」完全重合",
          abs(cov["worst"]["gap_sig"] - cov["worst"]["gap"]) < 1e-9)
    band = cov["analytic_band"]
    check("解析带：Δ − z_α·se < z95·se < Δ + z_α·se"
          "（缺口下界取 max，即 z95·se）",
          band["eq_upper_abs_dh"] < band["z95_se"]
          < band["sup_pos_threshold"])
    check("覆盖率网格 90 行已落盘", len(m["coverage_grid"]) == 90)
    check("C1 finding 写明五分支非完备",
          "并非完备划分" in cov["finding"])
    check("最小修法不改五条规则文字",
          "五条规则文字不动" in cov["minimal_fix"])
    check("探索性格登记为 5+1=6 完备划分",
          EXPLORATORY_BRANCH["n_branches_confirmatory"] == 5
          and EXPLORATORY_BRANCH["n_branches_total"] == 6
          and EXPLORATORY_BRANCH["status"] == "exploratory_not_confirmatory")
    check("探索性格明确不得作确认性主结论",
          any("确认性主结论" in x for x in EXPLORATORY_BRANCH["must_not"]))

    print("== 协议 v19 与零变更 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    inv = m["invariant"]
    check("根目录协议为 v19/v20 当前有效版",
          int(str(p["version"]).lstrip("v")) >= 19)
    check("合并 10 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 10
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and EXPLORATORY_BRANCH["decision_rules_text_unchanged"] is True)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15
          and inv["p2_prereg_still_valid"] is True)
    check("δ_min / 主对比 / TOST z 未改",
          "0.17" in p["endpoints"]["equivalence"]["H0"]
          and "2.926405" in p["endpoints"]["equivalence"]["z_basis"]
          and p["design"]["primary"] == "A-RSI − Fixed-5")
    check("协议登记探索性第六格",
          p["exploratory_branch"]["label"] == EXPLORATORY_BRANCH["label"])
    check("coverage_residual_rule 强制报告占比",
          p["coverage_residual_rule"]["mandatory_reporting"] is True
          and p["coverage_residual_rule"]["field"] == "coverage_residual_rate")
    check("覆盖规则写明 88/90 与最坏 0.9018",
          p["coverage_residual_rule"]["mc_evidence"]["n_configs_with_gap"] == 88
          and abs(p["coverage_residual_rule"]["mc_evidence"]["worst_gap"]
                  - 0.9018) < 1e-6)
    check("预算倒推表 10 行进协议",
          len(p["budget_decision_rule"]["delta_max_table"]) == 10)
    check("δ_design 仍为最高优先级待拍板、三档敏感性仍在",
          "δ_design" in p["still_pending_decisions"][0]
          and "最高优先级" in p["still_pending_decisions"][0]
          and "三档敏感性" in p["budget_decision_rule"]["pending_status"])
    check("α 澄清写明重叠是表述层重复而非 FWER 失控",
          "表述层重复" in p["alpha_clarification"]["finding"]
          and "不是统计 FWER 必然失控" in p["alpha_clarification"]["finding"])
    check("独立 MC 证据写入协议",
          p["independent_mc_validation"]["independence"]["no_imports_of_tested_modules"]
          is True
          and p["independent_mc_validation"]["n_critical_protocol"] == 206.19)
    check("audit_v19 记录 3 项发现",
          p["audit_v19"]["n_findings"] == 3
          and len(p["audit_v19"]["findings"]) == 3)
    check("P2 执行态 audit_version 更新为 v19",
          int(str(p["p2_execution_state"]["audit_version"]).lstrip("v")) >= 19)
    check("两个冻结 hash 未变",
          p["prereg_hash_unchanged"] == PREREG_V10_HASH
          == "dfe29ca653d5d60b"
          and L(os.path.join(P2, "prereg_p2.json"))["p2_prereg_hash"]
          == "85fa3ded8fbbf9ac")
    check("协议自带统计契约断言仍为 unchanged",
          p["statistical_contract"]["status"] == "unchanged")
    check("历史主入口加守卫，复跑不得降级 v19",
          all("[guard] 根目录协议已为" in open(os.path.join(HERE, f),
                                             encoding="utf-8").read()
              for f in ("main_v17.py", "main_v18.py")))

    print("== P2 工程改进（不改冻结预注册） ==")
    a = open(os.path.join(P2, "analyze_p2.py"), encoding="utf-8").read()
    check("classify 返回 n_branches_total=6 与登记标记",
          '"n_branches_total": 6' in a
          and '"exploratory_branch_registered": True' in a)
    check("classify 保留 n_branches=5 兼容旧断言",
          '"n_branches": 5' in a)
    check("V21 同时校验 5 条确认性规则与 6 格完备划分",
          'cls.get("n_branches_total") == 6' in a)
    check("V25 覆盖缺口报告与强制报告项已加入",
          "V25_coverage_residual" in a
          and '"rate":' in a
          and "必须报告 V25_coverage_residual.rate" in a)
    check("reporting mandate 声明探索性格非确认性",
          "非确认性结论" in a)
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    v = dry["what_was_verified"]
    check("dryrun lint V21/V22/V25 与 all_passed 全 True",
          v["analysis_lint"]["V21"] is True
          and v["analysis_lint"]["V22"] is True
          and v["analysis_lint"]["V25"] is True
          and v["analysis_lint"]["all_passed"] is True)
    check("dryrun 暴露 5+6 与 residual 占比",
          v["n_decision_branches"] == 5 and v["n_branches_total"] == 6
          and v["V25_passed"] is True
          and v["coverage_residual_rate"] == 0)
    check("dryrun 六个单元测试用例覆盖（含探索性）",
          dry["five_branch_unit_test"]["n_branches"] == 6
          and dry["five_branch_unit_test"]["all_branches_covered"] is True)
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER",
          dry["SYNTHETIC_PLACEHOLDER"] is True
          and dry["not_experiment_results"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))

    print("== 守门器与唯一交付 ==")
    lint = run_narrative_lint()
    check("V23 叙述 lint 仍 compliant", lint["status"] == "compliant")
    check("canonical 动态读协议 v19 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 19
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)
    check("唯一报告存在且声明唯一口径",
          os.path.exists(os.path.join(ROOT, "A_RSI_最终报告.md"))
          and "唯一对外报告" in open(os.path.join(ROOT, "A_RSI_最终报告.md"),
                                    encoding="utf-8").read())
    report = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
                  encoding="utf-8").read()
    check("唯一报告写明第十九轮发现",
          "第十九轮" in report and "88 个" in report
          and "0.9018" in report)
    check("唯一报告写明协议 v19 与探索性格",
          "v19" in report and "探索性" in report)
    for fn in ("metrics_v19.json", "protocol_v19.json",
               "exploratory_branch_v19.json", "figure_v19_coverage.png",
               "figure_v19_budget.png", "dashboard_v19.html"):
        check(f"artifact exists: {fn}",
              os.path.exists(os.path.join(V19, fn)))
    for fn in ("A_RSI_第十九轮_覆盖缺口.png", "A_RSI_第十九轮_预算倒推.png"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(ROOT, fn)))
    zp = os.path.join(ROOT, "A_RSI_最终成果.zip")
    check("最终成果包存在", os.path.exists(zp))
    with zipfile.ZipFile(zp) as z:
        n = z.namelist()
        top = [x for x in n if x.endswith(".md") and "/" not in x]
        check("成果包内顶层唯一报告", top == ["A_RSI_最终报告.md"])
        check("成果包收录 v19 成果",
              "工程留痕/a_rsi_prototype/mc_independent_v19.py" in n
              and "工程留痕/a_rsi_prototype/results/v19/metrics_v19.json" in n
              and "图与证据卡/A_RSI_第十九轮_覆盖缺口.png" in n)
        check("成果包内协议为 v19 及后续",
              int(str(json.loads(z.read("当前有效/A_RSI_统一执行协议.json")
                                .decode())["version"]).lstrip("v")) >= 19)

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
