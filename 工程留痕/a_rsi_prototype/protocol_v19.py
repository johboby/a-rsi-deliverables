"""A-RSI · 第十九轮：协议 v19（执行层修订，统计契约零变更）

本轮由**独立 Monte Carlo 反查**驱动，查出一个被静态 lint 掩盖的覆盖缺口：

  协议 `decision_rules` 只有 5 条；但 `a_rsi_p2_run/analyze_p2.py::classify()`
  实际有 6 个分支，多出的「探索性：显著非零但 90%CI 跨等效边界」从未登记进协议。
  `classify()` 返回 `n_branches=5`、V21 lint 校验 5，而 `dryrun_p2.py` 的
  `five_branch_unit_test.n_branches=6` 是**单元测试用例数**——同一个字段名两种语义，
  恰好把「协议少一格」这件事掩盖过去。

独立 MC（90 个配置，80,000 次/配置）显示：88 个配置出现结果落不进任何一条
`decision_rules`，最坏达 **90.18%**（δ_true=δ_min 边界、s=0.2626、n=136）。
即最常见的情形之一「方向可靠非零、但既不能判等效也不能判优势」在协议里无格可放。

v19 处置（**不动 5 条规则文字、不动 15 个冻结字段、不动两个 hash**）：
  ① 登记第 6 格为**探索性兜底分类**（非确认性结论），明确 5+1=6 完备划分；
  ② 补 `coverage_residual_rule`：强制报告 residual 占比；
  ③ 补 `budget_decision_rule`：把 δ_design 从悬空待拍板变成预算约束下可判定的上界；
  ④ 补 `alpha_clarification`：n≥207 的重叠不等于 FWER 失控；
  ⑤ 补 `independent_mc_validation`：独立性声明与全部数值证据。
"""
from __future__ import annotations

import copy
import json
import os
from typing import Any

from audit_v18 import assert_statistical_contract_unchanged
from mc_independent_v19 import collect as mc_collect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")

EXPLORATORY_BRANCH = {
    "label": "探索性：显著非零但 90%CI 跨等效边界",
    "status": "exploratory_not_confirmatory",
    "registered_in_protocol": "v19 首次登记（代码 v16 起已存在，未登记）",
    "condition": "95%CI 排除 0（方向可靠非零），且 90%CI 既不在 (−Δ,Δ) 内、"
                 "也未整体越过 ±Δ",
    "why_it_matters": "δ_true 恰在 δ_min 边界附近时最可能落入此格；"
                      "第十七轮 F4 只补了反向优势，未补这个中间带",
    "must_not": ["不得当作确认性主结论", "不得与等效性/优势结论并列报出",
                 "不得据此声称 A-RSI 优于或等价于 Fixed-5"],
    "n_branches_confirmatory": 5,
    "n_branches_total": 6,
    "partition": "5 条 decision_rules（确认性/不确定）+ 1 条探索性兜底 = 完备划分",
    "decision_rules_text_unchanged": True,
}


def build_protocol_v19(mc: dict) -> dict:
    v18 = json.load(open(os.path.join(R, "v18", "protocol_v18.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v18)
    p["schema"] = ("A-RSI consolidated execution protocol v19 / 当前有效版"
                   "（独立 MC 反查与覆盖完备性修订）")
    p["version"] = "v19"
    base = [x for x in v18["consolidates"]
            if "独立 Monte" not in x and "v19" not in x]
    p["consolidates"] = base + ["A_RSI_最终报告.md（v19 独立 MC 反查章节）"]
    p["all_prior_amendments_still_valid"] = True

    p["exploratory_branch"] = EXPLORATORY_BRANCH
    p["coverage_residual_rule"] = {
        "mandatory_reporting": True,
        "field": "coverage_residual_rate",
        "definition": "落在探索性兜底格的观测比例",
        "mc_evidence": {
            "n_configs": mc["coverage"]["n_configs"],
            "n_configs_with_gap": mc["coverage"]["n_configs_with_gap"],
            "worst_gap": mc["coverage"]["worst"]["gap"],
            "worst_config": {k: mc["coverage"]["worst"][k]
                             for k in ("s", "n", "delta_true")},
            "analytic_band": {k: float(v) if not isinstance(v, (int, float))
                              else v
                              for k, v in mc["coverage"]["analytic_band"].items()},
        },
        "rule": "所有未落入 5 条 decision_rules 的结果归入探索性兜底格并报出占比；"
                "严禁静默塞进「不确定」或丢弃",
        "note": "不改任何一条已有规则的触发条件与结论标签；只登记代码里已存在的一格",
    }
    p["budget_decision_rule"] = {
        "rule": mc["decision_rule"]["rule"],
        "why_it_closes_pending": mc["decision_rule"]["why_it_closes_pending"],
        "delta_max_table": mc["decision_rule"]["rows"],
        "pending_status": "δ_design 仍为最高优先级待拍板项，但现已有预算约束下"
                          "的可判定上界；三档敏感性 0 / 0.085 / 0.0942 仍须同时报",
    }
    p["alpha_clarification"] = {
        "finding": ("在「错误拒绝」口径下，两种 α 方案的最大错误率均不超过各自名义 α；"
                    "n≥207 的重叠带来的是两条确认性结论的**表述层重复**，"
                    "不是统计 FWER 必然失控"),
        "evidence": mc["boundary"]["fwer"],
        "rule": "按预注册优先级只报一条主结论；α 分割属表述层/结论计数约束，"
                "不得被写成「为控制 FWER 所必需」",
        "exclusivity_boundary_unchanged": True,
    }
    p["independent_mc_validation"] = {
        "script": "a_rsi_prototype/mc_independent_v19.py",
        "independence": mc["independence"],
        "budget_surface_max_abs_diff": mc["budget_surface"]["max_abs_diff"],
        "n_critical_independent": mc["boundary"]["n_critical"],
        "n_critical_protocol": 206.19,
        "n_first_overlap": mc["boundary"]["n_first_overlap"],
        "note": "不 import 任何被测统计模块；补上第十四轮勘误卡写下的"
                "「须配独立 Monte Carlo 反查」待办",
    }
    p["audit_v19"] = {
        "scope": "独立 Monte Carlo 反查：完备性、边界、α 方案、预算曲面",
        "n_findings": 3,
        "findings": ["C1 五判定分支非完备（协议少登记 1 格探索性兜底）",
                     "C2 n_branches 一词两种语义掩盖缺口（5 vs 6）",
                     "C3 δ_design 悬空待拍板缺可判定依据"],
        "n_sim": mc["independence"]["n_sim"],
        "seed": mc["independence"]["seed"],
        "statistical_contract": "15 字段逐字未改",
    }
    p["p2_execution_state"]["audit_version"] = "v19"
    # 不改 pre-flight / lint 计数：本轮修的是覆盖与口径，不是加门
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v18, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v19 相对 v18：统计契约逐字段零变更（15 字段 diffs=0）；"
        "P2 冻结预注册不改写、hash 85fa3ded8fbbf9ac 不变、"
        "prereg_v10 hash dfe29ca653d5d60b 不变；"
        "v1–v18 工程文件与历史 JSON 留痕；唯一对外报告为 A_RSI_最终报告.md。")
    return p


def collect() -> dict:
    mc = mc_collect()
    p = build_protocol_v19(mc)
    return {"mc": mc, "protocol": p,
            "invariant": p["statistical_contract"],
            "exploratory_branch": EXPLORATORY_BRANCH}
