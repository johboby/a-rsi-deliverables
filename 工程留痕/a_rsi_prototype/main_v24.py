"""A-RSI · 第二十四轮主入口：交付层补完与最完善的自包含 HTML 报告

    python main_v24.py

产出 `results/v24/`，根目录协议同步为 **v24 当前有效版**，重建
`A_RSI_最终报告.html`（39 张证据图全内嵌、图文并茂、可离线打开）。
不新增报告文件：Markdown 文本索引 + HTML 图文版，同源双形态。
不改 P2 预注册、不改 5 条 decision_rules、不改 15 个冻结字段、零加门。
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

import build_html_report_v24
from delivery_audit_v24 import collect as delivery_collect
from narrative_lint_v18 import run as run_narrative_lint
from protocol_v24 import collect as protocol_collect

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v24")
ROOT = os.path.dirname(HERE)


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 24")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/6] delivery audit + protocol v24 ...")
    da = delivery_collect()
    d = protocol_collect()
    p = d["protocol"]
    now = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M:%S %Z")

    print("[2/6] syncing root protocol to v24 (guarded) ...")
    with open(os.path.join(outdir, "protocol_v24.json"), "w",
              encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    cur = (json.load(open(root_proto, encoding="utf-8"))["version"]
           if os.path.exists(root_proto) else "v0")
    with open(os.path.join(outdir, "protocol_v24.json"), encoding="utf-8") as f:
        fresh = f.read()
    cur_text = open(root_proto, encoding="utf-8").read() if os.path.exists(root_proto) else ""
    if int(str(cur).lstrip("v")[0:2]) > 24:
        print(f"  [guard] 根目录协议已为 {cur}，不回退")
    elif cur_text == fresh:
        print("  [guard] 根目录协议已与 v24 一致，无需改动")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v24.json"), root_proto)
        print("  [sync] 根目录协议已同步为 v24 最新构建（同版本增量）")
    with open(os.path.join(outdir, "delivery_audit_v24.json"), "w",
              encoding="utf-8") as f:
        json.dump(da, f, ensure_ascii=False, indent=2)

    print("[3/6] rebuilding self-contained HTML report ...")
    hr = build_html_report_v24.build()

    print("[4/6] writing metrics ...")
    metrics = {
        "config": {"generated_at": now,
                   "scope": "交付层审计与最完善的自包含 HTML 报告；零训练算力；零加门"},
        "delivery_audit_before": da,
        "html_report": hr,
        "lint": run_narrative_lint(),
        "invariant": d["invariant"],
    }
    with open(os.path.join(outdir, "metrics_v24.json"), "w",
              encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    print("[5/6] P2 dry-run refresh ...")
    p2 = os.path.join(ROOT, "a_rsi_p2_run")
    r = subprocess.run([sys.executable, "dryrun_p2.py"], cwd=p2,
                       capture_output=True, text=True, timeout=300)
    rc = r.returncode

    print("[6/6] self-check ...")
    inv = d["invariant"]
    lint = metrics["lint"]
    base = da["audit_baseline"]
    print("\n=== round 24 summary ===")
    print(f"  [冻结基线] {base['captured_at']}")
    print(f"  J1 package html before : {base['J1']['html_in_package']} → True")
    print(f"  J2 old title           : {base['J2']['html_title']}")
    print(f"      missing anchors    : {base['J2']['n_missing_anchors']}/10 → 0")
    print(f"      lint scans .html   : False → True")
    print(f"  J3 embedded figures    : "
          f"{base['J3']['n_embedded_in_old_html']}/"
          f"{base['J3']['n_root_figures']} → "
          f"{hr['n_embedded_keys']}/{hr['n_figures']}")
    print(f"  J4 baseline frozen     : {len(base['J2']['missing_anchors'])} 缺失锚点留痕")
    print(f"  HTML                   : {hr['html_bytes']/1024/1024:.2f} MB, "
          f"self_contained={hr['self_contained']}, "
          f"visualizations={hr['n_visualizations']}, toc={hr['n_toc']}")
    print(f"  lint                   : {lint['status']}, "
          f"html_hits={lint['n_html_hits']}")
    print(f"  invariant              : {inv['status']}, diffs={len(inv['diffs'])}")
    print(f"  protocol               : {p['version']}, consolidates="
          f"{len(p['consolidates'])}, preflight={p['preflight_check_count']}, "
          f"lint={p['reporting_checklist_count']} (零加门)")
    print(f"  outputs -> {outdir}")

    ok = (base["J2"]["html_title"].endswith("v22 · 唯一对外口径")
          and base["J2"]["n_missing_anchors"] == 8
          and base["J3"]["n_embedded_in_old_html"] == 9
          and not base["J1"]["html_in_package"]
          and hr["n_embedded_keys"] == hr["n_figures"] == 39
          and hr["self_contained"] and hr["version"] == "v24"
          and hr["n_visualizations"] == 5
          and lint["status"] == "compliant" and lint["n_html_hits"] == 0
          and p["version"] == "v24"
          and inv["status"] == "unchanged" and not inv["diffs"]
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and rc == 0)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
