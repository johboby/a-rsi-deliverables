"""A-RSI · 第十六轮：一手溯源、互斥性边界、先验可迁移性与系统契约

前十五轮把统计公式审到 Monte Carlo 级别，本轮换两个此前没碰过的问法：
    (甲) 这些数字是从哪份一手文件来的？
    (乙) 协议有没有覆盖论文自己承诺的系统契约？

结果查出一处跨三轮传播的一手引用错误，以及一条被当作普遍结论、
实际只在小样本成立的 α 论证。

  【G1 · δ 的 CI 引用错误（跨 v13/v14/v15 三轮）】
  `results/v8/metrics_v8.json` 里 `A-RSI − Fixed-5` 的一手记录是
      mean_diff 0.0942, ci95 [0.0835, 0.105], n_pairs 8,
      per_seed 8/8 同号, win_rate 1.0, p_holm 1.0,
      noise_level "below_same_weight_eval_noise"
  但 v13 起写成 [0.0752, 0.1130]（半宽 0.0189 vs 0.01075，宽 1.758 倍），
  来源不明，且 `A_RSI_后续研究计划.md` 自己写的是 [0.0835, 0.105]。
  这个数贯穿：v13 联合保守 n（δ_low=0.0752）、v14 协议 `delta_observed_ci`、
  v15 δ_true 敏感性网格与翻转表、三份报告。修正后 v13 的联合保守 n 收窄 19%。

  【G2 · 「两拒绝域互斥」只在 n ≤ 206 成立（核心）】
  v14 论证 90%CI ⊂ 95%CI ⇒ TOST 与 superiority 不会同时拒绝 ⇒ FWER 不叠加。
  精确写出来：
      TOST 拒绝   ⇔ |δ_hat| < Δ − z_{1−α}·se
      双尾 sup 拒绝 ⇔ |δ_hat| > z_{1−α/2}·se
      互斥 ⇔ Δ < (z_{1−α}+z_{1−α/2})·se = 3.604818·se
           ⇔ se > 0.047159 ⇔ n < 206.19
  n ≥ 207 时两拒绝域重叠。v15 的档位矩阵已推荐 C+ 400 臂、敏感性算到
  692 臂：MC 显示 n=400 时同时拒绝率 0.519、n=692 时 0.858。
  v15 的 MC 只在 n=136 验证就把结论外推到全档位——与它自己批评的
  「单点验证即外推」是同一类错误。
  处置：新增第四判定分支「小但显著」(0<|δ|<Δ 且统计非零)，并给出
  α 分割方案（各 0.025 → n_eq=167、新临界 n=280）与分层结论方案。

  【G3 · δ 的先验不可迁移 + 实验值不值得跑】
  v8 配对差 sd=0.012859，真实栈 sd_diff=0.677174，差 52.7 倍。
  v8 是在近乎确定性的原型里测出 δ（8/8 同号、CI 半宽 0.0108），
  把它当真实栈的 δ_true 做敏感性是两个 DGP 的混用。
  正态共轭闭式：先验→后验收缩 = τ²/(τ²+se²)。照搬 v8 窄先验
  (τ=0.00455) 时，n=200 实验只把 δ 的不确定性缩小 0.9% ——
  结论在实验前就预定，实验几乎不产生信息。
  判据：τ/se ≪ 1 ⇒ 资源应投 R6 降 σ，而不是 P2 主实验。

  【G4 · abs 页 6 条一手契约逐条对齐】
  用户提供的 abs 页全文里，论文对自己系统的 6 条承诺只有 1 条
  （800 fresh tasks / 57.77→61.05）完整进入 v15 协议；另 5 条
  （答案独立可核查、刷新日志不看 val/test、任务生成契约、
  奖励/刷新规则性质自动验证、生成答案独立审计 + 无外部样例/人工标签）
  在统计协议里没有对应验收项。新增 C1–C6 系统契约验收项，
  协议从「统计单轨」扩为「统计 + 系统契约双轨」。

  【G5 · 协议 v16】pre-flight 12→16 条、lint 18→20 条、
  第四判定分支、δ CI 溯源纪律、统一执行协议当前有效版。

冻结 `prereg_v10.json` hash `dfe29ca653d5d60b` 不变；
v1–v15 工程文件与历史自检断言保留留痕。
"""
from __future__ import annotations

import json
import math
import os
from typing import Any

import numpy as np
from scipy.stats import chi2, norm, t

from equivalence_v15 import (N_INFLATION, OBSERVED_DELTA, R6_REFERENCE_ARMS,
                             TIER_ARMS, Z_TOST_CORRECT, superiority_power,
                             tost_n_correct, tost_power_correct)
from experiments_v5 import SIGMA_EVAL, required_n
from stats_v12 import (G3_N_LIMIT, PREREG_V10_HASH, SIGMA_HIGH, SIGMA_LOW,
                       SIGMA_POINT, sigma_ci_upper)

HERE = os.path.dirname(os.path.abspath(__file__))
V8_METRICS = os.path.join(HERE, "results", "v8", "metrics_v8.json")

Z_ALPHA_ONE = float(norm.ppf(0.95))
Z_95_TWO = float(norm.ppf(0.975))
DELTA_MIN = 0.17
SD_DIFF = math.sqrt(2 * SIGMA_POINT ** 2 + 2 * SIGMA_EVAL ** 2)
MU_PRIOR = OBSERVED_DELTA


# ---------------------------------------------------------------------------
# G1 · 一手 CI 溯源
# ---------------------------------------------------------------------------
def load_v8_primary() -> dict:
    """直接从 v8 一手产物读取 A-RSI − Fixed-5 记录。"""
    with open(V8_METRICS, encoding="utf-8") as f:
        d = json.load(f)
    c = next(x for x in d["e25_identifying_timing"]["comparisons"]
             if x["comparison"] == "A-RSI − Fixed-5")
    return c


def delta_ci_audit() -> dict:
    c = load_v8_primary()
    lo, hi = c["ci95"]
    n_pairs = c["n_pairs"]
    half = (hi - lo) / 2
    se_v8 = half / t.ppf(0.975, n_pairs - 1)
    sd_paired_v8 = se_v8 * math.sqrt(n_pairs)

    wrong_lo, wrong_hi = 0.0752, 0.1130
    wrong_half = (wrong_hi - wrong_lo) / 2

    # 修正 δ CI 下界后，v13 联合保守 n 的变化
    z_sup = norm.ppf(0.975) + norm.ppf(0.80)
    def rn(delta: float, sigma: float) -> int:
        return max(1, math.ceil(2 * z_sup ** 2
                               * (sigma ** 2 + SIGMA_EVAL ** 2) / delta ** 2))
    rows = []
    for s, n_r6 in ((SIGMA_LOW, 10), (SIGMA_LOW, 100),
                    (SIGMA_POINT, 10), (SIGMA_POINT, 362)):
        u = sigma_ci_upper(s, n_r6)
        n_old, n_new = rn(wrong_lo, u), rn(lo, u)
        rows.append({"s_obs": s, "n_r6": n_r6,
                     "sigma_ci_upper": round(u, 4),
                     "n_with_wrong_ci_lower": n_old,
                     "n_with_first_hand_ci_lower": n_new,
                     "reduction_pct": round((1 - n_new / n_old) * 100, 1)})
    return {
        "source": "results/v8/metrics_v8.json :: e25_identifying_timing."
                  "comparisons[A-RSI − Fixed-5]",
        "first_hand": {
            "mean_diff": c["mean_diff"], "ci95": list(c["ci95"]),
            "n_pairs": n_pairs, "per_seed": c["per_seed"],
            "win_rate": c["win_rate"], "p_holm": c["p_holm"],
            "holm_reject": c["holm_reject"],
            "noise_level": c["noise_level"],
        },
        "derived": {
            "ci_half_width": round(half, 6),
            "t_crit_df7": round(t.ppf(0.975, 7), 6),
            "se_v8": round(se_v8, 6),
            "sd_paired_v8": round(sd_paired_v8, 6),
        },
        "wrong_ci_used_since_v13": [wrong_lo, wrong_hi],
        "wrong_half_width": round(wrong_half, 6),
        "width_ratio": round(wrong_half / half, 4),
        "propagated_into": [
            "power_v13.py DELTA_OBSERVED_CI / joint_conservative_n",
            "results/v13/metrics_v13.json delta_low",
            "protocol_v14.py design.delta_observed_ci / demo_report",
            "results/v14/protocol_v14.json",
            "equivalence_v15.py OBSERVED_DELTA_CI / delta_true 网格 / 翻转表",
            "results/v15/protocol_v15.json",
            "三份报告与总览卡的 C3 / E2 / E5 段落",
        ],
        "cross_check": "A_RSI_后续研究计划.md:99 写的是 CI [0.0835, 0.105]，"
                       "与 v8 一手一致，反证 v13 的 0.0752/0.1130 是误引",
        "joint_n_rows": rows,
        "finding": (
            f"v8 一手 CI=[{lo}, {hi}]（半宽 {half:.6f}），v13 起误用 "
            f"[{wrong_lo}, {wrong_hi}]（半宽 {wrong_half:.6f}，宽 "
            f"{wrong_half/half:.4f} 倍），来源不明且贯穿 v13/v14/v15 三轮的"
            "协议、报告与敏感性网格。修正 δ 下界后 v13 联合保守 n 收窄约 19%。"),
        "note": "该 CI 与 mean_diff 仍属原型层，见 G3：不可直接当真实栈先验。",
    }


# ---------------------------------------------------------------------------
# G2 · 互斥性的临界样本量
# ---------------------------------------------------------------------------
def rejection_regions(se: float, delta_min: float = DELTA_MIN) -> dict:
    upper = delta_min - Z_ALPHA_ONE * se      # TOST 拒绝上界
    lower = Z_95_TWO * se                     # 双尾 sup 拒绝下界
    return {"se": float(se), "tost_upper": float(upper),
            "sup_lower": float(lower),
            "mutually_exclusive": bool(upper <= lower),
            "overlap_width": float(2 * max(0.0, upper - lower))}


def exclusivity_boundary() -> dict:
    se_crit = DELTA_MIN / (Z_ALPHA_ONE + Z_95_TWO)
    n_crit = (SD_DIFF / se_crit) ** 2
    rows = []
    for n in (99, 136, 200, 206, 207, 250, 400, 692):
        se = SD_DIFF / math.sqrt(n)
        r = rejection_regions(se)
        rows.append({"n": n, **{k: (round(v, 6) if isinstance(v, float) else v)
                                for k, v in r.items()}})
    return {
        "z_one_sided": round(Z_ALPHA_ONE, 6),
        "z_two_sided": round(Z_95_TWO, 6),
        "sum": round(Z_ALPHA_ONE + Z_95_TWO, 6),
        "delta_min": DELTA_MIN, "sd_diff": round(SD_DIFF, 6),
        "se_critical": round(se_crit, 6),
        "n_critical": round(n_crit, 2),
        "n_first_overlap": math.ceil(n_crit),
        "rows": rows,
        "derivation": (
            "TOST 拒绝 ⇔ |δ_hat| < Δ − z_{1−α}·se；"
            "双尾 superiority 拒绝 ⇔ |δ_hat| > z_{1−α/2}·se；"
            "互斥 ⇔ Δ < (z_{1−α}+z_{1−α/2})·se = 3.604818·se。"),
        "finding": (
            f"v14 的「两拒绝域互斥 ⇒ FWER 不叠加、无需 Bonferroni」只在 "
            f"n < {n_crit:.2f} 成立；n ≥ {math.ceil(n_crit)} 时重叠。"
            "v15 档位矩阵已推荐 C+ 400 臂、δ_true 敏感性算到 692 臂，"
            "在这些档位上同时拒绝率分别达 0.519 / 0.858。"
            "v15 的 MC 只在 n=136 验证就外推到全档位——与它自己批评的"
            "「单点验证即外推」是同一类错误。"),
    }


def joint_rejection_mc(ns: list[int] | None = None,
                       delta_true: float = OBSERVED_DELTA,
                       n_sim: int = 400_000, seed: int = 20261211) -> dict:
    rng = np.random.default_rng(seed)
    ns = ns or [136, 200, 206, 207, 250, 400, 692]
    rows = []
    for n in ns:
        se = SD_DIFF / math.sqrt(n)
        dh = rng.normal(delta_true, se, n_sim)
        eq = np.abs(dh) < DELTA_MIN - Z_ALPHA_ONE * se
        sup = np.abs(dh) > Z_95_TWO * se
        rows.append({
            "n": n, "p_equivalence": round(float(eq.mean()), 4),
            "p_superiority": round(float(sup.mean()), 4),
            "p_both": round(float((eq & sup).mean()), 4),
            "p_eq_only": round(float((eq & ~sup).mean()), 4),
            "p_sup_only": round(float((~eq & sup).mean()), 4),
            "p_indeterminate": round(float((~eq & ~sup).mean()), 4),
        })
    return {
        "n_sim": n_sim, "seed": seed, "delta_true": delta_true,
        "rows": rows,
        "headline": {"n_400_both": next(r["p_both"] for r in rows
                                        if r["n"] == 400),
                     "n_692_both": next(r["p_both"] for r in rows
                                        if r["n"] == 692),
                     "n_136_both": next(r["p_both"] for r in rows
                                        if r["n"] == 136)},
        "finding": (
            "MC 实证：n≤206 时 both=0（v14 结论成立）；n=207 开始出现 0.003；"
            "n=400 达 0.519、n=692 达 0.858。同时「不确定」分支在重叠区"
            "被挤压到 0 —— 这解释了 v15 表里 P(不确定) 随 n 增大趋零。"),
    }


def alpha_allocation_options() -> dict:
    """重叠区的两种合规处置。"""
    zb = norm.ppf(0.90)
    rows = []
    for a_sup, a_tost, name in ((0.05, 0.05, "现状（两终点各 0.05）"),
                                (0.025, 0.025, "分割（各 0.025，严格 FWER=0.05）")):
        z_sup = norm.ppf(1 - a_sup / 2)
        z_t = norm.ppf(1 - a_tost) + zb
        n_eq = math.ceil(z_t ** 2 * SD_DIFF ** 2 / DELTA_MIN ** 2)
        se_c = DELTA_MIN / (norm.ppf(1 - a_tost) + z_sup)
        n_c = (SD_DIFF / se_c) ** 2
        rows.append({"scheme": name, "alpha_sup_two_sided": a_sup,
                     "alpha_tost_each_side": a_tost,
                     "z_tost": round(z_t, 4), "n_equivalence": n_eq,
                     "se_critical": round(se_c, 6),
                     "n_critical": round(n_c, 1)})
    return {
        "rows": rows,
        "option_b_hierarchical": (
            "不分割 α，但把「小但显著」(0<|δ|<Δ 且统计非零) 预注册为"
            "第四个判定分支：此时两个终点不是互相竞争的确认性主张，"
            "而是同一个 δ 区间的两个侧面。必须写死分支优先级，"
            "并声明 FWER 的定义改为「对 δ 的分层归类错误率」。"),
        "decision_rules_v16": [
            "90%CI ⊂ (−Δ,Δ) 且 95%CI 含 0 → 确认性（阴性）：等效性成立",
            "90%CI 跨边界且 95%CI 含 0 → 不确定",
            "90%CI ⊂ (Δ,∞) → 确认性（阳性）：优势 ≥ Δ，转 superiority",
            "90%CI ⊂ (−Δ,Δ) 且 95%CI 排除 0 → 确认性（小但显著）："
            "δ 可靠非零但小于 δ_min；按预注册优先级只报一条主结论",
        ],
        "mandate": "档位 >206 臂时，pre-flight 必须声明采用分割 α 还是分层分支",
    }


# ---------------------------------------------------------------------------
# G3 · 先验可迁移性与预期信息增益
# ---------------------------------------------------------------------------
PRIOR_TAUS = {
    "v8_se_narrow": 0.004546,
    "v8_sd_paired": 0.012859,
    "experiment_se_scale": 0.05,
    "delta_min_scale": 0.17,
    "sigma_train_scale": SIGMA_POINT,
}


def prior_transfer_audit() -> dict:
    c = load_v8_primary()
    n_pairs = c["n_pairs"]
    half = (c["ci95"][1] - c["ci95"][0]) / 2
    se_v8 = half / t.ppf(0.975, n_pairs - 1)
    sd_v8 = se_v8 * math.sqrt(n_pairs)

    def shrink(tau: float, se: float) -> float:
        return tau ** 2 / (tau ** 2 + se ** 2)

    rows = []
    for n in (51, 99, 136, 200, 400, 692):
        se = SD_DIFF / math.sqrt(n)
        rows.append({"n": n, "se_experiment": round(se, 6),
                     **{k: round(shrink(v, se), 4)
                        for k, v in PRIOR_TAUS.items()}})
    # 各 τ 下先验认为 |δ|<Δ 的概率
    prior_belief = {k: round(float(norm.cdf((DELTA_MIN - MU_PRIOR) / v)
                                   - norm.cdf((-DELTA_MIN - MU_PRIOR) / v)), 4)
                    for k, v in PRIOR_TAUS.items()}
    return {
        "sd_paired_v8": round(sd_v8, 6),
        "sd_diff_real_stack": round(SD_DIFF, 6),
        "ratio": round(SD_DIFF / sd_v8, 1),
        "se_v8": round(se_v8, 6),
        "se_experiment_n200": round(SD_DIFF / math.sqrt(200), 6),
        "se_ratio_n200": round(SD_DIFF / math.sqrt(200) / se_v8, 1),
        "prior_taus": PRIOR_TAUS,
        "shrinkage_formula": "τ_post² = τ²·se²/(τ²+se²)；收缩 = τ²/(τ²+se²)",
        "rows": rows,
        "prior_belief_equivalence": prior_belief,
        "headline": {
            "shrink_v8_narrow_n200": rows[3]["v8_se_narrow"],
            "shrink_v8_sd_n200": rows[3]["v8_sd_paired"],
            "shrink_matched_n200": rows[3]["experiment_se_scale"],
        },
        "finding": (
            f"v8 配对差 sd={sd_v8:.6f}，真实栈 sd_diff={SD_DIFF:.6f}，"
            f"差 {SD_DIFF/sd_v8:.1f} 倍；n=200 时实验 se 是 v8 se 的 "
            f"{SD_DIFF/math.sqrt(200)/se_v8:.1f} 倍。v8 是在近乎确定性的原型里"
            "测出 δ（8/8 种子同号、CI 半宽 0.0108），把它的 CI 当真实栈"
            "先验是两个 DGP 的混用。照搬窄先验时 n=200 实验只把 δ 的"
            f"不确定性缩小 {rows[3]['v8_se_narrow']*100:.1f}%——结论在实验前"
            "就预定，实验几乎不产生信息。"),
        "criterion": (
            "判据 τ/se：≪1 ⇒ 实验是「确认已知」，信息增益≈0，资源应投 "
            "R6 降 σ；≈1 ⇒ 实验能真正改变结论（收缩 ~50%）；"
            "≫1 ⇒ 先验近似无信息，实验主导但结论不稳定。"),
    }


def expected_conclusion_mix(ns: list[int] | None = None,
                            n_sim: int = 200_000,
                            seed: int = 20261211) -> dict:
    """先验加权的预期结论分布（解析积分 + MC 交叉）。"""
    ns = ns or [99, 200, 400]
    rows = []
    for n in ns:
        se = SD_DIFF / math.sqrt(n)
        for name, tau in PRIOR_TAUS.items():
            # 对 δ_true 先验积分两个终点的 power（Gauss-Hermite）
            x, w = np.polynomial.hermite.hermgauss(80)
            dt = MU_PRIOR + math.sqrt(2) * tau * x
            pe = np.array([tost_power_correct(DELTA_MIN, SIGMA_POINT, n, float(v))
                           for v in dt])
            ps = np.array([superiority_power(float(v), SIGMA_POINT, n)
                           for v in dt])
            w = w / math.sqrt(math.pi)
            rows.append({"n": n, "prior": name, "tau": tau,
                         "E_p_equivalence": round(float(pe @ w), 4),
                         "E_p_superiority": round(float(ps @ w), 4),
                         "shrinkage": round(tau ** 2 / (tau ** 2 + se ** 2), 4)})
    return {
        "method": "80 点 Gauss–Hermite 对 δ_true 先验积分，"
                  "两个终点 power 用 v15 正确闭式",
        "mu_prior": MU_PRIOR, "delta_min": DELTA_MIN, "rows": rows,
        "note": "n>206 时 eq 与 sup 的期望之和可 >1（G2 重叠区），"
                "这不是计算错误，而是「小但显著」第四分支的体现。",
    }


# ---------------------------------------------------------------------------
# G4 · abs 页一手契约逐条对齐
# ---------------------------------------------------------------------------
ABS_CLAIMS = [
    {"id": "A1", "quote": "training dynamics determine when to acquire new "
                          "experience, while the answers to new tasks remain "
                          "independently checkable",
     "claim": "答案可由程序独立核查，不依赖模型自身预测",
     "covered": False,
     "v15_status": "S4 独立判官只覆盖评测判官，未覆盖「生成答案可独立核查」",
     "new_check": "C1"},
    {"id": "A2", "quote": "A-RSI monitors reward variation and accuracy in "
                          "training logs to refresh a task pool when its "
                          "learning signal declines, without consulting "
                          "validation or test scores",
     "claim": "刷新决策不看 val/test 分数",
     "covered": False,
     "v15_status": "G0 有健康门与停跑记录，但无「刷新日志隔离 val/test」审计",
     "new_check": "C2"},
    {"id": "A3", "quote": "A static library of model-authored programs "
                          "produces multimodal questions and derives their "
                          "reference answers",
     "claim": "静态程序库生成题目并推导参考答案",
     "covered": False,
     "v15_status": "无任务生成契约验收项",
     "new_check": "C3"},
    {"id": "A4", "quote": "we specify the task-generation contract, "
                          "automatically verify chosen properties of the "
                          "reward and refresh rules",
     "claim": "任务生成契约 + 奖励/刷新规则性质的自动验证",
     "covered": "partial",
     "v15_status": "P1 三流嵌套定理/量纲契约只在原型层做过，未进 P2 验收清单",
     "new_check": "C4"},
    {"id": "A5", "quote": "and separately audit the generated answers",
     "claim": "对生成答案做独立审计",
     "covered": False,
     "v15_status": "S4 是评测判官，不是对生成参考答案的独立审计",
     "new_check": "C5"},
    {"id": "A6", "quote": "The training loop uses no external training "
                          "examples or human-written answer labels",
     "claim": "无外部训练样例、无人工书写答案标签",
     "covered": False,
     "v15_status": "无零外部数据/零人工标签的验收项",
     "new_check": "C6"},
    {"id": "A7", "quote": "On the primary eleven-benchmark suite, A-RSI "
                          "raises the performance average from 57.77 to "
                          "61.05 with 800 fresh tasks",
     "claim": "主十一基准 57.77→61.05 / 800 新题",
     "covered": True,
     "v15_status": "已覆盖：等预算 800 新题、Table 16 +3.27 口径、S3 Table7/11 标注",
     "new_check": None},
]

SYSTEM_CONTRACT_CHECKS = [
    {"id": "C1", "label": "参考答案可由程序独立复算（与自洽/多数投票隔离）"},
    {"id": "C2", "label": "刷新决策日志不含 validation/test 分数（字段级审计）"},
    {"id": "C3", "label": "任务生成契约冻结：静态程序库版本与题目派生规则"},
    {"id": "C4", "label": "奖励与刷新规则性质的自动验证结果（P1 三流量纲契约落地）"},
    {"id": "C5", "label": "生成参考答案的独立审计报告（抽样率与一致率）"},
    {"id": "C6", "label": "零外部训练样例 / 零人工答案标签的声明与数据流证明"},
]


def abs_contract_alignment() -> dict:
    gaps = [c for c in ABS_CLAIMS if c["covered"] is not True]
    return {
        "source": "用户提供的 arXiv:2610.38568 abs 页全文（Abstract 逐句）",
        "claims": ABS_CLAIMS,
        "n_claims": len(ABS_CLAIMS),
        "n_fully_covered": sum(c["covered"] is True for c in ABS_CLAIMS),
        "n_gaps": len(gaps),
        "new_checks": SYSTEM_CONTRACT_CHECKS,
        "finding": (
            f"abs 页 7 条一手声明里只有 1 条（800 fresh tasks / 57.77→61.05）"
            "完整进入 v15 协议，1 条部分覆盖（A4 只在 P1 原型层），"
            f"{len(gaps)} 条没有对应验收项。前十五轮的协议是纯统计协议，"
            "没有把论文对自己系统的承诺变成可验收清单。"),
        "fix": "新增 C1–C6 系统契约验收项，协议扩为「统计 + 系统契约」双轨；"
               "报告 lint 增 V20 检查 C1–C6 是否随主结果一起交付。",
        "note": "这些是论文自己声称的性质，不是我们推断的；"
                "验收它们不等于承认主增益，只是让复现可核查。",
    }


# ---------------------------------------------------------------------------
# G5 · 修订与协议 v16
# ---------------------------------------------------------------------------
def build_amendment_v16(ci: dict, exc: dict, mc: dict,
                        prior: dict, contract: dict) -> dict:
    return {
        "schema": "A-RSI first-hand provenance & exclusivity amendment v16",
        "prereg_hash_unchanged": PREREG_V10_HASH,
        "prior_amendments_still_valid": ["G1 v11", "统计层 v12", "功效层 v13",
                                         "统一协议 v14", "TOST 勘误 v15"],
        "status": "v16 为当前有效版；v13–v15 的 δ CI 与互斥性结论有边界修正",
        "corrections": {
            "G1_delta_ci": {
                "was": ci["wrong_ci_used_since_v13"],
                "now": ci["first_hand"]["ci95"],
                "source": ci["source"],
                "width_ratio": ci["width_ratio"],
                "joint_n_reduction_pct": "~19%",
                "also_note": "该 CI 属原型层，不可当真实栈先验（G3）",
            },
            "G2_exclusivity": {
                "was": "两拒绝域互斥，FWER 不叠加，无需 Bonferroni（v14）",
                "now": f"只在 n < {exc['n_critical']:.2f} 成立；"
                       f"n ≥ {exc['n_first_overlap']} 时重叠",
                "mc_evidence": mc["headline"],
                "new_branch": "确认性（小但显著）",
            },
            "G3_prior": {
                "was": "δ_true 敏感性用 v8 观测值 0.0942 与 CI",
                "now": "先验须声明 DGP 来源；v8 原型先验不可迁移到真实栈",
                "sd_ratio": prior["ratio"],
                "shrink_v8_narrow_n200": prior["headline"][
                    "shrink_v8_narrow_n200"],
            },
            "G4_contract": {
                "was": "纯统计协议，18 条 lint",
                "now": "统计 + 系统契约双轨，新增 C1–C6",
                "n_gaps": contract["n_gaps"],
            },
        },
        "new_reporting_checks": ["V19 一手 CI 溯源", "V20 系统契约 C1–C6"],
        "new_preflight_checks": ["P13 先验 DGP 来源", "P14 互斥临界 n",
                                 "P15 第四分支优先级", "P16 系统契约冻结"],
        "scope": "只做一手溯源、互斥边界、先验可迁移性、契约对齐与协议升级；"
                 "不改主终点、不改六个 RQ、不改冻结预注册、"
                 "不改动 v1–v15 工程文件（留痕）",
        "discipline": (
            "v13/v14/v15 的 TOST 数字作废（v15 已声明）；本轮进一步修正"
            "v13–v15 的 δ CI 引用与 v14 互斥性结论的适用边界。"
            "历史自检保留旧断言；当前有效数字以 v16 为准。"),
    }


def build_protocol_v16(d: dict) -> dict:
    v15_path = os.path.join(HERE, "results", "v15", "protocol_v15.json")
    with open(v15_path, encoding="utf-8") as f:
        p = json.load(f)
    p["schema"] = ("A-RSI consolidated execution protocol v16 / "
                   "当前有效版（统计 + 系统契约双轨）")
    p["version"] = "v16"
    p["consolidates"].append(
        "A_RSI_一手溯源与互斥边界修订.json（v16）")
    p["prereg_hash_unchanged"] = PREREG_V10_HASH
    p["all_prior_amendments_still_valid"] = True

    p["design"]["delta_observed_ci"] = d["delta_ci"]["first_hand"]["ci95"]
    p["design"]["delta_observed_ci_source"] = d["delta_ci"]["source"]
    p["design"]["delta_observed_ci_note"] = (
        "原型层 CI，不可当真实栈先验（G3）；v13–v15 的 "
        "[0.0752, 0.1130] 作废")
    p["design"]["prior_dgp"] = {
        "sd_paired_v8": d["prior"]["sd_paired_v8"],
        "sd_diff_real_stack": d["prior"]["sd_diff_real_stack"],
        "ratio": d["prior"]["ratio"],
        "policy": "先验须声明 DGP；τ/se ≪1 时优先投 R6 降 σ 而非 P2 主实验",
    }

    eq = p["endpoints"]["equivalence"]
    eq["decision_rules"] = d["alpha_options"]["decision_rules_v16"]
    eq["exclusivity_boundary"] = {
        "n_critical": d["exclusivity"]["n_critical"],
        "n_first_overlap": d["exclusivity"]["n_first_overlap"],
        "note": "n≥该值时两终点可同时拒绝；须声明 α 分割或分层分支",
    }
    eq["alpha_allocation_options"] = d["alpha_options"]["rows"]
    eq["fourth_branch"] = "确认性（小但显著）"
    p["endpoints"]["equivalence"] = eq

    p["system_contract"] = {
        "source": d["contract"]["source"],
        "claims_checked": d["contract"]["n_claims"],
        "gaps_found": d["contract"]["n_gaps"],
        "checks": d["contract"]["new_checks"],
    }
    p["preflight_checks"] = list(p.get("preflight_checks", [])) + [
        "P13", "P14", "P15", "P16"]
    p["preflight_check_count"] = 16
    p["reporting_checklist"] = list(p.get("reporting_checklist", [])) + [
        "V19", "V20"]
    p["reporting_checklist_count"] = 20
    p["monte_carlo_evidence_v16"] = {
        "n_sim": d["joint_mc"]["n_sim"],
        "p_both_n400": d["joint_mc"]["headline"]["n_400_both"],
        "p_both_n692": d["joint_mc"]["headline"]["n_692_both"],
    }
    p["still_pending_decisions"] = [
        "δ_min 基准（看数据前写死；建议 resolvability_0.17 + cross_model_0.18）",
        "先验 DGP 声明与 τ/se 判据（G3 新增，优先于档位）",
        "档位（v15 上移一档；>206 臂须先定 α 方案，G2 新增）",
        "实际启动日（start_date = null）",
        "交付形态",
    ]
    p["scope"] = ("v15 + 一手溯源、互斥边界、先验可迁移性、系统契约双轨；"
                  "不改主终点、不改六个 RQ、不改冻结预注册、"
                  "不改动 v1–v15 工程文件")
    p["discipline"] = (
        "工程内 results/v15/protocol_v15.json 及更早文件保留原样留痕；"
        "根目录 A_RSI_统一执行协议.json 已更新为本 v16 当前有效版。")
    return p
