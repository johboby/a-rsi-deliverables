"""A-RSI 轻量原型 · 刷新控制器与规范属性验证

对应论文 Eq.4 / Appendix 17：
    delta_w = 1  iff  n_w >= n_min 且
                      [ U_w <= rho * U_{w-lag}  或  a_w - a_{w-lag} >= eta ]
默认 n_min=3, lag=2, rho=0.85, eta=0.10，全部只读训练日志。

奖励参数化：r = correctness + 0.1*format + 0.3*terminated。
论文写作 r = correctness + 0.1*format - 0.3*(未正常收尾)，两者相差常数 0.3，
组内优势 / 极差完全不变，因此 U_w 不受参数化影响。
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from task_gen import FAMILIES, POOL_SIZE, QUOTAS, Task

RHO = 0.85
ETA = 0.10
N_MIN = 3
LAG = 2
LAMBDA_FMT = 0.1
LAMBDA_STOP = 0.3


@dataclass
class WindowLog:
    window: int
    pool_id: int
    U: int                 # 有非零组内优势的不同提示数（完整奖励）
    acc: float             # 日志答案正确率
    trunc_rate: float
    macro: float
    fresh_tasks: int
    U_correctness: int = 0  # 纯正确性奖励下的 U，用于对照仪表盘


def response_reward(correct: bool, well_formed: bool, terminated: bool) -> float:
    return ((1.0 if correct else 0.0)
            + LAMBDA_FMT * (1.0 if well_formed else 0.0)
            + LAMBDA_STOP * (1.0 if terminated else 0.0))


def group_has_signal(rewards: list[float], eps: float = 1e-9) -> bool:
    """GRPO 组内优势非零 <=> 组内奖励不全相同。"""
    return (max(rewards) - min(rewards)) > eps


class RefreshController:
    """Eq.4 刷新闸门。

    signal="full"（默认）用完整奖励下的 U_w；signal="correctness" 用纯正确性
    奖励下的 U_w。use_acc=False 关闭准确率触发项，用于把 U 条件单独剥离。
    """

    def __init__(self, n_min: int = N_MIN, lag: int = LAG,
                 rho: float = RHO, eta: float = ETA,
                 signal: str = "full", use_acc: bool = True,
                 use_u: bool = True):
        if signal not in ("full", "correctness"):
            raise ValueError(f"unknown signal: {signal}")
        self.n_min, self.lag, self.rho, self.eta = n_min, lag, rho, eta
        self.signal, self.use_acc, self.use_u = signal, use_acc, use_u
        self.by_pool: dict[int, list[WindowLog]] = {}
        self.decisions: list[dict] = []

    def observe(self, log: WindowLog) -> None:
        if self.signal == "correctness":
            # 只替换控制器看到的信号，原始日志仍完整保留在 simulate 的 rows 里
            log = replace(log, U=log.U_correctness)
        self.by_pool.setdefault(log.pool_id, []).append(log)

    def should_refresh(self, pool_id: int) -> tuple[bool, dict]:
        hist = self.by_pool.get(pool_id, [])
        n_w = len(hist)
        info: dict = {"pool_id": pool_id, "n_w": n_w, "fired": False,
                      "reason": "warmup", "ratio_U": None, "d_acc": None,
                      "signal": self.signal, "use_acc": self.use_acc,
                      "use_u": self.use_u}
        if n_w < max(self.n_min, self.lag + 1):
            return False, info
        cur, ref = hist[-1], hist[-1 - self.lag]
        ratio = cur.U / max(ref.U, 1)
        d_acc = cur.acc - ref.acc
        by_u = self.use_u and (cur.U <= self.rho * ref.U)
        by_acc = self.use_acc and (d_acc >= self.eta)
        fired = by_u or by_acc
        info.update(fired=fired, ratio_U=round(ratio, 4), d_acc=round(d_acc, 4),
                    reason=("U_drop" if by_u else "") + ("+acc_rise" if by_acc else "")
                    or "keep",
                    U_cur=cur.U, U_ref=ref.U, window=cur.window)
        return fired, info

    def record(self, info: dict) -> None:
        self.decisions.append(info)


# ---------------------------------------------------------------------------
# 轻量规范验证（本地穷举替代 SMT；不等同于论文的 321,605 例 SMT 验证）
# ---------------------------------------------------------------------------
def verify_properties(pools: list[list[Task]],
                      controller: RefreshController | None = None) -> dict:
    report: dict = {}

    # 属性 1：correctness-ranking protection
    # 最差正确回答与最好错误回答的总奖励差 >= 0.6，辅助奖励不能反转正确性排名。
    correct = [response_reward(True, f, t) for f in (False, True) for t in (False, True)]
    wrong = [response_reward(False, f, t) for f in (False, True) for t in (False, True)]
    gap = min(correct) - max(wrong)
    report["correctness_ranking_protection"] = {
        "pass": gap >= 0.6 - 1e-9, "min_gap": round(gap, 4),
        "cases": len(correct) * len(wrong),
    }

    # 属性 2：within-pool lag indexing —— 观察期内不越界、不误触发
    c = RefreshController()
    synth_results = []
    for n in range(0, 21):
        c.by_pool[99] = [WindowLog(w, 99, 100, 0.5, 0.1, 58.0, 0) for w in range(n)]
        try:
            fired, _ = c.should_refresh(99)
            synth_results.append((n, fired, n >= N_MIN))
        except Exception as exc:  # pragma: no cover
            synth_results.append((n, f"error:{exc}", False))
    report["within_pool_lag_indexing"] = {
        "pass": all(isinstance(x[1], bool) for x in synth_results)
                and all((not x[1]) for x in synth_results if x[0] < N_MIN),
        "cases": len(synth_results),
    }

    # 属性 3：bounded one-step difficulty updates —— 换池只换内容，不改容量/配额
    quotas_ok, diff_ok = True, True
    for pool in pools:
        if len(pool) != POOL_SIZE:
            quotas_ok = False
        counts = {f: sum(1 for t in pool if t.family == f) for f in FAMILIES}
        if counts != QUOTAS:
            quotas_ok = False
        if any(not (0.0 <= t.difficulty <= 1.0) for t in pool):
            diff_ok = False
    report["bounded_one_step_difficulty_updates"] = {
        "pass": quotas_ok and diff_ok, "pool_size": POOL_SIZE,
        "quotas": QUOTAS, "cases": sum(len(p) for p in pools),
    }

    # 属性 4：freshness across successive admitted pools
    overlaps = []
    for a, b in zip(pools, pools[1:]):
        overlaps.append(len({t.task_id for t in a} & {t.task_id for t in b}))
    report["freshness_across_pools"] = {
        "pass": all(o == 0 for o in overlaps), "pairwise_overlaps": overlaps,
        "cases": len(overlaps),
    }

    # 阈值/初始化网格穷举：确认触发面在参数扰动下单调、无异常
    rho_grid = [0.50 + 0.01 * i for i in range(50)]
    eta_grid = [0.00 + 0.01 * i for i in range(21)]
    U_grid = list(range(20, 401, 23))
    dacc_grid = [-0.05 + 0.01 * i for i in range(31)]
    cases = 0
    monotone_ok = True
    for rho in rho_grid:
        for eta in eta_grid:
            for U_ref in U_grid:
                U_cur = int(0.80 * U_ref)
                for dacc in dacc_grid:
                    cases += 1
                    fire = (U_cur <= rho * U_ref) or (dacc >= eta)
                    # rho/eta 放宽不应让已触发变成不触发
                    fire2 = (U_cur <= min(1.0, rho + 0.01) * U_ref) or (dacc >= max(0.0, eta - 0.01))
                    if fire and not fire2:
                        monotone_ok = False
    report["threshold_grid_scan"] = {
        "pass": monotone_ok, "cases": cases,
        "note": "本地穷举替代 SMT；论文为 321,605 例 Z3 规范验证，两者口径不同",
    }
    report["all_pass"] = all(v.get("pass", False) for v in report.values() if isinstance(v, dict))
    return report
