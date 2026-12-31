# A-RSI v6：正文补读、固定窗口对照与论文 pending 实验的原型补完

> 第七轮。8 个配对种子；v1–v5 的任何文件与结果均未被改动。
> **边界**：解析式玩具 Learner，不含 Qwen3-VL / vLLM / 真实基准；功效分析中的 σ_train=0.52 是情景假设，论文从未给出该量；E19 是修复原型结构性盲点后的**机制版**，不是论文数值复现。

## 一句话结论

**本轮从本地 PDF 逐字补读了前六轮漏掉的正文 §6/§7 与 Appendix F/G，拿到五组硬证据；其中最重要的是论文自己承认『首次两次刷新恰与三窗口重合』且『未证明检测器选时优于固定时刻』。原型独立复现了这句自承（A-RSI 与 Fixed-3 的刷新计划完全相同、配对端点差 0），并用 §6.3 的一手计数重放出 Qwen 触发 / MiMo 保留、而固定三窗口会无差别替换两者的分化。此外把论文明确标为 *pending* 的终止系数匹配训练分叉补成可运行实验，验证了 Appendix G 的『触发 ≠ 掌握』，并复现了 9,999 次置换检验的四轴校正结构。**

## 一、第七轮一手补读（PDF v1 第 13/14/30/31 页）

前六轮覆盖了 §11–§32 中的部分附录段落；正文 §6/§7 与 Appendix F/G 的下列原句首次逐字核对。

### 1.1 §6.1：论文自己点名的因果识别缺口

> the first two realized random-refresh decisions coincide with a three-window schedule ... without establishing that the detector selects a better time than a fixed schedule

同一节还写明：*These variants share control runs and training histories; they are not independent replications.*（Table 5 的变体共享对照运行与训练历史，不是独立重复）。

**Table 4 完整数值（8192 token，Macro11）**

| 策略 | S21 | S23 | S32 | 新题 |
|---|---:|---:|---:|---:|
| A-RSI | 59.84 | 60.40 | 61.05 | 800 |
| No-Refresh | 58.48 | 58.35 | – | 0 |
| Continuous | 59.47 | 59.74 | 60.64 | 3200 |
| Periodic | 59.22 | 59.91 | 59.89 | 1200 |
| Frontier | 59.76 | 59.83 | 59.59 | 800 |

No-Refresh 的 S32 是短横线——§28 健康门失败后停跑，与 v4/v5 的兜底口径实验一致。

### 1.2 §6.3：两个模型在同一阶段的决策分化

论文给出四个具体计数：MiMo 初始池 245→153（62.45%）、第一替换池 199→143（71.86%）均触发；第二替换池 152→150（98.68%）、准确率 +6.63 分则保留。Qwen 第二替换池 181→152（83.98%）、准确率 +6.59 分则请求替换。原句是 **A fixed three-window schedule would replace both.**

### 1.3 §7.1 / Appendix F / Appendix G：审计规模与 pending 实验

| 项 | 一手数值 / 原句 |
|---|---|
| 生产 checker 指定检查 | 15,780/16,000 通过；220 失败 = two variants on each of 110 choice tasks |
| 候选 checker | 16,000/16,000 |
| 实际记录回应 | 3,760/16,000 是选择回应；候选只改 1 个分数 |
| 论文定性 | *These results expose a parser vulnerability without establishing widespread exploitation by the trained model.* |
| 生成任务独立审计 | Appendix F：1,000 题 / mv·ref·ca·tab·sc 各 200，1,000/1,000 答案与图像哈希一致；ga 与 hr 不在该有限审计内 |
| Eq.(6) 奖励排序余量 | 1 − λ_fmt − λ_stop = 0.6 |
| Z3 四项属性 / 实现穷举 | 321,605 情形（[0, 400] integer signal-count pairs at two accuracy boundaries）、11,935 组合、38 收据 |
| **前瞻性匹配训练分叉** | prospective matched training fork retains or removes the termination coefficient from a common accepted checkpoint, using the same pool, update count, and a fixed outcome-independent 1,000-question evaluation frame；评测 [8192, 16384] token；**training results are pending and are not included in the reported outcomes** |
| 联合干预提醒 | *Because the termination weight also affects dynamic group survival, that fork measures the combined reward-and-sampling intervention* |

**注意 16384**：前六轮只处理 4096（训练）与 8192（评测），这里出现第三档 16384，是论文 pending 分叉的评测预算之一（§26/§44 也出现）。

### 1.4 Appendix G：触发 ≠ 掌握

> The stronger statement that firing implies at least 80% accuracy is satisfiable in negation: a model with zero accuracy and zero signal fires. A signal collapse accompanied by declining accuracy also fires. The detector therefore identifies the specified refresh condition, not mastery.

这是论文对 Eq.4 最容易被误读之处的自我澄清：刷新触发只说明「学习信号按规则变了」，不说明「模型已经掌握了」。前六轮把它归入 §23 ✗，本轮拿到逐字原句。

### 1.5 Appendix G：论文里少见的 p 值

600 题、四条有序轴，Spearman 相关 -0.591 / -0.515 / -0.124 / -0.239；9,999 次置换 + 四轴校正后三条趋势成立，referring charts **adjusted p = 0.3364** 不通过；S5 准确率 1.39%、截断 88.89%。

> these diagnostics do not establish a causal effect of hops or a training advantage from difficulty-aware selection

## 二、参考文献编号：论文原文 vs 外部核实（一手校订）

第七轮文献收口报告核实了 13 个指定工作，但有**一个必须分清的证据层级**：论文 PDF 参考文献用的是会议/期刊书目格式，**并非每条都写出 arXiv 编号**。
本地 PDF 全文扫出的 arXiv 编号只有 13 个（含本文自己）：

`1912.01588` · `2010.03934` · `2203.14465` · `2402.03300` · `2503.14476` · `2503.20783` · `2504.09710` · `2505.03335` · `2505.14970` · `2505.19641` · `2505.22954` · `2603.09206` · `2610.38568`

| 工作 | 论文明列编号（一手） | 外部核实编号 | 说明 |
|---|---|---|---|
| Procgen | **1912.01588** | 1912.01588 | 论文原条目明列；曾被误猜为 1911.01587（实为天文论文），已纠正 |
| DAPO | 2503.14476 | 2503.14476 | 一致 |
| Dr. GRPO / DeepSeekMath / Absolute Zero / SynLogic / MM-Zero | 2402.03300 / 2503.20783 / 2505.03335 / 2505.19641 / 2603.09206 | 同左 | 一致 |
| R-Zero | 未列 arXiv 号（书目作 **ICLR 2026**） | 2508.05004 | 会议版与预印本版书目性质不同 |
| DeepSeek-R1 | 未列 arXiv 号（**Nature 645:633–638**, DOI 10.1038/s41586-025-09422-z） | 2501.12948 是技术报告另一版本 | 不可把 2501.12948 写成论文所引 Nature 文章的编号 |
| L1 / Reasoning Gym / ThinkLite-VL | 未列 arXiv 号（会议书目） | 2503.04697 / 2505.24760 / 2504.07934 | 编号来自外部 abs 页核实，**不是论文原文** |
| Vision-Zero | 正文提及，参考文献未取得独立完整条目 | 2509.25541（高置信候选） | 只能标「正文提及层匹配」，不能写成论文已引 |

**判断**：引用审计里「正文提及 → 作者年份映射 → 参考文献独立条目 → arXiv abs 核实」是四个不同层级。把外部核实编号回填成「论文原文给出」会制造不存在的证据。完整逐条表与全部入口状态见 `A_RSI_第七轮_文献与元数据收口.md`。

## 三、E17 固定窗口对照：论文点名却没做的实验

四臂（8 配对种子，collapse_rate=0.08）：

| 臂 | 端点均值 | 平均刷新次数 | 新题 | 首种子刷新窗口 |
|---|---:|---:|---:|---|
| A-RSI | 58.6738 | 2.00 | 800 | [3, 6] |
| Fixed-2 | 58.7148 | 3.00 | 1200 | [2, 4, 6] |
| Fixed-3 | 58.6738 | 2.00 | 800 | [3, 6] |
| Fixed-4 | 58.5981 | 2.00 | 800 | [4, 8] |

**A-RSI 与 Fixed-3 的刷新计划完全相同（[3,6]），配对端点差 = 0.000。**这不是巧合：400 题预构造池在 `collapse_rate=0.08` 下 U_w 约每三窗口跌破 0.85，所以训练日志触发器与固定三窗口在同一批池上产生同一决策序列。**原型独立复现了论文 §6.1 的自承**，并补上了机制解释。

| 比较 | 配对差值 | 95% CI | 噪声定级 | σ_train=0.52 所需 n/臂 |
|---|---:|---|---|---:|
| A-RSI − Fixed-2 | -0.0410 | [-0.0498, -0.0322] | below_same_weight_eval_noise | 2,661 |
| A-RSI − Fixed-3 | +0.0000 | [0.0, 0.0] | below_same_weight_eval_noise | 不可测（差=0） |
| A-RSI − Fixed-4 | +0.0757 | [0.0704, 0.081] | below_same_weight_eval_noise | 781 |

所有非零差值都落在 §26 噪声带内，所需 n 从 819 到 3,180。**§6.3 一手计数重放**（用论文自己的四个数字）则给出更关键的结果：

| 模型（第二替换池） | U 变化 | 保留率 | 准确率变化 | A-RSI | 固定三窗口 |
|---|---:|---:|---:|---|---|
| Qwen second replacement pool | 181→152 | 83.98% | +0.0659 | 触发 | 替换 |
| MiMo second replacement pool | 152→150 | 98.68% | +0.0663 | 保留 | 替换 |

Qwen 触发、MiMo 保留，而固定三窗口**两者都替换**。这才是固定窗口对照能识别的因果差异——论文 §6.1/§6.3 共同点名、§31 再次列为局限，但正文 Table 4 里并没有这一臂。E17 把它变成可跑的预登记模板。

## 四、E18 触发 ≠ 掌握（Appendix G 的网格版）

| 情形 | U 序列 | acc | Eq.4 | 触发时准确率 |
|---|---|---:|---|---:|
| zero_accuracy_zero_signal | [0, 0, 0] | 0% | 触发（U_drop） | 0% |
| signal_collapse_with_declining_accuracy | [200, 200, 20] | 40% | 触发（U_drop） | 40% |
| mastered_signal_intact | [200, 200, 200] | 90% | 不触发（keep） | 90% |
| mastered_but_signal_collapsed | [200, 200, 20] | 90% | 触发（U_drop） | 90% |
| acc_branch_only | [200, 200, 200] | 70% | 触发（+acc_rise） | 70% |

ρ×η 网格 36 格：零准确率零信号 36 格触发、信号坍缩伴随准确率下降 36 格、acc 分支单独 30 格；对照「已掌握且信号完好」36 格不触发。

**结论**：Eq.4 的 U 分支只看 U 的相对下降、acc 分支只看准确率上升幅度，都不含「当前准确率 ≥ 阈值」；甚至「已掌握但 U 坍缩」也会触发。刷新决策不能被解释为「模型学会了所以换题」。论文用 Z3 否定可满足给出形式证明，本实验给出可逐格检查的网格。

## 五、E19 把论文 pending 的终止系数分叉补上

**先修一个原型结构性盲点**：v1–v5 的 `V4Config` 里 `A = 1 + λ_fmt + λ_stop`、`B = λ_fmt + λ_stop`，故 **A − B ≡ 1 恒成立**；组内方差 ∝ (A−B)²，所以 λ_stop 对 variance / U_w / 学习增益完全没有影响。此前原型根本无法测量终止系数。v6 把它接到 Appendix G 所说的 *dynamic group survival*：截断但认知上本会正确的回答，在保留系数时获得 λ_stop 的部分信用，使该组重新产生非零方差并回到 U；移除时截断组恒为 0、被重采样剔除。

共同跑到窗口 4 后 fork（同 seed、同池、同更新数），两臂在窗口 5–8 的 U 序列：

| 臂 | λ_stop | U（窗口 5–8） |
|---|---:|---|
| retain_lambda_stop | 0.3 | [147, 118, 76, 40] |
| remove_lambda_stop | 0.0 | [112, 83, 46, 7] |

**三档预算下的增益差（保留 − 移除）**：

| 评测 token | 差值 | 噪声定级 | σ_train=0.52 所需 n/臂 |
|---:|---:|---|---:|
| 4096 | +0.1406 | below_same_weight_eval_noise | 227 |
| 8192 | +0.0778 | below_same_weight_eval_noise | 739 |
| 16384 | +0.0487 | below_same_weight_eval_noise | 1,886 |

**反直觉且重要**：预算越宽（4096 → 16384），终止系数的效应越小、越难测（n 从 227 升到 1,886）。因为完成率红利在长预算下自然消失——这正是 v4 用 4096→8192 做审计的同一机制，本轮把它延到第三档 16384。

**边界**：这是修复原型盲点后的机制版，不是论文数值复现。论文 Appendix G 明确写了 *training results are pending and are not included in the reported outcomes*，并提醒终止权重同时改变动态组存活，所以它是奖励+采样的联合干预。本轮只证明「这个分叉在原型里可测且效应随预算衰减」，不代替真实栈的结论。

## 六、E20 多重比较与置换检验

复现 Appendix G 的 9,999 次置换 + 四轴 Holm 校正：

| 轴 | 论文 ρ | 原型 ρ | 置换 p | Holm 调整 p | 通过 |
|---|---:|---:|---:|---:|---|
| geometry F | -0.591 | -0.7715 | 0.0001 | 0.0004 | 是 |
| geometry S | -0.515 | -0.7524 | 0.0001 | 0.0004 | 是 |
| referring charts | -0.124 | -0.0725 | 0.3087 | 0.3087 | 否 |
| counting | -0.239 | -0.4907 | 0.0001 | 0.0004 | 是 |

**结构复现**：三条强趋势轴通过，referring charts 不通过（原型调整 p = 0.3087，论文 adjusted p = 0.3364）。两者数值接近，说明「弱趋势 + 多重比较校正后不显著」这一结构在原型里成立。

对 v4/v5 的 12 个机制级差值做 Holm：校正前 1 个显著、校正后 1 个——**只有主增益 57.77→61.05 站得住**，其余 11 个（含 −0.82、−0.48）在 §26 噪声与情景 σ_train=0.52 下 p 值全部趋近 1。这与 E12 功效分析完全一致。

> 这里的 p 值用 §26 σ_eval 与**情景** σ_train=0.52 算得，是演示多重比较纪律，不是论文实测显著性；论文从未给出 σ_train。

## 七、对前六轮结论的更新

**被推翻 / 修正**

| 前六轮表述 | 本轮修正 |
|---|---|
| 「固定三窗口对照是 §31/§23 点名的缺口」 | §6.1 正文本就明写『首次两次刷新恰与三窗口重合、未证明选时更优』；§6.3 给出四个具体计数 |
| 「训练 4096 / 评测 8192 是全部预算口径」 | 还有 **16384**（pending 分叉的评测预算之一） |
| 「1000 题独立重算 = 全部答案正确」 | Appendix F 明写 ga 与 hr **不在该有限审计内**；且 §7.1 的生产 checker 另有 220/16,000 失败 |
| 「原型里 λ_stop 是可调超参」 | A−B≡1 使其对动力学**完全无影响**；v6 已修 |
| 「v4/v5 的完成率红利随预算变化」 | v4 的 train_window 不推进 `steps`，Macro11 的完成率项恒定；v6 显式推进后三档预算才真正分叉 |
| 「R-Zero / L1 / Reasoning Gym 等的 arXiv 编号已核实」 | 论文参考文献多为会议/期刊书目，**未列编号**；编号来自外部 abs 页核实，不能回填成论文原文 |
| 「Comments / Journal-ref / License 字段为空」 | 第七轮收口：只能写「原页抓取未显示、待人工浏览器复核」，不能判空 |
| 「无 v2 / 无仓库 / 无社区复现」 | 只能写「未取得证据」，不能作否定性断言 |

**被强化**：§23 ✗「最优刷新时机未被证明」（§6.1 正文自承 + E17）、§31「每条臂只训练一次」（E17/E19 的所需 n）、E12 功效分析（E20 Holm 后只剩主增益）、§26 噪声标尺（所有机制级差值仍在带内）、v5 E13 兜底口径（Table 4 的 S32 短横线）。

**仍无法闭合**：`.tex` 的 `\institute` 原文、v2、Comments、Journal-ref、License、endorsers、会议 venue、GPU 型号与成本、项目仓库代码、社区独立复现、跨种子重复估计的实测 σ_train。

## 八、工程产物与复跑

```bash
python test_prototype.py   # 54 项（v1/v2）
python test_v3.py          # 47 项
python test_v4.py          # 61 项
python test_v5.py          # 67 项
python test_v6.py          # v6 自检
python main_v6.py          # 产出 results/v6/
python config_lock.py      # 一手事实自检
```

`results/v6/` 含 5 张图、`metrics_v6.json`、`summary_v6.md`、`dashboard_v6.html`（单页离线看板）。`config_lock.py` 已扩到第七轮事实。

## 九、下一步（按优先级）

1. **实测 σ_train**：真实栈上 ≥3 独立训练臂，把 E12/E17/E19 的全部情景 n 换成实测功效曲线。
2. **把 E17 的四臂预登记模板落到真实栈**：A-RSI / Fixed-2 / Fixed-3 / Fixed-4 各 ≥3 seeds，主终点 S32 Macro11，同时报告新题预算；这是论文 §6.1 自承缺口最直接的补法。
3. **把 E19 的真实分叉做完**：论文已设计好共同 checkpoint ± λ_stop、8192/16384 双预算、1000 题固定评测框，只差训练结果；公开后可直接检验本轮「效应随预算衰减」的预测。
4. **双流日志 + 16384 预算进训练框架**：U_w 必须同时标注训练预算与评测预算。
5. **引用审计按四层分级**：正文提及 / 作者年份映射 / 参考文献独立条目 / arXiv abs 核实，避免把外部编号回填成论文原文。
6. 清掉遗留元数据（v2 / License / venue / 仓库 / GPU 成本）。

## 十、来源

- **一手**：`https://arxiv.org/pdf/2610.38568v1`（本地 50 页，第 1/13/14/30/31 页逐字提取）；`https://arxiv.org/html/2610.38568v1`（§14/§17/§26/§27/§29/§32）；用户提供的 abs 页一手文本（Subjects、DOI、提交历史、作者）。
- `A_RSI_第七轮_文献与元数据收口.md`（13 条参考文献逐条核验与全部入口状态）。
- `A_RSI_第七轮_正文补读与文献校订.md`（本轮一手校订附录）。
- 前六轮本地报告与 `results/metrics_v2.json`、`results/v3/metrics_v3.json`、`results/v4/metrics_v4.json`、`results/v5/metrics_v5.json`。
- 本轮原型数值全部来自 `results/v6/metrics_v6.json`，可本地复跑。

> 带「论文 / §xx / Appendix X」前缀的数字来自 arXiv 一手页面；带「原型 / v6」前缀的数字来自本地代码。σ_train 是情景假设，不是论文实测值。
