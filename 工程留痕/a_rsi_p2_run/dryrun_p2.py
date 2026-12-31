"""A-RSI P2 端到端 dry-run（不训练、不评测、不产生任何真实结论）。

    python dryrun_p2.py

目的：证明「真实栈训练脚本一旦按 logs_schema.json 落盘，本执行包的
编排 → 契约审计 → Eq.4 控制器 → 固定序列/TOST/第四分支分析 → V18/V19/V20 lint」
整条链路能处理**真实格式的数据**，而不是只有解析式玩具 Learner 能跑。

    !!! 所有数值都是合成占位数据，仅用于触发管线各分支， !!!
    !!! 不是 A-RSI 的实验结果，不得引用、不得写进任何报告。 !!!

产物落在 dryrun/ 子目录，不污染 runs/（真实结果目录）。
"""
from __future__ import annotations

import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "a_rsi_prototype"))

from analyze_p2 import analyze, classify, holm  # noqa: E402
from run_p2 import MockAdapter, audit_logs, decide_refresh  # noqa: E402

BENCHMARKS = ["ChartQA", "MMMU", "MMMU-Pro", "MathVerse", "MathVision",
              "VisNumBench", "MMSI", "PhyX-MC", "SCEMQA-MC", "AI2D", "DocVQA"]
ARMS = ["A-RSI", "Fixed-2", "Fixed-3", "Fixed-4", "Fixed-5", "Randomized"]
SEEDS = [101, 202, 303]
SYNTHETIC_TAG = "SYNTHETIC_PLACEHOLDER — NOT EXPERIMENT RESULTS"


def synth_windows(arm: str, seed: int) -> dict:
    """构造 6 个窗口的三流日志；U_ct 衰减以触发 Eq.4 的 U 分支（管线自检）。"""
    windows = []
    base = 196
    for w in range(1, 7):
        # 每窗口 −20：w3/w1=156/196=0.796 ≤0.85，触发 Eq.4 的 U 分支
        # （管线自检用，不是论文的实测 U_w 序列）
        u_corr = max(40, base - 20 * (w - 1) - seed % 5)
        u_ct = u_corr + 14
        u_full = u_ct + 12
        windows.append({
            "w": w, "pool_id": "P0",
            "U_corr": u_corr, "U_ct": u_ct, "U_full": u_full,
            "a_w": round(0.52 + 0.012 * (w - 1), 4),
            "optimizer_steps_ok": 100, "out_of": 100,
            "reward_components": {"correctness": 0.6, "termination": 0.3,
                                  "format": 0.1},
        })
    return {"arm_id": arm, "seed": seed, "pool_spec": {"pool_size": 400},
            "training_rollout_tokens": 4096,
            "synthetic": True, "synthetic_tag": SYNTHETIC_TAG,
            "windows": windows}


def synth_eval(arm: str, seed: int, arm_idx: int) -> dict:
    """中性占位终点：刻意让主对比差接近 0，不构造任何看似真实的效应量。"""
    diffs = {101: 0.0003, 202: -0.0002, 303: 0.0001}
    macro11 = (58.6800 + 0.0002 * arm_idx + 0.0001 * seed % 7
               + (diffs[seed] if arm == "A-RSI" else 0.0))
    return {
        "arm_id": arm, "seed": seed, "synthetic": True,
        "synthetic_tag": SYNTHETIC_TAG,
        "macro11": round(macro11, 6),
        "per_benchmark": {b: round(macro11, 6) for b in BENCHMARKS},
        "eval_tokens": 8192, "n_benchmarks": 11,
    }


def synth_contract(arm: str, seed: int) -> dict:
    return {
        "synthetic": True, "synthetic_tag": SYNTHETIC_TAG,
        "C1": {"solver_name": "independent_symbolic_solver",
               "solver_version": "dryrun-0", "n_recomputed": 1000,
               "n_consistent": 1000, "isolation_from_model_predictions": True},
        "C2": {"log_field_audit_passed": True, "forbidden_fields_found": []},
        "C3": {"program_library_version": "dryrun-0",
               "task_generation_contract_hash": "dryrun", "renderer_version": "dryrun-0"},
        "C4": {"reward_property_checks": 4, "refresh_property_checks": 4,
               "n_passed": 4, "n_total": 4},
        "C5": {"n_sampled": 1000, "n_consistent": 1000,
               "independent_solver": "dryrun_symbolic",
               "audit_scope": "generated reference answers"},
        "C6": {"external_training_examples": 0, "human_answer_labels": False,
               "data_flow_proof": "dryrun placeholder"},
    }


def write_runs(root: str) -> None:
    if os.path.exists(root):
        shutil.rmtree(root)
    for i, arm in enumerate(ARMS):
        for seed in SEEDS:
            d = os.path.join(root, arm, f"seed_{seed}")
            os.makedirs(d, exist_ok=True)
            for name, obj in (("windows.json", synth_windows(arm, seed)),
                              ("eval.json", synth_eval(arm, seed, i)),
                              ("contract_evidence.json", synth_contract(arm, seed))):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    json.dump(obj, f, ensure_ascii=False, indent=2)


def unit_test_five_branches() -> dict:
    """显式构造 (mean, se) 验证 v17 五条判定规则 + 不确定分支。

    这是单元测试，不是实验；数值只是为了让 CI 落进各分支。
    v17 F4 新增：负向 ≥δ_min 的大效应须归「确认性（反向优势）」。
    """
    cases = [
        ("确认性（阴性）：等效性成立", 0.00, 0.02),
        ("确认性（小但显著）：δ 可靠非零但 < δ_min", 0.09, 0.02),
        ("确认性（阳性）：优势 ≥ δ_min", 0.30, 0.02),
        ("确认性（反向优势）：对照策略显著更优 ≥ δ_min", -0.30, 0.02),
        ("不确定", 0.15, 0.10),
        ("探索性：显著非零但 90%CI 跨等效边界", 0.20, 0.02),
    ]
    rows = []
    for label, mean, se in cases:
        r = classify(mean, se, df=99)
        rows.append({"expected_prefix": label.split("：")[0],
                     "actual": r["branch"], "ci90": r["ci90"],
                     "ci95": r["ci95"], "match": r["branch"].startswith(
                         label.split("：")[0])})
    return {"kind": "UNIT_TEST_NOT_EXPERIMENT", "cases": rows,
            "all_branches_covered": all(r["match"] for r in rows),
            "n_branches": len(rows)}


def main() -> None:
    dry = os.path.join(HERE, "dryrun")
    runs = os.path.join(dry, "runs")
    os.makedirs(dry, exist_ok=True)
    write_runs(runs)

    # 1) 编排层：MockAdapter 明确不训练
    mock_results = [MockAdapter().run_arm({"arm_id": a}, s,
                                          os.path.join(runs, a, f"seed_{s}"),
                                          {}) for a in ARMS for s in SEEDS]

    # 2) 契约 + 控制器（逐臂）
    unit_audits = {}
    for a in ARMS:
        d = os.path.join(runs, a, f"seed_{SEEDS[0]}")
        w = json.load(open(os.path.join(d, "windows.json"), encoding="utf-8"))
        e = json.load(open(os.path.join(d, "eval.json"), encoding="utf-8"))
        c = json.load(open(os.path.join(d, "contract_evidence.json"),
                           encoding="utf-8"))
        unit_audits[a] = {
            "contract": audit_logs(w, e, c),
            "controller": {"n_refreshes": decide_refresh(w["windows"])["n_refreshes"],
                           "first_decidable_window": 3,
                           "stream": "U_ct"},
        }

    # 3) 分析层（输入是合成日志，输出会被标注 SYNTHETIC_DRYRUN）
    rep = analyze(runs)
    ap = os.path.join(dry, "analysis_report.json")
    with open(ap, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)

    # 4) 负例：故意注入 val/test 字段，验证 C2 会拦下
    bad = os.path.join(runs, "Fixed-5", "seed_101", "windows.json")
    wb = json.load(open(bad, encoding="utf-8"))
    wb["windows"][0]["val_score"] = 0.61
    wb2 = json.load(open(os.path.join(runs, "Fixed-5", "seed_101", "eval.json"),
                         encoding="utf-8"))
    cb = json.load(open(os.path.join(runs, "Fixed-5", "seed_101",
                                    "contract_evidence.json"), encoding="utf-8"))
    negative = audit_logs(wb, wb2, cb)
    # 还原
    del wb["windows"][0]["val_score"]
    with open(bad, "w", encoding="utf-8") as f:
        json.dump(wb, f, ensure_ascii=False, indent=2)

    # 5) Holm 自检
    holm_demo = holm([0.01, 0.02, 0.40, 0.60])

    out = {
        "schema": "A-RSI P2 dry-run report",
        "status": "SYNTHETIC_DRYRUN",
        "SYNTHETIC_PLACEHOLDER": True,
        "not_experiment_results": True,
        "warning": "本文件所有数值均为合成占位数据，只用于验证接口、字段、"
                   "判定分支与审计拦截；不得当作 A-RSI 的实验结论、不得引用",
        "purpose": "证明真实栈训练脚本按 logs_schema.json 落盘后，"
                   "本执行包全链路可处理真实格式数据",
        "what_was_verified": {
            "n_mock_runs_dispatched": len(mock_results),
            "mock_adapter_trains": False,
            "n_arms": len(ARMS), "n_seeds": len(SEEDS),
            "contract_audits_all_compliant": all(
                v["contract"]["compliant"] for v in unit_audits.values()),
            "eq4_controller_stream": "U_ct",
            "eq4_refresh_fired": any(v["controller"]["n_refreshes"] > 0
                                     for v in unit_audits.values()),
            "analysis_status": rep.get("status"),
            "analysis_lint": rep.get("lint"),
            "V18_bootstrap_ran": rep.get("V18_conclusion_stability") is not None,
            "V19_passed": rep.get("V19_first_hand_ci_provenance", {}).get("passed"),
            "V20_passed": rep.get("V20_system_contract", {}).get("passed"),
            "V21_passed": rep.get("lint", {}).get("V21"),
            "V22_passed": rep.get("lint", {}).get("V22"),
            "n_decision_branches": rep.get("classification_v17", {}).get("n_branches"),
            "n_branches_total": rep.get("classification_v17", {}).get("n_branches_total"),
            "coverage_residual_rate":
                rep.get("V25_coverage_residual", {}).get("rate"),
            "V25_passed": rep.get("lint", {}).get("V25"),
            "six_cell_distribution":
                rep.get("V25_coverage_residual", {}).get("cell_distribution"),
            "cells_observed":
                rep.get("V25_coverage_residual", {}).get("cells_observed"),
            "V26_passed": rep.get("lint", {}).get("V26"),
            "six_cell_partition_sum":
                rep.get("V26_six_cell_partition", {}).get("sum"),
            "estimand_contract_version":
                rep.get("estimand_contract", {}).get("version"),
            "headline_estimand_status":
                rep.get("estimand_contract", {}).get(
                    "headline_estimand", {}).get("status"),
            "seed_coverage_rate": rep.get("seed_coverage", {}).get("coverage_rate"),
            "seed_coverage_warning":
                (rep.get("seed_coverage_warning") or {}).get("code"),
            "secondary_conclusion_status":
                rep.get("secondary", {}).get("conclusion_status"),
            "family_error_context_present": "family_error_context" in rep,
            "conclusion_registry_version":
                rep.get("conclusion_registry", {}).get("version"),
            "conclusion_level":
                rep.get("conclusion_registry", {}).get("level"),
            "se_basis_warning_emitted":
                rep.get("se_basis_consistency_warning", {}).get("code")
                == "W_SE_BASIS_MISMATCH" if isinstance(
                    rep.get("se_basis_consistency_warning"), dict) else False,
            "design_power_is_context_only":
                rep.get("design_power_context", {}).get("not_a_conclusion") is True,
            "C2_negative_test_blocked": not negative["compliant"],
            "C2_negative_test_violations": negative["violations"],
        },
        "holm_unit_test": {"kind": "UNIT_TEST_NOT_EXPERIMENT",
                           "rows": holm_demo},
        "five_branch_unit_test": unit_test_five_branches(),
        "unit_audits": unit_audits,
        "what_was_NOT_done": [
            "未加载 Qwen3-VL-8B 权重", "未运行 GRPO 训练",
            "未跑 11 套基准评测", "未产生任何真实 Macro11 数值",
            "未验证 A-RSI 或 Fixed-5 的相对优劣",
        ],
        "next_step": "把 p2_config.trainer_command 换成真实训练入口，"
                     "按 README_RUNBOOK.md 的 Phase 0–3 执行",
    }
    with open(os.path.join(dry, "dryrun_report.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(json.dumps({"status": out["status"],
                      "verified": out["what_was_verified"],
                      "holm_ok": all(isinstance(r["reject"], bool)
                                     for r in holm_demo),
                      "five_branches_ok":
                          out["five_branch_unit_test"]["all_branches_covered"],
                      "n_cases": out["five_branch_unit_test"]["n_branches"]},
                     ensure_ascii=False, indent=2))
    print("\n" + out["warning"])


if __name__ == "__main__":
    main()
