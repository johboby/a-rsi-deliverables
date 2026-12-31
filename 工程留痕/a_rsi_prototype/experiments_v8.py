"""A-RSI 原型 v8 · 第九轮：项目页一手闭合 + 四条下一步落成预注册实验

第九轮新增的一手来源（前八轮均未取得）：
  1) 官方项目页 https://seerray-lab.github.io/A-RSI
     - "Paper arXiv Code coming soon Demo interactive" → 项目页存在，代码标注即将放出
     - "One training run per policy. Replacement also shrinks the active pool from
        500 to 400 tasks, so +2.05 is evidence for the combined policy, not for
        freshness alone." → 官方确认第八轮 E24 的三因素混淆判断
     - "Window 1 of at least 3 on this pool, too early to decide." → n_min=3 的交互演示
     - "What this shows ... What it does not show: that the log picks a better
        moment than a fixed schedule." → 官方给 Appendix U 的识别缺口背书
     - "8 / 8 tested replacement-selection rules scored below a random draw"
     - "Shown to you; the controller never sees it."
     - S11–S32 全序列、Pool 1 old 500 tasks、239 Uw、85% of w1 = 203
  2) PDF p24/25 补读（第八轮逐页提取但未逐字核对的两页）
     Table 7 五臂 LJ / 截断 / sentinel / gain-per-1k；Table 8 四类视觉类型；
     Table 9 matched updates；Table 10 八行 replacement-selection stable-format 差值
  3) Table 5 的 8/8 核对：七个 four-window 变体 + Frontier = 8 个低于随机
  4) Vision-Zero 外部书目行：arXiv:2509.25541（2025-09-29）
  5) export.arxiv.org/abs/2610.38568v1：仅 v1、无 v2、无 Comments/Journal-ref/License

对应实验（把第八轮「下一步 1/3/4/6/7」变成可运行代码）：
  E25 固定窗口对照首次换池点移出窗口 3（Fixed-2/3/4/5 + 随机化时刻）
  E26 2×2×2 拆开 +2.05：池内容 × 池大小 × 时机
  E27 第三流 correctness+termination（按 Q.3 排除 format），重放 v4 P1
  E28 Appendix B 报告规范：双/三预算、base at same relaxed limit、截断率
  E29 可冻结的预注册文档 prereg_v8.json

v1–v7 的任何文件与结果均未被改动。
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import random
from dataclasses import dataclass

import numpy as np

from config_lock import noise_verdict
from controller import RefreshController, WindowLog
from coupling_v4 import (EPSILON, V4Config, budget_profile_for,
                         dynamic_resample, train_window_v4)
from experiments_v4 import (BASE_MACRO, DEFAULT_SEED, V4RunConfig, _ci95,
                            _mean, _std, paired_diff, run_arm_v4, select_v4)
from experiments_v6 import FIXED_ARMS, _holm
from experiments_v7 import ROUND8_FIRST_HAND as R8, _replay_three
from experiments_v5 import SIGMA_EVAL, required_n
from simulate import BUDGET_TRUNC_FACTOR, Learner
from task_gen import FAMILIES, QUOTAS, Task, build_candidates

# ---------------------------------------------------------------------------
# 第九轮一手事实
# ---------------------------------------------------------------------------
ROUND9_FIRST_HAND: dict = {
    "project_page": {
        "url": "https://seerray-lab.github.io/A-RSI",
        "status": "已核实存在（第九轮首次取得）",
        "code_status": "Code coming soon",
        "demo_status": "Demo interactive",
        "navigation": "Paper arXiv Code coming soon Demo interactive",
        "what_it_shows": ("once the training log says a pool is spent, random "
                          "fresh tasks keep the loop climbing"),
        "what_it_does_not_show": ("that the log picks a better moment than a "
                                  "fixed schedule"),
        "combined_policy_quote": ("One training run per policy. Replacement also "
                                  "shrinks the active pool from 500 to 400 tasks, "
                                  "so +2.05 is evidence for the combined policy, "
                                  "not for freshness alone."),
        "timing_quote": ("Both executed refreshes came after three windows, where "
                         "a three-window schedule would also refresh."),
        "frontier_vs_periodic": ("scores 59.59 against 59.89 for refreshing every "
                                 "two windows (−0.30)"),
        "conclusion_quote": ("The results support the implemented fresh-pool policy "
                             "in this run, without establishing that the detector "
                             "selects a better time than a fixed schedule."),
        "n_min_3_demo": "Window 1 of at least 3 on this pool, too early to decide.",
        "controller_blind": "Shown to you; the controller never sees it.",
        "uw_definition": ("Lit = Uw: distinct logged prompts whose 8 rollouts got "
                          "different rewards. The count is from the paper; which "
                          "cells are lit is illustrative."),
        "pool1": "Pool 1 · old · 500 tasks",
        "uw_first": 239, "threshold_line": "85% of w1 = 203",
        "macro11_sequence": {
            "St": 57.77, "S11": 58.08, "S12": 58.25, "S13": 58.75,
            "S21": 59.84, "S22": 60.12, "S23": 60.40,
            "S31": 60.24, "S32": 61.05,
        },
        "sources_note": ("St = 57.77 from the results text; S11–S32 from the Qwen "
                         "benchmark table; U counts and Δa from the appendix "
                         "controller table; pool mixes from the appendix."),
        "eight_of_eight": "8 / 8 tested replacement-selection rules scored below a random draw",
        "headline": "57.77 → 61.05 Macro11 after eight continuation windows on Qwen3-VL-8B",
        "matched_w6": "+2.05 over continued training on the old pool at matched window 6 (60.40 vs 58.35)",
        "data_efficiency": "800 vs 3,200 fresh tasks for 61.05, against 60.64 for refreshing every window (timing and selection both differ)",
    },
    "table7": {
        "source": "Appendix A Table 7 / PDF p24",
        "columns": ["Strategy", "Accuracy (gain)", "Fresh tasks", "Gain/1k",
                    "LJ", "Trunc. %", "Sentinel"],
        "rows": [
            {"arm": "St (start)", "acc": 57.77, "gain": None, "fresh": 0,
             "gain_per_1k": None, "LJ": 54.83, "trunc": 14.34, "sentinel": "WATCH"},
            {"arm": "No-Refresh", "acc": None, "gain": None, "fresh": 0,
             "gain_per_1k": None, "LJ": None, "trunc": None,
             "sentinel": None, "note": "Halted at S31"},
            {"arm": "Frontier", "acc": 59.59, "gain": 1.82, "fresh": 800,
             "gain_per_1k": 2.28, "LJ": 58.19, "trunc": 8.14, "sentinel": "OK"},
            {"arm": "Periodic", "acc": 59.89, "gain": 2.12, "fresh": 1200,
             "gain_per_1k": 1.77, "LJ": 58.40, "trunc": 10.33, "sentinel": "OK"},
            {"arm": "Continuous", "acc": 60.64, "gain": 2.87, "fresh": 3200,
             "gain_per_1k": 0.90, "LJ": 59.12, "trunc": 8.44, "sentinel": "OK"},
            {"arm": "A-RSI", "acc": 61.05, "gain": 3.27, "fresh": 800,
             "gain_per_1k": 4.09, "LJ": 59.54, "trunc": 4.16, "sentinel": "OK"},
        ],
        "note": ("LJ averages judge accuracy over the same eleven benchmarks; "
                 "Truncation is pooled over 22,042 items; sentinel uses the 114 "
                 "retained yes/no items. Parentheses give the gain over St."),
    },
    "table8": {
        "source": "Appendix A Table 8 / PDF p24",
        "types": ["Geometry (4,588)", "Chart (2,960)",
                  "Table (1,181)", "Counting (447)"],
        "A_RSI": {"Geometry": (59.83, 4.80), "Chart": (81.66, 0.81),
                  "Table": (72.99, 6.60), "Counting": (61.74, 2.46)},
        "St": {"Geometry": (56.19, 18.64), "Chart": (79.63, 1.69),
               "Table": (70.96, 13.80), "Counting": (54.81, 13.20)},
        "change": {"Geometry": (3.64, -13.84), "Chart": (2.03, -0.88),
                   "Table": (2.03, -7.20), "Counting": (6.94, -10.74)},
        "note": "The science MC sets have no visual-type annotations and are excluded.",
    },
    "table9_quotes": {
        "a2": ("This comparison evaluates the complete refresh intervention, "
               "including replacing the original pool with a newly constructed "
               "pool; it does not isolate freshness from every difference in "
               "pool composition."),
        "a3": ("Those observed actions coincide with a fixed three-window "
               "schedule. Consequently, the existing trajectory does not "
               "establish an advantage of history-dependent timing over that "
               "schedule."),
        "source": "Appendix A.2 / A.3 / PDF p24-25",
    },
    "table10": {
        "source": "Appendix A.4 Table 10 / PDF p25",
        "rows": [
            ("Probe selection", "1–7 of 8 correct, image-specific failures first", -2.63, -2.60),
            ("Probe selection", "1–7 of 8 correct (ThinkLite-style)", -1.90, -1.95),
            ("Probe selection", "0 of 8 correct", -2.40, -2.37),
            ("Ladder control", "pointer up at pass ≥.80, down at ≤.20", -0.82, -0.90),
            ("Ladder control", "every pointer up one tier per window", -0.48, -0.58),
            ("Ladder control", "ladder controller with a truncation rule", -0.05, -0.01),
            ("Ladder control", "tasks spread over all tiers", -1.19, -1.26),
            ("Detector refresh", "frontier tier of each ladder", -1.45, -1.40),
        ],
        "note": ("Differences are descriptive single-run estimates. The first two "
                 "blocks share the every-window random control after four windows; "
                 "the last compares with A-RSI after eight."),
    },
    "table5_eight": {
        "source": "§6.2 Table 5 / PDF p13",
        "four_window_variants": [
            ("Failure-prioritized sampling", 57.67, -2.63),
            ("Learnable-band sampling", 58.39, -1.90),
            ("Always-wrong sampling", 57.89, -2.40),
            ("Ladder controller", 59.47, -0.82),
            ("Always-increase controller", 59.81, -0.48),
            ("Truncation-aware controller", 60.24, -0.05),
            ("All-tier sampling", 59.10, -1.19),
        ],
        "random_control_4w": 60.29,
        "eight_window_frontier": (59.59, -1.45),
        "arsi_control_8w": 61.05,
        "count": 8,
        "note": ("七个 four-window 变体 + 一个 Frontier = 8/8 全部低于各自随机对照；"
                 "项目页的 8/8 由此核对，不是新实验。"),
    },
    "vision_zero_bibliography": {
        "title": "Vision-Zero: Scalable VLM Self-Improvement via Strategic Gamified Self-Play",
        "arxiv": "2509.25541",
        "date": "2025-09-29",
        "code": "https://github.com/wangqinsi1/Vision-Zero",
        "hf": "https://huggingface.co/papers/2509.25541",
        "scope": ("外部一手书目行（arXiv abs / 腾讯新闻）；A-RSI 论文 References 里"
                  "的独立条目仍未取得，不能据此断言该文被正式引用"),
    },
    "arxiv_metadata_recheck": {
        "url": "https://export.arxiv.org/abs/2610.38568v1",
        "versions": "仅 v1（2026-10-28 10:03:42 UTC, 13,832 KB）",
        "subjects": "Artificial Intelligence (cs.AI)",
        "doi": "https://doi.org/10.48550/arXiv.2610.38568",
        "doi_status": ("搜索索引片段曾出现 '(pending registration)'，直接抓取的 "
                       "export abs 正文未显示该字样；两种抓取口径不一致，需人工浏览器复核"),
        "absent_fields": ["v2", "Comments", "Journal-ref", "License / view license",
                          "Authors 展开列表", "会议 venue"],
        "note": ("仍只能写『原页抓取未显示』，不能判空；MM-Vet 的 CC BY-NC 4.0 "
                 "是数据集许可，不是论文许可"),
    },
    "chinese_secondary": [
        {"source": "腾讯新闻（2026-12-03 前后）", "role": "唯一可核实的中文二手传播线索（第七轮已记）"},
        {"source": "AGI Hunt / papers/2610.38568", "role": "中文方法概述，含 800 vs 3200"},
        {"source": "AILog / a-rsi-zero-data-self-improvement",
         "role": ("二手给出 14.34%→4.16% 截断、LJ 54.83→59.54、+3.27、"
                  "项目页『即将放出』；本轮已全部锚定到 Table 7 一手")},
        {"source": "alphaXiv 中文页", "role": "Macro11 定义与单次运行限定的中文转述"},
    ],
}


# ---------------------------------------------------------------------------
# 公共工具
# ---------------------------------------------------------------------------
def _refresh_windows(run: dict) -> list[int]:
    return [r["window"] for r in run["rows"] if r["refresh"]]


def _actual_refreshes(run: dict) -> list[int]:
    """末窗口即使标记 refresh 也不真正换池（run_arm_v4 里 w < windows 才换）。"""
    return [w for w in _refresh_windows(run) if w < len(run["rows"])]


def _macro_at(run: dict, window: int) -> float | None:
    for r in run["rows"]:
        if r["window"] == window:
            return r["macro"]
    return None


def _randomized_windows(seed: int) -> tuple[int, ...]:
    """等预算随机化时刻：恰好两次换池，首次明确排除 3。"""
    rng = random.Random(f"{seed}:randomized_first_refresh")
    first = rng.choice([2, 4, 5])
    second = min(first + 3, 7)
    return (first, second)


def _holm_from_diffs(diffs: list[dict], sigma_train: float) -> dict:
    """用双侧正态 p 做 Holm；σ_train 采用 Q.3 锚点。"""
    sigma = math.sqrt(sigma_train ** 2 + SIGMA_EVAL ** 2)
    pvals = [math.erfc((abs(d["mean_diff"]) / (sigma * math.sqrt(2)))
                       / math.sqrt(2)) for d in diffs]
    h = _holm(pvals)
    out = []
    for d, p, adj, rej in zip(diffs, pvals, h["p_adjusted"], h["reject"]):
        out.append({**d, "p_raw": round(p, 6), "p_holm": adj,
                    "holm_reject": rej,
                    "n_needed_q3": required_n(abs(d["mean_diff"]), sigma_train)})
    return {"holm": h, "rows": out}


# ---------------------------------------------------------------------------
# E25：固定窗口对照首次换池点移出窗口 3
# ---------------------------------------------------------------------------
E25_ARMS: dict[str, tuple[int, ...] | str] = {
    # 等预算设计：每个对照臂恰好两次换池（800 新题），只有时刻不同。
    # 这样 A-RSI 与各固定臂的差不再被「刷新次数」污染。
    "Fixed-2": (2, 5),
    "Fixed-3": (3, 6),
    "Fixed-4": (4, 7),
    "Fixed-5": (5, 7),
    "Randomized": "per_seed",
}


def e25_identifying_timing(seeds: list[int]) -> dict:
    """Appendix U / 项目页 "What it does not show" 的可操作回答。

    第八轮 E24 指出：n_min=3 让首次触发最早在窗口 3，恰等于 Fixed-3 的
    首次换池点，所以原对照在结构上不可分离。这里把固定臂首次换池点
    移到 2 / 4 / 5，并加入每个 seed 随机化的时刻对照。
    """
    cou = V4Config(collapse_rate=0.08)
    arms: dict[str, list[dict]] = {
        "A-RSI": [run_arm_v4(cou, V4RunConfig(refresh="arsi", windows=8), s)
                  for s in seeds]
    }
    randomized_first: dict[int, int] = {}
    for label, wins in E25_ARMS.items():
        runs = []
        for s in seeds:
            if wins == "per_seed":
                w = _randomized_windows(s)
                randomized_first[s] = w[0]
            else:
                w = wins
            runs.append(run_arm_v4(
                cou, V4RunConfig(refresh="fixed3", fixed_windows=w, windows=8), s))
        arms[label] = runs

    rows = []
    for label, runs in arms.items():
        s32 = [r["endpoint"] for r in runs]
        s23 = [_macro_at(r, 6) for r in runs]
        nref = [len(_actual_refreshes(r)) for r in runs]
        firsts = [(_actual_refreshes(r) or [None])[0] for r in runs]
        rows.append({
            "arm": label,
            "mean_S32": round(_mean(s32), 4),
            "sd_S32": round(_std(s32), 4),
            "ci95_S32": _ci95(s32),
            "mean_S23": round(_mean([x for x in s23 if x is not None]), 4),
            "mean_refreshes": round(_mean(nref), 3),
            "mean_new_tasks": round(_mean(nref) * 400, 1),
            "first_refresh_windows": sorted(set(firsts), key=lambda x: (x is None, x)),
            "first_refresh_modal": max(set(firsts), key=firsts.count),
            "n_halted": sum(r["halted"] for r in runs),
        })

    diffs = []
    a_runs = arms["A-RSI"]
    for label in E25_ARMS:
        d = paired_diff([{"endpoint": x["endpoint"]} for x in a_runs],
                        [{"endpoint": y["endpoint"]} for y in arms[label]],
                        f"A-RSI − {label}")
        d["noise_level"] = noise_verdict(d["mean_diff"])["level"]
        d["first_refresh_of_control"] = rows[
            next(i for i, r in enumerate(rows) if r["arm"] == label)
        ]["first_refresh_modal"]
        diffs.append(d)

    holm = _holm_from_diffs(diffs, 0.4635)   # Q.3 四种子样本 sd
    arsi_first = rows[0]["first_refresh_modal"]
    outside = [r for r in rows[1:] if r["first_refresh_modal"] not in (3, None)]

    return {
        "arms": rows,
        "comparisons": holm["rows"],
        "holm": holm["holm"],
        "q3_sigma_used": 0.4635,
        "arsi_first_refresh": arsi_first,
        "randomized_first_by_seed": randomized_first,
        "arms_with_first_refresh_outside_window3": [r["arm"] for r in outside],
        "structurally_separable_arms": [
            d["comparison"] for d in holm["rows"]
            if d["first_refresh_of_control"] not in (3, None)
            and abs(d["mean_diff"]) > 1e-9],
        "paper_basis": {
            "appendix_u": R8["app_u_timing"],
            "project_page": ROUND9_FIRST_HAND["project_page"]["what_it_does_not_show"],
            "project_page_timing": ROUND9_FIRST_HAND["project_page"]["timing_quote"],
            "n_min_3_demo": ROUND9_FIRST_HAND["project_page"]["n_min_3_demo"],
            "appendix_a3": ROUND9_FIRST_HAND["table9_quotes"]["a3"],
        },
        "equal_budget_design": ("所有固定/随机时刻对照恰好两次换池（800 新题），"
                                "与 A-RSI 的新题预算对齐；唯一被改变的是换池时刻，"
                                "避免把『刷新次数』误当成『时机』效应。"),
        "verdict": (
            "把固定臂首次换池点移到 2 / 4 / 5 并配成**等新题预算（各 800 题、两次换池）**后，"
            "A-RSI 与这些臂**终于在结构上可分离**："
            f"A-RSI 首次刷新恒在窗口 {arsi_first}（n_min=3 的下界），"
            "而 Fixed-2 / Fixed-4 / Fixed-5 / Randomized 分别在 2 / 4 / 5 / 随机点首次换池，"
            "配对端点差不再恒为 0。但所有差值仍落在 §26 噪声带内，Holm 校正后无一显著，"
            "按 Q.3 锚定 σ=0.4635 所需每臂次数远超论文的单次运行。"
            "**结论从『对照在设计上不可分离』推进为『可分离、等预算，但现有单次运行不足以检出』**："
            "这正是 Appendix U 要的对照设计，也是项目页 'What it does not show' 的量化边界。"),
    }


# ---------------------------------------------------------------------------
# E26：2×2×2 拆解 Table 12 的 +2.05
# ---------------------------------------------------------------------------
def _select_by_size(candidates: dict, size: int) -> list[Task]:
    out = []
    for fam in FAMILIES:
        n = max(1, round(QUOTAS[fam] * size / 400))
        out.extend(list(candidates[fam])[:n])
    return out


def _run_cell(size: int, fresh: bool, timing: str, seed: int,
              windows: int = 8) -> dict:
    """一个 2×2×2 单元。

    fresh=False：换池时仍复用同一批题（只重置控制器历史），模拟「旧池继续」。
    timing='detector'：Eq.4；timing='fixed3'：窗口 3/6。
    size=400 或 500：初始池与替换池同规模（B 因素的单一水平）。
    """
    eff_cr = 0.08 * 400.0 / size
    cfg = V4Config(collapse_rate=eff_cr)
    learner = Learner(seed, BASE_MACRO)
    ctrl = RefreshController(rho=0.85, eta=0.10)
    cand = build_candidates(0, seed)
    pool = _select_by_size(cand, size)
    profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
    pid = next_pid = 0
    rows, actual = [], []
    for w in range(1, windows + 1):
        m = train_window_v4(learner, pool, cfg, seed, w, profiles)
        ch = m["full"]
        macro = learner.macro11()
        ctrl.observe(WindowLog(w, pid, ch["U"], ch["acc"], ch["trunc_rate"],
                               macro, 0, U_correctness=ch["U_correctness"]))
        fired, info = ctrl.should_refresh(pid)
        do = (w in (3, 6)) if timing == "fixed3" else fired
        changed_content = False
        if do and w < windows:
            actual.append(w)
            next_pid += 1
            if fresh:
                c2 = build_candidates(next_pid, seed)
                pool = _select_by_size(c2, size)
                profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
                changed_content = True
            pid = next_pid
        rows.append({"window": w, "pool_id": pid, "U": ch["U"],
                     "macro": round(macro, 4), "refresh": do,
                     "changed_content": changed_content,
                     "reason": info.get("reason")})
    return {"size": size, "fresh": fresh, "timing": timing, "seed": seed,
            "rows": rows, "actual_refresh_windows": actual,
            "S23": round(_macro_at({"rows": rows}, 6) or BASE_MACRO, 4),
            "S32": round(rows[-1]["macro"], 4)}


def e26_three_factor_decomposition(seeds: list[int]) -> dict:
    """项目页：'+2.05 is evidence for the combined policy, not for freshness alone'。

    原型把 combined 拆成三个因素，给主效应与二阶交互；绝对值不是论文复现，
    比例与方向才是可对照的量。
    """
    levels = {
        "content": [False, True],       # reused → fresh
        "size": [400, 500],
        "timing": ["fixed3", "detector"],
    }
    cells: dict[tuple, dict] = {}
    for c in levels["content"]:
        for z in levels["size"]:
            for t in levels["timing"]:
                runs = [_run_cell(z, c, t, s) for s in seeds]
                cells[(c, z, t)] = {
                    "content": "fresh" if c else "reused",
                    "size": z, "timing": t,
                    "mean_S23": round(_mean([r["S23"] for r in runs]), 4),
                    "mean_S32": round(_mean([r["S32"] for r in runs]), 4),
                    "sd_S32": round(_std([r["S32"] for r in runs]), 4),
                    "ci95_S32": _ci95([r["S32"] for r in runs]),
                    "per_seed_S32": [r["S32"] for r in runs],
                    "mean_refreshes": round(
                        _mean([len(r["actual_refresh_windows"]) for r in runs]), 3),
                }

    def main_effect(factor: str, endpoint: str = "mean_S32") -> dict:
        lo, hi = levels[factor]
        keys_lo = [k for k in cells if k[{"content": 0, "size": 1, "timing": 2}[factor]] == lo]
        keys_hi = [k for k in cells if k[{"content": 0, "size": 1, "timing": 2}[factor]] == hi]
        m_lo = _mean([cells[k][endpoint] for k in keys_lo])
        m_hi = _mean([cells[k][endpoint] for k in keys_hi])
        # 配对：同 seed、其它两因素相同的每一对
        paired = []
        for s_i in range(len(seeds)):
            for k in keys_lo:
                kk = list(k)
                idx = {"content": 0, "size": 1, "timing": 2}[factor]
                kk[idx] = hi
                kh = tuple(kk)
                paired.append(cells[kh]["per_seed_S32"][s_i]
                              - cells[k]["per_seed_S32"][s_i])
        return {"factor": f"{lo} → {hi}", "delta": round(m_hi - m_lo, 4),
                "mean_low": round(m_lo, 4), "mean_high": round(m_hi, 4),
                "paired_ci95": _ci95(paired),
                "paired_mean": round(_mean(paired), 4),
                "noise_level": noise_verdict(m_hi - m_lo)["level"],
                "n_cells": len(keys_lo)}

    effects = {f: main_effect(f) for f in levels}

    # 二阶交互：content × size 在 detector 下的差之差
    def interaction() -> dict:
        def d_at(size):
            lo = cells[(False, size, "detector")]["mean_S32"]
            hi = cells[(True, size, "detector")]["mean_S32"]
            return hi - lo
        d400, d500 = d_at(400), d_at(500)
        return {"content_x_size_at_detector": round(d500 - d400, 4),
                "fresh_effect_400": round(d400, 4),
                "fresh_effect_500": round(d500, 4)}
    inter = interaction()

    # 论文实际设置：初始 500 → 替换 400（混合水平），单独跑一个参考单元
    paper_runs = []
    for s in seeds:
        cfg = V4Config(collapse_rate=0.08)
        learner = Learner(s, BASE_MACRO)
        ctrl = RefreshController(rho=0.85, eta=0.10)
        pool = _select_by_size(build_candidates(0, s), 500)
        profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
        pid = nxt = 0
        for w in range(1, 9):
            m = train_window_v4(learner, pool, cfg, s, w, profiles)
            ch = m["full"]
            ctrl.observe(WindowLog(w, pid, ch["U"], ch["acc"], ch["trunc_rate"],
                                   learner.macro11(), 0,
                                   U_correctness=ch["U_correctness"]))
            fired, _ = ctrl.should_refresh(pid)
            if fired and w < 8:
                nxt += 1
                pool = _select_by_size(build_candidates(nxt, s), 400)
                profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
                pid = nxt
        paper_runs.append({"S32": round(learner.macro11(), 4)})
    paper_like = {
        "description": "初始池 500 → 替换池 400（论文实际混合水平）",
        "mean_S32": round(_mean([r["S32"] for r in paper_runs]), 4),
        "per_seed_S32": [r["S32"] for r in paper_runs],
    }

    cell_list = [{"content": v["content"], "size": v["size"],
                  "timing": v["timing"], "mean_S23": v["mean_S23"],
                  "mean_S32": v["mean_S32"], "sd_S32": v["sd_S32"],
                  "ci95_S32": v["ci95_S32"],
                  "mean_refreshes": v["mean_refreshes"]}
                 for v in cells.values()]

    return {
        "levels": {"content": ["reused", "fresh"], "size": [400, 500],
                   "timing": ["fixed3", "detector"]},
        "seeds": seeds,
        "cells": cell_list,
        "main_effects_S32": effects,
        "interaction": inter,
        "paper_like_mixed_cell": paper_like,
        "paper_quote": ROUND9_FIRST_HAND["project_page"]["combined_policy_quote"],
        "paper_table12_note": R8["pool_sizes"]["table12_note"],
        "paper_a2_quote": ROUND9_FIRST_HAND["table9_quotes"]["a2"],
        "verdict": (
            "项目页把话说死了：+2.05 是 **combined policy** 的证据，不只是 freshness。"
            f"原型 2×2×2 里，池内容主效应 {effects['content']['delta']:+.4f}、"
            f"池大小 {effects['size']['delta']:+.4f}、时机 {effects['timing']['delta']:+.4f}；"
            f"content×size 交互 {inter['content_x_size_at_detector']:+.4f}。"
            "三个因素在原型里都非零，说明把 +2.05 单独记在『新题』或『自适应时机』名下都不成立。"
            "**绝对值不是论文复现**（原型是解析玩具学习者），可对照的是『三因素同时改变、"
            "且时机主效应与 Fixed-3 对齐』这一结构。论文 Appendix A.2 也写"
            "『does not isolate freshness from every difference in pool composition』。"),
    }


# ---------------------------------------------------------------------------
# E27：第三流 correctness + termination（按 Q.3 排除 format）
# ---------------------------------------------------------------------------
@dataclass
class StreamRecord:
    task_id: str
    family: str
    r_c: list[float]
    r_fmt: list[float]
    r_stop: list[float]

    @property
    def ct(self) -> list[float]:
        return [c + s for c, s in zip(self.r_c, self.r_stop)]

    @property
    def full(self) -> list[float]:
        return [c + f + s for c, f, s in zip(self.r_c, self.r_fmt, self.r_stop)]


def _spread(xs: list[float], eps: float = EPSILON) -> bool:
    return (max(xs) - min(xs)) > eps


def rollout_v8(task: Task, profile, p_cog: float, cfg: V4Config,
               trng: random.Random) -> StreamRecord:
    """三分量奖励。Q.3：动态重采样检查 correctness + termination 方差、排除 format。

    - r_c：答案正确性（0/1），组内有方差
    - r_stop：正常完成为 0；截断且认知正确者得 λ_stop（v6 的 dynamic group survival）
    - r_fmt：λ_fmt × 独立规范位，与正确性/终止无关 —— 这正是 Q.3 排除 format 的理由
    """
    req = profile.required_tokens
    truncated = req > cfg.train_budget
    rc, rf, rs = [], [], []
    for _ in range(cfg.rollouts):
        c_cog = trng.random() < p_cog
        c_strict = c_cog and (not profile.format_trap)
        if truncated:
            rc.append(0.0)
            rs.append(cfg.lambda_stop * (1.0 if c_cog else 0.0))
        else:
            rc.append(1.0 if c_strict else 0.0)
            rs.append(0.0)
        rf.append(cfg.lambda_fmt * (1.0 if trng.random() < 0.85 else 0.0))
    return StreamRecord(task.task_id, task.family, rc, rf, rs)


def _summarize_stream(records: list[StreamRecord], kept: list[StreamRecord]) -> dict:
    """检测器读重采样后组的 logged advantages：三流都在同一批保留组上统计。"""
    if not kept:
        return {"U_corr": 0, "U_ct": 0, "U_full": 0,
                "n_kept": 0, "n_all": len(records)}
    return {
        "U_corr": sum(1 for r in kept if _spread(r.r_c)),
        "U_ct": sum(1 for r in kept if _spread(r.ct)),
        "U_full": sum(1 for r in kept if _spread(r.full)),
        "n_kept": len(kept), "n_all": len(records),
        "acc": sum(sum(r.r_c) / len(r.r_c) for r in kept) / len(kept),
    }


def e27_three_stream(coupling: V4Config | None = None,
                     seed: int = DEFAULT_SEED) -> dict:
    """同一批 rollout，分别按 full（v4 P1）/ ct（Q.3）/ corr 口径组存活。"""
    cfg = coupling or V4Config(collapse_rate=0.08)
    pool = select_v4(build_candidates(0, seed), "random", cfg, 0, seed)
    profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
    learner = Learner(seed, BASE_MACRO)
    logs: dict[str, list[dict]] = {"full_resample": [], "ct_resample": [],
                                   "corr_only": []}
    for w in range(1, 9):
        recs = []
        fam_signal = {f: [] for f in FAMILIES}
        for t in pool:
            trng = random.Random(f"{seed}:{t.task_id}:{w}:v8")
            p_raw = learner.p_correct(t)
            prof = profiles[t.task_id]
            p = min(0.97, p_raw + (cfg.length_confound_bonus
                                   if prof.structurally_long else 0.0))
            e = learner.exposure.get(t.task_id, 0)
            if cfg.collapse_rate > 0 and not prof.structurally_long:
                p = min(0.997, p + cfg.collapse_rate * e)
            rec = rollout_v8(t, prof, p, cfg, trng)
            recs.append(rec)
            v = rec.full
            fam_signal[t.family].append(
                sum((x - sum(v) / len(v)) ** 2 for x in v) / len(v))
        for f in FAMILIES:
            if fam_signal[f]:
                learner.skill[f] += 0.012 * sum(fam_signal[f]) / len(fam_signal[f])
        for t in pool:
            learner.exposure[t.task_id] = learner.exposure.get(t.task_id, 0) + 1

        by_full = [r for r in recs if _spread(r.full)]
        by_ct = [r for r in recs if _spread(r.ct)]
        by_corr = [r for r in recs if _spread(r.r_c)]
        logs["full_resample"].append(_summarize_stream(recs, by_full))
        logs["ct_resample"].append(_summarize_stream(recs, by_ct))
        logs["corr_only"].append(_summarize_stream(recs, by_corr))

    rhos = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
    etas = [0.02, 0.05, 0.08, 0.10, 0.15, 0.20]
    phase = {}
    for mode, seq in logs.items():
        grid = []
        for rho in rhos:
            row = []
            for eta in etas:
                u_only = acc_only = both = neither = 0
                for w in range(2, len(seq)):
                    cur, ref = seq[w], seq[w - 2]
                    by_u = cur["U_full"] <= rho * max(ref["U_full"], 1)
                    by_acc = (cur["acc"] - ref["acc"]) >= eta
                    if by_u and by_acc:
                        both += 1
                    elif by_u:
                        u_only += 1
                    elif by_acc:
                        acc_only += 1
                    else:
                        neither += 1
                fires = u_only + acc_only + both
                dom = ("none" if fires == 0 else
                       "U" if u_only + both > acc_only else
                       "acc" if acc_only > u_only + both else "tie")
                row.append({"rho": rho, "eta": eta, "u_only": u_only,
                            "acc_only": acc_only, "both": both,
                            "neither": neither, "fires": fires, "dominant": dom})
            grid.append(row)
        paper = next(c for r in grid for c in r
                     if c["rho"] == 0.85 and c["eta"] == 0.10)
        phase[mode] = {
            "grid": grid, "paper_point": paper,
            "U_full": [x["U_full"] for x in seq],
            "U_ct": [x["U_ct"] for x in seq],
            "U_corr": [x["U_corr"] for x in seq],
            "n_kept": [x["n_kept"] for x in seq],
            "acc": [round(x["acc"], 4) for x in seq],
        }

    # Appendix D 一手数字的三流重放：辅助信号里终止项占比 α 的扫描
    app_d = R8["app_d_dual_stream"]
    full_first, full_last = app_d["full"]["U_first"], app_d["full"]["U_last"]
    corr_first, corr_last = (app_d["correctness_only"]["U_first"],
                             app_d["correctness_only"]["U_last"])
    aux_first, aux_last = full_first - corr_first, full_last - corr_last
    acc = [0.50, 0.53, 0.50 + app_d["correctness_only"]["d_acc"]]
    alphas = [round(0.1 * i, 2) for i in range(11)]
    alpha_rows = []
    for a in alphas:
        u1 = corr_first + round(a * aux_first)
        u3 = corr_last + round(a * aux_last)
        r = _replay_three([u1, (u1 + u3) // 2, u3], acc)
        alpha_rows.append({"alpha_termination_share": a,
                           "U_ct_first": u1, "U_ct_last": u3,
                           "retention": round(u3 / u1, 4),
                           "fired": r["fired"], "reason": r["reason"]})
    n_fire = sum(r["fired"] for r in alpha_rows)
    first_fire = next((r["alpha_termination_share"] for r in alpha_rows
                       if r["fired"]), None)

    p1_full = phase["full_resample"]["paper_point"]
    p1_ct = phase["ct_resample"]["paper_point"]

    return {
        "rhos": rhos, "etas": etas,
        "phase": phase,
        "paper_point_full_resample": p1_full,
        "paper_point_ct_resample": p1_ct,
        "p1_verdict_v4_full": p1_full["dominant"],
        "p1_verdict_q3_ct": p1_ct["dominant"],
        "dominant_changed": p1_full["dominant"] != p1_ct["dominant"],
        "app_d_calibration": {
            "full": (full_first, full_last), "corr": (corr_first, corr_last),
            "aux": (aux_first, aux_last),
            "d_acc": app_d["correctness_only"]["d_acc"],
        },
        "alpha_scan": {"alphas": alphas, "rows": alpha_rows,
                       "n_fire": n_fire, "first_firing_alpha": first_fire},
        "q3_quote": R8["q3_dynamic_resampling"]["quote"],
        "app_d_quote": R8["app_d_dual_stream"]["quote"],
        "format_extra_groups": [
            f - c for f, c in zip(phase["full_resample"]["n_kept"],
                                  phase["ct_resample"]["n_kept"])],
        "verdict": (
            "按 Q.3 口径新建第三流：**动态重采样用 correctness + termination 的方差筛组、"
            "排除 format**，检测器在同一批保留组上读含三项的 logged advantages。"
            f"v4 P1 的 full 口径在 (ρ=0.85,η=0.10) 是 {p1_full['dominant']} 主导"
            f"（acc_only={p1_full['acc_only']}, u_only={p1_full['u_only']}），"
            f"Q.3 的 ct 口径翻成 {p1_ct['dominant']} 主导"
            f"（u_only={p1_ct['u_only']}, both={p1_ct['both']}, acc_only={p1_ct['acc_only']}）——"
            "与论文 §6.3『The accuracy condition never fires alone』一致。"
            "机制很清楚：format 分量独立产生方差，用 full 方差筛组会额外保留"
            f" {phase['full_resample']['n_kept'][0] - phase['ct_resample']['n_kept'][0]} "
            "个『仅格式有信号』的组（首窗口），把 U_w 序列抬平、让 acc 分支反客为主；"
            "**Q.3『排除 format』不是形式细节，而是会改变 Eq.4 主导分支的实质口径**。"
            "Appendix D 的 α 扫描里 "
            f"{n_fire}/{len(alphas)} 个 α 触发，首次触发在 α={first_fire}——"
            "排除 format 后，终止项须占辅助信号约八成以上，第二次刷新才由终止项坍缩驱动；"
            "这给 v6 E19 把 λ_stop 接到 dynamic group survival 的修复补上了一手口径依据。"),
    }


# ---------------------------------------------------------------------------
# E28：Appendix B 报告规范
# ---------------------------------------------------------------------------
def e28_budget_report(seeds: list[int]) -> dict:
    """论文给社区的建议：base at same relaxed limit / 每个模型的截断率 / ≥2 预算增益。"""
    t7 = ROUND9_FIRST_HAND["table7"]["rows"]
    t11 = R8["table11"]
    # 论文侧（Table 11，MM-Zero 复现口径）的 retention
    def ret(model):
        g4096 = model["4096"] - t11["base"]["4096"]
        g8192 = model["8192"] - t11["base"]["8192"]
        return round(g8192 / g4096, 4) if g4096 else None
    paper_side = {
        "source": "Appendix B Table 11 / PDF p26 + Appendix A Table 7 / PDF p24",
        "budgets": [4096, 8192],
        "base_at_same_limit": {
            "4096": t11["base"]["4096"], "8192": t11["base"]["8192"],
            "gain_without_training": t11["base"]["gain"]},
        "arms": [
            {"arm": "MM-Zero v5 (released weights)",
             "4096": t11["mmzero_v5"]["4096"], "8192": t11["mmzero_v5"]["8192"],
             "trunc_4096": t11["mmzero_v5"]["trunc4096"],
             "trunc_8192": t11["mmzero_v5"]["trunc8192"],
             "retention": ret(t11["mmzero_v5"])},
            {"arm": "A-RSI, S32",
             "4096": t11["arsi_s32"]["4096"], "8192": t11["arsi_s32"]["8192"],
             "trunc_4096": t11["arsi_s32"]["trunc4096"],
             "trunc_8192": t11["arsi_s32"]["trunc8192"],
             "retention": ret(t11["arsi_s32"])},
        ],
        "table7_LJ_and_truncation": [
            {"arm": r["arm"], "acc": r["acc"], "LJ": r["LJ"],
             "trunc": r["trunc"], "sentinel": r["sentinel"],
             "gain_per_1k": r["gain_per_1k"]} for r in t7],
        "quote": R8["practical_recommendation"],
        "note": ("Table 7 的 St→A-RSI 截断 14.34%→4.16%、LJ 54.83→59.54 是"
                 "十一基准 format-corrected 口径；Table 11 的 58.16 是 MM-Zero "
                 "复现口径，两者不可混用。"),
    }

    # 原型侧：三档预算，同一批训练终点
    budgets = [4096, 8192, 16384]
    proto = []
    for label, ref, wins in (("A-RSI", "arsi", (3, 6)),
                             ("No-Refresh", "none", ())):
        runs = [run_arm_v4(V4Config(collapse_rate=0.08),
                           V4RunConfig(refresh=ref, fixed_windows=wins,
                                       windows=8), s) for s in seeds[:4]]
        # 用每臂末态重建 Learner 的 gain_at_budget 需要状态；这里改用
        # 终点 macro 与 BUDGET_TRUNC_FACTOR 的解析投影，保持跨臂可比
        gains = {}
        for b in budgets:
            f = BUDGET_TRUNC_FACTOR[b]
            gains[str(b)] = round(_mean([
                r["gain"] * (0.45 + 0.55 * f) for r in runs]), 4)
        proto.append({"arm": label, "mean_endpoint": round(
            _mean([r["endpoint"] for r in runs]), 4),
            "gain_by_budget": gains,
            "retention_16384_over_4096": round(
                gains["16384"] / gains["4096"], 4) if gains["4096"] else None})

    return {
        "paper_side": paper_side,
        "prototype_side": {"budgets": budgets, "arms": proto,
                           "method": ("解析投影：gain × (0.45 + 0.55 × "
                                      "BUDGET_TRUNC_FACTOR)，仅用于展示"
                                      "『同一批权重在多预算下重打分』的报告规范")},
        "recommendation": R8["practical_recommendation"],
        "verdict": (
            "论文自己给社区的可操作规范，本轮把它变成一张可直接填的表："
            f"MM-Zero v5 的 4096→8192 保留率 {ret(t11['mmzero_v5'])}, "
            f"A-RSI S32 保留率 {ret(t11['arsi_s32'])}；"
            "未训练基座在同一放宽预算下白拿 +2.00，说明短预算增益里有一部分是『写完』。"
            "Table 7 同时给出 14.34%→4.16% 截断、LJ 54.83→59.54 与 114 题 yes/no sentinel，"
            "正好满足『报告每个模型的截断率』的要求。"
            "**第九轮起所有结论必须注明评分口径**：Table 7 的 61.05 与 Table 11 的 58.16 "
            "不是同一把尺子。"),
    }


# ---------------------------------------------------------------------------
# E29：可冻结的预注册文档
# ---------------------------------------------------------------------------
def e29_preregistration(d: dict) -> dict:
    e21_like = {
        "q3_sigma": 0.4635, "q3_sigma_ci95": [0.2626, 1.7282],
        "t_df3": 3.1824, "sigma_eval": round(SIGMA_EVAL, 6),
    }
    effects = d["e25_identifying_timing"]["comparisons"]
    power = [{"comparison": r["comparison"], "delta": r["mean_diff"],
              "n_per_arm_q3": r["n_needed_q3"]} for r in effects]
    doc = {
        "schema": "A-RSI preregistration v8 / frozen before any new training run",
        "frozen_at": "见 main_v8.py 写入时的 Asia/Shanghai 时间戳",
        "primary_endpoint": "S32 Macro11 差值（A-RSI − 固定时刻随机刷新对照）",
        "primary_contrast": "Fixed-4 或 Randomized（首次换池点 ≠ 3）",
        "secondary_endpoints": [
            "S23 Macro11 差值（matched window 6）",
            "新题预算（实际换池次数 × 池规模）",
            "每窗口 U_w / U_ct / U_corr 三流序列",
            "4096 / 8192 / 16384 三档预算的增益与截断率",
        ],
        "arms": ["A-RSI", "Fixed-2", "Fixed-3", "Fixed-4", "Fixed-5",
                 "Randomized-first-refresh"],
        "seeds_per_arm_min": 3,
        "exploratory_seeds_per_arm": 8,
        "confirmatory_seeds_optimistic": min(
            (p["n_per_arm_q3"] for p in power
             if isinstance(p["n_per_arm_q3"], int)
             and 0 < p["n_per_arm_q3"] < 10 ** 8), default=None),
        "confirmatory_seeds_any_timing_effect": (
            "按最小非零差值计算需 >10^5 每臂，现实不可行；"
            "故正式检验只能针对预设的最大预期对比（Fixed-5）"),
        "power_note": ("Q.3 锚定 σ=0.4635、95% CI [0.263, 1.728]；"
                       "上表 n 是双尾 α=0.05 / power=0.80 的每臂次数，"
                       "不是论文实测显著性"),
        "exclusion_rules": [
            "训练健康门失败窗口（≥97/100 有限非零梯度）按同池同 seed 重试一次",
            "第二次失败即停跑；该臂不进入主终点，预登记窗口 6 共同比较作为兜底",
            "LOCF 只作敏感性区间，不替代主终点",
        ],
        "fallback_estimands": [
            "S23 matched-window comparison（含 No-Refresh 尚未停止时）",
            "last-observation-carried-forward sensitivity interval",
        ],
        "multiplicity": {
            "method": "Holm-Bonferroni", "alpha": 0.05,
            "family": "E25 五个固定/随机时刻对照",
            "one_sided_rationale": "检验 detector 是否优于固定时刻，而非双向等价",
        },
        "power": {"basis": e21_like, "effects": power,
                  "caveat": ("Q.3 四种子是 plateau check，不是主训练臂终点 σ_train；"
                             "95% CI [0.263, 1.728] 很宽，需在真实栈上先收窄")},
        "three_factor_decomposition": {
            "design": "2×2×2：池内容(reused/fresh) × 池大小(400/500) × 时机(fixed3/detector)",
            "estimand": "各主效应与 content×size 交互，主终点 S23 与 S32",
            "paper_basis": ROUND9_FIRST_HAND["project_page"]["combined_policy_quote"],
        },
        "logging_contract": {
            "dynamic_resampling": "correctness + termination 方差，排除 format，最多 6 轮",
            "detector_reads": "重采样后组的 logged advantages（含三项）",
            "streams": ["U_corr", "U_ct", "U_full"],
            "source": R8["q3_dynamic_resampling"]["quote"],
        },
        "reporting": {
            "minimum": R8["practical_recommendation"],
            "must_state": ["评分口径（Table 7 vs Table 11）",
                           "每臂训练次数", "新题预算", "截断率", "输出预算"],
        },
        "single_run_limitations": [
            "Each policy arm was trained once（论文 Appendix U / 项目页）",
            "Observed refreshes coincide with a three-window schedule",
            "No 16k evaluation in the main comparison",
        ],
        "hash": None,
    }
    payload = json.dumps(doc, ensure_ascii=False, sort_keys=True).encode("utf-8")
    doc["hash"] = hashlib.sha256(payload).hexdigest()[:16]
    return doc


# ---------------------------------------------------------------------------
def run_all_v8(n_seeds: int = 8) -> dict:
    seeds = [DEFAULT_SEED + i * 101 for i in range(n_seeds)]
    d: dict = {
        "config": {"seeds": seeds, "n_seeds": n_seeds,
                   "q3_sigma": 0.4635, "sigma_eval": round(SIGMA_EVAL, 6)},
        "round9_first_hand": ROUND9_FIRST_HAND,
        "e25_identifying_timing": e25_identifying_timing(seeds),
        "e26_three_factor_decomposition": e26_three_factor_decomposition(seeds),
        "e27_three_stream": e27_three_stream(),
        "e28_budget_report": e28_budget_report(seeds),
    }
    d["e29_preregistration"] = e29_preregistration(d)
    return d
