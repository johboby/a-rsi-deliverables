"""§20 机制验证（独立脚本，不改动 v2 主流程与既有结果）

论文 §20 *Why Random Wins: Mechanisms* 的解释是：
「看起来难」的题里有很大一部分其实是**长度耗尽 / 格式误判**，
按模型 rollout / 难度挑题会把这些题当成「有学习价值」挑进来，
而随机池保留了完整难度混合，所以随机不输。

原型 v2 里 `Select-Rollout` 反而跑赢随机 +0.378，因为玩具模型的
difficulty 是纯认知难度，与长度、格式完全解耦。本脚本给难度代理注入
论文描述的两类污染，检验 rollout 选题器的优势是否会随污染增强而衰减。

    python verify_section20.py

输出 results/section20_check.json
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import simulate
import task_gen
from simulate import SimConfig
from task_gen import build_candidates

_ORIG_RESOLVE = simulate.resolve_arm
_ORIG_SELECT = simulate.select_pool
_ALPHA = [0.0]  # 当前长度污染强度，由外层设置
_FORMAT_RATE = 3  # 约 3% 的题被严格判官系统性高估（论文：2.6%，317/12000）
_FORMAT_BIAS = 0.28


def _observed(t: task_gen.Task, alpha: float) -> float:
    """选题器实际看到的「表观难度」：真难度 + 长度耗尽倾向 + 格式误判。

    学习者仍用 t.difficulty 计算 p_correct，所以这里只污染观测量，
    是干净的单变量实验（唯一变量 = 选题器能否看到无偏难度）。
    """
    h = int(hashlib.sha256(t.task_id.encode("utf-8")).hexdigest()[:8], 16)
    length_tendency = alpha * (t.difficulty ** 2) + 0.06 * (h % 1000) / 1000
    format_error = _FORMAT_BIAS if (h // 1000) % 100 < _FORMAT_RATE else 0.0
    return min(0.99, t.difficulty + length_tendency + format_error)


def _patched_select(candidates, rule, seed=0):
    if rule != "rollout_noisy":
        return _ORIG_SELECT(candidates, rule, seed)
    alpha = _ALPHA[0]
    rng = random.Random(seed)
    out = []
    for fam in task_gen.FAMILIES:
        items = list(candidates[fam])
        n = task_gen.QUOTAS[fam]
        chosen = sorted(items, key=lambda t: abs(_observed(t, alpha) - 0.50))[:n]
        rng.shuffle(chosen)
        out.extend(chosen)
    return out


def _patched_resolve(name):
    if name == "Select-Rollout-Noisy":
        spec = _ORIG_RESOLVE("Select-Rollout")
        spec["selection"] = "rollout_noisy"
        return spec
    return _ORIG_RESOLVE(name)


simulate.resolve_arm = _patched_resolve
simulate.select_pool = _patched_select


def _multi(cfg: SimConfig, seeds: list[int], arms: tuple[str, ...]) -> dict:
    """最小多种子循环：主模块的 run_multi_seed 硬编码了 A-RSI 等配对臂，这里绕开。"""
    per_seed = {a: [] for a in arms}
    for s in seeds:
        for a in arms:
            per_seed[a].append(simulate.run_strategy(a, cfg, seed=s))
    summary = {}
    for a, runs in per_seed.items():
        eps = [r["endpoint"] for r in runs if r["endpoint"] is not None]
        eff = [r["gain_per_1000_tasks"] for r in runs
               if r["gain_per_1000_tasks"] is not None]
        if eps:
            mean = sum(eps) / len(eps)
            sd = (sum((x - mean) ** 2 for x in eps) / (len(eps) - 1)) ** 0.5 \
                if len(eps) > 1 else 0.0
            half = 1.96 * sd / (len(eps) ** 0.5) if len(eps) > 1 else 0.0
            ci = [round(mean - half, 4), round(mean + half, 4)]
        else:
            mean, ci = None, None
        summary[a] = {
            "endpoint_mean": round(mean, 4) if mean is not None else None,
            "endpoint_ci95": ci,
            "efficiency_mean": round(sum(eff) / len(eff), 4) if eff else None,
            "fresh_tasks": runs[0]["fresh_tasks"],
        }
    return {"summary": summary,
            "per_seed_endpoint": {a: [r["endpoint"] for r in runs]
                                  for a, runs in per_seed.items()}}


def _paired(multi: dict, a: str, b: str) -> dict:
    ea = multi["per_seed_endpoint"][a]
    eb = multi["per_seed_endpoint"][b]
    diffs = [x - y for x, y in zip(ea, eb)
             if x is not None and y is not None]
    if not diffs:
        return {"comparison": f"{a} - {b}", "n": 0}
    mean = sum(diffs) / len(diffs)
    sd = (sum((d - mean) ** 2 for d in diffs) / (len(diffs) - 1)) ** 0.5 \
        if len(diffs) > 1 else 0.0
    half = 1.96 * sd / (len(diffs) ** 0.5) if len(diffs) > 1 else 0.0
    return {
        "comparison": f"{a} - {b}", "n_pairs": len(diffs),
        "mean_diff": round(mean, 4),
        "ci95": [round(mean - half, 4), round(mean + half, 4)],
        "win_rate": round(sum(d > 0 for d in diffs) / len(diffs), 3),
        "direction": ("positive" if mean - half > 0 else
                      "negative" if mean + half < 0 else "not_distinguishable"),
    }


def _pool_stats(cfg: SimConfig, alpha: float) -> dict:
    """记录选题器实际选出的池的「真难度」分布，确认输入分布确实被改变。"""
    _ALPHA[0] = alpha
    cand = build_candidates(1, cfg.seed)
    pools = {
        "random": _ORIG_SELECT(cand, "random", cfg.seed),
        "rollout_clean": _ORIG_SELECT(cand, "rollout", cfg.seed),
        "rollout_noisy": _patched_select(cand, "rollout_noisy", cfg.seed),
    }
    out = {}
    for name, pool in pools.items():
        ds = [t.difficulty for t in pool]
        out[name] = {
            "size": len(pool),
            "mean_true_difficulty": round(sum(ds) / len(ds), 4),
            "std_true_difficulty": round(
                (sum((d - sum(ds) / len(ds)) ** 2 for d in ds) / len(ds)) ** 0.5, 4),
            "frac_in_informative_band_0.35_0.65": round(
                sum(0.35 <= d <= 0.65 for d in ds) / len(ds), 4),
        }
    return out


def main() -> None:
    cfg = SimConfig()
    outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
    os.makedirs(outdir, exist_ok=True)

    # 主实验：污染强度 0.35，10 个配对种子，三臂
    print("[1/2] main experiment: alpha=0.35, 10 paired seeds, 3 arms ...")
    _ALPHA[0] = 0.35
    arms = ("Select-Random", "Select-Rollout", "Select-Rollout-Noisy")
    seeds = [cfg.seed + i * 101 for i in range(10)]
    main_m = _multi(cfg, seeds, arms)

    main_rows = {}
    for a in arms:
        s = main_m["summary"][a]
        main_rows[a] = {
            "endpoint_mean": s["endpoint_mean"],
            "endpoint_ci95": s["endpoint_ci95"],
            "efficiency_mean": s["efficiency_mean"],
            "fresh_tasks": s["fresh_tasks"],
        }
    main_pairs = [
        _paired(main_m, "Select-Rollout", "Select-Random"),
        _paired(main_m, "Select-Rollout-Noisy", "Select-Random"),
        _paired(main_m, "Select-Rollout", "Select-Rollout-Noisy"),
    ]

    # 污染强度扫描：0 → 0.6，每个 3 个配对种子
    print("[2/2] alpha sweep: 0.0 .. 0.6, 3 paired seeds each ...")
    sweep_seeds = [cfg.seed + i * 101 for i in range(3)]
    sweep = []
    for alpha in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
        _ALPHA[0] = alpha
        m = _multi(cfg, sweep_seeds,
                   ("Select-Random", "Select-Rollout-Noisy"))
        p = _paired(m, "Select-Rollout-Noisy", "Select-Random")
        sweep.append({
            "alpha": alpha,
            "noisy_endpoint_mean": m["summary"]["Select-Rollout-Noisy"]["endpoint_mean"],
            "random_endpoint_mean": m["summary"]["Select-Random"]["endpoint_mean"],
            "diff_vs_random": p["mean_diff"],
            "ci95": p.get("ci95"),
            "pool_stats": _pool_stats(cfg, alpha),
        })
        print(f"  alpha={alpha:.1f}  diff_vs_random={p['mean_diff']:+.4f}")

    clean_baseline = _paired(
        _multi(cfg, sweep_seeds, ("Select-Random", "Select-Rollout")),
        "Select-Rollout", "Select-Random")

    payload = {
        "purpose": "检验论文 §20 Why Random Wins: Mechanisms 能否解释原型 rollout 反例",
        "hypothesis": "给难度代理注入长度耗尽与格式误判污染后，"
                      "rollout 选题器相对随机的优势应单调衰减甚至翻负",
        "setup": {
            "alpha_length_pollution": 0.35,
            "format_error_rate_pct": _FORMAT_RATE,
            "format_bias": _FORMAT_BIAS,
            "main_seeds": len(seeds), "sweep_seeds": len(sweep_seeds),
            "note": "只污染选题器看到的观测量；学习者仍按真实 difficulty 计算 p_correct。"
                    "论文 §20 还包含「随机池保留强终止信号题」一条机制，"
                    "原型 Learner 无 termination 信号进学习，本脚本只复现难度代理污染这一条。",
        },
        "main_experiment": {"per_arm": main_rows, "paired": main_pairs},
        "clean_rollout_baseline_3seeds": clean_baseline,
        "alpha_sweep": sweep,
        "paper_section20_evidence": {
            "random_pool_truncated_pct": 21.9,
            "selected_pool_truncated_pct": 17.0,
            "length_advantage_correlation": -0.31,
            "geometry_truncated_at_4096_pct": 39.0,
            "lenient_vs_strict_grader_tasks": 317,
            "lenient_vs_strict_pct": 2.6,
            "multiple_choice_geometry_subset": 311,
            "signal_tasks_per_window": [209, 180, 189, 183],
        },
    }
    path = os.path.join(outdir, "section20_check.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print("\n=== main experiment ===")
    for a, v in main_rows.items():
        print(f"  {a:24s} {v['endpoint_mean']}  CI {v['endpoint_ci95']}")
    for p in main_pairs:
        print(f"  {p['comparison']:44s} {p['mean_diff']:+.4f} "
              f"CI {p.get('ci95')}  {p.get('direction')}")
    print(f"  clean rollout (3 seeds) vs random: {clean_baseline['mean_diff']:+.4f}")
    print(f"\nwritten -> {path}")


if __name__ == "__main__":
    main()
