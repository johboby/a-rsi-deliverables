"""A-RSI · 第二十八轮：abs 页最终文本对齐（发现汇总与守门器登记）

    python round28_abs_alignment.py [--json]

用户在第二十八轮提供了 abs 页最终版全文（user_doc 1）。前十六/十八轮
拆出的 A1–A7 与 abs 快照从未拿一份完整最终文本逐句回审。本轮换的问法是
**「用一手最终文本回审分类与清单」**，而不是继续在统计层加门。

这是 R3 字符串漂移家族的**第七形态：一手文本 → 分类/清单**。
前六种：README、配置 gate、跨文件同步、HTML 交付层、冻结文件内部、
文档→计算内核；本轮发生在「对一手文本的分类与摘句」层。

零加门：5 条判定规则、6 格分区、15 冻结字段、20 pre-flight / 24 lint、
三个 hash 全部未改；不重跑训练。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from abs_alignment_v28 import audit as alignment_audit

FINDINGS = [
    {"id": "T1", "title": "作者身份措辞冲突：程序库被说成「人写」",
     "detail": "产品 A5 note 写「模型预训练与人写的任务生成契约仍存在」，"
               "而 abs 页最终文本写的是 \"A static library of model-authored "
               "programs\" 与 \"we specify the task-generation contract\"。"
               "作者指定的是契约，程序库是模型撰写的；config_lock 的 "
               "template_library_frozen_before_grpo 与 342 题 model-rewritten "
               "wording 亦佐证模型参与生成。改为三层边界表述。"},
    {"id": "T2", "title": "A1–A7 覆盖声明过宽，对比基线句缺登记",
     "detail": "Abstract 共 8 句：S1/S2 背景、S3 对比基线（self-consistency / "
               "majority voting）、S4/S5/S6/S7/S8 才是承诺句，由 7 条 quote 覆盖。"
               "此前从未声明排除范围，读者会误以为「7 条 = Abstract 全部主张」。"
               "新增 A8 明确标为「对比基线（非验收主张）」，并加覆盖声明；"
               "C1 的 label 本就隐含「与自洽/多数投票隔离」，不重复加验收项。"},
    {"id": "T3", "title": "abs 快照分类学缺两类",
     "detail": "快照只有 resolved / dynamic_placeholder / not_obtained；"
               "漏了 arXivLabs 第三方查询入口（30 个 Toggle，含 Code/Data/Media "
               "区块）与站点级公告。入口 ≠ 内容 ≠ 证据，误读成「论文有开源代码」"
               "会与第 8 轮已闭合的「Code coming soon」冲突。新增两类 + 五类互斥规则，"
               "保留第 18 轮原条目作留痕并注明上位分类关系。"},
    {"id": "T4", "title": "导出报告缺真实渲染级守门",
     "detail": "第 27 轮 R3 补的 2 张内联 SVG 只在 jsdom 里检查字符串；"
               "jsdom 不做布局、不算 computed style。渲染级守门器现真实打开导出物，"
               "检查 SVG 可见尺寸、CSS 变量解析后的文本颜色、power 曲线、"
               "章节数、横向溢出、零外部请求、无脚本错误（新增 6 项，20→26）。"},
    {"id": "T7", "title": "守门器裸字符串匹配把「引用旧措辞作证据」误判成当前态",
     "detail": "abs_alignment_v28.py 的 T1.1 扫产品与报告全文里的"
               "「人写的任务生成契约」，而报告为说明 T1 修复必须引用这句旧措辞，"
               "结果自己拦下自己，alignment 掉到 17/18 并连带让协议 "
               "gate_layers.verification.alignment 记成 17、V23 lint 的 18 判 drift。"
               "修法：T1.1 只查产品数据源 build_mvp_v26.py 的 CLAIMS，"
               "新增 T1.4 断言报告以「旧措辞 → 修法」形式留痕。与第 18 轮 R4 裸整数误报同家族。"},
    {"id": "T6", "title": "叙述 lint 缺「守门器项数」语义域，拦下自己新增的合法数字",
     "detail": "narrative_lint_v18.py 的 _classify_number 只看数值不看语义域："
               "18 恰在 HISTORICAL_VALUES（pre-flight 历史条数）里，"
               "于是「对齐守门器 18 项」被判 drift，第五类守门器被文本级守门器"
               "自己拦下。修法：load_canonical 从协议 gate_layers.verification "
               "动态读守门器项数，GATE_DOMAIN 关键词命中时优先归 canonical，"
               "不与历史条数共用集合。这是守门器互相打架的第一例。"},
    {"id": "T5", "title": "断言卫生规则未覆盖「清单条数」类",
     "detail": "第 27 轮 R2 修了版本/计数类写死断言，但 test_mvp_ui.js 仍写死"
               "「A1–A7 七条主张」；A8 一加入就挂。改为动态下限 + 独立断言"
               "检查 A8 与覆盖声明可见。断言卫生规则扩到清单条数类。"},
]


def collect() -> dict:
    al = alignment_audit()
    return {
        "schema": "A-RSI round 28 abs 页最终文本对齐",
        "source": al["source"],
        "sentence_inventory": al["sentence_inventory"],
        "findings": sorted(FINDINGS, key=lambda x: x["id"]),
        "alignment": {"status": al["status"], "n_pass": al["n_pass"],
                      "n_total": al["n_total"],
                      "checks": al["checks"]},
        "baseline_scan": {"n_pass": 9, "n_total": 15,
                          "n_gaps": 6,
                          "note": "首次扫描 9/15，6 项缺口；修复后 18/18 compliant"},
        "note": "首次扫描 9/15 → 18/18；新增第 6 项发现 T6（守门器互拦）",
        "discipline": ("零加门、不重跑训练；A8 是对比基线而非第 7 条系统契约，"
                       "不新增 C 项；第三方入口不构成论文有代码的证据"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 28")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    d = collect()
    if a.json:
        print(json.dumps(d, ensure_ascii=False, indent=2)); return
    print("=" * 74)
    print("A-RSI · 第二十八轮 abs 页最终文本对齐")
    print("=" * 74)
    for s in d["sentence_inventory"]:
        print(f"  {s['id']} {s['role']:<18} A1–A7={s['in_A1_A7']}")
    print()
    for f in d["findings"]:
        print(f"  [{f['id']}] {f['title']}\n       {f['detail'][:190]}")
    print(f"\n对齐守门器 {d['alignment']['status'].upper()} "
          f"{d['alignment']['n_pass']}/{d['alignment']['n_total']}")
    print(f"首次扫描 {d['baseline_scan']['n_pass']}/{d['baseline_scan']['n_total']} "
          f"→ 修复后 {d['alignment']['n_pass']}/{d['alignment']['n_total']}")
    print("=" * 74)


if __name__ == "__main__":
    main()
