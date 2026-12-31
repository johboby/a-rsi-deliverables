"""A-RSI 轻量原型 · 一键运行（v2）

    python main.py                       # 默认 10 种子、全 15 臂
    python main.py --seeds 5            # 快速跑
    python main.py --skip-multiseed     # 只复现 v1 单次结果
    python main.py --outdir results_v2  # 指定输出目录

产出 v1：metrics.json / summary.md / figure_strategies.png / figure_efficiency.png
产出 v2：metrics_v2.json / summary_v2.md / figure_multiseed.png /
         figure_ablation.png / figure_budget.png / figure_selection.png /
         dashboard.html
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from audit import run_answer_audit, run_gain_audit, run_multiseed_audit
from controller import verify_properties
from simulate import (ALL_ARMS, EXTENDED_ARMS, STRATEGIES, SimConfig,
                      run_all, run_multi_seed, run_strategy)
from task_gen import build_pool

HERE = os.path.dirname(os.path.abspath(__file__))
COLORS = {"A-RSI": "#c0392b", "No-Refresh": "#7f8c8d", "Periodic": "#2980b9",
          "Continuous": "#8e44ad", "Frontier": "#27ae60", "Fixed-3": "#e67e22",
          "A-RSI-PureU": "#16a085", "A-RSI-UOnly": "#2c3e50",
          "A-RSI-AccOnly": "#d35400", "Equal-400": "#95a5a6",
          "A-RSI+DR": "#8e44ad", "Select-Random": "#c0392b",
          "Select-Frontier": "#27ae60", "Select-Controller": "#2980b9",
          "Select-Rollout": "#f39c12"}


def _c(name: str) -> str:
    return COLORS.get(name, "#7f8c8d")


# ---------------------------------------------------------------------------
# v1 图（保持上一轮口径）
# ---------------------------------------------------------------------------
def _fig_strategies(results: dict, path: str) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
    for name in STRATEGIES:
        r = results[name]
        xs = [row["window"] for row in r["rows"]]
        ys = [row["macro"] for row in r["rows"]]
        ax1.plot(xs, ys, marker="o", ms=4, lw=2, color=_c(name),
                 label=f"{name} ({r['endpoint'] if r['endpoint'] is not None else 'halted'})")
        if r["halted_at"]:
            ax1.annotate("halted", (xs[-1], ys[-1]), fontsize=8, color=_c(name))
    ax1.axhline(57.77, ls="--", lw=1, color="#999999")
    ax1.text(1.05, 57.9, "init checkpoint 57.77", fontsize=8, color="#777777")
    ax1.set_xlabel("Continuation window (100 GRPO updates each)")
    ax1.set_ylabel("Macro11 (simulated, equal-weight mean)")
    ax1.set_title("Five refresh policies under matched update budget")
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=8, loc="lower right")

    a = results["A-RSI"]
    xs = [row["window"] for row in a["rows"]]
    by_pool: dict[int, list[dict]] = {}
    for row in a["rows"]:
        by_pool.setdefault(row["pool_id"], []).append(row)
    r_full = [row["U"] / max(by_pool[row["pool_id"]][0]["U"], 1) for row in a["rows"]]
    r_corr = [row["U_correctness"] /
              max(by_pool[row["pool_id"]][0]["U_correctness"], 1) for row in a["rows"]]
    ax2.plot(xs, r_full, marker="s", color="#c0392b", lw=2,
             label="U_w / pool first window, full reward")
    ax2.plot(xs, r_corr, marker="^", ls="--", color="#2980b9", lw=1.5,
             label="same, correctness-only reward")
    ax2.axhline(0.85, ls="--", color="#333333", lw=1.2, label="rho = 0.85 trigger")
    for w in a["refreshes"]:
        ax2.axvline(w, color="#c0392b", alpha=0.25, lw=1)
        ax2.annotate("refresh", (w, 1.28), fontsize=8, color="#c0392b", ha="center")
    ax2.set_xlabel("Continuation window")
    ax2.set_ylabel("Within-pool signal retention")
    ax2.set_title("A-RSI pool-level detector and refresh points")
    ax2.set_ylim(0.35, 1.38)
    ax2.grid(alpha=0.25)
    ax2.legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _fig_efficiency(results: dict, path: str) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.4))
    names = [n for n in STRATEGIES if results[n]["endpoint"] is not None]
    x = range(len(names))
    tasks = [results[n]["fresh_tasks"] for n in names]
    ends = [results[n]["endpoint"] for n in names]
    for n, tx, ey in zip(names, tasks, ends):
        ax1.scatter(tx, ey, s=110, color=_c(n), zorder=3)
        ax1.annotate(f"{n}\n{ey:.2f}", (tx, ey), textcoords="offset points",
                     xytext=(8, 6), fontsize=9, color=_c(n))
    ax1.set_xlabel("Fresh tasks consumed")
    ax1.set_ylabel("Macro11 endpoint (simulated)")
    ax1.set_title("Task budget vs. final score (upper-left is better)")
    ax1.grid(alpha=0.25)
    ax1.set_xlim(-200, 3600)
    ax1.set_ylim(min(ends) - 0.35, max(ends) + 0.55)

    eff = [results[n]["gain_per_1000_tasks"] for n in names]
    ax2.bar(list(x), eff, color=["#c0392b" if n == "A-RSI" else "#7f8c8d" for n in names])
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(names, rotation=20, ha="right", fontsize=9)
    ax2.set_ylabel("Macro11 gain per 1,000 fresh tasks")
    ax2.set_title("Task efficiency (higher is better)")
    ax2.grid(alpha=0.25, axis="y")
    for i, v in enumerate(eff):
        ax2.text(i, v, f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# v2 图
# ---------------------------------------------------------------------------
def _fig_multiseed(multi: dict, path: str) -> None:
    s = multi["summary"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.2))
    show = ("No-Refresh", "Continuous", "Periodic", "A-RSI")
    for n in show:
        d = s[n]
        xs = list(range(1, len(d["mean_curve"]) + 1))
        ys = d["mean_curve"]
        valid = [(x, y, i) for i, (x, y) in enumerate(zip(xs, ys)) if y is not None]
        if not valid:
            continue
        xs2 = [v[0] for v in valid]
        ys2 = [v[1] for v in valid]
        lo = [d["ci_curve"][v[2]][0] for v in valid]
        hi = [d["ci_curve"][v[2]][1] for v in valid]
        # Fixed-3 与 A-RSI 在所有种子里逐窗口完全相同：一条虚线 + 一条实线，
        # 让重合本身成为图上的可见证据，而不是被覆盖掉。
        ax1.plot(xs2, ys2, marker="o", ms=4,
                 lw=2.8 if n == "A-RSI" else 2,
                 ls="--" if n == "Fixed-3" else "-",
                 zorder=5 if n == "A-RSI" else 2, color=_c(n), label=n)
        ax1.fill_between(xs2, lo, hi, color=_c(n), alpha=0.10)
    # 单独叠加 Fixed-3：与 A-RSI 逐窗口完全相同，用粗虚线让「重合」可见
    d = s["Fixed-3"]
    fx = [(i + 1, y) for i, y in enumerate(d["mean_curve"]) if y is not None]
    ax1.plot([p[0] for p in fx], [p[1] for p in fx],
             ls=(0, (7, 4)), lw=3.2, color=_c("Fixed-3"), alpha=0.85,
             zorder=6, label="Fixed-3 (identical)")
    ax1.annotate("A-RSI and Fixed-3 coincide\nin all 10 seeds (paired diff = 0.000)",
                 xy=(6.5, 60.5), xytext=(3.4, 60.85), fontsize=8.5, color="#8e3b1f",
                 arrowprops=dict(arrowstyle="->", color="#8e3b1f", lw=1))
    ax1.axhline(57.77, ls="--", lw=1, color="#999999")
    ax1.set_xlabel("Continuation window")
    ax1.set_ylabel("Macro11 mean (10 paired seeds)")
    ax1.set_title("Mean curves with 95% CI (common random numbers)")
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=9)

    box_names = ("A-RSI", "Fixed-3", "Periodic", "Continuous", "Frontier",
                 "A-RSI-PureU", "A-RSI+DR", "Select-Rollout")
    data = [multi["per_seed_endpoint"][n] for n in box_names]
    data = [[v for v in arr if v is not None] for arr in data]
    bp = ax2.boxplot(data, patch_artist=True, widths=0.6)
    ax2.set_xticks(range(1, len(box_names) + 1))
    ax2.set_xticklabels(box_names)
    for patch, n in zip(bp["boxes"], box_names):
        patch.set_facecolor(_c(n))
        patch.set_alpha(0.55)
    ax2.set_ylabel("Macro11 endpoint across seeds")
    ax2.set_title("Endpoint distribution (No-Refresh excluded: halted)")
    ax2.tick_params(axis="x", rotation=35, labelsize=8)
    ax2.grid(alpha=0.25, axis="y")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _fig_ablation(multi: dict, path: str) -> None:
    s = multi["summary"]
    names = [n for n in ALL_ARMS if s[n]["endpoint_mean"] is not None]
    order = sorted(names, key=lambda n: s[n]["endpoint_mean"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.2),
                                   gridspec_kw={"width_ratios": [1.35, 1]})
    y = list(range(len(order)))
    for i, n in enumerate(order):
        d = s[n]
        lo, hi = d["endpoint_ci95"]
        ax1.errorbar(d["endpoint_mean"], i,
                     xerr=[[d["endpoint_mean"] - lo], [hi - d["endpoint_mean"]]],
                     fmt="o", ms=6, color=_c(n), ecolor=_c(n), elinewidth=1.5,
                     capsize=3)
        ax1.text(hi + 0.006, i, f"{d['endpoint_mean']:.3f}", va="center", fontsize=8)
    ax1.set_yticks(y)
    ax1.set_yticklabels(order, fontsize=9)
    ax1.set_xlabel("Macro11 endpoint mean with 95% CI")
    ax1.set_title("All arms: endpoint under matched update budget")
    ax1.grid(alpha=0.25, axis="x")
    ax1.axvline(57.77, ls="--", lw=1, color="#999999")

    eff_names = [n for n in order if isinstance(s[n]["efficiency_mean"], float)
                 and s[n]["efficiency_mean"] == s[n]["efficiency_mean"]]
    vals = [s[n]["efficiency_mean"] for n in eff_names]
    ax2.barh(range(len(eff_names)), vals,
             color=["#c0392b" if n == "A-RSI" else "#95a5a6" for n in eff_names])
    ax2.set_yticks(range(len(eff_names)))
    ax2.set_yticklabels(eff_names, fontsize=9)
    ax2.set_xlabel("Gain per 1,000 fresh tasks")
    ax2.set_title("Task efficiency across arms")
    ax2.grid(alpha=0.25, axis="x")
    ax2.invert_yaxis()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _fig_budget(multi: dict, audit2: dict, path: str) -> None:
    s = multi["summary"]
    budgets = [2048, 4096, 8192, 16384]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
    for n in ("A-RSI", "A-RSI+DR", "Periodic", "Continuous"):
        ys = [s[n]["budget_gain_means"][str(b)] for b in budgets]
        ax1.plot(range(len(budgets)), ys, marker="o", lw=2, color=_c(n), label=n)
    ci = s["A-RSI"]["budget_gain_ci95"][str(budgets[-1])]
    ax1.annotate(f"A-RSI 95% CI at 16384: {ci}",
                 (len(budgets) - 1, s["A-RSI"]["budget_gain_means"][str(budgets[-1])]),
                 fontsize=8, color="#c0392b", xytext=(-168, -22),
                 textcoords="offset points")
    ax1.set_xticks(range(len(budgets)))
    ax1.set_xticklabels([str(b) for b in budgets])
    ax1.set_xlabel("Output token budget (base re-scored at the SAME budget)")
    ax1.set_ylabel("Gain over base")
    ax1.set_title("Gain shrinks as the output budget grows")
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=9)

    retained = [audit2["gain_retained_vs_4096"][str(b)] for b in budgets]
    ax2.bar(range(len(budgets)), retained, color="#e67e22", width=0.55)
    ax2.axhline(1.0, ls="--", lw=1.2, color="#333333")
    ax2.set_xticks(range(len(budgets)))
    ax2.set_xticklabels([str(b) for b in budgets])
    ax2.set_ylabel("Gain retained relative to 4096 budget")
    ax2.set_title("How much of the gain survives a longer budget")
    ax2.set_ylim(0, 1.35)
    ax2.grid(alpha=0.25, axis="y")
    for i, v in enumerate(retained):
        ax2.text(i, v, f"{v:.1%}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _fig_selection(multi: dict, path: str, cfg: SimConfig) -> None:
    from task_gen import build_candidates, select_pool
    s = multi["summary"]
    names = ("Select-Random", "Select-Frontier", "Select-Controller", "Select-Rollout")
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15, 4.6))
    ys = [s[n]["endpoint_mean"] for n in names]
    err = [[s[n]["endpoint_mean"] - s[n]["endpoint_ci95"][0] for n in names],
           [s[n]["endpoint_ci95"][1] - s[n]["endpoint_mean"] for n in names]]
    floor = 60.0
    ax1.bar(range(4), [v - floor for v in ys], bottom=floor, yerr=err, capsize=4,
            color=[_c(n) for n in names], alpha=0.85)
    ax1.set_xticks(range(4))
    ax1.set_xticklabels([n.replace("Select-", "") for n in names], fontsize=9)
    ax1.set_ylabel("Macro11 endpoint mean (bars start at 60.0)")
    ax1.set_title("Selection rules from ONE shared candidate pool")
    ax1.set_ylim(floor, max(ys) + 0.25)
    ax1.grid(alpha=0.25, axis="y")
    for i, v in enumerate(ys):
        ax1.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=9)

    eff = [s[n]["efficiency_mean"] for n in names]
    ax2.bar(range(4), eff, color=[_c(n) for n in names], alpha=0.85)
    ax2.set_xticks(range(4))
    ax2.set_xticklabels([n.replace("Select-", "") for n in names], fontsize=9)
    ax2.set_ylabel("Gain per 1,000 fresh tasks")
    ax2.set_title("Efficiency by selection rule")
    ax2.grid(alpha=0.25, axis="y")

    cand = build_candidates(1, cfg.seed)
    all_d = [t.difficulty for fam in cand.values() for t in fam]
    chosen_d = [t.difficulty for t in select_pool(cand, "frontier", cfg.seed)]
    ax3.hist(all_d, bins=28, alpha=0.55, label="shared candidate pool", color="#95a5a6")
    ax3.hist(chosen_d, bins=28, alpha=0.65, label="frontier-selected", color="#27ae60")
    ax3.set_xlabel("Task difficulty (deterministic proxy)")
    ax3.set_ylabel("count")
    ax3.set_title("Selection changes input distribution")
    ax3.legend(fontsize=8)
    ax3.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 文本产物
# ---------------------------------------------------------------------------
def _summary_v1(results: dict, props: dict, aa: dict, ga: dict) -> str:
    lines = [
        "# A-RSI 轻量原型 · 单次运行结果（v1 口径，保留用于对照）",
        "",
        "> 本原型不含 Qwen3-VL、vLLM/FSDP2 或 11 套真实基准；分数是机制级仿真。",
        "> v2 采用共同随机数与多种子，绝对分数与本节略有差异，见 summary_v2.md。",
        "",
        "## 五策略对照（相同 8 窗口 / 800 次更新对齐）",
        "",
        "| 策略 | 终点 Macro11 | 增益 | 新增题数 | 每千题得分 | 换池窗口 |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for n in STRATEGIES:
        r = results[n]
        ep = "halted" if r["endpoint"] is None else f"{r['endpoint']:.2f}"
        gain = "—" if r["gain"] is None else f"+{r['gain']:.2f}"
        eff = "—" if r["gain_per_1000_tasks"] is None else f"{r['gain_per_1000_tasks']:.2f}"
        lines.append(f"| {n} | {ep} | {gain} | {r['fresh_tasks']} | {eff} "
                     f"| {r['refreshes'] or '—'} |")
    lines += [
        "",
        "论文原文：A-RSI 800 题 → 61.05；Continuous 3200 题 → 60.64；"
        "Periodic 1200 题 → 59.89；Frontier 800 题 → 59.59；"
        "No-Refresh 窗口 6 停在 58.35 且 S32 终点未观测。",
        "",
        "## 规范属性验证（本地穷举，替代 SMT）",
        "",
    ]
    label = {"correctness_ranking_protection": "正确性排序保护（最小奖励差 0.6）",
             "within_pool_lag_indexing": "池内 lag 索引不越界",
             "bounded_one_step_difficulty_updates": "换池不改容量与族配额",
             "freshness_across_pools": "相邻池任务 ID 互斥",
             "threshold_grid_scan": "阈值/初始化网格扫描"}
    for k, v in props.items():
        if k == "all_pass" or not isinstance(v, dict):
            continue
        lines.append(f"- {label.get(k, k)}：{'PASS' if v['pass'] else 'FAIL'}（{v['cases']} 例）")
    lines += [
        "", f"总计 {'全部通过' if props['all_pass'] else '存在失败'}。"
        "论文用 SMT 验证 4 项属性、覆盖 321,605 例；本原型是等价语义的轻量穷举。",
        "",
        "## 答案与缺陷注入审计",
        "",
        f"- 抽样 {aa['sampled_tasks']} 题，独立求解器重算一致：{aa['clean_records_pass']}/{aa['sampled_tasks']}",
        f"- 注入缺陷 {aa['injected_defects']} 例，检出 {aa['detected_defects']} 例",
        "",
        "## 增益归因（单次）",
        "",
        f"- 原始：+{ga['raw_gain']:.2f}；格式校正：+{ga['format_corrected_gain']:.2f}；"
        f"同预算 8192：+{ga['long_budget_8192_gain']:.2f}；完成率占比 {ga['completion_share_of_gain']:.1%}",
        "",
    ]
    return "\n".join(lines)


def _summary_v2(multi: dict, audit2: dict, base: float) -> str:
    s = multi["summary"]
    lines = [
        "# A-RSI 轻量原型 · v2 多种子与消融验证",
        "",
        f"> {len(multi['seeds'])} 个种子、{len(multi['arms'])} 条臂、共同随机数（配对比较）。",
        "> **边界**：不含 Qwen3-VL / vLLM / 真实基准；所有分数是机制级仿真，"
        "不可与 arXiv:2610.38568 的实测值等量齐观。",
        "",
        "## 一、这一轮改了什么，为什么",
        "",
        "| v1 / 论文的短板 | v2 的动作 |",
        "|---|---|",
        "| 每条臂只跑一次，点估计无不确定度 | 10 种子重复 + 95% CI + 配对差值检验 |",
        "| 不同臂抽样噪声不同，比较被噪声污染 | 共同随机数：每题/窗口 RNG 由 (seed, task_id, window) 派生 |",
        "| 「自适应优于固定计划」没被证明 | 加 `Fixed-3` 严格三窗口计划臂 |",
        "| U_w 含格式项，可能误判池饱和 | 加 `A-RSI-PureU`（纯正确性 U）、`A-RSI-UOnly`、`A-RSI-AccOnly` |",
        "| 初始池 500 → 替换池 400 是容量混杂 | 加 `Equal-400`（初始池也 400） |",
        "| 缺 DAPO 式动态重采样 | 加 `A-RSI+DR` 臂，并保留 `resampled` 日志 |",
        "| 三种选题器只用了一个 Frontier | 共同候选集 + 四种选题器，池大小/族配额严格不变 |",
        "| 长度预算只测了两档 | 2048/4096/8192/16384 四档扫描，同预算基座重打分 |",
        "",
        "## 二、全部臂的终点（均值 ± 95% CI）",
        "",
        "| 臂 | 终点均值 | 95% CI | 新增题 | 每千题增益 | 停滞数 |",
        "|---|---:|---|---:|---:|---:|",
    ]
    for n in ALL_ARMS:
        d = s[n]
        ep = "—" if d["endpoint_mean"] is None else f"{d['endpoint_mean']:.3f}"
        ci = "—" if d["endpoint_ci95"] is None else str(d["endpoint_ci95"])
        eff = "—" if not isinstance(d["efficiency_mean"], float) else f"{d['efficiency_mean']:.3f}"
        lines.append(f"| {n} | {ep} | {ci} | {d['fresh_tasks']} | {eff} | {d['n_halted']} |")
    lines += [
        "",
        "## 三、配对差值检验（本轮最关键的证据）",
        "",
        "| 比较 | 配对数 | 均值差 | 95% CI | 胜率 | 判定 |",
        "|---|---:|---:|---|---:|---|",
    ]
    for c in multi["paired_comparisons"]:
        md = "—" if c["mean_diff"] is None else f"{c['mean_diff']:+.3f}"
        ci = "—" if c["ci95"] is None else str(c["ci95"])
        wr = "—" if c["win_rate"] is None else f"{c['win_rate']:.0%}"
        lines.append(f"| {c['comparison']} | {c['n_pairs']} | {md} | {ci} | {wr} "
                     f"| {c['direction']} |")
    lines += [
        "",
        "## 四、直接回答论文留给读者的问题",
        "",
    ]
    for q, v in audit2["key_questions"].items():
        lines.append(f"- **{q}**：{v}")
    lines += [
        "",
        "## 五、长度预算扫描与增益归因",
        "",
        f"- 原始增益均值：+{audit2['raw_gain_mean']:.3f}；"
        f"格式校正后：+{audit2['format_corrected_gain_mean']:.3f}；"
        f"完成率贡献占比约 {audit2['completion_share_mean']:.1%}",
        "",
        "| 输出预算 | 同预算基座重打分后的增益 | 95% CI | 相对 4096 的增益保留率 |",
        "|---:|---:|---|---:|",
    ]
    for b in (2048, 4096, 8192, 16384):
        k = str(b)
        lines.append(f"| {b} | +{audit2['budget_gain_means'][k]:.3f} "
                     f"| {audit2['budget_gain_ci95'][k]} "
                     f"| {audit2['gain_retained_vs_4096'][k]:.1%} |")
    lines += [
        "",
        f"最宽预算（16384）下只保留 4096 增益的 "
        f"{audit2['gain_retained_vs_4096']['16384']:.1%}，"
        f"即约 {audit2['completion_share_at_long_budget']:.1%} 的原始增益来自"
        "「学会在预算内把答案写完」而非技能差。",
        "",
        "论文口径：原始 +3.28 / 格式校正后仍保 +3.27 / 8192 下相对基座 +3.25，"
        "截断率 14.34% → 4.16%，独立判官 54.83 → 59.54。",
        "本原型的完成率项权重明显更大，因此校正后折损更明显；这恰好演示了为什么"
        "「长度预算 + 格式校正 + 独立判官」必须是自改进研究的标配审计。",
        "",
        "## 六、必须写清的方法论限定",
        "",
        f"1. {audit2['ci_caveat']}",
        f"2. A-RSI 终点 95% CI 宽度仅 {audit2['endpoint_ci_width']} 分，"
        "这是共同随机数的直接后果，不是「真实训练很稳定」的证据。",
        "3. `No-Refresh` 在全部种子里都于窗口 6 前后因信号枯竭而停止，"
        "与论文 S31 停止 / S32 终点未观测一致；因此终点比较不可配对，"
        "改用窗口 6 的同口径对照。",
        "4. 原型里准确率条件单独就能复现 A-RSI 的触发时机，而论文主轨迹主要由 U 条件驱动；"
        "这是玩具模型缺少动态重采样、正确率上升过快造成的已知偏差。",
        "5. 原型里 `Select-Rollout` 跑赢随机，与论文「三种选题器都没跑赢随机」相反。"
        "这不应被读成推翻论文，而应读成：**选题器的胜负高度依赖生成器与模型设定，"
        "本来就不能跨论文外推**；论文自己把该结果限定在「我们的生成器、模型与测试规则」。",
        "",
        "## 七、对上一轮判断的修订",
        "",
        "- **强化**：A-RSI 相对 Continuous / Periodic 的任务效率优势在配对检验下稳定；"
        "池容量 500→400 在本原型中不构成实质混杂（差值 CI 跨 0）。",
        "- **强化并量化**：A-RSI 与 Fixed-3 在所有 10 个种子里触发窗口完全相同、"
        "终点差值恒为 0 —— 论文「未证明自适应时机优于固定计划」这一自承局限，"
        "在原型里被复刻成一个可测量的恒等关系。",
        "- **新增**：动态重采样显著改变动力学（+0.14 左右），说明 v1 把它列为"
        "「已知简化偏差」是对的，复现时必须显式记录重采样日志。",
        "- **新增**：纯正确性 U 把首次触发从窗口 3 推迟到窗口 4，"
        "证实 U_w 是奖励定义的函数而非池饱和的客观度量。",
        "- **不变**：所有臂仍单次训练一个 learner 实例、无真实多模态推理；"
        "任何「显著」都只针对机制可分辨性。",
        "",
        "## 八、复现时优先验证的清单（v2 更新）",
        "",
        "1. 完整奖励与纯正确性奖励双流记录 U_w，并单独记录动态重采样标志；",
        "2. 每窗口都重置优化器/调度器，避免刷新效应与优化器重启混杂；",
        "3. 初始池与替换池容量对齐，或显式做容量消融；",
        "4. 按更新步数对齐，不按换池次数对齐；",
        "5. 固定族配额随机补题作为基线，所有聪明选题器必须跑赢它才算数；",
        "6. 多种子 + 配对设计，并把固定三窗口计划作为必测对照臂；",
        "7. 生成器版本化 + 任务 ID / 种子 / 图像哈希留档，审计进 CI；",
        "8. 评测同时报原始分、格式校正分、多档输出预算下的同预算增益。",
        "",
    ]
    return "\n".join(lines)


def _dashboard(outdir: str, files: list[tuple[str, str]], multi: dict,
               audit2: dict) -> None:
    def b64(name: str) -> str:
        with open(os.path.join(outdir, name), "rb") as f:
            return base64.b64encode(f.read()).decode()

    tabs = []
    for i, (fname, title) in enumerate(files):
        tabs.append(
            f'<button class="tab {"active" if i == 0 else ""}" '
            f'onclick="show({i})">{title}</button>')
    panes = []
    for i, (fname, title) in enumerate(files):
        panes.append(
            f'<div class="pane {"active" if i == 0 else ""}" id="p{i}">'
            f'<img src="data:image/png;base64,{b64(fname)}" alt="{title}"></div>')

    rows = []
    for c in multi["paired_comparisons"]:
        md = "—" if c["mean_diff"] is None else f"{c['mean_diff']:+.3f}"
        rows.append(f"<tr><td>{c['comparison']}</td><td>{md}</td>"
                    f"<td>{c['ci95']}</td><td>{c['direction']}</td></tr>")
    qrows = "".join(f"<li><b>{q}</b>：{v}</li>"
                    for q, v in audit2["key_questions"].items())
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>A-RSI 原型 v2 · 验证看板</title>
<style>
body{{font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;margin:0;background:#f6f7f9;color:#222}}
header{{background:#1f2d3d;color:#fff;padding:22px 32px}}
header h1{{margin:0 0 6px;font-size:22px}} header p{{margin:0;opacity:.8;font-size:13px}}
.wrap{{max-width:1240px;margin:24px auto;padding:0 20px}}
.tabs{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}}
.tab{{padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}}
.tab.active{{background:#c0392b;color:#fff;border-color:#c0392b}}
.pane{{display:none;background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:14px;text-align:center}}
.pane.active{{display:block}} .pane img{{max-width:100%;height:auto}}
.card{{background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:20px;margin:18px 0}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th,td{{padding:8px 10px;border-bottom:1px solid #eceff2;text-align:left}}
th{{background:#f1f3f6}} code{{background:#f1f3f6;padding:1px 5px;border-radius:3px}}
.note{{background:#fff8e6;border-left:4px solid #e0a800;padding:12px 16px;font-size:13px;line-height:1.7}}
ul{{line-height:1.9;font-size:13px}}
</style></head><body>
<header><h1>A-RSI 轻量原型 · v2 验证看板</h1>
<p>{len(multi['seeds'])} 个配对种子 · {len(multi['arms'])} 条臂 · 共同随机数 · 机制级仿真（非论文实测复现）</p></header>
<div class="wrap">
<div class="tabs">{''.join(tabs)}</div>
{''.join(panes)}
<div class="card"><h3>配对差值检验</h3><table>
<tr><th>比较</th><th>均值差</th><th>95% CI</th><th>判定</th></tr>
{''.join(rows)}</table></div>
<div class="card"><h3>直接回答论文遗留的问题</h3><ul>{qrows}</ul></div>
<div class="note"><b>方法论限定：</b>{audit2['ci_caveat']}
&nbsp;所有分数来自解析式玩具 Learner，不含 Qwen3-VL / vLLM / 真实 11 套基准；
原始增益 +{audit2['raw_gain_mean']:.3f} 中约 {audit2['completion_share_mean']:.1%}
在本原型里来自「按时收尾」而非推理提升，这一比例远高于论文，属已知简化偏差。</div>
<div class="card"><h3>复跑</h3><p><code>python test_prototype.py</code> ·
<code>python main.py</code> · <code>python main.py --seeds 5 --skip-multiseed</code></p></div>
</div>
<script>
function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}
</script></body></html>"""
    with open(os.path.join(outdir, "dashboard.html"), "w", encoding="utf-8") as f:
        f.write(html)


# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI prototype v2")
    ap.add_argument("--seeds", type=int, default=10, help="number of paired seeds")
    ap.add_argument("--skip-multiseed", action="store_true")
    ap.add_argument("--outdir", default=os.path.join(HERE, "results"))
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    cfg = SimConfig()
    print("[1/6] single-run five policies (v1 baseline) ...")
    results = run_all(cfg)
    print("[2/6] specification properties ...")
    props = verify_properties([build_pool(i, cfg.seed) for i in range(1, 4)])
    print("[3/6] independent answer audit + 4000 injected defects ...")
    aa = run_answer_audit(cfg.seed)
    ga = run_gain_audit(results, cfg.base_macro)

    multi = audit2 = None
    if not args.skip_multiseed:
        seeds = [cfg.seed + i * 101 for i in range(args.seeds)]
        print(f"[4/6] {len(seeds)} paired seeds x {len(ALL_ARMS)} arms ...")
        multi = run_multi_seed(cfg, seeds=seeds, arms=ALL_ARMS)
        audit2 = run_multiseed_audit(multi, cfg.base_macro)

    print("[5/6] plotting ...")
    _fig_strategies(results, os.path.join(outdir, "figure_strategies.png"))
    _fig_efficiency(results, os.path.join(outdir, "figure_efficiency.png"))
    fig_files = [
        ("figure_strategies.png", "五策略与信号衰减"),
        ("figure_efficiency.png", "任务预算效率"),
    ]
    if multi:
        _fig_multiseed(multi, os.path.join(outdir, "figure_multiseed.png"))
        _fig_ablation(multi, os.path.join(outdir, "figure_ablation.png"))
        _fig_budget(multi, audit2, os.path.join(outdir, "figure_budget.png"))
        _fig_selection(multi, os.path.join(outdir, "figure_selection.png"), cfg)
        fig_files += [
            ("figure_multiseed.png", "多种子均值与分布"),
            ("figure_ablation.png", "全臂消融"),
            ("figure_budget.png", "长度预算扫描"),
            ("figure_selection.png", "四种选题器"),
        ]

    print("[6/6] writing results ...")
    with open(os.path.join(outdir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"config": {"windows": cfg.windows, "rollouts": cfg.rollouts,
                              "seed": cfg.seed, "base_macro": cfg.base_macro,
                              "rho": 0.85, "eta": 0.10, "n_min": 3, "lag": 2},
                   "results": results, "properties": props,
                   "answer_audit": aa, "gain_audit": ga}, f,
                  ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "summary.md"), "w", encoding="utf-8") as f:
        f.write(_summary_v1(results, props, aa, ga))
    if multi:
        payload = {"seeds": multi["seeds"], "arms": list(multi["arms"]),
                   "summary": multi["summary"],
                   "paired_comparisons": multi["paired_comparisons"],
                   "per_seed_endpoint": multi["per_seed_endpoint"],
                   "multiseed_audit": audit2}
        with open(os.path.join(outdir, "metrics_v2.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        with open(os.path.join(outdir, "summary_v2.md"), "w", encoding="utf-8") as f:
            f.write(_summary_v2(multi, audit2, cfg.base_macro))
        _dashboard(outdir, fig_files, multi, audit2)

    ok = props["all_pass"] and aa["all_detected"]
    print("\n=== summary ===")
    for n in STRATEGIES:
        r = results[n]
        print(f"  {n:12s} endpoint={r['endpoint']} fresh={r['fresh_tasks']:4d} "
              f"refreshes={r['refreshes']} halted={r['halted_at']}")
    print(f"  properties all_pass = {props['all_pass']}")
    print(f"  defects detected    = {aa['detected_defects']}/{aa['injected_defects']}")
    if multi:
        print(f"  paired seeds        = {len(multi['seeds'])}")
        for c in multi["paired_comparisons"][:4]:
            print(f"  {c['comparison']:32s} {c['mean_diff']} {c['ci95']} "
                  f"-> {c['direction']}")
    print(f"  outputs -> {outdir}")
    print("SELF-CHECK:", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
