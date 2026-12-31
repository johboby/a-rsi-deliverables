"""A-RSI · 第十七轮主入口：全面审查与改进（零训练算力）

    python main_v17.py

产出 `results/v17/`：
  metrics_v17.json / amendment_v17.json / protocol_v17.json
  figure_v17_findings.png / figure_v17_gates.png / figure_v17_contract.png
  dashboard_v17.html

根目录 `A_RSI_统一执行协议.json` 更新为 **v17 当前有效版**。
不改动 v1–v16 工程文件、冻结预注册与 P2 预注册。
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

from audit_v17 import (DIGITAL_CONTRACT, FINDINGS, VERIFIED_OK,
                       PREREG_V10_HASH)
from protocol_v17 import PREFLIGHT_CHECKS_V17, collect
from stats_v12 import SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v17")
ROOT = os.path.dirname(HERE)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


def collect_all() -> dict:
    d = collect()
    d["config"] = {
        "scope": "全案横切审查（十六轮 + P2 执行包）",
        "sigma_scenarios": [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH],
        "prereg_hash": PREREG_V10_HASH,
        "generated_at": datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=8))
        ).strftime("%Y-%m-%d %H:%M:%S %Z"),
    }
    return d


def _fig_findings(d: dict, path: str) -> None:
    fig = plt.figure(figsize=(14.4, 9.2))
    gs = fig.add_gridspec(1, 2, wspace=0.26)
    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["第十七轮 · 六项发现\n\n"]
    for f in FINDINGS:
        lines.append(f" [{f['severity'].upper():6s}] {f['id']} {f['title']}\n")
        lines.append(f"     {f['detail']}\n")
        lines.append(f"     → {f['fix']}\n\n")
    lines += ["【查了但没问题】\n"]
    for v in VERIFIED_OK:
        lines.append(f"  - {v[:44]}\n")
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.0, linespacing=1.22, family="monospace",
            bbox=dict(boxstyle="round", fc="#fdecea", ec=RED))
    ax.set_title("(a) 发现与已验证项", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    c, t, pf, inv = (d["contract"], d["tiers"], d["preflight"],
                     d["invariant"])
    lines = ["改进与协议 v17\n\n",
             "A1 全案数字契约 consistency_v17.py\n"
             f"   {c['contract_size']} 组 / 状态 {c['status']}\n"
             f"   通过 {len(c['passed'])} 项，失败 {len(c['failed'])} 项\n\n",
             "A2 analyze_p2 五分支 / se_basis / 警示\n",
             "A3 p2_config 拆 G3 + G_eq 双门\n",
             "A4 README Phase 1 拆两维 + 双口径\n",
             "A5 协议 v17：18 pre-flight / 22 lint\n",
             "A6 陈旧文档作废头注 + 总览卡清单\n\n",
             "【统计契约零变更断言】\n",
             f"   比对字段 {inv['checked_fields']} 个\n",
             f"   差异 {len(inv['diffs'])} 个 → {inv['status']}\n",
             f"   P2 预注册仍有效：{inv['p2_prereg_still_valid']}\n\n",
             "【pre-flight 反事实】\n",
             f"   v16 配置 → {pf['v16_config_status']}\n"
             f"     命中 {pf['v16_violations']}\n",
             f"   v17 配置 → {pf['v17_config_status']}"
             f"（{len(pf['v17_passed'])}/18）\n\n",
             f"   F2 档位口径冲突 {t['n_mismatch']} 格\n\n",
             f"冻结 hash {PREREG_V10_HASH}\n",
             "P2 预注册 hash 85fa3ded8fbbf9ac 不变"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.5, linespacing=1.24, family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 改进、零变更断言与 pre-flight", fontsize=11.4, pad=10)
    fig.suptitle("第十七轮 · 把十六轮 + P2 执行包当一个系统做横切体检",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_gates(d: dict, path: str) -> None:
    g, t = d["gates"], d["tiers"]
    fig = plt.figure(figsize=(14.4, 8.8))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0])
    labels = ["s=0.2626", "s=0.4635", "s=1.7282"]
    g3 = [r["G3_superiority_n_delta_obs_0.0942"] for r in g["rows"]]
    ge = [r["G_eq_equivalence_n_delta_min_0.17"] for r in g["rows"]]
    x = np.arange(3); w = 0.36
    ax.bar(x - w / 2, g3, w, color=RED, label="G3 superiority（v13 阈值 0.314016）")
    ax.bar(x + w / 2, ge, w, color=GRN, label="G_eq 等效性（v15 TOST z=2.926405）")
    ax.axhline(200, color=BLU, ls="--", lw=1.8, label="200 臂预算上限")
    for i, (a, b) in enumerate(zip(g3, ge)):
        for xx, val, col in ((i - w / 2, a, RED), (i + w / 2, b, GRN)):
            ax.annotate(f"{val:,}", (xx, val),
                        textcoords="offset points", xytext=(0, 5),
                        ha="center", fontsize=8.4, color=col)
    ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.set_ylabel("所需 n / 臂（对数轴）")
    ax.set_title("(a) F1 · 两条决策门不可混用\n"
                 "v13 的 0.314016 只属 G3；s=0.4635：G3=569>200，G_eq=191≤200")
    ax.legend(fontsize=8.0); ax.grid(alpha=0.24, axis="y")

    ax = fig.add_subplot(gs[0, 1])
    rows = [r for r in t["mismatch_summary"]]
    xs = [f"{r['tier']}\n{r['arms']}臂\ns={r['sigma']}" for r in rows]
    p0 = [r["power_dt0"] for r in rows]
    p1 = [r["power_dt_observed"] for r in rows]
    x = np.arange(len(rows)); w = 0.36
    ax.bar(x - w / 2, p0, w, color=BLU, label="δ_true=0（原 verdict 依据）")
    ax.bar(x + w / 2, p1, w, color=ORG, label="δ_true=0.0942（观测）")
    ax.axhline(0.8, color=RED, ls="--", lw=1.7, label="80% power")
    for i, (a, b) in enumerate(zip(p0, p1)):
        ax.text(i - w / 2, a + 0.02, f"{a:.3f}", ha="center", fontsize=8)
        ax.text(i + w / 2, b + 0.02, f"{b:.3f}", ha="center", fontsize=8,
                color=RED)
    ax.set_xticks(x); ax.set_xticklabels(xs, fontsize=8.2)
    ax.set_ylim(0, 1.1); ax.set_ylabel("等效性 power")
    ax.set_title("(b) F2 · 4 个「可交付」格子\n在观测 δ 下 power 仅 0.378–0.729")
    ax.legend(fontsize=8.0); ax.grid(alpha=0.24, axis="y")
    fig.suptitle("F1 / F2 · 结论复制时丢掉的是「适用路径」与「效应量口径」",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_contract(d: dict, path: str) -> None:
    c, pf, inv = d["contract"], d["preflight"], d["invariant"]
    fig = plt.figure(figsize=(14.4, 9.0))
    gs = fig.add_gridspec(1, 2, wspace=0.26)
    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    lines = ["全案数字契约 · 13 组当前有效数字\n\n"]
    for i, item in enumerate(DIGITAL_CONTRACT):
        lines.append(f" {item['id']}  {item['label']}\n")
        lines.append(f"      {str(item['value'])[:52]}\n")
    lines += ["\n【断言】\n"]
    for m in c["passed"]:
        lines.append(f"  [PASS] {m[:46]}\n")
    for m in c["failed"]:
        lines.append(f"  [FAIL] {m[:46]}\n")
    lines.append(f"\n状态：{c['status']}\n")
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=7.9, linespacing=1.18, family="monospace",
            bbox=dict(boxstyle="round", fc="#eef5fb", ec=BLU))
    ax.set_title("(a) 一手 → 协议 → 报告 → 执行包", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    lines = ["协议 v17 · 统计契约零变更\n\n",
             f"  合并 {len(d['protocol']['consolidates'])} 份文件\n",
             f"  pre-flight {d['protocol']['preflight_check_count']} 条\n",
             f"  lint {d['protocol']['reporting_checklist_count']} 条\n",
             f"  判定规则 {len(d['protocol']['endpoints']['equivalence']['decision_rules'])} 条"
             "（+反向优势）\n",
             f"  决策门 2 条（G3 / G_eq 分离）\n\n",
             "【零变更断言】\n",
             f"  比对 {inv['checked_fields']} 字段，差异 {len(inv['diffs'])}\n",
             f"  → {inv['status']}，P2 预注册仍有效\n",
             "  δ_min / 主对比 / 固定序列 / TOST z /\n"
             "  α 方案 / 四条规则 / 停跑 / C1–C6 全未改\n\n",
             "【pre-flight 反事实】\n",
             f"  v16 配置 → {pf['v16_config_status']} {pf['v16_violations']}\n",
             f"  v17 配置 → {pf['v17_config_status']}"
             f"（{len(pf['v17_passed'])}/18）\n\n",
             "【新增 lint】\n",
             "  V21 五分支方向性 / V22 数字契约\n\n",
             "【边界】全部为审查、解析与协议设计，\n"
             "未重跑训练；dryrun 仍为 SYNTHETIC；\n"
             "等效性 ≠ 选时无用；G3 ≠ G_eq。\n\n",
             f"冻结 hash {PREREG_V10_HASH}"]
    ax.text(0.02, 0.98, "".join(lines), transform=ax.transAxes, va="top",
            fontsize=8.4, linespacing=1.24, family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    ax.set_title("(b) 协议 v17 与留痕纪律", fontsize=11.4, pad=10)
    fig.suptitle("F5 · 防止 G1 那类跨轮误引重演：把引用链变成可复跑断言",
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
<title>A-RSI · 第十七轮 全面审查与改进</title><style>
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
<header><h1>A-RSI · 第十七轮：全面审查与改进</h1>
<p>把十六轮 + P2 执行包当一个系统做横切体检</p></header>
<div class="wrap"><div class="hl">
<b>六项发现，四项是真实缺陷。</b>
<b>F1（最重要）</b>：v13 的 <code>σ_CI_upper≤0.314016</code> 是 <b>G3 superiority</b> 路径阈值，被写进走
<b>G_eq 等效性</b> 路径的 P2 配置；v15 在 s=0.4635 下 <code>191 ≤ 200</code> 仍可交付 —— 两条门的阈值被串用。
<b>F2</b>：v15 档位 <code>verdict</code> 只按 δ_true=0 判定，4 个「可交付」格子在观测 δ 下 power 仅 0.378–0.729。
<b>F3</b>：分析管线 CI 用样本 sd、power 用理论 σ_train，同一份 dry-run 报告里同时出现「确认性」与 power=0。
<b>F4</b>：mean=−0.30 落「探索性」而 +0.30 落「确认性（阳性）」，负向大效应无格可放。
<b>F5</b>：config_lock 143 条只覆盖论文一手事实，协议级数字没有自动断言 —— 这正是 G1 跨三轮误引的根因。
<b>F6</b>：第二轮历史报告未标记作废。<br>
<b>查了但没问题</b>：Holm 与标准 step-down 在 4 组 p 值上完全一致；TOST 实参顺序正确；Eq.(4) 同池比较正确；C2 负例拦截有效。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>全部为审查、解析结论与协议设计，<b>未重跑训练</b>；
P2 执行包 dryrun 仍为 SYNTHETIC_PLACEHOLDER，不含真实训练或评测结果；
ρ 未实测前用 ρ=0；δ_min 基准须看数据前写死；等效性 ≠ 选时无用；G3 ≠ G_eq。
<b>v17 对 P2 冻结预注册的统计契约逐字段零变更</b>（<code>invariant.status=unchanged</code>），
故 <code>prereg_p2.json</code> 不改写、hash <code>85fa3ded8fbbf9ac</code> 不变；
冻结 <code>prereg_v10.json</code> hash <code>dfe29ca653d5d60b</code> 不变；
v1–v16 工程文件与历史 JSON 保留留痕。
</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_v17.html"), "w",
              encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 17")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/3] comprehensive cross-cutting audit ...")
    d = collect_all()
    print("[2/3] plotting ...")
    figs = [("figure_v17_findings.png", "六项发现"),
            ("figure_v17_gates.png", "双门与档位口径"),
            ("figure_v17_contract.png", "数字契约与协议")]
    _fig_findings(d, os.path.join(outdir, figs[0][0]))
    _fig_gates(d, os.path.join(outdir, figs[1][0]))
    _fig_contract(d, os.path.join(outdir, figs[2][0]))
    print("[3/3] writing artifacts ...")

    def _default(o):
        import numpy as np
        if isinstance(o, np.generic):
            return o.item()
        raise TypeError(f"not serializable: {type(o).__name__}")

    for name, key in (("metrics_v17.json", None),
                      ("amendment_v17.json", "amendment"),
                      ("protocol_v17.json", "protocol")):
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
            json.dump(d if key is None else d[key], f,
                      ensure_ascii=False, indent=2, default=_default)
    _dashboard(outdir, figs)
    # v19 守卫：历史主入口可幂等重跑，但不得把根目录当前有效协议降级。
    _root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    _cur = (json.load(open(_root_proto, encoding="utf-8"))["version"]
            if os.path.exists(_root_proto) else "v0")
    if int(str(_cur).lstrip("v")[0:2]) >= 17:
        print(f"  [guard] 根目录协议已为 {_cur}，不回退同步 v17")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v17.json"), _root_proto)
    shutil.copyfile(os.path.join(outdir, "amendment_v17.json"),
                    os.path.join(ROOT, "A_RSI_全面审查与改进修订.json"))
    shutil.copyfile(os.path.join(outdir, "figure_v17_findings.png"),
                    os.path.join(ROOT, "A_RSI_第十七轮_证据卡.png"))
    shutil.copyfile(os.path.join(outdir, "figure_v17_gates.png"),
                    os.path.join(ROOT, "A_RSI_第十七轮_双门与档位.png"))
    shutil.copyfile(os.path.join(outdir, "figure_v17_contract.png"),
                    os.path.join(ROOT, "A_RSI_第十七轮_数字契约.png"))

    c, t, pf, inv = (d["contract"], d["tiers"], d["preflight"], d["invariant"])
    print("\n=== round 17 summary ===")
    print(f"  findings               : {len(FINDINGS)} (high="
          f"{sum(f['severity']=='high' for f in FINDINGS)}) ; "
          f"verified_ok={len(VERIFIED_OK)}")
    print(f"  digital contract       : {c['contract_size']} items, "
          f"{c['status']}, passed={len(c['passed'])}, failed={len(c['failed'])}")
    print(f"  F1 G_eq @ s=0.4635     : 191 ≤ 200 ; G3 阈值 0.314016 只属 superiority")
    print(f"  F2 tier mismatches     : {t['n_mismatch']} cells")
    print(f"  statistical invariant  : {inv['status']}, "
          f"diffs={len(inv['diffs'])}, p2_prereg_valid={inv['p2_prereg_still_valid']}")
    print(f"  preflight              : v16={pf['v16_config_status']} "
          f"{pf['v16_violations']}, v17={pf['v17_config_status']} "
          f"({len(pf['v17_passed'])}/18)")
    print(f"  protocol               : {d['protocol']['version']}, "
          f"merges={len(d['protocol']['consolidates'])}, "
          f"preflight={d['protocol']['preflight_check_count']}, "
          f"lint={d['protocol']['reporting_checklist_count']}")
    print(f"  prereg hash unchanged  : {d['protocol']['prereg_hash_unchanged']}")
    print(f"  outputs -> {outdir} (+ root protocol updated to v17)")

    ok = (c["status"] == "consistent" and len(c["failed"]) == 0
          and len(FINDINGS) == 6 and len(VERIFIED_OK) == 6
          and t["n_mismatch"] == 4
          and inv["status"] == "unchanged" and not inv["diffs"]
          and pf["v16_config_status"] == "noncompliant"
          and set(pf["v16_violations"]) == {"P17", "P18"}
          and pf["v17_config_status"] == "compliant"
          and len(pf["v17_passed"]) == 18
          and d["protocol"]["version"] == "v17"
          and d["protocol"]["preflight_check_count"] == 18
          and d["protocol"]["reporting_checklist_count"] == 22
          and d["protocol"]["prereg_hash_unchanged"] == PREREG_V10_HASH)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
