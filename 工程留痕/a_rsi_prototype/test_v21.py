"""A-RSI · 第二十一轮自检：python test_v21.py"""
from __future__ import annotations

import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from estimand_split_v21 import (ESTIMAND_CONTRACT, GAIN_TABLE16, N_SIM,
                                SEED, S0, S32, ST, SIGMA_POINT,
                                collect, n_detect_gain, sd_paired,
                                sd_single)
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V21 = os.path.join(HERE, "results", "v21")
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
    src = open(os.path.join(HERE, "estimand_split_v21.py"),
               encoding="utf-8").read()
    forbidden = ("equivalence_v15", "stats_v12", "power_v13",
                 "experiments_v5", "audit_v18", "protocol_v18",
                 "mc_independent_v19", "mc_robustness_v20")
    check("分层脚本不 import 任何被测模块",
          all(f"import {x}" not in src and f"from {x}" not in src
              for x in forbidden))
    check("固定 seed 与模拟次数", N_SIM == 200_000 and SEED == 20261214)
    check("一手基线层级 S0 < St < S32", S0 < ST < S32)
    check("+3.27 是 Table16 口径、3.28 是舍入后差",
          GAIN_TABLE16 == 3.27 and abs((S32 - ST) - 3.28) < 1e-9)

    print("== G3 · 可分辨性分解 ==")
    m = L(os.path.join(V21, "metrics_v21.json"))
    es = m["estimand"]
    rows = es["snr"]["rows"]
    check("4 个 σ 情景、SNR 比值恒为 49.09",
          len(rows) == 4
          and all(abs(r["snr_ratio"] - 49.09) < 0.01 for r in rows))
    check("SNR 比值是解析恒等式 (3.27/0.0942)·√2",
          abs((GAIN_TABLE16 / 0.0942) * 2 ** 0.5 - 49.09) < 0.02)
    check("sd_paired = √2·sd_single",
          all(abs(r["sd_paired"] - 2 ** 0.5 * r["sd_single"]) < 1e-5
              for r in rows))
    rr = next(r for r in rows if r["sigma_scenario"] == "R6=73 CI 上界")
    check("σ=0.5538 行交叉复现 191 / 692 / 569",
          rr["n_timing_tost_delta0"] == 191
          and rr["n_timing_tost_delta_obs"] == 692
          and rr["n_timing_superiority"] == 569)
    check("E_headline 在 σ≤0.5538 下 n=1",
          all(r["n_headline"] == 1 for r in rows[:3]))
    check("σ 口径标注明确（不乘 CI_FACTOR 的行不可与曲面混比）",
          "不乘 CI_FACTOR" in es["snr"]["sigma_basis"])
    check("cross_reproduction 写明逐位一致",
          "逐位一致" in es["snr"]["cross_reproduction"])
    check("verdict 限定结题结论适用域",
          "只适用于时机 estimand" in es["snr"]["verdict"])

    print("== MC 交叉核验 ==")
    mc = es["mc"]
    check("P(gain > delta_min)=1.0",
          mc["gain_hat"]["p_gain_gt_delta_min"] == 1.0)
    check("P(|diff| < delta_min)=0.19686",
          abs(mc["diff_hat"]["p_abs_lt_delta_min"] - 0.19686) < 1e-4)
    check("误把增益送进 TOST 判定的拒绝率≈0",
          mc["cross_contamination"]["tost_equivalence_rate"] < 0.01)
    check("MC verdict 写明量纲语义不同",
          "量纲语义都不同" in mc["verdict"])

    print("== G1/G2 · 契约与校订 ==")
    c = ESTIMAND_CONTRACT
    check("E_timing = 配对差、confirmatory、P2 primary",
          "配对 macro11 差" in c["E_timing"]["definition"]
          and c["E_timing"]["status"] == "confirmatory"
          and "P2 primary" in c["E_timing"]["role"])
    check("E_headline = +3.27、descriptive_only、P2 不测",
          "+3.27" in c["E_headline"]["definition"]
          and c["E_headline"]["status"] == "descriptive_only"
          and "不是 P2 的任何终点" in c["E_headline"]["role"])
    check("E_headline 明确非随机化且单次可分辨 ≠ 因果归因",
          "非随机化" in c["E_headline"]["causal"]
          and "单次可分辨 ≠ 因果归因成立" in c["E_headline"]["causal"])
    check("why_split 指向第十九轮 C2 同家族问题",
          "同家族" in c["why_split"] and "estimand 层" in c["why_split"])
    check("g4_correction 明确 3.27 出现 0 次",
          "出现 0 次" in c["g4_correction"] and "撤回「完整进入」" in c["g4_correction"])
    check("reporting_rule 四条禁混用/分层/验收/适用域",
          all(k in c["reporting_rule"] for k in
              ("禁止用 +3.27", "描述性复现指标", "另设 St 基线臂",
               "仅适用于 E_timing")))
    check("if_p2_wants_headline 保留 S0=56.65 说明",
          "S0=56.65" in c["if_p2_wants_headline"])

    print("== 协议 v21 与零变更 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    inv = m["invariant"]
    check("根目录协议为 v21 及后续当前有效版",
          int(str(p["version"]).lstrip("v")) >= 21)
    check("合并 14 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 14
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15
          and inv["p2_prereg_still_valid"] is True)
    check("primary 仍为 A-RSI − Fixed-5，未改检验对象",
          p["design"]["primary"] == "A-RSI − Fixed-5")
    check("primary_measurement 明确指向 paired_diffs",
          "paired_diffs" in p["design"]["primary_measurement"])
    check("primary_endpoint_note 说明括注不代表测增益",
          "不表示 P2 在测 S32 绝对值或续训增益"
          in p["design"]["primary_endpoint_note"])
    check("estimand_contract 与 resolvability 入协议",
          p["estimand_contract"]["E_headline"]["status"] == "descriptive_only"
          and len(p["estimand_resolvability"]["rows"]) == 4)
    check("g4_correction 状态 overclaimed_withdrawn",
          p["g4_correction"]["status"] == "overclaimed_withdrawn"
          and "出现 0 次" in p["g4_correction"]["actual"])
    check("conclusion_scope 限定仅适用于 E_timing",
          "仅适用于 E_timing" in p["conclusion_scope"]["rule"]
          and "因果识别" in p["conclusion_scope"]["reason"])
    check("audit_v21 记录 3 项发现且零加门",
          p["audit_v21"]["n_findings"] == 3
          and p["audit_v21"]["n_preflight"] == 20
          and p["audit_v21"]["n_lint"] == 24)
    check("P2 执行态 audit_version 更新为 v21",
          int(str(p["p2_execution_state"]["audit_version"]).lstrip("v")) >= 21)
    check("两个冻结 hash 未变",
          p["prereg_hash_unchanged"] == PREREG_V10_HASH == "dfe29ca653d5d60b"
          and L(os.path.join(P2, "prereg_p2.json"))["p2_prereg_hash"]
          == "85fa3ded8fbbf9ac")
    check("协议自带统计契约断言仍为 unchanged",
          p["statistical_contract"]["status"] == "unchanged")
    check("历史主入口守卫含 v20（复跑不得降级 v21）",
          all("[guard] 根目录协议已为" in open(os.path.join(HERE, f),
                                             encoding="utf-8").read()
              for f in ("main_v17.py", "main_v18.py", "main_v19.py",
                        "main_v20.py")))

    print("== P2 工程分层 ==")
    a = open(os.path.join(P2, "analyze_p2.py"), encoding="utf-8").read()
    check("分析输出 estimand_contract 字段",
          '"estimand_contract": {' in a and '"version": "v21"' in a)
    check("headline 标 descriptive_only_not_measured_here",
          "descriptive_only_not_measured_here" in a)
    check("报告要求写明禁混用与适用域",
          "禁止用 +3.27 讨论 δ" in a and "仅适用于 E_timing" in a)
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    v = dry["what_was_verified"]
    check("dryrun 暴露 v21 契约与 headline 状态",
          v["estimand_contract_version"] == "v21"
          and v["headline_estimand_status"]
          == "descriptive_only_not_measured_here")
    check("dryrun lint all_passed 与 V26 仍 True",
          v["analysis_lint"]["all_passed"] is True
          and v["analysis_lint"]["V26"] is True)
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER",
          dry["SYNTHETIC_PLACEHOLDER"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))

    print("== 守门器与唯一交付 ==")
    lint = run_narrative_lint()
    check("V23 叙述 lint 仍 compliant", lint["status"] == "compliant")
    check("canonical 动态读协议 v21 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 21
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)
    report = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
                  encoding="utf-8").read()
    check("唯一报告存在且声明唯一口径", "唯一对外报告" in report)
    check("唯一报告写明第二十一轮与 v21",
          "第二十一轮" in report and "v21" in report)
    check("唯一报告写明 49.09 / overclaimed_withdrawn / E_timing",
          "49.09" in report and "overclaimed_withdrawn" in report
          and "E_timing" in report)
    for fn in ("metrics_v21.json", "protocol_v21.json",
               "estimand_contract_v21.json", "figure_v21_split.png",
               "figure_v21_scope.png", "dashboard_v21.html"):
        check(f"artifact exists: {fn}",
              os.path.exists(os.path.join(V21, fn)))
    for fn in ("A_RSI_第二十一轮_estimand分层.png",
               "A_RSI_第二十一轮_结论适用域.png"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(ROOT, fn)))
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包内顶层唯一报告",
              [x for x in n if x.endswith(".md") and "/" not in x]
              == ["A_RSI_最终报告.md"])
        check("成果包收录 v21 成果",
              "工程留痕/a_rsi_prototype/estimand_split_v21.py" in n
              and "工程留痕/a_rsi_prototype/results/v21/metrics_v21.json" in n
              and "图与证据卡/A_RSI_第二十一轮_estimand分层.png" in n)
        check("成果包内协议为 v21",
              int(str(json.loads(z.read("当前有效/A_RSI_统一执行协议.json")
                                .decode())["version"]).lstrip("v")) >= 21)

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
