"""A-RSI 原型 v4 · 三个一手口径进模型

承接 v3 的两个可证伪预测，并把第五轮新拿到的一手证据建进系统：

  P1 把 a_w 改成「动态重采样后」口径，重跑 ρ×η 相图，检验 U 分支是否
     回到主导（论文 §6.3：The accuracy condition never fires alone）。
  P2 用 token 预算（训练 4096 / 评测 8192）驱动截断，替代 v3 的解析
     trunc_p，检验池半衰期能否回到论文 §23 的三窗口。

一手依据（见 config_lock.PAPER）：
  §3.2  训练：8 rollouts、temp 1.0、top-p 1.0、**4,096-token response limit**
  §26   评测：每题单采样、temp 0.6、top-p 0.95、**primary limit 8192**
  §3.3  ε = 1e-9（Eq.3 的数值容差）
  §2    DAPO 式动态重采样：剔除组内奖励全同的 prompt
  §27.3 每窗口 H=100 updates，每批次 8 提示组 / 2 optimizer steps
  §28   Training Health Gate：每窗口至少 97/100 正常梯度步，
        失败重试一次、二次失败停跑（No-Refresh 在窗口 7 因 94/100 + 35
        zero-signal warnings 触发）
  §31   Each policy arm was trained once；小分差无显著性检验

v1/v2/v3 的任何文件与结果都未被改动。
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass

from config_lock import PAPER, ExperimentConfig, noise_verdict
from controller import group_has_signal
from coupling import (CouplingConfig, CouplingProfile, _variance,
                      effective_cognitive_p, profile_for, sharpen_p)
from simulate import Learner, _effective_exposure, _learnability
from task_gen import FAMILIES, Task

LEARN_COEF_V4 = 0.012
EPSILON = PAPER["epsilon"].value          # 1e-9，一手确认
TRAIN_BUDGET = PAPER["train_response_limit"].value   # 4096
EVAL_BUDGET = PAPER["eval_response_limit"].value    # 8192


def _h(task_id: str, salt: str) -> int:
    return int(hashlib.sha256(f"{task_id}:{salt}".encode("utf-8")).hexdigest()[:12], 16)


@dataclass(frozen=True)
class BudgetProfile:
    """一道题「写完需要多少 token」，以及是不是严格判官的假难度题。"""
    required_tokens: int
    format_trap: bool

    @property
    def structurally_long(self) -> bool:
        """训练预算下写不完、但评测预算下写得完 —— §7.1 的核心群体。"""
        return TRAIN_BUDGET < self.required_tokens <= EVAL_BUDGET

    @property
    def always_truncated(self) -> bool:
        """两个预算下都写不完，永久零信号。"""
        return self.required_tokens > EVAL_BUDGET


@dataclass
class V4Config:
    # 论文口径
    train_budget: int = TRAIN_BUDGET
    eval_budget: int = EVAL_BUDGET
    rollouts: int = 8
    epsilon: float = EPSILON
    lambda_fmt: float = 0.1
    lambda_stop: float = 0.3
    # 生成器结构（§20 一手比例）
    geom_long_frac: float = 0.39
    other_long_frac: float = 0.12
    format_trap_frac: float = 0.026
    always_long_frac: float = 0.02
    # 原型可扫描设定
    completion_gain: float = 0.0   # 随 skill 上升而缩短 CoT 的强度
    # 池饱和机制：暴露过的普通题 p→ceiling，组内奖励全同 → U_w 衰减。
    # 论文 §23「400 题池半衰期三窗口」的原型对应量（P2 关键变量）。
    collapse_rate: float = 0.0
    length_confound_bonus: float = 0.45
    ordinary_polarization: float = 1.0
    # 动态重采样（P1）
    dynamic_resampling: bool = False
    # 学习通路
    m3_signal_path: bool = True
    # §28 健康门
    health_gate: bool = False
    health_min_normal_frac: float = 0.97
    health_zero_signal_warn: bool = True

    @property
    def A(self) -> float:
        return 1.0 + self.lambda_fmt + self.lambda_stop

    @property
    def B(self) -> float:
        return self.lambda_fmt + self.lambda_stop


def budget_profile_for(task: Task, cfg: V4Config) -> BudgetProfile:
    """由 task_id 确定性派生；跨臂 / 跨种子完全一致。"""
    u = (_h(task.task_id, "required") % 10_000) / 10_000
    frac = (cfg.geom_long_frac if task.family == "geometry"
            else cfg.other_long_frac)
    if u < cfg.always_long_frac:
        required = 8600 + int(u * 10_000) % 900          # > 8192，永久截断
    elif u < frac:
        required = TRAIN_BUDGET + 80 + int((u - cfg.always_long_frac) * 10_000) % 3500
        required = min(required, EVAL_BUDGET - 50)
    else:
        required = 600 + int((u - frac) * 10_000) % 3300   # < 4096，普通题
    trap = (_h(task.task_id, "trap") % 10_000) / 10_000 < cfg.format_trap_frac
    return BudgetProfile(int(required), bool(trap))


def effective_required(profile: BudgetProfile, skill: float,
                       cfg: V4Config) -> float:
    """随训练推进学会写得更短。§7.1「一部分增益是学会在预算内完成」。

    completion_gain=0 时完全退化为 v3 式固定结构（信号不衰减）；
    增大它会让结构性长题逐步降到 4096 以下，从「有终止项方差」变成
    「普通题」，随后暴露坍缩 → 池饱和。这是 P2 的核心可扫描变量。
    """
    progress = min(1.0, max(0.0, skill) / 0.55)
    return profile.required_tokens * (1.0 - cfg.completion_gain * progress)


def apparent_pass_rate_v4(task: Task, profile: BudgetProfile,
                          cfg: V4Config, seed: int,
                          skill: float = 0.32) -> float:
    """选题器看到的量：训练预算下、严格判官、少量探测 rollout 的通过率。"""
    if profile.format_trap:
        return 0.0
    p = min(0.97, 1.0 / (1.0 + math.exp(-7.0 * (skill - task.difficulty)))
            + (cfg.length_confound_bonus if profile.structurally_long else 0.0))
    req = effective_required(profile, skill, cfg)
    if req > cfg.train_budget:
        return 0.0
    trng = random.Random(f"{seed}:{task.task_id}:probe4")
    hits = sum(1 for _ in range(4) if trng.random() < p)
    return hits / 4


@dataclass
class PromptRecord:
    task_id: str
    family: str
    full_rewards: list[float]
    correctness_rewards: list[float]
    n_correct: int
    n_responses: int
    n_truncated: int
    variance: float


def rollout_group_v4(task: Task, profile: BudgetProfile, p_cog: float,
                     cfg: V4Config, trng: random.Random) -> PromptRecord:
    """8 条 rollout；截断由 token 预算决定，不再用解析概率。"""
    req = effective_required(profile, 0.0, cfg)  # 本窗口内固定
    truncated = req > cfg.train_budget
    full_r: list[float] = []
    corr_r: list[float] = []
    nc = ntrunc = 0
    for _ in range(cfg.rollouts):
        if truncated:
            full_r.append(0.0)
            corr_r.append(0.0)
            ntrunc += 1
            continue
        c_cog = trng.random() < p_cog
        c_strict = c_cog and (not profile.format_trap)
        full_r.append(cfg.A if c_strict else cfg.B)
        corr_r.append(1.0 if c_strict else 0.0)
        nc += int(c_strict)
    return PromptRecord(task.task_id, task.family, full_r, corr_r,
                        nc, cfg.rollouts, ntrunc, _variance(full_r))


def dynamic_resample(records: list[PromptRecord],
                     epsilon: float = EPSILON) -> list[PromptRecord]:
    """DAPO 式动态重采样：剔除组内奖励全同（零方差）的 prompt。

    论文 Eq.3 的 G_w 是「logged after dynamic resampling」，因此
    U_w 与 a_w 都只在保留组上统计。这是 P1 的唯一改动点。
    """
    return [r for r in records if (max(r.full_rewards) - min(r.full_rewards)) > epsilon]


def summarize_log(records: list[PromptRecord],
                  epsilon: float = EPSILON) -> dict:
    """把一组 prompt 记录压成控制器需要的窗口日志字段。"""
    if not records:
        return {"U": 0, "U_correctness": 0, "acc": 0.0,
                "trunc_rate": 0.0, "signal_frac": 0.0,
                "mean_variance": 0.0, "n_prompts": 0}
    U = sum(1 for r in records
            if (max(r.full_rewards) - min(r.full_rewards)) > epsilon)
    U_c = sum(1 for r in records
              if (max(r.correctness_rewards) - min(r.correctness_rewards)) > epsilon)
    n_resp = sum(r.n_responses for r in records)
    return {
        "U": U,
        "U_correctness": U_c,
        "acc": sum(r.n_correct for r in records) / max(n_resp, 1),
        "trunc_rate": sum(r.n_truncated for r in records) / max(n_resp, 1),
        "signal_frac": U / len(records),
        "mean_variance": sum(r.variance for r in records) / len(records),
        "n_prompts": len(records),
    }


# ---------------------------------------------------------------------------
# §28 Training Health Gate
# ---------------------------------------------------------------------------
class HealthGate:
    """§28 原文：每窗口至少 97/100 **优化器步**有正常梯度；
    失败窗口重试一次、二次失败停跑。No-Refresh 窗口 7 为 94/100 正常步、
    35 条 zero-signal warnings。

    §27.3 给出换算关系：一个生成批次 = 8 个提示组，服务 2 个优化器步，
    每窗口 100 updates = 50 个批次。因此「正常梯度步」必须在 **batch 级**
    统计：一个批次只要还有至少一个有信号的组就能产生正常梯度；整个批次
    都零信号才让对应的 2 个优化器步异常。直接拿 prompt 比例当 97/100 会
    把结构性的约 50% 零信号题误判为训练崩溃（v4 初版即犯了这个错）。
    """

    PROMPT_GROUPS_PER_BATCH = 8
    OPTIMIZER_STEPS_PER_BATCH = 2
    BATCHES_PER_WINDOW = 50
    TOTAL_STEPS = 100

    def __init__(self, cfg: V4Config):
        self.cfg = cfg
        self.retried = False
        self.halted_at: int | None = None
        self.log: list[dict] = []

    def check(self, window: int, records: list[PromptRecord]) -> dict:
        signals = [(max(r.full_rewards) - min(r.full_rewards)) > self.cfg.epsilon
                   for r in records]
        zero_signal_warnings = sum(1 for s in signals if not s)
        empty_batches = 0
        for i in range(0, len(signals), self.PROMPT_GROUPS_PER_BATCH):
            chunk = signals[i:i + self.PROMPT_GROUPS_PER_BATCH]
            if chunk and not any(chunk):
                empty_batches += 1
        normal_steps = (self.TOTAL_STEPS
                        - self.OPTIMIZER_STEPS_PER_BATCH * empty_batches)
        frac = normal_steps / self.TOTAL_STEPS
        ok = frac >= self.cfg.health_min_normal_frac
        entry = {"window": window, "n_prompts": len(records),
                 "empty_batches": empty_batches,
                 "normal_optimizer_steps": normal_steps,
                 "normal_frac": round(frac, 4),
                 "zero_signal_warnings": zero_signal_warnings,
                 "passed": ok, "retried": False, "halted": False}
        if not ok and not self.retried:
            self.retried = True
            entry["retried"] = True
        elif not ok and self.retried:
            self.halted_at = window
            entry["halted"] = True
        self.log.append(entry)
        return entry

    @property
    def halted(self) -> bool:
        return self.halted_at is not None


def train_window_v4(learner: Learner, pool: list[Task], cfg: V4Config,
                    seed: int, window: int,
                    profiles: dict[str, BudgetProfile]) -> dict:
    """一个窗口。返回 full 与 resampled **双流**日志，供 P1 直接比较。"""
    records: list[PromptRecord] = []
    fam_signal = {f: [] for f in FAMILIES}
    fam_info = {f: [] for f in FAMILIES}

    for t in pool:
        prof = profiles[t.task_id]
        trng = random.Random(f"{seed}:{t.task_id}:{window}")
        p_raw = learner.p_correct(t)
        # §20：结构性长题认知上其实会做，只是写不完
        v3prof = CouplingProfile(0.0, prof.format_trap,
                                 prof.structurally_long or prof.always_truncated)
        p = min(0.97, p_raw
                + (cfg.length_confound_bonus if v3prof.high_trunc else 0.0))
        if cfg.ordinary_polarization != 1.0 and not v3prof.high_trunc:
            p = min(0.98, max(0.02, 0.5 + (p - 0.5) * cfg.ordinary_polarization))
        e = learner.exposure.get(t.task_id, 0)
        # 暴露坍缩：普通题被反复刷后趋于全对，组内奖励方差消失
        if cfg.collapse_rate > 0 and not v3prof.high_trunc:
            p = min(0.997, p + cfg.collapse_rate * e)
        rec = rollout_group_v4(t, prof, p, cfg, trng)
        records.append(rec)
        info = (4 * p * (1 - p) * _learnability(p) * p
                * _effective_exposure(e))
        fam_signal[t.family].append(rec.variance)
        fam_info[t.family].append(info)

    # completion_gain：让结构性长题随 skill 缩短（只影响下个窗口的截断判定）
    if cfg.completion_gain > 0:
        mean_skill = sum(learner.skill.values()) / len(learner.skill)
        for t in pool:
            profiles[t.task_id] = BudgetProfile(
                int(effective_required(profiles[t.task_id], mean_skill, cfg)),
                profiles[t.task_id].format_trap)

    for f in FAMILIES:
        if not fam_signal[f]:
            continue
        drive = (sum(fam_signal[f]) if cfg.m3_signal_path
                 else sum(fam_info[f])) / len(fam_signal[f])
        learner.skill[f] += LEARN_COEF_V4 * drive
    for t in pool:
        learner.exposure[t.task_id] = learner.exposure.get(t.task_id, 0) + 1

    full = summarize_log(records, cfg.epsilon)
    resampled = summarize_log(dynamic_resample(records, cfg.epsilon), cfg.epsilon)
    return {
        "full": full, "resampled": resampled, "records": records,
        "n_kept": resampled["n_prompts"],
        "n_dropped": full["n_prompts"] - resampled["n_prompts"],
    }
