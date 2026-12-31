"""A-RSI · 第十轮（计划冻结层）自检：python test_v10.py"""
from __future__ import annotations

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_lock import PAPER, validate_paper
from experiments_v5 import SIGMA_EVAL, required_n
from plan_v10 import (DELTA_MAIN, DELTA_NOISE, DELTA_PRIMARY, DELTA_SD,
                      SIGMA_HIGH, SIGMA_LOW, SIGMA_POINT, OUT, V8_METRICS,
                      g0_gate, g1_gate, g2_gate, g3_gate, power_table)

PASS: list[str] = []


def check(name: str, cond: bool) -> None:
    assert cond, f"FAILED: {name}"
    PASS.append(name)
    print(f"  ok  {name}")


def _hash_of(doc: dict) -> str:
    payload = {k: v for k, v in doc.items() if k != "hash"}
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False,
                                     sort_keys=True).encode("utf-8")).hexdigest()[:16]


def main() -> None:
    print("== 第十轮一手事实 ==")
    check("config_lock self-check passes", validate_paper() == [])
    check("143 locked facts", len(PAPER) == 143)
    authors = PAPER["abs_page_authors_expanded"].value
    check("20 expanded authors", len(authors) == 20
          and authors[0] == "Yu Liu" and authors[-1] == "Jian Luan")
    links = PAPER["abs_page_links"].value
    check("four abs link entries", len(links) == 4
          and all(k in links for k in ("view_license", "tex_source",
                                       "html_experimental", "endorsers")))
    check("view license type still unresolved",
          "未给出" in links["view_license"])
    vz = PAPER["vision_zero_reference_entry"].value
    check("Vision-Zero reference is in-paper",
          "2509.25541" in vz and "Qinsi Wang" in vz
          and "International Conference on Learning Representations, 2026" in vz)
    check("Vision-Zero entry uses URL not arXiv-preprint form",
          "https://arxiv.org/abs/2509.25541" in vz
          and "arXiv preprint arXiv:2509.25541" not in vz)
    check("Vision-Zero ICLR 2026 is NOT A-RSI venue",
          PAPER["vision_zero_reference_entry"].status == "resolved"
          and "不是 A-RSI 的" in PAPER["vision_zero_reference_entry"].note)
    scan = PAPER["arxiv_number_scan"].value
    check("13 arXiv numbers incl. self", len(scan) == 13
          and "2610.38568" in scan and "1912.01588" in scan)
    check("2509.25541 absent from arXiv-number scan (root cause)",
          "2509.25541" not in scan)
    html = PAPER["html_experimental"].value
    check("HTML experimental accessible with 32 sections",
          html["accessible"] and html["sections"] == 32
          and "19 Audit: Is Our Own Gain Real?" in html["notable"])
    tex = PAPER["tex_source_robots"].value
    check("TeX Source entry exists but content blocked",
          tex["entry_exists"] and not tex["content_accessible"]
          and "robots" in tex["reason"])

    print("== 功效函数与表 ==")
    pt = power_table()
    check("four delta rows", len(pt) == 4)
    for row in pt:
        for key, sigma in (("n_sigma_low", SIGMA_LOW),
                           ("n_sigma_point", SIGMA_POINT),
                           ("n_sigma_high", SIGMA_HIGH)):
            check(f"n({row['delta']}, σ={sigma}) matches required_n",
                  row[key] == required_n(row["delta"], sigma))
    main_row = next(r for r in pt if r["delta"] == DELTA_MAIN)
    check("148 / 406 / 5310 headline",
          [main_row["n_sigma_low"], main_row["n_sigma_point"],
           main_row["n_sigma_high"]] == [148, 406, 5310])
    check("primary gain needs 1 arm at any sigma",
          all(r[k] <= 5 for r in pt if r["delta"] == DELTA_PRIMARY
              for k in ("n_sigma_low", "n_sigma_point", "n_sigma_high")))
    check("sigma_eval consistent",
          abs(SIGMA_EVAL - 0.12020815280171308) < 1e-12)
    check("delta ladder ordered",
          DELTA_MAIN < DELTA_NOISE < DELTA_SD < DELTA_PRIMARY)

    print("== 决策门函数 ==")
    check("G0 No-Go is non-blocking",
          g0_gate(False)["go"] is False and g0_gate(False)["blocking"] is False)
    check("G0 Go when repo public", g0_gate(True)["go"] is True)
    check("G1 Go on ct acc_only=0 + monotone",
          g1_gate(0, True)["go"] is True)
    check("G1 No-Go when acc branch fires", g1_gate(3, True)["go"] is False)
    check("G2 No-Go below 0.17", g2_gate(0.0942)["go"] is False)
    check("G2 Go at/above 0.17", g2_gate(0.17)["go"] is True)
    check("G3 Go only when σ<0.5 and n≤200",
          g3_gate(0.2626, 148)["go"] is True
          and g3_gate(0.4635, 406)["go"] is False
          and g3_gate(1.7282, 5310)["go"] is False)
    check("G3 is the only blocking gate",
          g3_gate(0.2626, 148)["blocking"] is True
          and all(not g["blocking"] for g in (g0_gate(False), g1_gate(0, True),
                                              g2_gate(0.0942))))

    print("== 落盘的预注册与预演 ==")
    prereg_path = os.path.join(OUT, "prereg_v10.json")
    check_path = os.path.join(OUT, "plan_check_v10.json")
    check("prereg_v10.json exists", os.path.exists(prereg_path))
    check("plan_check_v10.json exists", os.path.exists(check_path))
    with open(prereg_path, encoding="utf-8") as f:
        pr = json.load(f)
    with open(check_path, encoding="utf-8") as f:
        pc = json.load(f)
    check("prereg hash is reciprocal", _hash_of(pr) == pr["hash"])
    check("prereg hash 16 hex", len(pr["hash"]) == 16)
    check("start_date not fabricated", pr["start_date"] is None
          and "未拍板" in pr["start_date_status"])
    check("tier B recommended", pr["tier"] == "B")
    check("B arms 51 exclusive / 48 with reuse",
          pr["tiers"]["B"]["arms_exclusive"] == 51
          and pr["tiers"]["B"]["arms_with_reuse"] == 48)
    check("supersedes prereg_v8", pr["supersedes"]["file"] == "prereg_v8.json"
          and len(pr["supersedes"]["hash"]) == 16)
    check("six research questions", len(pr["research_questions"]) == 6)
    check("four gates / one blocking", len(pr["gates"]) == 4
          and sum(g["blocking"] for g in pr["gates"]) == 1)
    check("eight design rows", len(pr["design_matrix"]) == 8)
    check("five milestones", len(pr["milestones"]) == 5)
    check("power table in prereg matches function",
          pr["power"]["table"] == pt and pc["power_recomputed"]["matches_prereg"])
    check("three logging streams", len(pr["logging_contract"]["streams"]) == 3)
    check("three conclusion grades", len(pr["statistics"]["conclusion_grading"]) == 3)
    check("do-not-do list covers key traps",
          any("406" in x for x in pr["do_not_do"])
          and any("61.05" in x for x in pr["do_not_do"])
          and any("plateau" in x for x in pr["do_not_do"]))
    check("three pending decisions", len(pr["pending_decisions"]) == 3)
    ev = pr["round10_evidence"]
    check("round10 evidence recorded",
          all(k in ev for k in ("abs_page", "html_experimental",
                                "vision_zero_reference", "tex_source",
                                "locked_facts"))
          and ev["locked_facts"] == 143)

    print("== 与 v8 基线对齐 ==")
    with open(V8_METRICS, encoding="utf-8") as f:
        v8 = json.load(f)
    a = pc["baseline_alignment"]
    check("max |δ| from v8 = 0.0942",
          abs(a["v8_max_abs_delta"] - max(
              abs(c["mean_diff"]) for c in
              v8["e25_identifying_timing"]["comparisons"])) < 1e-12)
    check("v8 Holm 0 reject", a["v8_holm_n_reject"] == 0)
    check("v8 timing main effect zero",
          abs(a["v8_e26_timing_effect"]) < 1e-9)
    check("v8 dominant acc -> U",
          a["v8_e27_full_dominant"] == "acc" and a["v8_e27_ct_dominant"] == "U"
          and a["v8_e27_ct_acc_only"] == 0)
    check("v8 prereg hash preserved", len(a["v8_prereg_hash"]) == 16)
    check("arm accounting 51 / 48", pc["arm_accounting"]["B_exclusive"] == 51
          and pc["arm_accounting"]["B_with_R6_reuse"] == 48)
    g3s = pc["gate_rehearsal"][3]["scenarios"]
    check("G3 rehearsal: exactly one Go",
          sum(s["go"] for s in g3s) == 1 and g3s[0]["go"] is True)
    check("G0/G1/G2 rehearsal recorded",
          [g["gate"] for g in pc["gate_rehearsal"][:3]] == ["G0", "G1", "G2"])
    check("closure status separates closed vs open",
          len(pc["closure_status"]["still_open"]) >= 5
          and any("Vision-Zero" in x for x in
                  pc["closure_status"]["closed_this_round"]))

    print("== 交付物 ==")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for fn in ("A_RSI_后续研究计划.md", "A_RSI_后续研究计划_路线图.png",
               "A_RSI_第十轮_证据收口与预注册冻结.md"):
        check(f"artifact exists: {fn}", os.path.exists(os.path.join(root, fn)))

    print(f"\nALL {len(PASS)} CHECKS PASSED")


if __name__ == "__main__":
    main()
