# A-RSI 第六轮证据补遗：元数据与未读章节

> **一手二次校订说明（最高优先级）**：本报告初稿由文献核对代理产出，其**第一优先级结论「编号 1–9 机构全称本轮仍未取得」已被推翻**。随后我直接下载 `https://arxiv.org/pdf/2610.38568v1`（50 页），用 PyMuPDF 以 330 dpi 渲染第 1 页署名区，**直接读取九个机构 logo 中的文字**，取得一手图像证据。下文第「第一优先级」章及摘要里所有「未取得 / 待核对 / 不设映射表」的表述一律作废，以本说明为准。
>
> **编号 → 机构全称（一手：PDF v1 第 1 页署名区 logo）**
>
> | 编号 | 机构全称 | 关联作者 |
> |---|---|---|
> | 1 | 中国科学院信息工程研究所 / Institute of Information Engineering, CAS | Yu Liu、Zhiwei Yang、Cong Cao、Fangfang Yuan、Yanbing Liu |
> | 2 | 香港中文大学 / The Chinese University of Hong Kong | Youxing Li |
> | 3 | 维尔茨堡大学 / Universität Würzburg | Yuedong Tan、Radu Timofte、Zongwei Wu |
> | 4 | 小米 / Xiaomi | Yu Liu、Zhiwei Yang、Shaojie Zhang、Cong Cao、Pei Fu、Jian Luan |
> | 5 | 哈佛大学 / Harvard University | Zihan Su |
> | 6 | 卡内基梅隆大学 / Carnegie Mellon University | Hanqi Feng、Barnabas Poczos |
> | 7 | 马克斯·普朗克智能系统研究所 / Max Planck Institute for Intelligent Systems | Ziheng Chen |
> | 8 | 特伦托大学 / Università di Trento | Ziheng Chen、Nicu Sebe |
> | 9 | 西安交通大学 / Xi'an Jiaotong University | Libin Liao、Zihao Wan、Chenxu Wu |
>
> **交叉验证**：作者上标与机构性质全部自洽——`Ziheng Chen^{7,8}` ↔ MPI-IS / Trento、`Barnabas Poczos^{6}` ↔ CMU、`Zihan Su^{5}` ↔ Harvard、`Radu Timofte^{3}` ↔ Würzburg、`Jian Luan / Pei Fu^{4}` ↔ 小米。九个编号都有作者、没有孤立编号。第一轮「团队横跨八所机构」漏了 **Harvard（编号 5）**，本轮补齐为九所。
>
> **为什么初稿没拿到**：它尝试的是 `.tex` 源码下载（被 robots 拦截）、ar5iv / Semantic Scholar / OpenAlex / GitHub / 作者主页的**文本层**；署名页的机构名是**图片**，文本层自然提取不到。换一个入口（渲染 PDF 图片）即可闭合，不需要 `.tex`。
>
> 证据图片：`a_rsi_prototype/results/v5/affiliation_page.png`（330 dpi 裁剪）；映射已写入 `config_lock.AFFILIATIONS` 与 `AUTHOR_AFFILIATION_IDS`，并有自检覆盖（`test_v5.py`）。
>
> **其余结论不受影响**：§27.2 的 16,000 / 14,482、§27.4 的六条阶梯、§14 的 28 日志 / 38 收据 / 508/508、§17 的 Z3 四项属性 / 321,605 / 11,935、§29 的 FSDP2 + colocated vLLM 与本地三轮、§32 的 10 案例 / 4 视觉事实，全部保留。仍无法取得的是 v2、License、endorsers、会议 venue、项目仓库代码、GPU 型号与成本。
>
> **另需收窄一处**：§26 原句是 "four ladder-control runs with **identical first-window data and seed**"，故 sample sd 0.52 是同种子下控制器变体离散度，**不是跨训练种子方差**。本报告第「§29」章把它称作「控制器离散度而非 arm-level 统计闭合」方向正确；v5 的功效分析进一步量化了这一点。

## 摘要

本轮最高价值的实体发现不是机构名单，而是五段此前未完整读到的附录正文：§17 用 Z3 对四条刷新不变量做机器检查，生产检测器在 321,605 个阈值与初始化情形中按规则一致；§27 则把“16,000 候选”与“14,482 合格候选”分开，并规定两条预先构造的随机替换池不共享任务[1]。§14 的控制器重放不是重新训练，而是固定已观测 rollout、重算 38 张收据；§29 同时报告公开分数可复现，以及本地三次继续训练的 +2.67、+4.05、+3.30 分[1]。这些证据强化了“A-RSI 的可复现性主要在日志、收据与评测链，而非仅主分数”的判断。**校订后，本轮最高价值的实体发现是编号 1–9 机构全称的一手闭合**：初稿因只抓文本层而判为「未取得」，随后改为渲染 PDF v1 第 1 页署名区、直读九个机构 logo，取得一手图像证据（见文首校订说明），并补齐了第一版遗漏的 Harvard University（编号 5）。Subjects 按用户提供的 abs 页一手文本视为已闭合；v2、Comments、Journal-ref、License、endorsers、venue 及 `seerray-lab/a-rsi` 仓库均仍是待核对或未证实。

## 口径与证据分层

本报告把证据严格分成四层。第一层是**一手原句**，只采用 arXiv HTML 版本页、论文正文或用户明确提供的一手 abs 页文本；第二层是**前五轮结论**，即训练 4096 / 评测 8192、ε=1e-9、§26 噪声控制、§28 健康门等已经完成闭合的设置，本轮不重复论证；第三层是**本轮修正**，仅用于已被本轮一手原文改变或需补充的既有表述；第四层是**仍待核对**，用于没有取得原句、只有失败入口或二手候选的信息。没有原句支持的数字一律不作结论；机构名最终由 PDF 署名页 logo 一手确认，不通过作者同名搜索反向推断。

本轮最关键的判断是：A-RSI 的“实验闭合”不应只理解为端到端主结果，而应理解为三层可检查链——数据/答案一致性、刷新控制器不变量、实现层阈值与状态复现。§14 与 §17 给出的正是这三层；其中 Z3 的属性是规范层面，321,605 例和 11,935 个有效组合则是有限实现层穷举，二者不能互相替代[1]。因此，发现实现按规范运行，并不自动证明跨随机种子、跨 GPU、跨基础模型仍然稳健；发现本地训练重复出正收益，也不等于“每条臂只训练一次”的统计问题已经解决。

本轮取得的章节原文已经足以纠正两种可能误读。其一，16,000 不是直接用于训练的最终池规模，也不是通过全部检查的规模；它是生成规模，经构造检查、新鲜度和污染筛查后剩下 14,482 个合格候选[1]。其二，“控制器重放”不是“策略重训”：它固定已观测 rollout，只重新执行辅助奖励与收据计算；优势信号和信号计数与记录值一致[1]。这意味着重放验证的是决策与记录的一致性，而不是刷新规则在另一组样本上的因果效应。

## 第一优先级：编号 1–9 机构名称 —— **已闭合**（一手图像证据）

> 本章初稿结论「未取得」已由文首的一手二次校订推翻。以下保留**入口尝试记录**（对复现方法有价值），但结论改为已闭合。

**结论**：编号 1–9 的机构全称已从 arXiv PDF v1 第 1 页署名区的九个 logo 中直接读出，映射表见文首校订说明，并已写入 `config_lock.AFFILIATIONS`。这是**一手图像证据**，不是二手推测，也不需要 `.tex` 源码。

**为什么文本层入口全部失败**：署名页的机构名以图片形式排版，HTML 文本层、`ar5iv` 转换层、Semantic Scholar / OpenAlex 的作者 affiliations 字段、GitHub / 作者主页都不包含可索引的机构文本。初稿尝试的入口与状态如下（保留供复现）：

| 入口组 | URL | 状态 |
|---|---|---|
| 源码 / e-print | `export.arxiv.org/e-print/2610.38568`、`export.arxiv.org/src/...`、`arxiv.org/e-print/2610.38568v1`、`www.arxiv.org/src/...`、`arxiv.org/src/...` | 工具层 robots 拦截，未取得 `.tar.gz`；**但本轮证明不需要它** |
| ar5iv | `ar5iv.labs.arxiv.org/html/2610.38568`、`ar5iv.org/abs/2610.38568` | 可读，作者上标可见，机构文本不可索引 |
| 学术 API | Semantic Scholar Graph API、OpenAlex API | 未返回可用机构字段 |
| 社区 / 代码 | Hugging Face Papers、alphaXiv、Papers with Code、GitHub 仓库 / API / raw README / 组织页 | 未返回可验证机构名单或仓库内容 |
| 作者主页 | 20 位作者姓名搜索 | 多为同名研究者，拒绝以此反推 |

**方法教训**：当「机构/图表/公式」在 PDF 里以图片呈现时，继续换文本入口是无效策略；直接渲染 PDF 页面并读取图像才是正解。前五轮把这个缺口留了五轮，原因不是资源不可达，而是入口类型选错了。

**仍需说明的限定**：logo 给出的是机构名称，不含院系、实验室或城市；`^1`/`^4` 这类多重归属按署名行照录，未进一步拆分。若正式出版版本补充了 `\institute` 脚注，可再核对一次，但不影响本轮的九个编号映射。

## §29 已确认工程口径，但 GPU 成本仍是缺口

§29 现在能够把“可复现”拆成框架配置、评测链和本地训练三层。论文使用 FSDP2 与同节点 vLLM；每个窗口执行 100 次优化器更新，学习率恒定为 1e-6。每个窗口以新的优化器和调度器开始，但保留前一窗口的模型参数。每个提示做 8 条 rollout，温度为 1.0、top-p 为 1.0、回复上限 4096 token；一个生成批次含 8 个提示组，并为两个优化步骤服务。检测器每个批次计数一次，故每窗口得到 50 个不同批次和 3,200 条响应[1]。

这套口径支持两个判断。第一，训练与评测的 4096 token 不是偶然相同：训练回复截断和最终 4096 训练口径是同一个数量级，但论文报告的最终评测采用 8192，故不能直接把训练响应上限视为测试推理上限。第二，优化器在每个窗口重置，而模型参数连续保留，意味着 A-RSI 继续训练不是完全冷启动，也不等同于持续训练中的优化器状态延续；任何重复实验若沿用非默认 checkpoint 或跨窗口动量，都可能改变窗口边界上的动力学。

| §29 已确认工程项 | 原句/数值 | 对复现的含义 |
|---|---:|---|
| 并行与推理 | FSDP2 + colocated vLLM | 训练与生成基础设施需同时匹配 |
| 窗口更新 | 100 次优化器更新/窗口 | 固定窗口边界而非只固定总步数 |
| 学习率 | 1e-6，恒定 | 若沿用余弦或 warmup 即改变方法 |
| Rollout | 8/提示；温度 1.0；top-p 1.0；4096 | 采样配置是可审计变量 |
| 批次 | 8 提示组；服务 2 个优化步骤 | 生成批次和参数更新批次口径不同 |
| 检测器 | 每窗口 50 批次、3,200 响应 | 给出统计量与“臂训练次数”的分母 |
| GRPO | group-normalized advantages；clip 0.2；无 KL | 方法与 DAPO、Dr. GRPO 等改动不可混用 |
| 奖励 | λ_fmt=0.1，λ_stop=0.3，答案正确单位权重 | 格式不是无权重陪衬 |
| 评测采样 | 每题 1 个响应；温度 0.6；top-p 0.95 | 与主轨迹训练温度不同 |
| 评测代码 | 公开 MM-Zero 评测代码 | 是外部依赖，不是论文私有实现 |
| LLM 判断 | Qwen2.5-14B-Instruct | 评判器是具体模型，不是抽象流程 |

一个仍待闭合的强需求是随机种子：本轮未读到明确声明每个实验重复次数、臂的多次随机种子、生成器主种子或评测随机种子。因此不能由现有文本计算刷新决策的置信区间，也不能用公开基线与 v5 的 50.27 vs 50.03、54.25 vs 54.18 判断随机波动幅度。论文明确报告本地训练复现了三轮：v1、v2、v3 相对基础模型分别 +2.67、+4.05、+3.30 分[1]。这说明“同框架能产生正收益”不是零证据，但一次连续轨迹的三个窗口不提供独立重复估计。若评价目标是“刷新策略是否因果优于不刷新”，则报告跨种子均值、方差、窗口级收益分布和停止规则下的多重比较控制才足以闭合。

§29 还记录了三项具体工程风险：共享磁盘上的文件时间戳只有一秒分辨率且可能滞后；命令行参数必须加引号；基础端口、步长与分片数乘积必须低于 65,535。其中一个未加引号参数曾使深度反馈在某实验中失效[1]。这些是真实的“隐式实验条件”，其重要性高于普通 README 提示：它们表明同一命令在 shell 解析、端口空间和文件系统时钟下可能执行不同逻辑。论文还称每个被接受的窗口后保存 checkpoint；这是本轮可确认的频率，但没有披露保存格式、最大保留数、磁盘空间和恢复语义。GPU 型号、节点数、累计 GPU 小时数、渲染器名称及日志格式本轮均未取得，故不应编造成本数字。

![A-RSI 替换池按固定族比例配置](/data/workspace/dr:261038568/fig_1_替换池构成.png)
*图 1：预先构造的随机替换池按固定族比例配置，几何任务占近半。数据来源：A-RSI §27.2 [1]*

图 1 的含义不是“几何任务最适合刷新”，而是替换池的组成在训练前已固定：194 几何、131 图表、54 表格、21 计数。这个固定族混合使替换池具有可比的生成分布，但也意味着所有随机刷新共享同一个预注册的任务族比例。若把族比例作为后续调优变量，必须重新定义刷新策略和对照。

## §27 将候选生成、合格筛查和池构造严格分层

§27.1 显示模板由基模型从几何、图表、表格和计数的种子任务类型生成。模型产出可复用的问题结构及其可执行实现；每个模板 τ 包含参数采样、图像/内容渲染、问题构造和答案计算程序。模板库 𝒯 在 GRPO 训练开始前固定[1]。这一点强化而非削弱闭环判断：模型参与生成模板库，但训练时不会继续更新该库。任务实例由模板采样，而不是每次重新生成模板族。

“固定模板库”与“自适应刷新”并不矛盾。前者限制可生成的任务空间，后者决定在该空间内何时替换池、如何选择难度层级。若后续发现模型在模板实例上提升而模板实现或答案程序有缺陷，缺陷本身可能是泛化边界；由于模板已冻结，实验结果不能外推为模板空间之外的可生成性。每个生成器既渲染图像，也构造问题和答案，故同一程序可检查生成结果是否可解与答案是否一致[1]。

§27.2 给出生成—检查—入库的完整口径：生成器在继续实验前运行一次，以构造 16,000 任务水库；通过构造检查后剩余 14,482 个合格候选。这个差额本身就是 A-RSI 抗噪声设计的一部分。生成器实现自己的检查，另外再拒绝歧义或无效问题，并通过新鲜度和污染筛查决定合格候选能否进入水库[1]。因此“16,000”不能写成“训练池规模”“通过率 100%”或“评测集等价任务数”。它是一次离线生成规模，14,482 是合格水库规模；实际训练池还要从这些候选中按族混合和固定比例画取。

两条随机替换池预先准备且任务不共享，任务族构成为几何 194、图表 131、表格 54、计数 21，合计 400 任务。其设计含义是：随机替换对照不是临时从模板重新采样，而是预先冻结的 400 任务替换池；因此随机刷新和自适应刷新可以在同一水库、同一族混合下比较。它仍然不是完全随机化实验，因为论文正文未披露对“从水库抽哪些 400 任务”做独立重抽和跨臂重复。

§27.4 的“诊断难度阶梯”不是四条，而是六条：两条多跳几何阶梯各五层，平面几何五层，图表阅读十格，指代多跳三层，计数三层[1]。每条阶梯把相关任务从易到难排序。在 StS_t 下，一条多跳几何阶梯的通过率随层级单调下降，tier 1–5 分别为 .94、.57、.32、.14、.07[1]。该单调下降支持了“层级确实编码难度”这一诊断用途，但它不能单独证明阶梯外所有任务难度关系，也不能证明训练收益按相同幅度跨层级传递。

![多跳几何阶梯通过率随难度单调下降](/data/workspace/dr:261038568/fig_2_难度阶梯通过率.png)
*图 2：在 StSₜ 下，多跳几何阶梯通过率随难度层级从 0.94 单调降至 0.07。数据来源：A-RSI §27.4 [1]*

图 2 与单纯看主平均 57.77→61.05 的意义不同：它把性能变化拆到诊断层，使“模型在哪些任务上已饱和、哪些任务仍具信息量”可被观察。若模型在最高层近乎随机，而中低层已接近饱和，则继续保留整池的边际信息会下降；这正是训练日志触发刷新的条件来源。

六条阶梯的 held-out 设置按策略分层。Frontier 与 Periodic 的 frontier 是各阶梯中 held-out 通过率不超过 70% 的最易层级；Continuous 在每个窗口重新测量通过率，当通过率达到至少 80% 时上升一层、不超过 20% 时下降一层，否则不变[1]。因此“held-out”并非所有实验都采用同一固定切分，而是不同控制器依据不同时间窗和阈值更新难度指针。这样的设置适合持续训练诊断，却要求把窗口级测量误差写入控制器状态：低样本层的通过率估计不稳定时，80%/20% 阈值可能放大抖动。

§26 的四条 ladder-control 运行有相同首窗数据和 4096 token 种子分数，分别为 54.74、55.27、54.45、54.03，范围 1.25，样本标准差 0.52[1]。该结果回应了“统计噪声”担忧的一小部分：它给出同一刷新控制框架下四条运行的离散度。但它不是主结果基线与自适应策略之间的多种子独立重复；也不能直接推算 8192 token 下 58.14 与 59.60 差 1.46 分的 p 值。由此得到的新判断是：四条 ladder-control 提供的是控制器离散度，而不是完整 arm-level 统计闭合。

## §14 与 §17 把闭环审计推进到日志、不变量与形式检查

§14 的控制器重放采用离线训练日志。论文重算 28 个独立训练日志中的 38 张控制器收据；共享窗口复用对应日志。重建的优势与信号计数和记录值一致[1]。同时，论文保持已观测 rollout 固定，指出这一刷新取决于辅助奖励变化是否进入信号；这是那些观测的确定性重放，而不是“只用正确性反馈重新训练策略”的预测[1]。

这里最需要避免的概念混用是“replay”。它不意味着离线日志保证训练结果因果正确，也不意味着策略没有利用污染或数据泄漏；它只意味着在同一观测与同一实现下，控制器会再次产生与原始运行一致的决策与收据。若训练日志已被截断、奖励计算、文件时间戳或命令解析异常污染，重放会忠实地复现错误。重放因此是一致性证据，不是污染排除证据。

独立答案检查补了一道不同的审计。两条 Qwen 随机替换池各有 800 任务；其训练 parquet ID、标准答案/解值与图像哈希同所选水库记录一致，parquet 哈希与训练收据一致。对 mv、ref、ca、tab、sc 族，独立求解器在 508/508 任务上一致；199 个 ga 和 93 个 hr 任务未在该检查中独立求解[1]。这一结果强化了数据身份链，却没有证明 508 之外所有答案都正确，也没有把未独立求解任务判为错误。正确解读应是“在这些可重算类型上数据身份和答案一致”，而不是“所有 800 任务均独立重算成功”。

§17 的四项机器检查属性分别是：在固定系数下，当 C∈{0,1}、F∈[0,1]、T∈[−1,0] 时，单位正确奖励至少以 0.6 高于零正确；当当前池存在 j≥nmin>ℓ 个被接受窗口时，滞后比较仍停留在同一池内；对有效难度指针与 [0,1] 内探测率，更新停留在阶梯内且最多移动一步；若每个后续池都在累计历史与 held-out 之外抽取，则后续池与该历史、held-out 及彼此互不相交[1]。

这四项属性分别保护奖励排序、池内刷新比较、难度指针移动和跨池无重叠。其意义在于，A-RSI 不再只依赖端到端分数证明没有“乱更新”：Z3 对属性否定返回不可满足，说明在给定变量域和形式编码下，违反属性不存在可行解。但属性是否覆盖实现中所有整数类型、浮点误差、超时和状态机分支，仍需实现层穷举与人工规范审查。

| 检查层级 | 已确认规模 | 能证明 | 不能证明 |
|---|---:|---|---|
| 控制器收据重放 | 28 日志、38 收据 | 优势与信号计数记录可复算 | 污染、因果增益、跨种子稳定性 |
| 训练数据身份 | 2×800 任务 | parquet ID、答案、图像哈希与收据一致 | 所有类型答案正确 |
| 独立求解一致性 | 508/508 | 五类任务答案重算一致 | ga、hr 之外的全部正确性 |
| Z3 属性 | 4 项 | 形式规范无可行反例 | 实现与规范逐行一致、浮点等价 |
| 实现层测试 | 321,605 情形、11,935 组合、38 收据 | 检测器与控制器通过有限穷举 | 未穷举输入与未来代码版本正确 |

§17 的实施规模是生产检测器在 321,605 个阈值和初始化情形中匹配指定规则，包含两条精度边界上全部整数信号计数对；难度控制器通过 11,935 个有效指针/探测计数组合，38 张被接受窗口收据全部复现[1]。321,605 是规则实现测试量，不是训练样本数、生成任务数或证明搜索空间。它与 §14 的 38 张收据同源但不同层：前者检查每对输入下规则分支，后者检查完整运行中的历史状态。

## §32 的定性证据指向视觉事实与计算链，而不只是格式

§32 从八个主结果基准再选十个有利案例，其中六个为 Qwen3-VL-8B-Instruct、四个为 MiMo-VL-7B-SFT，使用同一比较阶段，并在相同 8192 token 评测限制下比较公开基模型权重 S0 与最终刷新权重 S32[1]。本轮一手抓取完整呈现 C1–C4，未能完整读取 C5–C10；因此现有证据不能声称已穷举全部十个案例，只能把四个可见案例的因果归因写出来。

C1（ChartQA #627）的前后差异不是“答案格式更规范”：两版都正确读取标签，变化在于哪些类别属于所请求的总和[1]。C2（SCEMQA-MC #652）保留电路解释，修正的是部件级计算[1]。C3（MATH-Vision #585）在正确视觉定位后，同一简单代数得到正确答案[1]。C4（MATH-Vision #2555）中总面积公式已可由基模型得到，刷新后的变化在阴影块视觉计数[1]。四例共同支持“至少部分收益来自视觉事实、类别归并、部件计算或视觉计数”，而非只来自停止方式、引号或输出模板。

但不能把 C1–C4 升级为总体机制证明。样本是“十个有利案例”，明确属于精选集，没有展示随机样本、失败样本或格式退化样本。论文当前可见一手文本没有完整给出 C5–C10，故不能统计十个案例的归因分布。定性证据的合理权重是：它反驳“所有分数提升都能由格式奖励解释”，但不提供 P(推理变强|刷新) 的无偏估计。

## arXiv 元数据：Subjects 已闭合，版本与许可仍部分缺口

用户提供的 abs 页一手文本已给出 Subjects: Artificial Intelligence (cs.AI)、DOI 10.48550/arXiv.2610.38568、v1 提交时间 Wed, 28 Oct 2026 10:03:42 UTC、Full-text links 含 TeX Source。本轮把 Subjects、DOI 与 v1 提交时间视为**已闭合**。arXiv HTML 入口 `https://arxiv.org/html/2610.38568v1` 可访问，但本轮可用连接没有成功展开完整版本历史 JSON；因此“是否存在 v2”仍是待核对，不能由 v1 页面 URL 自动断言只有一版。

Comments、Journal-ref、License 和 “Which authors of this paper are endorsers?”本轮均未从可读取页面取得原句。ar5iv、arXiv API 和 OpenAlex 等可用连接没有提供相应字段。故本报告的规范写法是：Comments 为空/未知；Journal-ref 为空/未知；License 未知；endorsers 答案未知。不可把预印本通常的 arXiv 非独占许可或 Creative Commons 条款倒灌为论文已声明的 License。

arXiv API 入口 `http://export.arxiv.org/api/query?id_list=2610.38568&max_results=1` 在工具层受 robots 拦截，因此本轮未能取得 API XML。OpenAlex API 与 Semantic Scholar API 均未取得可解析的机构字段。OpenReview、PML 或会议 venue 的检索也没有返回将本 arXiv 编号绑定到接收论文的一手页面，故 venue 为待核对。这里必须区分“arXiv 预印本页面未提供”与“作者没有投稿”：当前证据只支持前者。

## 参考文献：论文原文可给标题，不能无依据编号

论文相关工作的正式标题可通过正文 References 一手确认如下。这里的“论文原文给出”表示本轮从 arXiv HTML 正文提取；“arXiv 核实”只用于本次成功打开 abs 页的条目。未逐一打开 abs 页的条目不伪称为二手核实，统一标为“待核对”。

| 方法 | 论文原文给出的正式标题 | 论文作者/年份 | 正式编号 | 本论文引用原文 |
|---|---|---|---|---|
| Absolute Zero | Absolute zero: Reinforced self-play reasoning with zero data | Zhao et al., 2025 | [20] | arXiv:2505.03335 |
| DAPO | DAPO: An open-source LLM reinforcement learning system at scale | Yu et al., 2025 | [21] | arXiv:2503.14476 |
| DeepSeekMath | DeepSeekMath: Pushing the limits of mathematical reasoning in open language models | Shao et al., 2024 | [22] | arXiv:2402.03300 |
| DeepSeek-R1 | DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning | DeepSeek-AI et al., 2025 | [23] | Nature, 645:633–638 |
| Reasoning Gym | Reasoning gym: Reasoning environments for reinforcement learning with verifiable rewards | Stojanovski et al., 2025 | [24] | NeurIPS Datasets and Benchmarks |
| SynLogic | SynLogic: Synthesizing verifiable reasoning data at scale for learning logical reasoning and beyond | Liu et al., 2025a | [25] | arXiv:2505.19641 |
| Procgen | Leveraging procedural generation to benchmark reinforcement learning | Cobbe et al., 2019 | [26] | arXiv:1912.01588 |
| MM-Zero | MM-zero: Self-evolving multi-model vision language models from zero data | Li et al., 2026 | [27] | arXiv:2603.09206 |
| Vision-Zero | Vision-Zero: Scalable VLM self-improvement via strategic gamified self-play | Wang et al., 2026 | [28] | ICLR 2026 |
| ThinkLite-VL | SoTA with less: MCTS-guided sample selection for data-efficient visual reasoning self-improvement | Wang et al., 2025a | [29] | NeurIPS 2025 |

R-Zero 在论文正文被写为“Self-evolving reasoning LLM from zero data”（Huang et al., 2026），Absolute Zero 的规范标题则包含“Reinforced self-play”。两者不是同一工作，不能因“Zero”命名相近而合并。Dr. GRPO 在正文仅以“Dr. GRPO analyzes response-length bias”形式出现，本轮未取得其完整参考文献条目、正式编号和标题，因此列为待核对。L1 的一手正文标题为“L1: Controlling how long a reasoning model thinks with reinforcement learning”（Liu et al., 2025b），编号待核对。Reasoning Gym、SynLogic、Procgen、MM-Zero、Vision-Zero、ThinkLite-VL、Absolute Zero、DAPO、DeepSeekMath/GRPO 与 DeepSeek-R1 的标题已有一手原文支持。

本轮成功核实的 abs 页包括 Absolute Zero 的 arXiv:2505.03335、DAPO 的 arXiv:2503.14476、DeepSeekMath 的 arXiv:2402.03300 和 SynLogic 的 arXiv:2505.19641；搜索结果也确认 MM-Zero 的 arXiv:2603.09206。其余条目未取得可审计 abs 页 XML 或 HTML，故不伪造 arXiv 编号、年份和正式标题。DeepSeek-R1 的正式标题与其 Nature 卷页已由论文 References 原文确认，但本表为跨引用一致性保留 arXiv 编号列。

## 项目仓库与社区反馈：不能把“入口失败”写成“确认未开源”

`seerray-lab/a-rsi` 是本轮需要验证的首要仓库入口。arXiv HTML 正文、可用论文文本与 Hugging Face 论文页本轮均未返回项目页 URL；GitHub 仓库页、API、README raw 链接与组织页均未能读取可用内容。因此结论只能是“仓库是否真实存在、代码是否放出本轮未证实”，不能写成“作者没有开源”。

若后续要完成这一项，应按顺序检查：GitHub 仓库是否返回 200/404、默认分支与 commit 时间、README、LICENSE、环境文件、生成器代码、训练脚本、parquet/日志格式、checkpoint 保存逻辑和评测脚本版本。仅凭 README 存在，也不足以证明与论文 4096/8192、ε=1e-9、14,482 候选和四条 ladder-control 完全对应；必须与仓库 commit hash、提交日期和论文版本号交叉。

社区层面，本轮未找到可验证的作者回复、官方勘误、OpenReview/会议接收公告或复现 57.77→61.05 的独立报告。alphaXiv 页面返回平台内部错误，Hugging Face Daily Papers 与 Papers with Code 入口未返回评论或复现数据。网络上确实存在大量 2026 年 RSI 综述和“自进化可能过拟合/统计不足”的讨论，但这些文章没有指向 arXiv:2610.38568 的作者回复或本论文实验，不能作为对本论文的社区质疑。

“每条臂只训练一次”仍是方法审计中的关键问题，但本轮没有发现作者正面回应，也没有找到独立复现者报告。现有证据只支持两个较弱结论：四条 ladder-control 运行展示同框架下 4096 条件下的离散度；本地三次继续训练展示 +2.67、+4.05、+3.30 的正收益[1]。两者都不能替代对自适应刷新主臂的跨随机种子重复。若目标是发表级统计闭合，建议至少补充：每臂独立种子数、随机种子清单、窗口级收益与置信区间、刷新次数分布、按基准和模板族分层的标准误、以及控制多重比较后的效应量。

## 本轮对既有结论的修正、强化、新增与遗留

**本轮新发现。** §27 明确把 16,000 与 14,482 分为生成量与合格量，替换池是预先构造且两条池不共享的 400 任务；六条诊断阶梯有不同的 held-out/窗口化难度指针规则；§26 四条 ladder-control 给出范围 1.25、样本标准差 0.52[1]。§14 与 §17 说明离线日志重放不是重新训练，检测器在 321,605 个情形中匹配规则，控制器在 11,935 个组合中通过检查，38 张收据全部复现[1]。§29 公开了 FSDP2、colocated vLLM、100 更新/窗口、1e-6 恒定学习率、clip 0.2、无 KL、奖励系数和评测代码依赖[1]。§32 的 C1–C4 把至少部分收益指向视觉类别归并、电路计算、视觉定位与视觉计数[1]。

**被强化的既有结论。** “训练 4096 / 评测 8192”不再只是参数表结论：§29 显示训练 rollout 与最终评测使用不同采样温度、top-p 和截断配置，前者是训练采样上限，后者是主评测口径[1]。刷新触发依赖训练日志而非基准分数：§14 显示检测器只比较同一池内已记录信号，且刷新由不同提示信号下降支持[1]。系统纠缠建模中“答案、池、收据”的审计链得到加强：parquet ID、答案、图像哈希和 parquet 哈希能够交叉验证，但这仍不是对所有任务族和所有错误类型的完备证明。

**因本轮证据需要修正的表述。** 之前若把“16,000”直接称为训练候选合格数或训练池规模，应改为“16,000 为离线生成量，14,482 为通过检查后的合格候选量”。若把“控制器重放”理解为重训策略或离线日志预测反事实，应改为“固定已观测 rollout 的确定性重算”。若把“独立检查 508/508”扩展为“全部 800 任务独立求解”，应缩回“五类共 508 个任务一致，ga 199 个与 hr 93 个任务未在该检查中独立求解”。若把六条难度阶梯概括为四条，应改为六条，其中 §26 四条 ladder-control 是实验运行，不是阶梯总数。

**仍无法闭合（校订后）。** `.tar.gz` 中的 `\institute` 原文（机构名称本身已由 PDF 署名页 logo 一手确认，无需此项）、v2 是否存在、Comments/Journal-ref/License/endorsers、OpenReview/PML 或会议 venue、跨种子重复估计、GPU 型号与累计小时、checkpoint 保留策略、渲染器名称、完整随机种子、评测脚本 commit 版本、`seerray-lab/a-rsi` 是否真实存在及代码是否放出、C5–C10 的完整文本与失败案例、作者回复与独立复现均未取得。**已闭合**：编号 1–9 机构全称（一手图像）、Subjects、DOI、v1 提交时间。

## 使用报告时的限制

本报告的时间边界是 arXiv v1 公开文本。所有“未证实”都指本轮自动抓取未取得，并不否定作者后续上传 v2、补充 TeX 或开放代码。机构名已由 PDF 署名页 logo 一手确认，可用于署名归属，但**不含院系、实验室或城市**，且多重上标（如 `^1,4`）按署名行照录、未进一步拆分；若正式出版版本补充 `\institute` 脚注，可再交叉核对一次。机构名不应用于机构排名或通讯责任判断。

本报告不把社区 RSI 讨论移植为对 A-RSI 的评论，也不把“四条 ladder-control 运行”“本地三次训练”解释为统计显著性。最重要的复核动作是**独立跨种子重复**（解决“每条臂只训练一次”与刷新收益方差）；v5 的功效分析已量化其必要性。数据文件可下载：[本轮已确认实验数据](/data/workspace/dr:261038568/本轮已确认实验数据.csv)。

## URL 尝试状态清单

| 序号 | URL | 状态 | 成功内容或失败原因 |
|---:|---|---|---|
| 1 | https://export.arxiv.org/e-print/2610.38568 | 失败 | 工具层 robots 协议禁止抓取 |
| 2 | https://export.arxiv.org/src/2610.38568 | 失败 | 工具层 robots 协议禁止抓取 |
| 3 | https://arxiv.org/e-print/2610.38568v1 | 失败 | 工具层 robots 协议禁止抓取 |
| 4 | https://www.arxiv.org/src/2610.38568v1 | 失败 | 工具层 robots 协议禁止抓取 |
| 5 | https://arxiv.org/src/2610.38568v1 | 失败 | 工具层 robots 协议禁止抓取 |
| 6 | https://arxiv.org/html/2610.38568v1 | 成功 | 取得论文正文、目录、章节与参考文献原文 |
| 7 | https://ar5iv.labs.arxiv.org/html/2610.38568 | 部分成功 | 取得作者索引与目录片段；未展开 1–9 机构文本 |
| 8 | https://ar5iv.org/abs/2610.38568 | 部分成功 | 取得作者/摘要；机构字段未取得 |
| 9 | https://api.semanticscholar.org/graph/v1/paper/ARXIV:2610.38568?fields=authors,title,externalIds,venue,year,abstract | 失败 | 未返回可读取内容或机构字段 |
| 10 | https://api.openalex.org/works/https://doi.org/10.48550/arXiv.2610.38568 | 失败 | 可用连接未返回可解析机构/版本 JSON |
| 11 | https://huggingface.co/papers/2610.38568 | 失败 | 可用连接未返回项目页/评论/机构 |
| 12 | https://www.alphaxiv.org/overview/2610.38568 | 失败 | 平台返回内部错误，未加载论文页 |
| 13 | https://paperswithcode.com/paper/a-rsi-adaptive-task-refresh-for-zero-data | 失败 | 可用连接未取得论文/代码/机构信息 |
| 14 | https://github.com/seerray-lab/a-rsi | 失败 | 可用连接未取得仓库内容或 HTTP 状态 |
| 15 | https://api.github.com/repos/seerray-lab/a-rsi | 失败 | 可用连接未取得 JSON 元数据 |
| 16 | https://raw.githubusercontent.com/seerray-lab/a-rsi/main/README.md | 失败 | 未返回 README；不能据此断言仓库不存在 |
| 17 | https://github.com/seerray-lab | 失败 | 可用连接未取得组织页内容 |
| 18 | http://export.arxiv.org/api/query?id_list=2610.38568&max_results=1 | 失败 | 工具层 robots 协议禁止抓取 |
| 19 | https://arxiv.org/abs/2610.38568 | 成功 | 取得标题、摘要及公开日期页面片段 |
| 20 | https://arxiv.org/search/?query=A-RSI:+Adaptive+Task+Refresh+for+Zero-Data+Multimodal+Self-Improvement&searchtype=all | 失败 | 工具层 robots 协议禁止抓取 |

## 引用来源

[1] https://arxiv.org/html/2610.38568v1
> “We run the generators once before the continuation experiments to build the 16,000-task reservoir … leaving 14,482 eligible candidates.”

[2] https://arxiv.org/html/2610.38568v1
> “Z3 checks the negation of each of the following properties and returns unsatisfiable.”

[3] https://arxiv.org/html/2610.38568v1
> “We recompute 38 controller receipts from 28 distinct training logs.”

[4] https://arxiv.org/html/2610.38568v1
> “Shared windows reuse their corresponding log. Reconstructed advantages and signal counts agree with the recorded values.”

[5] https://arxiv.org/html/2610.38568v1
> “This is a deterministic replay of those observations, not a prediction of a policy retrained with only correctness feedback.”

[6] https://arxiv.org/html/2610.38568v1
> “Training uses FSDP2 and colocated vLLM, with 100 optimizer updates per window and a constant learning rate of 10^{-6}.”

[7] https://arxiv.org/html/2610.38568v1
> “Published base and v5 scores reproduce (50.27 against 50.03, and 54.25 against 54.18).”

[8] https://arxiv.org/html/2610.38568v1
> “Local training reproduces three rounds (v1 +2.67, v2 +4.05, v3 +3.30 over base).”

[9] https://arxiv.org/html/2610.38568v1
> “For diagnosis we organize tasks into six controlled ladders.”

[10] https://arxiv.org/html/2610.38568v1
> “Each ladder orders related tasks from easy to hard.”

[11] https://arxiv.org/html/2610.38568v1
> “Four ladder-control runs with identical first-window data and seed score 54.74, 55.27, 54.45, 54.03 at 4096 tokens (range 1.25, sample sd 0.52).”

[12] https://arxiv.org/html/2610.38568v1
> “We select ten additional favorable examples from eight of the main-result benchmarks.”

[13] https://arxiv.org/html/2610.38568v1
> “The correction is which categories belong in the requested total.”

[14] https://arxiv.org/html/2610.38568v1
> “The circuit interpretation is retained while the component-level calculation is repaired.”

[15] https://arxiv.org/html/2610.38568v1
> “Correct visual grounding makes the same simple algebra produce the right answer.”

[16] https://arxiv.org/html/2610.38568v1
> “The correction concerns the visual count; the total-area formula was already available to the base.”

[17] https://arxiv.org/html/2610.38568v1
> “The production detector matches the specified rule in 321,605 threshold and initialization cases.”

[18] https://arxiv.org/html/2610.38568v1
> “The difficulty controller passes 11,935 valid pointer/probe-count combinations, and all 38 accepted-window receipts reproduce.”

[19] https://arxiv.org/html/2610.38568v1
> “Given seed task types in geometry, charts, tables, and counting, the base model generates reusable problem structures and their executable implementations.”

[20] https://arxiv.org/html/2610.38568v1
> “Each generator uses the sampled instance both to render the image and to construct the question and answer.”

[21] https://arxiv.org/abs/2610.38568
> “A-RSI: Adaptive Task Refresh for Zero-Data Multimodal Self-Improvement.”

[22] https://arxiv.org/html/2610.38568v1
> “Family mix and vocabulary. Each replacement pool contains 194 geometry, 131 chart, 54 table, and 21 counting tasks.”

[23] https://arxiv.org/html/2610.38568v1
> “The two random replacement pools are prepared in advance and share no tasks.”

[24] https://arxiv.org/html/2610.38568v1
> “At StS_t, the pass rate falls monotonically with tier, for example .94, .57, .32, .14, and .07 from tier 1 to 5 on one multi-hop ladder.”

[25] https://arxiv.org/html/2610.38568v1
> “File timestamps on the shared disk have a one-second resolution and can lag.”
