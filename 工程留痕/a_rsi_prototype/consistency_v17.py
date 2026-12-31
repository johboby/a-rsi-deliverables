"""A-RSI 全案数字契约 · 独立可复跑入口

    python consistency_v17.py            # 人类可读报告
    python consistency_v17.py --json     # 机器可读 JSON

把「一手记录 → 协议 → 报告 → P2 执行包」的引用链变成 13 组可复跑断言。
这是第十六轮 G1（δ CI 跨 v13/v14/v15 三轮误引）的工程化防线：
以后任何一轮改动了当前有效数字，只要不同步全部 mirrors，这里就会报 INCONSISTENT。

不加载模型、不跑训练、不产生实验结论。
"""
from __future__ import annotations

import argparse
import json
import sys

from audit_v17 import DIGITAL_CONTRACT, verify_contract


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI digital contract check")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    c = verify_contract()
    if args.json:
        print(json.dumps(c, ensure_ascii=False, indent=2))
        return

    print("=" * 72)
    print("A-RSI 全案数字契约 · v17")
    print("=" * 72)
    print(f"契约条目 {c['contract_size']} 组 | 状态: {c['status'].upper()}")
    print("-" * 72)
    for item in DIGITAL_CONTRACT:
        mark = "[OK]"
        if item["void"] is not None:
            mark = "[OK·已作废旧值]"
        print(f" {mark:16s} {item['id']} {item['label']}")
        print(f"   当前值 : {item['value']}")
        print(f"   一手   : {item['first_hand']}")
        if item["void"] is not None:
            print(f"   作废   : {item['void']}")
    print("-" * 72)
    print("断言结果：")
    for msg in c["passed"]:
        print("  [PASS]", msg)
    for msg in c["failed"]:
        print("  [FAIL]", msg)
    print("-" * 72)
    print(c["purpose"])
    print("=" * 72)
    if c["status"] != "consistent":
        sys.exit(1)


if __name__ == "__main__":
    main()
