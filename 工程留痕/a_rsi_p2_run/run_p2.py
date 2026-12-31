"""A-RSI P2 真实栈编排骨架（本身不训练、不加载模型权重）。

    python run_p2.py --plan                 # 只产出臂清单与运行计划（默认）
    python run_p2.py --execute --i-have-a-real-trainer
                                            # 调用外部训练命令（需先改 p2_config.trainer_command）

职责边界（重要）：
  * 本脚本**只**做：阶段门、臂清单/种子、Eq.(4) 三流刷新决策、日志契约校验、
    C1–C6 证据审计、结果汇聚。
  * Qwen3-VL-8B 权重、vLLM/FSDP2、11 套基准、静态程序生成器一律由**外部脚本**提供，
    通过 `trainer_command` 调用。
  * 默认 `--plan` 不调用任何外部命令，也不产生任何评测数值。
  * 合成占位数据只在 dryrun_p2.py 中使用，且全程标注 SYNTHETIC。

Eq.(4) 控制器（论文口径 + Q.3 第三流）：
  同一题池跑满 n_min=3 个窗口后，比较 w 与 w−lag：
      U_w ≤ 0.85·U_{w−2}  或  a_w − a_{w−2} ≥ 0.10  → 整池换新
  主判定流为 ct（correctness+termination，排除 format）；
  corr / full 两流只落盘供三流审计，不参与换池决策（v8 E27 / 第十一轮定理）。
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "a_rsi_prototype"))

from preflight_p2 import load_config  # noqa: E402
from stats_v12 import PREREG_V10_HASH  # noqa: E402

SCHEMA_PATH = os.path.join(HERE, "logs_schema.json")
FORBIDDEN = None


def _schema() -> dict:
    global FORBIDDEN
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        s = json.load(f)
    FORBIDDEN = set(s["per_arm_seed_files"]["windows.json"]["forbidden_fields"])
    return s


# ---------------------------------------------------------------------------
# Eq.(4) 刷新控制器
# ---------------------------------------------------------------------------
def decide_refresh(windows: list[dict], *, stream: str = "U_ct",
                   n_min: int = 3, lag: int = 2,
                   rho: float = 0.85, eta: float = 0.10) -> dict:
    """对单个臂的窗口日志做换池决策；返回可审计的决策对象。

    `pool_runs` 记录当前池已连续复用的窗口数；换池后归零。
    """
    decisions = []
    pool_windows: list[dict] = []
    pool_id = None
    n_refreshes = 0
    for w in windows:
        if pool_id is None:
            pool_id = w.get("pool_id", "P0")
        pool_windows.append(w)
        pool_runs = len(pool_windows)
        d = {"w": w["w"], "pool_id": pool_id,
             "pool_runs": pool_runs, "U_ct": w["U_ct"],
             "U_corr": w["U_corr"], "U_full": w["U_full"],
             "a_w": w["a_w"], "refresh": False, "reason": None,
             "u_cond": False, "a_cond": False}
        # 只在**同一题池内**比较 w 与 w−lag；换池会重置 pool_windows。
        if pool_runs >= n_min:
            ref = pool_windows[pool_runs - 1 - lag]
            u_cond = w[stream] <= rho * ref[stream]
            a_cond = (w["a_w"] - ref["a_w"]) >= eta
            d["U_ratio"] = round(w[stream] / ref[stream], 6) if ref[stream] else None
            d["a_delta"] = round(w["a_w"] - ref["a_w"], 6)
            d["u_cond"] = bool(u_cond)
            d["a_cond"] = bool(a_cond)
            if u_cond or a_cond:
                d["refresh"] = True
                d["reason"] = ("U_branch" if u_cond else "") + \
                              ("+acc_branch" if a_cond else "")
                n_refreshes += 1
                pool_windows = []          # 下一窗口属于新池
                pool_id = f"P{n_refreshes}"
        decisions.append(d)
    return {
        "controller_stream": stream,
        "n_min": n_min, "lag": lag, "rho": rho, "eta": eta,
        "first_decidable_window": n_min,
        "identification_caveat": "首次可判定点与 Fixed-3 首次换池点重合，"
                                 "本设计不能分离『检测器选时』与最小观察期",
        "decisions": decisions,
        "n_refreshes": n_refreshes,
    }


# ---------------------------------------------------------------------------
# C1–C6 契约与日志字段审计
# ---------------------------------------------------------------------------
CONTRACT_KEYS = ["C1", "C2", "C3", "C4", "C5", "C6"]


def audit_logs(win: dict, ev: dict, cev: dict) -> dict:
    """返回合规/违规清单；任一违规 → 该臂结果不得进入分析。"""
    _schema()
    violations: list[str] = []
    checks: dict[str, bool] = {}

    # C2 字段级：刷新决策日志不得出现 val/test 分数
    found = [k for k in FORBIDDEN if k in win or
             any(k in w for w in win.get("windows", []))]
    checks["C2_no_val_test_in_refresh_log"] = not found
    if found:
        violations.append(f"C2: forbidden fields {found} in windows.json")
    for k in ("arm_id", "seed", "windows"):
        if k not in win:
            violations.append(f"windows.json missing {k}")
    for i, w in enumerate(win.get("windows", [])):
        for k in ("w", "pool_id", "U_corr", "U_ct", "U_full", "a_w"):
            if k not in w:
                violations.append(f"windows[{i}] missing {k}")
    # 三流嵌套（第十一轮定理，在论文奖励量纲下成立）
    for i, w in enumerate(win.get("windows", [])):
        if not (w["U_corr"] <= w["U_ct"] <= w["U_full"]):
            violations.append(f"windows[{i}] violates U_corr ≤ U_ct ≤ U_full")

    if ev.get("n_benchmarks") != 11 or ev.get("eval_tokens") != 8192:
        violations.append("eval.json: expected 11 benchmarks / 8192 eval tokens")
    if not isinstance(ev.get("per_benchmark"), dict) or len(ev["per_benchmark"]) != 11:
        violations.append("eval.json: per_benchmark must have 11 entries")

    for k in CONTRACT_KEYS:
        present = k in cev
        checks[f"{k}_present"] = present
        if not present:
            violations.append(f"{k} evidence missing")
    c2 = cev.get("C2", {})
    checks["C2_self_declared"] = (c2.get("log_field_audit_passed") is True
                                  and c2.get("forbidden_fields_found") == [])
    if not checks["C2_self_declared"]:
        violations.append("C2 self-declaration inconsistent with field audit")
    c6 = cev.get("C6", {})
    checks["C6_zero_external"] = (c6.get("external_training_examples") in (0, False)
                                  and c6.get("human_answer_labels") in (0, False))
    if not checks["C6_zero_external"]:
        violations.append("C6: external examples / human labels must be zero")
    c5 = cev.get("C5", {})
    checks["C5_is_answer_audit"] = ("评测判官" not in str(c5.get("audit_scope", "")))
    if not checks["C5_is_answer_audit"]:
        violations.append("C5 must audit generated reference answers, not the eval judge")

    return {"compliant": not violations, "checks": checks,
            "violations": violations,
            "on_violation": "该臂结果不得进入 analysis_report.json"}


# ---------------------------------------------------------------------------
# 外部训练适配器
# ---------------------------------------------------------------------------
class TrainerAdapter:
    """训练本体接口。真实栈请实现 ExternalCommandAdapter 的命令模板。"""

    def run_arm(self, arm: dict, seed: int, out_dir: str, cfg: dict) -> dict:
        raise NotImplementedError


class ExternalCommandAdapter(TrainerAdapter):
    def __init__(self, command_template: str):
        self.tpl = command_template

    def run_arm(self, arm: dict, seed: int, out_dir: str, cfg: dict) -> dict:
        os.makedirs(out_dir, exist_ok=True)
        cmd = self.tpl.format(arm_id=arm["arm_id"], seed=seed,
                              pool_spec=json.dumps(arm, ensure_ascii=False),
                              out_dir=out_dir,
                              config_path=os.path.join(HERE, "p2_config.json"))
        proc = subprocess.run(shlex.split(cmd), capture_output=True,
                              text=True, timeout=cfg.get("arm_timeout_sec", 86400))
        return {"returncode": proc.returncode, "stdout_tail": proc.stdout[-500:],
                "stderr_tail": proc.stderr[-500:], "command": cmd}


class MockAdapter(TrainerAdapter):
    """仅 dryrun_p2.py 使用；显式标注 SYNTHETIC，不产生任何真实评测值。"""

    def run_arm(self, arm: dict, seed: int, out_dir: str, cfg: dict) -> dict:
        return {"synthetic": True, "arm_id": arm["arm_id"], "seed": seed,
                "note": "MockAdapter 不训练、不评测；日志由 dryrun_p2.py 生成"}


# ---------------------------------------------------------------------------
# 编排
# ---------------------------------------------------------------------------
def build_plan(cfg: dict) -> dict:
    arms_out = []
    for a in cfg["arms"]:
        for s in cfg["seeds"]:
            arms_out.append({
                "arm_id": a["arm_id"], "seed": s,
                "refresh": a["refresh"], "fresh_tasks": a["fresh_tasks"],
                "pool_size": a["pool_size"], "refresh_count": a["refresh_count"],
                "out_dir": cfg["paths"]["runs"] + f"{a['arm_id']}/seed_{s}",
            })
    return {
        "schema": "A-RSI P2 run plan",
        "status": "PLAN_ONLY_NO_TRAINING_EXECUTED",
        "n_arms": len(cfg["arms"]), "n_seeds_start": len(cfg["seeds"]),
        "n_runs_start": len(arms_out),
        "n_runs_final": "由 Phase 1 档位门决定；不是 18",
        "primary_comparison": cfg["primary_comparison"],
        "runs": arms_out,
        "phase_gates": cfg["phases"],
        "external_dependencies": cfg["required_external_dependencies"],
        "prereg_v10_hash": PREREG_V10_HASH,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI P2 real-stack orchestrator")
    ap.add_argument("--plan", action="store_true", help="只产出运行计划（默认）")
    ap.add_argument("--execute", action="store_true", help="调用外部训练命令")
    ap.add_argument("--i-have-a-real-trainer", action="store_true",
                    help="必须显式声明已替换 trainer_command 并具备真实训练栈")
    args = ap.parse_args()

    cfg = load_config()
    with open(os.path.join(HERE, "preflight_result.json"), encoding="utf-8") as f:
        pf = json.load(f)
    if pf["status"] != "compliant":
        print("BLOCK: preflight not compliant", pf["violations"])
        sys.exit(2)

    plan = build_plan(cfg)
    with open(os.path.join(HERE, "run_plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    if args.execute:
        if not args.i_have_a_real_trainer:
            print("BLOCK: --execute 需同时给 --i-have-a-real-trainer")
            sys.exit(2)
        tpl = cfg["trainer_command"]
        if "/path/to/your/" in tpl:
            print("BLOCK: 请先把 trainer_command 换成真实训练入口")
            sys.exit(2)
        ad = ExternalCommandAdapter(tpl)
        results = [ad.run_arm(a, a["seed"], a["out_dir"], cfg)
                   for a in plan["runs"]]
        with open(os.path.join(HERE, "run_manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"schema": "A-RSI P2 run manifest",
                       "protocol_version": "v16",
                       "prereg_v10_hash": PREREG_V10_HASH,
                       "results": results}, f, ensure_ascii=False, indent=2)
        print(f"dispatched {len(results)} external training runs")
        return

    print(json.dumps({k: plan[k] for k in
                      ("status", "n_arms", "n_seeds_start", "n_runs_start",
                       "primary_comparison")}, ensure_ascii=False, indent=2))
    print("PLAN ONLY — 未调用任何训练命令、未产生任何评测数值")
    print("外部依赖：", "; ".join(cfg["required_external_dependencies"]))


if __name__ == "__main__":
    main()
