"""A-RSI · 第十四轮主入口（零训练算力）

    python main_v14.py

产出 `results/v14/`：
  metrics_v14.json         全部结构化结果
  protocol_v14.json        统一执行协议（合并视图）
  figure_v14_circular.png  δ_min/σ_eval 口径循环与敏感性
  figure_v14_decision.png  决策流与互斥拒绝域
  figure_v14_matrix.png    档位决策矩阵
  figure_v14_evidence.png  证据卡
  dashboard_v14.html       单页离线看板

不改动 v1–v13 的任何结果与冻结文件。
"""
from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from protocol_v14 import (BUDGET_ARMS, DELTA_MIN_BASES, PREREG_V10_HASH,
                          REPORTING_CHECKS_V14, TIER_ARMS, abs_page_crosscheck,
                          circularity_audit, consolidated_protocol,
                          conservative_tost, decision_flow,
                          delta_min_sensitivity, demo_report_v14, lint_report_v14,
                          tier_matrix)
from stats_v12 import SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v14")
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def collect() -> dict:
    circ = circularity_audit()
    sens = delta_min_sensitivity()
    cons = conservative_tost()
    flow = decision_flow()
    matrix = tier_matrix()
    proto = consolidated_protocol(circ, flow, cons, matrix, sens)
    demo = demo_report_v14()
    lint = lint_report_v14(demo)
    broken = dict(demo)
    for k in ("mde_at_budget", "delta_min_basis", "sigma_cohort",
              "n_conservative_tost"):
        broken.pop(k)
    lint_broken = lint_report_v14(broken)
    absx = abs_page_crosscheck()
    return {
        "config": {"delta_min_default": 0.17,
                   "sigma_scenarios": [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH],
                   "budget_arms": BUDGET_ARMS, "tiers": TIER_ARMS,
                   "prereg_hash": PREREG_V10_HASH,
                   "generated_at": datetime.datetime.now(
                       datetime.timezone(datetime.timedelta(hours=8))
                   ).strftime("%Y-%m-%d %H:%M:%S %Z")},
        "circularity": circ,
        "delta_min_sensitivity": sens,
        "conservative_tost": cons,
        "decision_flow": flow,
        "tier_matrix": matrix,
        "protocol": proto,
        "reporting_lint": {
            "n_checks": lint["n_checks"],
            "checks": REPORTING_CHECKS_V14,
            "demo_status": lint["status"],
            "demo_warnings": lint["warnings"],
            "broken_status": lint_broken["status"],
            "broken_violations": [v["id"] for v in lint_broken["violations"]],
        },
        "abs_crosscheck": absx,
    }


# ---------------------------------------------------------------------------
def _fig_circular(d: dict, path: str) -> None:
    circ, sens = d["circularity"], d["delta_min_sensitivity"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    idc = circ["identity_check"]
    ax.text(0.02, 0.98,
            "D1 · 口径循环：δ_min 与 σ_eval 是同一个数\n\n"
            f"  σ_eval  = {circ['sigma_eval']:.10f}\n"
            f"          = 0.17 / √2  （experiments_v5.py:31, §26）\n\n"
            f"  δ_min   = {circ['delta_min']}  （v13 TOST 边界，§26 同一次测量）\n\n"
            f"  σ_eval × √2 = {idc['sigma_eval_times_sqrt2']}\n"
            f"  2σ_eval² / δ_min² = {idc['two_se2_over_dmin2']}\n"
            f"  ≡ 1  ?  {idc['is_exactly_one']}\n\n"
            "【结构性后果】\n"
            "  σ_train→0 时 sd_diff² → 2σ_eval² ≡ δ_min²\n"
            f"  ⇒ n_TOST → z_TOST² = {circ['consequences']['tost_n_floor']:.4f}\n"
            f"     → {circ['consequences']['tost_n_floor_ceiled']} 次/臂\n"
            "  **与测量精度无关**：是恒等式，不是经验发现\n\n"
            "【概念风险】\n"
            "  用测量噪声定义「最小有意义效应」，\n"
            "  等于把「统计不可分辨」当成「科学上无意义」。\n\n"
            "【修订】\n"
            "  ① 每条等效性结论标注 δ_min 基准名\n"
            "  ② 看数据前写死双基准敏感性表\n"
            "  ③ 不得事后按结果挑 δ_min\n"
            "  ④ 「测量分辨率下等效」≠「科学上无意义」",
            transform=ax.transAxes, va="top", fontsize=9.0,
            linespacing=1.38, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdf0e6", ec=ORG))
    ax.set_title("(a) 恒等式与它的后果", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1])
    keys = list(DELTA_MIN_BASES.keys())
    xs = [DELTA_MIN_BASES[k]["value"] for k in keys]
    for s, c in ((SIGMA_LOW, GRN), (SIGMA_POINT, BLU), (SIGMA_HIGH, RED)):
        ys = [next(r["n_per_arm"] for r in sens["rows"]
                   if r["basis"] == k and r["sigma_train"] == s
                   and r["rho"] == 0.0) for k in keys]
        ax.plot(xs, ys, "o-", color=c, lw=2.1, ms=6, label=f"σ={s}")
    ax.axhline(BUDGET_ARMS, color=ORG, ls="--", lw=1.8, label="预算 200/臂")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("δ_min 基准（pp，对数轴）")
    ax.set_ylabel("TOST 每臂所需次数（对数轴）")
    for x, k in zip(xs, keys):
        ax.annotate(k.split("_")[0], (x, 1.0), textcoords="offset points",
                    xytext=(0, 4), fontsize=7.6, color=GRY, ha="center")
    ax.set_title("(b) δ_min 敏感性：等效性不是免费的\n"
                 "0.17→99、0.18→88、0.25→46、0.52→11、0.02→7,088（σ=0.4635）")
    ax.legend(fontsize=8.6); ax.grid(alpha=0.24, which="both")
    fig.suptitle("D1 · 最后一个统计循环：把测量噪声当成了科学边界",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_decision(d: dict, path: str) -> None:
    flow = d["decision_flow"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["统一执行协议 v14 · 决策流\n\n"]
    icons = {"R6": "①", "G0": "②", "G1": "③", "G2": "④",
             "G3_prime": "⑤", "G_eq": "⑥"}
    for s in flow["steps"]:
        lines.append(f"{icons.get(s['id'], '·')} {s['id']:9s} {s['name']}\n")
        if s.get("criterion"):
            lines.append(f"     判据: {s['criterion']}\n")
        if s.get("on_go"):
            lines.append(f"     Go  → {s['on_go']}\n")
        if s.get("on_no_go"):
            lines.append(f"     No  → {s['on_no_go']}\n")
        if s.get("blocking") is False:
            lines.append("     （不阻塞，只报告）\n")
        lines.append("\n")
    lines += ["【闭合的逻辑缺口】\n"
              "v12「结题是默认结局」与 v13「等效性可交付」\n"
              "此前没有打通。v14 明确：\n"
              "  G3' No-Go 只关闭 superiority 路径；\n"
              "  等效性由独立的 G_eq 门判断；\n"
              "  只有 G_eq 也 No-Go 才结题。\n"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.5, linespacing=1.30, family="monospace",
            bbox=dict(boxstyle="round", fc="#eef5fb", ec=BLU))
    ax.set_title("(a) 六步决策流", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    ax.text(0.02, 0.98,
            "D2 · 双终点为什么不用分 α\n\n"
            "  superiority : 95% CI 排除 0，α=0.05 双尾\n"
            "  equivalence : 90% CI ⊂ (−δ_min, δ_min)\n"
            "                （TOST 双单侧各 α=0.05）\n\n"
            "  90% CI ⊂ 95% CI（同一批数据、同一 CI 族）\n"
            "  ⇒ 若 TOST 拒绝，95% CI 必含 0\n"
            "  ⇒ superiority 不可能拒绝；反之亦然\n\n"
            "  **两个拒绝域互斥**\n"
            "  ⇒ 不会同时犯 I 类错误\n"
            "  ⇒ FWER 不叠加\n"
            "  ⇒ 无需 Bonferroni 分割\n\n"
            "【D5 · v13 漏掉的一步】\n"
            "  v13 的 99 次/臂是 σ 点估计口径，\n"
            "  重复了 v12 批评过的同一个错。\n"
            "  代入 σ_CI_upper（R6=73）：\n"
            f"    s=0.2626 → {d['conservative_tost']['headline']['s_0.2626_R6_73']:>5,d} 次/臂\n"
            f"    s=0.4635 → {d['conservative_tost']['headline']['s_0.4635_R6_73']:>5,d} 次/臂\n"
            f"    s=1.7282 → {d['conservative_tost']['headline']['s_1.7282_R6_73']:>5,d} 次/臂\n\n"
            "  前两格仍 ≤200 ⇒ 阴性路径稳健；\n"
            "  只有 σ 落到 CI 上界才真正不可测。\n"
            "  同格 superiority 需 569 次/臂（差 4.1×）。\n\n"
            "【17 条报告 lint】\n"
            f"  v10 8 条 + v13 6 条 + v14 3 条\n"
            f"  示例报告: {d['reporting_lint']['demo_status']}\n"
            f"  缺 4 项  : {d['reporting_lint']['broken_status']}"
            f" {d['reporting_lint']['broken_violations']}",
            transform=ax.transAxes, va="top", fontsize=8.8,
            linespacing=1.34, family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    ax.set_title("(b) 互斥拒绝域、σ 上界传播与 lint", fontsize=11.4, pad=10)
    fig.suptitle("D2 / D5 · 把 v12 与 v13 之间的决策流打通",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_matrix(d: dict, path: str) -> None:
    m = d["tier_matrix"]
    tiers = list(TIER_ARMS.keys())
    ss = [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH]
    M = np.zeros((len(tiers), len(ss)))
    N = np.zeros_like(M)
    for r in m["rows"]:
        i, j = tiers.index(r["tier"]), ss.index(r["sigma_train"])
        M[i, j] = r["power_upper"]
        N[i, j] = r["n_needed_for_80pct_upper"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.30)

    ax = fig.add_subplot(gs[0, 0])
    im = ax.imshow(M, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(ss))); ax.set_xticklabels([f"{s:.4g}" for s in ss])
    ax.set_yticks(range(len(tiers)))
    ax.set_yticklabels([f"{t} ({TIER_ARMS[t]} 臂)" for t in tiers])
    ax.set_xlabel("σ_train 点估计"); ax.set_ylabel("档位")
    for r in m["rows"]:
        i, j = tiers.index(r["tier"]), ss.index(r["sigma_train"])
        ax.text(j, i, f"{r['power_upper']:.0%}\n{r['verdict']}",
                ha="center", va="center", fontsize=8.2, color="#111")
    ax.set_title("(a) 等效性 power（代入 σ 上界、δ_min=0.17、ρ=0）\n"
                 "绿=可交付 / 黄=需增臂 / 红=不可测")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="power")

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    rec = m["recommendation"]
    ax.text(0.02, 0.98,
            "D4 · 档位现在可以真的拍板了\n\n"
            "不再按「要不要赌 406 次」决策，\n"
            "而是按 R6 实测的 σ 情景自适应选档。\n\n"
            "【σ ≤ 0.2626，R6≥73 臂】\n"
            + rec["sigma_low"] + "\n\n"
            "【σ ≈ 0.4635，R6≥73 臂】\n"
            "  B 档仅 45% power（上界口径）；\n"
            "  需 B+ 99 臂（68%）或 C 档 200 臂（91%）；\n"
            "  保守 TOST 需 138 次/臂。\n\n"
            "【σ ≥ 1.7282】\n"
            "  保守 TOST 需 1,831 次/臂，任何档位\n"
            "  都不可测；结题为「不可测」并如实\n"
            "  报告所需 n 与 σ 情景。\n\n"
            "【80% power 所需臂数（上界口径）】\n"
            + "\n".join(f"  s={s:.4g} → {int(N[0,j]):>5,d} 次/臂"
                        for j, s in enumerate(ss)) + "\n\n"
            "【仍待拍板三件事】\n"
            "  档位   → v14 已给矩阵，可拍板\n"
            "  启动日 → start_date = null\n"
            "  交付形态 → 待定\n\n"
            "【δ_min 纪律】基准必须在看数据前写死；\n"
            "不同基准的 n 相差两个数量级，\n"
            "事后挑选会让结论失效。",
            transform=ax.transAxes, va="top", fontsize=8.9,
            linespacing=1.34, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 自适应选档建议", fontsize=11.4, pad=10)
    fig.suptitle("D4 · 档位决策矩阵：从「赌 406 次」到「按 σ 情景选档」",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_evidence(d: dict, path: str) -> None:
    p, ax_ = d["protocol"], d["abs_crosscheck"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    ax.text(0.02, 0.98,
            "第十四轮 · 五发现 + 一次一手复核\n\n"
            "【D1】δ_min ≡ σ_eval·√2（口径循环）\n"
            f"  2σ_eval²/δ_min² = 1；TOST 地板 = {d['circularity']['consequences']['tost_n_floor']:.4f}\n"
            "  → 结论须标基准，「测量下等效」≠「无意义」\n\n"
            "【D2】G3' No-Go 不阻塞等效性\n"
            "  双终点拒绝域互斥 → FWER 不叠加\n"
            "  v12 与 v13 之间的决策流首次打通\n\n"
            "【D3】统一执行协议 v14\n"
            "  合并 1 冻结 + 3 amendment + 1 阴性预注册\n"
            f"  → 单一 protocol_v14.json + {d['reporting_lint']['n_checks']} 条 lint\n\n"
            "【D4】档位决策矩阵\n"
            "  A/B/B+/C × σ 情景 × 上界口径 power\n"
            "  → 「档位」第一次可以真的拍板\n\n"
            "【D5】v13 的 99 未代回 σ 上界\n"
            f"  保守值 49 / {d['conservative_tost']['headline']['s_0.4635_R6_73']} / "
            f"{d['conservative_tost']['headline']['s_1.7282_R6_73']:,} 次/臂\n"
            "  → 前两格仍 ≤200，阴性路径稳健\n\n"
            "【一手复核】abs 页 57.77→61.05\n"
            f"  舍入后 Δ = {ax_['raw_difference']}；Table 16 = +3.27\n"
            "  既有 resolved 条目得到交叉确认，非新勘误\n"
            f"  冻结 hash 不变：{p['prereg_hash_unchanged']}",
            transform=ax.transAxes, va="top", fontsize=8.8,
            linespacing=1.34, family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    ax.set_title("(a) 发现总览", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["统一执行协议 v14 · 合并清单\n\n"]
    for i, x in enumerate(p["consolidates"], 1):
        lines.append(f"  {i}. {x}\n")
    lines += ["\n【报告 lint：8 → 17 条】\n",
              "  v10  8 条：B1–B3、S1–S5\n",
              "  v13  6 条：MDE / δ CI / σ CI / 队列 /\n"
              "             ρ / 分级（含阴性）\n",
              "  v14  3 条：δ_min 基准（D1）/\n"
              "             互斥 α 声明（D2）/ 保守 TOST n（D5）\n\n",
              f"  示例报告 lint : {d['reporting_lint']['demo_status']}\n",
              f"  缺 4 项       : {d['reporting_lint']['broken_status']}"
              f" {d['reporting_lint']['broken_violations']}\n\n",
              "【仍待拍板三件事】\n"]
    for x in p["still_pending_decisions"]:
        lines.append(f"  · {x}\n")
    lines += ["\n【边界】全部为解析结论与协议设计，\n"
              "未重跑训练；δ_min 基准须看数据前写死；\n"
              "ρ 未实测前用 ρ=0；等效性 ≠ 选时无用；\n"
              "σ 三情景来自 Q.3 plateau check。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.5, linespacing=1.30, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 合并视图与执行清单", fontsize=11.4, pad=10)
    fig.suptitle("第十四轮 · 从「发现问题的清单」收敛为「一份能照着跑的协议」",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _dashboard(outdir: str, figs: list[tuple[str, str]]) -> None:
    def b64(name: str) -> str:
        with open(os.path.join(outdir, name), "rb") as f:
            return base64.b64encode(f.read()).decode()
    tabs = "".join(f'<button class="tab {"active" if i == 0 else ""}" '
                   f'onclick="show({i})">{t}</button>'
                   for i, (_, t) in enumerate(figs))
    panes = "".join(f'<div class="pane {"active" if i == 0 else ""}" id="p{i}">'
                    f'<img src="data:image/png;base64,{b64(f)}"></div>'
                    for i, (f, _) in enumerate(figs))
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>A-RSI · 第十四轮 统一执行协议</title><style>
body{{font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;margin:0;background:#f6f7f9;color:#222}}
header{{background:#1f2d3d;color:#fff;padding:20px 30px}}
header h1{{margin:0 0 5px;font-size:21px}} header p{{margin:0;opacity:.82;font-size:13px}}
.wrap{{max-width:1260px;margin:22px auto;padding:0 20px}}
.tabs{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}}
.tab{{padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}}
.tab.active{{background:#8e44ad;color:#fff;border-color:#8e44ad}}
.pane{{display:none;background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:14px;text-align:center}}
.pane.active{{display:block}} .pane img{{max-width:100%}}
.hl{{background:#fdf0e6;border-left:4px solid #e67e22;padding:12px 16px;font-size:13px;line-height:1.8}}
.note{{background:#fff8e6;border-left:4px solid #e0a800;padding:12px 16px;font-size:13px;line-height:1.75;margin-top:14px}}
code{{background:#eef0f3;padding:1px 5px;border-radius:3px}}
</style></head><body>
<header><h1>A-RSI · 第十四轮：统一执行协议与最后一个口径循环</h1>
<p>δ_min/σ_eval 同源 · 决策流闭合 · 保守 TOST · 档位矩阵 · 17 条 lint</p></header>
<div class="wrap"><div class="hl">
<b>从清单收敛为协议。</b>前十三轮留下 1 份冻结预注册 + 3 份 amendment + 1 份阴性预注册，执行者要读 5 个文件，
且 v12「结题是默认结局」与 v13「等效性可交付」之间<b>没有打通的决策流</b>。
本轮审出最后一个统计循环：<code>σ_eval = 0.17/√2</code>，而 v13 又把同一个 0.17 定为 TOST 的 δ_min，
恒有 <code>2σ_eval²/δ_min² ≡ 1</code> → TOST 样本量地板恒等于 <code>z² = 6.1826</code>，与测量精度无关；
用测量噪声定义「最小有意义效应」，等于把「统计不可分辨」当成「科学上无意义」。
另查出 <b>D5</b>：v13 的 99 次/臂是 σ 点估计口径，代入 σ 的 CI 上界后为 <b>138 次/臂</b>（s=0.4635, R6=73），
仍 ≤200 ⇒ 阴性路径比 superiority 稳健得多（同格后者需 569 次/臂）。
<b>D2</b>：G3' No-Go 只关闭 superiority，等效性由独立的 G_eq 门判断；双终点拒绝域互斥，FWER 不叠加。
<b>D4</b>：档位改为按 R6 实测 σ 情景自适应选档，「仍待拍板三件事」里的档位第一次可以真的拍板。
修订走独立 <code>protocol_v14.json</code>（合并视图），冻结 <code>prereg_v10.json</code>
hash <code>dfe29ca653d5d60b</code> 不变。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为解析结论与协议设计，<b>未重跑训练</b>；δ_min 基准必须在看数据前写死，
不同基准的 n 相差两个数量级；ρ 未实测前用 ρ=0；等效性 ≠ 选时无用；
σ 三情景来自 Q.3 四种子 plateau check，不是主训练臂终点方差；
用户本轮 abs 页的 57.77→61.05（Δ=3.28）与 Table 16 的 +3.27 是两个口径，既有 resolved 条目得到交叉确认，不是新勘误。
</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v14.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 14")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/3] circularity audit + protocol consolidation ...")
    d = collect()
    print("[2/3] plotting ...")
    figs = [("figure_v14_circular.png", "口径循环与 δ_min 敏感性"),
            ("figure_v14_decision.png", "决策流与互斥拒绝域"),
            ("figure_v14_matrix.png", "档位决策矩阵"),
            ("figure_v14_evidence.png", "证据卡")]
    _fig_circular(d, os.path.join(outdir, figs[0][0]))
    _fig_decision(d, os.path.join(outdir, figs[1][0]))
    _fig_matrix(d, os.path.join(outdir, figs[2][0]))
    _fig_evidence(d, os.path.join(outdir, figs[3][0]))
    print("[3/3] writing artifacts ...")
    with open(os.path.join(outdir, "metrics_v14.json"), "w",
              encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "protocol_v14.json"), "w",
              encoding="utf-8") as f:
        json.dump(d["protocol"], f, ensure_ascii=False, indent=2)
    _dashboard(outdir, figs)

    c, h = d["circularity"], d["conservative_tost"]["headline"]
    print("\n=== round 14 summary ===")
    print(f"  circularity 2se²/dmin² : {c['identity_check']['two_se2_over_dmin2']}")
    print(f"  TOST n floor           : {c['consequences']['tost_n_floor']:.4f} "
          f"→ {c['consequences']['tost_n_floor_ceiled']}/arm")
    print(f"  delta_min grid (σ=.4635): "
          + ", ".join(f"{k.split('_')[0]}={v['s=0.4635,r=0']:,}"
                      for k, v in d["delta_min_sensitivity"]["headline"].items()))
    print(f"  conservative TOST      : 49 / {h['s_0.4635_R6_73']} / "
          f"{h['s_1.7282_R6_73']:,} (s=0.2626 / 0.4635 / 1.7282, R6=73)")
    print(f"  lint                   : {d['reporting_lint']['n_checks']} checks; "
          f"demo={d['reporting_lint']['demo_status']}, "
          f"broken={d['reporting_lint']['broken_status']}")
    print(f"  abs crosscheck         : 61.05-57.77="
          f"{d['abs_crosscheck']['raw_difference']} (not new erratum)")
    print(f"  prereg hash unchanged  : {d['protocol']['prereg_hash_unchanged']}")
    print(f"  outputs -> {outdir}")

    ok = (abs(c["identity_check"]["two_se2_over_dmin2"] - 1.0) < 1e-12
          and c["consequences"]["tost_n_floor_ceiled"] == 7
          and d["delta_min_sensitivity"]["headline"][
              "smallest_reported_0.02"]["s=0.4635,r=0"] == 7088
          and h["s_0.2626_R6_73"] == 49
          and h["s_0.4635_R6_73"] == 138
          and h["s_1.7282_R6_73"] == 1831
          and d["decision_flow"]["multiplicity_and_alpha"]["no_alpha_splitting"]
          and d["reporting_lint"]["n_checks"] == 17
          and d["reporting_lint"]["demo_status"] == "compliant"
          and d["reporting_lint"]["broken_status"] == "noncompliant"
          and d["abs_crosscheck"]["is_new_erratum"] is False
          and d["protocol"]["prereg_hash_unchanged"] == PREREG_V10_HASH)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
