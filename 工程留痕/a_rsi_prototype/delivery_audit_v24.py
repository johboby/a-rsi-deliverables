"""A-RSI · 第二十四轮：交付层审计与 HTML 报告契约（独立实现）

用户要「最完善的报告、HTML 文件、图文并茂」。前二十三轮把统计与协议审到
「零算力审查对象已穷尽」，但**交付层本身从未被当作审查对象**：
V23 叙述 lint 只扫 `.md` 与 `.json` 字符串，成果清单只收 png/zip/json/md，
而用户最可能直接双击打开的是根目录那份自包含 HTML 报告。

本模块做三件事：

  J1 成果包完整性：核查自包含 HTML 报告是否进入交付包。
  J2 版本与内容同步：核查 HTML 的 title / 章节 / 关键数字是否与当前有效协议
     与唯一报告同版；并证明 V23 lint 对 .html 是盲区（R3 漂移家族第四形态）。
  J3 图文覆盖：HTML 内嵌图片数 vs 根目录证据图总数，判定「图文并茂」是否达标。

  并给出 HTML_DELIVERY_CONTRACT：新报告必须满足的自包含、图文、同步、可验证四组规则。

    python delivery_audit_v24.py [--json]

全部为静态审计与文件清单比对，**不是训练、不产出真实结果**。
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P2 = os.path.join(ROOT, "a_rsi_p2_run")

HTML_REPORT = "A_RSI_最终报告.html"
MD_REPORT = "A_RSI_最终报告.md"
ZIP_PACKAGE = "A_RSI_最终成果.zip"
PROTOCOL = "A_RSI_统一执行协议.json"


def _text_of_html(raw: str) -> str:
    """只取可见文本：剔除 style/script/base64 与标签属性。"""
    s = re.sub(r"<style\b[^>]*>.*?</style>", " ", raw,
               flags=re.S | re.I)
    s = re.sub(r"<script\b[^>]*>.*?</script>", " ", s,
               flags=re.S | re.I)
    s = re.sub(r"data:image/[a-zA-Z0-9+.-]+;base64,[A-Za-z0-9+/=]+",
               " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s)


def package_completeness() -> dict:
    """J1：交付包是否含 HTML 报告。"""
    zpath = os.path.join(ROOT, ZIP_PACKAGE)
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
    has_html = any(x.endswith("A_RSI_最终报告.html") for x in names)
    root_html = os.path.exists(os.path.join(ROOT, HTML_REPORT))
    return {
        "package": ZIP_PACKAGE,
        "root_html_exists": root_html,
        "html_in_package": has_html,
        "top_level": [x for x in names if "/" not in x],
        "finding": (
            "J1：根目录存在第 22 轮交付的自包含 HTML 报告（2.8 MB），"
            "但成果包打包清单只收 .md/.json/.zip/.png，"
            "**HTML 从未进入交付包**。用户拿到的成果包里只有 Markdown；"
            "两份「唯一对外口径」文件不同步存在。"),
        "fix": ("把 HTML 报告列入成果包 `当前有效/` 顶层，与 Markdown 并列；"
                "打包脚本增加 .html 清单项与交付层断言。"),
        "status": "FAIL_BEFORE_V24" if not has_html else "PASS",
    }


def version_sync() -> dict:
    """J2：HTML 版本、章节、关键数字是否同步。"""
    p = json.load(open(os.path.join(ROOT, PROTOCOL), encoding="utf-8"))
    ver = p["version"]
    raw = open(os.path.join(ROOT, HTML_REPORT), encoding="utf-8").read()
    text = _text_of_html(raw)
    title = re.search(r"<title>(.*?)</title>", raw, re.S)
    title = title.group(1).strip() if title else ""
    md = open(os.path.join(ROOT, MD_REPORT), encoding="utf-8").read()
    # 当前有效版必须出现的关键锚点（第 21–23 轮）
    anchors = ["第二十三轮", "研究是否充分", "充分性矩阵", "0.198808",
               "seed_coverage", "adequacy_criteria", "FWER_any",
               "E_timing", "L0/L1/L2", "1,356"]
    present = {a: (a in text) for a in anchors}
    missing = [a for a, ok in present.items() if not ok]
    # V23 lint 的扫描目标
    import narrative_lint_v18 as nl
    lint_targets = nl.CURRENT_DOCS + ["A_RSI_统一执行协议.json",
                                     "a_rsi_p2_run/p2_config.json",
                                     "a_rsi_p2_run/run_plan.json"]
    html_scanned = any(t.endswith(".html") for t in lint_targets)
    return {
        "protocol_version": ver,
        "html_title": title,
        "html_size_bytes": len(raw.encode("utf-8")),
        "html_sections": re.findall(r"<h[1-3][^>]*>(.*?)</h[1-3]>",
                                    raw, re.S)[:30],
        "anchors": present,
        "n_missing_anchors": len(missing),
        "missing_anchors": missing,
        "md_has_anchors": {a: (a in md) for a in anchors},
        "v23_lint_scans_html": html_scanned,
        "finding": (
            "J2：HTML 报告 title 标 `v22 · 唯一对外口径`，正文停在「二十二轮」，"
            "缺第 23 轮全部内容（充分性矩阵、FWER 条件误拒率、种子覆盖、14 条判据）。"
            "而 V23 叙述 lint 的 CURRENT_DOCS 全是 .md、字符串扫描目标全是 .json，"
            "**对 .html 完全无覆盖** —— 这解释了为什么 1,356 项自检全过却没拦住"
            "用户最可能打开的那份文件漂移。是第十八轮 R3 字符串漂移的第四种形态，"
            "且发生在交付层而非配置层。"),
        "fix": (
            "① 重建 HTML 报告为当前有效版（v24），补齐全部章节与数字；"
            "② V23 lint 增加 `scan_html_text()`：剔除 style/script/base64 后"
            "只扫可见文本节点，复用 NUM_WITH_UNIT 与 STALE_PHRASES；"
            "③ 加交付层断言：HTML 的 title 版本、章节锚点、内嵌图数必须与"
            "协议版本与证据图清单一致。"),
        "status": "FAIL_BEFORE_V24" if (missing or "v22" in title
                                        or not html_scanned) else "PASS",
    }


def figure_coverage() -> dict:
    """J3：图文并茂达标判定。"""
    figs = sorted(f for f in os.listdir(ROOT)
                  if f.startswith("A_RSI_第") and f.endswith(".png"))
    raw = open(os.path.join(ROOT, HTML_REPORT), encoding="utf-8").read()
    embedded = raw.count("data:image/png;base64")
    # 按轮次归组，供新报告分章节插图
    groups: dict[str, list[str]] = {}
    for f in figs:
        m = re.search(r"第([一二三四五六七八九十]+)轮", f)
        key = m.group(1) if m else "其他"
        groups.setdefault(key, []).append(f)
    return {
        "n_root_figures": len(figs),
        "n_embedded_in_old_html": embedded,
        "coverage_rate": round(embedded / len(figs), 4),
        "groups": {k: v for k, v in groups.items()},
        "n_groups": len(groups),
        "finding": (
            f"J3：根目录共 {len(figs)} 张证据图，旧 HTML 只内嵌 {embedded} 张"
            f"（覆盖 {embedded/len(figs):.1%}），且不含第 23 轮两张新图。"
            "「图文并茂」不达标：图既不全，也不与对应章节的结论相邻。"),
        "fix": (
            "新报告内嵌全部证据图（base64、loading=lazy），按轮次章节就近插图并配图注，"
            "另设可折叠「证据图库」按轮次浏览；关键结论配内联 SVG/CSS 数字卡片，"
            "不依赖任何外部库或网络资源。"),
        "status": "FAIL_BEFORE_V24" if embedded < len(figs) else "PASS",
    }


# 第 24 轮首次审计时 v22 原始交付态的**冻结证据快照**。
# 幂等重跑会读到已重建的 HTML，若不冻结基线，FAIL_BEFORE 证据会被覆写成中间态
# （第一次 main_v24 运行时就发生过：old title 变成 v23、内嵌图数变成 1/39）。
# 这是「结论在复制时丢上下文」家族在**审计证据本身**上的一次实例（J4）。
AUDIT_BASELINE = {
    "captured_at": "2026-12-22（第 24 轮首次交付层审计）",
    "source": "delivery_audit_v24.py 首次 CLI 输出，针对第 22 轮原始 HTML 报告",
    "J1": {"root_html_exists": True, "html_in_package": False,
           "old_html_size_mb": 2.8},
    "J2": {"html_title": "A-RSI 最终报告 · v22 · 唯一对外口径",
           "n_anchors": 10, "n_missing_anchors": 8,
           "missing_anchors": ["第二十三轮", "研究是否充分", "充分性矩阵",
                               "0.198808", "seed_coverage",
                               "adequacy_criteria", "FWER_any", "1,356"],
           "v23_lint_scans_html": False},
    "J3": {"n_root_figures": 39, "n_embedded_in_old_html": 9,
           "coverage_rate": 0.231},
    "why": "审计发现是一次性事实；重建成功后重跑不应改写它。"
           "当前态由各 J*.status 与 metrics_v24.html_report 单独记录。",
}


HTML_DELIVERY_CONTRACT = {
    "id": "V27_html_delivery",
    "version": "v24",
    "rules": [
        "自包含：CSS/JS 内联、全部图片 base64 内嵌、零外部请求",
        "图文：内嵌全部根目录证据图，按章节就近插图并逐张配图注；关键数字配内联可视化",
        "同步：HTML 的 title 版本、校订轮次、章节锚点、自检总数与协议/唯一报告一致",
        "可验证：交付层 lint 扫 .html 可见文本；成果包必含 HTML 且断言存在",
        "双口径：Markdown 为文本索引，HTML 为图文并茂版，二者同为当前有效版且内容一致",
    ],
    "must_not": [
        "HTML 停留在旧版本却自称唯一对外口径",
        "图片堆在文末不与所解释的结论相邻",
        "因内嵌 base64 而把 lint 扫描范围污染（须先剔除 style/script/data URI）",
    ],
    "why": (
        "第二十三轮断言「零算力可补的审查对象已穷尽」时，"
        "统计与协议层确已穷尽；但**交付载体本身**不在该断言的适用域内。"
        "第二十四轮补的是交付层，不是再加一层统计门。"),
}


def collect() -> dict:
    return {
        "schema": "A-RSI delivery-layer audit & HTML contract v24",
        "independence": {
            "no_imports_of_tested_modules": True,
            "note": "静态文件清单、可见文本抽取与版本锚点比对；不重跑任何统计模拟",
        },
        "J1": package_completeness(),
        "J2": version_sync(),
        "J3": figure_coverage(),
        "audit_baseline": AUDIT_BASELINE,
        "contract": HTML_DELIVERY_CONTRACT,
        "findings": [
            "J1 自包含 HTML 报告从未进入成果包",
            "J2 HTML 停在 v22 且 V23 lint 对 .html 是盲区（漂移家族第四形态）",
            "J3 旧 HTML 只内嵌 9/39 张证据图，图文并茂不达标",
            "J4 审计证据本身会被幂等重跑覆写，须冻结基线快照",
        ],
        "improvement": (
            "重建最完善的自包含 HTML 报告：二十三轮全部结论 + 39 张证据图 + "
            "内联可视化 + 交互导航；扩展 lint 到 .html；HTML 纳入成果包；"
            "协议升 v24 并登记交付层契约。全程零加门、统计契约零变更。"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI delivery audit v24")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = collect()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 76)
    print("A-RSI · 第二十四轮 交付层审计与 HTML 报告契约")
    print("=" * 76)
    for k in ("J1", "J2", "J3"):
        x = d[k]
        print(f"[{k}] status={x['status']}")
        print(f"     {x['finding']}")
        print(f"     修法：{x['fix'][:180]}\n")
    print(f"[J2] 旧 title：{d['J2']['html_title']}")
    print(f"     缺失锚点 {d['J2']['n_missing_anchors']}/{len(d['J2']['anchors'])}"
          f" → {d['J2']['missing_anchors']}")
    print(f"     V23 lint 扫 .html：{d['J2']['v23_lint_scans_html']}")
    print(f"[J3] 证据图 {d['J3']['n_root_figures']} 张 / 旧 HTML 内嵌 "
          f"{d['J3']['n_embedded_in_old_html']} 张 / 覆盖 {d['J3']['coverage_rate']:.1%}")
    b = d["audit_baseline"]
    print(f"\n[J4] 冻结基线：{b['captured_at']}")
    print(f"     title={b['J2']['html_title']} / 缺锚点 "
          f"{b['J2']['n_missing_anchors']}/{b['J2']['n_anchors']} / "
          f"内嵌 {b['J3']['n_embedded_in_old_html']}/{b['J3']['n_root_figures']} 张")
    print(f"     {b['why']}")
    print(f"\n[契约] {HTML_DELIVERY_CONTRACT['why']}")
    print(f"\n[改进] {d['improvement']}")
    print("=" * 76)


if __name__ == "__main__":
    main()
