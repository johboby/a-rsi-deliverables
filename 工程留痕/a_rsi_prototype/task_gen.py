"""A-RSI 轻量原型 · 冻结程序化任务库

对应论文 Sec.3 / Appendix 16-17：「图像—问题—答案共享一份底层配置」。
- 生成器在训练前一次性写好并冻结，训练循环里不调用模型写题。
- 答案由 executor 从 config 计算；audit.py 另用独立实现从「可见量」重算，
  绝不调用本文件的 compute_answer。
- 本原型用 PIL 渲染真实图片，但 Task 只在被审计时惰性渲染，避免 3200 张图常驻内存。

注意：这是机制级原型，不是论文 16,000 题储备库的逐题复刻。
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass
from typing import Any

from PIL import Image, ImageDraw

FAMILIES = ("geometry", "chart", "table", "counting")
QUOTAS = {"geometry": 194, "chart": 131, "table": 54, "counting": 21}
POOL_SIZE = sum(QUOTAS.values())  # B = 400
INITIAL_POOL_SIZE = 500
RESERVE_SIZE = 16000
IMG_W, IMG_H = 200, 140


def config_digest(family: str, config: dict[str, Any]) -> str:
    items = sorted(config.items(), key=lambda kv: kv[0])
    return hashlib.sha256(repr((family, items)).encode("utf-8")).hexdigest()[:12]


@dataclass(frozen=True)
class Task:
    task_id: str
    family: str
    config: dict[str, Any]
    question: str
    answer: str
    visual_spec: dict[str, Any]
    seed: int
    render_crop: float = 1.0  # 仅供缺陷注入：模拟截断图像

    def render(self) -> Image.Image:
        """按 config / visual_spec 渲染多模态输入。"""
        img = Image.new("RGB", (IMG_W, IMG_H), "white")
        d = ImageDraw.Draw(img)
        if self.family == "geometry":
            cx, cy, rad = 100, 70, 60
            d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad),
                      outline=(0, 0, 0), width=2)
            cut = 360 - self.visual_spec["arc_degrees"]
            a1, a2 = math.radians(-90), math.radians(-90 + cut)
            for ang in (a1, a2):
                d.line(((cx, cy), (cx + rad * math.cos(ang), cy + rad * math.sin(ang))),
                       fill=(0, 0, 0), width=2)
            d.text((6, 4), self.visual_spec["label"], fill=(0, 0, 0))
        elif self.family == "chart":
            d.line((30, 130, 190, 130), fill=(0, 0, 0), width=1)
            for i, h in enumerate(self.visual_spec["pixel_heights"]):
                x0 = 50 + i * 70
                d.rectangle((x0, 130 - h, x0 + 40, 130),
                            fill=(70, 110, 180), outline=(0, 0, 0))
                d.text((x0 + 14, 132), self.visual_spec["labels"][i], fill=(0, 0, 0))
        elif self.family == "table":
            cells = self.visual_spec["cells"]
            cw, ch, x0, y0 = 40, 22, 10, 8
            for i, row in enumerate(cells):
                for j, v in enumerate(row):
                    x, y = x0 + j * cw, y0 + i * ch
                    d.rectangle((x, y, x + cw, y + ch), outline=(0, 0, 0))
                    d.text((x + 4, y + 5), str(v), fill=(0, 0, 0))
        elif self.family == "counting":
            for x, y in self.visual_spec["dot_centers"]:
                d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(20, 20, 20))
        else:
            raise ValueError(f"unknown family: {self.family}")
        if self.render_crop < 1.0:
            w, h = img.size
            img = img.crop((0, 0, max(1, int(w * self.render_crop)),
                            max(1, int(h * self.render_crop))))
        return img

    def image_hash(self) -> str:
        return hashlib.sha256(self.render().tobytes()).hexdigest()

    @property
    def difficulty(self) -> float:
        """确定性难度，仅用于仿真中的学习者状态与 Frontier 选题。"""
        h = int(config_digest(self.family, self.config)[:8], 16)
        return 0.15 + 0.75 * (h % 10007) / 10007


# ---------------------------------------------------------------------------
# 四个冻结模板：返回 (config, question, visual_spec)
# ---------------------------------------------------------------------------
def _make_geometry(rng: random.Random, wide: bool = False):
    r = round(rng.uniform(4.0, 14.0), 1) if wide else rng.choice([6, 7, 8, 9, 10, 12])
    a = rng.randint(5, 175) if wide else rng.choice([30, 40, 45, 60, 72, 90, 120])
    config = {"radius": r, "removed_angle": a}
    q = (f"A circle of radius {r} cm has a sector of {a} degrees removed. "
         "Find the perimeter of the remaining shape to two decimal places (cm).")
    spec = {"radius": r, "arc_degrees": 360 - a, "radii": 2 * r,
            "label": f"r={r}cm, cut={a}deg"}
    return config, q, spec


def _make_chart(rng: random.Random, wide: bool = False):
    hi = 80 if wide else 40
    v1, v2 = rng.randint(5, hi), rng.randint(5, hi)
    if v1 == v2:
        v2 = min(hi, v2 + 1)
    scale = max(1, 100 // max(v1, v2)) if wide else 3
    config = {"bar_values": [v1, v2], "scale": scale}
    q = ("In the bar chart, how much larger is the taller bar than the shorter one? "
         "Answer with an integer.")
    spec = {"pixel_heights": [v1 * scale, v2 * scale], "scale": scale,
            "labels": ["A", "B"]}
    return config, q, spec


def _make_table(rng: random.Random, wide: bool = False):
    rows = rng.randint(3, 6) if wide else rng.randint(3, 5)
    cols = rng.randint(3, 5) if wide else rng.randint(3, 4)
    hi = 999 if wide else 99
    cells = [[rng.randint(1, hi) for _ in range(cols)] for _ in range(rows)]
    col = rng.randrange(cols)
    config = {"cells": cells, "target_column": col}
    q = (f"In the table, what is the sum of all values in column {col + 1}? "
         "Answer with an integer.")
    spec = {"cells": [row[:] for row in cells], "target_column": col,
            "n_rows": rows, "n_cols": cols}
    return config, q, spec


def _make_counting(rng: random.Random, wide: bool = False):
    n = rng.randint(3, 12)
    layout = rng.randrange(10_000) if wide else 0
    centers = [(18 + (i % 6) * 30 + (layout % 5 if wide else 0),
                25 + (i // 6) * 55 + (layout % 7 if wide else 0))
               for i in range(n)]
    config = {"n_dots": n} if not wide else {"n_dots": n, "layout": layout}
    q = "How many filled circles are in the image? Answer with an integer."
    return config, q, {"dot_centers": centers}


_MAKERS = {"geometry": _make_geometry, "chart": _make_chart,
           "table": _make_table, "counting": _make_counting}


def compute_answer(family: str, config: dict[str, Any]) -> str:
    """唯一的答案执行器。训练侧标签由此产生。"""
    if family == "geometry":
        r, a = config["radius"], config["removed_angle"]
        return f"{2 * r + (360 - a) / 360.0 * 2 * math.pi * r:.2f}"
    if family == "chart":
        v1, v2 = config["bar_values"]
        return str(abs(v1 - v2))
    if family == "table":
        col = config["target_column"]
        return str(sum(row[col] for row in config["cells"]))
    if family == "counting":
        return str(config["n_dots"])
    raise ValueError(f"unknown family: {family}")


# ---------------------------------------------------------------------------
# 入库门禁：V_tau 契约检查 / F 新鲜度 / C 污染筛查 / H 诊断保留
# ---------------------------------------------------------------------------
def _contract_ok(t: Task) -> bool:
    c, s = t.config, t.visual_spec
    if t.family == "geometry":
        return 0 < c["removed_angle"] < 360 and c["radius"] > 0 and s["arc_degrees"] > 0
    if t.family == "chart":
        v = c["bar_values"]
        return len(v) == 2 and v[0] != v[1] and min(v) >= 1
    if t.family == "table":
        cells = c["cells"]
        return (len(cells) >= 2 and 0 <= c["target_column"] < len(cells[0])
                and all(len(r) == len(cells[0]) for r in cells))
    if t.family == "counting":
        return c["n_dots"] == len(s["dot_centers"]) >= 1
    return False


def admit(task: Task, seen_ids: set[str], holdout_ids: set[str]) -> tuple[bool, str]:
    if not _contract_ok(task):
        return False, "contract"
    if task.task_id in seen_ids:
        return False, "freshness"
    if task.task_id in holdout_ids:
        return False, "contamination"
    return True, "ok"


def make_task(family: str, pool_id: int, k: int, root_seed: int,
              wide: bool = False) -> Task:
    key = f"{root_seed}:{pool_id}:{family}:{k}" + (":wide" if wide else "")
    rng = random.Random(key)
    config, question, spec = _MAKERS[family](rng, wide)
    digest = config_digest(family, config)
    return Task(
        task_id=f"P{pool_id:02d}-{family[:3].upper()}-{k:04d}-{digest}",
        family=family, config=config, question=question,
        answer=compute_answer(family, config), visual_spec=spec, seed=k,
    )


def build_pool(pool_id: int, root_seed: int = 20261028,
               quotas: dict[str, int] | None = None,
               seen_ids: set[str] | None = None,
               holdout_ids: set[str] | None = None,
               frontier: bool = False) -> list[Task]:
    """按固定族配额构建一个替换池；frontier=True 时按难度边界选题（论文对照臂）。"""
    quotas = quotas or QUOTAS
    seen_ids = seen_ids if seen_ids is not None else set()
    holdout_ids = holdout_ids or set()
    out: list[Task] = []
    for fam in FAMILIES:
        k = 0
        attempts = 0
        while k < quotas[fam] and attempts < quotas[fam] * 200:
            attempts += 1
            t = make_task(fam, pool_id, len(out) + attempts * 1000, root_seed)
            if frontier and t.difficulty < 0.78:
                continue
            ok, _ = admit(t, seen_ids | {x.task_id for x in out}, holdout_ids)
            if ok:
                out.append(t)
                k += 1
    return out


def build_initial_pool(root_seed: int = 20261028) -> list[Task]:
    """初始池 500 题（论文：所有策略共享这段初始化训练）。"""
    return build_pool(0, root_seed, quotas={"geometry": 240, "chart": 165,
                                             "table": 65, "counting": 30})


# ===========================================================================
# v2 增补：池缓存、共同候选集与四种选题器
# ---------------------------------------------------------------------------
# 目的：让「选题规则」成为唯一变量。所有选题器都从同一份 3× 候选集里
# 按各自规则挑出 quota 道题，池大小与族配额严格不变；random 规则精确还原
# build_pool 的原始题序，因此 v1 基线可复现。
# ===========================================================================

_POOL_CACHE: dict[tuple, list[Task]] = {}


def build_pool_cached(pool_id: int, root_seed: int = 20261028,
                      quotas: dict[str, int] | None = None,
                      seen_ids: set[str] | None = None,
                      holdout_ids: set[str] | None = None,
                      frontier: bool = False) -> list[Task]:
    key = (pool_id, root_seed, tuple(sorted((quotas or QUOTAS).items())),
           tuple(sorted(seen_ids or ())), tuple(sorted(holdout_ids or ())), frontier)
    if key not in _POOL_CACHE:
        _POOL_CACHE[key] = build_pool(pool_id, root_seed, quotas, seen_ids,
                                      holdout_ids, frontier)
    return _POOL_CACHE[key]


def build_candidates(pool_id: int, root_seed: int = 20261028,
                     multiplier: int = 3) -> dict[str, list[Task]]:
    """为每个族准备 multiplier×quota 道候选题；前 quota 道等于标准池原题。

    候选集只由 (pool_id, root_seed) 决定，与各臂已经消费过哪些题无关，
    这样四种选题器面对的才是同一份候选集合。
    """
    base = build_pool_cached(pool_id, root_seed)
    seen_digest: set[str] = set()
    out: dict[str, list[Task]] = {}
    for fam in FAMILIES:
        base_fam = [t for t in base if t.family == fam]
        seen_digest.update(config_digest(t.family, t.config) for t in base_fam)
        extra: list[Task] = []
        need = (multiplier - 1) * QUOTAS[fam]
        k, attempts = 0, 0
        while k < need and attempts < need * 60:
            attempts += 1
            t = make_task(fam, pool_id + 10000, attempts, root_seed, wide=True)
            d = config_digest(t.family, t.config)
            if d in seen_digest:
                continue
            if not _contract_ok(t):
                continue
            seen_digest.add(d)
            extra.append(t)
            k += 1
        out[fam] = base_fam + extra
    return out


SELECTION_RULES = ("random", "frontier", "controller", "rollout")


def select_pool(candidates: dict[str, list[Task]], rule: str = "random",
                seed: int = 0) -> list[Task]:
    """从共同候选集选题；族配额与池大小恒定，只有难度分布是变量。"""
    if rule not in SELECTION_RULES:
        raise ValueError(f"unknown selection rule: {rule}")
    rng = random.Random(seed)
    out: list[Task] = []
    for fam in FAMILIES:
        items = list(candidates[fam])
        n = QUOTAS[fam]
        if rule == "random":
            chosen = items[:n]  # 精确还原 v1 标准池
        elif rule == "frontier":
            chosen = sorted(items, key=lambda t: -t.difficulty)[:n]
        elif rule == "controller":
            # 控制器式：向难度阶梯中高段集中（论文 difficulty-ladder / controller）
            chosen = sorted(items, key=lambda t: abs(t.difficulty - 0.68))[:n]
        else:  # rollout
            # rollout 式：保留通过率方差最大的中段（p≈0.5 区间）
            chosen = sorted(items, key=lambda t: abs(t.difficulty - 0.50))[:n]
            if len(chosen) < n:
                rest = [t for t in items if t not in chosen]
                chosen += rest[: n - len(chosen)]
        if rule != "random":
            rng.shuffle(chosen)  # 打乱顺序，避免族内排序影响 rollout RNG 配对
        out.extend(chosen)
    return out
