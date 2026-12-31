"""A-RSI · 第二十一轮主入口：estimand 分层与适用域声明

    python main_v21.py

产出 `results/v21/`，根目录协议同步为 **v21 当前有效版**，落两张图。
不新增报告文件：唯一对外报告仍是 `A_RSI_最终报告.md`（本轮更新正文）。
不改 P2 预注册、不改 5 条 decision_rules、不改 15 个冻结字段、零加门。
"""
from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import shutil
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import norm

from estimand_split_v21 import (DELTA_MIN, DELTA_OBS, GAIN_TABLE16, N_SIM,
                                SEED, S0, S32, ST, SIGMA_POINT, SIGMA_UPPER,
                                collect, sd_paired, sd_single)
from protocol_v21 import collect as protocol_collect

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v21")
ROOT = os.path.dirname(HERE)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
BLU, RED, GRN, PUR, ORG, GRY = "#2980b9", "#c0392b", "#27ae60", "#8e44ad", "#e67e22", "#7f8c8d"


def _fig_split(d: dict, path: str) -> None:
    es, p = d["estimand"], d["protocol"]
    rows = es["snr"]["rows"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28, width_ratios=[1.02, 1])

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["G1 · 两个 estimand 被一个字段名混在一起\n\n",
             "design.primary_endpoint：\n",
             '  "S32 Macro11（§5 / §10，57.77→61.05）"\n\n',
             "字段名与括注暗示在测\n",
             "  S32 绝对值 / 续训增益；\n",
             "但 paired_diffs 实际返回的是\n",
             "  A-RSI − Fixed-5 的**配对差**。\n\n",
             "  E_timing  = 两臂配对差（δ≈0.0942）\n",
             "              随机化、确认性、P2 primary\n",
             "  E_headline= S32 − St = +3.27\n",
             "              非随机化、描述性、**P2 不测**\n\n",
             "这是第十九轮 C2「同名字段两种语义」\n",
             "的同家族问题，但发生在 estimand 层。\n\n",
             "G2 · A7 覆盖声明校订\n",
             "  第十六轮 G4：A7 ✓ 完整进入 v15 协议\n",
             "  逐项复核：协议 JSON 与 P2 执行包里\n",
             "    `3.27` 出现 **0 次**\n",
             "  进入的只有 800 fresh tasks 预算口径\n",
             "  与 S32 评测终点名。\n",
             "  ⇒ 撤回「完整进入」，标为\n"
             "    overclaimed_withdrawn。\n\n",
             "【v21 处置：零加门】\n",
             "  新增 primary_measurement 字段\n",
             "  estimand_contract / conclusion_scope\n",
             "  P2 输出契约 + 报告禁混用项\n",
             "  5 条规则 / 15 字段 / 20 / 24 全未改"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.0, linespacing=1.15, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdecea", ec=RED))
    ax.set_title("(a) G1/G2 · 拆开被混用的估计量", fontsize=11.2, pad=10)

    ax = fig.add_subplot(gs[0, 1])
    labs = [r["sigma_scenario"] for r in rows]
    xs = np.arange(len(labs))
    a = ax.bar(xs - 0.19, [r["snr_headline"] for r in rows], 0.38,
               color=GRN, label="E_headline 信噪比")
    b = ax.bar(xs + 0.19, [r["snr_timing"] for r in rows], 0.38,
               color=RED, label="E_timing 信噪比")
    for bars in (a, b):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                    f"{bar.get_height():.2f}", ha="center", fontsize=8)
    ax.set_xticks(xs); ax.set_xticklabels(labs, fontsize=8.5, rotation=12)
    ax.set_ylabel("信噪比（效应量 / 观测 sd）")
    ax.axhline(1.0, color=GRY, ls="--", lw=1.3)
    ax.text(0.02, 0.93, "虚线：SNR=1", transform=ax.transAxes,
            fontsize=8, color=GRY)
    ax.set_title("(b) G3 · 可分辨性相差一个恒定 ×49.09\n"
                 "(解析恒等式，与 σ 无关)", fontsize=11.2)
    ax.legend(fontsize=8.5); ax.grid(alpha=0.25, axis="y")
    ax.set_ylim(0, max(r["snr_headline"] for r in rows) * 1.18)
    fig.suptitle("第二十一轮 · P2 检验的是「刷新时机」，不是论文的 +3.27",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_scope(d: dict, path: str) -> None:
    es, p = d["estimand"], d["protocol"]
    rows, mc = es["snr"]["rows"], es["mc"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28)

    # 左：两个估计量的抽样分布（同 σ 标尺）
    ax = fig.add_subplot(gs[0, 0])
    rng = np.random.default_rng(SEED)
    g = rng.normal(GAIN_TABLE16, sd_single(SIGMA_POINT), 60_000)
    dd = rng.normal(DELTA_OBS, sd_paired(SIGMA_POINT), 60_000)
    ax.hist(dd, bins=90, density=True, color=RED, alpha=0.62,
            label="E_timing 单次配对差")
    ax.hist(g, bins=90, density=True, color=GRN, alpha=0.62,
            label="E_headline 单次增益")
    ax.axvline(DELTA_MIN, color=PUR, ls="--", lw=1.6)
    ax.axvline(-DELTA_MIN, color=PUR, ls="--", lw=1.6)
    ax.text(DELTA_MIN + 0.06, ax.get_ylim()[1] * 0.86, "delta_min=0.17",
            fontsize=8, color=PUR)
    ax.set_xlabel("观测效应量（同一 sigma 标尺）")
    ax.set_ylabel("密度")
    ax.set_title("(a) 两个估计量的抽样分布（独立 MC）\n"
                 "headline 几乎必然 > delta_min；配对差 19.7% 落在 ±delta_min 内",
                 fontsize=10.8)
    ax.legend(fontsize=8.5)
    ax.grid(alpha=0.22)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    rr = next(r for r in rows if r["sigma_scenario"] == "R6=73 CI 上界")
    lines = ["G3 · 「结题」结论的适用域\n\n",
             "σ=0.5538（曲面的 s=0.4635 上界口径）\n",
             f"  E_headline  n = {rr['n_headline']}\n",
             f"  superiority n = {rr['n_timing_superiority']}\n",
             f"  TOST(δ=0)   n = {rr['n_timing_tost_delta0']}\n",
             f"  TOST(δ=.0942) n = {rr['n_timing_tost_delta_obs']}\n",
             "  ⇒ 与 v18–v20 曲面逐位一致\n",
             "    （191 / 692 / 569 交叉复现）\n\n",
             f"  MC：P(gain > delta_min) = "
             f"{mc['gain_hat']['p_gain_gt_delta_min']}\n",
             f"       P(|diff| < delta_min) = "
             f"{mc['diff_hat']['p_abs_lt_delta_min']}\n\n",
             "【结论必须分层】\n",
             "  「预算不可负担 / 结题 / 不可测」\n"
             "    ⇒ 仅适用于 E_timing\n\n",
             "  E_headline 的瓶颈**不是统计精度**，\n"
             "    而是因果识别：\n",
             "    续训前后非随机化对比，混杂\n",
             "    800 新题、刷新、格式改善、\n",
             "    评测口径变化。\n",
             "    单次可分辨 ≠ 因果归因成立。\n\n",
             "【若要验收 +3.27】\n",
             "  另设 St 基线臂或独立前后协议；\n",
             "  输出 descriptive_headline_gain，\n",
             "  不进 Holm / TOST / 五分支。\n",
             "  57.77 是 St（100 GRPO updates 后），\n"
             f"  S0={S0} 才是公开基座。\n\n",
             f"模拟 {N_SIM:,} 次 / seed {SEED} / 零加门"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.0, linespacing=1.14, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 适用域、交叉复现与因果边界", fontsize=11.2, pad=10)
    fig.suptitle("第二十一轮 · 把「不可测」这句话限定到它真正指的那个问题",
                 fontsize=12.6, y=0.985)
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
<title>A-RSI · 第二十一轮 estimand 分层</title><style>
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
<header><h1>A-RSI · 第二十一轮：estimand 分层</h1>
<p>前二十轮优化「怎么判定 delta」，本轮审「delta 在检验论文的哪一个主张」</p></header>
<div class="wrap"><div class="hl">
<b>G1</b>：<code>design.primary_endpoint</code> 的字段名与括注「57.77→61.05」暗示测 S32 绝对值/增益，
实际 <code>paired_diffs</code> 返回 <code>A-RSI − Fixed-5</code> 配对差。
两个 estimand 被混在一个字段：E_timing（随机化、确认性、P2 primary）与
E_headline = S32 − St = +3.27（非随机化、描述性、<b>P2 不测</b>）。<br>
<b>G2</b>：第十六轮 G4 的「A7 ✓ 完整进入协议」是过度声明——协议 JSON 与 P2 执行包里
<code>3.27</code> 出现 <b>0 次</b>，进入的只有 800 新题预算口径与 S32 评测终点名，已撤回。<br>
<b>G3</b>：SNR 比值恒为 <b>×49.09</b>（解析恒等式）；E_headline 在 sigma≤0.5538 下 n=1 即可分辨，
E_timing 需 191/569/692 臂。<b>「结题 / 不可测」只适用于 E_timing</b>；
headline 的瓶颈是因果识别而非统计精度。<br>
<b>零加门</b>：20 pre-flight / 24 lint / 5 条 decision_rules / 15 冻结字段 / 两个 hash 全部未改。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为解析计算、合成统计量模拟与协议设计，<b>未重跑训练</b>；
P2 dryrun 仍为 SYNTHETIC_PLACEHOLDER；E_headline 为描述性指标，不得进入五判定分支；
单次可分辨 ≠ 因果归因成立；等效性 ≠ 选时无用；G3 ≠ G_eq。
协议 v21 对 P2 冻结预注册统计契约逐字段零变更。</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v21.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def _guard_historical_main() -> None:
    """给 main_v20 加守卫，防止历史主入口复跑把 v21 降级。"""
    path = os.path.join(HERE, "main_v20.py")
    s = open(path, encoding="utf-8").read()
    if "[guard] 根目录协议已为" in s:
        return
    old = '''    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v20.json"), root_proto)'''
    new = '''    elif int(str(cur).lstrip("v")[0:2]) >= 20:
        print(f"  [guard] 根目录协议已为 {cur}，不回退同步 v20")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v20.json"), root_proto)'''
    assert old in s, "main_v20 copy block not found"
    open(path, "w", encoding="utf-8").write(s.replace(old, new, 1))


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 21")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/6] estimand split + protocol v21 ...")
    d = protocol_collect()
    es, p = d["estimand"], d["protocol"]
    d["generated_at"] = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M:%S %Z")

    print("[2/6] syncing root protocol to v21 (guarded) ...")
    _guard_historical_main()
    with open(os.path.join(outdir, "protocol_v21.json"), "w",
              encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    cur = (json.load(open(root_proto, encoding="utf-8"))["version"]
           if os.path.exists(root_proto) else "v0")
    if int(str(cur).lstrip("v")[0:2]) >= 21:
        print(f"  [guard] 根目录协议已为 {cur}，不回退")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v21.json"), root_proto)
    with open(os.path.join(outdir, "estimand_contract_v21.json"), "w",
              encoding="utf-8") as f:
        json.dump(es["contract"], f, ensure_ascii=False, indent=2)

    print("[3/6] plotting ...")
    figs = [("figure_v21_split.png", "estimand 分层与 SNR"),
            ("figure_v21_scope.png", "结论适用域与因果边界")]
    _fig_split(d, os.path.join(outdir, figs[0][0]))
    _fig_scope(d, os.path.join(outdir, figs[1][0]))
    _dashboard(outdir, figs)
    shutil.copyfile(os.path.join(outdir, figs[0][0]),
                    os.path.join(ROOT, "A_RSI_第二十一轮_estimand分层.png"))
    shutil.copyfile(os.path.join(outdir, figs[1][0]),
                    os.path.join(ROOT, "A_RSI_第二十一轮_结论适用域.png"))

    print("[4/6] writing metrics ...")
    with open(os.path.join(outdir, "metrics_v21.json"), "w",
              encoding="utf-8") as f:
        json.dump({"config": {"generated_at": d["generated_at"],
                             "scope": "estimand 分层；零训练算力；零加门",
                             "n_sim": N_SIM, "seed": SEED},
                   "estimand": es, "invariant": d["invariant"]},
                  f, ensure_ascii=False, indent=2,
                  default=lambda o: o.item() if isinstance(o, np.generic)
                  else str(o))

    print("[5/6] P2 dry-run refresh ...")
    p2 = os.path.join(ROOT, "a_rsi_p2_run")
    r = subprocess.run([sys.executable, "dryrun_p2.py"], cwd=p2,
                       capture_output=True, text=True, timeout=300)
    d["p2_dryrun_rc"] = r.returncode

    print("[6/6] self-check ...")
    rr = next(x for x in es["snr"]["rows"]
              if x["sigma_scenario"] == "R6=73 CI 上界")
    inv = d["invariant"]
    print("\n=== round 21 summary ===")
    print(f"  independence        : no imports of tested modules, "
          f"{N_SIM:,} sims / seed {SEED}")
    print(f"  G1 primary_endpoint : {p['design']['primary_measurement'][:70]}")
    print(f"  G2 A7 coverage      : {p['g4_correction']['status']} "
          f"(+3.27 appears 0x in protocol JSON / P2 pkg)")
    print(f"  G3 SNR ratio        : {es['snr']['rows'][0]['snr_ratio']} "
          f"(analytic identity, sigma-independent)")
    print(f"  cross reproduction  : TOST(0)={rr['n_timing_tost_delta0']}, "
          f"TOST(.0942)={rr['n_timing_tost_delta_obs']}, "
          f"superiority={rr['n_timing_superiority']}")
    print(f"  headline n=1        : {rr['n_headline']} "
          f"| P(gain>delta_min)={es['mc']['gain_hat']['p_gain_gt_delta_min']}")
    print(f"  invariant           : {inv['status']}, diffs={len(inv['diffs'])}")
    print(f"  protocol            : {p['version']}, consolidates="
          f"{len(p['consolidates'])}, preflight={p['preflight_check_count']}, "
          f"lint={p['reporting_checklist_count']} (零加门)")
    print(f"  outputs -> {outdir}")

    ok = (rr["n_headline"] == 1
          and rr["n_timing_tost_delta0"] == 191
          and rr["n_timing_tost_delta_obs"] == 692
          and rr["n_timing_superiority"] == 569
          and abs(es["snr"]["rows"][0]["snr_ratio"] - 49.09) < 0.01
          and es["mc"]["gain_hat"]["p_gain_gt_delta_min"] == 1.0
          and p["g4_correction"]["status"] == "overclaimed_withdrawn"
          and "仅适用于 E_timing" in p["conclusion_scope"]["rule"]
          and inv["status"] == "unchanged" and not inv["diffs"]
          and p["version"] == "v21"
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and d["p2_dryrun_rc"] == 0)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
