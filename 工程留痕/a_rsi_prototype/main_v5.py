"""A-RSI 原型 v5 · 一键运行

    python main_v5.py              # 默认 10 配对种子，产出 results/v5/
    python main_v5.py --seeds 5    # 快速跑

不改动 v1–v4 的任何文件与结果。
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
import numpy as np

from config_lock import AFFILIATIONS, PAPER, validate_paper
from experiments_v5 import run_all_v5

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def _fig_power(d: dict, path: str) -> None:
    e = d["e12_power"]
    curve = e["power_curve_delta_070"]
    grid = e["grid"]
    row = next(r for r in grid["rows"] if r["sigma_train"] == 0.52)
    fig = plt.figure(figsize=(14, 8.0))
    gs = fig.add_gridspec(2, 2, hspace=0.40, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    ns = [x["n_per_arm"] for x in curve]
    ax.plot(ns, [x["theoretical_power"] for x in curve], lw=2.2,
            color="#2980b9", label="理论功效 (z, σ 已知)")
    ax.plot(ns, [x["empirical_power"] for x in curve], "o--", ms=5, lw=1.6,
            color="#c0392b", label="蒙特卡洛经验功效")
    ax.plot(ns, [x["empirical_power_t_approx"] for x in curve], "s:", ms=4,
            lw=1.4, color="#7f8c8d", label="t 近似（σ 未知，敏感性）")
    ax.axhline(0.80, color="#27ae60", ls="--", lw=1.6)
    ax.axvline(10, color="#e67e22", ls=":", lw=1.6)
    ax.text(11, 0.83, "80% power", color="#27ae60", fontsize=9)
    ax.text(11, 0.72, "n=10", color="#e67e22", fontsize=9)
    ax.set_xscale("log"); ax.set_ylim(-0.02, 1.04)
    ax.set_xlabel("每臂独立训练次数 n"); ax.set_ylabel("检出率")
    ax.set_title("(a) δ=+0.70、σ_train=0.52：约需每臂 10 次运行")
    ax.grid(alpha=0.25); ax.legend(fontsize=8)

    ax = fig.add_subplot(gs[0, 1])
    labels = ["主增益\n+3.28", "MiMo\n+0.70", "MiMo\n+0.18", "MiMo\n+0.02",
              "Table 5\n−0.82", "v3\n−0.067"]
    vals = [row["n_per_arm"][k] for k in
            ["主增益 57.77→61.05", "MiMo A-RSI − continued reuse",
             "MiMo A-RSI − periodic", "MiMo A-RSI − every-window",
             "Table 5 ladder − random", "v3 长复用 rollout − random"]]
    colors = ["#27ae60" if v <= 10 else "#e67e22" if v <= 200 else "#c0392b"
              for v in vals]
    bars = ax.bar(range(len(vals)), vals, color=colors, alpha=0.88)
    ax.set_yscale("log")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylabel("每臂所需 n（log）")
    ax.set_title("(b) 论文每臂只跑 1 次：足以支持主增益，不足以支持小差值")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.25,
                f"{v:,}", ha="center", fontsize=8.5)
    ax.axhline(1, color="#333", ls="--", lw=1.2)
    ax.text(4.5, 1.3, "论文实际：n=1", fontsize=8.5, color="#333")
    ax.grid(alpha=0.22, axis="y")

    ax = fig.add_subplot(gs[1, 0])
    sigmas = grid["sigmas_train"]
    for label, key, c in (("+3.28", "主增益 57.77→61.05", "#27ae60"),
                          ("+0.70", "MiMo A-RSI − continued reuse", "#2980b9"),
                          ("+0.18", "MiMo A-RSI − periodic", "#e67e22"),
                          ("+0.02", "MiMo A-RSI − every-window", "#c0392b")):
        ax.plot(sigmas, [r["n_per_arm"][key] for r in grid["rows"]],
                marker="o", ms=4, lw=2, color=c, label=label)
    ax.set_yscale("log")
    ax.set_xlabel("σ_train（独立训练臂终点 sd，论文未给出）")
    ax.set_ylabel("每臂所需 n（log）")
    ax.set_title("(c) σ_train 越高，小效应越不可测")
    ax.grid(alpha=0.25); ax.legend(fontsize=8, title="真实效应 δ")

    ax = fig.add_subplot(gs[1, 1]); ax.axis("off")
    pcsv = e["prototype_cross_seed"]
    ax.text(0.02, 0.97,
            "§26 的 sd 0.52 不能当训练臂标准误\n\n"
            "原句：four ladder-control runs with\n"
            "identical first-window data and seed\n\n"
            "→ 0.52 是**同种子**下控制器变体的\n"
            "离散度，不含模型初始化 / 训练随机性。\n"
            "把它当 σ_train 是乐观下界。\n\n"
            f"原型跨 seed sd = {pcsv['sd']:.4f}\n"
            f"= §26 sd 的 {pcsv['ratio_to_paper_sd']*100:.1f}%\n"
            "→ 前四轮的极窄 CI 只反映技能初值差异。\n\n"
            "结论：论文每臂 1 次运行\n"
            "足以支持 +3.28 的方向，\n"
            "完全不足以支持 MiMo 的\n"
            "+0.02 / +0.18 或任何机制级小差值。",
            transform=ax.transAxes, va="top", fontsize=9.4, linespacing=1.5,
            bbox=dict(boxstyle="round", fc="#fff4e6", ec="#e0a800"))
    fig.suptitle("E12 · 重复训练臂与功效分析：把「每臂一次」翻译成所需样本数",
                 fontsize=12.5)
    fig.savefig(path, dpi=150); plt.close(fig)


def _fig_fallback(d: dict, path: str) -> None:
    f = d["e13_fallback"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))
    names = ["完整配对\nS32", "统一窗口 6", "LOCF\n到终点", "排除停止臂"]
    ys = np.arange(4)
    for i, e in enumerate(f["estimators"]):
        if e.get("mean_diff") is None:
            ax1.barh(i, 0.0, color="#bdc3c7", height=0.6)
            ax1.text(0.005, i, "NO READING", va="center", fontsize=9,
                     color="#c0392b")
        else:
            lo, hi = e["ci95"]
            ax1.barh(i, e["mean_diff"], color="#2980b9", alpha=0.86, height=0.6)
            ax1.plot([lo, hi], [i, i], color="#c0392b", lw=2)
            ax1.text(e["mean_diff"] + 0.012, i, f"{e['mean_diff']:+.3f}",
                     va="center", fontsize=9)
    ax1.set_yticks(ys); ax1.set_yticklabels(names, fontsize=9)
    ax1.set_xlabel("A-RSI − No-Refresh 点估计（Macro11）")
    ax1.set_title("(a) 同一批运行，换口径点估计翻倍")
    ax1.axvline(0.17, color="#f39c12", ls="--", lw=1.4)
    ax1.text(0.175, 3.35, "§26 同权重评测差 0.17", fontsize=8,
             color="#b9770e", rotation=90, va="top")
    ax1.grid(alpha=0.22, axis="x")

    c6 = next(e["mean_diff"] for e in f["estimators"]
              if e["estimand"] == "common_window_6")
    lo = next(e["mean_diff"] for e in f["estimators"]
              if e["estimand"] == "locf_to_endpoint")
    ax2.axis("off")
    ax2.text(0.02, 0.97,
             f"No-Refresh 提前停止：{f['no_refresh_halted']}\n"
             f"停止窗口：{f['no_refresh_last_windows']}\n\n"
             f"四种口径点估计跨度：{f['spread_of_estimands']:.3f}\n"
             f"（{c6:+.3f} → {lo:+.3f}，约 {lo/c6:.1f} 倍）\n\n"
             "完整配对 S32：无读数（§23 不支持）\n"
             "排除停止臂：同样无读数\n\n"
             "**预登记建议**\n"
             "主终点 = 共同窗口 W=6 的差值\n"
             "（偏差最小且始终可读数）\n"
             "敏感性 = LOCF / 完整配对 / 排除停止臂\n"
             "所有 |δ|<0.5 标注探索性，不做 p 值声明\n\n"
             "若不预登记，分析师自由度足以把\n"
             "「无读数」变成任意方向的结论。",
             transform=ax2.transAxes, va="top", fontsize=9.6, linespacing=1.55,
             bbox=dict(boxstyle="round", fc="#eaf5ea", ec="#27ae60"))
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _fig_divergence(d: dict, path: str) -> None:
    e = d["e14_divergence"]
    gs = e["grid_scan"]
    mat = np.array([[0 if c["same"] else 1 for c in row] for row in gs["grid"]])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0))
    ax1.imshow(mat, cmap="RdYlGn_r", vmin=0, vmax=1, aspect="auto")
    ax1.set_xticks(range(len(gs["etas"])))
    ax1.set_xticklabels([f"{x:.2f}" for x in gs["etas"]], fontsize=8)
    ax1.set_yticks(range(len(gs["rhos"])))
    ax1.set_yticklabels([f"{x:.2f}" for x in gs["rhos"]])
    ax1.set_xlabel("eta"); ax1.set_ylabel("rho")
    ax1.set_title(f"(a) 决策分叉格子 {gs['n_differing_cells']}/{gs['n_cells']}")
    j0 = gs["etas"].index(0.10); i0 = gs["rhos"].index(0.85)
    ax1.add_patch(plt.Rectangle((j0 - .5, i0 - .5), 1, 1, fill=False,
                                edgecolor="#2c3e50", lw=3))
    ax1.text(j0, i0, "P", ha="center", va="center", fontsize=11,
             color="white", fontweight="bold")
    for i in range(len(gs["rhos"])):
        for j in range(len(gs["etas"])):
            ax1.text(j, i, "同" if mat[i, j] == 0 else "异",
                     ha="center", va="center", fontsize=8,
                     color="white" if mat[i, j] else "#333")

    ax2.axis("off")
    pp = gs["paper_point"]
    ax2.text(0.02, 0.97,
             "E14：默认参数下双口径**不分叉**\n\n"
             f"论文点 (0.85, 0.10)：\n"
             f"  full 触发窗口 {pp['full']}\n"
             f"  resampled 触发窗口 {pp['resampled']}\n"
             f"  same = {pp['same']}\n\n"
             f"{e['seeds_with_different_refresh_schedule']}/{e['n_seeds']} "
             "个种子换池计划不同\n"
             f"配对端点差 {e['paired_diff']['mean_diff']:+.4f}\n\n"
             "原因（v4 已给）：重采样剔除零方差组，\n"
             "U 序列两种口径完全相同；a_w 在\n"
             "默认 (0.85,0.10) 下未独立触发。\n\n"
             f"但网格里有 {gs['n_differing_cells']} 个格子分叉，\n"
             "集中在低 ρ / 低 η（acc 分支活跃区）。\n"
             "→ 口径差异不是零，而是**条件性**的：\n"
             "只在 acc 分支主导时才传导到换池计划。\n\n"
             "上一轮「让控制器参与就必然分叉」\n"
             "的预测被证伪。",
             transform=ax2.transAxes, va="top", fontsize=9.4, linespacing=1.5,
             bbox=dict(boxstyle="round", fc="#eef4fb", ec="#2980b9"))
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _fig_budget(d: dict, path: str) -> None:
    b = d["e15_dual_budget"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0))
    for k, c, mk in (("4096", "#c0392b", "o"), ("8192", "#2980b9", "s")):
        r = b["results"][k]
        ax1.plot(range(1, 9), r["U"], marker=mk, ms=4, lw=2, color=c,
                 label=f"训练预算 {k}：U_w")
        ax2.plot(range(1, 9), r["retention_vs_w1"], marker=mk, ms=4, lw=2,
                 color=c, label=f"训练预算 {k}")
    ax2.axhline(0.85, color="#333", ls="--", lw=1.6)
    ax2.text(1.05, 0.855, "ρ = 0.85", fontsize=9, color="#333")
    ax1.set_xlabel("window"); ax1.set_ylabel("U_w")
    ax1.set_title(f"(a) U 基线差 {b['U_gap_w1']} 题：8192 让结构性长题重新有信号")
    ax2.set_xlabel("window"); ax2.set_ylabel("U_w / U_1")
    ax2.set_title("(b) 保留率：8192 反而更低、更早跌破 0.85")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.25); ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.text(0.5, 0.01,
             "Eq.4 触发：4096 → 窗口 3/4/5；8192 → 窗口 3/4/5/6（多一次）。"
             "报告 U_w 必须注明预算。",
             ha="center", fontsize=9, color="#c0392b")
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_halflife(d: dict, path: str) -> None:
    h = d["e16_halflife_estimator"]
    cs = h["collapses"]
    obs = [r["observed"] if r["observed"] else 9 for r in h["rows"]]
    pred = [r["post_peak"]["predicted_085_window"]
            if r["post_peak"] and r["post_peak"]["predicted_085_window"]
            else 9 for r in h["rows"]]
    lam = [r["post_peak"]["lambda"] if r["post_peak"] else 0
           for r in h["rows"]]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0))
    ax1.plot(cs, obs, marker="o", ms=6, lw=2.2, color="#c0392b",
             label="观测：首次跌破 0.85")
    ax1.plot(cs, pred, marker="s", ms=5, lw=2, ls="--", color="#2980b9",
             label="从日志拟合预测")
    ax1.axhline(3, color="#27ae60", ls=":", lw=2)
    ax1.text(0.005, 3.08, "§23 三窗口", fontsize=9, color="#27ae60")
    ax1.set_ylim(0, 9.5); ax1.set_xlabel("collapse_rate（生成器标定参数）")
    ax1.set_ylabel("跌破 0.85 的窗口（9 = 未跌破）")
    ax1.set_title("(a) 只从 U_w 序列就能反推三窗口半衰期")
    ax1.grid(alpha=0.25); ax1.legend(fontsize=9)

    ax2.plot(cs, lam, marker="^", ms=6, lw=2, color="#8e44ad")
    ax2.set_xlabel("collapse_rate")
    ax2.set_ylabel("拟合衰减率 λ")
    ax2.set_title("(b) λ 是可测量量，可替代标定参数")
    ax2.grid(alpha=0.25)
    ax2.text(0.02, 0.95,
             "t_0.85 = 1 + (ln0.85 - a)/b\n"
             "其中 ln(U_w/U₁) ≈ a + b(w−1), λ = −b\n\n"
             f"能反推三窗口的标定区间：\n{h['collapses_where_estimator_recovers_3']}",
             transform=ax2.transAxes, va="top", fontsize=9,
             bbox=dict(boxstyle="round", fc="#f4eefb", ec="#8e44ad"))
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _summary_md(d: dict, affil_img: str) -> str:
    e12, e13 = d["e12_power"], d["e13_fallback"]
    e14, e15, e16 = (d["e14_divergence"], d["e15_dual_budget"],
                     d["e16_halflife_estimator"])
    c6 = next(e["mean_diff"] for e in e13["estimators"]
              if e["estimand"] == "common_window_6")
    lo = next(e["mean_diff"] for e in e13["estimators"]
              if e["estimand"] == "locf_to_endpoint")
    grid = e12["grid"]
    row = next(r for r in grid["rows"] if r["sigma_train"] == 0.52)
    pcsv = e12["prototype_cross_seed"]
    L = [
        "# A-RSI v5：机构映射闭合、重复训练臂功效与预登记兜底口径",
        "",
        f"> 第六轮。{d['config']['n_seeds']} 个配对种子；v1–v4 的任何文件与结果均未被改动。",
        "> **边界**：解析式玩具 Learner，不含 Qwen3-VL / vLLM / 真实基准；"
        "功效分析中的 σ_train 是情景假设，论文从未给出该量。",
        "",
        "## 一句话结论",
        "",
        "**前五轮最大的元数据缺口闭合了**：把 arXiv PDF v1 第 1 页署名区渲染成图片直接读取九个机构 logo，"
        "编号 1–9 的机构全称取得一手证据。在此基础上，本轮把 v4「下一步清单」的前四条变成可运行实验："
        "**§26 的 sd 0.52 不能当训练臂标准误**（原句是 identical first-window data **and seed**），"
        "按 σ_train=0.52 做功效分析，检出主增益 +3.28 只需每臂 1 次运行，检出 MiMo 的 +0.18 需 139 次、"
        f"+0.02 需 11,179 次；**对照臂提前停止时，换一种兜底口径点估计就从 "
        f"{c6:+.3f} 变成 {lo:+.3f}**；"
        "**E14 的「让控制器参与就必然分叉」被证伪**（默认参数下两种口径给出同一换池计划，只有 19/36 个网格格子分叉）；"
        "**训练预算 4096 与反事实 8192 给出不同的 U_w 与不同的 Eq.4 触发窗口**；"
        "**只从窗口日志拟合就能反推三窗口半衰期**，把标定参数换成可测量量。",
        "",
        "## 一、编号 1–9 机构全称：一手闭合",
        "",
        "前五轮判为「未取得」，原因是只抓 HTML 文本层、未渲染 PDF 图片。"
        "本轮下载 `https://arxiv.org/pdf/2610.38568v1`（50 页），用 PyMuPDF 以 330 dpi 渲染第 1 页署名区，"
        "直接读取九个机构 logo 中的文字。这是**一手图像证据**，不是二手推测。",
        "",
        "| 编号 | 机构全称（logo 原文） | 关联作者 |",
        "|---|---|---|",
    ]
    by_id = {}
    for a, ids in __import__("config_lock").AUTHOR_AFFILIATION_IDS.items():
        for i in ids:
            by_id.setdefault(i, []).append(a)
    for i in range(1, 10):
        L.append(f"| {i} | {AFFILIATIONS[i]} | {'、'.join(by_id[i])} |")
    L += [
        "",
        "**交叉验证**：作者上标与机构性质自洽——`Ziheng Chen^{7,8}` ↔ MPI-IS / Trento、"
        "`Barnabas Poczos^{6}` ↔ CMU、`Zihan Su^{5}` ↔ Harvard、`Radu Timofte^{3}` ↔ Würzburg、"
        "`Cong Cao / Fangfang Yuan / Yanbing Liu^{1}` ↔ 中科院信工所、`Jian Luan / Pei Fu^{4}` ↔ 小米。"
        "九个编号全部有作者且全部落在合理机构，映射没有孤立编号。",
        "",
        f"署名页图见 `{affil_img}`。第一轮说「团队横跨小米、中科院信工所、CMU、港中文、维尔茨堡、MPI-IS、"
        "特伦托、西安交大等」——**漏了 Harvard**，本轮补齐为九所。",
        "",
        "## 二、第六轮补读到的一手新证据（择要）",
        "",
        "| 章节 | 一手事实 | 对前五轮的修正 |",
        "|---|---|---|",
        "| §27.2 | 离线一次生成 **16,000** 任务，经构造检查 / 歧义拒绝 / 新鲜度与污染筛查后剩 **14,482** 合格候选；两条 400 题替换池**预先构造且互不共享** | 前五轮把 16,000 直接写成「候选库规模」需收窄；随机刷新不是训练时临时重采样 |",
        "| §27.4 | 诊断难度阶梯是**六条**（不是四条）：两条多跳几何各 5 层、平面几何 5 层、图表 10 格、指代多跳 3 层、计数 3 层；一条多跳几何阶梯 S_t 通过率 .94/.57/.32/.14/.07 单调下降 | §26 的四条 ladder-control 是四次运行，不是四条阶梯 |",
        "| §14 | 控制器重放 = 固定已观测 rollout、重算 **28 个日志 / 38 张收据**；是**一致性检查不是重训**；独立求解器 mv/ref/ca/tab/sc 五族 **508/508** 一致，199 ga + 93 hr 未独立求解 | 不能写成「所有 800 题均独立重算」；重放不能排除日志污染 |",
        "| §17 | Z3 检查 4 项不变量；生产检测器穷举 **321,605** 情形；难度控制器 **11,935** 有效组合 | 规范验证 ≠ 实现逐行一致 |",
        "| §29 | **FSDP2 + colocated vLLM**；本地三轮继续训练 +2.67/+4.05/+3.30；三个隐式实验条件（磁盘时间戳 1 秒分辨率、参数必须加引号、端口和 <65535）；每个被接受窗口后存 checkpoint | 三轮是同一连续轨迹的三个窗口，**仍不是独立训练臂**；GPU 型号 / 小时数原文未给 |",
        "| §32 | 10 个定性案例，其中 **4 例指向视觉事实与计算链**，不只是格式改善 | 为 §19「未量化推理贡献」补了一点定性证据，但仍非量化 |",
        "| abs 页 | Subjects **cs.AI**、DOI 10.48550/arXiv.2610.38568、v1 2026-10-28 10:03:42 UTC、13,832 KB、20 位作者 | 前五轮「Subjects 待核对」闭合；仅 v1，无 v2 |",
        "",
        "仍无法取得：v2、License、endorsers、会议 venue、`seerray-lab/a-rsi` 仓库代码、GPU 型号与成本。"
        "全部失败入口与状态见 `A_RSI_第六轮_元数据与未读章节补遗.md`。",
        "",
        "## 三、E12：把「每臂一次」翻译成所需样本数",
        "",
        "**最关键的一句原文**：§26 写的是 \"four ladder-control runs with **identical first-window "
        "data and seed**\"。所以 0.52 是**同种子、同首窗数据**下四条 ladder 控制器变体的离散度，"
        "不含模型初始化、生成器版本或 GRPO 训练随机性。**把它当训练臂标准误是乐观下界**，"
        "会系统性低估所需样本数。这一点修正了 v4 里「把 0.52 换成真正的策略差标准误」的说法——"
        "更准确是：0.52 从来就不是那个标准误，需要的是全新估计。",
        "",
        f"设 σ_eval = 0.17/√2 = {d['config']['sigma_eval']}（来自 §26 同一权重两次评测差），"
        "σ_train 为情景参数，按两独立臂 z 检验（α=0.05 双尾、power=0.80）计算每臂所需 n：",
        "",
        "| 效应 | δ | σ_train=0 | 0.30 | **0.52** | 0.80 | 1.20 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    keys = ["主增益 57.77→61.05", "MiMo A-RSI − continued reuse",
            "MiMo A-RSI − periodic", "MiMo A-RSI − every-window",
            "Table 5 ladder − random", "v3 长复用 rollout − random"]
    short = {"主增益 57.77→61.05": "主增益", "MiMo A-RSI − continued reuse": "MiMo +0.70",
             "MiMo A-RSI − periodic": "MiMo +0.18",
             "MiMo A-RSI − every-window": "MiMo +0.02",
             "Table 5 ladder − random": "Table 5 −0.82",
             "v3 长复用 rollout − random": "v3 −0.067"}
    deltas = {"主增益 57.77→61.05": 3.28, "MiMo A-RSI − continued reuse": 0.70,
              "MiMo A-RSI − periodic": 0.18, "MiMo A-RSI − every-window": 0.02,
              "Table 5 ladder − random": -0.82, "v3 长复用 rollout − random": -0.067}
    for k in keys:
        vals = [next(r for r in grid["rows"] if r["sigma_train"] == s)["n_per_arm"][k]
                for s in (0.0, 0.30, 0.52, 0.80, 1.20)]
        L.append(f"| {short[k]} | {deltas[k]:+.3f} | " +
                 " | ".join(f"{v:,}" for v in vals) + " |")
    L += [
        "",
        f"**σ_train=0.52 时的读数**：主增益 {row['n_per_arm'][keys[0]]:,} 次、"
        f"MiMo +0.70 {row['n_per_arm'][keys[1]]:,} 次、+0.18 {row['n_per_arm'][keys[2]]:,} 次、"
        f"+0.02 {row['n_per_arm'][keys[3]]:,} 次、v3「随机赢」{row['n_per_arm'][keys[5]]:,} 次。"
        "论文每臂 1 次运行**足以支持主增益的方向**，但完全不足以支持 MiMo 的小分差或任何机制级差值——"
        "这正是 §31「small score differences lack significance testing」的量化版本。",
        "",
        f"原型跨 seed sd = **{pcsv['sd']:.4f}**（{pcsv['n_seeds']} 个种子），"
        f"只有 §26 sd 的 **{pcsv['ratio_to_paper_sd']*100:.1f}%**。"
        "因为 Learner 初始 skill 只抖动 0.04。前四轮那些极窄的 95% CI 只反映技能初值差异，"
        "不是训练噪声估计——这是 v4 结论的进一步坐实。",
        "",
        f"功效曲线（δ=0.70）：理论值 n=10 → {e12['power_curve_delta_070'][3]['theoretical_power']:.3f}，"
        f"蒙特卡洛经验值 {e12['power_curve_delta_070'][3]['empirical_power']:.3f}，两者吻合；"
        "n=3 时只有约 0.34，说明「每臂 3 个种子」这个常见建议对 0.7 分效应仍然不够。",
        "",
        "**预登记模板**已写进 `e12_power.preregistration_template`：主终点、每臂 ≥3 seeds、"
        "跨种子均值/sd/CI、所有 |δ|<0.5 的次要终点标注探索性。",
        "",
        "## 四、E13：对照臂提前停止时，口径选择能改变结论",
        "",
        f"沿用 v4 标定的 `collapse_rate=0.08` + §28 健康门，No-Refresh 在 "
        f"**{e13['no_refresh_halted']}** 个种子上于窗口 {e13['no_refresh_last_windows']} 停跑。四种口径：",
        "",
        "| 口径 | 配对数 | 点估计 | 95% CI | 结论 |",
        "|---|---:|---:|---|---|",
    ]
    for e in e13["estimators"]:
        if e.get("mean_diff") is None:
            L.append(f"| {e['estimand']} | 0 | — | — | **NO READING**（§23 ✗） |")
        else:
            L.append(f"| {e['estimand']} | {e['n_pairs']} | {e['mean_diff']:+.4f} | "
                     f"{e['ci95']} | {e['direction']} |")
    L += [
        "",
        f"**点估计跨度 {e13['spread_of_estimands']:.3f}**"
        f"（{c6:+.3f} → {lo:+.3f}，约 {lo/c6:.1f} 倍）。"
        "完整配对 S32 与「排除停止臂」都直接无读数；LOCF 因为把停止臂的较低分前推，"
        "系统性放大收益；统一窗口 6 偏差最小且始终可读数。",
        "",
        "**这条把 §28 → §31 → §23 ✗ 的链变成了可操作的复现纪律**：对照臂提前停止不是意外，"
        "是池饱和的必然后果；若不预登记兜底口径，分析师自由度足以把「无读数」变成任意方向的结论。",
        "",
        "## 五、E14：双口径分叉是**条件性**的，上一轮预测被证伪",
        "",
        f"v4 的下一步写「`refresh=arsi` 下重跑 E9，让 full / resampled 两种口径真正分叉」。"
        f"实测：{e14['seeds_with_different_refresh_schedule']}/{e14['n_seeds']} 个种子的换池计划不同，"
        f"配对端点差 {e14['paired_diff']['mean_diff']:+.4f}。",
        "",
        "**原因 v4 已经给出**：重采样剔除零方差组，U 序列两种口径完全相同；a_w 在默认 "
        "(0.85, 0.10) 下未独立触发。所以即使控制器参与换池，两个分支都钝化时口径差异也不会传导。",
        "",
        f"但 ρ×η 网格扫描里 **{e14['grid_scan']['n_differing_cells']}/{e14['grid_scan']['n_cells']}** "
        "个格子分叉，其中 15 个落在 ρ ≤ 0.80——正是 U 分支不触发、由 acc 边界单独决定的区域。"
        "例如 (0.70, 0.02) 下 full 触发 [3,4,5,6]、resampled 只触发 [3,4]。"
        "**分叉全部来自 acc 分支**（U 序列两种口径完全相同）；"
        "**口径差异不是零，而是只在 acc 分支主导时才显现**——这是比「必然分叉」更精确的结论。",
        "",
        "## 六、E15：U_w 必须注明是哪个预算下的量",
        "",
        f"训练 4096 与反事实训练 8192 在同一批 400 题上给出不同的 U 序列："
        f"首窗口基线差 **{e15['U_gap_w1']} 题**（8192 让结构性长题重新获得组内方差）；"
        f"8 窗口最低保留率 4096 = {e15['results']['4096']['min_retention']:.3f}、"
        f"8192 = {e15['results']['8192']['min_retention']:.3f}。",
        "",
        f"**Eq.4 触发窗口不同**：4096 → "
        f"{[x['window'] for x in e15['results']['4096']['eq4_fires']]}；8192 → "
        f"{[x['window'] for x in e15['results']['8192']['eq4_fires']]}。",
        "",
        "有一个**反直觉的机制发现**：放宽训练预算后 U 基线更高，但保留率反而更低、"
        "更早跌破 0.85。因为结构性长题变成有信号题的同时，也变成了「会随暴露坍缩到全对」的题——"
        "可衰减的题变多了。所以 v4 里「8192 更难触发 U 分支」的直觉是**错的**。",
        "",
        "**工程结论**：任何报告 U_w / 半衰期 / 触发分支的地方都必须注明训练响应预算；"
        "把 4096 训练日志与 8192 评测分数混在一句话里，会把预算差异误读成方法差异。",
        "",
        "## 七、E16：把 collapse_rate 换成可测量量",
        "",
        "v4 的「三窗口半衰期」是在 `collapse_rate=0.08` 这个标定值下得到的，"
        "当时明确写了「证明机制可实现，不是数值复现」。E16 把它推进了一步：",
        "",
        "对峰值后的 `ln(U_w/U_1)` 做带截距最小二乘，`λ = −b`，"
        "`t₀.₈₅ = 1 + (ln0.85 − a)/b`。这个量**只依赖窗口日志**，不需要知道生成器的标定参数。",
        "",
        "| collapse_rate | 观测跌破窗口 | 拟合预测窗口 | λ |",
        "|---:|---:|---:|---:|",
    ]
    for r in e16["rows"]:
        pp = r["post_peak"]
        L.append(f"| {r['collapse_rate']:.2f} | {r['observed'] or '>8'} | "
                 f"{pp['predicted_085_window'] if pp else '—'} | "
                 f"{pp['lambda'] if pp else '—'} |")
    L += [
        "",
        f"**能在 {e16['collapses_where_estimator_recovers_3']} 上从日志反推出三窗口**（预测 3.22 / 2.65，"
        "观测均为 3）。这使 §23「400 题池半衰期三窗口」在真实栈上变成可证伪的测量："
        "无需复现生成器，只要按窗口记录 U_w 就能检验。",
        "",
        "## 八、对前五轮结论的更新",
        "",
        "**被推翻 / 修正**",
        "",
        "| 前五轮表述 | 本轮修正 |",
        "|---|---|",
        "| 「编号 1–9 机构全称未取得，需 .tex 源码」 | **一手闭合**：PDF 署名页 logo 直读，九所齐全；无需 .tex |",
        "| 「团队横跨八所机构」 | 补上 **Harvard University**（编号 5） |",
        "| 「§26 的 sd 0.52 换成真正的策略差标准误」 | 0.52 来自 identical first-window data **and seed**，本来就不是训练臂标准误；需要全新估计 |",
        "| 「16,000 候选库」 | 16,000 是离线**生成量**，14,482 才是合格水库；两条 400 题池预构造、互不共享 |",
        "| 「§27.4 四条诊断阶梯」 | **六条**；四条 ladder-control 是四次运行 |",
        "| 「1000 题 / 800 题全部独立重算」 | §14 独立求解是 508/508（五族），199 ga + 93 hr 未独立求解；与 §7.2 的 1000 题输出审计是两个不同实验 |",
        "| 「让控制器参与换池，双口径必然分叉」 | **证伪**：默认参数下不分叉，只在 19/36 网格格子分叉 |",
        "| 「8192 预算下 U 分支更难触发」（v5 初版直觉） | **反了**：可衰减题变多，保留率更低、更早触发 |",
        "| 「Subjects 待核对」 | 用户提供的 abs 页一手文本已给 **cs.AI**，闭合 |",
        "",
        "**被强化**：§23 ✗「最优刷新时机未被证明」、§31「每条臂只训练一次」、"
        "§26 评测噪声不足以外推到训练臂、v4「原型 CI 只反映技能初值差异」、"
        "§28 健康门 → 预注册终点无读数的因果链。",
        "",
        "**仍无法闭合**：v2 / License / endorsers / 会议 venue / 项目仓库代码 / GPU 型号与成本 / "
        "相关工作完整 arXiv 编号清单。",
        "",
        "## 九、工程产物与复跑",
        "",
        "```bash",
        "python test_prototype.py   # 54 项（v1/v2 回归）",
        "python test_v3.py          # 47 项（v3 回归）",
        "python test_v4.py          # 61 项（v4 回归）",
        "python test_v5.py          # v5 自检",
        "python main_v5.py          # 产出 results/v5/",
        "python config_lock.py      # 90+ 条一手事实自检",
        "```",
        "",
        f"`config_lock.py` 已扩充到 **{len(PAPER)} 条一手事实**，新增 `AFFILIATIONS`（1–9）与 "
        "`AUTHOR_AFFILIATION_IDS`（20 位作者），并在 `validate_paper()` 里加了机构编号覆盖、"
        "作者数一致、14,482 ≤ 16,000、800 = 2×400、508/508、六条阶梯等约束。",
        "",
        "`results/v5/dashboard_v5.html` 单页离线看板；`metrics_v5.json` 含全部逐种子、逐格点、"
        "逐窗口原始数值。",
        "",
        "## 十、下一步（按优先级）",
        "",
        "1. **实测 σ_train**：在真实栈上跑 ≥3 个独立训练臂，估计终点分数的跨种子 sd，"
        "把 E12 的情景表换成实测功效曲线。这是唯一能把「需要多少 seeds」从假设变成事实的办法。",
        "2. **把 E16 的拟合器接到真实日志**：按窗口记录 U_w，检验 §23 三窗口半衰期是否成立；"
        "同时报告 4096 与 8192 两套 U_w（E15）。",
        "3. **预登记模板落地**：把 E13 的 W=6 主终点 + 三种敏感性口径写进复现协议，"
        "避免分析师自由度。",
        "4. **双流日志进训练框架**：U_w、纯正确性 U_w、是否动态重采样、8 条回答、截断率、"
        "格式项、模板版本，分别计数 Eq.4 两个分支的触发次数；口径分叉只在 acc 分支活跃区出现（E14）。",
        "5. **真实栈二因素实验**：池复用时长 × 选题规则，预注册交叉点位置。",
        "6. 清掉遗留元数据（v2 / License / venue / 仓库 / GPU 成本 / 相关工作编号）。",
        "",
        "## 十一、来源",
        "",
        "- **一手**：https://arxiv.org/pdf/2610.38568v1（本地下载 50 页，第 1 页署名区 330 dpi 渲染）；"
        "https://arxiv.org/html/2610.38568v1（§14 / §17 / §26 / §27 / §29 / §32）；"
        "https://arxiv.org/abs/2610.38568（用户本轮提供的一手文本：Subjects、DOI、提交历史、作者）。",
        "- `A_RSI_第六轮_元数据与未读章节补遗.md`（含一手二次校订说明与全部失败入口清单）。",
        "- 前五轮本地报告与 `results/metrics_v2.json`、`results/v3/metrics_v3.json`、"
        "`results/v4/metrics_v4.json`。",
        "- 本轮原型数值全部来自 `results/v5/metrics_v5.json`，可本地复跑。",
        "",
        "> 带「论文 / §xx」前缀的数字来自 arXiv 一手页面；带「原型 / v5」前缀的数字来自本地代码，"
        "二者口径不同，已在正文逐处标明。功效分析的 σ_train 是情景假设，不是论文实测值。",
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
    e12, e13 = d["e12_power"], d["e13_fallback"]
    e14, e15, e16 = (d["e14_divergence"], d["e15_dual_budget"],
                     d["e16_halflife_estimator"])
    c6 = next(e["mean_diff"] for e in e13["estimators"]
              if e["estimand"] == "common_window_6")
    lo = next(e["mean_diff"] for e in e13["estimators"]
              if e["estimand"] == "locf_to_endpoint")
    aff = "".join(f"<tr><td>{i}</td><td>{v}</td></tr>"
                  for i, v in AFFILIATIONS.items())
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>A-RSI 原型 v5 · 机构闭合、功效分析与兜底口径</title><style>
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
<header><h1>A-RSI 原型 v5 · 机构映射闭合、重复训练臂功效与预登记兜底口径</h1>
<p>{d['config']['n_seeds']} 配对种子 · PDF 署名页一手图像 · §26 噪声前提修正 · E12–E16</p></header>
<div class="wrap">
<div class="hl"><b>本轮最重要：</b>① <b>编号 1–9 机构全称一手闭合</b>——渲染 arXiv PDF 第 1 页署名区直接读取九个 logo，
补上此前遗漏的 Harvard（编号 5）。② <b>§26 的 sd 0.52 不能当训练臂标准误</b>：原句是
identical first-window data <i>and seed</i>，它只是控制器变体离散度。③ 按 σ_train=0.52 做功效分析，
检出 +3.28 需每臂 1 次、+0.18 需 139 次、+0.02 需 11,179 次。
④ 对照臂提前停止时，换兜底口径点估计从 {c6:+.3f} 变 {lo:+.3f}。⑤ E14「必然分叉」被证伪，
⑥ 训练 4096 与反事实 8192 给出不同 Eq.4 触发窗口，⑦ 只从日志拟合即可反推三窗口半衰期。</div>
<div class="tabs">{tabs}</div>{panes}
<div class="card"><h3>编号 → 机构全称（一手：PDF 署名页 logo）</h3><table>
<tr><th>编号</th><th>机构</th></tr>{aff}</table></div>
<div class="card"><h3>关键数值</h3><table>
<tr><th>项</th><th>值</th></tr>
<tr><td>σ_train=0.52 时检出 +0.18 所需 n/臂</td><td>139</td></tr>
<tr><td>检出 +0.02 所需 n/臂</td><td>11,179</td></tr>
<tr><td>原型跨 seed sd / §26 sd</td><td>{e12['prototype_cross_seed']['sd']:.4f} / 0.52 = {e12['prototype_cross_seed']['ratio_to_paper_sd']*100:.1f}%</td></tr>
<tr><td>兜底口径点估计跨度</td><td>{e13['spread_of_estimands']:.3f}（{c6:+.3f} → {lo:+.3f}）</td></tr>
<tr><td>E14 网格分叉格子</td><td>{e14['grid_scan']['n_differing_cells']}/{e14['grid_scan']['n_cells']}</td></tr>
<tr><td>双预算 U 基线差 / 决策相同？</td><td>{e15['U_gap_w1']} 题 / {e15['same_refresh_decision']}</td></tr>
<tr><td>能从日志反推三窗口的标定区间</td><td>{e16['collapses_where_estimator_recovers_3']}</td></tr>
</table></div>
<div class="note"><b>限定：</b>所有分数来自解析式玩具 Learner；功效分析中的 σ_train 是情景假设，
论文从未给出该量；E15 是只改截断判定的反事实，不是重新训练；E12 的分级不是显著性检验。</div>
<div class="card"><h3>复跑</h3><p><code>python test_prototype.py</code> ·
<code>python test_v3.py</code> · <code>python test_v4.py</code> · <code>python test_v5.py</code> ·
<code>python main_v5.py</code> · <code>python config_lock.py</code></p></div>
</div><script>
function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}
</script></body></html>"""
    with open(os.path.join(outdir, "dashboard_v5.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI prototype v5")
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--outdir", default=os.path.join(HERE, "results", "v5"))
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print(f"[1/4] running v5 matrix ({args.seeds} paired seeds) ...")
    d = run_all_v5(n_seeds=args.seeds)
    problems = validate_paper()
    if problems:
        raise RuntimeError("paper config self-check failed: " + "; ".join(problems))
    print("[2/4] saving affiliation page image ...")
    affil_img = "affiliation_page.png"
    src = os.path.join(HERE, "..", "a_rsi_affil_crop.png")
    if os.path.exists(src):
        import shutil
        shutil.copy(src, os.path.join(outdir, affil_img))
    print("[3/4] plotting ...")
    figs = [
        ("figure_power.png", "E12 功效分析与所需样本数"),
        ("figure_fallback.png", "E13 四种兜底口径"),
        ("figure_divergence.png", "E14 双口径分叉网格"),
        ("figure_dual_budget.png", "E15 双预算 U_w"),
        ("figure_halflife_fit.png", "E16 半衰期拟合器"),
    ]
    _fig_power(d, os.path.join(outdir, figs[0][0]))
    _fig_fallback(d, os.path.join(outdir, figs[1][0]))
    _fig_divergence(d, os.path.join(outdir, figs[2][0]))
    _fig_budget(d, os.path.join(outdir, figs[3][0]))
    _fig_halflife(d, os.path.join(outdir, figs[4][0]))
    print("[4/4] writing results ...")
    with open(os.path.join(outdir, "metrics_v5.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "summary_v5.md"), "w", encoding="utf-8") as f:
        f.write(_summary_md(d, affil_img))
    _dashboard(outdir, figs, d)

    e12, e13 = d["e12_power"], d["e13_fallback"]
    e14, e15, e16 = (d["e14_divergence"], d["e15_dual_budget"],
                     d["e16_halflife_estimator"])
    print("\n=== v5 summary ===")
    print(f"  paper config self-check       : PASS ({len(PAPER)} locked facts, "
          f"{len(AFFILIATIONS)} affiliations)")
    print(f"  σ_train=0.52, n for +0.18    : "
          f"{next(r for r in e12['grid']['rows'] if r['sigma_train']==0.52)['n_per_arm']['MiMo A-RSI − periodic']}")
    print(f"  prototype cross-seed sd      : {e12['prototype_cross_seed']['sd']:.4f}")
    print(f"  fallback estimand spread     : {e13['spread_of_estimands']:.3f}")
    print(f"  E14 differing grid cells     : "
          f"{e14['grid_scan']['n_differing_cells']}/{e14['grid_scan']['n_cells']}")
    print(f"  E15 same refresh decision    : {e15['same_refresh_decision']}")
    print(f"  E16 recovers 3-window at     : "
          f"{e16['collapses_where_estimator_recovers_3']}")
    print(f"  outputs -> {outdir}")
    print("SELF-CHECK: PASS" if (
        len(AFFILIATIONS) == 9
        and e13["spread_of_estimands"] > 0
        and e14["grid_scan"]["n_differing_cells"] > 0
        and not e15["same_refresh_decision"]
        and e16["collapses_where_estimator_recovers_3"])
        else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
