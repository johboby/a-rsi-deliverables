"""A-RSI · 第二十二轮自检：python test_v22.py"""
from __future__ import annotations

import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from stats_v12 import PREREG_V10_HASH
from timing_registry_v22 import (CONCLUSION_REGISTRY, DELTA_DESIGN,
                                 N_SIM, SEED, TWO_STAGE_RULE, collect)

HERE = os.path.dirname(os.path.abspath(__file__))
V22 = os.path.join(HERE, "results", "v22")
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
    src = open(os.path.join(HERE, "timing_registry_v22.py"),
               encoding="utf-8").read()
    forbidden = ("equivalence_v15", "stats_v12", "power_v13",
                 "experiments_v5", "audit_v18", "protocol_v18",
                 "mc_independent_v19", "mc_robustness_v20",
                 "estimand_split_v21")
    check("时序脚本不 import 任何被测模块",
          all(f"import {x}" not in src and f"from {x}" not in src
              for x in forbidden))
    check("固定 seed 与模拟次数", N_SIM == 60_000 and SEED == 20261215)
    check("δ_design 冻结值 0.085", DELTA_DESIGN == 0.085)

    print("== H1 · 拍板时序漂移 ==")
    m = L(os.path.join(V22, "metrics_v22.json"))
    tr = m["timing"]
    h1, h2 = tr["H1_post_sigma_selection"], tr["H2_geq_cost"]
    dd = h1["delta_max_distribution"]
    check("规划上界处 δ_max = 0.085024",
          abs(h1["delta_max_at_planned_upper"] - 0.085024) < 1e-5)
    check("δ_max 分布 p10 / 中位 / p90",
          abs(dd["p10"] - 0.076685) < 1e-5
          and abs(dd["median"] - 0.085402) < 1e-5
          and abs(dd["p90"] - 0.093844) < 1e-5)
    check("47.55% 的 Phase 0 抽样低于冻结值",
          abs(dd["pct_below_frozen"] - 0.4755) < 1e-4)
    check("声称 power 0.8002 vs 真实 sigma 下 0.903009（保守设计）",
          abs(h1["claimed_power_by_rule"] - 0.8002) < 1e-4
          and abs(h1["true_power_at_sigma_true"] - 0.903009) < 1e-4
          and h1["true_power_at_sigma_true"] > h1["claimed_power_by_rule"])
    check("H1 verdict 明确不造成 I 类错误膨胀",
          "不造成 I 类错误膨胀" in h1["verdict"].replace("**",""))
    check("H1 修法把「拍板」改为「核对」",
          "改为「**核对**已冻结的 δ_design」" in h1["minimal_fix"])
    check("事后重选使设计情景退化为随机变量",
          "数据依赖的随机变量" in h1["verdict"])

    print("== H2 · G_eq 算力门槛 ==")
    check("3 个 σ 情景 × 3 档 δ",
          len(h2["rows"]) == 3
          and all(len(r["n_by_delta"]) == 3 for r in h2["rows"]))
    mid = h2["rows"][1]
    check("s=0.4635：67 对应 191 / 550 / 692",
          [v["n_per_arm"] for v in mid["n_by_delta"].values()]
          == [191, 550, 692])
    check("s=0.4635 总训练次数 1146 / 3300 / 4152",
          [v["total_trainings"] for v in mid["n_by_delta"].values()]
          == [1146, 3300, 4152])
    check("s=1.7282：2536 / 7323 / 9209",
          [v["n_per_arm"] for v in h2["rows"][2]["n_by_delta"].values()]
          == [2536, 7323, 9209])
    check("H2 verdict 写明预算不足时 G_eq 同样跑不动",
          "预算不可负担时 G_eq 同样跑不动" in h2["verdict"])

    print("== H3 · 结论等级注册表 ==")
    reg = CONCLUSION_REGISTRY
    levels = [k for k in reg if k.startswith("L")]
    check("L0 / L1 / L2 三级齐备", len(levels) == 3)
    check("L0 零算力、L2 零算力、L1 需训练",
          reg["L0_design_and_protocol"]["requires_training"] is False
          and reg["L2_no_confirmatory_conclusion"]["requires_training"] is False
          and reg["L1_preregistered_result"]["requires_training"] is True)
    check("L0 禁声称相对优劣/等效/选时无用/+3.27/真实数值",
          len(reg["L0_design_and_protocol"]["must_not_claim"]) == 5)
    check("L2 禁写「已按 G_eq 结题」",
          any("已按 G_eq 结题" in x for x in
              reg["L2_no_confirmatory_conclusion"]["must_not_claim"]))
    check("L2 措辞限定 E_timing 且不降 δ_min",
          "E_timing 未获确认性结论" in
          reg["L2_no_confirmatory_conclusion"]["wording"]
          and "不降 δ_min" in reg["L2_no_confirmatory_conclusion"]["wording"])
    check("注册表说明指向第十八轮 R1 家族",
          "第十八轮 R1" in reg["why_registry"])
    check("两段式写明 Stage 0 前冻结 / Stage 1 不重选",
          "看数据前冻结" in TWO_STAGE_RULE["stage_0_pre_data"]
          and "不得重选 δ_design" in TWO_STAGE_RULE["stage_1_post_phase0"])

    print("== 协议 v22 与零变更 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    inv = m["invariant"]
    check("根目录协议为 v22 及后续",
          int(str(p["version"]).lstrip("v")) >= 22)
    check("合并 16 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 16
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15
          and inv["p2_prereg_still_valid"] is True)
    check("冻结字段 design.primary_endpoint 未改",
          p["design"]["primary_endpoint"]
          == "S32 Macro11（§5 / §10，57.77→61.05）")
    d4 = p["budget_decision_matrix"]["rule"]
    check("两处 D4 规则文本已修正为两段式",
          d4 == p["robustness_v20"]["D4_decision_matrix"]["rule"]
          and "核对" in d4 and "不得重选 δ_design" in d4
          and "③ 拍板" not in d4)
    check("d4_rule_v20_void 记录作废原文与原因",
          "③ 拍板 δ_design" in p["d4_rule_v20_void"]["superseded_text"]
          and p["d4_rule_v20_void"]["reason"].startswith("步骤 ③"))
    check("two_stage_rule 与 conclusion_registry 入协议",
          "看数据前冻结" in p["two_stage_rule"]["stage_0_pre_data"]
          and "Phase 0 只产出" in p["two_stage_rule"]["stage_1_post_phase0"]
          and len([k for k in p["conclusion_registry"]
                   if k.startswith("L")]) == 3)
    check("timing_audit_v22 记录 3 项发现",
          p["timing_audit_v22"]["n_findings"] == 3
          and len(p["timing_audit_v22"]["findings"]) == 3)
    check("zero_compute_conclusion 定为 L2 且作废旧措辞",
          p["zero_compute_conclusion"]["level"]
          == "L2_no_confirmatory_conclusion"
          and "按 G_eq 如实结题" in p["zero_compute_conclusion"]["supersedes"])
    check("待拍板项补 Stage 0 时序说明",
          "Stage 0 看数据前拍板并冻结" in p["still_pending_decisions"][0])
    check("conclusion_scope 与 reporting_mandate_v22 补分级要求",
          "conclusion_registry 分级" in p["conclusion_scope"]["rule"]
          and "标注等级 L0 / L1 / L2" in p["reporting_mandate_v22"])
    check("P2 执行态 audit_version 更新为 v22 及后续",
          int(str(p["p2_execution_state"]["audit_version"]).lstrip("v")) >= 22)
    check("两个冻结 hash 未变",
          p["prereg_hash_unchanged"] == PREREG_V10_HASH == "dfe29ca653d5d60b"
          and L(os.path.join(P2, "prereg_p2.json"))["p2_prereg_hash"]
          == "85fa3ded8fbbf9ac")
    check("协议自带统计契约断言仍为 unchanged",
          p["statistical_contract"]["status"] == "unchanged")
    check("历史主入口守卫含 v21（复跑不得降级 v22）",
          all("[guard] 根目录协议已为" in open(os.path.join(HERE, f),
                                             encoding="utf-8").read()
              for f in ("main_v17.py", "main_v18.py", "main_v19.py",
                        "main_v20.py", "main_v21.py")))

    print("== P2 工程分级 ==")
    a = open(os.path.join(P2, "analyze_p2.py"), encoding="utf-8").read()
    check("分析输出 conclusion_registry 字段",
          '"conclusion_registry": {' in a and '"version": "v22"' in a)
    check("禁止在 L0/L2 声称真实栈结论",
          "不得在 L0/L2 声称任何真实栈结论" in a)
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    v = dry["what_was_verified"]
    check("dryrun 暴露 v22 等级与 L0 dryrun 级别",
          v["conclusion_registry_version"] == "v22"
          and v["conclusion_level"] == "L0_design_and_protocol_dryrun")
    check("dryrun lint all_passed 与 V26 仍 True",
          v["analysis_lint"]["all_passed"] is True
          and v["analysis_lint"]["V26"] is True)
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER",
          dry["SYNTHETIC_PLACEHOLDER"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))

    print("== 守门器与唯一交付（含 HTML）==")
    lint = run_narrative_lint()
    check("V23 叙述 lint 仍 compliant", lint["status"] == "compliant")
    check("canonical 动态读协议 v22 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 22
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)
    report = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
                  encoding="utf-8").read()
    check("唯一报告存在且声明唯一口径", "唯一对外报告" in report)
    check("唯一报告写明第二十二轮与 v22",
          "第二十二轮" in report and "v22" in report)
    check("唯一报告写明 47.55% / L2 / G_eq 作废",
          "47.55%" in report and "L2" in report and "旧措辞" in report)
    html = os.path.join(ROOT, "A_RSI_最终报告.html")
    check("HTML 报告存在", os.path.exists(html))
    if os.path.exists(html):
        h = open(html, encoding="utf-8").read()
        check("HTML 自包含（无外部 CSS/JS 引用）",
              "<style>" in h and "http://" not in h.split("<style>")[0]
              and 'src="http' not in h)
        check("HTML 含目录导航与关键章节",
              "目录" in h and "结论先行" in h and "第二十二轮" in h)
        check("HTML 内嵌证据图（base64）",
              "data:image/png;base64," in h)
        check("HTML 标注唯一口径与未重跑训练",
              "唯一对外" in h and "未重跑训练" in h)
    for fn in ("metrics_v22.json", "protocol_v22.json",
               "conclusion_registry_v22.json", "figure_v22_timing.png",
               "figure_v22_registry.png", "dashboard_v22.html"):
        check(f"artifact exists: {fn}",
              os.path.exists(os.path.join(V22, fn)))
    for fn in ("A_RSI_第二十二轮_拍板时序.png",
               "A_RSI_第二十二轮_结论等级.png"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(ROOT, fn)))
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包内顶层唯一报告",
              [x for x in n if x.endswith(".md") and "/" not in x]
              == ["A_RSI_最终报告.md"])
        check("成果包收录 v22 成果",
              "工程留痕/a_rsi_prototype/timing_registry_v22.py" in n
              and "工程留痕/a_rsi_prototype/results/v22/metrics_v22.json" in n
              and "图与证据卡/A_RSI_第二十二轮_拍板时序.png" in n)
        check("成果包收录 HTML 报告", "当前有效/A_RSI_最终报告.html" in n)
        check("成果包内协议为 v22 及后续",
              int(str(json.loads(z.read("当前有效/A_RSI_统一执行协议.json")
                                .decode())["version"]).lstrip("v")) >= 22)

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
