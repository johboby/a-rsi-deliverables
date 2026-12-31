# A-RSI 第十七轮：全面审查与改进

> **性质**：把十六轮研究 + P2 真实栈执行包当**一个系统**做横切体检。零训练算力；不改冻结预注册，不产生任何真实训练或评测结果。
> **问法**：不再往清单里加一个局部发现，而是问三件事——(甲) 跨文件、跨轮的「当前有效数字」有没有互相矛盾？(乙) 统计结论的**适用条件**在复制过程中有没有丢失？(丙) 有没有自动化守门器能防止第十六轮 G1 那样的引用链错误重演？
> **配套**：`a_rsi_prototype/results/v17/`（metrics / amendment / protocol / 三张图 / 离线看板）、`consistency_v17.py`（独立 CLI）、`a_rsi_p2_run/`（已修订的执行包）；根目录 `A_RSI_统一执行协议.json` 更新为 **v17 当前有效版**，`A_RSI_全面审查与改进修订.json` 为本次修订。
> **留痕**：v1–v16 工程文件、历史 JSON、`prereg_v10.json`（hash `dfe29ca653d5d60b`）、`prereg_p2.json`（hash `85fa3ded8fbbf9ac`）均不改写。

---

## 摘要

**六项发现，其中四项是当前有效工程里的真实缺陷（不是措辞问题）。**

| | 发现 | 严重度 | 后果 |
|---|---|---|---|
| **F1** | 跨门口径串用 | high | `p2_config.r6_note` 把 **G3 superiority** 的 `σ_CI_upper ≤ 0.314016` 写成走 **G_eq 等效性** 路径的判据；实际 s=0.4635 下 G_eq 的 191 ≤ 200 仍可交付 |
| **F2** | 档位 `verdict` 只看 `δ_true=0` | high | v15 `tier_matrix` 4 个「可交付」格子在观测 δ=0.0942 下 power 仅 **0.378–0.729** |
| **F3** | 分析管线 se 口径混用 | high | `classify` 用样本 sd 造 CI、`tost_power_correct` 用理论 σ 算 power，同一份 dry-run 报告里「确认性」与 `power=0` 同时成立 |
| **F4** | 方向性遗漏 | medium | `mean=-0.30`（Fixed-5 显著更优）落「探索性」，`+0.30` 却落「确认性（阳性）」 |
| **F5** | 缺跨文件数字契约 | high | `config_lock.py` 143 条只覆盖论文一手事实，协议级数字无自动断言——这正是 G1 跨三轮误引的根因 |
| **F6** | 陈旧文档未标记 | low | 第二轮 `A_RSI_迭代改进报告.md`（含已校正的 +3.28）每次都打包进全案 |

**查了但没问题（诚实记录）**：`holm` 与标准 Holm step-down 在 4 组 p 值上 `p_holm`/`reject` 完全一致；`tost_power_correct` 在 P2 的实参顺序正确；Eq.(4) 同池内 `w` vs `w−2` 比较正确；C2 负例（注入 `val_score`）拦截有效；冻结 hash 四处引用一致。

---

## 一、F1　两条决策门的阈值被串用（最重要）

### 1.1 一手口径

v13 `r6_refinement` 给出：`σ_CI_upper ≤ 0.314016` 时 200 臂预算允许，s=0.2626 需 73 臂、s=0.30 需 966 臂、s=0.4635 无解。
v15 `conservative_tost` 给出：R6=73 时 `n_conservative = 67 / 191 / 2,536`，且 s=0.4635 的 191 标 `within_200: true`。

这两个结论看起来矛盾，其实是**两条不同的路径**：

| | G3 superiority | G_eq TOST 等效性 |
|---|---|---|
| 终点 | 确认性（阳性）：优势 ≥ δ_min | 确认性（阴性）：\|δ\| < δ_min |
| **δ 分母** | **δ_obs = 0.0942** | **δ_min = 0.17** |
| z | `z_{1−α/2}+z_{1−β} = 2.801585` | `z_{1−α}+z_{1−β/2} = 2.926405` |
| s=0.4635、R6=73 | σ 上界 0.5538 → n≈**568 > 200，无解** | n=**191 ≤ 200，可交付** |

`0.314016` 可以逐位反解出来：`σ² = 200·δ_obs²/(2·z_sup²) − σ_eval²` → `σ = 0.31402`。**它天生绑定 δ_obs=0.0942**，与 δ_min=0.17 的 TOST 路径无关。

### 1.2 配置里的错误

`p2_config.json` 原 `r6_note` 写：「73 臂是使 σ CI 上界 ≤0.314016 的下界（s=0.2626 情景）；若实测 s≥0.314016，任何档位无解，按 **G_eq** 结题为不可测」——把 G3 的阈值安到了 G_eq 头上。而 Phase 1 表格实际按 G_eq 的 67/191/2,536 选档。

**这正是第十六轮 G1 那类失误的变体**：G1 丢的是 δ 的 CI，F1 丢的是结论的**适用路径与 δ 口径**。

> 一个值得记下的插曲：本轮审查代码第一版自己先踩了这个坑——用 δ_min=0.17 去算 G3 的 n，得到「s=0.4635 仍 ≤200」的假象，正是 F1 批评的串用。按一手口径改回 δ_obs=0.0942 后才与 v13 对上。**审查别人口径时，先确认自己的分母。**

### 1.3 处置

- `p2_config.json` 新增 `decision_gates`，分别冻结 G3（阈值 0.314016、δ_obs=0.0942）与 G_eq（191/67/2,536、δ_min=0.17），并各带 `do_not_apply_to`。
- `r6_note` 标注两条门的适用路径。
- `analyze_p2.py` 报告输出所属门限表。
- **P17 pre-flight** 断言两条门不得互相引用阈值。

---

## 二、F2　档位「可交付」只按 δ_true=0 判定

v15 `tier_matrix` 的 `verdict` 阈值约为 `power_dt0 ≥ 0.8`。但第十五轮 E2 自己写过「代入观测 δ 后等效性 power 掉到 0.365，等效性不是稳拿的阴性结论」，协议也给了 `n_for_80pct = {67, 243, 191, 692}`。

| 档位 | 臂数 | s | power(δ=0) | power(δ=0.0942) | 原 verdict |
|---|---:|---:|---:|---:|---|
| B+ | 99 | 0.2626 | 0.9445 | **0.4769** | 可交付 |
| C | 200 | 0.2626 | 0.9994 | **0.7294** | 可交付 |
| C | 200 | 0.4635 | 0.8245 | **0.3780** | 可交付 |
| C+ | 400 | 0.4635 | 0.9906 | **0.5974** | 可交付 |

**4 个格子**在观测 δ 下都不到 80%。README 原 Phase 1 表格把这个 verdict 照抄成档位推荐，会直接误导算力决策：C 档 1,200 次训练在 δ_true≠0 时 power 只有 0.378。

**处置**：README 拆成**表 A**（σ 情景 × 双口径 verdict）与**表 B**（δ_true≠0 时达到 80% power 所需 n：243 / 692）；明确「若 Phase 0 后认定 δ_true 非零，C 200 与 C+ 400 都不够」。协议 v17 写入 `n_for_80pct_dual_verdict`。顺带修掉原表把 `δ_true≈0.0942` 与 σ 情景并列成同一列的**维度错配**——243/692 与 67/191/2,536 本就不是同一族数字。

---

## 三、F3　分析管线内部的 se 口径混用

`analyze_p2.py` 里：

- `classify()` 用**样本配对差 sd / √n**（t 分位数，df=n−1）构造 90%/95% CI；
- `tost_power_correct(0.17, 0.4635, n, |mean|)` 用**理论 σ_train 情景**（正态分位数）算 power。

dry-run 的合成日志 sd≈0.000252，于是同一份报告里同时出现 `确认性（小但显著）` 与 `tost_power_at_observed_delta = 0.0`。这虽被 `SYNTHETIC` 标注盖住，但**缺陷是结构性的**：真实栈里 R6 实测 σ 与样本 sd 也可能不一致，同样会触发。

**处置**：

- power 字段改名为 `design_power_context`，带 `basis`（理论 σ_train 情景）与 `not_a_conclusion: true`；
- `classify` 返回 `se_basis`（样本 sd / t 分位数）；
- 新增 `W_SE_BASIS_MISMATCH` 警示：当 CI 判「确认性」而设计 power<0.5 时，明确写出「这不是统计矛盾，而是两个 se 口径不同；报告以 CI 判定为准」；
- 报告强制条款加「`design_power_context` 只作设计上下文，不得与 CI 判定并列作结论」；
- **P18 pre-flight** 断言 CI 与 power 的 basis 必须分别标注。

---

## 四、F4　方向性遗漏

primary 是**双尾** t 检验，但判定规则只写了正向优势：

```
classify(+0.30, 0.02) → 确认性（阳性）：优势 ≥ δ_min
classify(-0.30, 0.02) → 探索性：显著非零但 90%CI 跨等效边界   ← 无格可放
```

负向 ≥δ_min 意味着 **Fixed-5 显著更优**，这是一个有明确方向的确认性结论，不该被塞进「探索性」。

**处置**：补第五判定分支 `90%CI ⊂ (−∞,−Δ) → 确认性（反向优势）`，新增 `negative_ge_delta_min` 字段与 **V21 lint**。dry-run 单元测试从 5 例扩到 6 例，全部覆盖。

**重要**：第五分支只新增负向大效应的**归类**，不改任何拒绝域、α 分配或已冻结的四条规则——见第六节零变更断言。

---

## 五、F5　把引用链变成可复跑断言（G1 的根因）

`config_lock.py` 自称「单一可信参数源」，但 143 条全是**论文一手事实**（§/Table/附录），不含 δ CI、z_TOST、`n_crit`、`n_conservative`、配置/预注册 hash 这些**协议级数字**。第十六轮 G1 的 `[0.0752, 0.1130]` 能跨 v13/v14/v15 三轮传播，根因就是没有任何自动断言把「一手记录 → 协议 → 报告 → 执行包」串起来。

**处置**：新建 `consistency_v17.py`（独立 CLI，亦可 `--json`），定义 **13 组当前有效数字契约**，每组含 `value / first_hand / mirrors / void`：

| 组 | 内容 | 断言 |
|---|---|---|
| D01 | δ 一手 CI `[0.0835, 0.105]` | v8 一手 / 根协议 / P2 配置三者一致；`[0.0752,0.1130]` 作废 |
| D02 | TOST z = 2.926405 | 协议 `z_basis`；2.486475 作废 |
| D03 | TOST n = 136 | v15 与协议一致；99 作废 |
| D04 | 保守 n = 67/191/2,536 | v15 与协议一致；49/138/1,831 作废 |
| D05 | 互斥临界 206.19 / 207 | v16 与协议一致 |
| D06 | `n_for_80pct` = 67/243/191/692 | README 修订后拆维度 |
| D07 | sd 比值 52.7 | v16 一致 |
| D08 | 冻结 hash | 四处引用一致 |
| D09 | P2 配置 hash | **冻结快照 + 当前快照 + 关系断言**（见下） |
| D10 | P2 预注册 hash | 不改写 |
| D11 | δ_min = 0.17 | 协议 H0 / P2 配置 / 分析代码三处一致 |
| D12 | config_lock 143 条 | 范围声明（不含协议级数字） |
| D13 | 主增益 +3.27 | abs 页 3.28 为舍入值，非勘误 |

**D09 的处理值得单说**：v17 审查给配置新增了 `decision_gates` 等说明性字段，配置 hash 必然从 `ab3345ade0677d23` 变成 `37249e55ea797016`。但 `prereg_p2.json` 是**看数据前冻结**的，指向旧快照。我们没有偷偷改写预注册，而是让 `preflight_result.json` 显式记录三个字段：

```
frozen_config_hash_at_prereg : ab3345ade0677d23
config_sha256_16             : 37249e55ea797016
config_changed_since_prereg  : true
statistical_fields_unchanged : true   (12 个统计字段逐项断言)
```

并给 `prereg_p2.py` 加**冻结保护**：重算 hash 不同时拒绝覆盖，提示改用 amendment 文件。这样「配置变了」与「统计契约没变」两件事都能被机器验证。

**V22 lint** 让 P2 分析报告在产出时自动调用 `verify_contract()`，不一致就判 lint 失败。以后任何一轮改了当前有效数字却没同步所有 mirrors，这里当场报 `INCONSISTENT`。

---

## 六、协议 v17：统计契约对 P2 预注册零变更

`A_RSI_统一执行协议.json` 升级为 **v17 当前有效版**，合并 8 份文件、18 条 pre-flight、22 条 lint、5 条判定规则、两条独立决策门。

**关键约束**：P2 预注册 `prereg_p2.json` 已经冻结，升级协议版本不能让它失效。因此 v17 用 `assert_statistical_contract_unchanged()` 逐字段比对 v16 快照：

```
比对字段 10 个 → diffs = 0 → status = unchanged → p2_prereg_still_valid = true
```

未改动：`δ_min=0.17`、主对比 `A-RSI − Fixed-5`、固定序列顺序、TOST z=2.926405、α 方案 `hierarchical_fourth_branch`、四条判定规则、停跑条件、C1–C6 系统契约。第五分支只是新增归类，不改变任何拒绝域或 α 分配。

因此 **`prereg_p2.json` 不改写、hash `85fa3ded8fbbf9ac` 不变**；冻结的 `prereg_v10.json` hash `dfe29ca653d5d60b` 也不变。

版本语义分开写清：P2 报告里 `statistical_protocol_version = "v16"`（冻结的统计契约）、`audit_version = "v17"`（审查守门器）。

---

## 七、F6 与全案索引收口

- `A_RSI_迭代改进报告.md`（第二轮）与 `A_RSI_深度研究报告.md`（第一轮）加**作废头注**，注明 +3.28 已校正为 +3.27、当前有效口径以总览卡与 v17 协议为准；协议 v17 写入 `historical_documents_not_current` 清单。
- 总览卡升级到十七轮，新增「历史文档不计入当前有效口径」与 P2 执行态索引。
- `preflight_result.json` 现在同时记录冻结快照/当前快照/统计零漂移/数字契约状态。

---

## 八、改进清单

| 编号 | 改动 | 文件 |
|---|---|---|
| A1 | 全案数字契约（13 组、可复跑 CLI） | `consistency_v17.py` / `audit_v17.py` |
| A2 | 五分支、`se_basis`、`design_power_context`、`W_SE_BASIS_MISMATCH`、V21/V22 | `a_rsi_p2_run/analyze_p2.py` |
| A3 | 拆 G3/G_eq 两条门、`r6_note` 加适用路径、冻结保护 | `a_rsi_p2_run/p2_config.json` / `prereg_p2.py` |
| A4 | Phase 1 拆表 A/B、双口径 verdict、v17 审查小节 | `a_rsi_p2_run/README_RUNBOOK.md` |
| A5 | 协议 v17：18 pre-flight / 22 lint / 零变更断言 | `protocol_v17.py` / `main_v17.py` |
| A6 | 陈旧文档作废头注 + 总览卡清单 | 顶层两份历史报告 |

**pre-flight 反事实检验**：把 v16 配置喂进 18 条 → `noncompliant`，精确命中 `P17/P18`；v17 配置 → `compliant 18/18`。v16 的 16 条管不到跨门阈值串用与 se 口径混用。

---

## 九、限定与边界

- 全部为**审查、解析结论、Monte Carlo 与协议设计**，**未重跑训练**；P2 执行包 `runs/` 仍为空、`run_manifest.json` 未生成，dry-run 全部为 `SYNTHETIC_PLACEHOLDER`。
- ρ 未实测前用 ρ=0；σ 三情景来自 Q.3 plateau check，不是主训练臂终点方差；δ_min 基准须看数据前写死，且与 σ_eval 同源（结论只写「测量分辨率基准下等效」）。
- **等效性 ≠ 选时无用**；**G3 ≠ G_eq**；验收 C1–C6 ≠ 承认主增益；`n≥207` 时不得声称两终点互斥、FWER 不叠加。
- v17 相对 v16 的统计契约零变更只针对**已冻结的 P2 预注册字段**；第五分支、双门隔离、se 口径标注属于新增归类与审查约束，不是对冻结设计的修改。
- v13–v15 的 TOST 数字仍由 v15 作废；δ CI 与互斥性适用范围由 v16 修正；v1–v16 工程文件与历史自检断言保留留痕（仅 `test_v15.py` / `test_v16.py` 的版本断言放宽为区间，验证的是同步机制而非数字口径）。

---

## 十、工程与复跑

```bash
cd a_rsi_prototype
python consistency_v17.py          # 13 组数字契约，人类可读
python consistency_v17.py --json   # 机器可读
python main_v17.py                 # results/v17/ + 根协议同步为 v17
python test_v17.py                 # 61 项

cd ../a_rsi_p2_run
python preflight_p2.py             # compliant 16/16 + 快照关系 + 数字契约
python dryrun_p2.py                # 五分支 / V18–V22 / se 口径警示
python test_p2_run.py              # 60 项
```

原型自检 899 项 + v17 61 项 + P2 执行包 60 项 = **1,020 项全过**。`main_v17.py` 从固定的 v16 快照构建，可幂等重跑（consolidates 恒为 8、判定规则恒为 5）。

*一手来源：`a_rsi_paper.pdf` 50 页、`results/v8/metrics_v8.json`、`results/v15/metrics_v15.json`、`results/v16/metrics_v16.json`、`A_RSI_统一执行协议.json`（v16 快照）、`a_rsi_p2_run/` 全量文件、`config_lock.py` 143 条事实。*
