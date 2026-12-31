"""生成冻结的 P2 预注册 prereg_p2.json（看数据前写死）。

    python prereg_p2.py

预注册引用 v16 统一执行协议与冻结的 prereg_v10 hash，本身带内容 hash。
它不替代 v16 协议，只是把协议实例化为这一次真实栈执行。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "a_rsi_prototype"))

from preflight_p2 import canonical_hash, load_config  # noqa: E402
from stats_v12 import PREREG_V10_HASH  # noqa: E402


def build() -> dict:
    cfg = load_config()
    with open(os.path.join(HERE, "preflight_result.json"), encoding="utf-8") as f:
        pf = json.load(f)

    body = {
        "schema": "A-RSI P2 frozen preregistration / 2026-12-12",
        "protocol_version": "v16",
        "protocol_file": "../A_RSI_统一执行协议.json",
        "prereg_v10_hash": PREREG_V10_HASH,
        "p2_config_hash": pf["config_sha256_16"],
        "preflight_status": pf["status"],
        "preflight_checks": pf["n_checks"],

        "frozen_before_seeing_data": [
            "primary = A-RSI − Fixed-5（配对 seed，双尾 α=0.05，独享）",
            "secondary 固定序列顺序：Fixed-2 / Fixed-3 / Fixed-4 / Randomized；"
            "仅当 primary 显著才依次检验，Holm 校正",
            "δ_min = 0.17（resolvability 基准），敏感性基准 cross_model_0.18；"
            "声明与 σ_eval 同源，结论只写『测量分辨率基准下等效』",
            "TOST：z = z_{1−α}+z_{1−β/2} = 2.926405；双尾闭式 power；"
            "σ 用 CI 上界传播，不用点估计",
            "α 方案 = hierarchical_fourth_branch；第四分支优先级 = "
            "small_but_significant；n≥207 时不得声称 FWER 不叠加",
            "先验 DGP = real_stack_weak；τ/se 规划值 1.0，Phase 0 后回填；"
            "禁止用 v8 原型 CI 或 ρ≈0.999451 作先验",
            "C1–C6 系统契约验收项与 V18/V19/V20 三条报告 lint",
            "健康门 §28：≥97/100 正常优化器步，二次失败停跑并记录",
            "所有臂等预算：800 新题 / 2 次换池 / 400 题池；"
            "初始 500→400 池规模变化单独记录，不并入时机效应",
        ],

        "design": {
            "arms": [a["arm_id"] for a in cfg["arms"]],
            "seeds_start": cfg["seeds"],
            "arms_per_policy": "由 Phase 1 档位门按 σ CI 上界与 δ_true 决定，起步 ≥3",
            "metric": "Macro11（11 项完整测试集准确率等权均值）",
            "eval_tokens": 8192,
            "training_rollout_tokens": 4096,
            "controller": cfg["controller"],
        },

        "analysis_plan": {
            "primary": "配对差 t 检验；固定序列，不做 5 对比 Holm family",
            "secondary": "Holm，仅 primary 显著后依次进行",
            "equivalence": "TOST，90%CI ⊂ (−0.17, 0.17) → 等效性成立",
            "fourth_branch": "90%CI ⊂ (−Δ,Δ) 且 95%CI 排除 0 → "
                             "确认性（小但显著）：δ 可靠非零但小于 δ_min",
            "indeterminate": "90%CI 跨边界且 95%CI 含 0",
            "positive": "90%CI ⊂ (Δ,∞) → 确认性（阳性），转 superiority",
            "stability_V18": "bootstrap B=2000，报告四分支结论一致比例；"
                             "禁止只报其中一个终点",
            "V19": "δ 的一手 CI 溯源字段必须随报告交付",
            "V20": "C1–C6 契约证据必须随主结果一起交付",
        },

        "phase_gates": cfg["phases"],
        "stopping_rules": [
            "Phase 0 实测 σ_train 使 σ CI 上界 ≥1.7282 → G_eq No-Go，"
            "结题为『不可测』，如实报告所需 2,536 次/臂",
            "τ/se ≪ 1 且预期信息增益 <10% → 按 G3 暂缓 Phase 2，"
            "资源优先投 R6 降噪（第十六轮判据）",
            "健康门二次失败 → 停跑、记录、不静默丢弃该臂",
            "C1–C6 任一契约证据缺失 → 该臂结果不得进入分析",
        ],

        "what_this_does_not_show": [
            "不证明日志检测器选时优于固定计划（n_min=3 与 Fixed-3 结构重合）",
            "不把 +2.05 归因于新鲜度单独效应（池内容/池规模/时机三因素混杂）",
            "不把等效性结论写成『选时无用』",
            "不把原型层 δ 或 CI 当作真实栈效应量",
            "不声称单条训练臂的差值为确认性结论",
        ],

        "scope": "真实栈 P2 执行预注册；不含任何训练或评测结果；"
                 "不改动 v16 协议、prereg_v10.json 或 v1–v16 工程文件",
    }
    body["p2_prereg_hash"] = canonical_hash(body)
    target = os.path.join(HERE, "prereg_p2.json")
    # v17 审查新增的冻结保护：配置在审查后新增说明性字段、hash 会变化，
    # 但预注册冻结的是统计契约，不允许被一次普通重跑静默改写。
    if os.path.exists(target):
        existing = json.load(open(target, encoding="utf-8"))
        if existing.get("p2_prereg_hash") != body["p2_prereg_hash"]:
            print("BLOCK: prereg_p2.json 已冻结，重算 hash 不同。")
            print("  冻结 hash :", existing.get("p2_prereg_hash"))
            print("  重算 hash :", body["p2_prereg_hash"])
            print("  配置变更后应保留冻结快照；见 preflight_result.json 的 "
                  "frozen_config_hash_at_prereg / config_sha256_16 / "
                  "statistical_fields_unchanged。")
            print("  如确需修订预注册，须显式新建 amendment 文件，不覆盖本文件。")
            return existing
    else:
        with open(target, "w", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False, indent=2)
    return body


if __name__ == "__main__":
    b = build()
    print("p2_prereg_hash:", b["p2_prereg_hash"])
    print("preflight:", b["preflight_status"], b["preflight_checks"], "checks")
    print("frozen items:", len(b["frozen_before_seeing_data"]))
