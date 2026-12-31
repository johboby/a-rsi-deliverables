"""A-RSI 轻量原型 · 自检（python test_prototype.py）"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audit import independent_solve, run_answer_audit, run_multiseed_audit
from controller import (RefreshController, WindowLog, response_reward,
                        verify_properties)
from simulate import (ALL_ARMS, EXTENDED_ARMS, BUDGET_COMPLETION, SimConfig,
                      run_all, run_multi_seed, run_strategy)
from task_gen import (FAMILIES, POOL_SIZE, QUOTAS, build_candidates, build_pool,
                      build_pool_cached, compute_answer, make_task, select_pool)

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def main() -> None:
    print("== task generation ==")
    t = make_task("geometry", 0, 0, 20261028)
    check("geometry answer format", t.answer == compute_answer("geometry", t.config))
    check("MathVerse-like case: r=8, cut=40 -> 60.68",
          compute_answer("geometry", {"radius": 8, "removed_angle": 40}) == "60.68")
    pool = build_pool(1)
    check("replacement pool size = 400", len(pool) == POOL_SIZE == 400)
    check("family quotas fixed",
          {f: sum(1 for x in pool if x.family == f) for f in FAMILIES} == QUOTAS)
    p2 = build_pool(2)
    check("successive pools are disjoint",
          len({x.task_id for x in pool} & {x.task_id for x in p2}) == 0)
    check("rendered image non-blank", t.render().getbbox() is not None)
    for fam in FAMILIES:
        s = [x for x in pool if x.family == fam][:12]
        check(f"independent solver agrees: {fam}",
              all(independent_solve(x) == x.answer for x in s))
    check("pool cache returns same objects",
          build_pool_cached(1) is build_pool_cached(1))

    print("== v2 shared candidate pool + four selection rules ==")
    cand = build_candidates(1, 20261028)
    check("candidate pool is 3x per family",
          all(len(v) == 3 * QUOTAS[f] for f, v in cand.items()))
    check("candidate pool independent of arm seen-state",
          [x.task_id for x in build_candidates(1, 20261028)["geometry"]]
          == [x.task_id for x in cand["geometry"]])
    sel = {r: select_pool(cand, r, 1) for r in
           ("random", "frontier", "controller", "rollout")}
    check("all selectors keep pool size = 400",
          all(len(v) == POOL_SIZE for v in sel.values()))
    check("all selectors keep family quotas",
          all({f: sum(1 for x in v if x.family == f) for f in FAMILIES} == QUOTAS
              for v in sel.values()))
    check("random selector reproduces standard pool",
          [x.task_id for x in sel["random"]] == [x.task_id for x in pool])
    check("frontier actually changes the selected set",
          {x.task_id for x in sel["frontier"]} != {x.task_id for x in sel["random"]})
    check("frontier picks harder tasks on average",
          sum(x.difficulty for x in sel["frontier"]) >
          sum(x.difficulty for x in sel["random"]))

    print("== reward & refresh rule (Eq.4) ==")
    gap = min(response_reward(True, f, s) for f in (0, 1) for s in (0, 1)) \
        - max(response_reward(False, f, s) for f in (0, 1) for s in (0, 1))
    check("correctness ranking gap >= 0.6", gap >= 0.6 - 1e-9)

    c = RefreshController()
    for w in range(1, 3):
        c.observe(WindowLog(w, 7, 200, 0.50, 0.10, 58.0, 0))
    fired, info = c.should_refresh(7)
    check("warmup (n_w < 3) never fires", not fired and info["reason"] == "warmup")
    c.observe(WindowLog(3, 7, 200, 0.50, 0.10, 58.0, 0))
    c.observe(WindowLog(4, 7, 160, 0.51, 0.09, 58.5, 0))
    fired, info = c.should_refresh(7)
    check("U drop below 0.85 triggers", fired and info["reason"] == "U_drop")
    c2 = RefreshController()
    for w, U, acc in [(1, 200, 0.40), (2, 200, 0.45), (3, 205, 0.46), (4, 205, 0.57)]:
        c2.observe(WindowLog(w, 8, U, acc, 0.10, 58.0, 0))
    fired, _ = c2.should_refresh(8)
    check("accuracy rise >= 0.10 triggers", fired)
    c3 = RefreshController()
    for w in range(1, 5):
        c3.observe(WindowLog(w, 9, 200, 0.50, 0.10, 58.0, 0))
    fired, info = c3.should_refresh(9)
    check("stable pool does not refresh", not fired and info["reason"] == "keep")

    print("== v2 controller variants ==")
    cx = RefreshController(signal="correctness", use_acc=False)
    for w, U, Uc in [(1, 200, 200), (2, 200, 200), (3, 200, 200), (4, 200, 150)]:
        cx.observe(WindowLog(w, 10, U, 0.50, 0.10, 58.0, 0, U_correctness=Uc))
    fired, info = cx.should_refresh(10)
    check("correctness-only signal uses U_correctness",
          fired and info["ratio_U"] == 0.75)
    ca = RefreshController(use_u=False)
    for w, U, acc in [(1, 200, 0.40), (2, 100, 0.45), (3, 100, 0.46), (4, 100, 0.57)]:
        ca.observe(WindowLog(w, 11, U, acc, 0.10, 58.0, 0))
    fired, info = ca.should_refresh(11)
    check("use_u=False ignores U drop but keeps acc condition",
          fired and info["reason"] == "+acc_rise")

    print("== specification properties ==")
    props = verify_properties([build_pool(i) for i in range(1, 4)])
    check("all four properties + grid scan pass", props["all_pass"])

    print("== audit: independent recompute + defect injection ==")
    a = run_answer_audit(groups=2, per_group=25)
    check("clean records all pass", a["clean_records_pass"] == a["sampled_tasks"])
    check("all injected defects detected", a["all_detected"])

    print("== v1 simulation ==")
    cfg = SimConfig()
    r1 = run_strategy("A-RSI", cfg)
    r2 = run_strategy("A-RSI", cfg)
    check("simulation deterministic", r1["rows"] == r2["rows"])
    check("A-RSI refreshes at least once", len(r1["refreshes"]) >= 1)
    check("No-Refresh consumes no fresh tasks",
          run_strategy("No-Refresh", cfg)["fresh_tasks"] == 0)
    check("Continuous consumes 3200 tasks",
          run_strategy("Continuous", cfg)["fresh_tasks"] == 3200)
    check("budget scan has all four budgets",
          set(r1["budget_gains"]) == {str(k) for k in BUDGET_COMPLETION})

    print("== v2 arms ==")
    for n in EXTENDED_ARMS:
        r = run_strategy(n, cfg)
        check(f"arm {n} runs and keeps 400-task replacement pools",
              r["fresh_tasks"] in (0, 400, 800, 1200, 1600, 3200))
    check("all arms resolve", len(ALL_ARMS) == 15)
    check("common random numbers: A-RSI == Fixed-3 on same seed",
          run_strategy("A-RSI", cfg)["endpoint"] == run_strategy("Fixed-3", cfg)["endpoint"])
    check("Equal-400 removes capacity confound",
          run_strategy("Equal-400", cfg)["spec"]["initial_size"] == 400)
    dr = run_strategy("A-RSI+DR", cfg)
    check("dynamic resampling logged", any(x["resampled"] > 0 for x in dr["rows"]))

    print("== v2 multi-seed ==")
    m = run_multi_seed(cfg, seeds=[cfg.seed, cfg.seed + 101, cfg.seed + 202],
                       arms=ALL_ARMS)
    check("multi-seed returns all arms", set(m["summary"]) == set(ALL_ARMS))
    check("A-RSI has a CI", m["summary"]["A-RSI"]["endpoint_ci95"] is not None)
    check("paired comparison fields complete",
          all({"comparison", "n_pairs", "mean_diff", "ci95", "direction"} <= set(c)
              for c in m["paired_comparisons"]))
    check("A-RSI vs Fixed-3 is exactly tied",
          next(c for c in m["paired_comparisons"]
               if c["comparison"] == "A-RSI - Fixed-3")["mean_diff"] == 0.0)
    check("window-6 comparison exists for No-Refresh",
          any(c["window"] == 6 for c in m["paired_comparisons"]))
    a2 = run_multiseed_audit(m, cfg.base_macro)
    check("multiseed audit answers all key questions",
          len(a2["key_questions"]) == 10)
    check("no NaN in summary means",
          all(v is None or v == v for s in m["summary"].values()
              for v in (s["endpoint_mean"], s["efficiency_mean"], s["window6_mean"])))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
