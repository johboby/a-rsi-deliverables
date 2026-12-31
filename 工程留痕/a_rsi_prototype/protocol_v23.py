"""A-RSI · 第二十三轮：协议 v23（研究充分性审计与改进，统计契约零变更、零加门）

由 `adequacy_audit_v23.py` 驱动，回答「研究是否充分」并闭合两处真实缺口：

  S1 固定序列 + Holm 在**相关 p 值**下的错误率从未验证过：
     Holm 本身有效（无条件 FWER 0.0404），但门控后的条件 secondary 误拒率
     ≈0.1988（4×α），secondary 须标为条件性/探索性结论。
  S2 paired_diffs 静默取种子交集，缺显式覆盖记录。
  S3 建立三层充分性判据矩阵，明确「L0 充分 / L1 缺算力与拍板 / L2 如实登记」，
     并声明零算力可补的审查对象已穷尽。

**5 条 decision_rules、6 格判定分区、15 个冻结字段、20 条 pre-flight、
24 条 lint、两个 hash 全部未改。**
"""
from __future__ import annotations

import copy
import json
import os

from adequacy_audit_v23 import collect as adequacy_collect
from audit_v18 import assert_statistical_contract_unchanged

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")


def build_protocol_v23(ad: dict) -> dict:
    v22 = json.load(open(os.path.join(R, "v22", "protocol_v22.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v22)
    p["schema"] = ("A-RSI consolidated execution protocol v23 / 当前有效版"
                   "（研究充分性审计、多对比错误率与种子覆盖）")
    p["version"] = "v23"
    base = [x for x in v22["consolidates"]
            if "充分性" not in x and "v23" not in x]
    p["consolidates"] = base + [
        "A_RSI_最终报告.md（v23 研究充分性章节）",
        "a_rsi_prototype/adequacy_audit_v23.py（独立充分性核验 CLI）",
    ]
    p["all_prior_amendments_still_valid"] = True

    p["adequacy_audit_v23"] = {
        "scope": "研究充分性分层判定、固定序列+Holm 错误率、种子覆盖",
        "independence": ad["independence"],
        "family": ad["family"],
        "seed_coverage": ad["seed_coverage"],
        "adequacy": ad["adequacy"],
        "findings": ad["findings"],
    }
    p["adequacy_criteria"] = {
        "matrix": ad["adequacy"]["criteria"],
        "n_criteria": ad["adequacy"]["n_criteria"],
        "n_pass": ad["adequacy"]["n_pass"],
        "n_partial": ad["adequacy"]["n_partial"],
        "n_not_pass": ad["adequacy"]["n_not_pass"],
        "verdict": ad["adequacy"]["verdict"],
        "answer": ad["adequacy"]["answer_to_user"],
        "usage": "任何「研究是否充分」的回答必须引用本矩阵并标注 L0/L1/L2 层级，"
                 "不得用单句「已充分」概括",
    }
    p["family_error_rule"] = {
        "evidence": "a_rsi_prototype/results/v23/metrics_v23.json :: family",
        "fwer_any": 0.04864,
        "unconditional_holm_secondary_fwer": 0.0404,
        "conditional_secondary_error_given_primary": 0.198808,
        "secondary_conclusion_status": "门控后的条件性/探索性结论",
        "rule": "secondary 的 4 个 Holm 结论不得与 primary 确认性结论并列宣称；"
                "报告须同时给出 FWER_any 与条件 secondary 误拒率",
        "holm_algorithm_valid": True,
        "note": "Holm 与真实管线逐格一致（5,000×4 组 p 值，差异格 0）；"
                "问题在门控后的条件解释，不在校正方法",
    }
    p["seed_coverage_rule"] = {
        "field": "a_rsi_p2_run/analyze_p2.py :: seed_coverage",
        "report": ["planned_seeds", "matched_seeds", "coverage_rate",
                   "missing_by_arm", "W_SEED_COVERAGE"],
        "rule": "coverage_rate < 1 时须输出 W_SEED_COVERAGE 并显式标注覆盖缺口；"
                "不得把因缺种子而缩水的 n_pairs 解读为统计精度或结论",
        "no_new_gate": True,
    }
    p["zero_compute_exhaustion"] = {
        "statement": "v23 闭合 B4/B5 后，零算力可补的审查对象已穷尽；"
                     "剩余非 PASS 判据全部标注 REQUIRES_COMPUTE / "
                     "REQUIRES_DECISION / NOT_AVAILABLE / OUT_OF_SCOPE",
        "implication": "继续加层只会重复表述 L0 结论，不能把结论等级提升到 L1",
        "next": "拍板 δ_design 后接真实训练栈（Phase 0 ≥73 独立 R6 臂）",
    }
    p["reporting_mandate_v23"] = (
        "① 回答「研究是否充分」须引用 adequacy_criteria 并标注 L0/L1/L2；"
        "② secondary 标为门控后条件性/探索性结论并报 FWER_any 与条件误拒率；"
        "③ 报告 seed_coverage.coverage_rate 与 W_SEED_COVERAGE；"
        "④ 不得把 L0 的协议完备表述成 L1 的确认性结论")
    p["audit_v23"] = {
        "scope": "研究充分性分层、多对比错误率独立 MC、种子覆盖显式化",
        "n_findings": 3, "findings": ad["findings"],
        "n_preflight": 20, "n_lint": 24,
        "note": "零加门：改实现与报告规则，不新增 pre-flight / lint 计数",
    }
    p["p2_execution_state"]["audit_version"] = "v23"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v22, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v23 相对 v22：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字与 6 格判定分区未改；"
        "P2 冻结预注册不改写、hash 85fa3ded8fbbf9ac 不变、"
        "prereg_v10 hash dfe29ca653d5d60b 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "v1–v22 工程文件与历史 JSON 留痕；唯一对外报告为 A_RSI_最终报告.md。")
    return p


def collect() -> dict:
    ad = adequacy_collect()
    p = build_protocol_v23(ad)
    return {"adequacy": ad, "protocol": p,
            "invariant": p["statistical_contract"]}
