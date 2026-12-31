"""A-RSI · 第十二轮主入口（零训练算力）

    python main_v12.py

产出 `results/v12/`：
  metrics_v12.json          统计层全部数值 + P2 预演
  amendment_v12.json        G2/G3 判据修订（不改冻结的 prereg_v10.json）
  figure_v12_ci.png         σ CI 放大因子与三情景上界
  figure_v12_frontier.png   (s, n_R6) → 保守 n 可行性前沿
  figure_v12_paired.png     ρ 敏感性与原型人为相关陷阱
  figure_v12_gates.png      门判据修订 + P2 三级分级
  dashboard_v12.html        单页离线看板

不改动 v1–P1 的任何结果与冻结文件。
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

from p2_dryrun_v12 import build_p2_dryrun
from stats_v12 import (DELTA_MAIN, DELTA_NOISE, G3_N_LIMIT,
                       G3_SIGMA_LIMIT, PREREG_V10_HASH, SIGMA_HIGH,
                       SIGMA_LOW, SIGMA_POINT, build_amendment_v12,
                       ci_upper_factor, conservative_n, feasibility_grid,
                       g3_amended, g3_original, min_r6_arms_for_sigma_limit,
                       rho_sensitivity, sigma_ci_upper,
                       sigma_upper_for_n_budget)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v12")
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def collect() -> dict:
    p2 = build_p2_dryrun()
    grid = feasibility_grid()
    rho = rho_sensitivity()
    amd = build_amendment_v12(grid, rho)
    ns = [3, 4, 5, 8, 10, 20, 30, 50, 100, 200, 400, 800]
    ci = {
        "n_r6": ns,
        "factor": [round(ci_upper_factor(n), 6) for n in ns],
        "upper_by_sigma": {
            str(s): [round(sigma_ci_upper(s, n), 6) for n in ns]
            for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH)},
        "min_arms_for_upper_lt_0_5": {
            str(s): min_r6_arms_for_sigma_limit(s)
            for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH)},
        "sigma_upper_max_for_200": round(
            sigma_upper_for_n_budget(DELTA_MAIN, G3_N_LIMIT), 6),
    }
    g3_table = []
    for s, label in ((SIGMA_LOW, "CI 下界 0.2626"),
                     (SIGMA_POINT, "Q.3 点估计 0.4635"),
                     (SIGMA_HIGH, "CI 上界 1.7282")):
        for n in (3, 10, 30, 100, 400):
            o, a = g3_original(s, n), g3_amended(s, n)
            g3_table.append({"label": label, "s": s, "n_r6": n,
                             "sigma_ci_upper": a["sigma_ci_upper"],
                             "n_point": a["n_point"],
                             "n_conservative": a["n_conservative"],
                             "go_original": o["go"], "go_amended": a["go"]})
    doi = {
        "doi": "10.48550/arXiv.2610.38568",
        "resolution": "https://doi.org/10.48550/arXiv.2610.38568 解析到 arXiv abs 页"
                      "（标题、20 位作者、View license 导航元素）",
        "pending_registration_text": "用户提供的 abs 页一手全文未显示该字样",
        "datacite_api_record": "未取得（两种入口抓取均失败）",
        "license": "View license 仍为导航元素，无许可文本；"
                   "MM-Vet 的 CC BY-NC 4.0 是数据集许可，不是论文许可",
        "status": "DOI 解析闭环成立；DataCite 元数据记录与许可类型仍写「未取得证据」",
    }
    return {
        "config": {"delta": DELTA_MAIN, "eval_noise": DELTA_NOISE,
                   "sigma_scenarios": [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH],
                   "g3_sigma_limit": G3_SIGMA_LIMIT, "g3_n_limit": G3_N_LIMIT,
                   "prereg_hash": PREREG_V10_HASH,
                   "generated_at": datetime.datetime.now(
                       datetime.timezone(datetime.timedelta(hours=8))
                   ).strftime("%Y-%m-%d %H:%M:%S %Z")},
        "ci_upper": ci, "g3_table": g3_table,
        "feasibility_grid": grid, "rho_sensitivity": rho,
        "p2_dryrun": p2, "amendment": amd, "doi_evidence": doi,
    }


# ---------------------------------------------------------------------------
def _fig_ci(d: dict, path: str) -> None:
    ci, g3 = d["ci_upper"], d["g3_table"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    ns = ci["n_r6"]
    ax.semilogx(ns, ci["factor"], "o-", color=BLU, lw=2.2, ms=6,
                label="σ 95% CI 上界放大因子")
    ax.axhline(1.0, color=GRN, ls="--", lw=1.4, label="点估计（因子 = 1）")
    for n, lab in ((3, "R6 ≥3 臂\n因子 6.28"), (10, "10 臂\n因子 1.83")):
        ax.scatter([n], [ci_upper_factor(n)], color=RED, s=90, zorder=5)
        ax.annotate(lab, (n, ci_upper_factor(n)),
                    textcoords="offset points", xytext=(10, 8),
                    fontsize=8.6, color=RED)
    ax.set_xlabel("独立主训练臂数 n_R6（对数轴）")
    ax.set_ylabel("σ 上界 / 点估计")
    ax.set_title("(a) 小样本膨胀：n=3 时上界被放大 6.28 倍")
    ax.grid(alpha=0.24, which="both"); ax.legend(fontsize=9)

    ax = fig.add_subplot(gs[0, 1])
    for s, c, lab in ((SIGMA_LOW, GRN, "s=0.2626"),
                      (SIGMA_POINT, BLU, "s=0.4635"),
                      (SIGMA_HIGH, RED, "s=1.7282")):
        ax.semilogx(ns, ci["upper_by_sigma"][str(s)], "s-",
                    color=c, lw=2, ms=5, label=lab)
    ax.axhline(G3_SIGMA_LIMIT, color=ORG, ls="--", lw=1.8,
               label="G3 硬阈值 0.5")
    ax.set_xlabel("独立主训练臂数 n_R6（对数轴）")
    ax.set_ylabel("σ 的 95% CI 上界")
    ax.set_yscale("log")
    ax.set_title("(b) 上界要跌破 0.5：s=0.2626 需 10 臂；\n"
                 "s=0.4635 需 362 臂；s≥0.5 无解")
    ax.grid(alpha=0.24, which="both"); ax.legend(fontsize=9)
    fig.suptitle("A2 · G3 自我否决：R6 只有 ≥3 臂时，σ 上界必然 > 0.5",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_frontier(d: dict, path: str) -> None:
    g = d["feasibility_grid"]
    ss, ns = g["sigmas"], g["n_r6_grid"]
    M = np.zeros((len(ss), len(ns)))
    Go = np.zeros_like(M)
    for c in g["cells"]:
        i, j = ss.index(c["s_obs"]), ns.index(c["n_r6"])
        M[i, j] = c["n_conservative"]
        Go[i, j] = 1.0 if c["go_amended"] else 0.0
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.30)

    ax = fig.add_subplot(gs[0, 0])
    im = ax.imshow(np.log10(M + 1), cmap="RdYlGn_r", aspect="auto",
                   vmin=1.5, vmax=4.6)
    ax.set_xticks(range(len(ns))); ax.set_xticklabels([str(n) for n in ns], fontsize=8)
    ax.set_yticks(range(len(ss))); ax.set_yticklabels([f"{s:.4g}" for s in ss], fontsize=8)
    ax.set_xlabel("n_R6（独立主训练臂数）"); ax.set_ylabel("σ_train 点估计")
    for c in g["cells"]:
        i, j = ss.index(c["s_obs"]), ns.index(c["n_r6"])
        ax.text(j, i, f"{c['n_conservative']:,}", ha="center", va="center",
                fontsize=6.4, color="#111")
    ax.set_title("(a) 保守 n = required_n(δ, σ_CI_upper)\n"
                 "数值为每臂所需独立训练次数（对数色标）")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04,
                 label="log10(每臂次数)")

    ax = fig.add_subplot(gs[0, 1])
    im2 = ax.imshow(Go, cmap="RdYlGn", aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(range(len(ns))); ax.set_xticklabels([str(n) for n in ns], fontsize=8)
    ax.set_yticks(range(len(ss))); ax.set_yticklabels([f"{s:.4g}" for s in ss], fontsize=8)
    ax.set_xlabel("n_R6"); ax.set_ylabel("σ_train 点估计")
    for c in g["cells"]:
        i, j = ss.index(c["s_obs"]), ns.index(c["n_r6"])
        ax.text(j, i, "GO" if c["go_amended"] else "--", ha="center",
                va="center", fontsize=7.4,
                color="#111" if c["go_amended"] else "#666")
    ax.set_title(f"(b) 修订 G3：保守 n ≤ {G3_N_LIMIT}/臂 的 Go 区\n"
                 f"{g['n_go_amended']}/{g['n_cells']} 格通过；原始 G3 "
                 f"{g['n_go_original']}/{g['n_cells']} 格（Go 区更大是因为它"
                 "用点估计判 n，忽略 σ 上界）")
    fig.colorbar(im2, ax=ax, fraction=0.046, pad=0.04,
                 ticks=[0, 1]).set_ticklabels(["No-Go", "Go"])
    fig.suptitle("修订 G3 可行性前沿：把判据从「σ 的量级」改成「σ 上界下是否跑得起」",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_paired(d: dict, path: str) -> None:
    r = d["rho_sensitivity"]
    trap = d["p2_dryrun"]["rho_trap"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    xs = [x["rho"] for x in r["rows"]]
    ax.plot(xs, [x["n_conservative"] for x in r["rows"]], "o-",
            color=BLU, lw=2.2, ms=6, label="保守：只缩放 train 噪声")
    ax.plot(xs, [x["n_optimistic"] for x in r["rows"]], "s--",
            color=PUR, lw=2, ms=5, label="乐观：train+eval 同等相关")
    ax.axhline(r["rows"][0]["n_independent"], color=GRY, ls=":",
               lw=1.6, label="独立双样本每臂 406")
    ax.axhline(G3_N_LIMIT, color=GRN, ls="--", lw=1.6, label="预算 200/臂")
    ax.set_xlabel("配对相关系数 ρ"); ax.set_ylabel("每臂所需独立训练次数")
    ax.set_yscale("log"); ax.set_ylim(1, 900)
    ax.set_title("(a) 配对设计的 ρ 敏感性：ρ 未实测前一律用 ρ=0 保守口径")
    ax.grid(alpha=0.24, which="both"); ax.legend(fontsize=8.4, ncol=2)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["v8 原型的「人为高相关」陷阱\n",
             "8 配对种子的 sd_diff 只有 0.02–0.03，\n"
             f"相对 σ_train={r['sigma_train']} 反推：\n"]
    for row in trap["rows"]:
        lines.append(f"  {row['comparison'][:26]:26s} "
                     f"sd={row['sd_diff']:.4f}  ρ≈{row['implied_rho']:.3f}"
                     f"  n≈{row['naive_paired_n']}\n")
    lines += ["\n"
              f"平均隐含 ρ ≈ {trap['mean_implied_rho']}\n"
              "→ 照抄配对功效会把每臂砍到个位数。\n\n"
              "第四轮已警告：极窄 paired CI\n"
              "只反映共享技能初值，\n"
              "不是训练稳定性证据。\n\n"
              "**处置**：真实栈 ρ 由 R6 的同 seed\n"
              "配对臂实测；在 ρ 未取得前，\n"
              "预注册一律用 ρ=0。\n\n"
              "结论："
              + trap["verdict"]]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=9.0, linespacing=1.34, family="monospace",
            bbox=dict(boxstyle="round", fc="#fff3e6", ec=ORG))
    ax.set_title("(b) 不得用原型 ρ 修订功效表", fontsize=11.4, pad=10)
    fig.suptitle("矛盾 B · 功效公式写的是独立双样本，R1 设计的却是配对 seeds",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_gates(d: dict, path: str) -> None:
    p2, amd = d["p2_dryrun"], d["amendment"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    ax.text(0.02, 0.98,
            "统计层修订 amendment v12\n\n"
            "【A1】G3 原判据检验的是 σ 的量级，\n"
            "不是估计精度。计划写「先收窄 σ」\n"
            "是错的：多跑臂不会让 σ 变小。\n"
            "σ=1.7282 时任何 n_R6 都无解。\n\n"
            "【A2】R6 ≥3 臂 → CI 因子 6.2847；\n"
            "即便 s=0.2626，上界 1.6504>0.5，\n"
            "G3 结构性必然 No-Go。\n\n"
            "【修订 G3】\n"
            "  required_n(δ, σ_CI_upper) ≤ 200/臂\n"
            f"  200 臂预算允许的 σ 上界 ≤ "
            f"{amd['sigma_upper_max_for_200_arm_budget']}\n\n"
            "【修订 G2】降为描述性门\n"
            "  0.17 是评测分辨率，不是\n"
            "  训练端点效应量；不再产生\n"
            "  Go/No-Go。\n\n"
            "【R6 最小臂数（σ 上界<0.5）】\n"
            f"  s=0.2626 → {amd['min_r6_arms_for_sigma_upper_lt_0_5']['0.2626']} 臂\n"
            f"  s=0.4635 → {amd['min_r6_arms_for_sigma_upper_lt_0_5']['0.4635']} 臂\n"
            f"  s=1.7282 → 无解\n\n"
            f"冻结 prereg hash 不变：\n  {amd['prereg_hash_unchanged']}",
            transform=ax.transAxes, va="top", fontsize=8.9,
            linespacing=1.36, family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    ax.set_title("(a) 判据修订", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    t = p2["grade_tally"]
    lines = ["P2 原型层预演（复用 v8 E25 的 8 配对种子）\n\n",
             f"  等预算核对        : {p2['design_check']['equal_new_task_budget']}"
             f"（800 新题 / 2 次换池）\n",
             f"  Holm 后显著       : {p2['design_check']['holm_n_reject']}/5\n",
             f"  最大 |δ|          : {p2['noise_ruler']['max_abs_delta']}\n",
             f"  健康门停跑臂      : {p2['health_gate']['n_halted_arms']}\n",
             f"  窗口 6 兜底触发   : {p2['health_gate']['window6_fallback_triggered']}\n\n",
             "  三级结论分级：\n",
             f"    确认性  {t['确认性']}\n"
             f"    探索性  {t['探索性']}\n"
             f"    不可测  {t['不可测']}\n\n",
             "  逐对比：\n"]
    for g in p2["graded_comparisons"]:
        lines.append(f"    {g['comparison'][:22]:22s} δ={g['mean_diff']:+.4f} "
                     f"n={g['n_needed_q3']:>10,} → {g['grade']}\n")
    lines += ["\n"
              "  G3 场景：\n"]
    for s in p2["gates"]["G3_scenarios"]:
        lines.append(f"    {s['scenario'][:22]:22s} "
                     f"n_cons={s['n_conservative']:>6,} "
                     f"orig={'Go' if s['go_original'] else 'No'} / "
                     f"amend={'Go' if s['go_amended'] else 'No'}\n")
    lines += ["\n**全部为原型层预演，不是真实栈结论**"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.5, linespacing=1.30, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) P2 预演与三级分级", fontsize=11.4, pad=10)
    fig.suptitle("第十二轮 · 统计层两处内部矛盾 + P2 可执行预演",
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
<title>A-RSI · 第十二轮 统计层修订与 P2 预演</title><style>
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
<header><h1>A-RSI · 第十二轮：统计层压力测试与 P2 预演</h1>
<p>G3 自我否决 · 功效口径与设计不匹配 · G2 量纲错配 · 冻结预注册不改</p></header>
<div class="wrap"><div class="hl">
<b>两处内部矛盾：</b>① <code>G3: σ 95% CI 上界 &lt; 0.5</code> 检验的是 σ 的<b>量级</b>而非估计精度；
计划写「先收窄 σ」是错的。R6 只要求 ≥3 臂，n=3 的 χ² 上界放大 <b>6.2847</b> 倍，
即便点估计恰为 0.2626，上界仍 1.6504 → <b>G3 结构性必然 No-Go</b>。
要跌破 0.5：s=0.2626 需 <b>10 臂</b>、s=0.4635 需 <b>362 臂</b>、s≥0.5 <b>无解</b>。
② 功效表用<b>独立双样本</b>，R1 却是<b>配对 seeds</b>；配对应为 n·(1−ρ)，
但 v8 原型隐含 ρ≈0.998 是共享技能初值的人为相关，禁止用于砍样本量。
③ G2 的 0.17 是<b>评测分辨率</b>，不是训练端点效应量 → 降为描述性门。
修订走独立 <code>amendment_v12.json</code>，冻结的 <code>prereg_v10.json</code>
hash <code>dfe29ca653d5d60b</code> 不变。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>χ² 上界与功效是解析结论；P2 是复用 v8 E25 八个配对种子的
<b>原型层预演</b>，未重跑训练，不是真实栈结论；σ_train 三情景来自 Q.3 四种子 plateau check，
不是主训练臂终点方差；DOI 已解析到 abs 页，但 DataCite 元数据记录与论文许可类型仍「未取得证据」。
</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v12.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 12")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/3] statistical stress test + P2 dry-run ...")
    d = collect()
    print("[2/3] plotting ...")
    figs = [("figure_v12_ci.png", "σ CI 放大因子"),
            ("figure_v12_frontier.png", "G3 可行性前沿"),
            ("figure_v12_paired.png", "配对功效与 ρ 陷阱"),
            ("figure_v12_gates.png", "判据修订与 P2 分级")]
    _fig_ci(d, os.path.join(outdir, figs[0][0]))
    _fig_frontier(d, os.path.join(outdir, figs[1][0]))
    _fig_paired(d, os.path.join(outdir, figs[2][0]))
    _fig_gates(d, os.path.join(outdir, figs[3][0]))
    print("[3/3] writing artifacts ...")
    with open(os.path.join(outdir, "metrics_v12.json"), "w",
              encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "amendment_v12.json"), "w",
              encoding="utf-8") as f:
        json.dump(d["amendment"], f, ensure_ascii=False, indent=2)
    _dashboard(outdir, figs)

    ci, g = d["ci_upper"], d["feasibility_grid"]
    print("\n=== round 12 summary ===")
    print(f"  CI factor n=3            : {ci_upper_factor(3):.4f}")
    print(f"  upper(0.2626, 3)         : {sigma_ci_upper(0.2626, 3):.4f} "
          f"(> 0.5 → 原始 G3 必然 No-Go)")
    print("  min n_R6 for upper<0.5  : "
          + ", ".join(f"s={k}→{v}" for k, v in
                      ci["min_arms_for_upper_lt_0_5"].items()))
    print(f"  sigma_upper_max for 200  : {ci['sigma_upper_max_for_200']}")
    print(f"  frontier Go              : amended {g['n_go_amended']}/"
          f"{g['n_cells']} vs original {g['n_go_original']}/{g['n_cells']}")
    print(f"  prototype mean rho       : {d['p2_dryrun']['rho_trap']['mean_implied_rho']}")
    print(f"  P2 Holm reject           : "
          f"{d['p2_dryrun']['design_check']['holm_n_reject']}/5  "
          f"grades={d['p2_dryrun']['grade_tally']}")
    print(f"  prereg hash unchanged    : {d['amendment']['prereg_hash_unchanged']}")
    print(f"  outputs -> {outdir}")

    ok = (abs(ci_upper_factor(3) - 6.2847) < 0.001
          and sigma_ci_upper(0.2626, 3) > G3_SIGMA_LIMIT
          and ci["min_arms_for_upper_lt_0_5"]["0.2626"] == 10
          and ci["min_arms_for_upper_lt_0_5"]["0.4635"] == 362
          and ci["min_arms_for_upper_lt_0_5"]["1.7282"] is None
          and g["n_go_amended"] < g["n_go_original"]
          and g["n_go_amended"] > 0
          and d["p2_dryrun"]["rho_trap"]["mean_implied_rho"] > 0.99
          and d["p2_dryrun"]["design_check"]["holm_n_reject"] == 0
          and d["amendment"]["prereg_hash_unchanged"] == PREREG_V10_HASH)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
