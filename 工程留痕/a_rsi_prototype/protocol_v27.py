"""A-RSI · 协议 v27：四层守门器与交付契约闭合（零加门、统计契约零变更）"""
from __future__ import annotations

import copy
import json
import os

from audit_v18 import assert_statistical_contract_unchanged
from product_mvp_v26 import collect as product_collect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")


def build_protocol_v27(pa: dict) -> dict:
    v26 = json.load(open(os.path.join(R, "v26", "protocol_v26.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v26)
    p["schema"] = ("A-RSI consolidated execution protocol v27 / 当前有效版"
                   "（四层守门器、导出报告可视化与自检断言卫生）")
    p["version"] = "v27"
    base = [x for x in v26["consolidates"]
            if "v27" not in x and "渲染级" not in x]
    p["consolidates"] = base + [
        "a_rsi_prototype/test_mvp_browser.js（Chromium 渲染级守门器）",
        "A_RSI_AuditStudio_MVP_预览.png（真实渲染截图）",
        "a_rsi_prototype/product_mvp_v26.py :: round27（第 27 轮增补）",
    ]
    p["all_prior_amendments_still_valid"] = True
    ver = pa["verification"]
    p["gate_layers"] = {
        "layers": [
            {"level": "文本级", "tool": "V22 数字契约 / V23 叙述 lint",
             "scope": "JSON 数值字段、.md/.json 字符串、.html 可见文本"},
            {"level": "内核级", "tool": "node test_mvp_kernel.js",
             "n_checks": ver["kernel_node"]["pass"],
             "max_abs": ver["kernel_node"]["max_abs"],
             "scope": "JS 计算内核对 Python 一手值逐格对标"},
            {"level": "DOM 级", "tool": "node test_mvp_ui.js (jsdom)",
             "n_checks": ver["ui_jsdom"]["pass"],
             "scope": "交互、导出、6 格分类、tab、自检页"},
            {"level": "渲染级", "tool": "node test_mvp_browser.js (Chromium)",
             "n_checks": ver["browser"]["pass"],
             "scope": "真实布局、CSS 变量、移动端溢出、K5 回归、零外部请求"},
        ],
        "rule": ("四层互补不互替；构建器先写入 HTML 再依次跑后三道 node 门，"
                 "任一失败拒绝构建；渲染级是唯一能看见布局缺陷的一层"),
        "family": "第 26 轮行为级守门器的纵向补齐",
    }
    p["round27_findings"] = pa["round27"]
    p["test_assertion_hygiene"] = {
        "rule": ("历史自检不得把当前有效协议版本、合并份数、可视化组数、"
                 "自检项总数、发现条数写死为相等断言；一律改为动态下限或"
                 "从报告文本提取数值后比较"),
        "reason": ("第 26 轮升级后 test_v24/v25/v26 三套同时失败，"
                   "全案自检数虚降；写死断言本身成了陈旧口径载体"),
        "scope": "仅改历史自检的断言口径，不改历史工程文件与冻结产物",
    }
    p["export_report_visuals"] = {
        "artifact": "A_RSI_AuditStudio_MVP.html :: buildReport()",
        "n_inline_svg": 2,
        "items": ["预算曲面热力图（surfaceSVG）", "TOST power 曲线（powerCurveSVG）"],
        "rule": ("导出报告须与主报告同样图文并茂；图由已核验内核实时生成，"
                 "不得写死常量；保持零外部请求与自包含"),
        "css_vars_required": True,
    }
    p["reporting_mandate_v27"] = (
        "① 协议与报告中的守门器项数、自检总数、漂移条数由 gates/verification 动态注入；"
        "② 修改产品内核或 UI 后须重跑三道 node 门再重建；"
        "③ 移动端 390px 视口不得出现横向溢出；"
        "④ 导出报告必须含 2 张内联 SVG 图；"
        "⑤ 产品输出仍属 L0 设计层，不得声称任何真实栈结论")
    p["audit_v27"] = {
        "scope": "四层守门器、导出报告可视化、自检断言卫生、元数字动态化",
        "n_findings": len(pa["round27"]["findings"]),
        "n_preflight": 20, "n_lint": 24,
        "note": "零加门：改守门器层级与交付契约，不改判定分支、不加检查项计数",
    }
    p["p2_execution_state"]["audit_version"] = "v27"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v26, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v27 相对 v26：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字与 6 格判定分区未改；"
        "P2 冻结预注册不改写、三个 hash "
        "(dfe29ca653d5d60b / 85fa3ded8fbbf9ac / ab3345ade0677d23) 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "唯一对外口径为 A_RSI_最终报告.md / .html（同源双形态）；"
        "产品交付物 A_RSI_AuditStudio_MVP.html 与四层守门器。")
    return p


def collect() -> dict:
    pa = product_collect()
    p = build_protocol_v27(pa)
    return {"product": pa, "protocol": p, "invariant": p["statistical_contract"]}
