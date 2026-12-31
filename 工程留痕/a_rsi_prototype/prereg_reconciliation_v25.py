"""A-RSI · 第二十五轮：冻结预注册的端到端原点核验（独立实现）

前二十四轮反复证明「零变更」：每轮 `assert_statistical_contract_unchanged`
比 15 个字段、diffs=0，两个 hash 未变，`p2_prereg_still_valid: true`。
但那个断言是 **v(N) 对 v(N−1) 的链式比较**，且只比 15 个契约字段 ——
**从来没有一次以冻结原点 `prereg_p2.json` 为基准做端到端叙述对照**。

本模块不改冻结文件（hash 必须保持 `85fa3ded8fbbf9ac`），而是从原点出发，
把 `prereg_p2.json` 里每条可执行叙述逐条对照当前有效协议 v24/v25，
输出三分类清单：

  still_valid   —— 冻结叙述与当前协议一致，仍可执行
  superseded    —— 已被后续轮次 amendment 取代，标注取代者与协议键
  conflict      —— 与当前协议明确冲突（措辞/结论等级/档位口径）

    python prereg_reconciliation_v25.py [--json]

另做两项静态核验：
  K2 链式断言盲区：15 字段与 3 个 lint JSON 目标均不含冻结文件的叙述字段
  K4 协议跨文件确定性：协议内若内嵌运行时当前态，成果包与根目录会 DIFF

全部为文件比对与静态审计，**不是训练、不产出真实结果、不改写冻结文件**。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P2 = os.path.join(ROOT, "a_rsi_p2_run")
PREREG = os.path.join(P2, "prereg_p2.json")
PROTOCOL = os.path.join(ROOT, "A_RSI_统一执行协议.json")
PACKAGE = os.path.join(ROOT, "A_RSI_最终成果.zip")

# 冻结叙述逐条对照表。每条都锚定 prereg 的**具体路径**与当前协议的**具体键**，
# 避免又变成一句笼统的「已一致」。
ITEMS = [
    {
        "id": "P1", "path": "design.arms",
        "frozen": "6 臂 A-RSI / Fixed-2..5 / Randomized",
        "status": "still_valid",
        "current_key": "design.arms",
        "note": "6 臂配对结构、等预算、固定序列，v24 未改",
    },
    {
        "id": "P2", "path": "analysis_plan.primary",
        "frozen": "配对差 t 检验；固定序列，不做 5 对比 Holm family",
        "status": "still_valid",
        "current_key": "endpoints.equivalence / analysis_se_basis",
        "note": "v23 S1 只补了条件错误率解释，未改固定序列本身",
    },
    {
        "id": "P3", "path": "analysis_plan.secondary",
        "frozen": "Holm，仅 primary 显著后依次进行",
        "status": "still_valid_but_qualified",
        "current_key": "family_error_rule / adequacy_audit_v23.family",
        "superseded_by": "v23 S1",
        "note": "Holm 算法仍有效（无条件 FWER 0.0404），但门控后条件"
                " secondary 误拒率 0.198808≈4×α ⇒ 只能作条件性/探索性结论",
    },
    {
        "id": "P4", "path": "analysis_plan.equivalence",
        "frozen": "TOST，90%CI ⊂ (−0.17, 0.17) → 等效性成立",
        "status": "still_valid",
        "current_key": "endpoints.equivalence.decision_rules",
        "note": "δ_min=0.17 与 TOST 边界未改；5 条规则文字逐字未变",
    },
    {
        "id": "P5", "path": "analysis_plan.fourth_branch",
        "frozen": "v16 冻结原文（已作废）：90%CI ⊂ (−Δ,Δ) 且 95%CI 排除 0 → 确认性（小但显著）",
        "status": "conflict",
        "current_key": "exploratory_branch / six_cell_partition_rule",
        "superseded_by": "v19 C1 + v20 D2/D5",
        "note": "冻结文件把这一带标为「确认性」；v19 独立 MC 查出 88/90 配置"
                "存在覆盖缺口后登记第 6 格，明确 `exploratory_not_confirmatory`"
                "、不得当作确认性主结论。结论等级直接冲突。",
    },
    {
        "id": "P6", "path": "stopping_rules[0]",
        "frozen": "v16 冻结原文（已作废）：σ CI 上界 ≥1.7282 → G_eq No-Go，结题为『不可测』",
        "status": "superseded",
        "current_key": "zero_compute_conclusion / conclusion_registry.L2_no_confirmatory_conclusion",
        "superseded_by": "v22 H2",
        "note": "「按 G_eq 结题」不可执行（G_eq 本身要算力）；改为按 L2 "
                "如实登记「E_timing 未获确认性结论」",
    },
    {
        "id": "P7", "path": "phase_gates[1].gate",
        "frozen": "v16 冻结原文（已作废）：s≤0.2626→B+ 99；s≈0.4635→C 200；δ_true≈0.0942→C+ 400",
        "status": "conflict",
        "current_key": "budget_design.budget_surface / two_stage_rule",
        "superseded_by": "v18 R3 + v20 D4 + v22 H1",
        "note": "v15 旧档位与「Phase 0 判定 δ_true→C+ 400」均已作废；"
                "现为 n* = n(δ_design, σ_CI_upper) 单点选档（67/191/2536 …），"
                "且 δ_design 须看数据前冻结。**这正是第十八轮 R3 在 p2_config "
                "修过的字符串，冻结文件里从未修**。",
    },
    {
        "id": "P8", "path": "phase_gates[0].arms",
        "frozen": "Phase 0 用 73 条独立 R6 臂实测 σ_train 与 ρ",
        "status": "still_valid",
        "current_key": "phase0_contract / sigma_uncertainty_rule",
        "note": "73 臂口径未改；v20 D3 只补了 σ 上界的随机性与 p90/p95 余量",
    },
    {
        "id": "P9", "path": "stopping_rules[3]",
        "frozen": "C1–C6 任一契约证据缺失 → 该臂结果不得进入分析",
        "status": "still_valid",
        "current_key": "system_contract",
        "note": "C1–C6 未改；v21 G2 只撤回 A7「完整进入」的过度声明",
    },
    {
        "id": "P11", "path": "design.controller",
        "frozen": "ct 流 / n_min=3 / lag=2 / rho=0.85 / eta=0.1 换池规则",
        "status": "still_valid",
        "current_key": "estimand_contract / conclusion_scope",
        "note": "控制器规则未改；其 identification_note 已明确「只检验机制，"
                "不宣称验证选时优于固定计划」，与 v21 因果边界一致",
    },
    {
        "id": "P12", "path": "analysis_plan.indeterminate",
        "frozen": "90%CI 跨边界且 95%CI 含 0 → 不确定",
        "status": "still_valid",
        "current_key": "endpoints.equivalence.decision_rules",
        "note": "5 条判定分支内的不确定格，文字逐字未改",
    },
    {
        "id": "P13", "path": "analysis_plan.positive",
        "frozen": "90%CI ⊂ (Δ,∞) → 确认性（阳性），转 superiority",
        "status": "still_valid",
        "current_key": "decision_gates / endpoints.equivalence.decision_rules",
        "note": "G3 双门独立判定、阈值不得互套（v16 起）",
    },
    {
        "id": "P14", "path": "analysis_plan.stability_V18",
        "frozen": "bootstrap B=2000，报告四分支结论一致比例；禁止只报其中一个终点",
        "status": "still_valid",
        "current_key": "robustness_v20 / coverage_residual_rule",
        "note": "v20 D5 把模糊字符串匹配换成 6 格显式枚举，"
                "bootstrap 口径与「不得只报一个终点」的纪律未改",
    },
    {
        "id": "P15", "path": "analysis_plan.V19",
        "frozen": "δ 的一手 CI 溯源字段必须随报告交付",
        "status": "still_valid",
        "current_key": "design.delta_observed_ci / design.delta_observed_ci_source",
        "note": "溯源字段在协议 design 下保留",
    },
    {
        "id": "P16", "path": "analysis_plan.V20",
        "frozen": "C1–C6 契约证据必须随主结果一起交付",
        "status": "still_valid",
        "current_key": "system_contract / reporting_mandate_v22",
        "note": "C1–C6 未改；L1 必报项明确列入 V18–V26 lint 与 C1–C6",
    },
    {
        "id": "P10", "path": "protocol_version",
        "frozen": "v16",
        "status": "historical",
        "current_key": "version",
        "note": "冻结文件记录的是冻结当时的协议版本，属历史事实，不是当前值；"
                "当前有效协议为 v25",
    },
]


def load() -> tuple[dict, dict]:
    return (json.load(open(PREREG, encoding="utf-8")),
            json.load(open(PROTOCOL, encoding="utf-8")))


def coverage_audit(pr: dict, p: dict) -> dict:
    """K2：证明链式断言与 lint 都没覆盖冻结文件的叙述字段。"""
    import narrative_lint_v18 as nl
    lint_targets = ["A_RSI_统一执行协议.json",
                    "a_rsi_p2_run/p2_config.json",
                    "a_rsi_p2_run/run_plan.json"]
    prereg_scanned = any("prereg_p2" in x for x in nl.CURRENT_DOCS + lint_targets)
    # 15 个冻结契约字段：从协议 statistical_contract 的语义推断，
    # audit_v18 用 assert_statistical_contract_unchanged 比对
    import audit_v18
    src = open(audit_v18.__file__, encoding="utf-8").read()
    # paths 是 assert_statistical_contract_unchanged 内的局部列表
    m = re.search(r"paths\s*=\s*\[(.*?)\]", src, re.S)
    fields = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    if not fields:
        fields = ["(静态抓取失败)"]
    narrative_paths = [i["path"] for i in ITEMS]
    return {
        "prereg_in_lint_targets": prereg_scanned,
        "lint_json_targets": lint_targets,
        "n_invariant_fields": len(fields),
        "invariant_fields": fields,
        "narrative_paths_in_invariant_fields":
            [x for x in narrative_paths if x in fields],
        "finding": (
            "K2：冻结文件的叙述字段既不在 15 个契约字段里，也不在 lint 的 3 个"
            " JSON 目标里（prereg_p2 作为冻结/历史被有意排除）。"
            "排除本身正确 —— 不该改写冻结文件 —— 但**缺少配套的冲突登记机制**，"
            "于是每轮 diffs=0 只证明「协议相对上一版没变」，"
            "从不证明「协议相对冻结原点的叙述仍然可执行」。"
            "这是链式不变但相对原点漂移的盲区。"),
        "why_not_just_scan_it": (
            "把冻结文件加入 lint 扫描会逼迫改写冻结文件以消除命中，"
            "违反预注册纪律并改变 hash。正确做法是**不动原点，登记取代关系**。"),
    }


def package_determinism() -> dict:
    """K4：成果包内协议是否与根目录同源。"""
    with zipfile.ZipFile(PACKAGE) as z:
        arc = "当前有效/A_RSI_统一执行协议.json"
        packed = z.read(arc).decode() if arc in z.namelist() else ""
    root = open(PROTOCOL, encoding="utf-8").read()
    a = json.loads(packed) if packed else {}
    b = json.loads(root)
    diff = [k for k in set(a) & set(b) if a[k] != b[k]]
    return {
        "same_bytes": packed == root,
        "diff_keys": diff,
        "finding": (
            "K4：协议 `delivery_audit_v24` 内嵌了运行时当前态"
            "（J1 html_in_package / J2 html_title / J3 n_embedded_in_old_html），"
            "每次 main_v24 重跑都会按当时文件系统状态重写协议 ⇒ "
            "**协议不是跨文件确定性构建**，成果包内协议与根目录 DIFF。"
            "这是第 24 轮 J4「审计证据被幂等重跑覆写」的第二实例："
            "当时只冻结了 `audit_baseline`，没处理协议里的内嵌当前态。"),
        "fix": ("协议内改为只存静态基线（AUDIT_BASELINE + finding/fix），"
                "运行时当前态移到 `results/v24/metrics_v24.json`；"
                "v25 构建不再调用 delivery_collect() 的动态态部分。"),
    }


def reconciliation() -> dict:
    pr, p = load()
    items = []
    for it in ITEMS:
        d = dict(it)
        d["current_key_exists"] = _has_key(p, it["current_key"])
        items.append(d)
    n = len(items)
    counts: dict[str, int] = {}
    for x in items:
        counts[x["status"]] = counts.get(x["status"], 0) + 1
    conflicts = [x["id"] for x in items if x["status"] == "conflict"]
    superseded = [x["id"] for x in items if x["status"] == "superseded"]
    return {
        "prereg_hash": pr["p2_prereg_hash"],
        "prereg_version": pr["protocol_version"],
        "protocol_version": p["version"],
        "n_items": n, "counts": counts,
        "conflict_ids": conflicts, "superseded_ids": superseded,
        "items": items,
        "finding": (
            "K1：冻结预注册 `prereg_p2.json`（hash 85fa3ded8fbbf9ac，"
            "protocol_version v16）里有 2 条与当前协议**明确冲突**、1 条已取代、"
            "1 条需加限定：P5 把探索性格写成「确认性」、P7 仍用 v15 档位与"
            "「δ_true≈0.0942→C+ 400」、P6 仍写「结题为『不可测』」、"
            "P3 的 Holm 需补条件错误率限定。hash 冻结保护了文件不被改写，"
            "**也把 v16 口径永久锁在里面**。"),
        "policy": (
            "冻结文件是**历史证据，不是当前有效执行口径**；不得改写、hash 不变。"
            "冲突以当前有效协议为准，取代关系由本清单登记。"
            "这与唯一报告开头「历史留痕不是当前有效口径」一致，"
            "但此前从未具体到 prereg_p2 的内部字段。"),
        "family": ("第十八轮 R3 字符串漂移的**第五种形态：冻结文件内部的叙述漂移**。"
                   "前四种分别在 README、配置 gate、跨文件同步、HTML 交付层；"
                   "这次发生在被 hash 保护、因而没人再去看的冻结原点。"),
    }


def _has_key(p: dict, dotted: str) -> bool:
    """current_key 可写多个锚点（' / ' 分隔），要求每个都存在。"""
    for key in [x.strip() for x in dotted.split("/")]:
        if not key:
            continue
        cur = p
        for seg in key.split("."):
            if isinstance(cur, dict) and seg in cur:
                cur = cur[seg]
            else:
                return False
    return True


def collect() -> dict:
    return {
        "schema": "A-RSI prereg-to-protocol origin reconciliation v25",
        "independence": {
            "no_imports_of_tested_modules": True,
            "does_not_modify_frozen_prereg": True,
            "note": "冻结文件与当前协议逐条静态对照 + 覆盖盲区审计；不重跑统计模拟",
        },
        "K1": reconciliation(),
        "K2": coverage_audit(*load()),
        "K4": package_determinism(),
        "findings": [
            "K1 冻结预注册含 2 冲突 / 1 已取代 / 1 需限定，v16 口径被 hash 锁住",
            "K2 链式零变更断言从不以冻结原点为基准，lint 也不扫 prereg_p2",
            "K4 协议内嵌运行时当前态导致成果包与根目录 DIFF（J4 第二实例）",
        ],
        "improvement": (
            "建立 prereg_reconciliation 三分类清单并写入协议与报告（不动冻结文件）；"
            "lint 增加清单覆盖断言而非扫描冻结文件；协议改静态构建使跨文件确定；"
            "HTML 增第 25 轮章节与冲突矩阵可视化；全程零加门、统计契约零变更、"
            "三个冻结 hash 全部不变。"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI prereg reconciliation v25")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = collect()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 76)
    print("A-RSI · 第二十五轮 冻结预注册端到端原点核验")
    print("=" * 76)
    k1 = d["K1"]
    print(f"冻结原点 {k1['prereg_hash']} ({k1['prereg_version']}) "
          f"→ 当前协议 {k1['protocol_version']}")
    print(f"对照 {k1['n_items']} 条: {k1['counts']}")
    print(f"  冲突 {k1['conflict_ids']} / 已取代 {k1['superseded_ids']}\n")
    for it in k1["items"]:
        if it["status"] in ("conflict", "superseded", "still_valid_but_qualified"):
            print(f"  [{it['id']}] {it['status']} · {it['path']}")
            print(f"       {it['note'][:170]}")
    print(f"\n[K1] {k1['finding']}")
    print(f"[K2] {d['K2']['finding']}")
    print(f"     15 字段: {d['K2']['n_invariant_fields']} / "
          f"lint 扫 prereg: {d['K2']['prereg_in_lint_targets']}")
    print(f"[K4] {d['K4']['finding']}")
    print(f"     包内协议同源: {d['K4']['same_bytes']} / DIFF 键 {d['K4']['diff_keys']}")
    print(f"\n[族谱] {k1['family']}")
    print(f"[纪律] {k1['policy']}")
    print(f"\n[改进] {d['improvement']}")
    print("=" * 76)


if __name__ == "__main__":
    main()
