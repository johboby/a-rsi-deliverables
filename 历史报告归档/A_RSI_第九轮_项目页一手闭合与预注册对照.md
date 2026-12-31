# A-RSI 第九轮：官方项目页一手闭合与预注册对照

> **一手来源**：`https://seerray-lab.github.io/A-RSI`（官方项目页，本轮首次核实存在）；`https://export.arxiv.org/abs/2610.38568v1`；本地 `arXiv:2610.38568v1` PDF 50 页（本轮补读 **p13 / p24 / p25**，并复核 p26）；`https://arxiv.org/abs/2509.25541`（Vision-Zero 外部书目行）。
> **配套**：`A_RSI_v8_项目页一手闭合与预注册对照.md`（E25–E29 原型数值与图）、`A_RSI_研究总览与勘误卡.md`（唯一可信索引）。
> **校订立场**：不把「抓取未显示」写成「字段为空」；不把搜索索引片段当成页面直抓正文；不把外部书目行回填成论文 References；不把数据集许可当作论文许可；原型绝对值不冒充论文复现。
> **本轮性质**：一端是把悬了八轮的「项目仓库是否存在」与几处二手数字钉到一手；另一端是把第八轮列的四条下一步真正跑成可冻结的预注册实验。

---

## 摘要：项目页自己写了 "What it does not show"

第八轮把本地 50 页 PDF 全部逐页提取，定位到一个结构性识别缺陷：`n_min=3, ℓ=2` 让 Eq.(4) 第一次可判定就在窗口 3，而固定三窗口的首次换池点恰也是 3，所以 Appendix U 要的 *random-refresh control on a fixed three-window schedule* 在设计上无法把「检测器选时」与「最小观察期」分开。当时这是**从论文规则推出的原型结论**。

第九轮找到官方项目页 `seerray-lab.github.io/A-RSI`，页面上直接写着：

> "**What this shows**: once the training log says a pool is spent, random fresh tasks keep the loop climbing. **What it does not show**: that the log picks a better moment than a fixed schedule."
>
> "**One training run per policy.** Replacement also shrinks the active pool from 500 to 400 tasks, so **+2.05 is evidence for the combined policy, not for freshness alone**."
>
> "**Window 1 of at least 3 on this pool, too early to decide.**"
>
> "Both executed refreshes came after three windows, where a three-window schedule would also refresh."
>
> "**8 / 8** tested replacement-selection rules scored below a random draw."

三句话把第八轮的「三因素混淆」「`n_min=3` 结构性下界」「不能归因于自适应时机」全部独立背书。同时页面导航是 "Paper arXiv **Code coming soon** Demo interactive"——前八轮一直写「不能断言存在，也不能断言不存在」的项目仓库，本轮可以改成：**页面确实存在，代码标注即将放出，尚无公开仓库内容**。

原型侧把第八轮列的四条下一步跑完（E25–E28），并产出可冻结的预注册文档（E29）。最重要的两个新结果：**E26 的 2×2×2 里「时机」主效应恰为 0**；**E27 按 Q.3 排除 format 后，Eq.(4) 的主导分支从 acc 翻成 U**——v4 P1 的结论原来是口径错误造成的。

---

## 一、为什么需要第九轮

| 第八轮留下的缺口 | 本轮处理 |
|---|---|
| 「项目仓库不能断言存在，也不能断言不存在」（拖了八轮） | 官方项目页首次核实；`Code coming soon` |
| 下一步 1：把固定窗口对照的首次换池点移出窗口 3 | **E25** 等预算 Fixed-2/3/4/5 + 随机化时刻 |
| 下一步 3：三因素拆解 Table 12 的 +2.05 | **E26** 2×2×2：池内容 × 池大小 × 时机 |
| 下一步 4：新增 correctness+termination 第三流 | **E27** 按 Q.3 排除 format，重放 v4 P1 |
| 下一步 6：按论文建议报告 base at relaxed limit / 截断率 / 双预算 | **E28** Table 11 一手重算 + 三档预算投影 |
| 下一步 7：预注册与工程纪律 | **E29** `prereg_v8.json`（含 hash、排除规则、Holm、功效） |
| 遗漏：50 页虽全部提取，但 p24/25 未逐字核对 | 本轮补读 Table 7/8/9/10 |
| 遗留元数据（Vision-Zero 书目行、v2、License、DOI 状态） | 再核一次，部分闭合、其余如实保留 |

---

## 二、官方项目页逐条核对

### 2.1 存在性与代码状态

| 项 | 一手内容 | 前轮状态 → 本轮 |
|---|---|---|
| URL | `https://seerray-lab.github.io/A-RSI` | 未取得 → **已核实存在** |
| 导航 | `Paper arXiv Code coming soon Demo interactive` | — |
| 代码 | `Code coming soon` | 「不能断言存在/不存在」→ **项目页存在，代码尚未放出** |
| Demo | `Demo interactive` | 可交互演示，数字来自论文，亮点格子是示意 |

页面自注：*"Lit = Uw: distinct logged prompts whose 8 rollouts got different rewards. The count is from the paper; which cells are lit is illustrative."* 以及 *"Shown to you; the controller never sees it."* —— 后者是零泄漏约束的交互表达。

### 2.2 交互演示中的一手数字

- `Pool 1 · old · 500 tasks`（**初始池 500 的独立确认**，与 §4 / Q.3 一致）
- `239 prompts still teaching (Uw) of 500`
- `85% of w1 = 203`（`239 × 0.85 = 203.15`）
- `Window 1 of at least 3 on this pool, too early to decide.` —— **`n_min=3` 的官方可视化**
- `Solver · GRPO, 100 updates per window`
- S11–S32 全序列：`St 57.77 → S11 58.08 → S12 58.25 → S13 58.75 → S21 59.84 → S22 60.12 → S23 60.40 → S31 60.24 → S32 61.05`
- 来源注：*"St = 57.77 from the results text; S11–S32 from the Qwen benchmark table; U counts and Δa from the appendix controller table; pool mixes from the appendix."*
- 头条：`57.77 → 61.05 Macro11 after eight continuation windows on Qwen3-VL-8B`；`+2.05 over continued training on the old pool at matched window 6 (60.40 vs 58.35)`；`800 vs 3,200 fresh tasks for 61.05, against 60.64 for refreshing every window (timing and selection both differ)`

**作者编号与角色**：搜索索引片段给出完整串 `Yu Liu1,4,* / Youxing Li2,§ / ... / Jian Luan4`，以及 `*Equal contribution · §Project lead · †Corresponding authors` 与编号 1–9；但页面直接抓取未返回该段（返回模型标注为 "lacks author contribution annotations"）。**因此这一项标为「搜索索引片段层」，需人工浏览器复核，不写成页面正文一手**。前轮由 PDF 署名页 logo 确认的机构全称仍然有效。

### 2.3 官方自我限定（对前轮结论的独立背书）

| 项目页原句 | 对应前轮结论 |
|---|---|
| *What it shows: once the training log says a pool is spent, random fresh tasks keep the loop climbing.* | ✓「训练日志能识别池耗尽」 |
| *What it does not show: that the log picks a better moment than a fixed schedule.* | ✓ Appendix M ✗「detector finds the best refresh time」 |
| *One training run per policy. Replacement also shrinks the active pool from 500 to 400 tasks, so +2.05 is evidence for the combined policy, not for freshness alone.* | ✓ 第八轮 E24 三因素混淆，且比 Table 12 表注更明确 |
| *Both executed refreshes came after three windows, where a three-window schedule would also refresh.* | ✓ §6.1 / Appendix A.3 |
| *scores 59.59 against 59.89 for refreshing every two windows (−0.30)* | ✓ §6.1 的 −0.30 |
| *The results support the implemented fresh-pool policy in this run, without establishing that the detector selects a better time than a fixed schedule.* | ✓「不能归因于自适应时机」 |
| *Window 1 of at least 3 on this pool, too early to decide.* | ✓ 第八轮 `n_min=3` 结构性下界 |
| *8 / 8 tested replacement-selection rules scored below a random draw* | 见下节核对 |

### 2.4 「8/8」的一手核对

项目页的 8/8 **不是新实验**，而是对论文已有表格的汇总：

- §6.2 Table 5「Four windows, every-window refresh」七个变体：`Failure-prioritized −2.63`、`Learnable-band −1.90`、`Always-wrong −2.40`、`Ladder −0.82`、`Always-increase −0.48`、`Truncation-aware −0.05`、`All-tier −1.19`，共享 `Random control 60.29`；
- Table 5「Eight windows, detector-triggered refresh」的 `Frontier 59.59, −1.45`，对照 `Random control (A-RSI) 61.05`；
- 7 + 1 = **8 个，全部低于各自随机对照**。

Appendix A.4 Table 10 另给出同样八行的 stable-format 差值：`−2.60 / −1.95 / −2.37 / −0.90 / −0.58 / −0.01 / −1.26 / −1.40`，并注明 *"Differences are descriptive single-run estimates"*、*"the first two blocks share the every-window random control"*、*"they are not independent replications"*。

---

## 三、PDF p24/25 补读：Table 7/8/9/10

第八轮把 50 页全部逐页提取，但逐字核对的重点页列表里没有 p24/25。本轮补上，把几处中文二手数字锚定到一手。

### 3.1 Table 7（Appendix A.1，p24）

| 臂 | Accuracy (gain over St) | Fresh tasks | Gain/1k | LJ | Trunc. % | Sentinel |
|---|---:|---:|---:|---:|---:|---|
| St (start) | 57.77 | 0 | – | 54.83 | 14.34 | WATCH |
| No-Refresh | Halted at S31 | 0 | – | – | – | – |
| Frontier | 59.59 (+1.82) | 800 | 2.28 | 58.19 | 8.14 | OK |
| Periodic | 59.89 (+2.12) | 1,200 | 1.77 | 58.40 | 10.33 | OK |
| Continuous | 60.64 (+2.87) | 3,200 | 0.90 | 59.12 | 8.44 | OK |
| **A-RSI** | **61.05 (+3.27)** | **800** | **4.09** | **59.54** | **4.16** | OK |

表注：*"Parentheses give the gain over St; LJ averages judge accuracy over the same eleven benchmarks. Truncation is pooled over 22,042 items. The sentinel uses the 114 retained yes/no items."*

三个要点：
1. **A-RSI 与 Frontier 同用 800 题却差 1.45 分**，`Gain/1k` 4.09 vs 2.28 —— 差别来自选题，不是题量。
2. `St → A-RSI` 截断率 **14.34% → 4.16%**、LJ **54.83 → 59.54**、增益 **+3.27**，正是中文二手（AILog 等）转述的三个数，本轮锚定到一手。
3. Sentinel 从 WATCH 变 OK，对应 Appendix P 的 114 个 yes/no 题与 COLLAPSE/WATCH/OK 规则。

### 3.2 Table 8（视觉类型，p24）

St → A-RSI 的准确率变化与截断率变化（pp）：

| 类型 | n | ΔAcc | ΔTrunc |
|---|---:|---:|---:|
| Geometry | 4,588 | +3.64 | −13.84 |
| Chart | 2,960 | +2.03 | −0.88 |
| Table | 1,181 | +2.03 | −7.20 |
| Counting | 447 | +6.94 | −10.74 |

表注：*"The fixed annotations are restricted to benchmarks retained in the eleven-set suite; the science MC sets have no visual-type annotations and are excluded."* 计数与几何的截断下降最大，再次说明「学会在预算内写完」是增益的重要成分。

### 3.3 Table 9 / Appendix A.2 / A.3（p24–25）

- A.2：*"This comparison evaluates the complete refresh intervention, including replacing the original pool with a newly constructed pool; **it does not isolate freshness from every difference in pool composition**."*
- A.3：*"With frontier selection in both arms, detector-triggered refresh scores 59.59 at S32, versus 59.89 for refreshing every two windows. This comparison provides no evidence that the tested detector timing improves accuracy."* 以及 *"Those observed actions coincide with a fixed three-window schedule. Consequently, the existing trajectory does not establish an advantage of history-dependent timing over that schedule."*
- A.3 还写：*"They differ in both timing and selection, so the +0.40 score difference cannot be attributed to timing alone and does not establish equivalence."*
- Table 9 与 Table 4 数值一致（A-RSI 59.84 / 60.40 / 61.05，800 新题；No-Refresh 58.48 / 58.35 / –）。

### 3.4 Table 10（p25）

八行 `(Accuracy, Stable)` 差值见 2.4 节。另 A.4 记：*"At its second refresh the frontier controller moved six pointer steps up (hr +3, mvS +2, mvF +1), after which its truncation rose to 8.14% and its score fell."* 以及 *"The Qwen decisions reported in Section 5.3 are all supported by the decline in Uw; the accuracy-increase condition does not fire alone."*

---

## 四、遗留元数据：本轮复核结果

### 4.1 arXiv export abs（`https://export.arxiv.org/abs/2610.38568v1`）

| 字段 | 结果 |
|---|---|
| 版本 | **仅 v1**，2026-10-28 10:03:42 UTC，13,832 KB；无 v2 |
| Subjects | Artificial Intelligence (cs.AI) |
| DOI | `https://doi.org/10.48550/arXiv.2610.38568` |
| Submission from | Youxing Li Rick |
| Comments / Journal-ref / License / view license / Authors 展开列表 / 会议 venue | **原页抓取未显示** |

**DOI 注册状态存在抓取口径不一致**：搜索索引片段里出现 `arXiv-issued DOI via DataCite (pending registration)`，而直接抓取的 export abs 正文未显示该字样。两种口径都不能单独定论，**只能写「需人工浏览器复核」，不能判空、也不能断言已注册**。

### 4.2 Vision-Zero 独立书目行（部分闭合）

外部一手书目行已取得：

> *Vision-Zero: Scalable VLM Self-Improvement via Strategic Gamified Self-Play*, arXiv:2509.25541, 2025-09-29；代码 `github.com/wangqinsi1/Vision-Zero`；HF `huggingface.co/papers/2509.25541`。腾讯新闻（2025-10-11）给出作者与机构中文转述。

**限定**：这是外部书目行，**A-RSI 论文 References 里的独立条目仍未取得**，不能据此断言该文被正式引用。前轮「Vision-Zero 只能标正文提及层匹配」的判断仍成立，只是外部行补全了。

### 4.3 中文二手数字的一手锚定

| 二手来源 | 转述数字 | 一手锚点 |
|---|---|---|
| AILog | 截断率 14.34%→4.16%、LJ 54.83→59.54、格式校正 +3.27、项目页「即将放出」 | Table 7 p24；项目页导航 |
| AGI Hunt | 800 vs 3,200、57.77→61.05 | Table 7 / §5.2 |
| alphaXiv 中文页 | Macro11 定义、每策略一次 | Appendix P / Table 4 表注 |
| 腾讯新闻（2026-12-03 前后） | 中文传播线索 | 仍为二手 |

### 4.4 仍未闭合

`.tex` 的 `\institute` 原文（机构名称本身已由 PDF 署名页 logo 闭合）、A-RSI References 内 Vision-Zero 独立条目、**主训练臂终点的实测 σ_train**、v2 / Comments / Journal-ref / **论文 License**（p23 的 MM-Vet CC BY-NC 4.0 是数据集许可，不是论文许可）/ endorsers / 会议 venue / GPU 型号与成本 / 项目仓库代码（`Code coming soon`）/ 社区独立复现 / 论文 pending 的 ±λ_stop 真实训练结果 / 16k 公平预算对照。

---

## 五、v8 五个实验：把四条下一步跑完

详细数值、五张图与复跑命令见 `A_RSI_v8_项目页一手闭合与预注册对照.md` 与 `a_rsi_prototype/results/v8/`。这里只列改变结论的部分。

### E25 等预算固定时刻对照

把固定臂首次换池点移出窗口 3，并配成**等新题预算**（每臂恰好 2 次换池 / 800 题）：Fixed-2 (2,5)、Fixed-3 (3,6)、Fixed-4 (4,7)、Fixed-5 (5,7)，外加每 seed 随机化首次换池点（∈{2,4,5}）。

- A-RSI 首次刷新恒在窗口 3；与 Fixed-3 的配对端点差**恰为 0**。
- 与首次换池点在 3 之外的四个臂都出现非零差，最大 `+0.0942 pp`（A-RSI − Fixed-5），仍低于 §26 同权重评测差 0.17。
- Holm 后 **0/5 显著**；按 Q.3 锚定 σ=0.4635，最乐观仍需 **406 次/臂**，想检出任意时刻差异（最小 δ=0.0083）需 **52,246 次/臂**。

**结论从「对照在设计上不可分离」推进为「可分离、等预算，但单次运行不足以检出」**。这正是 Appendix U 与项目页 "What it does not show" 要的量化边界。

### E26 2×2×2 拆开 +2.05

{池内容 reused/fresh} × {池规模 400/500} × {时机 fixed3/detector}，每单元 8 配对种子。主效应：池内容 `+0.3402`、池规模 `+0.0466`、**时机 `+0.0000`**；content×size 交互 `−0.0683`。

**时机主效应恰为 0** 不是巧合，而是第八轮 E24 的结构性结论在分解里的直接体现：默认参数下检测器与 Fixed-3 决策序列完全相同。项目页与 Appendix A.2 的 "combined policy" / "does not isolate freshness" 由此得到一个可测量的分解版（**绝对值不是论文复现，可对照的是三因素结构**）。

### E27 第三流 correctness+termination

Q.3 一手原句：*"Dynamic resampling checks variance in correctness plus termination reward and **excludes the format term** ... The detector reads those logged advantages after resampling."*

v8 新建三分量奖励，按 ct 方差筛组、在同一批保留组上读含三项的 logged advantages。结果：

| 口径 | 首窗口保留组 | (ρ=0.85,η=0.10) 主导 | u_only | acc_only | both |
|---|---:|---|---:|---:|---:|
| full 方差筛组（v4 P1，含 format） | 363 | **acc** | 0 | 3 | 0 |
| ct 方差筛组（Q.3，排除 format） | 268 | **U** | 4 | 0 | 2 |
| 仅 correctness | 206 | – | – | – | – |

首窗口 format 分量额外保留 **95** 个「仅格式有信号」的组，把 U_w 序列抬平、让 acc 分支反客为主；换成 Q.3 口径后 U_w 从 268 单调衰减到 38，主导分支翻成 U，与 §6.3 *"The accuracy condition never fires alone"* 一致。**Q.3「排除 format」不是形式细节，而是会改变 Eq.(4) 主导分支的实质口径**；v4 P1 的 acc 主导结论由此被修正，v6 E19 把 λ_stop 接到 dynamic group survival 的修复方向得到一手口径依据。

Appendix D 的 α 扫描（终止项占辅助信号比例）：`3/11` 个 α 触发，首次触发在 **α=0.8** —— 排除 format 后，终止项须占辅助信号约八成以上，第二次刷新才由终止项坍缩驱动。

### E28 按论文自己的规范报告

> "Zero-data self-improvement results should report, at a minimum, the base model at the same relaxed limit, the truncation rate of every model, and the gain at two or more limits."

从 Appendix B Table 11 一手数字重算（相对同一输出预算下的未训练 base）：MM-Zero v5 `4.18 → 2.45`（**保留 58.85%**），A-RSI S32 `4.08 → 3.25`（**保留 79.66%**），未训练基座 4096→8192 白拿 **+2.00**。这正是 Appendix B 与 Appendix T 的 59% / 80% 两个数。Table 7 同时提供五臂截断率、LJ 与 sentinel。**第九轮起所有结论必须注明评分口径**：Table 7 的 61.05 与 Table 11 的 58.16 不是同一把尺子。

### E29 预注册文档

`results/v8/prereg_v8.json`：主终点 S32 Macro11 差值，主对比 Fixed-5；每臂最少 3 seeds、探索性 8 seeds、确认性最乐观 406 次/臂；排除规则（健康门重试一次、二次失败停跑）、兜底估计量（窗口 6 共同比较 + LOCF 敏感性）、Holm α=0.05、Q.3 σ 锚定的功效表、三流日志契约、2×2×2 拆解设计、报告规范；带冻结时间戳与内容 hash。

---

## 六、勘误更新

### 第九轮新闭合

| 前轮表述 | 本轮修正 |
|---|---|
| 「项目仓库不能断言存在，也不能断言不存在」 | **官方项目页已核实存在**；`Code coming soon`，尚无公开代码 |
| 「+2.05 同时改变三件事」是 Table 12 表注推断 | 项目页原句 `evidence for the combined policy, not for freshness alone` 独立确认 |
| 「`n_min=3` 结构性下界」是原型推断 | 项目页 `Window 1 of at least 3 ... too early to decide` |
| 「MM-Zero 59% / A-RSI 80%」散见二手 | Table 11 一手重算 0.5885 / 0.7966 |
| 中文二手的 14.34%→4.16%、LJ 54.83→59.54、+3.27 | 全部锚定到 Table 7 |
| 「8/8 选题规则输给随机」未见汇总 | Table 5 七变体 + Frontier 核对，项目页汇总属实 |
| v4 P1 用 full_rewards 方差 | Q.3 应排除 format；**E27 证明主导分支会翻转** |
| 「A-RSI ≡ Fixed-3 不可分离」 | E25 等预算对照可分离，但 Holm 后 0/5 显著 |
| Vision-Zero 无独立书目行 | 外部一手书目行已取得；论文 References 内仍未取得 |
| 「附录 A 只到 Table 9」 | 补到 Table 10 与 A.2/A.3 原句 |

### 被强化

§23 ✗ 清单、Appendix U 固定窗口对照缺口、§31 每臂一次、Q.3 σ 锚定、v6 E20 Holm 纪律、v6 E19 的 λ_stop 修复方向、v7 E24 的 `n_min=3` 批评、v5 E13 兜底口径。

### 仍无法闭合

见 §4.4。特别提醒两条**不要误写**：项目页作者编号与角色来自搜索索引片段（页面直抓未返回该段）；DOI 注册状态两种抓取口径不一致。

---

## 七、下一步（按优先级重排）

1. **按 `prereg_v8.json` 在真实栈跑等预算固定时刻对照**：每臂 ≥3 seeds 起步，主对比 Fixed-5；同时报告新题预算与 `U_corr / U_ct / U_full` 三流序列。
2. **实测主训练臂终点的 σ_train**：把 Q.3 的 `[0.263, 1.728]` 收窄，否则所有功效数字都还带一个数量级的不确定性。
3. **在真实栈复现 E27 的三流口径**：确认排除 format 是否真的把 Eq.(4) 主导分支翻成 U —— 这是 Q.3 与 v4 P1 之间最实质的分歧。
4. **做完论文 pending 的 ±λ_stop 匹配分叉**（8192 / 16384 双预算、1000 题固定评测框）。
5. **三因素实验上真实栈**：E26 的「时机主效应 = 0」若在真实栈仍成立，等于把「自适应时机」从 +2.05 里彻底摘出去。
6. 项目仓库公开后核对实现与论文的 reward / resampling 口径；继续清理 `.tex` 与剩余元数据。
7. 按 Appendix B 规范报告：base at same relaxed limit、每个模型的截断率、两个以上预算的增益。

---

## 八、来源

- **一手**：`https://seerray-lab.github.io/A-RSI`（第九轮首次取得）；`https://arxiv.org/pdf/2610.38568v1`（本地 50 页，PyMuPDF；本轮补 p13/24/25）；`https://export.arxiv.org/abs/2610.38568v1`；`https://arxiv.org/abs/2509.25541`；用户提供的 abs 页一手文本。
- `A_RSI_v8_项目页一手闭合与预注册对照.md`（E25–E29 原型数值与图）。
- `A_RSI_第八轮_全文逐页闭合与口径再校订.md`、`A_RSI_v7_全文逐页闭合与种子锚定.md`、`A_RSI_研究总览与勘误卡.md`。
- `a_rsi_prototype/results/v8/metrics_v8.json`、`prereg_v8.json`、`figure_round9_evidence.png`；`config_lock.py`（137 条一手事实）。
- 前八轮本地报告与 `results/*/metrics*.json`。

> 带「论文 / §xx / Appendix X / 项目页」前缀的数字来自一手；带「原型 / v8」前缀的数字来自本地代码。Q.3 四种子是 plateau check，不是主训练臂终点方差；MM-Vet 的 CC BY-NC 4.0 是数据集许可，不是论文许可；项目页作者角色来自搜索索引片段，需人工浏览器复核。
