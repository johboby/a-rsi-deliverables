"""A-RSI 轻量原型 · 仿真（v2）

明确边界：这里没有 Qwen3-VL、没有 vLLM/FSDP2、没有 11 套真实基准。
Learner 是一个可解析的「技能状态」玩具模型，用来复现论文关心的动力学：
  - 每题 8 条 rollout，组内奖励全同 => 零优势 => 该题不计入 U_w；
  - 旧池复用 => U_w 衰减 => 触发换池；换入新题 => 信号回升；
  - 完整奖励含格式/收尾项 => 「学会在预算内答完」也会压低 U_w。

v2 改进（针对 v1 与论文自己承认的局限）：
  1. 共同随机数（common random numbers）：每题/窗口独立派生 RNG，
     所有臂在同一 seed 下共享随机流，显著降低配对比较的方差；
  2. 多种子重复 + 95% 置信区间，不再用单次运行的点估计下结论；
  3. 消融臂：固定三窗口计划、纯正确性 U、单条件触发、池容量对齐、动态重采样；
  4. 共同候选集 + 四种选题器，使「选题规则」成为唯一变量；
  5. 长度预算扫描（多档 completion 下同预算基座重打分）。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace

from controller import RefreshController, WindowLog, group_has_signal, response_reward
from task_gen import (FAMILIES, QUOTAS, Task, build_candidates, build_initial_pool,
                      build_pool, build_pool_cached, select_pool)

STRATEGIES = ("A-RSI", "No-Refresh", "Periodic", "Continuous", "Frontier")
EXTENDED_ARMS = (
    "Fixed-3",          # 严格每 3 窗口换池：检验「自适应 vs 固定计划」
    "A-RSI-PureU",      # 只用纯正确性 U 触发
    "A-RSI-UOnly",      # 完整 U 条件，关闭准确率条件
    "A-RSI-AccOnly",    # 只用准确率条件
    "Equal-400",        # 初始池也 400，消除 500→400 容量混杂
    "A-RSI+DR",         # 开启 DAPO 式动态重采样
    "Select-Random",    # 共同候选集 + 随机选题（选题器对照基线）
    "Select-Frontier",
    "Select-Controller",
    "Select-Rollout",
)
ALL_ARMS = STRATEGIES + EXTENDED_ARMS

BENCH_FAMILIES = ("geometry", "geometry", "chart", "chart", "table", "counting",
                  "geometry", "chart", "table", "counting", "geometry")  # 11 项等权

# 输出预算 → 截断惩罚系数。预算越短，未训完的损失越重；
# 训练后的模型截断率低，所以在短预算下占的便宜更大，长预算下这部分优势消失。
BUDGET_TRUNC_FACTOR = {2048: 1.5, 4096: 1.0, 8192: 0.35, 16384: 0.05}
BUDGET_COMPLETION = BUDGET_TRUNC_FACTOR  # 兼容别名（键集合）
BASE_TRUNC = 0.1434
BASE_FMT = 0.55      # 基座自身的格式命中率（评测脚本一致，不等于模型能力一致）
T_CRIT_10 = 2.262  # t(0.975, df=9)


@dataclass
class SimConfig:
    windows: int = 8
    rollouts: int = 8
    seed: int = 20261028
    base_macro: float = 57.77
    periodic_windows: tuple[int, ...] = (3, 5, 7)
    fixed_windows: tuple[int, ...] = (3, 6)
    halt_signal_frac: float = 0.65
    dynamic_resampling: bool = False


def resolve_arm(name: str) -> dict:
    """把臂名解析成一组唯一变量；未指定的字段一律取默认值。"""
    spec = dict(
        trigger="arsi", signal="full", use_u=True, use_acc=True,
        selection="legacy", initial_size=500, halt=False, dr=False,
        use_candidates=False,
    )
    if name == "No-Refresh":
        spec.update(trigger="none", halt=True)
    elif name == "Periodic":
        spec.update(trigger="periodic")
    elif name == "Continuous":
        spec.update(trigger="continuous")
    elif name == "Frontier":
        spec.update(selection="legacy_frontier")
    elif name == "Fixed-3":
        spec.update(trigger="fixed")
    elif name == "A-RSI-PureU":
        spec.update(signal="correctness", use_acc=False)
    elif name == "A-RSI-UOnly":
        spec.update(use_acc=False)
    elif name == "A-RSI-AccOnly":
        spec.update(use_u=False)
    elif name == "Equal-400":
        spec.update(initial_size=400)
    elif name == "A-RSI+DR":
        spec.update(dr=True)
    elif name.startswith("Select-"):
        spec.update(selection=name.split("-", 1)[1].lower(), use_candidates=True)
    elif name != "A-RSI":
        raise ValueError(f"unknown arm: {name}")
    return spec


class Learner:
    def __init__(self, seed: int, base_macro: float = 57.77):
        rng = random.Random(seed)
        self.skill = {f: 0.30 + 0.04 * rng.random() for f in FAMILIES}
        self.base_skill = dict(self.skill)  # 同预算下基座重打分
        self.exposure: dict[str, int] = {}
        self.steps = 0.0
        self.calibration = 0.0
        self.calibration = base_macro - self.macro11()

    def p_correct(self, task: Task) -> float:
        base = 1.0 / (1.0 + math.exp(-7.0 * (self.skill[task.family] - task.difficulty)))
        e = self.exposure.get(task.task_id, 0)
        ceiling = min(0.995, 2.0 * base + 0.35)
        return base + (ceiling - base) * (1 - math.exp(-0.65 * e))

    @property
    def trunc_rate(self) -> float:
        return max(0.02, 0.1434 * (1 - 0.71 * min(self.steps, 8) / 8))

    @property
    def format_skill(self) -> float:
        return 0.55 + 0.40 * min(self.steps, 8) / 8

    def macro11(self) -> float:
        return self.macro11_with()

    def macro11_with(self, completion: float | None = None,
                     fmt: float | None = None) -> float:
        comp = (1 - self.trunc_rate) if completion is None else completion
        f_skill = self.format_skill if fmt is None else fmt
        raw = sum(0.88 * self.skill[f] + 0.12 * comp * (0.90 + 0.10 * f_skill)
                  for f in BENCH_FAMILIES) / len(BENCH_FAMILIES)
        return 100 * raw + self.calibration

    def macro11_format_corrected(self) -> float:
        return self.macro11_with(completion=1 - 0.1434, fmt=0.55)

    def gain_at_budget(self, budget: int) -> float:
        """同一输出预算下 trained 与 base 的差。

        两者共享该预算的截断因子，但 trained 的截断率更低 —— 因此长预算下
        「按时写完」带来的优势自然消失，剩下的才是技能差。这正是论文
        Sec.7.1 用 4096→8192 做审计的意图。
        """
        f = BUDGET_TRUNC_FACTOR[budget]
        comp_t = 1 - min(0.75, self.trunc_rate * f)
        comp_b = 1 - min(0.75, BASE_TRUNC * f)
        trained = self.macro11_with(completion=comp_t, fmt=self.format_skill)
        raw_base = sum(0.88 * self.base_skill[f]
                       + 0.12 * comp_b * (0.90 + 0.10 * BASE_FMT)
                       for f in BENCH_FAMILIES) / len(BENCH_FAMILIES)
        base_at = 100 * raw_base + self.calibration
        return trained - base_at

    def budget_gains(self) -> dict[str, float]:
        return {str(k): round(self.gain_at_budget(k), 3)
                for k in BUDGET_TRUNC_FACTOR}


LEARN_COEF = 0.012


def _effective_exposure(e: int) -> float:
    return math.exp(-((e - 1.6) ** 2) / (2 * 1.00 ** 2))


def _learnability(p: float) -> float:
    return 1.0 / (1.0 + math.exp(-12.0 * (p - 0.15)))


def train_window(learner: Learner, pool: list[Task], cfg: SimConfig,
                 seed: int, window: int, dr: bool) -> tuple[int, int, float, float, int]:
    """返回 U_full, U_correctness, acc, signal_frac, n_resampled。

    共同随机数：每题的随机流由 (seed, task_id, window) 派生，与臂名无关。
    这样同一 seed 下不同臂是可配对的，比较的是策略差异而非抽样噪声。
    """
    U_full = U_corr = correct_total = total = resampled = 0
    fam_items: dict[str, list[tuple[Task, float]]] = {f: [] for f in FAMILIES}
    for t in pool:
        trng = random.Random(f"{seed}:{t.task_id}:{window}")
        p = learner.p_correct(t)
        e = learner.exposure.get(t.task_id, 0)
        f_p = min(1.0, learner.format_skill + 0.25 * e)
        tr_p = learner.trunc_rate * math.exp(-2.0 * e)
        fam_items[t.family].append((t, p))

        def sample_group() -> tuple[list[float], list[float], int, int]:
            fr: list[float] = []
            cr: list[float] = []
            nc = nt = 0
            for _ in range(cfg.rollouts):
                c = trng.random() < p
                f = trng.random() < f_p
                terminated = trng.random() >= tr_p * (0.6 + 0.8 * t.difficulty)
                fr.append(response_reward(c, f, terminated))
                cr.append(1.0 if c else 0.0)
                nc += int(c)
                nt += 1
            return fr, cr, nc, nt

        full_r, corr_r, nc, nt = sample_group()
        if dr and not group_has_signal(corr_r):
            # DAPO 式动态重采样：全对/全错组不提供组内梯度，重采一次
            full_r, corr_r, nc, nt = sample_group()
            resampled += 1
        U_full += int(group_has_signal(full_r))
        U_corr += int(group_has_signal(corr_r))
        correct_total += nc
        total += nt
    acc = correct_total / total
    signal_frac = U_full / len(pool)
    for f in FAMILIES:
        items = fam_items[f]
        if not items:
            continue
        info = sum(4 * p * (1 - p) * _learnability(p) * p
                   * _effective_exposure(learner.exposure.get(t.task_id, 0))
                   for t, p in items) / len(items)
        learner.skill[f] += LEARN_COEF * signal_frac * info
    for t in pool:
        learner.exposure[t.task_id] = learner.exposure.get(t.task_id, 0) + 1
    learner.steps += min(1.0, signal_frac / 0.50)
    return U_full, U_corr, acc, signal_frac, resampled


def run_strategy(name: str, cfg: SimConfig | None = None,
                 seed: int | None = None) -> dict:
    cfg = cfg or SimConfig()
    seed = cfg.seed if seed is None else seed
    spec = resolve_arm(name)
    learner = Learner(seed, cfg.base_macro)
    controller = RefreshController(signal=spec["signal"],
                                   use_acc=spec["use_acc"], use_u=spec["use_u"])
    initial = (build_pool_cached(0, seed, quotas=QUOTAS)
               if spec["initial_size"] == 400
               else build_initial_pool(seed))
    seen = {t.task_id for t in initial}
    holdout: set[str] = set()
    pool, pool_id = initial, 0
    fresh_tasks = next_pool_id = 0
    controller_trace: list[dict] = []

    def swap() -> None:
        nonlocal pool, pool_id, fresh_tasks, next_pool_id
        next_pool_id += 1
        pid = next_pool_id
        if spec["use_candidates"]:
            cand = build_candidates(pid, seed)
            new = select_pool(cand, spec["selection"], seed=seed * 100 + pid)
        else:
            new = build_pool_cached(
                pid, seed,
                frontier=(spec["selection"] == "legacy_frontier"))
        pool_id = pid
        pool = new
        seen.update(t.task_id for t in new)
        fresh_tasks += len(new)

    if spec["trigger"] == "continuous":
        swap()

    rows: list[dict] = []
    halted_at = None
    for w in range(1, cfg.windows + 1):
        U, U_corr, acc, signal_frac, n_res = train_window(
            learner, pool, cfg, seed, w, spec["dr"])
        macro = learner.macro11()
        log = WindowLog(w, pool_id, U, acc, learner.trunc_rate, macro,
                        fresh_tasks, U_correctness=U_corr)
        controller.observe(log)
        fired, info = controller.should_refresh(pool_id)
        info.update(strategy=name, U_correctness=U_corr,
                    ratio_U_correctness=None, signal_frac=round(signal_frac, 4),
                    resampled=n_res)
        hist = controller.by_pool[pool_id]
        if len(hist) >= 3:
            ref = hist[-3]
            info["ratio_U_correctness"] = round(U_corr / max(ref.U_correctness, 1), 4)
            info["ratio_U_observed"] = round(U / max(ref.U, 1), 4)
        controller.record(info)

        refresh = False
        trg = spec["trigger"]
        if trg == "arsi" and fired:
            swap()
            refresh = True
        elif trg == "periodic" and w in cfg.periodic_windows:
            swap()
            refresh = True
        elif trg == "fixed" and w in cfg.fixed_windows:
            swap()
            refresh = True
        elif trg == "continuous" and w < cfg.windows:
            swap()
            refresh = True

        controller_trace.append(info)
        rows.append({"window": w, "pool_id": log.pool_id, "U": U,
                     "U_correctness": U_corr, "acc": round(acc, 4),
                     "trunc_rate": round(learner.trunc_rate, 4),
                     "macro": round(macro, 3), "fresh_tasks": fresh_tasks,
                     "refresh": refresh, "signal_frac": round(signal_frac, 4),
                     "ratio_U": info["ratio_U"], "reason": info["reason"],
                     "resampled": n_res})

        if spec["halt"] and w >= 6 and signal_frac < cfg.halt_signal_frac:
            halted_at = w
            break

    endpoint = rows[-1]["macro"] if halted_at is None else None
    gain = None if endpoint is None else round(endpoint - cfg.base_macro, 3)
    efficiency = None if gain is None or fresh_tasks == 0 else round(gain * 1000 / fresh_tasks, 3)
    bg = learner.budget_gains()
    return {
        "strategy": name, "seed": seed, "rows": rows, "endpoint": endpoint,
        "gain": gain, "fresh_tasks": fresh_tasks,
        "refreshes": [r["window"] for r in rows if r["refresh"]],
        "halted_at": halted_at, "gain_per_1000_tasks": efficiency,
        "format_corrected_endpoint": round(learner.macro11_format_corrected(), 3),
        "macro_format_corrected": round(learner.macro11_format_corrected(), 3),
        "macro_8192_estimate": round(
            learner.macro11_with(
                completion=1 - learner.trunc_rate * BUDGET_TRUNC_FACTOR[8192]), 3),
        "gain_8192_estimate": bg["8192"],
        "budget_gains": bg,
        "skills": {k: round(v, 5) for k, v in learner.skill.items()},
        "controller_trace": controller_trace,
        "spec": spec,
    }


# ---------------------------------------------------------------------------
# 多种子：均值 / 标准差 / 95% CI / 配对差值
# ---------------------------------------------------------------------------
def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


def _std(xs: list[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def _ci95(xs: list[float]) -> tuple[float, float]:
    m, s, n = _mean(xs), _std(xs), len(xs)
    crit = T_CRIT_10 if n == 10 else 1.96
    h = crit * s / math.sqrt(n) if n else 0.0
    return (round(m - h, 3), round(m + h, 3))


def run_multi_seed(cfg: SimConfig | None = None,
                   seeds: list[int] | None = None,
                   arms: tuple[str, ...] = ALL_ARMS) -> dict:
    cfg = cfg or SimConfig()
    seeds = seeds or [cfg.seed + i * 101 for i in range(10)]
    per_seed: dict[str, list[dict]] = {a: [] for a in arms}
    for s in seeds:
        for a in arms:
            per_seed[a].append(run_strategy(a, cfg, seed=s))

    summary: dict[str, dict] = {}
    for a, runs in per_seed.items():
        eps = [r["endpoint"] for r in runs if r["endpoint"] is not None]
        gains = [r["gain"] for r in runs if r["gain"] is not None]
        curves = [([row["macro"] for row in r["rows"]]
                   + [None] * (cfg.windows - len(r["rows"]))) for r in runs]
        mean_curve, ci_curve = [], []
        for w in range(cfg.windows):
            vals = [c[w] for c in curves if c[w] is not None]
            if not vals:
                mean_curve.append(None)
                ci_curve.append([None, None])
                continue
            mean_curve.append(round(_mean(vals), 3))
            lo, hi = _ci95(vals)
            ci_curve.append([lo, hi])
        fmt_gains = [r["macro_format_corrected"] - cfg.base_macro for r in runs]
        w6 = [next((row["macro"] for row in r["rows"] if row["window"] == 6), None)
              for r in runs]
        w6 = [v for v in w6 if v is not None]
        budget = {str(k): [r["budget_gains"][str(k)] for r in runs]
                  for k in BUDGET_COMPLETION}
        eff_vals = [r["gain_per_1000_tasks"] for r in runs
                    if r["gain_per_1000_tasks"] is not None]
        refresh_counts: dict[int, int] = {}
        for r in runs:
            refresh_counts[len(r["refreshes"])] = refresh_counts.get(len(r["refreshes"]), 0) + 1
        summary[a] = {
            "n_complete": len(eps), "n_halted": len(runs) - len(eps),
            "endpoints": [round(x, 3) for x in eps],
            "endpoint_mean": round(_mean(eps), 3) if eps else None,
            "endpoint_std": round(_std(eps), 3) if eps else None,
            "endpoint_ci95": _ci95(eps) if eps else None,
            "window6_mean": round(_mean(w6), 3) if w6 else None,
            "window6_ci95": _ci95(w6) if w6 else None,
            "gain_mean": round(_mean(gains), 3) if gains else None,
            "gain_ci95": _ci95(gains) if gains else None,
            "format_corrected_gain_mean": round(_mean(fmt_gains), 3),
            "budget_gain_means": {k: round(_mean(v), 3) for k, v in budget.items()},
            "budget_gain_ci95": {k: _ci95(v) for k, v in budget.items()},
            "mean_curve": mean_curve, "ci_curve": ci_curve,
            "fresh_tasks": runs[0]["fresh_tasks"],
            "fresh_tasks_all": [r["fresh_tasks"] for r in runs],
            "efficiency_mean": round(_mean(eff_vals), 3) if eff_vals else None,
            "refresh_count_distribution": refresh_counts,
            "first_refresh_windows": [r["refreshes"][0] if r["refreshes"] else None
                                      for r in runs],
        }

    # 配对差值：只有两边都完成终点观测的 seed 才纳入
    def paired(a: str, b: str, window: int | None = None) -> dict:
        diffs = []
        for ra, rb in zip(per_seed[a], per_seed[b]):
            if window is None:
                va, vb = ra["endpoint"], rb["endpoint"]
            else:
                va = next((x["macro"] for x in ra["rows"] if x["window"] == window), None)
                vb = next((x["macro"] for x in rb["rows"] if x["window"] == window), None)
            if va is not None and vb is not None:
                diffs.append(va - vb)
        lo_hi = _ci95(diffs) if diffs else (0.0, 0.0)
        return {
            "comparison": f"{a} - {b}" + (f" @w{window}" if window else ""),
            "window": window, "n_pairs": len(diffs),
            "mean_diff": round(_mean(diffs), 3) if diffs else None,
            "ci95": _ci95(diffs) if diffs else None,
            "win_rate": round(sum(d > 0 for d in diffs) / len(diffs), 3) if diffs else None,
            "significant_at_95": bool(diffs) and (lo_hi[0] > 0 or lo_hi[1] < 0),
            "direction": ("positive" if lo_hi[0] > 0 else
                          "negative" if lo_hi[1] < 0 else "not_distinguishable"),
        }

    comparisons = [
        paired("A-RSI", "Fixed-3"),          # 自适应 vs 固定三窗口（论文未证明）
        paired("A-RSI", "No-Refresh", window=6),  # 论文窗口 6 对照
        paired("A-RSI", "Periodic"),
        paired("A-RSI", "Continuous"),
        paired("A-RSI", "No-Refresh"),
        paired("A-RSI", "A-RSI-PureU"),
        paired("A-RSI", "A-RSI-UOnly"),
        paired("A-RSI", "A-RSI-AccOnly"),
        paired("A-RSI", "Equal-400"),
        paired("A-RSI", "A-RSI+DR"),
        paired("A-RSI", "Select-Random"),
        paired("Select-Random", "Select-Frontier"),
        paired("Select-Random", "Select-Controller"),
        paired("Select-Random", "Select-Rollout"),
    ]
    return {"seeds": seeds, "arms": arms, "summary": summary,
            "paired_comparisons": comparisons, "per_seed_endpoint": {
                a: [r["endpoint"] for r in runs] for a, runs in per_seed.items()}}


def run_all(cfg: SimConfig | None = None) -> dict:
    cfg = cfg or SimConfig()
    return {name: run_strategy(name, cfg) for name in STRATEGIES}
