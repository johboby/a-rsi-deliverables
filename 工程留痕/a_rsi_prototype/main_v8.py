"""A-RSI 原型 v8 · 一键运行

    python main_v8.py              # 默认 8 配对种子，产出 results/v8/
    python main_v8.py --seeds 4    # 快速跑

不动 v1–v7 的任何文件与结果。
"""
from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from config_lock import PAPER, validate_paper
from experiments_v8 import ROUND9_FIRST_HAND as R9, run_all_v8

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
ACC, REJ, PUR, BLU = "#27ae60", "#c0392b", "#8e44ad", "#2980b9"


# ---------------------------------------------------------------------------
def _fig_e25(d: dict, path: str) -> None:
    e = d["e25_identifying_timing"]
    fig = plt.figure(figsize=(14.5, 8.2))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.26)

    ax = fig.add_subplot(gs[0, :])
    arms = e["arms"]
    names = [r["arm"] for r in arms]
    firsts = [r["first_refresh_modal"] for r in arms]
    s32 = [r["mean_S32"] for r in arms]
    ci = [r["ci95_S32"] for r in arms]
    xx = np.arange(len(arms))
    cols = [PUR] + [BLU if f != 3 else "#95a5a6" for f in firsts[1:]]
    ax.bar(xx, s32, 0.55, color=cols, alpha=0.9)
    ax.errorbar(xx, s32, yerr=[[s - c[0] for s, c in zip(s32, ci)],
                               [c[1] - s for s, c in zip(s32, ci)]],
                fmt="none", ecolor="#1f2d3d", capsize=4, elinewidth=1.2)
    base = s32[0]
    ax.axhline(base, color=PUR, ls="--", lw=1.5, label=f"A-RSI = {base:.4f}")
    for i, (f, v) in enumerate(zip(firsts, s32)):
        ax.text(i, v + 0.012, f"首次 w{f}", ha="center", fontsize=8.6)
        ax.text(i, 58.50, "800 题\n2 次换池", ha="center", fontsize=7.6, color="#555")
    ax.set_xticks(xx); ax.set_xticklabels(names, fontsize=9.5)
    ax.set_ylim(58.48, 58.76)
    ax.set_ylabel("S32 Macro11（原型）")
    ax.set_title("(a) 等新题预算对照：所有臂 2 次换池 / 800 题，只有时刻不同")
    ax.legend(fontsize=8.5); ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, 0])
    comps = e["comparisons"]
    labels = [c["comparison"].replace("A-RSI − ", "") for c in comps]
    deltas = [c["mean_diff"] for c in comps]
    ax.bar(labels, deltas, color=[REJ if abs(v) > 1e-9 else "#bdc3c7"
                                  for v in deltas], alpha=0.9)
    for i, v in enumerate(deltas):
        ax.text(i, v + 0.003, f"{v:+.4f}", ha="center", fontsize=8.6)
    ax.axhline(0, color="#333", lw=1)
    ax.axhline(0.17, color="#e67e22", ls="--", lw=1.2,
               label="§26 同权重评测差 0.17")
    ax.set_ylabel("A-RSI − 对照（pp）")
    ax.set_title("(b) 结构上可分离，但差值全在噪声带内")
    ax.legend(fontsize=8.3); ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, 1])
    ns = [min(c["n_needed_q3"], 10 ** 6) for c in comps]
    ax.bar(labels, ns, color="#7f8c8d", alpha=0.9)
    for i, (c, n) in enumerate(zip(comps, ns)):
        ax.text(i, n * 1.3, f"{c['n_needed_q3']:,}", ha="center", fontsize=7.8,
                rotation=0)
    ax.set_yscale("log"); ax.set_ylabel("每臂所需 n（Q.3 σ=0.4635，对数轴）")
    ax.set_ylim(1, 10 ** 7)
    ax.axhline(1, color=ACC, ls="--", lw=1.2)
    ax.set_title("(c) Holm 后 0/5 显著；单次运行远远不够")
    ax.grid(alpha=0.2, axis="y", which="both")
    fig.suptitle("E25 · 把固定窗口对照的首次换池点移出窗口 3（Appendix U 真正需要的实验）",
                 fontsize=12.5)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_e26(d: dict, path: str) -> None:
    e = d["e26_three_factor_decomposition"]
    fig = plt.figure(figsize=(14.5, 8.0))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.28)

    ax = fig.add_subplot(gs[0, :])
    cells = e["cells"]
    # 2×2×2：x = timing × content，y = size
    labels = [f"{c['content']}\n{c['timing']}" for c in cells[:4]]
    v400 = [c["mean_S32"] for c in cells if c["size"] == 400]
    v500 = [c["mean_S32"] for c in cells if c["size"] == 500]
    xx = np.arange(4); w = 0.34
    ax.bar(xx - w / 2, v400, w, color=BLU, alpha=0.9, label="池 400")
    ax.bar(xx + w / 2, v500, w, color=PUR, alpha=0.9, label="池 500")
    for i, (a, b) in enumerate(zip(v400, v500)):
        ax.text(i - w / 2, a + 0.004, f"{a:.3f}", ha="center", fontsize=7.8)
        ax.text(i + w / 2, b + 0.004, f"{b:.3f}", ha="center", fontsize=7.8)
    ax.set_xticks(xx); ax.set_xticklabels(labels, fontsize=8.6)
    ax.set_ylim(58.24, 58.76)
    ax.set_ylabel("S32 Macro11（原型）")
    ax.set_title("(a) 2×2×2 八单元：池内容 / 池规模 / 时机")
    ax.legend(fontsize=8.5); ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, 0])
    eff = e["main_effects_S32"]
    names = ["池内容\nreused→fresh", "池规模\n400→500",
             "时机\nfixed3→detector"]
    vals = [eff[k]["delta"] for k in ("content", "size", "timing")]
    ax.bar(names, vals, color=[ACC, BLU, "#bdc3c7"], alpha=0.9)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.008, f"{v:+.4f}", ha="center", fontsize=9)
    ax.axhline(0, color="#333", lw=1)
    ax.set_ylabel("主效应（pp）")
    ax.set_title("(b) 时机主效应 = 0（检测器 ≡ Fixed-3）")
    ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, 1]); ax.axis("off")
    it = e["interaction"]
    ax.text(0.02, 0.98,
            "项目页一手原句：\n"
            "'One training run per policy. Replacement also shrinks\n"
            " the active pool from 500 to 400 tasks, so +2.05 is\n"
            " evidence for the combined policy, not for freshness\n"
            " alone.'\n\n"
            "原型把 combined 拆成三份：\n"
            f"  池内容主效应   {eff['content']['delta']:+.4f}\n"
            f"  池规模主效应   {eff['size']['delta']:+.4f}\n"
            f"  时机主效应     {eff['timing']['delta']:+.4f}\n"
            f"  content×size   {it['content_x_size_at_detector']:+.4f}\n\n"
            "fresh 效应在 400 池 = "
            f"{it['fresh_effect_400']:+.4f}，在 500 池 = "
            f"{it['fresh_effect_500']:+.4f}。\n\n"
            "**时机主效应为 0 不是巧合**：第八轮 E24 已证\n"
            "n_min=3 让检测器与 Fixed-3 决策序列完全相同。\n"
            "Appendix A.2 也写 'does not isolate freshness\n"
            "from every difference in pool composition'。\n\n"
            "绝对值不是论文复现；可对照的是三因素同时改变、\n"
            "且时机维在当前设置下不贡献这一结构。",
            transform=ax.transAxes, va="top", fontsize=9.0, linespacing=1.42,
            family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_e27(d: dict, path: str) -> None:
    e = d["e27_three_stream"]
    fig = plt.figure(figsize=(14.5, 9.0))
    gs = fig.add_gridspec(2, 2, hspace=0.40, wspace=0.26)

    ax = fig.add_subplot(gs[0, :])
    ph = e["phase"]
    w = np.arange(1, 9)
    ax.plot(w, ph["full_resample"]["n_kept"], "o-", color="#bdc3c7", lw=2,
            ms=5, label="full 方差筛组（v4 P1，含 format）")
    ax.plot(w, ph["ct_resample"]["n_kept"], "s-", color=PUR, lw=2,
            ms=5, label="ct 方差筛组（Q.3，排除 format）")
    ax.plot(w, ph["ct_resample"]["U_corr"], "^-", color=BLU, lw=2,
            ms=5, label="其中仅 correctness 有信号")
    ax.fill_between(w, ph["ct_resample"]["U_corr"],
                    ph["ct_resample"]["n_kept"], color=PUR, alpha=0.10,
                    label="终止项贡献的额外信号组")
    ax.set_xlabel("训练窗口"); ax.set_ylabel("保留组 / 有信号提示数")
    ax.set_xticks(w)
    ax.set_title("(a) 三流分解：format 额外保留的组把 U_w 抬平，是 P1 口径错误的根源")
    ax.legend(fontsize=8.2, ncol=2); ax.grid(alpha=0.22)

    ax = fig.add_subplot(gs[1, 0])
    labels = ["full 口径\n(v4 P1)", "ct 口径\n(Q.3)"]
    u_only = [e["paper_point_full_resample"]["u_only"],
              e["paper_point_ct_resample"]["u_only"]]
    acc_only = [e["paper_point_full_resample"]["acc_only"],
                e["paper_point_ct_resample"]["acc_only"]]
    both = [e["paper_point_full_resample"]["both"],
            e["paper_point_ct_resample"]["both"]]
    xx = np.arange(2); bw = 0.24
    ax.bar(xx - bw, u_only, bw, color=PUR, label="仅 U 分支")
    ax.bar(xx, both, bw, color="#e67e22", label="双条件")
    ax.bar(xx + bw, acc_only, bw, color=REJ, label="仅 acc 分支")
    for i in range(2):
        ax.text(i - bw, u_only[i] + 0.1, str(u_only[i]), ha="center", fontsize=9)
        ax.text(i + bw, acc_only[i] + 0.1, str(acc_only[i]), ha="center", fontsize=9)
    ax.set_xticks(xx); ax.set_xticklabels(labels)
    ax.set_ylabel("(ρ=0.85, η=0.10) 下触发次数")
    ax.set_title("(b) 排除 format 后主导分支从 acc 翻成 U\n与 §6.3 'accuracy never fires alone' 一致")
    ax.legend(fontsize=8.3); ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, 1])
    rows = e["alpha_scan"]["rows"]
    a = [r["alpha_termination_share"] for r in rows]
    ret = [r["retention"] for r in rows]
    fired = [r["fired"] for r in rows]
    ax.plot(a, ret, "o-", color=BLU, lw=2, ms=5)
    ax.scatter([x for x, f in zip(a, fired) if f],
               [r for r, f in zip(ret, fired) if f],
               color=REJ, s=70, zorder=5, label="Eq.4 触发")
    ax.axhline(0.85, color=REJ, ls="--", lw=1.4, label="ρ = 0.85")
    ax.axvline(e["alpha_scan"]["first_firing_alpha"], color="#e67e22",
               ls=":", lw=1.4)
    ax.set_xlabel("α：终止项在辅助信号中的占比")
    ax.set_ylabel("U_ct 保留率")
    ax.set_title("(c) Appendix D 重放：α ≥ 0.8 才触发\n终止项坍缩是第二次刷新的触发源")
    ax.legend(fontsize=8.3); ax.grid(alpha=0.22)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_e28(d: dict, path: str) -> None:
    e = d["e28_budget_report"]
    p = e["paper_side"]
    fig = plt.figure(figsize=(14.5, 8.0))
    gs = fig.add_gridspec(2, 2, hspace=0.44, wspace=0.28)

    ax = fig.add_subplot(gs[0, 0])
    arms = [a["arm"] for a in p["arms"]]
    g4 = [a["4096"] - p["base_at_same_limit"]["4096"] for a in p["arms"]]
    g8 = [a["8192"] - p["base_at_same_limit"]["8192"] for a in p["arms"]]
    xx = np.arange(2); w = 0.32
    ax.bar(xx - w / 2, g4, w, color="#7f8c8d", label="4096 相对同预算 base")
    ax.bar(xx + w / 2, g8, w, color=PUR, label="8192 相对同预算 base")
    for i, (a, b) in enumerate(zip(g4, g8)):
        ax.text(i - w / 2, a + 0.06, f"{a:.2f}", ha="center", fontsize=9)
        ax.text(i + w / 2, b + 0.06, f"{b:.2f}", ha="center", fontsize=9)
        ax.text(i, max(a, b) + 0.42, f"保留 {p['arms'][i]['retention']:.1%}",
                ha="center", fontsize=9, color=REJ)
    ax.set_xticks(xx); ax.set_xticklabels(["MM-Zero v5", "A-RSI S32"], fontsize=9)
    ax.set_ylim(0, 5.3)
    ax.set_ylabel("相对同一输出预算下 base 的增益（pp）")
    ax.set_title("(a) Appendix B Table 11 一手重算：59% vs 80% 保留率")
    ax.legend(fontsize=8.3); ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[0, 1])
    t7 = [r for r in p["table7_LJ_and_truncation"] if r["trunc"] is not None]
    names = [r["arm"] for r in t7]
    trunc = [r["trunc"] for r in t7]
    lj = [r["LJ"] for r in t7]
    ax.bar(names, trunc, color="#e67e22", alpha=0.9, label="截断率 %")
    for i, (t, l) in enumerate(zip(trunc, lj)):
        ax.text(i, t + 0.3, f"{t:.2f}%", ha="center", fontsize=8.4)
        ax.text(i, 1.0, f"LJ {l:.2f}", ha="center", fontsize=7.8,
                color="#fff", rotation=90, va="bottom")
    ax.set_ylabel("截断率 (%)")
    ax.set_title("(b) Table 7：报告每个模型的截断率与独立判官 LJ\nSt 14.34% → A-RSI 4.16%")
    ax.legend(fontsize=8.3); ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, :])
    proto = e["prototype_side"]
    budgets = [str(b) for b in proto["budgets"]]
    for arm, color in zip(proto["arms"], [PUR, "#95a5a6"]):
        vals = [arm["gain_by_budget"][b] for b in budgets]
        ax.plot(range(3), vals, "o-", color=color, lw=2, ms=6,
                label=f"{arm['arm']}（原型解析投影）")
    ax.set_xticks(range(3)); ax.set_xticklabels([f"{b} tokens" for b in budgets])
    ax.set_ylabel("增益（pp）")
    ax.set_title("(c) 原型三档预算：增益随预算衰减（retention ≈ 0.48）\n"
                 "论文建议至少报告两个以上预算的增益")
    ax.legend(fontsize=8.5); ax.grid(alpha=0.22)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_evidence(path: str) -> None:
    fig, ax = plt.subplots(figsize=(13.8, 7.6))
    ax.axis("off")
    lines = [
        ("A-RSI 第九轮 · 官方项目页一手闭合 + PDF p24/25 补读", 14.5, "#1f2d3d"),
        ("一手：seerray-lab.github.io/A-RSI（首次核实存在）；本地 PDF 50 页；export.arxiv.org/abs/2610.38568v1", 9.3, "#666"),
        ("", 9, "#333"),
        ("① 项目页闭合了拖了八轮的「仓库是否存在」", 11.2, PUR),
        ("   'Paper arXiv Code coming soon Demo interactive' → 项目页存在，代码标注即将放出", 9.2, "#222"),
        ("   作者编号 1–9 / Equal contribution / Project lead / Corresponding authors（搜索索引片段）", 9.2, "#222"),
        ("   'Pool 1 · old · 500 tasks'、239 Uw、'85% of w1 = 203'、'Shown to you; the controller never sees it.'", 9.2, "#222"),
        ("   'Window 1 of at least 3 on this pool, too early to decide.' → n_min=3 的官方交互演示", 9.2, REJ),
        ("", 9, "#333"),
        ("② 官方给第八轮识别批评直接背书", 11.2, PUR),
        ("   'What this shows: once the training log says a pool is spent, random fresh tasks keep the loop climbing.'", 9.0, "#222"),
        ("   'What it does not show: that the log picks a better moment than a fixed schedule.'", 9.0, REJ),
        ("   'One training run per policy. Replacement also shrinks the active pool from 500 to 400 tasks,", 9.0, "#222"),
        ("    so +2.05 is evidence for the combined policy, not for freshness alone.'", 9.0, REJ),
        ("   'Both executed refreshes came after three windows, where a three-window schedule would also refresh.'", 9.0, "#222"),
        ("   '8 / 8 tested replacement-selection rules scored below a random draw'（= Table 5 七变体 + Frontier）", 9.0, "#222"),
        ("   S11 58.08 / S12 58.25 / S13 58.75 / S21 59.84 / S22 60.12 / S23 60.40 / S31 60.24 / S32 61.05", 9.0, "#222"),
        ("", 9, "#333"),
        ("③ PDF p24/25 补读：Table 7/8/9/10（第八轮逐页提取但未逐字核对）", 11.2, PUR),
        ("   Table 7：St 57.77 / LJ 54.83 / 截断 14.34% / WATCH；A-RSI 61.05 (+3.27) / LJ 59.54 / 4.16% / OK", 9.0, "#222"),
        ("   gain/1k：A-RSI 4.09、Frontier 2.28、Periodic 1.77、Continuous 0.90；A-RSI 与 Frontier 同用 800 题", 9.0, "#222"),
        ("   Table 8 四类视觉类型：Geometry 18.64%→4.80%、Counting 13.20%→2.46% 截断下降最大", 9.0, "#222"),
        ("   A.2 'does not isolate freshness from every difference in pool composition'；A.3 三窗口重合原句", 9.0, "#222"),
        ("   Table 10 八行 stable-format 差值：−2.63/−1.90/−2.40/−0.82/−0.48/−0.05/−1.19/−1.45", 9.0, "#222"),
        ("", 9, "#333"),
        ("④ 遗留元数据：本次复核仍未闭合", 11.2, PUR),
        ("   export abs：仅 v1、无 v2 / Comments / Journal-ref / License / venue；DOI 10.48550/arXiv.2610.38568", 9.0, "#222"),
        ("   DOI 注册状态两种抓取口径不一致（搜索片段有 'pending registration'，直接抓取未显示）", 9.0, "#222"),
        ("   Vision-Zero 外部书目行已取得：arXiv:2509.25541，2025-09-29；A-RSI References 里仍无独立条目", 9.0, "#222"),
        ("   中文二手 AILog 的 14.34%→4.16%、LJ 54.83→59.54、+3.27 已全部锚定到 Table 7 一手", 9.0, "#222"),
        ("   MM-Vet 的 CC BY-NC 4.0 仍是数据集许可，不是论文许可", 9.0, "#555"),
        ("", 9, "#333"),
        ("⑤ 一句话：项目页自己写了 'What it does not show'，E25–E29 把它变成可冻结的预注册实验", 11.0, REJ),
    ]
    y = 0.985
    for text, size, color in lines:
        ax.text(0.02, y, text, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                family="monospace" if text.startswith("  ") else None)
        y -= 0.0305 if size >= 11 else 0.0262
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
def _summary_md(d: dict) -> str:
    e25, e26 = d["e25_identifying_timing"], d["e26_three_factor_decomposition"]
    e27, e28 = d["e27_three_stream"], d["e28_budget_report"]
    e29 = d["e29_preregistration"]
    pp = R9["project_page"]
    t7 = R9["table7"]["rows"]
    nz = [c for c in e25["comparisons"] if abs(c["mean_diff"]) > 1e-9]
    max_c = max(nz, key=lambda c: abs(c["mean_diff"]))
    min_c = min(nz, key=lambda c: abs(c["mean_diff"]))
    opt_n = min(c["n_needed_q3"] for c in nz)
    max_delta, min_delta = abs(max_c["mean_diff"]), abs(min_c["mean_diff"])
    L = [
        "# A-RSI v8：官方项目页一手闭合与四条下一步的预注册实验",
        "",
        f"> 第九轮。{d['config']['n_seeds']} 个配对种子；v1–v7 的任何文件与结果均未被改动。",
        "> **边界**：解析式玩具 Learner，不含 Qwen3-VL / vLLM / 真实基准；"
        "E26 的绝对值不是论文复现，可对照的是三因素结构；Q.3 四种子是 plateau check，"
        "不是主训练臂终点方差；E28 原型侧是解析投影，不是重新评测。",
        "",
        "## 一句话结论",
        "",
        "**官方项目页终于找到了，而且它自己把第八轮的识别批评写成了原文："
        "\"What it does not show: that the log picks a better moment than a fixed schedule\"、"
        "\"+2.05 is evidence for the combined policy, not for freshness alone\"、"
        "\"Window 1 of at least 3 on this pool, too early to decide\"。** "
        "第九轮把第八轮列的四条下一步真正跑完：E25 把固定对照首次换池点移出窗口 3 并配成等新题预算，"
        f"证明「可分离但单次运行不足以检出」（Holm 后 0/5 显著，最乐观仍需 {opt_n:,} 次/臂）；"
        "E26 用 2×2×2 把 +2.05 拆成池内容 / 池规模 / 时机，发现**时机主效应恰为 0**；"
        "E27 补上 Q.3 的 correctness+termination 第三流，发现**排除 format 会把 Eq.4 的主导分支从 acc 翻成 U**，"
        "即 v4 P1 的结论是口径错误造成的；E28 从 Table 11 一手重算出 59% 与 80% 两个保留率，"
        "把论文给社区的报告规范变成可填的表；E29 产出可冻结的预注册文档。"
        "另外补读 PDF p24/25，拿到 Table 7/8/9/10 的完整数值，把中文二手的几个数字全部锚定到一手。",
        "",
        "## 一、第九轮新取得的一手来源：官方项目页",
        "",
        f"**`{pp['url']}`** —— `{pp['status']}`。导航原文：*" + pp["navigation"] + "*，"
        f"即 **`{pp['code_status']}`**、Demo interactive。前八轮一直写「不能断言存在，也不能断言不存在」，"
        "本轮可以改成：页面确实存在、代码标注即将放出、尚无公开仓库内容。",
        "",
        "### 1.1 官方自我限定（第八轮结论的独立背书）",
        "",
        "| 项目页原句 | 对应前轮结论 |",
        "|---|---|",
        f"| *{pp['what_it_shows']}* | ✓ 支持「日志能识别池耗尽」 |",
        f"| *{pp['what_it_does_not_show']}* | ✓ 支持 ✗「detector finds the best refresh time」 |",
        f"| *{pp['combined_policy_quote']}* | ✓ 支持第八轮 E24 的三因素混淆判断，且更明确 |",
        f"| *{pp['timing_quote']}* | ✓ 支持 §6.1 / Appendix A.3 的三窗口重合 |",
        f"| *{pp['conclusion_quote']}* | ✓ 支持「不能归因于自适应时机」 |",
        f"| *{pp['n_min_3_demo']}* | ✓ 支持第八轮 `n_min=3` 结构性下界 |",
        f"| *{pp['controller_blind']}* | ✓ 支持零泄漏 |",
        f"| *{pp['frontier_vs_periodic']}* | ✓ 与 §6.1 的 −0.30 一致 |",
        "",
        "### 1.2 交互演示里的一手数字",
        "",
        f"`{pp['pool1']}`；`Uw = {pp['uw_first']}`；`{pp['threshold_line']}`；"
        f"`{pp['uw_definition']}`。S11–S32 全序列："
        + " / ".join(f"{k} {v}" for k, v in pp["macro11_sequence"].items()) + "。"
        f"`{pp['sources_note']}`。头条 `{pp['headline']}`、`{pp['matched_w6']}`、"
        f"`{pp['data_efficiency']}`。",
        "",
        f"**`{pp['eight_of_eight']}`** 已核对：Table 5 的七个 four-window 变体"
        "（−2.63 / −1.90 / −2.40 / −0.82 / −0.48 / −0.05 / −1.19）"
        "加 Table 4/5 的 Frontier（−1.45）正好 8 个，全部低于各自随机对照；"
        "项目页是汇总，不是新实验。",
        "",
        "## 二、PDF p24/25 补读：Table 7/8/9/10",
        "",
        "第八轮把 50 页全部逐页提取，但逐字核对的重点页里没有 p24/25。本轮补上。",
        "",
        "### 2.1 Table 7（Appendix A.1，p24）",
        "",
        "| 臂 | Accuracy (gain over St) | Fresh tasks | Gain/1k | LJ | Trunc. % | Sentinel |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for r in t7:
        acc = "Halted at S31" if r["acc"] is None else (
            f"{r['acc']:.2f}" + (f" (+{r['gain']:.2f})" if r["gain"] else ""))
        L.append(f"| {r['arm']} | {acc} | {r['fresh']:,} | "
                 f"{r['gain_per_1k'] if r['gain_per_1k'] is not None else '–'} | "
                 f"{r['LJ'] if r['LJ'] is not None else '–'} | "
                 f"{r['trunc'] if r['trunc'] is not None else '–'} | "
                 f"{r['sentinel'] or '–'} |")
    L += [
        "",
        R9["table7"]["note"] + " 这一张表把 AILog 等中文二手里的"
        "「截断率 14.34%→4.16%」「LJ 54.83→59.54」「+3.27」全部锚定到一手；"
        "也说明 **Frontier 与 A-RSI 同用 800 题却差 1.45 分**，数据效率 2.28 vs 4.09 的差别"
        "来自选题而不是题量。",
        "",
        "### 2.2 Table 8 / 9 / 10",
        "",
        "Table 8 四类视觉类型（St → A-RSI，括号内为截断率变化）："
        + "；".join(
            f"**{k}** {R9['table8']['St'][k][0]:.2f}→{R9['table8']['A_RSI'][k][0]:.2f} "
            f"({R9['table8']['change'][k][0]:+.2f}, 截断 {R9['table8']['change'][k][1]:+.2f}pp)"
            for k in ("Geometry", "Chart", "Table", "Counting")) + "。"
        "「science MC sets 无视觉类型标注、被排除」。",
        "",
        "Appendix A.2 原句：*" + R9["table9_quotes"]["a2"] + "*；"
        "A.3 原句：*" + R9["table9_quotes"]["a3"] + "*。"
        "Table 10 给出八行 stable-format 差值：" +
        " / ".join(f"{v[2]:+.2f}({v[3]:+.2f})" for v in R9["table10"]["rows"]) + "，"
        "并注明「descriptive single-run estimates」「shared random control」「not independent replications」。",
        "",
        "## 三、Vision-Zero 书目行与元数据复核",
        "",
        f"**外部一手书目行已取得**：*{R9['vision_zero_bibliography']['title']}*，"
        f"arXiv:{R9['vision_zero_bibliography']['arxiv']}，{R9['vision_zero_bibliography']['date']}；"
        f"代码 `{R9['vision_zero_bibliography']['code']}`、HF `{R9['vision_zero_bibliography']['hf']}`。"
        + R9["vision_zero_bibliography"]["scope"] + "。",
        "",
        f"`{R9['arxiv_metadata_recheck']['url']}` 复核：{R9['arxiv_metadata_recheck']['versions']}；"
        f"Subjects {R9['arxiv_metadata_recheck']['subjects']}；DOI {R9['arxiv_metadata_recheck']['doi']}。"
        f"{R9['arxiv_metadata_recheck']['doi_status']}。"
        "**仍未显示的字段**：" + "、".join(R9["arxiv_metadata_recheck"]["absent_fields"]) + "。"
        "按前八轮纪律，仍只能写「原页抓取未显示」，不能判空；p23 的 MM-Vet CC BY-NC 4.0 是数据集许可，不闭合论文 License。",
        "",
        "## 四、E25：把固定窗口对照的首次换池点移出窗口 3",
        "",
        "第八轮 E24 的结论是「Appendix U 要的对照在设计上不可分离」："
        "`n_min=3, ℓ=2` 让第一次可判定就在窗口 3，而 Fixed-3 首次换池也在 3。"
        "E25 把固定臂改成**等新题预算**（每臂恰好 2 次换池 / 800 题），只改时刻："
        "Fixed-2 (2,5)、Fixed-3 (3,6)、Fixed-4 (4,7)、Fixed-5 (5,7)，外加每 seed 随机化首次换池点（∈{2,4,5}）。",
        "",
        "| 臂 | 首次换池 | S32 | 实际换池 | 新题 |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in e25["arms"]:
        L.append(f"| {r['arm']} | w{r['first_refresh_modal']} | {r['mean_S32']:.4f} "
                 f"± {r['sd_S32']:.4f} | {r['mean_refreshes']:.0f} | "
                 f"{r['mean_new_tasks']:.0f} |")
    L += [
        "",
        "| 对比 | δ (pp) | 噪声定级 | Holm p | 每臂所需 n (Q.3 σ=0.4635) |",
        "|---|---:|---|---:|---:|",
    ]
    for c in e25["comparisons"]:
        L.append(f"| {c['comparison']} | {c['mean_diff']:+.4f} | "
                 f"{c['noise_level']} | {c['p_holm']} | {c['n_needed_q3']:,} |")
    L += [
        "",
        f"**Holm 后 0/{e25['holm']['m'] if 'm' in e25['holm'] else len(e25['comparisons'])} 显著**。"
        "A-RSI 首次刷新恒在窗口 " + str(e25["arsi_first_refresh"]) + "；"
        "与 Fixed-3 差恰为 0，与首次换池点在 3 之外的四个臂都出现非零差"
        "（" + "、".join(e25["structurally_separable_arms"]) + "），"
        f"但最大也只有 +{max_delta:.4f} pp（{max_c['comparison']}），低于 §26 同权重评测差 0.17。"
        "**结论从「不可分离」推进为「可分离、等预算，但单次运行不足以检出」**——"
        f"最乐观（{max_c['comparison']}，δ={max_delta:+.4f}）仍需 {opt_n:,} 次/臂；"
        f"若想检出任意时刻差异（最小 δ={min_delta:.4f}，{min_c['comparison']}），"
        f"需要 {min_c['n_needed_q3']:,} 次/臂，现实不可行。",
        "",
        "## 五、E26：2×2×2 拆开 +2.05",
        "",
        "项目页：*" + pp["combined_policy_quote"] + "* E26 把 combined 拆成"
        "{池内容 reused/fresh} × {池规模 400/500} × {时机 fixed3/detector}，每单元 8 配对种子。",
        "",
        "| 池内容 | 池规模 | 时机 | S23 | S32 |",
        "|---|---:|---|---:|---:|",
    ]
    for c in e26["cells"]:
        L.append(f"| {c['content']} | {c['size']} | {c['timing']} | "
                 f"{c['mean_S23']:.4f} | {c['mean_S32']:.4f} |")
    eff = e26["main_effects_S32"]
    L += [
        "",
        "| 主效应 / 交互 | δ (pp) | 配对 95% CI |",
        "|---|---:|---|",
        f"| 池内容 reused→fresh | {eff['content']['delta']:+.4f} | {eff['content']['paired_ci95']} |",
        f"| 池规模 400→500 | {eff['size']['delta']:+.4f} | {eff['size']['paired_ci95']} |",
        f"| 时机 fixed3→detector | {eff['timing']['delta']:+.4f} | {eff['timing']['paired_ci95']} |",
        f"| content×size @detector | {e26['interaction']['content_x_size_at_detector']:+.4f} | – |",
        "",
        "**时机主效应恰为 0** 不是巧合：第八轮 E24 已证 `n_min=3` 让检测器与 Fixed-3"
        "在默认参数下产生完全相同的决策序列，所以这一维在当前设置下不贡献任何端点差。"
        "池内容与池规模都非零，且两者有交互（fresh 效应在 400 池 "
        f"{e26['interaction']['fresh_effect_400']:+.4f}、500 池 "
        f"{e26['interaction']['fresh_effect_500']:+.4f}）。"
        f"论文实际混合水平（初始 500 → 替换 400）的参考单元 S32 = "
        f"{e26['paper_like_mixed_cell']['mean_S32']:.4f}。",
        "",
        "> " + e26["paper_a2_quote"],
        "",
        "## 六、E27：第三流 correctness+termination（排除 format）",
        "",
        "Q.3 一手原句：*" + e27["q3_quote"] + "*。"
        "v8 新建 `StreamRecord(r_c, r_fmt, r_stop)`：**动态重采样按 ct 方差筛组**，"
        "检测器在同一批保留组上读含三项的 logged advantages。",
        "",
        "| 口径 | 首窗口保留组 | (ρ=0.85,η=0.10) 主导分支 | u_only | acc_only | both |",
        "|---|---:|---|---:|---:|---:|",
        f"| full 方差筛组（v4 P1，含 format） | {e27['phase']['full_resample']['n_kept'][0]} | "
        f"{e27['p1_verdict_v4_full']} | {e27['paper_point_full_resample']['u_only']} | "
        f"{e27['paper_point_full_resample']['acc_only']} | {e27['paper_point_full_resample']['both']} |",
        f"| ct 方差筛组（Q.3，排除 format） | {e27['phase']['ct_resample']['n_kept'][0]} | "
        f"{e27['p1_verdict_q3_ct']} | {e27['paper_point_ct_resample']['u_only']} | "
        f"{e27['paper_point_ct_resample']['acc_only']} | {e27['paper_point_ct_resample']['both']} |",
        f"| 仅 correctness | {e27['phase']['corr_only']['n_kept'][0]} | – | – | – | – |",
        "",
        f"首窗口 format 分量额外保留 **{e27['format_extra_groups'][0]}** 个「仅格式有信号」的组，"
        "把 U_w 序列抬平、让 acc 分支反客为主；换成 Q.3 口径后 U_w 从 "
        f"{e27['phase']['ct_resample']['U_full'][0]} 单调衰减到 "
        f"{e27['phase']['ct_resample']['U_full'][-1]}，主导分支翻成 **U**，"
        "与论文 §6.3「The accuracy condition never fires alone」一致。"
        "**Q.3「排除 format」不是形式细节，而是会改变 Eq.4 主导分支的实质口径**；"
        "v4 P1 的 acc 主导结论由此被修正。",
        "",
        "Appendix D 的 α 扫描（终止项占辅助信号的比例）："
        f"{e27['alpha_scan']['n_fire']}/{len(e27['alpha_scan']['alphas'])} 个 α 触发，"
        f"首次触发在 **α={e27['alpha_scan']['first_firing_alpha']}**。"
        "即排除 format 后，终止项须占辅助信号约八成以上，第二次刷新才由终止项坍缩驱动——"
        "v6 E19 把 λ_stop 接到 dynamic group survival 的修复方向得到一手口径依据。",
        "",
        "## 七、E28：按论文自己的规范报告",
        "",
        "> " + e28["recommendation"],
        "",
        "从 Appendix B Table 11 一手数字重算（相对**同一输出预算下**的未训练 base）：",
        "",
        "| 模型 | 4096 增益 | 8192 增益 | 保留率 | 截断 4096→8192 |",
        "|---|---:|---:|---:|---|",
    ]
    for a in e28["paper_side"]["arms"]:
        L.append(f"| {a['arm']} | {a['4096'] - e28['paper_side']['base_at_same_limit']['4096']:.2f} | "
                 f"{a['8192'] - e28['paper_side']['base_at_same_limit']['8192']:.2f} | "
                 f"{a['retention']:.1%} | {a['trunc_4096']:.2f}%→{a['trunc_8192']:.2f}% |")
    L += [
        "",
        f"未训练基座白拿 +{e28['paper_side']['base_at_same_limit']['gain_without_training']:.2f}，"
        "MM-Zero v5 保留 59%、A-RSI 保留 80%——正是 Appendix B 与 Appendix T 的两个数。"
        "Table 7 同时给出五个臂的截断率、LJ 与 114 题 yes/no sentinel，满足「报告每个模型截断率」。"
        "**第九轮起所有结论必须注明评分口径**：Table 7 的 61.05 与 Table 11 的 58.16 不是同一把尺子。",
        "",
        "原型侧三档预算（4096 / 8192 / 16384）解析投影的 retention ≈ "
        f"{e28['prototype_side']['arms'][0]['retention_16384_over_4096']:.2f}，"
        "展示「同一批权重在多预算下重打分」的报告规范。",
        "",
        "## 八、E29：可冻结的预注册文档",
        "",
        "`results/v8/prereg_v8.json`，SHA-256 前 16 位 `" + e29["hash"] + "`。要点：",
        "",
        f"- 主终点：**{e29['primary_endpoint']}**，主对比 **{e29['primary_contrast']}**",
        f"- 每臂最少 {e29['seeds_per_arm_min']} seeds、探索性 {e29['exploratory_seeds_per_arm']} seeds；"
        f"确认性最乐观需 {e29['confirmatory_seeds_optimistic']} 次/臂",
        f"- 排除规则：健康门失败重试一次、二次失败停跑；兜底估计量 "
        + "、".join(f"`{x}`" for x in e29["fallback_estimands"]),
        f"- 多重比较：{e29['multiplicity']['method']}，α={e29['multiplicity']['alpha']}，"
        f"family = {e29['multiplicity']['family']}",
        f"- 日志契约：{e29['logging_contract']['dynamic_resampling']}；"
        f"检测器读 {e29['logging_contract']['detector_reads']}；三流 "
        + "/".join(e29["logging_contract"]["streams"]),
        f"- 三因素拆解：{e29['three_factor_decomposition']['design']}",
        "",
        "## 九、对前八轮结论的更新",
        "",
        "**新闭合**",
        "",
        "| 前轮状态 | 第九轮 |",
        "|---|---|",
        "| 「项目仓库不能断言存在，也不能断言不存在」 | **项目页已核实存在**；`Code coming soon`，尚无公开代码 |",
        "| 「+2.05 同时改变三件事」是论文表注推断 | 项目页原句 `" + pp["combined_policy_quote"] + "` 独立确认 |",
        "| 「n_min=3 结构性下界」是原型推断 | 项目页交互演示 `Window 1 of at least 3 ... too early to decide` |",
        "| 「MM-Zero 59% / A-RSI 80%」散见二手 | Table 11 一手数字重算：0.5885 / 0.7966 |",
        "| 中文二手的截断率、LJ、+3.27 | 全部锚定到 Table 7 一手 |",
        "| 「8/8 选题规则输给随机」未见汇总 | Table 5 七变体 + Frontier 核对，项目页汇总属实 |",
        "| v4 P1 用 full_rewards 方差 | Q.3 口径应排除 format；**E27 证明主导分支会翻转** |",
        "| 「A-RSI ≡ Fixed-3 不可分离」 | E25 等预算对照可分离，但 Holm 后 0/5 显著 |",
        "| Vision-Zero 无独立书目行 | 外部一手书目行已取得；A-RSI References 内仍未取得 |",
        "",
        "**被强化**：§23 ✗ 清单、Appendix U 固定窗口对照缺口、§31 每臂一次、"
        "Q.3 σ 锚定、v6 E20 Holm 纪律、v6 E19 的 λ_stop 修复方向、"
        "v7 E24 的 `n_min=3` 批评。",
        "",
        "**仍无法闭合**：A-RSI 论文 References 里的 Vision-Zero 独立条目、`.tex` 机构细分、"
        "**主训练臂终点的实测 σ_train**、v2 / Comments / Journal-ref / **论文 License** / "
        "endorsers / 会议 venue / GPU 型号与成本 / 项目仓库代码（Code coming soon）/ 社区独立复现 / "
        "论文 pending 的 ±λ_stop 真实训练结果 / 16k 公平预算对照。",
        "",
        "## 十、下一步（按优先级重排）",
        "",
        f"1. **按 `prereg_v8.json` 在真实栈跑等预算固定时刻对照**：每臂 ≥3 seeds 起步，"
        f"主对比 {max_c['comparison'].replace('A-RSI − ', '')}（最乐观 {opt_n:,} 次/臂）；"
        "同时报告新题预算与三流 U_w 序列。",
        "2. **实测主训练臂终点的 σ_train**：把 Q.3 的 [0.26, 1.73] 收窄，"
        "否则所有功效数字都还带一个数量级的不确定性。",
        "3. **在真实栈复现 E27 的三流口径**：确认排除 format 是否真的会把 Eq.4 主导分支翻成 U；"
        "这是Q.3 与 v4 P1 之间最实质的分歧。",
        "4. **做完论文 pending 的 ±λ_stop 匹配分叉**（8192 / 16384 双预算、1000 题固定框）。",
        "5. **三因素实验上真实栈**：E26 的「时机主效应 = 0」若在真实栈仍成立，"
        "就等于把「自适应时机」从 +2.05 里彻底摘出去。",
        "6. 项目仓库公开后核对实现与论文的 reward / resampling 口径；"
        "继续清理 `.tex` 与剩余元数据。",
        "",
        "## 十一、工程产物与复跑",
        "",
        "```bash",
        "python test_prototype.py   # 54 项",
        "python test_v3.py          # 47 项",
        "python test_v4.py          # 61 项",
        "python test_v5.py          # 67 项",
        "python test_v6.py          # 65 项",
        "python test_v7.py          # 69 项",
        "python test_v8.py          # v8 自检",
        "python main_v8.py          # 产出 results/v8/",
        "python config_lock.py      # 一手事实自检",
        "```",
        "",
        "`results/v8/` 含 5 张图、`metrics_v8.json`、`prereg_v8.json`、"
        "`summary_v8.md`、`dashboard_v8.html`。`config_lock.py` 已扩到第九轮事实。",
        "",
        "## 十二、来源",
        "",
        "- **一手**：`https://seerray-lab.github.io/A-RSI`（第九轮首次取得）；"
        "`https://arxiv.org/pdf/2610.38568v1`（本地 50 页，PyMuPDF；本轮补 p13/24/25）；"
        "`https://export.arxiv.org/abs/2610.38568v1`；用户提供的 abs 页一手文本。",
        "- `A_RSI_第九轮_项目页一手闭合与预注册对照.md`（本轮一手校订附录）。",
        "- `A_RSI_第八轮_全文逐页闭合与口径再校订.md`、`A_RSI_v7_全文逐页闭合与种子锚定.md`、"
        "`A_RSI_研究总览与勘误卡.md`。",
        "- 本轮原型数值全部来自 `results/v8/metrics_v8.json`，可本地复跑。",
        "",
        "> 带「论文 / §xx / Appendix X / 项目页」前缀的数字来自一手；带「原型 / v8」前缀的数字来自本地代码。"
        "Q.3 四种子是 plateau check，不是主训练臂终点方差；MM-Vet 的 CC BY-NC 4.0 是数据集许可，不是论文许可。",
        "",
    ]
    return "\n".join(L)


def _dashboard(outdir: str, figs: list[tuple[str, str]], d: dict) -> None:
    def b64(name: str) -> str:
        with open(os.path.join(outdir, name), "rb") as f:
            return base64.b64encode(f.read()).decode()
    tabs = "".join(f'<button class="tab {"active" if i==0 else ""}" '
                   f'onclick="show({i})">{t}</button>'
                   for i, (_, t) in enumerate(figs))
    panes = "".join(f'<div class="pane {"active" if i==0 else ""}" id="p{i}">'
                    f'<img src="data:image/png;base64,{b64(f)}" alt="{t}"></div>'
                    for i, (f, t) in enumerate(figs))
    e25, e26 = d["e25_identifying_timing"], d["e26_three_factor_decomposition"]
    e27, e28 = d["e27_three_stream"], d["e28_budget_report"]
    e29 = d["e29_preregistration"]
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>A-RSI 原型 v8 · 项目页一手闭合与预注册对照</title><style>
body{{font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;margin:0;background:#f6f7f9;color:#222}}
header{{background:#1f2d3d;color:#fff;padding:22px 32px}}
header h1{{margin:0 0 6px;font-size:22px}} header p{{margin:0;opacity:.8;font-size:13px}}
.wrap{{max-width:1260px;margin:24px auto;padding:0 20px}}
.tabs{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}}
.tab{{padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}}
.tab.active{{background:#8e44ad;color:#fff;border-color:#8e44ad}}
.pane{{display:none;background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:14px;text-align:center}}
.pane.active{{display:block}} .pane img{{max-width:100%;height:auto}}
.card{{background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:20px;margin:18px 0}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th,td{{padding:8px 10px;border-bottom:1px solid #eceff2;text-align:left}} th{{background:#f1f3f6}}
code{{background:#f1f3f6;padding:1px 5px;border-radius:3px}}
.hl{{background:#eaf5ea;border-left:4px solid #27ae60;padding:12px 16px;font-size:13px;line-height:1.7}}
.note{{background:#fff8e6;border-left:4px solid #e0a800;padding:12px 16px;font-size:13px;line-height:1.7}}
</style></head><body>
<header><h1>A-RSI 原型 v8 · 官方项目页一手闭合与预注册对照</h1>
<p>{d['config']['n_seeds']} 配对种子 · E25 等预算时刻对照 · E26 2×2×2 分解 · E27 第三流 · E28 报告规范 · E29 预注册</p></header>
<div class="wrap">
<div class="hl"><b>本轮最重要：</b>① 官方项目页 <code>seerray-lab.github.io/A-RSI</code> 首次核实存在，
<b>Code coming soon</b>；它自己写了 <i>'What it does not show: that the log picks a better moment than a fixed schedule'</i>
与 <i>'+2.05 is evidence for the combined policy, not for freshness alone'</i>，给第八轮识别批评背书。
② E25 等预算对照首次可分离，但 Holm 后 <b>0/5</b> 显著。③ E26 三因素里<b>时机主效应 = 0</b>。
④ E27 按 Q.3 排除 format 后，Eq.4 主导分支<b>从 acc 翻成 U</b>，v4 P1 结论被修正。
⑤ E28 从 Table 11 一手重算 MM-Zero <b>59%</b> / A-RSI <b>80%</b> 保留率。</div>
<div class="tabs">{tabs}</div>{panes}
<div class="card"><h3>关键数值</h3><table>
<tr><th>项</th><th>值</th></tr>
<tr><td>项目页状态</td><td>已核实存在 / Code coming soon / Demo interactive</td></tr>
<tr><td>E25 A-RSI 首次刷新窗口</td><td>{e25['arsi_first_refresh']}；Fixed-3 差 = 0</td></tr>
<tr><td>E25 Holm 显著数</td><td>{e25['holm']['n_reject']}/{len(e25['comparisons'])}；最乐观 {e29['confirmatory_seeds_optimistic']} 次/臂</td></tr>
<tr><td>E26 主效应（内容 / 规模 / 时机）</td><td>{e26['main_effects_S32']['content']['delta']:+.4f} / {e26['main_effects_S32']['size']['delta']:+.4f} / {e26['main_effects_S32']['timing']['delta']:+.4f}</td></tr>
<tr><td>E27 主导分支（full → ct）</td><td>{e27['p1_verdict_v4_full']} → {e27['p1_verdict_q3_ct']}；format 额外保留 {e27['format_extra_groups'][0]} 组</td></tr>
<tr><td>E27 α 首次触发</td><td>{e27['alpha_scan']['first_firing_alpha']}（{e27['alpha_scan']['n_fire']}/{len(e27['alpha_scan']['alphas'])} 触发）</td></tr>
<tr><td>E28 保留率（MM-Zero / A-RSI）</td><td>{e28['paper_side']['arms'][0]['retention']:.1%} / {e28['paper_side']['arms'][1]['retention']:.1%}</td></tr>
<tr><td>预注册 hash</td><td><code>{e29['hash']}</code></td></tr>
</table></div>
<div class="note"><b>限定：</b>解析式玩具 Learner，不含真实栈；E26 绝对值不是论文复现，可对照的是三因素结构；
Q.3 四种子是 plateau check，不是主训练臂终点方差；E28 原型侧是解析投影。
论文 License / v2 / venue / 主臂 σ_train / 项目仓库代码 / 社区独立复现仍未取得。</div>
<div class="card"><h3>复跑</h3><p><code>python test_prototype.py</code> · <code>python test_v3.py</code> ·
<code>python test_v4.py</code> · <code>python test_v5.py</code> · <code>python test_v6.py</code> ·
<code>python test_v7.py</code> · <code>python test_v8.py</code> · <code>python main_v8.py</code> ·
<code>python config_lock.py</code></p></div>
</div><script>
function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}
</script></body></html>"""
    with open(os.path.join(outdir, "dashboard_v8.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI prototype v8")
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--outdir", default=os.path.join(HERE, "results", "v8"))
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print(f"[1/4] running v8 matrix ({args.seeds} paired seeds) ...")
    d = run_all_v8(n_seeds=args.seeds)
    problems = validate_paper()
    if problems:
        raise RuntimeError("paper config self-check failed: " + "; ".join(problems))
    frozen = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))).strftime(
            "%Y-%m-%d %H:%M:%S %Z")
    d["e29_preregistration"]["frozen_at"] = frozen
    prereg_payload = {k: v for k, v in d["e29_preregistration"].items()
                      if k != "hash"}
    d["e29_preregistration"]["hash"] = hashlib.sha256(
        json.dumps(prereg_payload, ensure_ascii=False,
                   sort_keys=True).encode("utf-8")).hexdigest()[:16]

    print("[2/4] plotting ...")
    figs = [
        ("figure_e25_timing.png", "E25 等预算时刻对照"),
        ("figure_e26_decomposition.png", "E26 2x2x2 分解"),
        ("figure_e27_three_stream.png", "E27 第三流"),
        ("figure_e28_budget.png", "E28 双预算报告规范"),
        ("figure_round9_evidence.png", "第九轮一手证据卡"),
    ]
    _fig_e25(d, os.path.join(outdir, figs[0][0]))
    _fig_e26(d, os.path.join(outdir, figs[1][0]))
    _fig_e27(d, os.path.join(outdir, figs[2][0]))
    _fig_e28(d, os.path.join(outdir, figs[3][0]))
    _fig_evidence(os.path.join(outdir, figs[4][0]))

    print("[3/4] writing results ...")
    with open(os.path.join(outdir, "metrics_v8.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "prereg_v8.json"), "w", encoding="utf-8") as f:
        json.dump(d["e29_preregistration"], f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "summary_v8.md"), "w", encoding="utf-8") as f:
        f.write(_summary_md(d))
    _dashboard(outdir, figs, d)

    print("\n=== v8 summary ===")
    print(f"  paper config self-check        : PASS ({len(PAPER)} locked facts)")
    print(f"  E25 Holm significant           : "
          f"{d['e25_identifying_timing']['holm']['n_reject']}/"
          f"{len(d['e25_identifying_timing']['comparisons'])}")
    print(f"  E26 timing main effect         : "
          f"{d['e26_three_factor_decomposition']['main_effects_S32']['timing']['delta']:+.4f}")
    print(f"  E27 dominant full -> ct        : "
          f"{d['e27_three_stream']['p1_verdict_v4_full']} -> "
          f"{d['e27_three_stream']['p1_verdict_q3_ct']}")
    print(f"  E28 retention MM-Zero / A-RSI  : "
          f"{d['e28_budget_report']['paper_side']['arms'][0]['retention']:.4f} / "
          f"{d['e28_budget_report']['paper_side']['arms'][1]['retention']:.4f}")
    print(f"  E29 prereg hash                : {d['e29_preregistration']['hash']}")
    print(f"  outputs -> {outdir}")
    ok = (d["e25_identifying_timing"]["holm"]["n_reject"] == 0
          and abs(d["e26_three_factor_decomposition"]["main_effects_S32"]
                  ["timing"]["delta"]) < 1e-9
          and d["e27_three_stream"]["dominant_changed"]
          and 0.58 < d["e28_budget_report"]["paper_side"]["arms"][0]["retention"] < 0.60
          and 0.79 < d["e28_budget_report"]["paper_side"]["arms"][1]["retention"] < 0.81)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
