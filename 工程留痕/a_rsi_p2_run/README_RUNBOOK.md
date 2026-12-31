# A-RSI P2 真实栈执行手册（Runbook）

> **先说清楚**：本执行包**不含任何真实训练或评测结果**。当前环境没有 Qwen3-VL-8B 权重、GPU 集群、vLLM/FSDP2、11 套多模态基准，论文仓库代码仍是 `Code coming soon`。所以「真跑」在这里落地为：**把 P2 从一份协议文档推进到「把训练脚本接上就能跑」的状态**——合规配置、冻结预注册、标准日志契约、Eq.(4) 控制器、C1–C6 审计、固定序列 + TOST + 五分支分析管线全部就位，并用明确标注的合成占位数据端到端跑通一遍。
>
> 我不会把合成数据包装成实验结果。要拿到真实数值，必须由您/集群侧提供下文 §2 的外部依赖与训练入口。

---

## 0. 五分钟看懂交付物

| 文件 | 作用 |
|---|---|
| `p2_config.json` | v16 统计契约的**唯一合规实例**：16 项 pre-flight 字段全填、6 臂清单、四阶段门、外部训练命令模板；v17 审查后新增 `decision_gates` 拆分 G3/G_eq 两条门 |
| `preflight_result.json` | `preflight_check_v16` 输出：**compliant 16/16**，带配置 hash 与冻结快照/当前快照关系 |
| `prereg_p2.json` | 看数据前冻结的预注册（9+ 条冻结项、分析计划、停跑规则、`p2_prereg_hash` 可复算） |
| `logs_schema.json` | 外部训练脚本必须遵守的日志契约：三流 `U_corr/U_ct/U_full`、C1–C6 证据、**禁止字段**（val/test/macro11 不得进刷新日志） |
| `run_p2.py` | 编排骨架：阶段门、臂/种子清单、Eq.(4) 三流控制器、契约审计、外部训练适配器 |
| `analyze_p2.py` | 分析管线：固定序列 primary + Holm secondary、TOST、**五判定分支**（v17 F4 补反向优势）、`se_basis` 口径标注（v17 F3）、V18–V22 lint |
| `dryrun/` | 端到端 dry-run 产物，**全程 SYNTHETIC**，只验证接口与分支 |
| `test_p2_run.py` | 执行包自检（60 项，v17 修订后） |

根目录 `A_RSI_统一执行协议.json` 已升级为 **v18 当前有效版**（第十八轮预算设计修订后；v17 为全案审查版）；但 **P2 预注册冻结的统计契约仍是 v16**，v17 与 v18 均对其逐字段零变更（见 `../a_rsi_prototype/results/v17/metrics_v17.json` 的 `invariant`）。本包不改动 `prereg_v10.json`（hash `dfe29ca653d5d60b`）、`prereg_p2.json`（hash `85fa3ded8fbbf9ac`）与 v1–v16 原型工程。

---

## 1. 当前状态（本回合已完成）

```bash
cd /data/workspace/a_rsi_p2_run
python preflight_p2.py     # → compliant 16/16 + 数字契约 / 快照关系
python prereg_p2.py        # → 冻结 prereg_p2.json，带 hash
python run_p2.py --plan    # → run_plan.json，18 次起步运行清单（未调用任何训练）
python dryrun_p2.py        # → dryrun/，全链路 SYNTHETIC 自检
python test_p2_run.py      # → 自检全过
```

已验证：契约审计全通过、C2 负例（注入 `val_score`）被拦下、Eq.(4) 在 `U_ct` 衰减序列上触发换池、固定序列/Holm/TOST/五分支/V18–V22 全链路可处理**真实格式**的日志。**这些是接口验证，不是 A-RSI 的实验结果。**

---

## 2. 要真跑，外部必须提供什么

| 依赖 | 说明 |
|---|---|
| `Qwen3-VL-8B-Instruct` 权重 | 论文基座 |
| `vLLM / FSDP2` | GRPO rollout 与训练 |
| 11 套基准评测脚本 | Macro11：ChartQA / MMMU / MMMU-Pro / MathVerse / MathVision / VisNumBench / MMSI / PhyX-MC / SCEMQA-MC / AI2D / DocVQA，等权均值，评测 8192 token |
| 静态程序化任务生成器 | 几何 / 图表 / 表格 / 计数四类；同一配置同时渲染图像、生成问题、**独立计算参考答案** |
| 独立重算求解器 | C1 / C5 的答案审计 |
| GPU 集群 + 调度器 | SLURM 或等价 |

训练生成上限 **4096 token**（§3.2），主表评测 **8192 token**（§26）——两个口径不能混写。

---

## 3. 外部训练脚本的接口契约

把 `p2_config.json` 的 `trainer_command` 里的 `/path/to/your/train_qwen3vl.py` 换成真实入口。它必须在每个 `out_dir` 下产出三个文件（字段见 `logs_schema.json`）：

```
runs/<arm_id>/seed_<seed>/windows.json             # 每窗口训练日志
runs/<arm_id>/seed_<seed>/eval.json                # 训练结束后的 Macro11
runs/<arm_id>/seed_<seed>/contract_evidence.json  # C1–C6 证据
```

**三条硬约束**：

1. **C2**：`windows.json` 里不得出现任何 `val_score / test_score / benchmark_score / macro11` 等字段——论文 A2 一手声明是 *without consulting validation or test scores*。刷新决策只能读训练日志。
2. **三流**：每窗口必须同时落 `U_corr`（仅 correctness）、`U_ct`（correctness+termination，Q.3 口径，**排除 format**）、`U_full`（完整奖励，仅审计），并满足 `U_corr ≤ U_ct ≤ U_full`（第十一轮定理，论文奖励量纲下成立）。控制器**只读 `U_ct`**。
3. **C1/C5**：参考答案由程序独立复算，与自洽/多数投票隔离；C5 的 `audit_scope` 不得写成「评测判官」——那是两件事。

健康门（§28）：每 100 optimizer steps 中 ≥97 正常，二次失败停跑并在 `windows.json` 写 `stop_reason`、在 `run_manifest.json` 标 `stopped=true`。**不得静默丢弃停跑臂**。

---

## 4. Phase 0–3

### Phase 0｜R6 独立队列实测 σ 与 ρ（**必须先做**）

至少 **73 条独立训练臂**（`r6_arms=73`），用 `independent_r6` 队列，不在主对照里挑种子。产出：

- `sigma_train_measured`（点估计与 95% CI 上界）
- 同 seed 配对差的 `sd` 与实测 `ρ`
- 回填 `p2_config.json` 的 `prior_tau_over_se`、`rho_policy`，**重跑 `preflight_p2.py`**

> **v18 R1 · Phase 0 不产出 δ。** 上一版 README 与协议都写过「Phase 0 实测后确认 δ_true 是否非零，决定按 67/191 还是 243/692 选档」——这条**不可执行**：冻结配置里 Phase 0 的产出清单只有 σ/ρ/τ，`independent_r6` 是 σ 估计队列；δ 的唯一观测值 0.0942 来自 v8 原型层 E25，而 `prereg_p2.json` 自己写着「禁止用 v8 原型 CI 作先验」。若强行让 Phase 0 顺便测 δ，它就变成内部 pilot，触发第十三轮 C3 的 SSR 偏倚（须 blinded / 另开独立队列）。
>
> **正确做法**：`δ_design` 在**看数据前拍板**（建议 `δ_min/2 = 0.085`，纯由 δ_min 派生、零外部数据），Phase 1 按 `n* = n(δ_design, σ_CI_upper)` 单点决定，拍板后不得据主实验数据切换。v8 的 0.0942 只作敏感性对照，不作先验、不作判据。

> 第十六轮 G3 判据：`τ/se ≪ 1` 时主实验几乎不产生信息（照搬 v8 窄先验时 200 臂只收缩 0.89%）。**如果 Phase 0 显示先验过窄，正确动作是把算力继续投 R6 降噪，而不是硬上 Phase 2**——`prereg_p2.json` 的停跑规则已把这条写死。

### Phase 1｜档位与决策门（**单维**：σ_CI_upper + 已拍板 δ_design）

δ_min=0.17、ρ 未实测前用 0、σ 用 CI 上界（不是点估计）。

> **v18 修正（R1/R2/R3）**：v17 把表拆成 A（σ 情景）与 B（δ_true 敏感性）两张，并要求 Phase 0 判定 δ_true——既循环依赖，又漏改了 `p2_config.phases` 里同一句话（仍写 `δ_true≈0.0942→C+ 400`）。本版**合并为一张预算曲面表**，并把双维降成单维。

**预算曲面 · 达到 80% TOST power 所需 n / 臂**（z=2.926405，R6=73，σ CI 上界传播）

| δ_design | s≤0.2626（上界 0.3138） | s≈0.4635（上界 0.5538） | s≥1.7282（上界 2.065） |
|---:|---:|---:|---:|
| **0**（TOST 标称乐观点） | **67** | **191** | 2,536 |
| **0.085 = δ_min/2**（推荐，纯设计派生） | **194** | **550** | 7,323 |
| 0.0942（v8 原型观测，**仅对照**） | 243 | 692 | 9,209 |

TOST power 随 `|δ_true|` 单调不增（对称拒绝区间 + 位置族正态，170 点网格数值验证为真），所以 `max(n(0,σ), n(δ_design,σ)) = n(δ_design,σ)`——**不需要在 Phase 0 判定 δ_true，双维直接降成单维**。

**δ_design 才是预算主控变量**：σ 从 0.3138→0.5538（×1.77）使 `n(0)` ×2.85；δ_design 从 0→0.085 使 n ×2.9。两者量级相当，但前十七轮几乎只盯 R6 降 σ。

**成本要直说**：
- δ_design=0、s≈0.4635 → 191 臂/策略 × 6 ≈ **1,146 次训练**（乐观标称口径）；
- δ_design=0.085、s≈0.4635 → **550 × 6 = 3,300 次**；
- δ_design=0.0942（对照）→ 692 × 6 = 4,152 次。
- `run_plan.json` 里的 `n_runs_start=18` 只是起步 seed 清单，不是最终预算。

**G3（superiority）是另一条门，阈值不可混用**：v13 的 `σ_CI_upper ≤ 0.314016` 由 δ_obs=0.0942 反解，只适用于 G3；s=0.4635 在 G3 下无解，但在 G_eq 下按上表另算。配置里的 `decision_gates` 已把两条门分别冻结，`analyze_p2.py` 报告会标注所属路径。

**档位 >206 臂时**，本配置采用 `hierarchical_fourth_branch`（不改 α、`n_eq` 保持 136、优先级冻结为 `small_but_significant`）。若改用 `split_0.025`，须在 Phase 1 重跑 preflight 并把 `n_eq` 改为 167、`n_crit` 改为 280.1。

### Phase 2｜6 臂配对训练

```bash
# 确认 trainer_command 已替换、preflight 重跑仍 compliant
python run_p2.py --execute --i-have-a-real-trainer
```

`--execute` 有两道保险：必须同时给 `--i-have-a-real-trainer`，且 `trainer_command` 里不再含 `/path/to/your/`，否则直接 BLOCK。编排脚本只负责派发与汇聚，**不加载模型权重**。

每臂跑完先过 `audit_logs()`：C1–C6 任一缺失、C2 出现禁止字段、三流不嵌套、评测不是 11 项/8192 token → 该臂结果**不得进入分析**。

### Phase 3｜分析

```bash
python analyze_p2.py --runs-dir runs --out analysis_report.json
```

固定序列：primary `A-RSI − Fixed-5` 独享 α=0.05；**仅当它显著**才依次检验 4 个 secondary（Holm）。等效性用 v15 修正后的 TOST（90%CI ⊂ ±0.17），并按 v17 五条判定规则归类（前四条与冻结的 v16 统计契约完全相同，第五条为 v17 F4 新增的反向优势）：

| 90%CI | 95%CI | 结论 |
|---|---|---|
| ⊂ (−Δ,Δ) | 含 0 | 确认性（阴性）：等效性成立 |
| ⊂ (−Δ,Δ) | 排除 0 | **确认性（小但显著）**：δ 可靠非零但 < Δ |
| ⊂ (Δ,∞) | — | 确认性（阳性） |
| ⊂ (−∞,−Δ) | — | **确认性（反向优势）**：Fixed-5 显著更优 ≥ Δ（v17 F4 新增） |
| 跨边界 | 含 0 | 不确定 |

必须同时报两个 CI 与 V18 bootstrap 结论一致比例，**禁止只报其中一个终点**；n ≥ 207 时不得声称 FWER 不叠加。

---

## 5. 验收与停跑

**验收**：`analysis_report.json` 的 `lint.all_passed == true`（V18/V19/V20 全过）、`REAL_STACK_RESULT`、所有臂契约合规、健康门记录完整。

**停跑/结题**：
- σ CI 上界 ≥ 1.7282 → G_eq No-Go，如实写「2,536 次/臂，不可测」；
- τ/se ≪ 1 且预期信息增益 <10% → 按 G3 暂缓 Phase 2；
- 健康门二次失败 → 停跑记录，不丢弃；
- C1–C6 任一缺失 → 该臂作废。

**不得宣称**（已写进预注册）：不证明检测器选时优于固定计划（`n_min=3` 与 Fixed-3 结构重合）；不把 +2.05 归因于新鲜度单独效应；不把等效性写成「选时无用」；不把原型层 δ=0.0942 / CI `[0.0835,0.105]` 当真实栈效应量。

---

## 6. 常见故障

| 现象 | 处理 |
|---|---|
| `BLOCK: preflight not compliant` | 看 `preflight_result.json` 的 `violations`；Phase 0 回填后必须重跑 |
| `BLOCK: 请先把 trainer_command 换成真实训练入口` | 改 `p2_config.json` |
| C2 违规 | 刷新日志里混进了 val/test 字段；从 `windows.json` 移除，评测分数只放 `eval.json` |
| `U_corr ≤ U_ct ≤ U_full` 失败 | 检查奖励分量记录；越界说明量纲契约被破坏，第十一轮反例适用 |
| 所有臂 sd=0 | 配对差无方差，se 无法估计 → 报「不可测」，不要硬算 p 值 |
| 结论在 90%CI 与 95%CI 之间反复 | 正常，属 v16 重叠区；按第四/第五分支归类并报 V18 一致比例 |
| `确认性` 与 `design_power<0.5` 同时出现 | **不是统计矛盾**（v17 F3）：CI 用样本 sd、power 用理论 σ_train 情景。报告以 CI 判定为准，`design_power_context` 只作设计上下文并附 `W_SE_BASIS_MISMATCH` 警示 |
| 负向大效应被标成「探索性」 | v17 F4 已修：现归「确认性（反向优势）」 |

---

## 7. 边界

本包是**执行编排与统计管线**，不是训练框架，也不产出新模型。全部 dry-run 数值为合成占位（`SYNTHETIC_PLACEHOLDER: true`），`analysis_report.json` 在 dry-run 下带 `conclusion_for_external_use: false`。ρ、σ_train 均未实测；δ_design 须看数据前拍板（当前 `PENDING_DECISION_HIGHEST_PRIORITY`）；真实 δ_true 本就不由 Phase 0 测定；δ_min 基准、先验 DGP、α 方案已按 v16 推荐默认冻结并允许在 Phase 1 前覆盖重跑；v17 审查不改动这些统计字段。

前置研究（十六轮）与全部一手事实见 `../A_RSI_研究全案.zip`；当前有效协议见 `../A_RSI_统一执行协议.json`（v18）；第十七轮全案审查见 `../A_RSI_第十七轮_全面审查与改进.md`，第十八轮执行流程审查见 `../A_RSI_第十八轮_预算设计与叙述漂移.md`。

---

## 8. v17 全面审查对本执行包的改动（2026-12-12）

| 编号 | 问题 | 改动 |
|---|---|---|
| F1 | `r6_note` 把 G3（superiority）的 `σ_CI_upper≤0.314016` 写成走 G_eq 路径的判据；v15 在 s=0.4635 下 191 ≤ 200 仍可交付 | 配置新增 `decision_gates` 拆分两条门；`r6_note` 加适用路径限定；Phase 1 表格拆成 σ 情景与 δ_true 两维 |
| F2 | 档位「可交付」只按 δ_true=0 判定，4 格在观测 δ 下 power 0.378–0.729 | README 表 A 增双口径列、新增表 B（243/692）；明确 C/C+ 在 δ_true≠0 时 power 不足 |
| F3 | `classify` 用样本 sd 造 CI、`tost_power_correct` 用理论 σ 算 power，同一报告自相矛盾 | power 降级为 `design_power_context`（标 `not_a_conclusion`），新增 `se_basis` 与 `W_SE_BASIS_MISMATCH` 警示，报告强制条款禁止并列解读 |
| F4 | `mean=-0.30` 落「探索性」而 `+0.30` 落「确认性（阳性）」 | 补第五分支「确认性（反向优势）」，V21 lint 校验 |
| F5 | 缺跨文件数字契约，G1 类误引可跨轮传播 | 新增 V22 lint 调用 `audit_v17.verify_contract()`，13 组当前有效数字可复跑断言 |
| F6 | 陈旧历史报告未标记 | 顶层 `A_RSI_迭代改进报告.md` 加作废头注；总览卡列历史文档清单 |

**未改动**（`invariant` 逐字段断言通过）：δ_min=0.17、主对比、固定序列顺序、TOST z=2.926405、α 方案、四条判定规则、停跑条件、C1–C6。因此 `prereg_p2.json` 不改写、hash `85fa3ded8fbbf9ac` 不变。

**查了但没问题**：`holm` 与标准 step-down 在 4 组 p 值上完全一致；`tost_power_correct` 实参顺序正确；Eq.(4) 同池比较正确；C2 负例拦截有效。

**配置快照**：预注册冻结时 hash `ab3345ade0677d23`；v17 审查后配置新增说明性字段，当前 hash 见 `preflight_result.json`，两者关系由 `frozen_config_hash_at_prereg` / `config_changed_since_prereg` / `statistical_fields_unchanged` 三个字段显式记录。

---

## 9. v18 修订：预算设计与叙述漂移（2026-12-12）

| 编号 | 问题 | 改动 |
|---|---|---|
| R1 | 协议待拍板项与 README 要求「Phase 0 后确认 δ_true」，但 Phase 0 产出清单不含 δ；δ 唯一来源 v8 原型被预注册禁止作先验 | 删该判定；`δ_design` 看数据前拍板（δ_min/2=0.085）；Phase 0 明确 `must_not_do` |
| R2 | δ_design 对预算的影响（×2.9）与 σ（×2.85）相当，却长期被忽略；s≈0.4635 需 550 臂而非 191 | 一张预算曲面表 + 单调性 `max` 规则，双维降单维；成本 1,146 / 3,300 / 4,152 三档全列 |
| R3 | v17 改了 README 却漏改 `p2_config.phases` 三处（C+ 400 / 第四分支 / V18-V20 三项）；V22 管不到 JSON 字符串里的内嵌数字 | 三处全修；新增 V23 叙述漂移 lint（连 JSON 字符串值一起扫，分 current / frozen / historical） |
| R4 | `759 项`、`20 条 lint` 等历史元数字与当前值并存无标签 | `narrative_lint_v18.py` 分 canonical / historical / drift 三类，只阻断 drift |
| R5 | abs 页 `Loading...` / `BibTeX loading...` 是客户端动态占位符，此前混作「未取得证据」 | `A_RSI_abs页元数据快照.json` 三分类 + config_lock 边界声明（只收 PDF 正文一手事实） |

**未改动**（`invariant` 比对 15 字段、`diffs=0`）：δ_min=0.17、主对比、固定序列、TOST z=2.926405、五判定分支、α 方案、停跑条件、C1–C6。δ_design 只影响**样本量预算**，不改任何拒绝域或 α 分配；它是执行层参数，不是检验参数、不是先验、不是效应量估计。因此 `prereg_p2.json` 不改写、hash `85fa3ded8fbbf9ac` 不变，修订以独立 amendment 留痕。

**待拍板项优先级已变**：`δ_design` 现在排第一（决定 191 还是 550/692 臂），高于原来的「档位」与「先验 DGP」。建议 `resolvability_derived_0.085` 为主基准，同时报 0 与 0.0942 两档敏感性；**拍板后不得看数据切换**。
