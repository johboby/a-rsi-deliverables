"""A-RSI · 第十九轮主入口：独立 MC 反查与覆盖完备性修订

    python main_v19.py

产出 `results/v19/`，根目录协议同步为 **v19 当前有效版**，并落两张图。
不新增报告文件：唯一对外报告仍是 `A_RSI_最终报告.md`（由本轮更新正文）。
不改 P2 预注册、不改 15 个冻结字段、不改两个 hash。
"""
from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from mc_independent_v19 import (DELTA_MIN, N_SIM, SEED, SIGMA_EVAL,
                                SIGMA_SCENARIOS, Z_95, Z_A, collect,
                                delta_max_for_budget, power_analytic,
                                se_at, SIGMA_UPPER)
from protocol_v19 import EXPLORATORY_BRANCH, collect as protocol_collect

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v19")
ROOT = os.path.dirname(HERE)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def _fig_coverage(d: dict, path: str) -> None:
    mc, p = d["mc"], d["protocol"]
    cov = mc["coverage"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["C1 · 五判定分支不是完备划分\n\n",
             "第十五轮的 MC 调用了被测模块自身的\n",
             "常量与函数，只覆盖 n=136 单点；\n",
             "第十九轮**不 import 任何被测模块**，\n",
             "z 分位数与 σ CI 上界独立重推。\n\n",
             f"90 个配置（3 σ × 6 n × 5 δ_true）\n",
             f"  {cov['n_configs_with_gap']} 个出现「结果落不进任何规则」\n",
             f"  最坏缺口 {cov['worst']['gap']:.4f}（{cov['worst']['gap']*100:.1f}%）\n",
             f"    s={cov['worst']['s']}, n={cov['worst']['n']}, "
             f"δ_true={cov['worst']['delta_true']}\n\n",
             "缺口解析带（n=200, s=0.4635）\n",
             f"  se = {cov['analytic_band']['se_at_n200_s0.4635']:.6f}\n",
             f"  |δ_hat| > z95·se = "
             f"{cov['analytic_band']['z95_se']:.6f}（95%CI 排除 0）\n",
             f"  且 |δ_hat| ≥ Δ − z_α·se = "
             f"{cov['analytic_band']['eq_upper_abs_dh']:.6f}\n"
             "  （90%CI 已跨等效边界）\n",
             f"  但 |δ_hat| < Δ + z_α·se = "
             f"{cov['analytic_band']['sup_pos_threshold']:.6f}\n"
             "  （未整体越过 ±Δ，不能判优势）\n\n",
             "⇒ 方向可靠非零、却既非等效也非优势，\n",
             "  协议 5 条 decision_rules 无格可放。\n",
             "  δ_true 恰在 δ_min 边界时这是**主流**结果。\n\n",
             "C2 · 代码里早有第 6 格，但没登记\n",
             "  analyze_p2.classify 的 elif sup 分支：\n",
             "  「探索性：显著非零但 90%CI 跨等效边界」\n",
             "  classify 返回 n_branches=5，V21 校验 5；\n",
             "  dryrun 的 five_branch_unit_test.n_branches=6\n",
             "  是**用例数** —— 同名字段两种语义，\n",
             "  静态 lint 恰好把缺口放行。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.0, linespacing=1.16, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdecea", ec=RED))
    ax.set_title("(a) C1/C2 · 覆盖缺口与它为何一直没被发现", fontsize=11.2, pad=10)

    # 右：按 δ_true 分组的覆盖率柱状
    ax = fig.add_subplot(gs[0, 1])
    by_d: dict[float, list[float]] = {}
    for g in cov_grid(cov):
        by_d.setdefault(g["delta_true"], []).append(g["gap"])
    xs = np.arange(len(by_d))
    means = [np.mean(by_d[k]) for k in sorted(by_d)]
    maxs = [max(by_d[k]) for k in sorted(by_d)]
    ax.bar(xs - 0.19, means, 0.38, color=BLU, label="平均缺口率")
    ax.bar(xs + 0.19, maxs, 0.38, color=RED, label="最大缺口率")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"δ={k}" for k in sorted(by_d)], fontsize=9)
    ax.set_ylabel("未落入 5 条 decision_rules 的比例")
    ax.set_ylim(0, 1.0)
    ax.set_title("(b) 缺口率按真实效应量分组\nδ_true=±δ_min 边界时最严重",
                 fontsize=11.2)
    ax.legend(fontsize=8.5)
    ax.grid(alpha=0.25, axis="y")
    ax.axhline(0.05, color=GRY, ls="--", lw=1.2)
    ax.text(0.02, 0.94, "虚线：0.05 参照", transform=ax.transAxes,
            fontsize=8, color=GRY)
    fig.suptitle("第十九轮 · 独立 Monte Carlo 反查：协议少登记了一格",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def cov_grid(cov: dict) -> list[dict]:
    """从 metrics 里重建逐配置缺口列表（供画图）。"""
    # coverage_check 只暴露 worst/top_gaps；这里从完整 mc 结果取
    return _COV_GRID_CACHE


def _fig_budget(d: dict, path: str) -> None:
    mc, p = d["mc"], d["protocol"]
    dr, bd = mc["decision_rule"], mc["boundary"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28)

    ax = fig.add_subplot(gs[0, 0])
    budgets = [r["budget_per_arm"] for r in dr["rows"]]
    for s, col in zip(SIGMA_SCENARIOS, (GRN, BLU, RED)):
        vals = [r["delta_max_by_sigma"][f"s={s}"] for r in dr["rows"]]
        ys = [v if v is not None else np.nan for v in vals]
        ax.plot(budgets, ys, "o-", color=col, lw=2, ms=5,
                label=f"σ上界 {SIGMA_UPPER[s]:.4f} (s={s})")
    ax.axhline(0.085, color=PUR, ls=":", lw=2, label="建议 δ_design=0.085")
    ax.axhline(DELTA_MIN, color=GRY, ls="--", lw=1.4, label="δ_min=0.17")
    ax.set_xlabel("算力预算 B（每策略臂数）")
    ax.set_ylabel("80% power 下可分辨的最大 δ_design")
    ax.set_title("(a) C3 · 预算倒推规则\nδ_design 从悬空拍板变成可判定上界",
                 fontsize=11.2)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["独立复现（不是新勘误，是独立验证）\n\n",
             f"  预算曲面 9 格最大 |MC−闭式| = "
             f"{mc['budget_surface']['max_abs_diff']:.6f}\n",
             f"  n_crit 独立推导 = {bd['n_critical']:.3f}\n"
             f"    协议 206.19 / 首个重叠 n={bd['n_first_overlap']}\n",
             "  MC：n=206 both=0，n=207 起转正\n\n",
             "C4 · α 方案的澄清\n",
             "  在「错误拒绝」口径下，两种方案的最大\n",
             "  错误率均 ≤ 各自名义 α：\n",
             "    现状各 0.05  → 0.0515（δ=0）/ 0.0500（δ=Δ）\n",
             "    分割各 0.025 → 0.0259（δ=0）/ 0.0252（δ=Δ）\n",
             "  ⇒ n≥207 的重叠是**表述层重复**，\n",
             "    不是统计 FWER 必然失控；\n",
             "    α 分割属结论计数约束，不是 FWER 必需。\n\n",
             "【v19 处置，零加门】\n",
             "  ① 登记第 6 格探索性兜底（5+1=6 完备）\n",
             "  ② 强制报告 coverage_residual_rate\n",
             "  ③ 预算倒推表 + 三档敏感性仍同时报\n",
             "  ④ α 澄清；⑤ 独立 MC 证据留痕\n\n",
             "【未改】\n",
             "  5 条 decision_rules 文字 / 15 冻结字段\n",
             "  pre-flight 20 条 / lint 24 条（不加门）\n",
             "  prereg_p2 85fa3ded8fbbf9ac\n",
             "  prereg_v10 dfe29ca653d5d60b\n",
             "  invariant: 15 字段 diffs=0\n\n",
             f"模拟 {N_SIM:,} 次 / seed {SEED} / 不 import 被测模块"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.2, linespacing=1.17, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 独立复现、α 澄清与 v19 处置", fontsize=11.2, pad=10)
    fig.suptitle("第十九轮 · 预算倒推与边界核验（全部为合成统计量模拟）",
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
<title>A-RSI · 第十九轮 独立 Monte Carlo 反查</title><style>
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
<header><h1>A-RSI · 第十九轮：独立 Monte Carlo 反查</h1>
<p>不 import 被测模块，补上第十四轮写下的「须配独立 MC 反查」待办</p></header>
<div class="wrap"><div class="hl">
<b>C1（核心）</b>：协议 5 条 <code>decision_rules</code> 不是完备划分。90 个配置中
<b>88 个</b>出现结果落不进任何一条规则，最坏 <b>90.18%</b>（δ_true=δ_min 边界）。
中间带 = 95%CI 排除 0、但 90%CI 既不在 (−Δ,Δ) 也未整体越过 ±Δ。<br>
<b>C2</b>：执行代码里早有第 6 格「探索性：显著非零但 90%CI 跨等效边界」，从未登记进协议；
<code>n_branches</code> 在 classify（5）与 dryrun 单元测试用例数（6）里语义不同，静态 lint 恰好放行。<br>
<b>C3</b>：预算倒推 <code>δ_max(B, σ_CI_upper)</code> 把 δ_design 从悬空拍板变成可判定上界；
<b>C4</b>：n≥207 的重叠是表述层重复，不是统计 FWER 必然失控。<br>
<b>处置（零加门）</b>：登记第 6 格、强制报告 <code>coverage_residual_rate</code>、
预算倒推表、α 澄清、独立 MC 证据；5 条规则文字与 15 冻结字段逐字未改。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为合成统计量模拟与协议设计，<b>未重跑训练</b>；
P2 dryrun 仍为 SYNTHETIC_PLACEHOLDER；探索性格是<b>非确认性兜底分类</b>，
不得当作主结论；δ_design 是设计情景而非 δ 的估计，取 δ_min/2 是设计决议而非数学必然；
等效性 ≠ 选时无用；G3 ≠ G_eq。协议 v19 对 P2 冻结预注册统计契约逐字段零变更
（<code>invariant.status=unchanged</code>），两个 hash 均未改写。</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v19.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


_COV_GRID_CACHE: list[dict] = []


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 19")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/5] independent Monte Carlo + protocol v19 ...")
    d = protocol_collect()
    mc, p = d["mc"], d["protocol"]
    from mc_independent_v19 import mc_run
    grid = []
    for s in SIGMA_SCENARIOS:
        for n in (136, 191, 200, 207, 550, 692):
            for dt in (0.0, 0.085, 0.0942, DELTA_MIN, -DELTA_MIN):
                m = mc_run(dt, SIGMA_UPPER[s], n, n_sim=80_000,
                           seed=SEED + n + int(dt * 10000))
                grid.append({"s": s, "n": n, "delta_true": dt,
                             "gap": m["gap"], "covered": m["covered"]})
    global _COV_GRID_CACHE
    _COV_GRID_CACHE = grid
    d["coverage_grid"] = grid
    d["generated_at"] = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M:%S %Z")

    print("[2/5] syncing root protocol to v19 ...")
    with open(os.path.join(outdir, "protocol_v19.json"), "w",
              encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    # v20 守卫：历史主入口可幂等重跑，但不得把根目录当前有效协议降级。
    _root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    _cur = (json.load(open(_root_proto, encoding="utf-8"))["version"]
            if os.path.exists(_root_proto) else "v0")
    if int(str(_cur).lstrip("v")[0:2]) >= 19:
        print(f"  [guard] 根目录协议已为 {_cur}，不回退同步 v19")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v19.json"), _root_proto)
    with open(os.path.join(outdir, "exploratory_branch_v19.json"), "w",
              encoding="utf-8") as f:
        json.dump(EXPLORATORY_BRANCH, f, ensure_ascii=False, indent=2)

    print("[3/5] plotting ...")
    figs = [("figure_v19_coverage.png", "覆盖缺口与登记"),
            ("figure_v19_budget.png", "预算倒推与边界")]
    _fig_coverage(d, os.path.join(outdir, figs[0][0]))
    _fig_budget(d, os.path.join(outdir, figs[1][0]))
    _dashboard(outdir, figs)
    shutil.copyfile(os.path.join(outdir, figs[0][0]),
                    os.path.join(ROOT, "A_RSI_第十九轮_覆盖缺口.png"))
    shutil.copyfile(os.path.join(outdir, figs[1][0]),
                    os.path.join(ROOT, "A_RSI_第十九轮_预算倒推.png"))

    print("[4/5] writing metrics ...")
    with open(os.path.join(outdir, "metrics_v19.json"), "w",
              encoding="utf-8") as f:
        json.dump({"config": {"generated_at": d["generated_at"],
                             "scope": "独立 MC 反查；零训练算力；零加门",
                             "n_sim": N_SIM, "seed": SEED},
                   "mc": mc, "coverage_grid": grid,
                   "invariant": d["invariant"],
                   "exploratory_branch": EXPLORATORY_BRANCH},
                  f, ensure_ascii=False, indent=2,
                  default=lambda o: o.item() if isinstance(o, np.generic)
                  else str(o))

    print("[5/5] self-check ...")
    inv, cov = d["invariant"], mc["coverage"]
    surf, bd = mc["budget_surface"], mc["boundary"]
    print("\n=== round 19 summary ===")
    print(f"  independence           : no imports of tested modules, "
          f"{N_SIM:,} sims / seed {SEED}")
    print(f"  budget surface max diff: {surf['max_abs_diff']:.6f} (9 grids)")
    print(f"  coverage gap           : {cov['n_configs_with_gap']}/"
          f"{cov['n_configs']} configs, worst {cov['worst']['gap']:.4f}")
    print(f"  n_crit independent     : {bd['n_critical']} "
          f"(protocol 206.19), first overlap {bd['n_first_overlap']}")
    print(f"  exploratory branch     : registered, "
          f"{EXPLORATORY_BRANCH['n_branches_confirmatory']}+1="
          f"{EXPLORATORY_BRANCH['n_branches_total']}")
    print(f"  invariant              : {inv['status']}, "
          f"diffs={len(inv['diffs'])}, p2_prereg_valid={inv['p2_prereg_still_valid']}")
    print(f"  protocol               : {p['version']}, "
          f"consolidates={len(p['consolidates'])}, "
          f"preflight={p['preflight_check_count']}, "
          f"lint={p['reporting_checklist_count']} (零加门)")
    print(f"  outputs -> {outdir}")

    ok = (surf["max_abs_diff"] < 0.002
          and cov["n_configs_with_gap"] >= 88
          and cov["worst"]["gap"] > 0.9
          and abs(bd["n_critical"] - 206.19) < 0.01
          and bd["rows"][1]["both_reject"] == 0
          and bd["rows"][2]["both_reject"] > 0
          and inv["status"] == "unchanged" and not inv["diffs"]
          and p["version"] == "v19"
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and EXPLORATORY_BRANCH["n_branches_total"] == 6
          and len(grid) == 90)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
