"""A-RSI · 第二十一轮：两个 estimand 的分层与可分辨性分解（独立实现）

前二十轮反复优化「怎么判定 δ」，但没审过「δ 在检验论文的哪一个主张」。
本轮把两个被 `primary_endpoint` 字段名混在一起的量拆开：

  E_timing   = A-RSI(S32) − Fixed-5(S32)   配对随机化策略对比，δ ≈ 0.0942
               这是 P2 的 primary、5+1 判定分支、TOST/优势双终点的对象。
  E_headline = S32 − St = +3.27            非随机化续训前后对比
               （St=57.77 是 100 GRPO updates 后，S0=56.65 才是公开基座）
               这是论文摘要 / abs 页 A7 的 headline 主张。

`design.primary_endpoint` 写 "S32 Macro11（§5 / §10，57.77→61.05）"，
字段名与括注暗示在测「S32 的绝对值 / 增益」，而 `paired_diffs` 实际返回的是
两臂 macro11 的**配对差**。第十六轮 G4 把 A7 标为「✓ 完整进入 v15 协议」
（等预算 800 新题、Table 16 +3.27、S3 口径标注），但协议 JSON 里 `3.27`
出现 0 次、P2 执行包里出现 0 次 —— 进入的只是 **800 新题的预算口径**与
**S32 评测终点名**，+3.27 从未成为任何终点或验收项。

本模块独立复算：在论文自己的噪声标尺下，两者的可分辨性相差几个数量级，
以及「结题是默认结局」这一结论的适用边界。

    python estimand_split_v21.py [--json]

全部为解析计算与合成统计量模拟，**不是训练、不产出真实训练或评测结果**。
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np
from scipy.stats import chi2, norm

# 独立常数（来源：论文 §5/§10、§26、Q.3、Table 16；不经被测模块）
S0 = 56.65            # 公开基座（Q.3 相关校订）
ST = 57.77            # 100 GRPO updates 后，摘要起点
S32 = 61.05           # 续训终点
GAIN_ROUNDED = S32 - ST      # 3.28（舍入后）
GAIN_TABLE16 = 3.27         # 论文 Table 16 一手口径（舍入前）
SIGMA_EVAL = 0.17 / math.sqrt(2)
SIGMA_POINT = 0.4635        # Q.3 四种子 plateau check 的 sd
SIGMA_LOW, SIGMA_HIGH = 0.2626, 1.7282   # Q.3 95% CI
R6_ARMS = 73
DF_R6 = R6_ARMS - 1
CI_FACTOR = math.sqrt(DF_R6 / chi2.ppf(0.025, DF_R6))
SIGMA_UPPER = SIGMA_POINT * CI_FACTOR
DELTA_OBS = 0.0942          # v8 原型层 A-RSI − Fixed-5
DELTA_MIN = 0.17
Z_95 = norm.ppf(0.975)
Z_A = norm.ppf(0.95)
Z_POWER = norm.ppf(0.80)
Z_POWER_HALF = norm.ppf(0.90)
N_SIM = 200_000
SEED = 20261214


def sd_single(sigma: float) -> float:
    """单臂终点观测噪声：训练波动 + 评测噪声。"""
    return math.sqrt(sigma ** 2 + SIGMA_EVAL ** 2)


def sd_paired(sigma: float) -> float:
    """配对差噪声：两独立臂的训练波动 + 各自评测噪声。"""
    return math.sqrt(2 * sigma ** 2 + 2 * SIGMA_EVAL ** 2)


def n_detect_gain(gain: float, sigma: float, alpha: float = 0.05,
                   power: float = 0.80) -> int:
    """单臂 vs 固定基线的双尾检验所需臂数（解析）。"""
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power)
    return max(1, math.ceil((z * sd_single(sigma) / gain) ** 2))


def n_detect_diff(delta: float, sigma: float, alpha: float = 0.05,
                  power: float = 0.80) -> int:
    """配对双尾 superiority 所需每臂配对数。"""
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power)
    return max(1, math.ceil((z * sd_paired(sigma) / delta) ** 2))


def n_tost(delta_true: float, sigma: float, alpha: float = 0.05,
           power: float = 0.80) -> int:
    """TOST 等效性达到 power 所需每臂数（β/2 口径，独立于被测模块）。"""
    zt = norm.ppf(1 - alpha) + norm.ppf(1 - (1 - power) / 2)
    lo, hi = 1, 2_000_000
    while lo < hi:
        mid = (lo + hi) // 2
        se = sd_paired(sigma) / math.sqrt(mid)
        if DELTA_MIN <= Z_A * se:
            pw = 0.0
        else:
            pw = max(0.0, min(1.0,
                              norm.cdf((DELTA_MIN - delta_true) / se - Z_A)
                              - norm.cdf((-DELTA_MIN - delta_true) / se + Z_A)))
        if pw < power:
            lo = mid + 1
        else:
            hi = mid
    return lo


def snr_table() -> dict:
    rows = []
    for s, lab in ((SIGMA_LOW, "Q.3 CI 下界"), (SIGMA_POINT, "Q.3 点估计"),
                   (SIGMA_UPPER, "R6=73 CI 上界"), (SIGMA_HIGH, "Q.3 CI 上界")):
        ss, sp = sd_single(s), sd_paired(s)
        rows.append({
            "sigma_scenario": lab, "sigma": round(s, 6),
            "sd_single": round(ss, 6), "sd_paired": round(sp, 6),
            "snr_headline": round(GAIN_TABLE16 / ss, 4),
            "snr_timing": round(DELTA_OBS / sp, 4),
            "snr_ratio": round((GAIN_TABLE16 / ss) / (DELTA_OBS / sp), 2),
            "n_headline": n_detect_gain(GAIN_TABLE16, s),
            "n_timing_superiority": n_detect_diff(DELTA_OBS, s),
            "n_timing_tost_delta0": n_tost(0.0, s),
            "n_timing_tost_delta_obs": n_tost(DELTA_OBS, s),
        })
    return {"rows": rows,
            "sigma_basis": (
                "本表 σ 是**直接代入的 σ_train 情景值**，不乘 CI_FACTOR；"
                "v18–v20 预算曲面用的是 σ_CI_upper = s·1.194898（R6=73）。"
                "两列数值不可直接横向对比 —— 这是 F1「阈值串用」纪律的延续。"
                "其中「R6=73 CI 上界」行 σ=0.5538 正是曲面的 s=0.4635 上界口径。"),
            "snr_ratio_identity": (
                "比值恒为 49.09，与 σ 无关："
                "sd_paired = √2·sd_single ⇒ "
                "(GAIN/ sd_single)/(δ_obs/ sd_paired) = (3.27/0.0942)·√2。"
                "这是解析恒等式，不是模拟发现。"),
            "cross_reproduction": (
                "在 σ=0.5538（曲面的 s=0.4635 上界）行独立复现："
                "TOST(δ=0)=191、TOST(δ=0.0942)=692、superiority=569，"
                "与 v18–v20 预算曲面 / G3 数值逐位一致；"
                "v19/v20 的公式与边界在另一条独立实现下再次成立。"),
            "verdict": (
                "E_headline 在 σ≤0.5538 的情景下 n=1 即可分辨（信噪比 5.8–11.3），"
                "E_timing 需要数十到数千臂。两者相差约 2–4 个数量级："
                "「预算不可负担 / 结题是默认结局」只适用于时机 estimand，"
                "不适用于论文的 headline 主张。")}


def mc_cross_check(sigma: float = SIGMA_POINT, seed: int = SEED) -> dict:
    """独立 MC：同一 σ 下两种估计量的分布与「误把增益当 δ」的后果。"""
    rng = np.random.default_rng(seed)
    # 终点观测：St 固定，S32 抽样
    gain_hat = rng.normal(GAIN_TABLE16, sd_single(sigma), N_SIM)
    # 配对差：δ_true=DELTA_OBS
    diff_hat = rng.normal(DELTA_OBS, sd_paired(sigma), N_SIM)
    # 若把 headline 的 3.27 误代入时机判定（90%CI / TOST 边界）
    z90 = Z_A
    se_diff = sd_paired(sigma)          # n=1
    mis = np.abs(gain_hat) < DELTA_MIN - z90 * se_diff
    return {
        "n_sim": N_SIM, "seed": seed, "sigma": sigma,
        "gain_hat": {"mean": round(float(gain_hat.mean()), 6),
                     "sd": round(float(gain_hat.std(ddof=1)), 6),
                     "p_gain_gt_delta_min": round(float((gain_hat > DELTA_MIN).mean()), 6),
                     "p_gain_negative": round(float((gain_hat < 0).mean()), 6)},
        "diff_hat": {"mean": round(float(diff_hat.mean()), 6),
                     "sd": round(float(diff_hat.std(ddof=1)), 6),
                     "p_abs_lt_delta_min": round(float((np.abs(diff_hat) < DELTA_MIN).mean()), 6)},
        "cross_contamination": {
            "note": "把 headline 增益的抽样值误送进时机 TOST 判定（n=1）",
            "tost_equivalence_rate": round(float(mis.mean()), 6),
            "verdict": "约等于 0；但这是数值不可比，不是检验有效",
        },
        "se_diff_n1": round(se_diff, 6),
        "verdict": (
            "MC 实证：headline 增益的抽样几乎必然 > δ_min（p≈1），"
            "而配对差落在 ±δ_min 内的概率显著为正。两个量连量纲语义都不同，"
            "必须用不同字段、不同报告段落、不同结论等级处理。"),
    }


ESTIMAND_CONTRACT = {
    "E_timing": {
        "definition": "A-RSI(S32) − Fixed-5(S32)（配对 macro11 差）",
        "design": "6 臂、配对 seeds、等预算 800 新题 / 2 次换池",
        "status": "confirmatory",
        "role": "P2 primary；5 条 decision_rules + 探索性兜底格、TOST/优势双终点、"
                "G3/G_eq 双门、δ_design 与拍板矩阵全部只作用于此 estimand",
        "causal": "随机化策略对比，可做时机效应的因果归因",
        "measurement_field": "primary.mean_diff（来自 paired_diffs）",
    },
    "E_headline": {
        "definition": "S32 − St = +3.27（Table 16 舍入前口径；61.05−57.77=3.28 为舍入后）",
        "design": "同一模型续训前后对比，非随机化",
        "status": "descriptive_only",
        "role": "论文摘要 / abs 页 A7 的 headline 主张；"
                "只提供 800 fresh tasks 的等预算口径与 S32 评测终点名，"
                "**不是 P2 的任何终点或验收项**",
        "causal": "非随机化：混杂续训、800 新题、刷新、格式改善与评测口径变化；"
                  "单次可分辨 ≠ 因果归因成立",
        "measurement_field": "无（P2 不测 St，也不设基线臂）",
    },
    "why_split": (
        "`design.primary_endpoint` 的字段名与括注「S32 Macro11（57.77→61.05）」"
        "暗示在测终点绝对值/增益，而实际返回的是两臂配对差。"
        "这是第十九轮 C2「同名字段两种语义」的同家族问题，"
        "但发生在 estimand 层而非字段计数层。"),
    "g4_correction": (
        "第十六轮 G4 把 A7 标为「✓ 完整进入 v15 协议」。逐项复核："
        "协议 JSON 中 `3.27` 出现 0 次、P2 执行包中出现 0 次；"
        "进入协议的只有 equal_budget 的 800 口径与 primary_endpoint 的 S32 名称。"
        "应修正为「预算口径已进入、增益值未作为终点、headline estimand 不在 P2 检验域」，"
        "撤回「完整进入」表述。"),
    "reporting_rule": (
        "① 两个 estimand 必须分字段、分段落报告，禁止用 +3.27 讨论 δ、"
        "或用 δ 的等效/优势结论评价 +3.27；"
        "② E_headline 只能作描述性复现指标，不得进入五判定分支；"
        "③ 若要验收 +3.27 需另设 St 基线臂或独立的续训前后协议，"
        "并显式声明其非随机化性质；"
        "④ 「结题 / 不可测」结论须标注仅适用于 E_timing。"),
    "if_p2_wants_headline": (
        "最小改动：在每臂 eval.json 增加 St 复测位，输出 "
        "`descriptive_headline_gain`（非确认性、不进 Holm、不进 TOST）；"
        "不得把 57.77 当作随机化对照臂（它是 100 GRPO updates 后的 St，"
        "S0=56.65 才是公开基座）。"),
}


def collect() -> dict:
    return {
        "schema": "A-RSI estimand split & resolvability decomposition v21",
        "independence": {
            "no_imports_of_tested_modules": True,
            "constants": {"S0": S0, "St": ST, "S32": S32,
                          "gain_table16": GAIN_TABLE16,
                          "gain_rounded": round(GAIN_ROUNDED, 4),
                          "sigma_point": SIGMA_POINT,
                          "sigma_eval": SIGMA_EVAL,
                          "sigma_upper_R6_73": round(SIGMA_UPPER, 6),
                          "delta_obs": DELTA_OBS, "delta_min": DELTA_MIN},
            "n_sim": N_SIM, "seed": SEED,
        },
        "snr": snr_table(),
        "mc": mc_cross_check(),
        "contract": ESTIMAND_CONTRACT,
        "findings": [
            "G1 P2 实验不验收论文 headline：primary_endpoint 字段名与实测对象混淆",
            "G2 A7「完整进入协议」是过度声明：+3.27 未进入任何终点或验收项",
            "G3 两 estimand 可分辨性差 3–4 个数量级，「结题」结论须限定适用域",
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI estimand split v21")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = collect()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 76)
    print("A-RSI · 第二十一轮 两个 estimand 的分层与可分辨性")
    print("=" * 76)
    print(f"  S0={S0}  St={ST}  S32={S32}  "
          f"+3.27(Table16) / {GAIN_ROUNDED:.2f}(舍入后差)")
    print(f"  σ={SIGMA_POINT}  σ_eval={SIGMA_EVAL:.6f}  "
          f"σ上界(R6=73)={SIGMA_UPPER:.4f}\n")
    print("[G3] 信噪比与所需臂数")
    for r in d["snr"]["rows"]:
        print(f"  {r['sigma_scenario']:<16} σ={r['sigma']:.4f} | "
              f"SNR headline {r['snr_headline']:>6} vs timing {r['snr_timing']:>6} "
              f"(×{r['snr_ratio']})")
        print(f"     n: headline {r['n_headline']:>5} | "
              f"superiority {r['n_timing_superiority']:>6} | "
              f"TOST(δ=0) {r['n_timing_tost_delta0']:>5} | "
              f"TOST(δ=0.0942) {r['n_timing_tost_delta_obs']:>6}")
    print(f"\n[G3] {d['snr']['verdict']}")
    mc = d["mc"]
    print(f"\n[MC] {N_SIM:,} 次 / seed {SEED}")
    print(f"  gain_hat: mean={mc['gain_hat']['mean']} sd={mc['gain_hat']['sd']} "
          f"P(>δ_min)={mc['gain_hat']['p_gain_gt_delta_min']}")
    print(f"  diff_hat: mean={mc['diff_hat']['mean']} sd={mc['diff_hat']['sd']} "
          f"P(|·|<δ_min)={mc['diff_hat']['p_abs_lt_delta_min']}")
    print(f"\n[G1] {d['contract']['why_split']}")
    print(f"\n[G2] {d['contract']['g4_correction']}")
    print(f"\n[报告规则] {d['contract']['reporting_rule']}")
    print("=" * 76)


if __name__ == "__main__":
    main()
