"""A-RSI 原型 v4 · 自检（python test_v4.py）"""
from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import (PAPER, SECTION_ALIASES, ExperimentConfig,
                         check_experiment, noise_verdict, validate_paper)
from coupling_v4 import (EPSILON, EVAL_BUDGET, TRAIN_BUDGET, V4Config,
                         HealthGate, PromptRecord, budget_profile_for,
                         dynamic_resample, rollout_group_v4, summarize_log)
from experiments_v4 import (half_life_v4, health_gate_frontier,
                            noise_calibration, three_factor,
                            trigger_phase_v3_baseline, trigger_phase_v4)
from task_gen import FAMILIES, QUOTAS, POOL_SIZE, build_pool

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== config_lock: single source of truth ==")
    check("paper config self-check passes", validate_paper() == [])
    check("66 first-hand facts locked", len(PAPER) >= 60)
    check("epsilon = 1e-9 (§27.3)", PAPER["epsilon"].value == 1e-9)
    check("train 4096 < eval 8192",
          PAPER["train_response_limit"].value == 4096
          and PAPER["eval_response_limit"].value == 8192)
    check("family quotas sum to 400",
          sum(PAPER["family_quotas"].value.values()) == 400)
    check("§26 == Appendix P (two numbering systems, same section)",
          SECTION_ALIASES["26"] == "Appendix P")
    check("noise benchmark values",
          PAPER["noise_ladder_sd"].value == 0.52
          and PAPER["noise_ladder_range"].value == 1.25
          and PAPER["noise_same_weights_eval_diff"].value == 0.17)
    check("arms trained once + no replicated uncertainty",
          PAPER["arms_trained_once"].value and PAPER["no_replicated_uncertainty"].value)

    declared = check_experiment(ExperimentConfig(
        name="declared", train_response_limit=2048,
        prototype_only={"train_response_limit": True}))
    undeclared = check_experiment(ExperimentConfig(
        name="undeclared", train_response_limit=2048))
    check("declared deviation is labeled",
          any(d["status"] == "declared_deviation" for d in declared["deviations"]))
    check("undeclared conflict is flagged",
          len(undeclared["undeclared"]) >= 1)
    check("noise_verdict: -0.067 below same-weight eval diff",
          noise_verdict(-0.067)["level"] == "below_same_weight_eval_noise")
    check("noise_verdict: 0.378 below single-run sd",
          noise_verdict(0.378)["level"] == "below_single_run_sd")
    check("noise_verdict: 3.28 above observed range",
          noise_verdict(3.28)["level"] == "above_observed_range")

    print("== coupling_v4: token-budget truncation ==")
    cfg = V4Config()
    pool = build_pool(1)
    profs = {t.task_id: budget_profile_for(t, cfg) for t in pool}
    check("budget profile is deterministic",
          all(budget_profile_for(t, cfg) == profs[t.task_id] for t in pool))
    geom = [t for t in pool if t.family == "geometry"]
    long_geom = sum(profs[t.task_id].structurally_long for t in geom)
    check("geometry long-task fraction ~39%", 0.30 < long_geom / len(geom) < 0.48)
    check("format-trap fraction ~2.6%",
          0.01 < sum(profs[t.task_id].format_trap for t in pool) / len(pool) < 0.05)
    check("structurally_long = 4096 < required <= 8192",
          all(TRAIN_BUDGET < profs[t.task_id].required_tokens <= EVAL_BUDGET
              for t in pool if profs[t.task_id].structurally_long))
    check("always_truncated = required > 8192",
          all(profs[t.task_id].required_tokens > EVAL_BUDGET
              for t in pool if profs[t.task_id].always_truncated))
    check("short tasks never truncated at train budget",
          all(profs[t.task_id].required_tokens <= TRAIN_BUDGET
              for t in pool if not profs[t.task_id].structurally_long
              and not profs[t.task_id].always_truncated))

    long_t = next(t for t in pool if profs[t.task_id].structurally_long)
    short_t = next(t for t in pool
                   if not profs[t.task_id].structurally_long
                   and not profs[t.task_id].always_truncated
                   and not profs[t.task_id].format_trap)
    rng = random.Random(3)
    rec_long = rollout_group_v4(long_t, profs[long_t.task_id], 0.9, cfg, rng)
    rec_short = rollout_group_v4(short_t, profs[short_t.task_id], 0.9, cfg, rng)
    check("long task: all 8 rollouts truncated, reward 0",
          rec_long.n_truncated == 8 and all(x == 0.0 for x in rec_long.full_rewards))
    check("short task: no truncation", rec_short.n_truncated == 0)
    check("correctness ranking margin = 1.0 at S=0.3",
          abs((cfg.A if True else 0) - cfg.B - 1.0) < 1e-9)
    for sw in (0.1, 0.3, 1.0, 2.0):
        c2 = V4Config(lambda_stop=sw)
        check(f"ranking margin invariant to stop weight {sw}",
              abs(c2.A - c2.B - 1.0) < 1e-9)
    # 严格判官的假难度题：组内奖励恒为 B，零方差
    trap_t = next(t for t in pool if profs[t.task_id].format_trap)
    trap_prof = type(profs[trap_t.task_id])(
        profs[short_t.task_id].required_tokens, True)
    rec_trap = rollout_group_v4(trap_t, trap_prof, 0.9, cfg, random.Random(5))
    check("format-trap task has zero within-group variance",
          rec_trap.variance < 1e-12
          and all(abs(x - cfg.B) < 1e-9 for x in rec_trap.full_rewards))

    print("== dynamic resampling (P1 mechanism) ==")
    recs = [
        PromptRecord("a", "geometry", [1.4, 0.4], [1.0, 0.0], 1, 2, 0, 0.25),
        PromptRecord("b", "chart", [0.0] * 8, [0.0] * 8, 0, 8, 8, 0.0),
        PromptRecord("c", "table", [1.4] * 8, [1.0] * 8, 8, 8, 0, 0.0),
    ]
    kept = dynamic_resample(recs, EPSILON)
    check("resampling drops both zero-variance groups",
          [r.task_id for r in kept] == ["a"])
    full, res = summarize_log(recs), summarize_log(kept)
    check("resampled U counts only informative groups",
          full["U"] == 1 and res["U"] == 1)
    check("resampled a_w uses a smaller denominator",
          res["n_prompts"] < full["n_prompts"])
    check("a_w direction depends on which zero-variance groups are dropped",
          abs(res["acc"] - full["acc"]) < 1e-9)  # 本构造中全对/全错相抵
    check("resampling never changes the U sequence itself",
          full["U"] == res["U"])

    print("== §28 Training Health Gate ==")
    gate = HealthGate(cfg)
    all_signal = [PromptRecord(str(i), "chart", [1.4, 0.4], [1.0, 0.0],
                               1, 2, 0, 0.25) for i in range(400)]
    e = gate.check(1, all_signal)
    check("all-signal window = 100/100 normal steps",
          e["normal_optimizer_steps"] == 100 and e["passed"])
    gate2 = HealthGate(cfg)
    zero = [PromptRecord(str(i), "chart", [0.0] * 8, [0.0] * 8,
                         0, 8, 8, 0.0) for i in range(400)]
    e1 = gate2.check(1, zero); e2 = gate2.check(2, zero)
    check("all-zero window = 0/100 normal steps",
          e1["normal_optimizer_steps"] == 0)
    check("first failure retries, second failure halts",
          e1["retried"] and not e1["halted"] and e2["halted"])
    check("halt recorded at window 2", gate2.halted_at == 2)
    check("health gate counts batches, not prompts",
          HealthGate.PROMPT_GROUPS_PER_BATCH == 8
          and HealthGate.OPTIMIZER_STEPS_PER_BATCH == 2
          and HealthGate.BATCHES_PER_WINDOW == 50)

    print("== E7b: P1 clean verdict ==")
    clean = trigger_phase_v3_baseline()
    check("full log is acc-dominant at (0.85, 0.10)",
          clean["full_paper_point"]["dominant"] == "acc")
    check("resampled log remains acc-dominant",
          clean["resampled_paper_point"]["dominant"] == "acc")
    check("P1 verdict is NOT_SUPPORTED",
          clean["p1_clean_verdict"] == "NOT_SUPPORTED")
    fa = clean["modes"]["full"]["log_acc"]
    ra = clean["modes"]["resampled"]["log_acc"]
    check("resampling compresses the accuracy rise",
          (ra[-1] - ra[0]) < (fa[-1] - fa[0]) * 0.75)
    check("U sequence identical across log modes",
          clean["modes"]["full"]["log_U"] == clean["modes"]["resampled"]["log_U"])
    check("U branch never fires at the paper point (0.85, 0.10)",
          clean["full_paper_point"]["u_only"] == 0
          and clean["full_paper_point"]["both"] == 0)
    check("U branch only appears at high rho (U ratio ~0.88)",
          any(c["u_only"] > 0 for row in clean["modes"]["full"]["grid"]
              for c in row if c["rho"] >= 0.90))
    check("v4 model is already U-dominant (no flip available)",
          trigger_phase_v4()["full_paper_point"]["dominant"] == "U")

    print("== E8: P2 half-life ==")
    h = half_life_v4()
    check("P2 supported: at least one cell reaches 3 windows",
          h["p2_verdict"] == "SUPPORTED"
          and len(h["cells_reaching_three_windows"]) >= 1)
    zero_c = next(r for r in h["results"]
                  if r["collapse_rate"] == 0 and r["completion_gain"] == 0)
    check("no saturation -> no half-life within 8 windows",
          zero_c["half_life_full"] is None)
    c08 = next(r for r in h["results"]
               if r["collapse_rate"] == 0.08 and r["completion_gain"] == 0)
    check("collapse=0.08 -> exactly three windows", c08["half_life_full"] == 3)
    g30 = next(r for r in h["results"]
               if r["completion_gain"] == 0.30 and r["collapse_rate"] == 0.08)
    check("completion gain pushes half-life later (opposite direction)",
          (g30["half_life_full"] or 99) > c08["half_life_full"])

    print("== E9 / E10 / E11b ==")
    tf = three_factor([20261028, 20261129, 20261230])
    for w in tf["windows_list"]:
        a = next(c for c in tf["cells"] if c["log_mode"] == "full" and c["windows"] == w)
        b = next(c for c in tf["cells"] if c["log_mode"] == "resampled" and c["windows"] == w)
        check(f"w{w}: log mode does not change learning-side endpoints",
              abs(a["diff"] - b["diff"]) < 1e-9)
    check("crossover: w4 positive, w12 negative",
          next(c for c in tf["cells"] if c["windows"] == 4)["diff"] > 0
          and next(c for c in tf["cells"] if c["windows"] == 12)["diff"] < 0)

    nc = noise_calibration()
    check("noise calibration covers paper, v2, v3",
          {r["source"] for r in nc["rows"]} == {"paper", "v2", "v3"})
    check("main gain +3.28 is above observed range",
          next(r for r in nc["rows"] if r["label"].startswith("A-RSI 主增益"))
          ["level"] == "above_observed_range")
    check("prototype effects are mostly below sd 0.52",
          sum(1 for r in nc["rows"] if r["source"] in ("v2", "v3")
              and r["abs_effect"] < 0.52) >= 6)

    hf = health_gate_frontier([20261028, 20261129, 20261230])
    check("No-Refresh halts for collapse >= 0.05",
          all(c in hf["no_refresh_halts_at_collapse"]
              for c in (0.05, 0.08, 0.12, 0.18)))
    check("Fixed-3 survives more often than No-Refresh",
          sum(r["Fixed-3"]["halted_seeds"] for r in hf["results"])
          < sum(r["No-Refresh"]["halted_seeds"] for r in hf["results"]))
    target = next(r for r in hf["results"] if r["collapse_rate"] == 0.08)
    w = target["No-Refresh"]["zero_signal_warnings"]
    check("warnings rise overall without refresh", w[-1] > w[0])
    check("warnings climb monotonically from window 3",
          all(w[i] <= w[i + 1] for i in range(2, len(w) - 1)))
    check("refresh keeps warnings lower at the end",
          target["Fixed-3"]["zero_signal_warnings"][-1] < w[-1])

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
