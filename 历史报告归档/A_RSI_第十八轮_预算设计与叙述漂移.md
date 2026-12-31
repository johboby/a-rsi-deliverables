# A-RSI 第十八轮：预算设计与叙述漂移

> **性质**：不再往协议里加门和分支，而是回头审「第十七轮自己写进去的执行流程能不能真的跑」。零训练算力；不改冻结预注册，不产生任何真实训练或评测结果。
> **一句话**：查出一个会卡住真跑的**循环依赖**，并第一次做**减法**——删一条不可执行的判定、把两张表并成一张、把双维选档降成单维。
> **配套**：`a_rsi_prototype/results/v18/`（metrics / amendment / protocol / abs 快照 / canonical / 三图 / 看板）、`narrative_lint_v18.py`、`a_rsi_p2_run/`（已修订）；根目录 `A_RSI_统一执行协议.json` 更新为 **v18 当前有效版**。
> **留痕**：v1–v17 工程文件、历史 JSON、`prereg_v10.json`（`dfe29ca653d5d60b`）、`prereg_p2.json`（`85fa3ded8fbbf9ac`）均不改写。

---

## 摘要

| | 发现 | 严重度 | 后果 |
|---|---|---|---|
| **R1** | Phase 0 判定 δ_true 是循环依赖 | high | 冻结配置里 Phase 0 只产出 σ/ρ/τ；δ 唯一来源 v8 原型被预注册禁止作先验 → **该执行步骤不可执行** |
| **R2** | δ_design 才是预算主控变量 | high | δ_design 0→0.085 使 n ×2.9，与 σ 维度 ×2.85 相当；s≈0.4635 需 **550 臂/策略 × 6 = 3,300 次训练**，不是 1,200 |
| **R3** | `p2_config.phases` 三处漏改 | high | v17 改了 README 却没同步配置里同一句话；V22 管不到 JSON 字符串里的内嵌数字 |
| **R4** | 叙述元数字缺分类 | medium | 历史数字与当前值并存无标签，无法区分留痕与漂移 |
| **R5** | abs 页元数据三分类 | medium | `Loading...` 是客户端动态占位符，此前混作「未取得证据」 |

**查了但没问题**：TOST power 对 `|δ_true|` 的单调性（170 点网格）、`n(0,σ)` 与 `n(0.0942,σ)` 对 v15/协议数字的逐位复现（σ 须用未取整 CI 上界）、两个冻结 hash 未变、V22 的 13 组契约仍 consistent。

---

## 一、R1　Phase 0 判定 δ_true 不可执行

### 1.1 三份文件里的同一句话

v17 协议 `still_pending_decisions[6]` 写：「Phase 0 实测后确认 δ_true 是否非零（决定按 67/191 还是 243/692 选档）」；README L109 写：「若 Phase 0 后认定 δ_true 非零，C 档 200 臂和 C+ 档 400 臂都不够」；`p2_config.phases[1].gate` 写：「δ_true≈0.0942→C+ 400」。

### 1.2 但按冻结配置，Phase 0 不产出 δ

`phases[0].gate` 只回填 `prior_tau_over_se / rho_policy / sigma_train_measured`；`r6_cohort = independent_r6` 是 σ 估计队列（Q.3 四种子 plateau check 那一族），不是 A-RSI − Fixed-5 的效应量测量。

δ 的唯一观测值 **0.0942** 来自 `results/v8/metrics_v8.json` 的原型层 E25，而 `prereg_p2.json` 的冻结项自己写着「禁止用 v8 原型 CI 或 ρ≈0.999451 作先验」，第十六轮 G3 也判定「v8 原型 sd 与真实栈 sd_diff 差 52.7 倍，属两个 DGP 混用」。

> **判定 δ_true 既没有数据来源，又被预注册禁止使用现有来源。** 若强行让 Phase 0 顺便测 δ，它就从「独立 σ 队列」变成内部 pilot，第十三轮 C3 已指出同一批臂既估 σ 又读终点会扰动 type I error（须 blinded SSR 或另开独立队列）——等于再加一层，不是简化。

### 1.3 处置：改成看数据前拍板的设计情景

- **删除** v17 旧文 `still_pending_decisions[6]` 的「Phase 0 实测后确认 δ_true」（第 17 轮历史表述）；
- 新增 `δ_design = δ_min / 2 = 0.085`，**纯由 δ_min 派生、零外部数据、非先验、非效应量估计**，列为**最高优先级待拍板项**；
- 档位按 `n* = n(δ_design, σ_CI_upper)` **单点**决定，拍板后不得据主实验数据切换；
- Phase 0 显式写 `produces` / `produces_delta=false` / `must_not_do` 三字段；
- v8 的 0.0942 降级为**敏感性对照**，不作先验、不作判据。

> 一个值得记下的插曲：本轮审查代码第一版用 `json.dumps(ph0)` 粗扫判断「Phase 0 是否产出 δ」，把 `must_not_do` 里的「不判定 δ_true」误判成产出 δ。**禁止声明不是产出声明**——判据也得看语义，不能只看字符串。

---

## 二、R2　δ_design 才是预算主控变量

`n(δ_true, σ)` = 达到 80% TOST power 所需每臂样本量（δ_min=0.17、z=2.926405、R6=73 的 σ CI 上界传播）：

| δ_design | s≤0.2626（上界 0.3138） | s≈0.4635（上界 0.5538） | s≥1.7282（上界 2.065） |
|---:|---:|---:|---:|
| **0**（TOST 标称乐观点） | **67** | **191** | 2,536 |
| **0.085 = δ_min/2**（推荐） | **194** | **550** | 7,323 |
| 0.0942（v8 原型，**仅对照**） | 243 | 692 | 9,209 |
| 0.10 | 285 | 811 | 10,798 |
| 0.16 | 13,962 | 39,715 | >200,000 |

**两条轴同等重要**：σ 上界从 0.3138→0.5538（×1.77）使 `n(0)` ×2.85；δ_design 从 0→0.085 使 n ×2.9。前十七轮把注意力几乎全放在「R6 降 σ」，δ_design 却藏在待拍板清单里、还被错挂到 Phase 0。

**单调性 ⇒ 做减法**：TOST 拒绝区间 `(−Δ+z·se, Δ−z·se)` 对称且单峰，δ_hat~N(δ_true, se²) 为位置族，中心外移时落入概率单调不增（170 点网格数值验证为真）。因此

```
max(n(0,σ), n(δ_design,σ)) = n(δ_design,σ)
```

**不需要在 Phase 0 判定 δ_true，双维选档直接降成单维。** v17 的表 A（σ 情景）+ 表 B（δ_true 敏感性）合并成上面一张曲面表。

**成本要直说**：若拍板 δ_design=0.085，s≈0.4635 需 550 臂/策略 × 6 = **3,300 次完整训练**；用 v8 的 0.0942 对照则 692 × 6 = 4,152 次。只有 δ_design=0（TOST 标称 power 的乐观点）才是 191 ≤ 200 ≈ 1,146 次。`n=191` 不是错，只是**乐观**；第十七轮 F2 把它标成「可交付」才是问题。

**待拍板优先级已变**：δ_design 现在排第一（决定 191 还是 550/692 臂），高于原来的「档位」与「先验 DGP」。

---

## 三、R3　G1 家族第三次变体：字符串字段里的内嵌数字

第十七轮改了 README 的 Phase 1 表格，却漏改 `p2_config.json` 里同一句话：

| 位置 | 旧文 | 应为 |
|---|---|---|
| `phases[1].gate` | v17 旧文：`δ_true≈0.0942→C+ 400` | 550 / 692，且 δ_design 不作档位 |
| `phases[3].name` | v17 旧文：`固定序列 + TOST + 第四分支分析` | 五判定分支（v17 F4） |
| `phases[3].gate` | v17 旧文：`V18/V19/V20 三项 lint 全过` | V18–V24 |

**根因**：`consistency_v17.py` 的 13 组数字契约只比对 JSON 的**数值字段**；`phases[].gate` 这种自然语言字符串里的内嵌数字完全不在契约内。

把三次失误排起来很有意思：**G1 丢的是 δ 的 CI → F1 丢的是结论的适用路径 → R3 丢的是同一句话的跨文件同步**。同一个根因（结论复制时丢上下文）的三种形态。

**处置**：

- 三处全修；`run_p2.py --plan` 重生成 `run_plan.json`（否则漏改会从配置传到派生产物）；
- 新增 **V23 叙述漂移 lint**：`.md` 与 `.json` 的**字符串值**一起扫，分 `canonical`（与协议一致）/ `historical`（带轮次标签的留痕）/ `drift`（无标签且冲突，阻断）；
- **P20 pre-flight** 把「当前有效 JSON 的 `current` 漂移为 0」变成启动硬约束；P20 同时扫传入配置对象自身，反事实能精确命中。

修订前 `current` 命中 5 处 → 修订后 **0**；`frozen`（预注册，禁止改写）3 处与 `historical`（v1–v17 修订、v15 tier_matrix 数据表）2 处保留留痕。

---

## 四、R4　叙述元数字分类

总览卡、原型 README 里 `759 项`、`899 项`、`20 条 lint`、`16 条 pre-flight` 等历史值与当前值并存，没有显式标签。`narrative_lint_v18.py` 的 `canonical` 从**当前有效协议 JSON + 根目录 .md 计数动态读取**（不依赖自检输出，避免循环），只管**带量词的元数字**——第一版粗扫裸整数，把 §12、日期、Table 13、1,922/1,927 全误报成 drift（54 处），修正后归零。

自检总数是随轮次变动的元数字，不由 lint 管；由总览卡显式标注「第 N 轮」归入 historical。

---

## 五、R5　abs 页元数据三分类

用户本轮提供的 abs 页里，`References & Citations: Loading...`、`BibTeX formatted citation × loading...`、`Data provided by:` 后空白、`Author / Venue / Institution / Topic` 折叠控件、`Which authors are endorsers?` 查询入口——这些是**客户端脚本尚未渲染的动态占位符**。此前把三者混作「未取得证据」，其实既不是「字段为空」，也不是「链接不存在」。

| 分类 | 内容 |
|---|---|
| **resolved** | arXiv:2610.38568、标题、20 位作者全名、`From: Youxing Li Rick`、`Wed 28 Oct 2026 10:03:42 UTC`、`13,832 KB`、v1、`cs.AI`、DOI `10.48550/arXiv.2610.38568`、PDF / HTML(experimental) / TeX Source、摘要 `57.77→61.05 with 800 fresh tasks` |
| **dynamic_placeholder** ★ | 上述 Loading / BibTeX loading / 动态填充位 / 折叠控件 / 查询入口 → **不判空、不作否定性断言** |
| **not_obtained** | `view license` 目标页、TeX Source 内容（robots 拒绝）、Audio Summary 内容、endorsers 名单、DataCite API 记录、venue / v2 / 项目仓库代码（`Code coming soon`）、论文 License 字段、主训练臂 σ_train |

顺带厘清 **`config_lock.py` 的边界**：143 条定义为 PDF 正文 / Table / Appendix 的**一手事实**；书目页的提交时间戳、文件大小、动态控件不属此列，收进 `A_RSI_abs页元数据快照.json`，避免把「外部书目元数据」与「论文内事实」混为同一可信层级。

另：abs 页 `57.77 → 61.05` 舍入 Δ=3.28 与 Table 16 的 **+3.27** 是既有 resolved 条目，**不是新勘误**。

---

## 六、协议 v18：统计契约仍零变更

`A_RSI_统一执行协议.json` 升级为 **v18 当前有效版**：合并 9 份、20 条 pre-flight、24 条 lint、5 判定分支、G3/G_eq 双门、`budget_design`、`phase0_contract`、abs 快照索引。

**关键约束**：P2 预注册已冻结，升级协议版本不能让它失效。`assert_statistical_contract_unchanged()` 逐字段比对 v17 快照的 **15 项**，`diffs=0`：

> δ_min=0.17、主对比 `A-RSI − Fixed-5`、固定序列、TOST z=2.926405、90%/95% CI 五判定分支、α 方案、停跑条件、C1–C6 全部未改。**δ_design 只影响样本量预算，不改任何拒绝域或 α 分配**；它是执行层参数，不是检验参数、不是先验、不是效应量估计。

因此 `prereg_p2.json` 不改写、hash `85fa3ded8fbbf9ac` 不变；`prereg_v10.json` hash `dfe29ca653d5d60b` 不变。修订以独立 `A_RSI_预算设计修订.json` 留痕，逐字段声明对冻结检验项影响为零。

**pre-flight 反事实**：v17 时态配置喂进 20 条 → `noncompliant`，精确命中 `P19`（δ_design 来源 / Phase 0 隔离）与 `P20`（叙述同步）；v18 配置 → `compliant 20/20`。v17 的 18 条基础检查仍全过。

---

## 七、改进清单

| 编号 | 改动 | 文件 |
|---|---|---|
| B1 | 删不可执行的 Phase 0 判定；δ_design 看数据前拍板（最高优先级） | 协议 v18 / `p2_config.json` / README |
| B2 | `n(δ,σ)` 预算曲面 + 单调性 `max` 规则，双维降单维 | `audit_v18.py` / README 表 |
| B3 | 修 `phases` 三处、重生成 `run_plan.json`、V23 lint + P20 | `p2_config.json` / `narrative_lint_v18.py` / `protocol_v18.py` |
| B4 | canonical 动态读取、三分类 lint | `narrative_lint_v18.py` |
| B5 | abs 快照三分类 + config_lock 边界 | `A_RSI_abs页元数据快照.json` |
| B6 | 协议 v18：20 pre-flight / 24 lint / 零变更断言 | `main_v18.py` / 根协议 |

**做减法清单**（前十七轮一直在加，这是第一次净减少）：删 1 条不可执行待拍板项、两表并一表、双维降单维、修 3 处漏改并重生成派生产物。

---

## 八、限定与边界

- 全部为**审查、解析结论与协议设计**，**未重跑训练**；P2 `runs/` 仍为空、`run_manifest.json` 未生成，dry-run 全部 `SYNTHETIC_PLACEHOLDER`。
- ρ 未实测前用 ρ=0；σ 三情景来自 Q.3 plateau check，不是主训练臂终点方差；δ_min 基准须看数据前写死且与 σ_eval 同源。
- **δ_design 是设计情景，不是对真实 δ 的估计**；等效性 ≠ 选时无用；G3 ≠ G_eq；验收 C1–C6 ≠ 承认主增益；`n≥207` 时不得声称两终点互斥、FWER 不叠加。
- δ_design 取 δ_min/2 是**设计决议而非数学必然**：TOST power 在 `|δ_true|→δ_min` 时趋于 0，保守 δ_design 没有自然终点。三档（0 / 0.085 / 0.0942）必须同时报，拍板后不得看数据切换。
- v18 的零变更断言只针对**已冻结的 P2 预注册字段**；δ_design、预算曲面、P19/P20、V23/V24 属于执行层预算与审查约束，不是对冻结设计的修改。

---

## 九、工程与复跑

```bash
cd a_rsi_prototype
python consistency_v17.py          # 13 组数字契约仍 consistent
python narrative_lint_v18.py       # V23 叙述漂移 lint
python main_v18.py                 # results/v18/ + 根协议同步 v18 + 重生成 run_plan
python test_v18.py                 # 自检

cd ../a_rsi_p2_run
python preflight_p2.py             # compliant + 快照关系 + 数字契约
python dryrun_p2.py                # 五分支 / V18–V22 / se 口径警示
python test_p2_run.py
```

`main_v18.py` 从固定的 v17 快照构建，可幂等重跑（consolidates 恒为 9、判定规则恒为 5）。自检合计见 `results/v18/canonical_v18.json` 与各 `test_*.py` 实跑输出。

**下一步只剩两条路**：① 拍板 δ_design 与档位后，按 v18 协议接真实训练栈（Phase 0 先跑 ≥73 独立 R6 臂）；② 若预算不可负担，按 G_eq 如实结题为「不可测」。继续零算力加层已经没有新的可审查对象了。

*一手来源：`a_rsi_paper.pdf`、用户本轮提供的 abs 页快照、`results/v8/metrics_v8.json`、`results/v15/metrics_v15.json`、`results/v17/protocol_v17.json`、`a_rsi_p2_run/` 全量文件、`config_lock.py` 143 条事实。*
