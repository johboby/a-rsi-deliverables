"""A-RSI · 第十八轮主入口：预算设计与叙述漂移（零训练算力）

    python main_v18.py

产出 `results/v18/`：metrics / amendment / protocol / abs 快照 / canonical /
三张图 / 离线看板。根目录协议按版本守卫同步（v19 起只做留痕、不降级），并新增修订与快照文件。
另调用 P2 执行包重生成 `run_plan.json`（因 p2_config.phases 已修订）。

不改动 v1–v17 工程文件、冻结预注册（两个 hash 均不变）。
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from audit_v18 import (ABS_SNAPSHOT, DELTA_DESIGN, DELTA_V8, FINDINGS,
                       VERIFIED_OK, collect_v18, n_for_power,
                       scan_json_string_numbers, tost_power_at_n)
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from protocol_v18 import (PREFLIGHT_CHECKS_V18, config_v17_historical,
                          config_v18, preflight_check_v18)
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v18")
ROOT = os.path.dirname(HERE)
P2 = os.path.join(ROOT, "a_rsi_p2_run")
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def regenerate_run_plan() -> dict:
    """p2_config.phases 改了，必须重新派生产物，否则 R3 的漏改会从配置传到计划。"""
    r1 = subprocess.run([sys.executable, "preflight_p2.py"], cwd=P2,
                        capture_output=True, text=True, timeout=180)
    r2 = subprocess.run([sys.executable, "run_p2.py", "--plan"], cwd=P2,
                        capture_output=True, text=True, timeout=180)
    plan = json.load(open(os.path.join(P2, "run_plan.json"), encoding="utf-8"))
    return {"preflight_rc": r1.returncode, "plan_rc": r2.returncode,
            "plan_status": plan["status"],
            "plan_phase1": plan["phase_gates"][1]["gate"][:90],
            "plan_phase3": plan["phase_gates"][3]["name"]}


def _fig_surface(d: dict, path: str) -> None:
    s = d["surface"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28, width_ratios=[1.25, 1])

    ax = fig.add_subplot(gs[0, 0])
    sig = s["sigma_ci_upper_exact"]
    deltas = np.linspace(0, 0.16, 160)
    for label, su, col in (("s=0.2626 (σ上界 0.3138)", sig["s=0.2626"], GRN),
                           ("s=0.4635 (σ上界 0.5538)", sig["s=0.4635"], BLU),
                           ("s=1.7282 (σ上界 2.065)", sig["s=1.7282"], RED)):
        ns = [n_for_power(float(x), su) for x in deltas]
        ax.plot(deltas, ns, color=col, lw=2.1, label=label)
    ax.axhline(200, color=GRY, ls="--", lw=1.8, label="200 臂预算上限")
    ax.axvline(DELTA_DESIGN, color=PUR, ls=":", lw=2.0,
               label=f"δ_design = δ_min/2 = {DELTA_DESIGN}")
    for x, y, txt, col, off in ((0, 191, "191", BLU, (7, 8)),
                                (DELTA_DESIGN, 550, "550", PUR, (-30, -16)),
                                (DELTA_V8, 692, "692", ORG, (9, 10))):
        ax.plot(x, y, "o", ms=7, color=col)
        ax.annotate(txt, (x, y), textcoords="offset points", xytext=off,
                    fontsize=9, color=col, fontweight="bold")
    ax.set_yscale("log")
    ax.set_xlabel("δ_true（等效性检验的真实效应量）")
    ax.set_ylabel("达到 80% TOST power 所需 n / 臂（对数轴）")
    ax.set_title("(a) R2 · n(δ, σ) 预算曲面\n"
                 "δ_design 与 σ 对预算的影响同为 ~×2.9")
    ax.legend(fontsize=7.8, loc="upper left")
    ax.grid(alpha=0.24)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    h = s["headline"]
    lines = ["第一次做减法\n\n",
             "R1 · 删掉一个不可执行的判定\n",
             "  v17：『Phase 0 实测后确认 δ_true\n",
             "        是否非零 → 决定 67/191 还是\n",
             "        243/692 选档』\n",
             "  问题：Phase 0 只产出 σ / ρ / τ；\n",
             "        δ 唯一来源 v8 原型被预注册\n",
             "        禁止作先验 → 循环依赖。\n\n",
             "  v18：δ_design 看数据前拍板，\n",
             "        n* = n(δ_design, σ_CI_upper)，\n",
             "        Phase 0 不再判定 δ_true。\n\n",
             "R2 · 双维降单维\n",
             "  TOST power 随 |δ_true| 单调不增\n",
             f"  （{s['monotone_check']['grid_points']} 点网格验证："
             f"{s['monotone_check']['monotone']}）\n",
             "  ⇒ max(n(0,σ), n(δ_design,σ))\n"
             "     = n(δ_design,σ)\n\n",
             "三档预算（s≈0.4635）\n",
             f"  δ=0      → {h['delta_0']['s=0.4635']:>5} 臂  "
             f"×6 = {h['delta_0']['s=0.4635']*6:,} 次\n",
             f"  δ=0.085  → {h['delta_design_0.085']['s=0.4635']:>5} 臂  "
             f"×6 = {h['delta_design_0.085']['s=0.4635']*6:,} 次\n",
             f"  δ=0.0942 → {h['delta_v8_0.0942']['s=0.4635']:>5} 臂  "
             f"×6 = {h['delta_v8_0.0942']['s=0.4635']*6:,} 次（对照）\n\n",
             "【待拍板优先级已变】\n",
             "  δ_design 现排第一，高于档位与\n",
             "  先验 DGP；决定 191 还是 550/692。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.2, linespacing=1.20, family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    ax.set_title("(b) R1/R2 · 删判定、降维度", fontsize=11.4, pad=10)
    fig.suptitle("第十八轮 · 不再加门：审上一轮写进协议的执行流程",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_drift(d: dict, path: str) -> None:
    before, after = d["drift_first_scan"], d["drift_after"]
    ab = ABS_SNAPSHOT
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28)
    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["R3 · G1 家族第三次变体\n\n",
             "第一次：δ CI 跨 v13/v14/v15 三轮误引\n",
             "第二次：G3 阈值被安到 G_eq 头上（F1）\n",
             "第三次：v17 改了 README，漏改\n",
             "        p2_config.phases 里同一句话\n\n",
             "  仍写「δ_true≈0.0942→C+ 400」\n",
             "  仍写「第四分支分析」\n",
             "  仍写「V18/V19/V20 三项 lint」\n\n",
             "根因：V22 数字契约只比对 JSON 的\n",
             "      **数值字段**，看不见字符串字段\n"
             "      里的内嵌数字。\n\n",
             f"首次扫描（修订前）{before['n_hits']} 处：\n"
             f"  {before['by_scope']}\n",
             f"当前重扫 current = "
             f"{after['by_scope'].get('current', 0)}（阻断项归零）\n",
             f"  frozen {after['by_scope'].get('frozen', 0)} 处：\n"
             "    预注册冻结，禁止改写，只标注\n",
             f"  historical {after['by_scope'].get('historical', 0)} 处：\n"
             "    历史修订/数据表 + v18 修订里\n"
             "    对旧文的引用（带轮次标签）\n\n",
             "处置：V23 连 .md 与 .json 字符串值\n"
             "      一起扫，分 canonical /\n"
             "      historical / drift 三类。\n\n",
             f"叙述 lint：{d['narrative_lint']['status']}\n",
             f"  markdown 命中 {d['narrative_lint']['n_markdown_hits']}\n",
             f"  JSON 字符串命中 {d['narrative_lint']['n_json_string_hits']}"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.2, linespacing=1.20, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdecea", ec=RED))
    ax.set_title("(a) R3/R4 · 叙述漂移与三分类", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["R5 · abs 页元数据三分类\n\n",
             "【resolved】\n",
             "  arXiv:2610.38568 / 标题 / 20 位作者\n",
             "  提交 Wed 28 Oct 2026 10:03:42 UTC\n",
             "  13,832 KB / v1 / cs.AI\n",
             "  DOI 10.48550/arXiv.2610.38568\n",
             "  From: Youxing Li Rick\n",
             "  PDF / HTML(experimental) / TeX Source\n\n",
             "【dynamic_placeholder】★ 新分类\n",
             "  References & Citations: Loading...\n",
             "  BibTeX formatted citation × loading...\n",
             "  Data provided by: 后为空（动态填充位）\n",
             "  Author/Venue/Institution/Topic 折叠控件\n",
             "  Which authors are endorsers? 查询入口\n",
             "  ⇒ 不是空字段、不是未取得证据；\n"
             "     不判空、不作否定性断言\n\n",
             "【not_obtained】\n",
             "  view license 目标页 / endorsers 名单\n",
             "  DataCite API 记录 / venue / v2\n",
             "  项目仓库代码 / 论文 License 字段\n\n",
             "【边界】\n",
             "  config_lock 143 条 = PDF 正文 /\n",
             "  Table / Appendix 的一手事实；\n",
             "  书目页动态字段不属此列，收在快照。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.2, linespacing=1.20, family="monospace",
            bbox=dict(boxstyle="round", fc="#eef5fb", ec=BLU))
    ax.set_title("(b) R5 · 用户 abs 页逐字段归档", fontsize=11.4, pad=10)
    fig.suptitle("R3 / R4 / R5 · 把守门范围从 JSON 数值扩到自然语言与外部快照",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_protocol(d: dict, path: str) -> None:
    p, inv, pf = d["protocol"], d["invariant"], d["preflight"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.28)
    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = [f"{len(FINDINGS)} 项发现（"
             f"{sum(f['severity']=='high' for f in FINDINGS)} high / "
             f"{sum(f['severity']=='medium' for f in FINDINGS)} medium）\n\n"]
    for f in FINDINGS:
        lines.append(f" [{f['severity'].upper():6s}] {f['id']} {f['title']}\n")
        lines.append(f"     {f['detail']}\n")
        lines.append(f"     → {f['fix']}\n\n")
    lines += ["【查了但没问题】\n"]
    for v in VERIFIED_OK:
        lines.append(f"  - {v[:52]}\n")
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.0, linespacing=1.18, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdf6e8", ec=ORG))
    ax.set_title("(a) 发现与已验证项", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["协议 v18 · 统计契约零变更\n\n",
             f"  合并 {len(p['consolidates'])} 份 / "
             f"pre-flight {p['preflight_check_count']} 条 / "
             f"lint {p['reporting_checklist_count']} 条\n",
             f"  判定分支 5 条 / 决策门 2 条\n\n",
             "【零变更断言】\n",
             f"  比对 {inv['checked_fields']} 字段，差异 "
             f"{len(inv['diffs'])} → {inv['status']}\n",
             f"  P2 预注册仍有效：{inv['p2_prereg_still_valid']}\n",
             "  δ_min / 主对比 / 固定序列 / TOST z /\n"
             "  五判定分支 / α / 停跑 / C1–C6 全未改\n",
             "  δ_design 只影响样本量预算，\n"
             "  不改任何拒绝域或 α 分配\n\n",
             "【pre-flight 反事实】\n",
             f"  v17 时态配置 → {pf['v17_config_status']}\n",
             f"     命中 {pf['v17_violations']}\n",
             f"  v18 配置 → {pf['v18_config_status']}"
             f"（{len(pf['v18_passed'])}/20）\n\n",
             "【做减法清单】\n",
             "  - 删 1 条不可执行待拍板项\n",
             "  - 两表合并为 1 张预算曲面\n",
             "  - 双维选档 → 单维 n*\n",
             "  - 修 3 处漏改、重生成 run_plan\n\n",
             "【留痕】\n",
             f"  prereg_v10  {PREREG_V10_HASH}\n",
             "  prereg_p2   85fa3ded8fbbf9ac\n",
             "  v1–v17 工程文件全部保留\n\n",
             "边界：未重跑训练；dryrun 仍 SYNTHETIC；\n"
             "等效性 ≠ 选时无用；G3 ≠ G_eq。"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.2, linespacing=1.20, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 协议 v18 与留痕纪律", fontsize=11.4, pad=10)
    fig.suptitle("第十八轮 · 协议升级但冻结预注册不失效", fontsize=12.8, y=0.985)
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
<title>A-RSI · 第十八轮 预算设计与叙述漂移</title><style>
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
<header><h1>A-RSI · 第十八轮：预算设计与叙述漂移</h1>
<p>不再加门 —— 审上一轮写进协议的执行流程，第一次做减法</p></header>
<div class="wrap"><div class="hl">
<b>R1（核心）</b>：v17 要求「Phase 0 实测后确认 δ_true 是否非零」，但 Phase 0 只产出
σ/ρ/τ；δ 唯一来源 v8 原型被预注册禁止作先验 —— <b>循环依赖，不可执行</b>。改为
<code>δ_design = δ_min/2 = 0.085</code> 看数据前拍板，档位按
<code>n* = n(δ_design, σ_CI_upper)</code> 单点决定。<br>
<b>R2</b>：δ_design 0→0.085 使 n ×2.9，与 σ 维度 ×2.85 相当；s≈0.4635 需
<b>550 臂/策略 × 6 = 3,300 次训练</b>，不是 1,200。TOST power 随 |δ_true| 单调不增
⇒ <code>max(n(0,σ), n(δ_design,σ)) = n(δ_design,σ)</code>，双维降单维。<br>
<b>R3</b>：v17 改了 README 却漏改 <code>p2_config.phases</code> 三处；V22 管不到
JSON 字符串里的内嵌数字 —— G1 家族第三次变体。<b>R4</b> 叙述元数字缺分类。
<b>R5</b> abs 页 <code>Loading...</code> 是客户端动态占位符，此前混作「未取得证据」。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为审查、解析结论与协议设计，<b>未重跑训练</b>；
P2 执行包 dryrun 仍为 SYNTHETIC_PLACEHOLDER，不含真实训练或评测结果；
ρ 未实测前用 ρ=0；等效性 ≠ 选时无用；G3 ≠ G_eq；δ_design 是执行层预算参数，
不是先验、不是效应量估计。<b>v18 对 P2 冻结预注册的统计契约逐字段零变更</b>
（<code>invariant.status=unchanged</code>），故 <code>prereg_p2.json</code> 不改写、
hash <code>85fa3ded8fbbf9ac</code> 不变；冻结 <code>prereg_v10.json</code>
hash <code>dfe29ca653d5d60b</code> 不变；v1–v17 工程文件保留留痕。
</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v18.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 18")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/6] collecting v18 audit ...")
    d = collect_v18()
    # 首次扫描是「修订前」的一次性历史证据；重跑 main_v18 时磁盘已修好，
    # 动态重扫必然是 0，故两者分开记录，避免把历史证据写成可复跑的当前状态。
    d["drift_first_scan"] = {
        "n_hits": 10,
        "by_scope": {"historical": 2, "current": 5, "frozen": 3},
        "source": "第十八轮首次全库扫描（修订前）",
    }
    d["drift"] = scan_json_string_numbers()   # 当前动态扫描
    d["config"] = {
        "generated_at": datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=8))
        ).strftime("%Y-%m-%d %H:%M:%S %Z"),
        "scope": "审上一轮执行流程；零训练算力；第一次做减法",
        "prereg_hash": PREREG_V10_HASH,
    }

    print("[2/6] writing protocol v18 / amendment / abs snapshot to root ...")
    for name, key in (("protocol_v18.json", "protocol"),
                      ("amendment_v18.json", "amendment")):
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
            json.dump(d[key], f, ensure_ascii=False, indent=2)
    # v19 守卫：历史主入口可幂等重跑，但不得把根目录当前有效协议降级。
    _root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    _cur = (json.load(open(_root_proto, encoding="utf-8"))["version"]
            if os.path.exists(_root_proto) else "v0")
    if int(str(_cur).lstrip("v")[0:2]) >= 18:
        print(f"  [guard] 根目录协议已为 {_cur}，不回退同步 v18")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v18.json"), _root_proto)
    shutil.copyfile(os.path.join(outdir, "amendment_v18.json"),
                    os.path.join(ROOT, "A_RSI_预算设计修订.json"))
    with open(os.path.join(ROOT, "A_RSI_abs页元数据快照.json"), "w",
              encoding="utf-8") as f:
        json.dump(ABS_SNAPSHOT, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "abs_snapshot_v18.json"), "w",
              encoding="utf-8") as f:
        json.dump(ABS_SNAPSHOT, f, ensure_ascii=False, indent=2)

    print("[3/6] regenerating P2 run_plan (phases changed) ...")
    d["run_plan_regen"] = regenerate_run_plan()

    print("[4/6] re-scanning narrative drift & running V23 lint ...")
    d["drift_after"] = scan_json_string_numbers()
    d["narrative_lint"] = run_narrative_lint()
    d["canonical"] = load_canonical()
    with open(os.path.join(outdir, "canonical_v18.json"), "w",
              encoding="utf-8") as f:
        json.dump(d["canonical"], f, ensure_ascii=False, indent=2)

    print("[5/6] pre-flight counterfactual ...")
    p17 = preflight_check_v18(config_v17_historical())
    p18 = preflight_check_v18(config_v18())
    d["preflight"] = {
        "n_checks": p18["n_checks"], "checks": PREFLIGHT_CHECKS_V18,
        "v17_config_status": p17["status"],
        "v17_violations": [v["id"] for v in p17["violations"]
                           if v["id"] in {"P19", "P20"}],
        "v18_config_status": p18["status"],
        "v18_passed": p18["passed"],
        "drift_by_scope": p18["drift_by_scope"],
        "counterfactual": "把 v17 时态配置喂进 20 条 → noncompliant，命中 P19/P20",
    }

    print("[6/6] plotting & writing artifacts ...")
    figs = [("figure_v18_surface.png", "预算曲面与做减法"),
            ("figure_v18_drift.png", "叙述漂移与 abs 三分类"),
            ("figure_v18_protocol.png", "协议 v18 与留痕")]
    _fig_surface(d, os.path.join(outdir, figs[0][0]))
    _fig_drift(d, os.path.join(outdir, figs[1][0]))
    _fig_protocol(d, os.path.join(outdir, figs[2][0]))
    _dashboard(outdir, figs)

    def _default(o):
        if isinstance(o, (np.generic,)):
            return o.item()
        raise TypeError(f"not serializable: {type(o).__name__}")

    with open(os.path.join(outdir, "metrics_v18.json"), "w",
              encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2, default=_default)
    root_figs = ["A_RSI_第十八轮_预算曲面.png", "A_RSI_第十八轮_叙述漂移.png",
                 "A_RSI_第十八轮_证据卡.png"]
    for (fn, _), dst in zip(figs, root_figs):
        shutil.copyfile(os.path.join(outdir, fn), os.path.join(ROOT, dst))

    s, inv, pf = d["surface"], d["invariant"], d["preflight"]
    print("\n=== round 18 summary ===")
    print(f"  findings               : {len(FINDINGS)} (high="
          f"{sum(f['severity']=='high' for f in FINDINGS)}) ; "
          f"verified_ok={len(VERIFIED_OK)}")
    print(f"  budget n(δ,σ)          : δ=0 → {s['headline']['delta_0']}")
    print(f"                           δ_design=0.085 → "
          f"{s['headline']['delta_design_0.085']}")
    print(f"  monotonicity           : {s['monotone_check']['monotone']} "
          f"({s['monotone_check']['grid_points']} points)")
    print(f"  R1 phase0_produces_δ   : {d['circularity']['phase0_produces_delta']}")
    print(f"  drift current 首次扫描/当前: "
          f"{d['drift_first_scan']['by_scope']['current']} → "
          f"{d['drift_after']['by_scope'].get('current',0)}")
    print(f"  narrative lint (V23)   : {d['narrative_lint']['status']}")
    print(f"  statistical invariant  : {inv['status']}, diffs={len(inv['diffs'])}, "
          f"p2_prereg_valid={inv['p2_prereg_still_valid']}")
    print(f"  preflight              : v17={pf['v17_config_status']} "
          f"{pf['v17_violations']}, v18={pf['v18_config_status']} "
          f"({len(pf['v18_passed'])}/20)")
    print(f"  protocol               : {d['protocol']['version']}, "
          f"merges={len(d['protocol']['consolidates'])}, "
          f"preflight={d['protocol']['preflight_check_count']}, "
          f"lint={d['protocol']['reporting_checklist_count']}")
    print(f"  outputs -> {outdir} (+ root protocol updated to v18)")

    ok = (s["monotone_check"]["monotone"] is True
          and s["headline"]["delta_0"]["s=0.4635"] == 191
          and s["headline"]["delta_design_0.085"]["s=0.4635"] == 550
          and s["headline"]["delta_v8_0.0942"]["s=0.4635"] == 692
          and d["circularity"]["phase0_produces_delta"] is False
          and d["drift_first_scan"]["by_scope"]["current"] == 5
          and d["drift_after"]["by_scope"].get("current", 0) == 0
          and d["narrative_lint"]["status"] == "compliant"
          and inv["status"] == "unchanged" and not inv["diffs"]
          and pf["v17_config_status"] == "noncompliant"
          and set(pf["v17_violations"]) == {"P19", "P20"}
          and pf["v18_config_status"] == "compliant"
          and len(pf["v18_passed"]) == 20
          and d["run_plan_regen"]["plan_rc"] == 0
          and d["protocol"]["version"] == "v18")
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
