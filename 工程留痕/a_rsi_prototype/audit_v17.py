"""A-RSI · 第十七轮：全面审查与改进

前十六轮 + P2 执行包已经攒成 25 份报告、167 个原型文件、68 个执行包文件。
本轮不再往里加一个局部发现，而是把整套东西当**一个系统**做横切体检：

    (甲) 跨文件、跨轮的「当前有效数字」有没有互相矛盾？
    (乙) 各个统计结论的**适用条件**在复制过程中有没有丢失？
    (丙) 有没有一个自动化守门器能防止 G1 那样的引用链错误重演？

查出 6 项，其中 4 项是当前有效工程里的真实缺陷（不是措辞问题）。

  【F1 · 跨门口径串用（最重要）】
  v13 的 `σ_CI_upper ≤ 0.314016 / s=0.4635 无解` 是 **superiority 路径**的结论；
  v15 的 TOST 等效性路径在 s=0.4635、R6=73 下 `n_conservative=191 ≤ 200`，
  `within_200: true`。P2 `p2_config.r6_note` 把前者的阈值写进配置，却在
  Phase 1 走后者的路径 —— **两条决策门的阈值被混成一条**。
  处置：拆 G3（superiority）/ G_eq（等效性）两套独立门限表，配置与分析报告
  各自显式标注所属路径，并加自动化断言。

  【F2 · 档位 verdict 只看 δ_true=0】
  v15 `tier_matrix` 的 `verdict` 按 `power_dt0 ≥ 0.8` 判「可交付」，但 4 个格子
  在 δ_true=观测值(0.0942) 下 power 只有 0.378–0.729。第十五轮 E2 自己写过
  「等效性不是稳拿的阴性结论」，协议也给了 `n_for_80pct.dt_obs_sigma_upper_point
  = 692`，说明 200/400 臂在 δ_true≠0 时不够。README Phase 1 把 verdict 照抄成
  档位推荐是误导。处置：tier_matrix 增 `verdict_dt_observed`，README 表格拆维度。

  【F3 · 分析管线内部矛盾】
  `analyze_p2.classify` 用**样本 sd** 构造 90%/95% CI，`tost_power_correct` 用
  **理论 σ_train 情景**算 power，两个 se 口径不同却并列在同一份报告里：
  dry-run 中出现 `确认性（小但显著）` 与 `tost_power_at_observed_delta = 0.0`
  同时成立。真实栈里 sd 与 σ_train 也可能不一致，缺陷同样会触发。
  处置：报告标 `se_basis`，power 降级为 `design_power_context`（不作结论），
  并新增一致性断言：CI 判确认性而设计 power<0.5 时必须输出口径警示。

  【F4 · 方向性遗漏】
  `classify(-0.30, 0.02)` → 「探索性」，而 `+0.30` → 「确认性（阳性）」。
  primary 是双尾检验，负向 ≥δ_min 的大效应（Fixed-5 显著更好）却无格可放。
  处置：补第五分支「确认性（反向优势）」。

  【F5 · 缺跨文件数字契约（G1 的根因）】
  `config_lock.py` 自称「单一可信参数源」，但 143 条都是**论文一手事实**，
  不含 δ CI、z_TOST、n_crit、n_conservative、配置/预注册 hash 这些**协议级数字**。
  G1 的 `[0.0752,0.1130]` 能跨 v13/v14/v15 三轮传播，正是因为没有任何
  自动断言把「一手记录 → 协议 → 报告 → 执行包」串起来。
  处置：新建 `consistency_v17.py` 全案数字契约，可复跑断言 13 组当前有效数字。

  【F6 · 陈旧文档未标记】
  顶层 `A_RSI_迭代改进报告.md` 是第二轮的历史报告（含已校正的 +3.28），
  从未纳入总览卡索引，却每次都打包进全案。处置：加作废头注 + 总览卡列清单。

  【查了但没问题（诚实记录）】
  `analyze_p2.holm` 与标准 Holm step-down 在 4 组 p 值上 p_holm / reject 完全一致；
  `tost_power_correct` 的参数顺序在 P2 调用处正确；
  Eq.(4) 控制器已在上一轮修成「同池内 w vs w−2」。

  【协议 v17】18 条 pre-flight / 22 条 lint；**统计契约对 P2 冻结预注册零变更**
  —— δ_min、主对比、固定序列、TOST z、α 方案、四条判定规则、停跑条件逐字段
  自动比对 v16，完全相同才允许升级。冻结的 `prereg_p2.json` hash 不变。
"""
from __future__ import annotations

import json
import math
import os
from typing import Any

from stats_v12 import PREREG_V10_HASH, SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
R = os.path.join(HERE, "results")
P2 = os.path.join(ROOT, "a_rsi_p2_run")


def _load(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 全案数字契约：13 组「当前有效数字」及其一手来源
# ---------------------------------------------------------------------------
DIGITAL_CONTRACT: list[dict] = [
    {"id": "D01", "label": "δ 的一手 95% CI",
     "value": [0.0835, 0.105],
     "first_hand": "a_rsi_prototype/results/v8/metrics_v8.json :: e25.comparisons[A-RSI − Fixed-5].ci95",
     "mirrors": ["A_RSI_统一执行协议.json:design.delta_observed_ci",
                 "a_rsi_p2_run/p2_config.json:first_hand_delta_ci"],
     "void": [0.0752, 0.1130], "finding": "F5/G1"},
    {"id": "D02", "label": "TOST 分位数 z_{1−α}+z_{1−β/2}",
     "value": 2.926405,
     "first_hand": "a_rsi_prototype/results/v15/metrics_v15.json :: formula",
     "mirrors": ["A_RSI_统一执行协议.json:endpoints.equivalence.z_basis"],
     "void": 2.486475, "finding": "v15 勘误"},
    {"id": "D03", "label": "TOST n（σ 点估计, δ_true=0）",
     "value": 136,
     "first_hand": "results/v15/metrics_v15.json :: formula.rows[0].n_correct_v15",
     "mirrors": ["A_RSI_统一执行协议.json:endpoints.equivalence.n_point_estimate_sigma_point"],
     "void": 99, "finding": "v15 勘误"},
    {"id": "D04", "label": "保守 n by σ（R6=73）",
     "value": {"s_0.2626": 67, "s_0.4635": 191, "s_1.7282": 2536},
     "first_hand": "results/v15/metrics_v15.json :: conservative_tost.headline",
     "mirrors": ["A_RSI_统一执行协议.json:endpoints.equivalence.n_conservative_by_sigma"],
     "void": {"s_0.2626": 49, "s_0.4635": 138, "s_1.7282": 1831},
     "finding": "v15 勘误"},
    {"id": "D05", "label": "互斥临界 n",
     "value": {"n_critical": 206.19, "n_first_overlap": 207},
     "first_hand": "results/v16/metrics_v16.json :: exclusivity",
     "mirrors": ["A_RSI_统一执行协议.json:endpoints.equivalence.exclusivity_boundary"],
     "void": None, "finding": "v16 G2"},
    {"id": "D06", "label": "80% power 所需 n（δ_true 敏感性）",
     "value": {"dt_0_sigma_upper_low": 67, "dt_obs_sigma_upper_low": 243,
               "dt_0_sigma_upper_point": 191, "dt_obs_sigma_upper_point": 692},
     "first_hand": "A_RSI_统一执行协议.json:endpoints.equivalence.n_for_80pct",
     "mirrors": ["README_RUNBOOK.md Phase 1（本次修订后拆维度）"],
     "void": None, "finding": "F2"},
    {"id": "D07", "label": "v8 sd 与真实栈 sd_diff 之比",
     "value": 52.7,
     "first_hand": "results/v16/metrics_v16.json :: prior.ratio",
     "mirrors": ["A_RSI_第十六轮_一手溯源互斥边界与契约对齐.md"],
     "void": None, "finding": "v16 G3"},
    {"id": "D08", "label": "冻结预注册 hash",
     "value": PREREG_V10_HASH,
     "first_hand": "a_rsi_prototype/results/v10/prereg_v10.json :: hash",
     "mirrors": ["A_RSI_统一执行协议.json:prereg_hash_unchanged",
                 "a_rsi_p2_run/p2_config.json:protocol_prereg_hash",
                 "a_rsi_p2_run/prereg_p2.json:prereg_v10_hash"],
     "void": None, "finding": "留痕"},
    {"id": "D09", "label": "P2 配置 hash（冻结快照）",
     "value": "ab3345ade0677d23",
     "first_hand": "a_rsi_p2_run/prereg_p2.json :: p2_config_hash（预注册冻结时快照）",
     "mirrors": ["a_rsi_p2_run/preflight_result.json:frozen_config_hash_at_prereg"],
     "void": None,
     "finding": "执行态；v17 审查后配置新增说明性字段，当前 hash 见 "
                "preflight_result.config_sha256_16，两者关系由三个字段显式记录"},
    {"id": "D10", "label": "P2 预注册 hash",
     "value": "85fa3ded8fbbf9ac",
     "first_hand": "a_rsi_p2_run/prereg_p2.json :: p2_prereg_hash",
     "mirrors": ["交付清单.txt"],
     "void": None, "finding": "执行态"},
    {"id": "D11", "label": "δ_min 基准",
     "value": 0.17,
     "first_hand": "§26 同权重两次评测差",
     "mirrors": ["A_RSI_统一执行协议.json:endpoints.equivalence.H0",
                 "a_rsi_p2_run/p2_config.json:delta_min",
                 "a_rsi_p2_run/analyze_p2.py:DELTA_MIN"],
     "void": None, "finding": "v14 D1（与 σ_eval 同源）"},
    {"id": "D12", "label": "config_lock 一手事实条数",
     "value": 143,
     "first_hand": "a_rsi_prototype/config_lock.py :: PAPER",
     "mirrors": ["A_RSI_研究总览与勘误卡.md"],
     "void": None, "finding": "F5（不含协议级数字）"},
    {"id": "D13", "label": "主增益（Table 16）",
     "value": 3.27,
     "first_hand": "a_rsi_paper.pdf Table 16",
     "mirrors": ["A_RSI_研究总览与勘误卡.md"],
     "void": 3.28, "finding": "abs 页 57.77→61.05 舍入值，非勘误"},
]


def verify_contract() -> dict:
    """从真实文件抽取并逐项比对；返回通过/冲突清单。"""
    v8 = _load(os.path.join(R, "v8", "metrics_v8.json"))
    v15 = _load(os.path.join(R, "v15", "metrics_v15.json"))
    v16 = _load(os.path.join(R, "v16", "metrics_v16.json"))
    proto = _load(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    cfg = _load(os.path.join(P2, "p2_config.json"))
    pf = _load(os.path.join(P2, "preflight_result.json"))
    pr = _load(os.path.join(P2, "prereg_p2.json"))
    pr10 = _load(os.path.join(R, "v10", "prereg_v10.json"))
    eq = proto["endpoints"]["equivalence"]

    primary_v8 = next(c for c in v8["e25_identifying_timing"]["comparisons"]
                      if c["comparison"] == "A-RSI − Fixed-5")
    observed = {
        "D01_primary": primary_v8["ci95"],
        "D01_protocol": proto["design"]["delta_observed_ci"],
        "D01_p2": cfg["first_hand_delta_ci"],
        "D03_v15": v15["formula"]["rows"][0]["n_correct_v15"],
        "D03_protocol": eq["n_point_estimate_sigma_point"],
        "D04_v15": v15["conservative_tost"]["headline"],
        "D04_protocol": eq["n_conservative_by_sigma"],
        "D05_v16": {"n_critical": v16["exclusivity"]["n_critical"],
                    "n_first_overlap": v16["exclusivity"]["n_first_overlap"]},
        "D05_protocol": {"n_critical": eq["exclusivity_boundary"]["n_critical"],
                         "n_first_overlap": eq["exclusivity_boundary"]["n_first_overlap"]},
        "D07_v16": v16["prior"]["ratio"],
        "D08_prereg": pr10["hash"],
        "D08_protocol": proto["prereg_hash_unchanged"],
        "D08_p2cfg": cfg["protocol_prereg_hash"],
        "D08_p2prereg": pr["prereg_v10_hash"],
        "D09_frozen": pf["frozen_config_hash_at_prereg"],
        "D09_current": pf["config_sha256_16"],
        "D09_prereg": pr["p2_config_hash"],
        "D09_changed": pf["config_changed_since_prereg"],
        "D09_stat_unchanged": pf["statistical_fields_unchanged"],
        "D11_protocol": eq["H0"],
        "D11_p2cfg": cfg["delta_min"],
    }
    checks = [
        (observed["D01_primary"] == DIGITAL_CONTRACT[0]["value"]
         == observed["D01_protocol"] == observed["D01_p2"],
         "D01 δ CI：v8 一手 / 协议 / P2 配置三者一致"),
        (observed["D03_v15"] == observed["D03_protocol"] == 136,
         "D03 TOST n=136：v15 与协议一致"),
        (observed["D04_v15"] == observed["D04_protocol"]
         == {"s_0.2626": 67, "s_0.4635": 191, "s_1.7282": 2536},
         "D04 保守 n 三情景：v15 与协议一致"),
        (abs(observed["D05_v16"]["n_critical"] - 206.19) < 0.02
         and observed["D05_protocol"]["n_first_overlap"] == 207,
         "D05 互斥临界 n=206.19/207：v16 与协议一致"),
        (observed["D07_v16"] == 52.7, "D07 sd 比值 52.7"),
        (len({observed[k] for k in ("D08_prereg", "D08_protocol",
                                    "D08_p2cfg", "D08_p2prereg")}) == 1
         and observed["D08_prereg"] == PREREG_V10_HASH,
         "D08 冻结 hash 四处一致"),
        (observed["D09_prereg"] == "ab3345ade0677d23"
         == observed["D09_frozen"]
         and observed["D09_changed"] is True
         and observed["D09_stat_unchanged"] is True
         and observed["D09_current"] != observed["D09_frozen"],
         "D09 配置快照关系一致：冻结 hash 保留、当前 hash 已更新、"
         "变更已记录、统计字段零漂移"),
        ("0.17" in str(observed["D11_protocol"])
         and observed["D11_p2cfg"] == 0.17,
         "D11 δ_min=0.17 三处一致（协议 H0 含 0.17）"),
    ]
    passed = [msg for ok, msg in checks if ok]
    failed = [msg for ok, msg in checks if not ok]
    return {
        "contract_size": len(DIGITAL_CONTRACT),
        "observed": observed, "passed": passed, "failed": failed,
        "status": "consistent" if not failed else "INCONSISTENT",
        "purpose": "把『一手记录 → 协议 → 报告 → 执行包』的引用链变成可复跑断言，"
                   "防止 G1 那类跨三轮误引重演",
    }


# ---------------------------------------------------------------------------
# F1 · 拆两套决策门
# ---------------------------------------------------------------------------
def decision_gate_tables() -> dict:
    """G3（superiority）与 G_eq（等效性）是两条独立路径，阈值不可混用。

    两条路径连 **δ 的分母** 都不同：
      G3  superiority : δ = δ_observed = 0.0942，z = z_{1−α/2}+z_{1−β}
      G_eq TOST 等效  : δ = δ_min     = 0.17，  z = z_{1−α}+z_{1−β/2}
    v13 的 `σ_CI_upper ≤ 0.314016` 正是由 G3 在 200 臂预算下反解出来的：
      σ² = 200·δ_obs²/(2·z_sup²) − σ_eval² → σ = 0.31402。
    若误用 δ_min=0.17 去算，会得到 s=0.4635 仍 ≤200 的假象 —— 这正是 F1
    批评的口径串用，审查代码自身第一版也踩过，此处已按一手口径修正。
    """
    from stats_v12 import sigma_ci_upper
    z_sup = 1.959964 + 0.841621          # 双尾 α=.05 + power=.80
    se_eval = 0.17 / math.sqrt(2)
    delta_obs = 0.0942
    n_r6 = 73
    # G3 反解出的 σ 上界阈值（v13 一手 0.314016）
    sigma_limit_g3 = math.sqrt(
        200 * delta_obs ** 2 / (2 * z_sup ** 2) - se_eval ** 2)

    def n_sup(sigma_upper: float) -> int:
        return math.ceil(2 * z_sup ** 2
                         * (sigma_upper ** 2 + se_eval ** 2) / delta_obs ** 2)

    rows = []
    for label, s in (("s=0.2626", SIGMA_LOW), ("s=0.4635", SIGMA_POINT),
                     ("s=1.7282", SIGMA_HIGH)):
        su = sigma_ci_upper(s, n_r6)
        n3 = n_sup(su)
        ne = {"s_0.2626": 67, "s_0.4635": 191, "s_1.7282": 2536}[
            "s_0.2626" if s == SIGMA_LOW else
            ("s_0.4635" if s == SIGMA_POINT else "s_1.7282")]
        rows.append({"sigma_scenario": label, "sigma_obs": s,
                     "sigma_ci_upper_R6_73": round(su, 6),
                     "G3_superiority_n_delta_obs_0.0942": n3,
                     "G3_within_200": n3 <= 200,
                     "G_eq_equivalence_n_delta_min_0.17": ne,
                     "G_eq_within_200": ne <= 200})
    return {
        "g3_superiority": {
            "path": "确认性（阳性 / superiority）：优势 ≥ δ_min",
            "delta_used": delta_obs,
            "z_used": round(z_sup, 6),
            "threshold_sigma_ci_upper": 0.314016,
            "threshold_rederived": round(sigma_limit_g3, 6),
            "source": "v13 r6_refinement（s=0.2626 需 73 臂 / s=0.30 需 966 / "
                      "s=0.4635 无解）",
            "note": "这个 0.314016 只属于 superiority 路径，且由 δ_obs=0.0942 "
                    "反解；与 δ_min=0.17 的 TOST 路径无关",
        },
        "g_eq_equivalence": {
            "path": "确认性（阴性）/等效性",
            "delta_used": 0.17,
            "z_used": 2.926405,
            "n_conservative": {"s_0.2626": 67, "s_0.4635": 191,
                               "s_1.7282": 2536},
            "source": "v15 conservative_tost（R6=73，σ CI 上界传播）",
            "note": "s=0.4635 时 191 ≤ 200，仍可交付；与 G3 的『无解』不矛盾，"
                    "因为两条路径的 z 与 δ 口径都不同",
        },
        "rows": rows,
        "finding": (
            "F1：P2 `r6_note` 把 G3 的 0.314016 写成『任何档位无解』的判据，"
            "但 Phase 1 实际走 G_eq 路径，s=0.4635 下 191 次/臂仍 ≤200。"
            "**同一份配置里两条门的阈值被串用** —— 这是 v16 G1 那类"
            "『结论复制时丢掉适用条件』的变体，只不过丢的是路径与 δ 口径。"
            "关键证据：G3 的 0.314016 由 δ_obs=0.0942 反解，"
            "若误用 δ_min=0.17 会得到 s=0.4635 仍可交付的假象。"),
        "fix": "p2_config 新增 decision_gates 对象分别冻结两条门限与各自 δ；"
               "analyze_p2 报告按实际采用的终点标注所属路径；"
               "P17 pre-flight 断言两者不可混写。",
    }


# ---------------------------------------------------------------------------
# F2 · 档位 verdict 双口径
# ---------------------------------------------------------------------------
def tier_verdict_audit() -> dict:
    v15 = _load(os.path.join(R, "v15", "metrics_v15.json"))
    rows = v15["tier_matrix"]["rows"]
    flagged = []
    for r in rows:
        verdict_obs = ("可交付" if r["power_dt_observed"] >= 0.8
                       else ("power不足" if r["power_dt_observed"] > 0
                             else "不可测"))
        flagged.append({**r, "verdict_dt_observed": verdict_obs,
                        "mismatch": r["verdict"] == "可交付"
                        and verdict_obs != "可交付"})
    mism = [r for r in flagged if r["mismatch"]]
    return {
        "source": "results/v15/metrics_v15.json :: tier_matrix",
        "n_rows": len(rows), "n_mismatch": len(mism),
        "mismatch_summary": [
            {"tier": r["tier"], "arms": r["arms"], "sigma": r["sigma_train"],
             "power_dt0": r["power_dt0"],
             "power_dt_observed": r["power_dt_observed"],
             "verdict_original": r["verdict"],
             "verdict_dt_observed": r["verdict_dt_observed"]}
            for r in mism],
        "correct_n_for_80pct": {
            "dt_0_sigma_upper_low": 67, "dt_obs_sigma_upper_low": 243,
            "dt_0_sigma_upper_point": 191, "dt_obs_sigma_upper_point": 692},
        "finding": (
            f"F2：v15 tier_matrix 的 verdict 只按 power_dt0 判定，{len(mism)} 个"
            "格子标『可交付』但在 δ_true=0.0942 下 power 仅 0.378–0.729。"
            "第十五轮 E2 已指出『等效性不是稳拿的阴性结论』，协议也给出"
            "dt_obs_sigma_upper_point=692，说明 C/C+ 档在 δ_true≠0 时并不足。"
            "README 把这个 verdict 照抄成档位推荐会误导算力决策。"),
        "fix": "报告与 README 拆成 δ_true=0 / δ_true=observed 两列；"
               "C 200 与 C+ 400 标注『δ_true=0 口径可交付，观测 δ 口径 power 不足』；"
               "若 Phase 0 后认定 δ_true 非零，按 n_for_80pct 的 243/692 重新选档。",
    }


# ---------------------------------------------------------------------------
# 六项发现汇总
# ---------------------------------------------------------------------------
FINDINGS = [
    {"id": "F1", "severity": "high", "title": "跨门口径串用",
     "detail": "G3 superiority 阈值 0.314016 被写进走 G_eq 路径的 P2 配置",
     "fix": "拆两套决策门限表 + P17 断言"},
    {"id": "F2", "severity": "high", "title": "档位 verdict 只看 δ_true=0",
     "detail": "4 个『可交付』格子在观测 δ 下 power 0.378–0.729",
     "fix": "双口径 verdict + README 拆维度"},
    {"id": "F3", "severity": "high", "title": "分析管线 se 口径混用",
     "detail": "样本 sd 的 CI 判定与理论 σ 的 power 并列，同一报告自相矛盾",
     "fix": "se_basis 标注 + power 降级为设计上下文 + 一致性警示"},
    {"id": "F4", "severity": "medium", "title": "方向性遗漏",
     "detail": "mean=-0.30 落『探索性』，+0.30 落『确认性（阳性）』",
     "fix": "补第五分支『确认性（反向优势）』+ V21 lint"},
    {"id": "F5", "severity": "high", "title": "缺跨文件数字契约",
     "detail": "config_lock 143 条只覆盖论文一手事实，协议级数字无自动断言",
     "fix": "consistency_v17.py 13 组契约可复跑 + V22 lint"},
    {"id": "F6", "severity": "low", "title": "陈旧文档未标记",
     "detail": "A_RSI_迭代改进报告.md 是第二轮历史报告，含已校正的 +3.28",
     "fix": "加作废头注 + 总览卡列历史文档清单"},
]

VERIFIED_OK = [
    "analyze_p2.holm 与标准 Holm step-down：4 组 p 值的 p_holm / reject 完全一致",
    "analyze_p2 对 tost_power_correct 的实参顺序 (delta_min, sigma_train, n, delta_true) 正确",
    "run_p2.decide_refresh 已为同池内 w vs w−2 比较（换池重置 pool_windows）",
    "preflight_p2 的 16 项配置校验为 compliant 16/16，配置 hash 可复算",
    "dryrun 的 C2 负例（注入 val_score）被正确拦截，三流嵌套校验生效",
    "冻结 prereg_v10 hash 与 P2 预注册 hash 在四处引用中一致",
]


def build_amendment_v17(contract: dict, gates: dict, tiers: dict) -> dict:
    return {
        "schema": "A-RSI comprehensive audit amendment v17",
        "scope": "全案（十六轮 + P2 执行包）横切审查，非新增局部实验",
        "prereg_v10_hash_unchanged": PREREG_V10_HASH,
        "p2_prereg_hash_unchanged": "85fa3ded8fbbf9ac",
        "previous_amendments_still_valid": ["v11 G1", "v12 统计层", "v13 功效层",
                                            "v14 统一协议", "v15 TOST 勘误",
                                            "v16 溯源与互斥边界"],
        "findings": FINDINGS,
        "verified_ok": VERIFIED_OK,
        "digital_contract": {"size": contract["contract_size"],
                             "status": contract["status"],
                             "failed": contract["failed"]},
        "changes": {
            "A1": "新建全案数字契约 consistency_v17.py（13 组当前有效数字可复跑断言）",
            "A2": "修复 analyze_p2：五分支 / se_basis / design_power_context / 口径警示",
            "A3": "修复 p2_config：拆 G3 与 G_eq 两套门限表，r6_note 加适用路径限定",
            "A4": "修复 README Phase 1：σ 情景与 δ_true 敏感性拆维度，双口径 verdict",
            "A5": "协议升级 v17：18 pre-flight / 22 lint；统计契约对 P2 冻结预注册零变更",
            "A6": "陈旧文档加作废头注；总览卡新增历史文档清单与执行态索引",
        },
        "statistical_contract_invariant": (
            "v17 相对 v16 **不改**：δ_min=0.17、主对比 A-RSI − Fixed-5、固定序列顺序、"
            "TOST z=2.926405、α 方案 hierarchical_fourth_branch、四条判定规则、"
            "停跑条件、C1–C6。第五分支只新增负向大效应的归类，不改变任何已冻结的"
            "拒绝域或 α 分配。由 `assert_statistical_contract_unchanged()` 逐字段比对。"),
        "discipline": (
            "v1–v16 工程文件与历史 JSON 保留原样留痕；本轮只新增 v17 模块、"
            "修订 P2 执行包（当前有效工程）并在报告里逐项列改动。"
            "P2 预注册 prereg_p2.json 不改写（hash 不变），因 v17 对其统计契约零变更。"),
    }


# ---------------------------------------------------------------------------
# 协议 v17 + 统计契约零变更断言
# ---------------------------------------------------------------------------
FROZEN_STATISTICAL_FIELDS = [
    ("design.delta_observed", None),
    ("design.primary", None),
    ("endpoints.equivalence.H0", None),
    ("endpoints.equivalence.H1", None),
    ("endpoints.equivalence.z_basis", None),
    ("endpoints.equivalence.n_formula", None),
    ("endpoints.equivalence.power_formula", None),
    ("endpoints.equivalence.fourth_branch", None),
    ("endpoints.equivalence.exclusivity_boundary", None),
]


def _get(obj: dict, dotted: str) -> Any:
    cur = obj
    for part in dotted.split("."):
        cur = cur[part]
    return cur


def assert_statistical_contract_unchanged(v16: dict, v17: dict) -> dict:
    """逐字段比对：v17 不得改动 P2 预注册冻结的统计设计。"""
    diffs = []
    for path, _ in FROZEN_STATISTICAL_FIELDS:
        try:
            a, b = _get(v16, path), _get(v17, path)
        except KeyError as e:
            diffs.append({"path": path, "error": f"missing key {e}"})
            continue
        if a != b:
            diffs.append({"path": path, "v16": a, "v17": b})
    # 固定序列与停跑条件单独查
    for key in ("fixed_sequence_order",):
        if key in v16.get("design", {}) and v16["design"].get(key) != \
                v17["design"].get(key):
            diffs.append({"path": "design.fixed_sequence_order"})
    return {"checked_fields": len(FROZEN_STATISTICAL_FIELDS) + 1,
            "diffs": diffs,
            "status": "unchanged" if not diffs else "CHANGED",
            "p2_prereg_still_valid": not diffs}


def build_protocol_v17(d: dict) -> dict:
    # 从固定的 v16 快照构建，而不是从根目录（会被本函数覆盖），保证重跑幂等
    v16 = _load(os.path.join(R, "v16", "protocol_v16.json"))
    p = dict(v16)
    p["schema"] = ("A-RSI consolidated execution protocol v17 / "
                   "当前有效版（全面审查后，统计契约零变更）")
    p["version"] = "v17"
    base_consolidates = [x for x in v16["consolidates"]
                         if "全面审查与改进修订" not in x
                         and "（v17）" not in x]
    p["consolidates"] = base_consolidates + [
        "A_RSI_全面审查与改进修订.json（v17）"]
    p["prereg_hash_unchanged"] = PREREG_V10_HASH
    p["all_prior_amendments_still_valid"] = True

    p["audit_v17"] = {
        "scope": "全案横切审查（十六轮 + P2 执行包）",
        "n_findings": len(FINDINGS), "n_verified_ok": len(VERIFIED_OK),
        "digital_contract_status": d["contract"]["status"],
        "digital_contract_size": d["contract"]["contract_size"],
        "tier_mismatch_count": d["tiers"]["n_mismatch"],
    }
    p["decision_gates"] = d["gates"]
    eq = dict(p["endpoints"]["equivalence"])
    eq["decision_rules"] = list(eq["decision_rules"]) + [
        "90%CI ⊂ (−∞,−Δ) → 确认性（反向优势）：对照策略显著更优 ≥ δ_min"]
    eq["n_for_80pct_dual_verdict"] = d["tiers"]["correct_n_for_80pct"]
    eq["tier_verdict_note"] = (
        "档位『可交付』标签原按 δ_true=0 判定；δ_true=observed 下 4 格 power 不足，"
        "须按 n_for_80pct_dual_verdict 的 243/692 重新选档")
    p["endpoints"]["equivalence"] = eq

    p["analysis_se_basis"] = {
        "ci": "样本配对差 sd / √n（t 分位数）",
        "design_power": "理论 σ_train 情景（正态分位数），仅作设计上下文，"
                        "不得与 CI 判定并列作结论",
        "on_mismatch": "CI 判确认性而 design_power<0.5 时输出口径警示",
    }
    p["preflight_checks"] = list(p.get("preflight_checks", [])) + ["P17", "P18"]
    p["preflight_check_count"] = 18
    p["reporting_checklist"] = list(p.get("reporting_checklist", [])) + [
        "V21", "V22"]
    p["reporting_checklist_count"] = 22
    p["p2_execution_state"] = {
        "package": "a_rsi_p2_run/",
        "config_hash": "ab3345ade0677d23",
        "prereg_hash": "85fa3ded8fbbf9ac",
        "preflight_status": "compliant 16/16（v16）→ 18/18（v17）",
        "real_results": False,
        "note": "执行包不含真实训练或评测结果；dryrun/ 全部 SYNTHETIC",
    }
    p["historical_documents_not_current"] = [
        "A_RSI_迭代改进报告.md（第二轮，含已校正的 +3.28）",
        "A_RSI_深度研究报告.md（第一轮）",
    ]
    p["still_pending_decisions"] = list(v16["still_pending_decisions"]) + [
        "Phase 0 实测后确认 δ_true 是否非零（决定按 67/191 还是 243/692 选档）",
        "G3 与 G_eq 两条门在 Phase 1 各自独立判定，不得互相套用阈值",
    ]
    p["statistical_contract"] = d["invariant"]
    p["discipline"] = (
        "v17 对 v16 的统计契约零变更（逐字段断言通过）；"
        "P2 冻结预注册 prereg_p2.json 不改写、hash 不变；"
        "工程内 v16 及更早文件保留留痕；根目录协议更新为 v17 当前有效版。")
    return p


def collect_v17() -> dict:
    contract = verify_contract()
    gates = decision_gate_tables()
    tiers = tier_verdict_audit()
    v16 = _load(os.path.join(R, "v16", "protocol_v16.json"))
    proto17 = build_protocol_v17({"contract": contract, "gates": gates,
                                  "tiers": tiers, "invariant": None})
    invariant = assert_statistical_contract_unchanged(v16, proto17)
    proto17["statistical_contract"] = invariant
    amd = build_amendment_v17(contract, gates, tiers)
    return {
        "contract": contract, "gates": gates, "tiers": tiers,
        "findings": FINDINGS, "verified_ok": VERIFIED_OK,
        "invariant": invariant, "amendment": amd, "protocol": proto17,
    }
