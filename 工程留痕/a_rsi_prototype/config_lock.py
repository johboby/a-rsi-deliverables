"""A-RSI · 一手参数锁定与一致性检查（v10）

前四轮反复出现「同一参数两种口径」的问题（最典型：训练生成上限
4096 vs 8192）。本模块把 arXiv 一手页面确认过的设置收进**单一可信源**，
并提供两类检查：

  1. `validate_paper()` —— 论文配置内部自洽（配额和=400、ε>0、
     训练上限<评测上限、批次×响应数=3200、800 新题=2 次换池等）
  2. `check_experiment(cfg)` —— 任一原型实验配置相对论文一手设置的偏离清单，
     让每份结果自动带上「哪些是刻意偏离、哪些是不知情冲突」

来源均为 arXiv:2610.38568 一手页面（HTML §3.2 / §3.3 / §3.4 / §4 /
§6.3 / §7.1 / §7.2 / §20 / §23 / §26 / §27.3 / §31，PDF 第 1/13/14/30/31 页
与 Table 1 / 4 / 5，abs 页用户一手文本）。
编号体系：arXiv HTML 用数字 11–32；PDF/ar5iv 把 11–26 标为 Appendix A–P，
`SECTION_ALIASES` 给出对照，避免两套编号再次被当成矛盾。

第六轮（v5）：新增 `AFFILIATIONS`（编号 1–9 机构全称，一手来源为 PDF v1
第 1 页署名区 330 dpi 渲染后直读九个 logo）、`AUTHOR_AFFILIATION_IDS`
（20 位作者），以及 §14/§17/§27/§29/§32 的一手事实。

第七轮（v6）：从本地 PDF 逐字补读正文 §6/§7 与 Appendix F/G，新增
§6.1 自承、Table 4 完整数值、§6.3 四个计数、15,780/16,000 checker、
1,000 题审计的 ga/hr 排除、Eq.(6) 余量、pending 终止系数分叉与 16384
预算、「触发 ≠ 掌握」、9,999 次置换检验，以及 A−B≡1 的原型结构性审计。

第八轮（v7）：把 50 页 PDF 全部逐页提取，附录实际为 A–V 共 22 个。新增
Q.3 四个训练种子（唯一跨种子实测，sd 0.4635）、初始池 500 / 替换池 400、
S0=56.65 与 St=57.77 的层级、主增益 +3.27、Table 13 hr 五个并列歧义、
Appendix G 800+200 渲染审计、Table 18 格式落差、Q.3 动态重采样口径、
Appendix D 双流信号、Table 14 六行、控制器 n_min=3 结构性下界、
Appendix R/S/U/M/K/B 与 MM-Vet 数据集许可。`validate_paper()` 同步加入约束。

第九轮（v8）：首次核实官方项目页 seerray-lab.github.io/A-RSI 存在
（Code coming soon / Demo interactive），补读 PDF p24/25 的 Table 7/8/9/10，
核对项目页 8/8 汇总、Table 11 的 59%/80% 保留率、Vision-Zero 外部书目行，
并复核 export abs 的 v2 / Comments / Journal-ref / License 仍缺。`validate_paper()`
同步加入第九轮约束。

第十轮（P0 证据收口）：从用户提供的 abs 页全文闭合 20 位作者展开列表与四个
链接入口；首次访问 HTML 实验版（章节 1–32）；从本地 PDF p21 逐字取得
Vision-Zero 参考文献条目（ICLR 2026），**勘误前轮『该条目未取得』**；
确认 TeX Source 入口存在但 robots 禁止抓取；复核 13 条 arXiv 编号扫描。
`validate_paper()` 同步加入第十轮约束。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Fact:
    value: Any
    source: str            # 一手章节 / 表号
    status: str            # "confirmed" | "resolved" | "descriptive"
    note: str = ""


PAPER: dict[str, Fact] = {
    # ---- 训练循环（§3.2 / §27.3，本轮新裁决）----
    "train_response_limit": Fact(
        4096, "§3.2 / §27.3", "resolved",
        "每条 rollout 最多 4,096 token；前四轮『训练也用 8192』的推断作废"),
    "eval_response_limit": Fact(
        8192, "§26 / Table 2-4 表注", "confirmed",
        "主表与 Macro11 评测上限；同一组权重换更高预算再评测，不是重训"),
    "eval_4096_audit": Fact(
        True, "§7.1 / Appendix B(§12)", "confirmed",
        "长度审计是在 4096 下另跑评测，与训练预算是两件不同的事"),
    "rollouts_per_prompt": Fact(8, "§3.2 / §27.3", "confirmed", "m=8"),
    "train_temperature": Fact(1.0, "§3.2", "confirmed", "训练采样温度"),
    "train_top_p": Fact(1.0, "§3.2", "confirmed", "训练 top-p"),
    "eval_temperature": Fact(0.6, "§26", "confirmed", "评测每题单采样"),
    "eval_top_p": Fact(0.95, "§26", "confirmed", "评测 top-p"),
    "updates_per_window": Fact(100, "§27.3", "confirmed", "H=100 optimizer updates"),
    "fresh_optimizer_each_window": Fact(
        True, "§27.3", "confirmed", "每个窗口重置 optimizer 与 scheduler"),
    "learning_rate": Fact(1e-6, "§27.3", "confirmed", "constant"),
    "clip_threshold": Fact(0.2, "§27.3", "confirmed", "GRPO clipping"),
    "kl_penalty": Fact(False, "§27.3", "confirmed", "no KL penalty"),
    "prompt_groups_per_batch": Fact(8, "§27.3", "confirmed", "一个生成批次含 8 个提示组"),
    "optimizer_steps_per_batch": Fact(2, "§27.3", "confirmed", "每批次服务 2 个优化器步"),

    # ---- 检测器（Eq.3 / Eq.4 / §6.3）----
    "epsilon": Fact(
        1e-9, "§3.3（Eq.3 后）", "resolved",
        "『The numerical tolerance in Eq. (3) is ε=10−9』；前四轮『原文未给数值』作废"),
    "n_min": Fact(3, "§3.4 / Eq.4", "confirmed", "池内最小观察期"),
    "lag": Fact(2, "§3.4 / Eq.4", "confirmed", "ℓ=2"),
    "rho": Fact(0.85, "§3.4 / Eq.4", "confirmed", "信号保留阈值"),
    "eta": Fact(0.10, "§3.4 / Eq.4", "confirmed", "准确率上升阈值"),
    "accuracy_never_fires_alone": Fact(
        True, "§6.3", "confirmed", "『The accuracy condition never fires alone.』"),
    "u_is_pool_level": Fact(
        True, "§2", "confirmed",
        "U_w 是 pool-level diagnostic，不是 batch-level sampling 的替代品"),

    # ---- 奖励（§3.2 / §27.3 / Appendix B(§12)）----
    "lambda_fmt": Fact(0.1, "§27.3", "confirmed", "格式奖励系数"),
    "lambda_stop": Fact(0.3, "§27.3", "confirmed", "终止项系数"),
    "correctness_weight": Fact(1.0, "§27.3", "confirmed", "答案正确单位权重"),
    "truncation_penalty": Fact(
        -1.0, "Appendix B(§12)", "confirmed",
        "触及 token 上限记 -1；正常结束记 0。原型用 +0.3*terminated 参数化，"
        "两者相差常数，组内优势/极差不变"),
    "correctness_ranking_margin": Fact(
        0.6, "Appendix F(§16) / G(§17)", "confirmed",
        "固定系数下正确提交相对错误提交的最小排序裕量 1−0.1−0.3"),

    # ---- 池与配额（§4 / §27.3）----
    "initial_pool_size": Fact(500, "§4 / §27.3", "confirmed", ""),
    "replacement_pool_size": Fact(400, "§4 / §27.3", "confirmed", "B=400"),
    "family_quotas": Fact(
        {"geometry": 194, "chart": 131, "table": 54, "counting": 21},
        "§4 / §27.3", "confirmed", "固定 family 份额下随机抽"),
    "candidate_reservoir": Fact(16000, "§4 / §27.3", "confirmed", "16,000-task reservoir"),
    "fresh_tasks_main_run": Fact(800, "§5 / §10", "confirmed", "8 窗口主轨迹共 2 次换池"),

    # ---- §26 评测噪声基准（本轮新裁决，用作外部标尺）----
    "noise_ladder_scores": Fact(
        [54.74, 55.27, 54.45, 54.03], "§26 / Appendix P", "confirmed",
        "四条相同首窗数据与种子的 ladder-control 运行，4096 token"),
    "noise_ladder_range": Fact(1.25, "§26", "confirmed", "极差"),
    "noise_ladder_sd": Fact(0.52, "§26", "confirmed", "sample sd"),
    "noise_same_weights_eval_diff": Fact(
        0.17, "§26", "confirmed", "同一 S_t 权重两次评测 54.55 / 54.72"),
    "arms_trained_once": Fact(
        True, "§26 / §31", "confirmed", "『Each policy arm was trained once.』"),
    "no_replicated_uncertainty": Fact(
        True, "§26", "confirmed",
        "『These examples show variability but do not provide replicated "
        "uncertainty for each endpoint policy difference.』"),

    # ---- 主结果与审计（§5 / §7 / §19 / §23）----
    "macro11_start": Fact(57.77, "§5 / §10", "confirmed", "S_t"),
    "macro11_end": Fact(61.05, "§5 / §10", "confirmed", "S_32"),
    "format_corrected_gain": Fact(3.27, "§19 / Appendix B(§12)", "confirmed", ""),
    "a_rsi_budget_retention": Fact(0.80, "§7.1 / Figure 5", "confirmed", "4096→8192 保留约 80%"),
    "mm_zero_v5_gain_4096": Fact(4.18, "§7.1", "confirmed", "57.09 vs 52.91"),
    "mm_zero_v5_gain_8192": Fact(2.45, "§7.1", "confirmed", "保留 59%"),
    "independent_judge": Fact(
        (54.83, 59.54), "§7.1", "confirmed", "Qwen2.5-14B-Instruct 独立判官"),
    "trunc_rate_St": Fact(14.34, "§7.1", "confirmed", "跨 11 基准池化，22,042 项"),
    "trunc_rate_S32": Fact(4.16, "§7.1", "confirmed", "跨 11 基准池化，22,042 项"),
    "pooled_items": Fact(22042, "§7.1", "confirmed", ""),
    "audit_questions": Fact(1000, "§7.2 / Appendix H(§18)", "confirmed",
                            "5 组×200；11 基准 91×10+90=1000 的输出审计是同一抽样"),
    "injected_defects": Fact(4000, "§7.2 / Appendix G(§17)", "confirmed", "4 类×1000，全检出"),
    "checker_failures": Fact((220, 16000, 110), "§7.2", "confirmed",
                             "16000 次检查失败 220 次，涉 110 道选择题"),
    "smt_cases": Fact(321605, "Appendix G(§17)", "confirmed",
                      "生产检测器与规则匹配的阈值/初始化案例数"),
    "smt_scope": Fact(
        "specification only", "Appendix G(§17)", "confirmed",
        "『not verification of the full Python implementations or renderer』"),

    # ---- §20 机制（v3 建模依据）----
    "random_pool_truncated_pct": Fact(21.9, "§20", "confirmed", ""),
    "selected_pool_truncated_pct": Fact(17.0, "§20", "confirmed", ""),
    "length_advantage_corr": Fact(-0.31, "§20", "confirmed", ""),
    "geometry_truncated_4096_pct": Fact(39.0, "§20", "confirmed", ""),
    "lenient_vs_strict_tasks": Fact(317, "§20", "confirmed", "12,000 候选中 2.6%"),
    "lenient_vs_strict_pct": Fact(2.6, "§20", "confirmed", ""),
    "mc_geometry_subset": Fact(311, "§20", "confirmed", ""),
    "signal_tasks_per_window": Fact([209, 180, 189, 183], "§20", "confirmed",
                                    "随机池 4–8 窗口不饱和"),
    "pool_half_life_windows": Fact(3, "§23", "confirmed",
                                   "『the half-life of a 400-task pool is three windows』"),

    # ---- 结论边界（§23 / §31）----
    "detector_finds_best_time": Fact(
        False, "§23 (✗)", "confirmed",
        "作者明文列入不支持清单：『That the detector finds the best refresh time.』"),
    "selection_improves_benchmark": Fact(False, "§23 (✗)", "confirmed", ""),
    "prereg_endpoint_holds": Fact(False, "§23 (✗)", "confirmed",
                                  "No-Refresh 停止，Frontier−No-Refresh 无读数"),
    "reasoning_contribution_unquantified": Fact(
        True, "§19", "confirmed",
        "『does not quantify how much of the aggregate gain comes from improved reasoning』"),

    # ---- 第六轮：此前未读章节的一手证据 ----
    "candidates_generated": Fact(16000, "§27.2", "resolved",
        "离线一次生成 16,000，是生成规模，不是训练池/合格池规模"),
    "qualified_candidates": Fact(14482, "§27.2", "resolved",
        "经构造检查、歧义拒绝、新鲜度与污染筛查后的合格水库；"
        "前五轮把 16,000 直接写成『候选库规模』需收窄"),
    "replacement_pools_preconstructed": Fact(2, "§27.2", "resolved",
        "两条随机替换池预先构造、任务互不共享，各 400 题；"
        "随机刷新不是训练时临时重采样"),
    "template_library_frozen_before_grpo": Fact(
        True, "§27.1", "confirmed", "模板库在 GRPO 开始前固定，训练中不更新"),
    "diagnostic_ladders": Fact(6, "§27.4", "resolved",
        "不是四条：两条多跳几何各 5 层、平面几何 5 层、图表阅读 10 格、"
        "指代多跳 3 层、计数 3 层"),
    "ladder_tier_pass_rates": Fact(
        [0.94, 0.57, 0.32, 0.14, 0.07], "§27.4", "confirmed",
        "S_t 下一条多跳几何阶梯 tier 1–5 通过率，单调下降"),
    "controller_replay_logs": Fact(28, "§14", "resolved", "28 个独立训练日志"),
    "controller_replay_receipts": Fact(38, "§14 / §17", "resolved",
        "38 张控制器收据全部复现；重放是固定已观测 rollout 的一致性检查，不是重训"),
    "independent_solver_checked": Fact((508, 508), "§14", "resolved",
        "mv/ref/ca/tab/sc 五族 508/508 一致；199 ga + 93 hr 未独立求解，"
        "不能写成『所有 800 题均独立重算』"),
    "smt_valid_combinations": Fact(11935, "§17", "resolved",
        "难度控制器有效指针/探测计数组合"),
    "smt_properties": Fact(4, "§17", "confirmed",
        "Z3 检查的四项不变量：奖励排序保护、池内滞后比较、难度指针最多一步、跨池无重叠"),
    "training_stack": Fact(
        ("FSDP2", "colocated vLLM"), "§29", "resolved",
        "训练/生成基础设施；GPU 型号、节点数、GPU 小时、渲染器名称原文未给"),
    "local_reproduction_runs": Fact(
        [2.67, 4.05, 3.30], "§29", "resolved",
        "本地三轮继续训练相对基座的增益；但属同一连续轨迹的三个窗口，"
        "不是独立训练臂的重复估计"),
    "engineering_implicit_conditions": Fact(3, "§29", "resolved",
        "共享磁盘时间戳仅 1 秒分辨率且可能滞后；命令行参数必须加引号；"
        "基础端口 + 步长×分片数 < 65535。一个未加引号参数曾使深度反馈失效"),
    "checkpoint_frequency": Fact(
        "each accepted window", "§29", "resolved",
        "每个被接受的窗口后保存 checkpoint；格式/保留数/恢复语义未披露"),
    "qualitative_cases": Fact(10, "§32", "resolved",
        "10 个有利定性案例，其中 4 例指向视觉事实与计算链，而非仅格式改善"),
    "ladder_control_same_seed": Fact(
        True, "§26", "resolved",
        "原文『four ladder-control runs with identical first-window data and seed』——"
        "0.52 是同种子同首窗数据下控制器变体的离散度，**不是跨训练种子方差**；"
        "把它当训练臂标准误会低估所需样本数（v5 功效分析的核心前提）"),

    # ---- 元数据（用户提供的 abs 页一手文本 + PDF 一手核对）----
    "arxiv_subjects": Fact("cs.AI", "abs 页 Subjects", "resolved",
        "Artificial Intelligence (cs.AI)；前五轮『Subjects 待核对』闭合"),
    "arxiv_doi": Fact("10.48550/arXiv.2610.38568", "abs 页", "resolved", ""),
    "v1_submitted": Fact("Wed, 28 Oct 2026 10:03:42 UTC", "abs 页 Submission history",
                         "resolved", "13,832 KB；仅 v1，无 v2"),
    "pdf_pages": Fact(50, "PDF 一手", "resolved", "本地下载 PDF 核对"),
    "author_count": Fact(20, "abs 页 / PDF 署名页", "resolved", ""),

    # ---- 第七轮：正文 §6/§7 与 Appendix F/G 的一手补读 ----
    "sec6_1_self_admission": Fact(
        True, "§6.1 / PDF p13", "resolved",
        "『the first two realized random-refresh decisions coincide with a "
        "three-window schedule ... without establishing that the detector "
        "selects a better time than a fixed schedule』；固定窗口对照是正文自承缺口"),
    "table4_no_refresh_s32": Fact(
        None, "Table 4 / PDF p13", "resolved",
        "No-Refresh 在 S31 因 §28 健康门失败停跑，S32 为短横线；"
        "表注原文明确，印证 v5 E13『完整配对无读数』"),
    "table4_new_tasks": Fact(
        {"A-RSI": 800, "No-Refresh": 0, "Continuous": 3200,
         "Periodic": 1200, "Frontier": 800},
        "Table 4 / PDF p13", "resolved", "到 S32 的新题数"),
    "sec6_3_qwen_retention": Fact(
        0.8398, "§6.3 / PDF p14", "resolved",
        "Qwen 第二替换池 181→152，acc +6.59；A-RSI 请求替换"),
    "sec6_3_mimo_retention": Fact(
        0.9868, "§6.3 / PDF p14", "resolved",
        "MiMo 第二替换池 152→150，acc +6.63；A-RSI 保留；"
        "原文『A fixed three-window schedule would replace both』"),
    "production_checker": Fact(
        (15780, 16000), "§7.1 / Appendix G / PDF p14,31", "resolved",
        "生产 checker 通过 15,780/16,000；220 失败 = 110 道选择题 × 2 变体"),
    "candidate_checker": Fact(
        (16000, 16000), "Appendix G / PDF p31", "resolved",
        "要求完整 terminal option 的候选 checker 全通过"),
    "logged_choice_responses": Fact(
        (3760, 16000), "Appendix G / PDF p31", "resolved",
        "五个被接受窗口重打分；候选只改 1 个分数；"
        "『parser vulnerability without establishing widespread exploitation』"),
    "independent_audit_exclusions": Fact(
        ("ga", "hr"), "Appendix F / PDF p30", "resolved",
        "1000 题独立审计只含 mv/ref/ca/tab/sc 各 200；"
        "ga 与 hr 明确『outside this finite audit』"),
    "eq6_margin": Fact(
        0.6, "Eq.(6) / Appendix F / PDF p30", "resolved",
        "1 − λ_fmt − λ_stop = 1 − 0.1 − 0.3 = 0.6"),
    "pending_termination_fork": Fact(
        True, "Appendix G / PDF p31", "resolved",
        "前瞻性匹配训练分叉：共同 checkpoint ± λ_stop、同池/同更新数/"
        "1000 题固定评测框、8192 与 16384 token；"
        "『training results are pending and are not included in the reported outcomes』"),
    "eval_budget_16384": Fact(
        16384, "Appendix G / PDF p31", "resolved",
        "第三档评测预算；前六轮只处理 4096 训练 / 8192 评测"),
    "detector_not_mastery": Fact(
        True, "Appendix G / PDF p31", "resolved",
        "『firing implies at least 80% accuracy』的否定可满足；"
        "零准确率零信号会触发、信号坍缩伴随准确率下降也会触发；"
        "『the specified refresh condition, not mastery』"),
    "difficulty_permutation": Fact(
        {"n_tasks": 600, "draws": 9999,
         "spearman": [-0.591, -0.515, -0.124, -0.239],
         "referring_charts_adjusted_p": 0.3364,
         "S5_accuracy": 0.0139, "S5_truncation": 0.8889},
        "Appendix G / PDF p31", "resolved",
        "四轴置换检验；三条趋势通过、referring charts 不通过；"
        "原文『do not establish a causal effect of hops』"),
    "pdf_arxiv_ids_explicit": Fact(
        13, "PDF 全文扫描 / 一手", "resolved",
        "PDF 里以 arXiv:xxxx.xxxxx 形式印出的编号共 13 个（含本文自己）；"
        "R-Zero / L1 / Reasoning Gym / ThinkLite-VL / DeepSeek-R1 / Vision-Zero "
        "的编号来自外部 abs 或期刊页核实，**不是论文原文**"),
    "prototype_AB_identity": Fact(
        True, "v6 结构性审计", "resolved",
        "v1–v5 的 V4Config 里 A−B≡1，λ_fmt/λ_stop 对组内方差、U_w、"
        "学习增益完全无影响；v6 把 λ_stop 接到 dynamic group survival 后才可测"),

    # ---- 第八轮：PDF 50 页全文逐页闭合 ----
    "q3_plateau_seeds": Fact(
        [0.45, -0.27, -0.38, -0.63], "Appendix Q.3 / PDF p42", "resolved",
        "『another 300 steps on the same pool changed the benchmark average by "
        "+0.45, −0.27, −0.38, and −0.63 across four training seeds』——"
        "论文里唯一的跨训练种子实测；样本 sd 0.4635，95% CI [0.263, 1.728]。"
        "**推翻前七轮『论文从未给出 σ_train』**：这是量级锚点，但不是主训练臂终点方差；"
        "Appendix P 明确现有重复不估计每个策略的跨种子不确定性"),
    "app_p_ladder_sd": Fact(
        0.52, "Appendix P / PDF p40", "resolved",
        "四条 ladder-control 运行 54.74/55.27/54.45/54.03，原文 "
        "『identical first-window data and seed』——同种子控制器变体离散度，"
        "不是跨训练种子方差；另有 decoding-only 差 0.17、共享哈希对差 1.46"),
    "initial_pool_size": Fact(
        500, "§4 / Q.3 / PDF p10,42", "resolved",
        "『The old pool contains 500 tasks』；204 geometry + 296 chart；"
        "342 题 model-rewritten wording、117 原题、41 回退；"
        "两题后来被识别为 MathVerse 配置同构；与 16,000 题库分离。"
        "**前七轮一律按 400 处理，需修正**"),
    "replacement_pool_size": Fact(
        400, "§4 / Q.3 / PDF p10,42-43", "resolved",
        "每次刷新整池换成 400 道未用题；配额 k=(194,131,54,21)；"
        "Table 12 注明『Pool replacement also changes pool size from 500 to 400 tasks』"),
    "baseline_S0": Fact(
        56.65, "Table 2 / PDF p11", "resolved",
        "S0 是公开基座；前七轮把 57.77 当作公开基线是错的"),
    "baseline_St": Fact(
        57.77, "§4 / §5.2 / PDF p10,12", "resolved",
        "St = old pool 上 100 GRPO updates 后的初始化 checkpoint；"
        "摘要 57.77→61.05 从 St 起算"),
    "gain_from_St": Fact(
        3.27, "Table 16 / Appendix C / PDF p27,30", "resolved",
        "论文 Table 16 写 +3.27，差值在舍入前算；61.05−57.77=3.28 是舍入后差值。"
        "**前七轮统一写 +3.28，按论文口径改为 +3.27**"),
    "gain_from_S0": Fact(
        4.40, "Table 16 / PDF p30", "resolved",
        "Qwen S0 Primary 总增益 +4.40 = −0.75 + 5.15"),
    "table11_arsi_s32": Fact(
        58.16, "Appendix B Table 11 / PDF p26", "resolved",
        "MM-Zero 复现口径下 A-RSI S32 = 58.16；与主表 format-corrected 61.05 "
        "不是同一评分口径，不能混用。Table 11 另有 Base 52.91→54.91、"
        "MM-Zero v5 57.09→57.37，A-RSI 截断 6.82%→3.44%"),
    "table13_hr": Fact(
        (1922, 1927), "Appendix D Table 13 / PDF p28", "resolved",
        "hr 组 5 个『ties for third highest』并列歧义；"
        "『the pipeline cannot be described as guaranteeing zero label ambiguity』。"
        "全库另有 mv 3,881/3,881、ref 1,568/1,568、tab/sc/ca 4,580/4,580、ga 150/150 抽样"),
    "app_g_render_audit": Fact(
        {"exact_whole_image": 800, "plot_region": 200,
         "referring_whole_image": (0, 200), "ocr": (192, 200),
         "defects_injected": 4000, "ambiguity_injections": 1321},
        "Appendix G / PDF p32", "resolved",
        "『800 exact whole-image reproductions plus 200 plot-region and key-text "
        "checks, not 1,000 exact whole-image reproductions』"),
    "table18_format_gap": Fact(
        {"Qwen": (5.10, 4.70), "MiMo": (13.90, 1.30)},
        "Appendix H Table 18 / PDF p33", "resolved",
        "原始答案匹配 → 格式校正；MiMo 落差 12.6 分，说明答案提取与正确性必须分开"),
    "appendix_range": Fact(
        ("A", "V", 22), "Contents / PDF p2-3", "resolved",
        "附录实际是 A–V 共 22 个；前七轮只覆盖到 P/Q"),
    "q3_dynamic_resampling": Fact(
        True, "Appendix Q.3 / PDF p42", "resolved",
        "『Dynamic resampling checks variance in correctness plus termination reward "
        "and excludes the format term, with at most six resampling rounds. "
        "The final optimization reward and logged advantages include all three "
        "terms. The detector reads those logged advantages after resampling.』"
        "——v4 P1 用含 format 的 full_rewards 方差，口径不一致"),
    "app_d_dual_stream": Fact(
        {"full": (196, 163, 0.8316), "correctness": (166, 155, 0.934),
         "d_acc": 0.0946875},
        "Appendix D / PDF p28-29", "resolved",
        "完整流触发、仅 correctness variation 不触发；"
        "『the second refresh therefore depends on auxiliary-reward variation "
        "being included in the signal』"),
    "table14": Fact(
        6, "Appendix D Table 14 / PDF p29", "resolved",
        "六个池阶段全表：Qwen (239→195,+7.00) (196→163,+9.47) (181→152,+6.59)；"
        "MiMo (245→153,+14.28) (199→143,+14.50) (152→150,+6.63)；"
        "『The accuracy condition never fires alone』，MiMo 前两次双条件满足"),
    "controller_settings": Fact(
        {"lag": 2, "n_min": 3, "rho": 0.85, "eta": 0.10, "epsilon": 1e-9,
         "H": 100, "m": 8, "batches": 50, "responses": 3200},
        "Appendix Q.4 / PDF p43", "resolved",
        "『a normal refresh cannot fire before nmin windows』——"
        "**首次可判定在窗口 3，恰等于固定三窗口首次换池点**；"
        "每窗 100 updates、8 rollouts、4096 响应上限、50 batches、3200 响应；"
        "FSDP2 + colocated vLLM、lr 1e-6、clip 0.2、无 KL"),
    "app_r_health_gate": Fact(
        {"min_updates": 97, "weight_threshold": 3.69e-5,
         "zero_test_set_accesses": 0},
        "Appendix R / PDF p43", "resolved",
        "≥97/100 有限非零梯度；权重中位相对变化阈值 3.69e−5；"
        "六个连续 batch 含零优势组即中止；"
        "『An independent checker ... recorded zero test-set accesses』"),
    "app_u_timing_quote": Fact(
        True, "Appendix U / PDF p45", "resolved",
        "『Without a random-refresh control on a fixed three-window schedule, "
        "the contribution of history-dependent timing remains entangled with "
        "the use of fresh tasks』；同一节还写 each arm trained once / no 16k evaluation"),
    "table26_not_supported": Fact(
        10, "Appendix M Table 26 / PDF p38", "resolved",
        "✗ 含『detector finds the best refresh time』『+0.40 establishes a "
        "detector-timing advantage』『any significant improvement』"
        "『open-ended recursive self-improvement』等；"
        "✓ 含 half-life of a 400-task pool is three windows、4.09 vs 0.90 points/thousand tasks"),
    "table20_evolution": Fact(
        {"v1": "300 行 / 控制器挑层 / 每 2 窗 / ≥99/100",
         "v2": "每窗 400 新题 / frontier / 每窗 / ≥99/100",
         "v3": "400 题检测器触发才换 / 随机固定族配额 / 日志检测器 / 难度层仅诊断 / ≥97/100"},
        "Appendix K Table 20 / PDF p35", "resolved",
        "frontier 三次输给随机；Table 22 给出『Most curriculum gains were "
        "termination effects』（Uniform−state-selected +0.74→+0.08、"
        "Tool-assisted−plain +1.26→−0.13，16k 重生成）"),
    "practical_recommendation": Fact(
        True, "Appendix B / PDF p27", "resolved",
        "『Zero-data self-improvement results should report, at a minimum, the base "
        "model at the same relaxed limit, the truncation rate of every model, and "
        "the gain at two or more limits. A gain that falls sharply with the limit "
        "is partly a gain in finishing.』"),
    "mmvet_license": Fact(
        True, "Acknowledgments / PDF p23", "resolved",
        "『This work uses the MM-Vet dataset, licensed under CC BY-NC 4.0, "
        "solely for non-commercial academic evaluation』——"
        "**数据集许可，不是论文许可**，不能用来闭合 abs 页 License 字段"),

    # ---- 第九轮：官方项目页 + PDF p24/25 补读 + 元数据复核 ----
    "project_page": Fact(
        "https://seerray-lab.github.io/A-RSI", "官方项目页（第九轮首次核实）",
        "resolved",
        "页面确实存在；前八轮『不能断言存在，也不能断言不存在』作废。"
        "导航原文 'Paper arXiv Code coming soon Demo interactive'；"
        "作者编号 1–9 / Equal contribution / Project lead / Corresponding authors"),
    "project_page_code_status": Fact(
        "Code coming soon", "官方项目页", "resolved",
        "代码标注即将放出，尚无公开仓库内容；Demo interactive 可用"),
    "project_page_self_limits": Fact(
        {
            "shows": ("once the training log says a pool is spent, random fresh "
                      "tasks keep the loop climbing"),
            "does_not_show": ("that the log picks a better moment than a fixed "
                              "schedule"),
            "combined": ("One training run per policy. Replacement also shrinks "
                         "the active pool from 500 to 400 tasks, so +2.05 is "
                         "evidence for the combined policy, not for freshness alone."),
            "timing": ("Both executed refreshes came after three windows, where "
                       "a three-window schedule would also refresh."),
            "n_min_demo": "Window 1 of at least 3 on this pool, too early to decide.",
            "blind": "Shown to you; the controller never sees it.",
            "eight_of_eight": "8 / 8 tested replacement-selection rules scored below a random draw",
        },
        "官方项目页", "resolved",
        "官方给第八轮 E24 的三因素混淆与 n_min=3 结构性批评独立背书"),
    "project_page_sequence": Fact(
        {"St": 57.77, "S11": 58.08, "S12": 58.25, "S13": 58.75,
         "S21": 59.84, "S22": 60.12, "S23": 60.40,
         "S31": 60.24, "S32": 61.05},
        "官方项目页 / Table 2", "resolved",
        "Pool 1 · old · 500 tasks；Uw=239；'85% of w1 = 203'；"
        "'Lit = Uw: distinct logged prompts whose 8 rollouts got different rewards'"),
    "table7": Fact(
        {
            "St": (57.77, 54.83, 14.34, "WATCH"),
            "Frontier": (59.59, 1.82, 800, 2.28, 58.19, 8.14, "OK"),
            "Periodic": (59.89, 2.12, 1200, 1.77, 58.40, 10.33, "OK"),
            "Continuous": (60.64, 2.87, 3200, 0.90, 59.12, 8.44, "OK"),
            "A-RSI": (61.05, 3.27, 800, 4.09, 59.54, 4.16, "OK"),
            "No-Refresh": "Halted at S31",
        },
        "Appendix A Table 7 / PDF p24", "resolved",
        "LJ 用 Qwen2.5-14B-Instruct；截断率 pooled over 22,042 items；"
        "sentinel 用 114 个保留 yes/no 题；括号是相对 St 的增益。"
        "**中文二手的 14.34%→4.16%、LJ 54.83→59.54、+3.27 一手锚点**"),
    "table8": Fact(
        {"Geometry": (3.64, -13.84), "Chart": (2.03, -0.88),
         "Table": (2.03, -7.20), "Counting": (6.94, -10.74)},
        "Appendix A Table 8 / PDF p24", "resolved",
        "四类视觉类型 St→A-RSI 的准确率变化与截断率变化（pp）；"
        "science MC sets 无视觉类型标注被排除"),
    "table10": Fact(
        [(-2.63, -2.60), (-1.90, -1.95), (-2.40, -2.37),
         (-0.82, -0.90), (-0.48, -0.58), (-0.05, -0.01),
         (-1.19, -1.26), (-1.45, -1.40)],
        "Appendix A.4 Table 10 / PDF p25", "resolved",
        "八行 (Accuracy, Stable) 差值；descriptive single-run estimates；"
        "前两块共享 every-window random control"),
    "table5_eight": Fact(
        8, "§6.2 Table 5 / PDF p13 与项目页", "resolved",
        "七个 four-window 变体（−2.63/−1.90/−2.40/−0.82/−0.48/−0.05/−1.19）"
        "+ Frontier（−1.45）= 8/8 低于各自随机对照，项目页汇总属实"),
    "appendix_a2_a3_quotes": Fact(
        {
            "a2": ("This comparison evaluates the complete refresh intervention, "
                   "including replacing the original pool with a newly constructed "
                   "pool; it does not isolate freshness from every difference in "
                   "pool composition."),
            "a3": ("Those observed actions coincide with a fixed three-window "
                   "schedule. Consequently, the existing trajectory does not "
                   "establish an advantage of history-dependent timing over that "
                   "schedule."),
        },
        "Appendix A.2 / A.3 / PDF p24-25", "resolved",
        "一手自承：+2.05 不隔离 freshness；三窗口重合不证明选时优势"),
    "vision_zero_bibliography": Fact(
        {"title": "Vision-Zero: Scalable VLM Self-Improvement via Strategic Gamified Self-Play",
         "arxiv": "2509.25541", "date": "2025-09-29",
         "code": "https://github.com/wangqinsi1/Vision-Zero"},
        "arXiv abs / 腾讯新闻（外部一手）", "partial",
        "外部书目行已取得；**A-RSI 论文 References 里的独立条目仍未取得**，"
        "不能据此断言该文被正式引用"),
    "arxiv_metadata_recheck": Fact(
        {"versions": "仅 v1", "doi": "10.48550/arXiv.2610.38568",
         "absent": ["v2", "Comments", "Journal-ref", "License / view license",
                    "Authors 展开列表", "会议 venue"]},
        "export.arxiv.org/abs/2610.38568v1（第九轮复核）", "partial",
        "DOI 注册状态两种抓取口径不一致（搜索索引片段有 'pending registration'，"
        "直接抓取正文未显示）；仍只能写『原页抓取未显示』，不能判空"),
    "table11_retention": Fact(
        {"MM-Zero v5": 0.5885, "A-RSI S32": 0.7966,
         "base_gain_without_training": 2.00},
        "Appendix B Table 11 / PDF p26（第九轮一手重算）", "resolved",
        "相对同一输出预算下未训练 base：MM-Zero 4.18→2.45（59%）、"
        "A-RSI 4.08→3.25（80%）；未训练基座 4096→8192 白拿 +2.00"),

    # ---- 第十轮：P0 证据收口（用户提供 abs 页全文 + HTML 实验版 + 本地 PDF p21）----
    "abs_page_authors_expanded": Fact(
        ["Yu Liu", "Youxing Li", "Yuedong Tan", "Zhiwei Yang", "Zihan Su",
         "Hanqi Feng", "Shaojie Zhang", "Libin Liao", "Zihao Wan",
         "Chenxu Wu", "Cong Cao", "Fangfang Yuan", "Yanbing Liu",
         "Ziheng Chen", "Pei Fu", "Radu Timofte", "Zongwei Wu",
         "Nicu Sebe", "Barnabas Poczos", "Jian Luan"],
        "arXiv abs 页（用户提供的一手全文，第十轮）", "resolved",
        "20 位作者全名展开列表；第九轮 export abs 抓取『Authors 展开列表未显示』"
        "由此闭合。提交人 Youxing Li Rick；仅 v1（2026-10-28 10:03:42 UTC, 13,832 KB）"),
    "abs_page_links": Fact(
        {"view_license": "链接存在，许可类型未给出",
         "tex_source": "TeX Source 入口存在",
         "html_experimental": "HTML (experimental) 入口存在且已验证可访问",
         "endorsers": "『Which authors of this paper are endorsers?』链接存在，具体名单未取得"},
        "arXiv abs 页（用户提供的一手全文，第十轮）", "partial",
        "**链接存在 ≠ 内容可取**；view license 的目标 URL / 许可名称仍缺，"
        "不能判空也不能据此断定论文 License；endorsers 仍无名单"),
    "vision_zero_reference_entry": Fact(
        ("Qinsi Wang, Bo Liu, Tianyi Zhou, Jing Shi, Yueqian Lin, Yiran Chen, "
         "Hai Helen Li, Kun Wan, and Wentian Zhao. Vision-Zero: Scalable VLM "
         "self-improvement via strategic gamified self-play. In International "
         "Conference on Learning Representations, 2026. URL "
         "https://arxiv.org/abs/2509.25541."),
        "PDF p21 References 与 HTML 版 References（第十轮逐字取得）", "resolved",
        "**勘误**：第七/九轮写『论文 References 里的 Vision-Zero 独立条目仍未取得』"
        "是错的——条目一直印在 PDF p21，只是用 URL 而非 'arXiv preprint arXiv:...' 格式，"
        "故按 arXiv 编号扫描时漏掉。ICLR 2026 是 **Vision-Zero 的 venue，不是 A-RSI 的**"),
    "html_experimental": Fact(
        {"accessible": True, "sections": 32,
         "first": "1 Introduction", "last": "32 Additional Qualitative Case Studies",
         "notable": ["19 Audit: Is Our Own Gain Real?",
                     "20 Why Random Wins: Mechanisms",
                     "31 Limitations"]},
        "https://arxiv.org/html/2610.38568v1（第十轮首次访问）", "resolved",
        "全文 HTML 实验版可访问，章节 1–32 完整；作者机构仅上标编号 1–9，"
        "**无机构名称列表**；除 Acknowledgments 的 MM-Vet CC BY-NC 4.0 外无页面级许可声明"),
    "tex_source_robots": Fact(
        {"entry_exists": True, "content_accessible": False,
         "reason": "该站点的 robots 协议禁止抓取"},
        "https://arxiv.org/e-print/2610.38568v1（第十轮尝试）", "partial",
        "TeX Source 入口存在但内容抓取被 robots 拒绝；"
        "第九轮『源码入口被 robots 拦截』应精确改为『入口存在、内容不可取』"),
    "arxiv_number_scan": Fact(
        ["1912.01588", "2010.03934", "2203.14465", "2402.03300", "2503.14476",
         "2503.20783", "2504.09710", "2505.03335", "2505.14970", "2505.19641",
         "2505.22954", "2603.09206", "2610.38568"],
        "本地 50 页 PDF 全文扫描（第十轮复核）", "resolved",
        "以 'arXiv:编号' 形式印出的共 13 个（含本文自己）；"
        "**Vision-Zero 2509.25541 不在此表**，因为 PDF 用 URL 形式给出——"
        "这正是前轮漏掉该条目的技术原因"),
}

# 编号 1–9 → 机构全称。**一手来源**：本地下载 arXiv PDF v1，渲染第 1 页署名区
# （330 dpi），直接读取九个机构 logo 中的文字。此前五轮因只抓 HTML 文本层、
# 未渲染 PDF 图片而判为「未取得」，本轮闭合。
# 交叉验证：作者上标与机构性质自洽（Ziheng Chen^{7,8} ↔ MPI-IS/Trento、
# Barnabas Poczos^{6} ↔ CMU、Zihan Su^{5} ↔ Harvard、Radu Timofte^{3} ↔ Würzburg）。
AFFILIATIONS: dict[int, str] = {
    1: "中国科学院信息工程研究所 (Institute of Information Engineering, CAS)",
    2: "香港中文大学 (The Chinese University of Hong Kong)",
    3: "维尔茨堡大学 (Universität Würzburg)",
    4: "小米 (Xiaomi)",
    5: "哈佛大学 (Harvard University)",
    6: "卡内基梅隆大学 (Carnegie Mellon University)",
    7: "马克斯·普朗克智能系统研究所 (Max Planck Institute for Intelligent Systems)",
    8: "特伦托大学 (Università di Trento)",
    9: "西安交通大学 (Xi'an Jiaotong University)",
}

AUTHOR_AFFILIATION_IDS: dict[str, tuple[int, ...]] = {
    "Yu Liu": (1, 4), "Youxing Li": (2,), "Yuedong Tan": (3,),
    "Zhiwei Yang": (1, 4), "Zihan Su": (5,), "Hanqi Feng": (6,),
    "Shaojie Zhang": (4,), "Libin Liao": (9,), "Zihao Wan": (9,),
    "Chenxu Wu": (9,), "Cong Cao": (1,), "Fangfang Yuan": (1,),
    "Yanbing Liu": (1,), "Ziheng Chen": (7, 8), "Pei Fu": (4,),
    "Radu Timofte": (3,), "Zongwei Wu": (3,), "Nicu Sebe": (8,),
    "Barnabas Poczos": (6,), "Jian Luan": (4,),
}

# arXiv HTML 数字编号 ↔ PDF/ar5iv 字母附录编号（同一批章节的两种标签）
SECTION_ALIASES: dict[str, str] = {
    "11": "Appendix A", "12": "Appendix B", "13": "Appendix C",
    "14": "Appendix D", "15": "Appendix E", "16": "Appendix F",
    "17": "Appendix G", "18": "Appendix H", "19": "Appendix I",
    "20": "Appendix J", "21": "Appendix K", "22": "Appendix L",
    "23": "Appendix M", "24": "Appendix N", "25": "Appendix O",
    "26": "Appendix P",
}

SECTION_TITLES: dict[str, str] = {
    "11": "Supplementary Eleven-Benchmark Policy Comparisons",
    "12": "Supplementary Reward and Length-Budget Audits",
    "13": "Supplementary Fresh-Pool Training Comparison",
    "14": "Independent Training-Pool Checks and Controller Replay",
    "15": "Full-Suite Output Decomposition",
    "16": "Generated-Task and Reward-Check Protocols",
    "17": "Adversarial Checks and Machine-Checked Specification Properties",
    "18": "Outcome-Independent 1,000-Question Output Audit",
    "19": "Audit: Is Our Own Gain Real?",
    "20": "Why Random Wins: Mechanisms",
    "21": "Evidence from Earlier Stages",
    "22": "Supplementary MiMo Results",
    "23": "What the Evidence Does and Does Not Support",
    "24": "Scores by Model State",
    "25": "Per-Benchmark Results at S32",
    "26": "Evaluation Protocol and Noise Analysis",
    "27": "Task Construction and Training Details",
    "27.3": "Initial pool and optimization",
    "28": "Training Health Gate",
    "29": "Engineering Notes",
    "30": "Further Documented Issues in the MM-Zero Reproduction",
    "31": "Limitations",
    "32": "Additional Qualitative Case Studies",
}


def validate_paper() -> list[str]:
    """论文配置内部一致性；返回问题清单（空 = 全过）。"""
    problems: list[str] = []
    q = PAPER["family_quotas"].value
    if sum(q.values()) != PAPER["replacement_pool_size"].value:
        problems.append("配额之和 != 替换池规模 400")
    if not (PAPER["epsilon"].value > 0):
        problems.append("ε 必须 > 0")
    if not (PAPER["train_response_limit"].value
            < PAPER["eval_response_limit"].value):
        problems.append("训练响应上限应小于主表评测上限")
    batches = (PAPER["updates_per_window"].value
               // PAPER["optimizer_steps_per_batch"].value)
    responses = (batches * PAPER["prompt_groups_per_batch"].value
                 * PAPER["rollouts_per_prompt"].value)
    if responses != 3200:
        problems.append(f"每窗口响应数应为 3200，实算 {responses}")
    if (PAPER["fresh_tasks_main_run"].value
            != 2 * PAPER["replacement_pool_size"].value):
        problems.append("800 新题应等于 2 次换池 × 400")
    ladder = PAPER["noise_ladder_scores"].value
    if abs((max(ladder) - min(ladder)) - PAPER["noise_ladder_range"].value) > 0.011:
        problems.append("ladder 极差与 §26 的 1.25 不符")
    raw_gain = PAPER["macro11_end"].value - PAPER["macro11_start"].value
    # 原始增益 3.28 与格式校正后 +3.27 是**两个不同口径**，差 0.01 属正常
    if abs(raw_gain - 3.28) > 1e-9:
        problems.append("61.05−57.77 应为 3.28")
    if abs(PAPER["format_corrected_gain"].value - raw_gain) > 0.02:
        problems.append("格式校正增益 3.27 与原始 3.28 相差过大")
    if (PAPER["mm_zero_v5_gain_8192"].value
            / PAPER["mm_zero_v5_gain_4096"].value) < 0.58:
        problems.append("MM-Zero v5 保留比例应约 59%")
    # 第六轮新增约束
    if PAPER["qualified_candidates"].value > PAPER["candidates_generated"].value:
        problems.append("合格候选不能超过生成量")
    if PAPER["replacement_pool_size"].value * PAPER["replacement_pools_preconstructed"].value != 800:
        problems.append("两条预构造 400 题池应合计 800 题")
    if len(AFFILIATIONS) != 9 or sorted(AFFILIATIONS) != list(range(1, 10)):
        problems.append("机构映射必须恰好覆盖编号 1–9")
    if len(AUTHOR_AFFILIATION_IDS) != PAPER["author_count"].value:
        problems.append("作者→编号映射数量应等于作者数 20")
    for author, ids in AUTHOR_AFFILIATION_IDS.items():
        if any(i not in AFFILIATIONS for i in ids):
            problems.append(f"{author} 的机构编号越界")
    a, b = PAPER["independent_solver_checked"].value
    if a != b:
        problems.append("独立求解一致性应为 508/508")
    if PAPER["diagnostic_ladders"].value != 6:
        problems.append("§27.4 诊断阶梯应为六条而非四条")
    # 第七轮新增约束
    a, b = PAPER["production_checker"].value
    c, d = PAPER["candidate_checker"].value
    if a + 220 != b or c != d or c != b:
        problems.append("生产/候选 checker 的 220 失败与 16,000 总数不自洽")
    if PAPER["table4_new_tasks"].value["A-RSI"] != 800:
        problems.append("Table 4 A-RSI 新题数应为 800")
    if PAPER["table4_no_refresh_s32"].value is not None:
        problems.append("Table 4 No-Refresh S32 应为短横线（None）")
    if PAPER["eval_budget_16384"].value != 16384:
        problems.append("第三档评测预算应为 16384")
    if abs(PAPER["eq6_margin"].value - (1 - 0.1 - 0.3)) > 1e-12:
        problems.append("Eq.(6) 奖励排序余量应为 0.6")
    p = PAPER["difficulty_permutation"].value
    if p["draws"] != 9999 or len(p["spearman"]) != 4:
        problems.append("Appendix G 置换检验应为 9,999 draws / 四轴")
    # 第八轮新增约束
    if PAPER["initial_pool_size"].value != 500 or PAPER["replacement_pool_size"].value != 400:
        problems.append("初始池 500 / 替换池 400 的口径被破坏")
    if not (PAPER["baseline_S0"].value < PAPER["baseline_St"].value < 61.05):
        problems.append("S0 < St < S32 的基线层级不成立")
    if PAPER["gain_from_St"].value != 3.27:
        problems.append("主增益应为 +3.27（Table 16 舍入前口径）")
    a, b = PAPER["table13_hr"].value
    if a + 5 != b:
        problems.append("Table 13 hr 的 1,922/1,927 与 5 个并列歧义不自洽")
    g = PAPER["app_g_render_audit"].value
    if g["exact_whole_image"] + g["plot_region"] != 1000:
        problems.append("Appendix G 应为 800 整图 + 200 plot-region = 1,000")
    if PAPER["appendix_range"].value[2] != 22:
        problems.append("附录应为 A–V 共 22 个")
    cs = PAPER["controller_settings"].value
    if cs["n_min"] != 3 or cs["lag"] != 2:
        problems.append("控制器 n_min=3 / lag=2 是结构性下界的依据")
    ds = PAPER["app_d_dual_stream"].value
    if not (ds["full"][1] <= 0.85 * ds["full"][0]
            and ds["correctness"][1] > 0.85 * ds["correctness"][0]):
        problems.append("Appendix D 双流触发关系不自洽")
    # 第九轮新增约束
    t7 = PAPER["table7"].value
    if t7["A-RSI"][1] != 3.27 or t7["A-RSI"][5] != 4.16:
        problems.append("Table 7 的 A-RSI +3.27 / 截断 4.16% 被破坏")
    if t7["St"][2] != 14.34 or t7["St"][1] != 54.83:
        problems.append("Table 7 的 St 截断 14.34% / LJ 54.83 被破坏")
    if PAPER["table5_eight"].value != 8 or len(PAPER["table10"].value) != 8:
        problems.append("8/8 选题规则与 Table 10 八行不自洽")
    if PAPER["project_page_code_status"].value != "Code coming soon":
        problems.append("项目页代码状态应为 Code coming soon")
    lim = PAPER["project_page_self_limits"].value
    if "combined policy" not in lim["combined"] or "at least 3" not in lim["n_min_demo"]:
        problems.append("项目页自我限定原句被破坏")
    seq = PAPER["project_page_sequence"].value
    if not (seq["St"] < seq["S11"] < seq["S32"]):
        problems.append("项目页 S11–S32 序列不自洽")
    ret = PAPER["table11_retention"].value
    if not (0.58 < ret["MM-Zero v5"] < 0.60 and 0.79 < ret["A-RSI S32"] < 0.81):
        problems.append("Table 11 的 59% / 80% 保留率不自洽")
    # 第十轮新增约束
    vz = PAPER["vision_zero_reference_entry"].value
    if not ("2509.25541" in vz and "International Conference on Learning Representations, 2026" in vz):
        problems.append("Vision-Zero 参考文献条目被破坏（ICLR 2026 / arXiv URL）")
    if len(PAPER["abs_page_authors_expanded"].value) != 20:
        problems.append("abs 页展开作者应为 20 位")
    links = PAPER["abs_page_links"].value
    if not all(k in links for k in ("view_license", "tex_source",
                                    "html_experimental", "endorsers")):
        problems.append("abs 页四个链接入口不完整")
    if not (PAPER["html_experimental"].value["sections"] == 32
            and PAPER["html_experimental"].value["accessible"]):
        problems.append("HTML 实验版 32 章 / 可访问状态被破坏")
    if not (PAPER["tex_source_robots"].value["entry_exists"]
            and not PAPER["tex_source_robots"].value["content_accessible"]):
        problems.append("TeX Source「入口存在但内容不可取」状态被破坏")
    if len(PAPER["arxiv_number_scan"].value) != 13 \
            or "2610.38568" not in PAPER["arxiv_number_scan"].value:
        problems.append("13 条 arXiv 编号扫描结果被破坏")
    return problems


@dataclass
class ExperimentConfig:
    """原型实验设置；字段名与 PAPER 对齐的项会自动做偏离检查。"""
    name: str = "unnamed"
    train_response_limit: int = 4096
    eval_response_limit: int = 8192
    rollouts_per_prompt: int = 8
    updates_per_window: int = 100
    epsilon: float = 1e-9
    rho: float = 0.85
    eta: float = 0.10
    n_min: int = 3
    lag: int = 2
    lambda_fmt: float = 0.1
    lambda_stop: float = 0.3
    replacement_pool_size: int = 400
    dynamic_resampling: bool = False
    refresh: str = "fixed3"
    windows: int = 8
    seeds: int = 10
    # 原型特有、论文无对应项，检查时跳过
    prototype_only: dict[str, Any] = field(default_factory=dict)


def check_experiment(cfg: ExperimentConfig) -> dict:
    """返回与论文一手设置的偏离清单，并区分「已声明」与「未声明」。"""
    deviations = []
    for key, fact in PAPER.items():
        if not hasattr(cfg, key):
            continue
        actual = getattr(cfg, key)
        if isinstance(fact.value, (bool,)):
            same = actual == fact.value
        elif isinstance(fact.value, float):
            same = abs(actual - fact.value) < 1e-9
        else:
            same = actual == fact.value
        if not same:
            deviations.append({
                "parameter": key, "paper": fact.value, "experiment": actual,
                "source": fact.source,
                "status": "declared_deviation" if key in cfg.prototype_only
                          else "UNDECLARED_CONFLICT",
            })
    return {
        "experiment": cfg.name,
        "n_parameters_checked": sum(1 for k in PAPER if hasattr(cfg, k)),
        "deviations": deviations,
        "undeclared": [d for d in deviations
                       if d["status"] == "UNDECLARED_CONFLICT"],
        "locked_sections": SECTION_ALIASES,
    }


def noise_verdict(effect: float) -> dict:
    """用 §26 实测噪声量级给一个效应差值定级。

    这不是显著性检验：§26 明确说四次 ladder 运行只提供「数量级参照」，
    不能当作策略差的标准误。这里仅回答「该效应是否大到值得在真实栈上测」。
    """
    sd = PAPER["noise_ladder_sd"].value
    rng = PAPER["noise_ladder_range"].value
    same = PAPER["noise_same_weights_eval_diff"].value
    a = abs(effect)
    if a < same:
        level = "below_same_weight_eval_noise"
    elif a < sd:
        level = "below_single_run_sd"
    elif a < rng:
        level = "within_observed_range"
    else:
        level = "above_observed_range"
    return {
        "effect": round(effect, 4),
        "abs_effect": round(a, 4),
        "same_weight_eval_diff": same,
        "ladder_sd": sd,
        "ladder_range": rng,
        "level": level,
        "interpretation": {
            "below_same_weight_eval_noise":
                "小于同一权重两次评测差 0.17，原型机制可分辨但真实评测无法分辨",
            "below_single_run_sd":
                "小于 §26 单次运行样本 sd 0.52，不可作为可观测效应预测",
            "within_observed_range":
                "落在 §26 四次对照运行极差 1.25 内，属噪声量级",
            "above_observed_range":
                "超过 §26 观测极差，值得在真实栈上做重复训练臂检验",
        }[level],
        "caveat": "§26 原句：variability does not provide replicated uncertainty "
                  "for each endpoint policy difference；本分级不是显著性检验",
    }


if __name__ == "__main__":
    problems = validate_paper()
    print("=== paper config self-check ===")
    print("PASS" if not problems else "FAIL: " + "; ".join(problems))
    print(f"locked facts: {len(PAPER)}  |  section aliases: {len(SECTION_ALIASES)}")
    print("\n=== example experiment check ===")
    r = check_experiment(ExperimentConfig(
        name="v4_dynamic_resampling",
        prototype_only={"dynamic_resampling": True, "refresh": "fixed3"},
        dynamic_resampling=True))
    print(f"checked {r['n_parameters_checked']} params, "
          f"{len(r['deviations'])} deviations, {len(r['undeclared'])} undeclared")
    print("\n=== noise verdict examples ===")
    for e in (-0.067, 0.202, 0.378, 0.534, 3.28):
        print(f"  {e:+.3f} -> {noise_verdict(e)['level']}")
