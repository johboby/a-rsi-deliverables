"""A-RSI 原型 v3 · 实验矩阵

四组实验，全部承接上一轮报告 §11.6 的「新研究问题」：

  E1 涌现检验：把 M1/M2/M3 三处耦合建进 Learner 后，「随机赢」是否出现
  E2 消融矩阵：三个开关各 on/off（8 配置 × 2 选题器），找出必要条件
  E3 去污推论：选题器改用去污后的认知难度，预测重新跑赢随机
  E4 机制相图：(a) 池大小 → 信号半衰期；(b) rho × eta → 触发分支归属
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from controller import RefreshController, WindowLog
from coupling import (CouplingConfig, CouplingProfile, apparent_pass_rate,
                      cognitive_p, decontaminated_pass_rate,
                      expected_signal_variance, probe_pass_rate, profile_for,
                      train_window_coupled)
from simulate import Learner, SimConfig
from task_gen import FAMILIES, QUOTAS, Task, build_candidates

SELECTORS = ("random", "rollout_apparent", "rollout_decontaminated",
             "frontier_apparent", "oracle_signal")


@dataclass
class V3Config:
    windows: int = 8
    seed: int = 20261028
    base_macro: float = 57.77
    refresh: str = "fixed3"        # fixed3 | arsi | none
    fixed_windows: tuple[int, ...] = (3, 6)
    rho: float = 0.85
    eta: float = 0.10


# ---------------------------------------------------------------------------
# 选题：从同一份 3× 共同候选集里按「选题器看到的量」挑 400 道
# ---------------------------------------------------------------------------
def select_coupled(candidates: dict[str, list[Task]], rule: str,
                   cfg: CouplingConfig, pid: int, seed: int) -> list[Task]:
    out: list[Task] = []
    for fam in FAMILIES:
        items = list(candidates[fam])
        n = QUOTAS[fam]
        if rule == "random":
            chosen = items[:n]  # 精确还原标准池
        elif rule == "rollout_apparent":
            key = lambda t: abs(probe_pass_rate(t, profile_for(t, cfg), cfg, seed)
                                - 0.5)
            chosen = sorted(items, key=key)[:n]
        elif rule == "rollout_decontaminated":
            key = lambda t: abs(decontaminated_pass_rate(t, profile_for(t, cfg), cfg) - 0.5)
            chosen = sorted(items, key=key)[:n]
        elif rule == "frontier_apparent":
            key = lambda t: apparent_pass_rate(t, profile_for(t, cfg), cfg)
            chosen = sorted(items, key=key)[:n]
        elif rule == "oracle_signal":
            # 完美去污的上限：直接按预期组内奖励方差降序挑
            key = lambda t: -expected_signal_variance(t, profile_for(t, cfg), cfg)
            chosen = sorted(items, key=key)[:n]
        else:
            raise ValueError(f"unknown selector: {rule}")
        out.extend(chosen)
    return out


def _profiles(pool: list[Task], cfg: CouplingConfig) -> dict[str, CouplingProfile]:
    return {t.task_id: profile_for(t, cfg) for t in pool}


# ---------------------------------------------------------------------------
# 单臂运行
# ---------------------------------------------------------------------------
def run_arm(selector: str, coupling: CouplingConfig, vcfg: V3Config,
            seed: int | None = None) -> dict:
    seed = vcfg.seed if seed is None else seed
    learner = Learner(seed, vcfg.base_macro)
    controller = RefreshController(rho=vcfg.rho, eta=vcfg.eta)
    candidates0 = build_candidates(0, seed)
    initial = select_coupled(candidates0, selector, coupling, 0, seed)
    pool, pool_id, next_pid = initial, 0, 0
    profiles = _profiles(pool, coupling)
    rows: list[dict] = []
    branch_counts = {"U_only": 0, "acc_only": 0, "both": 0, "neither": 0}

    for w in range(1, vcfg.windows + 1):
        m = train_window_coupled(learner, pool, coupling, seed, w, profiles)
        macro = learner.macro11()
        log = WindowLog(w, pool_id, m["U"], m["acc"], m["trunc_rate"], macro,
                        0, U_correctness=m["U_correctness"])
        controller.observe(log)
        fired, info = controller.should_refresh(pool_id)
        by_u = info.get("reason", "").find("U_drop") >= 0
        by_acc = info.get("reason", "").find("acc_rise") >= 0
        if by_u and by_acc:
            branch_counts["both"] += 1
        elif by_u:
            branch_counts["U_only"] += 1
        elif by_acc:
            branch_counts["acc_only"] += 1
        else:
            branch_counts["neither"] += 1

        refresh = False
        if vcfg.refresh == "fixed3" and w in vcfg.fixed_windows:
            refresh = True
        elif vcfg.refresh == "arsi" and fired:
            refresh = True
        if refresh and w < vcfg.windows:
            next_pid += 1
            cand = build_candidates(next_pid, seed)
            pool = select_coupled(cand, selector, coupling, next_pid, seed)
            pool_id = next_pid
            profiles = _profiles(pool, coupling)

        rows.append({
            "window": w, "pool_id": pool_id, "macro": round(macro, 4),
            "U": m["U"], "U_correctness": m["U_correctness"],
            "signal_frac": round(m["signal_frac"], 4),
            "acc": round(m["acc"], 4), "trunc_rate": round(m["trunc_rate"], 4),
            "mean_variance": round(m["mean_variance"], 5),
            "mean_info": round(m["mean_info"], 5),
            "n_high_trunc": m["n_high_trunc"], "n_format_trap": m["n_format_trap"],
            "refresh": refresh, "reason": info.get("reason"),
        })

    endpoint = rows[-1]["macro"]
    return {
        "selector": selector, "seed": seed, "rows": rows,
        "endpoint": round(endpoint, 4),
        "gain": round(endpoint - vcfg.base_macro, 4),
        "branch_counts": branch_counts,
        "skills": {k: round(v, 6) for k, v in learner.skill.items()},
        "coupling": {"m1_length": coupling.m1_length,
                     "m2_grader": coupling.m2_grader,
                     "m3_signal_path": coupling.m3_signal_path,
                     "allow_format_gain": coupling.allow_format_gain},
        "refresh": vcfg.refresh,
    }


# ---------------------------------------------------------------------------
# 多种子统计（配对设计）
# ---------------------------------------------------------------------------
def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


def _std(xs: list[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def _ci95(xs: list[float]) -> list[float]:
    m, s, n = _mean(xs), _std(xs), len(xs)
    h = 1.96 * s / math.sqrt(n) if n > 1 else 0.0
    return [round(m - h, 4), round(m + h, 4)]


def paired_diff(runs_a: list[dict], runs_b: list[dict], label: str) -> dict:
    diffs = [a["endpoint"] - b["endpoint"] for a, b in zip(runs_a, runs_b)]
    ci = _ci95(diffs)
    return {
        "comparison": label, "n_pairs": len(diffs),
        "mean_diff": round(_mean(diffs), 4), "ci95": ci,
        "win_rate": round(sum(d > 0 for d in diffs) / len(diffs), 3),
        "direction": ("positive" if ci[0] > 0 else
                      "negative" if ci[1] < 0 else "not_distinguishable"),
        "per_seed": [round(d, 4) for d in diffs],
    }


def summarize(runs: list[dict]) -> dict:
    eps = [r["endpoint"] for r in runs]
    return {
        "n": len(runs), "endpoint_mean": round(_mean(eps), 4),
        "endpoint_ci95": _ci95(eps), "endpoints": [round(x, 4) for x in eps],
        "gain_mean": round(_mean(eps) - runs[0]["rows"][-1]["macro"]
                           + runs[0]["gain"], 4),
        "first_window_trunc_rate": runs[0]["rows"][0]["trunc_rate"],
        "last_window_signal_frac": runs[0]["rows"][-1]["signal_frac"],
    }


# ---------------------------------------------------------------------------
# E1 + E2：消融矩阵
# ---------------------------------------------------------------------------
def ablation_matrix(vcfg: V3Config, seeds: list[int]) -> dict:
    configs: dict[str, CouplingConfig] = {}
    for m1 in (True, False):
        for m2 in (True, False):
            for m3 in (True, False):
                key = f"M1{int(m1)}M2{int(m2)}M3{int(m3)}"
                configs[key] = CouplingConfig(m1_length=m1, m2_grader=m2,
                                              m3_signal_path=m3)
    out: dict[str, dict] = {}
    for key, cc in configs.items():
        runs_rand, runs_roll = [], []
        for s in seeds:
            runs_rand.append(run_arm("random", cc, vcfg, s))
            runs_roll.append(run_arm("rollout_apparent", cc, vcfg, s))
        d = paired_diff(runs_roll, runs_rand, "rollout_apparent - random")
        out[key] = {
            "config": {"m1_length": cc.m1_length, "m2_grader": cc.m2_grader,
                       "m3_signal_path": cc.m3_signal_path},
            "random": summarize(runs_rand),
            "rollout": summarize(runs_roll),
            "paired": d,
            "random_wins": d["direction"] == "negative",
            "random_pool_trunc_rate": runs_rand[0]["rows"][0]["trunc_rate"],
            "selected_pool_trunc_rate": runs_roll[0]["rows"][0]["trunc_rate"],
            "random_mean_variance": runs_rand[0]["rows"][0]["mean_variance"],
            "selected_mean_variance": runs_roll[0]["rows"][0]["mean_variance"],
        }
    return out


# ---------------------------------------------------------------------------
# E3：去污推论
# ---------------------------------------------------------------------------
def decontamination_experiment(vcfg: V3Config, seeds: list[int]) -> dict:
    cc = CouplingConfig()
    arms = {r: [] for r in SELECTORS}
    for s in seeds:
        for r in SELECTORS:
            arms[r].append(run_arm(r, cc, vcfg, s))
    summary = {r: summarize(v) for r, v in arms.items()}
    comps = [
        paired_diff(arms["rollout_apparent"], arms["random"],
                    "rollout_apparent - random"),
        paired_diff(arms["rollout_decontaminated"], arms["random"],
                    "rollout_decontaminated - random"),
        paired_diff(arms["rollout_decontaminated"], arms["rollout_apparent"],
                    "decontaminated - apparent"),
        paired_diff(arms["frontier_apparent"], arms["random"],
                    "frontier_apparent - random"),
        paired_diff(arms["oracle_signal"], arms["random"],
                    "oracle_signal - random"),
        paired_diff(arms["oracle_signal"], arms["rollout_apparent"],
                    "oracle_signal - rollout_apparent"),
    ]
    first = {r: {"trunc_rate": arms[r][0]["rows"][0]["trunc_rate"],
                 "n_high_trunc": arms[r][0]["rows"][0]["n_high_trunc"],
                 "n_format_trap": arms[r][0]["rows"][0]["n_format_trap"],
                 "mean_variance": arms[r][0]["rows"][0]["mean_variance"]}
             for r in SELECTORS}
    return {"summary": summary, "paired": comps, "first_window": first,
            "per_seed": {r: [x["endpoint"] for x in v] for r, v in arms.items()}}


# ---------------------------------------------------------------------------
# E4a：池大小 → 信号半衰期
# ---------------------------------------------------------------------------
def half_life_frontier(vcfg: V3Config, seed: int | None = None) -> dict:
    """不换池，扫池大小，测 U_w 相对首个窗口跌破 0.85 的窗口数。

    对应论文 §23 原句：'the half-life of a 400-task pool is three windows'。
    """
    seed = vcfg.seed if seed is None else seed
    cc = CouplingConfig()
    sizes = [150, 200, 300, 400, 600, 800]
    out, out_no_m1 = [], []
    cc_no_m1 = CouplingConfig(m1_length=False)
    for size in sizes:
        cand = build_candidates(0, seed)
        pool: list[Task] = []
        for fam in FAMILIES:
            share = QUOTAS[fam] / sum(QUOTAS.values())
            n = max(1, round(size * share))
            pool.extend(cand[fam][:n])
        for cfg_variant, bucket in ((cc, out), (cc_no_m1, out_no_m1)):
            learner = Learner(seed, vcfg.base_macro)
            prof = _profiles(pool, cfg_variant)
            us = []
            for w in range(1, 9):
                m = train_window_coupled(learner, pool, cfg_variant, seed, w, prof)
                us.append(m["U"])
            u0 = max(us[0], 1)
            ratios = [round(u / u0, 4) for u in us]
            cross = next((i + 1 for i, r in enumerate(ratios) if r <= 0.85), None)
            bucket.append({
                "pool_size": len(pool), "nominal_size": size,
                "U_sequence": us, "retention": ratios,
                "first_window_below_0.85": cross,
                "half_life_windows": cross,
                "min_retention": min(ratios),
            })
    return {"sizes": sizes, "results": out, "results_no_m1": out_no_m1,
            "paper_claim": "§23: the half-life of a 400-task pool is three windows",
            "matched_400": next(r for r in out if r["nominal_size"] == 400),
            "matched_400_no_m1": next(r for r in out_no_m1
                                      if r["nominal_size"] == 400)}


# ---------------------------------------------------------------------------
# E4b：rho × eta → 触发分支相图
# ---------------------------------------------------------------------------
def trigger_phase_diagram(vcfg: V3Config, seed: int | None = None) -> dict:
    """用一条固定的、不触发刷新的日志序列重放 Eq.4，扫 rho × eta。

    输出每个格点的 U 分支 / acc 分支 / 两者 触发次数，以及主导分支。
    标出论文点 (0.85, 0.10) 与 v2 原型的行为。
    """
    seed = vcfg.seed if seed is None else seed
    cc = CouplingConfig()
    cand = build_candidates(0, seed)
    pool = select_coupled(cand, "random", cc, 0, seed)
    learner = Learner(seed, vcfg.base_macro)
    prof = _profiles(pool, cc)
    hist: list[tuple[int, float, float]] = []  # (U, acc, macro)
    for w in range(1, 9):
        m = train_window_coupled(learner, pool, cc, seed, w, prof)
        hist.append((m["U"], m["acc"], learner.macro11()))

    rhos = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
    etas = [0.02, 0.05, 0.08, 0.10, 0.15, 0.20]
    grid = []
    for rho in rhos:
        row = []
        for eta in etas:
            u_only = acc_only = both = neither = 0
            for w in range(2, len(hist)):
                cur_u, cur_a, _ = hist[w]
                ref_u, ref_a, _ = hist[w - 2]
                by_u = cur_u <= rho * ref_u
                by_acc = (cur_a - ref_a) >= eta
                if by_u and by_acc:
                    both += 1
                elif by_u:
                    u_only += 1
                elif by_acc:
                    acc_only += 1
                else:
                    neither += 1
            fires = u_only + acc_only + both
            if fires == 0:
                dominant = "none"
            elif u_only + both > acc_only:
                dominant = "U"
            elif acc_only > u_only + both:
                dominant = "acc"
            else:
                dominant = "tie"
            row.append({"rho": rho, "eta": eta, "u_only": u_only,
                        "acc_only": acc_only, "both": both, "neither": neither,
                        "fires": fires, "dominant": dominant})
        grid.append(row)
    paper = next(c for r in grid for c in r
                 if c["rho"] == 0.85 and c["eta"] == 0.10)
    return {
        "rhos": rhos, "etas": etas, "grid": grid,
        "log_U": [h[0] for h in hist],
        "log_acc": [round(h[1], 4) for h in hist],
        "paper_point": paper,
        "paper_observation": "§6.3: The accuracy condition never fires alone.",
        "v2_prototype_observation": "v2 里 A-RSI-AccOnly 与主臂恒等（acc 分支单独复现全部触发）",
    }


# ---------------------------------------------------------------------------
# E5：复用时长扫描 —— 定位「选题器赢 → 随机赢」的交叉点
# ---------------------------------------------------------------------------
def reuse_scan(seeds: list[int]) -> dict:
    """§20 第二条机制的直接检验。

    原句："Random pools do not saturate within 4–8 windows ... so the data
    do not support the idea that longer training would let a controller
    overtake random." 随机池因保留结构性截断题而信号持久，选题池初期
    方差高但快速饱和。扫训练窗口数与换池策略，找差值翻负的交叉点。
    """
    windows_list = [4, 6, 8, 12, 16]
    out = []
    for nw in windows_list:
        for ref in ("none", "fixed3"):
            v = V3Config(windows=nw, refresh=ref,
                         fixed_windows=tuple(range(3, nw, 3)))
            cc = CouplingConfig()  # 论文原值 stop_weight=0.3
            R = [run_arm("random", cc, v, s) for s in seeds]
            A = [run_arm("rollout_apparent", cc, v, s) for s in seeds]
            d = paired_diff(A, R, f"rollout_apparent - random @w{nw}/{ref}")
            rv0 = _mean([x["rows"][0]["mean_variance"] for x in R])
            rvN = _mean([x["rows"][-1]["mean_variance"] for x in R])
            av0 = _mean([x["rows"][0]["mean_variance"] for x in A])
            avN = _mean([x["rows"][-1]["mean_variance"] for x in A])
            out.append({
                "windows": nw, "refresh": ref,
                "random_endpoint": summarize(R)["endpoint_mean"],
                "selector_endpoint": summarize(A)["endpoint_mean"],
                "diff": d["mean_diff"], "ci95": d["ci95"],
                "direction": d["direction"], "win_rate": d["win_rate"],
                "random_var_first": round(rv0, 5),
                "random_var_last": round(rvN, 5),
                "selector_var_first": round(av0, 5),
                "selector_var_last": round(avN, 5),
                "random_var_drift": round(rvN - rv0, 5),
                "selector_var_drift": round(avN - av0, 5),
            })
    return {
        "windows_list": windows_list, "results": out,
        "paper_claim": "§20: random pools do not saturate within 4–8 windows; "
                       "signal counts 209, 180, 189, 183 (flat after window 2)",
    }


# ---------------------------------------------------------------------------
# E6：终止项权重 × 高截断占比相图
# ---------------------------------------------------------------------------
def phase_grid(seeds: list[int]) -> dict:
    """把「随机赢」的相变边界画成网格，说明它不是普遍真理。"""
    stops = [0.3, 0.6, 1.0, 1.5, 2.0]
    fracs = [(0.39, 0.12), (0.60, 0.25), (0.80, 0.45)]
    grid = []
    for sw in stops:
        row = []
        for gf, of in fracs:
            cc = CouplingConfig(stop_weight=sw, geom_high_trunc_frac=gf,
                                other_high_trunc_frac=of)
            v = V3Config(refresh="none")
            R = [run_arm("random", cc, v, s) for s in seeds]
            A = [run_arm("rollout_apparent", cc, v, s) for s in seeds]
            d = paired_diff(A, R, "x")
            row.append({
                "stop_weight": sw, "geom_frac": gf, "other_frac": of,
                "diff": d["mean_diff"], "direction": d["direction"],
                "random_trunc_rate": _mean([x["rows"][0]["trunc_rate"] for x in R]),
                "selector_trunc_rate": _mean([x["rows"][0]["trunc_rate"] for x in A]),
            })
        grid.append(row)
    return {
        "stops": stops, "fracs": fracs, "grid": grid,
        "paper_stop_weight": 0.3,
        "paper_truncation": {"random_pool_pct": 21.9, "selected_pool_pct": 17.0},
    }


def run_all_v3(vcfg: V3Config | None = None, n_seeds: int = 10) -> dict:
    vcfg = vcfg or V3Config()
    seeds = [vcfg.seed + i * 101 for i in range(n_seeds)]
    short = seeds[:3]
    # E1：两种池复用设置并列，检验「随机赢」是否涌现
    emergence = {}
    for ref, label in (("none", "long_reuse_no_refresh"),
                       ("fixed3", "matched_refresh_fixed3")):
        v = V3Config(refresh=ref)
        arms = {r: [] for r in SELECTORS}
        for s in seeds:
            for r in SELECTORS:
                arms[r].append(run_arm(r, CouplingConfig(), v, s))
        comps = [paired_diff(arms[r], arms["random"], f"{r} - random")
                 for r in SELECTORS if r != "random"]
        emergence[label] = {
            "refresh": ref, "summary": {r: summarize(vs) for r, vs in arms.items()},
            "paired": comps,
            "per_seed": {r: [x["endpoint"] for x in vs] for r, vs in arms.items()},
            "first_window": {
                r: {"trunc_rate": arms[r][0]["rows"][0]["trunc_rate"],
                    "mean_variance": arms[r][0]["rows"][0]["mean_variance"],
                    "n_high_trunc": arms[r][0]["rows"][0]["n_high_trunc"]}
                for r in SELECTORS},
        }
    return {
        "config": {"windows": vcfg.windows, "seeds": seeds,
                   "refresh": vcfg.refresh, "rho": vcfg.rho, "eta": vcfg.eta},
        "emergence": emergence,
        "ablation": ablation_matrix(vcfg, seeds[:5]),
        "decontamination": decontamination_experiment(V3Config(refresh="none"), seeds),
        "reuse_scan": reuse_scan(short),
        "phase_grid": phase_grid(short),
        "half_life": half_life_frontier(vcfg),
        "trigger_phase": trigger_phase_diagram(vcfg),
    }
