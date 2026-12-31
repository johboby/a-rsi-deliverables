# A-RSI 第七轮证据收口：文献与元数据完成可审计闭合，代码与社区传播仍不能判“不存在”

## 摘要：参考文献链已基本闭合，但论文版本、代码可用性与外部复核仍缺一手证据

本轮把可验证成果集中在三处：参考文献编号与正式标题、A-RSI 自身 arXiv 元数据、代码与社区传播状态。13 个指定工作均已从 A-RSI 的 PDF 参考文献或正文引用中定位；其中 12 个完成“论文引用原文—arXiv abs 或期刊一手页”双重核验。Procgen 由候选编号 1911.01587 纠正为论文原条目明列的 **arXiv:1912.01588**，正式标题为 *Leveraging Procedural Generation to Benchmark Reinforcement Learning* [11]。DeepSeek-R1 则需要特殊处理：A-RSI 引用的是 **Nature 645, 633–638 (2025)** 期刊版本，DOI 为 10.1038/s41586-025-09422-z，而不是通常被引用的 arXiv:2501.12948 技术报告 [17][18]。

A-RSI 的 v1 事实链保持一致：题名、2026 年 10 月 28 日提交时间、11 基准平均 57.77→61.05、800 个 fresh tasks、五个 refresh arm 各训练一次、主比较跨越八个 continuation windows，均能在 PDF 或 HTML 中复核 [1][2]。但“页面字段未显示”与“字段为空”不能混为一谈：本轮抓取器没有返回 Comments、Journal-ref、license href、完整 submitter 行或 endorsers 链接，因此这些项目只能记为**抓取未显示、待人工浏览器复核**，不能直接判空。

代码仓库状态是本轮最容易被误判的部分。`seerray-lab/a-rsi` 的网页、GitHub API、raw README、组织页及 Git 探针均遭抓取安全策略或 robots 限制，没有取得可审计的 HTTP 状态。因此，本轮不能确认仓库存在，也不能断言仓库不存在；同理，不能声称已经取得复现步骤、依赖、超参或随机种子。OpenReview、Hugging Face Daily Papers、alphaXiv 和 GitHub issue 搜索也没有形成可验证命中，但搜索未命中不等于“确认未投稿”“确认无人复现”或“确认无质疑”。

本轮还发现一个此前容易被忽略的版本问题：R-Zero 在 A-RSI PDF 中被列为 **ICLR 2026**，而 arXiv:2508.05004 是其预印本记录。两者指向同一研究，但书目性质不同；后续若按“已发表会议论文”引用 R-Zero，应回到 ICLR 官方页面核对最终论文页，而不能仅凭 arXiv abs 页完成会议状态闭合。

## 一、证据边界决定结论强度：原页未显示不能等同于字段为空

**本轮采用“一手原句、二手来源、本轮修正、仍待核对”四层证据标准。核心边界是：没有取得页面响应时，只能记录访问失败；只有原页明确显示空值、不存在或正式决定时，才能作否定性判断。**

| 层级 | 定义 | 本轮典型用途 |
|---|---|---|
| 一手原句 | A-RSI PDF/HTML、arXiv abs、期刊官网、DOI 落地页中可逐字核对的文字 | 题名、编号、卷页、实验限制、提交时间 |
| 二手来源 | 新闻报道、搜索索引、社区转载及非作者维护页面 | 发现候选线索，不单独证明编号、会议接收或复现状态 |
| 本轮修正 | 新旧线索冲突时，以论文原条目和出版社/arXiv 页重新判定 | Procgen 编号、DeepSeek-R1 版本、R-Zero 书目性质 |
| 仍待核对 | 原页未显示、抓取被阻断或只有无结果检索 | license、Comments、Journal-ref、v2、仓库与社区状态 |

前六轮关于 1–9 号机构全称的结论沿用，不在本轮复述。本轮唯一与署名区相关的增量是：20 位作者与四个条目的编号映射仍应以 PDF v1 第 1 页正式姓名的上标为准；本轮取得的正文元数据没有重新渲染署名区，因此不据此重做机构表。

**本轮证据最重要的限制不是“缺一个编号”，而是多种否定命题没有足够的访问证据。**GitHub API 被安全过滤、raw README 获取失败、GitHub 搜索被拦截，这些都只说明本轮没有取得内容。它们不能证明 `seerray-lab` 不存在、仓库为私有、README 为空或作者未开源。OpenReview 搜索页只返回登录占位，Hugging Face 和 alphaXiv 抓取失败，也只能推出“公开网页检索未完成”，不能推出论文未投稿或社区没有讨论。

同类问题也出现在 arXiv 元数据上。抓取器能够确认题名、摘要和 2026 年 10 月 28 日的发布时间，却没有稳定返回 Comments、Journal-ref、license 链接、Submission history 与 endorsers 链接。严谨写法应是“本轮原页抽取未显示”，而不是“arXiv 字段为空”。

## 二、参考文献链基本闭合，Procgen 与 DeepSeek-R1 是两处关键版本修正

**13 个指定工作全部在 A-RSI PDF 或 HTML 中定位到原文，12 个完成双重核验。真正改变既有判断的有三项：Procgen 编号纠正、DeepSeek-R1 版本区分、R-Zero 的 ICLR 2026 书目属性。MM-Zero、Vision-Zero 和 L1 还存在引用结构或正文措辞上的次级风险。**

### 2.1 13 条指定工作的原文与核验结果

| 指定工作 | A-RSI 参考文献或正文原文 | arXiv/期刊一手核实 | 判定与本轮处理 |
|---|---|---|---|
| R-Zero | “R-Zero trains a Challenger and Solver to co-evolve around the Solver’s current ability”；书目条目为 Huang et al., “R-Zero: Self-evolving reasoning LLM from zero data,” **ICLR 2026** [1][2] | arXiv:2508.05004，正式题名 **R-Zero: Self-Evolving Reasoning LLM from Zero Data**，2025-08-07 [13] | **部分不一致但可解释**：编号已核；A-RSI 引 ICLR 2026，arXiv 是预印本记录。会议最终页仍待核 |
| Dr. GRPO | 正文称其“analyzes response-length bias”；对应条目 Aggarwal and Welleck, 2025 [1] | arXiv:2503.20783，正式题名 **Understanding R1-Zero-Like Training: A Critical Perspective** [7] | 已核。“Dr. GRPO”是方法名，不是论文题名 |
| L1 | 正文称 “L1 explicitly trains length-budget control”；条目 Liu et al., 2025b [1] | arXiv:2503.04697，正式题名 **L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning** [6] | **题名一致，作者映射待核**：正文只给 Liu et al.，本轮未取得完整书目行 |
| Reasoning Gym | “Reasoning gym: Reasoning environments for reinforcement learning with verifiable rewards. In NeurIPS Datasets and Benchmarks Track, 2025.” [1] | arXiv:2505.24760，正式题名 **REASONING GYM: Reasoning Environments for Reinforcement Learning with Verifiable Rewards** [5] | 已核。A-RSI 采用会议书目形式，arXiv 是预印本记录 |
| SynLogic | “SynLogic: Synthesizing verifiable reasoning data at scale for learning logical reasoning and beyond. arXiv preprint arXiv:2505.19641, 2025a.” [1] | arXiv:2505.19641，同题 [8] | 已核，编号与正式题名一致 |
| Procgen | “Leveraging procedural generation to benchmark reinforcement learning. arXiv preprint arXiv:1912.01588, 2019.” [2] | arXiv:1912.01588，同题；作者为 Cobbe、Hesse、Hilton、Schulman，v1 提交于 2019-12-03，v2 更新于 2020-07-26 [11] | **本轮修正**：不得写作 1911.01587；那个候选编号经核验是天文论文，与 Procgen 无关 [12] |
| MM-Zero | “Mm-zero: Self-evolving multi-model vision language models from zero data. arXiv preprint arXiv:2603.09206, 2026.” [1][2] | arXiv:2603.09206 在 A-RSI PDF 书目中明确；本轮抓取器未稳定返回 abs 页题名 | **编号由一手原文闭合，题名只作 PDF 原文层证据**；另见下方“文献未单列”问题 |
| Vision-Zero | 正文列 “Vision-Zero and MM-Zero (Li et al., 2026, Wang et al., 2026)” [1][2] | 独立候选记录 arXiv:2509.25541，题名 **Vision-Zero: Scalable VLM Self-Improvement via Strategic Gamified Self-Play** [14] | **未完全闭合**：A-RSI 可见书目未取得 Vision-Zero 独立完整条目，只能确认正文提及及 Wang et al. (2026) 映射线索 |
| ThinkLite-VL | “SoTA with less: MCTS-guided sample selection for data-efficient visual reasoning self-improvement. In NeurIPS, 2025a.” [2] | arXiv:2504.07934，同题 [4] | 已核。“ThinkLite-VL”是方法名，不是题名 |
| Absolute Zero | “Absolute zero: Reinforced self-play reasoning with zero data. arXiv preprint arXiv:2505.03335, 2025.” [1] | arXiv:2505.03335，同题 [9] | 已核，编号与正式题名一致 |
| DAPO | “DAPO: An open-source LLM reinforcement learning system at scale. arXiv preprint arXiv:2503.14476, 2025.” [1] | arXiv:2503.14476，同题 [10] | 已核，编号与正式题名一致 |
| GRPO / DeepSeekMath | “DeepSeekMath: Pushing the limits of mathematical reasoning in open language models. arXiv preprint arXiv:2402.03300, 2024.”；正文注明 GRPO 由该项工作提出 [1] | arXiv:2402.03300，同题；摘要明确定义 Group Relative Policy Optimization [3] | 已核。GRPO 不是独立题名，规范引用应落到 DeepSeekMath |
| DeepSeek-R1 | “DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning. Nature, 645:633–638, 2025.” [1] | Nature 正式题名相同，645:633–638 (2025)，DOI 10.1038/s41586-025-09422-z [17][18] | **版本已核，但不是 arXiv 编号**；arXiv:2501.12948 是另一技术报告版本 [16] |

### 2.2 Procgen 编号应由猜测试错回到论文原条目

**Procgen 的可靠编号是 arXiv:1912.01588，而不是 1911.01587。**A-RSI PDF 的原条目直接写明 “arXiv preprint arXiv:1912.01588, 2019” [2]；arXiv abs 页进一步确认题名为 *Leveraging Procedural Generation to Benchmark Reinforcement Learning*，作者为 Karl Cobbe、Christopher Hesse、Jacob Hilton 和 John Schulman，分类为 cs.LG、stat.ML [11]。

本轮曾以 1911.01587 作候选试探，页面实际返回 *IW And-Type State in IM Eridani*，属于天文学论文 [12]。这构成一次有效的反证：相似日期和编号顺序不能替代书目核验。后续引用必须固定为 **arXiv:1912.01588v2**，只有需要区分版本时才显式写 v2。

### 2.3 DeepSeek-R1 的 Nature 版本与 arXiv 技术报告不能互换

**A-RSI 实际引用的是经同行评审的 Nature 文章，而不是 arXiv 技术报告。**其参考文献给出 *DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning*、Nature 645:633–638、2025 [1]。Nature 页面与 DOI 落地页均确认正式题名、卷页和 DOI 10.1038/s41586-025-09422-z [17][18]。

arXiv:2501.12948 的题名则是 *DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning* [16]。它与 Nature 文章属于同一研究线的不同版本，但题名、版本属性和书目类型均不同。因此：

- 忠实复现 A-RSI 参考文献时，应引用 **Nature 版本及 DOI**；
- 只有明确讨论预印本版本时，才应引用 **arXiv:2501.12948**；
- 不能把 arXiv 编号直接写成 A-RSI 所引 Nature 论文的“arXiv 编号”，否则会制造一个并不存在的一一对应关系。

### 2.4 MM-Zero 与 Vision-Zero 的引用结构存在不对称风险

**MM-Zero 的编号有 A-RSI 原文支撑，Vision-Zero 的独立书目却没有在本轮可见片段中完整取得。**PDF 可以确认 MM-Zero 条目为 arXiv:2603.09206 [2]，但正文括号映射写作 “Vision-Zero and MM-Zero (Li et al., 2026, Wang et al., 2026)” [1]。按这一顺序，MM-Zero 对应 Li et al.，Vision-Zero 对应 Wang et al.。

独立检索得到的 Vision-Zero 候选是 arXiv:2509.25541，题名为 *Vision-Zero: Scalable VLM Self-Improvement via Strategic Gamified Self-Play* [14]。然而，本轮尚未取得 A-RSI References 中对应的完整 Vision-Zero 书目行。因此，2509.25541 目前只能标为**高置信候选并在正文提及层面匹配**，不能写成“A-RSI 参考文献已明确列出 arXiv:2509.25541”。

这一区分影响引用审计：正文提及、作者年份映射、独立参考文献条目和 arXiv abs 核验是四个不同证据层级。前两层已经形成线索，后两层尚未完全闭合。

## 三、A-RSI 元数据内部自洽，但版本与许可字段仍缺原页证据

**题名、摘要、11 基准结果和 v1 提交时间已经形成一致证据链；Comments、Journal-ref、license、v2 与 endorsers 则仍缺可审计原页。当前最稳妥的表述是“v1 已确认、其他版本未取得证据”，而不是“仅 v1”。**

### 3.1 已确认字段

| 字段 | 本轮结果 | 证据层级与判断 |
|---|---|---|
| 题名 | *A-RSI: Adaptive Task Refresh for Zero-Data Multimodal Self-Improvement* | 一手；abs 与 PDF 一致 [1][15] |
| 学科 | Artificial Intelligence (cs.AI) | **沿用用户提供的 abs 一手字段**；本轮抓取器未稳定复显 |
| DOI | 10.48550/arXiv.2610.38568 | **沿用用户提供的 abs 一手字段**；本轮抓取器未稳定复显 |
| v1 提交 | Wed, 28 Oct 2026 10:03:42 UTC，13,832 KB | **沿用用户提供的 Submission history 一手字段**；abs 抓取只能复显 2026-10-28 [15] |
| 作者数 | 20 位 | **沿用前六轮一手闭合**；本轮未重读第 1 页署名区 |
| Full-text links | PDF、HTML、TeX Source | TeX Source 的 `/e-print` 与 `/src` 受 robots 限制，但 abs 字段沿用前轮一手记录 [19][20] |
| 主结果 | 11 个基准平均 57.77→61.05，使用 800 fresh tasks | 一手；abs 摘要与 PDF/HTML 一致 [1][2][15] |
| 实验规模 | 五个 refresh arm 各训练一次；主比较跨越八个 continuation windows | 一手；Limitations 原文明确 [2] |

这里的口径需要进一步收紧：57.77→61.05 是**primary eleven-benchmark suite 的平均值变化，净增 3.28 个百分点**，不是每个基准都提高 3.28，也不是统计显著性检验结果。800 fresh tasks 是论文摘要中的总体实验口径，不能理解为每个窗口、每个臂或每个基准各使用 800 条任务。

### 3.2 License：只能确认 arXiv 默认许可文本，不能确认论文实际授权

**本轮没有取得 2610.38568 的 “view license” href，也没有取得 PDF 首页版权行，因此不能把论文的 license 写成 CC BY 4.0、CC BY-NC 4.0 或 arXiv 默认许可证。**

抓取到的通用 arXiv 页面 *Non-exclusive license to distribute* 写明：“I grant arXiv.org a perpetual, non-exclusive license to distribute this article.” [21] 这只能证明 arXiv 存在一份提交者向平台授予永久、非独占分发权的标准文本，不能证明它必然是 2610.38568 abs 页 “view license” 的实际目标，更不能等同于面向再利用者的 Creative Commons 许可证。

PDF 中唯一明确取得的授权信息是致谢中的数据集声明：“This work uses the MM-Vet dataset, licensed under CC BY-NC 4.0, solely for non-commercial academic evaluation.” [2] 该声明约束的是 **MM-Vet 数据集的使用**，不是 A-RSI 论文全文的许可证。

因此，本轮结论应为：**A-RSI 论文 license 待核对；MM-Vet 数据集为 CC BY-NC 4.0；arXiv 默认分发许可页面已读取，但与目标论文的链接关系未核实。**

### 3.3 Comments、Journal-ref 与 v2：均未取得否定性证据

**Comments 与 Journal-ref 的状态是“本轮原页抽取未显示”，不是“字段为空”。**arxiv.org/abs/2610.38568、HTTPS 与 HTTP 入口、以及 `/abs/2610.38568v1` 均未稳定返回这两个字段 [15][22][23]。只有在浏览器直开原页、arXiv API 或 OAI-PMH 元数据明确返回空值时，才能写成“空”。

**v2 同样只能记为本轮未核实。**用户提供的 Submission history 只有 v1，这是支持“仅见 v1”的既有证据；但本轮抓取器没有稳定复显完整历史。因此，“仅 v1”可以作为**截至原页读取时的版本状态**，不能包装成本轮重新取得的绝对否定结论。

### 3.4 “Which authors of this paper are endorsers?” 有明确机制，但目标论文的名单未取得

**这个问题不是无意义的通用文案，而是指向具体论文的 endorsers 链接。**arXiv 官方帮助页写明，可以点击每篇摘要页底部的 “Which authors of this paper are endorsers?” 查找具备 endorser 资格的作者，并在 Submission history 下方找到其联系信息 [24]。

不过，本轮没有取得 2610.38568 页面中该链接的 href 或点击结果，因而不能回答 A-RSI 具体由哪些作者背书。可审计结论只能是：

- 该入口具有论文特定含义；
- A-RSI 页面应存在相应机制；
- 具体 endorsers 名单仍待核对；
- 不能把 endorsers 自动等同于全部 20 位作者、通讯作者或 submitter。

## 四、会议接收、后续版本与社区复核均未达到可确认标准

**本轮没有取得 A-RSI 被会议或 workshop 接收的一手证据，也没有取得独立复现、正式勘误、作者回复或可审计评论。现有结果只能支持“公开索引未命中或访问受限”，不能支持“未投稿”“无人关注”或“结果无人质疑”。**

### 4.1 会议与 workshop 状态仍属未提供，而非确认未投稿

A-RSI 的 PDF 与 HTML 可见部分没有期刊或会议接收声明，本轮取得的 abs 抽取也没有 Journal-ref 或 Comments [1][2][15]。OpenReview 搜索只返回登录与首页占位，没有形成结果页 [25]；PMLR、CVPR、ICLR、NeurIPS 等正式 proceedings 页面也没有取得可验证命中。

因此，“arXiv 预印本未提供接收信息”是当前最准确的判断。“确认未投稿”则需要作者明确声明、投稿系统状态或会议政策允许核实的记录，本轮不具备这些证据。

R-Zero 的版本问题说明，会议属性必须用正式 proceedings 页面单独确认。A-RSI 已把 R-Zero 列作 ICLR 2026 [2]，但本轮只核到 arXiv:2508.05004 预印本页 [13]。这足以确认研究身份，却不足以替代 ICLR 最终论文页。

### 4.2 未取得后续版本或正式勘误，但缺少完整历史页面

本轮没有发现 v2、corrigendum、withdrawal 或作者回复的一手页面。由于 `/abs/2610.38568v1` 抽取只返回题名与发布时间 [23]，而完整 Submission history 没有稳定显示，这一结果只能写成：

> 截至本轮已读取的 v1 与公开索引，没有取得后续版本或勘误证据。

它不能被写成“作者从未回复”或“论文绝无后续版本”。

### 4.3 单臂一次训练是论文自披露限制，不是外部质疑

**“每条臂只训练一次”已有强一手证据，但不是本轮新发现的社区批评。**PDF Limitations 原文为 “Replication and evaluation horizon. Each arm was trained once.” [2]；HTML 还说明主比较跨越八个 continuation windows，No-Refresh 在 S31 停止，导致预注册的 S32 终点未被观察 [2]。

这意味着 57.77→61.05 可以支持“在该次主实验中，A-RSI 配置取得了更高平均分”，却不能单独支持以下结论：

- 增益具有稳定的跨随机种子分布；
- 三点多的平均分提升具有统计显著性；
- 五个 arm 的差异不受单次初始化和训练噪声支配；
- 未观察到的 S32 终点不会改变 No-Refresh 的相对表现。

因此，本轮把这一统计问题定性为**作者主动披露的内部效度限制**。没有取得外部 GitHub issue、alphaXiv 评论或 Hugging Face 讨论，就不能把它写成“某社区成员已指出”或“已有独立复现质疑”。

### 4.4 首次 refresh 与固定三窗口策略纠缠，限制了机制归因

论文还写明，第一次 refresh 使用了既有日志；在没有随机 refresh 控制、只有固定三窗口调度的情况下，history-dependent timing 的贡献与使用 fresh tasks 的贡献“remains entangled” [2]。这比“检测器找到了最佳换题时点”更保守，也更符合现有证据。

由此能够成立的结论是：fresh tasks 与某种 refresh 调度共同出现在产生增益的配置中。现有证据不能把增益唯一归因于自适应检测器，更不能证明其相对固定三窗口策略具有最优性。

社区检索也没有取得可审计的独立复现，或对 800 fresh tasks 的第三方核验。腾讯新闻的通俗报道提到单配置只跑一次及首次 refresh 与固定三轮时点重合，但其内容仍源自论文自述，属于二手传播而非独立复核 [26]。

## 五、代码仓库入口全部受阻，既不能确认开源也不能判定不存在

**`seerray-lab/a-rsi` 的六个入口均未取得可审计内容或 HTTP 状态。本轮唯一稳妥的结论是“仓库状态无法判定”，而不是“404”“私有”“未开源”或“无 README”。**

| 入口 | 本轮结果 | 能否判断仓库不存在 |
|---|---|---|
| `https://api.github.com/repos/seerray-lab/a-rsi` | 抓取器安全过滤，未返回 JSON 或 HTTP 状态 [27] | 不能 |
| `https://github.com/seerray-lab/a-rsi` | 网页抓取安全过滤，未返回 200/404 [28] | 不能 |
| `https://raw.githubusercontent.com/seerray-lab/a-rsi/main/README.md` | 获取失败，未返回正文或状态码 [29] | 不能 |
| `https://raw.githubusercontent.com/seerray-lab/a-rsi/master/README.md` | 获取失败，未返回 404 正文或状态码 [30] | 不能 |
| `https://github.com/seerray-lab` | 组织或用户页抓取安全过滤 [31] | 不能 |
| `https://api.github.com/users/seerray-lab` | 抓取器安全过滤 [32] | 不能 |
| `https://github.com/seerray-lab/a-rsi.git/info/refs?service=git-upload-pack` | 抓取器安全过滤，未返回 Git 协议响应 [33] | 不能 |
| GitHub repository search | 搜索页安全过滤 [34] | 不能 |

由于 README 没有取得，本轮不能提取或确认以下复现要素：

- 安装命令与软件依赖；
- 模型、数据和任务库下载方式；
- 训练脚本及执行顺序；
- 学习率、批大小、rollout 数量、梯度更新数等超参；
- 随机种子、重复运行脚本与日志格式；
- 800 个 fresh tasks 的生成、保存和审计方式；
- 硬件配置与运行成本。

GitHub 对不存在的仓库通常会在 API 中返回 404 JSON，网页则返回 404；但本轮连接管没有把这些状态透传出来。安全过滤与真实 404 在证据上完全不同，不能合并处理。

## 六、版本区分是核心修正，主结果和可复现性则分别得到强化与收紧

**本轮最重要的判断不是增加了多少候选链接，而是把多个容易混淆的版本和证据层级拆开。Procgen、DeepSeek-R1 与 R-Zero 均不能只凭直觉选择常见编号；主实验数字虽已强化，但可复现性证据反而受到单臂单次训练的限制。**

### 6.1 因本轮证据被推翻或修正的既有结论

1. **Procgen 编号修正为 arXiv:1912.01588。**A-RSI 原条目和 arXiv abs 页一致；1911.01587 是无关天文论文，不应继续保留 [2][11][12]。

2. **Dr. GRPO、ThinkLite-VL 与 L1 的方法名不等于论文题名。**Dr. GRPO 对应 *Understanding R1-Zero-Like Training: A Critical Perspective*；ThinkLite-VL 对应 *SoTA with Less: MCTS-Guided Sample Selection for Data-Efficient Visual Reasoning Self-Improvement*；L1 对应 *L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning* [4][6][7]。

3. **DeepSeek-R1 必须区分 Nature 与 arXiv 版本。**A-RSI 引用 Nature 文章，DOI 为 10.1038/s41586-025-09422-z；arXiv:2501.12948 是技术报告，不能作为前者的一比一 arXiv 编号替代 [16][17][18]。

4. **R-Zero 不能只按预印本著录。**A-RSI 明确列作 ICLR 2026，arXiv:2508.05004 只能证明预印本版本；会议最终状态仍应由 ICLR 官方页面确认 [2][13]。

5. **arXiv 分发许可不是论文再利用许可证。**通用非独占分发许可只证明作者向 arXiv 授予分发权；A-RSI 自身的 “view license” 目标、全文授权及 PDF 版权行均未取得 [21]。

### 6.2 被强化的既有结论

1. **57.77→61.05 与 800 fresh tasks 是稳定的一手主结果。**arXiv 摘要、PDF 和 HTML 均使用同一口径，说明该数字不是媒体二次概括 [1][2][15]。它仍是 11 基准平均值，不表示逐项同幅提升。

2. **“每条臂只训练一次”得到 PDF 与 HTML 双重确认。**这不是外部推测，而是作者写入 Limitations 的明确限制 [2]。由此，对单次结果作统计显著性推断必须保持克制。

3. **首次 refresh 与固定窗口的纠缠得到原文支持。**论文明确承认缺少随机 refresh 控制，因此不能把全部增益归因于检测器找到了最优时点 [2]。

4. **全文链接中的 TeX Source 与前轮 abs 记录不冲突。**`/e-print` 与 `/src` 受 robots 限制只影响本轮自动抓取，不代表 arXiv 页面没有 TeX Source 链接 [19][20]。

### 6.3 本轮新发现

1. **Procgen 存在两个版本。**arXiv:1912.01588 于 2019-12-03 提交 v1，并于 2020-07-26 更新 v2；若研究复现依赖环境细节，版本差异需要单独核对 [11]。

2. **DeepSeek-R1 的题名在版本间存在差异。**Nature 使用 “in LLMs”，arXiv 技术报告使用 “in LLMs via Reinforcement Learning”，并采用不同的大小写和副标题形式 [16][17]。

3. **MM-Zero 与 Vision-Zero 的引用结构不完全对称。**MM-Zero 有显式 arXiv:2603.09206 条目；Vision-Zero 目前只在可见正文中通过 Wang et al. (2026) 映射，独立完整书目仍需补读 [1][2]。

4. **“Which authors…”是论文特定入口，而非纯通用文案。**帮助页说明它能指向具体论文的合格 endorsers [24]；本轮只是没有取得 A-RSI 的目标名单。

5. **所有仓库入口均受访问管限制。**这解释了为什么本轮不能给出常规 HTTP 状态表，也避免把安全过滤误写成 404 [27–34]。

### 6.4 仍无法闭合的项目

- A-RSI 的 Comments 与 Journal-ref 是否为空；
- Submission history 是否只有 v1；
- “view license” 的实际 href、PDF 首页版权行及全文许可证；
- 20 位作者中哪些人是 endorsers；
- R-Zero ICLR 2026 的最终 proceedings 页面；
- Vision-Zero 在 A-RSI References 中的独立完整条目；
- L1 的完整作者书目行及与正文 Liu et al. 的精确映射；
- A-RSI 的正式会议或 workshop 接收状态；
- v2、勘误和作者公开回复；
- 独立复现及对 57.77→61.05、800 fresh tasks 的第三方复核；
- Hugging Face、alphaXiv 或 GitHub 上的具体评论与 issue；
- `seerray-lab/a-rsi` 是否存在、是否公开、默认分支及 README 内容；
- 代码、依赖、超参、随机种子、硬件与完整训练命令。

## 七、后续收口应优先解决机器可读元数据和原始仓库响应

**下一轮不应继续用普通网页搜索猜测仓库或许可证，而应直接查询 arXiv 机器可读元数据，并保留原始 HTTP 响应。只有先区分“空字段、缺失字段和访问失败”，后续结论才可能真正闭合。**

1. 直接查询 arXiv API 或 OAI-PMH，固定导出 `arxiv:comment`、`journal_ref`、`license`、`version`、`doi`、`categories` 与完整 `submission_history` 原始 XML。

2. 用浏览器或可保留响应头的抓取方式打开 abs 页，记录 “view license” 的真实 href，并读取 PDF 第 1 页底部与最后一页版权行。

3. 打开 endorsers 链接，分别记录 submitter、corresponding author 与 qualified endorsers，三者不能互相替代。

4. 从 PDF 逐页 OCR 或文本导出完整 Bibliography，补齐 L1 的完整作者行、MM-Zero 条目、Vision-Zero 独立条目及 R-Zero 的 ICLR 页码或论文 URL。

5. 使用curl 或 API 客户端保留 GitHub 的原始状态码和响应体，至少区分 `200`、`404`、`403`、`429` 与 DNS 或 TLS 错误；再检查 `seerray-lab` 组织、仓库默认分支、commit history、README 与 LICENSE。

6. 若仓库确实不存在公开代码，应记录为“官方公开代码未取得”，不能写成“无法复现”。论文是否具备复现条件，取决于实验配置、任务生成器和日志是否充分披露，而不只取决于是否存在 GitHub 仓库。

## 八、来源清单表明：编号核验已充分，但访问受限不能转化为否定结论

**本轮成功来源足以支撑参考文献与论文限制的主要判断；失败来源则主要用于证明证据边界。以下保留全部尝试入口，避免把抓取失败伪装成“已确认不存在”。**

### 8.1 成功取得内容的一手来源

[1] **A-RSI PDF v1**  
https://arxiv.org/pdf/2610.38568  
状态：成功。提取参考文献、主结果、Limitations 与致谢。

[2] **A-RSI HTML v1**  
https://arxiv.org/html/2610.38568v1  
状态：成功。提取 57.77→61.05、800 fresh tasks、single-run arms、八窗口主比较与 refresh 纠缠原句。

[3] **DeepSeekMath — arXiv:2402.03300**  
https://arxiv.org/abs/2402.03300  
状态：成功。核对该页面题名及 GRPO 摘要。

[4] **ThinkLite-VL — arXiv:2504.07934**  
https://arxiv.org/abs/2504.07934  
状态：成功。核对正式题名。

[5] **Reasoning Gym — arXiv:2505.24760**  
https://arxiv.org/abs/2505.24760  
状态：成功。核对正式题名。

[6] **L1 — arXiv:2503.04697**  
https://arxiv.org/abs/2503.04697  
状态：成功。核对正式题名。

[7] **Dr. GRPO — arXiv:2503.20783**  
https://arxiv.org/abs/2503.20783  
状态：成功。核对正式题名及方法名关系。

[8] **SynLogic — arXiv:2505.19641**  
https://arxiv.org/abs/2505.19641  
状态：成功。核对正式题名。

[9] **Absolute Zero — arXiv:2505.03335**  
https://arxiv.org/abs/2505.03335  
状态：成功。核对正式题名。

[10] **DAPO — arXiv:2503.14476**  
https://arxiv.org/abs/2503.14476  
状态：成功。核对正式题名。

[11] **Procgen — arXiv:1912.01588**  
https://arxiv.org/abs/1912.01588  
状态：成功。核对题名、作者、分类及 v1/v2 时间。

[12] **错误候选编号 arXiv:1911.01587**  
https://arxiv.org/abs/1911.01587  
状态：成功，但内容与 Procgen 无关；实际为 *IW And-Type State in IM Eridani*，用于排除错误编号。

[13] **R-Zero — arXiv:2508.05004**  
https://arxiv.org/abs/2508.05004  
状态：成功。核对预印本题名与发布时间。

[14] **Vision-Zero 候选 — arXiv:2509.25541**  
https://arxiv.org/abs/2509.25541  
状态：成功。核对手稿题名；尚未与 A-RSI 完整书目行连接。

[15] **A-RSI arXiv abs 页**  
https://arxiv.org/abs/2610.38568  
状态：部分成功。取得题名、摘要与 2026-10-28 发布时间；Comments、Journal-ref、license href、完整历史及 endorsers 链接未显示。

[16] **DeepSeek-R1 arXiv 技术报告 — arXiv:2501.12948**  
https://arxiv.org/abs/2501.12948  
状态：成功。用于区分技术报告与 Nature 期刊版本。

[17] **DeepSeek-R1 Nature 文章**  
https://www.nature.com/articles/s41586-025-09422-z  
状态：成功。核对题名与 Nature 645, 633–638 (2025)。

[18] **DeepSeek-R1 DOI 落地页**  
https://doi.org/10.1038/s41586-025-09422-z  
状态：成功。核对 DOI、题名、卷页与年份。

[21] **arXiv Non-exclusive License to Distribute**  
https://arxiv.org/licenses/nonexclusive-distrib/1.0/  
状态：成功。读取永久、非独占分发许可文本；未证明其就是 A-RSI abs 页的实际 license 链接。

[22] **A-RSI HTTP abs 入口**  
http://arxiv.org/abs/2610.38568  
状态：成功取得正文摘要；未返回可核对的 Comments、Journal-ref、history 或 license 字段。

[23] **A-RSI v1 abs 入口**  
https://arxiv.org/abs/2610.38568v1  
状态：部分成功。取得题名和发布时间，未取得完整元数据。

[24] **arXiv Endorsement Help**  
https://arxiv.org/help/endorsement  
状态：成功。确认 endorsers 链接的论文特定功能。

[25] **OpenReview Search**  
https://openreview.net/search?term=A-RSI%20Adaptive%20Task%20Refresh%20for%20Zero-Data%20Multimodal%20Self-Improvement  
状态：成功打开，但仅返回登录占位；未取得投稿或决定结果。

[26] **腾讯新闻：《给AI自我进化研究补一道工序：什么时候该换题》**  
https://news.qq.com/rain/a/20261203A09I1F00  
状态：成功；二手来源。用于确认媒体传播提到单配置一次运行及首次 refresh 时点问题，不作为独立复现证据。

### 8.2 失败、受限或未形成可审计结果的入口

[19] **A-RSI TeX e-print**  
https://arxiv.org/e-print/2610.38568  
状态：失败；robots 禁止抓取，未返回源文件。

[20] **A-RSI TeX src**  
https://arxiv.org/src/2610.38568  
状态：失败；robots 禁止抓取，未返回源文件。

[27] **GitHub Repository API**  
https://api.github.com/repos/seerray-lab/a-rsi  
状态：失败；抓取器安全过滤，无 HTTP 状态或 JSON。

[28] **GitHub Repository Web**  
https://github.com/seerray-lab/a-rsi  
状态：失败；抓取器安全过滤，无 HTTP 状态或页面正文。

[29] **GitHub README（main）**  
https://raw.githubusercontent.com/seerray-lab/a-rsi/main/README.md  
状态：失败；未取得正文或 HTTP 状态。

[30] **GitHub README（master）**  
https://raw.githubusercontent.com/seerray-lab/a-rsi/master/README.md  
状态：失败；未取得 404 正文或 HTTP 状态。

[31] **GitHub Organization/User Page**  
https://github.com/seerray-lab  
状态：失败；抓取器安全过滤。

[32] **GitHub User API**  
https://api.github.com/users/seerray-lab  
状态：失败；抓取器安全过滤。

[33] **Git Smart HTTP Probe**  
https://github.com/seerray-lab/a-rsi.git/info/refs?service=git-upload-pack  
状态：失败；抓取器安全过滤，未取得 Git 协议响应。

[34] **GitHub Repository Search**  
https://github.com/search?q=seerray-lab%2Fa-rsi&type=repositories  
状态：失败；抓取器安全过滤。

[35] **Hugging Face Papers Search**  
https://huggingface.co/papers?q=A-RSI%20Adaptive%20Task%20Refresh  
状态：失败；抓取器安全过滤。

[36] **Hugging Face Paper API**  
https://huggingface.co/api/papers/2610.38568  
状态：失败；抓取器安全过滤。

[37] **Hugging Face Paper Page**  
https://huggingface.co/papers/2610.38568  
状态：失败；抓取器安全过滤，不能据此判定页面不存在。

[38] **alphaXiv Search**  
https://alphaXiv.com/search?q=A-RSI%20Adaptive%20Task%20Refresh  
状态：失败；无法获取，可能需要登录或不受抓取器支持。

**收口结论：**本轮已经把最高价值的参考文献编号与版本问题推进到可审计状态，尤其纠正 Procgen、厘清 DeepSeek-R1 与 R-Zero 的版本属性，并排除错误编号。A-RSI 的主实验结果在多个一手位置保持一致，但其统计稳定性受到“每条臂只训练一次”和 refresh 时序纠缠的明确限制。论文 license、v2、Comments、Journal-ref、endorsers、会议接收、社区评论及 `seerray-lab/a-rsi` 代码状态，仍因原页未显示或入口访问受限而不能作否定性断言。