# A-RSI v7：全文逐页闭合、σ_train 一手锚定与结构性不可分离

> 第八轮。8 个配对种子；v1–v6 的任何文件与结果均未被改动。
> **边界**：解析式玩具 Learner，不含 Qwen3-VL / vLLM / 真实基准；Q.3 四种子是同一 old pool 额外 300 步的 plateau check，不是主训练臂终点方差；E24 的『全格子无法分离』是原型动力学的结构性结果，不能直接外推到真实栈。

## 一句话结论

**把本地 50 页 PDF 逐页提取后，前七轮的核心前提被推翻了一角：论文并非「从未给出 σ_train」——Appendix Q.3 明写了四个训练种子（+0.45 / −0.27 / −0.38 / −0.63），sd≈0.46，量级上锚定了 0.52 情景，但 n=4 的 95% CI 宽到 [0.26, 1.73]，Appendix P 又明确这些重复不估计每个策略的跨种子不确定性。同时修掉三处口径：初始池 500 / 替换池 400、57.77 是 St 而非 S0、主增益是 +3.27 而非 +3.28。原型侧最有价值的是 Appendix D 的双流重放（196→163 触发、166→155 不触发，触发源是辅助奖励坍缩）与一个结构性识别批评：n_min=3 让首次触发最早在窗口 3，恰好等于固定三窗口的首次换池点，所以 Appendix U 要的那个对照在设计上就无法把「检测器选时」与「最小观察期」分开。**

## 一、第八轮一手补读：50 页里前七轮没读到的东西

前七轮逐字核对的是 p1 / p13 / p14 / p30 / p31，以及 HTML 的部分附录段落。本轮把 PDF 全部 50 页提取，目录显示附录实际是 **A–V 共 22 个**（前七轮只到 P/Q）。下表只列改变结论的条目。

### 1.1 推翻核心前提：Q.3 的四个训练种子（p42）

> another 300 steps on the same pool changed the benchmark average by +0.45, −0.27, −0.38, and −0.63 across four training seeds

样本 sd = **0.4635**，总体 sd = 0.4014，均值 -0.2075；σ 的 95% CI（df=3）= **[0.2626, 1.7282]**。§26 / Appendix P 的 0.52 来自四条 ladder-control 运行（54.74 / 55.27 / 54.45 / 54.03），原文写明 **identical first-window data and seed**，是同种子下控制器变体离散度，不是跨训练种子方差。

**Appendix P 的自我限定**：*These examples show variability but do not provide replicated uncertainty for each endpoint policy difference.*

所以准确表述是：**论文从未给出*主训练臂终点*的 σ_train；但 Q.3 给出了唯一一组跨训练种子数值，可作为量级锚点。0.52 从「凭空假设」升级为「有一手量级锚点、但区间仍很宽的情景」。**四个值三个为负、均值 −0.2075，也与 §5.3「old pool is learned out」方向一致。

### 1.2 三处口径修正

| 项 | 前七轮 | 一手修正 | 出处 |
|---|---|---|---|
| 池大小 | 一律 400 | **初始池 500**（204 geometry + 296 chart，342 题 model-rewritten wording），替换池 400；初始池与 16,000 题库分离，且**两题后来被识别为 MathVerse 配置同构** | §4 p10 / Q.3 p42 |
| 基线 | 57.77 当作公开基座 | **S0 = 56.65**（公开基座），**St = 57.77**（old pool 上 100 GRPO updates 后）；摘要的 57.77→61.05 从 St 起算；Table 16 相对 S0 的总增益是 **+4.40** | Table 2 p11 / §5.2 p12 / Table 16 p30 |
| 主增益 | +3.28 | **+3.27**（Table 16：差值在舍入前算）；61.05−57.77=3.28 是舍入后差值 | Table 16 p30 / Appendix C p27 |
| 评分口径 | 61.05 通用 | Table 11 的 A-RSI S32 = **58.16** 是 MM-Zero 复现口径，与主表 format-corrected 61.05 不是同一评分口径，不能混用 | Appendix B p26 |
| Table 12 的 +2.05 | 归因于新池 | 表注明写 *Pool replacement also changes pool size from 500 to 400 tasks*；「池内容 / 池大小 / 是否刷新」三件事同时改变 | Appendix C p27 |

### 1.3 附录里前七轮漏掉的一手数字

| 附录 | 一手数值 / 原句 | 修正 |
|---|---|---|
| D · Table 13 | mv 3881/3881、ref 1568/1568、tab/sc/ca 4580/4580、ga 150/150（仅抽样）、**hr 1922/1927** | hr 有 five cases with ties for 'third highest'；*the pipeline cannot be described as guaranteeing zero label ambiguity ... These checks establish agreement of reference answers on the audited records, rather than comprehensive visual or linguistic validity* → 不能说「零标签歧义」 |
| G · 渲染审计 | **800 张整图逐字节复现 + 200 张 plot-region 检查**（referring-chart 整图 0/200）、OCR 表格 192/200（8 处分歧保留）、4,000 个注入缺陷全检出、1,321 个歧义注入 | 不是「1,000 张整图复现」，也不是全部语义无歧义 |
| H · Table 18 | Qwen Δ+4.70（D11 −1.20）、MiMo Δ+1.30（D11 +1.30）；原始匹配 **+5.10 / +13.90** → 格式校正 **+4.70 / +1.30** | MiMo 的 12.6 分落差说明答案提取与正确性必须分开 |
| M · Table 26 | ✗「detector finds the best refresh time」、✗「+0.40 point estimate establishes a detector-timing advantage」、✗「any significant improvement; every arm was trained once」 | 前七轮的 ✗ 清单一手来源补全 |
| P · 评测协议 | 22,042 题 / Macro11；Macro12 = 20,371 题；stable-format 21,415 题；114 个 yes/no sentinel；temperature 0.6、top-p 0.95；ChartQA 5% 数值容差；LJ 用 Qwen2.5-14B-Instruct、16-token 上限 | 口径分层 |
| Q.3 · 优化细节 | FSDP2 + colocated vLLM、lr 1e-6、每窗 100 updates、8 rollouts、4096 响应上限、50 batches / 3200 响应、clip 0.2、无 KL；**动态重采样检查 correctness + termination 方差、排除 format、最多 6 轮** | v4 P1 用 full_rewards（含 format）与论文口径不一致 |
| R · 健康门 | ≥97/100 有限非零梯度、权重中位相对变化阈值 3.69e−5、六个连续 batch 含零优势组即中止；**independent checker recorded zero test-set accesses** | 零泄漏有一手验证 |
| S · 工程笔记 | 预注册健康检查写「no reading」且不事后放宽、content hash chain 取代 1 秒文件时间戳、首版冻结重建为 sagpd2、**70,000 条 ThinkLite 任务在下载前被弃用** | 复现纪律 |
| T · MM-Zero 复现 | 59% retained 的出处；作者**主动撤回**「MM-Zero 损害已答对题」的指控（加零效应基线后为 +2.0）；16k 公平预算对照未跑 | 前七轮「59% 可比性待核对」闭合 |
| U · Limitations | *Without a random-refresh control on a fixed three-window schedule, the contribution of history-dependent timing remains entangled with the use of fresh tasks.* | E17 / E24 最直接的一手依据 |
| B · 实用建议 | *Zero-data self-improvement results should report, at a minimum, the base model at the same relaxed limit, the truncation rate of every model, and the gain at two or more limits. A gain that falls sharply with the limit is partly a gain in finishing.* | 论文自己给社区的可操作规范 |
| p23 · Acknowledgments | *This work uses the MM-Vet dataset, licensed under CC BY-NC 4.0, solely for non-commercial academic evaluation.* | 是**数据集**许可，不是论文许可，不能用来闭合 abs 页 License 字段 |

### 1.4 设计演化 Table 20（p35，全新）

| | v1 | v2 | v3（本论文） |
|---|---|---|---|
| 谁写题 | 模型快照 + 程序算答案 | 纯程序 | 纯程序 |
| 池 | 300 行（225 共享 + 75 新） | 每窗 400 新题 | 400 题，检测器触发才换 |
| 选题 | 控制器挑难度层 | frontier 层 | **随机（固定族配额）** |
| 时机 | 每 2 窗 | 每窗 | 日志检测器 |
| 难度层 | 状态空间 + 控制器 | 控制 + 诊断 | **仅诊断与报告** |
| 健康门 | ≥99/100 | ≥99/100 | ≥97/100 |
| 被替换原因 | 部分替换输给不替换；模型选题输给随机 | 检测器+随机只用 1/4 数据；frontier 第三次输给随机 | 最终 |

**这是「为什么随机赢」的一手历史**：frontier 三次输给随机；v3 的难度层退到仅诊断。Table 22 还给出「多数 curriculum gains 其实是终止效应」：4096 截断答案用 16k 重生成后，Uniform−state-selected 从 +0.74 掉到 +0.08、Tool-assisted−plain 从 +1.26 掉到 −0.13，而 Chains−St 保持 +1.18→+1.17。**这是 v4/v5「完成率红利」论的一手源头**。

## 二、E21 σ_train 一手锚定与功效曲线重算

| σ 口径 | 值 | 说明 |
|---|---:|---|
| `v5_v6_scenario_0.52` | 0.52 | v5/v6 原情景 |
| `Q3_anchor_sample_sd` | 0.4635 | Q.3 或 §26 一手 |
| `Q3_anchor_population_sd` | 0.4014 | Q.3 或 §26 一手 |
| `AppP_ladder_sd` | 0.5209 | Q.3 或 §26 一手 |
| `Q3_sigma_CI_lower` | 0.2626 | Q.3 或 §26 一手 |
| `Q3_sigma_CI_upper` | 1.7282 | Q.3 或 §26 一手 |

小样本修正：σ 由 n=4 估计时用 t(df=3) 临界值 **3.1824** 而不是 z=1.96。代表性差值：

| 差值 | δ | n@0.52(z) | n@Q3(z) | n@Q3(t) |
|---|---:|---:|---:|---:|
| 主增益 St→S32 | +3.2700 | 1 | 1 | 2 |
| MiMo A-RSI − continued reuse | +0.7000 | 10 | 8 | 15 |
| MiMo A-RSI − periodic | +0.1800 | 139 | 112 | 215 |
| MiMo A-RSI − every-window | +0.0200 | 11,179 | 8,999 | 17,394 |
| Table 5 ladder − random | -0.8200 | 7 | 6 | 11 |
| Table 5 always-increase − random | -0.4800 | 20 | 16 | 31 |

**换 σ 口径不改结论**：主增益在任何口径下每臂 1–2 次即可检出；MiMo 的 +0.18 需要 112–215 次，+0.02 需要 9,000–17,394 次；所有 <0.5 的机制级差值仍不可测。这与 v5 E12、v6 E20 完全一致，但功效分析不再是纯粹凭空假设。

## 三、E22 双流信号：辅助奖励坍缩才是触发源

| 流 | 第一窗口 U | 第三窗口 U | 保留率 | Δa | Eq.4 |
|---|---:|---:|---:|---:|---|
| 完整奖励 | 196 | 163 | 0.8316 | 0.0946875 | **触发**（U_drop） |
| 仅 correctness variation | 166 | 155 | 0.934 | 0.0946875 | **不触发**（keep） |

> Holding the observed rollouts fixed, the second refresh therefore depends on auxiliary-reward variation being included in the signal. This is a deterministic replay of those observations, not a prediction of a policy retrained with only correctness feedback.

分解后很清楚：辅助奖励在第一窗口多贡献 **30** 个信号题（196−166），第三窗口只剩 **8** 个（163−155），保留 26.7%；而 correctness-only 部分几乎没衰减（166→155，93.4%）。在 441 个 (aux_first, aux_last) 格子里 71 个触发，论文观测点 (30, 8) 落在触发区。

**口径对齐**：Q.3 明写 *Dynamic resampling checks variance in correctness plus termination reward and excludes the format term, with at most six resampling rounds. The final optimization reward and logged advantages include all three terms. The detector reads those logged advantages after resampling.*——v6 E19 把 λ_stop 接到动态组存活的方向是对的，但 v4 P1 用含 format 的 `full_rewards` 方差与论文「排除 format」不一致；应新增 correctness+termination 第三流。

## 四、E23 Table 14 六行全重放与 (ρ,η) 相图

默认 (ρ=0.85, η=0.10) 下 **6/6** 与论文 Action 一致：

| 模型 | 阶段 | U 首→末 | 保留率 | Δa(pp) | U 分支 | acc 分支 | 论文 Action |
|---|---|---:|---:|---:|---|---|---|
| Qwen | Initial | 239→195 | 81.59% | 7.00 | ✓ | ✗ | Refresh (Executed) |
| Qwen | Replacement 1 | 196→163 | 83.16% | 9.47 | ✓ | ✗ | Refresh (Executed) |
| Qwen | Replacement 2 | 181→152 | 83.98% | 6.59 | ✓ | ✗ | Refresh (Replay) |
| MiMo | Initial | 245→153 | 62.45% | 14.28 | ✓ | ✓ | Refresh (Executed) |
| MiMo | Replacement 1 | 199→143 | 71.86% | 14.50 | ✓ | ✓ | Refresh (Executed) |
| MiMo | Replacement 2 | 152→150 | 98.68% | 6.63 | ✗ | ✗ | Keep (Replay) |

Qwen 三行都是**仅 U 分支**触发（Δa 7.00 / 9.47 / 6.59 全部 < 10），MiMo 前两行**双条件都满足**（+14.28 / +14.50），MiMo 末行两条件都不满足故保留——逐字验证了 Appendix D 的三句原话。

相图 70 格：42 格与固定三窗口有分化、28 格六行全替换。分化只能来自 MiMo 末阶段，解析边界是 ρ ≥ 0.9868 或 η ≤ 0.0663。**五个真正执行过的决策在默认参数下与固定三窗口完全相同**；唯一差异来自未执行的 offline replay。这比 v6 的「A-RSI ≡ Fixed-3」更精确。

## 五、E24 池规模相图与结构性不可分离

论文实际设置是**初始池 500、替换池 400**，而 v1–v6 原型一律用 400。在 32 个（池规模 × 衰减率）格子里，32 个仍与 Fixed-3 完全相同，0 个出现非零端点差，首次刷新窗口的可取值只有 **[3]**。

**本轮最关键的识别批评**：Eq.(4) 的 n_min=3、ℓ=2 规定第一次可判定就在窗口 3，而固定三窗口的首次换池点恰也是 3。所以 Appendix U 要的 *random-refresh control on a fixed three-window schedule* 本身就是一个与检测器下界对齐的对照——**两臂在设计上无法把「检测器选时」与「最小观察期」分开**。要真正检验选时，固定窗口对照必须把首次换池点移到 3 之外（2 / 4 / 5）或随机化刷新时刻。

> 原型的学习者只有一条暴露坍缩通路，无法涌现论文 §6.3 那种跨模型分化；E24 的『全格子无法分离』是**原型动力学的结构性结果**，不能直接外推到真实栈。论文层面的分化证据来自 E23 用 Table 14 一手数字做的六行重放，而那次分化只出现在未执行的 offline replay。

Table 12 的 +2.05 还同时改了池内容、池大小（500→400）与是否刷新三件事，论文原句：*the gain cannot be assigned specifically to adaptive timing: the observed random-refresh decisions coincide with a three-window schedule*

## 六、对前七轮结论的更新

**被推翻 / 修正**

| 前七轮表述 | 本轮修正 |
|---|---|
| 「论文从未给出 σ_train，0.52 纯粹是情景假设」 | Q.3 给了四个训练种子（sd 0.4635，95% CI [0.263, 1.728]）；0.52 是同种子控制器变体 sd；是**量级锚点**而非主训练臂 σ_train |
| 「池一律 400」 | 初始池 **500**、替换池 400；+2.05 同时改变池大小 |
| 「57.77 是公开基线」 | 57.77 是 **St**（100 GRPO updates 后），S0 = 56.65；相对 S0 总增益 +4.40 |
| 「主增益 +3.28」 | 论文 Table 16 写 **+3.27**（舍入前算差值） |
| 「1000 题独立审计 = 全部答案一致」 | 那是 Appendix F 的 1,000 题子集；全库 Table 13 里 hr **1,922/1,927** 有 5 个并列歧义；App.G 是 800 整图 + 200 plot-region |
| 「附录到 P/Q」 | 实际 **A–V 共 22 个** |
| 「MM-Zero 59% 可比性待核对」 | Appendix T 给出一手出处；且作者主动撤回过一项指控 |
| 「License 完全无一手材料」 | p23 有 MM-Vet 数据集 CC BY-NC 4.0，但**不是论文许可**，仍不能闭合 abs 页字段 |
| 「v4 P1 双流日志口径正确」 | Q.3 明确动态重采样排除 format、检查 correctness+termination；原型需新增第三流 |
| 「A-RSI ≡ Fixed-3 是特定参数下的巧合」 | 32 格全重合；根因是 **n_min=3 让首次触发最早在窗口 3**，与固定三窗口首换点对齐 |

**被强化**：§23 ✗「最优刷新时机未被证明」（Table 26 一手全表）、Appendix U 固定窗口对照缺口、§31 每臂一次、§26 噪声标尺、v5 E12 功效分析、v6 E20「Holm 后只剩主增益」、v6 E19 的 λ_stop 修复方向、v5 E13 兜底口径（Appendix S「no reading」一手对应）。

**仍无法闭合**：`.tex` 机构细分、Vision-Zero 独立书目行、主训练臂终点的实测 σ_train、v2 / Comments / Journal-ref / License（论文许可）/ endorsers / 会议 venue、GPU 型号与成本、项目仓库代码、社区独立复现。

## 七、下一步（按优先级重排）

1. **把固定窗口对照的首次换池点移出窗口 3**：Fixed-2 / Fixed-4 / Fixed-5 与随机化时刻，每臂 ≥3 seeds。这是绕开 n_min=3 结构混淆的唯一办法，也是 Appendix U 真正需要的实验。
2. **实测主训练臂终点的 σ_train**：Q.3 的四种子不是主臂终点；需在真实栈上跑 ≥3 独立训练臂，把 E21 的区间收窄。
3. **三因素拆解 Table 12 的 +2.05**：{池内容} × {池大小 400/500} × {触发/固定}，每个单元 ≥3 seeds，主终点 S23 与 S32。
4. **新增 correctness+termination 第三流日志**：按 Q.3 口径排除 format，重跑 v4 P1 与 v6 E19。
5. **把论文 pending 的 ±λ_stop 分叉做完**（8192 / 16384 双预算、1000 题固定框）。
6. 引用审计四层分级、`.tex` 与剩余元数据清理。

## 八、工程产物与复跑

```bash
python test_prototype.py   # 54 项
python test_v3.py          # 47 项
python test_v4.py          # 61 项
python test_v5.py          # 67 项
python test_v6.py          # 65 项
python test_v7.py          # v7 自检
python main_v7.py          # 产出 results/v7/
python config_lock.py      # 一手事实自检
```

`results/v7/` 含 5 张图、`metrics_v7.json`、`summary_v7.md`、`dashboard_v7.html`。`config_lock.py` 已扩到第八轮事实。

## 九、来源

- **一手**：`https://arxiv.org/pdf/2610.38568v1`（本地 50 页，PyMuPDF 全部逐页提取；本轮重点 p2/3/10/11/12/23/26/27/28/29/32/33/35/38/40/41/42/43/44/45）；用户提供的 abs 页一手文本。
- `A_RSI_第八轮_全文逐页闭合与口径再校订.md`（本轮一手校订附录）。
- `A_RSI_第七轮_文献与元数据收口.md`、`A_RSI_第七轮_正文补读与文献校订.md`、`A_RSI_v6_正文补读与固定窗口对照.md`。
- 前七轮本地报告与 `results/*/metrics*.json`。
- 本轮原型数值全部来自 `results/v7/metrics_v7.json`，可本地复跑。

> 带「论文 / §xx / Appendix X」前缀的数字来自 arXiv 一手页面；带「原型 / v7」前缀的数字来自本地代码。Q.3 四种子是 plateau check，不是主训练臂终点方差。
