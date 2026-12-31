"""A-RSI · 第十六轮：pre-flight 扩到 16 条，并汇总 v16 结果

v15 的 12 条在 `protocol_v15.preflight_check`。本轮新增 4 条，专门拦截
本轮查出的三类问题：

    P13 先验 DGP 来源（v8 原型 vs 真实栈，G3）
    P14 互斥临界 n（档位 >206 时必须声明 α 方案，G2）
    P15 第四判定分支优先级（「小但显著」，G2）
    P16 系统契约 C1–C6 冻结（G4）

把 v15 配置喂进 v16 校验 → noncompliant，命中 P13/P14/P15/P16。
"""
from __future__ import annotations

from typing import Any

from audit_v16 import (SYSTEM_CONTRACT_CHECKS, abs_contract_alignment,
                       alpha_allocation_options, build_amendment_v16,
                       build_protocol_v16, delta_ci_audit,
                       exclusivity_boundary, expected_conclusion_mix,
                       joint_rejection_mc, prior_transfer_audit)
from equivalence_v15 import OBSERVED_DELTA
from protocol_v15 import PREFLIGHT_CHECKS as V15_CHECKS
from protocol_v15 import config_v15, preflight_check as v15_preflight
from stats_v12 import PREREG_V10_HASH

EXTRA_CHECKS = [
    {"id": "P13", "field": "prior_dgp", "label": "先验 DGP 来源与 τ/se 判据已声明"},
    {"id": "P14", "field": "exclusivity_policy",
     "label": "档位 >206 臂时互斥边界与 α 方案已声明"},
    {"id": "P15", "field": "fourth_branch_priority",
     "label": "「小但显著」第四分支优先级已冻结"},
    {"id": "P16", "field": "system_contract",
     "label": "系统契约 C1–C6 已冻结并随主结果交付"},
]
PREFLIGHT_CHECKS_V16 = list(V15_CHECKS) + EXTRA_CHECKS

VALID_PRIOR_DGP = {"v8_prototype_only", "real_stack_weak", "declared_external"}
VALID_ALPHA_POLICY = {"split_0.025", "hierarchical_fourth_branch"}
VALID_PRIORITY = {"equivalence_first", "superiority_first",
                  "small_but_significant"}


def config_v15_historical() -> dict:
    """v15 配置：在 v16 的 4 条新检查上全部缺失。"""
    return config_v15()


def config_v16() -> dict:
    c = dict(config_v15())
    c.update({
        "prior_dgp": "real_stack_weak",
        "prior_tau_over_se": 1.04,
        "first_hand_delta_ci": [0.0835, 0.105],
        "exclusivity_policy": "split_0.025",
        "exclusivity_n_critical": 280.1,
        "fourth_branch_priority": "small_but_significant",
        "system_contract": {x["id"]: True for x in SYSTEM_CONTRACT_CHECKS},
    })
    return c


def preflight_check_v16(config: dict[str, Any]) -> dict:
    """16 条启动前校验 = v15 的 12 条 + v16 的 4 条。"""
    base = v15_preflight(config)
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

    # P13 先验 DGP
    dgp = config.get("prior_dgp")
    tau_ratio = config.get("prior_tau_over_se")
    req("P13", dgp in VALID_PRIOR_DGP
        and isinstance(tau_ratio, (int, float)) and tau_ratio > 0,
        kind="undeclared_prior_dgp")
    if dgp == "v8_prototype_only":
        warnings.append({"id": "P13", "kind": "non_transferable_prior",
                         "note": "v8 原型先验与真实栈 sd 差 52.7 倍，不可迁移"})
    # 一手 CI 溯源（并入 P13 的 warning）
    ci = config.get("first_hand_delta_ci")
    if ci != [0.0835, 0.105]:
        warnings.append({"id": "P13", "kind": "stale_delta_ci",
                         "note": "δ CI 应为 v8 一手 [0.0835,0.105]，"
                                 "v13–v15 的 [0.0752,0.1130] 作废"})

    # P14 互斥边界
    policy = config.get("exclusivity_policy")
    ncrit = config.get("exclusivity_n_critical")
    req("P14", policy in VALID_ALPHA_POLICY
        and isinstance(ncrit, (int, float)) and 200 < ncrit < 400,
        kind="exclusivity_unbounded")

    # P15 第四分支
    pr = config.get("fourth_branch_priority")
    req("P15", pr in VALID_PRIORITY, kind="fourth_branch_undeclared")

    # P16 系统契约
    sc = config.get("system_contract")
    req("P16", isinstance(sc, dict)
        and all(sc.get(x["id"]) is True for x in SYSTEM_CONTRACT_CHECKS),
        kind="system_contract_missing")

    return {
        "n_checks": len(PREFLIGHT_CHECKS_V16),
        "checks": PREFLIGHT_CHECKS_V16,
        "passed": passed, "violations": violations, "warnings": warnings,
        "status": "compliant" if not violations else "noncompliant",
        "v15_base_status": base["status"],
        "note": "P13–P16 为 v16 新增，拦截一手溯源、互斥边界、"
                "第四分支与系统契约缺口",
    }


def collect_v16() -> dict:
    ci = delta_ci_audit()
    exc = exclusivity_boundary()
    mc = joint_rejection_mc()
    alpha = alpha_allocation_options()
    prior = prior_transfer_audit()
    mix = expected_conclusion_mix()
    contract = abs_contract_alignment()
    amd = build_amendment_v16(ci, exc, mc, prior, contract)

    p15 = preflight_check_v16(config_v15_historical())
    p16 = preflight_check_v16(config_v16())
    preflight = {
        "n_checks": p16["n_checks"],
        "checks": PREFLIGHT_CHECKS_V16,
        "v15_config_status": p15["status"],
        "v15_violations": [v["id"] for v in p15["violations"]
                           if v["id"].startswith("P1") and
                           v["id"] in {"P13", "P14", "P15", "P16"}],
        "v16_config_status": p16["status"],
        "v16_passed": p16["passed"],
        "v16_warnings": p16["warnings"],
        "counterfactual": (
            "把 v15 配置喂进 v16 pre-flight → noncompliant，命中 "
            f"{[v['id'] for v in p15['violations'] if v['id'] in {'P13','P14','P15','P16'}]}。"
            "v15 的 12 条只管统计配置，管不到一手溯源、大样本互斥边界与"
            "论文自己承诺的系统契约。"),
    }
    d = {
        "delta_ci": ci, "exclusivity": exc, "joint_mc": mc,
        "alpha_options": alpha, "prior": prior, "expected_conclusion": mix,
        "contract": contract, "amendment": amd, "preflight": preflight,
    }
    d["protocol"] = build_protocol_v16(d)
    return d
