"""A-RSI · 第十五轮主入口（零训练算力）

    python main_v15.py

产出 `results/v15/`：
  metrics_v15.json         全部结构化结果
  amendment_v15.json       TOST 公式勘误修订
  protocol_v15.json        统一执行协议 v15（当前有效版）
  figure_v15_formula.png   前轮 vs 正确公式 + Monte Carlo 校验
  figure_v15_deltatrue.png δ_true 敏感性与结论翻转指数
  figure_v15_matrix.png    修正后档位矩阵与保守 n
  figure_v15_evidence.png  证据卡
  dashboard_v15.html       单页离线看板

根目录 `A_RSI_统一执行协议.json` 会更新为 v15 当前有效版。
不改动 v1–v14 的任何结果与工程内冻结文件。
"""
from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from equivalence_v15 import (N_INFLATION, OBSERVED_DELTA,
                             PREREG_V10_HASH, TIER_ARMS, Z_TOST_CORRECT,
                             Z_TOST_WRONG, tost_power_correct,
                             tost_power_wrong)
from protocol_v15 import (PREFLIGHT_CHECKS, collect_v15, preflight_check,
                          config_v14_historical, config_v15)
from stats_v12 import SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, sigma_ci_upper

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v15")
ROOT = os.path.dirname(HERE)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def collect() -> dict:
    d = collect_v15()
    d["config"] = {
        "delta_min": 0.17, "delta_observed": OBSERVED_DELTA,
        "sigma_scenarios": [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH],
        "tiers": TIER_ARMS, "prereg_hash": PREREG_V10_HASH,
        "generated_at": datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=8))
        ).strftime("%Y-%m-%d %H:%M:%S %Z"),
    }
    return d


# ---------------------------------------------------------------------------
def _fig_formula(d: dict, path: str) -> None:
    f, mc = d["formula"], d["monte_carlo"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    rows = f["rows"]
    labels = [f"Δ={r['delta_min']:g}\nσ={r['sigma_train']:g}"
              for r in rows]
    x = np.arange(len(rows)); w = 0.38
    ax.bar(x - w / 2, [r["n_wrong_v13"] for r in rows], w,
           color=RED, alpha=0.9, label="v13/v14（错）")
    ax.bar(x + w / 2, [r["n_correct_v15"] for r in rows], w,
           color=GRN, alpha=0.9, label="v15（正确）")
    ax.set_yscale("log"); ax.set_ylabel("每臂次数（对数轴）")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7.6)
    for i, r in enumerate(rows):
        ax.text(i + w / 2, r["n_correct_v15"] * 1.15,
                f"×{r['n_correct_v15']/r['n_wrong_v13']:.2f}",
                ha="center", fontsize=7.6, color=GRN)
    ax.set_title(f"(a) 漏了 β/2：n 系统性低估 {N_INFLATION:.3f} 倍\n"
                 f"z 错={Z_TOST_WRONG:.4f} → 对={Z_TOST_CORRECT:.4f}")
    ax.legend(fontsize=8.6); ax.grid(alpha=0.22, axis="y", which="both")

    ax = fig.add_subplot(gs[0, 1])
    ns = np.arange(20, 401)
    ax.plot(ns, [tost_power_wrong(0.17, SIGMA_POINT, int(n)) for n in ns],
            color=RED, lw=2.1, ls="--", label="前轮单尾近似（高估）")
    ax.plot(ns, [tost_power_correct(0.17, SIGMA_POINT, int(n)) for n in ns],
            color=GRN, lw=2.4, label="v15 双尾闭式（正确）")
    ax.axhline(0.80, color=GRY, ls=":", lw=1.5, label="80% power")
    for n, c, lab in ((99, RED, "v13 n=99"), (136, GRN, "v15 n=136")):
        p = tost_power_correct(0.17, SIGMA_POINT, n)
        ax.scatter([n], [p], color=c, s=85, zorder=5)
        ax.annotate(f"{lab}\npower={p:.3f}", (n, p),
                    textcoords="offset points", xytext=(12, -20),
                    fontsize=8.6, color=c)
    ax.set_xlabel("每臂次数"); ax.set_ylabel("TOST power（δ_true=0）")
    ax.set_ylim(0, 1.02)
    ax.set_title("(b) achieved_power 也漏了下尾\n"
                 "v13 自认 80% 的 99 次/臂，真实只有 0.606")
    ax.legend(fontsize=8.4); ax.grid(alpha=0.24)
    fig.suptitle("E1 · 核心勘误：TOST 要两个单侧同时拒绝，分位数必须是 β/2",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)

    # MC 校验以文字形式补在证据卡，不单独占一张图
    return mc


def _fig_deltatrue(d: dict, path: str) -> None:
    dt, mix = d["delta_true"], d["conclusion_mix"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    for n, c in ((51, ORG), (99, BLU), (136, PUR), (200, GRN), (400, RED)):
        ys = [next(r["p_equivalence"] for r in dt["rows"]
                   if r["n"] == n and r["delta_true"] == x)
              for x in dt["deltas"]]
        ax.plot(dt["deltas"], ys, "o-", color=c, lw=2, ms=4,
                label=f"n={n}")
    ax.axvline(OBSERVED_DELTA, color=GRY, ls=":", lw=1.7,
               label=f"v8 观测 δ={OBSERVED_DELTA}")
    ax.axvline(0.17, color=RED, ls="--", lw=1.5, label="δ_min=0.17")
    ax.axhline(0.80, color=GRY, ls=":", lw=1.2)
    ax.set_xlabel("δ_true（pp）"); ax.set_ylabel("等效性 power")
    ax.set_ylim(0, 1.02)
    ax.set_title(f"(a) E2 · δ_true≠0 时 power 崩塌\n"
                 f"n=136：δ=0→{dt['headline']['n_136_dt_0']:.3f}，"
                 f"δ=0.0942→{dt['headline']['n_136_dt_observed']:.3f}")
    ax.legend(fontsize=8.2, ncol=2); ax.grid(alpha=0.24)

    ax = fig.add_subplot(gs[0, 1])
    xs = [r["delta_true"] for r in mix["rows"]]
    ax.plot(xs, [r["p_equivalence"] for r in mix["rows"]], "o-",
            color=GRN, lw=2.2, ms=5, label="P(等效性成立)")
    ax.plot(xs, [r["p_superiority"] for r in mix["rows"]], "s-",
            color=BLU, lw=2.2, ms=5, label="P(优势显著)")
    ax.plot(xs, [r["flip_index"] for r in mix["rows"]], "^--",
            color=RED, lw=1.9, ms=5, label="翻转指数")
    ax.axvline(OBSERVED_DELTA, color=GRY, ls=":", lw=1.6)
    ax.set_xlabel("δ_true（pp）"); ax.set_ylabel("概率 / 指数")
    ax.set_ylim(0, 1.02)
    w = mix["worst"]
    ax.annotate(f"δ={w['delta_true']}\n近 50/50",
                (w["delta_true"], 0.5), textcoords="offset points",
                xytext=(-56, 14), fontsize=8.8, color=RED)
    ax.set_title(f"(b) E5 · n={mix['n']} 的结论分布与翻转风险\n"
                 f"最坏 δ={w['delta_true']}：等效 {w['p_equivalence']:.3f} "
                 f"/ 优势 {w['p_superiority']:.3f}")
    ax.legend(fontsize=8.4); ax.grid(alpha=0.24)
    fig.suptitle("E2 / E5 · 等效性不是稳拿的阴性结论；同一协议可能给出相反结论",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_matrix(d: dict, path: str) -> None:
    m, cons = d["tier_matrix"], d["conservative_tost"]
    tiers = list(TIER_ARMS.keys()); ss = [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH]
    M = np.zeros((len(tiers), len(ss))); Mo = np.zeros_like(M)
    for r in m["rows"]:
        i, j = tiers.index(r["tier"]), ss.index(r["sigma_train"])
        M[i, j] = r["power_dt0"]; Mo[i, j] = r["power_dt_observed"]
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
        ax.text(j, i, f"{r['power_dt0']:.0%}\n{r['verdict']}",
                ha="center", va="center", fontsize=8.0, color="#111")
    ax.set_title("(a) 修正后等效性 power（σ 上界口径，δ_true=0）\n"
                 "B 档 51 臂不再可交付 → 整体上移一档")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="power")

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    h = cons["headline"]
    lines = ["E4 · 全部数字重算（δ_min=0.17, ρ=0, R6=73）\n\n",
             "【保守 TOST n】\n"]
    for r in cons["rows"]:
        lines.append(f"  s={r['s_obs']:.4f}  σ上界={r['sigma_ci_upper']:.4f}\n"
                     f"    点估计 {r['n_point_correct']:>6,d}  "
                     f"保守 {r['n_conservative_correct']:>6,d}  "
                     f"(v14 错值 {r['n_conservative_wrong_v14']:>6,d})\n")
    lines += ["\n【作废 → 生效】\n",
              "  v13  99        → 136\n",
              f"  v14  138 保守  → {h['s_0.4635']}\n",
              f"  v14  49  保守  → {h['s_0.2626']}\n",
              f"  v14  1,831     → {h['s_1.7282']:,}\n",
              f"  D1 地板 7      → {d['delta_min_grid']['floor_correct']}\n\n",
              "【δ_min 网格（σ=0.4635）】\n"]
    for v in d["delta_min_grid"]["rows"]:
        if abs(v["sigma_train"] - SIGMA_POINT) < 1e-9:
            lines.append(f"  {v['basis']:26s} {v['n_wrong']:>6,d} → "
                         f"{v['n_correct']:>6,d}\n")
    lines += ["\n【档位建议（整体上移一档）】\n",
              "  s≤0.2626 → B+ 99 臂（94%）\n",
              "  s≈0.4635 → C 200 臂（83%）\n",
              f"  若 δ_true≈{OBSERVED_DELTA} → 再上移一档\n",
              "  s≥1.7282 → 2,536 次/臂，不可测\n\n",
              "前两格仍 ≤200 ⇒ 阴性路径依旧\n比 superiority 可负担。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.3, linespacing=1.28, family="monospace",
            bbox=dict(boxstyle="round", fc="#eef5fb", ec=BLU))
    ax.set_title("(b) 重算清单", fontsize=11.4, pad=10)
    fig.suptitle("E4 · 修正后的保守样本量与档位决策矩阵",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_evidence(d: dict, path: str) -> None:
    f, mc, pf = d["formula"], d["monte_carlo"], d["preflight"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    ax.text(0.02, 0.98,
            "第十五轮 · 一次自我勘误\n\n"
            "【E1 核心】TOST 漏了 β/2\n"
            f"  z 错 {Z_TOST_WRONG:.4f} → 对 {Z_TOST_CORRECT:.4f}\n"
            f"  n 低估 {N_INFLATION:.4f} 倍\n"
            "  achieved_power 漏下尾，高估 ~0.20\n"
            "  两个错误互相抵消 → 十四轮自检全过\n\n"
            "【E3 Monte Carlo】\n"
            f"  {mc['n_sim']:,} 次 · seed {mc['seed']}\n"
            f"  MC 与闭式最大偏差 {mc['max_abs_mc_minus_analytic']}\n"
            f"  δ=0 → eq {mc['rows'][0]['mc_equivalence']:.3f}（应 0.80）\n"
            f"  δ=δ_min → eq {mc['rows'][1]['mc_equivalence']:.3f}（应 0.05）\n"
            f"  四种 δ 下 both=0：{mc['all_both_reject_zero']}\n\n"
            "【E2】δ_true=0.0942 时\n"
            f"  n=136 power {d['delta_true']['headline']['n_136_dt_observed']:.3f}\n"
            "  → 等效性不是稳拿的阴性结论\n\n"
            "【E5】结论翻转\n"
            f"  最坏 δ={d['conclusion_mix']['worst']['delta_true']}\n"
            f"  等效 {d['conclusion_mix']['worst']['p_equivalence']:.3f} / "
            f"优势 {d['conclusion_mix']['worst']['p_superiority']:.3f}\n\n"
            f"冻结 hash 不变：{d['protocol']['prereg_hash_unchanged']}",
            transform=ax.transAxes, va="top", fontsize=8.9,
            linespacing=1.33, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdf0e6", ec=ORG))
    ax.set_title("(a) 勘误与实证", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["E6 · 把防线前移：pre-flight 12 条\n\n",
             "前十四轮的 lint 都在**报告写完之后**检查；\n"
             "公式错误在跑之前就写错了，报告再完整\n"
             "也不会自己暴露。\n\n",
             f"  v14 配置 → {pf['v14_config_status']}\n",
             f"    命中 {pf['v14_violations']}\n",
             f"    P9/P10/P11 = z / power / 预算门\n",
             f"  v15 配置 → {pf['v15_config_status']}"
             f"（{len(pf['v15_passed'])}/12 通过）\n\n",
             "**如果上一轮就有这道防线，\n"
             "  这次勘误当场就会被拦住**\n\n",
             "【协议 v15】\n",
             f"  合并 {len(d['protocol']['consolidates'])} 份文件\n",
             f"  报告 lint 17 → {d['protocol']['reporting_checklist_count']} 条\n"
             "    （+V18 结论稳定性）\n",
             f"  根目录统一执行协议已更新为当前有效版\n",
             "  工程内 v14 JSON 保留留痕\n\n",
             "【仍待拍板】\n"]
    short = ["δ_min 基准（看数据前写死）",
             "档位（v15 整体上移一档）",
             "启动日（start_date=null）",
             "交付形态"]
    for x in short:
        lines.append(f"  · {x}\n")
    lines += ["\n【边界】未重跑训练；ρ 未实测用 ρ=0；\n"
              "δ_min 基准须看数据前写死；\n"
              "等效性 ≠ 选时无用；\n"
              "历史 test 保留旧断言以维持可追溯。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.4, linespacing=1.28, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 启动前校验与协议 v15", fontsize=11.4, pad=10)
    fig.suptitle("第十五轮 · 用 Monte Carlo 抓出十四轮自检没能发现的错误",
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
<title>A-RSI · 第十五轮 TOST 公式勘误与启动前校验</title><style>
body{{font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;margin:0;background:#f6f7f9;color:#222}}
header{{background:#1f2d3d;color:#fff;padding:20px 30px}}
header h1{{margin:0 0 5px;font-size:21px}} header p{{margin:0;opacity:.82;font-size:13px}}
.wrap{{max-width:1260px;margin:22px auto;padding:0 20px}}
.tabs{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}}
.tab{{padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}}
.tab.active{{background:#c0392b;color:#fff;border-color:#c0392b}}
.pane{{display:none;background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:14px;text-align:center}}
.pane.active{{display:block}} .pane img{{max-width:100%}}
.hl{{background:#fdecea;border-left:4px solid #c0392b;padding:12px 16px;font-size:13px;line-height:1.8}}
.note{{background:#fff8e6;border-left:4px solid #e0a800;padding:12px 16px;font-size:13px;line-height:1.75;margin-top:14px}}
code{{background:#eef0f3;padding:1px 5px;border-radius:3px}}
</style></head><body>
<header><h1>A-RSI · 第十五轮：一次自我勘误</h1>
<p>TOST 漏了 β/2 · Monte Carlo 实证 · δ_true 敏感性 · pre-flight 启动前校验</p></header>
<div class="wrap"><div class="hl">
<b>前十四轮的等效性路径全建立在错误的 TOST 样本量上。</b>TOST 要<b>两个单侧同时拒绝</b>：
<code>power = 2Φ(Δ/se − z<sub>1−α</sub>) − 1</code> ⇒ 分位数应为
<code>z<sub>1−α</sub> + z<sub>1−β/2</sub> = 2.9264</code>，而 v13 用了单个单侧检验的
<code>2.4865</code>，所有 n 低估 <b>1.385 倍</b>；同时 achieved_power 漏掉下尾，把 power 高估约 0.20。
两个错误互相抵消，所以十四轮自检一直「通过」。
<b>40 万次固定 seed Monte Carlo</b> 实证：正确 n=136 处 power≈0.800，旧 n=99 处真实 power=0.606；
δ_true=δ_min 时拒绝率≈0.05；四种 δ_true 下两终点<b>同时拒绝率恒为 0</b>。
重算后：v13 的 99 → <b>136</b>，v14 的保守 138 → <b>191</b>，B 档 51 臂 power 从 82% 降到 <b>64%</b>（档位整体上移一档）。
另查出 <b>E2</b> 所有 power 都假设 δ_true=0，代入 v8 观测 0.0942 后 n=136 仅 <b>36.5%</b>；
<b>E5</b> δ≈0.0942 时同一协议有近 50/50 概率给出方向相反的确认性结论。
新增 <b>12 条 pre-flight 启动前配置检查</b>——把 v14 配置喂进去会精确命中 P9/P10/P11。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为解析结论、Monte Carlo 与协议设计，<b>未重跑训练</b>；
ρ 未实测前用 ρ=0；δ_min 基准须看数据前写死；等效性 ≠ 选时无用；
v13/v14 的 TOST 数字全部作废但工程内历史文件保留留痕，根目录统一执行协议已更新为 v15 当前有效版；
冻结 <code>prereg_v10.json</code> hash <code>dfe29ca653d5d60b</code> 不变。
</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v15.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 15")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/3] TOST formula audit + Monte Carlo + preflight ...")
    d = collect()
    print("[2/3] plotting ...")
    figs = [("figure_v15_formula.png", "公式勘误与 MC 校验"),
            ("figure_v15_deltatrue.png", "δ_true 敏感性与翻转"),
            ("figure_v15_matrix.png", "重算档位矩阵"),
            ("figure_v15_evidence.png", "证据卡")]
    _fig_formula(d, os.path.join(outdir, figs[0][0]))
    _fig_deltatrue(d, os.path.join(outdir, figs[1][0]))
    _fig_matrix(d, os.path.join(outdir, figs[2][0]))
    _fig_evidence(d, os.path.join(outdir, figs[3][0]))
    print("[3/3] writing artifacts ...")
    for name, key in (("metrics_v15.json", None),
                      ("amendment_v15.json", "amendment"),
                      ("protocol_v15.json", "protocol")):
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
            json.dump(d if key is None else d[key], f,
                      ensure_ascii=False, indent=2)
    _dashboard(outdir, figs)

    # 当前有效协议同步到根目录（工程内 v14 保留留痕）
    shutil.copyfile(os.path.join(outdir, "protocol_v15.json"),
                    os.path.join(ROOT, "A_RSI_统一执行协议.json"))

    f, mc, cons, pf = (d["formula"], d["monte_carlo"],
                       d["conservative_tost"], d["preflight"])
    print("\n=== round 15 summary ===")
    print(f"  z wrong → correct      : {Z_TOST_WRONG:.6f} → {Z_TOST_CORRECT:.6f}"
          f"  (n ×{N_INFLATION:.4f})")
    print(f"  power at v13 n=99      : "
          f"{tost_power_correct(0.17, SIGMA_POINT, 99):.4f} (前轮报 0.803)")
    print(f"  power at v15 n=136     : "
          f"{tost_power_correct(0.17, SIGMA_POINT, 136):.4f}")
    print(f"  MC {mc['n_sim']:,} sims     : max|MC−analytic|="
          f"{mc['max_abs_mc_minus_analytic']}, both_reject_zero="
          f"{mc['all_both_reject_zero']}")
    print(f"  δ_true=0.0942 n=136    : "
          f"{d['delta_true']['headline']['n_136_dt_observed']:.4f}")
    print(f"  conservative TOST      : "
          f"{cons['headline']['s_0.2626']} / "
          f"{cons['headline']['s_0.4635']} / "
          f"{cons['headline']['s_1.7282']:,}")
    print(f"  B 51 power corrected   : "
          f"{next(r for r in d['tier_matrix']['rows'] if r['tier']=='B' and r['sigma_train']==SIGMA_LOW)['power_dt0']}")
    print(f"  preflight              : v14={pf['v14_config_status']} "
          f"{pf['v14_violations']}  v15={pf['v15_config_status']}")
    print(f"  reporting lint         : "
          f"{d['protocol']['reporting_checklist_count']} 条")
    print(f"  prereg hash unchanged  : {d['protocol']['prereg_hash_unchanged']}")
    print(f"  outputs -> {outdir} (+ root protocol updated)")

    ok = (abs(N_INFLATION - 1.385163) < 1e-5
          and abs(tost_power_correct(0.17, SIGMA_POINT, 99) - 0.6063) < 2e-3
          and abs(tost_power_correct(0.17, SIGMA_POINT, 136) - 0.8004) < 2e-3
          and mc["all_both_reject_zero"] is True
          and mc["max_abs_mc_minus_analytic"] < 0.005
          and cons["headline"]["s_0.4635"] == 191
          and cons["headline"]["s_0.2626"] == 67
          and cons["headline"]["s_1.7282"] == 2536
          and d["delta_min_grid"]["floor_correct"] == 9
          and pf["v14_config_status"] == "noncompliant"
          and set(pf["v14_violations"]) >= {"P9", "P10", "P11"}
          and pf["v15_config_status"] == "compliant"
          and d["protocol"]["reporting_checklist_count"] == 18
          and d["protocol"]["prereg_hash_unchanged"] == PREREG_V10_HASH)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
