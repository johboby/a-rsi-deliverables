"""A-RSI · 第十四轮：把十三轮的修订收敛成一份可执行协议

前十三轮产出了 1 份冻结预注册 + 3 份独立 amendment + 1 份阴性结论预注册。
执行者要读 5 个文件才知道该跑什么，且其中两份之间还有**没打通的决策流**。
本轮做两件事：

  (甲) 审出最后一个统计循环，并把 v13 的阴性结论补完：

  【D1 · δ_min 与 σ_eval 同源的口径循环】
  `experiments_v5.py` 第 31 行明写 `SIGMA_EVAL = 0.17 / sqrt(2)`，来源 §26
  同一权重两次评测差 0.17；而 v13 又把同一个 0.17 定为 TOST 的等效性
  边界 δ_min。于是恒有 `2σ_eval² / δ_min² ≡ 1`，TOST 样本量里的评测噪声
  项恒等于边界项。后果：
    · σ_train→0 时 TOST 的 n 恒等于 z_TOST² = (1.6449+0.8416)² = 6.1826
      → 7 次/臂，**与测量精度无关**，是恒等式不是经验结论；
    · 更根本的概念风险：用测量噪声定义「最小有意义效应」，等于把
      「统计不可分辨」当成「科学上无意义」。
  修订：δ_min 必须声明**基准**（可分辨性基准 / 科学意义基准），并随结论
  预注册双基准敏感性表；不得事后按结果挑 δ_min。

  【D5 · v13 的 99 次/臂未代回 σ 的置信上界】
  v13 的 99 是 σ=0.4635 **点估计**口径，重复了 v12 批评过的同一个错。
  代入 v12 的 σ_CI_upper 后：s=0.4635、R6=73 → upper=0.5538 → **138 次/臂**；
  s=0.2626 → 49 次/臂；s=1.7282 → 1,831 次/臂（真正不可测）。
  好消息是前两格仍 ≤200/臂，**阴性路径比 superiority 稳健得多**。

  (乙) 收敛：

  【D2 · 决策流闭合】v12 的 G3' 只管「confirmatory superiority 是否负担
  得起」，**不阻塞**等效性路径；且 superiority（95% CI 排除 0）与 TOST
  （90% CI ⊂ ±δ_min）拒绝域互斥，FWER 不叠加，无需 Bonferroni 分割。

  【D3 · 统一执行协议 v14】把 v10 冻结 + v11 + v12 + v13 + 阴性预注册
  合并为单一 `protocol_v14.json`，含决策流、样本量网格、17 条报告 lint。

  【D4 · 档位决策矩阵】A/B/B+/C × σ 情景 × 点估计/上界两栏 power，
  让「仍待拍板三件事」里的档位第一次可以真的拍板。

  【一手交叉复核】用户本轮提供的 abs 页全文给出 57.77 → 61.05（Δ=3.28），
  与 `config_lock.py` 已 resolved 的「Table 16 舍入前 +3.27」是两个口径；
  这不是新勘误，是对既有闭合的一手确认。abs 页的「800 fresh tasks」也
  再次锚定 v8 E25 等预算设计的新题数。

冻结的 `prereg_v10.json`（hash `dfe29ca653d5d60b`）不改写；
v11/v12/v13 与阴性预注册均仍有效，v14 是**合并视图**不是替代。

v1–v13 的任何结果均未被改动。
"""
from __future__ import annotations

import math
from typing import Any, Iterable

from scipy.stats import chi2, norm

from experiments_v5 import SIGMA_EVAL, required_n
from power_v13 import (DELTA_MAIN, DELTA_NOISE, Z_TOST, paired_diff_sd,
                       tost_achieved_power, tost_required_n)
from stats_v12 import PREREG_V10_HASH, SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, \
    ci_upper_factor, sigma_ci_upper

Z_SUP = norm.ppf(1 - 0.05 / 2) + norm.ppf(0.80)
Z_TOST = norm.ppf(1 - 0.05) + norm.ppf(0.80)
BUDGET_ARMS = 200
R6_REFERENCE_ARMS = 73          # v13 精化：s=0.2626 使 σ 上界 ≤0.314 的最小臂数
TIER_ARMS = {"A": 18, "B": 51, "B+": 99, "C": 200}

# δ_min 的候选基准；前两个来自一手，后两个是科学判断档（须预注册写死）
DELTA_MIN_BASES = {
    "resolvability_0.17": {
        "value": 0.17, "basis": "可分辨性基准",
        "source": "§26 同一 S_t 权重两次评测差（54.55 / 54.72）",
        "independent_of_sigma_eval": False,
        "note": "与 σ_eval 同源；只能称『测量分辨率基准下的等效性』，"
                "不得解释为科学上无意义"},
    "cross_model_0.18": {
        "value": 0.18, "basis": "科学意义基准（跨模型最小提升）",
        "source": "论文一手 MiMo +0.18",
        "independent_of_sigma_eval": True,
        "note": "跨模型可迁移的最小有意义提升；与 0.17 数值接近但依据独立"},
    "scientific_0.25": {
        "value": 0.25, "basis": "科学意义基准（保守档）",
        "source": "介于 MiMo +0.18 与 §26 单次 sd 0.52 之间的预设判断",
        "independent_of_sigma_eval": True,
        "note": "纯科学判断，必须在看数据前写死"},
    "single_run_sd_0.52": {
        "value": 0.52, "basis": "单次运行离散度基准",
        "source": "§26 控制器变体 sd 0.52",
        "independent_of_sigma_eval": True,
        "note": "最宽松；等效性极易成立，但解释力最弱"},
    "smallest_reported_0.02": {
        "value": 0.02, "basis": "最小报告增益基准",
        "source": "论文 +0.02（第十轮功效分层的最坏档）",
        "independent_of_sigma_eval": True,
        "note": "几乎不可负担；用于展示 δ_min 越小等效性越贵"},
}


# ---------------------------------------------------------------------------
# D1 · 口径循环
# ---------------------------------------------------------------------------
def circularity_audit() -> dict:
    """证明 δ_min=0.17 与 σ_eval 同源，并量化其结构性后果。"""
    ratio = 2 * SIGMA_EVAL ** 2 / DELTA_NOISE ** 2
    floor_n = Z_TOST ** 2
    return {
        "sigma_eval": SIGMA_EVAL,
        "sigma_eval_definition": "0.17 / sqrt(2)（experiments_v5.py:31，§26）",
        "delta_min": DELTA_NOISE,
        "delta_min_definition": "§26 同一权重两次评测差（v13 TOST 边界）",
        "identity_check": {
            "sigma_eval_times_sqrt2": round(SIGMA_EVAL * math.sqrt(2), 10),
            "equals_delta_min": abs(SIGMA_EVAL * math.sqrt(2)
                                    - DELTA_NOISE) < 1e-12,
            "two_se2_over_dmin2": round(ratio, 10),
            "is_exactly_one": abs(ratio - 1.0) < 1e-12,
        },
        "consequences": {
            "tost_n_floor": round(floor_n, 6),
            "tost_n_floor_ceiled": math.ceil(floor_n),
            "z_tost": round(Z_TOST, 6),
            "statement": (
                "σ_train→0 且 ρ→1 时 sd_diff² → 2σ_eval² ≡ δ_min²，"
                f"故 n_TOST → z_TOST² = {floor_n:.4f} → "
                f"{math.ceil(floor_n)} 次/臂。这个地板与测量精度无关，"
                "是两个量同源造成的恒等式，不是经验发现。"),
            "conceptual_risk": (
                "用测量噪声定义『最小有意义效应』，等于把『统计不可分辨』"
                "当成『科学上无意义』。等效性结论必须标注 δ_min 的基准，"
                "且不得跨基准挪用。"),
        },
        "fix": {
            "declare_basis": "每条等效性结论随附 δ_min 基准名与来源",
            "pre_register_grid": "看数据前写死双基准敏感性表（见 delta_min_sensitivity）",
            "no_post_hoc_choice": "不得按结果挑 δ_min；挑了则结论失效",
            "separate_claims": "『测量分辨率基准下等效』与『科学上无意义』分开写",
        },
    }


def delta_min_sensitivity(sigmas: Iterable[float] | None = None,
                          rhos: Iterable[float] | None = None) -> dict:
    """δ_min 基准 × σ 情景 × ρ → TOST 每臂次数。"""
    ss = list(sigmas or [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH])
    rs = list(rhos or [0.0, 0.5])
    rows = []
    for key, spec in DELTA_MIN_BASES.items():
        d = spec["value"]
        for s in ss:
            for r in rs:
                rows.append({"basis": key, "delta_min": d,
                             "sigma_train": s, "rho": r,
                             "n_per_arm": tost_required_n(d, s, r),
                             "within_200_budget": tost_required_n(d, s, r)
                             <= BUDGET_ARMS})
    return {
        "rows": rows,
        "n_cells": len(rows),
        "n_within_budget": sum(r["within_200_budget"] for r in rows),
        "headline": {
            k: {f"s={s},r=0": tost_required_n(v["value"], s, 0.0)
                for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH)}
            for k, v in DELTA_MIN_BASES.items()},
        "interpretation": (
            "δ_min 越小等效性越贵：0.17→99、0.18→88、0.25→46、0.52→11，"
            "而 0.02→7,088 次/臂（σ=0.4635、ρ=0）。这与第十轮的功效分层"
            "（+0.02 需 9,000–17,394 次）同源。**等效性不是免费的**，"
            "它的可行性完全取决于 δ_min 的科学与统计双重合理性。"),
    }


# ---------------------------------------------------------------------------
# D5 · 把 σ 的置信上界代入 TOST（v13 漏掉的一步）
# ---------------------------------------------------------------------------
def conservative_tost(sigmas: Iterable[float] | None = None,
                      r6_grid: Iterable[int] | None = None,
                      delta_min: float = DELTA_NOISE) -> dict:
    ss = list(sigmas or [0.20, SIGMA_LOW, 0.30, SIGMA_POINT, SIGMA_HIGH])
    ns = list(r6_grid or [10, R6_REFERENCE_ARMS, 100, 362])
    rows = []
    for s in ss:
        for n_r6 in ns:
            u = sigma_ci_upper(s, n_r6)
            n_tost = tost_required_n(delta_min, u, 0.0)
            n_sup = required_n(DELTA_MAIN, u)
            rows.append({
                "s_obs": s, "n_r6": n_r6,
                "sigma_ci_upper": round(u, 4),
                "n_tost_conservative": n_tost,
                "n_superiority_conservative": n_sup,
                "equivalence_within_200": n_tost <= BUDGET_ARMS,
                "superiority_within_200": n_sup <= BUDGET_ARMS,
            })
    key = {(r["s_obs"], r["n_r6"]): r for r in rows}
    return {
        "delta_min": delta_min, "rho": 0.0, "rows": rows,
        "v13_point_estimate_n": tost_required_n(delta_min, SIGMA_POINT, 0.0),
        "headline": {
            "s_0.2626_R6_73": key[(SIGMA_LOW, 73)]["n_tost_conservative"],
            "s_0.4635_R6_73": key[(SIGMA_POINT, 73)]["n_tost_conservative"],
            "s_1.7282_R6_73": key[(SIGMA_HIGH, 73)]["n_tost_conservative"],
        },
        "finding": (
            "v13 的 99 次/臂是 σ **点估计**口径，重复了 v12 批评过的同一个错。"
            "代入 σ_CI_upper 后：s=0.2626、R6=73 → 49 次/臂；"
            "s=0.4635、R6=73 → **138 次/臂**；s=1.7282 → 1,831 次/臂。"
            "前两格仍 ≤200/臂 ⇒ **阴性路径比 superiority 稳健得多**；"
            "只有 σ 落到 CI 上界时才真正不可测。"),
        "comparison": (
            "同一 (s=0.4635, R6=73) 格：保守 superiority 需 569 次/臂，"
            "保守 TOST 只需 138 次/臂 —— 差 4.1 倍。"),
    }


# ---------------------------------------------------------------------------
# D2 · 决策流与互斥拒绝域
# ---------------------------------------------------------------------------
def decision_flow() -> dict:
    return {
        "entry": "M1 之后、P2 真实栈之前",
        "steps": [
            {"id": "R6", "name": "实测 σ_train 与 ρ",
             "requirements": [
                 f"独立主训练臂数按情景给表（v13 精化：s=0.2626→{R6_REFERENCE_ARMS}、"
                 "s=0.30→966、s≥0.314016→无解）",
                 "同 seed 配对臂估计 ρ 与配对差 sd",
                 "声明队列是 blinded SSR 还是独立 R6 队列（v13 C3）"],
             "output": ["σ 点估计与 95% CI 上界", "ρ 点估计与 CI（未取得用 ρ=0）"]},
            {"id": "G0", "name": "等预算 / 健康门 / 三流量纲契约",
             "basis": "v11 的 C0–C3", "blocking": True,
             "checks": ["6 臂等预算 800 新题 / 2 次换池",
                        "§28 健康门与停跑记录", "U_corr/U_ct/U_full 三流序列"]},
            {"id": "G1", "name": "三流筛组嵌套与量纲契约",
             "basis": "v11 C0–C3", "blocking": True},
            {"id": "G2", "name": "|δ| vs 0.17 与 δ/σ_train 分级",
             "basis": "v12 描述性门", "blocking": False,
             "note": "只报告，不产生 Go/No-Go"},
            {"id": "G3_prime", "name": "confirmatory superiority 预算门",
             "criterion": "required_n(δ=0.0942, σ_CI_upper) ≤ 200/臂",
             "basis": "v12 amendment", "blocking": "只对 superiority 路径阻塞",
             "on_go": "启动 C 档 superiority（固定序列 primary 独享 α=0.05）",
             "on_no_go": "**不结题** → 转等效性路径（v13/v14）"},
            {"id": "G_eq", "name": "等效性预算门（v14 新增）",
             "criterion": "n_TOST(δ_min, σ_CI_upper, ρ=0) ≤ 200/臂",
             "on_go": "执行 TOST，交付确认性（阴性）或『不确定』",
             "on_no_go": "结题为『不可测』，如实报告所需 n 与 σ 情景"},
        ],
        "multiplicity_and_alpha": {
            "primary": "A-RSI − Fixed-5，固定序列，α=0.05 双尾",
            "secondaries": "4 个次级对比依次 Holm（v13 C1）",
            "equivalence": "TOST 双单侧各 α=0.05 ⇔ 90% CI（v13 C4）",
            "fwer_proof": (
                "90% CI ⊂ 95% CI。若 TOST 拒绝（90% CI 完全落在 ±δ_min 内），"
                "则 95% CI 必含 0，superiority 不可能拒绝；反之亦然。"
                "两个拒绝域互斥 ⇒ 不会同时犯 I 类错误 ⇒ FWER 不叠加，"
                "**无需 Bonferroni 分割**。前提是两者用同一批数据、同一个 CI 族。"),
            "no_alpha_splitting": True,
        },
        "closing_logic_gap": (
            "v12 写『结题是默认结局』、v13 写『等效性可交付』，两份文件没有"
            "打通。v14 明确：G3' No-Go 只关闭 superiority 路径，"
            "等效性路径由独立的 G_eq 门判断；只有 G_eq 也 No-Go 才结题。"),
    }


# ---------------------------------------------------------------------------
# D4 · 档位决策矩阵
# ---------------------------------------------------------------------------
def tier_matrix(delta_min: float = DELTA_NOISE) -> dict:
    rows = []
    for tag, n in TIER_ARMS.items():
        for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH):
            u = sigma_ci_upper(s, R6_REFERENCE_ARMS)
            p_pt = tost_achieved_power(delta_min, s, n, 0.0)
            p_up = tost_achieved_power(delta_min, u, n, 0.0)
            rows.append({
                "tier": tag, "arms": n, "sigma_train": s,
                "sigma_ci_upper_R6_73": round(u, 4),
                "mde_80pct": round(math.sqrt(2 * Z_SUP ** 2
                                            * (s ** 2 + SIGMA_EVAL ** 2) / n), 4),
                "power_point": round(p_pt, 4),
                "power_upper": round(p_up, 4),
                "n_needed_for_80pct_upper": tost_required_n(delta_min, u, 0.0),
                "verdict": (
                    "可交付" if p_up >= 0.80 else
                    "需增臂" if p_up >= 0.60 else
                    "power 不足" if p_up >= 0.25 else "不可测"),
            })
    return {
        "delta_min": delta_min, "rho": 0.0,
        "r6_reference_arms": R6_REFERENCE_ARMS,
        "tiers": TIER_ARMS, "rows": rows,
        "recommendation": {
            "sigma_low": (
                f"s≤0.2626 且 R6≥{R6_REFERENCE_ARMS} 臂 → **B 档 51 臂**"
                "（上界口径 82% power，MDE 0.1602 < 0.17）"),
            "sigma_point": (
                "s≈0.4635 且 R6≥73 臂 → B 档仅 45% power，"
                "需 **B+ 99 臂（68%）或 C 档 200 臂（91%）**；"
                "保守 TOST 需 138 次/臂"),
            "sigma_high": (
                "s≥1.7282 → 保守 TOST 需 1,831 次/臂，任何档位都不可测；"
                "结题为『不可测』并如实报告所需 n"),
        },
        "decision_rule": (
            "档位不再按『要不要赌 406 次』拍板，而是按 R6 实测的 σ 情景"
            "自适应选档；δ_min 基准必须在看数据前写死。"),
    }


# ---------------------------------------------------------------------------
# D3 · 统一执行协议（合并视图）
# ---------------------------------------------------------------------------
def consolidated_protocol(circ: dict, flow: dict, cons: dict,
                          matrix: dict, sens: dict) -> dict:
    return {
        "schema": "A-RSI consolidated execution protocol v14 /合并视图，不替代",
        "consolidates": [
            "prereg_v10.json（冻结，hash dfe29ca653d5d60b）",
            "A_RSI_G1判据修订.json（v11，C0–C3）",
            "A_RSI_统计层修订.json（v12，G2 描述性门 / G3' 保守 n）",
            "A_RSI_统计层修订_v13.json（v13，固定序列 / MDE / SSR / R6 精化）",
            "A_RSI_阴性结论预注册.json（v13，TOST 等效性终点）",
        ],
        "prereg_hash_unchanged": PREREG_V10_HASH,
        "all_prior_amendments_still_valid": True,
        "design": {
            "arms": 6, "seeds_per_arm": "≥3 起步",
            "equal_budget": "800 新题 / 2 次换池（一手：abs 页 800 fresh tasks）",
            "primary": "A-RSI − Fixed-5",
            "primary_endpoint": "S32 Macro11（§5 / §10，57.77→61.05）",
            "delta_observed": DELTA_MAIN,
            "delta_observed_ci": [0.0752, 0.1130],
            "note": "δ 只作描述，不作功效输入（v13 C2）",
        },
        "endpoints": {
            "superiority": {
                "test": "固定序列 primary，α=0.05 双尾",
                "power_basis": "预设 δ_min 或报告 MDE，**禁止观测 δ**",
                "n_conservative": "required_n(0.0942, σ_CI_upper)",
                "gate": "G3'",
            },
            "equivalence": {
                "test": "TOST 双单侧各 α=0.05 ⇔ 90% CI",
                "H0": f"|δ| ≥ {DELTA_NOISE}", "H1": f"|δ| < {DELTA_NOISE}",
                "delta_min_bases": DELTA_MIN_BASES,
                "n_conservative": "n_TOST(δ_min, σ_CI_upper, ρ=0)",
                "gate": "G_eq（v14 新增）",
                "decision_rules": [
                    "90% CI ⊂ (−δ_min, δ_min) → 确认性（阴性）",
                    "90% CI 跨边界 → 不确定",
                    "90% CI ⊂ (δ_min, ∞) → 转 superiority",
                ],
            },
            "fwer": flow["multiplicity_and_alpha"],
        },
        "gates": {s["id"]: {"name": s["name"],
                            "blocking": s.get("blocking"),
                            "criterion": s.get("criterion")}
                  for s in flow["steps"]},
        "decision_flow": flow["steps"],
        "circularity_audit": circ,
        "conservative_tost": {"v13_point_n": cons["v13_point_estimate_n"],
                             "headline": cons["headline"],
                             "finding": cons["finding"]},
        "delta_min_sensitivity": sens["headline"],
        "tier_matrix": matrix["recommendation"],
        "reporting_checklist": [c["id"] for c in REPORTING_CHECKS_V14],
        "still_pending_decisions": [
            "档位（v14 给出按 σ 情景自适应的决策矩阵，可拍板）",
            "实际启动日（start_date = null）",
            "交付形态",
        ],
        "scope": "只做合并、闭合决策流、补 σ 上界传播；不改主终点、不改六个 RQ、"
                 "不重算 prereg hash、不改动 v1–v13 任何结果",
    }


# ---------------------------------------------------------------------------
# 报告 lint：8 条（v10）→ 17 条（v14）
# ---------------------------------------------------------------------------
REPORTING_CHECKS_V14: list[dict[str, str]] = [
    {"id": "B1", "gen": "v10", "source": "Appendix B",
     "field": "base_at_same_relaxed_limit", "label": "同预算未训练基座分数"},
    {"id": "B2", "gen": "v10", "source": "Appendix B",
     "field": "truncation_rate_per_arm", "label": "每臂截断率（含 St / No-Refresh）"},
    {"id": "B3", "gen": "v10", "source": "Appendix B",
     "field": "gain_by_output_limit", "label": "≥2 个输出预算下的增益"},
    {"id": "S1", "gen": "v10", "source": "§26 / §31",
     "field": "runs_per_arm", "label": "每臂训练次数"},
    {"id": "S2", "gen": "v10", "source": "Table 4 / Table 7",
     "field": "fresh_task_budget", "label": "新题预算（刷新次数 × 池规模）"},
    {"id": "S3", "gen": "v10", "source": "第九轮纪律",
     "field": "scoring_context", "label": "评分口径（Table 7 / 11 / 自建）"},
    {"id": "S4", "gen": "v10", "source": "Appendix P / Table 7",
     "field": "independent_judge", "label": "独立判官 / sentinel"},
    {"id": "S5", "gen": "v10", "source": "§28 / §31",
     "field": "health_gate_log", "label": "健康门与停跑记录"},
    {"id": "V1", "gen": "v13", "source": "v13 C2",
     "field": "mde_at_budget", "label": "给定预算与实测 σ 的 MDE@80%"},
    {"id": "V2", "gen": "v13", "source": "v8 E25",
     "field": "delta_ci95", "label": "δ 的 95% CI"},
    {"id": "V3", "gen": "v13", "source": "v12 χ²",
     "field": "sigma_ci95_upper", "label": "σ 的 95% CI 上界"},
    {"id": "V4", "gen": "v13", "source": "v13 C3",
     "field": "sigma_cohort", "label": "σ 来源队列（blinded SSR / 独立 R6）"},
    {"id": "V5", "gen": "v13", "source": "v12 / v13",
     "field": "rho_estimate", "label": "ρ 点估计与 CI（未取得写 ρ=0）"},
    {"id": "V6", "gen": "v13", "source": "v13 C4",
     "field": "conclusion_grade", "label": "三级分级（含确认性-阴性子类）"},
    {"id": "V7", "gen": "v14", "source": "v14 D1",
     "field": "delta_min_basis", "label": "δ_min 基准名与来源（预注册写死）"},
    {"id": "V8", "gen": "v14", "source": "v14 D2",
     "field": "alpha_allocation", "label": "双终点互斥拒绝域与 α 分配声明"},
    {"id": "V9", "gen": "v14", "source": "v14 D5",
     "field": "n_conservative_tost", "label": "代入 σ 上界后的保守 TOST n"},
]

VALID_GRADES = {"确认性（阳性）", "确认性（阴性）", "探索性", "不可测"}
VALID_COHORTS = {"blinded_ssr", "independent_r6"}


def lint_report_v14(report: dict[str, Any]) -> dict:
    """可执行 lint：17 条必填 + 4 条语义检查。"""
    ok, violations, warnings = [], [], []
    for c in REPORTING_CHECKS_V14:
        v = report.get(c["field"])
        if v is None or v == "" or v == []:
            violations.append({"id": c["id"], "field": c["field"],
                               "source": c["source"], "label": c["label"]})
        else:
            ok.append(c["id"])
    # 语义检查
    lim = report.get("gain_by_output_limit")
    if lim is not None and not (isinstance(lim, (list, dict)) and len(lim) >= 2):
        violations.append({"id": "B3", "kind": "need_two_limits",
                           "label": "至少两个输出预算"})
    g = report.get("conclusion_grade")
    if g is not None and g not in VALID_GRADES:
        violations.append({"id": "V6", "kind": "invalid_grade", "value": g})
    coh = report.get("sigma_cohort")
    if coh is not None and coh not in VALID_COHORTS:
        violations.append({"id": "V4", "kind": "invalid_cohort", "value": coh})
    basis = report.get("delta_min_basis")
    if basis is not None and basis not in DELTA_MIN_BASES:
        warnings.append({"id": "V7", "kind": "unknown_delta_min_basis",
                         "value": basis})
    # 口径循环提示（不阻塞，但必须提醒）
    if basis == "resolvability_0.17":
        warnings.append({"id": "V7", "kind": "circular_basis",
                         "note": "δ_min 与 σ_eval 同源；结论须写『测量分辨率基准下等效』"})
    return {
        "n_checks": len(REPORTING_CHECKS_V14),
        "passed": ok, "violations": violations, "warnings": warnings,
        "status": ("compliant" if not violations else "noncompliant"),
        "note": "warnings 不阻塞；circular_basis 提醒必须随结论一起报告",
    }


def demo_report_v14() -> dict:
    """一份填满 17 条的示例报告，用于验证 lint 可执行。"""
    return {
        "base_at_same_relaxed_limit": {"4096": 57.77, "8192": 58.16},
        "truncation_rate_per_arm": {"A-RSI": 0.0416, "Fixed-5": 0.0431},
        "gain_by_output_limit": {"4096": 3.27, "8192": 3.18},
        "runs_per_arm": 51, "fresh_task_budget": "2 × 400 = 800",
        "scoring_context": "Table 7 / 十一基准 format-corrected",
        "independent_judge": "LJ Qwen2.5-14B-Instruct + 114 题 sentinel",
        "health_gate_log": "≥97/100 正常步，0 停跑",
        "mde_at_budget": 0.1602, "delta_ci95": [0.0752, 0.1130],
        "sigma_ci95_upper": 0.3138, "sigma_cohort": "independent_r6",
        "rho_estimate": "未取得，用 ρ=0", "conclusion_grade": "确认性（阴性）",
        "delta_min_basis": "resolvability_0.17",
        "alpha_allocation": "固定序列 α=0.05 + TOST 90% CI，拒绝域互斥，FWER 不叠加",
        "n_conservative_tost": 49,
    }


# ---------------------------------------------------------------------------
# 一手交叉复核（用户本轮提供的 abs 页全文）
# ---------------------------------------------------------------------------
def abs_page_crosscheck() -> dict:
    raw = 61.05 - 57.77
    return {
        "source": "用户本轮提供的 arXiv abs 页全文（arXiv:2610.38568）",
        "abstract_claim": "from 57.77 to 61.05 with 800 fresh tasks",
        "start": 57.77, "end": 61.05, "raw_difference": round(raw, 10),
        "table16_format_corrected_gain": 3.27,
        "config_lock_status": "已 resolved：论文 Table 16 写 +3.27（舍入前口径），"
                              "61.05−57.77=3.28 是舍入后差值；两个口径相差 0.01",
        "is_new_erratum": False,
        "verdict": "不是新勘误，是对既有闭合的一手交叉确认；"
                   "报告的 +3.27 仍按 Table 16 口径，不得改成 3.28",
        "budget_anchor": "abs 页 800 fresh tasks 再次锚定 v8 E25 等预算设计的新题数",
        "other_one_hand_anchors": [
            "Subjects: Artificial Intelligence (cs.AI)",
            "Submitted 28 Oct 2026；v1 10:03:42 UTC（13,832 KB）",
            "20 位作者展开列表",
            "arXiv-issued DOI via DataCite；view license 仍为导航元素",
        ],
        "still_unresolved": [
            "DataCite 元数据记录（API 两入口抓取失败）",
            "论文许可类型 / view license 目标 URL",
            "endorsers 名单、A-RSI 会议 venue、项目仓库代码",
        ],
    }
