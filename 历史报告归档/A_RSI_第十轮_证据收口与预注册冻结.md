# A-RSI 第十轮：P0 证据收口与预注册冻结

> **性质**：`A_RSI_后续研究计划.md` 里 **P0（W1–W2）** 的实际执行结果，零训练算力。
> **一手来源**：用户提供的 `https://arxiv.org/abs/2610.38568` 页面全文；`https://arxiv.org/html/2610.38568v1`（HTML 实验版，本轮首次访问）；本地 `a_rsi_paper.pdf` 50 页（本轮逐字读 p21 References）；`https://arxiv.org/e-print/2610.38568v1`（TeX Source 入口尝试）。
> **配套**：`A_RSI_v10_预注册文档.json`（= `results/v10/prereg_v10.json`）、`A_RSI_v10_决策门预演.json`、`results/v10/plan_check_v10.json`、`A_RSI_后续研究计划_路线图.png`。
> **校订立场**：链接存在 ≠ 内容可取；「未取得证据」≠「字段为空」；Vision-Zero 的 venue 不是 A-RSI 的 venue；数据集许可不是论文许可；原型预演不是真实栈结论。

---

## 摘要：四个入口、一处勘误、一个被冻结的预注册

第九轮把「仍待核对」列了八项，其中四项在第十轮零算力地闭合了：

1. **abs 页 20 位作者展开列表**取得（此前 export abs 抓取「Authors 展开列表未显示」）；
2. **HTML 实验版可访问**，章节 1–32 完整；
3. **Vision-Zero 论文内参考文献独立条目**从 PDF p21 逐字取得——**这是勘误**：第七/九轮写「该条目仍未取得」是错的，条目一直印在 p21，只是用 URL 形式，按 arXiv 编号扫描时漏掉；
4. **TeX Source 入口存在**，但内容被 robots 拒绝，第九轮「源码入口被 robots 拦截」应精确为「入口存在、内容不可取」。

同时确认 abs 页有 `view license` / `TeX Source` / `HTML (experimental)` / `Which authors of this paper are endorsers?` 四个入口，但**链接目标与许可类型仍缺**——「入口存在」不等于「字段闭合」。

P0 的交付物是冻结的 `prereg_v10.json`（tier B、hash `dfe29ca653d5d60b`）与 `plan_check_v10.json`。决策门预演给出一个会直接改变后续行动的判断：**三种 σ 情景里只有「收窄到 CI 下界 0.2626」能通过 G3**（148 次/臂）；按 Q.3 点估计 0.4635 需 406 次/臂、按判据不通过。也就是说，R6 的 σ 实测是整份计划的总闸，不是可选优化项。

---

## 一、abs 页一手全文：四个链接入口与作者展开

用户提供的 `https://arxiv.org/abs/2610.38568` 页面全文，逐项核对：

| 字段 | 结果 | 前轮状态 → 本轮 |
|---|---|---|
| 作者 | **20 位全名展开**：Yu Liu, Youxing Li, Yuedong Tan, Zhiwei Yang, Zihan Su, Hanqi Feng, Shaojie Zhang, Libin Liao, Zihao Wan, Chenxu Wu, Cong Cao, Fangfang Yuan, Yanbing Liu, Ziheng Chen, Pei Fu, Radu Timofte, Zongwei Wu, Nicu Sebe, Barnabas Poczos, Jian Luan | export abs 抓取未显示 → **闭合** |
| 提交历史 | 仅 `[v1]`，Wed, 28 Oct 2026 10:03:42 UTC（13,832 KB）；From: Youxing Li Rick | 一致 |
| Subjects | Artificial Intelligence (cs.AI) | 一致 |
| DOI | `https://doi.org/10.48550/arXiv.2610.38568`，页面写 `arXiv-issued DOI via DataCite`，**无 `pending registration` 字样** | 与 export 搜索索引片段冲突仍在（见 §5） |
| Full-text links | `View PDF` / `HTML (experimental)` / **`TeX Source`** | TeX Source 入口存在 |
| 许可 | **`view license` 链接**，但目标 URL 与许可名称未给出 | 「未显示」→「链接存在、类型未取得」 |
| endorsers | **`Which authors of this paper are endorsers?`** 链接，具体名单未取得 | 「未取得」保持 |
| Comments / Journal-ref / 会议 venue | 未显示 | 保持「原页抓取未显示」，不判空 |

**抓取口径差异（如实记录）**：本轮用 `web_fetch` 直接抓该 abs 页，返回的是精简视图（仅标题、日期、摘要），未复现用户提供的完整文本中的链接与作者列表；**因此本节的字段以用户提供的一手全文为准**，两种抓取口径不一致这一事实本身也写进证据记录。这与第九轮 DOI 的「两种口径不一致」是同一类问题，处理方式相同：不判空、不择一断言。

---

## 二、HTML 实验版：章节 1–32 与 References 条目

首次访问 `https://arxiv.org/html/2610.38568v1`，页面可访问且含全文。

- **章节清单 1–32**：`1 Introduction`、`2 Related Work`、`3 Method` … `19 Audit: Is Our Own Gain Real?`、`20 Why Random Wins: Mechanisms` … `31 Limitations`、`32 Additional Qualitative Case Studies`。这与前八轮从 PDF 建立的 `SECTION_ALIASES` 数字/字母编号对照一致，并补齐了正文 32 章的完整目录。
- **Acknowledgments**：`"This work uses the MM-Vet dataset, licensed under CC BY-NC 4.0, solely for non-commercial academic evaluation."` —— 再次确认这是**数据集许可**，不是论文许可。
- **作者机构**：标题下只有上标编号 1–9，**没有机构名称列表**；机构全称仍由 PDF 署名页 logo 一手闭合。
- **页面级元数据**：HTML 版未显示 arXiv-issued DOI、Journal-ref、License 或 `arXiv.org perpetual` 声明。
- **References**：含 Vision-Zero 条目（下节逐字核对）。

HTML 实验版的价值在于：它把「PDF 逐页提取」之外的第二条全文入口打通了，后续 References 与章节级核对可以直接用结构化 HTML，不必依赖 PDF 换行拼接。

---

## 三、勘误：Vision-Zero 的论文内参考文献条目其实一直都在

### 3.1 逐字条目（PDF p21 与 HTML 版 References 一致）

> Qinsi Wang, Bo Liu, Tianyi Zhou, Jing Shi, Yueqian Lin, Yiran Chen, Hai Helen Li, Kun Wan, and Wentian Zhao. **Vision-Zero: Scalable VLM self-improvement via strategic gamified self-play. In International Conference on Learning Representations, 2026.** URL https://arxiv.org/abs/2509.25541.

### 3.2 前轮错在哪里

第七轮写「Vision-Zero 的编号来自外部 abs/期刊页核实，**不能回填成论文原文**」；第九轮写「A-RSI 论文 References 里的独立条目**仍未取得**」。两处都保守过度了：条目一直印在 PDF p21，只是**用 `URL https://arxiv.org/abs/2509.25541.` 形式，而非 `arXiv preprint arXiv:2509.25541` 形式**。

前轮判定依据是「PDF 里以 arXiv 编号印出的只有 13 个（含本文自己）」——本轮全文复核这 13 个编号确实成立：

`1912.01588 / 2010.03934 / 2203.14465 / 2402.03300 / 2503.14476 / 2503.20783 / 2504.09710 / 2505.03335 / 2505.14970 / 2505.19641 / 2505.22954 / 2603.09206 / 2610.38568`

**`2509.25541` 不在其中，因为它出现在 URL 里，不在 `arXiv:` 前缀后**。扫描规则与条目格式不匹配，是漏掉该条目的技术原因，不是论文没引用。

### 3.3 修正后的结论

- ✅ **已闭合**：Vision-Zero 在 A-RSI 论文 References 里有独立条目，且论文自己给出 **ICLR 2026** 与 arXiv URL。
- ⚠️ **不得混淆**：**ICLR 2026 是 Vision-Zero 的发表 venue，不是 A-RSI 的**。A-RSI 自己的会议 venue 仍未取得，继续写「原页抓取未显示」。
- 第七/九轮的「外部书目行不能回填成论文原文」这条纪律本身没错，错在**没有回头检查 PDF p21 的 URL 形式条目**；已写入勘误卡 v10。

---

## 四、TeX Source：入口存在，内容不可取

`https://arxiv.org/e-print/2610.38568v1` 返回：`该站点的 robots 协议禁止抓取，无法获取其内容`。

第九轮写的是「所有源码入口被 robots 拦截」，本轮精确化为：

| 层 | 结论 |
|---|---|
| abs 页 `TeX Source` 链接 | **存在**（用户提供的一手全文） |
| e-print 内容 | **不可取**（robots 禁止） |
| `.tex` 的 `\institute` / `\affiliation` 原文 | **仍未闭合** |

前轮「机构名称本身已由 PDF 署名页 logo 闭合」依然有效；仍待核对的是院系、实验室、城市与多重归属细分，此项继续挂账，不能因为「入口存在」就写成「源码已取得」。

---

## 五、元数据总账（第十轮后）

| 项 | 状态 | 说明 |
|---|---|---|
| 20 位作者展开列表 | ✅ 闭合 | abs 页一手全文 |
| 初始池 500 / 替换池 400、S0 vs St、+3.27 | ✅ 闭合 | 第八轮 |
| 官方项目页存在 / `Code coming soon` | ✅ 闭合 | 第九轮 |
| Table 7/8/9/10、Table 11 的 59%/80% | ✅ 闭合 | 第九轮 |
| Vision-Zero 论文内参考文献条目 + ICLR 2026 | ✅ **第十轮闭合（勘误）** | PDF p21 / HTML References |
| HTML 实验版（章节 1–32） | ✅ 第十轮闭合 | 新增全文入口 |
| 13 条 arXiv 编号扫描 | ✅ 第十轮复核 | 与第七轮一致 |
| 编号 1–9 机构全称 | ✅ 闭合（PDF 署名页 logo） | 非 `.tex` 原文 |
| `view license` 目标 URL / 许可类型 | ⚠️ 部分 | 链接存在，类型未取得 |
| endorsers 具体名单 | ⚠️ 部分 | 链接存在，名单未取得 |
| DOI 注册状态 | ⚠️ 冲突 | 用户 abs 页无 `pending registration`；export 搜索索引片段有；不择一断言 |
| `.tex` 的 `\institute` 原文 | ❌ 未闭合 | 入口存在、内容被 robots 拒绝 |
| 论文 License（非数据集许可） | ❌ 未闭合 | 仍写「原页抓取未显示」 |
| Comments / Journal-ref / **A-RSI 会议 venue** | ❌ 未闭合 | 同上；Vision-Zero 的 ICLR 2026 不得代填 |
| 项目仓库代码 | ❌ 未闭合 | `Code coming soon` |
| **主训练臂终点 σ_train** | ❌ 未闭合 | R6 待测，是计划总闸 |
| 社区独立复现 / ±λ_stop 真实训练结果 / 16k 公平对照 | ❌ 未闭合 | 论文自己 pending 或未跑 |

---

## 六、P0 交付物：冻结的预注册与决策门预演

### 6.1 `prereg_v10.json`（`A_RSI_v10_预注册文档.json`）

| 字段 | 值 |
|---|---|
| schema | `A-RSI preregistration v10 / P0 frozen, supersedes prereg_v8` |
| supersedes | `prereg_v8.json`，hash `421ef3fbd61f066e` |
| frozen_at | 2026-12-11 10:20:38 UTC+08:00 |
| **hash** | **`dfe29ca653d5d60b`**（sha256 of sorted JSON without hash，前 16 位，可复算） |
| tier | **B**（推荐起步，51 独立臂 / 复用 R1 的 A-RSI 臂则 48） |
| **start_date** | **`null`** —— 用户未拍板，不编造绝对日期；路线图用相对周 W1–W16 |
| 内容 | 六个 RQ、四道门、R1–R8 设计矩阵、功效表、三流日志契约、报告规范、Holm 与兜底、三级结论分级、五个里程碑、九条不做清单、三项待拍板 |

与 `prereg_v8.json` 的差别：v8 是「实验层」预注册（主终点 S32、Fixed-5、排除规则）；v10 是「计划层」预注册，把档位、σ 闸门、R1–R8 全矩阵、功效分层与「不可测即结题」的判据一并冻结。**v8 不被删除，作为 superseded 基线保留。**

### 6.2 `plan_check_v10.json`（`A_RSI_v10_决策门预演.json`）

由 `plan_v10.py` 从 `results/v8/metrics_v8.json` 与 `config_lock.PAPER` 生成，全部数值走 `experiments_v5.required_n`，不硬编码。

**G3 预演（本轮最有行动价值的输出）**：

| σ_train 情景 | δ=0.0942 所需 n/臂 | G3 |
|---|---:|---|
| 收窄到 CI 下界 **0.2626** | **148** | ✅ **Go** |
| Q.3 点估计 **0.4635** | **406** | ❌ No-Go |
| CI 上界 **1.7282** | **5,310** | ❌ No-Go |

功效表（双尾 α=0.05 / power=0.80 / σ_eval=0.1202）：

| δ (pp) | σ=0.2626 | σ=0.4635 | σ=1.7282 |
|---:|---:|---:|---:|
| 0.0942（Fixed-5 最乐观对比） | 148 | 406 | 5,310 |
| 0.17（§26 同权重评测差） | 46 | 125 | 1,631 |
| 0.50（§26 单次 sd） | 6 | 15 | 189 |
| 3.27（主增益） | 1 | 1 | 5 |

其余三门预演：G0 因仓库仍 `Code coming soon` 判 No-Go 但**不阻塞**；G1 在原型层（ct 口径 acc_only=0、三流单调）判 Go，真实栈待验；G2 因 v8 最大 |δ|=0.0942 < 0.17 判 No-Go，全部标探索性。

> **全部标注为预演，不是真实栈结论。** 预演的意义是把「要不要花算力」变成一个可计算的判断：只有 R6 把 σ 收窄到接近 CI 下界，C 档才可能被启动；否则按预注册明写「选时优势在当前算力下不可测」并结题。

### 6.3 工程层

- `config_lock.py` → **v10，143 条一手事实**，`validate_paper()` 新增第十轮约束（Vision-Zero 条目、20 位作者、四链接、HTML 32 章、TeX robots、13 条编号）。
- 新增 `plan_v10.py`（单一可信计划源）与 `test_v10.py`（自检：事实、功效函数、四门、hash 复算、与 v8 基线对齐、交付物存在）。
- `results/v10/` 为独立目录，`results/v8/` 及其余 v1–v7 结果未改动。

---

## 七、勘误表（第十轮新增）

| 早期表述 | 出处 | 修正 |
|---|---|---|
| 「A-RSI 论文 References 里 Vision-Zero 的独立条目仍未取得」 | 第七 / 九轮 | **错**。PDF p21 逐字在册（ICLR 2026 + arXiv URL），因用 URL 形式而非 `arXiv:` 前缀被编号扫描漏掉 |
| 「所有源码入口被 robots 拦截」 | 第九轮 | 精确为「abs 页 TeX Source **入口存在**，e-print **内容不可取**」 |
| 「export abs 抓取 Authors 展开列表未显示」 | 第九轮 | 用户提供的 abs 页全文给出 20 位全名 → **闭合**；两种抓取口径不一致如实记录 |
| 「论文 License 字段未显示」 | 第一至九轮 | 升级为「`view license` **链接存在**，目标 URL / 许可类型未取得」；仍不判空、不用 MM-Vet 数据集许可代替 |
| 「Vision-Zero 无独立书目行」 | 第七 / 八轮 | 外部书目行第九轮已取得；**论文内条目第十轮闭合**，且论文自报 ICLR 2026（是 Vision-Zero 的 venue） |
| 「附录/章节只到 31/32」 | 第八轮 | HTML 实验版确认正文 **1–32** 章完整目录 |

**被强化**：§23 ✗ 清单、Appendix U 固定窗口对照缺口、§31 每臂一次、Q.3 σ 锚定、v8 E27「排除 format 会翻转 Eq.(4) 主导分支」、v8 E25「等预算可分离但 Holm 后 0/5 显著」、v8 E26「时机主效应 = 0」、项目页 `What it does not show`。

---

## 八、对后续计划的影响

1. **P0 完成**，M0 交付齐备：预注册 v10、证据收口备忘录（本文）、档位决策单（B 档推荐）。G0 判 No-Go 但不阻塞，按纪律「实现相关结论标注『代码未公开，实现未核对』」继续。
2. **R6 的优先级进一步上升**：G3 预演显示点估计 0.4635 直接 No-Go，只有 σ 收窄到 ~0.26 才可能启动 C 档；σ 实测从「重要」变成「决定整份计划是确证还是结题」。
3. **RQ3 的三流口径现在有第二条全文入口**（HTML 版）可交叉核对 Q.3 描述，不必只依赖 PDF。
4. **仍待拍板三件事不变**：档位（推荐 B）、实际启动日（`start_date = null`）、交付形态（Word/PPT、是否建里程碑/仓库跟踪）。启动日一旦给出，需用 `plan_v10.py` 重跑并**重算 hash**，把相对周换成绝对日期。

---

## 九、来源与限定

- **一手**：用户提供的 arXiv abs 页全文；`https://arxiv.org/html/2610.38568v1`；本地 `a_rsi_paper.pdf` 50 页（本轮逐字读 p21）；`https://arxiv.org/e-print/2610.38568v1`（robots 拒绝）；第九轮已核实的 `https://seerray-lab.github.io/A-RSI` 与 export abs。
- **工程产物**：`results/v10/prereg_v10.json`、`results/v10/plan_check_v10.json`、`results/v8/metrics_v8.json`、`config_lock.py`（143 条）、`plan_v10.py`、`test_v10.py`。
- **限定**：本节所有「决策门预演」来自 v8 解析原型与功效公式，**不是真实栈结果**；Q.3 四种子是 plateau check，不是主训练臂终点方差；MM-Vet 的 CC BY-NC 4.0 是数据集许可；Vision-Zero 的 ICLR 2026 不是 A-RSI 的 venue；`view license` 链接存在不等于许可类型已知。
