# A-RSI v8：官方项目页一手闭合与四条下一步的预注册实验

> 第九轮。8 个配对种子；v1–v7 的任何文件与结果均未被改动。
> **边界**：解析式玩具 Learner，不含 Qwen3-VL / vLLM / 真实基准；E26 的绝对值不是论文复现，可对照的是三因素结构；Q.3 四种子是 plateau check，不是主训练臂终点方差；E28 原型侧是解析投影，不是重新评测。

## 一句话结论

**官方项目页终于找到了，而且它自己把第八轮的识别批评写成了原文："What it does not show: that the log picks a better moment than a fixed schedule"、"+2.05 is evidence for the combined policy, not for freshness alone"、"Window 1 of at least 3 on this pool, too early to decide"。** 第九轮把第八轮列的四条下一步真正跑完：E25 把固定对照首次换池点移出窗口 3 并配成等新题预算，证明「可分离但单次运行不足以检出」（Holm 后 0/5 显著，最乐观仍需 406 次/臂）；E26 用 2×2×2 把 +2.05 拆成池内容 / 池规模 / 时机，发现**时机主效应恰为 0**；E27 补上 Q.3 的 correctness+termination 第三流，发现**排除 format 会把 Eq.4 的主导分支从 acc 翻成 U**，即 v4 P1 的结论是口径错误造成的；E28 从 Table 11 一手重算出 59% 与 80% 两个保留率，把论文给社区的报告规范变成可填的表；E29 产出可冻结的预注册文档。另外补读 PDF p24/25，拿到 Table 7/8/9/10 的完整数值，把中文二手的几个数字全部锚定到一手。

## 一、第九轮新取得的一手来源：官方项目页

**`https://seerray-lab.github.io/A-RSI`** —— `已核实存在（第九轮首次取得）`。导航原文：*Paper arXiv Code coming soon Demo interactive*，即 **`Code coming soon`**、Demo interactive。前八轮一直写「不能断言存在，也不能断言不存在」，本轮可以改成：页面确实存在、代码标注即将放出、尚无公开仓库内容。

### 1.1 官方自我限定（第八轮结论的独立背书）

| 项目页原句 | 对应前轮结论 |
|---|---|
| *once the training log says a pool is spent, random fresh tasks keep the loop climbing* | ✓ 支持「日志能识别池耗尽」 |
| *that the log picks a better moment than a fixed schedule* | ✓ 支持 ✗「detector finds the best refresh time」 |
| *One training run per policy. Replacement also shrinks the active pool from 500 to 400 tasks, so +2.05 is evidence for the combined policy, not for freshness alone.* | ✓ 支持第八轮 E24 的三因素混淆判断，且更明确 |
| *Both executed refreshes came after three windows, where a three-window schedule would also refresh.* | ✓ 支持 §6.1 / Appendix A.3 的三窗口重合 |
| *The results support the implemented fresh-pool policy in this run, without establishing that the detector selects a better time than a fixed schedule.* | ✓ 支持「不能归因于自适应时机」 |
| *Window 1 of at least 3 on this pool, too early to decide.* | ✓ 支持第八轮 `n_min=3` 结构性下界 |
| *Shown to you; the controller never sees it.* | ✓ 支持零泄漏 |
| *scores 59.59 against 59.89 for refreshing every two windows (−0.30)* | ✓ 与 §6.1 的 −0.30 一致 |

### 1.2 交互演示里的一手数字

`Pool 1 · old · 500 tasks`；`Uw = 239`；`85% of w1 = 203`；`Lit = Uw: distinct logged prompts whose 8 rollouts got different rewards. The count is from the paper; which cells are lit is illustrative.`。S11–S32 全序列：St 57.77 / S11 58.08 / S12 58.25 / S13 58.75 / S21 59.84 / S22 60.12 / S23 60.4 / S31 60.24 / S32 61.05。`St = 57.77 from the results text; S11–S32 from the Qwen benchmark table; U counts and Δa from the appendix controller table; pool mixes from the appendix.`。头条 `57.77 → 61.05 Macro11 after eight continuation windows on Qwen3-VL-8B`、`+2.05 over continued training on the old pool at matched window 6 (60.40 vs 58.35)`、`800 vs 3,200 fresh tasks for 61.05, against 60.64 for refreshing every window (timing and selection both differ)`。

**`8 / 8 tested replacement-selection rules scored below a random draw`** 已核对：Table 5 的七个 four-window 变体（−2.63 / −1.90 / −2.40 / −0.82 / −0.48 / −0.05 / −1.19）加 Table 4/5 的 Frontier（−1.45）正好 8 个，全部低于各自随机对照；项目页是汇总，不是新实验。

## 二、PDF p24/25 补读：Table 7/8/9/10

第八轮把 50 页全部逐页提取，但逐字核对的重点页里没有 p24/25。本轮补上。

### 2.1 Table 7（Appendix A.1，p24）

| 臂 | Accuracy (gain over St) | Fresh tasks | Gain/1k | LJ | Trunc. % | Sentinel |
|---|---:|---:|---:|---:|---:|---|
| St (start) | 57.77 | 0 | – | 54.83 | 14.34 | WATCH |
| No-Refresh | Halted at S31 | 0 | – | – | – | – |
| Frontier | 59.59 (+1.82) | 800 | 2.28 | 58.19 | 8.14 | OK |
| Periodic | 59.89 (+2.12) | 1,200 | 1.77 | 58.4 | 10.33 | OK |
| Continuous | 60.64 (+2.87) | 3,200 | 0.9 | 59.12 | 8.44 | OK |
| A-RSI | 61.05 (+3.27) | 800 | 4.09 | 59.54 | 4.16 | OK |

LJ averages judge accuracy over the same eleven benchmarks; Truncation is pooled over 22,042 items; sentinel uses the 114 retained yes/no items. Parentheses give the gain over St. 这一张表把 AILog 等中文二手里的「截断率 14.34%→4.16%」「LJ 54.83→59.54」「+3.27」全部锚定到一手；也说明 **Frontier 与 A-RSI 同用 800 题却差 1.45 分**，数据效率 2.28 vs 4.09 的差别来自选题而不是题量。

### 2.2 Table 8 / 9 / 10

Table 8 四类视觉类型（St → A-RSI，括号内为截断率变化）：**Geometry** 56.19→59.83 (+3.64, 截断 -13.84pp)；**Chart** 79.63→81.66 (+2.03, 截断 -0.88pp)；**Table** 70.96→72.99 (+2.03, 截断 -7.20pp)；**Counting** 54.81→61.74 (+6.94, 截断 -10.74pp)。「science MC sets 无视觉类型标注、被排除」。

Appendix A.2 原句：*This comparison evaluates the complete refresh intervention, including replacing the original pool with a newly constructed pool; it does not isolate freshness from every difference in pool composition.*；A.3 原句：*Those observed actions coincide with a fixed three-window schedule. Consequently, the existing trajectory does not establish an advantage of history-dependent timing over that schedule.*。Table 10 给出八行 stable-format 差值：-2.63(-2.60) / -1.90(-1.95) / -2.40(-2.37) / -0.82(-0.90) / -0.48(-0.58) / -0.05(-0.01) / -1.19(-1.26) / -1.45(-1.40)，并注明「descriptive single-run estimates」「shared random control」「not independent replications」。

## 三、Vision-Zero 书目行与元数据复核

**外部一手书目行已取得**：*Vision-Zero: Scalable VLM Self-Improvement via Strategic Gamified Self-Play*，arXiv:2509.25541，2025-09-29；代码 `https://github.com/wangqinsi1/Vision-Zero`、HF `https://huggingface.co/papers/2509.25541`。外部一手书目行（arXiv abs / 腾讯新闻）；A-RSI 论文 References 里的独立条目仍未取得，不能据此断言该文被正式引用。

`https://export.arxiv.org/abs/2610.38568v1` 复核：仅 v1（2026-10-28 10:03:42 UTC, 13,832 KB）；Subjects Artificial Intelligence (cs.AI)；DOI https://doi.org/10.48550/arXiv.2610.38568。搜索索引片段曾出现 '(pending registration)'，直接抓取的 export abs 正文未显示该字样；两种抓取口径不一致，需人工浏览器复核。**仍未显示的字段**：v2、Comments、Journal-ref、License / view license、Authors 展开列表、会议 venue。按前八轮纪律，仍只能写「原页抓取未显示」，不能判空；p23 的 MM-Vet CC BY-NC 4.0 是数据集许可，不闭合论文 License。

## 四、E25：把固定窗口对照的首次换池点移出窗口 3

第八轮 E24 的结论是「Appendix U 要的对照在设计上不可分离」：`n_min=3, ℓ=2` 让第一次可判定就在窗口 3，而 Fixed-3 首次换池也在 3。E25 把固定臂改成**等新题预算**（每臂恰好 2 次换池 / 800 题），只改时刻：Fixed-2 (2,5)、Fixed-3 (3,6)、Fixed-4 (4,7)、Fixed-5 (5,7)，外加每 seed 随机化首次换池点（∈{2,4,5}）。

| 臂 | 首次换池 | S32 | 实际换池 | 新题 |
|---|---:|---:|---:|---:|
| A-RSI | w3 | 58.6738 ± 0.0245 | 2 | 800 |
| Fixed-2 | w2 | 58.6655 ± 0.0188 | 2 | 800 |
| Fixed-3 | w3 | 58.6738 ± 0.0245 | 2 | 800 |
| Fixed-4 | w4 | 58.6204 ± 0.0268 | 2 | 800 |
| Fixed-5 | w5 | 58.5796 ± 0.0347 | 2 | 800 |
| Randomized | w4 | 58.6122 ± 0.0451 | 2 | 800 |

| 对比 | δ (pp) | 噪声定级 | Holm p | 每臂所需 n (Q.3 σ=0.4635) |
|---|---:|---|---:|---:|
| A-RSI − Fixed-2 | +0.0083 | below_same_weight_eval_noise | 1.0 | 52,246 |
| A-RSI − Fixed-3 | +0.0000 | below_same_weight_eval_noise | 1.0 | 1,000,000,000 |
| A-RSI − Fixed-4 | +0.0534 | below_same_weight_eval_noise | 1.0 | 1,263 |
| A-RSI − Fixed-5 | +0.0942 | below_same_weight_eval_noise | 1.0 | 406 |
| A-RSI − Randomized | +0.0616 | below_same_weight_eval_noise | 1.0 | 949 |

**Holm 后 0/5 显著**。A-RSI 首次刷新恒在窗口 3；与 Fixed-3 差恰为 0，与首次换池点在 3 之外的四个臂都出现非零差（A-RSI − Fixed-2、A-RSI − Fixed-4、A-RSI − Fixed-5、A-RSI − Randomized），但最大也只有 +0.0942 pp（A-RSI − Fixed-5），低于 §26 同权重评测差 0.17。**结论从「不可分离」推进为「可分离、等预算，但单次运行不足以检出」**——最乐观（A-RSI − Fixed-5，δ=+0.0942）仍需 406 次/臂；若想检出任意时刻差异（最小 δ=0.0083，A-RSI − Fixed-2），需要 52,246 次/臂，现实不可行。

## 五、E26：2×2×2 拆开 +2.05

项目页：*One training run per policy. Replacement also shrinks the active pool from 500 to 400 tasks, so +2.05 is evidence for the combined policy, not for freshness alone.* E26 把 combined 拆成{池内容 reused/fresh} × {池规模 400/500} × {时机 fixed3/detector}，每单元 8 配对种子。

| 池内容 | 池规模 | 时机 | S23 | S32 |
|---|---:|---|---:|---:|
| reused | 400 | fixed3 | 58.2832 | 58.3085 |
| reused | 400 | detector | 58.2832 | 58.3085 |
| reused | 500 | fixed3 | 58.3244 | 58.3899 |
| reused | 500 | detector | 58.3244 | 58.3899 |
| fresh | 400 | fixed3 | 58.4415 | 58.6738 |
| fresh | 400 | detector | 58.4415 | 58.6738 |
| fresh | 500 | fixed3 | 58.4528 | 58.6862 |
| fresh | 500 | detector | 58.4528 | 58.6862 |

| 主效应 / 交互 | δ (pp) | 配对 95% CI |
|---|---:|---|
| 池内容 reused→fresh | +0.3308 | [0.3159, 0.3457] |
| 池规模 400→500 | +0.0469 | [0.0343, 0.0595] |
| 时机 fixed3→detector | +0.0000 | [0.0, 0.0] |
| content×size @detector | -0.0690 | – |

**时机主效应恰为 0** 不是巧合：第八轮 E24 已证 `n_min=3` 让检测器与 Fixed-3在默认参数下产生完全相同的决策序列，所以这一维在当前设置下不贡献任何端点差。池内容与池规模都非零，且两者有交互（fresh 效应在 400 池 +0.3653、500 池 +0.2963）。论文实际混合水平（初始 500 → 替换 400）的参考单元 S32 = 58.6717。

> This comparison evaluates the complete refresh intervention, including replacing the original pool with a newly constructed pool; it does not isolate freshness from every difference in pool composition.

## 六、E27：第三流 correctness+termination（排除 format）

Q.3 一手原句：*Dynamic resampling checks variance in correctness plus termination reward and excludes the format term, with at most six resampling rounds. The final optimization reward and logged advantages include all three terms. The detector reads those logged advantages after resampling.*。v8 新建 `StreamRecord(r_c, r_fmt, r_stop)`：**动态重采样按 ct 方差筛组**，检测器在同一批保留组上读含三项的 logged advantages。

| 口径 | 首窗口保留组 | (ρ=0.85,η=0.10) 主导分支 | u_only | acc_only | both |
|---|---:|---|---:|---:|---:|
| full 方差筛组（v4 P1，含 format） | 363 | acc | 0 | 3 | 0 |
| ct 方差筛组（Q.3，排除 format） | 268 | U | 4 | 0 | 2 |
| 仅 correctness | 206 | – | – | – | – |

首窗口 format 分量额外保留 **95** 个「仅格式有信号」的组，把 U_w 序列抬平、让 acc 分支反客为主；换成 Q.3 口径后 U_w 从 268 单调衰减到 38，主导分支翻成 **U**，与论文 §6.3「The accuracy condition never fires alone」一致。**Q.3「排除 format」不是形式细节，而是会改变 Eq.4 主导分支的实质口径**；v4 P1 的 acc 主导结论由此被修正。

Appendix D 的 α 扫描（终止项占辅助信号的比例）：3/11 个 α 触发，首次触发在 **α=0.8**。即排除 format 后，终止项须占辅助信号约八成以上，第二次刷新才由终止项坍缩驱动——v6 E19 把 λ_stop 接到 dynamic group survival 的修复方向得到一手口径依据。

## 七、E28：按论文自己的规范报告

> Zero-data self-improvement results should report, at a minimum, the base model at the same relaxed limit, the truncation rate of every model, and the gain at two or more limits. A gain that falls sharply with the limit is partly a gain in finishing.

从 Appendix B Table 11 一手数字重算（相对**同一输出预算下**的未训练 base）：

| 模型 | 4096 增益 | 8192 增益 | 保留率 | 截断 4096→8192 |
|---|---:|---:|---:|---|
| MM-Zero v5 (released weights) | 4.18 | 2.46 | 58.9% | 2.84%→0.87% |
| A-RSI, S32 | 4.08 | 3.25 | 79.7% | 6.82%→3.44% |

未训练基座白拿 +2.00，MM-Zero v5 保留 59%、A-RSI 保留 80%——正是 Appendix B 与 Appendix T 的两个数。Table 7 同时给出五个臂的截断率、LJ 与 114 题 yes/no sentinel，满足「报告每个模型截断率」。**第九轮起所有结论必须注明评分口径**：Table 7 的 61.05 与 Table 11 的 58.16 不是同一把尺子。

原型侧三档预算（4096 / 8192 / 16384）解析投影的 retention ≈ 0.48，展示「同一批权重在多预算下重打分」的报告规范。

## 八、E29：可冻结的预注册文档

`results/v8/prereg_v8.json`，SHA-256 前 16 位 `421ef3fbd61f066e`。要点：

- 主终点：**S32 Macro11 差值（A-RSI − 固定时刻随机刷新对照）**，主对比 **Fixed-4 或 Randomized（首次换池点 ≠ 3）**
- 每臂最少 3 seeds、探索性 8 seeds；确认性最乐观需 406 次/臂
- 排除规则：健康门失败重试一次、二次失败停跑；兜底估计量 `S23 matched-window comparison（含 No-Refresh 尚未停止时）`、`last-observation-carried-forward sensitivity interval`
- 多重比较：Holm-Bonferroni，α=0.05，family = E25 五个固定/随机时刻对照
- 日志契约：correctness + termination 方差，排除 format，最多 6 轮；检测器读 重采样后组的 logged advantages（含三项）；三流 U_corr/U_ct/U_full
- 三因素拆解：2×2×2：池内容(reused/fresh) × 池大小(400/500) × 时机(fixed3/detector)

## 九、对前八轮结论的更新

**新闭合**

| 前轮状态 | 第九轮 |
|---|---|
| 「项目仓库不能断言存在，也不能断言不存在」 | **项目页已核实存在**；`Code coming soon`，尚无公开代码 |
| 「+2.05 同时改变三件事」是论文表注推断 | 项目页原句 `One training run per policy. Replacement also shrinks the active pool from 500 to 400 tasks, so +2.05 is evidence for the combined policy, not for freshness alone.` 独立确认 |
| 「n_min=3 结构性下界」是原型推断 | 项目页交互演示 `Window 1 of at least 3 ... too early to decide` |
| 「MM-Zero 59% / A-RSI 80%」散见二手 | Table 11 一手数字重算：0.5885 / 0.7966 |
| 中文二手的截断率、LJ、+3.27 | 全部锚定到 Table 7 一手 |
| 「8/8 选题规则输给随机」未见汇总 | Table 5 七变体 + Frontier 核对，项目页汇总属实 |
| v4 P1 用 full_rewards 方差 | Q.3 口径应排除 format；**E27 证明主导分支会翻转** |
| 「A-RSI ≡ Fixed-3 不可分离」 | E25 等预算对照可分离，但 Holm 后 0/5 显著 |
| Vision-Zero 无独立书目行 | 外部一手书目行已取得；A-RSI References 内仍未取得 |

**被强化**：§23 ✗ 清单、Appendix U 固定窗口对照缺口、§31 每臂一次、Q.3 σ 锚定、v6 E20 Holm 纪律、v6 E19 的 λ_stop 修复方向、v7 E24 的 `n_min=3` 批评。

**仍无法闭合**：A-RSI 论文 References 里的 Vision-Zero 独立条目、`.tex` 机构细分、**主训练臂终点的实测 σ_train**、v2 / Comments / Journal-ref / **论文 License** / endorsers / 会议 venue / GPU 型号与成本 / 项目仓库代码（Code coming soon）/ 社区独立复现 / 论文 pending 的 ±λ_stop 真实训练结果 / 16k 公平预算对照。

## 十、下一步（按优先级重排）

1. **按 `prereg_v8.json` 在真实栈跑等预算固定时刻对照**：每臂 ≥3 seeds 起步，主对比 Fixed-5（最乐观 406 次/臂）；同时报告新题预算与三流 U_w 序列。
2. **实测主训练臂终点的 σ_train**：把 Q.3 的 [0.26, 1.73] 收窄，否则所有功效数字都还带一个数量级的不确定性。
3. **在真实栈复现 E27 的三流口径**：确认排除 format 是否真的会把 Eq.4 主导分支翻成 U；这是Q.3 与 v4 P1 之间最实质的分歧。
4. **做完论文 pending 的 ±λ_stop 匹配分叉**（8192 / 16384 双预算、1000 题固定框）。
5. **三因素实验上真实栈**：E26 的「时机主效应 = 0」若在真实栈仍成立，就等于把「自适应时机」从 +2.05 里彻底摘出去。
6. 项目仓库公开后核对实现与论文的 reward / resampling 口径；继续清理 `.tex` 与剩余元数据。

## 十一、工程产物与复跑

```bash
python test_prototype.py   # 54 项
python test_v3.py          # 47 项
python test_v4.py          # 61 项
python test_v5.py          # 67 项
python test_v6.py          # 65 项
python test_v7.py          # 69 项
python test_v8.py          # v8 自检
python main_v8.py          # 产出 results/v8/
python config_lock.py      # 一手事实自检
```

`results/v8/` 含 5 张图、`metrics_v8.json`、`prereg_v8.json`、`summary_v8.md`、`dashboard_v8.html`。`config_lock.py` 已扩到第九轮事实。

## 十二、来源

- **一手**：`https://seerray-lab.github.io/A-RSI`（第九轮首次取得）；`https://arxiv.org/pdf/2610.38568v1`（本地 50 页，PyMuPDF；本轮补 p13/24/25）；`https://export.arxiv.org/abs/2610.38568v1`；用户提供的 abs 页一手文本。
- `A_RSI_第九轮_项目页一手闭合与预注册对照.md`（本轮一手校订附录）。
- `A_RSI_第八轮_全文逐页闭合与口径再校订.md`、`A_RSI_v7_全文逐页闭合与种子锚定.md`、`A_RSI_研究总览与勘误卡.md`。
- 本轮原型数值全部来自 `results/v8/metrics_v8.json`，可本地复跑。

> 带「论文 / §xx / Appendix X / 项目页」前缀的数字来自一手；带「原型 / v8」前缀的数字来自本地代码。Q.3 四种子是 plateau check，不是主训练臂终点方差；MM-Vet 的 CC BY-NC 4.0 是数据集许可，不是论文许可。
