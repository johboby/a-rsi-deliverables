# A-RSI 第十一轮：P1 执行与 G1 判据修订

> **性质**：`A_RSI_后续研究计划.md` 里 **P1（W3–W5）** 的执行结果，零训练算力；档案轮次编号，对应计划的 P1 阶段。
> **定位**：不只是「按计划做三件事」，而是复核前轮留给 P1 的验收判据时发现一处隐含假设，把它升级成**定理 + 反例 + 判据修订**。
> **配套产物**：`results/v10/p1/`（`metrics_p1.json`、`g1_amendment.json`、`reporting_checklist.md`、三张图、离线看板）；根目录 `A_RSI_G1判据修订.json`、`A_RSI_P1_三流校验.png`、`A_RSI_P1_审计管线.png`、`A_RSI_P1_判据修订证据卡.png`。
> **校订立场**：冻结的 `prereg_v10.json`（hash `dfe29ca653d5d60b`）**不改写**，判据变更走独立 amendment；解析定理不冒充真实栈结论；审计是机制级结构对齐，不是论文逐题复刻。

---

## 摘要：把两条「经验」变成有边界条件的结论

第九/十轮留给 P1（R3）的 G1 验收判据是：

> `ct 口径 acc_only = 0` 且 `U_corr ≤ U_ct ≤ U_full`

本轮先问了一句前九轮没问的话：**这个单调性是抽样观察，还是奖励结构保证的？** 答案是后者，而且保证它的条件恰好是论文 Eq.(6) 的 `1 − λ_fmt − λ_stop > 0`。

**新发现的结构联系**：Eq.(6) 在论文里只被用来保证「正确回答的总奖励高于错误回答」（`R(r_c) − R(r_w) ≥ 1 − λ_fmt − λ_stop > 0`）。本轮证明**同一条件还保证三流筛组集合严格嵌套**。也就是说，v8 E27 观察到的「排除 format 后 Eq.(4) 主导分支从 acc 翻成 U、首窗口多出 95 个仅格式组」不是某组种子的偶然，而是由奖励量纲决定的必然。

同时构造了越界反例：若 `λ_fmt = 1.0`，`fmt` 与 `ct` 完全负相关可让 `full` 恒定，`full` 筛组会**剔除**真信号组，单调性反向失效。因此旧判据是**有条件的**，直接拿到真实栈上当无条件验收会漏掉一类失效模式。G1 判据据此从 2 条改成 C0–C3 四条；冻结的预注册不动，修订写进独立的 `g1_amendment.json`。

另外两件 P1 交付也落地了：Appendix B 报告规范从「一句话建议」变成**可执行 lint**（8 条检查项，能拦住 Table 7 / Table 11 混用等 5 类坑）；Appendix F/G 审计管线从「设计」变成**可接 CI 的脚本**（1000 题独立重算、4 类缺陷注入、16,000 指定检查）。

---

## 一、定理：三流筛组集合在论文量纲下严格嵌套

### 1.1 设定

一条 prompt 组有 8 条 rollout，每条奖励写作三分量（Q.3 口径）：

- `r_c ∈ {0, 1}`（答案正确性）
- `r_fmt ∈ [0, λ_fmt]`，`λ_fmt = 0.1`
- `r_stop ∈ [0, λ_stop]`，`λ_stop = 0.3`
- `ct = r_c + r_stop`（Q.3 的动态重采样筛组量）
- `full = r_c + r_fmt + r_stop`（检测器读的 logged advantages）

`controller.py` 文件头说明：论文的惩罚式写法 `r = r_c + λ_fmt·fmt − λ_stop·(未收尾)` 与加式写法只差常数 `λ_stop`，组内极差与方差不变，故以下定理对两种参数化同时成立。

### 1.2 引理 1　`corr ⇒ ct`

设 `A = {i : r_c,i = 1}`、`B = {i : r_c,i = 0}`。对任意 `i∈A, j∈B`：

```
ct_i − ct_j = 1 + r_stop,i − r_stop,j ≥ 1 − λ_stop = 0.7 > 0
```

`A` 组的 `ct` 落在 `[1, 1.3]`，`B` 组落在 `[0, 0.3]`，**两段不相交，间隔至少 0.7**。n 条里最少一侧有 1 条，故

```
var(ct) ≥ (n−1)/n² · (1−λ_stop)² = 7/64 × 0.49 = 0.05359375
```

比 `ε = 1e−9` 大 **5.36×10⁷ 倍**。

### 1.3 引理 2　`ct ⇒ full`

`full = ct + r_fmt`，且 `var(r_fmt) ≤ λ_fmt²/4 = 0.0025`。恒等式

```
var(full) = var(ct) + var(fmt) + 2·cov(ct, fmt)
```

配合 Cauchy–Schwarz `cov ≥ −√(var(ct)·var(fmt))`，得

```
var(full) ≥ (√var(ct) − √var(fmt))²
          ≥ (√0.05359375 − 0.05)² = 0.03294343
```

比 `ε` 大 **3.29×10⁷ 倍**，且**完全不依赖 fmt 与 ct 是否独立**——协方差再负也压不过这个下界。

### 1.4 定理与推论

> 若 `r_c∈{0,1}`、`r_fmt∈[0,λ_fmt]`、`r_stop∈[0,λ_stop]` 且 `1−λ_fmt−λ_stop>0`（Eq.(6)），则对任意组内分布：
> **`{corr 有信号} ⊆ {ct 有信号} ⊆ {full 有信号}`**
> 且 `full` 筛组相对 `ct` 筛组多留的组**恰好**是「仅格式有信号」的组。

三条直接推论：

1. `U_corr ≤ U_ct ≤ U_full` 在论文量纲下恒成立，前轮把它当验收判据不会误报——但**理由写错了**（当时以为是经验观察）。
2. v8 E27 的 95 个仅格式组、`acc → U` 主导分支翻转，由奖励结构保证，不是特定种子的偶然；这**强化**了第九轮的结论。
3. **新结构联系**：Eq.(6) 的 `1−λ_fmt−λ_stop>0` 原本只用于保证正确性排序不被辅助奖励反转；它同时保证了三流嵌套性。前九轮只用到前一半。

---

## 二、反例：条件不可省

构造归一化量纲的**合成结构反例**（明确标注：不是真实奖励值）：

```
r_c    = (1, 0, 1, 0, 1, 0, 1, 0)
r_fmt  = λ_fmt · (1 − r_c),  λ_fmt = 1.0
r_stop = 0
⇒ ct   = (1, 0, 1, 0, 1, 0, 1, 0)   var = 0.25
⇒ full = (1, 1, 1, 1, 1, 1, 1, 1)   var = 0
```

`cov(ct, fmt) = −0.25`，`var(full) = 0`。此时 **ct 有信号而 full 无信号**：按 full 方差筛组会把这个真信号组剔除，`missed_by_full = 1`，`nested_ok = False`，`U_full < U_ct`。

**λ 平面扫描**（7 档 `λ_fmt` × 5 档 `λ_stop` = 35 格）：**17 格成立、18 格失效**。论文默认 `(0.1, 0.3)` 稳在成立区；失效格全部满足 `1−λ_fmt−λ_stop ≤ 0` 或 `λ_fmt ≥ 0.6`（`√var(fmt)` 追平 `√var(ct)`）。

**这解释了为什么 G1 必须加量纲前提**：真实栈若调大格式权重、或让格式分与正确性/终止状态耦合（例如只在答错时给格式分），`cov(ct, fmt)` 可以足够负，使 full 筛组**双向失真**——既可能多留仅格式组，也可能漏掉真信号组。旧判据只检查单调数值，两种失效都覆盖不了第二种。

---

## 三、G1 判据修订（预注册纪律）

| | 旧判据（`prereg_v10.json` gates[G1]） | 新判据（amendment v11） |
|---|---|---|
| 1 | `ct` 口径 `acc_only = 0` | **C0** `1−λ_fmt−λ_stop>0`（Eq.(6) 量纲契约，定理前提） |
| 2 | `U_corr ≤ U_ct ≤ U_full` | **C1** 每窗口 `nested_ok`、`missed_by_full=0`、`missed_by_ct=0`、`var(full)=var(ct)+var(fmt)+2cov` 残差 `<1e−8` |
| 3 | — | **C2** `n_kept(full) ≥ n_kept(ct) ≥ n_kept(corr)` |
| 4 | — | **C3** `ct` 口径 Eq.(4) 的 `acc_only=0` 且 U 主导 |

在 v8 原型（8 窗口）上 **4/4 通过，`G1 = Go`**；逐窗口 `missed_by_full = 0`、`missed_by_ct = 0`、方差恒等式残差 `<1e−8`、`cov(ct,fmt)` 均值在 ±3.4×10⁻⁴ 内（format 独立生成，符合 v8 结构）。**这是原型层预演，不是真实栈结论**——G1 的真实栈校验仍按计划 W5 执行。

**预注册纪律**：冻结的 `prereg_v10.json`（hash `dfe29ca653d5d60b`）**不改写**。修订写进独立的 `A_RSI_G1判据修订.json` / `results/v10/p1/g1_amendment.json`，字段含 `prereg_hash_unchanged`、旧/新检查项与范围声明「不改主终点、不改档位、不改功效表、不重算 prereg hash」。这是把「冻结后任何判据变更留痕」从文字纪律变成可复算的文件。

---

## 四、R3：三流日志校验器与 v8 对齐

`streams_v10.py` 提供可对任意三分量日志运行的校验器：`RewardGroup → classify → derive_streams → replay_eq4 → check_g1`。用 v8 的 `rollout_v8` 重新生成 8 窗口日志喂进去，**与 v8 E27 的独立实现逐窗口逐流完全对齐**：

| 窗口 | full 筛组 | ct 筛组 | corr 筛组 | 仅格式组 | 终止项救回 | full 漏检 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 363 | 268 | 206 | 95 | 62 | 0 |
| 2 | 376 | 305 | 252 | 71 | 53 | 0 |
| 3 | 339 | 202 | 158 | 137 | 44 | 0 |
| 4 | 349 | 175 | 137 | 174 | 38 | 0 |
| 5 | 328 | 142 | 108 | 186 | 34 | 0 |
| 6 | 320 | 115 | 83 | 205 | 32 | 0 |
| 7 | 315 | 75 | 45 | 240 | 30 | 0 |
| 8 | 302 | 38 | 13 | 264 | 25 | 0 |

`full_matches / ct_matches / corr_matches` 全为 `True`。v8 的主导分支 `acc → U` 保留不变。

值得单独记一笔：**「仅格式组」从首窗口 95 单调涨到 264**，而「终止项救回的组」从 62 降到 25。前者正是 Q.3 要排除的 polluter，后者是 v6 E19 把 `λ_stop` 接到 dynamic group survival 的作用面，两者随时间此消彼长——前轮只报了首窗口的 95，本轮给出完整序列。

---

## 五、R5：报告规范 lint

`reporting_v10.py` 把 Appendix B 原句落成 **8 条检查项**：

| 编号 | 一手来源 | 必报项 |
|---|---|---|
| B1 | Appendix B | base model at the same relaxed limit |
| B2 | Appendix B | 每个模型的截断率 |
| B3 | Appendix B | 两个以上输出预算的增益 |
| S1 | §26 / §31 | 每臂训练次数 |
| S2 | Table 4 / 7 | 新题预算 |
| S3 | 第九轮纪律 | 评分口径标注 |
| S4 | Appendix P / Table 7 | 独立判官 LJ 与 114 题 yes/no sentinel |
| S5 | §28 / §31 | 健康门与停跑记录 |

演示对照：

- **坏报告**：`noncompliant`，8 条硬性缺失、2 条口径告警。被拦住的坑包括 Table 7 的 `61.05` 与 Table 11 的 `58.16` 同时出现（会产生伪增益 2.89）、只报 1 档预算增益、base 与增益档位不对齐、漏报其它臂截断率、单次运行却宣称显著。
- **规范稿**：`compliant`，0 违规 0 告警。

输出三级等级 `compliant / warn / noncompliant`；`noncompliant` 不得进入正式结论表。`reporting_checklist.md` 可直接贴进论文或复现报告。

---

## 六、R7：审计管线（可接 CI）

`audit_v10.py` 把 §7.1 / Appendix F/G 的结构落成脚本，与一手数字对齐：

| 项 | 原型 | 论文一手 |
|---|---:|---|
| 1000 题从可见量独立重算不一致 | **0** | 1,000 actually consumed training tasks |
| 指定检查 | **16,000** | 16,000 specified checks（18 变体 / 16 有期望） |
| 生产 checker 失败 | **220** | 220（110 选择题 × 2 变体） |
| 候选 checker 通过 | **16,000/16,000** | 16,000/16,000 |
| logged responses | **16,000 / 5 窗口** | 16,000 / five training windows |
| 其中 choice responses | **3,760** | 3,760 |
| 候选改动的分数 | **1** | 1 |

**独立性纪律**：答案重算只从 `Task.visual_spec` 的渲染可见量出发（几何用两条半径 + 剩余弧角、图表用像素高度与比例尺、表格用可见单元格、计数用实心圆心个数），**绝不调用 `task_gen.compute_answer`**。四族按 QUOTAS 比例取样（485/328/135/52），保证 4 类缺陷注入都有样本：答案漂移 1000、可见量与 config 不一致 485、计数图丢点 52、图像截断 1000，**全部检出**。

**两个 checker**：生产 checker 用宽松解析「文本里出现 gold token 即判对」，恰好在 gold 前缀歧义与 gold 后接无关文字两个变体上误接受（110 × 2 = 220）；候选 checker 要求完整 terminal option（严格 `\boxed{gold}` 且正常收尾），16,000 个指定检查全与期望一致。

**限定（必须随结果一起报）**：这是**机制级结构对齐**，变体文本按论文描述合成，不是真实训练日志逐字节重放；候选 checker 论文自己写明「has not been substituted into the reported training runs」。论文原句 *"These results expose a parser vulnerability without establishing widespread exploitation by the trained model"* —— **220 次失败不能扩大解释成模型普遍 reward hacking**。

---

## 七、对前轮结论的更新

### 新增闭合 / 强化

| 项 | 状态 |
|---|---|
| `U_corr ≤ U_ct ≤ U_full` 的理由 | 从「经验观察」升级为**定理**，边界条件为 Eq.(6) 量纲契约 |
| v8 E27 的 acc→U 翻转与 95 个仅格式组 | **被强化**：由奖励结构保证，不是抽样偶然 |
| Eq.(6) 的作用 | **扩展**：不只保证正确性排序，还保证三流嵌套性 |
| G1 验收 | 从 2 条改为 C0–C3 四条，补上量纲契约与协方差/漏检诊断 |
| 仅格式组序列 | 从「首窗口 95」补全为 8 窗口 95→264；终止项救回 62→25 |
| Appendix B 报告规范 | 从文字建议变成可执行 lint（8 条、三级等级） |
| Appendix F/G 审计 | 从设计变成可接 CI 的脚本，一手数字全部对齐 |

### 被强化

§23 ✗ 清单、Appendix U 固定窗口对照缺口、§31 每臂一次、Q.3 σ 锚定、v8 E25「等预算可分离但 Holm 后 0/5 显著」、v8 E26「时机主效应 = 0」、v10 G3 三情景预演、项目页 `What it does not show`。

### 仍未闭合

主训练臂终点 σ_train（R6 待测，仍是 G3 总闸）、项目仓库代码（`Code coming soon`）、`view license` 目标 URL / 许可类型、endorsers 名单、DOI 注册状态两种抓取口径不一致、`.tex` 的 `\institute` 原文、A-RSI 会议 venue、社区独立复现、论文 pending 的 ±λ_stop 真实训练结果、16k 公平预算对照。**Vision-Zero 的 ICLR 2026 仍不是 A-RSI 的 venue。**

---

## 八、对后续计划的影响

1. **M1 交付齐备**：三流日志校验报告（`metrics_p1.json` + 图 1）、报告规范检查表（`reporting_checklist.md`）、审计 CI 脚本（`audit_v10.py` + 图 2）。P1 阶段完成，下一步进入 **P2（W5–W9，等预算时刻对照 3 seeds）**。
2. **G1 判据修订不改主终点/档位/功效**：`prereg_v10.json` hash 仍为 `dfe29ca653d5d60b`；G3 三情景预演（148 / 406 / 5,310 每臂）不受影响，R6 的 σ 实测仍是总闸。
3. **真实栈 G1 校验要多做两件事**：先记录实际 `λ_fmt / λ_stop` 与 `cov(ct, fmt)`，再跑 C0–C3；若量纲契约不成立，必须使用 `ct` 口径并单列耦合诊断，不能只看单调数值。
4. **仍待拍板三件事不变**：档位（推荐 B）、实际启动日（`start_date = null`）、交付形态（Word/PPT、是否建里程碑/仓库跟踪）。
5. **审计数字随论文纪律一起引用**：任何引用 220 次失败的地方必须同时带上「未证明模型普遍利用」这句一手限定。

---

## 九、工程与复跑

```bash
python test_prototype.py   # 54 项
python test_v3.py          # 47 项
python test_v4.py          # 61 项
python test_v5.py          # 67 项
python test_v6.py          # 65 项
python test_v7.py          # 69 项
python test_v8.py          # 68 项
python test_v10.py         # 67 项
python test_p1_v10.py      # P1 自检
python main_p1_v10.py      # 产出 results/v10/p1/
python plan_v10.py         # 预注册 / 决策门预演（v10 层）
python config_lock.py      # 143 条一手事实自检
```

新增模块：`streams_v10.py`（三流 / 定理 / 反例 / Eq.4 / G1）、`reporting_v10.py`（报告 lint）、`audit_v10.py`（审计管线）、`main_p1_v10.py`（主入口）、`test_p1_v10.py`。产物写在 `results/v10/p1/`，**v1–v10 的任何结果与冻结文件均未改动**。

---

## 十、来源与限定

- **一手**：本地 `a_rsi_paper.pdf` 50 页（§3.3 的 ε、Eq.(4)、Eq.(6)、§7.1 / Appendix F/G 的审计数字、Appendix B 的报告建议、Table 6/7/11）；用户提供并已核实的 `https://arxiv.org/abs/2610.38568`、`https://seerray-lab.github.io/A-RSI`、`https://arxiv.org/html/2610.38568v1`；`config_lock.py` 143 条一手事实；`results/v8/metrics_v8.json`。
- **本轮解析结论**：`results/v10/p1/metrics_p1.json`、`g1_amendment.json`、`reporting_checklist.md`、三张图。
- **限定**：定理与反例是代数结论，不是真实栈测量；G1 结果仅 v8 原型层；审计是机制级结构对齐（数字按论文一手设定构造），不是逐题复刻；Q.3 四种子是 plateau check，不是主训练臂终点方差；MM-Vet 的 CC BY-NC 4.0 是数据集许可，不是论文许可。带「论文 / §xx / Appendix X / Table N」前缀的数字来自一手，带「原型 / P1 / v8」前缀的来自本地代码，不得混用。
