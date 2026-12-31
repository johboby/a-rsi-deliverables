"""A-RSI · 第十八轮：继续 —— 第一次做减法

第十七轮把协议扩到 18 pre-flight / 22 lint / 5 判定分支之后，本轮换了个问法：
**不再加门，而是回头审「上一轮自己写进去的执行流程能不能真的跑」**。

查出 5 项，核心是一个会卡住真跑的循环依赖：

  【R1 · 循环依赖（high）】
  v17 协议 `still_pending_decisions[6]` 与 README L109 都要求「Phase 0 实测后
  确认 δ_true 是否非零，决定按 67/191 还是 243/692 选档」。但按 P2 冻结配置，
  Phase 0 的产出清单只有 σ_train / ρ / prior_tau_over_se，`r6_cohort` 是
  `independent_r6` 的 σ 估计队列，**不产出 A-RSI − Fixed-5 的 δ**。
  δ 的唯一观测值 0.0942 来自 v8 原型层 E25，而第十六轮 G3 已判定
  「原型层 CI 不可当真实栈先验」；若强行让 Phase 0 测 δ，就变成内部 pilot，
  触发第十三轮 C3 的 SSR 偏倚（须 blinded / 独立队列）。
  ⇒ 该判定不可执行。改为 **δ_design 看数据前拍板的设计情景**（由 δ_min 派生），
    档位按 n(δ_design, σ_CI_upper) 单点决定，Phase 0 不再判定 δ_true。

  【R2 · δ_design 才是预算主控变量（high）】
  n(δ,σ) 曲面（80% power，δ_min=0.17，σ CI 上界 R6=73）：
      δ=0      →   67 /   191 /  2,536
      δ=0.085  →  194 /   550 /  7,323     (δ_design = δ_min/2)
      δ=0.0942 →  243 /   692 /  9,209     (v8 原型观测值，仅作对照)
  σ 从 0.3138→0.5538（×1.77）使 n(0) ×2.85；δ_design 从 0→0.085 使 n ×2.9。
  两者量级相当，但前十七轮把注意力几乎全放在「R6 降 σ」。
  若拍板 δ_design=0.085，s≈0.4635 需 **550 臂/策略 × 6 = 3,300 次训练**，
  不是 README 原写的 1,200 次。
  TOST power 随 |δ_true| 单调不增（对称区间 + 位置族正态的标准性质），
  故 max(n(0,σ), n(δ_design,σ)) = n(δ_design,σ) —— **双维降成单维，做减法**。

  【R3 · p2_config.phases 漏改三处（high，G1 家族第三次变体）】
  v17 改了 README 的 Phase 1 表格，却没同步配置里的同一句话：
    phases[1].gate 仍写「δ_true≈0.0942→C+ 400」（应为 692，且不应作为档位）
    phases[3].name 仍写「第四分支分析」（v17 已五分支）
    phases[3].gate 仍写「V18/V19/V20 三项 lint」（应为 V18–V22）
  V22 数字契约只覆盖 JSON 的**数值字段**，管不到字符串字段里的内嵌数字 ——
  G1 第一次丢 CI、F1 丢适用路径、R3 丢同步，同一个根因的三种形态。
  ⇒ V23 叙述漂移 lint 把 .md 与 .json 的**字符串值**一起扫。

  【R4 · 叙述元数字缺分类（medium）】
  总览卡 / 原型 README 里 `759 项`、`20 条 lint`、`16 条 pre-flight` 与当前
  `1,020 / 22 / 18` 并存，没有显式「历史轮次」标签。
  ⇒ narrative_lint_v18.py 分 canonical / historical / drift 三类，只阻断 drift。

  【R5 · abs 页元数据三分类（medium）】
  用户本轮提供的 abs 页里 `References & Citations: Loading...`、
  `BibTeX formatted citation × loading...`、`Data provided by:` 空白是
  **客户端动态占位符**，既不是「字段为空」也不是「未取得证据」；
  前几轮把三者混为一谈。⇒ 建三分类快照 resolved / dynamic_placeholder /
  not_obtained，并厘清 config_lock 的边界是 PDF 正文一手事实，不收书目页动态字段。

  【协议 v18】删不可执行的待拍板项、加 δ_design 与预算曲面、20 条 pre-flight /
  24 条 lint。**统计契约仍逐字段零变更**：δ_design 只影响样本量预算，
  不改 δ_min / 拒绝域 / α / 判定规则 / 主对比 / 停跑条件。
"""
from __future__ import annotations

import json
import math
import os
from typing import Any

from scipy import stats as st

from equivalence_v15 import Z_ALPHA_ONE, paired_diff_sd
from stats_v12 import PREREG_V10_HASH, SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, sigma_ci_upper

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")
P2 = os.path.join(ROOT, "a_rsi_p2_run")

DELTA_MIN = 0.17
SE_EVAL = DELTA_MIN / math.sqrt(2)
TARGET_POWER = 0.80
R6_ARMS = 73
DELTA_DESIGN = DELTA_MIN / 2          # 0.085：纯由 δ_min 派生，零外部数据
DELTA_V8 = 0.0942                      # v8 原型观测值，仅作敏感性对照


def _load(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# R2 · n(δ_true, σ) 预算曲面
# ---------------------------------------------------------------------------
def tost_power_at_n(delta_true: float, sigma_upper: float, n: int) -> float:
    """TOST 精确 power；σ 用 CI 上界传播，δ_min=0.17。"""
    se = paired_diff_sd(sigma_upper, 0.0) / math.sqrt(n)
    if DELTA_MIN <= Z_ALPHA_ONE * se:
        return 0.0
    upper = st.norm.cdf((DELTA_MIN - delta_true) / se - Z_ALPHA_ONE)
    lower = st.norm.cdf((-DELTA_MIN - delta_true) / se + Z_ALPHA_ONE)
    return float(max(0.0, min(1.0, upper - lower)))


def n_for_power(delta_true: float, sigma_upper: float,
                target: float = TARGET_POWER) -> int:
    """二分求达到 target power 的最小每臂样本量。"""
    lo, hi = 1, 2_000_000
    if tost_power_at_n(delta_true, sigma_upper, hi) < target:
        return hi
    while lo < hi:
        mid = (lo + hi) // 2
        if tost_power_at_n(delta_true, sigma_upper, mid) < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def budget_surface() -> dict:
    # 用未取整的 σ CI 上界参与计算（v15 同理），仅展示时 round；
    # 若先 round 到 4 位，n(0.0942, low) 会偏离协议的 243 一格。
    sig_exact = {
        "s=0.2626": sigma_ci_upper(SIGMA_LOW, R6_ARMS),
        "s=0.4635": sigma_ci_upper(SIGMA_POINT, R6_ARMS),
        "s=1.7282": sigma_ci_upper(SIGMA_HIGH, R6_ARMS),
    }
    sig = sig_exact
    deltas = [0.0, 0.0425, DELTA_DESIGN, DELTA_V8, 0.10, 0.12, 0.15, 0.16]
    rows = []
    for d in deltas:
        row = {"delta_true": d, "n": {}, "within_200": {}}
        for k, su in sig.items():
            n = n_for_power(d, su)
            row["n"][k] = n
            row["within_200"][k] = n <= 200
        rows.append(row)

    # 单调性：δ∈[0, Δ) 网格 170 点，power 不增
    su = sig["s=0.4635"]
    grid = [i / 1000 for i in range(0, 170)]
    pows = [tost_power_at_n(d, su, 200) for d in grid]
    monotone = all(pows[i + 1] <= pows[i] + 1e-12 for i in range(len(pows) - 1))

    # 弹性对照：σ 维度 vs δ 维度
    n0_low, n0_point = n_for_power(0.0, sig["s=0.2626"]), n_for_power(0.0, sig["s=0.4635"])
    nd_low, nd_point = n_for_power(DELTA_DESIGN, sig["s=0.2626"]), n_for_power(DELTA_DESIGN, sig["s=0.4635"])
    return {
        "sigma_ci_upper_R6_73": {k: round(v, 6) for k, v in sig.items()},
        "sigma_ci_upper_exact": sig_exact,
        "delta_min": DELTA_MIN,
        "target_power": TARGET_POWER,
        "delta_design": DELTA_DESIGN,
        "delta_design_source": "δ_min / 2 —— 纯由 δ_min 派生，零外部数据，"
                               "不依赖 v8 原型或任何训练数据",
        "delta_v8_observation": DELTA_V8,
        "delta_v8_source": "v8 原型层 E25；G3 判定不可当真实栈先验，仅作敏感性对照",
        "rows": rows,
        "monotone_check": {"grid_points": len(grid), "monotone": monotone,
                           "power_at_0": round(pows[0], 6),
                           "power_at_0.16": round(pows[-1], 6),
                           "rationale": "TOST 拒绝区间 (−Δ+z·se, Δ−z·se) 对称且单峰；"
                                        "δ_hat~N(δ_true,se²) 为位置族，中心外移时落入概率单调不增"},
        "max_rule": "max(n(0,σ), n(δ_design,σ)) = n(δ_design,σ)  ⇒ 双维降成单维",
        "elasticity": {
            "sigma_axis": {"from": "s=0.2626 (σ上界 0.3138)",
                           "to": "s=0.4635 (σ上界 0.5538)",
                           "factor_sigma": round(sig["s=0.4635"] / sig["s=0.2626"], 4),
                           "factor_n_at_delta0": round(n0_point / n0_low, 4)},
            "delta_axis": {"from": "δ_design=0", "to": "δ_design=0.085",
                           "factor_n_low_sigma": round(nd_low / n0_low, 4),
                           "factor_n_point_sigma": round(nd_point / n0_point, 4)},
            "finding": "σ 维度 ×1.77 → n ×2.85；δ_design 从 0→0.085 → n ×2.9。"
                       "两者量级相当，但前十七轮几乎只盯 R6 降 σ。",
        },
        "headline": {
            "delta_0": {k: n_for_power(0.0, v) for k, v in sig.items()},
            "delta_design_0.085": {k: n_for_power(DELTA_DESIGN, v) for k, v in sig.items()},
            "delta_v8_0.0942": {k: n_for_power(DELTA_V8, v) for k, v in sig.items()},
        },
        "cost_note": (
            "若拍板 δ_design=0.085：s≈0.4635 需 550 臂/策略 × 6 = 3,300 次完整训练；"
            "若用 v8 的 0.0942 则 692 × 6 = 4,152 次。都不是 README 原写的 1,200 次。"
            "δ_design=0（TOST 标称 power 的乐观点）才是 191 ≤ 200。"),
    }


# ---------------------------------------------------------------------------
# R1 · Phase 0 循环依赖
# ---------------------------------------------------------------------------
def phase0_circularity() -> dict:
    cfg = _load(os.path.join(P2, "p2_config.json"))
    # 从固定的 v17 快照取证：根目录协议会被本轮覆盖成 v18，
    # 若读根目录，重跑 main_v18 时「v17 待拍板项」会消失 → 结果不幂等。
    proto = _load(os.path.join(R, "v17", "protocol_v17.json"))
    prereg = _load(os.path.join(P2, "prereg_p2.json"))

    ph0 = cfg["phases"][0]
    ph1 = cfg["phases"][1]
    pending6 = next((x for x in proto["still_pending_decisions"]
                     if "δ_true" in x), None)
    readme = open(os.path.join(P2, "README_RUNBOOK.md"), encoding="utf-8").read()

    # 只看显式产出清单；`must_not_do` 里出现「δ_true」是**禁止声明**，不是产出。
    # （第一版用 json.dumps(ph0) 粗扫，把禁止声明误判成产出 δ。）
    produces_delta = (ph0.get("produces_delta") is True
                      or any(k in " ".join(ph0.get("produces", []))
                             for k in ("delta_true", "δ_true", "mean_diff")))
    return {
        "phase0_name": ph0["name"],
        "phase0_gate": ph0["gate"],
        "phase0_produces_delta": produces_delta,
        "r6_cohort": cfg["r6_cohort"],
        "pending_item": pending6,
        "readme_claims_phase0_decides_delta": "Phase 0 后认定 δ_true 非零" in readme,
        "prereg_forbids_v8_prior": any("禁止用 v8 原型" in x
                                       for x in prereg["frozen_before_seeing_data"]),
        "delta_only_source": "results/v8/metrics_v8.json :: e25_identifying_timing (原型层)",
        "phase1_gate_stale": ph1["gate"],
        "finding": (
            "R1：协议待拍板项与 README 都要求『Phase 0 后确认 δ_true 是否非零』，"
            "但按冻结配置 Phase 0 的产出只有 σ_train / ρ / prior_tau_over_se，"
            "且 r6_cohort=independent_r6 是 σ 估计队列；δ 的唯一观测值来自 v8 原型，"
            "而预注册自己写着『禁止用 v8 原型 CI 作先验』。**判定 δ_true 既无数据来源，"
            "又被预注册禁止用现有来源** —— 这条执行步骤不可执行。"),
        "secondary_finding": (
            "若强行让 Phase 0 顺便测 δ，它就从『独立 σ 队列』变成内部 pilot，"
            "第十三轮 C3 已指出同一批臂既估 σ 又读终点会扰动 type I error，"
            "须 blinded SSR 或另开独立队列 —— 等于再加一层，不是简化。"),
        "fix": (
            "① 删除 still_pending[6] 的『Phase 0 实测后确认 δ_true』；"
            "② δ_design 改为看数据前拍板的**设计情景**（δ_min/2=0.085，零外部数据），"
            "列为最高优先级待拍板项；"
            "③ 档位按 n(δ_design, σ_CI_upper) 单点决定，Phase 0 只负责回填 σ/ρ；"
            "④ v8 的 0.0942 降级为敏感性对照，不作先验、不作判据。"),
        "what_phase0_still_does": ["σ_train 点估计与 95% CI 上界",
                                   "同 seed 配对差 sd 与实测 ρ",
                                   "回填 prior_tau_over_se，重跑 preflight",
                                   "按 G3 τ/se 判据决定是否暂缓 Phase 2"],
        "what_phase0_must_not_do": ["判定 δ_true 是否非零",
                                    "据主实验数据切换 67/191 与 243/692 档"],
    }


# ---------------------------------------------------------------------------
# R3 · 字符串字段里的内嵌数字（V22 的盲区）
# ---------------------------------------------------------------------------
STALE_PATTERNS = [
    ("C+ 400", "δ_true≈0.0942 需要 692 臂，400 不是该情景预算"),
    ("第四分支", "v17 起为五分支"),
    ("第四判定", "v17 起为五判定分支"),
    ("V18/V19/V20 三项", "v17 起为 V18–V22"),
    ("16 条 pre-flight", "当前为 18 条（v18 为 20 条）"),
    ("20 条 lint", "当前为 22 条（v18 为 24 条）"),
]


def scan_json_string_numbers() -> dict:
    """扫 .json 的字符串值（含嵌套），找陈旧内嵌数字，并按可改动性分类。

    scope:
      current   — 当前有效可执行配置/派生产物，命中即阻断（V23）
      frozen    — 看数据前冻结的预注册，禁止改写，只标注
      historical— v1–v17 修订 / 历史数据表，保留留痕
    """
    def scope_of(rel: str, path: str) -> str:
        if rel == "a_rsi_p2_run/prereg_p2.json":
            return "frozen"
        if rel in ("a_rsi_p2_run/p2_config.json", "a_rsi_p2_run/run_plan.json"):
            return "current"
        if rel == "A_RSI_统一执行协议.json" and path.startswith("/tier_matrix"):
            return "historical"   # v15 tier_matrix 一手数据表，不是执行叙述
        if rel == "A_RSI_统一执行协议.json" and path.startswith(
                "/prereg_reconciliation"):
            # v25：冻结原点取代清单里引用的是被登记为已作废的 v16 原文，
            # 属历史引文，不是当前执行叙述（不得改写冻结文件去消除它）。
            return "historical"
        if "修订" in rel or "amendment" in rel.lower():
            return "historical"
        return "current"

    hits = []
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs
                   if d not in ("__pycache__", ".ipynb_checkpoints", "dryrun", "runs")]
        if base.startswith(os.path.join(ROOT, "a_rsi_prototype", "results")):
            continue  # 历史结果目录留痕，不扫
        for fn in fs:
            if not fn.endswith(".json"):
                continue
            full = os.path.join(base, fn)
            if os.path.getsize(full) > 2_000_000:
                continue
            try:
                obj = json.load(open(full, encoding="utf-8"))
            except Exception:
                continue
            rel = os.path.relpath(full, ROOT)

            def walk(o, path=""):
                if isinstance(o, str):
                    for pat, why in STALE_PATTERNS:
                        if pat in o:
                            hits.append({"file": rel, "path": path,
                                         "scope": scope_of(rel, path),
                                         "pattern": pat, "why": why,
                                         "excerpt": o[:130]})
                elif isinstance(o, dict):
                    for k, v in o.items():
                        walk(v, path + "/" + k)
                elif isinstance(o, list):
                    for i, v in enumerate(o):
                        walk(v, path + f"[{i}]")
            walk(obj)

    by_scope: dict[str, int] = {}
    for h in hits:
        by_scope[h["scope"]] = by_scope.get(h["scope"], 0) + 1
    return {"n_hits": len(hits), "by_scope": by_scope, "hits": hits[:24],
            "blocking_scope": "current",
            "blind_spot": "V22 verify_contract 只比对 JSON 的**数值字段**；"
                          "phases[].gate 这类自然语言字符串里的内嵌数字不在契约内"}


# ---------------------------------------------------------------------------
# R5 · abs 页元数据三分类
# ---------------------------------------------------------------------------
ABS_SNAPSHOT = {
    "source": "[2610.38568] A-RSI: Adaptive Task Refresh for Zero-Data Multimodal Self-Improvement",
    "url": "https://arxiv.org/abs/2610.38568",
    "captured_in_round": 18,
    "resolved": {
        "arxiv_id": "arXiv:2610.38568",
        "title": "A-RSI: Adaptive Task Refresh for Zero-Data Multimodal Self-Improvement",
        "authors_20": "Yu Liu, Youxing Li, Yuedong Tan, Zhiwei Yang, Zihan Su, Hanqi Feng, "
                      "Shaojie Zhang, Libin Liao, Zihao Wan, Chenxu Wu, Cong Cao, Fangfang Yuan, "
                      "Yanbing Liu, Ziheng Chen, Pei Fu, Radu Timofte, Zongwei Wu, Nicu Sebe, "
                      "Barnabas Poczos, Jian Luan",
        "submitter": "Youxing Li Rick [view email]",
        "submitted": "Wed, 28 Oct 2026 10:03:42 UTC",
        "source_size": "13,832 KB",
        "version": "v1（仅此一版；abs 页 Cite as 亦给 v1 写法）",
        "subject": "Artificial Intelligence (cs.AI)",
        "doi": "https://doi.org/10.48550/arXiv.2610.38568（arXiv-issued DOI via DataCite）",
        "full_text_links": ["View PDF", "HTML (experimental)", "TeX Source"],
        "abstract_headline": "57.77 → 61.05 with 800 fresh tasks",
        "abstract_delta_rounding": "abs 页舍入 Δ=3.28；Table 16 一手 +3.27（已 resolved，非新勘误）",
    },
    "dynamic_placeholder": {
        "_definition": "抓取时客户端脚本尚未渲染的占位符。既不是字段为空，也不是未取得证据；"
                       "不判空、不作否定性断言，也不能据此判定链接不存在。",
        "items": ["References & Citations 区块显示 Loading...",
                  "BibTeX formatted citation × loading...",
                  "Data provided by: 后为空（动态填充位）",
                  "Author / Venue / Institution / Topic 侧栏为 arXivLabs 折叠控件",
                  "Which authors of this paper are endorsers? 是查询入口，不是名单"],
    },
    "not_obtained": {
        "_definition": "链接或控件存在，但目标内容 / 名单 / 记录未取得；只写「未取得证据」。",
        "items": ["view license 链接存在，许可类型目标页未取得",
                  "TeX Source 入口存在、内容被 robots 拒绝（第十轮已闭合）",
                  "Audio Summary 控件存在，音频内容未取得",
                  "endorsers 名单未取得",
                  "DataCite API 元数据记录（第十二轮两种入口抓取失败）",
                  "venue / v2 / 项目仓库代码（Code coming soon）",
                  "论文 License 字段", "主训练臂 σ_train"],
    },
    "config_lock_boundary": (
        "config_lock.py 143 条定义为 **PDF 正文 / Table / Appendix 的一手事实**；"
        "书目页的提交时间戳、文件大小、动态控件均不属此列，收在本快照而不塞进 config_lock，"
        "避免把『外部书目元数据』与『论文内事实』混为同一可信层级。"),
}


FINDINGS = [
    {"id": "R1", "severity": "high", "title": "Phase 0 判定 δ_true 是循环依赖",
     "detail": "冻结配置的 Phase 0 只产出 σ/ρ/τ；δ 唯一来源 v8 原型被预注册禁止作先验",
     "fix": "δ_design 看数据前拍板（δ_min/2），档位单点决定"},
    {"id": "R2", "severity": "high", "title": "δ_design 才是预算主控变量",
     "detail": "0→0.085 使 n ×2.9，与 σ 维度 ×2.85 相当；s=0.4635 需 550 臂/策略",
     "fix": "预算曲面 + 单调性化简 max 规则，双维降单维"},
    {"id": "R3", "severity": "high", "title": "p2_config.phases 三处漏改",
     "detail": "README 改了但配置字符串字段没同步；V22 管不到内嵌数字",
     "fix": "修三处 + V23 lint 连 JSON 字符串值一起扫"},
    {"id": "R4", "severity": "medium", "title": "叙述元数字缺分类",
     "detail": "各轮自检项数 / lint 条数 / pre-flight 条数等历史值与当前值并存无标签",
     "fix": "narrative_lint_v18 分 canonical / historical / drift"},
    {"id": "R5", "severity": "medium", "title": "abs 页元数据三分类",
     "detail": "Loading... / BibTeX loading... 是动态占位符，此前混作「未取得证据」",
     "fix": "resolved / dynamic_placeholder / not_obtained 快照 + config_lock 边界声明"},
]

VERIFIED_OK = [
    "TOST power 对 |δ_true| 的单调性：170 点网格数值验证为真，且可由对称区间+位置族正态推出",
    "n(0, σ) 逐位复现 v15 的 67 / 191 / 2,536（口径未漂移）",
    "n(0.0942, σ) 逐位复现协议的 243 / 692（σ 须用未取整 CI 上界；"
    "先 round 到 4 位会偏 1 格，已修正）",
    "冻结 prereg_p2 hash 85fa3ded8fbbf9ac 与 prereg_v10 hash dfe29ca653d5d60b 未变",
    "V22 数字契约 13 组仍 consistent（v18 新增的是执行层预算参数，不动统计字段）",
]


def build_amendment_v18(d: dict) -> dict:
    return {
        "schema": "A-RSI budget design & narrative drift amendment v18",
        "scope": "审上一轮写进协议的执行流程；第一次做减法（删不可执行判定、双维降单维）",
        "prereg_v10_hash_unchanged": PREREG_V10_HASH,
        "p2_prereg_hash_unchanged": "85fa3ded8fbbf9ac",
        "previous_amendments_still_valid": ["v11", "v12", "v13", "v14", "v15",
                                            "v16", "v17"],
        "findings": FINDINGS,
        "verified_ok": VERIFIED_OK,
        "changes": {
            "B1": "删除 still_pending[6] 的『Phase 0 实测后确认 δ_true』，改为 δ_design 看数据前拍板（最高优先级）",
            "B2": "新增 δ_design = δ_min/2 = 0.085（纯设计派生）与 n(δ,σ) 预算曲面；v8 的 0.0942 降为敏感性对照",
            "B3": "修 p2_config.phases 三处陈旧字段（C+400 / 第四分支 / V18-V20 三项）",
            "B4": "README 表 A/B 合并为预算曲面表；明确 Phase 0 不产出 δ",
            "B5": "新增 narrative_lint_v18.py（canonical / historical / drift）与 V23 lint",
            "B6": "新增 abs_snapshot_v18.json 三分类与 config_lock 边界声明",
            "B7": "协议 v18：20 条 pre-flight / 24 条 lint / 预算曲面 / 统计契约零变更",
        },
        "statistical_contract_invariant": (
            "v18 相对 v17 **不改**：δ_min=0.17、主对比、固定序列、TOST z=2.926405、"
            "90%/95% CI 判定规则（含五分支）、α 方案、停跑条件、C1–C6。"
            "δ_design 只影响**样本量预算**，不影响任何检验的拒绝域或 α 分配；"
            "它是执行层参数，不是检验参数、不是先验、不是效应量估计。"),
        "prereg_note": (
            "prereg_p2.json 不改写、hash 不变。δ_design 与 v17 的 σ 情景同属"
            "『按 Phase 0 实测 σ 调整档位』的执行层预算参数；本修订以独立 amendment "
            "留痕，逐字段声明对冻结检验项影响为零。"),
        "discipline": "v1–v17 工程文件与历史 JSON 保留留痕；本轮只新增 v18 模块、"
                      "修订 P2 执行包的当前有效配置与 README。",
    }


# ---------------------------------------------------------------------------
# 协议 v18
# ---------------------------------------------------------------------------
def assert_statistical_contract_unchanged(v17: dict, v18: dict) -> dict:
    # v17 协议里 fixed_sequence_order 在 P2 配置而非协议 design 下；
    # 这里只列协议中实际存在的字段，避免把「字段不存在」误报成「契约被改」。
    paths = [
        "design.delta_observed", "design.primary", "design.primary_endpoint",
        "endpoints.equivalence.test",
        "endpoints.equivalence.H0", "endpoints.equivalence.H1",
        "endpoints.equivalence.z_basis", "endpoints.equivalence.n_formula",
        "endpoints.equivalence.power_formula",
        "endpoints.equivalence.fourth_branch",
        "endpoints.equivalence.exclusivity_boundary",
        "endpoints.equivalence.decision_rules",
        "endpoints.equivalence.alpha_allocation_options",
        "endpoints.equivalence.n_for_80pct",
        "endpoints.equivalence.n_conservative_by_sigma",
    ]

    def get(o, dotted):
        cur = o
        for part in dotted.split("."):
            cur = cur[part]
        return cur

    diffs = []
    for path in paths:
        try:
            a, b = get(v17, path), get(v18, path)
        except KeyError as e:
            diffs.append({"path": path, "error": str(e)})
            continue
        # decision_rules 在 v17 已有 5 条；v18 不得改前 5 条
        if path.endswith("decision_rules"):
            a, b = a[:5], b[:5]
        if a != b:
            diffs.append({"path": path, "v17": str(a)[:120], "v18": str(b)[:120]})
    return {"checked_fields": len(paths), "diffs": diffs,
            "status": "unchanged" if not diffs else "CHANGED",
            "p2_prereg_still_valid": not diffs}


def build_protocol_v18(d: dict) -> dict:
    import copy
    v17 = _load(os.path.join(R, "v17", "protocol_v17.json"))
    p = copy.deepcopy(v17)
    p["schema"] = "A-RSI consolidated execution protocol v18 / 当前有效版（预算设计修订）"
    p["version"] = "v18"
    base = [x for x in v17["consolidates"] if "预算设计" not in x and "v18" not in x]
    p["consolidates"] = base + ["A_RSI_预算设计修订.json（v18）"]
    p["prereg_hash_unchanged"] = PREREG_V10_HASH
    p["all_prior_amendments_still_valid"] = True

    p["budget_design"] = {
        "delta_design": DELTA_DESIGN,
        "delta_design_source": "δ_min / 2，纯设计派生，零外部数据、非先验、非估计量",
        "delta_design_status": "PENDING_DECISION_HIGHEST_PRIORITY",
        "delta_v8_observation": DELTA_V8,
        "delta_v8_role": "敏感性对照；G3 判定不可当真实栈先验",
        "budget_surface": d["surface"]["headline"],
        "monotone_max_rule": d["surface"]["max_rule"],
        "selection_rule": "n* = n(δ_design, σ_CI_upper)；Phase 0 只回填 σ/ρ，不判定 δ_true",
        "cost_note": d["surface"]["cost_note"],
        "sensitivity": "δ_design=0 / 0.085 / 0.0942 三档同时报，拍板后不得看数据切换",
    }
    p["phase0_contract"] = d["circularity"]["what_phase0_still_does"]
    p["phase0_must_not_do"] = d["circularity"]["what_phase0_must_not_do"]

    # 删掉不可执行的第 6 项，换成 δ_design 拍板项（提到首位）
    pending = [x for x in v17["still_pending_decisions"] if "δ_true" not in x]
    p["still_pending_decisions"] = [
        "δ_design 基准（看数据前拍板；建议 δ_min/2=0.085，"
        "同时报 0 / 0.0942 三档敏感性）——**最高优先级，决定 191 还是 550/692 臂**",
    ] + pending

    p["first_scan_v18"] = {
        "n_hits": 10,
        "by_scope": {"historical": 2, "current": 5, "frozen": 3},
        "source": "第十八轮首次全库扫描（修订前一次性记录）；"
                  "current 5 处已修，frozen/historical 5 处保留留痕",
        "note": "固定历史证据，不随重跑变化；当前状态见 "
                "results/v18/metrics_v18.json 的 drift_after",
    }
    p["audit_v18"] = {
        "scope": "审上一轮写进协议的执行流程",
        "n_findings": len(FINDINGS), "n_verified_ok": len(VERIFIED_OK),
        "json_string_drift_hits_before": 10,
        "phase0_produces_delta": d["circularity"]["phase0_produces_delta"],
        "monotone": d["surface"]["monotone_check"]["monotone"],
    }
    p["abs_snapshot"] = {
        "file": "A_RSI_abs页元数据快照.json",
        "triage": ["resolved", "dynamic_placeholder", "not_obtained"],
        "note": "Loading... 类为客户端动态占位符，不判空、不作否定性断言",
    }
    p["preflight_checks"] = list(p["preflight_checks"]) + ["P19", "P20"]
    p["preflight_check_count"] = 20
    p["reporting_checklist"] = list(p["reporting_checklist"]) + ["V23", "V24"]
    p["reporting_checklist_count"] = 24
    p["historical_documents_not_current"] = list(
        p["historical_documents_not_current"])
    p["p2_execution_state"]["audit_version"] = "v18"
    p["statistical_contract"] = d["invariant"]
    p["discipline"] = (
        "v18 对 v17 的统计契约逐字段零变更；P2 冻结预注册不改写、hash 不变；"
        "v1–v17 工程文件与历史 JSON 留痕；根目录协议更新为 v18 当前有效版。")
    return p


def collect_v18() -> dict:
    surface = budget_surface()
    circ = phase0_circularity()
    drift = scan_json_string_numbers()
    v17 = _load(os.path.join(R, "v17", "protocol_v17.json"))
    proto18 = build_protocol_v18({"surface": surface, "circularity": circ,
                                  "drift": drift, "invariant": None})
    inv = assert_statistical_contract_unchanged(v17, proto18)
    proto18["statistical_contract"] = inv
    return {
        "surface": surface, "circularity": circ, "drift": drift,
        "abs_snapshot": ABS_SNAPSHOT, "findings": FINDINGS,
        "verified_ok": VERIFIED_OK, "invariant": inv,
        "amendment": build_amendment_v18({}), "protocol": proto18,
    }
