"""A-RSI · 第二十三轮主入口：研究充分性审计与改进

    python main_v23.py

产出 `results/v23/`，根目录协议同步为 **v23 当前有效版**，落两张图。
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

from adequacy_audit_v23 import N_SIM, SEED, collect
from protocol_v23 import collect as protocol_collect

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v23")
ROOT = os.path.dirname(HERE)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
BLU, RED, GRN, PUR, ORG, GRY = "#2980b9", "#c0392b", "#27ae60", "#8e44ad", "#e67e22", "#7f8c8d"


def _fig_family(d: dict, path: str) -> None:
    ad, p = d["adequacy"], d["protocol"]
    kn = ad["family"]["key_numbers"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28, width_ratios=[1.02, 1])

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["S1 · 前二十二轮漏掉的错误率维度\n\n",
             "第十七轮只验了 Holm 与标准\n",
             "step-down 在 4 组 p 值上一致 ——\n",
             "那是【算法一致性】，不是错误率。\n\n",
             "真实结构：primary(A-RSI−Fixed-5)\n",
             "与 4 个 secondary 共享同一 A-RSI 臂\n",
             "⇒ p 值天然相关 (rho = 0.5)。\n",
             "固定序列：primary 显著才检验 secondary。\n\n",
             "独立 MC（全局零假设，n=191）：\n",
             f"  primary 拒绝率      {kn['primary_reject_rate_at_n191']:.5f}\n",
             f"  FWER_any            {kn['fwer_any_at_n191']:.5f}\n",
             "    ⇒ 门控把整体 FWER 钉在 α=0.05 (OK)\n",
             f"  无条件 Holm FWER    "
             f"{kn['unconditional_holm_at_n191']:.5f}\n",
             "    ⇒ Holm 算法本身有效 (OK)\n",
             f"  条件 secondary 误拒 "
             f"{kn['conditional_secondary_at_n191']:.5f}\n",
             "    ⇒ 约 4×alpha，无名义保证 (NG)\n",
             f"  primary & secondary 同拒 "
             f"{kn['joint_primary_and_secondary_at_n191']:.5f}\n\n",
             "Holm 与真实管线逐格一致\n",
             "(5,000×4 组 p 值，差异格 0)。\n",
             "【问题在门控后的条件解释】，\n",
             "不在校正方法。\n\n",
             "S2 · paired_diffs 静默取种子交集\n",
             "缺种子 → n_pairs 静默下降，\n",
             "CI / power / bootstrap 全按缩水 n。\n",
             "v23 补 seed_coverage 与\n",
             "W_SEED_COVERAGE 警示。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.0, linespacing=1.15, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdecea", ec=RED))
    ax.set_title("(a) S1/S2 · 从未验证的错误率与静默覆盖", fontsize=11.2, pad=10)

    ax = fig.add_subplot(gs[0, 1])
    labels = ["primary\n拒绝率", "FWER_any", "无条件\nHolm FWER",
              "条件 secondary\n误拒率"]
    vals = [kn["primary_reject_rate_at_n191"], kn["fwer_any_at_n191"],
            kn["unconditional_holm_at_n191"],
            kn["conditional_secondary_at_n191"]]
    cols = [BLU, GRN, GRN, RED]
    bars = ax.bar(labels, vals, color=cols)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.006, f"{v:.4f}",
                ha="center", fontsize=9, fontweight="bold")
    ax.axhline(0.05, color=PUR, ls="--", lw=1.6)
    ax.text(0.02, 0.90, "虚线 alpha=0.05", transform=ax.transAxes,
            fontsize=9, color=PUR)
    ax.set_ylabel("错误率 / 误拒率")
    ax.set_ylim(0, 0.24)
    ax.set_title("(b) 门控有效、Holm 有效，但条件解释失效\n"
                 "secondary 须标条件性/探索性结论", fontsize=11.0)
    ax.grid(alpha=0.25, axis="y")
    fig.suptitle("第二十三轮 · 充分性审计：补上前二十二轮没验过的那条错误率",
                 fontsize=12.6, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_adequacy(d: dict, path: str) -> None:
    ad, p = d["adequacy"], d["protocol"]
    A = ad["adequacy"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28)

    # 左：三层判据状态堆叠
    ax = fig.add_subplot(gs[0, 0])
    layers = ["A 一手事实层", "B 设计与协议层 L0", "C 确认性结论层 L1"]
    cats = ["PASS", "PARTIAL", "FAIL_BEFORE_V23", "NEEDS_COMPUTE/DECISION",
            "NOT_AVAILABLE/OUT_OF_SCOPE"]
    colors = {"PASS": GRN, "PARTIAL": ORG, "FAIL_BEFORE_V23": RED,
              "NEEDS_COMPUTE/DECISION": PUR,
              "NOT_AVAILABLE/OUT_OF_SCOPE": GRY}
    def cat(s: str) -> str:
        if s == "PASS": return "PASS"
        if s == "PARTIAL": return "PARTIAL"
        if s == "FAIL_BEFORE_V23": return "FAIL_BEFORE_V23"
        if s.startswith("FAIL_"): return "NEEDS_COMPUTE/DECISION"
        return "NOT_AVAILABLE/OUT_OF_SCOPE"
    data = {l: {c: 0 for c in cats} for l in layers}
    for c in A["criteria"]:
        short = next(l for l in layers if l.startswith(c["layer"][:1] + " "))
        data[short][cat(c["status"])] += 1
    bottoms = np.zeros(len(layers))
    for c in cats:
        vals = [data[l][c] for l in layers]
        ax.bar(range(len(layers)), vals, bottom=bottoms, color=colors[c],
               label=c if any(vals) else None, width=0.58)
        bottoms += np.array(vals)
    ax.set_xticks(range(len(layers)))
    ax.set_xticklabels(["A 一手事实\n(3)", "B 设计/协议 L0\n(6)",
                        "C 确认性 L1\n(5)"], fontsize=9)
    ax.set_ylabel("判据条数")
    ax.set_title("(a) 14 条充分性判据的三层分布\n"
                 "PASS 6 / PARTIAL 1 / 其余 7 全部需算力、拍板或超域",
                 fontsize=11.0)
    ax.set_ylim(0, 7.6)
    ax.legend(fontsize=7.6, loc="upper left")
    ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["S3 · 研究是否充分：分层回答\n\n",
             f"  判据 {A['n_criteria']} 条 · PASS {A['n_pass']} · "
             f"PARTIAL {A['n_partial']} · 其余 {A['n_not_pass']}\n\n",
             "  【L0 设计/协议层：充分】\n",
             "    143 条一手事实 + 13 组数字契约\n",
             "    6 格完备互斥 / 预算曲面 / 两段式\n",
             "    estimand 分层 / L0–L2 注册表\n",
             "    15 字段 diffs=0 / 两个 hash 未变\n",
             "    v23 新增 FWER 与种子覆盖\n\n",
             "  【L1 确认性结论层：不充分】\n",
             "    缺的不是更多审查，是：\n",
             "    · Phase 0 实测 σ/ρ/τ（≥73 臂）\n",
             "    · δ_design / δ_min / 先验 DGP 拍板\n",
             "    · 6 臂 × n* 次真实训练\n",
             "    · runs/ 空、manifest 未生成\n\n",
             "  【L2 预算不足时】\n",
             "    如实登记「E_timing 未获确认性结论」；\n",
             "    不得声称「已按 G_eq 结题」。\n\n",
             "  A2 是唯一残留 PARTIAL：\n",
             "    A7 的 +3.27 未作终点（G2 已撤回\n",
             "    「完整进入」的过度声明），不硬凑覆盖。\n\n",
             "【零算力审查已穷尽】\n",
             "  剩余非 PASS 判据全部标注\n"
             "  REQUIRES_COMPUTE / REQUIRES_DECISION /\n"
             "  NOT_AVAILABLE / OUT_OF_SCOPE。\n",
             "  继续加层只会重复表述 L0，\n",
             "  不能把结论等级提升到 L1。\n\n",
             f"模拟 {N_SIM:,} 次 / seed {SEED} / 零加门"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=7.9, linespacing=1.14, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 分层结论与剩余缺口的性质", fontsize=11.2, pad=10)
    fig.suptitle("第二十三轮 · 充分性不是一句「已充分」，而是绑定 L0/L1/L2 的矩阵",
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
<title>A-RSI · 第二十三轮 研究充分性审计</title><style>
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
<header><h1>A-RSI · 第二十三轮：研究充分性审计</h1>
<p>回答「研究是否充分」，并补上前二十二轮从未验证过的错误率维度与种子覆盖记录</p></header>
<div class="wrap"><div class="hl">
<b>S1</b>：固定序列门控把整体 FWER_any 钉在 <b>0.04864</b>；Holm 算法本身有效
（无条件 FWER <b>0.0404</b>，与真实管线逐格一致）。但<b>门控后的条件 secondary 误拒率
≈0.1988（4×α）</b>——primary 显著是选择事件，且 5 个对比共享 A-RSI 臂使 p 值相关。
secondary 须标为条件性/探索性结论。<br>
<b>S2</b>：<code>paired_diffs</code> 静默取种子交集；v23 补 <code>seed_coverage</code>
与 <code>W_SEED_COVERAGE</code>。<br>
<b>S3</b>：14 条判据、三层矩阵——<b>L0 充分 / L1 不充分（缺算力与拍板）/ L2 如实登记</b>。
零算力可补的审查对象已穷尽。<br>
<b>零加门</b>：20 pre-flight / 24 lint / 5 条 decision_rules / 15 冻结字段 / 两个 hash 全部未改。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为合成统计量模拟、静态审计与解析判据，<b>未重跑训练</b>；
P2 dryrun 仍为 SYNTHETIC_PLACEHOLDER；充分性必须按 L0/L1/L2 分层回答；
E_headline 为描述性指标；等效性 ≠ 选时无用；G3 ≠ G_eq。
协议 v23 对 P2 冻结预注册统计契约逐字段零变更。</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v23.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 23")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/6] adequacy audit + protocol v23 ...")
    d = protocol_collect()
    ad, p = d["adequacy"], d["protocol"]
    d["generated_at"] = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M:%S %Z")

    print("[2/6] syncing root protocol to v23 (guarded) ...")
    with open(os.path.join(outdir, "protocol_v23.json"), "w",
              encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    cur = (json.load(open(root_proto, encoding="utf-8"))["version"]
           if os.path.exists(root_proto) else "v0")
    if int(str(cur).lstrip("v")[0:2]) >= 23:
        print(f"  [guard] 根目录协议已为 {cur}，不回退")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v23.json"), root_proto)
    with open(os.path.join(outdir, "adequacy_criteria_v23.json"), "w",
              encoding="utf-8") as f:
        json.dump(p["adequacy_criteria"], f, ensure_ascii=False, indent=2)

    print("[3/6] plotting ...")
    figs = [("figure_v23_family.png", "多对比错误率"),
            ("figure_v23_adequacy.png", "充分性矩阵")]
    _fig_family(d, os.path.join(outdir, figs[0][0]))
    _fig_adequacy(d, os.path.join(outdir, figs[1][0]))
    _dashboard(outdir, figs)
    shutil.copyfile(os.path.join(outdir, figs[0][0]),
                    os.path.join(ROOT, "A_RSI_第二十三轮_多对比错误率.png"))
    shutil.copyfile(os.path.join(outdir, figs[1][0]),
                    os.path.join(ROOT, "A_RSI_第二十三轮_充分性矩阵.png"))

    print("[4/6] writing metrics ...")
    with open(os.path.join(outdir, "metrics_v23.json"), "w",
              encoding="utf-8") as f:
        json.dump({"config": {"generated_at": d["generated_at"],
                             "scope": "研究充分性审计；零训练算力；零加门",
                             "n_sim": N_SIM, "seed": SEED},
                   "adequacy": ad, "invariant": d["invariant"]},
                  f, ensure_ascii=False, indent=2,
                  default=lambda o: o.item() if isinstance(o, np.generic)
                  else str(o))

    print("[5/6] P2 dry-run refresh ...")
    p2 = os.path.join(ROOT, "a_rsi_p2_run")
    r = subprocess.run([sys.executable, "dryrun_p2.py"], cwd=p2,
                       capture_output=True, text=True, timeout=300)
    d["p2_dryrun_rc"] = r.returncode

    print("[6/6] self-check ...")
    kn = ad["family"]["key_numbers"]
    A = ad["adequacy"]
    inv = d["invariant"]
    print("\n=== round 23 summary ===")
    print(f"  independence          : no imports of tested modules, "
          f"{N_SIM:,} sims / seed {SEED}")
    print(f"  S1 FWER_any           : {kn['fwer_any_at_n191']:.5f} "
          f"(gate holds)")
    print(f"  S1 unconditional Holm : "
          f"{kn['unconditional_holm_at_n191']:.5f} (algorithm valid)")
    print(f"  S1 conditional sec    : "
          f"{kn['conditional_secondary_at_n191']:.5f} (~4x alpha)")
    print(f"  S2 seed coverage      : implemented in analyze_p2 / dryrun")
    print(f"  S3 adequacy matrix    : {A['n_criteria']} criteria, "
          f"PASS {A['n_pass']} / PARTIAL {A['n_partial']} / rest {A['n_not_pass']}")
    print(f"  invariant             : {inv['status']}, diffs={len(inv['diffs'])}")
    print(f"  protocol              : {p['version']}, consolidates="
          f"{len(p['consolidates'])}, preflight={p['preflight_check_count']}, "
          f"lint={p['reporting_checklist_count']} (零加门)")
    print(f"  outputs -> {outdir}")

    ok = (abs(kn["fwer_any_at_n191"] - 0.04864) < 1e-6
          and kn["unconditional_holm_at_n191"] <= 0.05
          and kn["conditional_secondary_at_n191"] > 0.15
          and A["n_criteria"] == 14 and A["n_pass"] == 6
          and A["n_partial"] == 1
          and p["family_error_rule"]["holm_algorithm_valid"] is True
          and inv["status"] == "unchanged" and not inv["diffs"]
          and p["version"] == "v23"
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and d["p2_dryrun_rc"] == 0)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
