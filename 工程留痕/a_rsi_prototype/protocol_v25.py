"""A-RSI · 第二十五轮：协议 v25（冻结原点核验，统计契约零变更、零加门）

由 `prereg_reconciliation_v25.py` 驱动。前二十四轮的「零变更」是
**v(N) 对 v(N−1) 的链式断言**，只比 15 个契约字段；从没以冻结原点
`prereg_p2.json` 为基准做端到端叙述对照：

  K1 冻结预注册里 P5/P7 与当前协议冲突、P6 已取代、P3 需限定，
     v16 口径被 hash 永久锁住（R3 漂移第五形态：冻结文件内部）
  K2 链式断言与 lint 都不覆盖冻结文件的叙述字段（排除本身正确，缺冲突登记）
  K4 协议 delivery_audit_v24 内嵌运行时当前态 ⇒ 成果包与根目录 DIFF
     （J4 第二实例）

v25 **不改冻结文件**（三个 hash 不变），登记三分类取代清单；
并把 delivery_audit_v24 换为静态基线态，使协议跨文件确定性构建。

**5 条 decision_rules、6 格判定分区、15 个冻结字段、20 条 pre-flight、
24 条 lint、三个 hash 全部未改。**
"""
from __future__ import annotations

import copy
import json
import os

from audit_v18 import assert_statistical_contract_unchanged
from delivery_audit_v24 import AUDIT_BASELINE
from prereg_reconciliation_v25 import ITEMS, collect as recon_collect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")


def static_delivery_audit() -> dict:
    """K4 修法：协议里只存冻结基线 + 静态 finding/fix，不存运行时当前态。

    运行时当前态由 `results/v24/metrics_v24.html_report` 单独记录。
    """
    b = AUDIT_BASELINE
    return {
        "scope": "交付载体完整性、版本同步与图文覆盖（冻结基线态，确定性）",
        "baseline_captured_at": b["captured_at"],
        "baseline": b,
        "J1_finding": (
            "第 22 轮的自包含 HTML 报告（2.8 MB）从未进入成果包；"
            "打包清单只收 .md/.json/.zip/.png，用户拿到的包里只有 Markdown。"),
        "J2_finding": (
            "HTML 的 title 仍标 v22 · 唯一对外口径、10 个关键锚点缺 8 个；"
            "V23 lint 对 .html 完全无覆盖 —— R3 漂移第四形态（交付层）。"),
        "J3_finding": (
            "根目录 39 张证据图只内嵌 9 张（23.1%），图文并茂不达标。"),
        "J4_finding": (
            "审计证据本身会被幂等重跑覆写，须冻结基线快照。"),
        "fixes": [
            "把 HTML 报告列入成果包 当前有效/ 顶层",
            "重建 HTML 为当前有效版（39 图全内嵌、5 组内联可视化）",
            "V23 lint 增加 scan_html_text() 扫 HTML 可见文本",
            "冻结 AUDIT_BASELINE；协议不内嵌运行时当前态（v25 K4）",
        ],
        "current_state_source": "a_rsi_prototype/results/v24/metrics_v24.json :: html_report",
        "deterministic": True,
    }


def build_protocol_v25(rc: dict) -> dict:
    v24 = json.load(open(os.path.join(R, "v24", "protocol_v24.json"),
                         encoding="utf-8"))
    p = copy.deepcopy(v24)
    p["schema"] = ("A-RSI consolidated execution protocol v25 / 当前有效版"
                   "（冻结预注册端到端原点核验）")
    p["version"] = "v25"
    base = [x for x in v24["consolidates"]
            if "原点核验" not in x and "v25" not in x]
    p["consolidates"] = base + [
        "A_RSI_最终报告.md / .html（v25 冻结原点核验章节）",
        "a_rsi_prototype/prereg_reconciliation_v25.py（原点核验 CLI）",
    ]
    p["all_prior_amendments_still_valid"] = True

    # K4：把运行时内嵌态换成静态基线态（此后协议跨文件确定性）
    p["delivery_audit_v24"] = static_delivery_audit()

    k1 = rc["K1"]
    p["prereg_reconciliation"] = {
        "schema": "冻结预注册 → 当前有效协议 三分类取代清单",
        "prereg_hash": k1["prereg_hash"],
        "prereg_version": k1["prereg_version"],
        "protocol_version": "v25",
        "n_items": k1["n_items"], "counts": k1["counts"],
        "conflict_ids": k1["conflict_ids"],
        "superseded_ids": k1["superseded_ids"],
        "items": k1["items"],
        "finding": k1["finding"],
        "family": k1["family"],
    }
    p["frozen_origin_policy"] = {
        "rule": k1["policy"],
        "must_not": [
            "改写 prereg_p2.json 以消除过期叙述",
            "把冻结文件的 v16 叙述当作当前有效执行口径",
            "以「hash 未变 / diffs=0」推断冻结叙述仍然可执行",
        ],
        "authority": "冲突以当前有效协议为准；取代关系由 prereg_reconciliation 登记",
        "lint_rule": (
            "V23 lint 不扫描冻结文件（保持排除、不改 hash）；"
            "改由 `scan_reconciliation_coverage()` 断言清单覆盖全部 16 条"
            "且在冻结文件改动时报警"),
    }
    p["chain_assertion_blind_spot"] = {
        "source": rc["K2"],
        "rule": "assert_statistical_contract_unchanged 只做 v(N) 对 v(N−1) 的"
                "15 字段链式比较；v25 起另附端到端原点对照，二者互补不互替",
    }
    p["deterministic_build"] = {
        "source": rc["K4"],
        "status": "fixed_in_v25",
        "rule": "协议不得内嵌运行时文件系统当前态；当前态由 results/v*/metrics_*.json 记录",
        "check": "成果包 当前有效/ 协议须与根目录协议逐字节同源",
    }
    p["reporting_mandate_v25"] = (
        "① 引用冻结预注册叙述时须标注 prereg_reconciliation 的状态与取代轮次；"
        "② 不得把 hash 未变 / diffs=0 表述成「预注册全部条款仍可执行」；"
        "③ 报告须写明 16 条对照中 2 冲突 / 1 取代 / 1 需限定；"
        "④ 冻结文件、三个 hash、15 个契约字段一律不动")
    p["audit_v25"] = {
        "scope": "冻结原点端到端核验、链式断言盲区、协议确定性构建",
        "n_findings": 3, "findings": rc["findings"],
        "n_preflight": 20, "n_lint": 24,
        "note": "零加门：改登记与构建方式，不改判定分支、不加检查项计数、不改写冻结文件",
    }
    p["p2_execution_state"]["audit_version"] = "v25"
    p["preflight_check_count"] = 20
    p["reporting_checklist_count"] = 24
    inv = assert_statistical_contract_unchanged(v24, p)
    p["statistical_contract"] = inv
    p["discipline"] = (
        "v25 相对 v24：统计契约逐字段零变更（15 字段 diffs=0）；"
        "5 条 decision_rules 文字与 6 格判定分区未改；"
        "P2 冻结预注册不改写、hash 85fa3ded8fbbf9ac 不变、"
        "prereg_v10 hash dfe29ca653d5d60b 不变、配置快照 ab3345ade0677d23 不变；"
        "零加门（20 pre-flight / 24 lint 不变）；"
        "v1–v24 工程文件与历史 JSON 留痕；"
        "唯一对外口径为 A_RSI_最终报告.md 与 A_RSI_最终报告.html（同源双形态）；"
        "协议改为确定性静态构建。")
    return p


def collect() -> dict:
    rc = recon_collect()
    p = build_protocol_v25(rc)
    return {"reconciliation": rc, "protocol": p,
            "invariant": p["statistical_contract"]}
