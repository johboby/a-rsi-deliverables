# A-RSI 第八轮：全文 50 页逐页闭合与口径再校订

> **一手来源**：本地下载的 `https://arxiv.org/pdf/2610.38568v1`（50 页），用 PyMuPDF 对**全部 50 页**逐页提取文本；重点核对 p2/3、p10–12、p23、p26–29、p32/33、p35–45；以及用户提供的 abs 页一手文本。
> **配套**：`A_RSI_v7_全文逐页闭合与种子锚定.md`（原型 E21–E24）、`A_RSI_研究总览与勘误卡.md`（唯一可信索引）。
> **校订立场**：不把「抓取未显示」写成「字段为空」，不把「未取得证据」写成「确认不存在」，不把外部核实编号回填成论文原文，不把数据集许可当作论文许可。
> **本轮性质**：不是再写一遍方法总结，而是**逐页对账**——把前七轮只读过 5 页留下的证据空白补齐，并列出由此被推翻、被修正、被强化的结论。

---

## 摘要：一个核心前提被推翻，三处口径被修正，一个结构性识别缺陷被定位

前七轮反复使用的前提是「**论文从未给出 σ_train，0.52 纯粹是情景假设**」。本轮在 Appendix Q.3（PDF p42）读到一手原句：

> "In the preceding plateau check, **another 300 steps on the same pool changed the benchmark average by +0.45, −0.27, −0.38, and −0.63 across four training seeds**."

这是论文里**唯一一组跨训练种子实测**：样本 sd = 0.4635，总体 sd = 0.4014，均值 −0.2075，σ 的 95% CI（df=3）= [0.263, 1.728]。因此 0.52 从「凭空假设」升级为「**有一手量级锚点、但区间仍很宽的情景**」。但必须同时守住三条限定：这是同一 old pool 额外 300 步的 **plateau check**，不是主训练臂终点；Appendix P 明写现有重复「do not provide replicated uncertainty for each endpoint policy difference」；§26 的 0.52 来自「identical first-window data and seed」的四条 ladder-control 运行，是同种子控制器变体离散度，两者不是同一个量。

三处口径修正：**初始池 500、替换池 400**（前七轮一律按 400）；**S0=56.65 是公开基座、57.77 是 St**（old pool 上 100 GRPO updates 后），摘要的 57.77→61.05 从 St 起算；**主增益是 +3.27 而非 +3.28**（Table 16 差值在舍入前算）。

原型侧定位到一个此前没看清的**结构性识别缺陷**：Eq.(4) 的 `n_min=3, ℓ=2` 规定第一次可判定就在窗口 3，而固定三窗口的首次换池点恰也是 3。所以 Appendix U 要的 *random-refresh control on a fixed three-window schedule* 本身就是与检测器下界对齐的对照——**两臂在设计上无法把「检测器选时」与「最小观察期」分开**。32 格（池规模 × 衰减率）相图全部与 Fixed-3 重合，不是调参巧合。

---

## 一、为什么需要第八轮：前七轮的证据覆盖是不完整的

| 轮次 | 逐字核对的一手范围 | 缺口 |
|---|---|---|
| 1–5 | arXiv HTML 正文与部分附录（§11–§32 数字编号） | 未渲染 PDF 署名页；多处参数口径混用 |
| 6 | PDF p1 署名区 330 dpi 渲染；§14/§17/§27/§29/§32 补读 | 只读 p1 与若干附录段 |
| 7 | PDF **p13 / p14 / p30 / p31**（正文 §6/§7、Appendix F/G） | 其余 45 页从未逐字提取 |
| **8（本轮）** | **PDF 全部 50 页** | — |

目录（p2–3）显示附录实际是 **A–V 共 22 个**：A 十一基准补充、B 奖励与长度预算审计、C 新池训练对照、D 独立训练池检查与控制器重放、E 全量输出分解、F 生成任务协议、G 对抗检查、H 1000 题输出审计、I 自身增益审计、J 随机为什么赢、K 早期阶段证据、L MiMo 补充、M 支持与不支持、N 按模型状态评分、O S32 逐基准、P 评测协议与噪声、Q 任务构造与训练细节（Q.1–Q.4）、R 健康门、S 工程笔记、T MM-Zero 复现问题、U 局限、V 补充案例。**前七轮只覆盖到 P/Q 的零散段落。**

本轮逐页提取后，按「是否改变既有结论」筛出下列五组。

---

## 二、五组改变结论的一手发现

### 2.1 Q.3 的四个训练种子（p42）：σ_train 前提被推翻一角

一手原句（Appendix Q.3, *Initialization and optimization*）：

> "The starting checkpoint St follows 100 GRPO updates of Qwen3-VL-8B-Instruct on the old pool. In the preceding plateau check, another 300 steps on the same pool changed the benchmark average by **+0.45, −0.27, −0.38, and −0.63 across four training seeds**."

| 量 | 值 |
|---|---:|
| 四个种子 | +0.45 / −0.27 / −0.38 / −0.63 |
| 均值 | −0.2075 |
| 样本 sd (ddof=1) | **0.4635** |
| 总体 sd | 0.4014 |
| σ 95% CI（df=3，χ²） | **[0.263, 1.728]** |
| t(df=3) 临界值 | 3.1824 |

对照 Appendix P（p40）的一手噪声段：

> "The four ladder-control runs with **identical first-window data and seed** score 54.74, 55.27, 54.45, 54.03 at 4096 tokens (range 1.25, **sample sd 0.52**). At window 2 and 8192 tokens, the ladder and truncation-aware runs, whose first two pool files hash identically, score 58.14 and 59.60 (difference 1.46). The two evaluations of the same St weights at 4096 score 54.55 and 54.72, differing by 0.17 ... **These examples show variability but do not provide replicated uncertainty for each endpoint policy difference.**"

**判断**：三种离散度必须分开——`0.52` 是同种子同首窗数据下控制器变体；`0.4635` 是同一 old pool 额外 300 步的跨训练种子；`0.17` 是同权重两次解码（且只在九个共同基准上）。前七轮「0.52 不是跨训练种子方差」的判断**被强化且有一手原句**；但「论文从未给出 σ_train」必须改写为：

> 论文从未给出**主训练臂终点**的 σ_train；Q.3 给出了唯一一组跨训练种子数值，可作为**量级锚点**（sd≈0.46，与 0.52 同量级），但 n=4 的 95% CI 宽到 [0.26, 1.73]，且 Appendix P 明确这些重复不估计每个策略的跨种子不确定性。功效分析因此从「纯情景」升级为「有锚点、但区间仍很宽的情景」，结论方向不变。

四个值三个为负、均值 −0.2075，也与 §5.3「old pool is learned out」方向一致：在已饱和的池上继续训 300 步总体略有回退。

### 2.2 三处口径修正（p10 / p11 / p27 / p30 / p42）

#### （1）初始池 500，替换池 400

§4（p10）：

> "Figure 3 compares five strategies for refreshing the training pool. **The old pool contains 500 tasks.** Each window consists of **100 GRPO updates**, and **each refresh replaces the entire pool with 400 unused tasks**."

Appendix Q.3（p42）：

> "**The initial 500 tasks** come from three earlier generation batches, two for charts and one for geometry. The retained pool contains **204 geometry questions and 296 chart questions**... Of the retained questions, **342 use model-rewritten wording, 117 keep the original program wording, and 41 revert to it after rewriting**... **This pool is separate from the later 16,000-task reservoir. Two questions in the initial pool were later identified as configuration isomorphs of MathVerse items.**"

Appendix Q.4（p43）：

> "The **initial pool contains 500 tasks**, each replacement contains **B = 400**, and each window has **H = 100 updates** with **m = 8 responses** per prompt. Replacement-family quotas are **k = (194, 131, 54, 21)**."

Appendix C Table 12 表注（p27）：

> "**Pool replacement also changes pool size from 500 to 400 tasks.**"

**判断**：前七轮把池一律按 400 处理，且把 Table 12 的 +2.05 当作「新池 vs 旧池」的证据。实际上 +2.05 同时改变了三件事：池内容（新题 vs 旧题）、池大小（500→400）、是否发生刷新。论文自己紧接着写：

> "Each arm was trained once, and **the gain cannot be assigned specifically to adaptive timing: the observed random-refresh decisions coincide with a three-window schedule.**"

另外，初始池含 342 题模型改写措辞、由 API-served Qwen3-VL-8B 做问题处理、两题被识别为 MathVerse 配置同构——这些是「zero-data」宣称的边界，与 Appendix Q.2「族比例与 19 个主题词来自评测集元数据」、Appendix U「Task-family shares and 19 thematic terms were informed by the evaluation benchmarks」共同构成一手限定。前七轮没有读到。

#### （2）S0 = 56.65，St = 57.77

Table 2（p11）Qwen 行：`S0 = 56.65`；§5.2（p12）："Starting from **St at 57.77**, A-RSI reaches 59.84, 60.40, and 61.05"；§4（p10）："All five arms start from **St, obtained after 100 GRPO updates on the old pool**"。Table 16（p30）给出 `Qwen S0 Primary +4.40 = −0.75 + 5.15` 与 `Qwen St Primary +3.27 = −0.71 + 3.98`。

**判断**：摘要的「57.77 → 61.05」**不是从公开基座起算**，而是从已训练的 St 起算。相对 S0=56.65 的总增益是 +4.40。前七轮把 57.77 称作「公开基线」不严谨。

#### （3）主增益是 +3.27，不是 +3.28

Table 16 表注："Contributions add **before rounding**"；Appendix C："format-corrected scoring preserves **+3.27 (57.77 to 61.05)**"。61.05 − 57.77 = 3.28 是**舍入后**差值。前七轮统一写 +3.28，按论文口径应改为 **+3.27**。

**附带口径**：Appendix B Table 11（p26）的 A-RSI S32 = **58.16**（4096: 56.99 → 8192: 58.16，截断 6.82%→3.44%），是 MM-Zero 复现对比口径；与主表 format-corrected 61.05 不是同一评分口径，不能混用。同表还有 Base 52.91→54.91（+2.00，截断 20.10%→14.42%）、MM-Zero v5 57.09→57.37（+0.28，截断 2.84%→0.87%）。p27 明写 "A-RSI itself exceeds MM-Zero by +0.79 (58.16 against 57.37), **which is within the estimated training noise** and establishes neither superiority nor non-inferiority."

### 2.3 Appendix D 双流信号（p28–29）：第二次刷新的触发源

一手原句：

> "Reward-component replay of the controller. We recompute **38 controller receipts from 28 distinct training logs**... On the main random-refresh arm, prompts with nonzero total-reward advantages decline from **196 to 163** between the first and third windows of the first replacement pool, triggering the retention rule. **Counting only prompts with within-group correctness variation gives 166 to 155, a ratio of 0.934; the accuracy increase is 0.0946875. Neither reaches the corresponding trigger threshold.** Holding the observed rollouts fixed, **the second refresh therefore depends on auxiliary-reward variation being included in the signal.** This is a deterministic replay of those observations, **not a prediction of a policy retrained with only correctness feedback**."

| 流 | 第一窗口 U | 第三窗口 U | 保留率 | Δa | Eq.(4) |
|---|---:|---:|---:|---:|---|
| 完整奖励（含辅助项） | 196 | 163 | 0.8316 ≤ 0.85 | 0.0946875 | **触发**（U 分支） |
| 仅 correctness variation | 166 | 155 | 0.9340 > 0.85 | 0.0946875 < 0.10 | **不触发** |

分解：辅助奖励在第一窗口多贡献 30 个信号题（196−166），第三窗口只剩 8 个（163−155），保留 26.7%；correctness-only 部分几乎没衰减（93.4%）。**触发源是辅助奖励信号的坍缩**。

这与 Appendix Q.3（p42）的口径直接串起来：

> "**Dynamic resampling checks variance in correctness plus termination reward and excludes the format term**, with at most six resampling rounds. The final optimization reward and logged advantages include all three terms. **The detector reads those logged advantages after resampling.**"

**判断**：v6 E19 把 λ_stop 接到 dynamic group survival 的方向是对的；但 v4 P1 用的是含 format 的 `full_rewards` 方差，与论文「排除 format、检查 correctness + termination」不一致。原型应新增第三流。前七轮从未读到这一句。

### 2.4 Table 14 六行全表（p29）与 Table 13 的 hr 缺陷（p28）

Table 14 给出三个池阶段 × 两个模型的完整计数（前七轮只用了正文 §6.3 的四个数）：

| 模型 | 池 | U first | U last | 保留率 | Δa (pp) | Action | Record |
|---|---|---:|---:|---:|---:|---|---|
| Qwen | Initial | 239 | 195 | 81.59% | +7.00 | Refresh | Executed |
| Qwen | Replacement 1 | 196 | 163 | 83.16% | +9.47 | Refresh | Executed |
| Qwen | Replacement 2 | 181 | 152 | 83.98% | +6.59 | Refresh | Replay |
| MiMo | Initial | 245 | 153 | 62.45% | +14.28 | Refresh | Executed |
| MiMo | Replacement 1 | 199 | 143 | 71.86% | +14.50 | Refresh | Executed |
| MiMo | Replacement 2 | 152 | 150 | 98.68% | +6.63 | Keep | Replay |

表注："Refresh requires retention at most 85% **or** an accuracy increase of at least ten points, after the minimum observation period." 正文三句：

> "**The accuracy condition never fires alone.**" / "**Removing the accuracy condition leaves the recorded Qwen decisions unchanged.**" / "**MiMo's first two refreshes satisfy both conditions, while neither condition holds in its final-stage replay.**"

**判断**：v6 E17 只重放了 Qwen/MiMo 的 Replacement 2 两行。全表重放（E23）在默认 (ρ=0.85, η=0.10) 下 **6/6 与论文 Action 一致**：Qwen 三行全是仅 U 分支（Δa 全 < 10），MiMo 前两行双条件满足，MiMo 末行两条件都不满足。且**五个真正执行过的决策与固定三窗口完全相同**，唯一差异来自未执行的 offline replay。

Table 13（全库 16,000 候选的独立重算）：

| 组 | 一致 | 范围 |
|---|---:|---|
| mv | 3,881 / 3,881 | 全部候选 |
| ref | 1,568 / 1,568 | 全部候选 |
| tab/sc/ca | 4,580 / 4,580 | 全部候选 |
| ga | 150 / 150 | **仅抽样** |
| **hr** | **1,922 / 1,927** | 审计子集；**5 个 "ties for third highest" 并列歧义** |

> "They are retained as observed defects in the audit, so **the pipeline cannot be described as guaranteeing zero label ambiguity**. These checks establish agreement of reference answers on the audited records, rather than comprehensive visual or linguistic validity."

**判断**：前七轮写「1,000 题独立重算 = 全部答案一致」时，混淆了三层不同的审计：
1. **Appendix D / Q Table 13**：16,000 全库候选的独立重算（hr 有 5 个缺陷）；
2. **Appendix F / §14**：实际消耗池的 1,000 题（mv/ref/ca/tab/sc 各 200；ga/hr 明确不在内）与 508/508 独立求解；
3. **Appendix G**：固定 1,000 题的注入缺陷与渲染复现——**800 张整图逐字节复现 + 200 张 plot-region 检查**，referring-chart 整图 0/200，OCR 表格 192/200（8 处分歧保留并附图像裁剪），4,000 个注入缺陷全检出，1,321 个歧义注入被拒。原句："the audit provides **800 exact whole-image reproductions plus 200 plot-region and key-text checks, not 1,000 exact whole-image reproductions**."

### 2.5 Appendix U 的逐字局限清单（p44–45）：E17/E24 的最直接依据

> "**Replication and evaluation horizon.** Each arm was trained once. The main comparison spans eight continuation windows and has no 16k evaluation. Small score differences lack significance testing. No-Refresh halted at S31, leaving the pre-registered S32 endpoint unobserved."
>
> "**Refresh timing.** The first refresh point was set using existing logs. **Without a random-refresh control on a fixed three-window schedule, the contribution of history-dependent timing remains entangled with the use of fresh tasks.**"
>
> "**Cross-model transfer.** MiMo has a positive fresh-versus-retained endpoint difference in one run, with small margins over Continuous and Periodic. **Their pools were selected at Qwen's difficulty frontier**, limiting conclusions about transfer across model families."

**判断**：第七轮引的是 §6.1 的「首次两次刷新恰与三窗口重合、未证明选时更优」；Appendix U 说得更明确——需要的对照是 *random-refresh control on a fixed three-window schedule*，v6 E17 做的正是这个。但 v7 E24 进一步指出：这个对照在设计上有缺陷（见下）。

---

## 三、其余附录里前七轮漏掉的一手内容

### 3.1 Appendix M Table 26（p38）：✗ 清单全表

**✗ 不支持**：detector finds the best refresh time；+0.40 point estimate establishes a detector-timing advantage；difficulty control or state-based selection improves the benchmark；pre-registered primary endpoint (Frontier − No-Refresh) holds（No-Refresh halted, no reading）；any "significant" improvement（every arm trained once）；MLLM-operated difficulty tool adds real capability（−0.13 at 16k）；a stronger model writes better tasks（fixed writer did no worse）；MM-Zero's gain is spurious or A-RSI significantly exceeds it（+0.79, within noise）；open-ended recursive self-improvement / unbounded gain；small MiMo margins（+0.02 / +0.18）establish a timing advantage。

**✓ 支持**：training log alone can tell a pool is learned out（lags benchmark ~1 window；half-life of a 400-task pool is three windows）；after detector fires random fresh tasks reach 61.05 with 800 new tasks vs 60.64 with 3,200（**4.09 vs 0.90 points per thousand tasks**）；old pool plateau real（No-Refresh 58.48/58.35；at window 6 every refreshing arm is 1.39–2.05 above）；every-window random refresh − original-pool continuation **+1.82**（stable +1.66, LJ +1.87）；difficulty quantifiable as monotone tiers（tier 2 of one ladder .58→.93）；multi-hop training transfers specifically（MathVision −0.30; matched control −0.37）；state must be measured（self-assessment AUC ≈0.50）；mean gain over St in seven earlier chains retained（+1.18→+1.17 at 16k）；part of MM-Zero v5's gain is termination；format-corrected scoring preserves +3.27 vs +3.33；on MiMo the detector fires at window 3 and random refresh exceeds continuation by +0.70。

前七轮引用的 §23 ✗ 在这里有完整一手表格。

### 3.2 Appendix K Table 20 / 21 / 22（p35）：设计演化与「curriculum gains 是终止效应」

| | v1 | v2 | v3（本论文） |
|---|---|---|---|
| 谁写题 | 模型快照 + 程序算答案 | 纯程序 | 纯程序 |
| 池 | 300 行（225 共享 + 75 新） | 每窗 400 新题 | 400 题，检测器触发才换 |
| 选题 | 控制器挑难度层 | frontier 层 | **随机（固定族配额）** |
| 时机 | 每 2 窗 | 每窗 | 日志检测器 |
| 难度层 | 状态空间 + 控制器 | 控制 + 诊断 | **仅诊断与报告** |
| 健康门 | ≥99/100 | ≥99/100 | ≥97/100 |
| 被替换原因 | 部分替换输给不替换；模型选题输给随机 | 检测器+随机只用 1/4 数据；frontier 第三次输给随机 | 最终 |

同页："The model is blind to its own state. Models' predictions of which questions they would get wrong give **AUC about 0.50 for four models**"；Appendix Q.4 补 "a program-based predictor **0.58–0.61**, and measured accuracy of other models **0.72–0.82**"；"At St, the pass rate falls monotonically with tier, for example **.94, .57, .32, .14, and .07** from tier 1 to 5"。

Table 22（**original twelve-benchmark evaluation protocol**，历史轨迹，非八窗口 A-RSI 主运行）：把 4096 截断答案用 16k 重生成后，Chains−St 保持 +1.18→+1.17（retention 0.99，95% CI 0.44–1.43，flagged unstable），而 Uniform−state-selected **+0.74→+0.08**、Tool-assisted−plain **+1.26→−0.13**、Promotion on saturation−no escalation +0.83→+0.68。原文标题：**"Most 'curriculum gains' were termination effects."** "This is why our main comparisons use 8192 tokens."

**判断**：这是 v4/v5「完成率红利」论的一手源头，前七轮只有机制推测。同时出现 **Macro12 = 20,371 questions**（Appendix P, p40）与 **eleven-benchmark = 22,042 questions** 的口径分层。

### 3.3 Appendix B（p26–27）：作者承认自己的奖励也不豁免

> "**Our own reward is not exempt.** Our reward includes a termination term. The first window of fresh random tasks at 4096 tokens shows its effect: the arm gains **+1.22**, almost entirely from its truncation rate falling from **17.2% to 12.3%**, while numeric-answer items are flat across arms."

> "A-RSI retains about **80%** of its gain over the base model when the limit grows from 4096 to 8192, and truncation at 8192 is still **5.4%** (every-window random refresh), **9.6%** (ladder control), and **11.9%** (failure-prioritized sampling) at window 4 of the earlier experiments. We therefore treat any **4096-token result as suspect**, use **8192** as the main setting, and report a stable-format view."

另一批 p 值（前七轮只提到 Appendix G 的 0.3364）："On 7,257 fixed items with an independent selector, only raising the base model's limit to 8192 gives **+1.92 (p < 0.0001)**, while the two earlier MM-Zero versions we could test gave **+0.69 (p = 0.138)** and **+0.37 (p = 0.434)**, so no contribution of training beyond termination was detected. 'Not detected' is not 'absent'..."；"Among base-model failures that did not finish, **4,006 tasks went from 0.30 to 29.18 accuracy** after MM-Zero training. On ChartQA the gain is entirely in machine-templated questions (augmented **+6.12**, human **−0.47**)."

**论文给社区的可操作建议（p27）**：

> "Zero-data self-improvement results should report, at a minimum, **the base model at the same relaxed limit, the truncation rate of every model, and the gain at two or more limits**. A gain that falls sharply with the limit is partly a gain in finishing."

以及撤回的指控："We **withdraw** an earlier accusation of ours that it hurts items the base model already answers; once a mean-reversion baseline is added, the change is +1.98 and there is no harm."

### 3.4 Appendix H Table 18（p33）：格式校正的巨大落差

| 模型 | Δsample | D11 | Other strata | \|I11\| | W→R | R→W |
|---|---:|---:|---:|---:|---:|---:|
| Qwen | +4.70 | −1.20 | +5.90 | 834 | 52 | 64 |
| MiMo | +1.30 | +1.30 | 0.00 | 901 | 70 | 57 |

> "original answer matching gives sample gains of **+5.10 for Qwen and +13.90 for MiMo**, compared with **+4.70 and +1.30** after format correction. The large MiMo discrepancy shows why changes in answer extraction and presentation must be separated from the more permissive correctness measure. It does not by itself demonstrate deliberate reward hacking."

前七轮只提到 Appendix E 的 MiMo 全量分解（+1.63 / +2.21），漏了这个 12.6 分的落差。

### 3.5 Appendix P（p40）：评测协议一手参数

eleven-benchmark suite **22,042 questions** / Macro11；Macro12 历史 **20,371 questions**；stable-format **21,415 items**；**114 个 yes/no sentinel**（COLLAPSE <70%，WATCH <74% 或 numeric-box share 高出两-run St 参考 10 点）；评测采样 **temperature 0.6 / top-p 0.95**；ChartQA 数值答案 **5% 容差**（年份题除外）；LJ 用 **Qwen2.5-14B-Instruct**、temperature 0、**16-token 输出上限**、judge prompt 沿用 MM-Zero；format-corrected 额外接受未截断的无框最终答案与归一化选项值。

### 3.6 Appendix Q.3 / Q.4 / R（p42–43）：工程与控制器一手参数

- FSDP2 + colocated vLLM；每窗 **100 optimizer updates**、**常数 lr 1e−6**、每窗 fresh optimizer/scheduler（保留参数）；每 prompt **8 rollouts**、**temperature 1.0 / top-p 1.0**、**4096 响应上限**；一个 generation batch = **8 prompt groups → 2 optimizer steps**；**50 distinct batches / 3,200 responses per window**；GRPO group-normalized advantages、**clip 0.2、无 KL**；检测器每 batch 计一次，读**重采样后的 logged advantages**。
- 控制器：**ℓ=2、n_min=3、ρ=0.85、η=0.10、ε=1e−9**；原文 "after at least three accepted windows on the same pool, a decline of at least **15%** in the distinct-prompt advantage signal or a rise of at least **ten percentage points** in logged accuracy, relative to two windows earlier, triggers replacement"；"a normal refresh **cannot fire before nmin windows**"（Appendix D）。
- **六条诊断阶梯**：两条 5 阶 multi-hop geometry、plane geometry 5 阶、chart reading 10 cells、referring multi-hop 3 阶、counting 3 阶；Frontier/Periodic 选 held-out pass rate ≤70% 的最易层（无则取最难），选中层占该阶梯配额 50%、相邻各 25%；Continuous 每窗重测，≥80% 上移一阶、≤20% 下移一阶。
- **Table 30 七个生成器**：mv 3,881 / ga 3,880 / hr 2,091 / ca 1,568 / ref 1,568 / tab 2,163 / sc 849 = **16,000**；Q.2 排除 **1,488 诊断 holdout + 30 个阶梯外 ga** → **14,482 eligible**；族比例 194/131/54/21 对应 12 个评测基准的视觉类型计数 4,912 / 3,308 / 1,369 / 537（48.5% / 32.7% / 13.5% / 5.3%）与 **19 个从评测题干抽取的主题词**。
- **Appendix R 健康门**：checkpoint 导出完整、≥50 generation batches、全程 lr 1e−6、finish reasons 已记录、训练源未变、权重已移动（三个采样张量的中位相对变化阈值 **3.69×10⁻⁵**）；**≥97/100 有限非零梯度**；失败窗口从同一前置 checkpoint 同池同 seed 重试一次，第二次失败即停；**六个连续 batch 各含至少一个零优势组即中止**；原文强调 "it does not establish that every task in the pool has become uninformative"；**"An independent checker logged file accesses during the guarded processes and recorded zero test-set accesses."** 早期实验要求 99/100，七次尝试在 98/100 失败。

### 3.7 Appendix S / T（p44）：工程纪律与 MM-Zero 复现

- 共享磁盘文件时间戳只有 1 秒分辨率，曾让预注册顺序检查在 window 5 误挡 No-Refresh；改为 **content hash chain** + 5 秒容差，并用同秒 mutant 演练；"The first version of the experiment was frozen and rebuilt as **sagpd2** under the rule that each experiment is frozen only once"。
- "A pre-registered health gate does block runs. Readouts are written as **'no reading'** and the gate is not relaxed afterwards."（v5 E13 兜底口径的一手对应）
- "**Zero-data discipline.** Using the **70,000 public ThinkLite tasks** as a candidate pool was considered and dropped **before any download**, since it would violate the zero-data rule."
- MM-Zero 复现：published base/v5 分数复现（**50.27 vs 50.03**、**54.25 vs 54.18**），本地三轮训练复现（v1 +2.67、v2 +4.05、v3 +3.30）；**59% retained** 的出处；作者**主动撤回**「MM-Zero 损害已答对题」的指控；"**A 16k fair-budget comparison (about four node-hours), and mechanistic ablations of MM-Zero were not run.**"

### 3.8 p23 Acknowledgments：License 线索的边界

> "This work uses the **MM-Vet dataset, licensed under CC BY-NC 4.0**, solely for non-commercial academic evaluation."

**判断**：这是**数据集许可**，不是论文许可。第七轮收口报告把 abs 页 License 记为「抓取未显示、待人工浏览器复核」，本轮补上这条一手材料，但**不能**用它闭合 `https://arxiv.org/abs/2610.38568` 的 "view license" 字段。同理 Comments / Journal-ref / v2 / endorsers 仍只能写「原页抓取未显示」。

---

## 四、v7 原型：把一手发现变成可测量判断

| 实验 | 一手依据 | 结果 |
|---|---|---|
| **E21** σ 锚定 | Q.3 四种子 + Appendix P | sd 0.4635、95% CI [0.263, 1.728]；按 z 与 t(df=3) 重算 12 个差值的所需 n。换 σ 口径不改结论：主增益 1–2 次可检出，+0.18 需 112–215 次，+0.02 需 9,000–17,394 次 |
| **E22** 双流重放 | Appendix D + Q.3 | 完整流 196→163 触发、仅 correctness 166→155 不触发；441 格中 71 格触发，论文观测点 (30,8) 在触发区；辅助奖励从 30 坍缩到 8 |
| **E23** Table 14 相图 | Appendix D Table 14 | 六行 6/6 一致；70 格相图中 42 格与固定三窗口分化、28 格六行全替换；分化只能来自 MiMo 末阶段，需 ρ ≥ 0.9868 或 η ≤ 0.0663 |
| **E24** 池规模相图 | §4 / Q.3 / Table 12 / Appendix U | 32 格全部与 Fixed-3 相同，首次刷新窗口只有 [3]；**n_min=3 让首次触发最早在窗口 3，恰等于固定三窗口首换点** |

**E24 的结论是本轮最重要的识别批评**：Appendix U 要的 *random-refresh control on a fixed three-window schedule*，其首次换池点（3）恰好等于 Eq.(4) 允许的最早触发窗口。因此这个对照在设计上就无法把「检测器选时」与「最小观察期」分开——**要真正检验选时，固定窗口对照必须把首次换池点移到 3 之外（2 / 4 / 5）或随机化刷新时刻**。

> 原型局限：学习者只有一条暴露坍缩通路，无法涌现 §6.3 的跨模型分化；E24 的「全格子无法分离」是**原型动力学的结构性结果**，不能直接外推到真实栈。论文层面的分化证据来自 E23 用 Table 14 一手数字做的六行重放，而那次分化只出现在未执行的 offline replay。

---

## 五、对前七轮结论的更新

### 被推翻或修正

| 前七轮表述 | 本轮修正 | 一手出处 |
|---|---|---|
| 「论文从未给出 σ_train，0.52 纯粹是情景假设」 | Q.3 给了四个训练种子（sd 0.4635，95% CI [0.263, 1.728]）；0.52 是同种子控制器变体 sd；是**量级锚点**而非主训练臂 σ_train | Q.3 p42 / Appendix P p40 |
| 「池一律 400」 | **初始池 500**、替换池 400；+2.05 同时改变池大小 | §4 p10 / Q.3 p42 / Table 12 p27 |
| 「57.77 是公开基线」 | 57.77 是 **St**（100 GRPO updates 后），S0 = 56.65；相对 S0 总增益 +4.40 | Table 2 p11 / §5.2 p12 / Table 16 p30 |
| 「主增益 +3.28」 | 论文 Table 16 写 **+3.27**（舍入前算差值） | Table 16 p30 / Appendix C p27 |
| 「61.05 是通用口径」 | Table 11 的 58.16 是 MM-Zero 复现口径，不能与主表混用 | Appendix B p26 |
| 「1000 题独立重算 = 全部答案一致」 | 混淆了三层审计；全库 Table 13 的 hr **1,922/1,927** 有 5 个并列歧义；App.G 是 **800 整图 + 200 plot-region** | Appendix D p28 / G p32 / F p30 |
| 「附录到 P/Q」 | 实际 **A–V 共 22 个** | Contents p2–3 |
| 「MM-Zero 59% 可比性待核对」 | Appendix T 给出一手出处；作者主动撤回过一项指控 | p44 |
| 「License 完全无一手材料」 | p23 有 MM-Vet 数据集 CC BY-NC 4.0，但**不是论文许可** | p23 |
| 「v4 P1 双流日志口径正确」 | Q.3 明确动态重采样排除 format、检查 correctness+termination | p42 |
| 「A-RSI ≡ Fixed-3 是特定参数下的巧合」 | 32 格全重合；根因是 **n_min=3 让首次触发最早在窗口 3** | Q.4 p43 / Appendix D p28 / Appendix U p45 |
| 「v6 E17 的 §6.3 重放已完整」 | 只重放了 2 行；Table 14 有 6 行，MiMo 前两次是双条件触发 | p29 |

### 被强化

- §23 ✗「最优刷新时机未被证明」：Appendix M Table 26 给出完整一手 ✗ 全表。
- Appendix U 固定窗口对照缺口、§31 每臂一次、§26 噪声标尺。
- v5 E12 功效分析、v6 E20「Holm 后只剩主增益」：换 σ 口径不改结论。
- v6 E19 的 λ_stop 修复方向：Appendix D / Q.3 给出一手机制证据。
- v5 E13 兜底口径：Appendix S 的「no reading」一手对应。
- 前七轮「0.52 不是跨训练种子方差」：Appendix P 原文「identical first-window data and seed」直接确认。

### 仍无法闭合

`.tex` 的 `\institute` 原文（机构名称已由 PDF 署名页 logo 一手确认）、Vision-Zero 独立参考文献条目、**主训练臂终点的实测 σ_train**、v2 / Comments / Journal-ref / **论文 License**（非数据集许可）/ endorsers / 会议 venue、GPU 型号与成本、`seerray-lab/a-rsi` 代码、社区独立复现。

---

## 六、下一步（按优先级重排）

1. **把固定窗口对照的首次换池点移出窗口 3**：Fixed-2 / Fixed-4 / Fixed-5 与随机化刷新时刻，每臂 ≥3 seeds。这是绕开 n_min=3 结构混淆的唯一办法，也是 Appendix U 真正需要的实验。
2. **实测主训练臂终点的 σ_train**：Q.3 四种子不是主臂终点；需在真实栈上跑 ≥3 独立训练臂，把 E21 的 [0.26, 1.73] 收窄。
3. **三因素拆解 Table 12 的 +2.05**：{池内容} × {池大小 400/500} × {触发/固定}，每单元 ≥3 seeds，主终点 S23 与 S32 Macro11。
4. **新增 correctness+termination 第三流日志**：按 Q.3 口径排除 format，重跑 v4 P1 与 v6 E19。
5. **把论文 pending 的 ±λ_stop 匹配分叉做完**（8192 / 16384 双预算、1000 题固定评测框），检验 v6「效应随预算衰减」的预测。
6. **按论文自己的建议报告**：base model at the same relaxed limit、每个模型的截断率、两个以上预算的增益（Appendix B p27）。
7. 引用审计四层分级、`.tex` 与剩余元数据清理。

---

## 七、来源

- **一手**：`https://arxiv.org/pdf/2610.38568v1`（本地 50 页，PyMuPDF 全部逐页提取；本轮重点 p2/3/10/11/12/23/26/27/28/29/32/33/35/38/40/41/42/43/44/45）；`https://arxiv.org/html/2610.38568v1`；用户提供的 abs 页一手文本。
- `A_RSI_v7_全文逐页闭合与种子锚定.md`（E21–E24 原型数值与图）。
- `A_RSI_第七轮_文献与元数据收口.md`、`A_RSI_第七轮_正文补读与文献校订.md`、`A_RSI_v6_正文补读与固定窗口对照.md`。
- `a_rsi_prototype/results/v7/metrics_v7.json`、`figure_round8_evidence.png`；`config_lock.py`（125 条一手事实）。
- 前七轮本地报告与 `results/*/metrics*.json`。

> 带「论文 / §xx / Appendix X」前缀的数字来自 arXiv 一手页面；带「原型 / v7」前缀的数字来自本地代码。Q.3 四种子是 plateau check，不是主训练臂终点方差；MM-Vet 的 CC BY-NC 4.0 是数据集许可，不是论文许可。
