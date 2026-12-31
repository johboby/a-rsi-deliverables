# A-RSI 第七轮一手校订附录：正文 §6/§7、Appendix F/G 与参考文献编号层级

> **本文件是第七轮的一手校订层**，与 `A_RSI_第七轮_文献与元数据收口.md`（文献与元数据广域收口）、`A_RSI_v6_正文补读与固定窗口对照.md`（原型 E17–E20）配套。
> 一手来源：本地下载的 `https://arxiv.org/pdf/2610.38568v1`（50 页），用 PyMuPDF 对第 1、13、14、30、31 页逐字提取；以及用户提供的 abs 页一手文本。
> 校订立场：**不把外部核实的编号回填成「论文原文给出」，不把「抓取未显示」写成「字段为空」，不把「未取得证据」写成「确认不存在」。**

---

## 一、为什么需要这一轮

前六轮覆盖的是 §11–§32 的**附录层**（Appendix A–P 及 §29–§32），并已闭合编号 1–9 机构全称、16,000/14,482 分层、六条诊断阶梯、§14/§17 审计规模、§29 工程栈、§32 案例数。

但**正文 §6/§7 与 Appendix F/G 的多处关键原句从未逐字核对**。本轮把它们从 PDF 直接读出来，结果有五处改变了既有判断：

| # | 一手发现 | 对前六轮的修正 |
|---|---|---|
| 1 | §6.1 明写「首次两次刷新恰与三窗口重合，且未证明检测器选时优于固定时刻」 | 固定窗口对照不只是 §31/§23 的局限清单条目，**正文自己就点名了**；E17 据此立项 |
| 2 | Table 4 给出五臂完整 S21/S23/S32 与新题数，No-Refresh 的 S32 是短横线 | 与 v5 E13「对照臂提前停止 → 主终点无读数」直接对上 |
| 3 | §7.1 / Appendix G：生产 checker **15,780/16,000**、候选 16,000/16,000、3,760/16,000 选择回应 | 前六轮只说「1000 题独立重算」，漏了 checker 的对抗检查层 |
| 4 | Appendix G：前瞻性终止系数匹配训练分叉 **training results are pending**；评测 8192 与 **16384** | 出现第三档预算；论文自己留了一个未完成的因果实验，E19 补原型版 |
| 5 | Appendix G：**「触发 ⇒ 准确率 ≥ 80%」的否定可满足**；检测器识别的是刷新条件，不是 mastery | §23 ✗ 有了逐字原句；E18 做网格验证 |

---

## 二、正文 §6 一手原句（PDF 第 13–14 页）

### 2.1 §6.1 自承的因果识别缺口

> "Moreover, **the first two realized random-refresh decisions coincide with a three-window schedule**. The results therefore support the implemented fresh-pool policy in this run, **without establishing that the detector selects a better time than a fixed schedule**."

同页还有：

> "At S32, A-RSI exceeds Periodic by +1.15 points and Continuous by +0.40 points while introducing fewer new tasks. **These comparisons change both selection and timing, so they do not isolate either mechanism.** With frontier selection held fixed, detector-triggered refresh instead trails periodic refresh by 0.30 points."

以及：

> "Each policy is represented by one training run; evaluation items and intermediate checkpoints are not independent training replications."

**判断**：这三句合起来就是 v5 E12 功效分析与 E17 固定窗口对照的一手依据。论文没有把「检测器选时更优」当作已证明结论，反而明确说未证明；前六轮把它归入 §23 ✗ 是对的，但一直没引到正文原句。

### 2.2 Table 4 完整数值（8192 token，Macro11）

| 策略 | S21 | S23 | S32 | 到 S32 的新题 |
|---|---:|---:|---:|---:|
| A-RSI | 59.84 | 60.40 | 61.05 | 800 |
| No-Refresh | 58.48 | 58.35 | **–** | 0 |
| Continuous | 59.47 | 59.74 | 60.64 | 3,200 |
| Periodic | 59.22 | 59.91 | 59.89 | 1,200 |
| Frontier | 59.76 | 59.83 | 59.59 | 800 |

表注原文：

> "The no-refresh arm stopped at S31 after failing its training health check and has no S32 result; that cell is marked with a dash."

**判断**：短横线不是缺测，是 §28 健康门失败后的机制性停止。这正是 v5 E13 四种兜底口径里「完整配对 S32 无读数」的论文原型——前六轮的推断在正文里有一手确认。

### 2.3 §6.2 消融不是独立重复

> "These variants share control runs and training histories; **they are not independent replications**."

Table 5 的 Random control 60.29，Failure-prioritized 57.67（−2.63）、Learnable-band 58.39（−1.90）、Always-wrong 57.89（−2.40）、Ladder 59.47（−0.82）、Always-increase 59.81（−0.48）、Truncation-aware 60.24（−0.05）、All-tier 59.10（−1.19）；八窗口 A-RSI 61.05、Frontier 59.59（−1.45）。

**判断**：v5 E12 算出「−0.82 需每臂 7 次、−0.067 需 997 次」时用的正是这些差值；论文自己已经标注它们不是独立重复，所以任何逐条显著性声明都不成立。

### 2.4 §6.3 两个模型在同一阶段的分化（一手计数）

PDF 第 14 页：

> "For MiMo, the distinct-prompt advantage count falls from **245 to 153** on the initial pool and from **199 to 143** on the first replacement pool. These retain **62.45% and 71.86%** of the initial counts, below the 85% threshold, and both stages trigger replacement. Their accuracy increases also exceed the ten-point threshold. On the second replacement pool, the count remains nearly unchanged at **152 to 150**, retaining **98.68%**, while accuracy rises by **6.63** points. The final-round replay therefore keeps this pool."

> "On Qwen's second replacement pool, the count falls from **181 to 152**, retaining **83.98%**, while accuracy rises by **6.59** points. The replay requests replacement for Qwen and continued reuse for MiMo. **A fixed three-window schedule would replace both.**"

> "The first two decisions for each model were executed during training. The final-stage actions are offline next-window decisions."

**判断**：这四个计数是 E17 一手重放的原料。用 Eq.4（ρ=0.85、η=0.10）重放：Qwen `152 ≤ 0.85×181 = 153.85` → 触发；MiMo `150 > 0.85×152 = 129.2` 且 `+6.63 < 10` → 保留。固定三窗口对两者都替换。**这就是固定窗口对照能识别、而论文没做的因果差异**；同时注意第三个决策是离线下一窗口决策，不是训练中执行。

---

## 三、正文 §7 与 Appendix F/G 一手原句（PDF 第 14、30、31 页）

### 3.1 生成任务与奖励检查（Appendix F，PDF 第 30 页）

> "Collection A contains **200 tasks each from mv, ref, ca, tab, and sc**, taken from actually consumed replacement pools in the Qwen comparison arms... All **1,000 independently recomputed answers agree**; source labels and image hashes also agree on all 1,000. **ga and hr are outside this finite audit**, and textual-state agreement is not a complete rendered-image audit."

> "For each task in A we construct **seven responses**... With correctness and termination fixed, formatting alone adds **0.1**; with correctness and formatting fixed, normal commitment alone adds **0.3**... The fixed coefficients imply a minimum correctness-ranking margin of **1 − 0.1 − 0.3 = 0.6**, as in Eq. (6)."

**判断**：前六轮写「1000 题独立重算」时没有强调 ga/hr 被排除在本审计之外，也没有区分「§7.2 的 1000 题输出审计」与「§14 的 508/508 独立求解」是两个不同实验。本附录把边界钉死。

### 3.2 对抗检查与机器检查属性（Appendix G，PDF 第 31 页）

> "The production checker passes **15,780/16,000 specified checks**. The **220 failures** consist of two variants on each of **110 choice tasks**. The candidate passes **16,000/16,000** by requiring a complete terminal option in its choice branch... This finite adversarial set is not exhaustive."

> "Re-scoring five accepted replacement-pool windows reproduces every logged choice correctness value on **3,760 choice responses out of 16,000 responses**. The candidate changes **one score**... This is a difference in terminal-answer enforcement, not evidence that the model intentionally exploited the checker."

正文 §7.1 的对应定性：

> "These results expose a **parser vulnerability without establishing widespread exploitation** by the trained model. The candidate has not been substituted into the reported training runs."

> "A **prospective matched training fork** retains or removes the termination coefficient from a common accepted checkpoint, using the same pool, update count, and a fixed outcome-independent 1,000-question evaluation frame. It evaluates both arms at **8192 and 16384 tokens**. **Its training results are pending and are not included in the reported outcomes.** Because the termination weight also affects **dynamic group survival**, that fork measures the combined reward-and-sampling intervention."

> "The production detector matches the specified rule in **321,605** threshold and initialization cases, including every pair of integer signal counts in **[0, 400]** at two accuracy boundaries. The difficulty controller passes **11,935** valid pointer/probe-count combinations, and all **38** accepted-window receipts reproduce."

**判断**：16384 是前六轮完全没处理的第三档预算；论文自己把终止系数分叉标为 pending，E19 补的是原型机制版，不能冒充论文数值结论。

### 3.3 「触发 ≠ 掌握」（Appendix G，PDF 第 31 页）

> "**The stronger statement that firing implies at least 80% accuracy is satisfiable in negation: a model with zero accuracy and zero signal fires. A signal collapse accompanied by declining accuracy also fires. The detector therefore identifies the specified refresh condition, not mastery.**"

**判断**：这是 Eq.4 最容易被误读处的自我澄清。刷新触发只说明「学习信号按规则变了」，不说明「模型已经掌握了」。E18 用五种情形与 ρ×η 网格逐格验证。

### 3.4 经验难度校准（Appendix G，PDF 第 31 页）

> "The fixed collection contains **600 tasks on four ordered axes**: geometry F (92), geometry S (108), referring charts (200), and counting (200). The other 400 chart/table tasks do not define an ordered axis in this check. Using the frozen eight-response probes at a 4096-token limit, task-level Spearman correlations between rung and correctness are **−0.591, −0.515, −0.124, and −0.239**, respectively. An exploratory permutation check with **9,999 draws** and correction across four axes supports three trends; **referring charts do not pass that check (adjusted p = 0.3364)**. Geometry's high-rung error rates coincide with substantial truncation: on S5, accuracy is **1.39%** and truncation is **88.89%**. Thus the construction provides empirical difficulty variation in this collection, with a length component; **these diagnostics do not establish a causal effect of hops or a training advantage from difficulty-aware selection**."

**判断**：这是论文里少见的 p 值，且明确说「不建立因果效应」。E20 复现了「三条通过、一条不通过」的结构（原型 referring charts Holm p ≈ 0.31，论文 0.3364）。

---

## 四、参考文献编号：论文原文 vs 外部核实（一手校订）

### 4.1 本地 PDF 全文扫出的 arXiv 编号（共 13 个，含本文自己）

```
1912.01588  2010.03934  2203.14465  2402.03300  2503.14476
2503.20783  2504.09710  2505.03335  2505.14970  2505.19641
2505.22954  2603.09206  2610.38568
```

**这是论文 PDF 里真正以 `arXiv:xxxx.xxxxx` 形式印出来的全部编号。** 其余参考文献用的是会议/期刊书目格式（作者、题名、会议名、年份、卷页），不带 arXiv 号。

### 4.2 逐条对照

| 指定工作 | 论文 PDF 明列编号（一手） | 外部 abs 页核实编号 | 层级判定 |
|---|---|---|---|
| Procgen | **1912.01588**（原条目 "arXiv preprint arXiv:1912.01588, 2019"） | 1912.01588 | 一致。曾被误猜 1911.01587，实为天文论文 *IW And-Type State in IM Eridani*，已排除 |
| DAPO | 2503.14476 | 2503.14476 | 一致 |
| Dr. GRPO | 2503.20783（题名 *Understanding R1-Zero-Like Training: A Critical Perspective*） | 2503.20783 | 一致；"Dr. GRPO" 是方法名不是题名 |
| GRPO / DeepSeekMath | 2402.03300 | 2402.03300 | 一致；GRPO 不是独立题名，规范引用落到 DeepSeekMath |
| Absolute Zero | 2505.03335 | 2505.03335 | 一致 |
| SynLogic | 2505.19641 | 2505.19641 | 一致 |
| MM-Zero | 2603.09206 | 未稳定取得 abs 页题名 | **编号由 PDF 一手闭合，题名只到 PDF 原文层** |
| R-Zero | **未列 arXiv 号**（书目作 *ICLR 2026*） | 2508.05004 | 会议版与预印本版书目性质不同；不能写「论文引用 arXiv:2508.05004」 |
| DeepSeek-R1 | **未列 arXiv 号**（*Nature 645:633–638 (2025)*，DOI 10.1038/s41586-025-09422-z） | 2501.12948 是技术报告另一版本 | 不可把 2501.12948 写成论文所引 Nature 文章的 arXiv 编号 |
| L1 | 未列 arXiv 号（会议书目，正文 "Liu et al., 2025b"） | 2503.04697 | **编号来自外部核实，不是论文原文** |
| Reasoning Gym | 未列 arXiv 号（*NeurIPS Datasets and Benchmarks Track 2025*） | 2505.24760 | 同上 |
| ThinkLite-VL | 未列 arXiv 号（*NeurIPS 2025a*） | 2504.07934 | 同上；"ThinkLite-VL" 是方法名 |
| Vision-Zero | 正文提及，PDF 参考文献未取得独立完整条目 | 2509.25541（高置信候选） | 只能标「正文提及层匹配」，不能写成论文已引 |

### 4.3 判断：引用审计的四个层级

**正文提及 → 作者年份映射 → 参考文献独立条目 → arXiv abs 核实**，是四个不同证据层级。第七轮收口报告核实了 13 个指定工作、其中 12 个完成双重核验，这是有效的**外部书目闭合**；但把这些编号回填成「论文原文给出」会制造不存在的证据。

同样，Vision-Zero 的 2509.25541 目前只能算高置信候选：正文括号映射给出 "Vision-Zero and MM-Zero (Li et al., 2026, Wang et al., 2026)"，但 PDF 里没有对应的独立 Vision-Zero 书目行。

---

## 五、对第七轮收口报告的两处措辞校订

`A_RSI_第七轮_文献与元数据收口.md` 的结论整体成立，但有两处需要按本附录的一手核对收窄：

1. **「13 个指定工作全部在 A-RSI PDF 或 HTML 中定位到原文」** —— 应读作「13 个指定工作都在 A-RSI 的正文提及或参考文献层被定位」，其中只有 7 个是 PDF 明列 arXiv 编号；L1 / Reasoning Gym / ThinkLite-VL / R-Zero / DeepSeek-R1 / Vision-Zero 的**编号来自外部 abs 或期刊页核实**。
2. **「Comments / Journal-ref / License / v2 / endorsers 仍缺可审计原页」** —— 报告已正确地写成「抓取未显示、待人工浏览器复核」，本附录进一步钉死：用户提供的 abs 页一手文本里 **Submission history 只有 [v1]** 这一条是明确可核对的；但「无 v2」「字段为空」「确认未投稿」「仓库不存在」「无人复现」仍都不能作为否定性断言。

另外，收口报告提到的**腾讯新闻《给 AI 自我进化研究补一道工序：什么时候该换题》（2026-12-03）**是目前唯一可核实的中文二手传播线索，其中提到「单配置一次运行」与「首次 refresh 时点」问题——这与 §6.1 的一手自承方向一致，但属于媒体解读，**不能当作独立复现或社区质疑的一手证据**。

---

## 六、本轮新增的「被推翻 / 被强化 / 仍无法闭合」

**被推翻或修正**

| 前六轮表述 | 本轮修正 |
|---|---|
| 固定窗口对照只是 §31/§23 的局限条目 | §6.1 正文自己明写「首次两次刷新恰与三窗口重合、未证明选时更优」 |
| 训练 4096 / 评测 8192 是全部预算口径 | 还有 **16384**（pending 分叉的评测预算之一） |
| 1000 题独立重算 = 全部答案正确 | Appendix F 明写 **ga / hr 不在该有限审计内**；§7.1 另有 220/16,000 checker 失败 |
| 原型里 λ_stop 是可调超参 | A−B≡1 使其对动力学完全无影响；v6 已修 |
| v4/v5 的完成率红利随预算变化 | v4 的 train_window 不推进 `steps`，Macro11 完成率项恒定；v6 显式推进后三档预算才分叉 |
| R-Zero / L1 / Reasoning Gym 等的 arXiv 编号「已核实」 | 论文参考文献多为会议/期刊书目，**未列编号** |
| Comments / Journal-ref / License 字段为空 | 只能写「原页抓取未显示」 |
| 无 v2 / 无仓库 / 无社区复现 | 只能写「未取得证据」 |

**被强化**：§23 ✗「最优刷新时机未被证明」、§31「每条臂只训练一次」、§26 噪声标尺、v5 E12 功效分析、v5 E13 兜底口径、§28 健康门 → 预注册终点无读数的因果链。

**仍无法闭合**：`.tex` 的 `\institute` 原文（机构名称本身已由 PDF 署名页 logo 一手确认）、v2、Comments、Journal-ref、License、endorsers、会议 venue、GPU 型号与成本、`seerray-lab/a-rsi` 代码、社区独立复现、跨种子重复估计的实测 σ_train。

---

## 七、来源

- **一手**：`https://arxiv.org/pdf/2610.38568v1`（本地 50 页，第 1/13/14/30/31 页 PyMuPDF 逐字提取）；`https://arxiv.org/html/2610.38568v1`；用户提供的 abs 页一手文本。
- `A_RSI_第七轮_文献与元数据收口.md`（13 条参考文献逐条核验、arXiv 元数据、全部入口状态清单）。
- `A_RSI_v6_正文补读与固定窗口对照.md`（E17–E20 原型实验与数值）。
- `a_rsi_prototype/results/v6/metrics_v6.json`、`figure_round7_evidence.png`。

> 带「论文 / §xx / Appendix X」前缀的数字来自 arXiv 一手页面；带「原型 / v6」前缀的数字来自本地代码。σ_train=0.52 是情景假设，不是论文实测值。
