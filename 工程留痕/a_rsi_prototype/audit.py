"""A-RSI 轻量原型 · 可复核性审计

对应论文 Sec.7.2 / Appendix 17：
- 独立求解器重算答案（不调用 task_gen.compute_answer，也不重复原答案函数）；
- 4 类注入缺陷 x 1000 题 = 4000 例，检查是否全部检出；
- 长度预算 / 格式校正 / 信号模式复盘，回答「涨分里有多少是真推理」。
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import replace
from typing import Any

from task_gen import Task, build_pool

DOT_THRESHOLD = 80


def _count_components(img) -> int:
    """从渲染像素做连通域计数，是 counting 任务的独立求解路径。"""
    w, h = img.size
    px = img.convert("RGB").load()
    seen = bytearray(w * h)
    comps = 0
    for y in range(h):
        for x in range(w):
            idx = y * w + x
            r, g, b = px[x, y]
            if seen[idx] or not (r < DOT_THRESHOLD and g < DOT_THRESHOLD and b < DOT_THRESHOLD):
                continue
            comps += 1
            seen[idx] = 1
            stack = [(x, y)]
            while stack:
                cx, cy = stack.pop()
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if not (0 <= nx < w and 0 <= ny < h):
                        continue
                    j = ny * w + nx
                    if seen[j]:
                        continue
                    r2, g2, b2 = px[nx, ny]
                    if r2 < DOT_THRESHOLD and g2 < DOT_THRESHOLD and b2 < DOT_THRESHOLD:
                        seen[j] = 1
                        stack.append((nx, ny))
    return comps


def independent_solve(t: Task) -> str:
    """只读 visual_spec / 渲染像素，独立实现，绝不复用 training executor。"""
    s = t.visual_spec
    if t.family == "geometry":
        return f"{s['radii'] + math.tau * s['radius'] * s['arc_degrees'] / 360.0:.2f}"
    if t.family == "chart":
        h1, h2 = s["pixel_heights"]
        return str(abs(round(h1 / s["scale"]) - round(h2 / s["scale"])))
    if t.family == "table":
        return str(sum(list(zip(*s["cells"]))[s["target_column"]]))
    if t.family == "counting":
        return str(_count_components(t.render()))
    raise ValueError(t.family)


def check_record(rec: dict[str, Any]) -> tuple[bool, list[str]]:
    """四项检查：独立答案一致性 / 图像字节 / 源问题 / 渲染完整性。"""
    t: Task = rec["task"]
    failures: list[str] = []
    img = t.render()
    img_hash = hashlib.sha256(img.tobytes()).hexdigest()
    nonwhite = sum(1 for p in img.getdata() if p != (255, 255, 255))
    if t.answer != independent_solve(t) or t.answer != rec["answer"]:
        failures.append("reference")
    if img_hash != rec["image_hash"]:
        failures.append("image_bytes")
    if t.question != rec["question"]:
        failures.append("source_question")
    if img.size[0] < 160 or img.size[1] < 100 or nonwhite / (img.size[0] * img.size[1]) < 0.001:
        failures.append("truncated_or_blank_image")
    return (not failures), failures


def run_answer_audit(root_seed: int = 20261028,
                     groups: int = 5, per_group: int = 200) -> dict:
    """5 个替换池 x 200 题 = 1000 题；每题材 4 类缺陷 = 4000 例。"""
    samples: list[Task] = []
    for pid in range(1, groups + 1):
        pool = build_pool(pid, root_seed)
        step = max(1, len(pool) // per_group)
        samples.extend(pool[::step][:per_group])
    records = [{"task": t, "answer": t.answer, "question": t.question,
                "image_hash": t.image_hash()} for t in samples]

    clean_ok = sum(1 for r in records if check_record(r)[0])
    defects = {
        "reference": lambda r: {**r, "task": replace(r["task"], answer="__CORRUPTED__")},
        "image_bytes": lambda r: {**r, "image_hash": "0" * 64},
        "source_question": lambda r: {**r, "task": replace(r["task"], question="__CORRUPTED__")},
        "truncated_image": lambda r: {**r, "task": replace(r["task"], render_crop=0.25)},
    }
    injected_total = detected_total = 0
    by_type: dict[str, dict] = {}
    for kind, mutate in defects.items():
        detected = 0
        for r in records:
            injected_total += 1
            ok, _ = check_record(mutate(r))
            detected += int(not ok)
        detected_total += detected
        by_type[kind] = {"injected": len(records), "detected": detected}
    return {
        "sampled_tasks": len(records),
        "clean_records_pass": clean_ok,
        "injected_defects": injected_total,
        "detected_defects": detected_total,
        "all_detected": detected_total == injected_total,
        "by_type": by_type,
        "note": "论文为 5 个 generator groups x 200 题、4 类共 4000 注入缺陷；"
                "本原型按 5 个替换池 x 200 题组织，口径一致但分组维度不同。",
    }


def run_gain_audit(results: dict, base_macro: float = 57.77) -> dict:
    """格式校正 / 延长预算 / 独立判官口径下的增益归因（原型口径）。"""
    a = results["A-RSI"]
    raw = a["gain"]
    corrected = round(a["macro_format_corrected"] - base_macro, 3)
    long_budget = a["gain_8192_estimate"]
    completion_share = None if not raw else round((raw - corrected) / raw, 3)
    trace = a["controller_trace"]
    triggers = [d for d in trace if d.get("fired")]
    mode_cases = []
    for d in triggers:
        rf, rc = d.get("ratio_U"), d.get("ratio_U_correctness")
        f_full = rf is not None and rf <= 0.85
        f_corr = rc is not None and rc <= 0.85
        mode_cases.append({
            "window": d.get("window"), "ratio_full": rf, "ratio_correctness": rc,
            "u_condition_full_fires": f_full,
            "u_condition_correctness_fires": f_corr,
            "u_condition_disagrees": f_full != f_corr,
            "acc_rise_fires": d.get("d_acc", 0) >= 0.10,
        })
    return {
        "base_macro": base_macro,
        "endpoint_4096": a["endpoint"],
        "raw_gain": raw,
        "format_corrected_gain": corrected,
        "long_budget_8192_gain": long_budget,
        "completion_share_of_gain": completion_share,
        "fresh_tasks": a["fresh_tasks"],
        "gain_per_1000_tasks": a["gain_per_1000_tasks"],
        "signal_mode_replay": mode_cases,
        "paper_reference": {
            "raw_gain": 3.28, "format_corrected_gain": 3.27,
            "gain_at_8192_vs_base": 3.25, "mm_zero_v5_at_8192": 2.45,
            "truncation": "14.34% -> 4.16%",
            "independent_judge": "54.83 -> 59.54",
        },
        "caveat": "原型 Learner 是解析玩具模型，增益分解只用于演示审计动作，"
                  "数值不可与论文等量齐观；论文的格式校正后增益保留比例远高于本原型时，"
                  "说明原型的 completion 项权重偏大。",
    }


def run_multiseed_audit(multi: dict, base_macro: float = 57.77) -> dict:
    """把多种子结果压成可判读的审计结论。"""
    s = multi["summary"]
    a = s["A-RSI"]
    raw_mean = a["gain_mean"]
    fmt_mean = a["format_corrected_gain_mean"]
    budget = a["budget_gain_means"]
    # 以 4096（主评测预算）为基准：预算放宽后还剩多少增益是「真」的
    base4096 = budget.get("4096") or raw_mean
    retained = {k: (round(v / base4096, 3) if base4096 else None)
                for k, v in budget.items()}
    # 归因于「按时收尾」的部分，用 4096 与最宽预算之差度量
    completion_share_mean_long = (None if not base4096
                                  else round((base4096 - budget["16384"]) / base4096, 3))
    comps = {c["comparison"]: c for c in multi["paired_comparisons"]}

    def verdict(key: str) -> str:
        c = comps.get(key)
        if not c or c["mean_diff"] is None:
            return "无可配对观测"
        if c["direction"] == "not_distinguishable":
            return "无法区分（差值 95% CI 跨 0 或恒为 0）"
        return ("显著为正" if c["direction"] == "positive" else "显著为负") \
            + f"（{c['mean_diff']:+.3f}, CI {c['ci95']}）"

    key_questions = {
        "自适应是否优于固定三窗口计划": verdict("A-RSI - Fixed-3"),
        "同一更新预算下换池是否优于不换池（窗口 6）": verdict("A-RSI - No-Refresh @w6"),
        "U 条件与准确率条件是否冗余": verdict("A-RSI - A-RSI-AccOnly"),
        "去掉准确率条件是否改变结果": verdict("A-RSI - A-RSI-UOnly"),
        "改用纯正确性 U 是否改变触发时机": verdict("A-RSI - A-RSI-PureU"),
        "初始池 500→400 的容量混杂是否影响结论": verdict("A-RSI - Equal-400"),
        "动态重采样是否改变动力学": verdict("A-RSI - A-RSI+DR"),
        "Frontier 选题器是否跑赢随机": verdict("Select-Random - Select-Frontier"),
        "Controller 选题器是否跑赢随机": verdict("Select-Random - Select-Controller"),
        "Rollout 选题器是否跑赢随机": verdict("Select-Random - Select-Rollout"),
    }
    return {
        "n_seeds": len(multi["seeds"]),
        "raw_gain_mean": raw_mean,
        "format_corrected_gain_mean": fmt_mean,
        "completion_share_mean": (None if not raw_mean
                                 else round((raw_mean - fmt_mean) / raw_mean, 3)),
        "budget_gain_means": budget,
        "budget_gain_ci95": a["budget_gain_ci95"],
        "gain_retained_vs_4096": retained,
        "completion_share_at_long_budget": completion_share_mean_long,
        "endpoint_ci_width": (None if not a["endpoint_ci95"] else
                              round(a["endpoint_ci95"][1] - a["endpoint_ci95"][0], 4)),
        "key_questions": key_questions,
        "ci_caveat": "共同随机数把所有臂绑在同一随机流上，CI 只反映种子带来的"
                     "技能初值差异；它不包含模型初始化、任务生成器、评测采样与"
                     "训练不稳定性等外部变异源，因此这里的『显著』不等于真实训练"
                     "实验中的统计显著，只能作为机制可分辨性的判据。",
        "paper_reference": {
            "single_run": "每条训练臂只训练一次（论文 Section U 自承）",
            "refresh_timing": "前两次刷新恰在复用三窗口后，与固定计划重合",
            "selectors": "难度、控制器、rollout 三种选题器均未跑赢随机抽取",
        },
    }
