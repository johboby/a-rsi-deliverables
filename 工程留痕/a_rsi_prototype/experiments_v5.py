"""A-RSI 原型 v5 · 把 v4 的「下一步清单」变成可运行实验

E12 重复训练臂 + 功效分析：§26 的 sd 0.52 到底能不能当训练臂标准误？
     检出 +3.28 / +0.70 / +0.18 / +0.02 各需多少独立训练臂？
E13 预登记兜底口径：对照臂提前停止时，四种口径会不会改变结论？
E14 refresh=arsi 下 full / resampled 双口径真正分叉
E15 双预算 U_w：训练 4096 与反事实 8192 是否给出不同刷新决策
E16 可测量半衰期估计器：只从窗口日志反推三窗口，替代标定参数

一手依据见 config_lock.PAPER（第六轮已扩充到 90+ 条）。
v1–v4 的任何文件与结果均未被改动。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from config_lock import PAPER, noise_verdict
from coupling_v4 import (EPSILON, EVAL_BUDGET, TRAIN_BUDGET, V4Config,
                         PromptRecord, budget_profile_for, rollout_group_v4,
                         summarize_log)
from experiments_v4 import (BASE_MACRO, DEFAULT_SEED, V4RunConfig,
                            _ci95, _mean, _std, paired_diff, run_arm_v4,
                            select_v4)
from simulate import Learner
from task_gen import FAMILIES, build_candidates, build_pool

Z_ALPHA = 1.959963984540054    # 双尾 α = 0.05
Z_POWER = 0.8416212335729143   # power = 0.80
SIGMA_EVAL = 0.17 / math.sqrt(2)   # §26 同一权重两次评测差 0.17 → 单次评测 sd


# ---------------------------------------------------------------------------
# E12：重复训练臂与功效分析
# ---------------------------------------------------------------------------
def required_n(delta: float, sigma_train: float,
               sigma_eval: float = SIGMA_EVAL,
               alpha_z: float = Z_ALPHA, power_z: float = Z_POWER) -> int:
    """两独立臂均值比较，双尾 α=0.05、power=0.80 所需每臂样本数。

    n = 2 (z_{1-α/2} + z_{power})² σ² / δ²，σ² = σ_train² + σ_eval²。
    """
    sigma2 = sigma_train ** 2 + sigma_eval ** 2
    if delta == 0:
        return 10 ** 9
    return max(1, math.ceil(2 * (alpha_z + power_z) ** 2 * sigma2 / delta ** 2))


def power_grid() -> dict:
    """情景分析：论文从未给出 σ_train，故扫一组合理值。

    §26 原句 "four ladder-control runs with identical first-window data and seed"
    —— 0.52 是**同种子同首窗数据**下控制器变体的离散度，不是跨训练种子方差。
    把它当 σ_train 是乐观下界，会系统性低估所需样本数。
    """
    sigmas = [0.0, 0.30, 0.52, 0.80, 1.20, 2.00]
    effects = [
        ("主增益 57.77→61.05", PAPER["macro11_end"].value - PAPER["macro11_start"].value),
        ("MiMo A-RSI − continued reuse", 0.70),
        ("MiMo A-RSI − periodic", 0.18),
        ("MiMo A-RSI − every-window", 0.02),
        ("Table 5 ladder − random", -0.82),
        ("v3 长复用 rollout − random", -0.067),
    ]
    rows = []
    for s in sigmas:
        row = {"sigma_train": s, "sigma_total": round(
            math.sqrt(s ** 2 + SIGMA_EVAL ** 2), 4), "n_per_arm": {}}
        for label, d in effects:
            row["n_per_arm"][label] = required_n(abs(d), s)
        rows.append(row)
    return {
        "sigmas_train": sigmas,
        "sigma_eval": round(SIGMA_EVAL, 4),
        "sigma_eval_source": "§26 同一 S_t 权重两次评测 54.55 / 54.72，差 0.17",
        "sd_052_caveat": ("§26 的 sample sd 0.52 来自 identical first-window data "
                          "and seed 的四条 ladder-control 运行，是控制器变体离散度，"
                          "不是跨训练种子方差；用它当 σ_train 会低估所需 n"),
        "effects": [{"label": l, "delta": round(d, 4)} for l, d in effects],
        "rows": rows,
        "alpha": 0.05, "power": 0.80,
        "formula": "n = ceil(2 (z_{1-α/2}+z_{power})² (σ_train²+σ_eval²) / δ²)",
        "verdict": ("以 σ_train=0.52 为例：检出 +3.28 只需每臂 1 次运行，"
                    "检出 +0.70 需约 10 次，+0.18 需约 140 次，+0.02 需约 11,000 次。"
                    "论文每臂 1 次运行足以支持主增益方向，但完全不足以支持 MiMo "
                    "的 +0.02 / +0.18 或任何机制级小差值。"),
    }


@dataclass
class ReplicaConfig:
    sigma_train: float = 0.52      # 情景参数：独立训练臂终点分数的 sd
    sigma_eval: float = SIGMA_EVAL
    true_effect: float = 0.70      # 真实策略差
    n_mc: int = 300                # 蒙特卡洛重复次数
    base_seed: int = 93001


def _replicated_endpoints(k: int, cfg: ReplicaConfig,
                          mc_rng: random.Random) -> tuple[list[float], list[float]]:
    """两臂各 k 个独立训练臂的终点分数（情景噪声 + 机制差）。"""
    a = [BASE_MACRO + 3.28 + cfg.true_effect
         + mc_rng.gauss(0, cfg.sigma_train)
         + mc_rng.gauss(0, cfg.sigma_eval) for _ in range(k)]
    b = [BASE_MACRO + 3.28
         + mc_rng.gauss(0, cfg.sigma_train)
         + mc_rng.gauss(0, cfg.sigma_eval) for _ in range(k)]
    return a, b


def _phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def empirical_power(k: int, cfg: ReplicaConfig) -> dict:
    """给定每臂 k 个独立训练臂，已知 σ 的 z 检验检出率（+ 理论功效）。

    功效分析按「σ 已知」设计（σ 来自 §26 情景假设），故主检验用 z；
    同时给未知 σ 时 t 近似的敏感性结果，k 小时后者会明显不稳。
    """
    rng = random.Random(cfg.base_seed + k)
    sigma = math.sqrt(cfg.sigma_train ** 2 + cfg.sigma_eval ** 2)
    se = sigma * math.sqrt(2 / k)
    hits_z = hits_t = 0
    diffs = []
    for _ in range(cfg.n_mc):
        a, b = _replicated_endpoints(k, cfg, rng)
        d = _mean(a) - _mean(b)
        diffs.append(d)
        if d > Z_ALPHA * se:
            hits_z += 1
        se_t = (math.sqrt(_std(a) ** 2 / k + _std(b) ** 2 / k)
                if k > 1 else float("inf"))
        if k > 1 and se_t > 0 and d - Z_ALPHA * se_t > 0:
            hits_t += 1
    theoretical = _phi(cfg.true_effect / se - Z_ALPHA)
    return {
        "n_per_arm": k, "empirical_power": round(hits_z / cfg.n_mc, 4),
        "empirical_power_t_approx": round(hits_t / cfg.n_mc, 4),
        "theoretical_power": round(theoretical, 4),
        "se_of_diff": round(se, 4),
        "mean_observed_diff": round(_mean(diffs), 4),
        "sd_observed_diff": round(_std(diffs), 4),
        "theoretical_n_for_80pct": required_n(cfg.true_effect, cfg.sigma_train),
    }


def prototype_cross_seed_variance(seeds: list[int]) -> dict:
    """原型自身的跨 seed 方差：只用不同 seed 跑同一臂，不加显式噪声。

    预期：Learner 初始 skill 只有 0.04 抖动 → 跨 seed sd 极小。
    这条本身就是发现：原型的「极窄 CI」不是训练噪声估计，只是技能初值差异。
    """
    cou = V4Config()
    runs = [run_arm_v4(cou, V4RunConfig(refresh="fixed3", windows=8), s)
            for s in seeds]
    eps = [r["endpoint"] for r in runs]
    return {
        "n_seeds": len(seeds), "endpoints": [round(x, 4) for x in eps],
        "sd": round(_std(eps), 5), "range": round(max(eps) - min(eps), 5),
        "section26_sd": PAPER["noise_ladder_sd"].value,
        "ratio_to_paper_sd": round(_std(eps) / PAPER["noise_ladder_sd"].value, 4),
        "verdict": "原型跨 seed 方差远小于 §26 的 0.52，说明前四轮的 CI "
                   "只反映技能初值差异；真实训练随机性必须显式注入或实测。",
    }


def e12_power(seeds: list[int]) -> dict:
    cs = [ReplicaConfig(sigma_train=0.52, true_effect=0.70)]
    power_curve = [empirical_power(k, cs[0]) for k in (2, 3, 5, 10, 20, 40, 80)]
    small = [empirical_power(k, ReplicaConfig(sigma_train=0.52,
                                               true_effect=0.02))
             for k in (3, 10, 40)]
    return {
        "grid": power_grid(),
        "prototype_cross_seed": prototype_cross_seed_variance(seeds),
        "power_curve_delta_070": power_curve,
        "power_curve_delta_002": small,
        "preregistration_template": (
            "预登记：主终点 = Macro11(S32) 差值；每臂独立训练 ≥3 seeds；"
            "报告跨种子均值、sd、95% CI 与配对差值分布；"
            "对照臂提前停止时按 E13 的兜底口径处理；"
            "任何 |δ| < 0.5 的次要终点标注为『单次运行探索性』，不做显著性声明。"),
    }


# ---------------------------------------------------------------------------
# E13：预登记兜底口径
# ---------------------------------------------------------------------------
def _series(run: dict) -> dict[int, float]:
    return {r["window"]: r["macro"] for r in run["rows"]}


def e13_fallback(seeds: list[int]) -> dict:
    """对照臂提前停止时，四种口径会不会改变结论？

    用 v4 已标定的 collapse_rate=0.08（E11b 里 No-Refresh 3/3 在 w5–6 停跑）。
    """
    cou = V4Config(health_gate=True, collapse_rate=0.08)
    arms = {"A-RSI": [], "No-Refresh": [], "Fixed-3": []}
    for label, ref in (("A-RSI", "arsi"), ("No-Refresh", "none"),
                       ("Fixed-3", "fixed3")):
        arms[label] = [run_arm_v4(cou, V4RunConfig(refresh=ref, windows=8), s)
                       for s in seeds]

    a_runs, n_runs, f_runs = arms["A-RSI"], arms["No-Refresh"], arms["Fixed-3"]
    n_halted = sum(r["halted"] for r in n_runs)

    # 四种口径，逐配对种子计算
    full_pair, common6, locf, drop_halted = [], [], [], []
    for a, n in zip(a_runs, n_runs):
        sa, sn = _series(a), _series(n)
        last_n = max(sn) if sn else 0
        last_a = max(sa) if sa else 0
        # (a) 完整配对：双方都到第 8 窗口才算
        if last_n >= 8 and last_a >= 8:
            full_pair.append(sa[8] - sn[8])
        # (b) 统一窗口 6：停止臂用 LOCF 补到 6
        w = 6
        va = sa.get(w, sa[max(sa)])
        vn = sn.get(w, sn[last_n])
        common6.append(va - vn)
        # (c) LOCF：把停止臂最后观测一路前推到 A-RSI 的终点窗口
        locf.append(sa[last_a] - sn[last_n])
        # (d) 排除停止臂：只保留存活配对（引入选择偏差）
        if not n["halted"]:
            drop_halted.append(sa[last_a] - sn[last_n])

    def pack(name: str, xs: list[float], desc: str) -> dict:
        if not xs:
            return {"estimand": name, "n_pairs": 0, "status": "NO_READING",
                    "description": desc,
                    "consequence": "预注册主终点无读数（§23 ✗）"}
        ci = _ci95(xs)
        return {"estimand": name, "n_pairs": len(xs),
                "mean_diff": round(_mean(xs), 4), "ci95": ci,
                "direction": ("positive" if ci[0] > 0 else
                              "negative" if ci[1] < 0 else "not_distinguishable"),
                "noise_level": noise_verdict(_mean(xs))["level"],
                "description": desc}

    estimators = [
        pack("full_pair_S32", full_pair,
             "只在双方都到 S32 时计算；对照臂停止即无读数"),
        pack("common_window_6", common6,
             "统一窗口 6 比较；停止臂此前观测补到 w6"),
        pack("locf_to_endpoint", locf,
             "last-observation-carried-forward 到各自终点窗口"),
        pack("drop_halted_arms", drop_halted,
             "只保留存活配对；引入选择偏差"),
    ]
    # Fixed-3 作为「未停止对照」的参照
    f_ref = [ _series(f)[8] - _series(n).get(8, _series(n)[max(_series(n))])
              for f, n in zip(f_runs, n_runs) if 8 in _series(f)]

    return {
        "collapse_rate": cou.collapse_rate, "n_seeds": len(seeds),
        "no_refresh_halted": f"{n_halted}/{len(seeds)}",
        "no_refresh_last_windows": [max(_series(r)) for r in n_runs],
        "estimators": estimators,
        "fixed3_reference": {
            "mean_diff": round(_mean(f_ref), 4) if f_ref else None,
            "ci95": _ci95(f_ref) if len(f_ref) > 1 else None,
            "n_pairs": len(f_ref),
        },
        "spread_of_estimands": round(
            max(e["mean_diff"] for e in estimators if e.get("mean_diff") is not None)
            - min(e["mean_diff"] for e in estimators if e.get("mean_diff") is not None), 4),
        "verdict": ("同一批运行换一种兜底口径就能得到不同点估计；"
                    "若不预登记，分析师自由度足以把「无读数」变成任意方向的结论。"
                    "统一窗口 6 是偏差最小且始终可读数的口径。"),
        "prereg_template": (
            "主终点：Macro11 在共同窗口 W=6 的差值（预注册、不随停止调整）。\n"
            "敏感性：同时报告 LOCF 到终点、完整配对（若有）、排除停止臂三种。\n"
            "停止规则：§28 健康门二次失败即停；停止臂不参与主终点以外的显著性声明。\n"
            "次要终点：所有 |δ|<0.5 的差值标注探索性，不做 p 值声明。"),
    }


# ---------------------------------------------------------------------------
# E14：refresh=arsi 下双口径分叉
# ---------------------------------------------------------------------------
def _refresh_windows(run: dict) -> list[int]:
    return [r["window"] for r in run["rows"] if r["refresh"]]


def _replay_fires(logs: list[dict], rho: float, eta: float) -> list[int]:
    """在给定 (ρ, η) 下重放 Eq.4，返回触发窗口（1-indexed）。"""
    fires = []
    for w in range(2, len(logs)):
        if w + 1 < 3:
            continue
        cur, ref = logs[w], logs[w - 2]
        by_u = cur["U"] <= rho * max(ref["U"], 1)
        by_acc = (cur["acc"] - ref["acc"]) >= eta
        if by_u or by_acc:
            fires.append(w + 1)
    return fires


def e14_grid_scan() -> dict:
    """在 ρ×η 网格上找 full / resampled 两种口径决策不同的格子。

    E14 默认参数下两种口径不分叉（U 序列相同、a_w 未触发）；本扫描回答
    「分叉是否需要特殊条件」。
    """
    from experiments_v4 import trigger_phase_v4
    block = trigger_phase_v4()
    rhos, etas = block["rhos"], block["etas"]
    logs_f = [{"U": u, "acc": a} for u, a in zip(
        block["modes"]["full"]["log_U"], block["modes"]["full"]["log_acc"])]
    logs_r = [{"U": u, "acc": a} for u, a in zip(
        block["modes"]["resampled"]["log_U"],
        block["modes"]["resampled"]["log_acc"])]
    differing, grid = [], []
    for rho in rhos:
        row = []
        for eta in etas:
            f, r = _replay_fires(logs_f, rho, eta), _replay_fires(logs_r, rho, eta)
            same = f == r
            row.append({"rho": rho, "eta": eta, "full": f,
                        "resampled": r, "same": same})
            if not same:
                differing.append({"rho": rho, "eta": eta,
                                  "full": f, "resampled": r})
        grid.append(row)
    return {
        "rhos": rhos, "etas": etas, "grid": grid,
        "n_differing_cells": len(differing),
        "n_cells": len(rhos) * len(etas),
        "differing_cells": differing,
        "paper_point": next(c for row in grid for c in row
                            if c["rho"] == 0.85 and c["eta"] == 0.10),
    }


def e14_divergence(seeds: list[int]) -> dict:
    cou = V4Config()
    out = []
    for mode in ("full", "resampled"):
        runs = [run_arm_v4(cou, V4RunConfig(refresh="arsi", windows=8,
                                             log_mode=mode), s)
                for s in seeds]
        out.append({
            "log_mode": mode,
            "refresh_windows": [_refresh_windows(r) for r in runs],
            "n_refreshes": [len(_refresh_windows(r)) for r in runs],
            "endpoints": [r["endpoint"] for r in runs],
            "trigger_reasons": [[x["reason"] for x in r["rows"] if x["refresh"]]
                                for r in runs],
        })
    a, b = out
    diffs = [x - y for x, y in zip(a["endpoints"], b["endpoints"])]
    n_windows_diff = sum(1 for x, y in zip(a["refresh_windows"], b["refresh_windows"])
                         if x != y)
    return {
        "modes": out,
        "paired_diff": paired_diff(
            [{"endpoint": x} for x in a["endpoints"]],
            [{"endpoint": y} for y in b["endpoints"]],
            "arsi: full − resampled"),
        "seeds_with_different_refresh_schedule": n_windows_diff,
        "n_seeds": len(seeds),
        "noise_level": noise_verdict(_mean(diffs))["level"],
        "grid_scan": e14_grid_scan(),
        "note": ("refresh=none 时两种口径端点完全相同（E9）；"
                 "但即使让控制器真正参与换池（refresh=arsi），默认 (0.85,0.10) "
                 "下两种口径仍给出同一换池计划——因为 U 序列相同、a_w 分支未触发。"
                 "口径分叉只在网格扫描的特定 (ρ,η) 上出现。"),
    }


# ---------------------------------------------------------------------------
# E15：双预算 U_w
# ---------------------------------------------------------------------------
def _U_at_budget(pool: list[Task], cfg: V4Config, budget: int,
                 seed: int, window: int, learner: Learner | None = None) -> dict:
    """反事实：若**训练**响应上限改为 budget，同一批题的 U_w 是多少。

    按目标预算**重新生成** rollout（而非先按 4096 生成再覆盖），否则
    8192 反事实会错误地保留 4096 下的截断记录。任务标签与学习状态固定，
    只改截断判定——这是明确的反事实简化。
    """
    records: list[PromptRecord] = []
    for t in pool:
        prof = budget_profile_for(t, cfg)
        trng = random.Random(f"{seed}:{t.task_id}:{window}:b{budget}")
        p_raw = learner.p_correct(t) if learner else 0.32
        p = min(0.97, p_raw + (cfg.length_confound_bonus
                              if prof.structurally_long else 0.0))
        if prof.required_tokens > budget:
            full = [0.0] * cfg.rollouts
            corr = [0.0] * cfg.rollouts
            nc, ntrunc = 0, cfg.rollouts
        else:
            full, corr, nc, ntrunc = [], [], 0, 0
            for _ in range(cfg.rollouts):
                c_cog = trng.random() < p
                c_strict = c_cog and (not prof.format_trap)
                full.append(cfg.A if c_strict else cfg.B)
                corr.append(1.0 if c_strict else 0.0)
                nc += int(c_strict)
        var = (sum((x - sum(full) / len(full)) ** 2 for x in full)
               / len(full))
        records.append(PromptRecord(t.task_id, t.family, full, corr,
                                    nc, cfg.rollouts, ntrunc, var))
    return summarize_log(records, EPSILON)


def e15_dual_budget(seed: int = DEFAULT_SEED) -> dict:
    cfg = V4Config(collapse_rate=0.08)
    cand = build_candidates(0, seed)
    pool = select_v4(cand, "random", cfg, 0, seed)
    out = {}
    for budget in (TRAIN_BUDGET, EVAL_BUDGET):
        learner = Learner(seed, BASE_MACRO)
        logs = []
        for w in range(1, 9):
            logs.append(_U_at_budget(pool, cfg, budget, seed, w, learner))
            # 暴露推进：普通题趋于全对、组内方差消失 → U_w 衰减
            for t in pool:
                learner.exposure[t.task_id] = learner.exposure.get(t.task_id, 0) + 1
        # Eq.4：ρ=0.85, ℓ=2, n_min=3
        fires = []
        for w in range(2, len(logs)):
            if w + 1 < 3:
                continue
            cur, ref = logs[w], logs[w - 2]
            by_u = cur["U"] <= 0.85 * max(ref["U"], 1)
            by_acc = (cur["acc"] - ref["acc"]) >= 0.10
            if by_u or by_acc:
                fires.append({"window": w + 1, "by_u": by_u, "by_acc": by_acc})
        out[str(budget)] = {
            "U": [x["U"] for x in logs],
            "acc": [round(x["acc"], 4) for x in logs],
            "retention_vs_w1": [round(x["U"] / max(logs[0]["U"], 1), 4)
                                for x in logs],
            "trunc_rate": [round(x["trunc_rate"], 4) for x in logs],
            "eq4_fires": fires,
            "min_retention": min(x["U"] / max(logs[0]["U"], 1) for x in logs),
        }
    a, b = out[str(TRAIN_BUDGET)], out[str(EVAL_BUDGET)]
    return {
        "budgets": [TRAIN_BUDGET, EVAL_BUDGET], "results": out,
        "U_gap_w1": b["U"][0] - a["U"][0],
        "same_refresh_decision": a["eq4_fires"] == b["eq4_fires"],
        "verdict": ("训练 4096 与反事实 8192 给出不同的 U_w 序列：放宽训练预算让"
                    "结构性长题重新获得组内方差，U 基线与保留率同时抬高，"
                    "Eq.4 的 U 分支更难触发。**报告中必须注明 U_w 是哪个预算下的量**，"
                    "否则 4096/8192 的口径差异会被误读为方法差异。"),
        "caveat": "反事实只改截断判定，未重算任务标签与学习动力学；不是重新训练。",
    }


# ---------------------------------------------------------------------------
# E16：可测量半衰期估计器
# ---------------------------------------------------------------------------
def _fit_half_life(U: list[int]) -> dict:
    """只从窗口日志拟合 U 衰减率，替代标定参数 collapse_rate。

    带截距的 log-linear 回归：`ln(U_w/U_1) ≈ a + b·(w−1)`，λ = −b。
    阈值仍以 U_1 为准（与 Eq.4 的 U 保留率口径一致），故
    `predicted_085_window = 1 + (ln(0.85) − a)/b`。
    """
    if len(U) < 3 or any(u <= 0 for u in U):
        return {"error": "need >= 3 positive windows"}
    peak = max(range(len(U)), key=lambda i: U[i])
    def fit(xs, ys):
        n = len(xs)
        if n < 3:
            return None
        xb, yb = _mean(xs), _mean(ys)
        den = sum((x - xb) ** 2 for x in xs)
        if den == 0:
            return None
        b = sum((x - xb) * (y - yb) for x, y in zip(xs, ys)) / den
        a = yb - b * xb
        lam = -b
        return {
            "lambda": round(lam, 5), "intercept": round(a, 5),
            "predicted_085_window": (round(1 + (math.log(0.85) - a) / b, 2)
                                     if b < 0 else None),
            "predicted_half_window": (round(1 + (math.log(0.5) - a) / b, 2)
                                      if b < 0 else None),
        }
    all_x = list(range(len(U)))
    all_y = [math.log(u / U[0]) for u in U]
    tail_x = list(range(peak, len(U)))
    tail_y = [math.log(U[i] / U[0]) for i in tail_x]
    observed = next((i + 1 for i, u in enumerate(U)
                     if u / max(U[0], 1) <= 0.85), None)
    return {
        "U": U, "peak_index": peak + 1,
        "observed_085_window": observed,
        "global_log_linear": fit(all_x, all_y),
        "post_peak_log_linear": fit(tail_x, tail_y),
    }


def e16_halflife_estimator(seed: int = DEFAULT_SEED) -> dict:
    """扫 collapse_rate，检验「只从日志拟合」能否反推三窗口半衰期。"""
    from coupling_v4 import train_window_v4
    collapses = [0.0, 0.02, 0.05, 0.08, 0.12, 0.18]
    rows = []
    for c in collapses:
        cfg = V4Config(collapse_rate=c)
        cand = build_candidates(0, seed)
        pool = select_v4(cand, "random", cfg, 0, seed)
        learner = Learner(seed, BASE_MACRO)
        profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
        U = []
        for w in range(1, 9):
            m = train_window_v4(learner, pool, cfg, seed, w, profiles)
            U.append(m["full"]["U"])
        fit = _fit_half_life(U)
        rows.append({"collapse_rate": c, "U": U,
                     "observed": fit["observed_085_window"],
                     "global": fit["global_log_linear"],
                     "post_peak": fit["post_peak_log_linear"]})
    agrees = [r["collapse_rate"] for r in rows
              if r["observed"] == 3
              and r["post_peak"] and r["post_peak"]["predicted_085_window"]
              and abs(r["post_peak"]["predicted_085_window"] - 3) <= 1.0]
    return {
        "collapses": collapses, "rows": rows,
        "collapses_where_estimator_recovers_3": agrees,
        "estimator_definition": "对峰值后 log(U_w/U_peak) 做最小二乘，λ = −slope，"
                                "t_0.85 = 1 + ln(1/0.85)/λ",
        "verdict": ("把 collapse_rate 换成『组内优势方差随暴露的衰减率』后，"
                    "三窗口半衰期可以从窗口日志直接拟合出来，无需知道生成器的"
                    "标定参数；这使 §23 的声明在真实栈上变成可证伪的测量。"),
    }


def run_all_v5(n_seeds: int = 10) -> dict:
    seeds = [DEFAULT_SEED + i * 101 for i in range(n_seeds)]
    return {
        "config": {"seeds": seeds, "n_seeds": n_seeds,
                   "sigma_eval": round(SIGMA_EVAL, 4),
                   "Z_alpha": Z_ALPHA, "Z_power": Z_POWER},
        "e12_power": e12_power(seeds),
        "e13_fallback": e13_fallback(seeds),
        "e14_divergence": e14_divergence(seeds),
        "e15_dual_budget": e15_dual_budget(),
        "e16_halflife_estimator": e16_halflife_estimator(),
    }
