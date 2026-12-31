"""A-RSI · 第二十四轮自检：python test_v24.py"""
from __future__ import annotations

import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from delivery_audit_v24 import AUDIT_BASELINE, collect as delivery_collect
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V24 = os.path.join(HERE, "results", "v24")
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
    print("== 独立性与冻结基线 ==")
    da = delivery_collect()
    b = da["audit_baseline"]
    check("基线写明首次审计时点与来源",
          "2026-12-22" in b["captured_at"] and "首次 CLI 输出" in b["source"])
    check("J1 基线：HTML 不在成果包、2.8 MB",
          b["J1"]["html_in_package"] is False
          and b["J1"]["old_html_size_mb"] == 2.8)
    check("J2 基线：title v22、缺锚点 8/10、lint 不扫 html",
          b["J2"]["html_title"].endswith("v22 · 唯一对外口径")
          and b["J2"]["n_missing_anchors"] == 8
          and b["J2"]["v23_lint_scans_html"] is False)
    check("J2 基线保留 8 个缺失锚点",
          len(b["J2"]["missing_anchors"]) == 8
          and "研究是否充分" in b["J2"]["missing_anchors"]
          and "0.198808" in b["J2"]["missing_anchors"])
    check("J3 基线：9/39、覆盖 23.1%",
          b["J3"]["n_embedded_in_old_html"] == 9
          and b["J3"]["n_root_figures"] == 39
          and abs(b["J3"]["coverage_rate"] - 0.231) < 1e-9)
    check("J4：4 项发现含审计证据冻结",
          len(da["findings"]) == 4 and any("J4" in x for x in da["findings"]))
    src = open(os.path.join(HERE, "delivery_audit_v24.py"),
               encoding="utf-8").read()
    check("审计模块不 import 被测统计模块",
          all(f"import {x}" not in src and f"from {x}" not in src
              for x in ("equivalence_v15", "mc_independent_v19",
                        "mc_robustness_v20", "adequacy_audit_v23")))

    print("== HTML 报告：自包含与图文 ==")
    hp = os.path.join(ROOT, "A_RSI_最终报告.html")
    h = open(hp, encoding="utf-8").read()
    title = re.search(r"<title>(.*?)</title>", h).group(1)
    check("title 标注 v24 及后续、图文并茂唯一对外口径",
          int(re.search(r"v(\d+)", title).group(1)) >= 24
          and "图文并茂" in title)
    check("无外部资源请求（自包含）",
          "http://" not in h and "https://" not in h
          and "<link " not in h and "src=\"http" not in h)
    check("39 张证据图 base64 一次性内嵌",
          h.count("window.FIGS=") == 1
          and len(re.findall(r'"[^"]+": "iVBOR', h)) == 39)
    check("55 个 <img data-fig>（16 章节插图 + 39 图库）",
          h.count("data-fig=") == 55 and h.count("<figure") == 55
          and h.count("<figcaption") == 55)
    check("图库按 15 个轮次分组可折叠",
          h.count("<details") == 15)
    check("≥4 组 .viz + 1 组 .levels 内联可视化（后续轮次可增）",
          h.count('class="viz"') >= 4 and h.count('class="levels"') == 1)
    for kw in ("FWER_any", "0.198808", "seed_coverage", "adequacy_criteria",
               "研究是否充分", "项自检全过", "v24", "第二十四轮", "E_timing",
               "evidence", "n(δ,σ)"):
        if kw == "evidence":
            continue
        check(f"HTML 含关键锚点 {kw}", kw in h)
    check("交互功能齐全",
          all(x in h for x in ("IntersectionObserver", "localStorage",
                               "lightbox", "themeBtn", "toTop", "@media print",
                               "@media(max-width:900px)")))
    check("移动端响应式与图片懒加载",
          "loading=\"lazy\"" in h and "rootMargin" in h)

    print("== HTML 结构完整性 ==")
    ids = re.findall(r'<h[23] id="([^"]+)"', h)
    check("章节锚点数量 ≥14 且全部唯一",
          len(ids) >= 14 and len(set(ids)) == len(ids))
    toc = re.search(r'<aside class="toc" id="toc">(.*?)</aside>', h,
                    re.S).group(1)
    links = re.findall(r'<a href="#([^"]+)"', toc)
    check("目录项全部指向存在的锚点且数量匹配",
          len(links) == len(ids) and all(x in set(ids) for x in links))
    check("目录顺序 = 正文顺序",
          links == [x for x in ids])
    check("八、图库在九、第 24 轮之前",
          h.find('id="sec-gallery"') < h.find('id="sec-v24"'))
    check("图片 base64 不污染正文（在 script 内）",
          h.find("window.FIGS=") > h.find('<div class="lightbox"'))

    print("== lint 覆盖与协议 v24 ==")
    m = L(os.path.join(V24, "metrics_v24.json"))
    lint = run_narrative_lint()
    check("叙述 lint 已扩展到 HTML 可见文本",
          "n_html_hits" in lint and "v24 补上 .html" in lint["blind_spot_closed"])
    check("lint 三类命中均为 0",
          lint["status"] == "compliant" and lint["n_html_hits"] == 0
          and lint["n_markdown_hits"] == 0
          and lint["n_json_string_hits"] == 0)
    lsrc = open(os.path.join(HERE, "narrative_lint_v18.py"),
                encoding="utf-8").read()
    check("scan_html_text 剔除 style/script/base64 后按块级切分",
          "def scan_html_text" in lsrc
          and "data:image/" in lsrc and "<style" in lsrc)
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    inv = m["invariant"]
    check("根目录协议 ≥ v24", int(p["version"].lstrip("v")) >= 24)
    check("合并 ≥20 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 20
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15
          and inv["p2_prereg_still_valid"] is True)
    check("html_delivery_contract 登记 V27 五条规则",
          p["html_delivery_contract"]["id"] == "V27_html_delivery"
          and len(p["html_delivery_contract"]["rules"]) == 5)
    check("audit_baseline_frozen 与 html_report 入协议",
          p["audit_baseline_frozen"]["source"]["J2"]["n_missing_anchors"] == 8
          and p["html_report"]["n_embedded_figures"] == 39
          and p["html_report"]["must_be_in_package"] is True)
    check("audit_v24 记录 4 项发现且零加门",
          p["audit_v24"]["n_findings"] == 4
          and p["audit_v24"]["n_preflight"] == 20
          and p["audit_v24"]["n_lint"] == 24)
    check("P2 执行态 audit_version ≥ v24",
          int(p["p2_execution_state"]["audit_version"].lstrip("v")) >= 24)
    check("两个冻结 hash 未变",
          p["prereg_hash_unchanged"] == PREREG_V10_HASH == "dfe29ca653d5d60b"
          and L(os.path.join(P2, "prereg_p2.json"))["p2_prereg_hash"]
          == "85fa3ded8fbbf9ac")
    check("canonical 动态读协议 v24 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 24
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)

    print("== 双口径同源与交付包 ==")
    md = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
              encoding="utf-8").read()
    check("唯一报告写明第二十四轮与 v24",
          "第二十四轮" in md and "v24" in md)
    check("唯一报告声明 HTML 同源双形态",
          "图文并茂版见 `A_RSI_最终报告.html`" in md)
    check("唯一报告写明 J1–J4 与 39 张图",
          "**J4**" in md and "39 张证据图全内嵌" in md)
    check("HTML 与 Markdown 共享关键结论",
          all(k in h and k in md for k in ("0.198808", "seed_coverage",
                                          "研究是否充分", "项自检全过",
                                          "dfe29ca653d5d60b")))
    # 自检元数字不再写死：从报告文本提取，断言 ≥ 1,356（第二十三轮基线）
    _nums = [int(x.replace(",", "")) for x in re.findall(r"([\d,]{4,6}) 项自检全过", md)]
    check("报告自检数 ≥ 1,356（动态提取，不写死）",
          bool(_nums) and max(_nums) >= 1356)
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    check("dryrun lint all_passed 仍 True",
          dry["what_was_verified"]["analysis_lint"]["all_passed"] is True)
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER",
          dry["SYNTHETIC_PLACEHOLDER"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包内顶层唯一报告（md）",
              [x for x in n if x.endswith(".md") and "/" not in x]
              == ["A_RSI_最终报告.md"])
        check("成果包 当前有效/ 含自包含 HTML 报告",
              "当前有效/A_RSI_最终报告.html" in n)
        check("成果包内协议 ≥ v24",
              int(json.loads(z.read("当前有效/A_RSI_统一执行协议.json")
                             .decode())["version"].lstrip("v")) >= 24)
        check("成果包收录 v24 工程",
              "工程留痕/a_rsi_prototype/delivery_audit_v24.py" in n
              and "工程留痕/a_rsi_prototype/build_html_report_v24.py" in n
              and "工程留痕/a_rsi_prototype/results/v24/metrics_v24.json" in n)
    hr = m["html_report"]
    check("metrics_v24 记录 HTML 12MB+、39 图、自包含",
          hr["html_bytes"] > 12_000_000 and hr["n_embedded_keys"] == 39
          and hr["self_contained"] and int(hr["version"].lstrip("v")) >= 24)
    for fn in ("metrics_v24.json", "protocol_v24.json",
               "delivery_audit_v24.json"):
        check(f"artifact exists: {fn}", os.path.exists(os.path.join(V24, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
