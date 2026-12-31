"""A-RSI · 第十八轮：叙述漂移 lint（V23）

    python narrative_lint_v18.py            # 人类可读
    python narrative_lint_v18.py --json     # 机器可读

F5 的 `consistency_v17.py` 把「一手记录 → 协议 → 报告 → 执行包」的 **JSON 数值字段**
串成了 13 组契约。但 G1 家族第三次变体（R3）证明：同一句结论写进
`p2_config.phases[1].gate` 这种**字符串字段**时，V22 完全看不见 —— 第十七轮改了
README，配置里仍写着 `δ_true≈0.0942→C+ 400`。

本模块把守门范围扩到**自然语言**：
  * canonical  —— 与机器产物一致的当前有效数字
  * historical —— 带轮次/版本标签的历史数字（允许，保留留痕）
  * drift      —— 无标签且与 canonical 冲突的数字（阻断）

另扫 JSON 的字符串值（含嵌套），弥补 V22 的盲区。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CURRENT_DOCS = [
    "A_RSI_最终报告.md",
    "A_RSI_研究总览与勘误卡.md",
    "A_RSI_第十七轮_全面审查与改进.md",
    "A_RSI_第十八轮_预算设计与叙述漂移.md",
    "a_rsi_prototype/README.md",
    "a_rsi_p2_run/README_RUNBOOK.md",
]

HISTORICAL_LABEL = re.compile(
    r"v1[0-7]\b|第\s*(?:[一二三四五六七八九十]+|\d+)\s*轮|"
    r"十五轮|十六轮|十七轮|"
    r"当时|原表|上一版|历史|留痕|作废|此前")

# 只管**带量词的元数字**。裸整数（§12、2026-12-12、Table 13、1,922/1,927）
# 不是元数字，第一版粗扫 54 处全是误报。
NUM_WITH_UNIT = re.compile(
    r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d{1,5})\s*"
    r"(?:项(?:自检|全过)?|条\s*(?:lint|pre-flight|preflight|判定分支|判定规则)|份报告)")

# 历史元数字：曾作为「当前值」出现过，现在只作轮次叙述
HISTORICAL_VALUES = {
    53, 759, 828, 899, 952, 960, 1020,
    12, 16, 17, 18, 20, 22,   # pre-flight / lint 的历史条数
    899,
}

STALE_PHRASES = [
    "C+ 400", "第四分支", "第四判定", "V18/V19/V20 三项",
    "Phase 0 后认定 δ_true", "Phase 0 实测后确认 δ_true",
]

# 第 28 轮 T6：守门器项数是「当前有效态」数字，不能与 pre-flight/lint 的
# 历史条数共用同一个受管集合。第一版只看数值不看语义域，把
# 「对齐守门器 18 项」误判成 drift（18 恰在 HISTORICAL_VALUES 里）。
GATE_DOMAIN = re.compile(r"守门器|断言|核验|对齐|交叉核验|自检页")


def load_canonical() -> dict:
    """从当前有效协议与目录动态读取，不依赖任何自检输出（避免循环依赖）。

    自检总数是随轮次变动的元数字，不由本 lint 管理；它由总览卡显式标注
    「第 N 轮」后归入 historical，避免把历史值误判成 drift。
    """
    import glob
    with open(os.path.join(ROOT, "A_RSI_统一执行协议.json"),
              encoding="utf-8") as f:
        p = json.load(f)
    return {
        "protocol_version": p["version"],
        "preflight": p["preflight_check_count"],
        "lint": p["reporting_checklist_count"],
        "n_reports": len(glob.glob(os.path.join(ROOT, "*.md"))),
        # 守门器项数由当前有效协议登记，不是自检输出，无循环依赖
        "gate_counts": {k: int(v) for k, v in
                        p.get("gate_layers", {}).get("verification", {}).items()
                        if isinstance(v, (int, float))},
        "hashes": {
            "prereg_v10": p["prereg_hash_unchanged"],
            "p2_prereg": p["p2_execution_state"]["prereg_hash"],
            "p2_config_frozen": p["p2_execution_state"]["config_hash"],
        },
        "source": "A_RSI_统一执行协议.json（当前有效版）+ 根目录 .md 计数；动态读取",
    }


def _classify_number(val: int, line: str, canonical: dict) -> str | None:
    """返回 canonical / historical / drift；None 表示不是受管数字。"""
    managed = {canonical["n_reports"], canonical["preflight"],
               canonical["lint"]}
    gate_vals = set(canonical.get("gate_counts", {}).values())
    # 只有落在「曾被当作当前值」量级里的数字才纳入管理
    candidates = managed | HISTORICAL_VALUES | gate_vals
    if val not in candidates:
        return None
    if val in managed:
        return "canonical"
    # 守门器项数优先于历史标签：数值相同但语义域不同。
    # 守门器每轮都可能加断言，项数随轮次增长是常态，报告里的数值本身就是
    # 当轮留痕；GATE_DOMAIN 已限定语义域，不再逐个登记数值（否则每轮都要改
    # gate_vals，又变成元数字写死）。上限 200 防止放行无关数字。
    if GATE_DOMAIN.search(line) and val <= 200:
        return "canonical"
    if HISTORICAL_LABEL.search(line):
        return "historical"
    return "drift"


def scan_markdown(canonical: dict) -> list[dict]:
    out = []
    for rel in CURRENT_DOCS:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        lines = open(path, encoding="utf-8").read().splitlines()
        for i, line in enumerate(lines, 1):
            # 只扫带量词的元数字（含千分位）
            for m in NUM_WITH_UNIT.finditer(line):
                val = int(m.group(1).replace(",", ""))
                kind = _classify_number(val, line, canonical)
                if kind == "drift":
                    out.append({"file": rel, "line": i, "kind": "drift",
                                "value": val, "excerpt": line.strip()[:150]})
            # 陈旧短语
            for ph in STALE_PHRASES:
                if ph in line and not HISTORICAL_LABEL.search(line):
                    out.append({"file": rel, "line": i, "kind": "stale_phrase",
                                "value": ph, "excerpt": line.strip()[:150]})
    return out


def scan_html_text(canonical: dict) -> list[dict]:
    """v24 扩展（V27 交付契约）：扫自包含 HTML 报告的**可见文本**。

    第十八轮 R3 家族第四形态：交付层 HTML 停在 v22 却自称唯一对外口径，
    而 V23 lint 的 CURRENT_DOCS 全是 .md、字符串目标全是 .json，完全没扫 .html。
    这里先剔除 style/script/base64 data URI，再按块级标签切成「行」，
    复用 NUM_WITH_UNIT / STALE_PHRASES / HISTORICAL_LABEL 三分类。
    """
    rel = "A_RSI_最终报告.html"
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return []
    raw = open(path, encoding="utf-8").read()
    s = re.sub(r"<style\b[^>]*>.*?</style>", " ", raw, flags=re.S | re.I)
    s = re.sub(r"<script\b[^>]*>.*?</script>", " ", s, flags=re.S | re.I)
    s = re.sub(r"data:image/[a-zA-Z0-9+.-]+;base64,[A-Za-z0-9+/=]+", " ", s)
    # 块级切分，避免把整页压成一行导致历史标签无限外溢
    s = re.sub(r"</?(?:p|li|h[1-6]|td|th|tr|div|figcaption|blockquote|summary)\b[^>]*>",
               "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    lines = [x.strip() for x in s.splitlines() if x.strip()]
    out = []
    for i, line in enumerate(lines, 1):
        for mo in NUM_WITH_UNIT.finditer(line):
            val = int(mo.group(1).replace(",", ""))
            if _classify_number(val, line, canonical) == "drift":
                out.append({"file": rel, "line": i, "kind": "drift",
                            "value": val, "excerpt": line[:150]})
        for ph in STALE_PHRASES:
            if ph in line and not HISTORICAL_LABEL.search(line):
                out.append({"file": rel, "line": i, "kind": "stale_phrase",
                            "value": ph, "excerpt": line[:150]})
    return out


def scan_json_strings(canonical: dict) -> list[dict]:
    """扫当前有效 JSON 的字符串值（含嵌套），冻结/历史文件排除。"""
    out = []
    targets = [
        "A_RSI_统一执行协议.json",
        "a_rsi_p2_run/p2_config.json",
        "a_rsi_p2_run/run_plan.json",
    ]
    for rel in targets:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        obj = json.load(open(path, encoding="utf-8"))

        def walk(o, p=""):
            if isinstance(o, str):
                # 历史数据表（v15 tier_matrix 结果）保留留痕，不作当前执行叙述
                if p.startswith("/tier_matrix"):
                    return
                for ph in STALE_PHRASES:
                    if ph in o and not HISTORICAL_LABEL.search(o):
                        out.append({"file": rel, "line": p, "kind": "stale_phrase",
                                    "value": ph, "excerpt": o[:150]})
            elif isinstance(o, dict):
                for k, v in o.items():
                    walk(v, p + "/" + k)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, p + f"[{i}]")
        walk(obj)
    return out


def scan_reconciliation_coverage(canonical: dict) -> list[dict]:
    """v25 扩展：冻结原点核验清单的覆盖断言（**不扫描冻结文件内容**）。

    K2 的正解不是把 prereg_p2.json 加进 lint 目标（那会逼迫改写冻结文件、
    改变 hash），而是断言「取代清单」完整覆盖冻结文件的可执行叙述路径，
    且每条的当前协议锚点真实存在、冲突项都有取代轮次。
    """
    rel = "a_rsi_prototype/prereg_reconciliation_v25.py"
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return []
    out = []
    try:
        from importlib import util as _util
        spec = _util.spec_from_file_location("_recon_v25", path)
        mod = _util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        items = mod.ITEMS
        pr, p = mod.load()
    except Exception as e:
        return [{"file": rel, "line": 0, "kind": "reconciliation_unavailable",
                 "value": str(e)[:120], "excerpt": "原点核验模块不可用"}]
    # 冻结 hash 变了 → 必须重新做对照，不能静默沿用
    if pr.get("p2_prereg_hash") != canonical["hashes"]["p2_prereg"]:
        out.append({"file": rel, "line": 0, "kind": "frozen_hash_changed",
                    "value": pr.get("p2_prereg_hash"),
                    "excerpt": "冻结预注册 hash 变化，须重做原点核验清单"})
    # 覆盖：冻结文件里所有可执行叙述路径（排除纯元数据 protocol_version 的重复计数）
    paths = {"design.arms", "design.controller",
             "analysis_plan.primary", "analysis_plan.secondary",
             "analysis_plan.equivalence", "analysis_plan.fourth_branch",
             "analysis_plan.indeterminate", "analysis_plan.positive",
             "analysis_plan.stability_V18", "analysis_plan.V19",
             "analysis_plan.V20", "stopping_rules",
             "phase_gates", "protocol_version"}
    covered = {i["path"].split("[")[0] for i in items}
    uncovered = sorted(x for x in paths if x not in covered)
    if uncovered:
        out.append({"file": rel, "line": 0, "kind": "reconciliation_gap",
                    "value": ",".join(uncovered),
                    "excerpt": "冻结叙述路径未被取代清单覆盖"})
    for i in items:
        if not mod._has_key(p, i["current_key"]):
            out.append({"file": rel, "line": i["id"],
                        "kind": "current_key_missing",
                        "value": i["current_key"],
                        "excerpt": "清单条目的当前协议锚点不存在"})
        if i["status"] in ("conflict", "superseded", "still_valid_but_qualified") \
                and not i.get("superseded_by"):
            out.append({"file": rel, "line": i["id"],
                        "kind": "superseded_by_missing",
                        "value": i["status"],
                        "excerpt": "冲突/取代/限定项必须标注取代轮次"})
    return out


def run() -> dict:
    canonical = load_canonical()
    md_hits = scan_markdown(canonical)
    js_hits = scan_json_strings(canonical)
    html_hits = scan_html_text(canonical)
    rec_hits = scan_reconciliation_coverage(canonical)
    hits = md_hits + js_hits + html_hits + rec_hits
    return {
        "schema": "A-RSI narrative drift lint v18 / V23（v24 扩展至 HTML 交付层）",
        "canonical": canonical,
        "n_docs_scanned": len([d for d in CURRENT_DOCS
                               if os.path.exists(os.path.join(ROOT, d))]),
        "n_markdown_hits": len(md_hits),
        "n_json_string_hits": len(js_hits),
        "n_html_hits": len(html_hits),
        "n_reconciliation_hits": len(rec_hits),
        "hits": hits,
        "status": "compliant" if not hits else "noncompliant",
        "policy": "canonical 允许 / historical（带轮次标签）允许 / "
                  "drift 与无标签陈旧短语阻断",
        "blind_spot_closed": "V22 只管 JSON 数值字段；V23 补上自然语言与字符串字段；"
                             "v24 补上 .html 可见文本（交付层）；"
                             "v25 补上冻结原点取代清单覆盖（不扫冻结文件、不改 hash）",
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI narrative drift lint")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    r = run()
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print("=" * 72)
        print("A-RSI 叙述漂移 lint · v18 / V23")
        print("=" * 72)
        print("canonical:", json.dumps(r["canonical"], ensure_ascii=False))
        print(f"扫描 {r['n_docs_scanned']} 份当前有效文档 + 3 份当前有效 JSON"
              " + 1 份自包含 HTML 报告")
        print(f"命中：markdown {r['n_markdown_hits']} / JSON 字符串 "
              f"{r['n_json_string_hits']} / HTML 可见文本 "
              f"{r['n_html_hits']} / 原点核验 {r['n_reconciliation_hits']}")
        for h in r["hits"]:
            print(f"  [{h['kind']}] {h['file']}:{h['line']} → {h['value']}")
            print(f"      {h['excerpt']}")
        print("-" * 72)
        print("状态:", r["status"].upper(), "|", r["policy"])
        print("=" * 72)
    if r["status"] != "compliant":
        sys.exit(1)


if __name__ == "__main__":
    main()
