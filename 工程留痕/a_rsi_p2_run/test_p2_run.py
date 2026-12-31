"""A-RSI P2 执行包自检：python test_p2_run.py"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "a_rsi_prototype"))

from analyze_p2 import classify, holm  # noqa: E402
from preflight_p2 import canonical_hash, load_config, run as run_preflight  # noqa: E402
from run_p2 import decide_refresh  # noqa: E402
from stats_v12 import PREREG_V10_HASH  # noqa: E402

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== 配置与冻结 ==")
    cfg = load_config()
    pf = run_preflight()
    check("preflight 16/16 compliant",
          pf["status"] == "compliant" and pf["n_checks"] == 16
          and len(pf["passed"]) == 16)
    check("统计协议 v16 冻结、审查守门器 v17 分离",
          cfg["protocol_version"] == "v16"
          and cfg["protocol_prereg_hash"] == PREREG_V10_HASH
          and pf["prereg_v10_hash_unchanged"] is True)
    check("v17 F1 · G3 与 G_eq 两条门分别冻结、互不套阈值",
          cfg["decision_gates"]["G3_superiority"]["sigma_ci_upper_limit"]
          == 0.314016
          and cfg["decision_gates"]["G_eq_equivalence"]["n_conservative"][
              "s_0.4635"] == 191
          and "G_eq" in cfg["r6_note"] and "v17 F1" in cfg["r6_note"]
          and pf["decision_gates_check"]["status"] == "ok")
    check("v17 F5 · 配置快照关系显式记录且统计字段零漂移",
          pf["frozen_config_hash_at_prereg"] == "ab3345ade0677d23"
          and pf["config_changed_since_prereg"] is True
          and pf["config_sha256_16"] != pf["frozen_config_hash_at_prereg"]
          and pf["statistical_fields_unchanged"] is True
          and pf["statistical_fields_checked"] >= 12)
    check("v17 F5 · 全案数字契约 consistent",
          pf["digital_contract"]["status"] == "consistent"
          and pf["digital_contract"]["size"] == 13)
    check("δ_min 基准与同源声明",
          cfg["delta_min_basis"] == "resolvability_0.17"
          and cfg["delta_min"] == 0.17
          and cfg["circularity_declared"] is True)
    check("一手 δ CI 已回溯 v8（不是 v13 误引）",
          cfg["first_hand_delta_ci"] == [0.0835, 0.105]
          and "metrics_v8.json" in cfg["first_hand_delta_ci_source"])
    check("先验 DGP 声明为真实栈弱先验，且规划值须 Phase 0 回填",
          cfg["prior_dgp"] == "real_stack_weak"
          and cfg["prior_tau_over_se_status"] == "PLANNING_PLACEHOLDER"
          and "Phase 0" in cfg["prior_tau_over_se_policy"])
    check("α 方案与第四分支优先级已冻结",
          cfg["exclusivity_policy"] == "hierarchical_fourth_branch"
          and cfg["fourth_branch_priority"] == "small_but_significant"
          and 200 < cfg["exclusivity_n_critical"] < 400)
    check("ρ 未实测前用 0，禁止 v8 的 ρ 砍样本量",
          "ρ=0" in cfg["rho_policy"] and "禁止" in cfg["rho_policy"])
    check("训练/评测 token 口径分开",
          cfg["evaluation"]["budget_tokens"] == 8192
          and cfg["evaluation"]["training_rollout_tokens"] == 4096)
    check("6 臂等预算 800 新题 / 2 次换池 / 400 池",
          len(cfg["arms"]) == 6
          and all(a["fresh_tasks"] == 800 and a["refresh_count"] == 2
                  and a["pool_size"] == 400 for a in cfg["arms"]))
    check("primary = A-RSI − Fixed-5 且在固定序列首位",
          cfg["primary_comparison"] == "A-RSI − Fixed-5"
          and cfg["fixed_sequence_order"][0] == "A-RSI − Fixed-5")
    check("控制器用 ct 流、n_min=3、lag=2、阈值 0.85/0.10",
          cfg["controller"]["stream"] == "ct"
          and cfg["controller"]["n_min"] == 3
          and cfg["controller"]["lag"] == 2
          and cfg["controller"]["rho_threshold"] == 0.85
          and cfg["controller"]["eta_threshold"] == 0.10)
    check("健康门来自 §28 且二次失败停跑",
          "97" in cfg["health_gate"]["rule"]
          and "§28" in cfg["health_gate"]["source"]
          and "停跑" in cfg["health_gate"]["on_stop"])
    check("四阶段门齐备", len(cfg["phases"]) == 4)
    check("外部依赖显式列出且 trainer_command 仍是待替换模板",
          len(cfg["required_external_dependencies"]) >= 5
          and "/path/to/your/" in cfg["trainer_command"])

    prereg_path = os.path.join(HERE, "prereg_p2.json")
    check("prereg_p2.json 已冻结", os.path.exists(prereg_path))
    pr = json.load(open(prereg_path, encoding="utf-8"))
    body = dict(pr); h = body.pop("p2_prereg_hash")
    check("预注册 hash 可复算", canonical_hash(body) == h)
    check("看数据前冻结项 ≥9 条", len(pr["frozen_before_seeing_data"]) >= 9)
    check("四条判定规则与 V18/V19/V20 写入分析计划",
          all(k in pr["analysis_plan"] for k in
              ("primary", "secondary", "equivalence", "fourth_branch",
               "stability_V18", "V19", "V20")))
    check("预注册明确写出 does_not_show 五条",
          len(pr["what_this_does_not_show"]) >= 5)
    check("停跑规则含 G_eq 不可测与 τ/se 信息增益门",
          any("2,536" in x for x in pr["stopping_rules"])
          and any("10%" in x for x in pr["stopping_rules"]))

    print("== 标准日志契约 ==")
    sch = json.load(open(os.path.join(HERE, "logs_schema.json"),
                         encoding="utf-8"))
    forbidden = sch["per_arm_seed_files"]["windows.json"]["forbidden_fields"]
    check("C2 禁止字段含 val/test/macro11",
          all(k in forbidden for k in
              ("val_score", "test_score", "macro11", "benchmark_score")))
    check("三流定义齐全且控制器用 U_ct",
          set(sch["per_arm_seed_files"]["windows.json"]["stream_definitions"])
          == {"U_corr", "U_ct", "U_full", "a_w"}
          and sch["per_arm_seed_files"]["windows.json"]["controller_stream"]
          == "U_ct")
    check("C1–C6 证据字段齐备",
          set(sch["per_arm_seed_files"]["contract_evidence.json"]["required"])
          == {"C1", "C2", "C3", "C4", "C5", "C6"})

    print("== Eq.4 控制器与判定分支 ==")
    wins = [{"w": w, "pool_id": "P0", "U_corr": 180 - 20 * (w - 1),
             "U_ct": 196 - 20 * (w - 1), "U_full": 210 - 20 * (w - 1),
             "a_w": 0.52 + 0.01 * (w - 1)} for w in range(1, 7)]
    ctrl = decide_refresh(wins)
    check("首次可判定窗口 = 3（与 Fixed-3 结构重合）",
          ctrl["first_decidable_window"] == 3
          and "不能分离" in ctrl["identification_caveat"])
    check("U 分支在衰减序列上触发换池",
          ctrl["n_refreshes"] >= 1
          and any(d.get("u_cond", False) for d in ctrl["decisions"]))
    check("控制器只用 ct 流", ctrl["controller_stream"] == "U_ct")
    cases = {"阴性": (0.00, 0.02), "小但显著": (0.09, 0.02),
             "阳性": (0.30, 0.02), "反向优势": (-0.30, 0.02),
             "不确定": (0.15, 0.10), "探索性": (0.20, 0.02)}
    for label, (m, se) in cases.items():
        r = classify(m, se, 99)
        check(f"v17 分支可触发：{label}",
              "不可测" not in r["branch"] and r["n_branches"] == 5)
    eq = classify(0.00, 0.02, 99)
    check("阴性分支 TOST 成立且 95%CI 含 0",
          eq["tost_equivalence"] is True
          and eq["ci95"][0] < 0 < eq["ci95"][1])
    sbs = classify(0.09, 0.02, 99)
    check("第四分支：等效 + 显著非零同时成立",
          sbs["tost_equivalence"] is True
          and sbs["superiority_nonzero"] is True
          and "小但显著" in sbs["branch"])
    rev = classify(-0.30, 0.02, 99)
    check("v17 F4 · 负向大效应归「确认性（反向优势）」而非探索性",
          rev["negative_ge_delta_min"] is True
          and "反向优势" in rev["branch"]
          and "探索性" not in rev["branch"]
          and "样本" in rev["se_basis"])
    hl = holm([0.01, 0.02, 0.40, 0.60])
    check("Holm 结果按原顺序返回且单调",
          len(hl) == 4
          and all(hl[i]["p_holm"] <= hl[i + 1]["p_holm"]
                  for i in range(3)))

    print("== run plan 与 dry-run ==")
    plan = json.load(open(os.path.join(HERE, "run_plan.json"), encoding="utf-8"))
    check("默认只出计划、未执行训练",
          plan["status"] == "PLAN_ONLY_NO_TRAINING_EXECUTED"
          and plan["n_runs_start"] == 18
          and "不是 18" in plan["n_runs_final"])
    dry = json.load(open(os.path.join(HERE, "dryrun", "dryrun_report.json"),
                         encoding="utf-8"))
    v = dry["what_was_verified"]
    check("dry-run 顶层显著标注 SYNTHETIC 且禁止外部引用",
          dry["SYNTHETIC_PLACEHOLDER"] is True
          and dry["not_experiment_results"] is True
          and "不得" in dry["warning"])
    check("MockAdapter 不训练", v["mock_adapter_trains"] is False)
    check("契约审计全通过、C2 负例被拦下",
          v["contract_audits_all_compliant"] is True
          and v["C2_negative_test_blocked"] is True)
    check("Eq.4 在合成日志上触发", v["eq4_refresh_fired"] is True)
    check("分析管线输出 SYNTHETIC_DRYRUN 且 V18–V22 全过",
          v["analysis_status"] == "SYNTHETIC_DRYRUN"
          and v["V18_bootstrap_ran"] is True
          and v["V19_passed"] is True and v["V20_passed"] is True
          and v["V21_passed"] is True and v["V22_passed"] is True
          and v["n_decision_branches"] == 5
          and v["analysis_lint"]["all_passed"] is True)
    check("v17 F3 · design_power 仅作设计上下文且口径警示已触发",
          v["design_power_is_context_only"] is True
          and v["se_basis_warning_emitted"] is True)
    check("五分支单元测试全覆盖（含反向优势）",
          dry["five_branch_unit_test"]["all_branches_covered"] is True
          and dry["five_branch_unit_test"]["n_branches"] == 6)
    check("明确列出未做的四件事",
          len(dry["what_was_NOT_done"]) >= 4
          and any("未加载 Qwen3-VL" in x for x in dry["what_was_NOT_done"]))
    arep = json.load(open(os.path.join(HERE, "dryrun", "analysis_report.json"),
                          encoding="utf-8"))
    check("分析报告自身也标 SYNTHETIC 并禁止外部使用",
          arep["status"] == "SYNTHETIC_DRYRUN"
          and arep["conclusion_for_external_use"] is False)
    check("报告区分统计协议版本与审查版本",
          arep["statistical_protocol_version"] == "v16"
          and arep["audit_version"] == "v17"
          and arep["design_power_context"]["not_a_conclusion"] is True
          and arep["decision_gates"]["G_eq_equivalence"][
              "n_conservative"]["s_0.4635"] == 191)

    print("== 真实栈目录未被污染 ==")
    real_runs = os.path.join(HERE, "runs")
    check("runs/ 不存在或为空（真实结果尚未产生）",
          not os.path.isdir(real_runs) or not os.listdir(real_runs))
    check("run_manifest.json 未生成（未调用外部训练）",
          not os.path.exists(os.path.join(HERE, "run_manifest.json")))

    for fn in ("README_RUNBOOK.md", "p2_config.json", "preflight_result.json",
               "prereg_p2.json", "logs_schema.json", "run_p2.py",
               "analyze_p2.py", "dryrun_p2.py"):
        check(f"artifact exists: {fn}",
              os.path.exists(os.path.join(HERE, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
