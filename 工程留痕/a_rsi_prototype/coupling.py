"""A-RSI 原型 v3 · 论文 §20 系统级纠缠的可证伪模型

承接上一轮 `verify_section20.py` 的**负结果**：只给选题器加观测噪声，
rollout 选题器优势不降反升（+0.378 → +0.490）。论文 §20 给的解释是，
「随机赢」不是选题算法的性质，而是三处耦合共同产生的系统级性质：

  M1 长度耦合：高认知难度题以论文比例触发截断；截断写进 termination 奖励
              且严格判官判 0。这些题表观上「很难」，但组内奖励方差最大，
              正是 §20 说的 "the termination term gives its strongest signal"。
  M2 判官耦合：约 2.6% 的题被严格判官系统性判 0（宽松判官判对）——
              「假难度、零信号」，对应 §20 的 317 / 12,000 与 311 道多选几何。
  M3 信号主通路：学习增益 ∝ 组内奖励方差，而不是 v2 里偏爱认知难度中段的
              info 函数。v2 的 info 让「干净难度中段」收益最高，这正是
              rollout 选题器在 v2 赢随机、在论文里输随机的分水岭。

本模块不改动 v1/v2 任何主流程；`main_v3.py` 单独运行。

关键口径（与论文 §20 对齐，属原型设定而非论文实测）：
  - 几何族 39% 的题是高截断题（论文：39% of geometry answers truncated at 4096）
  - 全体约 2.6% 的题是格式陷阱题（论文：317 / 12,000）
  - 随机池训练回答截断率约 21.9%、选题池约 17%（论文 §20）
  - 学习只走「信号 → 技能」一条通路；格式/完成率红利默认冻结，避免与 v2 混淆
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field

from controller import group_has_signal, response_reward
from simulate import Learner, _effective_exposure, _learnability
from task_gen import FAMILIES, QUOTAS, Task

LEARN_COEF_V3 = 0.012         # 与 v2 的 LEARN_COEF 同量级，保证增益落在 2–4 分
PROBE_SKILL = 0.32            # 静态探测能力，用于给选题器算「表观通过率」


@dataclass
class CouplingConfig:
    """三个开关让 §20 的每一条机制都可单独证伪。"""
    m1_length: bool = True
    m2_grader: bool = True
    m3_signal_path: bool = True
    allow_format_gain: bool = False   # 是否允许 v2 式「学会收尾」的完成率红利
    geom_high_trunc_frac: float = 0.39
    other_high_trunc_frac: float = 0.12
    format_trap_frac: float = 0.026
    high_trunc_p: tuple[float, float] = (0.60, 0.78)
    low_trunc_p: tuple[float, float] = (0.01, 0.06)
    # §20 原句 "much of what looks hard ... is the model running out of length"：
    # 看着难的题，认知上其实会做。给高截断题一个认知能力加成，使
    # 「表观难度」与「真实学习信号」反相关（本轮建模的关键一步）。
    length_confound_bonus: float = 0.45
    # §20 "the number of tasks with training signal per window is 209, 180,
    # 189, 183"：400 题里只有约一半有信号，其余组内奖励全同（全对/全错）。
    # 把普通题的正确率向两端极化，只有截断题靠终止项保留组内方差。
    ordinary_polarization: float = 1.0
    # §20 "the termination term gives its strongest signal"：把终止项权重
    # 做成可扫描变量。论文原值为 0.3；扫到更大值时，截断题的组内方差
    # 会压过普通题，随机池（保留截断题）才开始跑赢选题池。
    stop_weight: float = 0.3
    # §20 "In the first 6,000 probed candidates..."：选题器看到的是模型
    # 实际探测出的通过率，不是解析真值。探测组越小，噪声越大，
    # 「精准挑中段」的能力越弱。
    probe_rollouts: int = 4
    rollouts: int = 8


@dataclass(frozen=True)
class CouplingProfile:
    trunc_p: float
    format_trap: bool
    high_trunc: bool


def _h(task_id: str, salt: str) -> int:
    return int(hashlib.sha256(f"{task_id}:{salt}".encode("utf-8")).hexdigest()[:12], 16)


def profile_for(task: Task, cfg: CouplingConfig) -> CouplingProfile:
    """由 task_id 确定性派生，跨臂/跨种子完全一致（共同随机数的前提）。"""
    frac = (cfg.geom_high_trunc_frac if task.family == "geometry"
            else cfg.other_high_trunc_frac)
    high = cfg.m1_length and ((_h(task.task_id, "trunc") % 10_000) / 10_000 < frac)
    if high:
        a, b = cfg.high_trunc_p
        u = (_h(task.task_id, "trunc_p") % 10_000) / 10_000
        trunc_p = a + (b - a) * u
    else:
        a, b = cfg.low_trunc_p
        u = (_h(task.task_id, "trunc_p") % 10_000) / 10_000
        trunc_p = a + (b - a) * u
    trap = cfg.m2_grader and ((_h(task.task_id, "trap") % 10_000) / 10_000
                              < cfg.format_trap_frac)
    return CouplingProfile(round(trunc_p, 4), bool(trap), bool(high))


def cognitive_p(task: Task, skill: float = PROBE_SKILL) -> float:
    """静态探测：模型在「认知难度」上的答对率，与截断/判官无关。"""
    return 1.0 / (1.0 + math.exp(-7.0 * (skill - task.difficulty)))


def sharpen_p(p: float, profile: CouplingProfile, cfg: CouplingConfig) -> float:
    """统一的「表观 vs 真实」变换，学习侧与选题侧共用，避免两边口径不一致。"""
    if profile.high_trunc:
        return min(0.97, p + cfg.length_confound_bonus)
    if cfg.ordinary_polarization != 1.0:
        return min(0.98, max(0.02,
                             0.5 + (p - 0.5) * cfg.ordinary_polarization))
    return p


def effective_cognitive_p(task: Task, profile: CouplingProfile,
                          cfg: CouplingConfig,
                          skill: float = PROBE_SKILL) -> float:
    """模型在这道题上「本来会不会做」。

    高截断题对应 §20 的「看着难其实是写不完」：认知能力加成，
    但被截断后严格判官仍判 0，于是表观很难、真实信号却很强。
    """
    return sharpen_p(cognitive_p(task, skill), profile, cfg)


def apparent_pass_rate(task: Task, profile: CouplingProfile,
                       cfg: CouplingConfig) -> float:
    """选题器实际看到的量：严格判官下的答对率。

    截断 → 判 0；格式陷阱 → 即使认知答对也判 0。因此表观难度被 M1/M2
    系统性抬高，且抬高量与真实学习信号**反相关**——这是 §20 的核心。
    """
    if profile.format_trap:
        return 0.0
    return (1.0 - profile.trunc_p) * effective_cognitive_p(task, profile, cfg)


def decontaminated_pass_rate(task: Task, profile: CouplingProfile,
                             cfg: CouplingConfig) -> float:
    """去污推论：回归掉截断与严格判官误判后的**真实会做率**。

    这是「完美去污」的选题器输入：它知道高截断题其实认知上容易，
    于是按真实难度挑题。§11.6 预测——这样选题会重新跑赢随机。
    """
    return effective_cognitive_p(task, profile, cfg)


def probe_pass_rate(task: Task, profile: CouplingProfile,
                    cfg: CouplingConfig, seed: int) -> float:
    """选题器实际看到的量：用少量探测 rollout 估出的严格判官通过率。

    与 `apparent_pass_rate`（解析期望）的区别是带采样噪声。论文 §20 的
    「first 6,000 probed candidates / 12,000 candidates」正是这种探测。
    RNG 由 (seed, task_id) 派生，跨臂一致，保证共同随机数。
    """
    trng = random.Random(f"{seed}:{task.task_id}:probe")
    p = effective_cognitive_p(task, profile, cfg)
    hits = 0
    for _ in range(cfg.probe_rollouts):
        truncated = trng.random() < profile.trunc_p
        c_cog = trng.random() < p
        hits += int((not truncated) and c_cog and (not profile.format_trap))
    return hits / cfg.probe_rollouts


def expected_signal_variance(task: Task, profile: CouplingProfile,
                             cfg: CouplingConfig) -> float:
    """解析预期组内奖励方差，用作 oracle 选题器的输入。

    三种 reward 取值：截断→0；未截断答对→1.4；未截断答错→0.4；
    格式陷阱题未截断恒为 0.4。这是「完美知道真实学习价值」的上限。
    """
    q, p = profile.trunc_p, effective_cognitive_p(task, profile, cfg)
    A = 1.1 + cfg.stop_weight
    B = 0.1 + cfg.stop_weight
    if profile.format_trap:
        mu = (1 - q) * B
        return q * mu ** 2 + (1 - q) * (B - mu) ** 2
    mu = (1 - q) * (B + p)
    return (q * mu ** 2
            + (1 - q) * p * (A - mu) ** 2
            + (1 - q) * (1 - p) * (B - mu) ** 2)


def rollout_group(task: Task, profile: CouplingProfile, p_cog: float,
                  cfg: CouplingConfig, trng: random.Random
                  ) -> tuple[list[float], list[float], int, int, int]:
    """一条 prompt 的 8 条 rollout。

    返回 (完整奖励组, 纯正确性组, 正确数, 总数, 截断数)。
    严格判官：截断 → c=0；format_trap → c=0（但 terminated/format 仍为 1）。
    """
    full_r: list[float] = []
    corr_r: list[float] = []
    nc = nt = ntrunc = 0
    A = 1.0 + 0.1 + cfg.stop_weight   # 未截断、答对
    B = 0.1 + cfg.stop_weight          # 未截断、答错（或严格判官误判）
    for _ in range(cfg.rollouts):
        truncated = trng.random() < profile.trunc_p
        c_cog = trng.random() < p_cog
        c_strict = (not truncated) and c_cog and (not profile.format_trap)
        # 正确提交相对错误提交的最小裕量恒为 1.0，与 stop_weight 无关
        full_r.append((A if c_strict and not truncated else
                       B if not truncated else 0.0))
        corr_r.append(1.0 if c_strict else 0.0)
        nc += int(c_strict)
        nt += 1
        ntrunc += int(truncated)
    return full_r, corr_r, nc, nt, ntrunc


def _variance(xs: list[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = sum(xs) / len(xs)
    return sum((x - m) ** 2 for x in xs) / len(xs)


def train_window_coupled(learner: Learner, pool: list[Task], cfg: CouplingConfig,
                         seed: int, window: int,
                         profiles: dict[str, CouplingProfile]) -> dict:
    """一个窗口：共同随机数 + 方差驱动的技能增长。

    与 v2 的唯一结构差异：学习增益不再走 `4p(1-p)*learnability(p)*p`，
    而是走「组内奖励方差」或 v2 的 info（由 M3 开关控制）。
    """
    U_full = U_corr = correct_total = total = trunc_total = 0
    fam_signal: dict[str, list[float]] = {f: [] for f in FAMILIES}
    fam_info: dict[str, list[float]] = {f: [] for f in FAMILIES}
    for t in pool:
        prof = profiles[t.task_id]
        trng = random.Random(f"{seed}:{t.task_id}:{window}")
        # 学习者自身的暴露坍缩仍生效（池饱和机制），再套用同一变换
        p = sharpen_p(learner.p_correct(t), prof, cfg)
        full_r, corr_r, nc, nt, ntrunc = rollout_group(t, prof, p, cfg, trng)
        U_full += int(group_has_signal(full_r))
        U_corr += int(group_has_signal(corr_r))
        correct_total += nc
        total += nt
        trunc_total += ntrunc
        var = _variance(full_r)
        e = learner.exposure.get(t.task_id, 0)
        info = (4 * p * (1 - p) * _learnability(p) * p
                * _effective_exposure(e))
        fam_signal[t.family].append(var)
        fam_info[t.family].append(info)

    for f in FAMILIES:
        if not fam_signal[f]:
            continue
        if cfg.m3_signal_path:
            drive = sum(fam_signal[f]) / len(fam_signal[f])
        else:
            drive = sum(fam_info[f]) / len(fam_info[f])
        learner.skill[f] += LEARN_COEF_V3 * drive

    for t in pool:
        learner.exposure[t.task_id] = learner.exposure.get(t.task_id, 0) + 1
    if cfg.allow_format_gain:
        learner.steps += min(1.0, (U_full / len(pool)) / 0.50)

    return {
        "U": U_full, "U_correctness": U_corr,
        "acc": correct_total / total,
        "trunc_rate": trunc_total / total,
        "signal_frac": U_full / len(pool),
        "mean_variance": sum(sum(v) for v in fam_signal.values()) / len(pool),
        "mean_info": sum(sum(v) for v in fam_info.values()) / len(pool),
        "n_high_trunc": sum(1 for t in pool if profiles[t.task_id].high_trunc),
        "n_format_trap": sum(1 for t in pool if profiles[t.task_id].format_trap),
    }
