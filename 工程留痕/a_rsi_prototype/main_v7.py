"""A-RSI 原型 v7 · 一键运行

    python main_v7.py              # 默认 8 配对种子，产出 results/v7/
    python main_v7.py --seeds 4    # 快速跑

不动 v1–v6 的任何文件与结果。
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

from config_lock import PAPER, validate_paper
from experiments_v7 import ROUND8_FIRST_HAND as R8, run_all_v7

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
ACC, REJ = "#27ae60", "#c0392b"


# ---------------------------------------------------------------------------
def _fig_e21(d: dict, path: str) -> None:
    e = d["e21_sigma_anchor"]
    fig = plt.figure(figsize=(14.5, 8.6))
    gs = fig.add_gridspec(2, 2, hspace=0.40, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    x = e["q3_values"]
    ax.scatter(range(1, 5), x, s=90, color="#8e44ad", zorder=3)
    for i, v in enumerate(x, 1):
        ax.annotate(f"{v:+.2f}", (i, v), textcoords="offset points",
                    xytext=(0, 9), ha="center", fontsize=9)
    ax.axhline(0, color="#333", lw=1.2)
    ax.axhline(e["q3_mean"], color="#e67e22", ls="--", lw=1.6,
               label=f"mean {e['q3_mean']:+.4f}")
    ax.axhspan(e["q3_mean"] - e["q3_sd_sample"],
               e["q3_mean"] + e["q3_sd_sample"],
               color="#8e44ad", alpha=0.12,
               label=f"sd {e['q3_sd_sample']:.4f}")
    ax.set_xticks(range(1, 5)); ax.set_xticklabels([f"seed {i}" for i in range(1, 5)])
    ax.set_ylabel("benchmark average change (pp)")
    ax.set_title("(a) Q.3 唯一一组跨训练种子实测（plateau check）")
    ax.legend(fontsize=8.5); ax.grid(alpha=0.22, axis="y")

    ax = fig.add_subplot(gs[0, 1])
    labels = ["§26 ladder\n(同种子变体)", "Q.3 plateau\n(跨种子)",
              "Q.3 总体 sd", "decoding only\n(9 基准)"]
    vals = [e["app_p_ladder_sd"], e["q3_sd_sample"],
            e["q3_sd_population"], e["app_p_decoding_only"]]
    cols = ["#7f8c8d", "#8e44ad", "#b07cc6", "#bdc3c7"]
    ax.bar(labels, vals, color=cols, alpha=0.9)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.012, f"{v:.4f}", ha="center", fontsize=9)
    lo, hi = e["sigma_95_ci"]
    ax.errorbar(1, (lo + hi) / 2, yerr=[[(lo + hi) / 2 - lo], [hi - (lo + hi) / 2]],
                fmt="none", ecolor="#c0392b", capsize=5, elinewidth=2)
    ax.annotate(f"Q.3 的 95% CI\n[{lo:.2f}, {hi:.2f}]", xy=(1, (lo + hi) / 2),
                xytext=(1.35, 1.15), fontsize=9, color=REJ,
                arrowprops=dict(arrowstyle="->", color=REJ, lw=1.2))
    ax.set_ylabel("sd (pp)")
    ax.set_ylim(0, 1.95)
    ax.set_title("(b) 三种离散度不是一个量；n=4 的 σ 区间极宽")
    ax.grid(alpha=0.22, axis="y")

    ax = fig.add_subplot(gs[1, :])
    pt = e["power_table"]
    names = [r["label"] for r in pt]
    n52 = [r["v5_v6_scenario_0.52"] for r in pt]
    nq3 = [r["Q3_anchor_sample_sd"] for r in pt]
    nt = [r["Q3_anchor_t_df3"] for r in pt]
    xx = np.arange(len(pt))
    ax.plot(xx, n52, "o-", color="#7f8c8d", lw=1.8, ms=5, label="v5/v6 情景 σ=0.52（z）")
    ax.plot(xx, nq3, "s-", color="#8e44ad", lw=1.8, ms=5, label="Q.3 锚定 σ=0.4635（z）")
    ax.plot(xx, nt, "^-", color="#c0392b", lw=1.8, ms=5,
            label="Q.3 锚定 + t(df=3) 临界值 3.182")
    ax.axhline(1, color="#27ae60", ls="--", lw=1.3)
    ax.text(len(pt) - 0.8, 1.25, "n=1（单次运行可检出）", fontsize=8.5,
            color="#27ae60", ha="right")
    ax.set_yscale("log"); ax.set_ylabel("每臂所需 n（对数轴）")
    ax.set_xticks(xx); ax.set_xticklabels(names, rotation=32, ha="right", fontsize=8)
    ax.set_title("(c) 换 σ 口径不改结论：主增益可检出，<0.5 的机制级差值仍不可测")
    ax.legend(fontsize=8.5); ax.grid(alpha=0.22, axis="y", which="both")
    fig.suptitle("E21 · σ_train 一手锚定：Q.3 四种子把「纯情景」升级为「有量级锚点的情景」",
                 fontsize=12.5)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_e22(d: dict, path: str) -> None:
    e = d["e22_dual_stream"]
    fig = plt.figure(figsize=(14.5, 9.2))
    gs = fig.add_gridspec(2, 2, hspace=0.34, wspace=0.28)

    ax = fig.add_subplot(gs[0, 0])
    full, corr = e["full_stream"], e["correctness_only_stream"]
    cats = ["第一窗口", "第三窗口"]
    fv = [full["U_first"], full["U_last"]]
    cv = [corr["U_first"], corr["U_last"]]
    xx = np.arange(2); w = 0.34
    ax.bar(xx - w / 2, fv, w, color="#8e44ad", alpha=0.9, label="完整奖励信号 U")
    ax.bar(xx + w / 2, cv, w, color="#2980b9", alpha=0.9,
           label="仅 correctness variation")
    for i in range(2):
        ax.text(i - w / 2, fv[i] + 3, str(fv[i]), ha="center", fontsize=9)
        ax.text(i + w / 2, cv[i] + 3, str(cv[i]), ha="center", fontsize=9)
        ax.annotate(f"辅助奖励贡献 {fv[i]-cv[i]}", xy=(i, max(fv[i], cv[i]) + 12),
                    ha="center", fontsize=8.6, color="#e67e22")
    ax.set_xticks(xx); ax.set_xticklabels(cats); ax.set_ylabel("U（有非零优势的不同提示数）")
    ax.set_ylim(0, 235)
    ax.set_title("(a) 信号分解：辅助奖励从 30 坍缩到 8")
    ax.legend(fontsize=8.5); ax.grid(alpha=0.22, axis="y")

    ax2 = fig.add_subplot(gs[0, 1])
    g = e["aux_grid"]
    axis = g["axis"]
    # cells[af_index][al_index]；转置后 x=aux_first、y=aux_last，与轴标签一致
    M = np.array([[c["fired"] for c in row] for row in g["cells"]], dtype=float).T
    im = ax2.imshow(M, origin="lower", cmap=plt.cm.RdYlGn,
                    extent=[axis[0] - 1, axis[-1] + 1, axis[0] - 1, axis[-1] + 1],
                    aspect="auto", vmin=0, vmax=1)
    ax2.scatter([30], [8], marker="*", s=190, color="#1f2d3d",
                edgecolors="white", linewidths=1, zorder=5, label="论文观测点 (30, 8)")
    ax2.set_xlabel("aux_first：第一窗口辅助奖励贡献的额外信号题")
    ax2.set_ylabel("aux_last：第三窗口剩余")
    ax2.set_title(f"(b) 触发相图：{g['n_fire']}/{g['n_cells']} 格触发\n"
                  "绿=触发，红=保留（U 保留率 ≤ 0.85）")
    ax2.legend(fontsize=8.5, loc="upper right")
    fig.colorbar(im, ax=ax2, ticks=[0, 1], label="Eq.4 触发", shrink=0.8)

    ax3 = fig.add_subplot(gs[1, :]); ax3.axis("off")
    ax3.text(0.01, 0.97,
             "完整流   196 → 163   保留 0.8316 ≤ 0.85  → 触发        "
             "corr 流  166 → 155   保留 0.9340 > 0.85  → 不触发        "
             "Δa = 0.0946875 < η = 0.10  → acc 分支也不触发\n\n"
             "**第二次刷新依赖辅助奖励变异进入信号**（Appendix D 原句：Holding the observed "
             "rollouts fixed, the second refresh therefore depends on auxiliary-reward "
             "variation being included in the signal.）\n\n"
             "Q.3 一手口径：动态重采样检查 correctness + termination 方差、**排除 format**，"
             "最多 6 轮；最终优化奖励与 logged advantages 含三项，检测器读重采样后的 logged advantages。"
             "v4 P1 用的是含 format 的 full_rewards 方差 → 口径不一致，应新增 correctness+termination 第三流。",
             transform=ax3.transAxes, va="top", fontsize=9.4, linespacing=1.6,
             bbox=dict(boxstyle="round", fc="#f4eefb", ec="#8e44ad"))
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_e23(d: dict, path: str) -> None:
    e = d["e23_phase_diagram"]
    fig = plt.figure(figsize=(14.5, 8.4))
    gs = fig.add_gridspec(2, 2, hspace=0.40, wspace=0.28)

    ax = fig.add_subplot(gs[0, :])
    rows = e["default_replay"]
    labels = [f"{r['model']}\n{r['pool']}" for r in rows]
    xx = np.arange(6)
    u = [1 if r["by_u"] else 0.05 for r in rows]
    a = [1 if r["by_acc"] else 0.05 for r in rows]
    ax.bar(xx - 0.19, u, 0.36, color="#8e44ad", alpha=0.9, label="U 分支触发")
    ax.bar(xx + 0.19, a, 0.36, color="#e67e22", alpha=0.9, label="acc 分支触发")
    for i, r in enumerate(rows):
        ax.text(i, 1.06, f"Δa={r['d_acc_pp']:.2f}pp", ha="center", fontsize=8)
        ax.text(i, -0.14, r["paper_action"], ha="center", fontsize=8.5,
                color=ACC if r["paper_action"] == "Keep" else REJ)
    ax.set_xticks(xx); ax.set_xticklabels(labels, fontsize=8.4)
    ax.set_ylim(-0.24, 1.22); ax.set_yticks([0, 1]); ax.set_yticklabels(["否", "是"])
    ax.set_title(f"(a) Table 14 六行全重放：{e['matches_table14']} 与论文 Action 一致"
                 "（Qwen 全是仅 U；MiMo 前两行双条件）")
    ax.legend(fontsize=8.5); ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, 0])
    rhos, etas = e["rhos"], e["etas"]
    M = np.array([[c["n_differs_from_fixed"] for c in row]
                  for row in e["phase"]], dtype=float)
    im = ax.imshow(M, origin="lower", cmap=plt.cm.Purples,
                   extent=[etas[0] - 0.01, etas[-1] + 0.01,
                           rhos[0] - 0.025, rhos[-1] + 0.025],
                   aspect="auto", vmin=0, vmax=1)
    ax.scatter([0.10], [0.85], marker="*", s=190, color="#c0392b",
               edgecolors="white", linewidths=1, zorder=5, label="论文默认 (0.85, 0.10)")
    ax.set_xlabel("η（准确率上升阈值，小数）")
    ax.set_ylabel("ρ（信号保留阈值）")
    ax.set_title("(b) 与固定三窗口的分化格数（0 或 1）")
    ax.legend(fontsize=8.3); fig.colorbar(im, ax=ax, shrink=0.85)

    ax = fig.add_subplot(gs[1, 1]); ax.axis("off")
    b = e["analytic_boundaries"]
    ax.text(0.02, 0.98,
            f"相图：{e['n_cells']} 格，{e['n_divergent_cells']} 格有分化、"
            f"{e['n_all_six_refresh']} 格六行全替换。\n\n"
            "分化**只能**来自 MiMo 末阶段（唯一 Keep）：\n"
            f"  U 分支触发需  ρ ≥ {b['rho_for_mimo_last_U_fire']}\n"
            f"  acc 分支触发需 η ≤ {b['eta_for_mimo_last_acc_fire']}\n\n"
            "默认 (0.85, 0.10) 两者都不满足 → Keep。\n\n"
            "**五个真正执行过的决策在默认参数下\n"
            "与固定三窗口完全相同**；唯一的差异来自\n"
            "未执行的 offline replay。\n\n"
            "Appendix D 原句三连：\n"
            "  『The accuracy condition never fires alone.』\n"
            "  『Removing the accuracy condition leaves\n"
            "     the recorded Qwen decisions unchanged.』\n"
            "  『MiMo's first two refreshes satisfy both\n"
            "     conditions ... neither ... final-stage replay.』",
            transform=ax.transAxes, va="top", fontsize=9.2, linespacing=1.48,
            bbox=dict(boxstyle="round", fc="#fff4e6", ec="#e0a800"))
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_e24(d: dict, path: str) -> None:
    e = d["e24_pool_size"]
    fig = plt.figure(figsize=(14.5, 7.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    sizes, rates = e["sizes"], e["base_rates"]
    M = np.array([[0 if c["identical_to_fixed3"] else 1 for c in row]
                  for row in e["grid"]], dtype=float)
    im = ax.imshow(M, origin="lower", cmap=plt.cm.RdYlGn_r,
                   extent=[rates[0] - 0.005, rates[-1] + 0.01,
                           sizes[0] - 50, sizes[-1] + 50],
                   aspect="auto", vmin=0, vmax=1)
    ax.set_xlabel("基准 collapse_rate（按 400/size 缩放为有效暴露率）")
    ax.set_ylabel("初始池规模")
    ax.set_yticks(sizes)
    ax.set_title(f"(a) {e['n_cells']} 格全部与 Fixed-3 相同\n"
                 f"首次刷新窗口只有 {e['first_refresh_values']}")
    for i, s in enumerate(sizes):
        for j, r in enumerate(rates):
            ax.text(r, s, "3", ha="center", va="center", fontsize=8,
                    color="#1f2d3d")
    fig.colorbar(im, ax=ax, ticks=[0, 1], label="0=相同 / 1=分叉", shrink=0.82)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    ax.text(0.02, 0.98,
            "**结构性不可分离（本轮最关键的识别批评）**\n\n"
            "Eq.(4)：n_min = 3，ℓ = 2\n"
            "  → 第一次可判定就在窗口 3\n"
            "固定三窗口：首次换池也在窗口 3\n"
            "  → 两臂在设计上无法把『检测器选时』\n"
            "     与『最小观察期』分开\n\n"
            "Appendix U 要的 random-refresh control on a\n"
            "fixed three-window schedule，本身就是一个与\n"
            "检测器下界对齐的对照。\n\n"
            "**要真正检验选时，必须把首次换池点移到\n"
            "3 之外（2 / 4 / 5）或随机化刷新时刻。**\n\n"
            "Table 12 的 +2.05 同时改了三件事：\n"
            "  ① 池内容（新题 vs 旧题）\n"
            "  ② 池大小（500 → 400）\n"
            "  ③ 是否发生刷新\n"
            "论文原句：『the gain cannot be assigned\n"
            "specifically to adaptive timing』\n\n"
            "原型局限：学习者只有一条暴露坍缩通路，\n"
            "无法涌现 §6.3 的跨模型分化；论文层面的\n"
            "分化证据来自 E23 的一手数字重放。",
            transform=ax.transAxes, va="top", fontsize=9.2, linespacing=1.46,
            bbox=dict(boxstyle="round", fc="#eaf3fb", ec="#2980b9"))
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_evidence(path: str) -> None:
    """第八轮：50 页逐页闭合的一手证据卡。"""
    fig, ax = plt.subplots(figsize=(13.8, 7.4))
    ax.axis("off")
    lines = [
        ("A-RSI 第八轮 · 全文 50 页逐页闭合（前七轮只读过 p1/13/14/30/31）", 14.5, "#1f2d3d"),
        ("一手来源：本地 arXiv PDF v1，PyMuPDF 逐页提取；下面每条都能在指定页逐字核对", 9.5, "#666"),
        ("", 9, "#333"),
        ("① 推翻核心前提：论文其实给过跨训练种子数值（Q.3 / p42）", 11.2, "#8e44ad"),
        ("  'another 300 steps on the same pool changed the benchmark average by", 9.2, "#222"),
        ("   +0.45, -0.27, -0.38, and -0.63 across four training seeds'", 9.2, "#222"),
        ("   sd(n-1)=0.4635；95% CI [0.263, 1.728]；§26 的 0.52 是同种子控制器变体 sd", 9.2, "#c0392b"),
        ("   Appendix P：'do not provide replicated uncertainty for each endpoint policy difference'", 9.2, "#555"),
        ("", 9, "#333"),
        ("② 三处口径修正", 11.2, "#8e44ad"),
        ("   初始池 500（204 geometry + 296 chart），替换池 400；Table 12 注明同时改了池大小", 9.2, "#222"),
        ("   S0=56.65 是公开基座；57.77 是 St（100 GRPO updates 后）；摘要 57.77→61.05 从 St 起算", 9.2, "#222"),
        ("   Table 16 写 +3.27（差值舍入前算），不是前七轮沿用的 +3.28；相对 S0 总增益 +4.40", 9.2, "#c0392b"),
        ("   Table 11 的 A-RSI S32 = 58.16 是 MM-Zero 复现口径，不是主表 format-corrected 61.05", 9.2, "#222"),
        ("", 9, "#333"),
        ("③ 附录实际到 V（22 个），前七轮只覆盖到 P/Q；补读 A/B/C/D/H/I/M/P/Q/R/S/T/U/V", 11.2, "#8e44ad"),
        ("   App.D Table 13：hr 1,922/1,927（5 个 'third highest' 并列）→ 不能说零标签歧义", 9.2, "#222"),
        ("   App.G：800 张整图逐字节复现 + 200 张 plot-region 检查，并非 1,000 张；OCR 192/200", 9.2, "#222"),
        ("   App.H Table 18：MiMo 原始匹配 +13.90 → 格式校正后 +1.30", 9.2, "#222"),
        ("   App.M Table 26：[不支持] detector finds the best refresh time / +0.40 establishes timing advantage", 9.2, "#222"),
        ("   App.R：97/100 梯度门槛；零测试集访问（independent checker recorded zero test-set accesses）", 9.2, "#222"),
        ("   App.S：预注册门写 'no reading'、content hash chain、70,000 ThinkLite 任务被主动弃用", 9.2, "#222"),
        ("   App.U：'Without a random-refresh control on a fixed three-window schedule ... entangled'", 9.2, "#c0392b"),
        ("", 9, "#333"),
        ("④ 双流与相图（v7 原型）", 11.2, "#8e44ad"),
        ("   App.D：完整流 196→163 触发；仅 correctness 166→155 不触发 → 触发源是辅助奖励坍缩", 9.2, "#222"),
        ("   Q.3：动态重采样检查 correctness + termination 方差、排除 format（v4 P1 口径不一致）", 9.2, "#222"),
        ("   Table 14 六行重放 6/6 一致；n_min=3 使首次触发最早在窗口 3 = 固定三窗口首换点", 9.2, "#c0392b"),
        ("", 9, "#333"),
        ("⑤ 论文给社区的可操作建议（App.B / p27）", 11.2, "#8e44ad"),
        ("   'report ... the base model at the same relaxed limit, the truncation rate of every model,", 9.2, "#222"),
        ("    and the gain at two or more limits. A gain that falls sharply with the limit is partly a gain in finishing.'", 9.2, "#222"),
        ("", 9, "#333"),
        ("MM-Vet 数据集 CC BY-NC 4.0（p23 Acknowledgments）——是数据集许可，不是论文许可", 9, "#666"),
    ]
    y = 0.985
    for text, size, color in lines:
        ax.text(0.02, y, text, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                family="monospace" if text.startswith("  ") else None)
        y -= 0.0295 if size >= 11 else 0.0256
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
def _summary_md(d: dict) -> str:
    e21, e22 = d["e21_sigma_anchor"], d["e22_dual_stream"]
    e23, e24 = d["e23_phase_diagram"], d["e24_pool_size"]
    r = R8
    L = [
        "# A-RSI v7：全文逐页闭合、σ_train 一手锚定与结构性不可分离",
        "",
        f"> 第八轮。{d['config']['n_seeds']} 个配对种子；v1–v6 的任何文件与结果均未被改动。",
        "> **边界**：解析式玩具 Learner，不含 Qwen3-VL / vLLM / 真实基准；"
        "Q.3 四种子是同一 old pool 额外 300 步的 plateau check，不是主训练臂终点方差；"
        "E24 的『全格子无法分离』是原型动力学的结构性结果，不能直接外推到真实栈。",
        "",
        "## 一句话结论",
        "",
        "**把本地 50 页 PDF 逐页提取后，前七轮的核心前提被推翻了一角：论文并非「从未给出 σ_train」——"
        "Appendix Q.3 明写了四个训练种子（+0.45 / −0.27 / −0.38 / −0.63），sd≈0.46，量级上锚定了 0.52 情景，"
        "但 n=4 的 95% CI 宽到 [0.26, 1.73]，Appendix P 又明确这些重复不估计每个策略的跨种子不确定性。"
        "同时修掉三处口径：初始池 500 / 替换池 400、57.77 是 St 而非 S0、主增益是 +3.27 而非 +3.28。"
        "原型侧最有价值的是 Appendix D 的双流重放（196→163 触发、166→155 不触发，触发源是辅助奖励坍缩）"
        "与一个结构性识别批评：n_min=3 让首次触发最早在窗口 3，恰好等于固定三窗口的首次换池点，"
        "所以 Appendix U 要的那个对照在设计上就无法把「检测器选时」与「最小观察期」分开。**",
        "",
        "## 一、第八轮一手补读：50 页里前七轮没读到的东西",
        "",
        "前七轮逐字核对的是 p1 / p13 / p14 / p30 / p31，以及 HTML 的部分附录段落。"
        "本轮把 PDF 全部 50 页提取，目录显示附录实际是 **A–V 共 22 个**（前七轮只到 P/Q）。"
        "下表只列改变结论的条目。",
        "",
        "### 1.1 推翻核心前提：Q.3 的四个训练种子（p42）",
        "",
        "> " + r["q3_plateau_seeds"]["quote"],
        "",
        f"样本 sd = **{e21['q3_sd_sample']}**，总体 sd = {e21['q3_sd_population']}，"
        f"均值 {e21['q3_mean']}；σ 的 95% CI（df=3）= **{e21['sigma_95_ci']}**。"
        f"§26 / Appendix P 的 0.52 来自四条 ladder-control 运行"
        f"（{' / '.join(str(v) for v in r['app_p_noise']['ladder_runs'])}），"
        "原文写明 **identical first-window data and seed**，是同种子下控制器变体离散度，不是跨训练种子方差。",
        "",
        "**Appendix P 的自我限定**：*" + r["app_p_noise"]["conclusion"] + "*",
        "",
        "所以准确表述是：**论文从未给出*主训练臂终点*的 σ_train；但 Q.3 给出了唯一一组跨训练种子数值，"
        "可作为量级锚点。0.52 从「凭空假设」升级为「有一手量级锚点、但区间仍很宽的情景」。**"
        "四个值三个为负、均值 −0.2075，也与 §5.3「old pool is learned out」方向一致。",
        "",
        "### 1.2 三处口径修正",
        "",
        "| 项 | 前七轮 | 一手修正 | 出处 |",
        "|---|---|---|---|",
        "| 池大小 | 一律 400 | **初始池 500**（204 geometry + 296 chart，342 题 model-rewritten wording），替换池 400；初始池与 16,000 题库分离，且**两题后来被识别为 MathVerse 配置同构** | §4 p10 / Q.3 p42 |",
        "| 基线 | 57.77 当作公开基座 | **S0 = 56.65**（公开基座），**St = 57.77**（old pool 上 100 GRPO updates 后）；摘要的 57.77→61.05 从 St 起算；Table 16 相对 S0 的总增益是 **+4.40** | Table 2 p11 / §5.2 p12 / Table 16 p30 |",
        "| 主增益 | +3.28 | **+3.27**（Table 16：差值在舍入前算）；61.05−57.77=3.28 是舍入后差值 | Table 16 p30 / Appendix C p27 |",
        "| 评分口径 | 61.05 通用 | Table 11 的 A-RSI S32 = **58.16** 是 MM-Zero 复现口径，与主表 format-corrected 61.05 不是同一评分口径，不能混用 | Appendix B p26 |",
        "| Table 12 的 +2.05 | 归因于新池 | 表注明写 *" + r["pool_sizes"]["table12_note"] + "*；「池内容 / 池大小 / 是否刷新」三件事同时改变 | Appendix C p27 |",
        "",
        "### 1.3 附录里前七轮漏掉的一手数字",
        "",
        "| 附录 | 一手数值 / 原句 | 修正 |",
        "|---|---|---|",
        f"| D · Table 13 | mv {r['table13']['mv'][0]}/{r['table13']['mv'][1]}、ref {r['table13']['ref'][0]}/{r['table13']['ref'][1]}、tab/sc/ca {r['table13']['tab_sc_ca'][0]}/{r['table13']['tab_sc_ca'][1]}、ga {r['table13']['ga'][0]}/{r['table13']['ga'][1]}（仅抽样）、**hr {r['table13']['hr'][0]}/{r['table13']['hr'][1]}** | hr 有 {r['table13']['hr_defect']}；*" + r["table13"]["quote"] + "* → 不能说「零标签歧义」 |",
        f"| G · 渲染审计 | **800 张整图逐字节复现 + 200 张 plot-region 检查**（referring-chart 整图 0/200）、OCR 表格 192/200（8 处分歧保留）、4,000 个注入缺陷全检出、1,321 个歧义注入 | 不是「1,000 张整图复现」，也不是全部语义无歧义 |",
        f"| H · Table 18 | Qwen Δ+4.70（D11 −1.20）、MiMo Δ+1.30（D11 +1.30）；原始匹配 **+5.10 / +13.90** → 格式校正 **+4.70 / +1.30** | MiMo 的 12.6 分落差说明答案提取与正确性必须分开 |",
        "| M · Table 26 | ✗「detector finds the best refresh time」、✗「+0.40 point estimate establishes a detector-timing advantage」、✗「any significant improvement; every arm was trained once」 | 前七轮的 ✗ 清单一手来源补全 |",
        "| P · 评测协议 | 22,042 题 / Macro11；Macro12 = 20,371 题；stable-format 21,415 题；114 个 yes/no sentinel；temperature 0.6、top-p 0.95；ChartQA 5% 数值容差；LJ 用 Qwen2.5-14B-Instruct、16-token 上限 | 口径分层 |",
        "| Q.3 · 优化细节 | FSDP2 + colocated vLLM、lr 1e-6、每窗 100 updates、8 rollouts、4096 响应上限、50 batches / 3200 响应、clip 0.2、无 KL；**动态重采样检查 correctness + termination 方差、排除 format、最多 6 轮** | v4 P1 用 full_rewards（含 format）与论文口径不一致 |",
        "| R · 健康门 | ≥97/100 有限非零梯度、权重中位相对变化阈值 3.69e−5、六个连续 batch 含零优势组即中止；**independent checker recorded zero test-set accesses** | 零泄漏有一手验证 |",
        "| S · 工程笔记 | 预注册健康检查写「no reading」且不事后放宽、content hash chain 取代 1 秒文件时间戳、首版冻结重建为 sagpd2、**70,000 条 ThinkLite 任务在下载前被弃用** | 复现纪律 |",
        "| T · MM-Zero 复现 | 59% retained 的出处；作者**主动撤回**「MM-Zero 损害已答对题」的指控（加零效应基线后为 +2.0）；16k 公平预算对照未跑 | 前七轮「59% 可比性待核对」闭合 |",
        "| U · Limitations | *" + r["app_u_timing"] + "* | E17 / E24 最直接的一手依据 |",
        "| B · 实用建议 | *" + r["practical_recommendation"] + "* | 论文自己给社区的可操作规范 |",
        "| p23 · Acknowledgments | *" + r["mmvet_license"] + "* | 是**数据集**许可，不是论文许可，不能用来闭合 abs 页 License 字段 |",
        "",
        "### 1.4 设计演化 Table 20（p35，全新）",
        "",
        "| | v1 | v2 | v3（本论文） |",
        "|---|---|---|---|",
        "| 谁写题 | 模型快照 + 程序算答案 | 纯程序 | 纯程序 |",
        "| 池 | 300 行（225 共享 + 75 新） | 每窗 400 新题 | 400 题，检测器触发才换 |",
        "| 选题 | 控制器挑难度层 | frontier 层 | **随机（固定族配额）** |",
        "| 时机 | 每 2 窗 | 每窗 | 日志检测器 |",
        "| 难度层 | 状态空间 + 控制器 | 控制 + 诊断 | **仅诊断与报告** |",
        "| 健康门 | ≥99/100 | ≥99/100 | ≥97/100 |",
        "| 被替换原因 | 部分替换输给不替换；模型选题输给随机 | 检测器+随机只用 1/4 数据；frontier 第三次输给随机 | 最终 |",
        "",
        "**这是「为什么随机赢」的一手历史**：frontier 三次输给随机；v3 的难度层退到仅诊断。"
        "Table 22 还给出「多数 curriculum gains 其实是终止效应」：4096 截断答案用 16k 重生成后，"
        "Uniform−state-selected 从 +0.74 掉到 +0.08、Tool-assisted−plain 从 +1.26 掉到 −0.13，"
        "而 Chains−St 保持 +1.18→+1.17。**这是 v4/v5「完成率红利」论的一手源头**。",
        "",
        "## 二、E21 σ_train 一手锚定与功效曲线重算",
        "",
        "| σ 口径 | 值 | 说明 |",
        "|---|---:|---|",
    ]
    for k, v in e21["scenarios"].items():
        L.append(f"| `{k}` | {v} | {'v5/v6 原情景' if k.startswith('v5') else 'Q.3 或 §26 一手'} |")
    L += [
        "",
        f"小样本修正：σ 由 n=4 估计时用 t(df=3) 临界值 **{e21['t_crit_df3']}** 而不是 z=1.96。"
        "代表性差值：",
        "",
        "| 差值 | δ | n@0.52(z) | n@Q3(z) | n@Q3(t) |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in e21["power_table"][:6]:
        L.append(f"| {row['label']} | {row['delta']:+.4f} | "
                 f"{row['v5_v6_scenario_0.52']:,} | "
                 f"{row['Q3_anchor_sample_sd']:,} | {row['Q3_anchor_t_df3']:,} |")
    L += [
        "",
        "**换 σ 口径不改结论**：主增益在任何口径下每臂 1–2 次即可检出；"
        "MiMo 的 +0.18 需要 112–215 次，+0.02 需要 9,000–17,394 次；"
        "所有 <0.5 的机制级差值仍不可测。这与 v5 E12、v6 E20 完全一致，"
        "但功效分析不再是纯粹凭空假设。",
        "",
        "## 三、E22 双流信号：辅助奖励坍缩才是触发源",
        "",
        "| 流 | 第一窗口 U | 第三窗口 U | 保留率 | Δa | Eq.4 |",
        "|---|---:|---:|---:|---:|---|",
        f"| 完整奖励 | {e22['full_stream']['U_first']} | {e22['full_stream']['U_last']} | "
        f"{e22['full_stream']['retention']} | {e22['observed_acc_delta']} | "
        f"**触发**（{e22['full_stream']['replay']['reason']}） |",
        f"| 仅 correctness variation | {e22['correctness_only_stream']['U_first']} | "
        f"{e22['correctness_only_stream']['U_last']} | "
        f"{e22['correctness_only_stream']['retention']} | {e22['observed_acc_delta']} | "
        f"**不触发**（{e22['correctness_only_stream']['replay']['reason']}） |",
        "",
        "> " + e22["paper_quote"],
        "",
        "分解后很清楚：辅助奖励在第一窗口多贡献 **30** 个信号题（196−166），第三窗口只剩 **8** 个"
        "（163−155），保留 26.7%；而 correctness-only 部分几乎没衰减（166→155，93.4%）。"
        f"在 {e22['aux_grid']['n_cells']} 个 (aux_first, aux_last) 格子里 "
        f"{e22['aux_grid']['n_fire']} 个触发，论文观测点 (30, 8) 落在触发区。",
        "",
        "**口径对齐**：Q.3 明写 *" + e22["resampling_quote"] + "*"
        "——v6 E19 把 λ_stop 接到动态组存活的方向是对的，但 v4 P1 用含 format 的 "
        "`full_rewards` 方差与论文「排除 format」不一致；应新增 correctness+termination 第三流。",
        "",
        "## 四、E23 Table 14 六行全重放与 (ρ,η) 相图",
        "",
        f"默认 (ρ=0.85, η=0.10) 下 **{e23['matches_table14']}** 与论文 Action 一致：",
        "",
        "| 模型 | 阶段 | U 首→末 | 保留率 | Δa(pp) | U 分支 | acc 分支 | 论文 Action |",
        "|---|---|---:|---:|---:|---|---|---|",
    ]
    for r_ in e23["default_replay"]:
        L.append(f"| {r_['model']} | {r_['pool']} | {r_['U_first']}→{r_['U_last']} | "
                 f"{r_['retention']:.2%} | {r_['d_acc_pp']:.2f} | "
                 f"{'✓' if r_['by_u'] else '✗'} | {'✓' if r_['by_acc'] else '✗'} | "
                 f"{r_['paper_action']} ({r_['record']}) |")
    L += [
        "",
        "Qwen 三行都是**仅 U 分支**触发（Δa 7.00 / 9.47 / 6.59 全部 < 10），"
        "MiMo 前两行**双条件都满足**（+14.28 / +14.50），MiMo 末行两条件都不满足故保留——"
        "逐字验证了 Appendix D 的三句原话。",
        "",
        f"相图 {e23['n_cells']} 格：{e23['n_divergent_cells']} 格与固定三窗口有分化、"
        f"{e23['n_all_six_refresh']} 格六行全替换。分化只能来自 MiMo 末阶段，"
        f"解析边界是 ρ ≥ {e23['analytic_boundaries']['rho_for_mimo_last_U_fire']} "
        f"或 η ≤ {e23['analytic_boundaries']['eta_for_mimo_last_acc_fire']}。"
        "**五个真正执行过的决策在默认参数下与固定三窗口完全相同**；"
        "唯一差异来自未执行的 offline replay。这比 v6 的「A-RSI ≡ Fixed-3」更精确。",
        "",
        "## 五、E24 池规模相图与结构性不可分离",
        "",
        f"论文实际设置是**初始池 500、替换池 400**，而 v1–v6 原型一律用 400。"
        f"在 {e24['n_cells']} 个（池规模 × 衰减率）格子里，{e24['n_identical_to_fixed3']} 个"
        f"仍与 Fixed-3 完全相同，{e24['n_nonzero_diff']} 个出现非零端点差，"
        f"首次刷新窗口的可取值只有 **{e24['first_refresh_values']}**。",
        "",
        "**本轮最关键的识别批评**：Eq.(4) 的 n_min=3、ℓ=2 规定第一次可判定就在窗口 3，"
        "而固定三窗口的首次换池点恰也是 3。所以 Appendix U 要的 "
        "*random-refresh control on a fixed three-window schedule* "
        "本身就是一个与检测器下界对齐的对照——**两臂在设计上无法把「检测器选时」与"
        "「最小观察期」分开**。要真正检验选时，固定窗口对照必须把首次换池点移到 3 之外"
        "（2 / 4 / 5）或随机化刷新时刻。",
        "",
        "> " + e24["prototype_limitation"],
        "",
        "Table 12 的 +2.05 还同时改了池内容、池大小（500→400）与是否刷新三件事，"
        "论文原句：*" + e24["table12_confound"]["quote"] + "*",
        "",
        "## 六、对前七轮结论的更新",
        "",
        "**被推翻 / 修正**",
        "",
        "| 前七轮表述 | 本轮修正 |",
        "|---|---|",
        "| 「论文从未给出 σ_train，0.52 纯粹是情景假设」 | Q.3 给了四个训练种子（sd 0.4635，95% CI [0.263, 1.728]）；0.52 是同种子控制器变体 sd；是**量级锚点**而非主训练臂 σ_train |",
        "| 「池一律 400」 | 初始池 **500**、替换池 400；+2.05 同时改变池大小 |",
        "| 「57.77 是公开基线」 | 57.77 是 **St**（100 GRPO updates 后），S0 = 56.65；相对 S0 总增益 +4.40 |",
        "| 「主增益 +3.28」 | 论文 Table 16 写 **+3.27**（舍入前算差值） |",
        "| 「1000 题独立审计 = 全部答案一致」 | 那是 Appendix F 的 1,000 题子集；全库 Table 13 里 hr **1,922/1,927** 有 5 个并列歧义；App.G 是 800 整图 + 200 plot-region |",
        "| 「附录到 P/Q」 | 实际 **A–V 共 22 个** |",
        "| 「MM-Zero 59% 可比性待核对」 | Appendix T 给出一手出处；且作者主动撤回过一项指控 |",
        "| 「License 完全无一手材料」 | p23 有 MM-Vet 数据集 CC BY-NC 4.0，但**不是论文许可**，仍不能闭合 abs 页字段 |",
        "| 「v4 P1 双流日志口径正确」 | Q.3 明确动态重采样排除 format、检查 correctness+termination；原型需新增第三流 |",
        "| 「A-RSI ≡ Fixed-3 是特定参数下的巧合」 | 32 格全重合；根因是 **n_min=3 让首次触发最早在窗口 3**，与固定三窗口首换点对齐 |",
        "",
        "**被强化**：§23 ✗「最优刷新时机未被证明」（Table 26 一手全表）、"
        "Appendix U 固定窗口对照缺口、§31 每臂一次、§26 噪声标尺、"
        "v5 E12 功效分析、v6 E20「Holm 后只剩主增益」、v6 E19 的 λ_stop 修复方向、"
        "v5 E13 兜底口径（Appendix S「no reading」一手对应）。",
        "",
        "**仍无法闭合**：`.tex` 机构细分、Vision-Zero 独立书目行、主训练臂终点的实测 σ_train、"
        "v2 / Comments / Journal-ref / License（论文许可）/ endorsers / 会议 venue、"
        "GPU 型号与成本、项目仓库代码、社区独立复现。",
        "",
        "## 七、下一步（按优先级重排）",
        "",
        "1. **把固定窗口对照的首次换池点移出窗口 3**：Fixed-2 / Fixed-4 / Fixed-5 与随机化时刻，"
        "每臂 ≥3 seeds。这是绕开 n_min=3 结构混淆的唯一办法，也是 Appendix U 真正需要的实验。",
        "2. **实测主训练臂终点的 σ_train**：Q.3 的四种子不是主臂终点；需在真实栈上跑 ≥3 独立训练臂，"
        "把 E21 的区间收窄。",
        "3. **三因素拆解 Table 12 的 +2.05**：{池内容} × {池大小 400/500} × {触发/固定}，"
        "每个单元 ≥3 seeds，主终点 S23 与 S32。",
        "4. **新增 correctness+termination 第三流日志**：按 Q.3 口径排除 format，重跑 v4 P1 与 v6 E19。",
        "5. **把论文 pending 的 ±λ_stop 分叉做完**（8192 / 16384 双预算、1000 题固定框）。",
        "6. 引用审计四层分级、`.tex` 与剩余元数据清理。",
        "",
        "## 八、工程产物与复跑",
        "",
        "```bash",
        "python test_prototype.py   # 54 项",
        "python test_v3.py          # 47 项",
        "python test_v4.py          # 61 项",
        "python test_v5.py          # 67 项",
        "python test_v6.py          # 65 项",
        "python test_v7.py          # v7 自检",
        "python main_v7.py          # 产出 results/v7/",
        "python config_lock.py      # 一手事实自检",
        "```",
        "",
        "`results/v7/` 含 5 张图、`metrics_v7.json`、`summary_v7.md`、`dashboard_v7.html`。"
        "`config_lock.py` 已扩到第八轮事实。",
        "",
        "## 九、来源",
        "",
        "- **一手**：`https://arxiv.org/pdf/2610.38568v1`（本地 50 页，PyMuPDF 全部逐页提取；"
        "本轮重点 p2/3/10/11/12/23/26/27/28/29/32/33/35/38/40/41/42/43/44/45）；"
        "用户提供的 abs 页一手文本。",
        "- `A_RSI_第八轮_全文逐页闭合与口径再校订.md`（本轮一手校订附录）。",
        "- `A_RSI_第七轮_文献与元数据收口.md`、`A_RSI_第七轮_正文补读与文献校订.md`、"
        "`A_RSI_v6_正文补读与固定窗口对照.md`。",
        "- 前七轮本地报告与 `results/*/metrics*.json`。",
        "- 本轮原型数值全部来自 `results/v7/metrics_v7.json`，可本地复跑。",
        "",
        "> 带「论文 / §xx / Appendix X」前缀的数字来自 arXiv 一手页面；带「原型 / v7」前缀的数字来自本地代码。"
        "Q.3 四种子是 plateau check，不是主训练臂终点方差。",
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
    e21, e22 = d["e21_sigma_anchor"], d["e22_dual_stream"]
    e23, e24 = d["e23_phase_diagram"], d["e24_pool_size"]
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>A-RSI 原型 v7 · 全文逐页闭合与结构性不可分离</title><style>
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
<header><h1>A-RSI 原型 v7 · 全文 50 页逐页闭合与结构性不可分离</h1>
<p>{d['config']['n_seeds']} 配对种子 · E21 σ 锚定 · E22 双流 · E23 相图 · E24 池规模</p></header>
<div class="wrap">
<div class="hl"><b>本轮最重要：</b>① 全文逐页提取推翻了前七轮的核心前提——Q.3 明写四个训练种子
(+0.45/−0.27/−0.38/−0.63)，sd≈0.46，0.52 从「凭空假设」升级为「有一手量级锚点、但 95% CI 宽到 [0.26,1.73] 的情景」。
② 三处口径修正：初始池 <b>500</b> / 替换池 400；57.77 是 <b>St</b> 而非 S0；主增益是 <b>+3.27</b> 而非 +3.28。
③ Appendix D 双流重放：完整流 196→163 触发、仅 correctness 166→155 不触发，<b>触发源是辅助奖励坍缩</b>。
④ Table 14 六行重放 {e23['matches_table14']} 一致。⑤ <b>n_min=3 让首次触发最早在窗口 3，恰等于固定三窗口首换点</b>——
Appendix U 要的对照在设计上就无法分离「选时」与「最小观察期」。</div>
<div class="tabs">{tabs}</div>{panes}
<div class="card"><h3>关键数值</h3><table>
<tr><th>项</th><th>值</th></tr>
<tr><td>Q.3 四种子 sd / 95% CI</td><td>{e21['q3_sd_sample']} / {e21['sigma_95_ci']}</td></tr>
<tr><td>§26 ladder sd（同种子变体）</td><td>{e21['app_p_ladder_sd']}</td></tr>
<tr><td>主增益所需 n/臂（0.52 → Q.3 → t(df=3)）</td><td>{e21['power_table'][0]['v5_v6_scenario_0.52']} → {e21['power_table'][0]['Q3_anchor_sample_sd']} → {e21['power_table'][0]['Q3_anchor_t_df3']}</td></tr>
<tr><td>E22 触发格 / 总格</td><td>{e22['aux_grid']['n_fire']}/{e22['aux_grid']['n_cells']}</td></tr>
<tr><td>E23 Table 14 重放一致</td><td>{e23['matches_table14']}；相图 {e23['n_divergent_cells']}/{e23['n_cells']} 格分化</td></tr>
<tr><td>E24 与 Fixed-3 相同格</td><td>{e24['n_identical_to_fixed3']}/{e24['n_cells']}；首次刷新窗只有 {e24['first_refresh_values']}</td></tr>
</table></div>
<div class="note"><b>限定：</b>Q.3 四种子是同一 old pool 额外 300 步的 plateau check，不是主训练臂终点方差；
Appendix P 明确现有重复不估计每个策略的跨种子不确定性；E24「全格子无法分离」是原型动力学结构性结果，不外推到真实栈。</div>
<div class="card"><h3>复跑</h3><p><code>python test_prototype.py</code> · <code>python test_v3.py</code> ·
<code>python test_v4.py</code> · <code>python test_v5.py</code> · <code>python test_v6.py</code> ·
<code>python test_v7.py</code> · <code>python main_v7.py</code> · <code>python config_lock.py</code></p></div>
</div><script>
function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}
</script></body></html>"""
    with open(os.path.join(outdir, "dashboard_v7.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI prototype v7")
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--outdir", default=os.path.join(HERE, "results", "v7"))
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print(f"[1/4] running v7 matrix ({args.seeds} paired seeds) ...")
    d = run_all_v7(n_seeds=args.seeds)
    problems = validate_paper()
    if problems:
        raise RuntimeError("paper config self-check failed: " + "; ".join(problems))
    print("[2/4] plotting ...")
    figs = [
        ("figure_sigma_anchor.png", "E21 σ_train 一手锚定"),
        ("figure_dual_stream.png", "E22 双流信号"),
        ("figure_phase_diagram.png", "E23 Table 14 相图"),
        ("figure_pool_size.png", "E24 池规模与结构性不可分离"),
        ("figure_round8_evidence.png", "第八轮全文逐页证据卡"),
    ]
    _fig_e21(d, os.path.join(outdir, figs[0][0]))
    _fig_e22(d, os.path.join(outdir, figs[1][0]))
    _fig_e23(d, os.path.join(outdir, figs[2][0]))
    _fig_e24(d, os.path.join(outdir, figs[3][0]))
    _fig_evidence(os.path.join(outdir, figs[4][0]))
    print("[3/4] writing results ...")
    with open(os.path.join(outdir, "metrics_v7.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "summary_v7.md"), "w", encoding="utf-8") as f:
        f.write(_summary_md(d))
    _dashboard(outdir, figs, d)

    e21, e22 = d["e21_sigma_anchor"], d["e22_dual_stream"]
    e23, e24 = d["e23_phase_diagram"], d["e24_pool_size"]
    print("\n=== v7 summary ===")
    print(f"  paper config self-check        : PASS ({len(PAPER)} locked facts)")
    print(f"  E21 Q.3 sd / 95% CI           : {e21['q3_sd_sample']} / {e21['sigma_95_ci']}")
    print(f"  E22 full fires / corr fires   : "
          f"{e22['full_stream']['replay']['fired']} / "
          f"{e22['correctness_only_stream']['replay']['fired']}")
    print(f"  E23 Table 14 matches          : {e23['matches_table14']}")
    print(f"  E24 identical to Fixed-3      : "
          f"{e24['n_identical_to_fixed3']}/{e24['n_cells']}")
    print(f"  outputs -> {outdir}")
    ok = (e22["full_stream"]["replay"]["fired"]
          and not e22["correctness_only_stream"]["replay"]["fired"]
          and e23["matches_table14"] == "6/6"
          and e24["n_identical_to_fixed3"] == e24["n_cells"]
          and 0.25 < e21["q3_sd_sample"] < 0.55)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
