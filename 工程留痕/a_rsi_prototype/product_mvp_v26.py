"""A-RSI · 第二十六轮：产品化层审计（MVP 开发）

    python product_mvp_v26.py [--json]

用户要「开发产品 MVP」。前二十五轮把统计与协议审到零算力穷尽，
但成果一直以「报告 + 工程留痕」形态存在，不是可交互产品。本轮把
25 轮成果产品化为 `A_RSI_AuditStudio_MVP.html`（单文件自包含 SPA），
并把**产品化本身**当作审查对象。

核心发现：口径漂移的**第六形态 = 文档 → 可执行计算内核**。
前五种形态（README / 配置 gate / 跨文件同步 / HTML 交付层 / 冻结文件内部）
都发生在文本层，V22 数字契约与 V23 叙述 lint 能覆盖；
产品化后同一个数字由 JS 函数**重新算出来**，文本级守门器完全看不见。

  K1 erf 近似精度 1.5e-7 → normPpf Newton 精修受阻 → 分位数偏 1.2e-6
     → 预算曲面最大偏 4729 臂
  K2 凭记忆写 Cephes ndtr 分支 → Φ(1.645)=0.9017（应 0.95）
  K3 Z_SUP 圆整为 2.801585 → MDE 6 格全偏 ~1e-8
  K4 默认预算 / P17 语义：B=200 使 P18 与 P17 判定被误读

防线：Python 一手内核实算 `expected_kernel.json`（唯一对标源）
→ node 侧 `test_mvp_kernel.js` 171 项独立核验
→ 浏览器内「④ 内核自检」页复跑同一套
→ 构建器 `build_mvp_v26.py` 在 node 核验失败时**拒绝构建**。
这是本项目第一道**行为级**守门器（此前都是文本级）。

设计改进（相对上一轮 MVP 方案）：
  D1 放弃 Chart.js CDN → 纯内联 SVG 自绘，真正零外部请求、离线可开
  D2 自包含断言改为只检查资源引用，粗扫 http 会误报一手事实里的 URL
  D3 计算内核同一份源码内联进 HTML，不复制出第二套口径

第 27 轮增补（本模块修订）：
  R1 真实 Chromium 390px 视口抓到 .top 撑宽 110px —— jsdom 不做布局，看不见
  R2 3 套历史自检因版本/计数断言写死而挂（元数字写死在测试中）
  R3 导出报告只有表格无图，与主报告「图文并茂」交付契约不闭合
  R4 主入口与报告生成器把 167/56/4 等元数字写死
  R5 新增局部变量 ver 覆盖构建器原有协议版本变量，污染 HTML 报告 <title>

全部为静态审计、文件清单与已落盘验证结果，不重跑训练。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MVP = os.path.join(ROOT, "A_RSI_AuditStudio_MVP.html")


def node_result(script: str) -> dict:
    r = subprocess.run(["node", script], cwd=HERE, capture_output=True,
                       text=True, timeout=600)
    m = re.search(r"RESULT pass=(\d+) fail=(\d+) max_abs=([\d.eE+-]+)", r.stdout)
    m2 = re.search(r"RESULT pass=(\d+) fail=(\d+)", r.stdout)
    return {"script": script, "returncode": r.returncode,
            "pass": int(m.group(1)) if m else (int(m2.group(1)) if m2 else 0),
            "fail": int(m.group(2)) if m else (int(m2.group(2)) if m2 else -1),
            "max_abs": m.group(3) if m else None,
            "tail": r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""}


def product_audit() -> dict:
    exists = os.path.exists(MVP)
    html = open(MVP, encoding="utf-8").read() if exists else ""
    ext = re.findall(r"<script[^>]+src=|<link[^>]+href=|url\(\s*['\"]?https?://",
                     html, re.I)
    kernel = open(os.path.join(HERE, "mvp_kernel.js"), encoding="utf-8").read()
    ui = open(os.path.join(HERE, "mvp_ui.html"), encoding="utf-8").read()
    app = open(os.path.join(HERE, "mvp_app.js"), encoding="utf-8").read()
    return {
        "product": "A_RSI_AuditStudio_MVP.html",
        "bytes": os.path.getsize(MVP) if exists else 0,
        "self_contained": exists and not ext and 'src="http' not in html,
        "n_external_resource_refs": len(ext),
        "n_inline_scripts": html.count("<script>"),
        "kernel_inlined_verbatim": kernel in html,
        "app_inlined_verbatim": app in html,
        "ui_template_used": "/*__KERNEL__*/" not in html
                            and "/*__APP__*/" not in html,
        "features": ["① 协议校验台（配置→pre-flight→6 格→结论等级）",
                     "② 一手事实核查（A1–A7 / 16 条取代清单 / 14 条判据 / 143 事实）",
                     "③ 自包含审计报告导出",
                     "④ 内核交叉核验自检页",
                     "预算曲面 SVG 热力图（可点击联动）与 TOST power 曲线",
                     "主题切换 / 移动端响应式 / 打印样式"],
        "finding": (
            "J1：前 25 轮成果停在报告与工程留痕形态，不是可交互产品；"
            "本轮把协议、一手事实、预算曲面、6 格判定、结论等级做成单文件 SPA，"
            "双击即可离线使用，零算力、零外部请求。"),
    }


def drift_findings() -> dict:
    return {
        "family": "第十八轮 R3 字符串漂移的**第六形态：文档 → 可执行计算内核**",
        "why_lint_missed": (
            "V22 数字契约只比 JSON 数值字段，V23 lint 只扫 .md/.json 字符串/.html 可见文本；"
            "产品里的数字由 JS 函数重新计算得出，文本级守门器看不见函数的数值行为。"),
        "items": [
            {"id": "K1", "title": "erf 近似精度拖累分位数",
             "detail": "A&S 7.1.26 erf（1.5e-7）使 normPpf 的 Newton 精修无法收敛，"
                       "z_{0.975} 偏 1.2e-6；预算曲面最大偏 4729 臂。"},
            {"id": "K2", "title": "有理逼近系数组合写错",
             "detail": "凭记忆写 Cephes ndtr 分支，Φ(1.645)=0.9017（应 0.95）；"
                       "改为不依赖系数表的自适应 Simpson 数值积分。"},
            {"id": "K3", "title": "Z_SUP 圆整",
             "detail": "2.801585 → 精确值 2.8015852181129683；MDE 6 格此前全偏 ~1e-8。"},
            {"id": "K4", "title": "默认预算与 P17 语义",
             "detail": "默认 B=550 且 α 方案已声明才 compliant；B=200 由 P18 拦截、"
                       "B=400 无 α 声明由 P17 拦截 —— 产品的真实拦截能力。"},
            {"id": "K5", "title": "结论等级映射错误（真实浏览器预览发现）",
             "detail": "第一版 conclusionLevel 把「无真实栈但预算可承担」误标 L1/L2，"
                       "产品默认档显示 L2；按 v22 注册表应为 L0（设计层）。"
                       "同时判定格 KPI 输出完整 cell id 导致文本溢出，改为短 ID。"},
        ],
        "defense": [
            "Python 一手内核实算 expected_kernel.json 作为唯一对标源（不手写常量）",
            "node 侧 test_mvp_kernel.js 独立核验 171 项，最大偏差 1.480e-10",
            "浏览器 ④ 内核自检页复跑同一套期望值网格",
            "build_mvp_v26.py 在 node 核验失败时拒绝构建",
            "行为级守门器与文本级守门器互补，不互替",
        ],
    }


def design_improvements() -> dict:
    return {
        "D1": ("放弃上一轮 MVP 方案里的 Chart.js CDN，改纯内联 SVG 自绘热力图与曲线 —— "
               "CDN 会产生外部请求，破坏「离线可开」这一交付契约"),
        "D2": ("自包含断言改为只检查资源引用；粗扫 'http' 会把一手事实文本里的 "
               "arXiv abs / 项目页 / Vision-Zero 参考文献 URL 误报成外部请求"),
        "D3": ("计算内核同一份 mvp_kernel.js 内联进 HTML，node 核验与产品运行的是同源码，"
               "不复制出第二套口径"),
        "D4": ("产品默认配置按推荐档 δ_design=0.085 / B=550 / α 分割，"
               "并把 pre-flight 的失败项做成可见的红色拦截卡，而非静默放行"),
        "D5": "导出报告继承同一套纪律文本与三个冻结 hash，不另写一套结论口径",
    }


ROUND27_FINDINGS = [
    {"id": "R1", "title": "移动端横向溢出 110px（渲染级防线首日抓到）",
     "detail": "真实 Chromium 390×844 视口下 .top 头部 flex 行撑宽 body 至 474px、横向溢出 110px；"
               "jsdom 不做布局、59 项全过也看不见。窄屏改为 flex-wrap 并压缩副标题/徽章，"
               "不用 overflow-x:hidden 掩盖。"},
    {"id": "R2", "title": "3 套历史自检被写死断言挂掉",
     "detail": "test_v24/v25/v26 把 v24/v25、合并 20/22 份、6 组可视化、K1–K4、1,356 "
               "等元数字写死；第 26 轮一升级就全挂，全案自检数虚降。"
               "改为动态下限 + 从报告文本提取数值断言（口径漂移第六形态余波：测试断言成为陈旧口径载体）。"},
    {"id": "R3", "title": "导出报告只有表格、没有图",
     "detail": "主报告图文并茂，但用户真正下载走的导出报告是纯表格；"
               "补 2 张由已核验内核实时生成的内联 SVG（曲面热力图 + power 曲线）与 CSS 变量定义。"},
    {"id": "R4", "title": "元数字写死在主入口与报告生成器",
     "detail": "main_v26.py 打印 171/167、59/56，HTML 生成器卡片写 167/56/4；"
               "改为从 run_gates() 与 metrics_v26.json 动态注入。"},
    {"id": "R5", "title": "局部变量覆盖污染报告 title（新增代码引入）",
     "detail": "第 26 轮章节里新增的 ver = verification dict 覆盖了构建器第 551 行"
               "的 ver = p['version']，使 <title> 与 badge 打印成整个字典；"
               "文本级 lint 不检查 head 里的版本串。改名为 gates_ver，"
               "并在 head 组装前加 isinstance + 正则断言，把 R5 变成本地防线。"},
]


def collect() -> dict:
    k = node_result("test_mvp_kernel.js")
    u = node_result("test_mvp_ui.js")
    b = node_result("test_mvp_browser.js")
    return {
        "schema": "A-RSI product MVP audit v26",
        "independence": {"no_training": True, "no_external_api": True,
                         "note": "静态审计 + node/jsdom 已落盘验证；不重跑训练"},
        "J1": product_audit(),
        "J2": drift_findings(),
        "J3": design_improvements(),
        "verification": {"kernel_node": k, "ui_jsdom": u, "browser": b,
                         "gate": "构建器以三道门全部 returncode==0 为前置条件；"
                                 "先写入 HTML 再检验，保证对象是刚写入的这份",
                         "layers": ["文本级 V22/V23", "内核级 node",
                                    "DOM 级 jsdom", "渲染级 Chromium"]},
        "findings": [
            "J1 成果从报告/留痕形态产品化为单文件可交互 SPA",
            "J2 口径漂移第六形态（文档→计算内核）：4 处数值行为漂移，文本 lint 全部看不见",
            "J3 设计改进：零 CDN、自包含断言、内核同源、可见拦截、报告同源",
            "R1 渲染级防线首日抓到移动端横向溢出 110px（jsdom 盲区）",
            "R2 3 套历史自检被写死的版本/计数断言挂掉，元数字改动态下限",
            "R3 导出报告补 2 张内联 SVG 图，图文并茂契约延伸到交付物",
            "R4 主入口 / 报告生成器的元数字改为从 gates 动态注入",
            "R5 变量名冲突污染报告 title，改名并加本地断言",
        ],
        "round27": {"findings": ROUND27_FINDINGS,
                    "gate_layers": ["文本级 V22/V23", "内核级 node 171",
                                    "DOM 级 jsdom 62", "渲染级 Chromium 20"],
                    "rule": "四层守门器互补不互替；构建器在写入 HTML 后依次跑三道 node 门，"
                            "任一失败拒绝构建"},
        "discipline": ("零加门：不改 5 条判定规则、6 格分区、15 个冻结字段、"
                       "20 pre-flight / 24 lint、三个 hash；产品是第 26 层交付物，"
                       "不是第 26 层统计门"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="A-RSI product MVP audit v26")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = collect()
    if args.json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return
    print("=" * 76)
    print("A-RSI · 第二十六轮 产品 MVP 开发与产品化层审计")
    print("=" * 76)
    a = d["J1"]
    print(f"[J1] {a['product']} · {a['bytes']/1024:.1f} KB · "
          f"自包含={a['self_contained']} · 内联脚本 {a['n_inline_scripts']}")
    print(f"     {a['finding']}")
    print("\n[J2] " + d["J2"]["family"])
    print("     " + d["J2"]["why_lint_missed"])
    for x in d["J2"]["items"]:
        print(f"     [{x['id']}] {x['title']}：{x['detail'][:150]}")
    print("\n[J3] 设计改进")
    for k, v in d["J3"].items():
        print(f"     {k}: {v[:170]}")
    v = d["verification"]
    print(f"\n[验证] node 内核 {v['kernel_node']['pass']}/"
          f"{v['kernel_node']['pass']+v['kernel_node']['fail']} "
          f"max_abs={v['kernel_node']['max_abs']}")
    print(f"       jsdom UI  {v['ui_jsdom']['pass']}/"
          f"{v['ui_jsdom']['pass']+v['ui_jsdom']['fail']}")
    print(f"\n[纪律] {d['discipline']}")
    print("=" * 76)


if __name__ == "__main__":
    main()
