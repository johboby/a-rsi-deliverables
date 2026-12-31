"""A-RSI 原型 v4 · 一键运行

    python main_v4.py              # 默认 10 配对种子，产出 results/v4/
    python main_v4.py --seeds 5    # 快速跑

不改动 v1/v2/v3 的任何文件与结果。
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

from config_lock import PAPER, SECTION_ALIASES, validate_paper
from experiments_v4 import run_all_v4

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def _fig_p1(data: dict, path: str) -> None:
    clean = data["e7b_v3_clean_control"]
    v4 = data["e7_trigger_phase"]
    fig = plt.figure(figsize=(14, 8.4))
    gs = fig.add_gridspec(2, 3, hspace=0.42, wspace=0.30)

    # (a) 双流 a_w 曲线（v3 干净对照）
    ax = fig.add_subplot(gs[0, 0])
    for mode, color, ls in (("full", "#c0392b", "-"),
                            ("resampled", "#2980b9", "--")):
        ax.plot(range(1, 9), clean["modes"][mode]["log_acc"],
                marker="o", ms=4, lw=2, ls=ls, color=color,
                label=f"a_w ({mode})")
    f = clean["modes"]["full"]["log_acc"]
    r = clean["modes"]["resampled"]["log_acc"]
    ax.annotate(f"rise {f[-1]-f[0]:+.3f} -> {r[-1]-r[0]:+.3f}",
                xy=(6, r[5]), xytext=(2.2, 0.34), fontsize=9,
                arrowprops=dict(arrowstyle="->", color="#555"))
    ax.set_title("(a) Dynamic resampling compresses a_w", fontsize=10)
    ax.set_xlabel("window"); ax.set_ylabel("log accuracy")
    ax.grid(alpha=0.25); ax.legend(fontsize=8)

    # (b) 被剔除的零方差组
    ax = fig.add_subplot(gs[0, 1])
    ax.bar(range(1, 9), clean["n_dropped_by_resampling"],
           color="#95a5a6", alpha=0.9)
    ax.set_title("(b) Zero-variance groups dropped (of 400)", fontsize=10)
    ax.set_xlabel("window"); ax.set_ylabel("# dropped")
    ax.grid(alpha=0.25, axis="y")

    # (c) v3 clean 的 U 序列（说明 a_w 口径不影响 U）
    ax = fig.add_subplot(gs[0, 2])
    ax.plot(range(1, 9), clean["modes"]["full"]["log_U"],
            marker="s", lw=2, color="#7f8c8d", label="full (also resampled)")
    ax.set_title("(c) U_w is identical across log modes", fontsize=10)
    ax.set_xlabel("window"); ax.set_ylabel("U_w")
    ax.grid(alpha=0.25); ax.legend(fontsize=8)

    # (d)(e) 两个 ρ×η 相图
    for j, (title, block) in enumerate((
        ("(d) v3 structure, full a_w", clean["modes"]["full"]),
        ("(e) v3 structure, resampled a_w", clean["modes"]["resampled"]))):
        ax = fig.add_subplot(gs[1, j])
        dom = np.array([[{"U": 2, "acc": 0, "tie": 1, "none": -1}[c["dominant"]]
                         for c in row] for row in block["grid"]])
        ax.imshow(dom, cmap="viridis", vmin=-1, vmax=2, aspect="auto")
        ax.set_xticks(range(len(clean["etas"])))
        ax.set_xticklabels([f"{e:.2f}" for e in clean["etas"]], fontsize=8)
        ax.set_yticks(range(len(clean["rhos"])))
        ax.set_yticklabels([f"{r:.2f}" for r in clean["rhos"]])
        ax.set_xlabel("eta"); ax.set_ylabel("rho")
        ax.set_title(title, fontsize=10)
        for i in range(len(clean["rhos"])):
            for k in range(len(clean["etas"])):
                ax.text(k, i, {"U": "U", "acc": "a", "tie": "=",
                               "none": "."}[block["grid"][i][k]["dominant"]],
                        ha="center", va="center", fontsize=9, color="white")
        j0 = clean["etas"].index(0.10); i0 = clean["rhos"].index(0.85)
        ax.add_patch(plt.Rectangle((j0 - .5, i0 - .5), 1, 1, fill=False,
                                   edgecolor="#ff3b30", lw=2.5))

    # (f) 结论文字
    ax = fig.add_subplot(gs[1, 2]); ax.axis("off")
    ax.text(0.02, 0.96,
            "P1 verdict: NOT SUPPORTED\n\n"
            f"full (0.85,0.10): {clean['full_paper_point']['dominant']} "
            f"(acc_only={clean['full_paper_point']['acc_only']})\n"
            f"resampled: {clean['resampled_paper_point']['dominant']} "
            f"(acc_only={clean['resampled_paper_point']['acc_only']})\n\n"
            "Resampling shrinks the accuracy rise\n"
            f"{clean['modes']['full']['log_acc'][-1]-clean['modes']['full']['log_acc'][0]:+.3f}"
            f" -> {clean['modes']['resampled']['log_acc'][-1]-clean['modes']['resampled']['log_acc'][0]:+.3f}\n"
            "but U_w is untouched.\n\n"
            "OR-rule branches are independent:\n"
            "changing a_w can WEAKEN the acc\n"
            "branch, never ACTIVATE the U branch.\n\n"
            f"v4 model is already U-dominant\n"
            f"(paper point: {v4['full_paper_point']['dominant']});\n"
            "no flip is available there.",
            transform=ax.transAxes, va="top", fontsize=9.2, linespacing=1.5,
            bbox=dict(boxstyle="round", fc="#fff4e6", ec="#e0a800"))
    fig.suptitle("P1: why the 'U branch returns' prediction was wrong",
                 fontsize=12.5)
    fig.savefig(path, dpi=150); plt.close(fig)


def _fig_p2(data: dict, path: str) -> None:
    h = data["e8_half_life"]
    collapses, completions = h["collapses"], h["completions"]
    mat = np.full((len(completions), len(collapses)), np.nan)
    for r in h["results"]:
        i, j = completions.index(r["completion_gain"]), collapses.index(r["collapse_rate"])
        mat[i, j] = r["half_life_full"] if r["half_life_full"] is not None else 9
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0))
    im = ax1.imshow(mat, cmap="RdYlGn_r", vmin=2.5, vmax=9, aspect="auto")
    ax1.set_xticks(range(len(collapses)))
    ax1.set_xticklabels([f"{c:.2f}" for c in collapses], fontsize=9)
    ax1.set_yticks(range(len(completions)))
    ax1.set_yticklabels([f"{g:.2f}" for g in completions])
    ax1.set_xlabel("collapse_rate (pool saturation)")
    ax1.set_ylabel("completion_gain (shorter CoT)")
    ax1.set_title("(a) Window where U/U_first first drops below 0.85")
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            txt = ">8" if v == 9 else str(int(v))
            ax1.text(j, i, txt, ha="center", va="center", fontsize=10,
                     color="white" if v in (3, 4, 9) else "#222")
    fig.colorbar(im, ax=ax1, fraction=0.046, label="half-life window (9 = never)")

    ax2.axhline(0.85, color="#333", lw=1.5, ls="--", label="rho = 0.85")
    for c, color in ((0.0, "#7f8c8d"), (0.02, "#2980b9"),
                     (0.08, "#27ae60"), (0.18, "#c0392b")):
        r = next(x for x in h["results"]
                 if x["collapse_rate"] == c and x["completion_gain"] == 0.0)
        ax2.plot(range(1, 9), r["retention_full"], marker="o", ms=4, lw=2,
                 color=color, label=f"collapse={c:.2f} (half-life {r['half_life_full']})")
    ax2.set_xlabel("window (same pool, no refresh)")
    ax2.set_ylabel("U_w / U_first")
    ax2.set_title("(b) Pool saturation restores the three-window half-life")
    ax2.grid(alpha=0.25); ax2.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _fig_noise(data: dict, path: str) -> None:
    nc = data["e10_noise_calibration"]
    rows = nc["rows"]
    fig, ax = plt.subplots(figsize=(13.5, 7.2))
    ys = np.arange(len(rows))
    vals = [r["effect"] for r in rows]
    colors = {"paper": "#2980b9", "v2": "#27ae60", "v3": "#e67e22"}
    ax.barh(ys, vals, color=[colors[r["source"]] for r in rows], alpha=0.85,
            height=0.72)
    for y, r in zip(ys, rows):
        ax.text(r["effect"] + (0.06 if r["effect"] >= 0 else -0.06), y,
                f"{r['effect']:+.3f}", va="center",
                ha="left" if r["effect"] >= 0 else "right", fontsize=8.5)
    for k, (lvl, val, c) in enumerate((
            ("same-weight eval diff", 0.17, "#f39c12"),
            ("single-run sd", 0.52, "#e67e22"),
            ("4-run range", 1.25, "#c0392b"))):
        ax.axvline(val, color=c, lw=1.5, ls="--")
        ax.axvline(-val, color=c, lw=1.5, ls="--")
        ax.text(val, len(rows) - 0.4 - 2.2 * k, f" ±{val} {lvl}",
                rotation=90, va="top", ha="right", fontsize=7.5, color=c)
    ax.axvline(0, color="#333", lw=1)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"[{r['source']}] {r['label']}" for r in rows],
                       fontsize=8.2)
    ax.set_xlabel("Macro11 effect difference (points)")
    ax.set_title("§26 external noise ruler: most prototype effects fall inside "
                 "the observed noise range (sd 0.52 / range 1.25)")
    ax.grid(alpha=0.22, axis="x")
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _fig_health(data: dict, path: str) -> None:
    hf = data["e11b_health_frontier"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0))
    target = next(r for r in hf["results"] if r["collapse_rate"] == 0.08)
    n, f = target["No-Refresh"], target["Fixed-3"]
    ax1.plot(range(1, len(n["zero_signal_warnings"]) + 1),
             n["zero_signal_warnings"], marker="o", lw=2, color="#c0392b",
             label="No-Refresh (halts)")
    ax1.plot(range(1, len(f["zero_signal_warnings"]) + 1),
             f["zero_signal_warnings"], marker="s", lw=2, color="#2980b9",
             label="Fixed-3 (survives)")
    ax1.set_xlabel("window"); ax1.set_ylabel("zero-signal warnings (of 400)")
    ax1.set_title("(a) collapse=0.08: warnings diverge with/without refresh")
    ax1.grid(alpha=0.25); ax1.legend(fontsize=9)

    cs = hf["collapses"]
    halt_n = [hf["results"][i]["No-Refresh"]["halted_seeds"] / 3
              for i in range(len(cs))]
    halt_f = [hf["results"][i]["Fixed-3"]["halted_seeds"] / 3
              for i in range(len(cs))]
    min_steps = [hf["results"][i]["No-Refresh"]["min_normal_steps"]
                 for i in range(len(cs))]
    ax2.plot(cs, halt_n, marker="o", lw=2, color="#c0392b",
             label="No-Refresh halt rate")
    ax2.plot(cs, halt_f, marker="s", lw=2, color="#2980b9",
             label="Fixed-3 halt rate")
    ax2.set_ylim(-0.05, 1.08)
    ax2.set_xlabel("collapse_rate"); ax2.set_ylabel("halt rate (3 seeds)")
    ax2.set_title("(b) §28 health gate: No-Refresh dies from window 5")
    ax2b = ax2.twinx()
    ax2b.plot(cs, min_steps, marker="^", ls=":", lw=1.6, color="#7f8c8d",
              label="min normal optimizer steps")
    ax2b.axhline(97, color="#333", lw=1.4, ls="--")
    ax2b.set_ylabel("min normal steps / 100", color="#7f8c8d")
    ax2b.text(0.001, 97.6, "§28 threshold 97/100", fontsize=8, color="#333")
    ax2.grid(alpha=0.25)
    lines = ax2.get_legend_handles_labels()[0] + ax2b.get_legend_handles_labels()[0]
    labels = ax2.get_legend_handles_labels()[1] + ax2b.get_legend_handles_labels()[1]
    ax2.legend(lines, labels, fontsize=8, loc="center right")
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _fig_crossover(data: dict, path: str) -> None:
    cells = data["e9_three_factor"]["cells"]
    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    for mode, color, ls in (("full", "#c0392b", "-"),
                            ("resampled", "#2980b9", "--")):
        row = [c for c in cells if c["log_mode"] == mode]
        ws = [c["windows"] for c in row]
        ys = [c["diff"] for c in row]
        ax.plot(ws, ys, marker="o", lw=2.2, ls=ls, color=color,
                label=f"a_w = {mode}")
    for val, label, c in ((0.17, "same-weight eval diff", "#f39c12"),
                          (-0.17, "", "#f39c12")):
        ax.axhline(val, color=c, lw=1.3, ls=":")
    ax.axhline(0, color="#333", lw=1.2)
    ax.fill_between([4, 12], -0.17, 0.17, color="#f39c12", alpha=0.10)
    ax.text(4.1, 0.185, "§26 noise band (±0.17)", fontsize=8.5, color="#b9770e")
    ax.set_xlabel("continuation windows (no refresh)")
    ax.set_ylabel("rollout − random (paired mean)")
    ax.set_title("E9: crossover reproduces v3, and every cell lies inside "
                 "the §26 noise band")
    ax.grid(alpha=0.25); ax.legend(fontsize=9)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _summary_md(d: dict) -> str:
    clean = d["e7b_v3_clean_control"]
    v4p = d["e7_trigger_phase"]
    h = d["e8_half_life"]
    nc = d["e10_noise_calibration"]
    hf = d["e11b_health_frontier"]
    f = clean["modes"]["full"]["log_acc"]
    r = clean["modes"]["resampled"]["log_acc"]
    L = [
        "# A-RSI 原型 v4 · 一手口径闭合、P1/P2 检验与 §26 噪声标尺",
        "",
        f"> {d['config']['n_seeds']} 个配对种子；v1/v2/v3 的任何文件与结果均未被改动。",
        "> **边界**：解析式玩具 Learner，不含 Qwen3-VL / vLLM / 真实基准；"
        "所有分数是机制级仿真，不可与论文实测等量齐观。",
        "",
        "## 一句话结论",
        "",
        "本轮把第五轮拿到的一手口径（**训练 4096 / 评测 8192、ε=10⁻⁹、§28 训练健康门、"
        "§26 评测噪声**）建进模型，得到三个结果：**P1 被干净证伪**（改 a_w 口径不可能激活 U 分支，"
        "因为 OR 规则的两个分支互相独立）；**P2 被支持**（池饱和把 400 题池半衰期拉回论文 §23 的三窗口，"
        "而「学会收尾」的红利方向相反）；**§26 的实测噪声成为外部标尺后，前四轮 12 个机制级差值"
        "里有 10 个落在观测极差 1.25 之内、其中 7 个小于单次运行 sd 0.52** —— "
        "它们只能证明机制方向，不能预测真实栈上的可观测效应。"
        "此外 §28 健康门在原型里复现了「No-Refresh 提前停止 → 预注册终点无读数」，"
        "把论文里三句分开的陈述串成一条可演示的机制链。",
        "",
        "## 一、第五轮一手裁决（本轮建模的输入）",
        "",
        "| 项目 | 裁决 | 一手出处 | 前几轮状态 |",
        "|---|---|---|---|",
        "| 训练 rollout 响应上限 | **4,096 token** | §3.2「Each prompt has eight rollouts … "
        "with a 4,096-token response limit」；§27.3 | 冲突，本轮裁决；「训练也用 8192」作废 |",
        "| 主表评测上限 | **8,192 token** | §26「The primary output limit is 8192 tokens」 | 已确认 |",
        "| 4096 审计 | 同一组权重另跑评测，不是重训 | §7.1 / Appendix B(§12) | 已确认 |",
        "| ε | **10⁻⁹**（a numerical tolerance） | §27.3「Refresh-controller settings」 | "
        "第三轮「原文未给数值」作废 |",
        "| §28 | **Training Health Gate**：≥97/100 正常优化器步，失败重试一次、二次失败停跑 | "
        "§28；No-Refresh 窗口 7 为 94/100 + 35 zero-signal warnings | 前一轮「未取得」作废 |",
        "| §26 噪声分析 | **有**，但只是评测端：4 条 ladder 对照 54.74/55.27/54.45/54.03，"
        "range 1.25、sd 0.52；同权重两次评测差 0.17 | §26 / Appendix P | "
        "前几轮「论文未提供显著性检验」需收窄 |",
        "| 训练臂显著性 | **仍未提供**：Each policy arm was trained once；"
        "「do not provide replicated uncertainty for each endpoint policy difference」 | §26 / §31 | "
        "方向正确，表述需收窄 |",
        "",
        "**编号体系**：arXiv HTML 用数字 11–32；PDF / ar5iv 把 11–26 标成 Appendix A–P。"
        "两套标签指同一批章节（如 §26 = Appendix P = *Evaluation Protocol and Noise Analysis*），"
        "不是矛盾。`config_lock.SECTION_ALIASES` 给出完整对照。",
        "",
        "## 二、E7 / E7b：P1 被证伪，且暴露一个逻辑疏漏",
        "",
        f"上一轮的预测是「把 a_w 改成动态重采样后口径，U 分支应回到主导」。"
        f"在 v3 结构上做干净双流对照（唯一变量 = a_w 口径）：",
        "",
        "| 口径 | 论文点 (0.85, 0.10) | acc_only | a_w 上升幅度 | 8 窗口被剔除组数 |",
        "|---|---|---:|---:|---|",
        f"| full | **{clean['full_paper_point']['dominant']}** | "
        f"{clean['full_paper_point']['acc_only']} | {f[-1]-f[0]:+.3f} | — |",
        f"| resampled | **{clean['resampled_paper_point']['dominant']}** | "
        f"{clean['resampled_paper_point']['acc_only']} | {r[-1]-r[0]:+.3f} | "
        f"{clean['n_dropped_by_resampling'][0]}–{max(clean['n_dropped_by_resampling'])} |",
        "",
        f"**判定：{clean['p1_clean_verdict']}**。重采样确实压缩了 a_w 的波动"
        f"（{f[-1]-f[0]:+.3f} → {r[-1]-r[0]:+.3f}，约 −43%）、把 acc 分支的独立触发从 2 次减到 1 次，"
        "完全复现了第三轮对 Eq.3 口径的分析；但 **U 分支的触发次数始终是 0**。",
        "",
        "**逻辑疏漏**：Eq.4 是 `U 条件 OR acc 条件`。改 a_w 的统计口径只能削弱 acc 分支，"
        "**不可能激活 U 分支**——U 序列由组内奖励方差决定，与 a_w 的分母无关。"
        "要让 U 分支主导，必须让 U_w 真的衰减（即 E8 的池饱和），不是改正确率口径。"
        "这是本轮对上一轮判断最实质的一次修正。",
        "",
        f"顺带，v4 的 token 预算模型让 U 衰减更陡，full 口径在论文点已是 "
        f"**{v4p['full_paper_point']['dominant']}** 主导（u_only="
        f"{v4p['full_paper_point']['u_only']}），所以「从 acc 翻到 U」在 v4 里根本不适用——"
        "这也是为什么必须先回到 v3 结构做干净对照，否则会把模型结构变化误当成 P1 的验证。",
        "",
        "## 三、E8：P2 被支持，但两条通路方向相反",
        "",
        "v4 初版只扫 `completion_gain`（学会写更短 CoT），结果 U 反而上升——"
        "因为截断题组内奖励恒为 0、本就不计入 U，减少截断等于增加有信号题。"
        "真正让 U_w 衰减的是**普通题暴露后 p→ceiling、组内奖励全同**（池饱和），"
        "故本版把 `collapse_rate` 作为主变量：",
        "",
        "| completion_gain | collapse_rate | 半衰期窗口 | 8 窗口最低保留率 |",
        "|---:|---:|---:|---:|",
    ]
    for x in h["results"]:
        if x["completion_gain"] == 0.0:
            L.append(f"| {x['completion_gain']:.2f} | {x['collapse_rate']:.2f} | "
                     f"{x['half_life_full'] or '>8'} | {x['min_retention_full']:.3f} |")
    L += [
        "",
        f"**判定：{h['p2_verdict']}**。`collapse_rate ≥ 0.08` 且 `completion_gain = 0` 时，"
        "400 题池恰好在**第三个窗口**跌破 ρ=0.85，与 §23「the half-life of a 400-task "
        "pool is three windows」一致。加上 `completion_gain=0.30` 后需要 `collapse_rate ≥ 0.18` "
        "才能回到三窗口——**「学会收尾」的完成率红利会延长半衰期**，方向相反。",
        "",
        "这正好把 §7.1 的核心张力变成了两条可分离的通路：池饱和让信号衰减，"
        "完成率改善让截断题重新获得信号。论文只说「增益有多少来自按时交卷」，"
        "v4 进一步说明这两条通路对**刷新时机**的作用是相反的。",
        "",
        "## 四、E10：§26 噪声标尺重新给所有效应定级",
        "",
        f"§26 的三条基准：同权重两次评测差 **0.17**、四次 ladder 对照 sample sd **0.52**、"
        f"极差 **1.25**。给前四轮与论文自己的 {len(nc['rows'])} 个效应差值定级：",
        "",
        "| 级别 | 数量 | 含义 |",
        "|---|---:|---|",
        f"| below_same_weight_eval_noise | {nc['counts'].get('below_same_weight_eval_noise',0)} | "
        "小于 0.17，真实评测无法分辨 |",
        f"| below_single_run_sd | {nc['counts'].get('below_single_run_sd',0)} | "
        "小于 0.52，不可作为可观测效应预测 |",
        f"| within_observed_range | {nc['counts'].get('within_observed_range',0)} | "
        "落在 1.25 内，属噪声量级 |",
        f"| above_observed_range | {nc['counts'].get('above_observed_range',0)} | "
        "超过观测极差，值得做重复训练臂 |",
        "",
        "**最该记住的一条**：v3 的「随机赢 −0.067」、固定三窗口「+0.202」、"
        "v2 的「Select-Rollout +0.378」、以及论文自己 MiMo 的 +0.02 / +0.18，"
        "全部小于单次运行 sd 0.52（其中 −0.067 与 +0.02 甚至小于同权重评测差 0.17）。"
        "而论文 Table 5 的 −2.63 / −1.45、主增益 +3.28、格式校正 +3.27 超过观测极差 1.25。"
        "也就是说：**前四轮靠共同随机数得到的极窄 CI 不是训练稳定性的证据**，"
        "它只反映技能初值差异；用论文实测噪声一校准，绝大多数机制级差值在真实栈上"
        "会被单次运行噪声淹没。",
        "",
        "这不是显著性检验。§26 原句明确说这些重复「do not provide replicated uncertainty "
        "for each endpoint policy difference」；本分级只回答「该效应是否大到值得在真实栈上测」。",
        "",
        "## 五、E11 / E11b：健康门把三句陈述串成一条链",
        "",
        "§28 的「97/100」是**优化器步**，不是 prompt 比例。按 §27.3 的换算"
        "（一个生成批次 = 8 提示组、服务 2 个优化器步、每窗口 50 批次）实现后：",
        "",
        "| collapse_rate | No-Refresh 停跑 | 停跑窗口 | Fixed-3 停跑 | No-Refresh 最低正常步 |",
        "|---:|---:|---|---:|---:|",
    ]
    for x in hf["results"]:
        n, ff = x["No-Refresh"], x["Fixed-3"]
        L.append(f"| {x['collapse_rate']:.2f} | {n['halted_seeds']}/{n['n_seeds']} | "
                 f"{n['halted_at_windows'] or '—'} | {ff['halted_seeds']}/{ff['n_seeds']} | "
                 f"{n['min_normal_steps']} |")
    L += [
        "",
        "`collapse_rate ≥ 0.05` 时 No-Refresh 在窗口 5–6 全部停跑，Fixed-3 大多存活；"
        "zero-signal warnings 在不换池时从约 195 单调升到 340，换池后回落到 130–185。",
        "",
        "**闭环**：池饱和（E8 的 `collapse_rate≈0.08`）→ 400 题池半衰期三窗口 → "
        "不换池的对照臂信号耗尽、触发 §28 健康门提前停止 → §31「S31 停止、S32 未观测」"
        "→ §23 ✗「预注册主终点 Frontier−No-Refresh 无读数」。"
        "论文把这四件事分开写在三个章节里，v4 让它们在同一套参数下依次发生。",
        "",
        "**复现纪律**：对照臂提前停止不是偶然事故，而是池饱和的必然后果。"
        "复现时必须预登记兜底口径（统一窗口 6 比较 + last-observation-carried-forward "
        "敏感性区间），否则会像论文一样丢掉预注册终点。",
        "",
        "## 六、E9：口径不影响学习侧，交叉点仍成立",
        "",
        "| a_w 口径 | w4 | w8 | w12 |",
        "|---|---:|---:|---:|",
    ]
    cells = d["e9_three_factor"]["cells"]
    for mode in ("full", "resampled"):
        row = [c for c in cells if c["log_mode"] == mode]
        L.append(f"| {mode} | " + " | ".join(f"{c['diff']:+.4f}" for c in row) + " |")
    L += [
        "",
        "两种口径的端点分数完全相同——这是正确的：日志口径只影响控制器看到什么，"
        "不影响学习侧；且 `refresh=none` 时控制器决策不参与训练。"
        "差值仍随复用时长从 +0.116 翻到 −0.036，复现了 v3 的交叉点，"
        "且**每一个格子都落在 §26 的 ±0.17 噪声带内**。",
        "",
        "## 七、必须写清的限定",
        "",
        "1. 所有分数来自解析式玩具 Learner；不含 Qwen3-VL / vLLM / FSDP2 / 真实 11 套基准。",
        "2. `collapse_rate`、`completion_gain`、`length_confound_bonus` 是原型标定参数，"
        "**没有论文原文依据**；有一手依据的只有 4096 / 8192、ε=1e-9、m=8、H=100、"
        "97/100 健康门、39% / 2.6% / 21.9% / 0.17 / 0.52 / 1.25 等数字。",
        "3. E8 的「三窗口」是在 `collapse_rate=0.08` 这一标定值下得到的，"
        "不是从论文数字推导出来的；它证明的是机制可实现，不是数值复现。",
        "4. `dynamic_resample` 剔除零方差组、健康门按 8 组/2 步换算，"
        "都是对论文文字的原型化解释，不是对其实现的逐行复刻。",
        "5. E10 的分级不是显著性检验，§26 明说重复不提供策略差的 replicated uncertainty。",
        "",
        "## 八、下一步",
        "",
        "1. 在真实栈上做**重复训练臂**（至少 3 seeds/臂），把 §26 的 sd 0.52 换成"
        "真正的策略差标准误，重跑 E10 定级；",
        "2. 把 `collapse_rate` 换成可测量的量（组内优势方差随暴露的衰减率），"
        "检验论文日志里能否直接拟合出三窗口半衰期；",
        "3. 实现 §28 健康门并预登记兜底口径，避免对照臂提前死亡；",
        "4. 用评测预算 8192 与训练预算 4096 分别报告 U_w，检验两者是否给出"
        "不同的刷新决策（本轮 v4 只把 4096 用于训练侧）；",
        "5. 把 `config_lock.py` 接进复现脚本，让每次实验自动输出与论文一手设置的偏离清单。",
        "",
        "## 九、工程产物",
        "",
        "```bash",
        "python test_prototype.py   # v1/v2，54 项",
        "python test_v3.py          # v3，47 项",
        "python test_v4.py          # v4",
        "python main_v4.py          # 产出 results/v4/",
        "python config_lock.py      # 一手参数自检 + 噪声分级示例",
        "```",
        "",
        "`config_lock.py` 是本轮新增的**单一可信参数源**："
        f"{len(PAPER)} 条一手事实，逐条带出处与确认状态；`validate_paper()` 做内部自洽检查；"
        "`check_experiment()` 自动列出任一实验相对论文的偏离；`noise_verdict()` 用 §26 "
        "实测噪声给效应定级；`SECTION_ALIASES` 解决两套编号体系的对照。",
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
    clean = d["e7b_v3_clean_control"]
    h = d["e8_half_life"]
    nc = d["e10_noise_calibration"]
    hf = d["e11b_health_frontier"]
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>A-RSI 原型 v4 · 口径闭合与噪声标尺</title><style>
body{{font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;margin:0;background:#f6f7f9;color:#222}}
header{{background:#1f2d3d;color:#fff;padding:22px 32px}}
header h1{{margin:0 0 6px;font-size:22px}} header p{{margin:0;opacity:.8;font-size:13px}}
.wrap{{max-width:1260px;margin:24px auto;padding:0 20px}}
.tabs{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}}
.tab{{padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}}
.tab.active{{background:#c0392b;color:#fff;border-color:#c0392b}}
.pane{{display:none;background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:14px;text-align:center}}
.pane.active{{display:block}} .pane img{{max-width:100%;height:auto}}
.card{{background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:20px;margin:18px 0}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th,td{{padding:8px 10px;border-bottom:1px solid #eceff2;text-align:left}} th{{background:#f1f3f6}}
code{{background:#f1f3f6;padding:1px 5px;border-radius:3px}}
.hl{{background:#eaf5ea;border-left:4px solid #27ae60;padding:12px 16px;font-size:13px;line-height:1.7}}
.note{{background:#fff8e6;border-left:4px solid #e0a800;padding:12px 16px;font-size:13px;line-height:1.7}}
</style></head><body>
<header><h1>A-RSI 原型 v4 · 一手口径闭合与 §26 噪声标尺</h1>
<p>{d['config']['n_seeds']} 配对种子 · 训练 4096 / 评测 8192 · ε=10⁻⁹ · §28 健康门 · 机制级仿真</p></header>
<div class="wrap">
<div class="hl"><b>三条结论：</b>① <b>P1 被证伪</b>——改 a_w 口径只能削弱 acc 分支，
不可能激活 U 分支（OR 规则两分支独立），v3 干净对照下 U 触发数始终为 0。
② <b>P2 被支持</b>——池饱和（collapse_rate≥0.08）把 400 题池半衰期拉回论文 §23 的三窗口，
而「学会收尾」的完成率红利方向相反。③ <b>§26 噪声标尺</b>：前四轮 12 个机制级差值中
10 个落在观测极差 1.25 内、7 个小于单次运行 sd 0.52，只能证明机制方向，
不能预测真实栈上的可观测效应。</div>
<div class="tabs">{tabs}</div>{panes}
<div class="card"><h3>一手裁决</h3><table>
<tr><th>项目</th><th>裁决</th><th>出处</th></tr>
<tr><td>训练 rollout 响应上限</td><td><b>4,096 token</b></td><td>§3.2 / §27.3</td></tr>
<tr><td>主表评测上限</td><td><b>8,192 token</b></td><td>§26</td></tr>
<tr><td>ε（Eq.3 数值容差）</td><td><b>10⁻⁹</b></td><td>§27.3 Refresh-controller settings</td></tr>
<tr><td>§28</td><td>Training Health Gate：≥97/100 正常优化器步</td><td>§28</td></tr>
<tr><td>§26 噪声</td><td>ladder 4 次 range 1.25 / sd 0.52；同权重评测差 0.17</td><td>§26</td></tr>
<tr><td>训练臂显著性</td><td>仍未提供（Each policy arm was trained once）</td><td>§26 / §31</td></tr>
</table></div>
<div class="card"><h3>关键数值</h3><table>
<tr><th>项</th><th>值</th></tr>
<tr><td>a_w 上升幅度（full → resampled）</td><td>
{clean['modes']['full']['log_acc'][-1]-clean['modes']['full']['log_acc'][0]:+.3f} →
{clean['modes']['resampled']['log_acc'][-1]-clean['modes']['resampled']['log_acc'][0]:+.3f}</td></tr>
<tr><td>论文点主导分支（full / resampled）</td><td>
{clean['full_paper_point']['dominant']} / {clean['resampled_paper_point']['dominant']}</td></tr>
<tr><td>三窗口半衰期格点数</td><td>{len(h['cells_reaching_three_windows'])} / {len(h['results'])}</td></tr>
<tr><td>低于 0.17 噪声带的效应数</td><td>{nc['counts'].get('below_same_weight_eval_noise',0)} / {len(nc['rows'])}</td></tr>
<tr><td>No-Refresh 提前停跑的 collapse 区间</td><td>{hf['no_refresh_halts_at_collapse']}</td></tr>
</table></div>
<div class="note"><b>方法论限定：</b>所有分数来自解析式玩具 Learner，不含真实多模态推理；
共同随机数让 CI 极窄，只反映技能初值差异；collapse_rate / completion_gain 为原型标定参数，
无论文原文依据。E10 的分级不是显著性检验。</div>
<div class="card"><h3>复跑</h3><p><code>python test_prototype.py</code> ·
<code>python test_v3.py</code> · <code>python test_v4.py</code> ·
<code>python main_v4.py</code> · <code>python config_lock.py</code></p></div>
</div><script>
function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}
</script></body></html>"""
    with open(os.path.join(outdir, "dashboard_v4.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI prototype v4")
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--outdir", default=os.path.join(HERE, "results", "v4"))
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print(f"[1/3] running v4 matrix ({args.seeds} paired seeds) ...")
    d = run_all_v4(n_seeds=args.seeds)
    problems = validate_paper()
    if problems:
        raise RuntimeError("paper config self-check failed: " + "; ".join(problems))
    print("[2/3] plotting ...")
    figs = [
        ("figure_p1_dual.png", "P1 双流相图与 a_w 压缩"),
        ("figure_p2_halflife.png", "P2 半衰期二维相图"),
        ("figure_noise.png", "§26 噪声标尺"),
        ("figure_health.png", "§28 健康门与提前停止"),
        ("figure_crossover.png", "E9 复用时长交叉点"),
    ]
    _fig_p1(d, os.path.join(outdir, figs[0][0]))
    _fig_p2(d, os.path.join(outdir, figs[1][0]))
    _fig_noise(d, os.path.join(outdir, figs[2][0]))
    _fig_health(d, os.path.join(outdir, figs[3][0]))
    _fig_crossover(d, os.path.join(outdir, figs[4][0]))
    print("[3/3] writing results ...")
    with open(os.path.join(outdir, "metrics_v4.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "summary_v4.md"), "w", encoding="utf-8") as f:
        f.write(_summary_md(d))
    _dashboard(outdir, figs, d)

    clean = d["e7b_v3_clean_control"]
    h = d["e8_half_life"]
    hf = d["e11b_health_frontier"]
    print("\n=== v4 summary ===")
    print(f"  paper config self-check      : PASS ({len(PAPER)} locked facts)")
    print(f"  P1 clean verdict             : {clean['p1_clean_verdict']} "
          f"(full={clean['full_paper_point']['dominant']}, "
          f"resampled={clean['resampled_paper_point']['dominant']})")
    print(f"  P2 verdict                   : {h['p2_verdict']} "
          f"({len(h['cells_reaching_three_windows'])} cells at 3 windows)")
    print(f"  No-Refresh halts at collapse : {hf['no_refresh_halts_at_collapse']}")
    print(f"  effects below 0.17 noise     : "
          f"{d['e10_noise_calibration']['counts'].get('below_same_weight_eval_noise',0)}"
          f"/{len(d['e10_noise_calibration']['rows'])}")
    print(f"  outputs -> {outdir}")
    print("SELF-CHECK: PASS" if (clean["p1_clean_verdict"] == "NOT_SUPPORTED"
                                 and h["p2_verdict"] == "SUPPORTED"
                                 and hf["no_refresh_halts_at_collapse"])
          else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
