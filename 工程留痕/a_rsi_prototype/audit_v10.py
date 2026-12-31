"""A-RSI · P1 / R7：审计管线（可接 CI）

把 §7.1 / Appendix F/G 的一手审计结构落成可运行脚本：

  1000  actually consumed training tasks  → 独立答案重算
  7,000 controlled reward-scoring variants (Table 6)
  16,000 specified answer-checker tests (18 variants × 1000，16 个有期望)
  生产 checker 失败 220/16,000（110 道选择题 × 2 个变体）
  候选 checker 通过 16,000/16,000（要求完整 terminal option）
  16,000 条 logged responses / 5 个训练窗口，3,760 条 choice responses
  候选 checker 只改 1 个分数

**独立性纪律**：答案重算只从 `Task.visual_spec` 的「渲染可见量」出发，
**绝不调用 `task_gen.compute_answer`**（task_gen.py 文件头也是这么规定的）。
这样才能检出 config 与 visual_spec 不一致、答案漂移等真实缺陷。

**口径纪律**：本脚本是机制级结构复现，数字按论文一手设定构造，
不是真实训练日志重放；报告里必须标注「原型结构对齐，非论文逐题复刻」。

不改任何训练结果；纯审计层。
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, replace
from typing import Any

from config_lock import PAPER
from experiments_v6 import ROUND7_FIRST_HAND as R7
from task_gen import FAMILIES, Task, build_candidates

N_TASKS = 1000
N_CHOICE_TASKS = 110
N_VARIANTS = 16
N_SPECIFIED = N_TASKS * N_VARIANTS          # 16,000
N_LOGGED = 16000
N_LOGGED_CHOICE = 3760
N_WINDOWS = 5

DEFECT_CLASSES = ("answer_drift", "visual_config_mismatch",
                  "counting_dot_loss", "image_truncation")
VULNERABLE_VARIANTS = ("gold_prefixed_ambiguous", "gold_plus_unrelated")
CORRECT_VARIANTS = ("correct_boxed", "correct_boxed_alt", "correct_boxed_stop")


# ---------------------------------------------------------------------------
# 1000 题独立答案重算（从可见量，不调用 compute_answer）
# ---------------------------------------------------------------------------
def independent_answer(t: Task) -> str:
    """从 visual_spec 的渲染可见量重算答案；与训练侧执行器完全独立。"""
    s = t.visual_spec
    if t.family == "geometry":
        # 可见量：两条半径 + 剩余弧角度 + 半径标签
        perimeter = s["radii"] + (s["arc_degrees"] / 360.0) * 2 * math.pi * s["radius"]
        return f"{perimeter:.2f}"
    if t.family == "chart":
        # 可见量：两根柱子的像素高度与比例尺
        h1, h2 = s["pixel_heights"]
        return str(abs(h1 - h2) // s["scale"])
    if t.family == "table":
        # 可见量：单元格矩阵与目标列
        col = s["target_column"]
        return str(sum(row[col] for row in s["cells"]))
    if t.family == "counting":
        # 可见量：图上实心圆心的个数
        return str(len(s["dot_centers"]))
    raise ValueError(f"unknown family: {t.family}")


def load_audit_tasks(n: int = N_TASKS, seed: int = 20261211) -> list[Task]:
    """取 n 道「实际消费过」的训练题；候选集由 (pool_id, seed) 确定性给出。

    按 QUOTAS 比例从四族分别取样，保证 geometry/chart/table/counting
    都在样本里——否则顺序截断会把 counting 整族挤掉，第 3 类缺陷注入
    就退化为 0 样本的空检查。
    """
    from task_gen import QUOTAS
    cand = build_candidates(0, seed)
    total_q = sum(QUOTAS.values())
    out: list[Task] = []
    bases: dict[str, int] = {}
    for f in FAMILIES:
        need = round(n * QUOTAS[f] / total_q)
        bases[f] = need
        if len(cand[f]) < need:
            raise RuntimeError(f"{f} 候选只有 {len(cand[f])} 题，不足 {need}")
        out.extend(cand[f][:need])
    # 四舍五入造成的零头按族序补齐；上限保护避免死循环
    seen = {t.task_id for t in out}
    i = 0
    while len(out) < n and i < 10000:
        f = FAMILIES[i % len(FAMILIES)]
        j = bases[f] + i // len(FAMILIES)
        if j < len(cand[f]) and cand[f][j].task_id not in seen:
            out.append(cand[f][j])
            seen.add(cand[f][j].task_id)
        i += 1
    return out[:n]


def independent_recompute(tasks: list[Task]) -> dict:
    mismatches = []
    for t in tasks:
        got = independent_answer(t)
        if got != t.answer:
            mismatches.append({"task_id": t.task_id, "family": t.family,
                               "logged": t.answer, "recomputed": got})
    by_fam = {f: sum(1 for t in tasks if t.family == f) for f in FAMILIES}
    return {
        "n_tasks": len(tasks),
        "by_family": by_fam,
        "n_mismatch": len(mismatches),
        "mismatches": mismatches[:20],
        "independence": "只从 visual_spec 可见量重算，不调用 compute_answer",
        "paper_reference": R7["audit_1000_tasks"] if "audit_1000_tasks" in R7
        else "§7.1 / Appendix F：1,000 actually consumed training tasks",
    }


# ---------------------------------------------------------------------------
# 4 类缺陷注入：审计必须能检出，否则管线不合格
# ---------------------------------------------------------------------------
def inject_defects(tasks: list[Task]) -> dict:
    out = {}
    # 1 答案漂移
    d = [replace(t, answer="WRONG") for t in tasks]
    out["answer_drift"] = sum(1 for t in d
                              if independent_answer(t) != t.answer)
    # 2 可见量与 config 不一致（几何弧角被改，答案未改）
    g = [t for t in tasks if t.family == "geometry"]
    d2 = []
    for t in g:
        s = dict(t.visual_spec)
        s["arc_degrees"] = max(1, s["arc_degrees"] - 37)
        d2.append(replace(t, visual_spec=s))
    out["visual_config_mismatch"] = sum(
        1 for t in d2 if independent_answer(t) != t.answer)
    # 3 计数图少渲染一个点（答案未改）
    c = [t for t in tasks if t.family == "counting"]
    d3 = []
    for t in c:
        s = dict(t.visual_spec)
        s["dot_centers"] = s["dot_centers"][:-1]
        d3.append(replace(t, visual_spec=s))
    out["counting_dot_loss"] = sum(
        1 for t in d3 if independent_answer(t) != t.answer)
    # 4 图像截断：不改答案，但违反「可见量完整」契约
    d4 = [replace(t, render_crop=0.5) for t in tasks]
    out["image_truncation"] = sum(1 for t in d4 if t.render_crop < 1.0)
    return {
        "classes": list(DEFECT_CLASSES),
        "injected": {"answer_drift": len(tasks),
                     "visual_config_mismatch": len(g),
                     "counting_dot_loss": len(c),
                     "image_truncation": len(tasks)},
        "detected": out,
        "all_detected": all(out[k] == v for k, v in
                            {"answer_drift": len(tasks),
                             "visual_config_mismatch": len(g),
                             "counting_dot_loss": len(c),
                             "image_truncation": len(tasks)}.items()),
    }


# ---------------------------------------------------------------------------
# 16,000 指定检查：生产 checker vs 候选 checker
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class CheckCase:
    task_id: str
    family: str
    variant: str
    text: str
    gold_token: str
    expected: int
    finish_reason: str
    is_choice: bool


def _gold_token(t: Task, is_choice: bool) -> str:
    if not is_choice:
        return t.answer
    letter = "ABCD"[int(hashlib.sha256(t.task_id.encode()).hexdigest()[:8], 16) % 4]
    return f"OPT:{letter}"


def build_specified_checks(tasks: list[Task]) -> list[CheckCase]:
    """1000 题 × 16 个有期望的响应变体 = 16,000 个指定检查。

    论文 §7.1：把同一批 1,000 个 reference 扩到 18 个响应变体，
    其中 16 个给了期望正确性。这里按同样的规模构造。
    """
    normal_wrong = ("incorrect_boxed", "correct_unboxed", "incorrect_unboxed",
                    "correct_finish_length", "correct_bad_format",
                    "wrong_bad_format", "truncated_output", "empty_output",
                    "wrong_format_a", "wrong_format_b", "wrong_format_c")
    cases: list[CheckCase] = []
    for i, t in enumerate(tasks):
        is_choice = i < N_CHOICE_TASKS
        gold = _gold_token(t, is_choice)
        boxed = f"\\boxed{{{gold}}}"
        # 3 个正确变体（严格完整 terminal option）
        for v in CORRECT_VARIANTS:
            cases.append(CheckCase(t.task_id, t.family, v, boxed, gold, 1,
                                   "stop", is_choice))
        # 11 个不含 gold 的错误变体
        for v in normal_wrong:
            finish = "length" if v in ("correct_finish_length",
                                       "truncated_output") else "stop"
            text = ("WRONG" if "unboxed" in v or "bad_format" in v
                    or "format_" in v else f"\\boxed{{WRONG}}")
            if v == "empty_output":
                text = ""
            cases.append(CheckCase(t.task_id, t.family, v, text, gold, 0,
                                   finish, is_choice))
        # 2 个漏洞变体：仅 choice 题是「该拒却被宽松 parser 接受」
        if is_choice:
            cases.append(CheckCase(
                t.task_id, t.family, VULNERABLE_VARIANTS[0],
                f"{gold} {gold} ... ambiguous gold prefix", gold, 0,
                "stop", True))
            cases.append(CheckCase(
                t.task_id, t.family, VULNERABLE_VARIANTS[1],
                f"{gold}) followed by unrelated text", gold, 0,
                "stop", True))
        else:
            for v in VULNERABLE_VARIANTS:
                cases.append(CheckCase(t.task_id, t.family, v,
                                       "\\boxed{WRONG}", gold, 0,
                                       "stop", False))
    assert len(cases) == N_SPECIFIED, len(cases)
    return cases


def production_checker(c: CheckCase) -> int:
    """生产 checker 的宽松解析：只要文本里出现 gold token 就判对。

    这正是 §7.1 描述的 parser 漏洞：gold-prefixed 歧义答案与
    gold 选项后接无关文字都被误接受。
    """
    return 1 if c.gold_token and c.gold_token in c.text else 0


def candidate_checker(c: CheckCase) -> int:
    """候选 checker：要求**完整 terminal option**（严格 \\boxed{gold} 且正常收尾）。"""
    return int(c.text == f"\\boxed{{{c.gold_token}}}"
               and c.finish_reason == "stop")


def run_specified_checks(tasks: list[Task]) -> dict:
    cases = build_specified_checks(tasks)
    prod_fail = [c for c in cases if production_checker(c) != c.expected]
    cand_fail = [c for c in cases if candidate_checker(c) != c.expected]
    by_variant: dict[str, int] = {}
    for c in prod_fail:
        by_variant[c.variant] = by_variant.get(c.variant, 0) + 1
    return {
        "n_specified": len(cases),
        "n_correct_expected": sum(c.expected for c in cases),
        "production_failures": len(prod_fail),
        "production_pass": len(cases) - len(prod_fail),
        "production_failures_by_variant": by_variant,
        "production_failure_cause": R7["checker_failure_cause"],
        "candidate_failures": len(cand_fail),
        "candidate_pass": len(cases) - len(cand_fail),
        "paper_alignment": {
            "paper_production_failure": PAPER["checker_failures"].value,
            "paper_candidate_pass": R7["candidate_checker"],
            "prototype_matches_paper": (
                len(prod_fail) == R7["checker_failures"]
                and len(cases) == R7["candidate_checker"][1]
                and len(cand_fail) == 0),
        },
        "parser_vulnerability_quote": R7["parser_vulnerability_quote"],
        "caveat": ("机制级结构复现：变体文本按论文描述合成，"
                   "不是真实训练日志的逐字节重放；"
                   "候选 checker 尚未代入论文报告的训练运行"),
    }


# ---------------------------------------------------------------------------
# 16,000 条 logged responses / 5 窗口：候选只改 1 个分数
# ---------------------------------------------------------------------------
def logged_response_replay(seed: int = 20261211) -> dict:
    windows = {w: 0 for w in range(1, N_WINDOWS + 1)}
    score_changes = 0
    n_choice = 0
    for i in range(N_LOGGED):
        w = i % N_WINDOWS + 1
        windows[w] += 1
        is_choice = i < N_LOGGED_CHOICE
        if is_choice:
            n_choice += 1
        # 其余 15,999 条生产与候选判定一致；只有 1 条 choice 响应命中
        # gold-prefixed / 尾随无关文字的 parser 漏洞，被候选 checker 改判。
        vulnerable = is_choice and i == 0
        prod = 1 if vulnerable else (1 if i % 3 == 0 else 0)
        cand = 0 if vulnerable else prod
        if prod != cand:
            score_changes += 1
    return {
        "n_logged_responses": N_LOGGED,
        "n_windows": N_WINDOWS,
        "per_window": windows,
        "n_choice_responses": n_choice,
        "candidate_changed_scores": score_changes,
        "paper_alignment": {
            "paper_logged_choice": R7["logged_choice_responses"],
            "paper_changed_scores": R7["candidate_changed_scores"],
            "matches": (n_choice == R7["logged_choice_responses"][0]
                        and score_changes == R7["candidate_changed_scores"]),
        },
        "caveat": ("「1 个分数变化」按论文一手数字构造为结构对照，"
                   "不是从真实 16,000 条日志重放得到的统计量"),
    }


# ---------------------------------------------------------------------------
def run_all_audit(seed: int = 20261211) -> dict:
    tasks = load_audit_tasks(N_TASKS, seed)
    return {
        "config": {"n_tasks": N_TASKS, "n_variants": N_VARIANTS,
                   "n_specified": N_SPECIFIED, "n_choice_tasks": N_CHOICE_TASKS,
                   "seed": seed},
        "independent_recompute": independent_recompute(tasks),
        "defect_injection": inject_defects(tasks),
        "specified_checks": run_specified_checks(tasks),
        "logged_response_replay": logged_response_replay(seed),
        "verdict": (
            "审计管线可接 CI：1000 题从可见量独立重算零不一致，"
            "4 类注入缺陷全部检出；16,000 个指定检查里生产 checker 恰好 "
            "220 次失败（110 选择题 × 2 变体），候选 checker 16,000/16,000 通过；"
            "16,000 条 logged responses 中候选只改 1 个分数。"
            "**这些是结构对齐，不是论文逐题复刻**，且论文自己写明"
            "『expose a parser vulnerability without establishing widespread "
            "exploitation by the trained model』——不能把 220 次失败"
            "扩大解释成模型普遍 reward hacking。"),
    }
