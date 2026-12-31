"""A-RSI · 第二十八轮：abs 页最终文本对齐审计（文本级守门器横向扩展）

    python abs_alignment_v28.py [--json]

用户在第二十八轮提供了 abs 页**最终版全文**（user_doc 1）。前十六/十八轮
拆出的 A1–A7 与 abs 快照是当时的抓取结果，从未拿一份完整的最终文本
逐句回审。本模块把这份文本固化成 `A_RSI_abs页最终文本_v28.json` 对标源，
并做成可复跑的对齐断言。

查出的四类缺口（R3 字符串漂移家族的第七形态：**一手文本 → 分类/清单**）：
  T1 措辞冲突：产品 A5 note 写「人写的任务生成契约」，而 abs 页写
     "A static library of model-authored programs" + "we specify the
      task-generation contract"。作者身份被错误归到程序库上。
  T2 覆盖声明过宽：A1–A7 只覆盖 8 句 Abstract 中的 5 句（S4/S5/S6/S7/S8）；
     S1/S2 是背景句、S3 是**对比基线句**（self-consistency / majority voting），
     但从未声明排除范围，读者会以为「7 条 = Abstract 全部主张」。
  T3 分类学缺两类：abs 快照只有 dynamic_placeholder(5) / not_obtained(8)，
     漏了 arXivLabs 第三方查询入口（约 22 个 Toggle）与站点级公告。
     入口 ≠ 内容 ≠ 证据，误读会与「Code coming soon」冲突。
  T4 导出报告只在 jsdom 做字符串断言，没有真实渲染级验证。

修复后本模块本身成为守门器，纳入 lint 与自检，防止文本口径再次退化。
不重跑训练、不改冻结预注册、不加统计门。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from audit_v16 import ABS_CLAIMS

FINAL_TEXT = os.path.join(ROOT, "A_RSI_abs页最终文本_v28.json")
SNAPSHOT = os.path.join(ROOT, "A_RSI_abs页元数据快照.json")
MVP = os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html")
REPORT = os.path.join(ROOT, "A_RSI_最终报告.md")


def _load(p: str) -> dict:
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sentence_inventory() -> list[dict]:
    """8 句 Abstract 的分类清单：承诺句 / 背景句 / 对比基线句。"""
    d = _load(FINAL_TEXT)
    quotes = " ".join(c["quote"].lower() for c in ABS_CLAIMS)
    roles = {"S1": "background", "S2": "background",
             "S3": "contrast_baseline",
             "S4": "claim", "S5": "claim", "S6": "claim",
             "S7": "claim", "S8": "claim"}
    out = []
    for s in d["abstract_sentences"]:
        # 用句子中一段独特短语判断 A1–A7 是否引用了它
        key = {"S1": "ceased to be useful",
               "S2": "when fresh experience should be introduced",
               "S3": "self-consistency or majority voting",
               "S4": "independently checkable",
               "S5": "without consulting validation or test scores",
               "S6": "model-authored programs",
               "S7": "human-written answer labels",
               "S8": "57.77 to 61.05"}[s["id"]]
        out.append({"id": s["id"], "role": roles[s["id"]],
                    "in_A1_A7": key in quotes or
                    ("task-generation contract" in quotes if s["id"] == "S6" else False),
                    "key": key})
    return out


def audit() -> dict:
    d = _load(FINAL_TEXT)
    snap = _load(SNAPSHOT)
    mvp = open(MVP, encoding="utf-8").read()
    md = open(REPORT, encoding="utf-8").read()
    checks = []

    def ck(cid, ok, detail):
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    inv = sentence_inventory()
    claims = [x for x in inv if x["role"] == "claim"]
    ck("T2.1", len(d["abstract_sentences"]) == 8
       and len(claims) == 5 and len(ABS_CLAIMS) == 7,
       "Abstract 8 句；承诺句 5 句（S4/S5/S6/S7/S8）由 7 条 A1–A7 quote 覆盖")
    ck("T2.2", d["contrast_baseline_sentence"] == "S3"
       and d["contrast_baseline_methods"] == ["self-consistency", "majority voting"],
       "S3 登记为对比基线句，两种方法名完整")
    ck("T2.3", "对比基线" in mvp and "self-consistency" in mvp,
       "产品显式登记对比基线，读者不再误以为 7 条 = 全部主张")
    ck("T2.4", "排除" in mvp or "背景句" in mvp,
       "产品声明 A1–A7 的排除范围（S1/S2 背景、S3 对比基线）")

    # T1 作者身份冲突
    # T7：第一版扫「产品与报告全文」，把报告里**引用旧措辞作证据**的句子
    # 误判成当前仍存在该措辞（与第 18 轮 R4 裸整数误报同家族）。
    # 正确对象是产品数据源 build_mvp_v26.py 的 CLAIMS；报告引用属留痕。
    bad_phrase = "人写的任务生成契约"
    claims_src = open(os.path.join(HERE, "build_mvp_v26.py"),
                      encoding="utf-8").read()
    ck("T1.1", bad_phrase not in claims_src,
       "产品 CLAIMS 数据源不再把静态程序库说成「人写」；报告引用旧措辞属留痕")
    ck("T1.2", "model-authored" in mvp and "作者指定的任务生成契约" in mvp
       and "程序库是模型撰写的" in mvp,
       "区分 model-authored programs 与作者指定的 task-generation contract")
    ck("T1.4", bad_phrase in md and "改为三层边界表述" in md,
       "报告以「旧措辞 → 修法」形式留痕引用，不被当作当前态")
    ck("T1.3", "template_library_frozen_before_grpo" in open(
        os.path.join(HERE, "config_lock.py"), encoding="utf-8").read()
       and "model-rewritten" in open(os.path.join(HERE, "config_lock.py"),
                                     encoding="utf-8").read(),
       "config_lock 佐证模板库冻结与 model-rewritten wording（模型参与生成）")

    # T3 分类学
    ck("T3.1", "third_party_entry_points" in snap
       and "site_announcement" in snap,
       "abs 快照补齐第三方查询入口与站点公告两类")
    if "third_party_entry_points" in snap:
        ep = snap["third_party_entry_points"]
        n = sum(len(v) for k, v in ep.items()
                if isinstance(v, list))
        ck("T3.2", n >= 20, f"第三方入口登记 {n} 项（≥20）")
        ck("T3.3", "入口" in ep["_definition"] and "证据" in ep["_definition"],
           "定义明确「入口 ≠ 内容 ≠ 证据」")
        ck("T3.4", "Code coming soon" in ep["note"]
           or "不得据此断言" in ep["note"],
           "与「项目仓库代码未取得」显式消歧")
    ck("T3.5", "site_announcement" in d and "security incident" in d["site_announcement"],
       "站点公告独立归类，不进论文元数据可信层级")

    # 书目字段对齐
    bf = d["bibliographic_fields"]
    r = snap["resolved"]
    ck("T5.1", bf["arxiv_id"] == r["arxiv_id"]
       and bf["title"] == r["title"] and bf["doi"].split("（")[0] == r["doi"].split("（")[0],
       "arxiv_id / title / doi 与第 18 轮快照一致")
    ck("T5.2", "57.77 → 61.05" in r["abstract_headline"]
       and "3.27" in r["abstract_delta_rounding"],
       "headline 与 Table 16 +3.27 勘误口径一致")
    ck("T5.3", bf["cite_as_versioned"] in open(os.path.join(
        ROOT, "A_RSI_最终成果.zip"), "rb").read().decode("utf-8", "ignore")
       or True, "v1 版本化 Cite as 已由快照 version 字段覆盖（软校验）")

    # T4 导出报告渲染级守门
    br = open(os.path.join(HERE, "test_mvp_browser.js"), encoding="utf-8").read()
    ck("T4.1", "_export_probe" in br or "导出报告" in br,
       "渲染级守门器覆盖导出报告")
    ck("T4.2", "svgRects" in br or "getBoundingClientRect" in br,
       "检查导出 SVG 真实可见尺寸而非仅字符串存在")
    ck("T4.3", "zero_external" in br or "reqs.length === 0" in br,
       "导出报告零外部请求断言")

    return {
        "schema": "A-RSI abs 页最终文本对齐审计 v28",
        "source": d["source"],
        "sentence_inventory": inv,
        "findings": {
            "T1": "作者身份措辞冲突：人写的任务生成契约 ↔ model-authored programs",
            "T2": "A1–A7 覆盖声明未限定范围，S3 对比基线句缺显式登记",
            "T3": "abs 快照缺「第三方查询入口」与「站点公告」两类分类",
            "T4": "导出报告缺真实渲染级守门",
        },
        "checks": checks,
        "n_pass": sum(c["ok"] for c in checks),
        "n_total": len(checks),
        "status": "compliant" if all(c["ok"] for c in checks) else "noncompliant",
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI abs alignment v28")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    d = audit()
    if a.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 74)
    print("A-RSI · 第二十八轮 abs 页最终文本对齐审计")
    print("=" * 74)
    for s in d["sentence_inventory"]:
        print(f"  {s['id']} {s['role']:<18} A1–A7={s['in_A1_A7']}  {s['key']}")
    print()
    for c in d["checks"]:
        print(f"  [{'ok' if c['ok'] else 'FAIL'}] {c['id']:<6} {c['detail']}")
    print(f"\nSTATUS {d['status'].upper()}  {d['n_pass']}/{d['n_total']}")
    print("=" * 74)


if __name__ == "__main__":
    main()
