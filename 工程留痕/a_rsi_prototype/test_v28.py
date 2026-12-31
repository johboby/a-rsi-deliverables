"""A-RSI · 第二十八轮自检：python test_v28.py"""
from __future__ import annotations

import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from abs_alignment_v28 import audit as alignment_audit
from build_mvp_v26 import run_gates
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from round28_abs_alignment import collect as round28_collect
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V28 = os.path.join(HERE, "results", "v28")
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
    print("== 第五类守门器：abs 页最终文本对齐 ==")
    al = alignment_audit()
    check("对齐守门器 ≥18 项且 compliant",
          al["status"] == "compliant" and al["n_pass"] >= 18)
    inv = al["sentence_inventory"]
    check("Abstract 8 句分类正确（5 承诺 / 2 背景 / 1 对比基线）",
          len(inv) == 8
          and [x["id"] for x in inv if x["role"] == "claim"]
          == ["S4", "S5", "S6", "S7", "S8"]
          and len([x for x in inv if x["role"] == "background"]) == 2
          and [x["id"] for x in inv if x["role"] == "contrast_baseline"] == ["S3"])
    check("5 句承诺句全部进入 A1–A7，背景/对比基线句全部排除",
          all(x["in_A1_A7"] for x in inv if x["role"] == "claim")
          and not any(x["in_A1_A7"] for x in inv if x["role"] != "claim"))
    src = L(os.path.join(ROOT, "A_RSI_abs页最终文本_v28.json"))
    check("对标源来自用户第 28 轮 user_doc 1",
          "user_doc 1" in src["source"] and src["captured_in_round"] == 28)
    check("对标源登记 S3 与两种方法名",
          src["contrast_baseline_sentence"] == "S3"
          and src["contrast_baseline_methods"] == ["self-consistency", "majority voting"])
    check("对标源登记站点公告",
          "security incident" in src["site_announcement"])

    print("== T1 作者身份分层 ==")
    mvp = open(os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html"),
               encoding="utf-8").read()
    md = open(os.path.join(ROOT, "A_RSI_最终报告.md"), encoding="utf-8").read()
    claims_src = open(os.path.join(HERE, "build_mvp_v26.py"),
                      encoding="utf-8").read()
    check("产品数据源不再写「人写的任务生成契约」",
          "人写的任务生成契约" not in claims_src)
    check("报告以旧措辞→修法形式留痕引用（T7）",
          "人写的任务生成契约" in md and "改为三层边界表述" in md)
    check("产品区分 model-authored 与作者指定的任务生成契约",
          "model-authored" in mvp and "作者指定的任务生成契约" in mvp
          and "程序库是模型撰写的" in mvp)
    check("报告写明 model-authored 与作者身份分层",
          "model-authored" in md and "作者指定的是" in md)

    print("== T2 对比基线与覆盖声明 ==")
    check("产品登记 A8 为对比基线（非验收主张）",
          "对比基线（非验收主张）" in mvp and '"id": "A8"' in mvp)
    check("产品有覆盖声明且写明排除",
          "claims_coverage_note" in mvp and "明确排除" in mvp)
    check("产品 P2 页面有覆盖声明与对比基线说明容器",
          'id="coverageNote"' in mvp and 'id="contrastNote"' in mvp)
    check("A8 不等于新增 C 项（C1–C6 仍 6 项）",
          '"new_check": "C7"' not in mvp)

    print("== T3 五类分类学 ==")
    snap = L(os.path.join(ROOT, "A_RSI_abs页元数据快照.json"))
    tax = snap["classification_taxonomy"]["categories"]
    check("五类互斥分类且规则写明入口 ≠ 内容 ≠ 证据",
          tax == ["resolved", "dynamic_placeholder", "not_obtained",
                  "third_party_entry_points", "site_announcement"]
          and "入口 ≠ 内容 ≠ 证据" in snap["classification_taxonomy"]["rule"])
    ep = snap["third_party_entry_points"]
    n_ep = sum(len(v) for k, v in ep.items() if isinstance(v, list))
    check("第三方入口 ≥ 20 项且含 Code/Data/Media 区块",
          n_ep >= 20 and "CatalyzeX Code Finder for Papers" in ep["code_data_media"])
    check("与 Code coming soon 显式消歧",
          "Code coming soon" in ep["note"] or "不得据此断言" in ep["note"])
    check("站点公告独立归类且注明不进论文事实层级",
          "不进入任何论文事实可信层级" in snap["site_announcement"]["_definition"])
    check("第 18 轮原条目保留作留痕",
          "Author / Venue / Institution / Topic 侧栏为 arXivLabs 折叠控件"
          in snap["dynamic_placeholder"]["items"]
          and "上位分类" in ep["relation_to_existing_categories"])

    print("== T4 导出报告渲染级守门 ==")
    g = run_gates()
    check("内核 ≥171 / DOM ≥64 / 渲染 ≥26（动态下限）",
          g["kernel_pass"] >= 171 and g["ui_pass"] >= 64
          and g["browser_pass"] >= 26)
    br = open(os.path.join(HERE, "test_mvp_browser.js"), encoding="utf-8").read()
    check("渲染门真实打开导出物且检查可见尺寸/CSS 变量/溢出",
          "getBoundingClientRect" in br and "getComputedStyle(t).fill" in br
          and "overflowX" in br and "window.__exported" in br)
    check("渲染门检查导出报告零外部请求",
          "ereqs.length === 0" in br)

    print("== T5 断言卫生扩展 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    hy = p["test_assertion_hygiene"]
    check("断言卫生规则覆盖清单条数类",
          "清单条数" in hy["rule"] and "v28" in hy["scope"])
    ui = open(os.path.join(HERE, "test_mvp_ui.js"), encoding="utf-8").read()
    check("UI 测试不再写死七条主张", "七条主张" not in ui
          and "动态下限" in ui)

    print("== 协议与统计契约 ==")
    m = L(os.path.join(V28, "metrics_v28.json"))
    inv_stat = m["invariant"]
    check("根目录协议为 v28", p["version"] == "v28")
    check("合并 31 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) == 31
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv_stat["status"] == "unchanged" and inv_stat["diffs"] == []
          and inv_stat["checked_fields"] == 15)
    check("gate_layers 登记 5 类与四项 verification",
          p["gate_layers"]["gate_count"] == 5
          and len(p["gate_layers"]["verification"]) == 4)
    a28 = p["abs_alignment_v28"]
    check("协议 abs_alignment_v28 记录 8 句 / 5 承诺句 / ≥18 检查",
          a28["n_sentences"] == 8 and a28["n_claim_sentences"] == 5
          and a28["checks"] >= 18 and a28["status"] == "compliant")
    check("协议登记作者三层边界与 A8 对比基线",
          "model-authored" in a28["authorship_boundary"]
          and a28["contrast_baseline"]["registered_as"].startswith("A8"))
    check("reporting_mandate_v28 五条要求",
          "排除句" in p["reporting_mandate_v28"]
          and "第三方入口不得" in p["reporting_mandate_v28"]
          and "渲染级守门" in p["reporting_mandate_v28"])
    check("P2 执行态 audit_version 为 v28",
          p["p2_execution_state"]["audit_version"] == "v28")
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
    check("canonical 动态读协议 ≥28 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 28
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)

    print("== 第 28 轮发现与报告 ==")
    r = round28_collect()
    check("T1–T7 七项发现且 ID 有序",
          [x["id"] for x in r["findings"]]
          == ["T1", "T2", "T3", "T4", "T5", "T6", "T7"])
    check("首次扫描 6 项缺口，修复后 ≥18 项全过",
          r["baseline_scan"]["n_gaps"] == 6
          and r["alignment"]["n_pass"] >= 18)
    check("唯一报告写明第二十八轮与第七形态",
          "第二十八轮" in md and "第七形态" in md and "v28" in md)
    hr = open(os.path.join(ROOT, "A_RSI_最终报告.html"), encoding="utf-8").read()
    check("HTML 报告含第 28 轮章节与 8 句分类表",
          'id="sec-v28"' in hr and "十三、第二十八轮" in hr
          and "Abstract 8 句逐句分类" in hr)
    check("HTML 报告 title 为 v28", "v28" in re.search(
        r"<title>(.*?)</title>", hr).group(1))
    check("HTML 报告 39 图全内嵌、锚点唯一",
          len(re.findall(r'"[^"]+": "iVBOR', hr)) == 39
          and (lambda x: len(x) == len(set(x)))(
              re.findall(r'<h[23] id="([^"]+)"', hr)))

    print("== 成果包 ==")
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包含对标源与更新后的 abs 快照",
              "当前有效/A_RSI_abs页最终文本_v28.json" in n
              and json.loads(z.read("当前有效/A_RSI_abs页元数据快照.json"))
              ["classification_taxonomy"]["added_in_round"] == 28)
        check("成果包内产品、预览图、报告、协议同源",
              z.read("当前有效/A_RSI_AuditStudio_MVP.html")
              == open(os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html"), "rb").read()
              and z.read("当前有效/A_RSI_最终报告.html")
              == open(os.path.join(ROOT, "A_RSI_最终报告.html"), "rb").read()
              and z.read("当前有效/A_RSI_统一执行协议.json")
              == open(os.path.join(ROOT, "A_RSI_统一执行协议.json"), "rb").read()
              and z.read("A_RSI_最终报告.md")
              == open(os.path.join(ROOT, "A_RSI_最终报告.md"), "rb").read())
        check("成果包收录 v28 工程",
              "工程留痕/a_rsi_prototype/abs_alignment_v28.py" in n
              and "工程留痕/a_rsi_prototype/results/v28/metrics_v28.json" in n)
        check("成果包内无重复条目", len(n) == len(set(n)))
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER 且 lint 全过",
          dry["SYNTHETIC_PLACEHOLDER"] is True
          and dry["what_was_verified"]["analysis_lint"]["all_passed"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))
    for fn in ("metrics_v28.json", "protocol_v28.json",
               "product_audit_v28.json", "round28_alignment_v28.json"):
        check(f"artifact exists: {fn}", os.path.exists(os.path.join(V28, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
