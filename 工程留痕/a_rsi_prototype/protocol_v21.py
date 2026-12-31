"""A-RSI · 第二十一轮：协议 v21（estimand 分层，统计契约零变更、零加门）

由 `estimand_split_v21.py` 驱动，修的是一个**问法层**而非公式层的缺口：
前二十轮都在优化「怎么判定 δ」，却没审过「δ 在检验论文的哪一个主张」。

  G1 `design.primary_endpoint` 字段名与括注暗示测「S32 绝对值/增益」，
     实际 `paired_diffs` 返回两臂配对差 ⇒ 两个 estimand 被混在一个字段。
  G2 第十六轮 G4 把 A7 标「✓ 完整进入 v15 协议」是过度声明：
     协议 JSON 与 P2 执行包里 `3.27` 出现 0 次，进入的只有 800 预算口径与 S32 名称。
  G3 两个 estimand 可分辨性差 2–4 个数量级；
     「结题 / 不可测」须明示仅适用于 E_timing。

**5 条 decision_rules、15 个冻结字段、20 条 pre-flight、24 条 lint、
两个 hash 全部未改。**
"""
from __future__ import annotations

import copy
import json
import os

from audit_v18 import assert_statistical_contract_unchanged
from estimand_split_v21 import ESTIMAND_CONTRACT, collect as estimand_collect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")


def build_protocol_v21(es: dict) -> dict:
    v20 = json.load(open(os.path.join(R, "v20", "protocol_v20.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v20)
    p["schema"] = ("A-RSI consolidated execution protocol v21 / 当前有效版"
                   "（estimand 分层与适用域声明）")
    p["version"] = "v21"
    base = [x for x in v20["consolidates"]
            if "estimand" not in x and "v21" not in x]
    p["consolidates"] = base + [
        "A_RSI_最终报告.md（v21 estimand 分层章节）",
        "a_rsi_prototype/estimand_split_v21.py（独立分层 CLI）",
    ]
    p["all_prior_amendments_still_valid"] = True

    # G1：拆开被字段名混淆的两个估计量；不动 primary 本身
    p["design"]["primary_measurement"] = (
        "paired_diffs(data,'A-RSI','Fixed-5') 的 macro11 配对差（E_timing）")
    p["design"]["primary_endpoint_note"] = (
        "字段名 primary_endpoint 的括注「57.77→61.05」只标出评测终点 S32 与"
        "论文 headline 的起止值；**不表示 P2 在测 S32 绝对值或续训增益**。"
        "v21 起以 primary_measurement 为准。")
    p["estimand_contract"] = es["contract"]
    p["estimand_resolvability"] = {
        "sigma_basis": es["snr"]["sigma_basis"],
        "snr_ratio_identity": es["snr"]["snr_ratio_identity"],
        "cross_reproduction": es["snr"]["cross_reproduction"],
        "rows": es["snr"]["rows"],
        "mc": es["mc"],
        "verdict": es["snr"]["verdict"],
        "n_sim": es["independence"]["n_sim"],
        "seed": es["independence"]["seed"],
    }
    p["g4_correction"] = {
        "round": 16, "claim": "A7 ✓ 完整进入 v15 协议",
        "status": "overclaimed_withdrawn",
        "actual": "仅 equal_budget 的 800 fresh tasks 口径与 S32 评测终点名进入协议；"
                  "+3.27 在协议 JSON 与 P2 执行包中出现 0 次，未作为任何终点或验收项",
        "corrected": es["contract"]["g4_correction"],
        "note": "撤回「完整进入」，保留 C1–C6 系统契约验收项不变",
    }
    p["conclusion_scope"] = {
        "rule": "所有「预算不可负担 / 结题是默认结局 / 不可测」表述"
                "必须标注仅适用于 E_timing（刷新时机效应）",
        "not_applicable_to": "E_headline（论文摘要 +3.27 自改进增益）",
        "reason": "E_headline 在 σ≤0.5538 下 n=1 即可分辨；"
                  "它的瓶颈是**因果识别**（非随机化前后对比），不是统计精度",
        "causal_caveat": "单次可分辨 ≠ 因果归因成立；+3.27 混杂续训、800 新题、"
                         "刷新、格式改善与评测口径变化",
    }
    p["reporting_mandate_v21"] = es["contract"]["reporting_rule"]
    p["if_p2_wants_headline"] = es["contract"]["if_p2_wants_headline"]
    p["audit_v21"] = {
        "scope": "estimand 分层、A7 覆盖校订、可分辨性分解与结论适用域",
        "n_findings": 3, "findings": es["findings"],
        "n_preflight": 20, "n_lint": 24,
        "note": "零加门：本轮不改判定分支、不加检查项，只拆开被混用的估计量",
    }
    p["p2_execution_state"]["audit_version"] = "v21"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v20, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v21 相对 v20：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字未改；6 格判定分区未改；"
        "P2 冻结预注册不改写、hash 85fa3ded8fbbf9ac 不变、"
        "prereg_v10 hash dfe29ca653d5d60b 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "v1–v20 工程文件与历史 JSON 留痕；唯一对外报告为 A_RSI_最终报告.md。")
    return p


def collect() -> dict:
    es = estimand_collect()
    p = build_protocol_v21(es)
    return {"estimand": es, "protocol": p,
            "invariant": p["statistical_contract"]}
