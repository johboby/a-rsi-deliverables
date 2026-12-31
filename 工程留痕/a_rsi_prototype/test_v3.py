"""A-RSI 原型 v3 · 自检（python test_v3.py）"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from coupling import (CouplingConfig, apparent_pass_rate,
                      decontaminated_pass_rate, effective_cognitive_p,
                      expected_signal_variance, probe_pass_rate, profile_for,
                      rollout_group, sharpen_p)
from experiments_v3 import (SELECTORS, V3Config, half_life_frontier,
                            paired_diff, run_arm, select_coupled,
                            trigger_phase_diagram)
from task_gen import FAMILIES, QUOTAS, POOL_SIZE, build_candidates, build_pool

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== coupling model ==")
    cfg = CouplingConfig()
    pool = build_pool(1)
    profs = {t.task_id: profile_for(t, cfg) for t in pool}
    check("profile is deterministic",
          all(profile_for(t, cfg) == profs[t.task_id] for t in pool))
    geom = [t for t in pool if t.family == "geometry"]
    hi_geom = sum(profs[t.task_id].high_trunc for t in geom)
    check("geometry high-truncation fraction ~39%",
          0.30 < hi_geom / len(geom) < 0.48)
    traps = sum(profs[t.task_id].format_trap for t in pool)
    check("format-trap fraction ~2.6%", 0.01 < traps / len(pool) < 0.05)
    check("high-trunc p exceeds low-trunc p",
          min(profs[t.task_id].trunc_p for t in pool
              if profs[t.task_id].high_trunc)
          > max(profs[t.task_id].trunc_p for t in pool
                if not profs[t.task_id].high_trunc))

    hi_t = next(t for t in pool if profs[t.task_id].high_trunc)
    lo_t = next(t for t in pool if not profs[t.task_id].high_trunc
                and not profs[t.task_id].format_trap)
    hp, lp = profs[hi_t.task_id], profs[lo_t.task_id]
    check("sharpen_p gives length-confound bonus",
          sharpen_p(0.30, hp, cfg) > sharpen_p(0.30, lp, cfg))
    check("apparent pass rate is biased below true ability (high-trunc task)",
          apparent_pass_rate(hi_t, hp, cfg)
          < decontaminated_pass_rate(hi_t, hp, cfg))
    check("format-trap task has zero apparent pass rate",
          apparent_pass_rate(
              next(t for t in pool if profs[t.task_id].format_trap),
              profs[next(t for t in pool if profs[t.task_id].format_trap).task_id],
              cfg) == 0.0)
    check("expected variance > 0 for high-trunc task",
          expected_signal_variance(hi_t, hp, cfg) > 0.0)
    check("expected variance = 0 for deterministic no-trunc + trap",
          expected_signal_variance(hi_t,
                                   type(hp)(0.0, True, False), cfg) == 0.0)

    import random
    clean = type(hp)(0.0, False, False)     # 不截断、无误判
    always_trunc = type(hp)(1.0, False, True)
    for sw in (0.3, 1.0, 2.0):
        c2 = CouplingConfig(stop_weight=sw)
        rng = random.Random(7)
        r_right, _, _, _, _ = rollout_group(hi_t, clean, 1.0, c2, rng)
        r_wrong, _, _, _, _ = rollout_group(hi_t, clean, 0.0, c2, rng)
        check(f"correctness ranking margin = 1.0 at stop_weight={sw}",
              abs((r_right[0] - r_wrong[0]) - 1.0) < 1e-9)
        check(f"no-truncation reward = 1.1+S at stop_weight={sw}",
              abs(r_right[0] - (1.1 + sw)) < 1e-9)
        r_cut, _, _, _, ntr = rollout_group(hi_t, always_trunc, 1.0, c2, rng)
        check(f"truncated responses score zero at stop_weight={sw}",
              all(x == 0.0 for x in r_cut) and ntr == c2.rollouts)

    print("== probe-based selection ==")
    seed = 20261028
    cand = build_candidates(1, seed)
    for rule in SELECTORS:
        p = select_coupled(cand, rule, cfg, 1, seed)
        check(f"{rule} keeps pool size 400", len(p) == POOL_SIZE)
        check(f"{rule} keeps family quotas",
              {f: sum(1 for x in p if x.family == f) for f in FAMILIES} == QUOTAS)
    check("random selector reproduces standard pool",
          [t.task_id for t in select_coupled(cand, "random", cfg, 1, seed)]
          == [t.task_id for t in build_pool(1, seed)])
    orc = select_coupled(cand, "oracle_signal", cfg, 1, seed)
    rnd = select_coupled(cand, "random", cfg, 1, seed)
    check("oracle selects more structural-truncation tasks than random",
          sum(profile_for(t, cfg).high_trunc for t in orc)
          > sum(profile_for(t, cfg).high_trunc for t in rnd))
    check("probe pass rate is deterministic",
          probe_pass_rate(hi_t, hp, cfg, seed)
          == probe_pass_rate(hi_t, hp, cfg, seed))

    print("== E1 emergence ==")
    v_none, v_fix = V3Config(refresh="none"), V3Config(refresh="fixed3")
    seeds = [seed + i * 101 for i in range(5)]
    R0 = [run_arm("random", cfg, v_none, s) for s in seeds]
    A0 = [run_arm("rollout_apparent", cfg, v_none, s) for s in seeds]
    R1 = [run_arm("random", cfg, v_fix, s) for s in seeds]
    A1 = [run_arm("rollout_apparent", cfg, v_fix, s) for s in seeds]
    d0 = paired_diff(A0, R0, "long reuse")
    d1 = paired_diff(A1, R1, "fixed3")
    check("long reuse: random wins (rollout - random < 0)",
          d0["direction"] == "negative")
    check("fixed-3 refresh: selector wins", d1["direction"] == "positive")
    check("run_arm deterministic",
          run_arm("random", cfg, v_none, seed)["rows"]
          == R0[0]["rows"])
    check("common random numbers: random arm identical across repeated calls",
          R0[0]["rows"] == run_arm("random", cfg, v_none, seed)["rows"])
    # 方差漂移是 §20 机制的可测量签名
    rv0 = sum(x["rows"][0]["mean_variance"] for x in R0) / len(R0)
    rvN = sum(x["rows"][-1]["mean_variance"] for x in R0) / len(R0)
    av0 = sum(x["rows"][0]["mean_variance"] for x in A0) / len(A0)
    avN = sum(x["rows"][-1]["mean_variance"] for x in A0) / len(A0)
    check("random pool variance does not decay (§20 non-saturation)",
          rvN >= rv0 - 0.01)
    check("selected pool variance decays", avN < av0)
    check("first window selector variance > random, last window reversed",
          av0 > rv0 and avN < rvN)

    print("== E4a / E4b phase diagrams ==")
    hl = half_life_frontier(V3Config(), seed)
    check("M1 off drops below 0.85 within 8 windows",
          hl["matched_400_no_m1"]["half_life_windows"] is not None)
    check("M1 on never drops below 0.85 within 8 windows",
          hl["matched_400"]["half_life_windows"] is None)
    check("M1 on retains more signal than M1 off",
          hl["matched_400"]["min_retention"]
          > hl["matched_400_no_m1"]["min_retention"])
    tp = trigger_phase_diagram(V3Config(), seed)
    check("paper point (0.85, 0.10) is acc-dominant, opposite of §6.3",
          tp["paper_point"]["dominant"] == "acc")
    check("dominant branch is invariant to eta (varies only with rho)",
          all(len({c["dominant"] for c in row}) == 1 for row in tp["grid"]))
    check("rho=0.95 row is U-dominant",
          all(c["dominant"] == "U" for c in tp["grid"][-1]))

    print("== decontamination revision ==")
    O = [run_arm("oracle_signal", cfg, v_none, s) for s in seeds]
    d_oracle = paired_diff(O, R0, "oracle - random")
    check("oracle_signal beats random in long reuse", d_oracle["direction"] == "positive")
    D = [run_arm("rollout_decontaminated", cfg, v_none, s) for s in seeds]
    check("plain decontaminated selector still loses to random",
          paired_diff(D, R0, "x")["direction"] == "negative")
    check("oracle beats apparent selector",
          paired_diff(O, A0, "x")["direction"] == "positive")

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
