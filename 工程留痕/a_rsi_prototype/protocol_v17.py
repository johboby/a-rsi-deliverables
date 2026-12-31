"""A-RSI · 第十七轮：pre-flight 扩到 18 条

v16 的 16 条在 `protocol_v16.preflight_check_v16`。本轮新增 2 条，
专门把两项审查发现变成启动前的硬约束：

    P17 跨门隔离（F1）：G3 与 G_eq 阈值分别冻结，互不引用
    P18 se 口径隔离（F3）：CI 与 design_power 必须标注不同 basis

把 v16 配置喂进 v17 校验 → noncompliant，命中 P17/P18。
"""
from __future__ import annotations

import json
import os
from typing import Any

from audit_v17 import (FINDINGS, VERIFIED_OK, assert_statistical_contract_unchanged,
                       build_amendment_v17, build_protocol_v17, collect_v17,
                       decision_gate_tables, tier_verdict_audit,
                       verify_contract)
from protocol_v16 import PREFLIGHT_CHECKS_V16
from protocol_v16 import config_v16, preflight_check_v16
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

EXTRA_CHECKS = [
    {"id": "P17", "field": "decision_gates",
     "label": "G3/G_eq 两条门分别冻结、互不套用阈值（F1）"},
    {"id": "P18", "field": "analysis_se_basis",
     "label": "CI 与 design_power 的 se 口径分别标注（F3）"},
]
PREFLIGHT_CHECKS_V17 = list(PREFLIGHT_CHECKS_V16) + EXTRA_CHECKS


def config_v16_historical() -> dict:
    return config_v16()


def config_v17() -> dict:
    c = dict(config_v16())
    c.update({
        "decision_gates": {
            "G3_superiority": {"sigma_ci_upper_limit": 0.314016,
                               "n_conservative": None},
            "G_eq_equivalence": {"sigma_ci_upper_limit": None,
                                 "n_conservative": {"s_0.2626": 67,
                                                    "s_0.4635": 191,
                                                    "s_1.7282": 2536}},
            "separate": True,
        },
        "analysis_se_basis": {
            "ci": "样本配对差 sd / √n（t 分位数）",
            "design_power": "理论 σ_train 情景（正态分位数）",
            "not_a_conclusion": True,
            "on_mismatch": "W_SE_BASIS_MISMATCH",
        },
        "audit_version": "v17",
    })
    return c


def preflight_check_v17(config: dict[str, Any]) -> dict:
    base = preflight_check_v16(config)
    passed = list(base["passed"])
    violations = list(base["violations"])
    warnings = list(base["warnings"])

    def req(pid: str, cond: bool, kind: str = "missing_or_invalid") -> None:
        c = next(x for x in EXTRA_CHECKS if x["id"] == pid)
        if cond:
            passed.append(pid)
        else:
            violations.append({"id": pid, "field": c["field"],
                               "label": c["label"], "kind": kind})

    # P17 两条门隔离
    g = config.get("decision_gates")
    ok17 = False
    if isinstance(g, dict) and g.get("separate") is True:
        g3, ge = g.get("G3_superiority", {}), g.get("G_eq_equivalence", {})
        s3 = json.dumps(g3, ensure_ascii=False)
        se = json.dumps(ge, ensure_ascii=False)
        ok17 = (g3.get("sigma_ci_upper_limit") == 0.314016
                and g3.get("n_conservative") is None
                and ge.get("sigma_ci_upper_limit") is None
                and ge.get("n_conservative", {}).get("s_0.4635") == 191
                and "191" not in s3 and "0.314016" not in se)
    req("P17", ok17, kind="gate_threshold_mixed")

    # P18 se 口径隔离
    b = config.get("analysis_se_basis")
    ok18 = (isinstance(b, dict)
            and "样本" in str(b.get("ci", ""))
            and "理论 σ_train" in str(b.get("design_power", ""))
            and b.get("ci") != b.get("design_power")
            and b.get("not_a_conclusion") is True)
    req("P18", ok18, kind="se_basis_undeclared")

    return {
        "n_checks": len(PREFLIGHT_CHECKS_V17),
        "checks": PREFLIGHT_CHECKS_V17,
        "passed": passed, "violations": violations, "warnings": warnings,
        "status": "compliant" if not violations else "noncompliant",
        "v16_base_status": base["status"],
        "note": "P17/P18 为 v17 新增，把 F1 跨门隔离与 F3 se 口径隔离"
                "变成启动前硬约束",
    }


def collect() -> dict:
    d = collect_v17()
    p16 = preflight_check_v17(config_v16_historical())
    p17 = preflight_check_v17(config_v17())
    extra = [v["id"] for v in p16["violations"]
             if v["id"] in {"P17", "P18"}]
    d["preflight"] = {
        "n_checks": p17["n_checks"],
        "checks": PREFLIGHT_CHECKS_V17,
        "v16_config_status": p16["status"],
        "v16_violations": extra,
        "v17_config_status": p17["status"],
        "v17_passed": p17["passed"],
        "v17_warnings": p17["warnings"],
        "counterfactual": (
            f"把 v16 配置喂进 18 条 → noncompliant，命中 {extra}。"
            "v16 的 16 条管不到跨门阈值串用与 se 口径混用。"),
    }
    d["audit_version"] = "v17"
    return d
