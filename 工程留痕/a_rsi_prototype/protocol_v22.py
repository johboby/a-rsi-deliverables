"""A-RSI · 第二十二轮：协议 v22（执行时序修订，统计契约零变更、零加门）

由 `timing_registry_v22.py` 驱动，修两处第十八轮 R1 家族的执行回环：

  H1 v20 D4 步骤 ③ 把「拍板 δ_design」放在 Phase 0 回填 σ 之后，
     与 v18「看数据前拍板」、still_pending_decisions 冲突。
  H2 「预算不可负担 → 按 G_eq 结题」不可执行：G_eq 本身需 191–7323 臂。
  H3 结论等级注册表：把「能说什么」绑定到「做了什么」。

**5 条 decision_rules、15 个冻结字段、20 条 pre-flight、24 条 lint、
两个 hash 全部未改。**
"""
from __future__ import annotations

import copy
import json
import os

from audit_v18 import assert_statistical_contract_unchanged
from timing_registry_v22 import (CONCLUSION_REGISTRY, TWO_STAGE_RULE,
                                 collect as timing_collect)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")

CORRECTED_D4_RULE = (
    "两段式（v22 修订，无回环）："
    "【Stage 0 · 看数据前】冻结 δ_design（默认 0.085）、三档敏感性、δ_min、"
    "先验 DGP、α 方案与全部拒绝域；"
    "【Stage 1 · Phase 0 后】只产出 σ/ρ/τ，查 n(δ_design, σ_CI_upper) 与 "
    "δ_max(B,σ)，**核对**已冻结 δ_design 是否 ≤ δ_max；"
    "之后只允许按 n* 执行 / 追加预算（按 p90/p95 留余量）/ 按 L2 如实登记。"
    "三档敏感性必须同时报；**不得重选 δ_design、不得看数据切换、"
    "不得降 δ_min、不得改拒绝域**。"
    "（v20 原步骤 ③「Phase 0 后拍板 δ_design」已作废，见 H1。）")


def build_protocol_v22(tr: dict) -> dict:
    v21 = json.load(open(os.path.join(R, "v21", "protocol_v21.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v21)
    p["schema"] = ("A-RSI consolidated execution protocol v22 / 当前有效版"
                   "（拍板时序、零算力结题与结论等级）")
    p["version"] = "v22"
    base = [x for x in v21["consolidates"]
            if "时序" not in x and "v22" not in x]
    p["consolidates"] = base + [
        "A_RSI_最终报告.md（v22 拍板时序与结论等级章节）",
        "a_rsi_prototype/timing_registry_v22.py（独立时序核验 CLI）",
    ]
    p["all_prior_amendments_still_valid"] = True

    # H1：修正两处 D4 规则文本（执行层，不触碰 15 个冻结字段）
    p["budget_decision_matrix"]["rule"] = CORRECTED_D4_RULE
    p["robustness_v20"]["D4_decision_matrix"]["rule"] = CORRECTED_D4_RULE
    p["d4_rule_v20_void"] = {
        "superseded_text": (
            "Phase 0 回填 σ_CI_upper 后：① 选最接近且不高于算力上限的 B；"
            "② 查 δ_max(B, σ)；③ 拍板 δ_design ≤ δ_max 则按三档报告 power，"
            "否则如实标注 power 不足。"),
        "reason": "步骤 ③ 与 v18「看数据前拍板」冲突；δ_design 冻结后 σ 出来 n* 唯一确定，无需再拍板",
        "replaced_by": "two_stage_rule / budget_decision_matrix.rule（v22）",
    }
    p["two_stage_rule"] = TWO_STAGE_RULE
    p["timing_audit_v22"] = {
        "scope": "拍板时序、零算力结题可执行性、结论等级注册表",
        "independence": tr["independence"],
        "H1_post_sigma_selection": tr["H1_post_sigma_selection"],
        "H2_geq_cost": tr["H2_geq_cost"],
        "n_findings": 3, "findings": tr["findings"],
        "statistical_contract": "15 字段逐字未改",
    }
    p["conclusion_registry"] = CONCLUSION_REGISTRY
    p["zero_compute_conclusion"] = {
        "level": "L2_no_confirmatory_conclusion",
        "wording": CONCLUSION_REGISTRY["L2_no_confirmatory_conclusion"]["wording"],
        "supersedes": (
            "唯一报告旧措辞「预算不可负担 → 按 G_eq 如实结题为『不可测』」"
            "作废：G_eq 需算力，预算不可负担时同样跑不动。"),
        "scope": "仅适用于 E_timing；不构成对 E_headline（+3.27）的验收或否定",
        "must_not": CONCLUSION_REGISTRY["L2_no_confirmatory_conclusion"]["must_not_claim"],
    }
    # 待拍板项补强时序说明（不改列表里的统计内容）
    pend = p["still_pending_decisions"]
    pend[0] = ("δ_design 基准（**Stage 0 看数据前拍板并冻结**；建议 δ_min/2=0.085，"
               "同时报 0 / 0.0942 三档敏感性）——**最高优先级，决定 191 还是 "
               "550/692 臂**；Phase 0 后只核对、不得重选（v22 H1）")
    p["still_pending_decisions"] = pend

    p["conclusion_scope"]["rule"] = (
        "所有「预算不可负担 / 结题是默认结局 / 不可测 / L2 登记」表述"
        "必须标注仅适用于 E_timing（刷新时机效应），且按 conclusion_registry 分级")
    p["reporting_mandate_v22"] = (
        "① 结论须标注等级 L0 / L1 / L2；② L0 与 L2 不得声称任何真实栈结论；"
        "③ L1 必须附 90%/95% CI、6 格分布、V18–V26 lint 与 C1–C6；"
        "④ δ_design 冻结时点与 Phase 0 观测顺序须在报告中显式写明；"
        "⑤ 「按 G_eq 结题」仅在 G_eq 真实执行且预算充足时可用。")
    p["audit_v22"] = {
        "scope": "执行时序修订与结论分级；零加门",
        "n_findings": 3, "findings": tr["findings"],
        "n_preflight": 20, "n_lint": 24,
        "note": "本轮不改判定分支、不加检查项，只拆回环与登记结论等级",
    }
    p["p2_execution_state"]["audit_version"] = "v22"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v21, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v22 相对 v21：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字未改；6 格判定分区未改；"
        "P2 冻结预注册不改写、hash 85fa3ded8fbbf9ac 不变、"
        "prereg_v10 hash dfe29ca653d5d60b 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "v1–v21 工程文件与历史 JSON 留痕；唯一对外报告为 A_RSI_最终报告.md"
        "（另交付自包含 HTML 版 A_RSI_最终报告.html）。")
    return p


def collect() -> dict:
    tr = timing_collect()
    p = build_protocol_v22(tr)
    return {"timing": tr, "protocol": p,
            "invariant": p["statistical_contract"]}
