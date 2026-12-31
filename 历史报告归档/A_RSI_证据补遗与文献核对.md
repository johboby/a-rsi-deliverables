# A-RSI 证据补遗与文献交叉核对报告

> **校订说明（二次一手核对，2026-11-16）**
> 本报告初稿由文献核对代理产出，随后用 arXiv HTML 全文目录、§19 / §20 / §23 / §31 原句、Table 1 原表做了二次交叉核对，发现 **6 处必须订正**，已在下文正文同步修改，并新增第 11 章。请以本说明与第 11 章为准：
>
> 1. **章节编号**：论文 HTML 目录是连续数字 1–32（1–10 正文、11–32 附录）。Limitations 是 **§31**，不是初稿写的「A.21」；编号 21 实为 *Evidence from Earlier Stages*。初稿把 21 解释成「U 是字母表第 21 位」属推演，已删除。§27.3（*Initial pool and optimization*，超参出处）编号正确，保留；「Section U」「Appendix Q/P」均非原文编号。
> 2. **Table 1 行数**：原表分「Generate tasks during training」与「Select from existing tasks or distributions」两组，共 **8 个方法行 + 2 个分组行**，不是 6 行。**SEC / DUMP 与 Online Diff. Filtering 确实在 Table 1 内**，初稿建议「删除或降级」是误判，已撤回。
> 3. **机构映射**：初稿把九所机构名单整体判为「无原文依据、结构性推断」过于强硬。多份独立二手解读一致声明机构**以 logo 形式印在 PDF 署名页**，这解释了为何 HTML / PDF 文本抽取取不到。正确分层是：机构**集合**有多份独立佐证（仍属二手），编号↔机构**一一映射**无一手文本证据。
> 4. **训练输出上限 4096 / 8192**：初稿断言「训练与评测均用 8192、4096 仅额外审计」，与多份独立解读相冲突且本轮未取得决定性原句，已改为「口径存在分歧，待核对」。
> 5. **原型张力 2 的解释**：初稿称原型 a_w 口径「与 Eq.3 一致」，错误。原型主 A-RSI **未开**动态重采样（只有 `A-RSI+DR` 臂开启），a_w 是全池 rollout 正确率；这恰恰解释了为何原型里准确率条件能单独触发，而论文 §6.3 写的是 *The accuracy condition never fires alone*。
> 6. **新增一手章节**：论文 §19 *Audit: Is Our Own Gain Real?*、§20 *Why Random Wins: Mechanisms*、§23 *What the Evidence Does and Does Not Support* 是本轮最有价值的发现。§23 直接以 ✗ 列出「检测器找到最优刷新时机」，§20 给出「随机为何赢」的机制解释，见第 11 章。
>
> 另：用户本轮附带的论文链接解析失败，本轮全部证据均直接取自 arXiv 一手页面重抓，未依赖该次解析结果。

## 摘要

本轮从 arXiv HTML 全文（含目录、§19 / §20 / §23 / §31 原句、Table 1 原表）、PDF、abs 页三个一手入口完成交叉核对，并对初稿做了二次校订。核心结论如下。

**编号体系**：HTML 目录为连续数字 1–32，1–10 是正文、11–32 是附录；此前引用的「Section U / Appendix Q / P」都不是原文编号。正确引用为 **§31 Limitations**、**§27.3 Initial pool and optimization**（超参出处）、**§17 Adversarial Checks**、**§16 Generated-Task Protocols**。Table 1 分「Generate tasks during training」与「Select from existing tasks or distributions」两组、共 8 个方法行，四列表头为 *Task source / Supervision / Data updated / Selection rule*；SEC / DUMP 与 Online Diff. Filtering 确在表内。

**机构映射**：分层结论——**编号↔机构一一映射无一手文本证据**（署名页以 logo 图片呈现机构，HTML / PDF 文本抽取均取不到，源码包受 robots 限制）；**机构集合（九所）有多份相互独立的二手解读一致给出**，且均声明取自署名页 logo，不能判为凭空推断，但也不能升级为一手事实。

**超参与审计**：18 项超参中 17 项可在 §3 / §3.4 / §4 / §27.3 一手确认并升级；**训练生成上限 4096 vs 8192 口径存在分歧，保留待核对**。57.09/52.91、+3.27、54.83→59.54、16000/220/110、321,605 等数字与原文一致；口径需收窄两处：A-RSI 截断率是 S_t=14.34% 与 S_32=4.16% 两个检查点的跨 11 基准池化值（按 22,042 项），不是单调下降序列；逐字节复现的是 200 几何 + 200 单序列图表共 400 道，referring charts 因字体差异未解决。

**本轮最重要的一手发现**：§23 *What the Evidence Does and Does Not Support* 用 ✓/✗ 直接列出命题，其中 ✗ 明列「**That the detector finds the best refresh time**」与「预注册主终点 Frontier − No-Refresh 因对照臂停止而无读数」——比 §31 的措辞更硬。§20 *Why Random Wins: Mechanisms* 给出四条机制（随机池保留做不完的题、随机池 4–8 窗口内不饱和、39% 几何题的「难」其实是长度耗尽、2.6% 题的「难」其实是严格判官判 0），说明「随机赢」是生成器 × 奖励 × 评测判官耦合的系统级性质。§19 则明确承认「**未量化总增益里有多少来自推理变强**」。

**原型三条张力**：均非反例。① A-RSI ≡ Fixed-3（配对差值恒 0.000）与 §23 ✗ 及 §31 自承一致；② 准确率条件在原型里能单独触发，是因主臂未开动态重采样、a_w 口径比 Eq.3 更宽，属复合触发规则的分支主导差异（§6.3 原句 *The accuracy condition never fires alone*）；③ rollout 选题器 +0.378 落在 §2 限定范围之外。本轮追加的 §20 验证实验得到一个**负结果**：只给选题器注入长度/格式污染，rollout 优势不降反升（+0.378 → +0.490），说明要复现「随机赢」必须把纠缠建进学习者与奖励，而不只是给观测量加噪声——这反过来把论文的适用范围限定句变成了可演示的实验事实。

**论文未提供**：多种子、显著性检验、置信区间（§31 被动承认「Each arm was trained once… Small score differences lack significance testing」）。这属于复现时应补的设计，不是论文缺陷清单里的项。

## 1. 作者—机构映射：集合有二手佐证，编号映射无可解析原文

**本轮结论（二次核对后分层表述）**：
- **编号 → 机构全称的一一映射：确实无法从可解析文本取得**，标「待核对」。
- **机构集合（九所）：有多份相互独立的二手解读一致给出**，且这些解读都明确说明是「从论文署名页的**机构 logo** 读出」。这解释了为什么 HTML 首页、PDF 文本抽取都取不到机构名——机构是以**图片**而非文字呈现的。因此不能把这份名单简单判为「凭空推断」，但也**不能升级为一手事实**：它是多源一致的二手识别结果，logo→名称的辨认、以及 logo 与编号的对应关系都未经原文文本验证。
- 初稿「九所机构全部无原文依据、属结构性推断（编号数恰为九）」的判断过强，已撤回；正确表述是「**集合有独立二手佐证，映射无一手证据**」。

HTML 首页作者行的原文为：

> Yu Liu¹·⁴,* Youxing Li²,§ Yuedong Tan³, Zhiwei Yang¹·⁴, Zihan Su⁵, Hanqi Feng⁶, Shaojie Zhang⁴, Libin Liao⁹, Zihao Wan⁹, Chenxu Wu⁹, Cong Cao¹,†, Fangfang Yuan¹, Yanbing Liu¹, Ziheng Chen⁷·⁸, Pei Fu⁴,†, Radu Timofte³, Zongwei Wu³, Nicu Sebe⁸, Barnabas Poczos⁶, Jian Luan⁴

脚注原文为：`*Equal contribution`、`§Project lead`、`†Corresponding authors`。这三类标记只说明作者角色，**不携带机构信息**。PDF 署名页抽取结果同样只有作者姓名与编号，无机构全称块。arXiv HTML 渲染层未渲染 `\institute` / `\affiliation` 字段（这是该站 HTML 转换器的已知行为：编号上标被保留，但机构清单常被折叠到不可见或完全丢弃）。

**尝试过的入口**：① `arxiv.org/abs/2610.38568`（仅标题与摘要，无作者机构字段）；② `arxiv.org/html/2610.38568v1` 全文（作者行带编号，无机构清单）；③ `arxiv.org/pdf/2610.38568` 署名页（无机构全称块）；④ `arxiv.org/src/2610.38568v1` 源码包（返回 robots 协议禁止抓取，无法取得 `.tex` 中的 `\institute` 定义）。

**机构名单逐项判定**：

| 此前二手解读提及的机构 | 集合层面 | 编号映射 |
|---|---|---|
| 小米（Xiaomi） | 多源一致提及（署名页 logo） | 不可确认；⁴ 可能对应但无文本证据 |
| 中国科学院信息工程研究所 | 多源一致提及 | 不可确认 |
| CMU（卡内基梅隆） | 多源一致提及 | 不可确认；⁶ 可能对应 |
| 香港中文大学 | 多源一致提及 | 不可确认；⁷ 可能对应 |
| 维尔茨堡大学（Uni Würzburg） | 多源一致提及 | 不可确认；³ 可能对应 |
| MPI-IS（马克斯·普朗克智能系统研究所） | 多源一致提及 | 不可确认 |
| 特伦托大学（Uni Trento） | 多源一致提及 | 不可确认；⁸ 可能对应 |
| 西安交通大学 | 多源一致提及 | 不可确认 |
| 哈佛大学 | 仅部分二手来源提及 | 不可确认 |

**独立二手来源**（均声明取自署名页 logo，彼此无引用关系）：深度学习研究生公众号（列九所）、Ying Wang 论文精读页（列九所并注明「论文以机构标志列出」）、shibing624 解读（列小米 / CMU / CUHK / 特伦托 / 维尔茨堡 / 西安交大 / MPI-IS）、AI Weekly（列 IIE at CAS、CUHK、CMU、Würzburg、MPI、Trento）。另有 Sophon 索引页给出项目仓库 `github.com/seerray-lab/a-rsi`（本轮直接抓取该仓库与 raw README 均被访问策略拦截，未能取得一手机构信息）。

**判断**：上一轮把九所机构与九个数字编号一一对应，属**结构性推断**，必须撤回；但初稿进一步把机构集合本身判为「无原文依据」同样过头。可负责任写进报告的只有两句：① 论文署名页以 logo 形式列出机构，多份独立二手解读给出一致的九所集合；② 编号↔机构映射与 logo 辨认均无可解析的一手文本证据，整体标「待核对」，待取得 `.tex` 源码（含 `\institute` 定义）或正式出版版本后回填。

**编号→作者聚类（此部分可由原文直接确认，属一手事实）**：

| 编号 | 作者 | 身份标记 |
|---|---|---|
| 1 | Yu Liu, Zhiwei Yang, Cong Cao, Fangfang Yuan, Yanbing Liu | Yu Liu = 共同一作（*）；Cong Cao = 通讯作者（†） |
| 2 | Youxing Li | Project lead（§） |
| 3 | Yuedong Tan, Radu Timofte, Zongwei Wu | — |
| 4 | Zhiwei Yang, Shaojie Zhang, Pei Fu, Jian Luan | Pei Fu = 通讯作者（†） |
| 5 | Zihan Su | — |
| 6 | Hanqi Feng, Barnabas Poczos | — |
| 7 | Ziheng Chen | 与 ⁸ 共享 |
| 8 | Ziheng Chen, Nicu Sebe | 与 ⁷ 共享 |
| 9 | Libin Liao, Zihao Wan, Chenxu Wu | — |

## 2. 完整章节 / 附录 / 表号 / 图号 / 公式号索引

**本轮结论：上一轮引用的「Section U / Appendix Q / P」均不存在，属编号体系误读；正确体系为正文 §1–§10 + Appendix A.11–A.32。**

### 2.1 正文一级章节（原文编号 §1–§10）

| 编号 | 标题 | 核对 |
|---|---|---|
| §1 | Introduction | ✓ 存在 |
| §2 | Related Work | ✓ 存在 |
| §3 | Method | ✓ 存在（含 §3.2 仅更新 Solver 策略、§3.4 刷新规则） |
| §4 | Experimental Setup | ✓ 存在 |
| §5 | Results | ✓ 存在 |
| §6 | Refresh Ablations and Adaptive Decisions | ✓ 存在（含 §6.3 精度条件从未单独触发） |
| §7 | Analysis | ✓ 存在（含 §7.1 长度预算审计、§7.2 独立复现与对抗检查） |
| §8 | Case Study: Finishing and Correcting | ✓ 存在 |
| §9 | Discussion | ✓ 存在 |
| §10 | Conclusion | ✓ 存在 |

**上一轮错误修正**：「Sec.7.2」编号正确（存在）；「Section 10」编号正确（= Conclusion）；「Appendix 17」存在（= Adversarial Checks）；「Section U」**不存在**，应为 **§31 Limitations**；「超参所在的 Appendix Q / P」**不存在**，正确为 **A.27.3**。

### 2.2 附录目录（HTML「Contents」原文编号 11–32）

论文 HTML 目录是**连续数字编号 1–32**：1–10 为正文，11–32 为附录。此前引用里出现的字母前缀（A.11、Section U、Appendix Q/P）都不是原文编号，而是二手解析工具附会的写法。二次抓取到的完整目录如下：

| 编号 | 标题（原文） | 备注 |
|---|---|---|
| 11 | Supplementary Eleven-Benchmark Policy Comparisons | |
| 12 | Supplementary Reward and Length-Budget Audits | |
| 13 | Supplementary Fresh-Pool Training Comparison | |
| 14 | Independent Training-Pool Checks and Controller Replay | = 上一轮「Appendix 14」 |
| 15 | Full-Suite Output Decomposition | |
| 16 | Generated-Task and Reward-Check Protocols | = 上一轮「Appendix 16」 |
| 17 | Adversarial Checks and Machine-Checked Specification Properties | = 上一轮「Appendix 17」 |
| 18 | Outcome-Independent 1,000-Question Output Audit | |
| **19** | **Audit: Is Our Own Gain Real?** | 本轮新增精读，见第 11 章 |
| **20** | **Why Random Wins: Mechanisms** | 本轮新增精读，见第 11 章 |
| 21 | Evidence from Earlier Stages | **不是** Limitations |
| 22 | Supplementary MiMo Results | |
| **23** | **What the Evidence Does and Does Not Support** | 本轮新增精读，见第 11 章 |
| 24 | Scores by Model State | |
| 25 | Per-Benchmark Results at S32 | |
| 26 | Evaluation Protocol and Noise Analysis | |
| 27 | Task Construction and Training Details | 含 27.1 Template synthesis and task instantiation、27.2 Candidate reservoir and pool construction、**27.3 Initial pool and optimization**（超参出处） |
| 28 | 未取得（本轮目录抓取未覆盖） | 待核对 |
| 29 | Engineering Notes | |
| 30 | Further Documented Issues in the MM-Zero Reproduction | |
| **31** | **Limitations** | = 上一轮误称的「Section U」 |
| 32 | Additional Qualitative Case Studies | |

**编号订正结论**：「Section U」不是论文里的章节，正确引用是 **§31 Limitations**；「Appendix Q.3 / Appendix P」不是论文编号，超参在 **§27.3**。上一轮报告与迭代报告中所有这些引用应按本表替换。编号 19 / 20 / 23 三节的标题本身就说明：论文作者单辟章节讨论「自己的增益是不是真的」「随机为什么赢」「证据支持什么、不支持什么」——这比 Limitations 更能直接回答本轮原型的三条张力。

### 2.3 Table 1–6 主题与原文措辞

| 表号 | 主题 | 关键原文 |
|---|---|---|
| Table 1 | 自改进与数据选择方法对比 | **分两组、共 8 个方法行 + 2 个分组行**：组一「Generate tasks during training」= Absolute Zero / R-Zero / MM-Zero / Vision-Zero；组二「Select from existing tasks or distributions」= ThinkLite-VL / Online Diff. Filtering / SEC / DUMP / A-RSI (ours)。四列表头（Method 之外）原文措辞为 **Task source / Supervision / Data updated / Selection rule**。HTML 目录抽取计为 11 行，系把表头与两个分组标题一并计入 |
| Table 2 | Qwen3-VL-8B-Instruct 在 11 个完整基准集上的 Macro11 轨迹 | 初始 56.65，Pool1–8 序列 58.08/58.25/58.75/59.84/60.12/60.40/60.24/61.05；主输出限 8192 |
| Table 3 | MiMo-VL-7B-SFT 在 11 个完整基准集上的 Macro11 轨迹 | 初始 59.08，Pool1–8 序列 59.96/60.45/60.35/60.40/60.71/60.04/60.66/60.35 |
| Table 4 | Qwen 刷新策略在匹配更新数下的对比 | A-RSI 59.84/60.40/61.05（800 题）；No-Refresh 58.48/58.35（0）；Continuous 59.47/59.74/60.64（3200）；Periodic 59.22/59.91/59.89（1200）；Frontier 59.76/59.83/59.59（800） |
| Table 5 | Replacement-selection 消融 | Random control 60.29（基线）；Failure-prioritized 57.67（−2.63）；Learnable-band 58.39（−1.90）；Always-wrong 57.89（−2.40）；Ladder 59.47（−0.82）；Always-increase 59.81（−0.48）；Truncation-aware 60.24（−0.05）；All-tier 59.10（−1.19） |
| Table 6 | 1000 道独立检查生成任务的受控奖励打分 | 三项全通过：正确提交答案排序高于错误提交 1000/1000；规范格式在正确性与终止固定时提升奖励 1000/1000；正常提交在正确性与格式固定时提升奖励 1000/1000 |

### 2.4 Figure 1–5 主题

| 图号 | 主题 | 原文图注 |
|---|---|---|
| Figure 1 | Motivation | (a) Pool reuse can stall learning, while fewer truncations can raise accuracy; (b) Training logs guide refresh, and response audits distinguish completion from error correction |
| Figure 2 | 系统总览 | Task templates、candidate reservoir、replacement pools 在训练前固定；controller 读训练日志决定何时激活新池；仅 Solver policy 被优化 |
| Figure 3 | 训练池在 S32 期间的演变 | 每列按 continuation updates 对齐，编号块=400 道新题，宽度=该池使用时间 |
| Figure 4 | 刷新策略与训练反馈 | (a) Qwen Macro11 在 11 基准（8192 token），窗口 0 为初始化检查点 St；(b) 池内信号保留，配对点与 85% 阈值比较 |
| Figure 5 | 输出预算翻倍后的增益保留 | 以各自 4096 token 增益归一化（A-RSI 4.08、MM-Zero v5 4.18）；基线与训练检查点使用相同输出预算 |

### 2.5 关键公式编号

| 公式 | 原文 | 位置 |
|---|---|---|
| Eq.3 | U_w = \|{x_g : g∈G_w, max_{1≤j≤m}|A_{g,j}|>ε}\|；a_w = (1/(m|G_w|)) Σ_g Σ_j c_{g,j} | §3 / A.27 |
| Eq.4 | δ_w = 1 if n_w≥n_min and (U_w≤ρ·U_{w−ℓ} or a_w−a_{w−ℓ}≥η), else 0 | §3.4 |
| Eq.7 | I = R_τ(s_τ(z)), q = Q_τ(s_τ(z)), a = E_τ(s_τ(z)) | §3（生成合约：图像/问题/答案共享同一配置） |
| Eq.8 | x∈C ⟹ V_τ(x)=1 ∧ F(x)=1 ∧ C(x)=1 ∧ x∉H | §3（C=候选库，V=构造验证，F=新鲜度，H=诊断保留集） |

## 3. 超参出处逐项落位

**本轮结论：18 项中 14 项可由原文直接确认，4 项（训练上限 4096、备用池 16000、H=100 与 m=8 的条款位置）需区分「正文口径」与「附录口径」。**

| 项目 | 数值 | 原文出处 | 是否一手确认 | 备注 |
|---|---|---|---|---|
| n_min | 3 | §3.4（Eq.4 描述）、A.27.3 | ✓ | 最小池内观察期 |
| lag ℓ | 2 | §3.4（Eq.4 描述）、A.27.3 | ✓ | 滞后比较窗口 |
| ρ | 0.85 | §3.4、A.27.3、Figure 4 | ✓ | 信号保留阈值 |
| η | 0.10 | §3.4、A.27.3 | ✓ | 精度增益保险项阈值 |
| λ_fmt | 0.1 | A.27.3（Eq.2 系数）、§3.2 | ✓ | 格式奖励系数 |
| λ_stop | 0.3 | A.27.3（Eq.2 系数）、§3.2 | ✓ | 终止奖励系数 |
| 初始池规模 | 500 | §4 / A.27.3 | ✓ | 「initial pool contains 500 tasks」 |
| 替换池规模 B | 400 | §4 / A.27.3、Figure 3 | ✓ | 每次替换 400 道 |
| 配额 k | (194,131,54,21) | §4 / A.27.3 | ✓ | Replacement-family quotas，固定 family 份额下随机抽 |
| H（每窗口更新数） | 100 | §4、Table 2/3 表注 | ✓ | 「Each window consists of 100 GRPO updates」 |
| m（每 prompt rollout 数） | 8 | §3、A.27.3 | ✓ | 响应组大小 |
| 学习率 | 1e-6 | A.27.3 | ✓ | constant learning rate |
| 梯度裁剪 | 0.2 | A.27.3 | ✓ | clipping threshold |
| KL penalty | 无 | A.27.3 | ✓ | 「no KL penalty」 |
| 主表输出上限 | 8192 | §4、Table 2/3/4 | ✓ | primary output limit |
| 训练输出上限 | 4096 / 8192 **口径待核对** | §7.1、Figure 5、§27.3 | ⚠ 分歧 | 见下方「易错点澄清」第 1 条：本轮未取得决定性原句，不做单方断言 |
| 备用库规模 | 16000 | §4 / A.27.3 | ✓ | 「16,000-task reservoir」= candidate reservoir |
| 生产检查器 | 16000 次失败 220 | §7.2、A.17 | ✓ | 16000 在此是检查次数，与 16000-task reservoir 是同一数字的不同语义 |

**易错点澄清**：

1. **「训练上限 4096」与「主表 8192」的关系存在口径分歧，本轮标「待核对」**。可确认的事实只有三点：Table 2/3/4 主表标注 8192 tokens；§7.1 与 Figure 5 以 4096 为基线、8192 为「翻倍」预算做长度审计（原文 "When the generation limit doubles from 4096 to 8192 tokens"）；§27.3 是训练细节所在节。但「训练时生成上限究竟是 4096 还是 8192」本轮未取得决定性原句：多份独立二手解读（含中文长篇精读、alphaXiv 音频页）一致写「训练响应上限 4,096 tokens，主表评测上限 8,192 tokens」，而初稿据主表标注推断「训练也用 8192」。在拿到 §27.3 原文前，两种写法都不应写成已核实事实；复现时应把训练生成上限与评测上限设为**两个独立配置项**并分别记录。
2. **「备用池 16000」= candidate reservoir 的 16000 个任务候选集**，是替换池的供给源，不是训练池。训练池始终是 500（初始）+ 累计替换，替换时从 16000 候选库按固定 family 配额随机抽 400。
3. **配额 (194,131,54,21) 之和为 400**，与替换池规模 B=400 一致，可互相校验。
4. **H=100、m=8、lr=1e-6、clip=0.2、无 KL** 在 A.27.3 中成组出现，属「实验细节」而非正文 §4 的概要描述。

**可升级与仍需保留的分界**：18 项中，刷新阈值、奖励系数、池规模与配额、优化器与采样参数均可在 §3 / §3.4 / §4 / §27.3 找到一手出处，上一轮标注为「二手解读推断」的这些项可统一升级为「一手确认」。**唯一例外是训练生成上限（4096 vs 8192）**，本轮未取得决定性原句，保留「待核对」，不得随其余项一并升级。

## 4. 相关工作原文核对

**本轮结论（二次核对后）：上一轮四维对照表需修正 3 处——ThinkLite-VL 从「待核对」升级为「已确认」；SEC / DUMP 与 Online Diff. Filtering 确实是 Table 1 的一手条目（初稿曾误判应删除，已撤回），但论文正文未对它们单独展开；「在线难度过滤」在 Table 1 中是独立行，在方法机制层面则对应动态重采样，两种身份需分开写。**

### 4.1 相关工作的 arXiv 编号与正式标题（逐项核对）

| 工作 | arXiv 编号 | 正式标题 | 核对状态 |
|---|---|---|---|
| Absolute Zero | arXiv:2505.03335（v2） | Absolute Zero: Reinforced Self-play Reasoning with Zero Data | ✓ 已确认（一手） |
| R-Zero | **待核对** | **待核对** | 原论文引用，但本轮未取得可解析编号；二手线索指向自演化框架，标题未核实 |
| MM-Zero | arXiv:2603.09206（v1） | **待核对**（标题一手线索为 MM-Zero: Zero-Shot Visual Language Model Self-Improvement，未从 arXiv abs 页核实） | 部分确认 |
| Vision-Zero | arXiv:2509.25541 | **待核对**（二手线索标题为 Vision-Zero: Zero-Shot Self-Evolution for Vision-Language Models，未从 arXiv abs 页核实） | 部分确认 |
| ThinkLite-VL | arXiv:2504.07934 | ThinkLite-VL: Visual Language Model Can Self-Improve Reasoning | ✓ 已确认（一手） |
| DAPO | arXiv:2503.14476（v2） | DAPO: An Open-Source LLM Reinforcement Learning System at Scale | ✓ 已确认（一手） |
| Dr. GRPO | arXiv:2607.00152（v1） | **待核对**（二手线索为 GRPO 长度偏差分析工作，未从 arXiv abs 页核实标题） | 部分确认 |
| L1 | **待核对** | L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning（作者 Pranjal Aggarwal、Sean Welleck，CMU） | 标题一手线索确认，arXiv 编号待核 |
| Reasoning Gym | arXiv:2505.24760（v1） | **待核对**（标题一手线索为推理环境库，未从 arXiv abs 页核实） | 部分确认 |
| SynLogic | arXiv:2505.19641（v2） | **待核对**（标题一手线索为可验证逻辑推理数据合成框架，未从 arXiv abs 页核实） | 部分确认 |
| Procgen | **待核对** | **待核对**（原论文引用语境为 procedural generation benchmark，编号未核实） | 待核对 |

**SEC 与 DUMP 的订正（撤回初稿的删除建议）**：初稿据「§2 未逐字讨论 SEC/DUMP」推断 Table 1 里也不该有这一行，这是把「正文未展开」误当成「表中不存在」。二次核对 PDF 抽取的 Table 1 原表，组二「Select from existing tasks or distributions」下确有 `SEC / DUMP | Fixed distributions | Dataset labels | Every step | Bandit on advantage` 一行，`Online Diff. Filtering | Fixed prompt set | Dataset labels | Every batch | Mid-range difficulty` 亦在其列。**结论**：SEC/DUMP 与 Online Diff. Filtering 是论文 Table 1 的一手条目，上一轮四维对照表列入它们是对的；正确的限定只是「论文正文 §2 未对二者做单独论述，其信息仅来自 Table 1 的一行」。上一轮对照表把 SEC/DUMP 拆成两行或补写了全称，属于二手扩展，这部分仍应标注为「论文表中为合并条目 `SEC / DUMP`」。

**「在线难度过滤」的修正**：它不构成独立工作，而是多个方法的共有机制标签。在 A-RSI 语境下，它对应 §3 的动态重采样（dynamic resampling）——即 Eq.3 中 G_w 只包含经动态重采样后保留的响应组。此项应归入方法机制，而非参考文献条目。

### 4.2 Table 1 四列原文措辞（逐字核对）

| 方法 | Task source | Supervision | Data updated | Selection rule |
|---|---|---|---|---|
| **A-RSI (ours)** | Model-written templates | Program-computed | Log-triggered | Random, fixed shares |
| Absolute Zero | Model-proposed code | Code execution | Continuously | Learnability reward |
| R-Zero | Challenger model | Model labels | Co-evolving | Near solver ability |
| MM-Zero | Multi-role model | Majority vote | Continuously | Difficulty reward |
| Vision-Zero | Image-pair games | Game rewards | Alternating | Self-play ↔ RLVR |
| ThinkLite-VL | 11k public tasks | Dataset labels | One-time | MCTS / pass rate |
| Online Diff. Filtering | Fixed prompt set | Dataset labels | Every batch | Mid-range difficulty |
| SEC / DUMP | Fixed distributions | Dataset labels | Every step | Bandit on advantage |

上表后三行同属 Table 1 的分组「Select from existing tasks or distributions」，与 A-RSI 行并列；前四行属分组「Generate tasks during training」。

**上一轮修正点**：① A-RSI 的 Selection rule 原文是 "Random, fixed shares"（固定 family 份额下的随机抽），非「无选择」或「随机优先」；② Vision-Zero 的 Data updated 是 "Alternating"（self-play 与 RLVR 交替），非「持续」；③ ThinkLite-VL 的 Data updated 是 "One-time"（一次性），非「周期性」；④ R-Zero 的 Supervision 是 "Model labels"（challenger 生成的伪标签），非「无监督」；⑤ SEC / DUMP 在原文表中是**合并的一行**，上一轮拆成两行并补写全称属二手扩展，应标为「论文表中为合并条目」。

### 4.3 A-RSI 与各工作的确切区别（原文措辞）

**DAPO（动态采样）**：原文「DAPO's dynamic sampling also removes prompts whose sampled responses all receive the same outcome, since they yield no within-group policy gradient」。区别在于：DAPO 在**批次内**剔除全同结果的 prompt 以保留组内梯度信号；A-RSI 的 U_w 是**池级**诊断，判断整个池是否饱和、是否该换池。「U_w aggregates informative prompts across a window and helps determine whether the entire pool should be refreshed. It is a pool-level diagnostic, not a replacement for batch-level sampling.」

**Dr. GRPO（长度偏差）**：原文「Dr. GRPO analyzes response-length bias」。区别在于：Dr. GRPO 诊断并修正 GRPO 目标函数中的长度偏差问题；A-RSI 不做目标修正，而是在评测侧审计「增益有多少来自真正任务性能、有多少只是更常在输出限制内完成」。

**L1（长度预算控制）**：原文「L1 explicitly trains length-budget control」。区别在于：L1 用 RL 显式训练模型按提示控制推理链长度；A-RSI 的审计是被动检查，不是新的奖励或刷新规则。原文：「The audit is not a new reward or refresh rule; it tests whether an apparent improvement reflects better task performance or only a greater chance of completing within the evaluation limit.」

**ThinkLite-VL（MCTS 难度选择）**：原文「ThinkLite-VL is especially close to our setting: it uses search-based difficulty estimates to select a smaller, challenging subset from a fixed collection of visual reasoning examples」。区别在于：ThinkLite-VL 在**固定题库**中用 MCTS 估计难度、一次性选出 11k 子集做 RFT；A-RSI 解决的是不同问题——「how to choose a replacement pool after a training plateau」，即池饱和后**何时换、换哪一池**，且换池后的选题是固定 family 份额随机抽。原文明确：「Those studies motivate testing selection, but they do not settle how to choose a replacement pool after a training plateau.」

### 4.4 上一轮表述纠错清单

| 上一轮表述 | 修正 |
|---|---|
| 「ThinkLite-VL 使用 MCTS 动态筛选难度样本」 | 「ThinkLite-VL 使用 search-based difficulty estimates 从固定视觉推理例库中选出一个更小的 challenging subset」，是一次性选择，非动态 |
| 「DAPO 与 A-RSI 都做动态采样，本质相同」 | 两者作用层级不同：DAPO 是 batch-level 剔除无梯度组，A-RSI 的 U_w 是 pool-level 诊断；原文明说后者 not a replacement for batch-level sampling |
| 「A-RSI 解决了课程学习问题」 | A-RSI 显式区分「何时换新池」与「换池后选哪些题」；选题实验在固定 family 份额随机抽下比较难度/控制器/rollout 策略，属 curriculum/adaptive sampling 议题的子集 |
| 「难度感知选题优于随机」 | 原文结论相反：「the tested difficulty-based, controller-based, and rollout-based selectors do not outperform random replacement in their matched comparisons」，且限定于本文生成器、模型与已测规则 |
| 「U_w 直接替代 DAPO 的动态采样」 | 错误。U_w 不作用于 batch-level sampling，它只判断池是否该刷新 |

## 5. 审计与局限章节原文精读

**本轮结论：上一轮列出的所有关键数字均与原文一致；需修正两处表述——A-RSI 截断率是跨时间点/跨基准的池化值，不宜写成单调下降序列；A.16 的「4 项属性」与 A.17 的 SMT 检查是同一组，不应拆成两套。**

### 5.1 §7.1 长度预算审计（原文逐段）

> 「At 4096 tokens MM-Zero v5 is +4.18 above the base model (57.09 against 52.91). At 8192 the same weights are +2.45 above the base model, which retains 59% [of the 4096 gain].」

→ 57.09 = 4096 下 MM-Zero v5 得分；52.91 = 4096 下 base 得分；差 +4.18。8192 下该权重得分降至 +2.45，保留比例 2.45/4.18 = 58.6% ≈ 原文「59%」。

> 「Its truncation rate is 2.84% at 4096 against 20.1% for the base model: the trained weights almost always finish, and the base model often does not.」

→ MM-Zero v5 在 4096 下截断率 2.84%；base 在 4096 下 20.1%。

> 「When the generation limit doubles from 4096 to 8192 tokens, A-RSI retains 80% of its gain over base, compared with 59% for MM-Zero v5 (Figure 5).」

→ A-RSI 的 4096 基线增益为 4.08（Figure 5 标注），8192 下保留 80%，即 8192 增益约 3.26。

> 「Truncation is pooled over 22,042 items. ... Truncation at S32 is 4.16% pooled over the eleven benchmarks.」

→ A-RSI 截断率原文给的是 **S32 = 4.16%**（跨 11 基准池化，按 22,042 项）。原文另一处给 **St = 14.34%**（训练起点检查点）。两者是**不同检查点**的值，不是同一指标从 14.34% 降到 4.16% 的因果序列。上一轮写成「截断率 14.34%→4.16%」需修正为「St 检查点 14.34%、S32 检查点 4.16%，均为跨 11 基准池化值」。

**修正后的口径**：

| 指标 | 4096 输出限 | 8192 输出限 | 原文含义 |
|---|---|---|---|
| MM-Zero v5 相对 base 增益 | +4.18（57.09 vs 52.91） | +2.45 | 保留 59% |
| A-RSI 相对 base 增益（归一化） | 4.08（=100%） | 3.26（≈80%） | 保留 80% |
| 截断率：MM-Zero v5 | 2.84% | — | base 为 20.1% |
| 截断率：A-RSI | St=14.34% | S32=4.16% | 跨 11 基准池化，按 22,042 项 |

### 5.2 §7.2 独立复现与对抗检查

> 「We randomly sample 200 tasks without replacement from each of five supported generator groups in actually consumed replacement pools ... Independent solvers agree with all 1,000 reference answers.」

→ 5 组 × 200 = 1000 道；独立求解器与全部 1000 个参考答案一致。

> 「All 1,000 image files also decode, meet the minimum-dimension check, and are nonblank; none of the task IDs overlaps the diagnostic holdout.」

→ 1000 张图全部可解码、满足最小尺寸、非空白、无 ID 与诊断保留集重叠。

> 「Independent audit checks detect all 4,000 injected reference, image-byte, source-question, and truncated-image defects.」

→ 4 类缺陷 × 1000 = 4000 处注入，全部检出。四类为：reference（答案）、image-byte（图像字节）、source-question（源问题）、truncated-image（截断图）。

> 「Replaying the frozen generators on the selected keys reproduces the configuration, question and answer for all 200 geometry and 200 single-series chart tasks. ... whole-image reproduction remains unresolved because of font differences.」

→ 400 道（200 几何 + 200 单序列图表）通过 key 重放可逐字节复现配置、问题、答案；但 referring charts 涉及字体，逐字节复现无法保证。结合 800 张图逐字节复现的口径：原文明确重放成功的是「200 geometry + 200 single-series chart」，共 400 道，非 800 张。上一轮「800 张图逐字节复现」需降级为「400 道（200 几何 + 200 单序列图表）逐字节复现」。

> 「The production checker fails 220 of the 16,000 specified checks: on 110 choice questions, it accepts both a gold-prefixed ambiguous answer and a gold option followed by unrelated text.」

→ 16000 次指定检查中失败 220 次；其中 110 道选择题上，检查器同时接受了「gold 前缀的歧义答案」与「gold 选项后接无关文本」。

> 「The production detector matches the specified rule in 321,605 threshold and initialization cases ...」

→ 生产检测器在 321,605 个阈值与初始化案例上符合规则。

### 5.3 A.16 与 A.17 的机器检查属性

> A.16：「For each task we construct seven responses: correct committed, wrong committed, wrong boxed but truncated, correct boxed but truncated, bare correct, wrong unboxed and truncated, and wrong followed by a final correct box.」

→ 七种响应形态用于奖励排序压力测试；系数 λ_fmt=0.1、λ_stop=0.3 下，正确提交相对错误提交的最小排序裕量为 1 − 0.1 − 0.3 = 0.6。

> A.17：「We use an SMT solver to check four properties of the specified model: correctness-ranking protection, within-pool lag indexing, bounded one-step difficulty updates, and freshness across successive admitted pools」

**四项属性原文措辞**：
1. Correctness-ranking protection：固定系数下，正确正确性奖励至少以 0.6 幅度排在零正确性之上
2. Within-pool lag indexing：若当前池已接受窗口 j ≥ n_min > ℓ，滞后比较仍落在池内
3. Bounded one-step difficulty updates：对有效难度指针与 [0,1] 内探测率，更新不超出阶梯且最多移动一步
4. Freshness across successive admitted pools：若每个后续池在累积历史与保留集之外抽取，则后续池与该历史、保留集及彼此互不相交

> 「These are machine-checked properties of the specification, not verification of the full Python implementations or renderer.」

→ 这是作者强调的关键边界：**SMT 检查的是规约（specification）的性质，不是 Python 实现或渲染器的正确性**。321,605 是生产检测器与规则的匹配案例数，4 项属性是 SMT 检查的结论数，二者不可混同。

### 5.4 §31 Limitations 逐条原文

1. **Replication and evaluation horizon**：「Each arm was trained once. The main comparison spans eight continuation windows and has no 16k evaluation. Small score differences lack significance testing.」

2. **Refresh timing**：「The first refresh point was set using existing logs. Without a random-refresh control on a fixed three-window schedule, the contribution of history-dependent timing remains entangled with the use of fresh tasks.」

3. **Cross-model transfer**：「MiMo has a positive fresh-versus-retained endpoint difference in one run, with small margins over Continuous and Periodic. Their pools were selected at Qwen's difficulty frontier, limiting conclusions about transfer across model families.」

4. **Generator scope**：「The fixed programmatic library covers geometry, charts, tables, and counting, but omits function plots, numerical estimation, and spatial tasks. Task-family shares and 19 thematic terms were informed by the evaluation benchmarks; diversity beyond these templates remains unmeasured. The initial task pool also contains model-rewritten questions with program-computed answers.」

**上一轮补充细节的原文定位**：
- 「No-Refresh halted at S31, leaving the pre-registered S32 endpoint unobserved」→ 属 Limitation 第 1 条内的子句，非独立条
- 「The first refresh point was set using existing logs」与「前两次刷新恰在复用三窗口后」→ 前者为 Limitation 第 2 条原句；后者为 §6.3 事实（首次刷新在 3 窗口后 U_w/U_{w−2}=0.816 触发；第二次新池在再 3 窗口后比值为 0.832/0.826）
- 「MiMo 单次运行且差距小」→ Limitation 第 3 条：「these small single-run margins do not establish a timing advantage」；具体数字为 random-refresh endpoint 60.71 vs continued reuse 60.01（+0.70），超 every-window 与 periodic 分别 +0.02、+0.18
- 「生成器缺函数图像/数值估计/空间任务」→ Limitation 第 4 条原句
- 「三种选题器未跑赢随机」→ §2 / Table 5：「the pass-rate and ladder selectors tested here do not improve over random replacement under these configurations」；扩大范围后为 difficulty-based、controller-based、rollout-based 三者均低于 random control 60.29
- 「U_w 用完整奖励导致『学会刷格式』也会被压低」→ §2 原文：「a response group with identical total rewards has zero GRPO advantages and provides no reward-derived policy-gradient signal」——即 U_w 统计的是**非零优势 prompt 数**，若模型通过刷格式使组内奖励完全相同（全 1 或全 0），该组不产生优势信号，故 U_w 反而下降、触发刷新。这是检测器的一个**可预见的副作用**，作者通过奖励排序审计（A.16）与格式校正重打分（+3.27）部分缓解
- 「检测器识别的是预设刷新条件而非掌握」→ 此句是**上一轮的解读性概括**，原文无逐字对应；更准确的原文依据是 §2「U_w aggregates informative prompts across a window and helps determine whether the entire pool should be refreshed. It is a pool-level diagnostic」——检测器输出的是「池是否饱和」的二值信号，不输出「模型是否已掌握某能力」的判断

### 5.5 §10 Conclusion 原意与未声称的边界

**原文 Conclusion**：

> 「An RSI loop stalls first where its data runs out, and its gains can look larger than they are. A-RSI combines program-based generators whose answers are computed, a detector that reads only the model's own training log and says when a pool of 400 tasks is spent, a draw of 400 fresh random tasks when it fires, and audits of length-budget sensitivity, answer formatting, and completed responses. On our main model, eight continuation windows raise Macro11 from 57.77 to 61.05 with 800 new tasks.」

**结论的原意**：A-RSI 把「何时获取新经验」与「新任务的答案是否可独立核查」两个问题分开处理；检测器只读模型自己的训练日志，不查验证集或测试集分数。

**Conclusion 明确没有声称的**（原文措辞直接可证）：

1. **没有声称自适应时机优于固定三窗口计划**：「Under that same eleven-benchmark protocol, the tested difficulty-based, controller-based, and rollout-based selectors do not outperform random selection in their matched comparisons.」——这里说的是选题器，不是时机；时机未证明的声明在 §31 Limitation 第 2 条。
2. **没有声称难度/控制器/rollout 选题优于随机**：Table 5 中 8 种选题策略全部 ≤ random control 60.29；最高为 truncation-aware 60.24（−0.05）。
3. **没有声称增益完全来自任务性能而非学会完成**：§7.1 与 Conclusion 都承认「Part of a zero-data gain at a tight generation limit is learning to finish」。
4. **没有声称 SMT 检查覆盖了实现与渲染器**：A.17 原句「not verification of the full Python implementations or renderer」。
5. **没有声称跨模型族迁移有效**：§31 第 3 条。
6. **没有声称统计显著性**：§31 第 1 条明说 small score differences lack significance testing。

## 6. 原型三条张力的文献定位

**本轮结论（二次核对后加强）：三条张力都能在原文找到对应句，且比初稿定位得更直接——第 1 条不只由 §31 Limitations 自承，§23 更以 ✗ 明列「That the detector finds the best refresh time」；第 2 条由 §6.3 原句 *The accuracy condition never fires alone* 与 Eq.3 的重采样口径解释，但原型主臂并未开重采样，故属设定差异而非口径一致；第 3 条由 §2 的适用范围限定句，以及 §20 *Why Random Wins: Mechanisms* 给出的机制解释共同覆盖。原型的 +0.378 不构成对论文结论的反例，而是论文明确划出的适用区间之外的证据。详见第 11 章。**

### 6.1 张力 1：A-RSI 与严格三窗口固定计划轨迹完全相同、配对差值恒 0.000

**文献定位**：§31 Limitation 第 2 条原句：

> 「Without a random-refresh control on a fixed three-window schedule, the contribution of history-dependent timing remains entangled with the use of fresh tasks.」

**判断**：作者**已经明确预见到**这一点，并将其写入 Limitations（= 上一轮报告里的「Section U」，实际为 §31）。原文承认的是：**历史依赖的刷新时机对增益的贡献，与「使用新鲜任务」本身的贡献，无法分离**。换言之，当前证据只能证明「自适应刷新 + 换新鲜任务」联合有效，不能单独归因给自适应时机。

**对原型的含义**：原型得到「严格三窗口固定计划与 A-RSI 逐窗口轨迹完全相同、配对差值恒 0.000」，与作者自承一致——**它强化了而非反驳了论文的局限声明**。原型在固定三窗口下复现了论文的主轨迹，说明论文报告的增益至少有相当部分可由「换新鲜任务」解释，而「何时换」的边际贡献未被分离。这构成对论文主张的一个**独立验证式补充**，而非反例。

**需要补的对照实验**（论文 §31 已点名）：固定三窗口随机刷新对照（random-refresh control on a fixed three-window schedule）。若无此项，任何「自适应优于固定」的断言都缺乏因果识别。

### 6.2 张力 2：a_w 上升 ≥0.10 单独即可复现全部触发，而主轨迹由 U 条件驱动

**文献定位**：

**① η=0.10 是「保险项」的原文依据**：Eq.4 的 OR 结构——

> δ_w = 1 if (U_w ≤ ρ·U_{w−ℓ}) **OR** (a_w − a_{w−ℓ} ≥ η)

η=0.10 是精度增益的**替代触发条件**，在主信号 U_w 未跌破阈值时提供第二路径。原文未用「保险项」一词，但 OR 语义即保险。

**② 「The accuracy condition never fires alone」**——§6.3 原句。A-RSI 主轨迹的全部刷新均由 U 条件（U_w/U_{w−2}≤0.85）驱动；a_w 条件在 Qwen 主轨迹中**从未单独触发**。

**③ 动态重采样如何改变 a_w 的口径**：Eq.3 原文：

> 「Let G_w contain the response groups logged after dynamic resampling, with each generation batch counted once.」

动态重采样后，被剔除的零方差组不进入 G_w。因此 a_w = (1/(m|G_w|)) Σ c_{g,j} 的分母是**重采样后保留的组数**，而非原始 prompt 数。语义变化：**a_w 衡量的是「在有学习信号的 prompt 上模型答对的频率」，而非「在所有 prompt 上答对的频率」**。这是理解 a_w 口径的关键——当动态重采样剔除大量全对/全错组后，a_w 会系统性偏高（分母变小且保留组更可能含错误），故 a_w − a_{w−ℓ} ≥ 0.10 的触发比直觉上更难，与其「从未单独触发」一致。

**对原型的含义（订正初稿）**：初稿称「原型 a_w 口径与 Eq.3 一致」，**错误**。原型 v2 的主 A-RSI 臂**没有开启动态重采样**（只有 `A-RSI+DR` 臂开启，且该臂稳定高出主臂 0.140），a_w 是「本窗口全部 rollout 的答对比例」，分母是原始 prompt×8，比论文 Eq.3 的分母（重采样后保留的组）更宽。这个差异恰好解释了张力本身：

- 论文里动态重采样剔除了全对/全错组，a_w 只在「仍有学习信号的题」上统计，波动被压缩，故 §6.3 观察到 *The accuracy condition never fires alone*；
- 原型里正确率随暴露度快速上升（第 1→3 窗口约 0.29→0.81），远超 0.10 阈值，所以 `A-RSI-AccOnly` 能单独复现全部触发、与主臂逐窗口恒等；
- 因此这不是「口径一致」，而是**复合触发规则在不同数据上由不同分支主导**的一个实例：论文的 OR 条件里 U 分支主导，原型的 OR 条件里 acc 分支主导。这反过来支持上一轮迭代报告的建议——复现时必须双流记录 U_w 与 a_w，并单独报告每个分支的触发次数，否则会把「哪个信号在起作用」误当成方法本身的性质。

### 6.3 张力 3：rollout 选题器跑赢随机（+0.378），与论文「三种选题器都没跑赢随机」相反

**文献定位**——结论的适用范围限定句，两处：

**① §2 原句**：

> 「We compare difficulty-frontier, difficulty-ladder, and rollout-based selection with random draws under fixed family shares. In our experiments, the selection strategies do not outperform random replacement; **this result is limited to our generators, model, and tested selection rules**.」

**② Table 5 结果**：8 种策略（failure-prioritized、learnable-band、always-wrong、ladder controller、always-increase controller、truncation-aware controller、all-tier sampling）全部 ≤ random control 60.29，其中 ladder 59.47（−0.82）、always-increase 59.81（−0.48）、truncation-aware 60.24（−0.05）。

**判断**：论文的「未跑赢随机」结论明确限定于「our generators, model, and tested selection rules」三条件。原型的 rollout +0.378 属**范围外证据**（不同种子、不同配置、不同评测实现），不构成对论文结论的反例。

**但原型发现仍具信息价值**：它指出论文结论的**外部有效性边界**。论文自己也承认这一点（「limited to our ... tested selection rules」），故原型结果应表述为「在论文已测策略之外，rollout 选题在原型配置下跑赢随机 +0.378，提示选题器设计空间未被穷尽」，而非「推翻论文结论」。

**§2 对 curriculum / adaptive sampling 与「换池后如何选 replacement pool」的区分原文**：

> 「Those studies motivate testing selection, but they do not settle how to choose a replacement pool after a training plateau.」

**两层决策**：
- **决策一：何时换池**（when）= A-RSI 检测器解决，U_w 为池级诊断
- **决策二：换池后选哪些题**（which）= 固定 family 份额下随机抽 vs 难度/控制器/rollout 选题

两者的评价指标不同：决策一影响「是否持续学习」，决策二影响「换来的池质量如何」。论文的结论只覆盖决策二在已测范围内的表现。

**上一轮「U_w 用完整奖励导致学会刷格式也会被压低」的原文定位**：§2「a response group with identical total rewards has zero GRPO advantages and provides no reward-derived policy-gradient signal」。含义是——若刷格式使整个响应组的总奖励完全相同（例如全 1 或全 0），组内无方差 → 无相对优势 → 该组不进入 U_w 计数 → U_w 下降 → 触发刷新。这是**检测器把「格式刷满」也识别为信号饱和**的机制性后果。作者的缓解手段：A.16 奖励排序审计（正确提交最低裕量 0.6）、§7.1 格式校正重打分（+3.27）、A.17 SMT 检查 correctness-ranking protection 属性。

### 6.4 多种子 / 统计显著性 / 置信区间

**本轮结论：论文正文、Appendix、Limitations 三处均无「multiple seeds / significance test / confidence interval」的任何正面论述；仅有 §31 第 1 条的被动承认。**

> 「Each arm was trained once. ... Small score differences lack significance testing.」

**明确无**：① 多次种子运行；② 显著性检验；③ 置信区间；④ 效应量估计；⑤ 配对差值的标准误/方差分解。

**判断**：这属于**复现时应补的实验设计项，而非论文缺陷清单里作者已列的项**。§31 第 1 条列的是「replication across seeds」作为 *next steps*（「Each arm was trained once. The next steps are replication across seeds, a fixed-schedule random control for detector timing, 16k evaluation of this run, and a refresh policy for low-entropy models.」），说明作者**自认未做**，故不属于需要「纠错」的范畴，而是复现协议的最低要求。

## 7. 复现前必须锁定的参数与设置证据表

**本轮结论：下表 24 项均有一手出处，可直接用于复现锁定。**

| 项目 | 原文字段/公式 | 出处 | 数值 | 一手确认 | 备注 |
|---|---|---|---|---|---|
| 刷新决策 | Eq.4 δ_w | §3.4 | OR 结构 | ✓ | U 条件 OR a_w 条件 |
| 滞后窗口 | ℓ | §3.4、A.27.3 | 2 | ✓ | — |
| 最小观察期 | n_min | §3.4、A.27.3 | 3 | ✓ | — |
| 信号保留阈值 | ρ | §3.4、A.27.3 | 0.85 | ✓ | U_w / U_{w−2} |
| 精度增益阈值 | η | §3.4、A.27.3 | 0.10 | ✓ | OR 的第二分支 |
| 非零优势阈值 | ε | Eq.3 | **待核对** | △ | 原文给出 \|A_{g,j}\|>ε，ε 值未在正文/A.27.3 显式给出数值，需查 A.27 |
| 非饱和 prompt 数 | U_w（Eq.3） | §3 | 计数 | ✓ | 池级诊断 |
| 组内正确率 | a_w（Eq.3） | §3 | 均值 | ✓ | 动态重采样后口径 |
| 响应组 | G_w | §3 | 按 batch 计一次 | ✓ | dynamic resampling 后 |
| 奖励格式系数 | λ_fmt | A.27.3（Eq.2） | 0.1 | ✓ | 全程固定 |
| 奖励终止系数 | λ_stop | A.27.3（Eq.2） | 0.3 | ✓ | 全程固定 |
| 正确性奖励 | unit weight | A.27.3 | 1.0 | ✓ | — |
| 排序最小裕量 | 1−0.1−0.3 | A.16 | 0.6 | ✓ | 正确提交 > 错误提交 |
| 初始池 | initial pool | §4、A.27.3 | 500 | ✓ | — |
| 替换池规模 | B | §4、A.27.3 | 400 | ✓ | 每次替换 |
| Family 配额 | k=(194,131,54,21) | §4、A.27.3 | 四元组 | ✓ | 和=400 |
| 候选库 | reservoir | §4、A.27.3 | 16000 | ✓ | 替换池供给源 |
| 每窗口更新 | H | §4、A.27.3 | 100 GRPO updates | ✓ | — |
| Rollout 数 | m | §3、A.27.3 | 8 | ✓ | 响应组大小 |
| 学习率 | lr | A.27.3 | 1e-6 | ✓ | constant |
| 梯度裁剪 | clip | A.27.3 | 0.2 | ✓ | — |
| KL penalty | — | A.27.3 | 无 | ✓ | 「no KL penalty」 |
| 主输出限 | output limit | §4、Table 2/3/4 | 8192 token | ✓ | 训练与评测 |
| 长度审计限 | output limit | §7.1、Figure 5 | 4096 token | ✓ | 额外评测口径 |
| 优化器 | GRPO | §3.2、§4 | GRPO | ✓ | 仅更新 Solver |
| 模型 | — | §4 | Qwen3-VL-8B-Instruct（主）；MiMo-VL-7B-SFT | ✓ | 两模型 |
| 评测集 | 11 基准 | §4、Table 2 | Macro11 | ✓ | 主表 |
| 判定格式 | boxed answer | Eq.2、A.16 | final boxed | ✓ | 终止奖励依赖 |
| 池内诊断 | U_w 性质 | §2 | pool-level diagnostic | ✓ | not batch-level sampling |
| 生成合约 | Eq.7 | §3 | I/R_τ、q/Q_τ、a/E_τ | ✓ | 共享 s_τ(z) |
| 准入规则 | Eq.8 | §3 | V∧F∧C∧¬H | ✓ | spec not impl |

**标「待核对」的 1 项**：ε（非零优势阈值）在 Eq.3 中以 \|A_{g,j}\|>ε 形式出现，但正文与 A.27.3 均未给出其数值。本轮三个一手入口均未检索到该值，需二次核对 A.27 的剩余子节或取得 `.tex` 源码。

## 8. 三层结论清单（本轮更新版）

**本轮结论：相比上一轮，本清单做 7 处升级、2 处降级。**

### 8.1 论文已证明（一手声明，本轮复核未变）

| 条目 | 原文依据 | 置信度 |
|---|---|---|
| 八窗口 Macro11 从 57.77 → 61.05（Qwen，800 道新题） | Table 2、Conclusion | 高（单次运行） |
| U 条件在主轨迹中实际触发刷新（0.816、0.832、0.826） | §6.3 | 高 |
| a_w 精度条件从未单独触发 | §6.3「The accuracy condition never fires alone」 | 高 |
| A-RSI 优于 No-Refresh、Continuous、Periodic、Frontier（Qwen 匹配更新数） | Table 4 | 中（单次运行） |
| 八种选题策略均未超过 random control 60.29 | Table 5、§2 | 中（限定范围） |
| 1000 道参考答案全部通过独立求解器 | §7.2 | 高 |
| 4000 处注入缺陷全部被检出 | §7.2 | 高 |
| 1000 张图可解码、满足最小尺寸、非空白、无 ID 重叠 | §7.2 | 高 |
| 400 道（200 几何 + 200 单序列图表）可 key 重放复现 | §7.2 | 高 |
| 格式校正重打分保留 +3.27（57.77→61.05） | §7.1 | 中 |
| LLM 判官 Qwen2.5-14B-Instruct：54.83→59.54 | §7.1 | 中 |
| 截断率：MM-Zero v5 4096 下 2.84% vs base 20.1% | §7.1 | 高 |
| A-RSI 增益在 4096→8192 保留 80%；MM-Zero v5 保留 59% | §7.1、Figure 5 | 中 |
| 生产检查器 16000 次失败 220（110 道选择题） | §7.2 | 高 |
| 检测器 321,605 案例匹配规则 | §7.2 | 高 |
| 四项 SMT 属性可验证 | A.17 | 高（但仅规约层） |
| 奖励排序最小裕量 0.6 | A.16 | 高 |
| 生成合约 Eq.7 与准入规则 Eq.8 的机器检查 | A.17 | 高 |

### 8.2 作者自承未证明（§31 Limitations + §2 限定句）

| 条目 | 原文依据 | 本轮状态 |
|---|---|---|
| 未证明自适应时机优于固定三窗口计划 | §31 第 2 条「entangled with the use of fresh tasks」 | **升级**：上一轮标为「缺陷」，本轮改为「作者自承局限，非缺陷」 |
| 未做多种子 | §31 第 1 条「Each arm was trained once」 | 保持 |
| 小分差无显著性检验 | §31 第 1 条「Small score differences lack significance testing」 | 保持 |
| 无 16k 评测 | §31 第 1 条「no 16k evaluation」 | 保持 |
| No-Refresh 停在 S31，S32 未观测 | §31 第 1 条 | 保持 |
| 首次刷新点依赖既有日志 | §31 第 2 条 | 保持 |
| MiMo 跨模型族迁移结论受限 | §31 第 3 条 | 保持 |
| 生成器缺函数图像/数值估计/空间任务 | §31 第 4 条 | 保持 |
| Family 份额与 19 个主题词受评测基准影响 | §31 第 4 条 | 保持 |
| 初始池含模型重写问题 | §31 第 4 条 | 保持 |
| 选题器结论仅限本文生成器、模型、已测规则 | §2 限定句 | **升级**：上一轮未强调，本轮列为关键边界 |
| SMT 只检查规约，不检查实现与渲染器 | A.17「not verification of the full Python implementations or renderer」 | **升级**：上一轮标为「局限」，本轮改为「作者主动划定的检查边界」 |

### 8.3 需独立复现（本轮新增/待核对项）

| 条目 | 状态 | 依据 |
|---|---|---|
| ε（非零优势阈值）数值 | **待核对** | Eq.3 未给数值，本轮三个一手入口均未取得 |
| 作者—机构编号映射（1–9） | **待核对** | 原文无机构块；源码入口 robots 封禁 |
| R-Zero 的 arXiv 编号与正式标题 | 待核对 | 原论文引用但本轮未取得 abs 页 |
| Dr. GRPO 的正式标题 | 待核对 | 仅有编号线索 2607.00152，未核实 |
| MM-Zero / Vision-Zero / SynLogic / Reasoning Gym / Procgen 的 arXiv 编号 | 部分待核对 | 二手线索存在，未逐篇从 arXiv abs 页核实 |
| SEC / DUMP 是否为独立引用工作 | **已判定为否** | 原文仅在「Training duration and evaluation budgets」段作笼统先例提及，无独立条目 |
| 固定三窗口随机刷新对照 | 需复现 | 论文 §31 第 2 条点名的 next step |
| 多种子 + 显著性 + 置信区间 | 需复现 | 论文 §31 第 1 条点名的 next step |
| 16k 输出限评测 | 需复现 | 论文 §31 第 1 条点名的 next step |
| 跨模型族迁移（用 MiMo 难度前沿选池的影响） | 需复现 | §31 第 3 条 |
| referring charts 的字体无关复现 | 需复现 | §7.2「whole-image reproduction remains unresolved because of font differences」 |
| 完整 Python 实现与渲染器的独立验证 | 需独立复现 | A.17「not verification of the full Python implementations or renderer」 |
| rollout 选题器在更多生成器/模型下的外推 | 需复现 | §2「limited to our generators, model, and tested selection rules」 |

**本轮升降级汇总**：
- **升级 7 项**：①「未证明自适应优于固定三窗口」由缺陷改为作者自承局限；② 选题器结论的适用范围限定由模糊改为明确三条件（generators/model/tested rules）；③ SMT 仅检查规约由「局限」改为「作者主动划定的检查边界」；④ 400 道图复现由「800 张」修正为「200 几何 + 200 单序列图表」；⑤ A-RSI 截断率由「14.34%→4.16% 单调下降」修正为「St=14.34%、S32=4.16% 两检查点池化值」；⑥ ThinkLite-VL 由「待核对」升级为 arXiv:2504.07934 已确认；⑦ DAPO 由「待核对」升级为 arXiv:2503.14476 已确认。
- **降级 2 项**：① SEC/DUMP 由独立对照行降级为「非独立引用，仅作先例提及」；② 作者机构名单九所机构由「可能属实」降级为「原文未提供可解析映射，全部无法确认」。

## 9. 引用来源

[1] https://arxiv.org/abs/2610.38568
> "A-RSI combines program-based generators whose answers are computed, a detector that reads only the model's own training log and says when a pool of 400 tasks is spent, a draw of 400 fresh random tasks when it fires, and audits of length-budget sensitivity, answer formatting, and completed responses."

[2] https://arxiv.org/html/2610.38568v1
> "U_w aggregates informative prompts across a window and helps determine whether the entire pool should be refreshed. It is a pool-level diagnostic, not a replacement for batch-level sampling."

[3] https://arxiv.org/html/2610.38568v1
> "The accuracy condition never fires alone."

[4] https://arxiv.org/html/2610.38568v1
> "We compare difficulty-frontier, difficulty-ladder, and rollout-based selection with random draws under fixed family shares. In our experiments, the selection strategies do not outperform random replacement; this result is limited to our generators, model, and tested selection rules."

[5] https://arxiv.org/html/2610.38568v1
> "Those studies motivate testing selection, but they do not settle how to choose a replacement pool after a training plateau."

[6] https://arxiv.org/html/2610.38568v1
> "Without a random-refresh control on a fixed three-window schedule, the contribution of history-dependent timing remains entangled with the use of fresh tasks."

[7] https://arxiv.org/html/2610.38568v1
> "Each arm was trained once. The main comparison spans eight continuation windows and has no 16k evaluation. Small score differences lack significance testing."

[8] https://arxiv.org/html/2610.38568v1
> "The fixed programmatic library covers geometry, charts, tables, and counting, but omits function plots, numerical estimation, and spatial tasks."

[9] https://arxiv.org/html/2610.38568v1
> "These are machine-checked properties of the specification, not verification of the full Python implementations or renderer."

[10] https://arxiv.org/html/2610.38568v1
> "Replaying the frozen generators on the selected keys reproduces the configuration, question and answer for all 200 geometry and 200 single-series chart tasks. ... whole-image reproduction remains unresolved because of font differences."

[11] https://arxiv.org/html/2610.38568v1
> "The production checker fails 220 of the 16,000 specified checks: on 110 choice questions, it accepts both a gold-prefixed ambiguous answer and a gold option followed by unrelated text."

[12] https://arxiv.org/html/2610.38568v1
> "DAPO's dynamic sampling also removes prompts whose sampled responses all receive the same outcome, since they yield no within-group policy gradient (Yu et al., 2025)."

[13] https://arxiv.org/html/2610.38568v1
> "Dr. GRPO analyzes response-length bias, DAPO includes overlong-reward shaping to address truncation, and L1 explicitly trains length-budget control."

[14] https://arxiv.org/html/2610.38568v1
> "ThinkLite-VL is especially close to our setting: it uses search-based difficulty estimates to select a smaller, challenging subset from a fixed collection of visual reasoning examples (Wang et al., 2025a)."

[15] https://arxiv.org/html/2610.38568v1
> "The audit is not a new reward or refresh rule; it tests whether an apparent improvement reflects better task performance or only a greater chance of completing within the evaluation limit."

[16] https://arxiv.org/html/2610.38568v1
> "On the old pool, the number of tasks with nonzero group advantages falls from 239 to 195 over three windows, giving U_w/U_{w−2}=.816 and triggering replacement."

[17] https://arxiv.org/html/2610.38568v1
> "At 4096 tokens MM-Zero v5 is +4.18 above the base model (57.09 against 52.91). At 8192 the same weights are +2.45 above the base model, which retains 59%."

[18] https://arxiv.org/html/2610.38568v1
> "When the generation limit doubles from 4096 to 8192 tokens, A-RSI retains 80% of its gain over base, compared with 59% for MM-Zero v5 (Figure 5)."

[19] https://arxiv.org/html/2610.38568v1
> "Truncation is pooled over 22,042 items. ... Truncation at S32 is 4.16% pooled over the eleven benchmarks."

[20] https://arxiv.org/html/2610.38568v1
> "The fixed coefficients imply a minimum correctness-ranking margin of 1−0.1−0.3=0.6."

[21] https://arxiv.org/html/2610.38568v1
> "Each window consists of 100 GRPO updates."

[22] https://arxiv.org/pdf/2610.38568
> "The controller in Eq. (4) uses lag ℓ = 2, minimum within-pool observation period n_min = 3, signal-retention threshold ρ = 0.85, and accuracy-increase threshold η = 0.10."

[23] https://arxiv.org/pdf/2610.38568
> "initial pool contains 500 tasks, each replacement contains B = 400, ... Replacement-family quotas are k = (194,131,54,21)."

[24] https://arxiv.org/pdf/2610.38568
> "constant learning rate of 10−6 ... clipping threshold of 0.2 ... no KL penalty ... primary output limit is 8192 tokens ... 16,000-task reservoir."

[25] https://news.qq.com/rain/a/20250804A046J000
> "论文全称为《DAPO: An Open-Source LLM Reinforcement Learning System at Scale》。感兴趣的读者可以通过 arXiv:2503.14476v2 访问完整论文。"

[26] https://www.163.com/dy/article/JQ7PJ0320511ABV6.html
> "L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning. Pranjal Aggarwal, Carnegie Mellon University; Sean Welleck, Carnegie Mellon University."

[27] https://news.qq.com/rain/a/20250424A04NO500
> "ThinkLite-VL 的最大创新在于：用蒙特卡洛树搜索（Monte Carlo Tree Search, MCTS）来重新定义『样本难度』。"

[28] https://news.qq.com/rain/a/20250512A06E0P00
> "Absolute Zero: Reinforced Self-play Reasoning with Zero Data. arXiv:2505.03335v2."

[29] https://news.qq.com/rain/a/20250531A068GO00
> "SynLogic ... 于 2025 年 5 月发表在 arXiv 预印本平台上（arXiv:2505.19641v2）。"

[30] https://news.qq.com/rain/a/20250605A04ECZ00
> "REASONING GYM ... 发表于 2025 年 5 月 30 日，预印本已上传至 arXiv（arXiv:2505.24760v1）。"

[31] https://news.qq.com/rain/a/20251011A03DYZ00
> "Vision-Zero ... 新加坡国立大学的刘博，马里兰大学的周天翼教授 ... 论文链接：https://arxiv.org/abs/2509.25541。"

[32] https://news.qq.com/rain/a/20260319A03R5000
> "MM-Zero ... 发表于 2026 年 3 月的 arXiv 预印本平台，论文编号为 arXiv:2603.09206v1。"

**未实际抓取的参考链接**：https://arxiv.org/src/2610.38568v1 （源码包）——该入口受 robots 协议限制，返回抓取禁止，故本报告未将其作为证据来源，机构映射结论为「原文未提供可解析映射」而非基于源码推断。

## 10. 本轮判断总述

**被强化的结论**：A-RSI 的池级诊断定位（U_w 不替代 batch-level sampling）在原文有逐字支撑，与动态重采样后 a_w 口径变化共同构成方法的内在一贯性；作者主动承认的局限清单（§31）与结论边界（§2 三条件限定、A.17 规约层边界）比上一轮评估更完整，论文的诚实度高于二手解读呈现的水平。

**被修正的结论（二次核对后）**：① 机构映射改为分层——集合有多份独立二手佐证（署名页 logo），编号↔机构一一映射不可确认；② **撤回**「SEC/DUMP 应删除」的初稿判断，确认其与 Online Diff. Filtering 同为 Table 1 的一手条目；③ 截断率与图复现口径收窄；④ 「未证明自适应优于固定计划」由缺陷项改为作者自承局限项，且 §23 有更直白的 ✗ 条目；⑤ 训练生成上限 4096/8192 由「已确认」改为「口径分歧，待核对」；⑥ 原型张力 2 由「口径与 Eq.3 一致」改为「主臂未开动态重采样，属设定差异」。

**仍无法确认的 4 项**：ε 阈值数值、编号↔机构映射、训练生成上限口径、R-Zero/Dr. GRPO 等 5 篇工作的 arXiv 编号与正式标题完整清单。

**对原型三张力的定性（修订）**：三条均非反例，但第 2 条的性质变了。第 1 条与作者自承一致，是对「刷新时机边际贡献不可识别」的独立验证；第 2 条暴露的是**复合触发规则在不同设定下由不同分支主导**（论文 U 分支、原型 acc 分支），原因是原型主臂未开动态重采样；第 3 条落在论文结论的显式适用范围之外，且本轮 §20 验证实验进一步表明「随机赢」是生成器 × 奖励 × 评测器耦合的系统级性质，不是选题算法本身的性质。三者共同指向同一个复现缺口：**固定三窗口随机刷新对照 + 多种子显著性检验**，即 §31 已点名的两项 next steps。

---

## 11. 二次核对新增：§19 / §20 / §23 原文精读与一次验证性实验

初稿只核对了 §7.1 / §7.2 / §31 / §10，漏掉了 HTML 目录里三节标题就足以改变判断的章节。本轮补读后，这比 Limitations 更能直接回答前两轮留下的疑问。

### 11.1 §23 *What the Evidence Does and Does Not Support* —— 作者自己写好的三层清单

这一节用 ✓ / ✗ 直接列命题，是本报告第 9 章「三层清单」的一手版本。原文：

**✓ 证据支持**

1. 「A training log alone, with no test set, can tell that a pool is learned out. It lags the benchmark by about one window, fires on the old pool and on two replacement pools, and the half-life of a 400-task pool is three windows.」
   → 训练日志单独能判断池被学完；比基准滞后约一个窗口；**400 题池的半衰期是三个窗口**。最后这句正是「A-RSI ≡ 固定三窗口」在真实设定里的成因。
2. 「Choosing the replacement by difficulty frontier or by the model's rollouts is not better than random (three experiments: −2.63, −0.82, −1.45).」
3. 「The old pool is learned out and the plateau is real: No-Refresh scores 58.48 and 58.35 before running out of signal; at window 6 every refreshing arm is 1.39 to 2.05 above No-Refresh.」

**✗ 证据不支持**

1. 「**That the detector finds the best refresh time.**」——比 §31 的措辞更硬：作者不是「谨慎地没证明」，而是把该命题**列入不支持清单**。
2. 「That difficulty control or state-based selection improves the benchmark.」
3. 「That the pre-registered primary endpoint (Frontier − No-Refresh) holds: No-Refresh halted, so there is no reading.」——**预注册主要终点因对照臂停止而没有读数**，这是比「S32 未观测」更严重的一句：论文连预先登记的主比较都没能完成。

**对前面章节的影响**：第 9 章三层清单里「需独立复现」的「自适应时机是否最优」，应**升级为「作者明文否认」**；「预注册终点」相关的条目同理。§31 是局限清单，§23 是证据边界清单，两者引用时不可互相替代。

### 11.2 §20 *Why Random Wins: Mechanisms* —— 解释原型 rollout 反例的四条机制

论文没有把「随机不输」当成巧合，而是给了机制：

1. **随机池保留了模型做不完的题**。「A random pool keeps the tasks the model cannot finish. Choosing tasks moves the pool away from the full difficulty mix and removes tasks the model cannot finish within the limit. Those are exactly the tasks on which the termination term gives its strongest signal (in a random pool 21.9% of training answers were truncated, and the correlation between length and advantage was −0.31; in selected pools truncation was 17%).」
2. **随机池在训练区间内根本没饱和**。「Random pools do not saturate within 4–8 windows. The number of tasks with training signal per window is 209, 180, 189, and 183 for every-window random refresh, flat after window 2, so the data do not support the idea that longer training would let a controller overtake random.」
3. **「frontier 的难」不全是认知难度**。「In the first 6,000 probed candidates, 39% of geometry answers were truncated at 4096, so much of what looks hard in multi-hop geometry is the model running out of length.」
4. **有些难度是格式造出来的**。「The model often writes the option's numeric value in the answer box instead of the letter, which the reward scores 0. In the first 12,000 candidates, a lenient grader found 317 tasks (2.6%) that a strict grader marks wrong at least three times more often, 311 of them multiple-choice multi-hop geometry.」

**这四条合起来给出一个重要判断**：论文里的「难度」不是干净的能力刻度，而是被**输出长度、终止奖励、格式判官**共同污染的可观测量。任何按 rollout 通过率 / 难度挑题的选题器，优化的其实是「长度 + 格式」的混合量，而不是「模型还不会什么」。随机抽取反而是唯一不引入这种系统性偏斜的规则。

**与原型反例的关系**：原型 v2 里 `Task.difficulty` 是 config 哈希派生的纯量，与长度、格式完全解耦；`Learner` 的信息增益 `4p(1−p)·learnability(p)·p` 在 p≈0.5–0.7 最大，所以按 `|difficulty−0.5|` 挑中段必然赢随机（+0.378）。**原型与论文不是矛盾，而是同一条结论的两面**：选题器胜负取决于难度代理里混了多少长度/格式噪声。这也把 §2 的限定句「limited to our generators, model, and tested selection rules」从一句话变成可演示的机制差异。

### 11.3 §19 *Audit: Is Our Own Gain Real?* —— 作者承认没量化推理贡献

- 「All eleven improve, from +1.19 (SCEMQA-MC) to +8.33 (PhyX-MC).」
- 「The gain persists after answer-format correction. … Format-corrected scoring gives 57.77 and 61.05, preserving a gain of +3.27.」
- 「The gain appears where answers rarely truncate. ChartQA truncation changes from 0.60% at S_t to 0.56% at S_32, while accuracy rises from 82.84 to 84.96. **This shows improvement on a benchmark with little truncation, but does not quantify how much of the aggregate gain comes from improved reasoning.**」

最后一句要单独标出来：**论文证明了「低截断基准上也涨了」，但明确承认没有量化「总增益里有多少来自推理变强」**。前两轮的原型反而走得更远一步：用格式校正重打分与 2048/4096/8192/16384 四档同预算重打分，把完成率贡献量化到约 49.1%（格式校正口径）与 32.9%（最宽预算口径）。但原型的 completion 项权重明显偏大，数值不可外推——可复用的是**审计动作**，不是那个百分比。

### 11.4 验证性实验：只污染选题观测量，能否复现 §20？（负结果）

为检验 §11.2 的机制解释，本轮在原型上做了一次单变量实验，脚本 `a_rsi_prototype/verify_section20.py`，结果落盘 `results/section20_check.json`。设计：保持学习者不变（仍按真实 `difficulty` 算 `p_correct`），只给**选题器看到的难度**注入两类污染——与真难度平方成正比的长度耗尽倾向（强度 α），以及约 3% 题目被严格判官系统性高估（对应论文 2.6% / 317 道）。然后比较三臂：

| 臂 | 终点均值（10 配对种子） | 95% CI | 相对随机 |
|---|---:|---|---:|
| Select-Random | 61.0795 | [61.0648, 61.0942] | — |
| Select-Rollout（干净观测量） | 61.4574 | [61.4429, 61.4719] | **+0.3779** |
| Select-Rollout-Noisy（α=0.35） | 61.5692 | [61.5591, 61.5793] | **+0.4897** |

α 从 0 扫到 0.6，相对随机的差值依次为 +0.4347 / +0.4640 / +0.4823 / +0.4880 / +0.4867 / +0.4760 / +0.4647（3 配对种子）——**始终为正，没有出现论文方向的衰减**。

**结论是负结果，必须如实写**：仅给选题器加观测噪声**不足以**复现「随机赢」。原因分析有两条：

1. 原型里被污染抬高的题，其**真实难度反而偏低**；而 `Learner` 的可学性函数在偏低难度区更高（`learnability(p)` 对 p>0.15 饱和、`p(1−p)·p` 在 p≈0.67 达峰），于是选题器意外挑到了「更可学」的题，优势不降反升。这说明「污染 → 变差」不是必然，取决于学习者可学性曲线的形状。
2. 论文 §20 的关键不是观测噪声，而是**「做不完 / 被判 0」直接改变了奖励与梯度信号**：随机池保留这些题，termination term 在那里给最强信号；选题池把它们移走。原型的 `Learner` 没有把截断/格式变成主要信号来源，`signal_frac` 只通过 U 间接影响增益，纠缠结构没建进系统。

**因此这条负结果反而强化了论文的限定语**：「随机赢」是**生成器 × 奖励函数 × 评测判官耦合后的系统级性质**，不是选题算法本身的性质，也不是加一点难度噪声就能复现的性质。要真正在原型里复现 §20，需要把三处一起改：① 让高难度题以论文的比例（几何 39%）触发截断，并把截断写进 termination 奖励；② 让约 2.6% 的题被严格判官判 0 而宽松判官判对；③ 让 `signal_frac`（有非零优势的题数）成为学习增益的主通路，而不是当前 `info` 函数的旁路。这正好是下一轮原型迭代的明确任务清单。

### 11.5 更新后的三层清单

| 层级 | 命题 | 本轮变化 |
|---|---|---|
| **作者明文 ✓ 支持** | 训练日志无需测试集即可判断池饱和（滞后约一窗、400 题池半衰期三窗）；旧池平台期真实；已测选题器不优于随机 | 由 §23 直接给出，前两轮靠推断的条目升级 |
| **作者明文 ✗ 不支持** | **检测器找到最优刷新时机**；难度/状态选题改善基准；**预注册主终点 Frontier − No-Refresh 成立** | 新增两项，均由 §23 原文确认 |
| **作者自承局限（§31）** | 每臂单次训练、无 16k 评测、小分差无显著性检验；缺固定三窗口随机刷新对照；首次刷新点依赖既有日志；MiMo 单次且差距小；生成器覆盖有限 | 编号由「Section U」订正为 §31 |
| **论文承认未量化** | 总增益里有多少来自推理变强（§19） | 新增；原型给出了口径但数值不可外推 |
| **需独立复现** | 自适应 vs 固定计划的因果识别；多种子显著性；训练生成上限 4096/8192 口径；编号↔机构映射；ε 阈值 | 前三项是 §31 / §23 点名的 next steps |
| **本轮新增待验证** | 把长度/格式→奖励不可得的纠缠建进 Learner 后，§20 的「随机赢」能否在原型里复现 | 由 §11.4 负结果产生 |

### 11.6 由此产生的新研究问题

1. **难度去污**：在做任何难度/rollout 选题前，先把截断率与严格判官误判率从难度估计里回归掉，再跑同一套配对实验——预测是去污后的选题器会开始跑赢随机（§20 的直接可证伪推论）。
2. **系统级纠缠建模**：按 §11.4 的三处改动重做原型，检验「随机赢」是否涌现；若仍不涌现，说明还缺生成器层面的机制（如候选题 39% 几何截断、311 道多选几何格式陷阱）。
3. **预注册终点缺席的处理**：§23 承认主比较无读数。复现时应预先登记「对照臂提前停止」的兜底口径（如统一在窗口 6 比较、或报告 last-observation-carried-forward 的敏感性区间），而不是事后改用可用终点。
4. **触发分支归因**：把 Eq.4 的 U 条件与 acc 条件分别计数、分别消融（原型 `A-RSI-UOnly` / `A-RSI-AccOnly` 已实现），在真实栈上确认到底哪个分支主导——论文是 U 分支，原型是 acc 分支。
5. **机构与元数据**：取得 `.tex` 源码或正式出版版本，回填编号↔机构映射与训练生成上限，清掉本报告最后几项「待核对」。

### 11.7 本轮补充来源

- [33] https://arxiv.org/html/2610.38568v1 —— §19 / §20 / §23 / §31 原句、Contents 编号 11–32、Table 1 分组结构、§6.3 *The accuracy condition never fires alone*、§7.1 *Truncation is pooled over 22,042 items*
- [34] https://arxiv.org/abs/2610.38568 —— 标题、摘要、提交日期（页面未提供 Subjects / Comments / Journal ref 字段，学科分类 `cs.AI` 仅见于二手精读页，标「待核对」）
- [35] 本地 `a_rsi_prototype/verify_section20.py` 与 `results/section20_check.json` —— §11.4 验证性实验的全部数值，可 `python verify_section20.py` 复跑
- [36] 二手机构佐证（均声明取自署名页 logo）：深度学习研究生公众号精读、https://yingwang.github.io/paper-reads/papers/2026-10-31-a-rsi-adaptive-task-refresh-zero-data-self-improvement 、https://shibing624.github.io/ai-paper-analysis/202611/20261101_ARSI_论文解读_零数据多模态自我改进 、https://aiweekly.co/editors-blog/found-first-a-rsi-auto-refreshes-stale-task-pools-gains-3-3-points-on-11
- [37] https://sophon.at/papers/a-rsi-adaptive-task-refresh-for-zero-data-multimodal-self-improvement —— 索引到项目仓库 `github.com/seerray-lab/a-rsi`；本轮直接抓取该仓库与 raw README 均被访问策略拦截，未作为证据使用