"""A-RSI · 第二十五轮主入口：冻结原点核验、协议确定性、报告与成果包补完

    python main_v25.py

产出 `results/v25/`，根协议同步为 **v25 当前有效版**，重建
`A_RSI_最终报告.html`（新增第 25 轮章节与取代清单可视化），刷新
`A_RSI_最终成果.zip`（协议与 HTML 同源）。

**不改写 `prereg_p2.json`**；三个冻结 hash、15 个契约字段、
5 条 decision_rules、20 pre-flight / 24 lint 全部不变（零加门）。
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import zipfile

import build_html_report_v24
from narrative_lint_v18 import run as run_narrative_lint
from prereg_reconciliation_v25 import collect as recon_collect
from protocol_v25 import collect as protocol_collect

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v25")
ROOT = os.path.dirname(HERE)
P2 = os.path.join(ROOT, "a_rsi_p2_run")


def rebuild_package() -> dict:
    """刷新成果包：同源双形态报告、v25 协议、v25 工程留痕。"""
    zp = os.path.join(ROOT, "A_RSI_最终成果.zip")
    updates = {
        "A_RSI_最终报告.md": os.path.join(ROOT, "A_RSI_最终报告.md"),
        "当前有效/A_RSI_最终报告.html": os.path.join(ROOT, "A_RSI_最终报告.html"),
        "当前有效/A_RSI_统一执行协议.json": os.path.join(ROOT, "A_RSI_统一执行协议.json"),
        "工程留痕/a_rsi_prototype/results/v25/metrics_v25.json":
            os.path.join(OUT, "metrics_v25.json"),
        "工程留痕/a_rsi_prototype/results/v25/protocol_v25.json":
            os.path.join(OUT, "protocol_v25.json"),
    }
    fd, tmp = os.path.join(ROOT, "_pkg_tmp.zip"), None
    with zipfile.ZipFile(zp, "r") as zin, \
         zipfile.ZipFile(fd, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        names = zin.namelist()
        for item in zin.infolist():
            data = (open(updates[item.filename], "rb").read()
                    if item.filename in updates else zin.read(item.filename))
            zout.writestr(item, data)
        # 新增 v25 工程文件（若尚未收录）
        have = set(names)
        for fn in ("prereg_reconciliation_v25.py", "protocol_v25.py",
                   "main_v25.py", "test_v25.py"):
            arc = "工程留痕/a_rsi_prototype/" + fn
            path = os.path.join(HERE, fn)
            if arc not in have and os.path.exists(path):
                zout.write(path, arc)
                have.add(arc)
        for fn in ("metrics_v25.json", "protocol_v25.json",
                   "reconciliation_v25.json"):
            arc = "工程留痕/a_rsi_prototype/results/v25/" + fn
            path = os.path.join(OUT, fn)
            if arc not in have and os.path.exists(path):
                zout.write(path, arc)
                have.add(arc)
    shutil.move(fd, zp)
    with zipfile.ZipFile(zp) as z:
        n = z.namelist()
        return {
            "size_mb": round(os.path.getsize(zp) / 1024 / 1024, 2),
            "n_entries": len(n),
            "html_same": z.read("当前有效/A_RSI_最终报告.html")
                         == open(os.path.join(ROOT, "A_RSI_最终报告.html"), "rb").read(),
            "protocol_same": z.read("当前有效/A_RSI_统一执行协议.json")
                             == open(os.path.join(ROOT, "A_RSI_统一执行协议.json"), "rb").read(),
            "protocol_version":
                json.loads(z.read("当前有效/A_RSI_统一执行协议.json"))["version"],
            "v25_engineering": sum(1 for x in n if "/v25/" in x or
                                   x.endswith("_v25.py")),
        }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 25")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/7] frozen-origin reconciliation + protocol v25 ...")
    rc = recon_collect()
    d = protocol_collect()
    p = d["protocol"]
    now = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M:%S %Z")

    print("[2/7] syncing root protocol to v25 (guarded, deterministic) ...")
    with open(os.path.join(outdir, "protocol_v25.json"), "w",
              encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    cur = (json.load(open(root_proto, encoding="utf-8"))["version"]
           if os.path.exists(root_proto) else "v0")
    if int(str(cur).lstrip("v")[0:2]) > 25:
        print(f"  [guard] 根目录协议已为 {cur}，不回退")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v25.json"), root_proto)
        print("  [sync] 根目录协议已同步为 v25 确定性构建")
    with open(os.path.join(outdir, "reconciliation_v25.json"), "w",
              encoding="utf-8") as f:
        json.dump(rc, f, ensure_ascii=False, indent=2)

    print("[3/7] writing metrics_v25 (drives HTML v25 section) ...")
    metrics = {
        "config": {"generated_at": now,
                   "scope": "冻结预注册端到端原点核验；不改写冻结文件；零训练算力；零加门"},
        "reconciliation": rc,
        "protocol": p,
        "invariant": d["invariant"],
    }
    with open(os.path.join(outdir, "metrics_v25.json"), "w",
              encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    print("[4/7] rebuilding self-contained HTML report (v25 section) ...")
    hr = build_html_report_v24.build()

    print("[5/7] refreshing final package (same-source dual report) ...")
    pkg = rebuild_package()

    print("[6/7] P2 dry-run refresh ...")
    r = subprocess.run([sys.executable, "dryrun_p2.py"], cwd=P2,
                       capture_output=True, text=True, timeout=300)
    dry_rc = r.returncode

    print("[7/7] self-check ...")
    lint = run_narrative_lint()
    inv = d["invariant"]
    k1 = rc["K1"]
    print("\n=== round 25 summary ===")
    print(f"  frozen origin          : {k1['prereg_hash']} "
          f"({k1['prereg_version']}) → protocol {p['version']}")
    print(f"  K1 reconciliation      : {k1['n_items']} 条 {k1['counts']}")
    print(f"      conflicts          : {k1['conflict_ids']} / "
          f"superseded {k1['superseded_ids']}")
    print(f"  K2 lint coverage       : 15 fields / prereg_scanned="
          f"{rc['K2']['prereg_in_lint_targets']} / "
          f"narrative paths in fields="
          f"{len(rc['K2']['narrative_paths_in_invariant_fields'])}")
    print(f"  K4 deterministic build : package protocol same="
          f"{pkg['protocol_same']} / html same={pkg['html_same']}")
    print(f"  HTML                   : {hr['html_bytes']/1024/1024:.2f} MB, "
          f"figs={hr['n_embedded_keys']}, viz={hr['n_visualizations']}, "
          f"toc={hr['n_toc']}")
    print(f"  lint                   : {lint['status']}, "
          f"reconciliation_hits={lint['n_reconciliation_hits']}, "
          f"html_hits={lint['n_html_hits']}")
    print(f"  invariant              : {inv['status']}, diffs={len(inv['diffs'])}")
    print(f"  protocol               : {p['version']}, consolidates="
          f"{len(p['consolidates'])}, preflight={p['preflight_check_count']}, "
          f"lint={p['reporting_checklist_count']} (零加门)")
    print(f"  package                : {pkg['size_mb']} MB / "
          f"{pkg['n_entries']} entries / v25 工程 {pkg['v25_engineering']}")
    print(f"  outputs -> {outdir}")

    ok = (k1["n_items"] == 16 and k1["conflict_ids"] == ["P5", "P7"]
          and k1["superseded_ids"] == ["P6"]
          and p["version"] == "v25"
          and p["deterministic_build"]["status"] == "fixed_in_v25"
          and pkg["protocol_same"] and pkg["html_same"]
          and pkg["protocol_version"] == "v25"
          and hr["n_embedded_keys"] == 39 and hr["self_contained"]
          and hr["n_visualizations"] == 6
          and "sec-v25" in open(os.path.join(ROOT, "A_RSI_最终报告.html"),
                                encoding="utf-8").read()
          and lint["status"] == "compliant"
          and lint["n_reconciliation_hits"] == 0
          and inv["status"] == "unchanged" and not inv["diffs"]
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and dry_rc == 0)
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
