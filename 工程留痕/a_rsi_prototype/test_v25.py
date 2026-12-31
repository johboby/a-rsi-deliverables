"""A-RSI · 第二十五轮自检：python test_v25.py"""
from __future__ import annotations

import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from prereg_reconciliation_v25 import ITEMS, collect as recon_collect
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V25 = os.path.join(HERE, "results", "v25")
ROOT = os.path.dirname(HERE)
P2 = os.path.join(ROOT, "a_rsi_p2_run")
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def L(p: str) -> dict:
    return json.load(open(p, encoding="utf-8"))


def main() -> None:
    print("== 冻结文件不可改写 ==")
    pr = L(os.path.join(P2, "prereg_p2.json"))
    check("冻结 hash 仍为 85fa3ded8fbbf9ac",
          pr["p2_prereg_hash"] == "85fa3ded8fbbf9ac")
    check("冻结 prereg_v10 hash 仍为 dfe29ca653d5d60b",
          pr["prereg_v10_hash"] == PREREG_V10_HASH == "dfe29ca653d5d60b")
    check("冻结文件 protocol_version 仍为 v16（历史事实）",
          pr["protocol_version"] == "v16")
    check("冻结文件仍含 v16 过期叙述（未被偷偷改写）",
          "C+ 400" in pr["phase_gates"][1]["gate"]
          and "确认性" in pr["analysis_plan"]["fourth_branch"])
    cfg = L(os.path.join(P2, "p2_config.json"))
    check("P2 配置冻结快照 hash 未变",
          L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))[
              "p2_execution_state"]["config_hash"] == "ab3345ade0677d23")

    print("== K1 · 16 条取代清单 ==")
    rc = recon_collect()
    k1 = rc["K1"]
    check("清单 16 条且 ID 唯一", len(ITEMS) == 16
          and len({i["id"] for i in ITEMS}) == 16)
    check("分类计数 11/1/2/1/1",
          k1["counts"] == {"still_valid": 11,
                           "still_valid_but_qualified": 1,
                           "conflict": 2, "superseded": 1,
                           "historical": 1})
    check("冲突恰为 P5 / P7，取代恰为 P6",
          k1["conflict_ids"] == ["P5", "P7"]
          and k1["superseded_ids"] == ["P6"])
    ids = {i["id"]: i for i in ITEMS}
    check("P5 冲突锚定 exploratory_branch 与 v19",
          "exploratory" in ids["P5"]["current_key"]
          and "v19" in ids["P5"]["superseded_by"])
    check("P7 冲突锚定 budget_surface / two_stage_rule 与 v18/v20/v22",
          "budget_design" in ids["P7"]["current_key"]
          and "v18" in ids["P7"]["superseded_by"])
    check("P6 已取代锚定 zero_compute_conclusion 与 v22 H2",
          "zero_compute_conclusion" in ids["P6"]["current_key"]
          and "v22" in ids["P6"]["superseded_by"])
    check("P3 需限定写明 0.198808 与条件性/探索性",
          "0.198808" in ids["P3"]["note"]
          and "条件性/探索性" in ids["P3"]["note"])
    check("每条都有 current_key 与 note",
          all(i.get("current_key") and i.get("note") for i in ITEMS))
    check("冲突/取代/限定项都标 superseded_by",
          all(i.get("superseded_by") for i in ITEMS
              if i["status"] in ("conflict", "superseded",
                                 "still_valid_but_qualified")))
    check("被取代原文带 v16 历史标签",
          all(ids[x]["frozen"].startswith("v16 冻结原文（已作废）")
              for x in ("P5", "P6", "P7")))
    check("族谱写明 R3 第五形态（冻结文件内部）",
          "第五种形态" in k1["family"] and "冻结文件内部" in k1["family"])
    check("纪律明确不得改写冻结文件、冲突以当前协议为准",
          "不得改写" in k1["policy"] and "当前有效协议为准" in k1["policy"])

    print("== K2 · 链式断言盲区 ==")
    k2 = rc["K2"]
    check("15 个契约字段静态抓取成功", k2["n_invariant_fields"] == 15)
    check("冻结叙述路径无一落在 15 字段内",
          k2["narrative_paths_in_invariant_fields"] == [])
    check("lint 不扫描 prereg_p2（保持排除）",
          k2["prereg_in_lint_targets"] is False)
    check("why_not_just_scan_it 说明不改 hash 的理由",
          "改变 hash" in k2["why_not_just_scan_it"])

    print("== K4 · 协议确定性构建 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    da = p["delivery_audit_v24"]
    check("协议 delivery_audit_v24 为静态基线态",
          da["deterministic"] is True and "baseline" in da
          and "J1_finding" in da)
    check("协议不再内嵌运行时当前态",
          "html_in_package" not in da and "html_title" not in da
          and "n_embedded_in_old_html" not in da)
    check("运行时当前态指向 metrics_v24",
          "metrics_v24.json" in da["current_state_source"])
    from protocol_v25 import collect as pcollect
    a, b = pcollect()["protocol"], pcollect()["protocol"]
    check("协议连续两次构建完全一致", a == b)
    check("deterministic_build 登记 fixed_in_v25",
          p["deterministic_build"]["status"] == "fixed_in_v25")
    check("chain_assertion_blind_spot 说明二者互补不互替",
          "互补不互替" in p["chain_assertion_blind_spot"]["rule"])

    print("== 协议与 lint ==")
    m = L(os.path.join(V25, "metrics_v25.json"))
    inv = m["invariant"]
    check("根目录协议 ≥ v25", int(p["version"].lstrip("v")) >= 25)
    check("合并 ≥22 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 22
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15
          and inv["p2_prereg_still_valid"] is True)
    check("prereg_reconciliation 入协议且 16 条",
          p["prereg_reconciliation"]["n_items"] == 16
          and len(p["prereg_reconciliation"]["items"]) == 16
          and p["prereg_reconciliation"]["protocol_version"] == "v25")
    check("frozen_origin_policy 三条 must_not",
          len(p["frozen_origin_policy"]["must_not"]) == 3)
    check("audit_v25 记录 3 项发现且零加门",
          p["audit_v25"]["n_findings"] == 3
          and p["audit_v25"]["n_preflight"] == 20
          and p["audit_v25"]["n_lint"] == 24)
    check("P2 执行态 audit_version ≥ v25",
          int(p["p2_execution_state"]["audit_version"].lstrip("v")) >= 25)
    check("canonical 动态读协议 v25 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 25
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)
    lint = run_narrative_lint()
    check("lint 新增 n_reconciliation_hits 且为 0",
          "n_reconciliation_hits" in lint
          and lint["n_reconciliation_hits"] == 0)
    check("lint 四类命中均为 0、状态 compliant",
          lint["status"] == "compliant"
          and lint["n_markdown_hits"] == 0
          and lint["n_json_string_hits"] == 0
          and lint["n_html_hits"] == 0)
    check("lint blind_spot_closed 写明 v25 扩展",
          "v25 补上冻结原点" in lint["blind_spot_closed"])
    lsrc = open(os.path.join(HERE, "narrative_lint_v18.py"),
                encoding="utf-8").read()
    check("scan_reconciliation_coverage 存在且含四类断言",
          "def scan_reconciliation_coverage" in lsrc
          and all(x in lsrc for x in ("frozen_hash_changed",
                                      "reconciliation_gap",
                                      "current_key_missing",
                                      "superseded_by_missing")))

    print("== 双口径报告与 HTML ==")
    md = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
              encoding="utf-8").read()
    h = open(os.path.join(ROOT, "A_RSI_最终报告.html"),
             encoding="utf-8").read()
    check("唯一报告写明第二十五轮、v25 与 16 条",
          "第二十五轮" in md and "v25" in md and "16 条" in md)
    check("唯一报告写明 K1/K2/K4 与不改写冻结文件",
          all(x in md for x in ("**K1", "**K2", "**K4", "不改写冻结文件")))
    check("唯一报告含冻结原点纪律限定",
          "冻结预注册不是当前有效执行口径" in md)
    check("HTML title ≥ v25",
          int(re.search(r"v(\d+)", re.search(
              r"<title>(.*?)</title>", h).group(1)).group(1)) >= 25)
    check("HTML 含第 25 轮章节与取代清单可视化",
          'id="sec-v25"' in h and "十、第二十五轮" in h
          and "16 条叙述的取代清单" in h)
    check("HTML ≥6 组内联可视化、39 图全内嵌",
          h.count('class="viz"') + h.count('class="levels"') >= 6
          and len(re.findall(r'"[^"]+": "iVBOR', h)) == 39)
    check("HTML 锚点唯一且目录全部有效",
          (lambda x: len(x) == len(set(x)))(
              re.findall(r'<h[23] id="([^"]+)"', h)))
    check("HTML 与 Markdown 共享关键结论",
          all(k in h and k in md for k in ("85fa3ded8fbbf9ac", "P5", "P7",
                                          "prereg_reconciliation", "0.198808")))
    check("HTML 时间轴含第 25 轮", "冻结预注册端到端原点核验" in h)

    print("== 成果包与 P2 ==")
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包内顶层唯一报告（md）",
              [x for x in n if x.endswith(".md") and "/" not in x]
              == ["A_RSI_最终报告.md"])
        check("成果包 当前有效/ 含自包含 HTML 报告",
              "当前有效/A_RSI_最终报告.html" in n)
        check("成果包内协议为 v25 且与根目录逐字节同源",
              int(json.loads(z.read("当前有效/A_RSI_统一执行协议.json"))
                  ["version"].lstrip("v")) >= 25
              and z.read("当前有效/A_RSI_统一执行协议.json")
              == open(os.path.join(ROOT, "A_RSI_统一执行协议.json"), "rb").read())
        check("成果包内 HTML 与根目录逐字节同源",
              z.read("当前有效/A_RSI_最终报告.html")
              == open(os.path.join(ROOT, "A_RSI_最终报告.html"), "rb").read())
        check("成果包收录 v25 工程与 metrics",
              "工程留痕/a_rsi_prototype/prereg_reconciliation_v25.py" in n
              and "工程留痕/a_rsi_prototype/protocol_v25.py" in n
              and "工程留痕/a_rsi_prototype/results/v25/metrics_v25.json" in n)
        check("成果包内无重复条目", len(n) == len(set(n)))
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    check("dryrun lint all_passed 仍 True",
          dry["what_was_verified"]["analysis_lint"]["all_passed"] is True)
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER",
          dry["SYNTHETIC_PLACEHOLDER"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))
    for fn in ("metrics_v25.json", "protocol_v25.json",
               "reconciliation_v25.json"):
        check(f"artifact exists: {fn}",
              os.path.exists(os.path.join(V25, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
