"""A-RSI · 第二十二轮主入口：拍板时序、零算力结题与结论等级

    python main_v22.py

产出 `results/v22/`，根目录协议同步为 **v22 当前有效版**，落两张图。
不新增 Markdown 报告：唯一对外报告仍是 `A_RSI_最终报告.md`，
另由 `build_html_report.py` 生成自包含 HTML 版。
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

from protocol_v22 import collect as protocol_collect
from timing_registry_v22 import (CONCLUSION_REGISTRY, DELTA_DESIGN,
                                 N_SIM, SEED, SIGMA_SCENARIOS,
                                 SIGMA_UPPER, TWO_STAGE_RULE, collect,
                                 delta_max_for_budget)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v22")
ROOT = os.path.dirname(HERE)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
BLU, RED, GRN, PUR, ORG, GRY = "#2980b9", "#c0392b", "#27ae60", "#8e44ad", "#e67e22", "#7f8c8d"


def _fig_timing(d: dict, path: str) -> None:
    tr, p = d["timing"], d["protocol"]
    h1 = tr["H1_post_sigma_selection"]
    dd = h1["delta_max_distribution"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28, width_ratios=[1.02, 1])

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["H1 · δ_design 拍板时序回环\n\n",
             "v18 纪律：\n",
             "  δ_design=0.085 **看数据前拍板**\n",
             "  n* = n(δ_design, σ_CI_upper) 单点选档\n\n",
             "v20 D4 规则：\n",
             "  Phase 0 回填 σ 后 ① 选 B ② 查 δ_max\n",
             "  ③ **拍板 δ_design ≤ δ_max**\n\n",
             "⇒ 同一协议里 still_pending_decisions\n",
             "   说看数据前拍板，D4 说看数据后拍板。\n",
             "   δ_design 冻结后，σ 出来 n* 唯一确定，\n",
             "   根本不需要再拍一次。\n\n",
             "这是第十八轮 R1（循环依赖）家族的\n",
             "第三变体：不是「数据来源不存在」，\n",
             "而是「动作被排在数据之后」。\n\n",
             f"B=550 / s={h1['sigma_true']} 的独立 MC：\n",
             f"  规划上界处 δ_max = "
             f"{h1['delta_max_at_planned_upper']}\n",
             f"  δ_max 分布 p10 / 中位 / p90\n"
             f"    {dd['p10']} / {dd['median']} / {dd['p90']}\n",
             f"  低于冻结值比例 {dd['pct_below_frozen']*100:.2f}%\n",
             f"  声称 power {h1['claimed_power_by_rule']}\n",
             f"  真实 sigma 下 {h1['true_power_at_sigma_true']}\n\n",
             "**边界（防止过度声称）**：\n",
             "  δ_design 只影响样本量预算、不进拒绝域，\n",
             "  故看数据后改它**不会造成 I 类错误膨胀**；\n"
             "  破坏的是预注册纪律与设计声明可复现性，\n",
             "  并留下把 power 不足粉饰成\n",
             "  「设计情景取更小值」的通道。\n\n",
             "【修法】D4 ③「拍板」→「核对」；\n",
             "  Stage 0 冻结 / Stage 1 只查 power 与预算。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=7.7, linespacing=1.13, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdecea", ec=RED))
    ax.set_title("(a) H1 · 拍板时序回环与独立 MC 漂移", fontsize=11.2, pad=10)

    ax = fig.add_subplot(gs[0, 1])
    rng = np.random.default_rng(SEED)
    s_true = 0.4635
    ci_factor = 1.1948977486624393
    s_hat = s_true * np.sqrt(rng.chisquare(72, 6_000) / 72)
    upper = s_hat * ci_factor
    dmax = np.array([delta_max_for_budget(550, float(u))
                     if not np.isnan(delta_max_for_budget(550, float(u))) else 0.0
                     for u in upper[:1_600]])
    ax.hist(dmax, bins=55, color=BLU, alpha=0.75, density=True,
            label="delta_max(550, sigma_hat upper)")
    ax.axvline(DELTA_DESIGN, color=RED, lw=2.2,
               label=f"frozen delta_design={DELTA_DESIGN}")
    ax.axvline(dd["p10"], color=ORG, ls="--", lw=1.5)
    ax.axvline(dd["p90"], color=ORG, ls="--", lw=1.5, label="p10 / p90")
    ax.set_xlabel("delta_max(B=550, sigma_hat 上界)")
    ax.set_ylabel("密度")
    ax.set_title("(b) 看 sigma 后再「拍板」会让设计情景变成随机变量\n"
                 "47.55% 的 Phase 0 抽样低于冻结值", fontsize=10.8)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.22)
    fig.suptitle("第二十二轮 · 把「拍板」放回数据之前", fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_registry(d: dict, path: str) -> None:
    tr, p = d["timing"], d["protocol"]
    h2 = tr["H2_geq_cost"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28)

    ax = fig.add_subplot(gs[0, 0])
    xs = np.arange(3)
    w = 0.26
    for i, (dk, col) in enumerate(zip(("delta_0.0", "delta_0.085", "delta_0.0942"),
                                      (GRN, BLU, RED))):
        vals = [r["n_by_delta"][dk]["n_per_arm"] for r in h2["rows"]]
        bars = ax.bar(xs + (i - 1) * w, vals, w, color=col, label=f"δ={dk[6:]}")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 60, str(v),
                    ha="center", fontsize=8)
    ax.set_yscale("log")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"s={r['s']}" for r in h2["rows"]], fontsize=9)
    ax.set_ylabel("G_eq 所需臂数 / 策略（对数轴）")
    ax.set_title("(a) H2 · G_eq 不是零算力路径\n"
                 "s=0.4635：δ=0 需 191，δ_design=0.085 需 550", fontsize=10.8)
    ax.legend(fontsize=8.5)
    ax.grid(alpha=0.25, axis="y")

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    reg = CONCLUSION_REGISTRY
    lines = ["H3 · 结论等级注册表\n",
             "  把「能说什么」绑定到「做了什么」\n\n",
             "L0 设计 / 协议层（零算力可得）\n",
             "  [可] 预算曲面、6 格完备互斥、\n",
             "    n_crit、estimand 分层、G4 校订\n",
             "  [禁] 相对优劣 / 等效成立 / 选时无用\n"
             "    / +3.27 被验收或否定 / 真实数值\n\n",
             "L1 预注册确认性结论（需真实栈）\n",
             "  G3 superiority 或 G_eq TOST\n",
             f"  最小成本：{reg['L1_preregistered_result']['minimum_cost']}\n",
             "  须附 90/95 CI、6 格分布、V18–V26、C1–C6\n\n",
             "L2 无确认性结论（零算力、预算不足）\n",
             "  [可] 如实登记「E_timing 未获确认性结论」\n",
             "  [禁] 「已按 G_eq 结题」/ 等效成立 / 选时无用\n\n",
             "【唯一报告旧措辞作废】\n",
             "  「预算不可负担 → 按 G_eq 结题」\n",
             "  G_eq 要算力，预算不足时同样跑不动。\n"
             "  改为按 L2 登记，且仅适用于 E_timing。\n\n",
             "【两段式】\n",
             "  Stage 0 看数据前冻结全部设计常量\n",
             "  Stage 1 只查 power / 追加预算 / L2 登记\n\n",
             f"模拟 {N_SIM:,} 次 / seed {SEED} / 零加门"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=7.9, linespacing=1.13, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) L0 / L1 / L2 与两段式流程", fontsize=11.2, pad=10)
    fig.suptitle("第二十二轮 · 「预算不足时结题」到底能说什么", fontsize=12.6, y=0.985)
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
<title>A-RSI · 第二十二轮 拍板时序与结论等级</title><style>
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
<header><h1>A-RSI · 第二十二轮：拍板时序与结论等级</h1>
<p>把「拍板」放回数据之前，并说清零算力结题到底能声明什么</p></header>
<div class="wrap"><div class="hl">
<b>H1</b>：v20 D4 步骤 ③ 把「拍板 delta_design」放在 Phase 0 回填 sigma 之后，
与 v18「看数据前拍板」冲突。独立 MC：B=550 时 delta_max 分布 p10=0.0767 /
中位 0.0854 / p90=0.0938，<b>47.55%</b> 低于冻结值。
<b>边界</b>：delta_design 不进拒绝域，故不造成 I 类错误膨胀；破坏的是预注册纪律与设计声明可复现性。<br>
<b>H2</b>：「预算不可负担 → 按 G_eq 结题」不可执行——G_eq 本身需 191/550/692 臂。
<b>H3</b>：结论等级注册表 L0（零算力设计层）/ L1（需算力确认性）/ L2（零算力如实登记），
把「能说什么」绑定到「做了什么」。<br>
<b>零加门</b>：20 pre-flight / 24 lint / 5 条 decision_rules / 15 冻结字段 / 两个 hash 全部未改。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为解析计算、合成统计量模拟与协议设计，<b>未重跑训练</b>；
P2 dryrun 仍为 SYNTHETIC_PLACEHOLDER；L0/L2 不得声称任何真实栈结论；
「结题 / 不可测」仅适用于 E_timing；等效性 ≠ 选时无用；G3 ≠ G_eq。
协议 v22 对 P2 冻结预注册统计契约逐字段零变更。</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v22.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def _guard_historical_main() -> None:
    """给 main_v21 加守卫，防止历史主入口复跑把 v22 降级。"""
    path = os.path.join(HERE, "main_v21.py")
    s = open(path, encoding="utf-8").read()
    if "[guard] 根目录协议已为" in s:
        return
    old = '''    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v21.json"), root_proto)'''
    new = '''    elif int(str(cur).lstrip("v")[0:2]) >= 21:
        print(f"  [guard] 根目录协议已为 {cur}，不回退同步 v21")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v21.json"), root_proto)'''
    assert old in s, "main_v21 copy block not found"
    open(path, "w", encoding="utf-8").write(s.replace(old, new, 1))


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 22")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/6] timing registry + protocol v22 ...")
    d = protocol_collect()
    tr, p = d["timing"], d["protocol"]
    d["generated_at"] = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M:%S %Z")

    print("[2/6] syncing root protocol to v22 (guarded) ...")
    _guard_historical_main()
    with open(os.path.join(outdir, "protocol_v22.json"), "w",
              encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    cur = (json.load(open(root_proto, encoding="utf-8"))["version"]
           if os.path.exists(root_proto) else "v0")
    if int(str(cur).lstrip("v")[0:2]) >= 22:
        print(f"  [guard] 根目录协议已为 {cur}，不回退")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v22.json"), root_proto)
    with open(os.path.join(outdir, "conclusion_registry_v22.json"), "w",
              encoding="utf-8") as f:
        json.dump(CONCLUSION_REGISTRY, f, ensure_ascii=False, indent=2)

    print("[3/6] plotting ...")
    figs = [("figure_v22_timing.png", "拍板时序与漂移"),
            ("figure_v22_registry.png", "G_eq 成本与结论等级")]
    _fig_timing(d, os.path.join(outdir, figs[0][0]))
    _fig_registry(d, os.path.join(outdir, figs[1][0]))
    _dashboard(outdir, figs)
    shutil.copyfile(os.path.join(outdir, figs[0][0]),
                    os.path.join(ROOT, "A_RSI_第二十二轮_拍板时序.png"))
    shutil.copyfile(os.path.join(outdir, figs[1][0]),
                    os.path.join(ROOT, "A_RSI_第二十二轮_结论等级.png"))

    print("[4/6] writing metrics ...")
    with open(os.path.join(outdir, "metrics_v22.json"), "w",
              encoding="utf-8") as f:
        json.dump({"config": {"generated_at": d["generated_at"],
                             "scope": "执行时序与结论分级；零训练算力；零加门",
                             "n_sim": N_SIM, "seed": SEED},
                   "timing": tr, "invariant": d["invariant"]},
                  f, ensure_ascii=False, indent=2,
                  default=lambda o: o.item() if isinstance(o, np.generic)
                  else str(o))

    print("[5/6] P2 dry-run refresh ...")
    p2 = os.path.join(ROOT, "a_rsi_p2_run")
    r = subprocess.run([sys.executable, "dryrun_p2.py"], cwd=p2,
                       capture_output=True, text=True, timeout=300)
    d["p2_dryrun_rc"] = r.returncode

    print("[6/6] self-check ...")
    h1, h2, inv = tr["H1_post_sigma_selection"], tr["H2_geq_cost"], d["invariant"]
    dd = h1["delta_max_distribution"]
    print("\n=== round 22 summary ===")
    print(f"  independence        : no imports of tested modules, "
          f"{N_SIM:,} sims / seed {SEED}")
    print(f"  H1 delta_max p10/50/90: {dd['p10']} / {dd['median']} / {dd['p90']}")
    print(f"  H1 pct below frozen : {dd['pct_below_frozen']}")
    print(f"  H1 claimed vs true  : {h1['claimed_power_by_rule']} vs "
          f"{h1['true_power_at_sigma_true']}")
    print(f"  H2 G_eq cost s=.4635: "
          f"{[v['n_per_arm'] for v in h2['rows'][1]['n_by_delta'].values()]}")
    print(f"  H3 registry levels  : "
          f"{[k for k in CONCLUSION_REGISTRY if k.startswith('L')]}")
    print(f"  invariant           : {inv['status']}, diffs={len(inv['diffs'])}")
    print(f"  protocol            : {p['version']}, consolidates="
          f"{len(p['consolidates'])}, preflight={p['preflight_check_count']}, "
          f"lint={p['reporting_checklist_count']} (零加门)")
    print(f"  outputs -> {outdir}")

    ok = (dd["pct_below_frozen"] > 0.4 and dd["pct_below_frozen"] < 0.6
          and abs(h1["delta_max_at_planned_upper"] - 0.085024) < 1e-5
          and h1["true_power_at_sigma_true"] > h1["claimed_power_by_rule"]
          and h2["rows"][1]["n_by_delta"]["delta_0.0"]["n_per_arm"] == 191
          and h2["rows"][1]["n_by_delta"]["delta_0.085"]["n_per_arm"] == 550
          and "不得重选 δ_design" in p["budget_decision_matrix"]["rule"]
          and p["d4_rule_v20_void"]["reason"].startswith("步骤 ③")
          and p["zero_compute_conclusion"]["level"]
          == "L2_no_confirmatory_conclusion"
          and inv["status"] == "unchanged" and not inv["diffs"]
          and p["version"] == "v22"
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and d["p2_dryrun_rc"] == 0)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
