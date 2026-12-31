# A-RSI 可运行轻量原型（v10 计划层 + P1 + v12/v13/v14/v15/v16/v17/v18 统计与协议层）

针对 arXiv:2610.38568《A-RSI: Adaptive Task Refresh for Zero-Data Multimodal Self-Improvement》的**机制级复现原型**。v2 把论文自承的局限变成可测量的消融实验；v3 把 §20 系统级纠缠建进学习者；v4 把一手口径（训练 4096 / 评测 8192、ε=1e-9、§28 健康门、§26 噪声）建进模型；v5 把 v4 的「下一步清单」变成可运行实验——重复训练臂功效分析、预登记兜底口径、双口径分叉、双预算 U_w、可测量半衰期估计器，并闭合了编号 1–9 机构映射；v6 从 PDF 逐字补读正文 §6/§7 与 Appendix F/G，把论文自己点名的固定窗口对照与标为 pending 的终止系数分叉补成可运行实验；v7 把 50 页 PDF 全部逐页提取，锚定 σ_train 并定位 n_min=3 的结构性识别缺陷；v8 首次核实官方项目页，把四条下一步跑成等预算对照、2×2×2 分解、第三流与可冻结预注册；v10 是**计划层**（无新训练实验）：`plan_v10.py` 生成冻结的 `prereg_v10.json` 与 `plan_check_v10.json`；**P1 阶段**（`main_p1_v10.py`）把三流日志校验、嵌套定理与越界反例、G1 判据修订、Appendix B 报告 lint、Appendix F/G 审计管线落成可运行对象；**第十二轮**（`main_v12.py`）对冻结预注册的统计层做压力测试；**第十三轮**（`main_v13.py`）再查功效层，把 post-hoc power、多重性位置、SSR 偏倚与 TOST 等效性落成可复算对象，并第一次给出**阴性结论预注册**；**第十四轮**（`main_v14.py`）把 5 份文件收敛成**统一执行协议 v14**、闭合决策流并审出最后一个口径循环，**第十五轮**（`main_v15.py`）用 40 万次 Monte Carlo 抓出 TOST 公式的 β/2 勘误、重算全部数字并把防线前移为 12 条 pre-flight，**第十六轮**（`main_v16.py`）回头查引用链与论文自承诺：δ CI 跨三轮误引、互斥性临界 n=206.19、先验不可迁移、abs 页 7 条契约对齐，均零训练算力。

**v1–P1 的主流程与结果完全未被改动**（冻结的 `prereg_v10.json` hash 不变），P1 新增模块写在 `results/v10/p1/`，第十二轮写在 `results/v12/`，第十三轮写在 `results/v13/`，第十四轮写在 `results/v14/`，第十五轮写在 `results/v15/`，第十六轮写在 `results/v16/`。`config_lock.py` 是单一可信参数源（**143 条**一手事实 + 机构/作者映射）。

## 它是什么、不是什么

| | 本原型 | 论文原文 |
|---|---|---|
| 模型 | 解析式 `Learner`（技能状态向量） | Qwen3-VL-8B-Instruct、MiMo-VL-7B-SFT |
| 训练 | 窗口级 rollout 仿真（每题 8 条） | GRPO，FSDP2 + vLLM，每窗口 100 次更新 |
| 任务 | PIL 渲染的 4 类程序化多模态题 | 冻结模型编写程序库 + 16,000 题储备 |
| 评测 | 11 项「模拟基准」等权均值，起点校准到 57.77 | 11 套真实多模态基准，22,042 道测试题 |
| 结论 | 控制器动力学、审计动作、消融因果是否自洽 | 报告 57.77 → 61.05 的实测结果 |

**不要拿本原型的分数当论文结果。** 它回答的是：Eq.4 的刷新规则在「零优势 → U_w 衰减 → 换池 → 信号回升」这条链上是否成立、增益里有多少只是「按时交卷」、以及论文自承的那些「没证明」在可控环境里究竟能不能被证明。

## 快速开始

```bash
cd a_rsi_prototype
python test_prototype.py          # 54 项自检
python main.py                    # 10 配对种子 × 15 臂，产出 results/
python main.py --seeds 5          # 快速跑
python main.py --skip-multiseed   # 只复现 v1 单次结果
python verify_section20.py        # 第三轮：检验论文 §20「随机为何赢」机制（负结果）
python test_v3.py                 # 47 项自检
python main_v3.py                 # 第四轮：产出 results/v3/
python test_v4.py                 # 61 项自检
python main_v4.py                 # 产出 results/v4/
python test_v5.py                 # 67 项自检
python main_v5.py                 # 产出 results/v5/
python test_v6.py                 # 65 项自检
python test_v7.py                 # 69 项自检
python test_v8.py                 # 68 项自检
python test_v10.py                # 67 项自检（计划层）
python test_p1_v10.py             # 67 项自检（P1 阶段）
python test_v12.py                # 60 项自检（第十二轮统计层）
python test_v13.py                # 65 项自检（第十三轮功效层）
python test_v14.py                # 69 项自检（第十四轮统一协议，历史口径）
python test_v15.py                # 69 项自检（第十五轮勘误）
python test_v16.py                # 71 项自检（第十六轮）
python test_v17.py                # 61 项自检（第十七轮）
python test_v18.py                # 82 项自检（第十八轮，当前有效口径）
python consistency_v17.py         # 13 组全案数字契约，独立 CLI
python narrative_lint_v18.py      # V23 叙述漂移 lint，独立 CLI
python main_v6.py                 # 产出 results/v6/
python main_v7.py                 # 产出 results/v7/
python main_v8.py                 # 产出 results/v8/
python main_v8.py --seeds 4       # 快速跑
python plan_v10.py                # 产出 results/v10/（预注册 + 决策门预演）
python main_p1_v10.py             # 产出 results/v10/p1/（三流 / 定理 / 审计 / lint）
python main_v12.py                # 产出 results/v12/（σ 上界 / 前沿 / 配对功效 / P2 预演）
python main_v13.py                # 产出 results/v13/（MDE / TOST / 阴性预注册）
python main_v14.py                # 产出 results/v14/（统一协议 / 口径循环 / 档位矩阵）
python main_v15.py                # 产出 results/v15/ + 根目录协议同步为 v15
python main_v16.py                # 产出 results/v16/ + 根目录协议同步为 v16
python main_v17.py                # 产出 results/v17/ + 根目录协议同步为 v17
python main_v18.py                # 产出 results/v18/ + 根目录协议同步为 v18 + 重生成 run_plan
python config_lock.py             # 一手参数自检 + 噪声分级示例
```

依赖：`Pillow`、`matplotlib`、`numpy`（沙盒已预装）。

## v2 相比 v1 的改进

| v1 / 论文的短板 | v2 的动作 |
|---|---|
| 每条臂只跑一次，点估计没有不确定度 | 10 种子重复 + 95% CI + 配对差值检验 |
| 不同臂抽样噪声不同，比较被噪声污染 | 共同随机数：每题/窗口 RNG 由 `(seed, task_id, window)` 派生 |
| 「自适应优于固定计划」没被证明 | `Fixed-3` 严格三窗口计划臂 |
| U_w 含格式项，可能误判池饱和 | `A-RSI-PureU` / `A-RSI-UOnly` / `A-RSI-AccOnly` 三臂 |
| 初始池 500 → 替换池 400 是容量混杂 | `Equal-400` 臂 |
| 缺 DAPO 式动态重采样 | `A-RSI+DR` 臂 + 逐窗口 `resampled` 日志 |
| 三种选题器只实现了一个 | 共同候选集 + 四种选题器，池大小/族配额严格不变 |
| 长度预算只测两档且形状不对 | 2048/4096/8192/16384 四档扫描，同预算基座重打分 |
| 结果散在多个文件 | 单页 `dashboard.html`（内嵌全部图与配对表） |

## 文件结构

| 文件 | 对应论文 | 职责 |
|---|---|---|
| `task_gen.py` | Sec.3、Appendix 16-17 | 四个冻结模板；图像/问题/答案共享 config；`compute_answer` 唯一执行器；`admit` 四层门禁；400 题固定配额池；**v2**：池缓存、3× 共同候选集、四种选题器、`wide` 扩展参数 |
| `controller.py` | Eq.4、Appendix 17 | 奖励、`U_w`/`a_w`、刷新决策；**v2**：`signal=full/correctness`、`use_u` / `use_acc` 开关；四项规范属性本地穷举验证 |
| `simulate.py` | Sec.5、Table 2/4、Section U | 玩具学习者 + 15 条臂、共同随机数、多种子统计、配对检验、预算扫描 |
| `audit.py` | Sec.7.1、7.2 | 独立求解器（四条不同重算路径）、1000 题 × 4 类 = 4000 注入缺陷、格式校正 / 长度预算 / 多种子归因 |
| `main.py` | — | CLI、6 张图、`metrics*.json`、`summary*.md`、`dashboard.html` |
| `test_prototype.py` | — | 54 项自检 |
| `verify_section20.py` | §20 *Why Random Wins* | 第三轮独立验证脚本：给选题器的难度代理注入长度/格式污染，检验 rollout 优势是否衰减（负结果）；输出 `results/section20_check.json` |
| `coupling.py` | §20 四条机制 | **v3**：M1 长度→终止奖励、M2 严格判官→假难度零信号、M3 学习增益→组内奖励方差；探测式表观通过率、oracle 预期方差、方差驱动训练窗口 |
| `experiments_v3.py` | §20、§23、Eq.4 | **v3**：E1 涌现 / E2 消融 / E3 去污 / E4a 半衰期 / E4b 触发相图 / E5 复用扫描 / E6 参数相图 |
| `main_v3.py` | — | **v3**：CLI、5 张图、`metrics_v3.json`、`summary_v3.md`、`dashboard_v3.html` |
| `test_v3.py` | — | **v3**：47 项自检 |
| `config_lock.py` | PDF 全部 50 页 + 官方项目页 + abs 页全文 + HTML 实验版 + export abs | **v10**：143 条一手事实的单一可信参数源；`AFFILIATIONS` 编号 1–9 机构映射、`AUTHOR_AFFILIATION_IDS` 20 位作者映射、`validate_paper()` 自洽检查、`check_experiment()` 偏离检查、`noise_verdict()` §26 噪声定级、`SECTION_ALIASES` 数字/字母编号对照 |
| `coupling_v4.py` | §3.2 / §3.3 / §20 / §27.3 / §28 | **v4**：token 预算截断（4096/8192）、full/resampled 双流日志、暴露坍缩、完成率红利、§28 训练健康门 |
| `experiments_v4.py` | §23 / §26 / §28 / Eq.4 | **v4**：E7/E7b 双流相图 · E8 半衰期二维相图 · E9 三因素 · E10 噪声校准 · E11/E11b 健康门 |
| `main_v4.py` | — | **v4**：CLI、5 张图、`metrics_v4.json`、`summary_v4.md`、`dashboard_v4.html` |
| `test_v4.py` | — | **v4**：61 项自检 |
| `experiments_v5.py` | §26 / §27 / §28 / §29 / Eq.4 | **v5**：E12 重复训练臂功效分析 · E13 四种兜底口径 · E14 双口径分叉网格 · E15 双预算 U_w · E16 可测量半衰期估计器 |
| `main_v5.py` | — | **v5**：CLI、5 张图、`metrics_v5.json`、`summary_v5.md`、`dashboard_v5.html`、署名页机构图 |
| `test_v5.py` | — | **v5**：67 项自检 |
| `experiments_v6.py` | §6 / §7 / Appendix F / Appendix G / Eq.4 | **v6**：E17 固定窗口对照 · E18 触发≠掌握 · E19 终止系数匹配分叉（修 A−B≡1 盲点）+ 4096/8192/16384 三档预算 · E20 多重比较与 9,999 次置换检验 |
| `main_v6.py` | — | **v6**：CLI、5 张图、`metrics_v6.json`、`summary_v6.md`、`dashboard_v6.html`、第七轮一手证据卡 |
| `test_v6.py` | — | **v6**：65 项自检 |
| `experiments_v7.py` | Q.3 / Appendix D / Table 14 / §4 / Appendix U | **v7**：E21 σ_train 一手锚定与功效曲线重算 · E22 双流信号重放 · E23 Table 14 六行全重放 + (ρ,η) 相图 · E24 池规模 × 衰减率相图与 n_min=3 结构性下界 |
| `main_v7.py` | — | **v7**：CLI、5 张图、`metrics_v7.json`、`summary_v7.md`、`dashboard_v7.html`、第八轮一手证据卡 |
| `test_v7.py` | — | **v7**：69 项自检 |
| `experiments_v8.py` | 官方项目页 / PDF p24/25 / Table 7/10 / Appendix U | **v8**：E25 等预算时刻对照 · E26 2×2×2 分解 · E27 三流（排除 format）· E28 双预算报告规范 · E29 预注册文档 |
| `main_v8.py` | — | **v8**：CLI、5 张图、`metrics_v8.json`、`prereg_v8.json`、`summary_v8.md`、`dashboard_v8.html`、第九轮一手证据卡 |
| `test_v8.py` | — | **v8**：68 项自检 |
| `plan_v10.py` | `results/v8/metrics_v8.json` + `config_lock.PAPER` | **v10 计划层**：构建 `prereg_v10.json`（六问 / 四门 / 三档 / R1–R8 / 功效表 / 不做清单 / 内容 hash）与 `plan_check_v10.json`（G0–G3 预演、与 v8 基线对齐） |
| `test_v10.py` | — | **v10**：67 项自检（第十轮事实、功效函数、四门、hash 复算、交付物） |
| `streams_v10.py` | Q.3 / Eq.(4) / Eq.(6) / v8 E27 | **P1 / R3**：三流校验器、**三流嵌套定理**（两条引理 + 显式方差下界）、越界反例、λ 平面扫描、Eq.(4) 重放、**G1 判据修订 C0–C3** |
| `reporting_v10.py` | Appendix B / Table 7 / Table 11 | **P1 / R5**：8 条报告规范 lint、三级等级、口径混用检测、可执行检查表 |
| `audit_v10.py` | §7.1 / Appendix F/G / Table 6 | **P1 / R7**：1000 题从可见量独立重算（不调用 `compute_answer`）、4 类缺陷注入、16,000 指定检查、生产 vs 候选 checker |
| `main_p1_v10.py` | — | **P1**：串联 R3/R5/R7，产出 `metrics_p1.json`、`g1_amendment.json`、3 张图、检查表、离线看板 |
| `test_p1_v10.py` | — | **P1**：67 项自检（定理、反例、G1、审计、lint、与 v8 对齐） |
| `stats_v12.py` | prereg_v10 / Q.3 / §26 | **第十二轮统计层**：σ 的 χ² 置信上界、G3 可行性前沿、配对功效 `n·(1−ρ)`、原型 ρ 陷阱、G2/G3 判据修订、amendment v12 |
| `p2_dryrun_v12.py` | `results/v8/metrics_v8.json` | **P2 原型层预演**：6 臂等预算、Holm、三级结论分级、噪声标尺、健康门兜底（复用 v8 E25 八配对种子，未重跑训练） |
| `main_v12.py` | — | **第十二轮**：串联统计层与 P2 预演，产出 `metrics_v12.json`、`amendment_v12.json`、4 张图、离线看板 |
| `test_v12.py` | — | **第十二轮**：60 项自检（χ² 上界、G3 前沿、配对功效、G2、P2 分级、冻结 hash） |
| `power_v13.py` | prereg_v10 / §26 / v8 E25 | **第十三轮功效层**：Q.3 区间 χ² 自洽、多重性固定序列、post-hoc power 与 MDE、联合保守 n 与 SSR 警告、**TOST 等效性设计**、阴性结论预注册 |
| `main_v13.py` | — | **第十三轮**：产出 `metrics_v13.json`、`negative_prereg_v13.json`、`amendment_v13.json`、4 张图、离线看板 |
| `test_v13.py` | — | **第十三轮**：65 项自检（Q.3 自洽、C1–C4、TOST power、阴性预注册、冻结 hash） |
| `protocol_v14.py` | prereg_v10 / v11 / v12 / v13 / abs 页 | **第十四轮协议层**：δ_min/σ_eval 口径循环与 5 个 δ_min 基准、保守 TOST（σ 上界传播）、六步决策流与互斥拒绝域、**统一执行协议 v14**、档位决策矩阵、17 条可执行 report lint、abs 页一手交叉复核 |
| `main_v14.py` | — | **第十四轮**：产出 `metrics_v14.json`、`protocol_v14.json`、4 张图、离线看板 |
| `test_v14.py` | — | **第十四轮**：69 项自检（恒等式、保守 n、决策流、档位矩阵、协议、lint、abs 复核、冻结 hash） |
| `equivalence_v15.py` | v13/v14 TOST 公式 | **第十五轮勘误**：正确 z=z_{1−α}+z_{1−β/2}=2.926405、双尾 power 闭式（含下尾、clip）、40 万次固定 seed MC、δ_true 敏感性、结论翻转指数、δ_min 网格/保守 n/档位矩阵全部重算 |
| `protocol_v15.py` | v14 协议 / v15 勘误 | **12 条 pre-flight 启动前配置检查**（P9/P10/P11 专拦公式勘误）+ 统一执行协议 v15 当前有效版 |
| `main_v15.py` | — | **第十五轮**：产出 `metrics_v15.json`、`amendment_v15.json`、`protocol_v15.json`、4 图、看板，并同步根目录协议 |
| `test_v15.py` | — | **第十五轮**：69 项自检（β/2、MC、δ_true、翻转、重算、pre-flight、协议、冻结 hash） |
| `audit_v16.py` | v8 一手 metrics / abs 页 | **第十六轮审计**：δ CI 一手溯源、互斥性临界 `n_crit=206.19` 与 40 万次 MC、先验→后验收缩与 τ/se 判据、abs 页 7 条契约逐条对齐与 C1–C6、α 方案与第四判定分支 |
| `protocol_v16.py` | v15 协议 / v16 修订 | **16 条 pre-flight**（P13 先验 DGP / P14 互斥临界 n / P15 第四分支 / P16 系统契约）+ 统一执行协议 v16（当时有效版，现为 v17） |
| `main_v16.py` | — | **第十六轮**：产出 `metrics_v16.json`、`amendment_v16.json`、`protocol_v16.json`、4 图、看板，并同步根目录协议 |
| `test_v16.py` | — | **第十六轮**：71 项自检（溯源、临界 n、MC、先验、契约、pre-flight、协议、冻结 hash） |
| `audit_v17.py` | 全案 JSON / 协议 | **第十七轮横切审查**：13 组数字契约、G3/G_eq 双门、档位双口径、统计契约零变更断言、协议 v17 |
| `consistency_v17.py` | — | **独立 CLI**：13 组当前有效数字可复跑断言（防 G1 重演） |
| `protocol_v17.py` | v16 协议 / v17 修订 | **18 条 pre-flight**（P17 双门隔离 / P18 se 口径隔离） |
| `main_v17.py` | — | **第十七轮**：产出 `metrics_v17.json`、`amendment_v17.json`、`protocol_v17.json`、3 图、看板，同步根目录协议 |
| `test_v17.py` | — | **第十七轮**：61 项自检（契约、六发现、双门、零变更、18 条 pre-flight、幂等产物） |
| `audit_v18.py` | v17 协议 / P2 配置 / abs 页 | **第十八轮**：δ_design 循环依赖、n(δ,σ) 预算曲面、字符串漂移扫描、abs 三分类、协议 v18 |
| `narrative_lint_v18.py` | — | **V23 独立 CLI**：canonical / historical / drift 三分类，连 JSON 字符串一起扫 |
| `protocol_v18.py` | v17 协议 / v18 修订 | **20 条 pre-flight**（P19 δ_design 来源 / P20 叙述同步） |
| `main_v18.py` | — | **第十八轮**：metrics / amendment / protocol / abs 快照 / canonical / 3 图 / 看板，同步根协议并重生成 run_plan |
| `test_v18.py` | — | **第十八轮**：82 项自检（R1–R5、曲面、零变更、20 条 pre-flight、幂等产物） |

`results/` 产出：

- `metrics.json` / `summary.md` — v1 单次基线（保留用于对照）
- `metrics_v2.json` / `summary_v2.md` — 10 种子全量结果与中文解读
- `figure_strategies.png` — 五策略曲线 + 池内信号保留率与触发点
- `figure_efficiency.png` — 任务预算 vs 终点得分、每千题增益
- `figure_multiseed.png` — 均值曲线 + 95% CI、终点箱线图
- `figure_ablation.png` — 15 臂终点 CI 与效率
- `figure_budget.png` — 四档输出预算下的增益衰减与保留率
- `figure_selection.png` — 四种选题器与输入难度分布
- `dashboard.html` — 单页交互看板，双击即可离线打开

`results/v3/` 产出（第四轮，独立目录）：

- `metrics_v3.json` — 全部逐种子 / 逐窗口 / 逐格点原始数值
- `summary_v3.md` — 中文解读（含对上一轮去污推论的修订）
- `figure_emergence.png` — 两种池复用设置下「随机赢」是否涌现
- `figure_reuse.png` — 复用时长交叉点与 §20 不饱和签名
- `figure_phase.png` — 终止项×截断占比相图 + Eq.4 主导分支热力图
- `figure_halflife.png` — 池信号保留率（M1 on/off 对照）
- `figure_ablation.png` — M1/M2/M3 八种开关组合
- `dashboard_v3.html` — 单页离线看板

`results/v4/` 产出（第五轮，独立目录）：

- `metrics_v4.json` — 全部逐种子 / 逐窗口 / 逐格点原始数值
- `summary_v4.md` — 中文解读（P1 证伪、P2 支持、噪声标尺、健康门闭环）
- `figure_p1_dual.png` — 双流相图 + a_w 压缩 + U 序列不变
- `figure_p2_halflife.png` — 半衰期二维相图（池饱和 × 完成率红利）
- `figure_noise.png` — §26 外部噪声标尺：21 个效应差值定级
- `figure_health.png` — §28 健康门与对照臂提前停止
- `figure_crossover.png` — E9 复用时长交叉点
- `dashboard_v4.html` — 单页离线看板

`results/v5/` 产出（第六轮，独立目录）：

- `metrics_v5.json` — 全部逐种子 / 逐格点 / 逐窗口原始数值
- `summary_v5.md` — 中文解读（机构闭合、功效分析、兜底口径、分叉条件、双预算、半衰期拟合）
- `affiliation_page.png` — **PDF v1 第 1 页署名区 330 dpi 裁剪**，九个机构 logo 的一手图像证据
- `figure_power.png` — 功效曲线与所需样本数（1 / 10 / 139 / 11,179）
- `figure_fallback.png` — 四种兜底口径的点估计与 CI
- `figure_divergence.png` — 双口径分叉网格（19/36）
- `figure_dual_budget.png` — 训练 4096 / 反事实 8192 的 U_w 与触发窗口
- `figure_halflife_fit.png` — 从日志拟合反推三窗口半衰期
- `dashboard_v5.html` — 单页离线看板

`results/v6/` 产出（第七轮，独立目录）：

- `metrics_v6.json` — 全部逐种子 / 逐格点 / 逐窗口原始数值
- `summary_v6.md` — 中文解读（正文补读、固定窗口对照、触发≠掌握、pending 分叉、多重比较）
- `figure_fixed_schedule.png` — 四臂端点 / 新题预算 / 差值 CI / §6.3 重放
- `figure_not_mastery.png` — 五种触发情形与 ρ×η 网格
- `figure_termination_fork.png` — U 序列分叉与三档预算差值
- `figure_multiplicity.png` — 四轴 Spearman、Holm p 与 12 个效应
- `figure_round7_evidence.png` — 第七轮一手补读证据卡
- `dashboard_v6.html` — 单页离线看板

`results/v7/` 产出（第八轮，独立目录）：

- `metrics_v7.json` — 全部逐种子 / 逐格点 / 逐窗口原始数值
- `summary_v7.md` — 中文解读（全文逐页闭合、σ 锚定、双流、Table 14 相图、结构性不可分离）
- `figure_sigma_anchor.png` — Q.3 四种子、三种离散度与功效曲线
- `figure_dual_stream.png` — 双流信号分解与 aux 触发相图
- `figure_phase_diagram.png` — Table 14 六行重放与 (ρ,η) 相图
- `figure_pool_size.png` — 池规模 × 衰减率 32 格相图与识别批评
- `figure_round8_evidence.png` — 第八轮全文逐页补读证据卡
- `dashboard_v7.html` — 单页离线看板

## 三个值得单独看的机制

**1. 答案必须独立重算，不能重复调用原函数。**
`audit.independent_solve` 四条路径都不碰 `task_gen.compute_answer`：几何从 `visual_spec` 的可见半径/弧角用 `math.tau` 重算；图表从像素柱高除以 scale 反推；表格用 `zip(*cells)` 转置列求和；计数对渲染像素做连通域 BFS。论文 Sec.7.2 明确写过「重复执行原答案函数不构成独立审计」。

**2. `U_w` 不是「题池已被掌握」的证明。**
`controller.response_reward` 把格式和收尾也算进完整奖励；因此模型学会按时交卷同样会让组内奖励趋同、把 `U_w` 压到 0.85 线以下。`A-RSI-PureU` 臂把首次刷新从窗口 3 推迟到窗口 4，证实 U_w 是奖励定义的函数。

**3. 换池是「综合干预」，不是单一变量。**
`Equal-400` 用来剥离容量变化；所有窗口都重置优化器；`Fixed-3` 用来检验检测器本身有没有增量价值。在 10 个配对种子里 A-RSI 与 Fixed-3 的轨迹**逐窗口完全相同、终点差值恒为 0.000** —— 这正是论文自承「未证明自适应时机优于固定计划」的可测量版本。

## 与论文超参的对齐

| 项 | 值 |
|---|---|
| 刷新规则 | `n_min=3, lag=2, rho=0.85, eta=0.10` |
| 奖励 | `correctness + 0.1·format + 0.3·terminated`（与论文负向停止惩罚相差常数 0.3，组内优势不变） |
| 池 | 初始 500，替换 400，配额 194/131/54/21 |
| 窗口 | 8 个续训窗口，每窗口 100 次更新、每题 8 条 rollout |
| 起点 | 57.77（初始化检查点），公开基座 56.65 不在主对比口径内 |
| 评测 | Macro11 等权均值，主预算 4096 / 主表 8192 |
| 审计 | 5×200 = 1000 题独立重算，4×1000 = 4000 注入缺陷 |

## 已知简化（读结果前必看）

- 没有真实图片语义理解，题目难度由 config 哈希确定性派生。
- 标准池的几何题只有 42 种参数组合却要填 194 个名额，存在内容重复（仅 task_id/seed 不同）；`wide` 模式只用于候选集的额外题目，不影响 v1 标准池。
- 16,000 题储备抽象为「参数化采样 + 全局 ID 去重」，不逐题预先渲染。
- 形式化验证用穷举替代 SMT；论文的 321,605 例 Z3 验证与本原型的网格扫描口径不同。
- 共同随机数让 95% CI 极窄（A-RSI 终点 CI 宽约 0.03 分）。它只反映种子带来的技能初值差异，**不是真实训练稳定性的证据**；详见 `../A_RSI_迭代改进报告.md` 的方法论限定章节。
- 原型里准确率条件单独就能复现 A-RSI 触发时机，而论文主轨迹主要由 U 条件驱动；这是玩具模型正确率上升过快造成的已知偏差。
- 原型里 `Select-Rollout` 跑赢随机，与论文「三种选题器都没跑赢随机」相反。这不是推翻论文，而是说明该结论高度依赖生成器与模型设定，本来就不能跨论文外推。v3 给出了**具体原因**：v2 是 8 窗口 + 每 3 窗口换池，换池重置 `exposure` 抹掉了选题池的饱和差异。

## v3 的一句话结论与边界

把 §20 三处耦合建进 Learner 后，「随机赢」**确实涌现，但只在长复用不换池时**：8 窗口下 rollout 落后随机 −0.0670（CI [−0.082, −0.052]），固定三窗口换池下同一选题器领先 +0.2021；交叉点在窗口 6–8。机制是随机池方差 0.165→0.194（不饱和）、选题池 0.210→0.165（饱和）。**决定性变量是池复用时长，不是选题算法。**

边界：`refresh=none` 是为检验 §20 而设的对照臂，**不是论文 Table 5 的设置**；复现的是机制，不是那张表的协议或数值。原型半衰期 > 8 窗口、论文是 3 窗口，属定量差异而非一致性证据。详见 `../A_RSI_v3_系统纠缠与机制相图.md`。

## v4 的一句话结论

一手口径闭合后（**训练 4096 / 评测 8192、ε=10⁻⁹、§28 训练健康门、§26 评测噪声**），两个预测各自有了结果：

- **P1 证伪**：改 a_w 口径只能削弱 acc 分支，不可能激活 U 分支（OR 规则两分支独立）；重采样把准确率上升从 +0.333 压到 +0.190，但论文点仍是 acc 主导、U 触发数为 0。
- **P2 支持**：池饱和 `collapse_rate ≥ 0.08` 把 400 题池半衰期拉回论文 §23 的三窗口；「学会收尾」的完成率红利方向相反，会把半衰期推后。
- **§26 噪声标尺**：原型 12 个机制级差值里 10 个落在观测极差 1.25 内、7 个小于单次运行 sd 0.52；靠共同随机数得到的极窄 CI 不是训练稳定性的证据。
- **§28 闭环**：池饱和 → 半衰期三窗口 → 不换池对照臂触发健康门在窗口 5–6 停止 → S32 未观测 → 预注册主终点无读数。

边界：`collapse_rate` / `completion_gain` 是原型标定参数，无论文原文依据；E10 的分级不是显著性检验。详见 `../A_RSI_v4_口径闭合与噪声标尺.md` 与 `../A_RSI_证据续补_附录章节与口径闭合.md`。

## v5 的一句话结论

- **机构映射一手闭合**：编号 1–9 从 PDF 署名页 logo 直读，补上遗漏的 Harvard（5）。`config_lock.AFFILIATIONS`。
- **§26 的 sd 0.52 不能当训练臂标准误**：原句含 identical first-window data **and seed**。按 σ_train=0.52 做功效分析，检出 +3.28 需每臂 1 次、+0.18 需 139 次、+0.02 需 11,179 次；原型跨 seed sd 仅 0.0248（§26 的 4.8%）。
- **兜底口径能改变结论**：No-Refresh 在 10/10 种子提前停止，完整配对与排除停止臂都无读数；统一窗口 6 得 +0.152、LOCF 得 +0.323（约 2.1 倍）。
- **E14 证伪**：`refresh=arsi` 默认参数下双口径不分叉，只在 19/36 网格格子（acc 分支主导区）分叉。
- **U_w 必须注明预算**：4096 与 8192 的 U 基线差 50 题、触发窗口 [3,4,5] vs [3,4,5,6]；放宽预算反而让保留率更低。
- **半衰期可从日志拟合**：`t_0.85 = 1 + (ln0.85 − a)/b`，在 collapse_rate ∈ {0.08, 0.12} 上反推出三窗口。

边界：功效分析的 σ_train 是**情景假设**，论文从未给出该量；E15 是只改截断判定的反事实，不是重新训练。详见 `../A_RSI_v5_重复训练臂与兜底口径.md` 与 `../A_RSI_第六轮_元数据与未读章节补遗.md`。

## v6 的一句话结论

- **正文补读**：前六轮覆盖的是部分附录段落；本轮从 PDF 第 13/14/30/31 页逐字核对 §6/§7 与 Appendix F/G，拿到 §6.1 自承「首次两次刷新恰与三窗口重合、未证明选时更优」、Table 4 完整数值、§6.3 四个计数、15,780/16,000 checker、**pending 的终止系数分叉**、**16384 第三档预算**、「触发 ≠ 掌握」与 9,999 次置换检验。
- **E17 固定窗口对照**：原型独立复现 §6.1 自承——A-RSI 与 Fixed-3 刷新计划同为 [3,6]、配对端点差 **0.000**；§6.3 一手计数重放显示 Qwen 触发 / MiMo 保留，而固定三窗口无差别替换两者。
- **E18 触发 ≠ 掌握**：36/36 格子里「零准确率零信号」与「信号坍缩伴随准确率下降」都触发；对照「已掌握且信号完好」36/36 不触发。
- **E19 修掉结构性盲点**：v1–v5 里 **A−B≡1**，λ_stop 对动力学完全无影响；v6 接到 Appendix G 的 dynamic group survival 后，三档预算差值 **0.141 / 0.078 / 0.049**，所需 n 227 / 739 / 1,886。
- **E20 多重比较**：9,999 次置换 + Holm 复现「三条通过一条不通过」（referring charts 调整 p ≈ 0.31，论文 0.3364）；12 个机制级差值校正后**只剩主增益 1/12 显著**。

边界：σ_train=0.52 是**情景假设**，论文从未给出；E19 是修复原型盲点后的机制版，不是论文数值复现；E20 的 p 值是演示多重比较纪律，不是论文实测显著性。详见 `../A_RSI_v6_正文补读与固定窗口对照.md`、`../A_RSI_第七轮_正文补读与文献校订.md` 与 `../A_RSI_第七轮_文献与元数据收口.md`。

## v7 的一句话结论

- **全文逐页闭合**：前七轮只读过 5 页；本轮把 50 页全部提取，附录实际是 **A–V 共 22 个**。补到 Table 13/14/18/20/22/26/30 与 Appendix B/D/G/H/K/M/P/Q/R/S/T/U 的一手数值。
- **推翻核心前提**：Q.3 明写四个训练种子（+0.45/−0.27/−0.38/−0.63），sd **0.4635**、95% CI **[0.263, 1.728]**；0.52 从「凭空假设」升级为「有一手量级锚点、但区间仍很宽的情景」。这是 plateau check，不是主训练臂终点方差。
- **三处口径修正**：初始池 **500** / 替换池 400；**S0=56.65、St=57.77**（摘要 57.77→61.05 从 St 起算）；主增益按 Table 16 是 **+3.27** 而非 +3.28。
- **E22 双流**：完整流 196→163 触发、仅 correctness 166→155 不触发，**触发源是辅助奖励坍缩**；Q.3 的动态重采样口径排除 format，v4 P1 需新增第三流。
- **E23 相图**：Table 14 六行 **6/6** 一致；五个真正执行过的决策与固定三窗口完全相同。
- **E24 结构性不可分离**：32 格全部与 Fixed-3 相同；**n_min=3 让首次触发最早在窗口 3，恰等于固定三窗口首换点**——Appendix U 要的对照在设计上无法分离「选时」与「最小观察期」。

边界：Q.3 四种子是同一 old pool 额外 300 步的 plateau check；Appendix P 明确现有重复不估计每个策略的跨种子不确定性；E24「全格子无法分离」是原型动力学结构性结果，不外推到真实栈。详见 `../A_RSI_第八轮_全文逐页闭合与口径再校订.md` 与 `../A_RSI_v7_全文逐页闭合与种子锚定.md`。

`results/v8/` 产出（第九轮，独立目录）：

- `metrics_v8.json` — 全部逐种子 / 逐单元 / 逐窗口原始数值
- `prereg_v8.json` — 可冻结的预注册文档（主终点、排除规则、Holm、功效、三流日志契约、内容 hash）
- `summary_v8.md` — 中文解读（项目页一手闭合、等预算对照、2×2×2 分解、第三流、报告规范）
- `figure_e25_timing.png` — 等新题预算时刻对照与 Holm 功效
- `figure_e26_decomposition.png` — 2×2×2 八单元与三因素主效应
- `figure_e27_three_stream.png` — 三流 U_w、主导分支翻转与 α 扫描
- `figure_e28_budget.png` — Table 11 的 59%/80% 保留率与 Table 7 截断率
- `figure_round9_evidence.png` — 第九轮项目页与 p24/25 补读证据卡
- `dashboard_v8.html` — 单页离线看板

## v8 的一句话结论

- **官方项目页首次核实**：`seerray-lab.github.io/A-RSI` 存在，`Code coming soon` / Demo interactive；页面自己写了 `What it does not show: that the log picks a better moment than a fixed schedule`、`+2.05 is evidence for the combined policy, not for freshness alone`、`Window 1 of at least 3 ... too early to decide`。
- **PDF p24/25 补读**：Table 7/8/9/10 完整数值，中文二手的 14.34%→4.16%、LJ 54.83→59.54、+3.27 全部锚定到一手；8/8 核对为 Table 5 七变体 + Frontier。
- **E25**：等预算对照（各 800 题 / 2 次换池）首次可分离，A-RSI 与 Fixed-3 差恰为 0，Holm 后 **0/5** 显著，最乐观仍需 406 次/臂。
- **E26**：2×2×2 里池内容 +0.3402、池规模 +0.0466、**时机 +0.0000**。
- **E27**：按 Q.3 排除 format 后 Eq.4 主导分支 **acc → U**，v4 P1 结论被修正；α ≥ 0.8 才触发。
- **E28**：Table 11 一手重算 MM-Zero **59%** / A-RSI **80%** 保留率。
- **E29**：`prereg_v8.json` 可冻结预注册。

边界：解析式玩具 Learner，不含真实栈；E26 绝对值不是论文复现；Q.3 四种子是 plateau check，不是主臂终点方差；项目页作者角色来自搜索索引片段，需人工浏览器复核。详见 `../A_RSI_第九轮_项目页一手闭合与预注册对照.md` 与 `../A_RSI_v8_项目页一手闭合与预注册对照.md`。

`results/v10/` 产出（第十轮计划层，独立目录）：

- `prereg_v10.json` — 冻结的计划层预注册：tier B（51/48 臂）、`start_date=null`、六个 RQ、四道门、R1–R8 矩阵、三 σ 情景功效表、三流日志契约、Holm 与兜底、三级结论分级、五个里程碑、九条不做清单、sha256 前 16 位 hash
- `plan_check_v10.json` — G0–G3 预演、功效表复算、与 `results/v8/metrics_v8.json` 的基线对齐、闭合 / 未闭合清单

**G3 预演结论**：σ=0.2626 → 148 次/臂 **Go**；Q.3 点估计 0.4635 → 406 次/臂 **No-Go**；CI 上界 1.7282 → 5,310 次/臂 **No-Go**。三种情景只有一种通过总闸，故 R6 的 σ 实测决定整份计划是确证还是「不可测」结题。全部为预演，不是真实栈结论。

边界：v10 不含新训练实验；`start_date` 刻意留空（用户未拍板），不编造绝对日期；Q.3 四种子是 plateau check，不是主训练臂终点方差；`view license` 链接存在不等于许可类型已知；Vision-Zero 的 ICLR 2026 不是 A-RSI 的 venue。详见 `../A_RSI_后续研究计划.md`、`../A_RSI_第十轮_证据收口与预注册冻结.md`。

`results/v10/p1/` 产出（P1 阶段，独立目录）：

- `metrics_p1.json` — 8 窗口三流、定理与反例、λ 扫描、G1 修订、报告 lint、审计全部数值
- `g1_amendment.json` — G1 判据修订（旧 2 条 → C0–C3 四条）；**冻结的 `prereg_v10.json` 不改**，hash 仍为 `dfe29ca653d5d60b`
- `reporting_checklist.md` — Appendix B 的 8 条可执行检查项
- `figure_p1_streams.png` — 三流嵌套 / 定理下界 / λ 平面 17-of-35 成立区
- `figure_p1_audit.png` — 16,000 指定检查、4 类缺陷注入、两个 checker 对照
- `figure_p1_gate.png` — G1 判据修订与报告 lint 证据卡
- `dashboard_p1.html` — 单页离线看板

## P1 的一句话结论

- **定理**：Eq.(6) 的 `1−λ_fmt−λ_stop>0` 不只保证「答对排在答错前面」，还保证 `{corr} ⊆ {ct} ⊆ {full}` 三流筛组严格嵌套（`var(ct)≥0.0536`、`var(full)≥0.0329`，均 ≫ ε=1e−9）。v8 的 acc→U 翻转是结构必然，不是抽样偶然。
- **反例**：`λ_fmt=1.0` 且 fmt 与 ct 完全负相关 ⇒ `full` 恒定，full 筛组会剔除真信号组 → G1 必须带量纲契约。
- **审计**：1000 题独立重算零不一致、4 类缺陷全检出、16,000 指定检查里生产 checker 恰好 220 次失败、候选 16,000/16,000 全过。
- **lint**：坏报告 `noncompliant`（拦住 Table 7 / Table 11 混用等 5 类坑），规范稿 `compliant`。

边界：定理与反例是解析结论；审计是机制级结构对齐（数字按论文一手设定构造），不是逐题复刻；G1 结果仅 v8 原型层，真实栈仍待验；**220 次失败不能扩大解释成模型普遍 reward hacking**（论文自承「未证明模型普遍利用」）。详见 `../A_RSI_第十一轮_P1执行与判据修订.md`。

`results/v12/` 产出（第十二轮，独立目录）：

- `metrics_v12.json` — σ CI 上界、99 格可行性前沿、ρ 敏感性、P2 预演、DOI 证据
- `amendment_v12.json` — 统计层修订：G3 改 `required_n(δ, σ_CI_upper) ≤ 200/臂`、G2 降描述性门、R6 最小臂数（10/362/无解）、ρ 未实测前用 ρ=0
- `figure_v12_ci.png` / `figure_v12_frontier.png` / `figure_v12_paired.png` / `figure_v12_gates.png`
- `dashboard_v12.html` — 单页离线看板

## 第十二轮的一句话结论

**G3 会自我否决**：R6 只要求 ≥3 臂，n=3 时 σ 的 95% CI 上界放大 **6.2847** 倍；即便点估计恰为 0.2626，上界仍 1.6504 > 0.5 → 结构性必然 No-Go。而且判据检验的是 σ **量级**不是估计精度，「先收窄 σ」是概念错置：σ≥0.5 时任何样本量都无解。更矛盾的是 `(s=0.2626, n_R6=10)` 原始判 Go（点估计 148 次/臂），但按它自己承认的 σ 上界 0.4794 算实际要 **433 次/臂**。修订后 99 格前沿 Go 区从 24 缩到 11。

另外：功效表用独立双样本，R1 却是配对 seeds（应为 `n·(1−ρ)`，ρ→1 仍有 26 次/臂地板）；v8 原型隐含 ρ≈0.9995 是共享技能初值的人为相关，**禁止**用于砍样本量；G2 的 0.17 是评测分辨率，降为描述性门。

边界：χ² 上界与功效是解析结论；P2 是复用 v8 E25 八配对种子的**原型层预演**，未重跑训练；σ 三情景来自 Q.3 plateau check，不是主训练臂终点方差；冻结的 `prereg_v10.json` hash `dfe29ca653d5d60b` 不变（v11/v12 均为独立 amendment）。详见 `../A_RSI_第十二轮_统计层修订与P2预演.md`。

`results/v13/` 产出（第十三轮，独立目录）：

- `metrics_v13.json` — Q.3 自洽、多重性对照、post-hoc power/MDE、联合保守 n、TOST 设计、R6 精化
- `negative_prereg_v13.json` — **阴性结论预注册**：固定序列 primary + TOST 等效性终点（δ_min=0.17、90% CI、三条判定规则）
- `amendment_v13.json` — 功效/多重性修订，并单列**不改**的东西
- `figure_v13_posthoc.png` / `figure_v13_tost.png` / `figure_v13_multiplicity.png` / `figure_v13_evidence.png`
- `dashboard_v13.html` — 单页离线看板

## 第十三轮的一句话结论

不再只报坏消息。**C1** 把预设 primary 从 Holm family 里拿出来（改固定序列）**省 1.488 倍算力**；**C2**「406 次/臂」是 post-hoc power，改问 MDE 后 B 档 51 臂在 σ=0.2626 时 MDE=0.1602 < 0.17；**C3** δ 与 σ 同源构成内部 pilot SSR，联合保守 n 达 299~2,028；**C4** 但 TOST 等效性 `H0: |δ|≥0.17` 在 σ=0.4635、ρ=0 下只需 **99 次/臂**，σ=0.2626 时 B 档 51 臂即有 91% power —— **「不可测」可以被改写为一条预设、可检验、可发表的阴性结论**。副产品：Q.3 的 `[0.2626, 1.7282]` 正是 n=4 的 χ² 精确区间。

边界：全部为解析结论与预注册设计，未重跑训练；δ_min 必须在看数据前由 §26 定死；ρ 未实测前用 ρ=0；**等效性 ≠ 选时无用**；冻结的 `prereg_v10.json` hash `dfe29ca653d5d60b` 不变（v11/v12/v13 均为独立文件）。详见 `../A_RSI_第十三轮_功效层修订与阴性结论预注册.md`。

`results/v14/` 产出（第十四轮，独立目录）：

- `metrics_v14.json` — 口径循环、δ_min 敏感性、保守 TOST、决策流、档位矩阵、17 条 lint、abs 交叉复核
- `protocol_v14.json` — **统一执行协议**：合并 1 冻结预注册 + 3 amendment + 1 阴性预注册（合并视图非替代）
- `figure_v14_circular.png` / `figure_v14_decision.png` / `figure_v14_matrix.png` / `figure_v14_evidence.png`
- `dashboard_v14.html` — 单页离线看板

## 第十四轮的一句话结论

从「发现问题的清单」收敛为「一份能照着跑的协议」。**D1** `σ_eval ≡ 0.17/√2`，而 v13 把同一个 0.17 定为 TOST 的 δ_min ⇒ `2σ_eval²/δ_min² ≡ 1`，TOST 地板 **7 次/臂**是恒等式不是经验发现；「测量分辨率下等效」≠「科学上无意义」，δ_min 基准必须看数据前写死（0.17→99、0.02→7,088 次/臂）。**D5** v13 的 99 次/臂漏代 σ 上界，保守值 **138 次/臂**（s=0.4635, R6=73）仍 ≤200，阴性路径比 superiority 稳健 4.1 倍。**D2** G3 prime No-Go 只关闭 superiority、不结题，新增 G_eq 门；双终点拒绝域互斥，FWER 不叠加。**D4** 档位改为按 R6 实测 σ 自适应选档，第一次可以真的拍板。**D3** 报告 lint 8 → 17 条且可执行。

边界：全部为解析结论与协议设计，未重跑训练；δ_min 基准须看数据前定死；ρ 未实测前用 ρ=0；等效性 ≠ 选时无用；冻结的 `prereg_v10.json` hash `dfe29ca653d5d60b` 不变，v11/v12/v13 全有效，v14 是合并视图。详见 `../A_RSI_第十四轮_统一执行协议与口径循环.md`。

`results/v15/` 产出（第十五轮，独立目录）：

- `metrics_v15.json` — 公式审计、MC、δ_true 敏感性、结论分布、重算网格/矩阵、pre-flight、协议
- `amendment_v15.json` — **v13/v14 全部 TOST 数字作废清单** + 正确公式 + 新发现
- `protocol_v15.json` — **统一执行协议 v15 当前有效版**（同步到根目录 `A_RSI_统一执行协议.json`）
- `figure_v15_formula.png` / `figure_v15_deltatrue.png` / `figure_v15_matrix.png` / `figure_v15_evidence.png`
- `dashboard_v15.html` — 单页离线看板

## 第十五轮的一句话结论（自我勘误）

**前十四轮的等效性路径全建立在错误的 TOST 样本量上。** TOST 要两个单侧同时拒绝，
`power = 2Φ(Δ/se − z_{1−α}) − 1` ⇒ 分位数应为 `z_{1−α}+z_{1−β/2} = 2.926405`，
v13 用了 `2.486475`，n 低估 **1.385 倍**；`achieved_power` 又漏下尾，把 power 高估约 0.20。
两个错误互相抵消，所以 759 项自检一直「通过」——直到第十五轮用 **40 万次 Monte Carlo**
（最大 |MC−闭式|=0.00072）才查出来：旧 n=99 真实 power=**0.606**，正确 n=136 才是 0.800。
**99→136、保守 138→191、1,831→2,536、地板 7→9、B 档 51 臂 82%→64%**，
档位整体上移一档。另查出 δ_true=0.0942 时 n=136 的等效性 power 仅 **0.365**，
且 δ≈0.0942、n=200 时同一协议有近 **50/50** 概率给出方向相反的确认性结论（新增 V18 结论稳定性）。
新增 **12 条 pre-flight 启动前配置检查**：把 v14 配置喂进去会精确命中 P9/P10/P11。

**留痕纪律**：v13/v14 工程文件与历史自检断言保留原样（自检通过只说明历史文件内部自洽），
当前有效数字一律以 v15 为准；冻结的 `prereg_v10.json` hash `dfe29ca653d5d60b` 不变。
边界：全部为解析结论、Monte Carlo 与协议设计，未重跑训练；ρ 未实测前用 ρ=0；
δ_min 基准须看数据前定死；等效性 ≠ 选时无用。详见 `../A_RSI_第十五轮_TO公式勘误与启动前校验.md`。

`results/v16/` 产出（第十六轮，独立目录）：

- `metrics_v16.json` — 一手溯源、互斥边界与 MC、先验收缩与预期结论分布、契约对齐、pre-flight、协议
- `amendment_v16.json` — G1–G4 修正清单（δ CI / 互斥性 / 先验 / 契约）
- `protocol_v16.json` — 统一执行协议 v16 快照（留痕）
- `protocol_v17.json` — 统一执行协议 v17 快照（留痕）
- `protocol_v18.json` — **统一执行协议 v18 当前有效版**（同步到根目录 `A_RSI_统一执行协议.json`）
- `figure_v16_provenance.png` / `figure_v16_exclusivity.png` / `figure_v16_contract.png` / `figure_v16_evidence.png`
- `dashboard_v16.html` — 单页离线看板

## 第十六轮的一句话结论

从「公式对不对」回到「**数字从哪来、承诺有没有验收**」。
**G1**：v8 一手 `A-RSI − Fixed-5` 的 CI 是 `[0.0835, 0.105]`，v13 起误用 `[0.0752, 0.1130]`（宽 1.758 倍、来源不明），跨三轮传播到协议与报告；修正后联合保守 n 收窄 19%。
**G2（核心）**：v14「两拒绝域互斥 ⇒ FWER 不叠加」只在 `n ≤ 206` 成立（`n_crit=206.19`）；`n≥207` 时 TOST 与双尾 superiority 重叠，40 万次 MC 显示 n=400 同时拒绝 **0.519**、n=692 **0.858** —— v15 的 MC 只在 n=136 验证就外推到全档位。新增第四判定分支「小但显著」与 α 分割方案（各 0.025 → `n_eq=167`、`n_crit=280.1`）。
**G3**：v8 原型 sd 与真实栈差 **52.7 倍**；照搬窄先验时 200 臂实验只把 δ 不确定性缩小 **0.89%**（结论实验前已预定），`τ/se ≪ 1` 时资源应投 R6 降 σ 而非 P2 主实验。
**G4**：用户 abs 页 7 条论文自承诺仅 1 条完整进入协议，新增 **C1–C6** 系统契约验收项，协议改「统计 + 契约」双轨。
**G5**：协议 v16（16 条 pre-flight / 20 条 lint / 4 判定分支 / 5 项待拍板）；v15 配置喂进 16 条 → `noncompliant` 命中 P13–P16。

**留痕纪律**：v13–v15 的 TOST 数字已由 v15 作废；本轮进一步修正 δ CI 引用与互斥性结论的适用边界。
v1–v15 工程文件与历史自检断言保留原样，当前有效数字一律以 v16 为准；
冻结的 `prereg_v10.json` hash `dfe29ca653d5d60b` 不变。
边界：全部为解析结论、Monte Carlo 与协议设计，未重跑训练；ρ 未实测前用 ρ=0；
δ_min 基准须看数据前定死；等效性 ≠ 选时无用；验收系统契约 ≠ 承认主增益。
详见 `../A_RSI_第十六轮_一手溯源互斥边界与契约对齐.md`。

## 第十七轮：全面审查与改进

把十六轮 + P2 执行包当一个系统横切体检，查出 **6 项发现（4 项 high）**，其中 4 项是真实工程缺陷：

- **F1 跨门口径串用**：v13 的 `σ_CI_upper≤0.314016` 是 G3 superiority 阈值（由 δ_obs=0.0942 反解），被写进走 G_eq 等效性路径的 P2 配置；v15 在 s=0.4635 下 191 ≤ 200 仍可交付。审查代码第一版自己也踩了这个坑（用 δ_min 算 G3），按一手口径修正后才与 v13 对上。
- **F2 档位双口径**：v15 `tier_matrix` 的 4 个「可交付」格子在 δ_true=0.0942 下 power 仅 0.378–0.729；须按 `n_for_80pct` 的 243/692 重选。
- **F3 se 口径混用**：CI 用样本 sd / t 分位数、power 用理论 σ / 正态分位数，同一报告自相矛盾 → power 降级为 `design_power_context` 并加 `W_SE_BASIS_MISMATCH`。
- **F4 方向性遗漏**：负向 ≥δ_min 无格可放 → 补第五分支「确认性（反向优势）」。
- **F5 缺跨文件数字契约**（G1 根因）→ `consistency_v17.py` 13 组可复跑断言 + V22 lint。
- **F6 陈旧文档未标记** → 作废头注 + 协议 `historical_documents_not_current` 清单。

**查了但没问题**：Holm 与标准 step-down 一致、TOST 实参顺序正确、Eq.(4) 同池比较正确、C2 负例拦截有效。

协议升级 **v17**（合并 8 份 / 18 pre-flight / 22 lint / 5 判定分支 / 双门 / se_basis / 13 组契约），但 `assert_statistical_contract_unchanged()` 比对 10 字段 **diffs=0** → **P2 冻结预注册仍有效**，`prereg_p2.json` 不改写、hash `85fa3ded8fbbf9ac` 不变。`main_v17.py` 从固定 v16 快照构建，可幂等重跑。

**当前有效口径**：根目录 `../A_RSI_统一执行协议.json`（v17）+ `../a_rsi_p2_run/README_RUNBOOK.md`；详见 `../A_RSI_第十七轮_全面审查与改进.md`。
自检：原型 960 项 + v17 61 项已含在内 + P2 执行包 60 项 = **1,020 项全过**。

## 第十八轮：预算设计与叙述漂移

不再加门，而是审「第十七轮自己写进去的执行流程能不能真的跑」，**第一次做减法**：

- **R1（核心）**：v17 要求「Phase 0 实测后确认 δ_true 是否非零」，但 Phase 0 只产出 σ/ρ/τ；δ 唯一来源 v8 原型被预注册禁止作先验 ⇒ 循环依赖、不可执行。改为 `δ_design = δ_min/2 = 0.085` 看数据前拍板，`n* = n(δ_design, σ_CI_upper)` 单点决定。
- **R2**：`n(δ,σ)` 曲面 —— δ=0 → 67/191/2,536；δ_design=0.085 → 194/550/7,323；δ=0.0942 → 243/692/9,209。δ 与 σ 两轴同为 ×2.9 量级；s≈0.4635 需 **3,300 次训练**而非 1,200。单调性 ⇒ `max` 规则把双维降单维。
- **R3**：v17 改 README 漏改 `p2_config.phases` 三处；V22 管不到 JSON 字符串里的内嵌数字 → V23 连 `.md` 与 `.json` 字符串一起扫，P20 把 `current` 漂移归零变成启动硬约束。
- **R4**：canonical 动态读取 + 三分类 lint（第一版粗扫裸整数误报 54 处，已修）。
- **R5**：abs 页 `Loading...` 是客户端动态占位符 → resolved / dynamic_placeholder / not_obtained 三分类；并声明 `config_lock.py` 143 条的边界是 PDF 正文一手事实。

协议升级 **v18**（合并 9 份 / 20 pre-flight / 24 lint / δ_design / phase0_contract / 预算曲面），但 `assert_statistical_contract_unchanged()` 比对 **15 字段、diffs=0** → **P2 冻结预注册仍有效**，`prereg_p2.json` 不改写、hash `85fa3ded8fbbf9ac` 不变。`main_v18.py` 从固定 v17 快照构建，可幂等重跑。

**查了但没问题**：TOST 单调性、`n(0,σ)`/`n(0.0942,σ)` 逐位复现（σ 用未取整 CI 上界）、两个冻结 hash、V22 13 组契约。

**当前有效口径**：根目录 `../A_RSI_统一执行协议.json`（v18）+ `../a_rsi_p2_run/README_RUNBOOK.md`；详见 `../A_RSI_第十八轮_预算设计与叙述漂移.md`。
自检：原型 960 + v18 82 + P2 执行包 60 = **1,102 项全过**（历史口径见 `results/v18/canonical_v18.json`）。
