"""A-RSI · 第十六轮主入口（零训练算力）

    python main_v16.py

产出 `results/v16/`：
  metrics_v16.json / amendment_v16.json / protocol_v16.json
  figure_v16_provenance.png / figure_v16_exclusivity.png
  figure_v16_contract.png / figure_v16_evidence.png
  dashboard_v16.html

根目录 `A_RSI_统一执行协议.json` 更新为 v16 当前有效版。
不改动 v1–v15 的任何工程文件与冻结预注册。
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

from audit_v16 import (ABS_CLAIMS, DELTA_MIN, PRIOR_TAUS, SD_DIFF,
                       SYSTEM_CONTRACT_CHECKS, load_v8_primary,
                       rejection_regions)
from protocol_v16 import collect_v16
from stats_v12 import PREREG_V10_HASH, SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v16")
ROOT = os.path.dirname(HERE)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def collect() -> dict:
    d = collect_v16()
    d["config"] = {
        "delta_min": DELTA_MIN, "delta_observed": 0.0942,
        "sigma_scenarios": [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH],
        "prereg_hash": PREREG_V10_HASH,
        "generated_at": datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=8))
        ).strftime("%Y-%m-%d %H:%M:%S %Z"),
    }
    return d


# ---------------------------------------------------------------------------
def _fig_provenance(d: dict, path: str) -> None:
    ci, prior = d["delta_ci"], d["prior"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    fh = ci["first_hand"]
    ax.text(0.02, 0.98,
            "G1 · 一手溯源：δ 的 CI 引错了三轮\n\n"
            "【v8 一手记录】\n"
            f"  mean_diff = {fh['mean_diff']}\n"
            f"  ci95      = {fh['ci95']}\n"
            f"  n_pairs   = {fh['n_pairs']}，8/8 种子同号\n"
            f"  win_rate  = {fh['win_rate']}，p_holm = {fh['p_holm']}\n"
            f"  noise_level = {fh['noise_level']}\n"
            f"  半宽 {ci['derived']['ci_half_width']}，se = "
            f"{ci['derived']['se_v8']}\n\n"
            "【v13 起误用】\n"
            f"  [{ci['wrong_ci_used_since_v13'][0]}, "
            f"{ci['wrong_ci_used_since_v13'][1]}]\n"
            f"  半宽 {ci['wrong_half_width']} → 宽 "
            f"{ci['width_ratio']} 倍\n"
            "  来源不明；`后续研究计划.md:99` 自己\n"
            "  写的却是 [0.0835, 0.105]\n\n"
            "【传播链】\n"
            "  v13 联合保守 n（δ_low=0.0752）\n"
            "  v14 协议 delta_observed_ci\n"
            "  v15 δ_true 网格 / 翻转表\n"
            "  三份报告 + 总览卡\n\n"
            "【修正】\n"
            "  联合保守 n 收窄 ~19%\n"
            "  679→550 / 299→243 / 2028→1645 / 735→596",
            transform=ax.transAxes, va="top", fontsize=8.8,
            linespacing=1.30, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdecea", ec=RED))
    ax.set_title("(a) 一手引用错误与传播", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1])
    ns = [r["n"] for r in prior["rows"]]
    labels = {"v8_se_narrow": "v8 se（窄）",
              "v8_sd_paired": "v8 sd_paired",
              "experiment_se_scale": "τ≈实验 se",
              "delta_min_scale": "τ≈δ_min",
              "sigma_train_scale": "τ≈σ_train"}
    for k, lab in labels.items():
        ys = [100 * r[k] for r in prior["rows"]]
        ax.plot(ns, ys, "o-", lw=2.1, ms=5, label=lab)
    ax.axvline(200, color=GRY, ls=":", lw=1.5)
    ax.set_xscale("log"); ax.set_xlabel("每臂次数（对数轴）")
    ax.set_ylabel("先验→后验收缩（%）")
    ax.set_ylim(0, 102)
    ax.annotate("n=200 照搬 v8 窄先验\n仅缩小 0.9%",
                (200, 0.9), textcoords="offset points", xytext=(-118, 34),
                fontsize=8.6, color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.1))
    ax.set_title(f"(b) G3 · 先验可迁移性\n"
                 f"v8 sd={prior['sd_paired_v8']:.6f} vs 真实栈 "
                 f"{prior['sd_diff_real_stack']:.4f}（差 {prior['ratio']}×）")
    ax.legend(fontsize=8.2, ncol=2); ax.grid(alpha=0.24, which="both")
    fig.suptitle("G1 / G3 · 一手数字溯源与「这个实验值不值得跑」",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_exclusivity(d: dict, path: str) -> None:
    exc, mc = d["exclusivity"], d["joint_mc"]
    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    ns = np.arange(50, 701)
    se = SD_DIFF / np.sqrt(ns)
    tost_up = DELTA_MIN - 1.644854 * se
    sup_lo = 1.959964 * se
    ax.plot(ns, tost_up, color=GRN, lw=2.3, label="TOST 拒绝上界 Δ−z₁·se")
    ax.plot(ns, sup_lo, color=BLU, lw=2.3, label="双尾 sup 拒绝下界 z₂·se")
    ax.fill_between(ns, sup_lo, tost_up, where=tost_up > sup_lo,
                    color=RED, alpha=0.25, label="两域重叠区")
    ax.axvline(exc["n_critical"], color=RED, ls="--", lw=1.8,
               label=f"n_crit = {exc['n_critical']:.2f}")
    ax.axvline(200, color=GRY, ls=":", lw=1.3, label="n=200")
    ax.set_xlabel("每臂次数"); ax.set_ylabel("|δ_hat| 阈值（pp）")
    ax.set_ylim(0, 0.19)
    ax.set_title("(a) G2 · 互斥性有临界点\n"
                 f"n ≥ {exc['n_first_overlap']} 时两拒绝域重叠")
    ax.legend(fontsize=8.2); ax.grid(alpha=0.24)

    ax = fig.add_subplot(gs[0, 1])
    rows = mc["rows"]; xs = [r["n"] for r in rows]
    ax.plot(xs, [r["p_both"] for r in rows], "o-", color=RED, lw=2.4,
            ms=6, label="同时拒绝（v14 认为恒为 0）")
    ax.plot(xs, [r["p_indeterminate"] for r in rows], "s--", color=ORG,
            lw=2.0, ms=5, label="不确定分支")
    ax.plot(xs, [r["p_eq_only"] for r in rows], "^:", color=GRN,
            lw=1.8, ms=5, label="仅等效")
    ax.plot(xs, [r["p_sup_only"] for r in rows], "v:", color=BLU,
            lw=1.8, ms=5, label="仅优势")
    ax.axvline(exc["n_first_overlap"], color=RED, ls="--", lw=1.6)
    ax.set_xscale("log"); ax.set_xlabel("每臂次数（对数轴）")
    ax.set_ylabel("概率（δ_true=0.0942）"); ax.set_ylim(0, 1.0)
    h = mc["headline"]
    ax.annotate(f"n=400: both={h['n_400_both']}",
                (400, h["n_400_both"]), textcoords="offset points",
                xytext=(-70, 14), fontsize=8.8, color=RED)
    ax.set_title(f"(b) MC {mc['n_sim']:,} 次：重叠区实证\n"
                 f"n=692 时同时拒绝 {h['n_692_both']}")
    ax.legend(fontsize=8.2); ax.grid(alpha=0.24, which="both")
    fig.suptitle("G2 · v14「FWER 不叠加」只在 n ≤ 206 成立",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_contract(d: dict, path: str) -> None:
    c = d["contract"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["G4 · abs 页 7 条一手声明逐条对齐\n\n"]
    for a in ABS_CLAIMS:
        mark = "[OK]" if a["covered"] is True else (
            "[~]" if a["covered"] == "partial" else "[  ]")
        lines.append(f" {mark} {a['id']}  {a['claim']}\n")
        lines.append(f"      {a['v15_status'][:44]}\n")
        if a["new_check"]:
            lines.append(f"      → 新增 {a['new_check']}\n")
        lines.append("\n")
    lines.append(f" 完整覆盖 {c['n_fully_covered']}/{c['n_claims']}；"
                 f"缺口 {c['n_gaps']} 条\n")
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.0, linespacing=1.20, family="monospace",
            bbox=dict(boxstyle="round", fc="#eef5fb", ec=BLU))
    ax.set_title("(a) 一手契约覆盖矩阵", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["新增系统契约验收项 C1–C6\n\n"]
    for x in SYSTEM_CONTRACT_CHECKS:
        lines.append(f"  {x['id']}  {x['label']}\n\n")
    lines += ["【协议 v16 双轨】\n",
              "  统计轨：18 条 lint + V19/V20 → 20 条\n",
              "  契约轨：C1–C6 随主结果一起交付\n",
              "  pre-flight：12 → 16 条\n",
              "    P13 先验 DGP / P14 互斥临界 n\n",
              "    P15 第四分支 / P16 系统契约\n\n",
              f"  v15 配置 → {d['preflight']['v15_config_status']}\n",
              f"    命中 {d['preflight']['v15_violations']}\n",
              f"  v16 配置 → {d['preflight']['v16_config_status']}"
              f"（{len(d['preflight']['v16_passed'])}/16）\n\n",
              "【边界】这些是论文自己声称的性质，\n"
              "验收它们不等于承认主增益，\n"
              "只是让复现可核查。\n\n",
              f"冻结 hash：{d['protocol']['prereg_hash_unchanged']}"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.5, linespacing=1.25, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 双轨协议与 pre-flight", fontsize=11.4, pad=10)
    fig.suptitle("G4 · 把论文对自己系统的承诺变成可验收清单",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_evidence(d: dict, path: str) -> None:
    ci, exc, prior, c = (d["delta_ci"], d["exclusivity"],
                         d["prior"], d["contract"])
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    ax.text(0.02, 0.98,
            "第十六轮 · 四处新发现\n\n"
            "【G1】δ 的 CI 引错三轮\n"
            f"  一手 [{ci['first_hand']['ci95'][0]}, "
            f"{ci['first_hand']['ci95'][1]}]\n"
            f"  误用 [{ci['wrong_ci_used_since_v13'][0]}, "
            f"{ci['wrong_ci_used_since_v13'][1]}]\n"
            f"  宽 {ci['width_ratio']} 倍；联合保守 n 收窄 ~19%\n\n"
            "【G2】互斥性有临界点（核心）\n"
            f"  n_crit = {exc['n_critical']:.2f} → n≥"
            f"{exc['n_first_overlap']} 重叠\n"
            f"  n=400 同时拒绝 {d['joint_mc']['headline']['n_400_both']}\n"
            f"  n=692 同时拒绝 {d['joint_mc']['headline']['n_692_both']}\n"
            "  v14「无需 Bonferroni」只在小样本成立\n"
            "  → 第四分支「小但显著」+ α 方案\n\n"
            "【G3】先验不可迁移\n"
            f"  v8 sd={prior['sd_paired_v8']:.6f} vs "
            f"{prior['sd_diff_real_stack']:.4f}\n"
            f"  差 {prior['ratio']} 倍；n=200 窄先验只收缩 "
            f"{prior['headline']['shrink_v8_narrow_n200']*100:.1f}%\n"
            "  → τ/se≪1 时资源应投 R6 降 σ\n\n"
            "【G4】契约缺口\n"
            f"  abs 页 7 条声明，仅 {c['n_fully_covered']} 条完整覆盖\n"
            f"  新增 C1–C6；协议改双轨\n\n"
            f"冻结 hash 不变：{d['protocol']['prereg_hash_unchanged']}",
            transform=ax.transAxes, va="top", fontsize=8.8,
            linespacing=1.30, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdf0e6", ec=ORG))
    ax.set_title("(a) 发现总览", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    p = d["protocol"]
    lines = ["协议 v16 · 当前有效版\n\n",
             f"  合并 {len(p['consolidates'])} 份文件\n",
             f"  δ CI → {p['design']['delta_observed_ci']}\n",
             f"  判定规则 {len(p['endpoints']['equivalence']['decision_rules'])} 条"
             "（+小但显著）\n",
             f"  pre-flight {p['preflight_check_count']} 条\n",
             f"  lint {p['reporting_checklist_count']} 条（+V19/V20）\n",
             f"  系统契约 {len(p['system_contract']['checks'])} 项\n\n",
             "【α 方案（档位 >206 必选）】\n"]
    for r in d["alpha_options"]["rows"]:
        lines.append(f"  {r['scheme']}\n"
                     f"    n_eq={r['n_equivalence']}, "
                     f"n_crit={r['n_critical']}\n")
    lines += ["\n【仍待拍板】\n",
              "  δ_min 基准（看数据前写死）\n",
              "  先验 DGP 与 τ/se 判据（新增）\n",
              "  档位（>206 臂须先定 α 方案）\n",
              "  启动日 start_date = null\n",
              "  交付形态\n\n",
              "【留痕】v1–v15 工程文件与历史\n"
              "自检断言保留原样；当前有效\n"
              "数字一律以 v16 为准。\n\n",
              "【边界】全部为解析 / MC / 协议\n"
              "设计，未重跑训练；等效性 ≠\n"
              "选时无用；ρ 未实测用 ρ=0。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.4, linespacing=1.24, family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    ax.set_title("(b) 协议 v16", fontsize=11.4, pad=10)
    fig.suptitle("第十六轮 · 从「公式对不对」回到「数字从哪来、承诺有没有验收」",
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
<title>A-RSI · 第十六轮 一手溯源与互斥边界</title><style>
body{{font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;margin:0;background:#f6f7f9;color:#222}}
header{{background:#1f2d3d;color:#fff;padding:20px 30px}}
header h1{{margin:0 0 5px;font-size:21px}} header p{{margin:0;opacity:.82;font-size:13px}}
.wrap{{max-width:1260px;margin:22px auto;padding:0 20px}}
.tabs{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}}
.tab{{padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}}
.tab.active{{background:#2980b9;color:#fff;border-color:#2980b9}}
.pane{{display:none;background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:14px;text-align:center}}
.pane.active{{display:block}} .pane img{{max-width:100%}}
.hl{{background:#eaf2fb;border-left:4px solid #2980b9;padding:12px 16px;font-size:13px;line-height:1.8}}
.note{{background:#fff8e6;border-left:4px solid #e0a800;padding:12px 16px;font-size:13px;line-height:1.75;margin-top:14px}}
code{{background:#eef0f3;padding:1px 5px;border-radius:3px}}
</style></head><body>
<header><h1>A-RSI · 第十六轮：数字从哪来，承诺有没有验收</h1>
<p>一手 CI 溯源 · 互斥性临界 n · 先验可迁移性 · abs 页系统契约对齐</p></header>
<div class="wrap"><div class="hl">
<b>换两个问法。</b>前十五轮把公式审到 Monte Carlo 级别，本轮改问「这些数字来自哪份一手文件」和
「协议有没有覆盖论文自己承诺的系统契约」。
<b>G1</b>：v8 一手 <code>A-RSI − Fixed-5</code> 的 CI 是 <code>[0.0835, 0.105]</code>，
v13 起误用 <code>[0.0752, 0.1130]</code>（宽 1.758 倍、来源不明），跨三轮传播到协议、报告与敏感性网格。
<b>G2（核心）</b>：v14「两拒绝域互斥 ⇒ FWER 不叠加」只在 <code>n ≤ 206</code> 成立——
TOST 上界 <code>Δ−z₁·se</code> 与双尾 sup 下界 <code>z₂·se</code> 在
<code>se &lt; Δ/(z₁+z₂)=0.047159</code> 时重叠；40 万次 MC 显示 n=400 同时拒绝率 <b>0.519</b>、n=692 <b>0.858</b>，
而 v15 的 MC 只在 n=136 验证就外推到全档位。
<b>G3</b>：v8 配对差 sd 与真实栈差 <b>52.7 倍</b>，照搬窄先验时 200 臂实验只把 δ 不确定性缩小 <b>0.9%</b>——
结论实验前就预定，资源应优先投 R6 降 σ。
<b>G4</b>：用户 abs 页 7 条一手声明仅 1 条完整进入协议，新增 C1–C6 系统契约验收项，协议改「统计 + 契约」双轨。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为解析结论、Monte Carlo 与协议设计，<b>未重跑训练</b>；
ρ 未实测前用 ρ=0；δ_min 基准须看数据前写死；等效性 ≠ 选时无用；
v13–v15 的 TOST 数字已由 v15 作废，本轮进一步修正 δ CI 引用与互斥性结论的适用边界；
工程内历史文件与旧自检断言保留留痕，根目录统一执行协议已更新为 <b>v16 当前有效版</b>；
冻结 <code>prereg_v10.json</code> hash <code>dfe29ca653d5d60b</code> 不变。
</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v16.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 16")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/3] first-hand provenance + exclusivity + contract audit ...")
    d = collect()
    print("[2/3] plotting ...")
    figs = [("figure_v16_provenance.png", "一手溯源与先验"),
            ("figure_v16_exclusivity.png", "互斥临界 n 与 MC"),
            ("figure_v16_contract.png", "abs 契约对齐"),
            ("figure_v16_evidence.png", "证据卡")]
    _fig_provenance(d, os.path.join(outdir, figs[0][0]))
    _fig_exclusivity(d, os.path.join(outdir, figs[1][0]))
    _fig_contract(d, os.path.join(outdir, figs[2][0]))
    _fig_evidence(d, os.path.join(outdir, figs[3][0]))
    print("[3/3] writing artifacts ...")
    def _json_default(o):
        if isinstance(o, np.generic):
            return o.item()
        raise TypeError(f"not serializable: {type(o).__name__}")

    for name, key in (("metrics_v16.json", None),
                      ("amendment_v16.json", "amendment"),
                      ("protocol_v16.json", "protocol")):
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
            json.dump(d if key is None else d[key], f,
                      ensure_ascii=False, indent=2, default=_json_default)
    _dashboard(outdir, figs)
    shutil.copyfile(os.path.join(outdir, "protocol_v16.json"),
                    os.path.join(ROOT, "A_RSI_统一执行协议.json"))

    ci, exc, prior, c = (d["delta_ci"], d["exclusivity"],
                         d["prior"], d["contract"])
    print("\n=== round 16 summary ===")
    print(f"  G1 δ CI first-hand    : {ci['first_hand']['ci95']} "
          f"vs wrong {ci['wrong_ci_used_since_v13']} "
          f"(×{ci['width_ratio']})")
    print(f"  G1 joint n reduction  : "
          f"{ci['joint_n_rows'][0]['n_with_wrong_ci_lower']}→"
          f"{ci['joint_n_rows'][0]['n_with_first_hand_ci_lower']} "
          f"({ci['joint_n_rows'][0]['reduction_pct']}%)")
    print(f"  G2 n_critical         : {exc['n_critical']:.2f} → "
          f"first overlap n={exc['n_first_overlap']}")
    print(f"  G2 MC both-reject     : n=136 "
          f"{d['joint_mc']['headline']['n_136_both']}, n=400 "
          f"{d['joint_mc']['headline']['n_400_both']}, n=692 "
          f"{d['joint_mc']['headline']['n_692_both']}")
    print(f"  G3 sd ratio           : {prior['ratio']}×; "
          f"n=200 narrow shrink={prior['headline']['shrink_v8_narrow_n200']}")
    print(f"  G4 contract gaps      : {c['n_gaps']}/{c['n_claims']} "
          f"→ C1–C6")
    print(f"  preflight             : v15={d['preflight']['v15_config_status']} "
          f"{d['preflight']['v15_violations']}, "
          f"v16={d['preflight']['v16_config_status']}")
    print(f"  protocol              : {d['protocol']['version']}, "
          f"{d['protocol']['preflight_check_count']} preflight / "
          f"{d['protocol']['reporting_checklist_count']} lint")
    print(f"  prereg hash unchanged : {d['protocol']['prereg_hash_unchanged']}")
    print(f"  outputs -> {outdir} (+ root protocol updated)")

    ok = (ci["first_hand"]["ci95"] == [0.0835, 0.105]
          and ci["wrong_ci_used_since_v13"] == [0.0752, 0.1130]
          and abs(ci["width_ratio"] - 1.7581) < 1e-3
          and abs(exc["n_critical"] - 206.19) < 0.05
          and exc["n_first_overlap"] == 207
          and d["joint_mc"]["headline"]["n_136_both"] == 0.0
          and d["joint_mc"]["headline"]["n_400_both"] > 0.50
          and d["joint_mc"]["headline"]["n_692_both"] > 0.85
          and prior["ratio"] == 52.7
          and abs(prior["headline"]["shrink_v8_narrow_n200"] - 0.0089) < 2e-3
          and c["n_gaps"] == 6 and len(c["new_checks"]) == 6
          and d["preflight"]["v15_config_status"] == "noncompliant"
          and set(d["preflight"]["v15_violations"])
          == {"P13", "P14", "P15", "P16"}
          and d["preflight"]["v16_config_status"] == "compliant"
          and d["protocol"]["version"] == "v16"
          and d["protocol"]["preflight_check_count"] == 16
          and d["protocol"]["reporting_checklist_count"] == 20
          and d["protocol"]["prereg_hash_unchanged"] == PREREG_V10_HASH)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
