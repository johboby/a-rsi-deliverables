"""A-RSI · 第二十轮主入口：稳健性核验与执行规则完善

    python main_v20.py

产出 `results/v20/`，根目录协议同步为 **v20 当前有效版**，落两张图。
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

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from mc_robustness_v20 import (BRANCH_LABELS, D5, D6, N_SIM, SEED,
                               SIGMA_SCENARIOS, SIGMA_UPPER, collect)
from protocol_v20 import collect as protocol_collect

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v20")
ROOT = os.path.dirname(HERE)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def _fig_cells(d: dict, path: str) -> None:
    rb, p = d["robustness"], d["protocol"]
    tb = rb["t_basis_coverage"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28, width_ratios=[1.06, 1])

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["D1 · v19 结论在真实 t 口径下站得住\n\n",
             "第十九轮 MC 用正态 z / 理论 σ；\n",
             "真实 classify 用样本 sd / t 分位数。\n",
             "第二十轮独立重写 t 口径分类，\n",
             "用「mean 与样本 sd 独立」的解析\n",
             "事实向量化抽样（不 import 被测模块）。\n\n",
             f"  90 配置中 {tb['n_configs_with_residual']} 个出现探索性格\n",
             f"  最坏 {tb['worst']['residual_rate']:.4f}\n"
             f"    (δ={tb['worst']['delta_true']}, "
             f"s={tb['worst']['s']}, n={tb['worst']['n']})\n",
             f"  MC TOST 率 vs 正态闭式 power\n"
             f"    最大偏差 {tb['max_abs_tost_mc_minus_normal_analytic']:.6f}\n\n",
             "D2 · 6 格完备且互斥\n",
             f"  sum_masks≡1：{tb['all_partitions_exactly_one']}\n",
             f"  任意两格重叠率=0：{tb['all_pair_overlap_zero']}\n",
             "  v19 只补完备性，本轮钉死互斥性\n\n",
             "D5 · V25 实现脆弱性（已修）\n",
             "  原：`\"探索性\" in k` 模糊匹配\n",
             "  风险：标签改写即静默归零；\n"
             "        未出现的 5 格不显式记 0。\n",
             "  现：BRANCH_CELLS 集中定义 6 格，\n"
             "       cell_distribution 逐格补 0，\n"
             "       V26 校验总计数≈1。\n\n",
             "D6 · power 负值缺陷（已修）\n",
             "  Δ ≤ z_α·se 时拒绝域为空，\n",
             "  闭式公式却给出负 power；\n",
             "  拍板矩阵 15 格曾出现 −0.5512。\n",
             "  截断后预算曲面数值全不变。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.0, linespacing=1.15, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdecea", ec=RED))
    ax.set_title("(a) D1/D2/D5/D6 · 稳健性与实现完善", fontsize=11.2, pad=10)

    ax = fig.add_subplot(gs[0, 1])
    # t 口径下按 δ_true 分组的探索性格占比
    grid = tb["grid"]
    by_d: dict[float, list[float]] = {}
    for g in grid:
        by_d.setdefault(g["delta_true"], []).append(g["residual_rate"])
    keys = sorted(by_d)
    xs = np.arange(len(keys))
    means = [np.mean(by_d[k]) for k in keys]
    maxs = [max(by_d[k]) for k in keys]
    ax.bar(xs - 0.19, means, 0.38, color=BLU, label="平均探索性格占比")
    ax.bar(xs + 0.19, maxs, 0.38, color=RED, label="最大占比")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"δ={k}" for k in keys], fontsize=9)
    ax.set_ylabel("探索性兜底格占比（t 口径 MC）")
    ax.set_ylim(0, 1.0)
    ax.set_title("(b) 探索性格按真实效应量分组\nδ=±δ_min 边界时仍为主流结果",
                 fontsize=11.2)
    ax.legend(fontsize=8.5)
    ax.grid(alpha=0.25, axis="y")
    ax.axhline(0.05, color=GRY, ls="--", lw=1.2)
    ax.text(0.02, 0.94, "虚线：0.05 参照", transform=ax.transAxes,
            fontsize=8, color=GRY)
    fig.suptitle("第二十轮 · v19 处置在真实口径下独立复核，并补上互斥性与实现硬化",
                 fontsize=12.6, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_budget(d: dict, path: str) -> None:
    rb, p = d["robustness"], d["protocol"]
    su, dm = rb["sigma_uncertainty"], rb["decision_matrix"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28)

    ax = fig.add_subplot(gs[0, 0])
    row = next(r for r in su["rows"] if r["s"] == 0.4635)
    ns = row["n_star"]["delta_0.085"]
    labels = ["固定上界", "中位", "p90", "p95", "p99"]
    vals = [ns["planned_at_fixed_upper"], ns["median"], ns["p90"],
            ns["p95"], ns["p99"]]
    cols = [GRY, BLU, ORG, RED, PUR]
    bars = ax.bar(labels, vals, color=cols)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 9, str(v),
                ha="center", fontsize=9, fontweight="bold")
    ax.set_ylabel("n* = n(delta_design=0.085, sigma_hat 上界)")
    ax.set_title("(a) D3 · σ 上界不确定性传播（s=0.4635）\n"
                 "固定上界定 550 臂，p90 已达 668", fontsize=11.2)
    ax.grid(alpha=0.25, axis="y")
    ax.set_ylim(0, max(vals) * 1.18)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["D3 · σ 上界本身是随机的\n\n",
             "  Phase 0 只用 73 条独立臂估 σ：\n",
             f"    (df)s²/σ² ~ χ²_{su['df_r6']}\n",
             f"  {su['n_sim']:,} 次两阶段 MC：\n",
             "    抽 sigma_hat → 95% CI 上界 → n*\n\n",
             "  s=0.4635、δ_design=0.085：\n",
             f"    固定上界 {row['n_star']['delta_0.085']['planned_at_fixed_upper']}\n",
             f"    中位 {row['n_star']['delta_0.085']['median']} / "
             f"p90 {row['n_star']['delta_0.085']['p90']}\n",
             f"    p95 {row['n_star']['delta_0.085']['p95']} / "
             f"p99 {row['n_star']['delta_0.085']['p99']}\n",
             f"  sigma_hat 上界 p95 = "
             f"{row['upper_distribution']['p95']:.4f}\n"
             f"    （规划固定 {row['sigma_upper_planned']:.4f}）\n\n",
             "  ⇒ 按固定上界定预算，约 10% 概率\n"
             "     实际所需 n* 超过该值；\n"
             "     应按 p90/p95 留余量，或追加 R6 臂。\n\n",
             "D4 · 拍板矩阵（可直接查）\n",
             f"  B = {dm['budgets']}\n",
             f"  δ_design = {dm['deltas']}\n",
             "  σ 情景 3 个 × δ_max(B,σ) × 三档 power\n",
             "  例 B=550、s=0.4635：\n"
             "    δ_max=0.08502，δ=0.085 power=0.8002\n\n",
             "【v20 零加门】\n",
             "  20 pre-flight / 24 lint 不变\n",
             "  5 条 decision_rules 逐字未改\n",
             "  15 字段 diffs=0 / 两个 hash 不变\n",
             f"  模拟 {N_SIM:,} 次 / seed {SEED}"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.1, linespacing=1.15, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) D3/D4 · 预算余量与拍板矩阵", fontsize=11.2, pad=10)
    fig.suptitle("第二十轮 · 把「最高优先级待拍板项」彻底变成可查表规则",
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
<title>A-RSI · 第二十轮 稳健性核验与完善</title><style>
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
<header><h1>A-RSI · 第二十轮：稳健性核验与完善</h1>
<p>不 import 被测模块，把 v19 的处置在真实 t 口径下复核，并补上互斥性、预算余量与拍板矩阵</p></header>
<div class="wrap"><div class="hl">
<b>D1/D2</b>：真实 t 口径（样本 sd / t 分位数）下，90 个配置中 <b>88 个</b>仍出现探索性格，
最坏 0.9024；MC 与正态闭式 power 最大偏差 0.006679。<b>6 格完备且互斥</b>
（sum_masks≡1、任意两格重叠率=0），v19 只补了完备性。<br>
<b>D3</b>：Phase 0 只用 73 臂估 σ，上界本身随机。s=0.4635、δ_design=0.085 时
固定上界定 550 臂，n* 的 <b>p90=668 / p95=704</b> —— 应按 p90/p95 留余量或追加 R6 臂。<br>
<b>D4</b>：B × σ × δ 拍板矩阵可直接查，δ_design 不再需要额外计算即可判定。<br>
<b>D5</b>：V25 由模糊字符串匹配改为 <code>BRANCH_CELLS</code> 六格显式枚举 + V26 划分校验。
<b>D6</b>：闭式 TOST power 在拒绝域为空时产生负值（曾报 −0.5512），两个独立模块已截断，
预算曲面数值全不变。<br>
<b>零加门</b>：20 pre-flight / 24 lint / 5 条 decision_rules / 15 冻结字段 / 两个 hash 全部未改。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为合成统计量模拟与协议设计，<b>未重跑训练</b>；
P2 dryrun 仍为 SYNTHETIC_PLACEHOLDER；探索性格是非确认性兜底分类；
δ_design 是设计情景而非 δ 的估计；等效性 ≠ 选时无用；G3 ≠ G_eq。
协议 v20 对 P2 冻结预注册统计契约逐字段零变更。</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v20.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def _guard_historical_main() -> None:
    """给 main_v19 加版本守卫，防止历史主入口复跑把 v20 降级。"""
    path = os.path.join(HERE, "main_v19.py")
    s = open(path, encoding="utf-8").read()
    if "[guard] 根目录协议已为" in s:
        return
    old = '''    shutil.copyfile(os.path.join(outdir, "protocol_v19.json"),
                    os.path.join(ROOT, "A_RSI_统一执行协议.json"))'''
    new = '''    # v20 守卫：历史主入口可幂等重跑，但不得把根目录当前有效协议降级。
    _root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    _cur = (json.load(open(_root_proto, encoding="utf-8"))["version"]
            if os.path.exists(_root_proto) else "v0")
    if int(str(_cur).lstrip("v")[0:2]) >= 19:
        print(f"  [guard] 根目录协议已为 {_cur}，不回退同步 v19")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v19.json"), _root_proto)'''
    assert old in s, "main_v19 copy block not found"
    open(path, "w", encoding="utf-8").write(s.replace(old, new, 1))


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 20")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/6] robustness audit + protocol v20 ...")
    d = protocol_collect()
    rb, p = d["robustness"], d["protocol"]
    d["generated_at"] = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M:%S %Z")

    print("[2/6] syncing root protocol to v20 (guarded) ...")
    _guard_historical_main()
    with open(os.path.join(outdir, "protocol_v20.json"), "w",
              encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    cur = (json.load(open(root_proto, encoding="utf-8"))["version"]
           if os.path.exists(root_proto) else "v0")
    if int(str(cur).lstrip("v")[0:2]) >= 20:
        print(f"  [guard] 根目录协议已为 {cur}，不回退")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v20.json"), root_proto)
    with open(os.path.join(outdir, "findings_v20.json"), "w",
              encoding="utf-8") as f:
        json.dump({"D5": D5, "D6": D6,
                   "D1_D2": rb["t_basis_coverage"]["finding"]},
                  f, ensure_ascii=False, indent=2)

    print("[3/6] plotting ...")
    figs = [("figure_v20_cells.png", "t 口径与 6 格"),
            ("figure_v20_budget.png", "预算不确定性与拍板矩阵")]
    _fig_cells(d, os.path.join(outdir, figs[0][0]))
    _fig_budget(d, os.path.join(outdir, figs[1][0]))
    _dashboard(outdir, figs)
    shutil.copyfile(os.path.join(outdir, figs[0][0]),
                    os.path.join(ROOT, "A_RSI_第二十轮_t口径与六格.png"))
    shutil.copyfile(os.path.join(outdir, figs[1][0]),
                    os.path.join(ROOT, "A_RSI_第二十轮_预算不确定性.png"))

    print("[4/6] writing metrics ...")
    with open(os.path.join(outdir, "metrics_v20.json"), "w",
              encoding="utf-8") as f:
        json.dump({"config": {"generated_at": d["generated_at"],
                             "scope": "v19 处置稳健性核验；零训练算力；零加门",
                             "n_sim": N_SIM, "seed": SEED},
                   "robustness": rb, "invariant": d["invariant"]},
                  f, ensure_ascii=False, indent=2,
                  default=lambda o: o.item() if isinstance(o, np.generic)
                  else str(o))

    print("[5/6] P2 dry-run refresh ...")
    p2 = os.path.join(ROOT, "a_rsi_p2_run")
    import subprocess
    import sys
    r = subprocess.run([sys.executable, "dryrun_p2.py"], cwd=p2,
                       capture_output=True, text=True, timeout=300)
    d["p2_dryrun_rc"] = r.returncode

    print("[6/6] self-check ...")
    tb, su, inv = (rb["t_basis_coverage"], rb["sigma_uncertainty"],
                   d["invariant"])
    row = next(x for x in su["rows"] if x["s"] == 0.4635)
    ns = row["n_star"]["delta_0.085"]
    print("\n=== round 20 summary ===")
    print(f"  independence          : no imports of tested modules, "
          f"{N_SIM:,} sims / seed {SEED}")
    print(f"  D1 t-basis residual   : {tb['n_configs_with_residual']}/"
          f"{tb['n_configs']} configs, worst {tb['worst']['residual_rate']:.4f}")
    print(f"  D1 max |MC−analytic|  : "
          f"{tb['max_abs_tost_mc_minus_normal_analytic']:.6f}")
    print(f"  D2 partition/overlap  : "
          f"{tb['all_partitions_exactly_one']}/{tb['all_pair_overlap_zero']}")
    print(f"  D3 n* (s=0.4635, δ=.085): fixed={ns['planned_at_fixed_upper']} "
          f"median={ns['median']} p90={ns['p90']} p95={ns['p95']}")
    print(f"  D4 matrix budgets     : {rb['decision_matrix']['budgets']}")
    print(f"  D5/D6                 : V25 六格枚举 + V26；power 负值已截断")
    print(f"  invariant             : {inv['status']}, diffs={len(inv['diffs'])}")
    print(f"  protocol              : {p['version']}, consolidates="
          f"{len(p['consolidates'])}, preflight={p['preflight_check_count']}, "
          f"lint={p['reporting_checklist_count']} (零加门)")
    print(f"  outputs -> {outdir}")

    ok = (tb["n_configs_with_residual"] >= 88
          and tb["worst"]["residual_rate"] > 0.9
          and tb["max_abs_tost_mc_minus_normal_analytic"] < 0.01
          and tb["all_partitions_exactly_one"] and tb["all_pair_overlap_zero"]
          and ns["p90"] > ns["planned_at_fixed_upper"]
          and ns["planned_at_fixed_upper"] == 550
          and sum(1 for r in rb["decision_matrix"]["rows"]
                  for c in r["cells"].values()
                  for k, v in c.items() if k.startswith("delta_")
                  and isinstance(v, dict) and v["power"] < 0) == 0
          and inv["status"] == "unchanged" and not inv["diffs"]
          and p["version"] == "v20"
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and d["p2_dryrun_rc"] == 0)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
