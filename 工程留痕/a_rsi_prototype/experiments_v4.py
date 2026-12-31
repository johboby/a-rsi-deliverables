"""A-RSI 原型 v4 · 实验矩阵

E7  P1 可证伪预测：a_w 改成动态重采样后口径，ρ×η 相图里 U 分支是否回到主导
E8  P2 可证伪预测：token 预算（训练 4096 / 评测 8192）驱动截断，
                   池半衰期能否回到 §23 的三窗口
E9  三因素：日志口径 × 池复用时长 × 选题规则（配对差值 + 95% CI）
E10 外部标尺：用 §26 实测噪声（sd 0.52 / range 1.25 / 同权重 0.17）
     重新给前四轮所有效应差值定级
E11 §28 Training Health Gate：No-Refresh 是否会在窗口 7 前后提前停止
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from config_lock import (PAPER, ExperimentConfig, check_experiment,
                         noise_verdict, validate_paper)
from controller import RefreshController, WindowLog
from coupling_v4 import (EPSILON, EVAL_BUDGET, TRAIN_BUDGET, V4Config,
                         HealthGate, apparent_pass_rate_v4,
                         budget_profile_for, dynamic_resample,
                         summarize_log, train_window_v4)
from simulate import Learner
from task_gen import FAMILIES, QUOTAS, Task, build_candidates

BASE_MACRO = 57.77
DEFAULT_SEED = 20261028


@dataclass
class V4RunConfig:
    windows: int = 8
    seed: int = DEFAULT_SEED
    refresh: str = "fixed3"          # none | fixed3 | arsi
    fixed_windows: tuple[int, ...] = (3, 6)
    log_mode: str = "full"           # full | resampled
    selector: str = "random"
    rho: float = 0.85
    eta: float = 0.10


def select_v4(candidates: dict[str, list[Task]], rule: str,
              cfg: V4Config, pid: int, seed: int) -> list[Task]:
    out: list[Task] = []
    for fam in FAMILIES:
        items = list(candidates[fam])
        n = QUOTAS[fam]
        if rule == "random":
            chosen = items[:n]
        elif rule == "rollout":
            key = lambda t: abs(apparent_pass_rate_v4(
                t, budget_profile_for(t, cfg), cfg, seed) - 0.5)
            chosen = sorted(items, key=key)[:n]
        elif rule == "frontier":
            key = lambda t: apparent_pass_rate_v4(
                t, budget_profile_for(t, cfg), cfg, seed)
            chosen = sorted(items, key=key)[:n]
        else:
            raise ValueError(f"unknown selector: {rule}")
        out.extend(chosen)
    return out


def _profiles(pool: list[Task], cfg: V4Config) -> dict[str, object]:
    return {t.task_id: budget_profile_for(t, cfg) for t in pool}


def run_arm_v4(coupling: V4Config, run: V4RunConfig,
               seed: int | None = None) -> dict:
    seed = run.seed if seed is None else seed
    learner = Learner(seed, BASE_MACRO)
    controller = RefreshController(rho=run.rho, eta=run.eta)
    gate = HealthGate(coupling)
    cand0 = build_candidates(0, seed)
    pool = select_v4(cand0, run.selector, coupling, 0, seed)
    profiles = _profiles(pool, coupling)
    pool_id = next_pid = 0
    rows: list[dict] = []
    halted = False

    for w in range(1, run.windows + 1):
        if halted:
            break
        m = train_window_v4(learner, pool, coupling, seed, w, profiles)
        chosen = m[run.log_mode]
        macro = learner.macro11()
        log = WindowLog(w, pool_id, chosen["U"], chosen["acc"],
                        chosen["trunc_rate"], macro, 0,
                        U_correctness=chosen["U_correctness"])
        controller.observe(log)
        fired, info = controller.should_refresh(pool_id)

        gate_entry = None
        if coupling.health_gate:
            gate_entry = gate.check(w, m["records"])
            if gate_entry["halted"]:
                halted = True

        refresh = False
        if run.refresh == "fixed3" and w in run.fixed_windows:
            refresh = True
        elif run.refresh == "arsi" and fired:
            refresh = True
        if refresh and w < run.windows and not halted:
            next_pid += 1
            cand = build_candidates(next_pid, seed)
            pool = select_v4(cand, run.selector, coupling, next_pid, seed)
            profiles = _profiles(pool, coupling)
            pool_id = next_pid

        rows.append({
            "window": w, "pool_id": pool_id, "macro": round(macro, 4),
            "U": chosen["U"], "U_correctness": chosen["U_correctness"],
            "acc": round(chosen["acc"], 4),
            "trunc_rate": round(chosen["trunc_rate"], 4),
            "signal_frac": round(chosen["signal_frac"], 4),
            "mean_variance": round(chosen["mean_variance"], 5),
            "n_prompts": chosen["n_prompts"],
            "n_dropped_by_resampling": m["n_dropped"],
            "refresh": refresh, "reason": info.get("reason"),
            "health_gate": gate_entry,
        })

    endpoint = rows[-1]["macro"] if rows else BASE_MACRO
    return {
        "selector": run.selector, "log_mode": run.log_mode,
        "refresh": run.refresh, "seed": seed, "rows": rows,
        "endpoint": round(endpoint, 4), "gain": round(endpoint - BASE_MACRO, 4),
        "halted": halted, "halted_at": gate.halted_at,
        "health_log": gate.log,
    }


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


def paired_diff(a: list[dict], b: list[dict], label: str) -> dict:
    diffs = [x["endpoint"] - y["endpoint"] for x, y in zip(a, b)]
    ci = _ci95(diffs)
    return {"comparison": label, "n_pairs": len(diffs),
            "mean_diff": round(_mean(diffs), 4), "ci95": ci,
            "win_rate": round(sum(d > 0 for d in diffs) / len(diffs), 3),
            "direction": ("positive" if ci[0] > 0 else
                          "negative" if ci[1] < 0 else "not_distinguishable"),
            "per_seed": [round(d, 4) for d in diffs]}


# ---------------------------------------------------------------------------
# E7：双流 ρ×η 相图（P1 的核心检验）
# ---------------------------------------------------------------------------
def trigger_phase_v4(coupling: V4Config | None = None,
                     seed: int = DEFAULT_SEED) -> dict:
    """同一条训练日志，分别用 full / resampled 口径重放 Eq.4。"""
    cfg = coupling or V4Config()
    cand = build_candidates(0, seed)
    pool = select_v4(cand, "random", cfg, 0, seed)
    learner = Learner(seed, BASE_MACRO)
    profiles = _profiles(pool, cfg)
    hist: dict[str, list[dict]] = {"full": [], "resampled": []}
    for w in range(1, 9):
        m = train_window_v4(learner, pool, cfg, seed, w, profiles)
        for mode in hist:
            hist[mode].append(m[mode])

    rhos = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
    etas = [0.02, 0.05, 0.08, 0.10, 0.15, 0.20]
    out: dict[str, dict] = {}
    for mode, logs in hist.items():
        grid = []
        for rho in rhos:
            row = []
            for eta in etas:
                u_only = acc_only = both = neither = 0
                for w in range(2, len(logs)):
                    cur, ref = logs[w], logs[w - 2]
                    by_u = cur["U"] <= rho * max(ref["U"], 1)
                    by_acc = (cur["acc"] - ref["acc"]) >= eta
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
                    dom = "none"
                elif u_only + both > acc_only:
                    dom = "U"
                elif acc_only > u_only + both:
                    dom = "acc"
                else:
                    dom = "tie"
                row.append({"rho": rho, "eta": eta, "u_only": u_only,
                            "acc_only": acc_only, "both": both,
                            "neither": neither, "fires": fires,
                            "dominant": dom})
            grid.append(row)
        paper = next(c for r in grid for c in r
                     if c["rho"] == 0.85 and c["eta"] == 0.10)
        out[mode] = {
            "grid": grid, "paper_point": paper,
            "log_U": [x["U"] for x in logs],
            "log_acc": [round(x["acc"], 4) for x in logs],
            "log_n_prompts": [x["n_prompts"] for x in logs],
        }
    paper_full = out["full"]["paper_point"]
    paper_res = out["resampled"]["paper_point"]
    return {
        "rhos": rhos, "etas": etas, "modes": out,
        "paper_observation": "§6.3: The accuracy condition never fires alone.",
        "p1_prediction": "把 a_w 改成重采样后口径，U 分支应回到主导",
        "p1_verdict": ("SUPPORTED" if paper_res["dominant"] == "U"
                       and paper_full["dominant"] != "U"
                       else "PARTIAL" if paper_res["dominant"] != paper_full["dominant"]
                       else "NOT_SUPPORTED"),
        "full_paper_point": paper_full,
        "resampled_paper_point": paper_res,
        "n_dropped_by_resampling": [400 - n for n in out["resampled"]["log_n_prompts"]],
    }


def trigger_phase_v3_baseline(seed: int = DEFAULT_SEED) -> dict:
    """P1 的**干净对照**：在 v3 结构（acc 分支主导）上直接做双流。

    E7 里 v4 的 token 预算模型让 U 衰减更陡，full 口径本来就是 U 主导，
    所以「从 acc 翻到 U」这个预测在 v4 里不适用。这里回到 v3 的解析
    trunc_p 结构，只改 a_w 口径，看 Eq.4 的主导分支是否真的翻转。
    """
    import random

    import coupling as v3
    from coupling import CouplingConfig, profile_for, rollout_group
    from coupling_v4 import (EPSILON, PromptRecord, dynamic_resample,
                             summarize_log)
    from task_gen import build_pool

    cfg = CouplingConfig()
    pool = build_pool(1, seed)
    learner = Learner(seed, BASE_MACRO)
    profs = {t.task_id: profile_for(t, cfg) for t in pool}
    hist: dict[str, list[dict]] = {"full": [], "resampled": []}

    for w in range(1, 9):
        records: list[PromptRecord] = []
        fam_var = {f: [] for f in FAMILIES}
        for t in pool:
            prof = profs[t.task_id]
            trng = random.Random(f"{seed}:{t.task_id}:{w}:v3")
            p = min(0.97, learner.p_correct(t)
                    + (cfg.length_confound_bonus if prof.high_trunc else 0.0))
            fr, cr, nc, nt, ntr = rollout_group(t, prof, p, cfg, trng)
            var = (sum((x - sum(fr) / len(fr)) ** 2 for x in fr) / len(fr))
            records.append(PromptRecord(t.task_id, t.family, fr, cr,
                                        nc, nt, ntr, var))
            fam_var[t.family].append(var)
            learner.exposure[t.task_id] = learner.exposure.get(t.task_id, 0) + 1
        for f in FAMILIES:
            if fam_var[f]:
                learner.skill[f] += 0.012 * (sum(fam_var[f]) / len(fam_var[f]))
        hist["full"].append(summarize_log(records, EPSILON))
        hist["resampled"].append(
            summarize_log(dynamic_resample(records, EPSILON), EPSILON))

    rhos = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
    etas = [0.02, 0.05, 0.08, 0.10, 0.15, 0.20]
    out = {}
    for mode, logs in hist.items():
        grid = []
        for rho in rhos:
            row = []
            for eta in etas:
                u_only = acc_only = both = 0
                for w in range(2, len(logs)):
                    cur, ref = logs[w], logs[w - 2]
                    by_u = cur["U"] <= rho * max(ref["U"], 1)
                    by_acc = (cur["acc"] - ref["acc"]) >= eta
                    if by_u and by_acc:
                        both += 1
                    elif by_u:
                        u_only += 1
                    elif by_acc:
                        acc_only += 1
                fires = u_only + acc_only + both
                dom = ("none" if fires == 0 else
                       "U" if u_only + both > acc_only else
                       "acc" if acc_only > u_only + both else "tie")
                row.append({"rho": rho, "eta": eta, "u_only": u_only,
                            "acc_only": acc_only, "both": both,
                            "fires": fires, "dominant": dom})
            grid.append(row)
        paper = next(c for r in grid for c in r
                     if c["rho"] == 0.85 and c["eta"] == 0.10)
        out[mode] = {"grid": grid, "paper_point": paper,
                     "log_U": [x["U"] for x in logs],
                     "log_acc": [round(x["acc"], 4) for x in logs],
                     "log_n_prompts": [x["n_prompts"] for x in logs]}
    f, r = out["full"]["paper_point"], out["resampled"]["paper_point"]
    return {
        "rhos": rhos, "etas": etas, "modes": out,
        "full_paper_point": f, "resampled_paper_point": r,
        "dominant_flipped": f["dominant"] != r["dominant"],
        "p1_clean_verdict": (
            "SUPPORTED" if f["dominant"] == "acc" and r["dominant"] == "U"
            else "PARTIAL" if f["dominant"] != r["dominant"]
            else "NOT_SUPPORTED"),
        "n_dropped_by_resampling": [400 - n
                                    for n in out["resampled"]["log_n_prompts"]],
        "note": "与 E7 的区别：本函数用 v3 的解析 trunc_p 结构，"
                "唯一变量是 a_w 是否经动态重采样，因此是 P1 的干净检验",
    }


# ---------------------------------------------------------------------------
# E8：token 预算下的池半衰期（P2）
# ---------------------------------------------------------------------------
def half_life_v4(seed: int = DEFAULT_SEED) -> dict:
    """二维扫描：暴露坍缩（池饱和）× 完成率红利（学会短 CoT）。

    论文 §23：400 题池半衰期三窗口。
    v4 初版只扫 completion_gain，结果方向相反（U 反而上升）——因为
    截断题组内奖励恒为 0、本就不计入 U，减少截断等于增加有信号题。
    真正让 U_w 衰减的是**普通题暴露后 p→ceiling、组内奖励全同**，
    故本版把 collapse_rate 作为主变量。
    """
    collapses = [0.0, 0.02, 0.05, 0.08, 0.12, 0.18, 0.25]
    completions = [0.0, 0.30]
    out = []
    for g in completions:
        for c in collapses:
            cfg = V4Config(completion_gain=g, collapse_rate=c)
            cand = build_candidates(0, seed)
            pool = select_v4(cand, "random", cfg, 0, seed)
            learner = Learner(seed, BASE_MACRO)
            profiles = _profiles(pool, cfg)
            us_full, us_res, trunc = [], [], []
            for w in range(1, 9):
                m = train_window_v4(learner, pool, cfg, seed, w, profiles)
                us_full.append(m["full"]["U"])
                us_res.append(m["resampled"]["U"])
                trunc.append(m["full"]["trunc_rate"])

            def _cross(us):
                r = [round(u / max(us[0], 1), 4) for u in us]
                return (next((i + 1 for i, x in enumerate(r)
                              if x <= 0.85), None), r)
            c_full, r_full = _cross(us_full)
            c_res, r_res = _cross(us_res)
            out.append({
                "completion_gain": g, "collapse_rate": c,
                "U_full": us_full, "U_resampled": us_res,
                "retention_full": r_full, "retention_resampled": r_res,
                "half_life_full": c_full, "half_life_resampled": c_res,
                "min_retention_full": min(r_full),
                "trunc_rate_first": round(trunc[0], 4),
                "trunc_rate_last": round(trunc[-1], 4),
            })
    hit = [r for r in out
           if r["half_life_full"] == 3 or r["half_life_resampled"] == 3]
    return {
        "collapses": collapses, "completions": completions, "results": out,
        "paper_claim": "§23: the half-life of a 400-task pool is three windows",
        "train_budget": 4096, "eval_budget": 8192,
        "cells_reaching_three_windows": [
            {"completion_gain": r["completion_gain"],
             "collapse_rate": r["collapse_rate"],
             "half_life_full": r["half_life_full"],
             "half_life_resampled": r["half_life_resampled"]} for r in hit],
        "p2_verdict": "SUPPORTED" if hit else "NOT_SUPPORTED",
        "mechanism_note": "completion_gain 减少截断 → 有信号题增多 → U 上升（方向相反）；"
                          "collapse_rate 让普通题组内方差归零 → U 下降。"
                          "两者作用通路不同，需在报告里分开写。",
    }


# ---------------------------------------------------------------------------
# E9：三因素实验
# ---------------------------------------------------------------------------
def three_factor(seeds: list[int]) -> dict:
    """日志口径 × 复用时长 × 选题规则；3 配对种子。"""
    windows_list = [4, 8, 12]
    cells = []
    for mode in ("full", "resampled"):
        for w in windows_list:
            cou = V4Config()
            run_base = V4RunConfig(windows=w, refresh="none", log_mode=mode)
            R = [run_arm_v4(cou, V4RunConfig(**{**run_base.__dict__,
                                                "selector": "random"}), s)
                 for s in seeds]
            S = [run_arm_v4(cou, V4RunConfig(**{**run_base.__dict__,
                                                "selector": "rollout"}), s)
                 for s in seeds]
            d = paired_diff(S, R, f"rollout - random @w{w}/{mode}")
            cells.append({
                "log_mode": mode, "windows": w,
                "random_endpoint": round(_mean([x["endpoint"] for x in R]), 4),
                "rollout_endpoint": round(_mean([x["endpoint"] for x in S]), 4),
                "diff": d["mean_diff"], "ci95": d["ci95"],
                "direction": d["direction"],
                "noise_level": noise_verdict(d["mean_diff"])["level"],
                "random_var_last": round(_mean(
                    [x["rows"][-1]["mean_variance"] for x in R]), 5),
                "rollout_var_last": round(_mean(
                    [x["rows"][-1]["mean_variance"] for x in S]), 5),
            })
    return {"windows_list": windows_list, "n_seeds": len(seeds),
            "cells": cells,
            "note": "日志口径只影响控制器看到的信号；学习侧两模式完全相同，"
                    "故端点分数差异只来自换池时机（此处 refresh=none，理论上应一致）"}


# ---------------------------------------------------------------------------
# E10：用 §26 实测噪声给前四轮所有效应定级
# ---------------------------------------------------------------------------
def noise_calibration() -> dict:
    effects = [
        ("paper", "A-RSI 主增益 57.77→61.05", 3.28),
        ("paper", "Format-corrected 增益（§19）", 3.27),
        ("paper", "MiMo A-RSI − continued reuse（Appendix L）", 0.70),
        ("paper", "MiMo A-RSI − every-window（Appendix L）", 0.02),
        ("paper", "MiMo A-RSI − periodic（Appendix L）", 0.18),
        ("paper", "Table 5 failure-prioritized − random", -2.63),
        ("paper", "Table 5 ladder − random", -0.82),
        ("paper", "Table 5 rollout − random", -1.45),
        ("paper", "§26 同权重两次评测差", 0.17),
        ("v2", "A-RSI − Fixed-3（逐窗口恒等）", 0.000),
        ("v2", "A-RSI − No-Refresh @窗口6", 0.534),
        ("v2", "A-RSI − Continuous", 1.192),
        ("v2", "A-RSI − Periodic", 0.244),
        ("v2", "Select-Rollout − random", 0.378),
        ("v2", "原始增益", 3.309),
        ("v2", "格式校正后增益", 1.683),
        ("v3", "长复用 rollout − random", -0.067),
        ("v3", "固定三窗口 rollout − random", 0.202),
        ("v3", "长复用 oracle − random", 0.290),
        ("v3", "长复用 w16 rollout − random", -0.271),
        ("v3", "固定三窗口 frontier − random", -0.553),
    ]
    rows = []
    for src, label, e in effects:
        v = noise_verdict(e)
        rows.append({"source": src, "label": label, **v})
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["level"]] = counts.get(r["level"], 0) + 1
    return {
        "benchmark": {
            "same_weight_eval_diff": PAPER["noise_same_weights_eval_diff"].value,
            "ladder_sd": PAPER["noise_ladder_sd"].value,
            "ladder_range": PAPER["noise_ladder_range"].value,
            "ladder_scores": PAPER["noise_ladder_scores"].value,
            "source": "§26 Evaluation Protocol and Noise Analysis",
        },
        "rows": rows, "counts": counts,
        "verdict": "原型里绝大多数机制级差值都小于 §26 的单次运行 sd 0.52 或"
                   "同权重评测差 0.17，只能证明机制方向，不能预测真实栈上的"
                   "可观测效应；超过观测极差 1.25 的才值得做重复训练臂检验。",
    }


# ---------------------------------------------------------------------------
# E11：§28 Training Health Gate
# ---------------------------------------------------------------------------
def health_gate_experiment(seeds: list[int]) -> dict:
    cou = V4Config(health_gate=True)
    arms: dict[str, list[dict]] = {}
    for ref, label in (("none", "No-Refresh"), ("fixed3", "Fixed-3"),
                       ("arsi", "A-RSI")):
        arms[label] = [run_arm_v4(
            cou, V4RunConfig(refresh=ref, windows=8), s) for s in seeds]
    out = {}
    for label, runs in arms.items():
        halted = [r["halted"] for r in runs]
        at = [r["halted_at"] for r in runs if r["halted_at"]]
        out[label] = {
            "halted_seeds": sum(halted), "n_seeds": len(runs),
            "halted_at_windows": at,
            "mean_last_window": round(_mean(
                [r["rows"][-1]["window"] for r in runs]), 2),
            "endpoint_mean": round(_mean([r["endpoint"] for r in runs]), 4),
            "sample_health_log": runs[0]["health_log"],
        }
    return {
        "arms": out,
        "paper": "§28 No-Refresh failed twice at window 7 with 94/100 normal "
                 "steps, 35 zero-signal warnings；§31 记 S31 停止、S32 未观测",
        "config": {"health_min_normal_frac": cou.health_min_normal_frac},
    }


def health_gate_frontier(seeds: list[int]) -> dict:
    """E11b：扫池饱和强度，找 No-Refresh 触发 §28 健康门提前停跑的条件。

    §31 说 No-Refresh 在 S31 停止、S32 未观测，§23 因此判定预注册主终点
    Frontier−No-Refresh 无读数。这里检验该「对照臂提前死亡」在原型里
    是否可复现，以及换池是否真的能把它救回来。
    """
    collapses = [0.0, 0.02, 0.05, 0.08, 0.12, 0.18]
    out = []
    for c in collapses:
        cou = V4Config(health_gate=True, collapse_rate=c)
        row: dict = {"collapse_rate": c}
        for ref, label in (("none", "No-Refresh"), ("fixed3", "Fixed-3")):
            runs = [run_arm_v4(cou, V4RunConfig(refresh=ref, windows=8), s)
                    for s in seeds]
            warns = []
            for r in runs:
                warns.append([x["zero_signal_warnings"]
                              for x in r["health_log"]])
            n_common = min(len(w) for w in warns)
            mean_warns = [round(_mean([w[i] for w in warns]), 1)
                          for i in range(n_common)]
            all_steps = [x["normal_optimizer_steps"] for r in runs
                         for x in r["health_log"]]
            row[label] = {
                "halted_seeds": sum(r["halted"] for r in runs),
                "n_seeds": len(runs),
                "halted_at_windows": [r["halted_at"] for r in runs
                                      if r["halted_at"]],
                "mean_last_window": round(
                    _mean([r["rows"][-1]["window"] for r in runs]), 2),
                "zero_signal_warnings": mean_warns,
                "min_normal_steps": min(all_steps) if all_steps else None,
            }
        out.append(row)
    triggered = [r["collapse_rate"] for r in out
                 if r["No-Refresh"]["halted_seeds"] > 0]
    return {
        "collapses": collapses, "results": out,
        "no_refresh_halts_at_collapse": triggered,
        "paper": "§28: No-Refresh failed twice at window 7 with 94/100 normal "
                 "steps, 35 zero-signal warnings; §31: S31 halted, S32 unobserved; "
                 "§23 ✗: pre-registered primary endpoint has no reading",
        "prereg_consequence": "对照臂提前停止会让预注册主终点无读数；"
                              "复现时应预登记兜底口径（如统一窗口 6 比较 + "
                              "last-observation-carried-forward 敏感性区间）",
    }


def run_all_v4(n_seeds: int = 10) -> dict:
    seeds = [DEFAULT_SEED + i * 101 for i in range(n_seeds)]
    short = seeds[:3]
    return {
        "config": {
            "seeds": seeds, "n_seeds": n_seeds,
            "train_budget": TRAIN_BUDGET, "eval_budget": EVAL_BUDGET,
            "epsilon": EPSILON,
            "paper_config_selfcheck": validate_paper(),
            "experiment_deviation_check": check_experiment(
                ExperimentConfig(name="v4_main", dynamic_resampling=True,
                                 prototype_only={"dynamic_resampling": True})),
        },
        "e7_trigger_phase": trigger_phase_v4(),
        "e7b_v3_clean_control": trigger_phase_v3_baseline(),
        "e8_half_life": half_life_v4(),
        "e9_three_factor": three_factor(short),
        "e10_noise_calibration": noise_calibration(),
        "e11_health_gate": health_gate_experiment(short),
        "e11b_health_frontier": health_gate_frontier(short),
    }
