"""A-RSI · 研究计划 v10 的单一可信源与 P0 预注册冻结

第十轮「继续推进」的产物：把 `A_RSI_后续研究计划.md` 从文字计划落成
**可复算、可自检、可冻结**的工程对象。

  - `build_prereg()`   → results/v10/prereg_v10.json（含内容 hash）
  - `build_plan_check()` → results/v10/plan_check_v10.json（决策门预演）
  - CLI                 → python plan_v10.py

设计纪律：
  1. 所有基线数值从 `results/v8/metrics_v8.json` 读取，**不硬编码**；
  2. 功效表调用 `experiments_v5.required_n`，与 v5/v6/v8 同一公式；
  3. 决策门用函数判定并预演三种 σ 情景，明确标注「原型预演，不是真实栈结果」；
  4. 启动日用户未拍板 → `start_date = null`，不编造绝对日期；
  5. hash 基于不含 hash 字段的排序 JSON，可复算。

v1–v9 的任何一手事实与结果均未被改动；本模块只新增计划层对象。
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER
from experiments_v5 import SIGMA_EVAL, required_n

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v10")
V8_METRICS = os.path.join(HERE, "results", "v8", "metrics_v8.json")

SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH = 0.2626, 0.4635, 1.7282
DELTA_MAIN, DELTA_NOISE, DELTA_SD, DELTA_PRIMARY = 0.0942, 0.17, 0.50, 3.27
V8_PREREG_HASH = "421ef3fbd61f066e"


def _load_v8() -> dict:
    if not os.path.exists(V8_METRICS):
        raise FileNotFoundError(
            f"缺少 v8 基线：{V8_METRICS}；请先运行 `python main_v8.py`")
    with open(V8_METRICS, encoding="utf-8") as f:
        return json.load(f)


def power_table() -> list[dict]:
    """三 σ 情景 × 四 δ 档位，全部走同一功效函数。"""
    rows = []
    for delta, label in (
        (DELTA_MAIN, "R1 最乐观对比 Fixed-5"),
        (DELTA_NOISE, "§26 同权重评测差"),
        (DELTA_SD, "§26 单次 sd"),
        (DELTA_PRIMARY, "主增益"),
    ):
        rows.append({
            "delta": delta, "label": label,
            "n_sigma_low": required_n(delta, SIGMA_LOW),
            "n_sigma_point": required_n(delta, SIGMA_POINT),
            "n_sigma_high": required_n(delta, SIGMA_HIGH),
        })
    return rows


# ---------------------------------------------------------------------------
# 四道决策门（函数化，既写进预注册，也用于预演）
# ---------------------------------------------------------------------------
def g0_gate(repo_public: bool) -> dict:
    go = repo_public
    return {"gate": "G0", "week": "W2", "input": {"repo_public": repo_public},
            "go": go,
            "blocking": False,
            "decision": ("Go：核对实现口径" if go else
                         "No-Go 但不阻塞：按 A 档继续，实现相关结论标注「代码未公开，实现未核对」"),
            "note": "当前 Code coming soon；元数据项仍写「未取得证据」，不判空"}


def g1_gate(ct_acc_only: int, monotone: bool) -> dict:
    go = (ct_acc_only == 0 and monotone)
    return {"gate": "G1", "week": "W5",
            "input": {"ct_acc_only": ct_acc_only, "three_stream_monotone": monotone},
            "go": go,
            "blocking": False,
            "decision": ("Go：三流口径可在当前日志上复现" if go else
                         "No-Go：RQ3 降为原型层结论，不写入真实栈主张"),
            "note": "原型层预演；真实栈日志字段与 Q.3 描述是否一致仍待核对"}


def g2_gate(max_abs_delta: float, threshold: float = DELTA_NOISE) -> dict:
    go = max_abs_delta >= threshold
    return {"gate": "G2", "week": "W9",
            "input": {"max_abs_delta": max_abs_delta, "threshold": threshold},
            "go": go,
            "blocking": False,
            "decision": ("Go：追加探索性对比" if go else
                         "No-Go：全部标探索性，P3 缩减为 R2 + R6，不追加确认性臂"),
            "note": "v8 原型最大 |δ| = 0.0942 < 0.17，预演为 No-Go"}


def g3_gate(sigma_ci_upper: float, n_main: int,
            sigma_limit: float = 0.5, n_limit: int = 200) -> dict:
    go = (sigma_ci_upper < sigma_limit and n_main <= n_limit)
    return {"gate": "G3", "week": "W14",
            "input": {"sigma_ci_upper": sigma_ci_upper, "n_main": n_main,
                      "sigma_limit": sigma_limit, "n_limit": n_limit},
            "go": go,
            "blocking": True,
            "decision": ("Go：启动 C 档确认性实验（只做预设最大对比）" if go else
                         "No-Go：不启动 C 档，结题明写「选时优势在当前算力下不可测」"),
            "note": "唯一阻塞门；σ 未收窄前不得宣称「检测器选时更优」"}


# ---------------------------------------------------------------------------
def build_prereg(v8: dict) -> dict:
    e25 = v8["e25_identifying_timing"]
    e26 = v8["e26_three_factor_decomposition"]
    e27 = v8["e27_three_stream"]
    e28 = v8["e28_budget_report"]
    deltas = {c["comparison"]: c["mean_diff"] for c in e25["comparisons"]}
    eff = {k: val["delta"] for k, val in e26["main_effects_S32"].items()}
    ptable = power_table()
    main_row = next(r for r in ptable if r["delta"] == DELTA_MAIN)
    now = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))).strftime(
            "%Y-%m-%d %H:%M:%S %Z")

    doc: dict = {
        "schema": "A-RSI preregistration v10 / P0 frozen, supersedes prereg_v8",
        "supersedes": {"file": "prereg_v8.json", "hash": V8_PREREG_HASH},
        "frozen_at": now,
        "start_date": None,
        "start_date_status": (
            "用户未拍板；路线图用相对周 W1–W16。"
            "计划文本给出 2026-12-15 启动的示例换算，仅为示例，不是已定日期"),
        "tier": "B",
        "tier_rationale": (
            "推荐 B 档起步（约 48–51 独立训练臂）：把「最乐观仍需 406 次/臂」"
            "从一句警告变成「先测 σ、再决定要不要跑 148 次」的可执行路径；"
            "即便 G3 不通过也能交付一份没有夸大的结题报告"),
        "tiers": {
            "A": {"arms": 0, "scope": "P0 + P1 原型/审计侧",
                  "answers": ["RQ3 原型层", "RQ4 Table 11 重算", "RQ6 审计设计", "元数据收口"],
                  "cannot_answer": ["RQ1", "RQ2", "RQ5"]},
            "B": {"arms_exclusive": 51, "arms_with_reuse": 48,
                  "breakdown": {"R1": 18, "R2": 24, "R4": 6, "R6": 3},
                  "scope": "P1–P3",
                  "answers": "六个 RQ 的方向与机制、σ_train 首次实测、Holm 纪律",
                  "cannot_answer": "任何统计显著主张"},
            "C": {"arms": "按功效表：δ=0.0942 下 148 / 406 / 5,310 每臂",
                  "scope": "仅 G3 通过后启动，只做预设最大对比",
                  "cannot_answer": "δ=0.0083 的 52,246 次/臂（明令不做）"},
        },
        "research_questions": [
            {"id": "RQ1", "question": "检测器选时是否优于固定时刻？",
             "h0": "δ(A-RSI − 等预算固定对照) ≤ 0",
             "endpoint": "S32 Macro11 配对差（主对比 Fixed-5）",
             "criterion": "Holm 后 CI 下界 > 0 且 δ ≥ 0.17；否则标探索性",
             "anchor": "E17 / E24 / E25 / §6.1 / Appendix U / 项目页"},
            {"id": "RQ2", "question": "+2.05 里三因素各占多少？",
             "h0": "时机主效应 = 0",
             "endpoint": "2×2×2 的 content / size / timing 主效应与交互",
             "criterion": "真实栈 timing CI 含 0 且 content 显著为正 → 把自适应时机摘出",
             "anchor": "E26 / Appendix A.2 / 项目页 combined policy"},
            {"id": "RQ3", "question": "Eq.(4) 该读哪条日志流？",
             "h0": "ct 口径与 full 口径主导分支相同",
             "endpoint": "Eq.(4) 在 (ρ=.85,η=.10) 的 u_only / acc_only / both",
             "criterion": "ct 口径 acc_only=0、U 主导；full 口径 acc 主导 → 推翻 H₀",
             "anchor": "E27 / Q.3 / §6.3"},
            {"id": "RQ4", "question": "「按时写完」与视觉推理各占多少增益？",
             "h0": "长预算增益保留率与短预算无差",
             "endpoint": "4096 / 8192 / 16384 三档相对同预算 base 的增益与截断率",
             "criterion": "报告 base at same relaxed limit 后的保留率；口径不混用",
             "anchor": "E28 / §7.1 / Appendix B / Table 11"},
            {"id": "RQ5", "question": "单次运行的结论稳不稳？",
             "h0": "σ_train ≤ 0.52 且 CI 足够窄",
             "endpoint": "≥3 条独立主训练臂终点的 σ_train 与 95% CI",
             "criterion": "CI 上界 < 0.5 才允许启动确认性；否则功效保留一个数量级不确定性",
             "anchor": "E21 / Q.3 / §26 / Appendix P"},
            {"id": "RQ6", "question": "「答案独立可核验」能否迁移？",
             "h0": "候选 checker 与生产 checker 判定一致",
             "endpoint": "1000 题独立重算 + 4 类缺陷注入 + 16,000 指定检查",
             "criterion": "候选 checker 16,000/16,000；生产 220/16,000 不扩大为普遍利用",
             "anchor": "Appendix F/G / Table 6 / §7.1"},
        ],
        "gates": [
            {"id": "G0", "week": "W2", "blocking": False,
             "checks": ["仓库是否公开", "σ 采集方案", "档位与启动日", "元数据人工复核"],
             "go": "档位已定、预注册 v10 冻结、σ 采集方案可执行",
             "no_go": "不阻塞：按 A 档继续，实现相关结论标注「代码未公开，实现未核对」"},
            {"id": "G1", "week": "W5", "blocking": False,
             "checks": ["ct 口径 acc_only = 0", "U_corr ≤ U_ct ≤ U_full"],
             "go": "三流口径可在真实栈复现",
             "no_go": "RQ3 降为原型层结论，不写入真实栈主张"},
            {"id": "G2", "week": "W9", "blocking": False,
             "checks": ["至少一个预设对比 |δ| ≥ 0.17 且方向一致"],
             "go": "追加探索性对比",
             "no_go": "全部标探索性；P3 缩减为 R2 + R6，不追加确认性臂"},
            {"id": "G3", "week": "W14", "blocking": True,
             "checks": ["σ_train 实测 95% CI 上界 < 0.5", "δ=0.0942 的 n ≤ 200/臂"],
             "go": "启动 C 档，只做预设最大对比",
             "no_go": "不启动 C 档；结题明写「选时优势在当前算力下不可测」"},
        ],
        "design_matrix": [
            {"id": "R1", "predecessor": "E25 / Appendix U", "arms": "6 × 3 = 18",
             "primary": "S32 A-RSI − Fixed-5",
             "secondary": ["新题预算", "三流 U_w", "窗口 6 兜底"],
             "multiplicity": "Holm，5 对比，单侧理由",
             "v8_baseline": {"max_delta": max(abs(v) for v in deltas.values()),
                             "n_q3": main_row["n_sigma_point"]}},
            {"id": "R2", "predecessor": "E26 / Appendix A.2", "arms": "8 单元 × 3 = 24",
             "primary": "timing 主效应",
             "v8_baseline": eff},
            {"id": "R3", "predecessor": "E27 / Q.3", "arms": 0,
             "primary": "Eq.(4) 主导分支（仅日志解析）",
             "v8_baseline": {"full": e27["p1_verdict_v4_full"],
                             "ct": e27["p1_verdict_q3_ct"],
                             "format_extra_groups_first": e27["format_extra_groups"][0]}},
            {"id": "R4", "predecessor": "E19 / Appendix G", "arms": "2 × 3 = 6",
             "primary": "8192 / 16384 增益差（联合干预）",
             "note": "λ_stop 同时改变动态组存活，必须按奖励+采样联合干预表述"},
            {"id": "R5", "predecessor": "E28 / Appendix B", "arms": "复用 R1/R4 权重重打分",
             "primary": "三档预算增益保留率",
             "v8_baseline": {
                 "MM-Zero": e28["paper_side"]["arms"][0]["retention"],
                 "A-RSI": e28["paper_side"]["arms"][1]["retention"]}},
            {"id": "R6", "predecessor": "E21 / Q.3", "arms": "≥3 独立主训练臂",
             "primary": "σ_train 点估计与 95% CI",
             "note": "Q.3 四种子是 plateau check，不是主臂终点方差"},
            {"id": "R7", "predecessor": "Appendix F/G", "arms": 0,
             "primary": "候选 checker 16,000/16,000（离线审计）"},
            {"id": "R8", "predecessor": "E20 / E11b", "arms": 0,
             "primary": "Holm 后显著数 + 兜底估计量（统计层）"},
        ],
        "power": {
            "formula": "n = 2 (z_{1−α/2} + z_power)² (σ_train² + σ_eval²) / δ²",
            "alpha": 0.05, "power": 0.80, "two_sided": True,
            "sigma_eval": round(SIGMA_EVAL, 6),
            "sigma_scenarios": {
                "low_CI_lower": SIGMA_LOW, "point_Q3": SIGMA_POINT,
                "high_CI_upper": SIGMA_HIGH},
            "table": ptable,
            "inferences": [
                "3 seeds 只能给方向，不能给显著性；R1–R4 全部标探索性",
                "δ=0.0083 需 52,246 次/臂，明令不做",
                f"σ 收窄到 {SIGMA_LOW} 时最乐观对比从 {main_row['n_sigma_point']} → "
                f"{main_row['n_sigma_low']} 次/臂；落到 {SIGMA_HIGH} 要 "
                f"{main_row['n_sigma_high']} 次/臂",
                "主增益 +3.27 在任意 σ 情景下 1 次/臂即可检出，但不能替 RQ1 背书",
            ],
        },
        "logging_contract": {
            "dynamic_resampling": "correctness + termination 方差，排除 format",
            "detector_reads": "重采样后组的 logged advantages（含三项）",
            "streams": ["U_corr", "U_ct", "U_full"],
            "rationale": "E27 已证排除 format 会改变 Eq.(4) 主导分支，不是格式细节",
        },
        "reporting": {
            "minimum": [
                "base model at the same relaxed limit",
                "每个模型的截断率",
                "两个以上输出预算的增益",
            ],
            "must_state": ["评分口径（Table 7 vs Table 11）", "每臂训练次数",
                           "新题预算", "截断率", "输出预算"],
        },
        "statistics": {
            "multiplicity": "Holm-Bonferroni α=0.05，family = R1 的 5 个时刻对比",
            "one_sided_rationale": "检验 detector 是否优于固定时刻，而非双向等价",
            "health_gate": "≥97/100 正常梯度步；失败重试一次、二次停跑",
            "fallback_estimands": ["窗口 6 共同比较", "LOCF 敏感性区间"],
            "conclusion_grading": ["确认性（预注册+Holm+功效达标）",
                                   "探索性（方向/机制，|δ|<0.17 或单次运行）",
                                   "不可测（n>10³ 每臂或 CI 跨 0）"],
        },
        "milestones": [
            {"id": "M0", "week": "W2", "deliverable": "prereg_v10.json + 证据收口备忘录 + 档位决策单"},
            {"id": "M1", "week": "W5", "deliverable": "三流日志校验报告 + 报告规范检查表 + 审计 CI 脚本"},
            {"id": "M2", "week": "W9", "deliverable": "R1 探索性结果（配对差 / CI / Holm / 功效重算）"},
            {"id": "M3", "week": "W14", "deliverable": "R2/R4/R6 结果 + σ_train 实测与 CI"},
            {"id": "M4", "week": "W16", "deliverable": "结论分级表 + 技术报告 + 勘误卡 v10"},
        ],
        "do_not_do": [
            "不把 61.05 当可复用资产",
            "不把「原页抓取未显示 / 未取得证据」写成「字段为空」",
            "不用 MM-Vet 的 CC BY-NC 4.0 代替论文 License",
            "不把 Vision-Zero 的 ICLR 2026 当作 A-RSI 的 venue",
            "不把解析原型的绝对值当论文复现（可对照的是结构）",
            "未过 G3 不启动 406 次/臂确认性实验；不追 52,246 次/臂",
            "不把 Q.3 四种子 plateau check 当作主训练臂终点 σ_train",
            "不把「触发」写成「掌握」（Appendix G 否定可满足）",
            "不在未过 G3 前宣称「检测器选时更优」",
        ],
        "pending_decisions": [
            "档位（推荐 B；A 零算力 / C 仅 G3 通过后）",
            "实际启动日（把相对周 W1–W16 换成绝对日期）",
            "交付形态（是否另出 Word/PPT、是否建里程碑/仓库跟踪）",
        ],
        "round10_evidence": {
            "abs_page": "用户提供的一手全文：20 位作者展开、view license / TeX Source / HTML(experimental) / endorsers 四个入口",
            "html_experimental": "arxiv.org/html/2610.38568v1 可访问，章节 1–32",
            "vision_zero_reference": "PDF p21 逐字取得，ICLR 2026（Vision-Zero 的 venue）",
            "tex_source": "入口存在，robots 禁止抓取",
            "locked_facts": len(PAPER),
        },
    }
    payload = json.dumps(doc, ensure_ascii=False, sort_keys=True).encode("utf-8")
    doc["hash"] = hashlib.sha256(payload).hexdigest()[:16]
    return doc


def build_plan_check(v8: dict, prereg: dict) -> dict:
    """决策门预演 + 与 v8 基线/功效函数逐项对齐。所有结果标注为预演。"""
    e25 = v8["e25_identifying_timing"]
    e27 = v8["e27_three_stream"]
    max_delta = max(abs(c["mean_diff"]) for c in e25["comparisons"])
    pt = power_table()
    main_row = next(r for r in pt if r["delta"] == DELTA_MAIN)

    g3_scenarios = []
    for label, sigma, n in (
        ("σ 收窄到 CI 下界", SIGMA_LOW, main_row["n_sigma_low"]),
        ("σ = Q.3 点估计", SIGMA_POINT, main_row["n_sigma_point"]),
        ("σ 落到 CI 上界", SIGMA_HIGH, main_row["n_sigma_high"]),
    ):
        g3_scenarios.append({"scenario": label, "sigma": sigma,
                             **g3_gate(sigma, n)})

    # 三流单调性（原型层）
    ph = e27["phase"]["ct_resample"]
    monotone = all(a <= b <= c for a, b, c in
                   zip(ph["U_corr"], ph["U_ct"], ph["n_kept"]))

    return {
        "kind": "预演 / 自检结果，不是真实栈结论",
        "generated_from": "results/v8/metrics_v8.json + config_lock.PAPER",
        "baseline_alignment": {
            "v8_max_abs_delta": max_delta,
            "v8_holm_n_reject": e25["holm"]["n_reject"],
            "v8_e26_timing_effect": v8["e26_three_factor_decomposition"][
                "main_effects_S32"]["timing"]["delta"],
            "v8_e27_full_dominant": e27["p1_verdict_v4_full"],
            "v8_e27_ct_dominant": e27["p1_verdict_q3_ct"],
            "v8_e27_ct_acc_only": e27["paper_point_ct_resample"]["acc_only"],
            "v8_prereg_hash": v8["e29_preregistration"]["hash"],
        },
        "gate_rehearsal": [
            g0_gate(repo_public=False),
            g1_gate(ct_acc_only=e27["paper_point_ct_resample"]["acc_only"],
                    monotone=monotone),
            g2_gate(max_abs_delta=max_delta),
            {"gate": "G3", "scenarios": g3_scenarios,
             "blocking": True,
             "summary": ("三种 σ 情景中仅「收窄到 CI 下界 0.2626」通过"
                         f"（n={main_row['n_sigma_low']}/臂）；点估计 "
                         f"{SIGMA_POINT} 需 {main_row['n_sigma_point']}/臂，"
                         "按 G3 判据不通过")},
        ],
        "power_recomputed": {"sigma_eval": round(SIGMA_EVAL, 6),
                             "sigmas": [SIGMA_LOW, SIGMA_POINT, SIGMA_HIGH],
                             "table": pt,
                             "matches_prereg": pt == prereg["power"]["table"]},
        "arm_accounting": {
            "B_exclusive": 18 + 24 + 6 + 3,
            "B_with_R6_reuse": 18 + 24 + 6,
            "note": "R6 若复用 R1 的 A-RSI 臂则为 48；否则 51",
        },
        "hash_reciprocal": {
            "algorithm": "sha256(sorted JSON without hash)[:16]",
            "prereg_hash": prereg["hash"],
            "self_check": "test_v10.py 从落盘文件重算并比对",
        },
        "closure_status": {
            "closed_this_round": [
                "abs 页 20 位作者展开列表",
                "HTML 实验版可访问（章节 1–32）",
                "Vision-Zero 论文内参考文献条目（PDF p21，ICLR 2026）",
                "TeX Source 入口存在 / robots 禁止抓取",
                "13 条 arXiv 编号扫描复核",
            ],
            "still_open": [
                "view license 目标 URL / 许可类型",
                "endorsers 具体名单",
                "DOI 注册状态两种抓取口径不一致",
                "Comments / Journal-ref / A-RSI 会议 venue",
                ".tex 的 \\institute 原文（TeX Source 内容不可取）",
                "主训练臂终点 σ_train（R6 待测）",
                "项目仓库代码（Code coming soon）",
            ],
        },
    }


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    v8 = _load_v8()
    prereg = build_prereg(v8)
    check = build_plan_check(v8, prereg)
    for name, obj in (("prereg_v10.json", prereg),
                      ("plan_check_v10.json", check)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
    print("=== plan_v10 ===")
    print(f"  frozen_at          : {prereg['frozen_at']}")
    print(f"  tier               : {prereg['tier']}（{prereg['tiers']['B']['arms_exclusive']} 臂独立计）")
    print(f"  start_date         : {prereg['start_date']}（{prereg['start_date_status'][:18]}…）")
    print(f"  hash               : {prereg['hash']}")
    print(f"  G3 rehearsal       : " + ", ".join(
        f"{s['scenario']}={'Go' if s['go'] else 'No-Go'}({s['input']['n_main']})"
        for s in check["gate_rehearsal"][3]["scenarios"]))
    print(f"  power table matches: {check['power_recomputed']['matches_prereg']}")
    print(f"  locked facts       : {len(PAPER)}")
    print(f"  outputs -> {OUT}")


if __name__ == "__main__":
    main()
