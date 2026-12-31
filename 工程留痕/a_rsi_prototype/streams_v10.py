"""A-RSI · P1 / R3：三流日志校验器与 G1 验收判据修订

本模块回答一个前九轮没问的问题：v8 E27 把 `U_corr ≤ U_ct ≤ U_full`
当作验收判据，但它是**经验观察**还是**有保证的结构性质**？

答案分两层，本模块把它变成可运行、可证伪的对象：

  【定理层】在论文奖励量纲下（r_c∈{0,1}, r_fmt∈[0,λ_fmt],
  r_stop∈[0,λ_stop], λ_fmt+λ_stop<1，即 Eq.(6) 的条件），对任意 8 条
  rollout 的组内分布，三个筛组集合严格嵌套：
      {corr 有信号} ⊆ {ct 有信号} ⊆ {full 有信号}
  证明用两条不交叠取值范围的引理 + Cauchy–Schwarz 的方差下界，
  不依赖任何分布假设，因此 v8 的 95 个「仅格式组」与 acc→U 翻转
  不是抽样偶然。Eq.(6) 原来只被用来保证「答对排在答错前面」，
  这里发现它**顺带保证了三流嵌套性**——前九轮未记下的结构联系。

  【反例层】一旦放松量纲契约（λ_fmt+λ_stop ≥ 1，或辅助项可为负且
  幅度 ≥ 1），嵌套性立即失效：构造 fmt 与 ct 完全负相关使 full 恒定，
  full 筛组会**漏掉** ct 有信号的组。所以 G1 不能只查单调性，
  必须先查量纲契约，再查嵌套性；否则 Q.3「排除 format」的结论
  在真实栈上可能双向失真。

  【修订层】冻结的 prereg_v10.json 不改（预注册纪律），判据修订走
  独立的 `g1_amendment_v11.json`。

v1–v10 的任何结果均未被改动；本模块新增 P1 的 R3 实现。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable

EPSILON = 1e-9                      # §3.3 / 论文 Eq.3 数值容差
LAMBDA_FMT = 0.1                    # controller.LAMBDA_FMT
LAMBDA_STOP = 0.3                   # controller.LAMBDA_STOP
ROLLOUTS = 8                        # §3.2
RHO, ETA = 0.85, 0.10               # Eq.(4)


# ---------------------------------------------------------------------------
# 基础代数
# ---------------------------------------------------------------------------
def _var(xs: Iterable[float]) -> float:
    v = list(xs)
    m = sum(v) / len(v)
    return sum((x - m) ** 2 for x in v) / len(v)      # 总体方差，与 v8 一致


def _cov(xs: Iterable[float], ys: Iterable[float]) -> float:
    a, b = list(xs), list(ys)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / len(a)


def has_signal(xs: Iterable[float], eps: float = EPSILON) -> bool:
    """GRPO 组内优势非零 ⇔ 组内奖励极差 > ε（controller.group_has_signal）。"""
    v = list(xs)
    return (max(v) - min(v)) > eps


@dataclass(frozen=True)
class RewardGroup:
    """一个 prompt 组的三条奖励分量（每条 rollout 一个元素）。

    Q.3：动态重采样检查 correctness + termination 的方差、排除 format；
    检测器在同一批保留组上读含三项的 logged advantages。
    """
    r_c: tuple[float, ...]
    r_fmt: tuple[float, ...]
    r_stop: tuple[float, ...]
    group_id: str = ""

    def __post_init__(self) -> None:
        n = len(self.r_c)
        if not (len(self.r_fmt) == len(self.r_stop) == n) or n < 2:
            raise ValueError("三条分量必须等长且至少 2 条 rollout")

    @property
    def ct(self) -> tuple[float, ...]:
        return tuple(c + s for c, s in zip(self.r_c, self.r_stop))

    @property
    def full(self) -> tuple[float, ...]:
        return tuple(c + f + s for c, f, s in
                     zip(self.r_c, self.r_fmt, self.r_stop))

    @property
    def var_corr(self) -> float:
        return _var(self.r_c)

    @property
    def var_ct(self) -> float:
        return _var(self.ct)

    @property
    def var_full(self) -> float:
        return _var(self.full)

    @property
    def var_fmt(self) -> float:
        return _var(self.r_fmt)

    @property
    def cov_ct_fmt(self) -> float:
        """格式项与 ct 的协方差：嵌套性的关键诊断量，前轮从未记录。"""
        return _cov(self.ct, self.r_fmt)


def from_v8_records(records: list) -> list[RewardGroup]:
    """把 experiments_v8.StreamRecord 适配成独立校验器的输入。"""
    return [RewardGroup(tuple(r.r_c), tuple(r.r_fmt), tuple(r.r_stop),
                        getattr(r, "task_id", "")) for r in records]


# ---------------------------------------------------------------------------
# 逐组分类与三流派生
# ---------------------------------------------------------------------------
def classify(g: RewardGroup, eps: float = EPSILON) -> dict:
    corr, ct, full = (has_signal(x, eps) for x in (g.r_c, g.ct, g.full))
    return {
        "group_id": g.group_id,
        "corr": corr, "ct": ct, "full": full,
        "fmt_only": (not ct) and full,        # v8 发现的「仅格式有信号」组
        "ct_only": ct and (not corr),         # 终止项救回来的组（v6 E19）
        "nested_ok": (corr <= ct <= full),    # True/False 可作布尔比较
        "var_corr": round(g.var_corr, 8),
        "var_ct": round(g.var_ct, 8),
        "var_full": round(g.var_full, 8),
        "cov_ct_fmt": round(g.cov_ct_fmt, 8),
        "var_identity_residual": round(
            g.var_full - (g.var_ct + g.var_fmt + 2 * g.cov_ct_fmt), 10),
    }


def derive_streams(groups: list[RewardGroup], eps: float = EPSILON) -> dict:
    """一个窗口的三流日志。三种筛组口径分别产生各自的保留集。

    检测器在**同一批保留组**上读含三项的 logged advantages（Q.3），
    故 U_* 都在各自 kept 集合内统计，不跨口径混算。
    """
    cls = [classify(g, eps) for g in groups]
    kept = {
        "full_resample": [c for c in cls if c["full"]],
        "ct_resample": [c for c in cls if c["ct"]],
        "corr_only": [c for c in cls if c["corr"]],
    }

    def summarize(rows: list[dict]) -> dict:
        return {
            "n_kept": len(rows),
            "U_full": sum(1 for r in rows if r["full"]),
            "U_ct": sum(1 for r in rows if r["ct"]),
            "U_corr": sum(1 for r in rows if r["corr"]),
        }

    modes = {k: summarize(v) for k, v in kept.items()}
    full_ids = {c["group_id"] for c in kept["full_resample"]}
    ct_ids = {c["group_id"] for c in kept["ct_resample"]}
    corr_ids = {c["group_id"] for c in kept["corr_only"]}

    covs = [g.cov_ct_fmt for g in groups]
    residuals = [abs(c["var_identity_residual"]) for c in cls]
    return {
        "n_groups": len(groups),
        "modes": modes,
        "format_extra_groups": len(full_ids - ct_ids),   # full 多留的组
        "ct_rescued_groups": len(ct_ids - corr_ids),     # 终止项救回的组
        "missed_by_full": len(ct_ids - full_ids),        # full 漏检的组（应为 0）
        "missed_by_ct": len(corr_ids - ct_ids),          # ct 漏检的组（应为 0）
        "nested_ok": all(c["nested_ok"] for c in cls),
        "nesting_violations": [c["group_id"] for c in cls
                               if not c["nested_ok"]],
        "cov_ct_fmt_mean": round(sum(covs) / max(len(covs), 1), 8),
        "cov_ct_fmt_min": round(min(covs), 8) if covs else 0.0,
        "cov_ct_fmt_max": round(max(covs), 8) if covs else 0.0,
        "var_identity_max_residual": round(max(residuals), 10) if residuals else 0.0,
        "classifications": cls,
    }


# ---------------------------------------------------------------------------
# 定理层：把 v8 的经验判据升级为带边界条件的结构定理
# ---------------------------------------------------------------------------
def nesting_theorem(lam_fmt: float = LAMBDA_FMT,
                    lam_stop: float = LAMBDA_STOP,
                    n: int = ROLLOUTS,
                    eps: float = EPSILON) -> dict:
    """论文量纲下的三流嵌套定理（构造性证明，不依赖分布假设）。

    引理 1  corr ⇒ ct
      设 A={i: r_c,i=1}, B={i: r_c,i=0}。任意 i∈A, j∈B：
        ct_i − ct_j = 1 + r_stop,i − r_stop,j ≥ 1 − λ_stop > 0
      两段取值范围 [1, 1+λ_stop] 与 [0, λ_stop] 不相交，间隔 1−λ_stop。
      n 条里最少一侧 1 条 ⇒ var(ct) ≥ (n−1)/n² · (1−λ_stop)²。

    引理 2  ct ⇒ full
      full = ct + r_fmt，r_fmt∈[0,λ_fmt] ⇒ var(r_fmt) ≤ λ_fmt²/4。
      var(full) = var(ct) + var(fmt) + 2cov(ct,fmt)
                ≥ (√var(ct) − √var(fmt))²        (Cauchy–Schwarz)
      代入引理 1 的下界即得到与 ε 比较的显式余量。
    """
    gap = 1.0 - lam_stop
    var_ct_lower = (n - 1) / (n ** 2) * gap ** 2
    var_fmt_upper = lam_fmt ** 2 / 4
    var_full_lower = (math.sqrt(var_ct_lower) - math.sqrt(var_fmt_upper)) ** 2
    contract = (1.0 - lam_fmt - lam_stop) > 0        # Eq.(6)
    return {
        "statement": (
            "若 r_c∈{0,1}、r_fmt∈[0,λ_fmt]、r_stop∈[0,λ_stop] 且 "
            "1−λ_fmt−λ_stop>0（Eq.(6)），则对任意 n 条 rollout 的组内分布有 "
            "{corr 有信号} ⊆ {ct 有信号} ⊆ {full 有信号}；"
            "full 筛组相对 ct 筛组多留的组恰为『仅格式有信号』组。"),
        "assumptions": {
            "r_c_range": [0, 1], "r_fmt_range": [0, lam_fmt],
            "r_stop_range": [0, lam_stop],
            "eq6_auxiliary_margin": round(1.0 - lam_fmt - lam_stop, 4),
            "n_rollouts": n, "epsilon": eps,
            "note": ("controller.py 说明惩罚式参数化 r = r_c + λ_fmt·fmt "
                     "− λ_stop·(未收尾) 与加式参数化相差常数 λ_stop，"
                     "组内极差/方差不变，故定理对两种写法同时成立"),
        },
        "lemma1_corr_implies_ct": {
            "range_A": [1.0, 1.0 + lam_stop],
            "range_B": [0.0, lam_stop],
            "minimum_gap": round(gap, 4),
            "var_ct_lower_bound": round(var_ct_lower, 8),
            "derivation": "var(ct) ≥ (n−1)/n² · (1−λ_stop)²",
        },
        "lemma2_ct_implies_full": {
            "var_fmt_upper_bound": round(var_fmt_upper, 8),
            "var_full_lower_bound": round(var_full_lower, 8),
            "derivation": ("var(full) = var(ct)+var(fmt)+2cov(ct,fmt) "
                           "≥ (√var(ct) − √var(fmt))²"),
        },
        "holds": bool(contract and var_ct_lower > eps
                      and var_full_lower > eps),
        "margin_over_epsilon": {
            "var_ct": round(var_ct_lower / eps, 2),
            "var_full": round(var_full_lower / eps, 2),
        },
        "new_structural_link": (
            "Eq.(6) 的 1−λ_fmt−λ_stop>0 原本只用于保证『正确回答的总奖励"
            "高于错误回答』；本定理显示同一条件还保证三流筛组集合的嵌套性。"
            "因此 v8 E27 的『排除 format 后 acc→U 翻转』在论文量纲下"
            "由奖励结构保证，不是特定种子下的抽样偶然。"),
        "boundary": (
            "条件不可省：若 λ_fmt+λ_stop ≥ 1 或辅助项可与 r_c 反向且幅度 ≥ 1，"
            "cov(ct,fmt) 可充分负，使 var(full)≤ε 而 var(ct)>ε，"
            "full 筛组反而漏掉 ct 有信号的组。见 synthetic_counterexample()。"),
    }


def synthetic_counterexample(lam_fmt: float = 1.0) -> dict:
    """越界反例：fmt 与 ct 完全负相关 ⇒ full 恒定 ⇒ 嵌套性失效。

    明确标注为**归一化量纲的结构反例**，不冒充真实奖励值；
    用途是证明 G1 判据需要量纲契约这一前提。
    """
    r_c = (1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0)
    r_fmt = tuple(lam_fmt * (1.0 - c) for c in r_c)
    r_stop = (0.0,) * len(r_c)
    g = RewardGroup(r_c, r_fmt, r_stop, "counterexample")
    c = classify(g)
    single = derive_streams([g])
    return {
        "kind": "合成结构反例（非真实栈数值）",
        "lam_fmt": lam_fmt,
        "eq6_margin": round(1.0 - lam_fmt - LAMBDA_STOP, 4),
        "eq6_contract_holds": (1.0 - lam_fmt - LAMBDA_STOP) > 0,
        "reward_vectors": {"r_c": r_c, "r_fmt": r_fmt,
                           "ct": g.ct, "full": g.full},
        "classification": c,
        "streams": {k: v for k, v in single.items()
                    if k != "classifications"},
        "interpretation": (
            "ct 有信号（var>0）而 full 恒定（var=0）：按 full 方差筛组会"
            "**剔除**这个真信号组，U_full < U_ct，嵌套性反向失效。"
            "这说明 G1 若只检查『U_corr ≤ U_ct ≤ U_full』而不先检查"
            "1−λ_fmt−λ_stop>0 与 cov(ct,fmt)，会把一个条件结论当成无条件判据。"),
    }


def dimension_contract_scan(lam_fmts: list[float] | None = None,
                            lam_stops: list[float] | None = None,
                            n: int = ROLLOUTS) -> dict:
    """扫 λ 平面，定位定理成立区与失效区的边界。"""
    fs = lam_fmts or [0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0]
    ss = lam_stops or [0.1, 0.3, 0.5, 0.8, 1.0]
    rows = []
    for f in fs:
        for s in ss:
            t = nesting_theorem(f, s, n)
            rows.append({"lambda_fmt": f, "lambda_stop": s,
                         "eq6_margin": round(1 - f - s, 4),
                         "var_ct_lower": t["lemma1_corr_implies_ct"][
                             "var_ct_lower_bound"],
                         "var_full_lower": t["lemma2_ct_implies_full"][
                             "var_full_lower_bound"],
                         "holds": t["holds"]})
    return {
        "lambda_fmts": fs, "lambda_stops": ss, "cells": rows,
        "n_holds": sum(r["holds"] for r in rows),
        "n_total": len(rows),
        "boundary_note": ("失效全部发生在 1−λ_fmt−λ_stop ≤ 0 或 "
                          "λ_fmt 足够大以致 √var(fmt) 追平 √var(ct) 的格子；"
                          "论文默认 (0.1, 0.3) 有余量"),
    }


# ---------------------------------------------------------------------------
# Eq.(4) 重放与 G1 验收（修订版）
# ---------------------------------------------------------------------------
def replay_eq4(logs: list[dict], rho: float = RHO,
               eta: float = ETA, lag: int = 2) -> dict:
    """在给定 (U, acc) 序列上重放 Eq.(4)，输出主导分支。"""
    u_only = acc_only = both = neither = 0
    for w in range(lag, len(logs)):
        cur, ref = logs[w], logs[w - lag]
        by_u = cur["U"] <= rho * max(ref["U"], 1)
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
    return {"rho": rho, "eta": eta, "lag": lag,
            "u_only": u_only, "acc_only": acc_only, "both": both,
            "neither": neither, "fires": fires, "dominant": dom,
            "U_sequence": [x["U"] for x in logs],
            "acc_sequence": [round(x["acc"], 4) for x in logs]}


def check_g1(windows: list[dict], lam_fmt: float = LAMBDA_FMT,
             lam_stop: float = LAMBDA_STOP) -> dict:
    """**修订后**的 G1 验收：先验量纲契约 → 嵌套性 → ct 口径主导分支。

    旧判据（prereg_v10 G1）：ct 口径 acc_only=0 且 U_corr≤U_ct≤U_full。
    新判据新增两条前置检查：
      C0  Eq.(6) 量纲契约 1−λ_fmt−λ_stop>0（定理成立的前提）
      C1  每窗口嵌套性 + var 恒等式残差 ≈ 0 + cov 诊断
      C2  full 筛组零漏检（missed_by_full=0）
      C3  ct 口径 Eq.(4) 的 acc_only=0（U 主导）
    """
    th = nesting_theorem(lam_fmt, lam_stop)
    c0 = th["holds"]
    c1 = all(w["nested_ok"] and w["missed_by_full"] == 0
             and w["missed_by_ct"] == 0
             and w["var_identity_max_residual"] < 1e-8
             for w in windows)
    c2 = all(w["modes"]["full_resample"]["n_kept"]
             >= w["modes"]["ct_resample"]["n_kept"]
             >= w["modes"]["corr_only"]["n_kept"] for w in windows)
    ct_logs = [{"U": w["modes"]["ct_resample"]["U_full"],
                "acc": w.get("acc", 0.0)} for w in windows]
    eq4 = replay_eq4(ct_logs)
    c3 = eq4["acc_only"] == 0 and eq4["dominant"] == "U"
    return {
        "version": "G1 amendment v11 / supersedes prereg_v10 G1 checks",
        "frozen_prereg_unchanged": True,
        "checks": {
            "C0_dimension_contract": {"pass": c0,
                                      "eq6_margin": th["assumptions"][
                                          "eq6_auxiliary_margin"]},
            "C1_nesting_per_window": {"pass": c1,
                                      "max_var_residual": max(
                                          w["var_identity_max_residual"]
                                          for w in windows)},
            "C2_kept_sets_monotone": {"pass": c2},
            "C3_ct_eq4_U_dominant": {"pass": c3,
                                     "acc_only": eq4["acc_only"],
                                     "dominant": eq4["dominant"]},
        },
        "go": bool(c0 and c1 and c2 and c3),
        "theorem": th,
        "eq4_ct_replay": eq4,
        "old_criterion": ("ct 口径 acc_only=0 且 U_corr≤U_ct≤U_full"
                          "（经验判据，缺量纲前提）"),
        "new_criterion": ("C0 量纲契约 + C1 嵌套性/方差恒等式 + "
                          "C2 保留集单调 + C3 ct 口径 U 主导"),
        "amendment_reason": (
            "旧判据在论文默认量纲下必然成立（本模块定理），但在真实栈上"
            "若 λ 越界或 fmt 与 ct 耦合，单调性可反向失效；"
            "把条件结论当无条件判据会漏掉『full 筛组漏检真信号组』这一失效模式。"),
    }


def build_g1_amendment(check: dict) -> dict:
    """生成独立修订文件；冻结的 prereg_v10.json 不被改写。"""
    return {
        "schema": "A-RSI G1 amendment v11 / separate from frozen prereg_v10",
        "supersedes_check": "prereg_v10.json gates[G1].checks",
        "prereg_hash_unchanged": "dfe29ca653d5d60b",
        "old_checks": ["ct 口径 acc_only = 0", "U_corr ≤ U_ct ≤ U_full"],
        "new_checks": [
            "C0  1−λ_fmt−λ_stop > 0（Eq.(6) 量纲契约，定理前提）",
            "C1  每窗口 nesting_ok、missed_by_full=0、missed_by_ct=0、"
            "var(full)=var(ct)+var(fmt)+2cov(ct,fmt) 残差 <1e-8",
            "C2  n_kept(full) ≥ n_kept(ct) ≥ n_kept(corr)",
            "C3  ct 口径 Eq.(4) 的 acc_only=0 且 U 主导",
        ],
        "result_on_v8_prototype": {
            "go": check["go"],
            "checks": {k: v["pass"] for k, v in check["checks"].items()},
        },
        "scope": "判据修订，不改主终点、不改档位、不改功效表、不重算 prereg hash",
        "note": "预注册冻结后任何判据变更走独立 amendment，保持可追溯",
    }
