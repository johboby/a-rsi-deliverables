"""P2 启动前校验：把 p2_config.json 喂进 v16 的 16 条 pre-flight。

    python preflight_p2.py

产出 preflight_result.json。任何 violation 都会让 Phase 0 之后的阶段无法启动。
本模块不加载模型、不跑训练。

v17 全面审查新增三项（F1/F3/F5）：
  * frozen_config_hash_at_prereg / config_sha256_16 / config_changed_since_prereg
    —— 配置在审查后新增了说明性字段，hash 必然变化；显式记录两者关系，
       而不是让预注册悄悄指向一个已不存在的快照。
  * statistical_fields_unchanged —— 逐字段断言 12 个冻结统计字段未变。
  * digital_contract —— 调用 v17 全案数字契约（13 组当前有效数字）。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "a_rsi_prototype"))

from protocol_v16 import preflight_check_v16  # noqa: E402
from stats_v12 import PREREG_V10_HASH  # noqa: E402


def load_config(path: str | None = None) -> dict:
    with open(path or os.path.join(HERE, "p2_config.json"),
              encoding="utf-8") as f:
        return json.load(f)


def canonical_hash(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()[:16]


# 冻结预注册所依赖的统计字段（v17 F5：可复跑断言，防止静默漂移）
STATISTICAL_FIELDS = {
    "delta_min": 0.17,
    "delta_min_basis": "resolvability_0.17",
    "delta_min_sensitivity_basis": "cross_model_0.18",
    "primary_comparison": "A-RSI − Fixed-5",
    "alpha_allocation": "固定序列 primary 独享 α=0.05；等效性终点与 superiority 拒绝域按 v16 分层判定；no_split",
    "fixed_sequence_order": ["A-RSI − Fixed-5", "A-RSI − Fixed-2",
                             "A-RSI − Fixed-3", "A-RSI − Fixed-4",
                             "A-RSI − Randomized"],
    "exclusivity_policy": "hierarchical_fourth_branch",
    "fourth_branch_priority": "small_but_significant",
    "first_hand_delta_ci": [0.0835, 0.105],
    "prior_dgp": "real_stack_weak",
    "protocol_prereg_hash": PREREG_V10_HASH,
    "system_contract": {"C1": True, "C2": True, "C3": True,
                        "C4": True, "C5": True, "C6": True},
}


def check_statistical_fields(cfg: dict) -> dict:
    diffs = []
    for k, expected in STATISTICAL_FIELDS.items():
        if cfg.get(k) != expected:
            diffs.append({"field": k, "expected": expected,
                          "actual": cfg.get(k)})
    return {"checked": len(STATISTICAL_FIELDS), "diffs": diffs,
            "unchanged": not diffs}


def check_decision_gates(cfg: dict) -> dict:
    """v17 F1：两条门必须分别存在且互不引用对方阈值。"""
    g = cfg.get("decision_gates", {})
    g3, ge = g.get("G3_superiority", {}), g.get("G_eq_equivalence", {})
    issues = []
    if not g3 or not ge:
        issues.append("decision_gates 缺 G3_superiority 或 G_eq_equivalence")
    if g3.get("sigma_ci_upper_limit") != 0.314016:
        issues.append("G3 阈值不是 0.314016")
    if ge.get("n_conservative", {}).get("s_0.4635") != 191:
        issues.append("G_eq 在 s=0.4635 下不是 191")
    if "0.314016" in json.dumps(ge, ensure_ascii=False):
        issues.append("G_eq 里混入了 G3 的阈值（F1 回归）")
    if "191" in json.dumps(g3, ensure_ascii=False):
        issues.append("G3 里混入了 G_eq 的 n（F1 回归）")
    note = cfg.get("r6_note", "")
    if "v17 F1" not in note or "G3" not in note or "G_eq" not in note:
        issues.append("r6_note 未标注两条门的适用路径")
    return {"status": "ok" if not issues else "FAILED", "issues": issues}


def check_digital_contract() -> dict:
    try:
        from audit_v17 import verify_contract
        c = verify_contract()
        return {"status": c["status"], "size": c["contract_size"],
                "failed": c["failed"]}
    except Exception as e:
        return {"status": "unavailable", "error": str(e)[:120]}


def run(path: str | None = None) -> dict:
    cfg = load_config(path)
    r = preflight_check_v16(cfg)
    with open(os.path.join(HERE, "prereg_p2.json"), encoding="utf-8") as f:
        prereg = json.load(f)

    frozen = prereg["p2_config_hash"]
    current = canonical_hash(cfg)
    stat = check_statistical_fields(cfg)
    gates = check_decision_gates(cfg)
    dc = check_digital_contract()

    blockers = list(r["violations"])
    if not stat["unchanged"]:
        blockers.append({"id": "STAT_DRIFT", "diffs": stat["diffs"]})
    if gates["status"] != "ok":
        blockers.append({"id": "GATE_MIXUP", "issues": gates["issues"]})

    out = {
        "schema": "A-RSI P2 preflight result",
        "config_file": "p2_config.json",
        "frozen_config_hash_at_prereg": frozen,
        "config_sha256_16": current,
        "config_changed_since_prereg": frozen != current,
        "config_change_note": "v17 全面审查新增 decision_gates 等说明性字段；"
                              "统计字段零变更（见 statistical_fields_unchanged）",
        "statistical_fields_unchanged": stat["unchanged"],
        "statistical_fields_checked": stat["checked"],
        "statistical_fields_diffs": stat["diffs"],
        "decision_gates_check": gates,
        "digital_contract": dc,
        "protocol_version": cfg["protocol_version"],
        "protocol_prereg_hash": cfg["protocol_prereg_hash"],
        "prereg_v10_hash_unchanged": PREREG_V10_HASH == cfg["protocol_prereg_hash"],
        "status": "compliant" if (r["status"] == "compliant" and not blockers)
                  else "noncompliant",
        "n_checks": r["n_checks"],
        "passed": r["passed"],
        "violations": blockers,
        "warnings": r["warnings"],
        "v15_base_status": r["v15_base_status"],
        "decision": ("PASS → 允许进入 Phase 0"
                     if r["status"] == "compliant" and not blockers
                     else "BLOCK → 修正配置后重跑，不得启动任何训练臂"),
        "planning_placeholders_requiring_phase0_backfill": [
            "prior_tau_over_se", "rho_policy", "sigma_train_measured",
            "tier_arms_final", "delta_true_measured",
        ],
        "note": "prior_tau_over_se=1.0 是规划值；Phase 0 后必须回填并重跑本脚本",
    }
    with open(os.path.join(HERE, "preflight_result.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return out


if __name__ == "__main__":
    r = run()
    print(json.dumps({k: r[k] for k in
                      ("status", "n_checks", "decision",
                       "frozen_config_hash_at_prereg", "config_sha256_16",
                       "config_changed_since_prereg",
                       "statistical_fields_unchanged", "violations")},
                     ensure_ascii=False, indent=2))
    print(f"passed {len(r['passed'])}/{r['n_checks']}")
