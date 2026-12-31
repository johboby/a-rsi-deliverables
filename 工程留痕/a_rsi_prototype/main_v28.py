"""A-RSI · 第二十八轮主入口：abs 页最终文本对齐与五类守门器

    python main_v28.py

产出 `results/v28/`，根协议同步为 **v28 当前有效版**，重建
`A_RSI_AuditStudio_MVP.html` 与 `A_RSI_最终报告.html`，刷新成果包。
构建器内置三道 node 门（内核 / DOM / 渲染），任一失败即拒绝构建。

零加门、统计契约零变更、三个冻结 hash 不变、不重跑训练。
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
import build_mvp_v26
from narrative_lint_v18 import run as run_narrative_lint
from product_mvp_v26 import collect as product_collect
from protocol_v28 import collect as protocol_collect
from round28_abs_alignment import collect as round28_collect

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "v28")
ROOT = os.path.dirname(HERE)


def refresh_package() -> dict:
    zp = os.path.join(ROOT, "A_RSI_最终成果.zip")
    updates = {
        "A_RSI_最终报告.md": os.path.join(ROOT, "A_RSI_最终报告.md"),
        "当前有效/A_RSI_最终报告.html": os.path.join(ROOT, "A_RSI_最终报告.html"),
        "当前有效/A_RSI_统一执行协议.json": os.path.join(ROOT, "A_RSI_统一执行协议.json"),
        "当前有效/A_RSI_AuditStudio_MVP.html":
            os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html"),
        "当前有效/A_RSI_AuditStudio_MVP_预览.png":
            os.path.join(ROOT, "A_RSI_AuditStudio_MVP_预览.png"),
        "当前有效/A_RSI_abs页最终文本_v28.json":
            os.path.join(ROOT, "A_RSI_abs页最终文本_v28.json"),
        "当前有效/A_RSI_abs页元数据快照.json":
            os.path.join(ROOT, "A_RSI_abs页元数据快照.json"),
    }
    fd = os.path.join(ROOT, "_pkg_tmp.zip")
    with zipfile.ZipFile(zp, "r") as zin, \
         zipfile.ZipFile(fd, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        names = zin.namelist()
        for item in zin.infolist():
            data = (open(updates[item.filename], "rb").read()
                    if item.filename in updates else zin.read(item.filename))
            zout.writestr(item, data)
        # updates 里属于**新交付物**的条目必须显式写入（否则只更新已有项）
        for arc, path in updates.items():
            if arc not in names and os.path.exists(path):
                zout.write(path, arc)
                names.append(arc)
        # 新增 v26 工程与产品源码
        have = set(names)
        for fn in ("mvp_kernel.js", "mvp_app.js", "mvp_ui.html",
                   "build_mvp_v26.py", "build_mvp_expectations.py",
                   "test_mvp_kernel.js", "test_mvp_ui.js",
                   "product_mvp_v26.py", "protocol_v27.py", "main_v27.py",
                   "test_v28.py", "test_mvp_browser.js",
                   "abs_alignment_v28.py", "round28_abs_alignment.py",
                   "protocol_v28.py", "main_v28.py"):
            arc = "工程留痕/a_rsi_prototype/" + fn
            path = os.path.join(HERE, fn)
            if arc not in have and os.path.exists(path):
                zout.write(path, arc); have.add(arc)
        for fn in ("metrics_v28.json", "protocol_v28.json",
                   "product_audit_v28.json", "round28_alignment_v28.json"):
            arc = "工程留痕/a_rsi_prototype/results/v28/" + fn
            path = os.path.join(OUT, fn)
            if arc not in have and os.path.exists(path):
                zout.write(path, arc); have.add(arc)
    shutil.move(fd, zp)
    with zipfile.ZipFile(zp) as z:
        n = z.namelist()
        return {"size_mb": round(os.path.getsize(zp)/1024/1024, 2),
                "n_entries": len(n),
                "mvp_same": z.read("当前有效/A_RSI_AuditStudio_MVP.html")
                            == open(os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html"), "rb").read(),
                "protocol_same": z.read("当前有效/A_RSI_统一执行协议.json")
                                 == open(os.path.join(ROOT, "A_RSI_统一执行协议.json"), "rb").read(),
                "html_same": z.read("当前有效/A_RSI_最终报告.html")
                             == open(os.path.join(ROOT, "A_RSI_最终报告.html"), "rb").read(),
                "v26_engineering": sum(1 for x in n if "/v26/" in x
                                       or x.endswith("_v26.py") or "mvp_" in x)}


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI round 28")
    ap.add_argument("--outdir", default=OUT)
    args = ap.parse_args()
    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)

    print("[1/7] product audit + round28 + protocol v28 ...")
    pa = product_collect()
    r28 = round28_collect()
    d = protocol_collect()
    p = d["protocol"]
    now = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M:%S %Z")

    print("[2/7] syncing root protocol to v28 ...")
    with open(os.path.join(outdir, "protocol_v28.json"), "w",
              encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    root_proto = os.path.join(ROOT, "A_RSI_统一执行协议.json")
    cur = json.load(open(root_proto, encoding="utf-8"))["version"]
    if int(str(cur).lstrip("v")[0:2]) > 28:
        print(f"  [guard] 根目录协议已为 {cur}，不回退")
    else:
        shutil.copyfile(os.path.join(outdir, "protocol_v28.json"), root_proto)
        print("  [sync] 根目录协议已同步为 v28")
    for fn, obj in (("product_audit_v28.json", pa),
                    ("round28_alignment_v28.json", r28)):
        with open(os.path.join(outdir, fn), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)

    print("[3/7] writing metrics_v28 ...")
    metrics = {
        "config": {"generated_at": now,
                   "scope": "产品 MVP 开发；行为级内核守门器；零训练算力；零加门"},
        "product_audit": pa,
        "kernel_drift": pa["J2"],
        "round27": pa["round27"],
        "round28": r28,
        "gate_layers": p["gate_layers"],
        "protocol_version": p["version"],
        "invariant": d["invariant"],
    }
    with open(os.path.join(outdir, "metrics_v28.json"), "w",
              encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    print("[4/7] rebuilding product MVP (node kernel gate inside) ...")
    mvp = build_mvp_v26.build()

    print("[5/7] rebuilding self-contained final report ...")
    hr = build_html_report_v24.build()

    print("[6/7] refreshing final package ...")
    pkg = refresh_package()

    print("[7/7] self-check ...")
    lint = run_narrative_lint()
    inv = d["invariant"]
    print("\n=== round 28 summary ===")
    print(f"  product                 : {mvp['path'].split('/')[-1]} "
          f"{mvp['bytes']/1024:.1f} KB, self_contained={mvp['self_contained']}")
    print(f"  kernel node             : {pa['verification']['kernel_node']['pass']} "
          f"max_abs={pa['verification']['kernel_node']['max_abs']}")
    print(f"  jsdom UI                : {pa['verification']['ui_jsdom']['pass']}")
    print(f"  Chromium render         : {pa['verification']['browser']['pass']}")
    print(f"  kernel drift family     : 第六形态（文档→计算内核），"
          f"{len(pa['J2']['items'])} 处数值行为漂移")
    print(f"  gate layers             : {p['gate_layers']['gate_count']} 类"
          f"（文本/内核/DOM/渲染/对齐），第 28 轮 {len(r28['findings'])} 项发现")
    print(f"  HTML report             : {hr['html_bytes']/1024/1024:.2f} MB, "
          f"figs={hr['n_embedded_keys']}, viz={hr['n_visualizations']}")
    print(f"  lint                    : {lint['status']}, "
          f"all_hits={lint['n_markdown_hits']+lint['n_json_string_hits']+lint['n_html_hits']+lint['n_reconciliation_hits']}")
    print(f"  invariant               : {inv['status']}, diffs={len(inv['diffs'])}")
    print(f"  protocol                : {p['version']}, consolidates="
          f"{len(p['consolidates'])}, preflight={p['preflight_check_count']}, "
          f"lint={p['reporting_checklist_count']} (零加门)")
    print(f"  package                 : {pkg['size_mb']} MB / {pkg['n_entries']} entries / "
          f"v27 工程 {pkg['v26_engineering']}")
    print(f"  outputs -> {outdir}")

    ok = (mvp["self_contained"] and mvp["kernel_max_abs"] == "1.480e-10"
          and pa["verification"]["kernel_node"]["returncode"] == 0
          and pa["verification"]["ui_jsdom"]["fail"] == 0
          and pa["verification"]["ui_jsdom"]["pass"] >= 59
          and pa["verification"]["browser"]["fail"] == 0
          and pa["verification"]["browser"]["pass"] >= 20
          and p["version"] == "v28" and hr["version"] == "v28"
          and hr["n_embedded_keys"] == 39
          and lint["status"] == "compliant"
          and inv["status"] == "unchanged" and not inv["diffs"]
          and p["preflight_check_count"] == 20
          and p["reporting_checklist_count"] == 24
          and len(p["endpoints"]["equivalence"]["decision_rules"]) == 5
          and r28["alignment"]["status"] == "compliant"
          and "sec-v28" in open(os.path.join(ROOT, "A_RSI_最终报告.html"),
                                encoding="utf-8").read()
          and pkg["mvp_same"] and pkg["protocol_same"] and pkg["html_same"])
    print("SELF-CHECK: PASS" if ok else "SELF-CHECK: CHECK")


if __name__ == "__main__":
    main()
