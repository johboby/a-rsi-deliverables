"""A-RSI · 第十三轮主入口（零训练算力）

    python main_v13.py

产出 `results/v13/`：
  metrics_v13.json              全部结构化结果
  negative_prereg_v13.json      阴性结论预注册
  amendment_v13.json            功效/多重性修订
  figure_v13_posthoc.png        post-hoc power 与 MDE
  figure_v13_tost.png           等效性设计：n 与 achieved power
  figure_v13_multiplicity.png   多重性方案对照 + 联合保守 n
  figure_v13_evidence.png       证据卡
  dashboard_v13.html            单页离线看板

不改动 v1–v12 的任何结果与冻结文件。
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

from experiments_v5 import required_n
from power_v13 import (B_ARMS, B_ARMS_REUSE, DELTA_MAIN, DELTA_NOISE,
                       PREREG_V10_HASH, SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT,
                       Z_SUP, build_amendment_v13, build_negative_prereg,
                       equivalence_design, joint_conservative_n, mde,
                       mde_table, multiplicity_comparison,
                       posthoc_power_audit, q3_interval_selfcheck,
                       r6_arms_for_budget, tost_achieved_power,
                       tost_required_n)
from stats_v12 import sigma_ci_upper

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v13")
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def collect() -> dict:
    q3 = q3_interval_selfcheck()
    mult = multiplicity_comparison()
    ph = posthoc_power_audit()
    mde_t = mde_table()
    joint = joint_conservative_n()
    eq = equivalence_design()
    r6 = r6_arms_for_budget()
    neg = build_negative_prereg(eq, mult, mde_t)
    amd = build_amendment_v13(mult, joint, r6)
    return {
        "config": {"delta_observed": DELTA_MAIN, "delta_min": DELTA_NOISE,
                   "sigma_scenarios": [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH],
                   "B_arms": B_ARMS, "B_arms_reuse": B_ARMS_REUSE,
                   "prereg_hash": PREREG_V10_HASH,
                   "generated_at": datetime.datetime.now(
                       datetime.timezone(datetime.timedelta(hours=8))
                   ).strftime("%Y-%m-%d %H:%M:%S %Z")},
        "q3_selfcheck": q3,
        "multiplicity": mult,
        "posthoc_power": ph,
        "mde_table": mde_t,
        "joint_conservative": joint,
        "equivalence": eq,
        "r6_refinement": r6,
        "negative_prereg": neg,
        "amendment": amd,
    }


# ---------------------------------------------------------------------------
def _fig_posthoc(d: dict, path: str) -> None:
    ph, mt = d["posthoc_power"], d["mde_table"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    ds = [r["delta"] for r in ph["rows"]]
    ns = [r["n_per_arm"] for r in ph["rows"]]
    cols = [RED if r["is_observed"] else
            GRN if r["is_noise_floor"] else BLU for r in ph["rows"]]
    ax.bar([f"{x:g}" for x in ds], ns, color=cols, alpha=0.9)
    ax.set_yscale("log"); ax.set_xlabel("预设效应量 δ（pp）")
    ax.set_ylabel("每臂所需次数（对数轴）")
    for i, (r, n) in enumerate(zip(ph["rows"], ns)):
        ax.text(i, n * 1.4, f"{n:,}", ha="center", fontsize=7.4, rotation=0)
    ax.axhline(200, color=ORG, ls="--", lw=1.6, label="预算 200/臂")
    ax.set_title("(a) post-hoc power：n 随 δ 从 52,246 掉到 1\n"
                 "红=观测 δ=0.0942（406），绿=δ_min=0.17（125）")
    ax.legend(fontsize=8.6); ax.grid(alpha=0.22, axis="y", which="both")

    ax = fig.add_subplot(gs[0, 1])
    budgets = mt["budgets"]
    for s, c in ((SIGMA_LOW, GRN), (SIGMA_POINT, BLU), (SIGMA_HIGH, RED)):
        ys = [mde(n, s) for n in budgets]
        ax.plot(budgets, ys, "o-", color=c, lw=2, ms=5,
                label=f"σ={s}")
    ax.axhline(DELTA_NOISE, color=ORG, ls="--", lw=1.8,
               label="δ_min=0.17（§26 评测分辨率）")
    ax.axvline(B_ARMS, color=PUR, ls=":", lw=1.6, label=f"B 档 {B_ARMS} 臂")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("每臂训练次数（对数轴）")
    ax.set_ylabel("MDE @80% power（pp，对数轴）")
    ax.set_title(f"(b) 换个问法：预算能检出多大效应？\n"
                 f"B 档 {B_ARMS} 臂：σ=0.4635→{mde(B_ARMS,SIGMA_POINT):.4f}；"
                 f"σ=0.2626→{mde(B_ARMS,SIGMA_LOW):.4f}")
    ax.legend(fontsize=8.4, ncol=2); ax.grid(alpha=0.24, which="both")
    fig.suptitle("C2 · 「406 次/臂」是 post-hoc power，不是稳健计划数字",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_tost(d: dict, path: str) -> None:
    eq = d["equivalence"]
    rows = eq["rows"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    rhos = sorted({r["rho"] for r in rows})
    for s, c in ((SIGMA_LOW, GRN), (SIGMA_POINT, BLU), (SIGMA_HIGH, RED)):
        ys = [next(r["n_per_arm"] for r in rows
                   if r["sigma_train"] == s and r["rho"] == q)
              for q in rhos]
        ax.plot(rhos, ys, "o-", color=c, lw=2, ms=5, label=f"σ={s}")
    ax.axhline(eq["headline"]["superiority_n"], color=GRY, ls="--",
               lw=1.7, label="superiority（观测 δ）406/臂")
    ax.axhline(200, color=ORG, ls="--", lw=1.5, label="预算 200/臂")
    ax.set_yscale("log"); ax.set_xlabel("配对相关 ρ")
    ax.set_ylabel("TOST 每臂所需次数（对数轴）")
    ax.set_title(f"(a) 等效性 H0: |δ|≥{eq['delta_min']} → 只需 "
                 f"{eq['headline']['sigma_point_rho0_n']} 次/臂（σ=0.4635, ρ=0）")
    ax.legend(fontsize=8.4); ax.grid(alpha=0.24, which="both")

    ax = fig.add_subplot(gs[0, 1])
    ns = np.arange(3, 201)
    for s, c in ((SIGMA_LOW, GRN), (SIGMA_POINT, BLU), (SIGMA_HIGH, RED)):
        ys = [tost_achieved_power(eq["delta_min"], s, int(n)) for n in ns]
        ax.plot(ns, ys, color=c, lw=2.2, label=f"σ={s}")
    ax.axhline(0.80, color=GRY, ls="--", lw=1.5, label="80% power")
    ax.axvline(B_ARMS, color=PUR, ls=":", lw=1.6, label=f"B 档 {B_ARMS} 臂")
    ax.set_xlabel("每臂训练次数"); ax.set_ylabel("TOST achieved power")
    ax.set_ylim(0, 1.02)
    ax.set_title(f"(b) B 档 {B_ARMS} 臂：σ=0.4635→"
                 f"{eq['headline']['B_51_power_sigma_point']:.0%} power；"
                 f"σ=0.2626→{eq['headline']['B_51_power_sigma_low']:.0%}")
    ax.legend(fontsize=8.4); ax.grid(alpha=0.24)
    fig.suptitle("C4 · 把「不可测」变成可交付：预设等效性终点的预算需求",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_mult(d: dict, path: str) -> None:
    mult, joint, r6 = d["multiplicity"], d["joint_conservative"], d["r6_refinement"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    rows = mult["rows"]
    labs = ["primary\nα=.05", "α/2", "α/4", "α/5"]
    ns = [r["n_per_arm"] for r in rows]
    ax.bar(labs, ns, color=[GRN, BLU, ORG, RED], alpha=0.9)
    for i, n in enumerate(ns):
        ax.text(i, n + 12, f"{n:,}", ha="center", fontsize=9.5)
    ax.axhline(200, color=GRY, ls="--", lw=1.5, label="预算 200/臂")
    ax.set_ylabel("每臂所需次数")
    ax.set_title("(a) C1 多重性：把 primary 塞进 Holm family 白损 1.488 倍\n"
                 "固定序列让 primary 独享 α=0.05")
    ax.legend(fontsize=8.6); ax.grid(alpha=0.22, axis="y")

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["C3 · 联合保守 n 与 SSR 偏倚\n\n",
             "δ 的 95% CI 下界 0.0752 × σ 的 95% CI 上界：\n\n"]
    for r in joint["rows"]:
        lines.append(f"  s={r['s_obs']}, n_R6={r['n_r6']:3d}  "
                     f"σ上界={r['sigma_ci_upper']:.4f}\n"
                     f"    点估计 n={r['n_point_delta_point_sigma']:>5,d}  "
                     f"σ上界 n={r['n_point_delta_upper_sigma']:>5,d}  "
                     f"联合 n={r['n_joint_conservative']:>6,d}\n")
    lines += ["\nR6 臂数精化（σ上界 ≤ 0.314016）：\n"]
    for r in r6["rows"]:
        hit = r["min_n_r6"] if r["min_n_r6"] is not None else "无解"
        lines.append(f"  s={r['s_obs']:.4f} → {hit}\n")
    lines += ["\n" + "SSR 警告：\n"
              "δ 与 σ 都来自同一批 v8 原型；\n"
              "真实栈若同一批臂既估 σ 又读终点，\n"
              "构成内部 pilot SSR，扰动 type I error。\n"
              "处置：blinded SSR 或独立 R6 队列。\n\n"
              "Q.3 区间自洽：\n"
              f"  n=4 χ² 精确区间 = {d['q3_selfcheck']['reconstructed_ci']}\n"
              f"  Q.3 一手区间   = {d['q3_selfcheck']['q3_ci']}\n"
              f"  吻合 = {d['q3_selfcheck']['matches']}"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.7, linespacing=1.36, family="monospace",
            bbox=dict(boxstyle="round", fc="#eef5fb", ec=BLU))
    ax.set_title("(b) 联合保守 n / R6 精化 / Q.3 自洽", fontsize=11.4, pad=10)
    fig.suptitle("C1 / C3 · 多重性位置、不确定性传播与 Q.3 区间的解析校验",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_evidence(d: dict, path: str) -> None:
    eq, neg = d["equivalence"], d["negative_prereg"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    ax.text(0.02, 0.98,
            "第十三轮 · 四处统计问题\n\n"
            "【C1】Holm 把预设 primary 也收进 family\n"
            "  α=0.01 → n 406→604（×1.488）\n"
            "  修订：固定序列，primary 独享 α=0.05\n"
            "  → **不改数据，省 1.488 倍**\n\n"
            "【C2】406 是 post-hoc power\n"
            "  用观测 δ=0.0942 反算，与 p 值单调对应\n"
            "  修订：预设 δ_min + 报告 MDE\n"
            f"  B 档 {B_ARMS} 臂 MDE：σ=0.4635→{mde(B_ARMS,SIGMA_POINT):.4f}\n"
            f"                    σ=0.2626→{mde(B_ARMS,SIGMA_LOW):.4f}\n\n"
            "【C3】δ 与 σ 同源 → 内部 pilot SSR\n"
            "  联合保守 n 406→299~2,028\n"
            "  处置：blinded SSR / 独立 R6 队列\n\n"
            "【C4】等效性可负担\n"
            f"  superiority  {eq['headline']['superiority_n']} 次/臂\n"
            f"  TOST δ_min=0.17  {eq['headline']['sigma_point_rho0_n']} 次/臂\n"
            f"  B 档 51 臂 power：{eq['headline']['B_51_power_sigma_point']:.0%}"
            f" / {eq['headline']['B_51_power_sigma_low']:.0%}\n\n"
            "【副产品】Q.3 区间 = n=4 χ² 精确区间\n"
            "  → 四种子确为 plateau check，非主臂方差",
            transform=ax.transAxes, va="top", fontsize=9.0,
            linespacing=1.38, family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    ax.set_title("(a) 发现与修订", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    ep = neg["equivalence_endpoint"]
    ax.text(0.02, 0.98,
            "阴性结论预注册 v13（独立文件）\n\n"
            "冻结的 prereg_v10 不改：\n"
            f"  {neg['prereg_hash_unchanged']}\n"
            "v11（G1）/ v12（统计层）仍有效\n\n"
            "【等效性终点】\n"
            f"  {ep['hypotheses']['H0']}\n"
            f"  {ep['hypotheses']['H1']}\n"
            f"  δ_min = {ep['delta_min']}\n"
            "  来源：§26 同权重两次评测差\n"
            f"  检验：{ep['test']}，{ep['ci']}\n"
            f"  n/臂：σ=0.4635 → "
            f"{ep['n_per_arm_rho0_sigma_point']}；"
            f"σ=0.2626 → {ep['n_per_arm_rho0_sigma_low']}\n\n"
            "【判定规则】\n"
            "  90%CI ⊂ (−0.17, 0.17) → 等效性成立\n"
            "  90%CI 跨边界       → 不确定\n"
            "  90%CI ⊂ (0.17, ∞)  → 转 superiority\n\n"
            "【限定】等效性 ≠ 选时无用；\n"
            "只等于「当前精度下检测不到\n≥0.17 的优势」。δ_min 必须\n"
            "在看数据前由外部依据定死。\n\n"
            "结论分级新增：\n"
            "  确认性（阴性）子类\n"
            "  → 结题也有可交付输出",
            transform=ax.transAxes, va="top", fontsize=9.0,
            linespacing=1.38, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 把结题改写成可检验结论", fontsize=11.4, pad=10)
    fig.suptitle("第十三轮 · 把「不可测」变成可交付：功效层修订与阴性结论预注册",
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
<title>A-RSI · 第十三轮 功效层修订与阴性结论预注册</title><style>
body{{font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;margin:0;background:#f6f7f9;color:#222}}
header{{background:#1f2d3d;color:#fff;padding:20px 30px}}
header h1{{margin:0 0 5px;font-size:21px}} header p{{margin:0;opacity:.82;font-size:13px}}
.wrap{{max-width:1260px;margin:22px auto;padding:0 20px}}
.tabs{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}}
.tab{{padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}}
.tab.active{{background:#27ae60;color:#fff;border-color:#27ae60}}
.pane{{display:none;background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:14px;text-align:center}}
.pane.active{{display:block}} .pane img{{max-width:100%}}
.hl{{background:#eaf5ea;border-left:4px solid #27ae60;padding:12px 16px;font-size:13px;line-height:1.8}}
.note{{background:#fff8e6;border-left:4px solid #e0a800;padding:12px 16px;font-size:13px;line-height:1.75;margin-top:14px}}
code{{background:#eef0f3;padding:1px 5px;border-radius:3px}}
</style></head><body>
<header><h1>A-RSI · 第十三轮：把「不可测」变成可交付</h1>
<p>post-hoc power · 多重性位置 · SSR 偏倚 · TOST 等效性 · 阴性结论预注册</p></header>
<div class="wrap"><div class="hl">
<b>不再只报坏消息。</b>前十二轮一路问「要跑多少次才能证明选时更优」，得到 406 → 5,310 →「结题是默认结局」。
本轮查出四处此前没审的统计问题：<b>C1</b> 把预设 primary 塞进 Holm family 白损 1.488 倍（改固定序列即可省下）；
<b>C2</b>「406」是用观测 δ 反算的 <b>post-hoc power</b>，与 p 值单调对应、不提供新信息，应改问 MDE；
<b>C3</b> δ 与 σ 同源构成内部 pilot SSR，联合保守 n 达 679~2,028；
<b>C4</b> 但 <b>等效性</b> H0: |δ|≥0.17 的 TOST 在 σ=0.4635、ρ=0 下只需 <b>99 次/臂</b>，
σ 收窄到 0.2626 时 B 档 51 臂即有 91% power —— <b>结题可以是一条预先定义、可检验、可发表的阴性结论</b>。
副产品：Q.3 的 [0.2626, 1.7282] 正是 n=4 的 χ² 精确区间，逐位吻合。
修订走独立文件，冻结 <code>prereg_v10.json</code> hash <code>dfe29ca653d5d60b</code> 不变。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为解析结论与预注册设计，未重跑训练；
δ_min=0.17 来自 §26 测量分辨率，必须在看数据前定死；ρ 未实测前一律用 ρ=0；
等效性 ≠「选时无用」，只等于「当前测量精度下检测不到 ≥0.17 的优势」；
σ 三情景来自 Q.3 四种子 plateau check，不是主训练臂终点方差。
</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v13.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 13")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/3] power-layer stress test + equivalence design ...")
    d = collect()
    print("[2/3] plotting ...")
    figs = [("figure_v13_posthoc.png", "post-hoc power 与 MDE"),
            ("figure_v13_tost.png", "TOST 等效性"),
            ("figure_v13_multiplicity.png", "多重性 / 联合保守 n"),
            ("figure_v13_evidence.png", "证据卡")]
    _fig_posthoc(d, os.path.join(outdir, figs[0][0]))
    _fig_tost(d, os.path.join(outdir, figs[1][0]))
    _fig_mult(d, os.path.join(outdir, figs[2][0]))
    _fig_evidence(d, os.path.join(outdir, figs[3][0]))
    print("[3/3] writing artifacts ...")
    with open(os.path.join(outdir, "metrics_v13.json"), "w",
              encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "negative_prereg_v13.json"), "w",
              encoding="utf-8") as f:
        json.dump(d["negative_prereg"], f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "amendment_v13.json"), "w",
              encoding="utf-8") as f:
        json.dump(d["amendment"], f, ensure_ascii=False, indent=2)
    _dashboard(outdir, figs)

    eq = d["equivalence"]["headline"]
    print("\n=== round 13 summary ===")
    print(f"  Q.3 χ² selfcheck        : {d['q3_selfcheck']['matches']} "
          f"({d['q3_selfcheck']['reconstructed_ci']})")
    print("  Holm α/5 vs primary     : "
          f"{d['multiplicity']['rows'][-1]['n_per_arm']} vs "
          f"{d['multiplicity']['rows'][0]['n_per_arm']} "
          f"(×{d['multiplicity']['rows'][-1]['ratio_to_primary']})")
    print(f"  B {B_ARMS} arms MDE       : "
          f"σ=0.4635→{mde(B_ARMS,SIGMA_POINT):.4f}, "
          f"σ=0.2626→{mde(B_ARMS,SIGMA_LOW):.4f}")
    print(f"  joint conservative n    : "
          f"{min(r['n_joint_conservative'] for r in d['joint_conservative']['rows'])}"
          f"~{max(r['n_joint_conservative'] for r in d['joint_conservative']['rows'])}")
    print(f"  TOST n (σ=0.4635,ρ=0)  : {eq['sigma_point_rho0_n']} "
          f"vs superiority {eq['superiority_n']}")
    print(f"  B {B_ARMS} arms TOST power: "
          f"σ=0.4635→{eq['B_51_power_sigma_point']:.1%}, "
          f"σ=0.2626→{eq['B_51_power_sigma_low']:.1%}")
    print(f"  R6 min arms for σ≤0.314 : "
          + ", ".join(f"s={r['s_obs']}→{r['min_n_r6']}"
                      for r in d["r6_refinement"]["rows"]))
    print(f"  prereg hash unchanged   : {d['amendment']['prereg_hash_unchanged']}")
    print(f"  outputs -> {outdir}")

    ok = (d["q3_selfcheck"]["matches"] is True
          and d["multiplicity"]["rows"][-1]["n_per_arm"] == 604
          and d["multiplicity"]["rows"][0]["n_per_arm"] == 406
          and eq["sigma_point_rho0_n"] == 99
          and eq["sigma_low_rho0_n"] == 36
          and eq["B_51_power_sigma_low"] > 0.90
          and eq["B_51_power_sigma_point"] < 0.60
          and d["r6_refinement"]["rows"][1]["min_n_r6"] == 73
          and d["amendment"]["prereg_hash_unchanged"] == PREREG_V10_HASH)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
