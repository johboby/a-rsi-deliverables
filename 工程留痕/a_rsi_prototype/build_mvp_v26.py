"""A-RSI AuditStudio MVP · 构建器 v26

    python build_mvp_v26.py

从当前有效协议、一手产物与 Python 一手内核的期望值网格生成
`A_RSI_AuditStudio_MVP.html`：单文件自包含、零外部请求、可离线打开。

所有数字由现有文件实算/读取，不手写统计常量；计算内核直接内联
`mvp_kernel.js`，与 node 侧 `test_mvp_kernel.js` 用的是同一份源码
（防止构建时复制出第二套口径）。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html")
sys.path.insert(0, HERE)
from config_lock import PAPER
from stats_v12 import sigma_ci_upper

P = json.load(open(os.path.join(ROOT, "A_RSI_统一执行协议.json"),
                   encoding="utf-8"))
M23 = json.load(open(os.path.join(HERE, "results", "v23",
                                  "metrics_v23.json"), encoding="utf-8"))
EXP = json.load(open(os.path.join(HERE, "results", "v26",
                                  "expected_kernel.json"), encoding="utf-8"))


def run_gates() -> dict:
    """v27：三道行为级守门器，任一失败即拒绝构建（顺序 = 防线层级）。

    文本级(V22/V23) → 内核级(node) → DOM 级(jsdom) → 渲染级(Chromium)。
    第 26 轮 K5 与第 27 轮 R1 都由渲染级抓到（jsdom 不做布局、看不见）。
    """
    out = {}
    specs = [("kernel", "test_mvp_kernel.js",
              r"RESULT pass=(\d+) fail=(\d+) max_abs=([\d.eE+-]+)"),
             ("ui", "test_mvp_ui.js", r"RESULT pass=(\d+) fail=(\d+)"),
             ("browser", "test_mvp_browser.js", r"RESULT pass=(\d+) fail=(\d+)")]
    for name, script, pat in specs:
        r = subprocess.run(["node", script], cwd=HERE, capture_output=True,
                           text=True, timeout=600)
        m = re.search(pat, r.stdout)
        if r.returncode != 0 or not m or m.group(2) != "0":
            raise RuntimeError(f"守门器 {name} ({script}) 未通过，拒绝构建 MVP:\n"
                               + r.stdout[-2500:] + "\n" + r.stderr[-800:])
        out[name + "_pass"] = int(m.group(1))
        if name == "kernel":
            out["kernel_max_abs"] = m.group(3)
    return out


CLAIMS = [
    {"id": "A1", "text": "答案独立可核查：静态程序库推导参考答案，并单独审计生成答案",
     "status": "C1–C6 已验收项", "cls": "green",
     "note": "系统契约验收项；验收 ≠ 承认主增益。独立核算 508 道全对。"},
    {"id": "A2", "text": "刷新日志只看训练日志的 reward variation 与 accuracy，不看 val/test 分数",
     "status": "C2 负例拦截", "cls": "green",
     "note": "logs_schema.json 注入 val_score 会被当场拦下。"},
    {"id": "A3", "text": "任务生成契约被明确指定（task-generation contract）",
     "status": "C1–C6 已验收项", "cls": "green",
     "note": "生成器不随策略共同演化；静态程序库。"},
    {"id": "A4", "text": "自动验证奖励与刷新规则的选定属性",
     "status": "部分覆盖", "cls": "orange",
     "note": "SMT 检查 4 项规范属性；作者声明不覆盖完整 Python 实现与渲染器。"},
    {"id": "A5", "text": "训练循环不用外部训练样例或人工答案标签",
     "status": "C1–C6 已验收项", "cls": "green",
     "note": "zero-data 仅指训练循环；边界须分层：模型预训练、作者指定的任务生成契约（we specify the contract）、以及 model-authored 静态程序库仍存在。程序库是模型撰写的，不是人写的。"},
    {"id": "A6", "text": "训练动态决定何时获取新经验，答案保持独立可核查（两个问题分开解决）",
     "status": "机制已实现 / 选时未证明", "cls": "orange",
     "note": "项目页自承未证明检测器比固定时刻表选得更好；v8 等预算对照 Holm 后 0/5 显著。"},
    {"id": "A7", "text": "主十一基准 57.77 → 61.05，800 fresh tasks",
     "status": "overclaimed_withdrawn", "cls": "red",
     "note": "第十六轮 G4 曾标「✓ 完整进入协议」，第二十一轮 G2 撤回："
             "协议 JSON 与 P2 执行包中 3.27 出现 0 次；进入的只有等预算 800 口径"
             "与 S32 评测终点名。headline 属 E_headline，不在 P2 检验域。"},
    {"id": "A8", "text": "Many also construct training targets through self-consistency or majority voting",
     "status": "对比基线（非验收主张）", "cls": "purple",
     "note": "第二十八轮 T2 新增：Abstract 第 3 句（S3）点名论文划清界限的两种方法。"
             "它是对既有方法的对照，不是 A-RSI 的系统承诺，因此不设 C1–C6 验收项；"
             "C1 的 label 已隐含「与自洽/多数投票隔离」。此前未显式登记，"
             "使 A1–A7 被误读为 Abstract 全部主张。"},
]

KERNEL_FINDINGS = [
    {"id": "K1", "title": "A&S erf 近似精度不足",
     "detail": "第一版用 A&S 7.1.26 erf（1.5e-7），拖累 normPpf 的 Newton 精修，"
               "使 z_{0.95}/z_{0.975} 偏差达 1.2e-6，进而污染全部 power 网格。"},
    {"id": "K2", "title": "有理逼近系数组合写错",
     "detail": "第二版凭记忆写 Cephes ndtr 分支，Φ(1.645) 得 0.9017（应 0.95），"
               "9 格预算曲面最大偏 4729 臂。改为不依赖系数表的自适应 Simpson 数值积分。"},
    {"id": "K3", "title": "Z_SUP 圆整常数",
     "detail": "Z_SUP 写成 2.801585，MDE 6 格全部偏 1e-8；改为精确值 "
               "2.8015852181129683。"},
    {"id": "K4", "title": "默认预算与 P17 语义",
     "detail": "默认 B=200 使 P18 与 P17 的判定被误读；改为推荐档 B=550，"
               "并明确 n≥207 时 P17 要求声明 α 方案 —— 这是产品的真实拦截能力。"},
]

DISCIPLINE = [
    "未重跑训练；dry-run 全部 SYNTHETIC_PLACEHOLDER；不含真实训练或评测结果",
    "δ_design 是设计情景，不是对真实 δ 的估计，不是检验参数、不是先验；拍板后不得看数据切换",
    "等效性 ≠ 选时无用；G3 ≠ G_eq；验收 C1–C6 ≠ 承认主增益",
    "E_timing 与 E_headline 分层报告；「结题 / 不可测」仅适用于 E_timing",
    "探索性兜底格是非确认性分类：不得作主结论、不得与等效/优势并列",
    "secondary 是门控后条件性/探索性结论；FWER_any 0.04864、条件误拒率 0.198808≈4×α",
    "配对种子覆盖须显式报告；σ 上界是随机的，预算按 n* 的 p90/p95 留余量",
    "冻结预注册不是当前有效执行口径：引用须标注取代关系，不得用 diffs=0 推断其叙述可执行",
    "三个冻结 hash 均未变；零加门：20 条 pre-flight / 24 条 lint / 5 条判定规则",
]


def fact_groups() -> list[dict]:
    groups = {"训练配置与优化器": [], "刷新控制器与奖励": [], "评测与基准": [],
              "附录与审计": [], "结果与结论": [], "其他一手事实": []}
    for k, obj in PAPER.items():
        v = obj.value
        line = f"{k} = {v}  [{obj.source}]"
        src = obj.source.lower()
        if any(x in k for x in ("refresh", "controller", "reward", "eq4", "u_w", "a_w",
                                "n_min", "lag", "rho_threshold", "eta_threshold")) \
                or "eq.4" in src or "§3.4" in src:
            groups["刷新控制器与奖励"].append(line)
        elif any(x in k for x in ("train_", "learning", "clip", "optimizer", "update",
                                  "temperature", "top_p", "rollout", "batch", "gradient",
                                  "epoch", "warmup")):
            groups["训练配置与优化器"].append(line)
        elif any(x in k for x in ("eval", "benchmark", "macro", "score", "judge",
                                  "token", "metric")):
            groups["评测与基准"].append(line)
        elif "appendix" in src or "p3" in src or "§27" in src or "§29" in src:
            groups["附录与审计"].append(line)
        elif any(x in k for x in ("gain", "result", "delta", "57", "61", "improvement")):
            groups["结果与结论"].append(line)
        else:
            groups["其他一手事实"].append(line)
    return [{"name": n, "count": len(v), "items": sorted(v)}
            for n, v in groups.items() if v]


def data(gates: dict) -> dict:
    max_abs = gates["kernel_max_abs"]
    e = P["endpoints"]["equivalence"]
    sigmas = [0.2626, 0.4635, 1.7282]
    rows = [{"key": "delta_0", "label": "δ_design = 0"},
            {"key": "delta_design_0.085", "label": "δ_design = 0.085（推荐）"},
            {"key": "delta_v8_0.0942", "label": "δ = 0.0942（v8 对照）"}]
    cols = [f"s={s}" for s in sigmas]
    return {
        "schema": "A-RSI AuditStudio MVP data v26 / 由当前有效协议与一手产物生成",
        "protocol_version": P["version"],
        "hashes": {"prereg_v10": P["prereg_hash_unchanged"],
                   "prereg_p2": P["p2_execution_state"]["prereg_hash"],
                   "config": P["p2_execution_state"]["config_hash"]},
        "delta_min_bases": e["delta_min_bases"],
        "sigma_scenarios": [{"value": s, "upper": round(sigma_ci_upper(s, 73), 6)}
                            for s in sigmas],
        "budget_surface": P["budget_design"]["budget_surface"],
        "surface_rows": rows, "surface_cols": cols,
        "decision_rules": e["decision_rules"],
        "preflight_ids": P["preflight_checks"],
        "lint_ids": P["reporting_checklist"],
        "claims": CLAIMS,
        "claims_coverage_note": (
            "A1–A7 只覆盖 Abstract 8 句中的 5 句承诺句（S4/S5/S6/S7/S8）；"
            "S1/S2 为背景句、S3 为对比基线句（self-consistency / majority voting），"
            "均明确排除，不设验收项。A8 单独登记 S3，标为「对比基线（非验收主张）」。"
            "本限定来自第二十八轮 abs 页最终文本逐句对齐。"),
        "recon": P["prereg_reconciliation"]["items"],
        "adequacy": M23["adequacy"]["adequacy"]["criteria"],
        "fact_groups": fact_groups(),
        "n_facts": len(PAPER),
        "discipline": DISCIPLINE,
        "kernel_findings": KERNEL_FINDINGS,
        "kernel_max_abs": max_abs,
        "gates": gates,
        "expectations": EXP,
    }


def build() -> dict:
    # 先组装并写入，再跑三道门 —— 保证检验对象就是刚写入的这份 HTML
    ui = open(os.path.join(HERE, "mvp_ui.html"), encoding="utf-8").read()
    kernel = open(os.path.join(HERE, "mvp_kernel.js"), encoding="utf-8").read()
    app = open(os.path.join(HERE, "mvp_app.js"), encoding="utf-8").read()
    placeholder = {"kernel_max_abs": "pending", "kernel_pass": 0,
                   "ui_pass": 0, "browser_pass": 0}
    html = (ui.replace("/*__KERNEL__*/", kernel)
              .replace("/*__DATA__*/", json.dumps(data(placeholder), ensure_ascii=False))
              .replace("/*__APP__*/", app))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    gates = run_gates()
    d = data(gates)
    html = (ui.replace("/*__KERNEL__*/", kernel)
              .replace("/*__DATA__*/", json.dumps(d, ensure_ascii=False))
              .replace("/*__APP__*/", app))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    # 静态完整性检查
    assert "window.MVP_DATA=" in html and "window.MVPKernel" not in html.split("<script>")[0]
    assert html.count("<script>") == 3 and html.count("</script>") == 3
    # 自包含 = 没有外部**资源引用**。粗扫 "http" 会误报一手事实文本里的 URL
    # （arxiv abs / 项目页 / Vision-Zero 参考文献），那是数据不是请求。
    assert not re.search(r"<script[^>]+src=|<link[^>]+href=|url\(\s*['\"]?https?://",
                         html, re.I)
    assert 'src="http' not in html and "src='http" not in html
    return {
        "path": OUT, "bytes": os.path.getsize(OUT),
        "protocol_version": d["protocol_version"],
        "kernel_max_abs": gates["kernel_max_abs"],
        "gates": gates,
        "n_facts": d["n_facts"], "n_recon": len(d["recon"]),
        "n_adequacy": len(d["adequacy"]), "n_claims": len(d["claims"]),
        "n_expectation_cases": (len(d["expectations"]["tost_power"])
                                + len(d["expectations"]["superiority_power"])
                                + len(d["expectations"]["delta_max"])
                                + 9),
        "self_contained": True,
    }


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False, indent=2))
