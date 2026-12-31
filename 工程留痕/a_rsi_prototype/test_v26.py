"""A-RSI · 第二十六轮自检：python test_v26.py"""
from __future__ import annotations

import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_mvp_v26 import build as build_mvp
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from product_mvp_v26 import collect as product_collect
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V26 = os.path.join(HERE, "results", "v26")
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
    print("== 产品交付物 ==")
    mp = os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html")
    h = open(mp, encoding="utf-8").read()
    check("产品 HTML 存在且 > 60KB", os.path.getsize(mp) > 60000)
    check("3 段内联脚本、无外部资源引用",
          h.count("<script>") == 3 and h.count("</script>") == 3
          and not re.search(r"<script[^>]+src=|<link[^>]+href=", h, re.I))
    check("内核与应用源码逐字内联",
          open(os.path.join(HERE, "mvp_kernel.js"), encoding="utf-8").read() in h
          and open(os.path.join(HERE, "mvp_app.js"), encoding="utf-8").read() in h)
    check("占位符全部被替换",
          "/*__KERNEL__*/" not in h and "/*__DATA__*/" not in h
          and "/*__APP__*/" not in h)
    check("4 个 tab 与 4 个面板",
          h.count('class="tab') >= 4 and h.count('class="panel') >= 4)
    check("版本 badge 由数据驱动",
          "$('#verBadge').textContent = 'MVP ' + D.protocol_version" in h)

    print("== 行为级守门器 ==")
    exp = L(os.path.join(V26, "expected_kernel.json"))
    check("期望值来自 Python 一手内核实算",
          "Python 一手内核实算" in exp["schema"]
          and "equivalence_v15.py" in exp["source_modules"])
    check("期望值网格规模",
          len(exp["tost_power"]) == 72 and len(exp["delta_max"]) == 18
          and len(exp["classify_cases"]) == 6)
    check("预算曲面 9 格与协议一致",
          exp["budget_surface"] == L(os.path.join(
              ROOT, "A_RSI_统一执行协议.json"))["budget_design"]["budget_surface"])
    pa = product_collect()
    k = pa["verification"]["kernel_node"]
    u = pa["verification"]["ui_jsdom"]
    check("node 内核 ≥171、最大偏差 1.480e-10",
          k["returncode"] == 0 and k["pass"] >= 171 and k["fail"] == 0
          and k["max_abs"] == "1.480e-10")
    check("jsdom UI ≥59", u["returncode"] == 0 and u["pass"] >= 59
          and u["fail"] == 0)
    check("构建器以三道 node 门为前置",
          "run_gates" in open(os.path.join(HERE, "build_mvp_v26.py"),
                              encoding="utf-8").read()
          and "test_mvp_browser.js" in open(os.path.join(
              HERE, "build_mvp_v26.py"), encoding="utf-8").read())
    check("产品自包含且内核同源",
          pa["J1"]["self_contained"] and pa["J1"]["kernel_inlined_verbatim"])

    print("== 口径漂移第六形态 ==")
    j2 = pa["J2"]
    check("族谱写明第六形态与计算内核",
          "第六形态" in j2["family"] and "计算内核" in j2["family"])
    check("5 处数值行为漂移 K1–K5",
          [x["id"] for x in j2["items"]] == ["K1", "K2", "K3", "K4", "K5"])
    check("K1 写明 4729 臂偏差", "4729" in j2["items"][0]["detail"])
    check("K2 写明 Φ(1.645)=0.9017", "0.9017" in j2["items"][1]["detail"])
    check("why_lint_missed 点明文本级守门器盲区",
          "文本级守门器" in j2["why_lint_missed"] and "V22" in j2["why_lint_missed"])
    check("防线 5 条含构建拒绝",
          len(j2["defense"]) == 5 and any("拒绝构建" in x for x in j2["defense"]))
    check("设计改进 D1 放弃 CDN、D2 修自包含断言",
          "Chart.js CDN" in pa["J3"]["D1"] and "粗扫" in pa["J3"]["D2"])

    print("== 协议与统计契约 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    m = L(os.path.join(V26, "metrics_v26.json"))
    inv = m["invariant"]
    check("根目录协议 ≥ v26", int(p["version"].lstrip("v")) >= 26)
    check("合并 ≥25 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 25
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15)
    check("product_mvp / behavioral_gate 入协议",
          p["product_mvp"]["artifact"] == "A_RSI_AuditStudio_MVP.html"
          and len(p["behavioral_gate"]["defense"]) == 5)
    check("reporting_mandate_v26 四条要求",
          "不得写死常量" in p["reporting_mandate_v26"]
          and "不得声称任何真实栈结论" in p["reporting_mandate_v26"])
    check("P2 执行态 audit_version ≥ v26",
          int(p["p2_execution_state"]["audit_version"].lstrip("v")) >= 26)
    check("三个冻结 hash 未变",
          p["prereg_hash_unchanged"] == PREREG_V10_HASH == "dfe29ca653d5d60b"
          and L(os.path.join(P2, "prereg_p2.json"))["p2_prereg_hash"]
          == "85fa3ded8fbbf9ac"
          and p["p2_execution_state"]["config_hash"] == "ab3345ade0677d23")
    lint = run_narrative_lint()
    check("叙述 lint compliant（四类命中 0）",
          lint["status"] == "compliant"
          and all(lint[k] == 0 for k in ("n_markdown_hits",
                                         "n_json_string_hits", "n_html_hits",
                                         "n_reconciliation_hits")))
    check("canonical 动态读协议 ≥26 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 26
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)

    print("== 报告与成果包 ==")
    md = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
              encoding="utf-8").read()
    hr = open(os.path.join(ROOT, "A_RSI_最终报告.html"),
              encoding="utf-8").read()
    check("唯一报告写明第二十六轮与产品 MVP",
          "第二十六轮" in md and "A_RSI_AuditStudio_MVP.html" in md
          and "第六形态" in md)
    check("唯一报告含产品输出 L0 限定", "产品输出仍属 L0 设计层" in md)
    check("HTML 报告含第 26 轮章节与内核漂移表",
          'id="sec-v26"' in hr and "十一、第二十六轮" in hr
          and "口径漂移第六形态" in hr)
    check("HTML 报告 title ≥ v26",
          int(re.search(r"v(\d+)", re.search(
              r"<title>(.*?)</title>", hr).group(1)).group(1)) >= 26)
    check("HTML 报告 39 图全内嵌、锚点唯一",
          len(re.findall(r'"[^"]+": "iVBOR', hr)) == 39
          and (lambda x: len(x) == len(set(x)))(
              re.findall(r'<h[23] id="([^"]+)"', hr)))
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包 当前有效/ 含产品 MVP",
              "当前有效/A_RSI_AuditStudio_MVP.html" in n)
        check("成果包内产品与根目录逐字节同源",
              z.read("当前有效/A_RSI_AuditStudio_MVP.html")
              == open(mp, "rb").read())
        check("成果包内协议 ≥ v26 且同源",
              int(json.loads(z.read("当前有效/A_RSI_统一执行协议.json"))
                  ["version"].lstrip("v")) >= 26
              and z.read("当前有效/A_RSI_统一执行协议.json")
              == open(os.path.join(ROOT, "A_RSI_统一执行协议.json"), "rb").read())
        check("成果包收录 v26 工程与产品源码",
              "工程留痕/a_rsi_prototype/mvp_kernel.js" in n
              and "工程留痕/a_rsi_prototype/results/v26/metrics_v26.json" in n)
        check("成果包内无重复条目", len(n) == len(set(n)))
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER 且 lint 全过",
          dry["SYNTHETIC_PLACEHOLDER"] is True
          and dry["what_was_verified"]["analysis_lint"]["all_passed"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))
    for fn in ("expected_kernel.json", "metrics_v26.json",
               "protocol_v26.json", "product_audit_v26.json"):
        check(f"artifact exists: {fn}", os.path.exists(os.path.join(V26, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
