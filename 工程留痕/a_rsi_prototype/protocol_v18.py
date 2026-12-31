"""A-RSI · 第十八轮：pre-flight 扩到 20 条

v17 的 18 条在 `protocol_v17.preflight_check_v17`。本轮新增 2 条：

    P19 δ_design 隔离（R1）：必须由 δ_min 派生、看数据前拍板、不得来自 v8 原型
                            或 Phase 0；Phase 0 不得判定 δ_true
    P20 叙述同步（R3）：当前有效 JSON 的字符串字段不得含陈旧内嵌数字

把 v17 配置喂进 20 条 → noncompliant，命中 P19/P20。
"""
from __future__ import annotations

import json
import os
from typing import Any

from audit_v18 import (DELTA_DESIGN, DELTA_MIN, collect_v18,
                       scan_json_string_numbers)
from protocol_v17 import PREFLIGHT_CHECKS_V17, config_v17, preflight_check_v17

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

EXTRA_CHECKS = [
    {"id": "P19", "field": "delta_design",
     "label": "δ_design 由 δ_min 派生、看数据前拍板、非 v8 原型/Phase 0 来源（R1）"},
    {"id": "P20", "field": "narrative_sync",
     "label": "当前有效 JSON 字符串字段无陈旧内嵌数字（R3 / V23）"},
]
PREFLIGHT_CHECKS_V18 = list(PREFLIGHT_CHECKS_V17) + EXTRA_CHECKS


STALE_IN_CONFIG = ["C+ 400", "第四分支", "第四判定",
                   "V18/V19/V20 三项", "Phase 0 实测后确认 δ_true"]


def _config_string_drift(config: dict) -> list[str]:
    """扫传入配置对象自身的字符串值（含嵌套），找陈旧内嵌数字。"""
    hits: list[str] = []

    def walk(o: Any, path: str = "") -> None:
        if isinstance(o, str):
            for ph in STALE_IN_CONFIG:
                if ph in o:
                    hits.append(f"{path}: {ph}")
        elif isinstance(o, dict):
            for k, v in o.items():
                walk(v, path + "/" + k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, path + f"[{i}]")
    walk(config)
    return hits


def config_v17_historical() -> dict:
    """模拟 v17 时态：缺 δ_design，且 phases 里残留未同步的旧叙述。"""
    c = dict(config_v17())
    c["phases"] = [
        {"phase": 1, "gate": "δ_true≈0.0942→C+ 400 选档"},
        {"phase": 3, "name": "固定序列 + TOST + 第四分支分析",
         "gate": "V18/V19/V20 三项 lint 全过"},
    ]
    c["still_pending_decisions"] = ["Phase 0 实测后确认 δ_true 是否非零"]
    return c


def config_v18() -> dict:
    c = dict(config_v17())
    c.update({
        "delta_design": DELTA_DESIGN,
        "delta_design_source": "δ_min / 2",
        "delta_design_status": "PENDING_DECISION_HIGHEST_PRIORITY",
        "delta_design_derived_from_delta_min": True,
        "delta_design_not_from_v8": True,
        "phase0_must_not_decide_delta": True,
        "budget_selection_rule": "n* = n(δ_design, σ_CI_upper)，单点决定",
        "narrative_sync": True,
        "audit_version": "v18",
    })
    return c


def preflight_check_v18(config: dict[str, Any]) -> dict:
    base = preflight_check_v17(config)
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

    # P19 δ_design 隔离
    ok19 = (config.get("delta_design") == DELTA_DESIGN
            and abs(DELTA_DESIGN - DELTA_MIN / 2) < 1e-12
            and config.get("delta_design_derived_from_delta_min") is True
            and config.get("delta_design_not_from_v8") is True
            and config.get("phase0_must_not_decide_delta") is True
            and "δ_min" in str(config.get("delta_design_source", ""))
            and "v8" not in str(config.get("delta_design_source", ""))
            and "单点" in str(config.get("budget_selection_rule", "")))
    req("P19", ok19, kind="delta_design_provenance_or_phase0_circularity")

    # P20 当前有效 JSON 无陈旧内嵌数字：磁盘 + 传入配置自身
    drift = scan_json_string_numbers()
    n_current = drift["by_scope"].get("current", 0)
    cfg_hits = _config_string_drift(config)
    ok20 = (config.get("narrative_sync") is True
            and n_current == 0 and not cfg_hits)
    req("P20", ok20, kind="json_string_number_drift")

    return {
        "n_checks": len(PREFLIGHT_CHECKS_V18),
        "checks": PREFLIGHT_CHECKS_V18,
        "passed": passed, "violations": violations, "warnings": warnings,
        "status": "compliant" if not violations else "noncompliant",
        "v17_base_status": base["status"],
        "drift_by_scope": drift["by_scope"],
        "config_string_hits": cfg_hits,
        "note": "P19/P20 为 v18 新增，把 R1 循环依赖与 R3 叙述同步"
                "变成启动前硬约束",
    }


def collect() -> dict:
    d = collect_v18()
    p17 = preflight_check_v18(config_v17_historical())
    p18 = preflight_check_v18(config_v18())
    extra = [v["id"] for v in p17["violations"]
             if v["id"] in {"P19", "P20"}]
    d["preflight"] = {
        "n_checks": p18["n_checks"],
        "checks": PREFLIGHT_CHECKS_V18,
        "v17_config_status": p17["status"],
        "v17_violations": extra,
        "v18_config_status": p18["status"],
        "v18_passed": p18["passed"],
        "drift_by_scope": p18["drift_by_scope"],
        "counterfactual": (
            f"把 v17 配置喂进 20 条 → noncompliant，命中 {extra}。"
            "v17 的 18 条管不到 δ_design 来源与 JSON 字符串内嵌数字。"),
    }
    d["audit_version"] = "v18"
    return d
