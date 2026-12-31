"""A-RSI · 第十八轮自检：python test_v18.py"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audit_v18 import (ABS_SNAPSHOT, DELTA_DESIGN, DELTA_V8, FINDINGS,
                       VERIFIED_OK, budget_surface, n_for_power,
                       phase0_circularity, scan_json_string_numbers)
from config_lock import PAPER, validate_paper
from narrative_lint_v18 import load_canonical, run as run_narrative_lint
from protocol_v18 import (PREFLIGHT_CHECKS_V18, config_v17_historical,
                          config_v18, preflight_check_v18)
from stats_v12 import PREREG_V10_HASH

HERE = os.path.dirname(os.path.abspath(__file__))
V18 = os.path.join(HERE, "results", "v18")
ROOT = os.path.dirname(HERE)
P2 = os.path.join(ROOT, "a_rsi_p2_run")
PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def L(p: str) -> dict:
    return json.load(open(p, encoding="utf-8"))


def main() -> None:
    print("== 基础 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("143 条一手事实不变（书目页动态字段不塞进 config_lock）",
          len(PAPER) == 143)
    check("冻结 prereg_v10 hash 不变", PREREG_V10_HASH == "dfe29ca653d5d60b")

    print("== R1 · Phase 0 循环依赖 ==")
    c = phase0_circularity()
    check("Phase 0 显式产出清单不含 δ", c["phase0_produces_delta"] is False)
    check("v17 待拍板项确实要求 Phase 0 确认 δ_true",
          c["pending_item"] is not None and "Phase 0" in c["pending_item"]
          and "δ_true" in c["pending_item"])
    check("README 已删除『Phase 0 后认定 δ_true 非零』",
          c["readme_claims_phase0_decides_delta"] is False)
    check("预注册自己禁止用 v8 原型作先验",
          c["prereg_forbids_v8_prior"] is True)
    check("δ 唯一来源标注为 v8 原型层",
          "v8" in c["delta_only_source"] and "metrics_v8" in c["delta_only_source"])
    check("R1 finding 写明『判定不可执行』",
          "不可执行" in c["finding"])
    check("R1 副发现写明内部 pilot 会触发 SSR 偏倚",
          "SSR" in c["secondary_finding"])
    cfg = L(os.path.join(P2, "p2_config.json"))
    ph0 = cfg["phases"][0]
    check("配置里 Phase 0 显式 produces_delta=False",
          ph0["produces_delta"] is False
          and all("δ_true" not in x for x in ph0["produces"]))
    check("配置里 Phase 0 明确 must_not_do 三条",
          len(ph0["must_not_do"]) == 3
          and any("判定 δ_true" in x for x in ph0["must_not_do"]))
    check("配置里 δ_design 已声明且状态为待拍板",
          cfg["delta_design"] == DELTA_DESIGN
          and cfg["delta_design_status"] == "PENDING_DECISION_HIGHEST_PRIORITY")
    check("δ_design 来源纯由 δ_min 派生、非原型数据",
          "δ_min" in cfg["delta_design_source"]
          and "零外部数据" in cfg["delta_design_source"])
    check("v8 的 0.0942 降级为对照、不作判据",
          cfg["delta_v8_observation"] == DELTA_V8
          and "不作判据" in cfg["delta_v8_role"])
    check("Phase 1 不再写 C+ 400 作为档位",
          "C+ 400" not in cfg["phases"][1]["gate"]
          and "550" in cfg["phases"][1]["gate"])
    check("Phase 3 已改五判定分支与 V18–V24",
          "五判定分支" in cfg["phases"][3]["name"]
          and "V23" in cfg["phases"][3]["gate"]
          and "第四分支" not in cfg["phases"][3]["name"])

    print("== R2 · 预算曲面 ==")
    s = budget_surface()
    h = s["headline"]
    check("δ=0 逐位复现 v15 的 67 / 191 / 2,536",
          h["delta_0"] == {"s=0.2626": 67, "s=0.4635": 191,
                           "s=1.7282": 2536})
    check("δ_design=0.085 → 194 / 550 / 7,323",
          h["delta_design_0.085"] == {"s=0.2626": 194, "s=0.4635": 550,
                                      "s=1.7282": 7323})
    check("δ_v8=0.0942 逐位复现协议 243 / 692",
          h["delta_v8_0.0942"]["s=0.2626"] == 243
          and h["delta_v8_0.0942"]["s=0.4635"] == 692)
    check("δ_design = δ_min / 2 = 0.085",
          abs(s["delta_design"] - 0.17 / 2) < 1e-12)
    check("δ_design 来源声明为零外部数据",
          "零外部数据" in s["delta_design_source"])
    check("单调性 170 点网格验证为真",
          s["monotone_check"]["monotone"] is True
          and s["monotone_check"]["grid_points"] == 170)
    check("power 从 δ=0 到 δ=0.16 递减",
          s["monotone_check"]["power_at_0"]
          > s["monotone_check"]["power_at_0.16"])
    check("max 规则把双维降成单维", "n(δ_design,σ)" in s["max_rule"])
    check("σ 维度 ×1.77 → n ×2.85",
          abs(s["elasticity"]["sigma_axis"]["factor_sigma"] - 1.765) < 0.02
          and abs(s["elasticity"]["sigma_axis"]["factor_n_at_delta0"] - 2.851)
          < 0.02)
    check("δ 维度 n ×2.9（与 σ 量级相当）",
          abs(s["elasticity"]["delta_axis"]["factor_n_point_sigma"] - 2.88)
          < 0.05)
    check("成本上修到 3,300 次训练",
          "3,300" in s["cost_note"] and "1,200" in s["cost_note"])
    check("曲面含 8 个 δ 情景 × 3 个 σ 情景", len(s["rows"]) == 8
          and all(len(r["n"]) == 3 for r in s["rows"]))
    check("σ CI 上界用未取整值（消除 ±1 取整差）",
          "sigma_ci_upper_exact" in s
          and n_for_power(DELTA_V8, s["sigma_ci_upper_exact"]["s=0.2626"])
          == 243)

    print("== R3/R4 · 叙述漂移 ==")
    drift = scan_json_string_numbers()
    check("修订后 current 漂移归零",
          drift["by_scope"].get("current", 0) == 0)
    check("frozen 预注册保留留痕、不改写",
          drift["by_scope"].get("frozen", 0) >= 1)
    check("historical 修订与数据表保留留痕",
          drift["by_scope"].get("historical", 0) >= 1)
    check("V22 盲区已写明（字符串内嵌数字）",
          "字符串" in drift["blind_spot"])
    plan = L(os.path.join(P2, "run_plan.json"))
    check("run_plan 已随 phases 重生成（无 C+ 400 / 第四分支）",
          "C+ 400" not in plan["phase_gates"][1]["gate"]
          and "五判定分支" in plan["phase_gates"][3]["name"])
    lint = run_narrative_lint()
    check("V23 叙述 lint compliant", lint["status"] == "compliant")
    check("V23 扫当前有效文档（含唯一报告）+ 3 份 JSON",
          lint["n_docs_scanned"] >= 5)
    check("canonical 动态来自当前有效协议（v18 及后续）",
          int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 18
          and int(str(load_canonical()["protocol_version"]).lstrip("v")) >= 18
          and load_canonical()["preflight"] == 20
          and load_canonical()["lint"] == 24)

    print("== R5 · abs 页三分类 ==")
    check("三分类键齐备",
          set(ABS_SNAPSHOT) >= {"resolved", "dynamic_placeholder",
                                "not_obtained", "config_lock_boundary"})
    check("resolved 含提交时间戳 / 大小 / v1 / DOI / 20 作者",
          "10:03:42" in ABS_SNAPSHOT["resolved"]["submitted"]
          and "13,832 KB" in ABS_SNAPSHOT["resolved"]["source_size"]
          and "v1" in ABS_SNAPSHOT["resolved"]["version"]
          and "10.48550" in ABS_SNAPSHOT["resolved"]["doi"]
          and ABS_SNAPSHOT["resolved"]["authors_20"].count(",") == 19)
    check("dynamic_placeholder 含 Loading... 与 BibTeX loading...",
          any("Loading" in x for x in ABS_SNAPSHOT["dynamic_placeholder"]["items"])
          and any("BibTeX" in x
                  for x in ABS_SNAPSHOT["dynamic_placeholder"]["items"]))
    check("动态占位符定义写明『不判空、不作否定性断言』",
          "不判空" in ABS_SNAPSHOT["dynamic_placeholder"]["_definition"])
    check("not_obtained 含 license / venue / endorsers / 仓库代码",
          any("license" in x for x in ABS_SNAPSHOT["not_obtained"]["items"])
          and any("venue" in x for x in ABS_SNAPSHOT["not_obtained"]["items"]))
    check("config_lock 边界声明：只收 PDF 正文一手事实",
          "PDF 正文" in ABS_SNAPSHOT["config_lock_boundary"])

    print("== 协议 v18 与统计契约零变更 ==")
    p = L(os.path.join(ROOT, "A_RSI_统一执行协议.json"))
    m = L(os.path.join(V18, "metrics_v18.json"))
    a = L(os.path.join(V18, "amendment_v18.json"))
    inv = m["invariant"]
    check("根目录协议为 v18/v19 当前有效版",
          int(str(p["version"]).lstrip("v")) >= 18)
    check("合并 9–10 份 / 20 pre-flight / 24 lint",
          len(p["consolidates"]) >= 9
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24)
    check("零变更断言比对 15 字段、差异 0",
          inv["checked_fields"] == 15 and inv["diffs"] == []
          and inv["status"] == "unchanged"
          and inv["p2_prereg_still_valid"] is True)
    check("五判定分支数不变",
          len(p["endpoints"]["equivalence"]["decision_rules"]) == 5)
    check("δ_min / 主对比 / TOST z 未改",
          "0.17" in p["endpoints"]["equivalence"]["H0"]
          and "2.926405" in p["endpoints"]["equivalence"]["z_basis"]
          and p["design"]["primary"] == "A-RSI − Fixed-5")
    check("删掉不可执行的 Phase 0 判定 δ_true 项",
          not any("Phase 0 实测后确认 δ_true" in x
                  for x in p["still_pending_decisions"]))
    check("δ_design 拍板项升为最高优先级",
          "δ_design" in p["still_pending_decisions"][0]
          and "最高优先级" in p["still_pending_decisions"][0])
    check("预算设计与 Phase 0 契约写入协议",
          p["budget_design"]["delta_design"] == DELTA_DESIGN
          and len(p["phase0_contract"]) == 4
          and len(p["phase0_must_not_do"]) == 2)
    check("amendment 声明统计契约不变、预注册不改写",
          "不改" in a["statistical_contract_invariant"]
          and "不改写" in a["prereg_note"])
    check("三处 hash 一致",
          m["config"]["prereg_hash"] == a["prereg_v10_hash_unchanged"]
          == p["prereg_hash_unchanged"] == PREREG_V10_HASH)
    check("P2 预注册 hash 未变",
          L(os.path.join(P2, "prereg_p2.json"))["p2_prereg_hash"]
          == "85fa3ded8fbbf9ac")

    print("== pre-flight 20 条 ==")
    check("20 条检查、编号唯一", len(PREFLIGHT_CHECKS_V18) == 20
          and len({x["id"] for x in PREFLIGHT_CHECKS_V18}) == 20)
    check("P19/P20 齐备", {"P19", "P20"} <=
          {x["id"] for x in PREFLIGHT_CHECKS_V18})
    p17 = preflight_check_v18(config_v17_historical())
    p18 = preflight_check_v18(config_v18())
    check("v17 时态配置 noncompliant 且命中 P19/P20",
          p17["status"] == "noncompliant"
          and {x["id"] for x in p17["violations"]} == {"P19", "P20"})
    check("v17 的 18 条基础检查仍全过", p17["v17_base_status"] == "compliant")
    check("v18 配置 compliant 20/20",
          p18["status"] == "compliant" and len(p18["passed"]) == 20)
    bad = dict(config_v18()); bad["delta_design_source"] = "v8 原型观测值"
    check("δ_design 来自 v8 被 P19 拦截",
          any(x["id"] == "P19" for x in
              preflight_check_v18(bad)["violations"]))
    bad2 = dict(config_v18()); bad2["phases"] = [{"gate": "C+ 400 选档"}]
    check("配置内陈旧内嵌数字被 P20 拦截",
          any(x["id"] == "P20" for x in
              preflight_check_v18(bad2)["violations"]))

    print("== 发现、已验证项与产物 ==")
    check("5 项发现（3 high / 2 medium）", len(FINDINGS) == 5
          and sum(f["severity"] == "high" for f in FINDINGS) == 3)
    check("5 项已验证（含单调性与取整修正）", len(VERIFIED_OK) == 5
          and any("取整" in x for x in VERIFIED_OK))
    for fn in ("metrics_v18.json", "amendment_v18.json", "protocol_v18.json",
               "abs_snapshot_v18.json", "canonical_v18.json",
               "figure_v18_surface.png", "figure_v18_drift.png",
               "figure_v18_protocol.png", "dashboard_v18.html"):
        check(f"artifact exists: {fn}", os.path.exists(os.path.join(V18, fn)))
    for fn in ("A_RSI_预算设计修订.json", "A_RSI_abs页元数据快照.json",
               "A_RSI_第十八轮_证据卡.png", "A_RSI_第十八轮_预算曲面.png",
               "A_RSI_第十八轮_叙述漂移.png",
               "A_RSI_第十八轮_预算设计与叙述漂移.md"):
        check(f"root artifact exists: {fn}",
              os.path.exists(os.path.join(ROOT, fn)))
    check("run_plan 重生成成功", m["run_plan_regen"]["plan_rc"] == 0
          and m["run_plan_regen"]["plan_status"]
          == "PLAN_ONLY_NO_TRAINING_EXECUTED")
    check("首次扫描 current=5（历史证据）/ 当前重扫=0",
          m["drift_first_scan"]["by_scope"]["current"] == 5
          and m["drift_after"]["by_scope"].get("current", 0) == 0)
    check("P2 runs/ 仍为空、manifest 未生成",
          (not os.path.isdir(os.path.join(P2, "runs"))
           or not os.listdir(os.path.join(P2, "runs")))
          and not os.path.exists(os.path.join(P2, "run_manifest.json")))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
