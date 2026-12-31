"""由 Python 一手内核生成产品计算内核的期望值网格。

`results/v26/expected_kernel.json` 是 node 侧 `test_mvp_kernel.js` 的唯一对标源；
数字全部由现有模块实算，不手写、不复制报告文本。
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "results", "v26")

from scipy.stats import chi2, norm
from equivalence_v15 import (Z_ALPHA_ONE, Z_TOST_CORRECT, superiority_power,
                             tost_n_correct, tost_power_correct)
from experiments_v5 import SIGMA_EVAL
from power_v13 import paired_diff_sd
from stats_v12 import (SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, ci_upper_factor,
                       sigma_ci_upper)


def n_for_power(delta_min, sigma, delta_true, target=0.80):
    lo, hi = 1, 10_000_000
    if tost_power_correct(delta_min, sigma, hi, delta_true) < target:
        return None
    while lo < hi:
        mid = (lo + hi) // 2
        if tost_power_correct(delta_min, sigma, mid, delta_true) >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo


def delta_max(B, sigma, target=0.80):
    lo, hi = 0.0, 0.17
    if tost_power_correct(0.17, sigma, B, hi) >= target:
        return hi
    for _ in range(80):
        mid = (lo + hi) / 2
        if tost_power_correct(0.17, sigma, B, mid) >= target:
            lo = mid
        else:
            hi = mid
    return lo


def collect() -> dict:
    const = {
        "SIGMA_EVAL": SIGMA_EVAL,
        "SIGMA_LOW": SIGMA_LOW, "SIGMA_POINT": SIGMA_POINT,
        "SIGMA_HIGH": SIGMA_HIGH,
        "Z_ALPHA_ONE": Z_ALPHA_ONE, "Z_TOST": Z_TOST_CORRECT,
        "Z_95": norm.ppf(0.975), "Z_BETA_HALF": norm.ppf(0.90),
        "chi2_0.025_df72": chi2.ppf(0.025, 72),
        "ci_upper_factor_73": ci_upper_factor(73),
    }
    uppers = {f"s={s}": sigma_ci_upper(s, 73)
              for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH)}
    sds = {f"sd({s})": paired_diff_sd(s)
           for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH)}
    # budget surface
    surface = {}
    for name, dt in (("delta_0", 0.0),
                     ("delta_design_0.085", 0.085),
                     ("delta_v8_0.0942", 0.0942)):
        surface[name] = {k: n_for_power(0.17, u, dt)
                         for k, u in uppers.items()}
    # power grid
    power = {}
    for sname, u in uppers.items():
        for n in (67, 136, 191, 194, 200, 243, 550, 692):
            for dt in (0.0, 0.085, 0.0942):
                power[f"{sname}|n={n}|d={dt}"] = tost_power_correct(
                    0.17, u, n, dt)
    sup = {}
    for sname, u in uppers.items():
        for n in (67, 136, 191, 200, 550, 692):
            sup[f"{sname}|n={n}|d=0.0942"] = superiority_power(0.0942, u, n)
    tost_n = {}
    for s in (SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH):
        tost_n[f"s={s}"] = tost_n_correct(0.17, s)
        tost_n[f"upper({s})"] = tost_n_correct(0.17, sigma_ci_upper(s, 73))
    dmax = {}
    for B in (191, 200, 400, 550, 692, 1000):
        for sname, u in uppers.items():
            dmax[f"B={B}|{sname}"] = delta_max(B, u)
    mde = {}
    for n in (51, 99, 200):
        for s in (SIGMA_LOW, SIGMA_POINT):
            mde[f"n={n}|s={s}"] = math.sqrt(
                2 * (s * s + SIGMA_EVAL ** 2) / n) * (norm.ppf(0.975) + norm.ppf(0.80))
    return {
        "schema": "A-RSI MVP kernel expectations v26 / Python 一手内核实算",
        "source_modules": ["equivalence_v15.py", "power_v13.py",
                           "stats_v12.py", "experiments_v5.py"],
        "const": const,
        "sigma_upper_73": uppers,
        "paired_sd": sds,
        "budget_surface": surface,
        "tost_power": power,
        "superiority_power": sup,
        "tost_n": tost_n,
        "delta_max": dmax,
        "mde": mde,
        # 6 格分类的期望（由 CI 区间直接给定期望格）
        "classify_cases": [
            {"ci90": [-0.05, 0.06], "ci95": [-0.08, 0.09], "want": "b1_equivalence"},
            {"ci90": [-0.20, 0.22], "ci95": [-0.28, 0.30], "want": "b2_indeterminate"},
            {"ci90": [0.22, 0.40], "ci95": [0.19, 0.43], "want": "b3_positive"},
            {"ci90": [0.02, 0.08], "ci95": [0.01, 0.09], "want": "b4_small_significant"},
            {"ci90": [-0.40, -0.22], "ci95": [-0.43, -0.19], "want": "b5_reverse"},
            {"ci90": [0.10, 0.24], "ci95": [0.07, 0.27], "want": "b6_exploratory"},
        ],
    }


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    d = collect()
    with open(os.path.join(OUT, "expected_kernel.json"), "w",
              encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("wrote expected_kernel.json",
          "surface", d["budget_surface"],
          "power_cases", len(d["tost_power"]))
