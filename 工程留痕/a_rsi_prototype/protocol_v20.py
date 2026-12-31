"""A-RSI · 第二十轮：协议 v20（执行层完善，统计契约零变更、零加门）

由 `mc_robustness_v20.py` 的独立稳健性核验驱动，补上 v19 处置的四处未完成：

  D1 真实 t 口径复现（v19 的正态 z/理论 σ 口径未被验证过）
  D2 6 格互斥性（v19 只补了完备性）
  D3 σ 上界估计不确定性传播（固定上界被当成硬预算）
  D4 拍板矩阵（δ_max 规则未展开成可查表）
  D5 V25 脆弱的字符串匹配（已改为 6 格显式枚举 + V26 校验）
  D6 闭式 TOST power 负值缺陷（两个独立模块已截断，预算曲面数值不变）

**5 条 decision_rules 文字、15 个冻结字段、20 条 pre-flight / 24 条 lint、
两个 hash 全部未改。**
"""
from __future__ import annotations

import copy
import json
import os

from audit_v18 import assert_statistical_contract_unchanged
from mc_robustness_v20 import (BRANCH_LABELS, D5, D6,
                               collect as robustness_collect)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")


def build_protocol_v20(rb: dict) -> dict:
    v19 = json.load(open(os.path.join(R, "v19", "protocol_v19.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v19)
    p["schema"] = ("A-RSI consolidated execution protocol v20 / 当前有效版"
                   "（稳健性核验与执行规则完善）")
    p["version"] = "v20"
    base = [x for x in v19["consolidates"]
            if "稳健" not in x and "v20" not in x]
    p["consolidates"] = base + [
        "A_RSI_最终报告.md（v20 稳健性核验章节）",
        "a_rsi_prototype/mc_robustness_v20.py（独立核验 CLI）",
    ]
    p["all_prior_amendments_still_valid"] = True

    tb, su, dm = (rb["t_basis_coverage"],
                  rb["sigma_uncertainty"], rb["decision_matrix"])
    p["robustness_v20"] = {
        "scope": "v19 处置的稳健性核验与完善；不 import 被测模块",
        "independence": rb["independence"],
        "D1_t_basis_coverage": {
            "n_configs": tb["n_configs"],
            "n_configs_with_residual": tb["n_configs_with_residual"],
            "worst": tb["worst"],
            "max_abs_tost_mc_minus_normal_analytic":
                tb["max_abs_tost_mc_minus_normal_analytic"],
            "verdict": "真实 t 口径下探索性格依然大量出现，"
                       "v19 的完备性结论不是口径假象",
        },
        "D2_six_cell_partition": {
            "all_partitions_exactly_one": tb["all_partitions_exactly_one"],
            "all_pair_overlap_zero": tb["all_pair_overlap_zero"],
            "branch_labels": list(BRANCH_LABELS),
            "verdict": "6 格完备且互斥；v19 只补完备性，本轮钉死互斥性",
        },
        "D3_sigma_uncertainty": {
            "n_sim": su["n_sim"], "seed": su["seed"], "df_r6": su["df_r6"],
            "rows": su["rows"],
            "rule": su["rule"],
        },
        "D4_decision_matrix": {
            "path": "a_rsi_prototype/results/v20/metrics_v20.json :: decision_matrix",
            "budgets": dm["budgets"], "deltas": dm["deltas"],
            "rule": dm["rule"], "closes": dm["closes"],
        },
        "D5": D5, "D6": D6,
        "n_findings": 6,
        "statistical_contract": "15 字段逐字未改",
    }
    p["six_cell_partition_rule"] = {
        "mandatory": True,
        "labels_centralized": "a_rsi_p2_run/analyze_p2.py :: BRANCH_CELLS",
        "report_fields": ["V25_coverage_residual.cell_distribution",
                          "V25_coverage_residual.cells_observed",
                          "V26_six_cell_partition.passed"],
        "rule": "6 格必须显式枚举并逐格报数（缺失补 0），"
                "分区总计数须为 1；禁止用模糊字符串匹配统计任一格",
        "cell_status": "b6 探索性为非确认性兜底分类；其余 5 格为 decision_rules",
    }
    p["sigma_uncertainty_rule"] = su["rule"]
    p["budget_decision_matrix"] = {
        "available": True,
        "path": "a_rsi_prototype/results/v20/metrics_v20.json :: decision_matrix",
        "budgets": dm["budgets"], "deltas": dm["deltas"],
        "rule": dm["rule"],
        "note": "δ_design 仍为最高优先级待拍板项；"
                "现可直接查矩阵判定，并须同时报三档敏感性",
    }
    p["power_formula_clamp"] = {
        "fix": "Δ ≤ z_α·se 时闭式 TOST power 拒绝域为空，返回 0；"
               "其余截断到 [0,1]（v20 D6）",
        "applied_to": ["a_rsi_prototype/mc_independent_v19.py",
                       "a_rsi_prototype/mc_robustness_v20.py"],
        "budget_surface_numbers_unchanged": True,
        "reason": "二分求 n 判定方向不变（负值<0.8 与 0<0.8 同向）",
    }
    p["audit_v20"] = {
        "scope": "v19 处置的稳健性核验、6 格规则、σ 不确定性、拍板矩阵、"
                 "power 公式截断",
        "n_findings": 6,
        "findings": ["D1 t 口径复现", "D2 6 格互斥", "D3 σ 不确定性传播",
                     "D4 拍板矩阵", "D5 V25 脆弱匹配", "D6 power 负值缺陷"],
        "n_preflight": 20, "n_lint": 24,
        "note": "零加门：本轮修实现与规则，不新增 pre-flight / lint 计数",
    }
    p["p2_execution_state"]["audit_version"] = "v20"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v19, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v20 相对 v19：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字未改；P2 冻结预注册不改写、"
        "hash 85fa3ded8fbbf9ac 不变、prereg_v10 hash dfe29ca653d5d60b 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "v1–v19 工程文件与历史 JSON 留痕；唯一对外报告为 A_RSI_最终报告.md。")
    return p


def collect() -> dict:
    rb = robustness_collect()
    p = build_protocol_v20(rb)
    return {"robustness": rb, "protocol": p,
            "invariant": p["statistical_contract"]}
