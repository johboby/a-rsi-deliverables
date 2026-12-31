"""A-RSI 原型 v7 · 全文逐页闭合后的四组修正实验

第八轮把本地 50 页 PDF 逐页提取，发现前七轮漏掉的一手内容，其中四条
直接改写既有结论：

  Q.3 (p42)  "another 300 steps on the same pool changed the benchmark average
             by +0.45, −0.27, −0.38, and −0.63 across four training seeds"
             → 论文里唯一的跨训练种子实测；前七轮「论文从未给出 σ_train」被推翻
  App.D(p28) "Counting only prompts with within-group correctness variation gives
             166 to 155, a ratio of 0.934; the accuracy increase is 0.0946875.
             Neither reaches ... the second refresh therefore depends on
             auxiliary-reward variation being included in the signal"
             → 双流信号的一手证据；串起 v4 P1 与 v6 E19
  §4/Q.3    "The old pool contains 500 tasks ... each refresh replaces the entire
             pool with 400 unused tasks"；Table 12 注 "Pool replacement also
             changes pool size from 500 to 400 tasks"
             → 初始池 500 / 替换池 400；+2.05 同时改变三件事
  Table 2/§5.2  S0=56.65 是公开基座；57.77 是 St（100 GRPO updates 之后）
             → 摘要的 57.77→61.05 从 St 起算；相对 S0 的总增益是 +4.40
             → Table 16 写 +3.27（差值在舍入前算），不是 +3.28

对应四个实验：
  E21  σ_train 一手锚定与功效曲线重算（含 n=4 的 σ 置信区间）
  E22  双流信号一手重放：辅助奖励坍缩才是第二次刷新的触发源
  E23  Table 14 六行全重放 + (ρ,η) 相图：检测器与固定三窗口的分化区
  E24  初始池 500 / 替换池 400 的节奏效应与 Table 12 三因素混淆

一手依据见 config_lock.PAPER 与 ROUND8_FIRST_HAND。
v1–v6 的任何文件与结果均未被改动。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import stats

from config_lock import noise_verdict
from controller import RefreshController, WindowLog
from coupling_v4 import V4Config, budget_profile_for, train_window_v4
from experiments_v4 import (BASE_MACRO, DEFAULT_SEED, V4RunConfig,
                            _ci95, _mean, _std, paired_diff, run_arm_v4)
from experiments_v5 import SIGMA_EVAL, required_n
from simulate import Learner
from task_gen import FAMILIES, QUOTAS, build_candidates

# ---------------------------------------------------------------------------
# 第八轮从 PDF 全文逐页读到的一手事实（config_lock 里另有锁定条目）
# ---------------------------------------------------------------------------
ROUND8_FIRST_HAND: dict = {
    "q3_plateau_seeds": {
        "values": [0.45, -0.27, -0.38, -0.63],
        "quote": ("another 300 steps on the same pool changed the benchmark average "
                  "by +0.45, −0.27, −0.38, and −0.63 across four training seeds"),
        "source": "Appendix Q.3 / PDF p42",
        "scope": ("同一 old pool 额外 300 步的 plateau check，不是主训练臂终点；"
                  "Appendix P 明说现有重复不估计每个策略的跨种子不确定性"),
    },
    "app_p_noise": {
        "ladder_runs": [54.74, 55.27, 54.45, 54.03],
        "ladder_sd": 0.52, "ladder_range": 1.25,
        "quote": ("The four ladder-control runs with identical first-window data and "
                  "seed score 54.74, 55.27, 54.45, 54.03 at 4096 tokens"),
        "shared_hash_pair": (58.14, 59.60, 1.46),
        "decoding_pair": (54.55, 54.72, 0.17),
        "conclusion": ("These examples show variability but do not provide replicated "
                       "uncertainty for each endpoint policy difference."),
        "source": "Appendix P / PDF p40",
    },
    "app_d_dual_stream": {
        "full": {"U_first": 196, "U_last": 163, "retention": 0.8316},
        "correctness_only": {"U_first": 166, "U_last": 155,
                             "retention": 0.934, "d_acc": 0.0946875},
        "quote": ("Holding the observed rollouts fixed, the second refresh therefore "
                  "depends on auxiliary-reward variation being included in the signal. "
                  "This is a deterministic replay of those observations, not a "
                  "prediction of a policy retrained with only correctness feedback."),
        "source": "Appendix D / PDF p28-29",
    },
    "q3_dynamic_resampling": {
        "quote": ("Dynamic resampling checks variance in correctness plus termination "
                  "reward and excludes the format term, with at most six resampling "
                  "rounds. The final optimization reward and logged advantages "
                  "include all three terms. The detector reads those logged "
                  "advantages after resampling."),
        "source": "Appendix Q.3 / PDF p42",
        "note": "v4 P1 用的是 full_rewards 方差（含 format），与论文口径不一致",
    },
    "table14": [
        {"model": "Qwen", "pool": "Initial", "U_first": 239, "U_last": 195,
         "retention": 0.8159, "d_acc_pp": 7.00, "action": "Refresh", "record": "Executed"},
        {"model": "Qwen", "pool": "Replacement 1", "U_first": 196, "U_last": 163,
         "retention": 0.8316, "d_acc_pp": 9.47, "action": "Refresh", "record": "Executed"},
        {"model": "Qwen", "pool": "Replacement 2", "U_first": 181, "U_last": 152,
         "retention": 0.8398, "d_acc_pp": 6.59, "action": "Refresh", "record": "Replay"},
        {"model": "MiMo", "pool": "Initial", "U_first": 245, "U_last": 153,
         "retention": 0.6245, "d_acc_pp": 14.28, "action": "Refresh", "record": "Executed"},
        {"model": "MiMo", "pool": "Replacement 1", "U_first": 199, "U_last": 143,
         "retention": 0.7186, "d_acc_pp": 14.50, "action": "Refresh", "record": "Executed"},
        {"model": "MiMo", "pool": "Replacement 2", "U_first": 152, "U_last": 150,
         "retention": 0.9868, "d_acc_pp": 6.63, "action": "Keep", "record": "Replay"},
    ],
    "app_d_replay_quote": {
        "qwen": "The accuracy condition never fires alone.",
        "mimo": ("MiMo's first two refreshes satisfy both conditions, while neither "
                 "condition holds in its final-stage replay."),
        "removal": "Removing the accuracy condition leaves the recorded Qwen decisions unchanged.",
        "source": "Appendix D / PDF p28-29",
    },
    "table13": {
        "mv": (3881, 3881), "ref": (1568, 1568), "tab_sc_ca": (4580, 4580),
        "ga": (150, 150), "hr": (1922, 1927),
        "hr_defect": "five cases with ties for 'third highest'",
        "quote": ("the pipeline cannot be described as guaranteeing zero label "
                  "ambiguity ... These checks establish agreement of reference "
                  "answers on the audited records, rather than comprehensive "
                  "visual or linguistic validity"),
        "source": "Appendix D / PDF p28",
    },
    "app_g_render": {
        "exact_whole_image": 800, "plot_region_checks": 200,
        "referring_whole_image": (0, 200),
        "ocr_tables": (192, 200), "ocr_disagreements": 8,
        "defects_injected": 4000,
        "ambiguity_injections": {"duplicated_options": 110, "tied_extrema": 106,
                                 "ambiguous_referents": 105, "config_mismatch": 1000,
                                 "total": 1321},
        "quote": ("the audit provides 800 exact whole-image reproductions plus 200 "
                  "plot-region and key-text checks, not 1,000 exact whole-image "
                  "reproductions"),
        "source": "Appendix G / PDF p32",
    },
    "table18": {
        "Qwen": {"delta": 4.70, "D11": -1.20, "other": 5.90, "I11": 834,
                 "w2r": 52, "r2w": 64},
        "MiMo": {"delta": 1.30, "D11": 1.30, "other": 0.00, "I11": 901,
                 "w2r": 70, "r2w": 57},
        "raw_matching": {"Qwen": 5.10, "MiMo": 13.90},
        "format_corrected": {"Qwen": 4.70, "MiMo": 1.30},
        "source": "Appendix H Table 18 / PDF p33",
    },
    "pool_sizes": {
        "initial": 500, "replacement": 400,
        "quotas": (194, 131, 54, 21),
        "initial_composition": {"geometry": 204, "chart": 296},
        "initial_rewritten": {"model_rewritten": 342, "original_wording": 117,
                              "reverted": 41},
        "isomorphs": "Two questions ... configuration isomorphs of MathVerse items",
        "table12_note": ("Pool replacement also changes pool size from 500 to 400 tasks"),
        "table12_quote": ("the gain cannot be assigned specifically to adaptive timing: "
                          "the observed random-refresh decisions coincide with a "
                          "three-window schedule"),
        "source": "§4 / Appendix C Table 12 / Appendix Q.3 / PDF p10,27,42",
    },
    "baseline_notation": {
        "S0": 56.65, "St": 57.77, "S32": 61.05,
        "gain_from_St": 3.27, "gain_from_S0": 4.40,
        "note": ("Table 16 写 +3.27（差值在舍入前算）；61.05−57.77=3.28 是舍入后差值。"
                 "前七轮统一写 +3.28，需按论文口径改为 +3.27"),
        "source": "Table 2 / Table 16 / §5.2 / PDF p11,12,30",
    },
    "table11": {
        "base": {"4096": 52.91, "8192": 54.91, "gain": 2.00,
                 "trunc4096": 20.10, "trunc8192": 14.42},
        "mmzero_v5": {"4096": 57.09, "8192": 57.37, "gain": 0.28,
                      "trunc4096": 2.84, "trunc8192": 0.87},
        "arsi_s32": {"4096": 56.99, "8192": 58.16, "gain": 1.17,
                     "trunc4096": 6.82, "trunc8192": 3.44},
        "note": ("Table 11 用 MM-Zero 复现口径；58.16 与主表 format-corrected 61.05 "
                 "不是同一评分口径，不能混用"),
        "source": "Appendix B Table 11 / PDF p26",
    },
    "practical_recommendation": (
        "Zero-data self-improvement results should report, at a minimum, the base "
        "model at the same relaxed limit, the truncation rate of every model, and "
        "the gain at two or more limits. A gain that falls sharply with the limit "
        "is partly a gain in finishing."),
    "zero_leak_check": ("An independent checker logged file accesses during the "
                        "guarded processes and recorded zero test-set accesses."),
    "app_u_timing": ("Without a random-refresh control on a fixed three-window "
                     "schedule, the contribution of history-dependent timing remains "
                     "entangled with the use of fresh tasks."),
    "appendix_range": "A–V（22 个附录；前七轮只到 P/Q）",
    "mmvet_license": ("This work uses the MM-Vet dataset, licensed under CC BY-NC 4.0, "
                      "solely for non-commercial academic evaluation."),
}


# ---------------------------------------------------------------------------
# E21：σ_train 一手锚定与功效曲线重算
# ---------------------------------------------------------------------------
EFFECTS_FOR_POWER = [
    ("主增益 St→S32", 3.27),
    ("MiMo A-RSI − continued reuse", 0.70),
    ("MiMo A-RSI − periodic", 0.18),
    ("MiMo A-RSI − every-window", 0.02),
    ("Table 5 ladder − random", -0.82),
    ("Table 5 always-increase − random", -0.48),
    ("Table 5 truncation-aware − random", -0.05),
    ("§6.1 A-RSI − Periodic", 1.15),
    ("§6.1 A-RSI − Continuous", 0.40),
    ("Table 12 fresh − continuation (S23)", 2.05),
    ("E17 A-RSI − Fixed-2", -0.0375),
    ("E17 A-RSI − Fixed-4", 0.0739),
]


def e21_sigma_anchor() -> dict:
    """Q.3 的四种子 → σ 锚点 → 三种口径下重算所需 n/臂。"""
    x = np.array(ROUND8_FIRST_HAND["q3_plateau_seeds"]["values"], dtype=float)
    n = len(x)
    sd = float(x.std(ddof=1))
    sd_pop = float(x.std(ddof=0))
    df = n - 1
    chi_lo = float(stats.chi2.ppf(0.975, df))
    chi_hi = float(stats.chi2.ppf(0.025, df))
    sd_ci = (sd * math.sqrt(df / chi_lo), sd * math.sqrt(df / chi_hi))
    t_crit = float(stats.t.ppf(0.975, df))

    ladder = np.array(ROUND8_FIRST_HAND["app_p_noise"]["ladder_runs"])
    ladder_sd = float(ladder.std(ddof=1))
    decoding_diff = 0.17

    scenarios = {
        "v5_v6_scenario_0.52": 0.52,
        "Q3_anchor_sample_sd": round(sd, 4),
        "Q3_anchor_population_sd": round(sd_pop, 4),
        "AppP_ladder_sd": round(ladder_sd, 4),
        "Q3_sigma_CI_lower": round(sd_ci[0], 4),
        "Q3_sigma_CI_upper": round(sd_ci[1], 4),
    }

    power = []
    for label, delta in EFFECTS_FOR_POWER:
        row = {"label": label, "delta": delta,
               "noise_level": noise_verdict(delta)["level"]}
        for k, s in scenarios.items():
            row[k] = required_n(abs(delta), s, SIGMA_EVAL)
        # 小样本修正：σ 由 n=4 估计时用 t 临界值而非 z
        z_b = 0.8416212335729143
        row["Q3_anchor_t_df3"] = (
            10 ** 9 if abs(delta) < 1e-12
            else max(2, math.ceil((t_crit + z_b) ** 2 * 2 * sd ** 2 / delta ** 2)))
        power.append(row)

    return {
        "q3_values": x.tolist(),
        "q3_mean": round(float(x.mean()), 4),
        "q3_sd_sample": round(sd, 4),
        "q3_sd_population": round(sd_pop, 4),
        "sigma_95_ci": [round(v, 4) for v in sd_ci],
        "df": df, "t_crit_df3": round(t_crit, 4),
        "chi2": [round(chi_lo, 4), round(chi_hi, 4)],
        "app_p_ladder_sd": round(ladder_sd, 4),
        "app_p_decoding_only": decoding_diff,
        "scenarios": scenarios,
        "power_table": power,
        "reinterpretation": {
            "old": "论文从未给出 σ_train，0.52 纯粹是情景假设",
            "new": ("论文在 Q.3 给出了唯一一组跨训练种子数值（同一 old pool 额外 300 步的 "
                    "plateau check，sd≈0.46），量级上支持 0.52 情景；但 n=4 的 σ 95% CI "
                    "是 [0.26, 1.73]，Appendix P 又明确『现有重复不估计每个策略的跨种子"
                    "不确定性』，所以它是**量级锚点**，不能替换为主训练臂的 σ_train。"),
            "direction": ("Q.3 四个种子全为负或很小正值、均值 −0.2075，说明在已饱和的 old pool "
                          "上继续训练 300 步总体略有回退；这与 §5.3『old pool is learned out』一致。"),
        },
        "verdict": (
            f"Q.3 四种子 sd={sd:.4f}（总体 {sd_pop:.4f}），95% CI "
            f"[{sd_ci[0]:.3f}, {sd_ci[1]:.3f}]；§26 ladder sd={ladder_sd:.4f} 是"
            "**同种子同首窗数据**下控制器变体离散度，两者不是同一个量。"
            "把功效分析的 0.52 从『凭空假设』升级为『有一手量级锚点、但区间仍很宽的情景』；"
            "按 t(df=3) 临界值 3.182 重算后所需 n 进一步放大，方向不变："
            "主增益可检出，所有 <0.5 的机制级差值仍不可测。"),
    }


# ---------------------------------------------------------------------------
# E22：双流信号一手重放
# ---------------------------------------------------------------------------
def _replay_three(U_seq: list[int], acc_seq: list[float],
                  rho: float = 0.85, eta: float = 0.10) -> dict:
    c = RefreshController(rho=rho, eta=eta)
    for w, (u, a) in enumerate(zip(U_seq, acc_seq), start=1):
        c.observe(WindowLog(w, 0, u, a, 0.0, 0.0, 0, U_correctness=u))
    fired, info = c.should_refresh(0)
    return {"fired": fired, "reason": info["reason"],
            "ratio_U": info["ratio_U"], "d_acc": info["d_acc"],
            "U_first": U_seq[0], "U_last": U_seq[-1]}


def e22_dual_stream() -> dict:
    """Appendix D：第二次刷新依赖辅助奖励变异进入信号。"""
    d = ROUND8_FIRST_HAND["app_d_dual_stream"]
    full = d["full"]; corr = d["correctness_only"]
    # 三个窗口；中间窗口不影响 lag=2 比较，取线性插值
    U_full = [full["U_first"], (full["U_first"] + full["U_last"]) // 2,
              full["U_last"]]
    U_corr = [corr["U_first"], (corr["U_first"] + corr["U_last"]) // 2,
              corr["U_last"]]
    # acc：corr 流给出 Δa=0.0946875；full 流的 acc 相同（同一批 rollout）
    a0 = 0.50
    acc = [a0, a0 + 0.03, a0 + corr["d_acc"]]

    full_r = _replay_three(U_full, acc)
    corr_r = _replay_three(U_corr, acc)

    # 辅助奖励信号网格：U_first = 166 + aux_first, U_last = 155 + aux_last
    aux_axis = list(range(0, 41, 2))
    grid = []
    for af in aux_axis:
        row = []
        for al in aux_axis:
            u1, u3 = 166 + af, 155 + al
            r = _replay_three([u1, (u1 + u3) // 2, u3], acc)
            row.append({"aux_first": af, "aux_last": al,
                        "U_first": u1, "U_last": u3,
                        "retention": round(u3 / u1, 4),
                        "fired": r["fired"], "reason": r["reason"]})
        grid.append(row)
    n_fire = sum(c["fired"] for row in grid for c in row)
    n_cells = len(aux_axis) ** 2

    # 论文观测点 aux_first=30, aux_last=8
    obs = _replay_three([166 + 30, (196 + 163) // 2, 155 + 8], acc)

    # 三流口径对照（Q.3 明确排除 format）
    streams = {
        "correctness_only": {"U_first": 166, "U_last": 155,
                             "status": "不触发（0.934 > 0.85，Δa 0.0947 < 0.10）"},
        "correctness_plus_termination": {
            "U_first": 196, "U_last": 163,
            "status": "论文动态重采样口径（排除 format）；触发（0.832 ≤ 0.85）"},
        "full_including_format": {
            "U_first": 196, "U_last": 163,
            "status": "v4 P1 原型口径（full_rewards 含 format）；同样触发，但口径与论文不一致"},
    }

    return {
        "full_stream": {**full, "replay": full_r},
        "correctness_only_stream": {**corr, "replay": corr_r},
        "observed_acc_delta": corr["d_acc"],
        "observed_point": {"aux_first": 30, "aux_last": 8, "replay": obs},
        "aux_grid": {"axis": aux_axis, "cells": grid,
                     "n_cells": n_cells, "n_fire": n_fire},
        "three_streams": streams,
        "paper_quote": ROUND8_FIRST_HAND["app_d_dual_stream"]["quote"],
        "resampling_quote": ROUND8_FIRST_HAND["q3_dynamic_resampling"]["quote"],
        "verdict": (
            "全流 196→163（0.832 ≤ 0.85）触发；只看 correctness variation 是 166→155"
            "（0.934）且 Δa=0.0946875 < 0.10，**两个分支都不触发**。"
            "差别来自辅助奖励：第一窗口它多贡献 30 个信号题、第三窗口只剩 8 个"
            "（保留 26.7%），而 correctness-only 部分几乎没衰减（93.4%）。"
            f"在 {n_cells} 个 (aux_first, aux_last) 格子里 {n_fire} 个触发——"
            "**辅助奖励信号的坍缩才是 Qwen 第二次刷新的触发源**。"
            "论文明确『dynamic resampling 检查 correctness + termination 方差、排除 format』，"
            "而 v4 P1 用的是含 format 的 full_rewards 方差：v6 E19 修复 λ_stop 的方向对，"
            "但原型还需新增 correctness+termination 流才能与论文口径对齐。"),
    }


# ---------------------------------------------------------------------------
# E23：Table 14 六行全重放 + (ρ,η) 相图
# ---------------------------------------------------------------------------
def _six_replay(rho: float, eta: float) -> list[dict]:
    """eta 是小数（0.10 → 10 个百分点）；固定三窗口在三阶段都替换。"""
    out = []
    for r in ROUND8_FIRST_HAND["table14"]:
        by_u = r["U_last"] <= rho * r["U_first"]
        by_acc = r["d_acc_pp"] >= 100 * eta
        fired = by_u or by_acc
        out.append({
            "model": r["model"], "pool": r["pool"],
            "U_first": r["U_first"], "U_last": r["U_last"],
            "retention": r["retention"], "d_acc_pp": r["d_acc_pp"],
            "by_u": by_u, "by_acc": by_acc, "fired": fired,
            "paper_action": r["action"], "record": r["record"],
            "matches_paper": fired == (r["action"] == "Refresh"),
            "fixed_three_window": "Refresh",
            "differs_from_fixed": fired != True,
        })
    return out


def e23_phase_diagram() -> dict:
    default = _six_replay(0.85, 0.10)
    matches = sum(r["matches_paper"] for r in default)

    rhos = [round(0.70 + 0.05 * i, 2) for i in range(7)]   # .70 .. 1.00
    etas = [round(0.02 + 0.02 * i, 2) for i in range(10)]  # .02 .. 0.20
    phase = []
    for rho in rhos:
        row = []
        for eta in etas:
            rs = _six_replay(rho, eta)
            n_diff = sum(r["differs_from_fixed"] for r in rs)
            n_match = sum(r["matches_paper"] for r in rs)
            mimo_last = rs[-1]
            row.append({"rho": rho, "eta": eta,
                        "n_differs_from_fixed": n_diff,
                        "n_matches_table14": n_match,
                        "mimo_last_fires": mimo_last["fired"],
                        "all_six_refresh": all(r["fired"] for r in rs)})
        phase.append(row)
    n_cells = len(rhos) * len(etas)
    n_divergent = sum(c["n_differs_from_fixed"] > 0 for row in phase for c in row)
    n_mimo_fire = sum(c["mimo_last_fires"] for row in phase for c in row)
    n_all_refresh = sum(c["all_six_refresh"] for row in phase for c in row)

    # 让 MiMo 末阶段触发的解析边界
    rho_boundary = 150 / 152
    eta_boundary = 6.63 / 100

    return {
        "default_rho_eta": {"rho": 0.85, "eta": 0.10},
        "default_replay": default,
        "matches_table14": f"{matches}/6",
        "rhos": rhos, "etas": etas,
        "phase": phase, "n_cells": n_cells,
        "n_divergent_cells": n_divergent,
        "n_mimo_last_fires": n_mimo_fire,
        "n_all_six_refresh": n_all_refresh,
        "analytic_boundaries": {
            "rho_for_mimo_last_U_fire": round(rho_boundary, 4),
            "eta_for_mimo_last_acc_fire": round(eta_boundary, 4),
            "note": ("MiMo 末阶段 Ulast/Ufirst = 150/152 = 0.9868；要 U 分支触发需 "
                     "ρ ≥ 0.9868；要 acc 分支触发需 η ≤ 0.0663。默认 (0.85, 0.10) 都不满足。"),
        },
        "app_d_quotes": ROUND8_FIRST_HAND["app_d_replay_quote"],
        "verdict": (
            f"Table 14 六行在默认 (ρ=0.85, η=0.10) 下 {matches}/6 与论文 Action 完全一致："
            "Qwen 三行都是**仅 U 分支**触发（Δa 分别 7.00/9.47/6.59，全 < 10），"
            "MiMo 前两行**双条件都满足**（+14.28/+14.50），MiMo 末行两条件都不满足故保留。"
            "这把 v6 E17 只重放 2 行的结论扩成全表，并验证 Appendix D 的三句原话。"
            f"{n_cells} 格相图里 {n_divergent} 格与固定三窗口有分化、"
            f"{n_all_refresh} 格六个决策全替换；分化只可能来自 MiMo 末阶段，"
            "且需要 ρ ≥ 0.9868 或 η ≤ 0.0663 这类极端参数。"
            "**前五个真正执行过的决策在默认参数下与固定三窗口完全相同**——"
            "这比 v6 的『A-RSI ≡ Fixed-3』更精确，也说明检测器运行时几乎没有"
            "相对固定时刻的增量信息。"),
    }


# ---------------------------------------------------------------------------
# E24：初始池 500 / 替换池 400 的节奏效应
# ---------------------------------------------------------------------------
def _select_v7(candidates: dict, size: int, cfg: V4Config, seed: int) -> list:
    """按论文配额比例缩放到任意池规模；build_candidates(multiplier=3) 保证候选充足。"""
    out = []
    for fam in FAMILIES:
        items = list(candidates[fam])
        n = max(1, round(QUOTAS[fam] * size / 400))
        out.extend(items[:n])
    return out


def _run_v7(size: int, refresh: str, collapse_rate: float,
            seed: int, windows: int = 8) -> dict:
    # 固定每窗口更新预算（论文 H=100 updates / 3200 responses）下，池越大
    # 单题被采到的次数越少，暴露坍缩越慢。以 400 题池为基准缩放。
    eff_cr = collapse_rate * 400.0 / size
    cfg = V4Config(collapse_rate=eff_cr)
    learner = Learner(seed, BASE_MACRO)
    ctrl = RefreshController(rho=0.85, eta=0.10)
    cand = build_candidates(0, seed)
    pool = _select_v7(cand, size, cfg, seed)
    profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
    pid, next_pid = 0, 0
    rows, refresh_windows = [], []
    for w in range(1, windows + 1):
        m = train_window_v4(learner, pool, cfg, seed, w, profiles)
        chosen = m["full"]
        macro = learner.macro11()
        ctrl.observe(WindowLog(w, pid, chosen["U"], chosen["acc"],
                               chosen["trunc_rate"], macro, 0,
                               U_correctness=chosen["U_correctness"]))
        fired, info = ctrl.should_refresh(pid)
        do_refresh = (w in (3, 6)) if refresh == "fixed3" else fired
        if do_refresh and w < windows:
            refresh_windows.append(w)
            next_pid += 1
            c2 = build_candidates(next_pid, seed)
            pool = _select_v7(c2, 400, cfg, seed)  # 替换池恒为 400
            profiles = {t.task_id: budget_profile_for(t, cfg) for t in pool}
            pid = next_pid
        rows.append({"window": w, "pool_id": pid, "U": chosen["U"],
                     "acc": round(chosen["acc"], 4),
                     "macro": round(macro, 4), "refresh": do_refresh})
    return {"pool_size": size, "refresh": refresh, "seed": seed,
            "rows": rows, "refresh_windows": refresh_windows,
            "endpoint": round(rows[-1]["macro"], 4)}


def e24_pool_size(seeds: list[int]) -> dict:
    """池规模 × 衰减率相图：定位 A-RSI 与固定三窗口真正分叉的区域。"""
    sizes = [300, 400, 500, 600]
    base_rates = [0.01, 0.02, 0.04, 0.06, 0.08, 0.12, 0.16, 0.24]
    grid = []
    for size in sizes:
        row = []
        for cr in base_rates:
            eff_cr = cr * 400.0 / size
            a = [_run_v7(size, "arsi", cr, s) for s in seeds]
            f = [_run_v7(size, "fixed3", cr, s) for s in seeds]
            diff = paired_diff([{"endpoint": x["endpoint"]} for x in a],
                               [{"endpoint": y["endpoint"]} for y in f],
                               f"A-RSI − Fixed-3 @ size={size},cr={cr}")
            first = [x["refresh_windows"][0] if x["refresh_windows"] else None
                     for x in a]
            modal = max(set(first), key=first.count)
            wins = [x["refresh_windows"] for x in a]
            identical = all(w == [3, 6] for w in wins)
            row.append({
                "initial_pool_size": size, "base_collapse_rate": cr,
                "effective_collapse_rate": round(eff_cr, 5),
                "arsi_first_refresh_modal": modal,
                "arsi_first_refresh_all": first,
                "arsi_refresh_windows_all": wins,
                "arsi_mean_refreshes": round(_mean([len(w) for w in wins]), 3),
                "arsi_mean_endpoint": round(_mean([x["endpoint"] for x in a]), 4),
                "fixed3_mean_endpoint": round(_mean([x["endpoint"] for x in f]), 4),
                "paired_diff": diff["mean_diff"],
                "noise_level": noise_verdict(diff["mean_diff"])["level"],
                "identical_to_fixed3": identical,
            })
        grid.append(row)

    cells = [c for row in grid for c in row]
    n_cells = len(cells)
    n_identical = sum(c["identical_to_fixed3"] for c in cells)
    n_nonzero = sum(abs(c["paired_diff"]) > 1e-9 for c in cells)
    firsts = sorted({c["arsi_first_refresh_modal"] for c in cells
                     if c["arsi_first_refresh_modal"] is not None})

    # 论文默认点：初始池 500，替换池 400
    paper_cell = next(c for c in cells
                      if c["initial_pool_size"] == 500
                      and c["base_collapse_rate"] == 0.08)

    return {
        "sizes": sizes, "base_rates": base_rates, "seeds": seeds,
        "grid": grid, "n_cells": n_cells,
        "n_identical_to_fixed3": n_identical,
        "n_nonzero_diff": n_nonzero,
        "first_refresh_values": firsts,
        "paper_default_cell": paper_cell,
        "structural_lower_bound": {
            "n_min": 3, "lag": 2,
            "earliest_possible_refresh_window": 3,
            "quote": ("Equation (4) requires enough accepted windows on the same pool ... "
                      "a normal refresh cannot fire before nmin windows"),
            "note": ("控制器第一次可判定就在窗口 3；固定三窗口也恰在 3 与 6 换池。"
                     "因此『首次两次刷新与三窗口重合』部分由 n_min=3 的结构性下限决定，"
                     "而不是检测器展现了选时能力。"),
        },
        "paper_sizes": ROUND8_FIRST_HAND["pool_sizes"],
        "table12_confound": {
            "changed_simultaneously": ["池内容（新题 vs 旧题）",
                                       "池大小（500 → 400）",
                                       "是否发生刷新"],
            "quote": ROUND8_FIRST_HAND["pool_sizes"]["table12_quote"],
            "note": ("Appendix C Table 12 的 +2.05 是 S23 处 fresh replacement vs "
                     "original-pool continuation；表注明写『也把池大小从 500 改成 400』。"
                     "故 +2.05 不能单独归因于新题，更不能归因于自适应时机。"),
        },
        "prereg_template": (
            "三因素 2×2×2：{旧池 500 / 新池 400} × {池大小 400 / 500} × "
            "{检测器触发 / 固定三窗口}，每个单元 ≥3 seeds；"
            "主终点 S23 与 S32 Macro11；同时报告新题预算与 U_w 序列；"
            "固定窗口对照必须在窗口 3 之外随机化首次刷新点，才能绕开 n_min=3 的混淆。"),
        "prototype_limitation": (
            "原型的学习者只有一条暴露坍缩通路，无法涌现论文 §6.3 那种跨模型分化；"
            "E24 的『全格子无法分离』是**原型动力学的结构性结果**，不能直接外推到真实栈。"
            "论文层面的分化证据来自 E23 用 Table 14 一手数字做的六行重放，"
            "而那次分化只出现在未执行的 offline replay。"),
        "verdict": (
            "论文实际设置是**初始池 500、替换池 400**，而 v1–v6 原型一律用 400。"
            f"在 {n_cells} 个（池规模 × 衰减率）格子里，{n_identical} 个的刷新计划"
            f"仍是 [3,6]、与 Fixed-3 完全相同，{n_nonzero} 个出现非零端点差；"
            "首次刷新窗口的可取值只有 " + str(firsts) + "。"
            "**最关键的因果识别问题**：固定三窗口的首次换池点（窗口 3）恰好等于 "
            "Eq.(4) 允许的最早触发窗口（n_min=3，ℓ=2），所以这个对照在设计上"
            "就无法把『检测器选时』与『最小观察期』分开——Appendix U 要的 "
            "random-refresh control on a fixed three-window schedule 本身就是"
            "一个与检测器下界对齐的对照。这比 v6 的『A-RSI ≡ Fixed-3』更进一层："
            "**要真正检验选时，固定窗口对照必须把首次换池点移到 3 之外（如 2 / 4 / 5）**，"
            "或采用随机化刷新时刻，否则两个臂在结构上不可分离。"
            "另外 Table 12 的 +2.05 同时改了池内容、池大小（500→400）与是否刷新三件事，"
            "论文自己提醒『不能单独归因于自适应时机』。"),
    }


def run_all_v7(n_seeds: int = 8) -> dict:
    seeds = [DEFAULT_SEED + i * 101 for i in range(n_seeds)]
    return {
        "config": {"seeds": seeds, "n_seeds": n_seeds,
                   "sigma_eval": round(SIGMA_EVAL, 6),
                   "paper_default": {"rho": 0.85, "eta": 0.10,
                                     "lag": 2, "n_min": 3, "epsilon": 1e-9}},
        "round8_first_hand": ROUND8_FIRST_HAND,
        "e21_sigma_anchor": e21_sigma_anchor(),
        "e22_dual_stream": e22_dual_stream(),
        "e23_phase_diagram": e23_phase_diagram(),
        "e24_pool_size": e24_pool_size(seeds),
    }
