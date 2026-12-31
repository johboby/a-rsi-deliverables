"""A-RSI · 协议 v26：产品化层登记（零加门、统计契约零变更）"""
from __future__ import annotations

import copy
import json
import os

from audit_v18 import assert_statistical_contract_unchanged
from product_mvp_v26 import collect as product_collect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")


def build_protocol_v26(pa: dict) -> dict:
    v25 = json.load(open(os.path.join(R, "v25", "protocol_v25.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v25)
    p["schema"] = ("A-RSI consolidated execution protocol v26 / 当前有效版"
                   "（产品化层：AuditStudio MVP）")
    p["version"] = "v26"
    base = [x for x in v25["consolidates"]
            if "产品化" not in x and "MVP" not in x and "v26" not in x]
    p["consolidates"] = base + [
        "A_RSI_AuditStudio_MVP.html（单文件自包含产品原型）",
        "a_rsi_prototype/mvp_kernel.js / mvp_app.js / mvp_ui.html（产品源码）",
        "a_rsi_prototype/product_mvp_v26.py（产品化层审计）",
    ]
    p["all_prior_amendments_still_valid"] = True
    p["product_mvp"] = {
        "artifact": pa["J1"]["product"],
        "bytes": pa["J1"]["bytes"],
        "self_contained": pa["J1"]["self_contained"],
        "features": pa["J1"]["features"],
        "finding": pa["J1"]["finding"],
        "role": "第 26 层交付物，不是第 26 层统计门",
    }
    p["behavioral_gate"] = {
        "family": pa["J2"]["family"],
        "why_lint_missed": pa["J2"]["why_lint_missed"],
        "items": pa["J2"]["items"],
        "defense": pa["J2"]["defense"],
        "rule": ("文本级守门器（V22 数字契约 / V23 叙述 lint）与行为级守门器"
                 "（Python 期望值网格 → node 内核核验 → 浏览器自检页 → 构建拒绝）"
                 "互补，不互替；产品计算内核必须来自同一份 mvp_kernel.js"),
    }
    p["design_improvements_v26"] = pa["J3"]
    p["reporting_mandate_v26"] = (
        "① 产品展示的预算、power、判定格须由已核验内核计算，不得写死常量；"
        "② 修改内核后必须先过 node 交叉核验再重建 HTML；"
        "③ 产品输出仍属 L0 设计层，不得声称任何真实栈结论；"
        "④ 导出报告继承同一套纪律文本与三个冻结 hash")
    p["audit_v26"] = {
        "scope": "产品 MVP 开发、计算内核行为级核验、设计改进",
        "n_findings": 3, "findings": pa["findings"],
        "n_preflight": 20, "n_lint": 24,
        "note": "零加门：改交付形态与守门器类型，不改判定分支、不加检查项计数",
    }
    p["p2_execution_state"]["audit_version"] = "v26"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v25, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v26 相对 v25：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字与 6 格判定分区未改；"
        "P2 冻结预注册不改写、三个 hash "
        "(dfe29ca653d5d60b / 85fa3ded8fbbf9ac / ab3345ade0677d23) 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "唯一对外口径为 A_RSI_最终报告.md / .html（同源双形态）；"
        "新增产品交付物 A_RSI_AuditStudio_MVP.html 与行为级守门器。")
    return p


def collect() -> dict:
    pa = product_collect()
    p = build_protocol_v26(pa)
    return {"product": pa, "protocol": p, "invariant": p["statistical_contract"]}
