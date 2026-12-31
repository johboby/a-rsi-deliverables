"""A-RSI · P1 阶段主入口（第十一轮，零训练算力）

    python main_p1_v10.py

产出 `results/v10/p1/`：
  metrics_p1.json          全部结构化结果
  g1_amendment.json        G1 判据修订（不改冻结的 prereg_v10.json）
  reporting_checklist.md   Appendix B 可执行检查表
  figure_p1_streams.png    三流 / 定理下界 / λ 平面
  figure_p1_audit.png      审计管线
  figure_p1_gate.png       G1 判据修订与报告 lint
  dashboard_p1.html        单页离线看板

不改 v1–v10 的任何结果与冻结文件。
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

from audit_v10 import run_all_audit
from coupling_v4 import V4Config, budget_profile_for
from experiments_v4 import BASE_MACRO, DEFAULT_SEED, select_v4
from experiments_v8 import e27_three_stream, rollout_v8
from reporting_v10 import checklist_md, demo_pair, lint_report
from simulate import Learner
from streams_v10 import (EPSILON, build_g1_amendment, check_g1,
                         derive_streams, dimension_contract_scan,
                         from_v8_records, has_signal, nesting_theorem,
                         synthetic_counterexample)
from task_gen import FAMILIES, build_candidates

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v10", "p1")
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
PUR, BLU, GRN, RED, ORG, GRY = "#8e44ad", "#2980b9", "#27ae60", "#c0392b", "#e67e22", "#7f8c8d"


# ---------------------------------------------------------------------------
def build_windows(seed: int = DEFAULT_SEED, n_windows: int = 8) -> list[dict]:
    """复用 v8 的 rollout_v8 生成三分量奖励，交给**新校验器**独立分析。"""
    import random

    cfg = V4Config(collapse_rate=0.08)
    pool = select_v4(build_candidates(0, seed), "random", cfg, 0, seed)
    profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
    learner = Learner(seed, BASE_MACRO)
    windows: list[dict] = []
    for w in range(1, n_windows + 1):
        recs, fam_signal = [], {f: [] for f in FAMILIES}
        for t in pool:
            trng = random.Random(f"{seed}:{t.task_id}:{w}:v8")
            prof = profiles[t.task_id]
            p = min(0.97, learner.p_correct(t)
                    + (cfg.length_confound_bonus if prof.structurally_long else 0.0))
            e = learner.exposure.get(t.task_id, 0)
            if cfg.collapse_rate > 0 and not prof.structurally_long:
                p = min(0.997, p + cfg.collapse_rate * e)
            rec = rollout_v8(t, prof, p, cfg, trng)
            recs.append(rec)
            fam_signal[t.family].append(
                sum((x - sum(rec.full) / len(rec.full)) ** 2
                    for x in rec.full) / len(rec.full))
        for f in FAMILIES:
            if fam_signal[f]:
                learner.skill[f] += 0.012 * sum(fam_signal[f]) / len(fam_signal[f])
        for t in pool:
            learner.exposure[t.task_id] = learner.exposure.get(t.task_id, 0) + 1

        groups = from_v8_records(recs)
        st = derive_streams(groups)
        ct_kept = [g for g in groups if has_signal(g.ct)]
        st["acc"] = (sum(sum(g.r_c) / len(g.r_c) for g in ct_kept)
                     / len(ct_kept)) if ct_kept else 0.0
        st["window"] = w
        st.pop("classifications", None)      # 逐组明细不落盘，避免 json 膨胀
        windows.append(st)
    return windows


def align_with_v8(windows: list[dict]) -> dict:
    """新校验器与 v8 E27 的独立实现逐窗口对齐。"""
    e27 = e27_three_stream()
    ph = e27["phase"]
    return {
        "v8_full_n_kept": ph["full_resample"]["n_kept"],
        "p1_full_n_kept": [w["modes"]["full_resample"]["n_kept"] for w in windows],
        "v8_ct_n_kept": ph["ct_resample"]["n_kept"],
        "p1_ct_n_kept": [w["modes"]["ct_resample"]["n_kept"] for w in windows],
        "v8_corr_n_kept": ph["corr_only"]["n_kept"],
        "p1_corr_n_kept": [w["modes"]["corr_only"]["n_kept"] for w in windows],
        "full_matches": ph["full_resample"]["n_kept"]
        == [w["modes"]["full_resample"]["n_kept"] for w in windows],
        "ct_matches": ph["ct_resample"]["n_kept"]
        == [w["modes"]["ct_resample"]["n_kept"] for w in windows],
        "corr_matches": ph["corr_only"]["n_kept"]
        == [w["modes"]["corr_only"]["n_kept"] for w in windows],
        "v8_dominant_full": e27["p1_verdict_v4_full"],
        "v8_dominant_ct": e27["p1_verdict_q3_ct"],
    }


# ---------------------------------------------------------------------------
def _fig_streams(d: dict, path: str) -> None:
    w = d["p1_windows"]
    th = d["nesting_theorem"]
    ce = d["counterexample"]
    scan = d["dimension_scan"]
    fig = plt.figure(figsize=(14.6, 9.4))
    gs = fig.add_gridspec(2, 2, hspace=0.40, wspace=0.27)

    ax = fig.add_subplot(gs[0, :])
    xs = np.arange(1, len(w) + 1)
    kf = [x["modes"]["full_resample"]["n_kept"] for x in w]
    kc = [x["modes"]["ct_resample"]["n_kept"] for x in w]
    kr = [x["modes"]["corr_only"]["n_kept"] for x in w]
    ax.plot(xs, kf, "o-", color=GRY, lw=2, ms=5, label="full 方差筛组（含 format）")
    ax.plot(xs, kc, "s-", color=PUR, lw=2, ms=5, label="ct 方差筛组（Q.3，排除 format）")
    ax.plot(xs, kr, "^-", color=BLU, lw=2, ms=5, label="仅 correctness")
    ax.fill_between(xs, kc, kf, color=PUR, alpha=0.12,
                    label=f"仅格式有信号组（首窗口 {w[0]['format_extra_groups']} 个）")
    ax.fill_between(xs, kr, kc, color=ORG, alpha=0.10,
                    label="终止项救回的组")
    ax.set_xticks(xs); ax.set_xlabel("训练窗口")
    ax.set_ylabel("保留组数")
    ax.set_title("(a) 三流筛组严格嵌套：full ⊇ ct ⊇ corr（定理保证，不是抽样偶然）")
    ax.legend(fontsize=8.2, ncol=2); ax.grid(alpha=0.22)

    ax = fig.add_subplot(gs[1, 0])
    labels = ["ε (1e−9)", "var(ct) 下界", "var(full) 下界"]
    l1 = th["lemma1_corr_implies_ct"]["var_ct_lower_bound"]
    l2 = th["lemma2_ct_implies_full"]["var_full_lower_bound"]
    vals = [EPSILON, l1, l2]
    ax.bar(labels, vals, color=[RED, BLU, PUR], alpha=0.9)
    for i, v in enumerate(vals):
        ax.text(i, v * 1.5, f"{v:.4g}", ha="center", fontsize=9)
    ax.set_yscale("log"); ax.set_ylim(1e-10, 1)
    ax.set_ylabel("方差（对数轴）")
    ax.set_title("(b) 定理的两条显式下界，均远大于 ε")
    ax.grid(alpha=0.2, axis="y", which="both")
    ax.axhline(EPSILON, color=RED, ls="--", lw=1.2)

    ax = fig.add_subplot(gs[1, 1])
    fs, ss = scan["lambda_fmts"], scan["lambda_stops"]
    grid = np.zeros((len(ss), len(fs)))
    for c in scan["cells"]:
        grid[ss.index(c["lambda_stop"]), fs.index(c["lambda_fmt"])] = (
            1.0 if c["holds"] else 0.0)
    im = ax.imshow(grid, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(len(fs))); ax.set_xticklabels([str(x) for x in fs], fontsize=8)
    ax.set_yticks(range(len(ss))); ax.set_yticklabels([str(x) for x in ss], fontsize=8)
    ax.set_xlabel("λ_fmt"); ax.set_ylabel("λ_stop")
    for c in scan["cells"]:
        i, j = ss.index(c["lambda_stop"]), fs.index(c["lambda_fmt"])
        if (c["lambda_fmt"], c["lambda_stop"]) == (0.1, 0.3):
            ax.text(j, i, "论文\n默认", ha="center", va="center",
                    fontsize=7.6, color="#111", fontweight="bold")
        else:
            ax.text(j, i, "OK" if c["holds"] else "X", ha="center",
                    va="center", fontsize=7.6)
    ax.set_title("(c) λ 平面：嵌套定理成立区（绿）/ 失效区（红）")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04,
                 ticks=[0, 1]).set_ticklabels(["失效", "成立"])
    fig.suptitle("P1 / R3 · 三流日志校验器：把 v8 的经验判据升级为带边界条件的定理",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_audit(d: dict, path: str) -> None:
    a = d["audit"]
    sc, di, lr = (a["specified_checks"], a["defect_injection"],
                  a["logged_response_replay"])
    fig = plt.figure(figsize=(14.6, 8.6))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.28)

    ax = fig.add_subplot(gs[0, 0])
    passed, failed = sc["production_pass"], sc["production_failures"]
    ax.bar(["生产 checker 通过", "生产 checker 失败"], [passed, failed],
           color=[GRN, RED], alpha=0.9, width=0.55)
    ax.text(0, passed + 300, f"{passed:,}", ha="center", fontsize=10)
    ax.text(1, failed + 300, f"{failed}", ha="center", fontsize=10, color=RED)
    ax.set_ylim(0, 17500); ax.set_ylabel("指定检查数")
    ax.set_title(f"(a) {sc['n_specified']:,} 个指定检查：恰好 {failed} 次失败\n"
                 "= 110 选择题 × 2 变体（gold 前缀歧义 / 尾随无关文字）")
    ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[0, 1])
    names = list(di["classes"])
    inj = [di["injected"][k] for k in names]
    det = [di["detected"][k] for k in names]
    xx = np.arange(len(names)); bw = 0.34
    ax.bar(xx - bw / 2, inj, bw, color=GRY, alpha=0.9, label="注入")
    ax.bar(xx + bw / 2, det, bw, color=GRN, alpha=0.9, label="检出")
    ax.set_xticks(xx)
    ax.set_xticklabels([n.replace("_", "\n") for n in names], fontsize=8)
    ax.set_ylabel("题数"); ax.legend(fontsize=8.4)
    ax.set_title("(b) 4 类缺陷注入：全部检出（1000 题从可见量独立重算零不一致）")
    ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, 0])
    ax.bar(["候选 checker", "生产 checker"],
           [sc["candidate_pass"], sc["production_pass"]],
           color=[PUR, ORG], alpha=0.9, width=0.5)
    ax.text(0, sc["candidate_pass"] + 300,
            f"{sc['candidate_pass']:,}/16,000", ha="center", fontsize=9.5)
    ax.set_ylim(0, 17500); ax.set_ylabel("与期望一致的检查数")
    ax.set_title("(c) 要求完整 terminal option 的候选 checker 全通过\n"
                 "论文：未代入报告的训练运行")
    ax.grid(alpha=0.2, axis="y")

    ax = fig.add_subplot(gs[1, 1]); ax.axis("off")
    ax.text(0.02, 0.98,
            "Appendix F/G / §7.1 一手数字对齐\n\n"
            f"  1,000 题独立重算不一致     : {a['independent_recompute']['n_mismatch']}\n"
            f"  16,000 指定检查             : {sc['n_specified']:,}\n"
            f"  生产 checker 失败           : {sc['production_failures']} "
            f"(论文 {sc['paper_alignment']['paper_production_failure'][0]})\n"
            f"  候选 checker 通过           : {sc['candidate_pass']:,}/16,000\n"
            f"  logged responses            : {lr['n_logged_responses']:,} / "
            f"{lr['n_windows']} 窗口\n"
            f"  其中 choice responses       : {lr['n_choice_responses']:,}\n"
            f"  候选改动的分数              : {lr['candidate_changed_scores']}\n\n"
            "**结构对齐，不是逐题复刻**\n\n"
            "论文自承：\n"
            "'These results expose a parser vulnerability\n"
            " without establishing widespread exploitation\n"
            " by the trained model.'\n\n"
            "220 次失败不能扩大解释成\n『模型普遍 reward hacking』。",
            transform=ax.transAxes, va="top", fontsize=9.2, linespacing=1.42,
            family="monospace",
            bbox=dict(boxstyle="round", fc="#eef5fb", ec=BLU))
    fig.suptitle("P1 / R7 · 审计管线（可接 CI）：独立重算、缺陷注入与两个 checker 对照",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def _fig_gate(d: dict, path: str) -> None:
    g1 = d["g1"]
    ce = d["counterexample"]
    lint = d["reporting"]
    fig = plt.figure(figsize=(14.6, 8.8))
    gs = fig.add_gridspec(1, 2, wspace=0.26)

    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    checks = g1["checks"]
    ax.text(0.02, 0.98,
            "G1 判据修订（冻结的 prereg_v10 不改）\n\n"
            "旧判据（prereg_v10 gates[G1]）：\n"
            "  · ct 口径 acc_only = 0\n"
            "  · U_corr ≤ U_ct ≤ U_full\n"
            "  → 经验观察，缺量纲前提\n\n"
            "新判据（amendment v11）：\n"
            f"  C0  Eq.(6) 量纲 1−λ_fmt−λ_stop>0   {'PASS' if checks['C0_dimension_contract']['pass'] else 'FAIL'}\n"
            f"  C1  逐窗口嵌套 + 方差恒等式残差   {'PASS' if checks['C1_nesting_per_window']['pass'] else 'FAIL'}\n"
            f"  C2  保留集单调 full≥ct≥corr       {'PASS' if checks['C2_kept_sets_monotone']['pass'] else 'FAIL'}\n"
            f"  C3  ct 口径 Eq.(4) U 主导          {'PASS' if checks['C3_ct_eq4_U_dominant']['pass'] else 'FAIL'}\n\n"
            f"结果：{'Go' if g1['go'] else 'No-Go'}"
            f"（v8 原型层，非真实栈）\n\n"
            "反例（λ_fmt=1.0，越界）：\n"
            f"  ct   = {ce['reward_vectors']['ct']}\n"
            f"  full = {ce['reward_vectors']['full']}  ← 恒定\n"
            f"  var(full)={ce['classification']['var_full']}\n"
            "  → full 筛组会剔除真信号组，\n"
            "    单调性反向失效。\n\n"
            "**新结构联系**：Eq.(6) 不只保证\n"
            "『答对排在答错前面』，还顺带\n保证三流筛组集合的嵌套性。",
            transform=ax.transAxes, va="top", fontsize=9.2, linespacing=1.40,
            family="monospace",
            bbox=dict(boxstyle="round", fc="#f4eefb", ec=PUR))
    ax.set_title("(a) G1 验收判据修订", fontsize=11.4, pad=10)

    ax = fig.add_subplot(gs[0, 1]); ax.axis("off")
    bad, good = lint["bad_lint"], lint["good_lint"]
    ax.text(0.02, 0.98,
            "Appendix B 报告规范 lint（可执行检查表）\n\n"
            f"  检查项共 {good['n_requirements']} 条\n\n"
            "坏报告（草稿）：\n"
            f"  等级              : {bad['grade']}\n"
            f"  硬性缺失          : {bad['n_violations']}\n"
            f"  口径告警          : {bad['n_warnings']}\n"
            "  被拦住的坑：\n"
            "   · Table 7 / Table 11 混用\n"
            "   · 只报 1 档预算增益\n"
            "   · base 与增益档位不对齐\n"
            "   · 漏报其它臂的截断率\n"
            "   · 单次运行宣称显著\n\n"
            "规范稿：\n"
            f"  等级              : {good['grade']}\n"
            f"  硬性缺失          : {good['n_violations']}\n"
            f"  口径告警          : {good['n_warnings']}\n\n"
            "强制区分：\n"
            "  Table 7  61.05 / St 57.77\n"
            "  Table 11 58.16 / base 54.08\n"
            "  **两者不得相减**\n\n"
            "等级：compliant / warn /\n       noncompliant",
            transform=ax.transAxes, va="top", fontsize=9.2, linespacing=1.40,
            family="monospace",
            bbox=dict(boxstyle="round", fc="#eaf5ea", ec=GRN))
    ax.set_title("(b) 报告规范检查表", fontsize=11.4, pad=10)
    fig.suptitle("P1 · 决策门判据修订与报告规范：两项前轮被当作「经验」的东西有了边界条件",
                 fontsize=12.8, y=0.985)
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


# ---------------------------------------------------------------------------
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
<title>A-RSI · P1 三流校验 / 报告规范 / 审计管线</title><style>
body{{font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;margin:0;background:#f6f7f9;color:#222}}
header{{background:#1f2d3d;color:#fff;padding:20px 30px}}
header h1{{margin:0 0 5px;font-size:21px}} header p{{margin:0;opacity:.82;font-size:13px}}
.wrap{{max-width:1260px;margin:22px auto;padding:0 20px}}
.tabs{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}}
.tab{{padding:8px 14px;border:1px solid #d0d5dd;background:#fff;border-radius:6px;cursor:pointer;font-size:13px}}
.tab.active{{background:#8e44ad;color:#fff;border-color:#8e44ad}}
.pane{{display:none;background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:14px;text-align:center}}
.pane.active{{display:block}} .pane img{{max-width:100%}}
.hl{{background:#eaf5ea;border-left:4px solid #27ae60;padding:12px 16px;font-size:13px;line-height:1.75}}
.note{{background:#fff8e6;border-left:4px solid #e0a800;padding:12px 16px;font-size:13px;line-height:1.75;margin-top:14px}}
code{{background:#eef0f3;padding:1px 5px;border-radius:3px}}
</style></head><body>
<header><h1>A-RSI · P1 阶段（零训练算力）</h1>
<p>三流日志校验器 · 嵌套定理与越界反例 · Appendix B 报告 lint · Appendix F/G 审计管线</p></header>
<div class="wrap"><div class="hl">
<b>本轮改进：</b>① v8 的 <code>U_corr ≤ U_ct ≤ U_full</code> 从经验判据升级为<b>定理</b>：
在 Eq.(6) 量纲 <code>1−λ_fmt−λ_stop&gt;0</code> 下，三流筛组集合严格嵌套，v8 的 95 个
「仅格式组」与 acc→U 翻转由奖励结构保证，不是抽样偶然。<b>Eq.(6) 原来只用来保证正确性排序，
这里发现它顺带保证嵌套性</b>。② 构造 λ_fmt=1.0 的越界反例证明条件不可省，据此把 G1 验收
从 2 条改成 C0–C3 四条；冻结的 <code>prereg_v10.json</code> 不改，修订走独立 amendment。
③ 审计管线 1000 题从可见量独立重算零不一致、4 类缺陷全检出、16,000 指定检查里生产 checker
恰好 220 次失败、候选 16,000/16,000 全过。④ 报告 lint 能拦住 Table 7 / Table 11 混用等 5 类坑。
</div><div class="tabs">{tabs}</div>{panes}
<div class="note"><b>限定：</b>定理与反例是解析结论，审计是机制级结构对齐（数字按论文一手设定构造），
均不是真实训练日志重放；G1 结果仅 v8 原型层，真实栈仍待验；Q.3 四种子是 plateau check，
不是主训练臂终点方差；220 次失败不能扩大解释成模型普遍 reward hacking。</div></div>
<script>function show(i){{document.querySelectorAll('.pane').forEach((p,j)=>p.classList.toggle('active',i===j));
document.querySelectorAll('.tab').forEach((t,j)=>t.classList.toggle('active',i===j));}}</script>
</body></html>"""
    with open(os.path.join(outdir, "dashboard_p1.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI P1 stage")
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/4] R3  three-stream validator / theorem / counterexample ...")
    windows = build_windows(args.seed)
    align = align_with_v8(windows)
    th = nesting_theorem()
    ce = synthetic_counterexample()
    scan = dimension_contract_scan()
    g1 = check_g1(windows)
    amendment = build_g1_amendment(g1)

    print("[2/4] R5  reporting lint / R7  audit pipeline ...")
    rep = {"demo": demo_pair(), "checklist": checklist_md()}
    audit = run_all_audit()

    d = {
        "config": {"seed": args.seed, "n_windows": len(windows),
                   "epsilon": EPSILON, "lambda_fmt": 0.1, "lambda_stop": 0.3,
                   "generated_at": datetime.datetime.now(
                       datetime.timezone(datetime.timedelta(hours=8))
                   ).strftime("%Y-%m-%d %H:%M:%S %Z")},
        "p1_windows": windows,
        "alignment_with_v8": align,
        "nesting_theorem": th,
        "counterexample": ce,
        "dimension_scan": scan,
        "g1": g1,
        "reporting": {"bad_lint": rep["demo"]["bad_lint"],
                      "good_lint": rep["demo"]["good_lint"],
                      "demonstrates": rep["demo"]["demonstrates"]},
        "audit": audit,
    }

    print("[3/4] plotting ...")
    figs = [("figure_p1_streams.png", "三流 / 定理 / λ 平面"),
            ("figure_p1_audit.png", "审计管线"),
            ("figure_p1_gate.png", "G1 修订与报告 lint")]
    _fig_streams(d, os.path.join(outdir, figs[0][0]))
    _fig_audit(d, os.path.join(outdir, figs[1][0]))
    _fig_gate(d, os.path.join(outdir, figs[2][0]))

    print("[4/4] writing artifacts ...")
    with open(os.path.join(outdir, "metrics_p1.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "g1_amendment.json"), "w", encoding="utf-8") as f:
        json.dump(amendment, f, ensure_ascii=False, indent=2)
    with open(os.path.join(outdir, "reporting_checklist.md"), "w",
              encoding="utf-8") as f:
        f.write(rep["checklist"])
    _dashboard(outdir, figs)

    print("\n=== P1 summary ===")
    print(f"  align with v8 E27        : full={align['full_matches']} "
          f"ct={align['ct_matches']} corr={align['corr_matches']}")
    print(f"  nesting theorem holds    : {th['holds']} "
          f"(var_ct ≥ {th['lemma1_corr_implies_ct']['var_ct_lower_bound']}, "
          f"var_full ≥ {th['lemma2_ct_implies_full']['var_full_lower_bound']})")
    print(f"  counterexample full var  : "
          f"{ce['classification']['var_full']} "
          f"(ct var = {ce['classification']['var_ct']})")
    print(f"  lambda scan              : {scan['n_holds']}/{scan['n_total']} hold")
    print(f"  G1 amended               : {g1['go']} "
          f"({sum(v['pass'] for v in g1['checks'].values())}/4 checks)")
    print(f"  audit 1000 recompute     : "
          f"{audit['independent_recompute']['n_mismatch']} mismatches")
    print(f"  audit specified checks   : "
          f"{audit['specified_checks']['production_failures']} prod failures / "
          f"{audit['specified_checks']['candidate_pass']:,} candidate pass")
    print(f"  reporting lint           : bad={rep['demo']['bad_lint']['grade']} "
          f"good={rep['demo']['good_lint']['grade']}")
    print(f"  outputs -> {outdir}")

    ok = (all(align[k] for k in ("full_matches", "ct_matches", "corr_matches"))
          and th["holds"] and ce["classification"]["var_full"] == 0.0
          and ce["classification"]["var_ct"] > 0
          and g1["go"] and g1["frozen_prereg_unchanged"] is True
          and amendment["prereg_hash_unchanged"] == "dfe29ca653d5d60b"
          and audit["independent_recompute"]["n_mismatch"] == 0
          and audit["defect_injection"]["all_detected"]
          and audit["specified_checks"]["production_failures"] == 220
          and audit["specified_checks"]["candidate_failures"] == 0
          and rep["demo"]["bad_lint"]["grade"] == "noncompliant"
          and rep["demo"]["good_lint"]["grade"] == "compliant")
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
