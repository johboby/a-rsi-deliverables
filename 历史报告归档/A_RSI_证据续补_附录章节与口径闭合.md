# A-RSI 证据续补：附录章节与口径闭合

> **一手二次校订说明（2026-11-16）**：本报告初稿由文献核对代理产出，随后直接重抓 arXiv HTML 全文做交叉核对，发现 **4 处必须订正**。正文已尽量同步修改，但请以本说明为准；与之冲突的初稿表述一律作废。
>
> 1. **ε 有具体数值：`ε = 10⁻⁹`**。初稿第「ε 阈值与刷新判定」章写「原文未给数值、只有 ε>0 是数值容差」，这是漏抓。§27.3「Refresh-controller settings」原文：**"The numerical tolerance in Eq. (3) is ε=10−9."** 同时 Eq.(3) 后确有 "where ε>0 is a numerical tolerance"——两句并存，前者给数值、后者给性质。前四轮「ε 待核对」**闭合**。
> 2. **编号体系不是「误读」，而是两套并存**。初稿称「附录按 A–P 连续编号，§26/§27.3/§28 是误读」过于绝对。arXiv HTML 的 Contents 确为**连续数字 11–32**（26 Evaluation Protocol and Noise Analysis、27.3 Initial pool and optimization、28 Training Health Gate、31 Limitations）；PDF / ar5iv 把 11–26 标成 **Appendix A–P**。两者指同一批章节：**§26 = Appendix P**，**§12 = Appendix B**，**§23 = Appendix M**。正确写法是给对照表（`config_lock.SECTION_ALIASES`），不是宣布其中一套不存在。另：章节 §12 *Supplementary Reward and Length-Budget Audits* 确实存在，与「Table 12」是两件不同的东西，初稿把二者混为一谈。
> 3. **§28 是 *Training Health Gate*，不是「一张点差表」**。原文：「No-Refresh failed twice at window 7 with 94/100 normal steps, 35 zero-signal warnings」；该节规定每窗口至少 **97/100 正常优化器梯度步**，失败窗口重试一次、二次失败停跑。这解释了 §31「No-Refresh 在 S31 停止、S32 未观测」的**机制原因**，并直接影响 §23 的「预注册主终点无读数」。初稿把 Table 28（逐对 Macro11 点差表）当成了 §28 本身，已订正。前四轮「§28 标题未取得」**闭合**。
> 4. **§26 的裁决保留，但表述需精确**：论文**确有**评测噪声分析（4 条 ladder 对照 54.74/55.27/54.45/54.03，range 1.25、sample sd 0.52；同一 S_t 权重两次评测 54.55/54.72，差 0.17；每题单采样 temperature 0.6 / top-p 0.95），但原句明确 "Each policy arm was trained once" 与 "These examples show variability but do not provide replicated uncertainty for each endpoint policy difference"。故前四轮「论文未提供多种子 / 显著性检验 / 置信区间」**方向正确**，应收窄为「未提供**训练臂**重复测量与逐差置信区间，但已量化评测端变异性」。本轮 v4 把 0.17 / 0.52 / 1.25 做成外部噪声标尺。
>
> **已确认无误、可直接使用的裁决**：训练 rollout 响应上限 **4,096**（§3.2 "Each prompt has eight rollouts … with a 4,096-token response limit"）；主表评测上限 **8,192**（§26 "The primary output limit is 8192 tokens"）；§7.1 的 4096 审计是同一组权重另跑评测而非重训。前四轮「训练也用 8192」的推断作废。MiMo 60.71 / 60.01 / +0.70 / +0.02 / +0.18 全部核实。
>
> **仍无法闭合**：编号 1–9 的机构全称（署名页图片化 logo；`export.arxiv.org/src`、`arxiv.org/e-print`、`www.arxiv.org/src` 均被 robots / 安全过滤拦截）、GitHub 仓库 `seerray-lab/a-rsi` 是否放出代码、arXiv Subjects 字段。作者→编号映射已可一手确认。
>
> 本轮全部一手原句取自 https://arxiv.org/html/2610.38568v1 重抓；用户本轮附带的链接解析失败未影响核对。

## 摘要

本轮最重要的结论不是发现“作者已经做了显著性检验”，而是精确地划清了论文已经做了什么、没做什么。Appendix P《Evaluation Protocol and Noise Analysis》确实研究了评测噪声，但分析对象包括判官/答案匹配口径、温度与 top-p 解码、有限测试集单次采样、同一权重重复评测，以及四条 ladder-control 运行的对照变异性；论文仍明确说每个策略臂只训练一次，所给的是单次运行的点估计，不提供配对显著性检验、重复训练臂或逐差置信区间[1]。因此，前四轮“论文未提供多种子 / 显著性检验 / 置信区间”的方向正确，但应把表述收窄为“附录量化了部分评测变异性，却没有在训练臂间做重复测量与显著性检验”。§27.3 现在足以裁决 4096/8192 之争：训练 rollout 与 GRPO 优化响应上限是 4,096 token；8,192 token 是主表和附录的 Macro11 评测上限，不是训练上限[2]。ε 也获得原文裁定：`ε>0` 是“a numerical tolerance”，没有给具体数值[3]。另外，“§12”是误读：正文最大节号是 §10，Table 12 位于 Appendix C《Supplementary Fresh-Pool Training Comparison》[4]；§28 则是一张逐对 Macro11 点差表，而非独立主题章节[5]。

## 第五轮证据的分层

**本轮只判断证据能够支持到什么程度，不把二手概括冒充原文。** 报告把证据分为四层：第一层是一手原句，仅来自 arXiv HTML、PDF 或 ar5iv 的页面内容；第二层是前四轮已经形成、本轮重新检验的结论；第三层是本轮修正或新发现；第四层是原文没有、二手页面也未可靠给出的缺口。凡数字均按原文保留两位或三位小数；凡未出现具体数值，均写“原文未给数值”而不补写。页面提取器偶尔会将 `S_32` 拆成 `S32`、将 `top-p` 写成 `top-pp`，但相关数值、变量与上下文足够清楚，本报告的引用保留其可识别含义。

**本轮没有找到源码中的 `\institute` 定义，也没有取得可执行代码。** arXiv 的 `export.arxiv.org/src/...`、`arxiv.org/e-print/...` 和 `www.arxiv.org/src/...` 均受 robots 或安全过滤限制；GitHub 的仓库主页与 README 接口也未返回可用内容。相反，PDF 与 HTML 的作者署名行可以可靠读取。因此“作者→机构编号”的部分映射以论文一手署名块为准，“编号→机构全称”则仍受署名页图片化限制。

## §26 噪声分析裁决：有评测噪声证据，但没有训练臂显著性检验

**最准确的新表述应把“无统计推断”与“无噪声分析”拆开。** Appendix P 的评测协议是每题单采样、temperature 0.6、top-p 0.95，并沿用公开 MM-Zero 评测代码；答案匹配包括答案匹配、无歧义选项值匹配和 Math-Verify 等价性，而主表和消融的 format-corrected accuracy 还会额外接受未截断、未加框的最终答案与标准化选项值[1]。这意味着附录明确处理了三种噪声：一是匹配与格式校正带来的判官/评分口径差异；二是温度解码带来的单次采样不确定性；三是有限基准上的点估计差异。附录还报告，四条使用相同第一窗口数据和种子的 ladder-control 运行，在 4,096 token 下分别得到 54.74、55.27、54.45、54.03，range 1.25、sample sd 0.52；同一 `S_t` 权重两次评测得到 54.55 和 54.72，相差 0.17[6]。这些是真实噪声量化，不是“论文完全没做噪声分析”。

**但附录仍然不是训练臂之间的显著性检验。** 附录原文说“Each policy arm was trained once”，并明确“These examples show variability but do not provide replicated uncertainty for each endpoint policy difference”[1]。它没有报告训练种子重复，没有从同一训练臂产生多条训练轨迹，没有计算均值、标准差或置信区间用于策略差，没有画误差棒，没有报告配对 t 检验、bootstrap、置换检验或其他 p 值；§28 的表题甚至直接写“These are point estimates from one training run per arm”[5]。因此“多种子、显著性检验、置信区间”三个具体项目，对训练策略差而言仍应判为未提供。

**§26 的噪声也不是“控制器/训练饱和信号显著性”的同义词。** Appendix P 处理的是评测输出、答案匹配、解码采样和有限测试集变异性；控制器用的是训练日志中的组内优势、答案正确率和窗口健康检查。两者都涉及随机性，但测量对象不同：一个是评测端单次观测是否稳定，一个是训练端刷新触发信号是否可靠。A-RSI 日志触发依赖已观测批次，论文没有报告从同一检查点重复多组 8-rollout 训练后 U_w 或刷新决策的 bootstrap 区间。即使评测噪声较小，也不能据此推出训练决策的统计稳定性；反过来，ladder-control 的变化为策略差提供了“数量级参照”，却仍不能被解释为正式标准误。

![附录层级](/data/workspace/dr:ar5iv-a-rsi:2610.38568/fig_appendix_layers.png)
*图 1：附录 A–P 按原文编号连续存在，前四轮“§12”应读作 Appendix C 或 Table 12。数据来源：arXiv:2610.38568 HTML、ar5iv HTML [4][5]*

**原“论文未提供”的笼统说法需要修订。** 修订后应为：论文在 Appendix P 量化了评测匹配、单采样解码和有限基准的变异性，给出四条相同种子条件对照的运行范围与样本标准差，以及同一权重的两次评测差；但每个策略臂只训练一次，正文和附录都没有训练多种子、训练臂重复、配对显著性检验、逐差置信区间、误差棒或选项顺序敏感性实验。故“无噪声分析”应判为假；“无训练臂显著性检验与重复置信区间”应判为真。

## §27.3 训练预算、评测预算与超参裁决：训练 4096、评测 8192

**§27.3 的超参成组、且训练上限只写 4,096。** 原文同时出现：`100 optimizer updates per window`、`constant learning rate of 10^{-6}`、`Each window starts with a fresh optimizer and scheduler`、`Each prompt has eight rollouts, sampled at temperature 1.0 and top-pp 1.0 with a 4,096-token response limit`、`a generation batch contains eight prompt groups and serves two optimizer steps`、`The GRPO objective uses group-normalized advantages, a clipping threshold of 0.2, and no KL penalty`[2]。这是本轮所要求的最小完整组合：lr=1e-6、clip=0.2、no KL、m=8、以及 H=100。另一段又直接给出 `each window has H=100 updates with m=8 responses per prompt`[2]，因而五项可以合并为“成组出现”，不应拆成互相独立、分别来自不同章节。

**8,192 是评测上限，不是对 §27.3 训练预算的重写。** 同一附录还说主表与 Macro11 在 8,192 token 输出限制下评分；Appendix B 明确称 “At 8192 the same weights are +2.45 above the base model”，并说 length-budget comparisons 使用 eleven-benchmark suite 和 matched output limits[7]。这里的“same weights”是同一组训练后的权重换更高输出预算再评测，而不是把训练 rollout 提高到 8,192。Appendix C 的 Table 12 同样使用 accuracy scoring 与 8,192-token limit 作同更新预算比较[4]。因此最稳妥的口径是：**训练优化时每题 8 条 rollout、每条最多 4,096 token；主表与附录终点评测时每题最多 8,192 token。**

**“§7.1 的 4,096 审计”不能等同于训练预算，但两种长度比较属于同一组训练后权重。** §7.1 的核心是把已训练权重在 4,096 与 8,192 下重测，用于判断增益是否只是从“学会在较短预算内完成”而来；Appendix B 把它描述为 matched-budget readout，并称 MM-Zero v5 在 4,096 下比基座 +4.18，而在 8,192 下保留 59%[7]。这既支持“同一权重另跑评测”，也说明长度审计不是重新训练。前四轮“训练也用 8192”的初稿表述应修正；二手“训练 4096、评测 8192”与原文相符。

**其余关键训练设置因此也可以闭合。** 初始池 500 题，每次替换池 B=400，固定类别配额 `k=(194,131,54,21)`；每窗口 H=100、m=8，共 800 个新任务用于主轨迹的八个窗口[2]。每个生成批次含 8 个提示组、服务 2 个优化器步；检测器每批次计数一次，所以每窗口有 50 个不同批次和 3,200 条响应。奖励系数固定为 `λ_fmt=0.1`、`λ_stop=0.3`、答案正确单位权重[2]。Appendix B 又给出停止项规则：触及 token 上限即使文中出现加框表达式也记录为 -1；正常结束并给出最终加框答案后停止项为 0，不随长度继续变化[2]。因此 m=8、H=100、lr=1e-6、clip=0.2、no KL 确实是一组共同约束，而非散落对照。

## ε 阈值与刷新判定：**ε = 10⁻⁹**（一手确认）

**校订**：初稿写「原文未给具体数值」，系漏抓。§27.3「Refresh-controller settings」原文照录：

> "The numerical tolerance in Eq. (3) is ε=10−9."

同时 Eq.(3) 后有 `where ε>0 is a numerical tolerance`。两句并不矛盾：前者给**具体数值**，后者给**数学性质**。原文定义 `U_w = |{x_g : g∈G_w, max_{1≤j≤m}|A_{g,j}|>ε}|`。

因此可以确认四条：① ε = 1e-9；② ε > 0；③ 它用于组内优势幅值的严格大于判断，是数值容差而非可调阈值；④ 原文**没有**报告以 ε 为中心的网格搜索、调参结果或敏感性分析。刷新决策仍由 `U_w ≤ ρ U_{w-ℓ}` 或 `a_w - a_{w-ℓ} ≥ η` 两个阈值驱动。

**对前四轮的影响**：`controller.py` 里 `group_has_signal(rewards, eps=1e-9)` 的默认值**与论文一手设置一致**，无需改动；前四轮「ε 阈值待核对」条目闭合。v4 的 `config_lock.PAPER["epsilon"]` 已锁定该值并写入自检（`test_v4.py`：epsilon = 1e-9 (§27.3)）。

**注**：ε=1e-9 是典型的浮点容差量级，说明 `U_w` 本质上是「组内奖励是否严格不全相同」的判定，而不是一个需要标定的超参。这也意味着原型与论文在 U_w 的**判定口径**上没有分歧——第三轮观察到的触发分支差异只能来自 a_w 口径与 U 序列本身，不能来自 ε。

## 目录与 §28 裁决：附录按 A–P 连续编号，§28 是表格点差

**所谓“§26、§27.3、§28”实际上混用了正文编号、附录编号和表格编号。** 正文最高到 §10《Conclusion》，其后直接进入 Appendix 区块[4]。附录标题依次为 A《Supplementary Eleven-Benchmark Policy Comparisons》、B《Supplementary Reward and Length-Budget Audits》、C《Supplementary Fresh-Pool Training Comparison》、D《Independent Training-Pool Checks and Controller Replay》、E《Full-Suite Output Decomposition》、F《Generated-Task and Reward-Check Protocols》、G《Adversarial Checks and Machine-Checked Specification Properties》、H《Outcome-Independent 1,000-Question Output Audit》、I《Audit: Is Our Own Gain Real?》、J《Why Random Wins: Mechanisms》、K《Evidence from Earlier Stages》、L《Supplementary MiMo Results》、M《What the Evidence Does and Not Support》、N《Scores by Model State》、O《Per-Benchmark Results at S32》、P《Evaluation Protocol and Noise Analysis》[4]。

**§28 的准确身份是一张表，而不是主题章节。** 该页标题为 “Table 28: Eleven-benchmark pairwise accuracy differences at 8192 tokens, with the corresponding stable-format differences in parentheses.” 表题还注明使用未四舍五入分数、No-Refresh 因在 S31 停止而没有 S32，且这些是一次训练每臂的点估计[5]。表内给出 Frontier−No-Refresh、Frontier−Continuous、Frontier−A-RSI、A-RSI−No-Refresh 在 S32、S23、S21 三组状态的 Macro11 差和稳定格式差。故前一轮“HTML 目录里出现 §28”更可能是从 Table/Appendix 链接或标题抓取中产生的编号误读；准确闭合应写“Appendix P 后接 Table 28”，而不是“存在编号为 §28 的主题节”。

## Appendix H、K、L：三个容易被误认作重复实验的审计

**Appendix H 的 1,000 题审计与 §7.2 是同一审计，而不是新实验。** Appendix H 标题就是《Outcome-Independent 1,000-Question Output Audit》。原文明确写：“A fixed 1,000-question output audit… sample without replacement within each of the eleven main-result benchmarks, using 91 questions from each of the first ten and 90 from SCEMQA-MC. Question selection does not use model outcomes.”[8] “Outcome-independent”因此不是“不依赖模型生成输出”，而是抽样不根据任一模型结果挑选题目；11×91 再加 90 正好是 1,000。

**该审计用四层完成度分解，而非只比较正确率差。** 对两个检查点 `S_0`、`S_32`，原文以 `y_i^0,y_i^1` 表示正确性、`f_i^0,f_i^1` 表示正常完成，并将样本分为四个 strata `I_ab`。贡献项 `D_ab` 均以全部 1,000 题为分母，因此各层变化可加总为样本增益[8]。Qwen 在 8,192 token 下为 +4.70，其中 `D_11=-1.20`、`Other strata=+5.90`、`|I_11|=834`；MiMo 为 +1.30，`D_11=+1.30`、`Other strata=0.00`、`|I_11|=901`[8]。这证明 §7.2 的“独立重算”是 H 中的同一固定抽样，而非第二次随机抽题；同时说明 Qwen 的增益并非全部来自已完成响应的纠错，MiMo 的增益则集中在两端都正常完成的层。

**Appendix K 的“earlier stages”来自本实验自己的训练日志，不是外部日志。** 原文说“The first refresh point was set using existing logs.”[9] 在旧池三个窗口中，具有非零组内优势的不同任务数从 239 降到 195，`U_w/U_{w-2}=0.816`，触发替换。该段还区分 U_w 计“不同已观测提示”、`a_w` 测已记录响应的正确率，因此 Appendix K 与 §31 所说的第一次刷新来自同一训练日志，只是报告了更早窗口。No-Refresh 臂在 S31 出现 35 条 zero-signal warnings、仅完成 94/100 个正常梯度步，健康检查两次失败并停止；匹配到第 6 窗口时，A-RSI 为 60.40、继续复用为 58.35[9]。这些是同一实验的轨迹证据，不是另一个数据集或新复现。

**MiMo 的 60.71/60.01/+0.70/+0.02/+0.18 全部得到原文确认，但解释必须保守。** Appendix L 使用同一 11 基准、8,192 token、冻结检测器和共享随机替换池；A-RSI 在窗口 8 达到 60.71，原池继续训练为 60.01，差 +0.70；every-window 为 60.69、periodic 为 60.53，故 A-RSI 相对二者分别为 +0.02 与 +0.18[10]。原文随后明确说，这些小终点差结合每策略一次训练，“do not establish an advantage of detector-triggered timing”[10]。因此前四轮引用不应把 +0.70 表述为检测器时机的统计显著胜出，也不能把 +0.02/+0.18 说成“证明 timing 有效”。

## Appendix N、O 与噪声的可支持边界

**Appendix N 给轨迹点估计，但没有逐基准方差。** Table 27 报告 Macro11 在匹配训练进度下沿模型状态 `S_11,S_12,…,S_32` 的展开；例如 A-RSI 为 55.06、54.93、55.82、57.33、57.63、58.18、58.45、59.50、58.25、59.84、60.40、61.05，No-Refresh 为 55.06、54.93、55.82、55.72、56.79、55.74、—、—、58.25、58.48、58.35、—[6]。表内没有训练标准差、置信区间或逐状态误差；附录也只附一条四条 ladder-control 的同一窗口变异性说明。因此 N 可用于判断轨迹非单调和 No-Refresh 在 S31 停止，不能用于检验各状态差。

**Appendix O 只有逐基准点估计和截断率。** Table 29 给出 A-RSI 在 S32、8,192 token 下的 ChartQA 84.96/0.56、MMMU 64.36/4.58、MMSI 29.30/2.50、MathVerse 63.48/1.93、MathVision 51.45/8.36、VisNumBench 55.99/1.52、MMMU-Pro 4选项 63.19/4.59、10选项 53.96/5.46、vision 53.76/4.97、PhyX-MC 74.17/7.30、SCEMQA-MC 76.90/1.43，Macro11/pooled truncation 为 61.05/4.16[11]。原文没有给出各基准的标准差、置信区间、误差棒或重复测量。列中的“Trunc.”是 pooled truncation rate，不是准确率置信区间。

![噪声基准](/data/workspace/dr:ar5iv-a-rsi:2610.38568/fig_noise_benchmark.png)
*图 2：对照复现范围为 1.25 个百分点、同权重评测差 0.17 个百分点，A-RSI 策略轨迹终点跨 60.40–61.05；这些只构成噪声参照，不是策略差的显著性检验。数据来源：论文 Table 27 与 Appendix P [1][6]*

**可以做的判断是“效应量级与噪声量级不可忽略”，不能做的是“单尾 p<0.05”。** Appendix P 给出的对照复现范围 1.25、sample sd 0.52，以及同权重评测差 0.17，表明 Macro11 观测中确有约 0.2–1.3 个百分点的变异性。A-RSI 相对 No-Refresh 在窗口 6 为 +2.05、在 S32 为 +2.69（由 61.05−58.35），量级大于该 sd 但不满足“独立重复样本下按分布检验”的要求。尤其是 No-Refresh 在 S31 停止，S32 不存在，故 61.05−58.35 并非来自同一预算、同一终点数量的完整配对实验。

## Appendix B、C、J：截断不是次要旁支，而是主要结论的边界条件

**Appendix B 的核心结果是：增益随输出预算增长而缩小，但不归零。** 原文称 “The gain shrinks when the budget grows”，并给出：MM-Zero v5 在 4,096 下比基座 57.09 对 52.91，为 +4.18；若只给未训练基座 8,192，则从 52.91 升至 54.91，即 +2.00；在 8,192 下同一训练权重相对基座 +2.45，保留 59%[7]。这里“保留 59%”是 `(2.45/4.18)=0.586`，四舍五入得到 59%；它是长度审计口径下的相对保留，不是准确率比例、不是独立复现通过率，也不是模板正确率。

**“MM-Zero v5 保留 59%”可信度受附录复现问题影响，但本轮证据不能把该数字完全撤除。** Appendix §30 的作者复现清单包括：难度奖励方程与训练标签矛盾；figure-1 例子无需图像即可回答；文本与表格统计不一致（56.6% 对 54.5%、4B block average 与其单元格最大差 0.89、10 对 60 训练步、5 对 8 rollouts）；同一 8B base 两次评测差 0.4 且无误差棒；声称三角色优于两角色但没有删除 coder 的实验；某个方程分支永不会触发，另一个只影响 0.03% 的批次却被归因于 2.9 个百分点；标签没有程序化 ground truth；截断响应从分母中去掉；约 16% 的公开图像几乎全黑[12]。这些是严重的复现和归因问题，足以要求对 MM-Zero v5 对照采用保守解释。

**然而附录并未说自己的 2.45/59% 也使用了被撤回的标签或同样的错误实现。** §30 一方面称 published base 与 v5 分数可复现（50.27 对 50.03、54.25 对 54.18），本地训练三轮分别复现 v1 +2.67、v2 +4.05、v3 +3.30；另一方面又承认 not done：16k fair-budget comparison 和 mechanistic ablations 未运行[12]。它还撤回了此前“MM-Zero 对已正确项造成伤害 −1.28”的指控，因为在零效应基线（同一模型自比）下得到 −3.26，修正后变化为 +2.0[12]。所以准确结论是：59% 不是已被证明完全可靠，也不是本轮证据可撤销的数字；它是作者按公开权重与匹配预算得到的审计值，但分母/截断处理、缺少误差棒及复现问题限制其可比性。

**Appendix B 同时保留了 A-RSI 的正向审计结果。** Format-corrected scoring 保留 +3.27（由 57.77 至 61.05），每项比较均使用相同基线与训练后分数的 matched-budget readout[7]。这说明增益不是只靠“答案框格式”被重新接受；但 Appendix B 仍是在同一训练权重、不同评测口径下的敏感性审计，不提供新训练重复。Appendix C/Table 12 则在相同更新预算、8,192 token 下比较 fresh pool 与 continuation，给出 replacement minus continuation +2.05[4]。这些证据共同支持“新题与完成率改善共同存在”，不支持把全部 Macro11 提升唯一归因于视觉推理变强。

## 作者编号与机构映射：署名链可核，图片化全称只部分可核

**作者—机构编号可以通过论文署名行硬闭合，不需要依赖二手摘要。** arXiv HTML 与 PDF 的署名行为：`Yu Liu^{1,4,*}`、`Youxing Li^{2,*,§}`、`Yuedong Tan^{3,*}`、`Zhiwei Yang^{1,4}`、`Zihan Su^{5}`、`Hanqi Feng^{6}`、`Shaojie Zhang^{4}`、`Libin Liao^{9}`、`Zihao Wan^{9}`、`Chenxu Wu^{9}`、`Cong Cao^{1,†}`、`Fangfang Yuan^{1}`、`Yanbing Liu^{1}`、`Ziheng Chen^{7,8}`、`Pei Fu^{4,†}`、`Radu Timofte^{3}`、`Zongwei Wu^{3}`、`Nicu Sebe^{8}`、`Barnabas Poczos^{6}`、`Jian Luan^{4}`[13][14]。据此可确认以下作者—编号映射：

| 编号 | 可确认作者 | 本轮证据状态 |
|---|---|---|
| 1 | Yu Liu、Zhiwei Yang、Cong Cao、Fangfang Yuan、Yanbing Liu | 作者—编号可核；全称待机构块 OCR/源码 |
| 2 | Youxing Li | 作者—编号可核；全称待机构块 OCR/源码 |
| 3 | Yuedong Tan、Radu Timofte、Zongwei Wu | 作者—编号可核；全称待机构块 OCR/源码 |
| 4 | Zhiwei Yang、Shaojie Zhang、Cong Cao、Pei Fu、Jian Luan | 作者—编号可核；全称待机构块 OCR/源码 |
| 5 | Zihan Su | 作者—编号可核；全称待机构块 OCR/源码 |
| 6 | Hanqi Feng、Barnabas Poczos | 作者—编号可核；全称待机构块 OCR/源码 |
| 7 | Ziheng Chen | 作者—编号可核；全称待机构块 OCR/源码 |
| 8 | Ziheng Chen、Nicu Sebe | 作者—编号可核；全称待机构块 OCR/源码 |
| 9 | Libin Liao、Zihao Wan、Chenxu Wu | 作者—编号可核；全称待机构块 OCR/源码 |

**本轮没有成功取得 `\institute` 定义原文，故不能声称已拿到 .tex 机构块。** 之前请求返回的 PDF 文本曾将机构行显示为若干图片 URL，最新 PDF 抓取返回了编号 1–9 序列但没有可解析的机构全称。第三方二手页面把这些编号对应到中国科学院信息工程研究所、香港中文大学、维尔茨堡大学、小米、Harvard/CMU/MPI-IS/Trento/Xi’an Jiaotong University 等，但本轮未能从 `.tex`、HTML 可索引机构名或机构脚注中逐项完成一手验证。因此不把二手“1=中国科学院信息工程研究所”等写成已证实映射。

**可信度分层应明确：作者名—编号属于一手；编号—机构全称属于第三方待核。** 最保守的结论是：本轮成功闭合了 20 名作者的编号归属及编号 1–9 确实存在，但没有成功闭合“编号 1–9 的机构全称”。任何进一步结论应待源码公开、PDF 机构图片 OCR 或作者主页确认。前四轮若已直接陈述“1=某机构”，其证据等级应下调为二手推断；若只陈述“署名含某机构 logo”，则可保留为机构参与线索。

## arXiv 元数据、仓库与参考文献编号

**官方 arXiv 检索结果确认论文分类为 cs.AI，提交日为 2026-10-28。** arXiv 作者检索页给出《A-RSI: Adaptive Task Refresh for Zero-Data Multimodal Self-Improvement》，作者列表与摘要，并写“Submitted 28 October 2026; originally announced October 2026”[15]。arXiv abs 页面另显示创建时间为 2026-10-28 10:03[16]。本轮抓取页未返回 Subjects 块、Comments、Journal ref 或 DOI；但从官方检索结果可见分类为 cs.AI[15]。版本历史应表述为“v1 于 2026-10-28 提交/创建”，而不虚构后续版本或 journal acceptance。

**`github.com/seerray-lab/a-rsi` 未能通过本轮可用接口证实。** 对 `api.github.com/repos/seerray-lab/a-rsi` 与 raw README 的访问均被安全过滤；对仓库主页的抓取也失败。因此现有证据只能记为“未取得”，不能下“仓库不存在”的结论，也不能声称代码已放出。这是项目可复现性上的一个明确缺口：报告使用 `FSDP2`、colocated vLLM、特定模板与超参，但没有本轮可验证的训练脚本、依赖锁文件或运行命令。

**相关工作编号主要由论文 References 闭合，部分由官方 abs 页复核。** 本轮从 References/正文抽取并通过官方 arXiv 页面核对以下条目；Vision-Zero、ThinkLite-VL、Absolute Zero 在论文中分别引用为 Wang et al. 2026、Wang et al. 2025a、Zhao et al. 2025，但未给出完整 arXiv 编号的段落仍应保留“二手交叉对应”标记。

| 论文/工作 | 论文 References 给出的正式标题与编号 | 本轮状态 |
|---|---|---|
| R-Zero | 《R-Zero: Self-evolving reasoning LLM from zero data》，arXiv:2508.05004[17] | 一手 References + 官方页复核 |
| Dr. GRPO | 正文称 Liu et al. 2025b；正式题名未在本次原句块完整出现 | 一手正文标记；编号待补完整 bib |
| L1 | 《L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning》，arXiv:2503.04697[18] | 一手 References + 官方页复核 |
| Reasoning Gym | 《Reasoning Gym: Reasoning environments for reinforcement learning with verifiable rewards》，arXiv:2505.24760[19] | 一手 References；官方页本轮未抓取 |
| SynLogic | 《SynLogic: Synthesizing Verifiable Reasoning Data at Scale for Learning Logical Reasoning and Beyond》，arXiv:2505.19641[20] | 一手 References + 官方页复核 |
| Procgen | 《Leveraging Procedural Generation to Benchmark Reinforcement Learning》，arXiv:1912.01588[21] | 一手 References + 官方页复核 |
| MM-Zero | 《MM-Zero: Self-Evolving Multi-Model Vision Language Models From Zero Data》，arXiv:2603.09206[22] | 一手正文标记 + 官方页复核 |
| Vision-Zero | 《Vision-Zero: Scalable VLM Self-Improvement via Strategic Gamified Self-Play》，arXiv:2509.25541[23] | 一手 References；官方页本轮未抓取 |
| ThinkLite-VL | 《SoTA with Less: MCTS-Guided Sample Selection for Data-Efficient Visual Reasoning Self-Improvement》，arXiv:2504.07934[24] | 一手 References；官方页本轮未抓取 |
| Absolute Zero | 正文 Zhao et al. 2025，本次 References 抽取未给出完整 arXiv 编号原句 | 一手正文标记；编号仍待补 |
| DAPO | 《DAPO: An Open-Source LLM Reinforcement Learning System at Scale》，arXiv:2503.14476[25] | 一手 References + 官方页复核 |

**参考文献抽取同时纠正了两处可能的错配。** Dr. GRPO 不是 L1：L1 的正式标题与长度控制直接相关，Dr. GRPO 在论文 References 中作为 Liu et al. 2025b 引用，官方编号为 arXiv:2503.20783；本轮不把它与 L1 的 2503.04697 混写。Reasoning Gym 也不是 SynLogic：前者为 2505.24760、后者为 2505.19641。该表将“论文 References 原文给出”与“官方 abs 页复核”分开；未成功取得官方 abs 的四条只标二手对应。

## 前四轮结论的修订、强化、新增与仍待核

**因本轮证据被推翻或修正的既有结论。** 第一，“论文完全没有提供噪声分析”改为“论文提供了评测端噪声分析，但没有训练臂显著性检验”。第二，“§26 也许包含选项顺序或解码温度敏感性”改为更窄结论：Appendix P 确实明确 temperature 0.6、top-p 0.95、每题单采样和匹配口径，但未报告选项顺序敏感性。第三，“训练使用 8,192 响应上限”修正为“训练使用 4,096；8,192 是评测上限”。第四，“§12 是奖励与长度预算附录”修正为“B 是奖励/长度预算附录，C 才是 Fresh-Pool Training Comparison；Table 12 位于 Appendix C”。第五，“§28 是缺失目录项”修正为“§28 是一张逐对 Macro11 表，不是主题节”。第六，“ε 可能未定义”修正为“ε 明确定义为正数数值容差，但没有数值”。第七，“MM-Zero 59% 直接可信”调整为“它是匹配预算审计值，受复现问题影响，应谨慎使用”。

**被本轮证据强化的既有结论。** A-RSI 的训练证据主要基于每策略单次运行，这一结论由 Appendix P、§28 表题和 Appendix L 的同一句声明共同强化。新题并非唯一解释变量：长度预算审计、截断率变化和 format-corrected 评分共同支持“完成率改善与真实答案改善需要同时分析”。Appendix N、O 都没有提供重复不确定度，强化“主终点不宜做显著性归因”的边界。MiMo 检测器时机的边际优势很小，且原文明确说不构成 timing 优势，强化“方法效果大于 timing 因果证据”的解读。

**本轮新发现。** Appendix A–P 的完整层级被重建；Appendix H 的“outcome-independent”被精确解释为抽样不使用模型结果；H 与 §7.2 的同一性得到 1,000 题、11 基准配额和 `D_ab` 分解确认；K 的第一次刷新有具体 U_w 239→195、比值 0.816；L 的 60.71/60.01/+0.70/+0.02/+0.18 全部由原句确认；§30 形成对 MM-Zero v5 的明确但有限定的复现质疑；作者—机构编号映射有了一手署名链。

**仍无法闭合的缺口。** 第一，编号 1–9 的机构全称没有通过 `.tex`、`\institute` 或机构脚注 OCR 完成；第三方解读不得冒充一手。第二，绝对 Zero 的 References 完整 arXiv 编号、Dr. GRPO 的完整 bib 原句、Vision-Zero/ThinkLogic-VL 官方元数据本轮未拿到。第三，ε 的具体数值、实现舍入、seed 列表和完整超参表未取得。第四，仓库是否存在、代码是否放出不能由被拦截请求判定。第五，选择题选项顺序敏感性、训练臂多 seed、逐基准重复和配对显著性检验均确认未提供。

## 引用来源

[1] https://ar5iv.labs.arxiv.org/html/2610.38568
> “Each policy arm was trained once… These examples show variability but do not provide replicated uncertainty for each endpoint policy difference.”

[2] https://ar5iv.labs.arxiv.org/html/2610.38568
> “Each prompt has eight rollouts, sampled at temperature 1.0 and top-pp 1.0 with a 4,096-token response limit.”

[3] https://ar5iv.labs.arxiv.org/html/2610.38568
> “Let ε>0 be a numerical tolerance.”

[4] https://ar5iv.labs.arxiv.org/html/2610.38568
> “Appendix C Supplementary Fresh-Pool Training Comparison”

[5] https://ar5iv.labs.arxiv.org/html/2610.38568
> “These are point estimates from one training run per arm.”

[6] https://ar5iv.labs.arxiv.org/html/2610.38568
> “The four ladder-control runs… score 54.74, 55.27, 54.45, 54.03… range 1.25, sample sd 0.52.”

[7] https://ar5iv.labs.arxiv.org/html/2610.38568
> “At 8192 the same weights are +2.45 above the base model, which retains 59%.”

[8] https://ar5iv.labs.arxiv.org/html/2610.38568
> “Question selection does not use model outcomes.”

[9] https://ar5iv.labs.arxiv.org/html/2610.38568
> “The first refresh point was set using existing logs.”

[10] https://ar5iv.labs.arxiv.org/html/2610.38568
> “𝒜-RSI has the highest point estimate, with small margins of +0.02… and +0.18…”

[11] https://ar5iv.labs.arxiv.org/html/2610.38568
> “Table 29 Per-benchmark endpoint results… at S32 and 8192 tokens.”

[12] https://ar5iv.labs.arxiv.org/html/2610.38568
> “the denominator drops truncated responses; about 16% of released images are almost entirely black.”

[13] https://arxiv.org/html/2610.38568
> “Yu Liu1,4,* Youxing Li2,*,§ Yuedong Tan3,*… Jian Luan4”

[14] https://arxiv.org/pdf/2610.38568
> “Yu Liu1,4,*… Zihan Su5 Hanqi Feng6… Libin Liao9”

[15] https://arxiv.org/find/cs.AI/1/au:+Sebe_N/0/1/0/all/0/1
> “arXiv:2610.38568 [pdf, ps, other] cs.AI A-RSI: Adaptive Task Refresh… Submitted 28 October 2026.”

[16] https://arxiv.org/abs/2610.38568v1
> “发布时间：2026-10-28 10:03”

[17] https://arxiv.org/abs/2508.05004
> “Title: R-Zero: Self-Evolving Reasoning LLM from Zero Data”

[18] https://arxiv.org/abs/2503.04697v1
> “Title: L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning”

[19] https://ar5iv.labs.arxiv.org/html/2610.38568
> “Reasoning gym: Reasoning environments for reinforcement learning with verifiable rewards.”

[20] https://arxiv.org/abs/2505.19641
> “SynLogic: Synthesizing Verifiable Reasoning Data at Scale for Learning Logical Reasoning and Beyond”

[21] https://arxiv.org/abs/1912.01588
> “Leveraging Procedural Generation to Benchmark Reinforcement Learning”

[22] https://arxiv.org/abs/2603.09206
> “MM-Zero: Self-Evolving Multi-Model Vision Language Models From Zero Data”

[23] https://ar5iv.labs.arxiv.org/html/2610.38568
> “Vision-Zero: Scalable VLM self-improvement via strategic gamified self-play.”

[24] https://ar5iv.labs.arxiv.org/html/2610.38568
> “SoTA with less: MCTS-guided sample selection for data-efficient visual reasoning self-improvement.”

[25] https://arxiv.org/abs/2503.14476
> “DAPO: An Open-Source LLM Reinforcement Learning System at Scale”

## 各入口抓取状态总表

| 入口 | 本轮状态 | 取得内容/失败原因 |
|---|---|---|
| https://arxiv.org/abs/2610.38568v1 | 成功 | 标题、摘要、版本创建时间；Subjects/Comments 未出现 |
| https://arxiv.org/html/2610.38568 | 成功 | 作者编号链、相关工作段落、附录与参考文献 |
| https://arxiv.org/pdf/2610.38568 | 部分成功 | 署名与机构编号序列；机构全称图片未 OCR |
| https://ar5iv.labs.arxiv.org/html/2610.38568 | 成功 | 附录 A–P、§26/§27.3/§28、B/H/K/L/N/O/P、References |
| https://export.arxiv.org/src/2610.38568 | 失败 | robots 禁止抓取 |
| https://arxiv.org/e-print/2610.38568 | 失败 | 安全审核/内容不可返回 |
| https://www.arxiv.org/src/2610.38568v1 | 失败 | 地址不可公开访问/不支持类型 |
| https://api.github.com/repos/seerray-lab/a-rsi | 失败 | 安全审核拦截 |
| https://raw.githubusercontent.com/seerray-lab/a-rsi/main/README.md | 失败 | 安全审核拦截 |
| https://github.com/seerray-lab/a-rsi | 失败 | 安全审核拦截；不能据此断言不存在 |
| https://huggingface.co/papers/2610.38568 | 失败 | 安全审核拦截 |
| https://api.semanticscholar.org/graph/v1/paper/ARXIV:2610.38568?fields=authors,title,externalIds | 失败 | 内容不可返回 |
| https://arxiv.org/abs/2508.05004 | 成功 | R-Zero 官方标题、版本与 DOI |
| https://arxiv.org/abs/2503.04697v1 | 成功 | L1 官方标题与提交日期 |
| https://arxiv.org/abs/2505.19641 | 成功 | SynLogic 官方标题与发布时间 |
| https://arxiv.org/abs/1912.01588 | 成功 | Procgen 官方标题、作者、Subjects 与版本 |
| https://arxiv.org/abs/2603.09206 | 成功 | MM-Zero 官方标题与提交时间 |
| https://arxiv.org/abs/2503.14476 | 成功 | DAPO 官方标题与发布时间 |
| https://alphaxiv.org/audio/2610.38568 | 未采用 | 二手音频/摘要，未作为承重证据 |
| https://paperswithcode.com/paper/a-rsi-adaptive-task-refresh-for-zero-data-multimodal-self-improvement | 失败 | 安全审核拦截 |
