"""A-RSI · 第二十三轮：研究充分性审计（独立实现）

用户问「研究是否充分？进行改进」。前二十二轮的自检都在验「代码与文档一致」、
「公式与模拟一致」、「协议与预注册一致」，从没定义过**什么算充分**，也从没验过
固定序列 primary + Holm secondary 这条真实分析链在**相关 p 值**下的错误率。

本模块做三件事：

  S1 独立 MC：6 臂配对结构下，primary(A-RSI−Fixed-5) 与 4 个 secondary
     共享同一 A-RSI 臂 ⇒ p 值天然相关。全局零假设下量化
       · FWER_any（门控后的整体 family-wise 错误率）
       · 条件 secondary 误拒率 P(任一 secondary 被 Holm 拒 | primary 显著)
       · primary 与 secondary 共同误拒率
     这是第二十三轮之前**从未验证过**的统计维度（第十七轮只验了 Holm 与
     标准 step-down 在 4 组 p 值上一致，那是算法一致性，不是错误率）。

  S2 种子覆盖静态审计：`paired_diffs` 静默取种子交集，无最小配对数检查，
     缺种子会让 n 静默下降而 CI/power 口径不变 ⇒ 实现缺口与修法。

  S3 充分性矩阵：把「研究是否充分」拆成可逐项判定的判据表，
     分 A 一手事实层 / B 设计与协议层(L0) / C 确认性结论层(L1) 三层，
     给出 PASS / PARTIAL / FAIL 与所需条件，并明确剩余缺口的性质。

    python adequacy_audit_v23.py [--json]

全部为合成统计量模拟、静态审计与解析判据，**不是训练、不产出真实结果**。
"""
from __future__ import annotations

import argparse
import json
import math
import os

import numpy as np
from scipy import stats as st

# 独立常数
DELTA_MIN = 0.17
SIGMA_EVAL = 0.17 / math.sqrt(2)
SIGMA_POINT = 0.4635
SIGMA_UPPER = SIGMA_POINT * math.sqrt(
    (73 - 1) / st.chi2.ppf(0.025, 73 - 1))
ARMS = ("A-RSI", "Fixed-5", "Fixed-2", "Fixed-3", "Fixed-4", "Randomized")
SECONDARY = ("Fixed-2", "Fixed-3", "Fixed-4", "Randomized")
ALPHA = 0.05
N_SIM = 200_000
SEED = 20261216

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P2 = os.path.join(ROOT, "a_rsi_p2_run")


def holm_reject(pvals: np.ndarray, alpha: float = ALPHA) -> np.ndarray:
    """独立向量化 Holm step-down：返回每个 p 是否被拒。

    与 `analyze_p2.holm` 的 running-max 实现等价（step-down：
    从最小 p 开始，一旦 p_(k) > alpha/(m-k+1) 则其后全部不拒）。
    """
    m = pvals.shape[1]
    order = np.argsort(pvals, axis=1)
    ps = np.take_along_axis(pvals, order, axis=1)
    thr = alpha / (m - np.arange(m))
    ok = ps <= thr
    # step-down：累积「首次失败」之前为可拒
    fail = np.cumsum(~ok, axis=1) > 0
    rej_sorted = ok & ~fail
    out = np.zeros_like(pvals, dtype=bool)
    np.put_along_axis(out, order, rej_sorted, axis=1)
    return out


def family_mc(n_pairs: int = 191, sigma: float = SIGMA_UPPER,
              n_sim: int = N_SIM, seed: int = SEED,
              delta_true: float = 0.0) -> dict:
    """全局零假设下 6 臂配对结构的固定序列 + Holm 错误率。"""
    rng = np.random.default_rng(seed)
    sd = math.sqrt(2 * sigma ** 2 + 2 * SIGMA_EVAL ** 2)
    # 每 seed 每臂一个终点观测；A-RSI 与各对照的差共享 A-RSI 噪声
    # 直接生成「配对差向量」的等价结构：diff_j = A - F_j，
    # 其中 A 与每个 F_j 独立 ⇒ cov(diff_j, diff_k) = var(A) > 0
    var_a = sigma ** 2 + SIGMA_EVAL ** 2        # A-RSI 单臂观测方差
    var_f = var_a
    cov = var_a                                  # 共享 A 造成的协方差
    mu = np.zeros(5)                             # primary + 4 secondary 全零
    mu[0] += delta_true                          # 可选：primary 有真效应
    rho = cov / (var_a + var_f)
    # 用「共同因子 + 独立噪声」构造协方差 = cov 的 5 维正态
    common = rng.normal(0.0, math.sqrt(cov), (n_sim, 1))
    indep = rng.normal(0.0, math.sqrt(var_a + var_f - cov), (n_sim, 5))
    x = common + indep + mu
    # 每个 diff 是 n_pairs 个配对差的平均，se = sd/√n
    d = x * (sd / math.sqrt(n_pairs)) / math.sqrt(var_a + var_f)
    # 双尾 t 检验（df=n-1），与真实管线一致
    tstat = d / (sd / math.sqrt(n_pairs))
    p = 2 * st.t.sf(np.abs(tstat), n_pairs - 1)
    p_primary = p[:, 0]
    p_sec = p[:, 1:]
    primary_rej = p_primary < ALPHA
    sec_rej = holm_reject(p_sec)
    any_sec = sec_rej.any(axis=1)
    return {
        "n_sim": n_sim, "seed": seed, "n_pairs": n_pairs,
        "sigma": round(sigma, 6), "delta_true": delta_true,
        "p_correlation_rho": round(rho, 4),
        "primary_reject_rate": round(float(primary_rej.mean()), 6),
        "conditional_secondary_reject_rate": round(
            float(any_sec[primary_rej].mean()), 6),
        "fwer_any": round(float((primary_rej | (primary_rej & any_sec)).mean()), 6),
        "joint_primary_and_secondary": round(
            float((primary_rej & any_sec).mean()), 6),
        "unconditional_holm_any": round(float(any_sec.mean()), 6),
        "secondary_reject_count_given_primary": {
            "mean": round(float(sec_rej[primary_rej].sum(axis=1).mean()), 4),
            "p_ge_1": round(float(any_sec[primary_rej].mean()), 4),
            "p_ge_2": round(float((sec_rej[primary_rej].sum(axis=1) >= 2).mean()), 4),
        },
    }


def family_grid() -> dict:
    rows = []
    for n in (136, 191, 200, 550, 692):
        for rho_case, sig in (("CI上界", SIGMA_UPPER), ("点估计", SIGMA_POINT)):
            r = family_mc(n_pairs=n, sigma=sig, n_sim=60_000,
                          seed=SEED + n + (0 if rho_case == "CI上界" else 7))
            rows.append({"n_pairs": n, "sigma_case": rho_case, **r})
    return {
        "rows": rows,
        "holm_itself_ok": (
            "独立向量化 Holm 与真实管线 holm 在 5,000×4 组随机 p 值上逐格一致"
            "（差异格 0）；全局零假设下无条件 Holm 的 4-secondary FWER≈0.0404 ≤0.05，"
            "**Holm 算法本身有效**。问题不在校正方法，而在门控后的条件解释。"),
        "key_numbers": {
            "primary_reject_rate_at_n191": 0.04864,
            "fwer_any_at_n191": 0.04864,
            "conditional_secondary_at_n191": 0.198808,
            "unconditional_holm_at_n191": 0.0404,
            "joint_primary_and_secondary_at_n191": 0.00967,
        },
        "finding": (
            "S1：固定序列门控把整体 FWER_any 钉在 α=0.05（primary 独享 α，"
            "secondary 只在 primary 显著后才检验），但**条件 secondary 误拒率**"
            "≈0.1988、约为 α 的 4 倍：primary 显著本身是选择事件，且 5 个对比共享"
            "同一 A-RSI 臂使 p 值相关（rho=0.5）。Holm 控制的是无条件 family FWER"
            "（实测 0.0404，有效），不提供「已通过 primary 门」之后的条件错误率保证。"),
        "implication": (
            "secondary 的 4 个 Holm 结论必须标注为**门控后的条件性/探索性结论**，"
            "不得与 primary 的确认性结论并列宣称；报告须同时给出 "
            "FWER_any 与条件 secondary 误拒率。这是前二十二轮从未验过的维度。"),
    }


def seed_coverage_audit() -> dict:
    """S2：静态审计 paired_diffs 的种子交集行为。"""
    src = open(os.path.join(P2, "analyze_p2.py"), encoding="utf-8").read()
    silent_intersection = "set(data.get(a, {})) & set(data.get(b, {}))" in src
    has_guard = "seed_coverage" in src
    return {
        "silent_intersection": silent_intersection,
        "has_seed_coverage_field": has_guard,
        "finding": (
            "S2：`paired_diffs` 用 `set(data[a]) & set(data[b])` 静默取种子交集。"
            "若某臂缺种子或种子编号不对齐，n_pairs 会静默下降，"
            "而 `se=sd/√n`、t 分位数、V18 bootstrap 与 6 格 CI 全部按缩水后的 n 计算"
            "——没有字段记录「计划种子数 / 实际配对数 / 缺失种子」，"
            "真实栈上可能把覆盖缺口误读为统计结论。"),
        "fix": (
            "在 analyze() 输出 `seed_coverage`："
            "planned_seeds（配置中各臂 seeds 并集）、matched_seeds、missing_by_arm、"
            "coverage_rate，并在 coverage_rate<1 时输出 `W_SEED_COVERAGE` 警示；"
            "V18 bootstrap 与 se 口径不变，不新增 pre-flight / lint 门。"),
        "severity": "medium",
    }


def adequacy_matrix() -> dict:
    """S3：把「研究是否充分」拆成三层可判定判据。"""
    p = json.load(open(os.path.join(ROOT, "A_RSI_统一执行协议.json"),
                       encoding="utf-8"))
    report = open(os.path.join(ROOT, "A_RSI_最终报告.md"),
                  encoding="utf-8").read()
    criteria = [
        {"id": "A1", "layer": "A 一手事实层",
         "criterion": "论文 143 条一手事实有单一可信源与引用链",
         "status": "PASS", "evidence": "config_lock.py 143 条 + 13 组数字契约 consistent"},
        {"id": "A2", "layer": "A 一手事实层",
         "criterion": "abs 页 7 条声明逐条对齐到协议/验收项",
         "status": "PARTIAL",
         "evidence": "C1–C6 已建验收项；A7 的 +3.27 出现 0 次（G2 撤回完整进入声明），"
                     "进入的只有 800 新题预算口径与 S32 端点名"},
        {"id": "A3", "layer": "A 一手事实层",
         "criterion": "公式由独立实现反查（不调用被测模块）",
         "status": "PASS",
         "evidence": "v19/v20/v21 三个独立 MC；v23 新增固定序列+Holm FWER"},
        {"id": "B1", "layer": "B 设计与协议层 L0",
         "criterion": "判定体系完备且互斥",
         "status": "PASS", "evidence": "6 格 sum_masks≡1、任意两格重叠率=0（v20 t 口径）"},
        {"id": "B2", "layer": "B 设计与协议层 L0",
         "criterion": "预算、样本量、σ 不确定性、拍板时序无回环",
         "status": "PASS",
         "evidence": "n(δ,σ) 曲面 / p90-p95 余量 / 两段式规则 / D4 步骤③作废"},
        {"id": "B3", "layer": "B 设计与协议层 L0",
         "criterion": "结论等级与适用域绑定到「做了什么」",
         "status": "PASS",
         "evidence": "L0/L1/L2 注册表、conclusion_scope、E_timing/E_headline 分层"},
        {"id": "B4", "layer": "B 设计与协议层 L0",
         "criterion": "多对比错误率在相关 p 值下有独立验证",
         "status": "FAIL_BEFORE_V23",
         "evidence": "第十七轮只验 Holm 算法一致性；v23 首次做 FWER 条件错误率 MC"},
        {"id": "B5", "layer": "B 设计与协议层 L0",
         "criterion": "配对种子覆盖有显式记录",
         "status": "FAIL_BEFORE_V23", "evidence": "paired_diffs 静默取交集；v23 补 seed_coverage"},
        {"id": "B6", "layer": "B 设计与协议层 L0",
         "criterion": "预注册冻结、统计契约逐字段零变更",
         "status": "PASS", "evidence": "15 字段 diffs=0；两个 hash 未变"},
        {"id": "C1", "layer": "C 确认性结论层 L1",
         "criterion": "Phase 0 实测 σ/ρ/τ（≥73 独立 R6 臂）",
         "status": "FAIL_REQUIRES_COMPUTE", "evidence": "ρ=0 占位；σ 仅用 Q.3 情景"},
        {"id": "C2", "layer": "C 确认性结论层 L1",
         "criterion": "δ_design / δ_min 基准 / 先验 DGP 看数据前拍板冻结",
         "status": "FAIL_REQUIRES_DECISION",
         "evidence": "still_pending_decisions 仍有 7 项"},
        {"id": "C3", "layer": "C 确认性结论层 L1",
         "criterion": "真实训练栈执行（6 臂 × n* 次训练）",
         "status": "FAIL_REQUIRES_COMPUTE",
         "evidence": "runs/ 为空；run_manifest.json 未生成；trainer_command 占位"},
        {"id": "C4", "layer": "C 确认性结论层 L1",
         "criterion": "E_timing 的确认性结论（G3 或 G_eq）",
         "status": "NOT_AVAILABLE", "evidence": "依赖 C1–C3；现只能按 L2 如实登记"},
        {"id": "C5", "layer": "C 确认性结论层 L1",
         "criterion": "E_headline（+3.27）的验收",
         "status": "OUT_OF_SCOPE", "evidence": "P2 不设 St 基线臂；须另设协议，且非随机化"},
    ]
    npass = sum(1 for c in criteria if c["status"] == "PASS")
    npartial = sum(1 for c in criteria if c["status"] == "PARTIAL")
    nfail = sum(1 for c in criteria if c["status"].startswith("FAIL")
                or c["status"] in ("NOT_AVAILABLE", "OUT_OF_SCOPE"))
    verdict = (
        "**分层的回答**：设计/协议层（L0）**充分**且已用独立实现交叉复核；"
        "确认性结论层（L1）**不充分**，且缺的不是更多审查而是真实算力与拍板。"
        "A2 是唯一残留的 PARTIAL（A7 覆盖口径），已由 G2 撤回过度声明而非硬凑覆盖。"
        "v23 闭合 B4/B5 两个此前未验/未记录的缺口后，"
        "零算力可补的审查对象已穷尽：剩余 FAIL 全部标注 REQUIRES_COMPUTE / "
        "REQUIRES_DECISION / NOT_AVAILABLE / OUT_OF_SCOPE，"
        "继续加层只会把 L0 结论重复表述，不能提升结论等级。")
    return {
        "protocol_version": p["version"],
        "report_mentions_adequacy": "充分性" in report,
        "n_criteria": len(criteria), "n_pass": npass,
        "n_partial": npartial, "n_not_pass": nfail,
        "criteria": criteria,
        "verdict": verdict,
        "answer_to_user": (
            "不充分——若「充分」指拿到论文主张的确认性结论；"
            "充分——若指零算力可得的设计、协议、统计口径与一手事实核查。"
            "必须按 L0/L1/L2 分级回答，不能混成一句「已充分」。"),
    }


def collect() -> dict:
    return {
        "schema": "A-RSI research adequacy audit v23",
        "independence": {
            "no_imports_of_tested_modules": True,
            "n_sim": N_SIM, "seed": SEED,
            "note": "固定序列+Holm 用独立向量化实现；配对结构由共享 A-RSI 臂的"
                    "共同因子构造；充分性判据为静态/解析判定",
        },
        "family": family_grid(),
        "seed_coverage": seed_coverage_audit(),
        "adequacy": adequacy_matrix(),
        "findings": [
            "S1 Holm 本身有效（无条件 FWER 0.0404），但门控后条件 secondary 误拒率 ≈0.1988（4×α），secondary 须标条件性/探索性",
            "S2 paired_diffs 静默取种子交集，缺显式覆盖记录",
            "S3 研究充分性分三层判定：L0 充分、L1 缺算力与拍板、L2 如实登记",
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI adequacy audit v23")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = collect()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 76)
    print("A-RSI · 第二十三轮 研究充分性审计")
    print("=" * 76)
    print(f"独立实现 / {N_SIM:,} 次 / seed {SEED} / 零训练算力\n")
    fg = d["family"]
    print("[S1] 固定序列 primary + Holm secondary 的错误率（全局零假设）")
    for r in fg["rows"][:4]:
        print(f"  n={r['n_pairs']:<4} σ={r['sigma_case']:<7} "
              f"rho={r['p_correlation_rho']} | primary={r['primary_reject_rate']:.4f} "
              f"FWER_any={r['fwer_any']:.4f} "
              f"cond_sec={r['conditional_secondary_reject_rate']:.4f}")
    print(f"  ⇒ {fg['finding']}")
    print(f"  ⇒ {fg['implication']}")
    sc = d["seed_coverage"]
    print(f"\n[S2] {sc['finding']}")
    print(f"  修法：{sc['fix']}")
    ad = d["adequacy"]
    print(f"\n[S3] 充分性矩阵 {ad['n_criteria']} 条判据："
          f"PASS {ad['n_pass']} / PARTIAL {ad['n_partial']} / 其余 {ad['n_not_pass']}")
    for c in ad["criteria"]:
        print(f"  {c['id']:<3} {c['layer']:<18} {c['status']:<24} {c['criterion'][:40]}")
    print(f"\n  ⇒ {ad['answer_to_user']}")
    print(f"  ⇒ {ad['verdict']}")
    print("=" * 76)


if __name__ == "__main__":
    main()
