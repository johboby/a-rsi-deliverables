"""A-RSI · 第二十四轮：协议 v24（交付层补完，统计契约零变更、零加门）

由 `delivery_audit_v24.py` 驱动。第 23 轮「零算力审查对象已穷尽」的适用域是
统计与协议层；**交付载体本身**从未被当作审查对象：

  J1 自包含 HTML 报告从未进入成果包
  J2 HTML 停在 v22 且 V23 lint 对 .html 是盲区（R3 漂移家族第四形态）
  J3 旧 HTML 只内嵌 9/39 张证据图，图文并茂不达标

v24 重建最完善的自包含 HTML 报告、扩展 lint 到 .html、把 HTML 纳入成果包。

**5 条 decision_rules、6 格判定分区、15 个冻结字段、20 条 pre-flight、
24 条 lint、两个 hash 全部未改。**
"""
from __future__ import annotations

import copy
import json
import os

from audit_v18 import assert_statistical_contract_unchanged
from delivery_audit_v24 import HTML_DELIVERY_CONTRACT, collect as delivery_collect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")


def build_protocol_v24(da: dict) -> dict:
    v23 = json.load(open(os.path.join(R, "v23", "protocol_v23.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v23)
    p["schema"] = ("A-RSI consolidated execution protocol v24 / 当前有效版"
                   "（交付层审计与 HTML 报告契约）")
    p["version"] = "v24"
    base = [x for x in v23["consolidates"]
            if "交付层" not in x and "v24" not in x]
    p["consolidates"] = base + [
        "A_RSI_最终报告.html（v24 图文并茂版，自包含）",
        "a_rsi_prototype/delivery_audit_v24.py（交付层审计 CLI）",
    ]
    p["all_prior_amendments_still_valid"] = True

    p["delivery_audit_v24"] = {
        "scope": "交付载体完整性、版本同步与图文覆盖",
        "independence": da["independence"],
        "J1": da["J1"], "J2": da["J2"], "J3": da["J3"],
        "findings": da["findings"],
        "improvement": da["improvement"],
    }
    p["html_delivery_contract"] = HTML_DELIVERY_CONTRACT
    p["html_report"] = {
        "path": "A_RSI_最终报告.html",
        "role": "图文并茂版唯一对外口径（Markdown 为文本索引，内容同源）",
        "self_contained": True,
        "n_embedded_figures": da["J3"]["n_root_figures"],
        "n_visualizations": 5,
        "features": ["侧边目录与高亮", "主题切换", "目录筛选", "图片灯箱",
                     "按章节就近插图与图注", "可折叠证据图库",
                     "内联 CSS/SVG 可视化（预算曲面、FWER 对比、充分性矩阵、结论等级、时间轴）",
                     "移动端响应式与打印样式"],
        "generator": "a_rsi_prototype/build_html_report_v24.py",
        "must_be_in_package": True,
    }
    p["audit_baseline_frozen"] = {
        "source": da["audit_baseline"],
        "rule": "审计发现是一次性事实；幂等重跑不得改写基线，"
                "当前态由各 J*.status 与 metrics_v24.html_report 单独记录",
        "finding": "J4：第一次 main_v24 重跑时，old title 被覆写成 v23、"
                   "内嵌图数被覆写成 1/39 —— 审计证据本身也会丢上下文",
    }
    p["lint_html_extension"] = {
        "implemented_in": "a_rsi_prototype/narrative_lint_v18.py :: scan_html_text",
        "rule": "剔除 style/script/base64 后按块级标签切分，只扫可见文本；"
                "复用 NUM_WITH_UNIT 与 STALE_PHRASES 三分类",
        "n_html_hits_current": 0,
        "why": "R3 漂移家族第四形态发生在交付层；1,356 项自检全过却没拦住 v22 HTML",
    }
    p["reporting_mandate_v24"] = (
        "① 交付包必须同时含 Markdown 文本索引与自包含 HTML 图文版；"
        "② HTML 的 title 版本、校订轮次、自检总数、证据图数须与协议一致；"
        "③ V23 lint 的 HTML 可见文本命中数须为 0；"
        "④ 两份报告内容同源，任一更新须同步重建另一份")
    p["audit_v24"] = {
        "scope": "交付层审计、自包含 HTML 报告重建、lint 覆盖扩展",
        "n_findings": 4, "findings": da["findings"],
        "n_preflight": 20, "n_lint": 24,
        "note": "零加门：补交付载体与检查覆盖，不改判定分支、不加检查项计数",
    }
    p["p2_execution_state"]["audit_version"] = "v24"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v23, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v24 相对 v23：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字与 6 格判定分区未改；"
        "P2 冻结预注册不改写、hash 85fa3ded8fbbf9ac 不变、"
        "prereg_v10 hash dfe29ca653d5d60b 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "v1–v23 工程文件与历史 JSON 留痕；"
        "唯一对外口径为 A_RSI_最终报告.md 与 A_RSI_最终报告.html（同源双形态）。")
    return p


def collect() -> dict:
    da = delivery_collect()
    p = build_protocol_v24(da)
    return {"delivery": da, "protocol": p,
            "invariant": p["statistical_contract"]}
