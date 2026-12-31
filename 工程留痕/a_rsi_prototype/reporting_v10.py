"""A-RSI · P1 / R5：报告规范检查表（可执行 lint）

把 Appendix B 的一句话建议落成能跑的检查器：

  "Zero-data self-improvement results should report, at a minimum,
   the base model at the same relaxed limit, the truncation rate of
   every model, and the gain at two or more limits."

第九轮 E28 又加了一条前轮吃过亏的纪律：Table 7 的 61.05 与
Table 11 的 58.16 不是同一评分口径，跨表比较必须先声明。

本模块提供：
  - REQUIREMENTS      检查项定义（一手条款 → 字段）
  - lint_report()     对任意报告字典输出违规 / 警告 / 通过
  - SCORING_CONTEXTS  Table 7 / Table 11 / Table 5 等口径对照
  - demo_pair()       一份「坏报告」与一份「合规报告」的对照演示
  - checklist_md()    可直接贴进论文的检查表

不改任何训练结果；纯检查层。
"""
from __future__ import annotations

from typing import Any

from config_lock import PAPER

# ---------------------------------------------------------------------------
# 一手条款
# ---------------------------------------------------------------------------
APPENDIX_B_QUOTE = (
    "Zero-data self-improvement results should report, at a minimum, "
    "the base model at the same relaxed limit, the truncation rate of "
    "every model, and the gain at two or more limits.")

REQUIREMENTS: list[dict] = [
    {"id": "B1", "source": "Appendix B", "field": "base_at_same_relaxed_limit",
     "label": "base model at the same relaxed limit",
     "check": "每个报告的输出预算档位都要有同预算下的未训练基座分数"},
    {"id": "B2", "source": "Appendix B", "field": "truncation_rate_per_arm",
     "label": "truncation rate of every model",
     "check": "每个臂（含 St / No-Refresh）都要给截断率，不能用池化值代替"},
    {"id": "B3", "source": "Appendix B", "field": "gain_by_output_limit",
     "label": "gain at two or more limits",
     "check": "至少两个输出预算下分别给增益，且标明预算 token 数"},
    {"id": "S1", "source": "§26 / §31", "field": "runs_per_arm",
     "label": "每臂训练次数",
     "check": "论文 Each policy arm was trained once；复现须显式写明"},
    {"id": "S2", "source": "Table 4 / Table 7", "field": "fresh_task_budget",
     "label": "新题预算",
     "check": "刷新次数 × 池规模；Table 7 的 800 / 1200 / 3200"},
    {"id": "S3", "source": "第九轮纪律", "field": "scoring_context",
     "label": "评分口径标注",
     "check": "必须声明是 Table 7 还是 Table 11（或自建口径）"},
    {"id": "S4", "source": "Appendix P / Table 7", "field": "independent_judge",
     "label": "独立判官 / sentinel",
     "check": "LJ（Qwen2.5-14B-Instruct）与 114 题 yes/no sentinel"},
    {"id": "S5", "source": "§28 / §31", "field": "health_gate_log",
     "label": "健康门与停跑记录",
     "check": "≥97/100 正常梯度步、失败重试与二次停跑"},
]

SCORING_CONTEXTS: dict[str, dict] = {
    "Table 7 / 十一基准 format-corrected": {
        "example_value": 61.05,
        "base": 57.77,
        "truncation": "4.16% (pooled over 22,042 items)",
        "judge": "LJ 59.54",
        "note": "主表口径；摘要 57.77→61.05 属于此口径",
    },
    "Table 11 / MM-Zero 复现口径": {
        "example_value": 58.16,
        "base": 54.08,
        "truncation": "3.44% (8192 tokens)",
        "judge": None,
        "note": "MM-Zero 对比用；**不能与 Table 7 的 61.05 相减**",
    },
    "Table 5 / 选题消融": {
        "example_value": 60.29,
        "base": None,
        "truncation": None,
        "judge": None,
        "note": "四窗口 every-window random control 的独立对照组",
    },
}

# 口径混用的典型数值指纹（用于自动告警）
FORBIDDEN_MIXES: list[dict] = [
    {"left": 61.05, "right": 58.16,
     "reason": "Table 7 与 Table 11 相减得到 2.89 是伪增益；两者评分口径不同"},
    {"left": 61.05, "right": 54.08,
     "reason": "Table 7 的 A-RSI 与 Table 11 的 base 混用"},
    {"left": 58.16, "right": 57.77,
     "reason": "Table 11 的 A-RSI 与 Table 7 的 St 混用"},
]


# ---------------------------------------------------------------------------
# lint
# ---------------------------------------------------------------------------
def _present(report: dict, field: str) -> bool:
    v = report.get(field)
    if v is None:
        return False
    if isinstance(v, (dict, list, tuple, set)):
        return len(v) > 0
    if isinstance(v, str):
        return bool(v.strip())
    return True


def lint_report(report: dict[str, Any]) -> dict:
    """对一份「机器可读报告」做规范检查。

    返回 violations（硬性缺失）、warnings（口径风险）、passed、grade。
    grade: compliant / warn / noncompliant
    """
    violations, warnings, ok = [], [], []
    for req in REQUIREMENTS:
        if _present(report, req["field"]):
            ok.append(req["id"])
        else:
            violations.append({"id": req["id"], "source": req["source"],
                               "field": req["field"],
                               "label": req["label"],
                               "check": req["check"]})

    # B3 细化：至少两个预算
    g = report.get("gain_by_output_limit")
    if isinstance(g, dict) and len(g) < 2:
        violations.append({"id": "B3", "source": "Appendix B",
                           "field": "gain_by_output_limit",
                           "label": "≥2 个输出预算的增益",
                           "check": f"只给了 {len(g)} 档：{list(g)}"})

    # B1 细化：base 必须按预算对齐
    b = report.get("base_at_same_relaxed_limit")
    if isinstance(b, dict) and isinstance(g, dict):
        missing = [k for k in g if k not in b]
        if missing:
            violations.append({"id": "B1", "source": "Appendix B",
                               "field": "base_at_same_relaxed_limit",
                               "label": "同预算 base 对齐",
                               "check": f"预算档 {missing} 缺同预算 base"})

    # B2 细化：每个臂都要有截断率
    t = report.get("truncation_rate_per_arm")
    arms = report.get("arms_reported")
    if isinstance(t, dict) and isinstance(arms, (list, tuple)):
        missing = [a for a in arms if a not in t]
        if missing:
            violations.append({"id": "B2", "source": "Appendix B",
                               "field": "truncation_rate_per_arm",
                               "label": "每臂截断率",
                               "check": f"缺截断率的臂：{missing}"})

    # 口径标注
    ctx = report.get("scoring_context")
    if ctx and ctx not in SCORING_CONTEXTS:
        warnings.append({"id": "S3", "kind": "unknown_context",
                         "detail": f"未登记的口径 {ctx!r}，请在报告中自述定义"})
    if not ctx and ("reported_value" in report):
        warnings.append({"id": "S3", "kind": "context_missing",
                         "detail": "报告了数值却未声明评分口径"})

    # 混用检测：报告里若同时出现两个互斥口径的数值
    rv = report.get("reported_values")
    if isinstance(rv, (list, tuple, set)):
        vals = {float(v) for v in rv}
        for mix in FORBIDDEN_MIXES:
            if mix["left"] in vals and mix["right"] in vals:
                warnings.append({"id": "S3", "kind": "scoring_context_mix",
                                 "detail": mix["reason"],
                                 "left": mix["left"], "right": mix["right"]})

    # 单次运行却被写成显著
    if report.get("runs_per_arm") == 1 and report.get("claims_significance"):
        violations.append({"id": "S1", "source": "§31 / Appendix P",
                           "field": "claims_significance",
                           "label": "单次运行不得宣称显著",
                           "check": "Each policy arm was trained once；"
                                    "等级应为『探索性』"})

    grade = ("noncompliant" if violations else
             "warn" if warnings else "compliant")
    return {"grade": grade, "passed": ok, "violations": violations,
            "warnings": warnings,
            "n_requirements": len(REQUIREMENTS),
            "n_passed": len(ok), "n_violations": len(violations),
            "n_warnings": len(warnings),
            "appendix_b_quote": APPENDIX_B_QUOTE}


def demo_pair() -> dict:
    """坏报告 vs 合规报告：演示 lint 真的能拦住前轮踩过的坑。"""
    bad = {
        "title": "A-RSI 复现（草稿）",
        "reported_value": 61.05,
        "reported_values": [61.05, 58.16],      # 混用两个口径
        "gain_by_output_limit": {"8192": 3.27},  # 只有一档
        "base_at_same_relaxed_limit": {"4096": 54.08},  # 与 8192 不对齐
        "truncation_rate_per_arm": {"A-RSI": 0.0416},   # 漏了其它臂
        "arms_reported": ["St", "No-Refresh", "Frontier", "Periodic",
                          "Continuous", "A-RSI"],
        "runs_per_arm": 1,
        "claims_significance": True,             # 单次运行却宣称显著
    }
    good = {
        "title": "A-RSI 复现（规范稿）",
        "scoring_context": "Table 7 / 十一基准 format-corrected",
        "reported_value": 61.05,
        "reported_values": [61.05, 57.77, 59.59, 59.89, 60.64],
        "gain_by_output_limit": {"4096": 2.91, "8192": 3.27,
                                 "16384": 3.31},
        "base_at_same_relaxed_limit": {"4096": 54.08, "8192": 56.08,
                                       "16384": 56.16},
        "truncation_rate_per_arm": {
            "St": 0.1434, "No-Refresh": "N/A (halted at S31)",
            "Frontier": 0.0814, "Periodic": 0.1033,
            "Continuous": 0.0844, "A-RSI": 0.0416},
        "arms_reported": ["St", "No-Refresh", "Frontier", "Periodic",
                          "Continuous", "A-RSI"],
        "runs_per_arm": 1,
        "claims_significance": False,
        "fresh_task_budget": {"A-RSI": 800, "Frontier": 800,
                              "Periodic": 1200, "Continuous": 3200},
        "independent_judge": {"LJ_St": 54.83, "LJ_A_RSI": 59.54,
                              "sentinel_items": 114},
        "health_gate_log": {"min_normal_steps": 97,
                            "no_refresh_halted_at": "S31"},
    }
    lb, lg = lint_report(bad), lint_report(good)
    return {"bad_report": bad, "bad_lint": lb,
            "good_report": good, "good_lint": lg,
            "demonstrates": [
                "拦住 Table 7 / Table 11 口径混用",
                "拦住只报一个预算的增益",
                "拦住 base 与增益档位不对齐",
                "拦住漏报某些臂的截断率",
                "拦住单次运行宣称显著",
            ]}


def checklist_md() -> str:
    lines = ["| 编号 | 一手来源 | 必报项 | 检查方式 |", "|---|---|---|---|"]
    for r in REQUIREMENTS:
        lines.append(f"| {r['id']} | {r['source']} | {r['label']} | "
                     f"{r['check']} |")
    t7 = PAPER["table7"].value
    lines += [
        "",
        "**评分口径对照（不可混用）**：",
        "",
        "| 口径 | 代表数值 | 说明 |",
        "|---|---:|---|",
    ]
    for k, v in SCORING_CONTEXTS.items():
        lines.append(f"| {k} | {v['example_value']} | {v['note']} |")
    lines += [
        "",
        f"> {APPENDIX_B_QUOTE}",
        "",
        f"Table 7 一手：St LJ {t7['St'][1]} / 截断 {t7['St'][2]}% / "
        f"{t7['St'][3]}；A-RSI LJ {t7['A-RSI'][4]} / 截断 "
        f"{t7['A-RSI'][5]}% / {t7['A-RSI'][6]}。",
        "",
        "**等级**：`compliant` 全通过；`warn` 仅口径告警；"
        "`noncompliant` 有硬性缺失，不得进入正式结论表。",
    ]
    return "\n".join(lines)
