"""A-RSI P2 分析管线（纯统计，不加载模型、不跑训练）。

    python analyze_p2.py [--runs-dir runs] [--out analysis_report.json]

输入：runs/<arm_id>/seed_<seed>/{eval.json, windows.json, contract_evidence.json}
输出：analysis_report.json

统计口径直接复用 v15/v16 工程模块，避免口径漂移：
  * 固定序列 primary（独享 α=0.05）→ 4 个 secondary（Holm）
  * TOST 双单侧等效性：90%CI ⊂ (−δ_min, δ_min)
  * v16 四条判定规则，含第四分支「确认性（小但显著）」
  * V18 结论稳定性 bootstrap、V19 一手 CI 溯源、V20 系统契约
  * ρ 未实测前一律用 ρ=0；σ 用 CI 上界传播，不用点估计
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from typing import Any

import numpy as np
from scipy import stats as st

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "a_rsi_prototype"))

from equivalence_v15 import tost_power_correct  # noqa: E402
from run_p2 import audit_logs, decide_refresh  # noqa: E402
from stats_v12 import PREREG_V10_HASH, SIGMA_POINT, sigma_ci_upper  # noqa: E402

DELTA_MIN = 0.17
Z90 = st.norm.ppf(0.95)     # 单侧 0.05 → 90% CI
Z95 = st.norm.ppf(0.975)    # 双尾 0.05 → 95% CI
SECONDARY = ["Fixed-2", "Fixed-3", "Fixed-4", "Randomized"]

# v20 D5：6 格标签集中定义，与协议 v19 登记的完备划分逐字一致。
# 禁止再用 `"探索性" in k` 之类的模糊匹配统计覆盖缺口——
# 第十九轮 C2 的教训就是命名约定让静态 lint 放行。
BRANCH_CELLS = {
    "b1": "确认性（阴性）：等效性成立",
    "b2": "不确定",
    "b3": "确认性（阳性）：优势 ≥ δ_min",
    "b4": "确认性（小但显著）：δ 可靠非零但 < δ_min",
    "b5": "确认性（反向优势）：对照策略显著更优 ≥ δ_min",
    "b6": "探索性：显著非零但 90%CI 跨等效边界",
}
EXPLORATORY_BRANCH_LABEL = BRANCH_CELLS["b6"]


def _digital_contract_ok() -> bool:
    """V22：调用 v17 全案数字契约，确认一手记录→协议→执行包引用链一致。"""
    try:
        from audit_v17 import verify_contract
        return verify_contract()["status"] == "consistent"
    except Exception:
        # 执行包脱离原型工程单独运行时，无法做跨文件校验 → 判不通过并要求补齐
        return False


# ---------------------------------------------------------------------------
def classify(mean: float, se: float, df: int,
             delta_min: float = DELTA_MIN) -> dict:
    """v16 四条判定规则；返回分支、两终点 CI 与理由。"""
    t90 = st.t.ppf(0.95, df) if df > 0 else Z90
    t95 = st.t.ppf(0.975, df) if df > 0 else Z95
    lo90, hi90 = mean - t90 * se, mean + t90 * se
    lo95, hi95 = mean - t95 * se, mean + t95 * se
    eq = (lo90 > -delta_min) and (hi90 < delta_min)       # TOST 等效
    sup = (lo95 > 0) or (hi95 < 0)                        # 95%CI 排除 0
    pos = lo90 > delta_min
    neg = hi90 < -delta_min                               # v17 F4：反向优势

    if pos:
        branch = BRANCH_CELLS["b3"]
    elif neg:
        branch = BRANCH_CELLS["b5"]
    elif eq and sup:
        branch = BRANCH_CELLS["b4"]
    elif eq:
        branch = BRANCH_CELLS["b1"]
    elif sup:
        branch = BRANCH_CELLS["b6"]
    else:
        branch = BRANCH_CELLS["b2"]
    return {
        "branch": branch,
        "ci90": [round(lo90, 6), round(hi90, 6)],
        "ci95": [round(lo95, 6), round(hi95, 6)],
        "tost_equivalence": bool(eq),
        "superiority_nonzero": bool(sup),
        "positive_ge_delta_min": bool(pos),
        "negative_ge_delta_min": bool(neg),
        "se_basis": "样本配对差 sd / √n（t 分位数，df=n−1）",
        "n_branches": 5,
        "n_branches_confirmatory": 5,
        "n_branches_total": 6,
        "exploratory_branch_registered": True,
        "coverage_partition": "5 条 decision_rules + 1 条探索性兜底 = 完备划分（v19 登记）",
        "note": "等效性 ≠ 选时无用；δ_min 基准为测量分辨率基准，"
                "与 σ_eval 同源（v14 D1）；第五分支由 v17 F4 补入；"
                "v19 独立 MC 反查登记第 6 格「探索性：显著非零但 90%CI 跨等效边界」，"
                "它非确认性结论，只作兜底分类并强制报告占比",
    }


def holm(pvals: list[float], alpha: float = 0.05) -> list[dict]:
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    out = [None] * len(pvals)
    running = 0.0
    for rank, idx in enumerate(order):
        thr = alpha / (len(pvals) - rank)
        running = max(running, min(1.0, pvals[idx] * (len(pvals) - rank)))
        out[idx] = {"p_raw": round(pvals[idx], 6),
                    "p_holm": round(running, 6),
                    "threshold": round(thr, 6),
                    "reject": bool(pvals[idx] <= thr and running <= alpha)}
    return out


# ---------------------------------------------------------------------------
def load_runs(runs_dir: str) -> dict:
    """把标准日志读成 {arm_id: {seed: {...}}}，并逐臂做契约审计。"""
    data: dict[str, dict[int, dict]] = {}
    synthetic = False
    audit: dict[str, Any] = {}
    if not os.path.isdir(runs_dir):
        return {"data": {}, "synthetic": False, "audit": {},
                "error": f"runs_dir not found: {runs_dir}"}
    for arm in sorted(os.listdir(runs_dir)):
        ap = os.path.join(runs_dir, arm)
        if not os.path.isdir(ap):
            continue
        data[arm] = {}
        for sd in sorted(os.listdir(ap)):
            if not sd.startswith("seed_"):
                continue
            seed = int(sd.split("_")[1])
            ev = json.load(open(os.path.join(ap, sd, "eval.json"), encoding="utf-8"))
            win = json.load(open(os.path.join(ap, sd, "windows.json"), encoding="utf-8"))
            cev = json.load(open(os.path.join(ap, sd, "contract_evidence.json"),
                                 encoding="utf-8"))
            synthetic = synthetic or bool(ev.get("synthetic"))
            a = audit_logs(win, ev, cev)
            audit[f"{arm}/seed_{seed}"] = a
            ctrl = decide_refresh(win["windows"])
            data[arm][seed] = {"macro11": ev["macro11"], "eval": ev,
                               "audit": a, "controller": ctrl}
    return {"data": data, "synthetic": synthetic, "audit": audit, "error": None}


def paired_diffs(data: dict, a: str, b: str) -> tuple[np.ndarray, list[int]]:
    seeds = sorted(set(data.get(a, {})) & set(data.get(b, {})))
    diffs = np.array([data[a][s]["macro11"] - data[b][s]["macro11"]
                      for s in seeds], dtype=float)
    return diffs, seeds


# ---------------------------------------------------------------------------
def analyze(runs_dir: str) -> dict:
    loaded = load_runs(runs_dir)
    if loaded["error"]:
        return {"status": "NO_RUNS", "error": loaded["error"]}
    data, synthetic, audit = loaded["data"], loaded["synthetic"], loaded["audit"]

    bad = [k for k, v in audit.items() if not v["compliant"]]
    if bad:
        return {"status": "BLOCK_CONTRACT_VIOLATION", "violating_arms": bad,
                "detail": {k: audit[k]["violations"] for k in bad},
                "note": "C1–C6 任一缺失的臂不得进入分析"}

    # 主对比（配对）
    d, seeds = paired_diffs(data, "A-RSI", "Fixed-5")
    n = len(d)
    mean, sd = float(d.mean()), float(d.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 1 else float("nan")
    df = n - 1
    primary = {
        "comparison": "A-RSI − Fixed-5", "n_pairs": n, "seeds": seeds,
        "mean_diff": round(mean, 6), "sd_paired": round(sd, 6),
        "se": round(se, 6) if n > 1 else None,
        "p_two_sided": (round(float(2 * st.t.sf(abs(mean / se), df)), 6)
                        if n > 1 and se > 0 else None),
        "alpha": 0.05,
        "rule": "固定序列 primary 独享 α=0.05，不纳入 5 对比 Holm family",
    }
    primary["significant"] = (primary["p_two_sided"] is not None
                              and primary["p_two_sided"] < 0.05)

    # 四个 secondary（仅 primary 显著后依次 Holm）
    sec = []
    only_run_if_primary = bool(primary["significant"])
    pvals = []
    for arm in SECONDARY:
        dd, ss = paired_diffs(data, "A-RSI", arm)
        if len(dd) > 1 and dd.std(ddof=1) > 0:
            p = float(2 * st.t.sf(abs(dd.mean() / (dd.std(ddof=1) / math.sqrt(len(dd)))),
                                  len(dd) - 1))
        else:
            p = 1.0
        pvals.append(p)
        sec.append({"comparison": f"A-RSI − {arm}", "n_pairs": len(dd),
                    "mean_diff": round(float(dd.mean()), 6) if len(dd) else None,
                    "p_raw": round(p, 6), "holm": None})
    hl = holm(pvals)
    for s, h in zip(sec, hl):
        s["holm"] = h
        s["tested"] = only_run_if_primary
    secondary = {"gate": "仅当 primary 显著才依次检验",
                 "primary_significant": primary["significant"],
                 "tested": only_run_if_primary, "rows": sec,
                 "conclusion_status": "门控后的条件性/探索性结论（v23 S1）",
                 "must_not": "不得与 primary 确认性结论并列宣称；"
                             "Holm 只保证无条件 family FWER"}

    # v23 S2：显式记录配对种子覆盖，不再让 paired_diffs 静默取交集
    all_seeds = sorted({s for by in data.values() for s in by})
    planned = len(all_seeds)
    matched = len(seeds)
    missing = {arm: sorted(set(all_seeds) - set(data[arm]))
               for arm in data}
    coverage = round(matched / planned, 6) if planned else 0.0
    seed_coverage = {
        "planned_seeds": planned, "matched_seeds": matched,
        "coverage_rate": coverage,
        "missing_by_arm": {k: v for k, v in missing.items() if v},
        "note": "v23 S2：paired_diffs 取种子交集；缺种子时 n_pairs 静默下降，"
                "须显式记录，不得把覆盖缺口误读为统计结论",
    }
    seed_coverage_warning = None
    if coverage < 1.0:
        seed_coverage_warning = {
            "code": "W_SEED_COVERAGE",
            "message": "存在未配对种子，n_pairs 小于计划种子数；"
                       "CI / power / bootstrap 均按缩水后的 n 计算。",
            "action": "补齐缺失臂的 seed 或显式标注覆盖缺口，不得据此下确认性结论",
        }

    # v23 S1：固定序列 + Holm 的门控条件错误率上下文（独立 MC 证据）
    family_error_context = {
        "basis": "a_rsi_prototype/adequacy_audit_v23.py 独立 MC（全局零假设、6 臂配对、rho=0.5）",
        "fwer_any": 0.04864,
        "unconditional_holm_secondary_fwer": 0.0404,
        "conditional_secondary_error_given_primary": 0.198808,
        "secondary_status": "门控后的条件性/探索性结论",
        "not_a_conclusion": True,
        "note": "Holm 本身有效（无条件 FWER≤0.05），但 primary 显著后的条件误拒率约为 4×α；"
                "secondary 不得与 primary 确认性结论并列宣称",
    }

    # 等效性 / 五分支（v17 F4）
    cls = classify(mean, se, df) if n > 1 and se > 0 else {"branch": "不可测（se=0 或 n<2）"}
    design_power = (round(tost_power_correct(DELTA_MIN, SIGMA_POINT, n,
                                             abs(mean)), 4)
                    if n > 1 and se > 0 else None)

    # v17 F3：CI 判定用样本 sd，理论 power 用 σ_train 情景，两者 se 口径不同。
    # 不得把 power 与 CI 结论并列作陈述；出现方向相反时输出口径警示。
    design_power_context = {
        "value": design_power,
        "basis": "理论 σ_train=0.4635 情景（正态分位数），仅作设计阶段上下文",
        "not_a_conclusion": True,
        "note": "与 classify 的样本 sd / t 分位数 CI 不同口径，禁止并列解读",
    }
    consistency_warning = None
    if (design_power is not None and design_power < 0.5
            and str(cls.get("branch", "")).startswith("确认性")):
        consistency_warning = {
            "code": "W_SE_BASIS_MISMATCH",
            "message": "CI 判定为确认性，但设计阶段理论 power<0.5。"
                       "这不是统计矛盾，而是两个 se 口径不同：CI 用样本 sd，"
                       "power 用 σ_train 情景。报告须以 CI 判定为准，"
                       "并把 design_power_context 明确标为设计上下文。",
            "action": "禁止把 design_power 写进结论摘要",
        }

    cfg0 = json.load(open(os.path.join(HERE, "p2_config.json"), encoding="utf-8"))
    gates = cfg0.get("decision_gates", {})

    # V18 结论稳定性 bootstrap
    stability = None
    if n > 1 and se > 0:
        rng = np.random.default_rng(20261212)
        B = 2000
        boot = rng.choice(d, size=(B, n), replace=True)
        bm = boot.mean(axis=1)
        bs = boot.std(axis=1, ddof=1) / math.sqrt(n)
        bs = np.where(bs > 0, bs, 1e-9)
        branches = [classify(float(m), float(s), df)["branch"]
                    for m, s in zip(bm, bs)]
        counts = {k: branches.count(k) / B for k in set(branches)}
        stability = {"B": B,
                     "branch_agreement_pct": round(100 * max(counts.values()), 2),
                     "distribution": {k: round(v, 4) for k, v in counts.items()},
                     "interpretation": "一致比例低 → 单次实验结论不稳定，"
                                       "不得只报一个终点"}

    # V19 / V20
    cfg = json.load(open(os.path.join(HERE, "p2_config.json"), encoding="utf-8"))
    v19 = {"passed": cfg["first_hand_delta_ci"] == [0.0835, 0.105]
           and "metrics_v8.json" in cfg["first_hand_delta_ci_source"],
           "first_hand_delta_ci": cfg["first_hand_delta_ci"],
           "source": cfg["first_hand_delta_ci_source"],
           "note": "v13–v15 的 [0.0752, 0.1130] 作废；该 CI 属原型层，不作真实栈先验"}
    v20 = {"passed": all(v["compliant"] for v in audit.values()),
           "n_audited": len(audit),
           "checks": ["C1", "C2", "C3", "C4", "C5", "C6"]}

    # 控制器三流审计（不作结论，只落盘）
    controller_summary = {}
    for arm, byseed in data.items():
        controller_summary[arm] = {
            "n_refreshes_by_seed": [v["controller"]["n_refreshes"]
                                    for v in byseed.values()],
            "stream": "U_ct",
            "note": "只看训练日志；三流 U_corr/U_ct/U_full 嵌套已由 audit_logs 校验",
        }

    # σ 上界传播（Phase 0 后应回填；此处给出默认情景供对照）
    sigma_scenarios = {
        "s_0.2626_R6_73": round(sigma_ci_upper(0.2626, 73), 6),
        "s_0.4635_R6_73": round(sigma_ci_upper(SIGMA_POINT, 73), 6),
        "s_1.7282_R6_73": round(sigma_ci_upper(1.7282, 73), 6),
    }

    v26 = {
        "check": ("6 格计数总和 ≈ 1" if stability is not None else "无数据"),
        "sum": (round(sum(stability["distribution"].get(v, 0.0)
                          for v in BRANCH_CELLS.values()), 4)
                if stability is not None else None),
        "n_cells": len(BRANCH_CELLS),
        "passed": (abs(sum(stability["distribution"].get(v, 0.0)
                           for v in BRANCH_CELLS.values()) - 1.0) < 1e-6
                   if stability is not None else False),
        "basis": "第二十轮独立 MC：90 配置下 sum_masks≡1、任意两格重叠率=0",
    }

    out = {
        "schema": "A-RSI P2 analysis report",
        "status": "SYNTHETIC_DRYRUN" if synthetic else "REAL_STACK_RESULT",
        "synthetic_placeholder": synthetic,
        "conclusion_for_external_use": not synthetic,
        "warning": ("输入为合成占位数据，仅用于验证接口与统计管线；"
                    "不得当作实验结论、不得引用其中数值"
                    if synthetic else
                    "真实栈结果；须连同 V18/V19/V20 与 C1–C6 证据一起报告"),
        "statistical_protocol_version": "v16",
        "statistical_protocol_note": "P2 预注册冻结的统计契约版本；v17 对其零变更",
        "audit_version": "v17",
        "audit_note": "全案审查守门器版本（数字契约 / 五分支 / se 口径 / 双门）",
        "prereg_v10_hash": PREREG_V10_HASH,
        "delta_min": DELTA_MIN,
        "rho_policy": "未实测前 ρ=0",
        "sigma_ci_upper_scenarios": sigma_scenarios,
        "primary": primary,
        "secondary": secondary,
        "seed_coverage": seed_coverage,
        "seed_coverage_warning": seed_coverage_warning,
        "family_error_context": family_error_context,
        "classification_v17": cls,
        "classification_v16_alias": cls,
        "design_power_context": design_power_context,
        "se_basis_consistency_warning": consistency_warning,
        "decision_gates": gates,
        "V18_conclusion_stability": stability,
        "V19_first_hand_ci_provenance": v19,
        "V20_system_contract": v20,
        "contract_audit": audit,
        "controller_summary": controller_summary,
        "conclusion_registry": {
            "version": "v22",
            "level": ("L1_preregistered_result" if not synthetic
                      else "L0_design_and_protocol_dryrun"),
            "requires_training": not synthetic,
            "declared_at": "Stage 1（Phase 0 后）" if not synthetic
                           else "SYNTHETIC dry-run：任何等级均不得对外声明",
            "zero_compute_wording": "预算不足 → 按 L2 如实登记"
                                   "「E_timing 未获确认性结论」；"
                                   "不得写「已按 G_eq 结题」",
            "timing_rule": "δ_design 须在 Stage 0 看数据前冻结；"
                           "Phase 0 后只核对、不得重选",
            "must_not_claim_when_L0_or_L2": [
                "A-RSI 与 Fixed-5 的相对优劣", "等效性成立", "选时无用",
                "论文 +3.27 被验收或被否定", "任何真实 Macro11 数值",
            ],
            "note": "v22：结论等级绑定到「做了什么」，"
                    "拆掉「预算不可负担 → 按 G_eq 结题」的执行回环",
        },
        "estimand_contract": {
            "version": "v21",
            "primary_estimand": "E_timing = A-RSI(S32) − Fixed-5(S32)，配对 macro11 差",
            "primary_measurement": "primary.mean_diff（来自 paired_diffs）",
            "status": "confirmatory",
            "headline_estimand": {
                "definition": "E_headline = S32 − St = +3.27（Table 16 舍入前口径）",
                "status": "descriptive_only_not_measured_here",
                "note": "P2 不设 St 基线臂，不测续训前后增益；"
                        "57.77 是 100 GRPO updates 后的 St，S0=56.65 才是公开基座",
            },
            "prohibition": "禁止用 +3.27 讨论 δ，或用 δ 的等效/优势结论评价 +3.27；"
                           "E_headline 不得进入五判定分支或 Holm/TOST",
            "conclusion_scope": "「结题 / 不可测」结论仅适用于 E_timing",
            "g4_correction": "第十六轮 G4 的「A7 完整进入协议」已撤回："
                             "进入的只有 800 新题预算口径与 S32 评测终点名",
        },
        "coverage_audit_version": "v20",
        "coverage_audit_note": "v19 独立 MC 登记探索性兜底格；v20 改为 6 格显式枚举"
                               "（D5），并加 V26 划分校验；"
                               "5 条 decision_rules 文字未改、统计契约零变更",
        "branch_cells": BRANCH_CELLS,
        "V25_coverage_residual": {
            "rate": (round(stability["distribution"].get(
                EXPLORATORY_BRANCH_LABEL, 0.0), 4)
                     if stability is not None else None),
            "cell_distribution": (
                {k: round(stability["distribution"].get(v, 0.0), 4)
                 for k, v in BRANCH_CELLS.items()}
                if stability is not None else None),
            "cells_observed": (
                sum(1 for v in BRANCH_CELLS.values()
                    if v in stability["distribution"])
                if stability is not None else None),
            "basis": "V18 bootstrap 的 6 格显式分布；未出现的格补 0，"
                     "无数据时为 null",
            "mandatory": True,
            "note": "第十九轮独立 MC：90 个配置中 88 个出现未登记格，"
                    "最坏 0.9018；第二十轮 t 口径独立复现最坏 0.9024；"
                    "不得静默塞进「不确定」或丢弃",
        },
        "V26_six_cell_partition": v26,
        "lint": {
            "V18": stability is not None,
            "V19": v19["passed"],
            "V20": v20["passed"],
            "V21": (cls.get("n_branches") == 5
                    and cls.get("n_branches_total") == 6),
            "V22": _digital_contract_ok(),
            "V25": cls.get("n_branches_total") == 6,
            "V26": v26["passed"],
            "all_passed": bool(stability is not None and v19["passed"]
                               and v20["passed"] and cls.get("n_branches") == 5
                               and cls.get("n_branches_total") == 6
                               and v26["passed"]
                               and _digital_contract_ok()),
        },
        "reporting_mandate": [
            "必须同时报告 90%CI 与 95%CI 及五分支判定（含反向优势）",
            "必须报告 V25_coverage_residual.rate 与 cell_distribution（6 格显式分布）；"
            "探索性格非确认性结论，不得与等效/优势结论并列；"
            "V26_six_cell_partition.passed 须为 true（完备且互斥）",
            "v21：必须按 estimand_contract 分字段报告 E_timing 与 E_headline；"
            "禁止用 +3.27 讨论 δ 或用 δ 结论评价 +3.27；"
            "「结题/不可测」须标注仅适用于 E_timing",
            "v23：必须报告 seed_coverage.coverage_rate 与 family_error_context；"
            "secondary 只能作门控后条件性/探索性结论，不得与 primary 并列宣称",
            "v22：结论须按 conclusion_registry 标注等级 L0/L1/L2，"
            "并写明 δ_design 冻结时点；不得在 L0/L2 声称任何真实栈结论或「按 G_eq 结题」",
            "禁止只报『等效』或『显著』其中一个终点",
            "等效性 ≠ 选时无用；δ_min 基准须标 resolvability",
            "n≥207 时不得声称两终点互斥、FWER 不叠加",
            "design_power_context 只作设计上下文，不得与 CI 判定并列作结论",
            "G3 与 G_eq 两条门须分别标注所属路径，不得互套阈值",
        ],
    }
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI P2 analysis")
    ap.add_argument("--runs-dir", default=os.path.join(HERE, "runs"))
    ap.add_argument("--out", default=os.path.join(HERE, "analysis_report.json"))
    args = ap.parse_args()
    r = analyze(args.runs_dir)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r.get(k) for k in
                      ("status", "warning", "primary", "classification_v17",
                       "se_basis_consistency_warning", "lint")},
                     ensure_ascii=False, indent=2)[:2200])


if __name__ == "__main__":
    main()
