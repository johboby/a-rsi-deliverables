"""A-RSI · 协议 v28：abs 页最终文本对齐与第五类守门器（零加门、统计契约零变更）"""
from __future__ import annotations

import copy
import json
import os

from audit_v18 import assert_statistical_contract_unchanged
from product_mvp_v26 import collect as product_collect
from round28_abs_alignment import collect as round28_collect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")


def build_protocol_v28(pa: dict, r28: dict) -> dict:
    v27 = json.load(open(os.path.join(R, "v27", "protocol_v27.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v27)
    p["schema"] = ("A-RSI consolidated execution protocol v28 / 当前有效版"
                   "（abs 页最终文本对齐、五类守门器、分类学完备）")
    p["version"] = "v28"
    base = [x for x in v27["consolidates"] if "v28" not in x and "对齐" not in x]
    p["consolidates"] = base + [
        "A_RSI_abs页最终文本_v28.json（用户提供的 abs 页最终版对标源）",
        "a_rsi_prototype/abs_alignment_v28.py（文本级守门器横向扩展）",
        "a_rsi_prototype/round28_abs_alignment.py（第 28 轮发现汇总）",
    ]
    p["all_prior_amendments_still_valid"] = True
    ver = pa["verification"]
    # 第五类守门器：文本级守门器从「数字/叙述/HTML/原点」扩到「一手文本→分类清单」
    layers = p["gate_layers"]["layers"]
    layers[0]["scope"] = ("JSON 数值字段、.md/.json 字符串、.html 可见文本、"
                          "abs 页最终文本→分类/清单对齐（v28）")
    p["gate_layers"]["gate_count"] = 5
    p["gate_layers"]["verification"] = {
        "kernel": ver["kernel_node"]["pass"], "jsdom": ver["ui_jsdom"]["pass"],
        "browser": ver["browser"]["pass"],
        "alignment": r28["alignment"]["n_pass"],
    }
    p["gate_layers"]["rule"] = (
        "五类互补不互替；构建器先写入 HTML 再依次跑三道 node 门，任一失败拒绝构建；"
        "abs_alignment_v28.py 独立承担一手文本→分类/清单对齐断言")

    p["abs_alignment_v28"] = {
        "source": r28["source"],
        "sentence_inventory": r28["sentence_inventory"],
        "n_sentences": len(r28["sentence_inventory"]),
        "n_claim_sentences": sum(x["role"] == "claim"
                                 for x in r28["sentence_inventory"]),
        "contrast_baseline": {"sentence": "S3",
                              "methods": ["self-consistency", "majority voting"],
                              "registered_as": "A8 / 对比基线（非验收主张）",
                              "rule": "不设 C 项；C1 label 已隐含隔离要求"},
        "coverage_note": ("A1–A7 只覆盖 Abstract 8 句中的 5 句承诺句；"
                          "S1/S2 背景句与 S3 对比基线句明确排除"),
        "authorship_boundary": ("作者指定的 task-generation contract + "
                                "model-authored 静态程序库 + 模型预训练，三层分开；"
                                "程序库不是人写的"),
        "status": r28["alignment"]["status"],
        "checks": r28["alignment"]["n_pass"],
    }
    p["abs_classification_taxonomy"] = {
        "categories": ["resolved", "dynamic_placeholder", "not_obtained",
                       "third_party_entry_points", "site_announcement"],
        "rule": "入口 ≠ 内容 ≠ 证据；五类严格互斥",
        "note": ("第三方查询入口不构成「论文有开源代码/数据/媒体」的证据，"
                 "与 not_obtained 中「Code coming soon」不矛盾"),
    }
    p["test_assertion_hygiene"]["rule"] = (
        "历史自检不得把当前有效协议版本、合并份数、可视化组数、自检项总数、"
        "发现条数、**清单条数**写死为相等断言；一律改为动态下限或"
        "从报告文本提取数值后比较")
    p["test_assertion_hygiene"]["scope"] = (
        "仅改历史自检的断言口径，不改历史工程文件与冻结产物；"
        "v28 扩展到 A1–A8 清单条数类")
    p["round28_findings"] = r28["findings"]
    p["narrative_lint_gate_domain"] = {
        "added_in_round": 28,
        "rule": "守门器项数与 pre-flight/lint 历史条数分属不同语义域；"
                "从 gate_layers.verification 动态读取，GATE_DOMAIN 命中优先 canonical",
        "reason": "第五类守门器上线时被 V23 lint 误判 drift（守门器互拦）",
    }
    p["reporting_mandate_v28"] = (
        "① abs 页主张清单须声明覆盖范围与排除句，对比基线句单独登记；"
        "② 作者身份须区分契约（作者指定）与程序库（model-authored）；"
        "③ 第三方入口不得当作论文有代码/数据的证据；"
        "④ 导出报告须过真实渲染级守门（SVG 可见尺寸、CSS 变量、溢出、零请求）；"
        "⑤ 产品输出仍属 L0 设计层，不得声称任何真实栈结论")
    p["audit_v28"] = {
        "scope": "abs 页最终文本逐句对齐、分类学完备、导出报告渲染级守门、断言卫生扩展",
        "n_findings": len(r28["findings"]),
        "n_preflight": 20, "n_lint": 24,
        "note": "零加门：改守门器与分类学，不改判定分支、不加检查项计数",
    }
    p["p2_execution_state"]["audit_version"] = "v28"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v27, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v28 相对 v27：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字与 6 格判定分区未改；"
        "P2 冻结预注册不改写、三个 hash "
        "(dfe29ca653d5d60b / 85fa3ded8fbbf9ac / ab3345ade0677d23) 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "唯一对外口径为 A_RSI_最终报告.md / .html（同源双形态）；"
        "产品交付物与五类守门器。")
    return p


def collect() -> dict:
    pa, r28 = product_collect(), round28_collect()
    p = build_protocol_v28(pa, r28)
    return {"product": pa, "round28": r28, "protocol": p,
            "invariant": p["statistical_contract"]}
