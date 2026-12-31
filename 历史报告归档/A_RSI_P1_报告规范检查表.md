| 编号 | 一手来源 | 必报项 | 检查方式 |
|---|---|---|---|
| B1 | Appendix B | base model at the same relaxed limit | 每个报告的输出预算档位都要有同预算下的未训练基座分数 |
| B2 | Appendix B | truncation rate of every model | 每个臂（含 St / No-Refresh）都要给截断率，不能用池化值代替 |
| B3 | Appendix B | gain at two or more limits | 至少两个输出预算下分别给增益，且标明预算 token 数 |
| S1 | §26 / §31 | 每臂训练次数 | 论文 Each policy arm was trained once；复现须显式写明 |
| S2 | Table 4 / Table 7 | 新题预算 | 刷新次数 × 池规模；Table 7 的 800 / 1200 / 3200 |
| S3 | 第九轮纪律 | 评分口径标注 | 必须声明是 Table 7 还是 Table 11（或自建口径） |
| S4 | Appendix P / Table 7 | 独立判官 / sentinel | LJ（Qwen2.5-14B-Instruct）与 114 题 yes/no sentinel |
| S5 | §28 / §31 | 健康门与停跑记录 | ≥97/100 正常梯度步、失败重试与二次停跑 |

**评分口径对照（不可混用）**：

| 口径 | 代表数值 | 说明 |
|---|---:|---|
| Table 7 / 十一基准 format-corrected | 61.05 | 主表口径；摘要 57.77→61.05 属于此口径 |
| Table 11 / MM-Zero 复现口径 | 58.16 | MM-Zero 对比用；**不能与 Table 7 的 61.05 相减** |
| Table 5 / 选题消融 | 60.29 | 四窗口 every-window random control 的独立对照组 |

> Zero-data self-improvement results should report, at a minimum, the base model at the same relaxed limit, the truncation rate of every model, and the gain at two or more limits.

Table 7 一手：St LJ 54.83 / 截断 14.34% / WATCH；A-RSI LJ 59.54 / 截断 4.16% / OK。

**等级**：`compliant` 全通过；`warn` 仅口径告警；`noncompliant` 有硬性缺失，不得进入正式结论表。