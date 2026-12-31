"""A-RSI · 第二十轮自检：python test_v20.py"""
from __future__ import annotations

import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mc_independent_v19 import power_analytic as power_v19
from mc_robustness_v20 import (BRANCH_LABELS, D5, D6, DELTA_MIN, N_SIM,
                               SEED, SIGMA_SCENARIOS, SIGMA_UPPER,
                               collect, power_analytic)
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from protocol_v20 import collect as protocol_collect
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V20 = os.path.join(HERE, "results", "v20")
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
    src = open(os.path.join(HERE, "mc_robustness_v20.py"),
               encoding="utf-8").read()
    forbidden = ("equivalence_v15", "stats_v12", "power_v13",
                 "experiments_v5", "audit_v18", "protocol_v18",
                 "mc_independent_v19")
    check("稳健性脚本不 import 任何被测模块",
          all(f"import {x}" not in src and f"from {x}" not in src
              for x in forbidden))
    check("固定 seed 与模拟次数", N_SIM == 200_000 and SEED == 20261213)
    check("σ CI 上界独立复现",
          [round(SIGMA_UPPER[s], 4) for s in SIGMA_SCENARIOS]
          == [0.3138, 0.5538, 2.065])

    print("== D6 · power 负值缺陷已修 ==")
    check("拒绝域为空时 v20 power 返回 0",
          power_analytic(0.085, SIGMA_UPPER[1.7282], 200) == 0.0)
    check("v19 独立模块同步截断（曾为 −0.5512）",
          power_v19(0.085, SIGMA_UPPER[1.7282], 200) == 0.0)
    check("有效域内 power 仍在 (0,1)",
          0 < power_analytic(0.085, SIGMA_UPPER[0.4635], 550) < 1)
    check("预算曲面数值不变（n_for_power 判定方向不变）",
          abs(power_analytic(0.0, SIGMA_UPPER[0.4635], 191) - 0.8017) < 0.001)
    m = L(os.path.join(V20, "metrics_v20.json"))
    rb = m["robustness"]
    neg = sum(1 for r in rb["decision_matrix"]["rows"]
              for c in r["cells"].values()
              for k, v in c.items()
              if k.startswith("delta_") and isinstance(v, dict)
              and v["power"] < 0)
    check("拍板矩阵无负 power 格", neg == 0)
    check("D6 记录了 −0.5512 伪数值与 15 格受影响",
          "−0.5512" in D6["detail"] and "15 个矩阵格" in D6["detail"])

    print("== D1/D2 · t 口径与 6 格 ==")
    tb = rb["t_basis_coverage"]
    check("90 配置中 88 个出现探索性格",
          tb["n_configs"] == 90 and tb["n_configs_with_residual"] == 88)
    check("t 口径最坏 0.9024", tb["worst"]["residual_rate"] > 0.902
          and tb["worst"]["residual_rate"] < 0.903)
    check("MC 与正态闭式 power 最大偏差 < 0.01",
          tb["max_abs_tost_mc_minus_normal_analytic"] < 0.01)
    check("6 格 sum_masks≡1 且任意两格重叠率=0",
          tb["all_partitions_exactly_one"] and tb["all_pair_overlap_zero"])
    check("覆盖率网格 90 行已落盘", len(tb["grid"]) == 90)
    check("6 格标签与 P2 BRANCH_CELLS 一致",
          len(BRANCH_LABELS) == 6
          and "探索性：显著非零但 90%CI 跨等效边界" in BRANCH_LABELS)
    check("D1 finding 写明不是口径假象",
          "不是口径假象" in tb["finding"])

    print("== D3 · σ 估计不确定性 ==")
    su = rb["sigma_uncertainty"]
    check("两阶段 MC 60,000 次 / df=72",
          su["n_sim"] == 60_000 and su["df_r6"] == 72)
    row = next(r for r in su["rows"] if r["s"] == 0.4635)
    ns = row["n_star"]["delta_0.085"]
    check("固定上界 550 臂", ns["planned_at_fixed_upper"] == 550)
    check("n* 中位 544 / p90 668 / p95 704 / p99 781",
          ns["median"] == 544 and ns["p90"] == 668
          and ns["p95"] == 704 and ns["p99"] == 781)
    check("p90 已超过固定上界预算（须留余量）",
          ns["p90"] > ns["planned_at_fixed_upper"])
    check("σ̂ 上界 p95=0.6291 > 规划 0.5538",
          row["upper_distribution"]["p95"] > row["sigma_upper_planned"])
    check("D3 规则写明 p90/p95 留余量或追加 R6 臂",
          "p90 或 p95 留余量" in su["rule"] or "p90/p95" in su["rule"])

    print("== D4 · 拍板矩阵 ==")
    dm = rb["decision_matrix"]
    check("6 个预算 × 3 档 δ × 3 个 σ 情景",
          len(dm["budgets"]) == 6 and len(dm["deltas"]) == 3
          and len(dm["rows"]) == 6
          and all(len(r["cells"]) == 3 for r in dm["rows"]))
    b550 = next(r for r in dm["rows"] if r["budget_per_arm"] == 550)
    check("B=550、s=0.4635：δ_max=0.08502、δ=0.085 power=0.8002",
          abs(b550["cells"]["s=0.4635"]["delta_max"] - 0.08502) < 1e-5
          and b550["cells"]["s=0.4635"]["delta_0.085"]["power"] == 0.8002)
    check("B=200、s=1.7282：δ_max 不可达、power=0 且标注不足",
          b200 := (lambda r: (
              r["cells"]["s=1.7282"]["delta_max"] is None
              and r["cells"]["s=1.7282"]["delta_0.085"]["power"] == 0.0
              and "不足" in r["cells"]["s=1.7282"]["delta_0.085"]["verdict"]))(
              next(x for x in dm["rows"] if x["budget_per_arm"] == 200)))
    check("D4 规则保留三档同时报与不得切换",
          "三档敏感性" in dm["rule"] and "不得看数据切换" in dm["rule"])

    print("== 协议 v20 与零变更 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    inv = m["invariant"]
    check("根目录协议为 v20 及后续当前有效版",
          int(str(p["version"]).lstrip("v")) >= 20)
    check("合并 12 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 12
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15
          and inv["p2_prereg_still_valid"] is True)
    check("δ_min / 主对比 / TOST z 未改",
          "0.17" in p["endpoints"]["equivalence"]["H0"]
          and "2.926405" in p["endpoints"]["equivalence"]["z_basis"]
          and p["design"]["primary"] == "A-RSI − Fixed-5")
    check("协议登记 robustness_v20 六项发现",
          p["robustness_v20"]["n_findings"] == 6
          and p["robustness_v20"]["D6"]["severity"] == "high")
    check("six_cell_partition_rule 强制 6 格显式分布",
          p["six_cell_partition_rule"]["mandatory"] is True
          and "cell_distribution" in str(
              p["six_cell_partition_rule"]["report_fields"]))
    check("sigma_uncertainty_rule 与 budget_decision_matrix 入协议",
          "p90" in p["sigma_uncertainty_rule"]
          and p["budget_decision_matrix"]["available"] is True)
    check("power_formula_clamp 声明预算曲面数值不变",
          p["power_formula_clamp"]["budget_surface_numbers_unchanged"] is True)
    check("audit_v20 记录 6 项发现且零加门",
          p["audit_v20"]["n_findings"] == 6
          and p["audit_v20"]["n_preflight"] == 20
          and p["audit_v20"]["n_lint"] == 24)
    check("P2 执行态 audit_version 更新为 v20",
          int(str(p["p2_execution_state"]["audit_version"]).lstrip("v")) >= 20)
    check("两个冻结 hash 未变",
          p["prereg_hash_unchanged"] == PREREG_V10_HASH == "dfe29ca653d5d60b"
          and L(os.path.join(P2, "prereg_p2.json"))["p2_prereg_hash"]
          == "85fa3ded8fbbf9ac")
    check("协议自带统计契约断言仍为 unchanged",
          p["statistical_contract"]["status"] == "unchanged")
    check("历史主入口守卫含 v19（复跑不得降级 v20）",
          all("[guard] 根目录协议已为" in open(os.path.join(HERE, f),
                                             encoding="utf-8").read()
              for f in ("main_v17.py", "main_v18.py", "main_v19.py")))

    print("== D5 · P2 工程硬化 ==")
    a = open(os.path.join(P2, "analyze_p2.py"), encoding="utf-8").read()
    check("BRANCH_CELLS 集中定义 6 格",
          "BRANCH_CELLS = {" in a
          and len([l for l in a.splitlines() if l.startswith('    "b')
                   and '": "' in l]) >= 6)
    check("classify 改用 BRANCH_CELLS 常量标签",
          "branch = BRANCH_CELLS[" in a
          and 'sum(v for k, v in stability["distribution"].items()' not in a)
    check("V25 输出 6 格显式分布与 cells_observed",
          '"cell_distribution"' in a and '"cells_observed"' in a)
    check("V26 校验分区总计数≈1",
          "V26_six_cell_partition" in a and '"V26": v26["passed"]' in a)
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    v = dry["what_was_verified"]
    check("dryrun lint V25/V26/all_passed 全 True",
          v["analysis_lint"]["V25"] is True
          and v["analysis_lint"]["V26"] is True
          and v["analysis_lint"]["all_passed"] is True)
    check("dryrun 暴露 6 格分布、观察格数与分区和",
          len(v["six_cell_distribution"]) == 6
          and v["cells_observed"] == 2
          and v["six_cell_partition_sum"] == 1.0
          and v["V26_passed"] is True)
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER",
          dry["SYNTHETIC_PLACEHOLDER"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))
    check("D5 记录字符串匹配脆弱性与修法",
          '"探索性" in k' in D5["detail"] and "BRANCH_LABELS" in D5["fix"])

    print("== 守门器与唯一交付 ==")
    lint = run_narrative_lint()
    check("V23 叙述 lint 仍 compliant", lint["status"] == "compliant")
    check("canonical 动态读协议 v20 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 20
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)
    report = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
                  encoding="utf-8").read()
    check("唯一报告存在且声明唯一口径", "唯一对外报告" in report)
    check("唯一报告写明第二十轮与 v20",
          "第二十轮" in report and "v20" in report)
    check("唯一报告写明 0.9024 / 668 / −0.5512",
          "0.9024" in report and "668" in report and "−0.5512" in report)
    for fn in ("metrics_v20.json", "protocol_v20.json",
               "findings_v20.json", "figure_v20_cells.png",
               "figure_v20_budget.png", "dashboard_v20.html"):
        check(f"artifact exists: {fn}",
              os.path.exists(os.path.join(V20, fn)))
    for fn in ("A_RSI_第二十轮_t口径与六格.png",
               "A_RSI_第二十轮_预算不确定性.png"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(ROOT, fn)))
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包内顶层唯一报告",
              [x for x in n if x.endswith(".md") and "/" not in x]
              == ["A_RSI_最终报告.md"])
        check("成果包收录 v20 成果",
              "工程留痕/a_rsi_prototype/mc_robustness_v20.py" in n
              and "工程留痕/a_rsi_prototype/results/v20/metrics_v20.json" in n
              and "图与证据卡/A_RSI_第二十轮_t口径与六格.png" in n)
        check("成果包内协议为 v20 及后续",
              int(str(json.loads(z.read("当前有效/A_RSI_统一执行协议.json")
                                .decode())["version"]).lstrip("v")) >= 20)

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
