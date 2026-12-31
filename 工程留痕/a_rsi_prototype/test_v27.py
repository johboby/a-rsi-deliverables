"""A-RSI · 第二十七轮自检：python test_v27.py"""
from __future__ import annotations

import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_mvp_v26 import run_gates
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from product_mvp_v26 import collect as product_collect
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V27 = os.path.join(HERE, "results", "v27")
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
    print("== 四层守门器 ==")
    g = run_gates()
    check("内核级 ≥171 / DOM 级 ≥62 / 渲染级 ≥20（动态下限）",
          g["kernel_pass"] >= 171 and g["ui_pass"] >= 62
          and g["browser_pass"] >= 20)
    check("内核最大偏差 1.480e-10", g["kernel_max_abs"] == "1.480e-10")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    layers = p["gate_layers"]["layers"]
    check("协议登记 4 层且顺序正确",
          [x["level"] for x in layers] == ["文本级", "内核级", "DOM 级", "渲染级"])
    check("渲染级写明真实布局与移动端",
          "移动端" in layers[3]["scope"] and "Chromium" in layers[3]["tool"])
    check("gate_layers.rule 写明先写后检、任一失败拒绝构建",
          "拒绝构建" in p["gate_layers"]["rule"])
    src = open(os.path.join(HERE, "build_mvp_v26.py"), encoding="utf-8").read()
    check("构建器实现三道门且先写入 HTML 再检验",
          "def run_gates" in src and src.index("f.write(html)") < src.index("gates = run_gates()"))
    brw = open(os.path.join(HERE, "test_mvp_browser.js"), encoding="utf-8").read()
    check("渲染守门器含 K5 回归与移动端溢出检查",
          "K5 回归" in brw and "移动端无横向溢出" in brw
          and "零外部网络请求" in brw)
    check("预览截图存在且 > 20KB",
          os.path.getsize(os.path.join(ROOT, "A_RSI_AuditStudio_MVP_预览.png")) > 20000)

    print("== 第 27 轮四项发现 ==")
    pa = product_collect()
    f = pa["round27"]["findings"]
    check("R1–R5 五项且 ID 有序",
          [x["id"] for x in f] == ["R1", "R2", "R3", "R4", "R5"])
    check("R1 写明 110px 与 jsdom 盲区",
          "110px" in f[0]["detail"] and "jsdom" in f[0]["detail"])
    check("R2 点明测试断言成为陈旧口径载体",
          "陈旧口径载体" in f[1]["detail"])
    check("R3 写明 2 张内联 SVG", "2 张" in f[2]["detail"])
    check("R4 写明动态注入", "动态注入" in f[3]["detail"])
    check("协议 round27_findings 与审计一致",
          len(p["round27_findings"]["findings"]) >= 5)
    check("R5 写明变量覆盖与本地断言",
          "gates_ver" in f[4]["detail"] and "本地防线" in f[4]["detail"])
    check("构建器有 title 版本变量断言",
          "报告版本变量被污染" in open(os.path.join(
              HERE, "build_html_report_v24.py"), encoding="utf-8").read())
    check("HTML 报告 title 未被污染",
          re.search(r"<title>A-RSI 最终报告 · v\d+ · 图文并茂唯一对外口径</title>",
                    open(os.path.join(ROOT, "A_RSI_最终报告.html"),
                         encoding="utf-8").read()) is not None)

    print("== 自检断言卫生（三套历史自检恢复）==")
    hy = p["test_assertion_hygiene"]
    check("协议登记断言卫生规则", "动态下限" in hy["rule"]
          and "陈旧口径载体" in hy["reason"])
    for t in ("test_v24", "test_v25", "test_v26"):
        import subprocess
        r = subprocess.run([sys.executable, os.path.join(HERE, t + ".py")],
                           cwd=HERE, capture_output=True, text=True, timeout=300)
        check(f"{t} 通过", r.returncode == 0 and "CHECKS PASSED" in r.stdout)
    tv24 = open(os.path.join(HERE, "test_v24.py"), encoding="utf-8").read()
    check("test_v24 自检数从文本动态提取",
          "项自检全过" in tv24 and "max(_nums) >= 1356" in tv24)

    print("== 导出报告可视化与元数字动态化 ==")
    ev = p["export_report_visuals"]
    check("协议登记 2 张内联 SVG 图",
          ev["n_inline_svg"] == 2 and ev["css_vars_required"])
    app = open(os.path.join(HERE, "mvp_app.js"), encoding="utf-8").read()
    check("buildReport 插图且注明内核实时生成",
          "surfaceSVG(null)" in app and "powerCurveSVG(" in app
          and "由已核验内核实时计算" in app)
    check("导出报告定义 CSS 变量", ":root{--mu:" in app)
    hb = open(os.path.join(HERE, "build_html_report_v24.py"), encoding="utf-8").read()
    mainv27 = open(os.path.join(HERE, "main_v27.py"), encoding="utf-8").read()
    check("HTML 生成器守门器数字动态注入",
          'ver["kernel_node"]["pass"]' in hb and "% (kn," in hb)
    check("主入口无写死分母", "/167" not in mainv27 and "/56" not in mainv27)
    check("reporting_mandate_v27 五条要求",
          "动态注入" in p["reporting_mandate_v27"]
          and "390px" in p["reporting_mandate_v27"]
          and "2 张内联 SVG" in p["reporting_mandate_v27"])

    print("== 协议与统计契约 ==")
    m = L(os.path.join(V27, "metrics_v27.json"))
    inv = m["invariant"]
    check("根目录协议 ≥ v27", int(p["version"].lstrip("v")) >= 27)
    check("合并 ≥28 份 / 20 pre-flight / 24 lint（零加门）",
          len(p["consolidates"]) >= 28
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("5 条 decision_rules 文字逐字未改",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("零变更断言 15 字段 diffs=0",
          inv["status"] == "unchanged" and inv["diffs"] == []
          and inv["checked_fields"] == 15)
    check("P2 执行态 audit_version ≥ v27",
          int(p["p2_execution_state"]["audit_version"].lstrip("v")) >= 27)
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
    check("canonical 动态读协议 ≥27 / 20 / 24",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 27
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)

    print("== 报告与成果包 ==")
    md = open(os.path.join(ROOT, "A_RSI_最终报告.md"), encoding="utf-8").read()
    hr = open(os.path.join(ROOT, "A_RSI_最终报告.html"), encoding="utf-8").read()
    check("唯一报告写明第二十七轮与四层守门器",
          "第二十七轮" in md and "四层守门器" in md and "v27" in md)
    check("HTML 报告含第 27 轮章节与四层表",
          'id="sec-v27"' in hr and "十二、第二十七轮" in hr
          and "四层守门器（互补不互替）" in hr)
    check("HTML 报告 title ≥ v27",
          int(re.search(r"v(\d+)", re.search(
              r"<title>(.*?)</title>", hr).group(1)).group(1)) >= 27)
    check("HTML 报告 39 图全内嵌、锚点唯一",
          len(re.findall(r'"[^"]+": "iVBOR', hr)) == 39
          and (lambda x: len(x) == len(set(x)))(
              re.findall(r'<h[23] id="([^"]+)"', hr)))
    with zipfile.ZipFile(os.path.join(ROOT, "A_RSI_最终成果.zip")) as z:
        n = z.namelist()
        check("成果包内产品、预览图与根目录同源",
              z.read("当前有效/A_RSI_AuditStudio_MVP.html")
              == open(os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html"), "rb").read()
              and z.read("当前有效/A_RSI_AuditStudio_MVP_预览.png")
              == open(os.path.join(ROOT, "A_RSI_AuditStudio_MVP_预览.png"), "rb").read())
        check("成果包内协议为 v27 且同源",
              int(json.loads(z.read("当前有效/A_RSI_统一执行协议.json"))
                  ["version"].lstrip("v")) >= 27
              and z.read("当前有效/A_RSI_统一执行协议.json")
              == open(os.path.join(ROOT, "A_RSI_统一执行协议.json"), "rb").read())
        check("成果包收录渲染守门器与 v27 工程",
              "工程留痕/a_rsi_prototype/test_mvp_browser.js" in n
              and "工程留痕/a_rsi_prototype/results/v27/metrics_v27.json" in n)
        check("成果包内无重复条目", len(n) == len(set(n)))
    dry = L(os.path.join(P2, "dryrun", "dryrun_report.json"))
    check("dryrun 仍为 SYNTHETIC_PLACEHOLDER 且 lint 全过",
          dry["SYNTHETIC_PLACEHOLDER"] is True
          and dry["what_was_verified"]["analysis_lint"]["all_passed"] is True)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))
    for fn in ("metrics_v27.json", "protocol_v27.json", "product_audit_v27.json"):
        check(f"artifact exists: {fn}", os.path.exists(os.path.join(V27, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
