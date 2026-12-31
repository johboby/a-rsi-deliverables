"""A-RSI · 生成自包含 HTML 报告

    python build_html_report.py [--out /data/workspace/A_RSI_最终报告.html]

读取唯一对外口径 `A_RSI_最终报告.md`，用 mistune 渲染为 HTML，
自动加目录锚点、内嵌关键证据图（base64）、注入样式与折叠导航，
产出一个**离线可开、无外部依赖**的单文件报告。
不改动 Markdown 报告本身，不重跑训练。
"""
from __future__ import annotations

import argparse
import base64
import datetime
import html as html_lib
import json
import os
import re

import mistune

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MD = os.path.join(ROOT, "A_RSI_最终报告.md")
DEFAULT_OUT = os.path.join(ROOT, "A_RSI_最终报告.html")

# 章节 -> 该章节后要插入的证据图（相对 ROOT）
FIGURES = {
    "三、最终统计口径": [
        ("A_RSI_第十八轮_预算曲面.png",
         "n(δ,σ) 预算曲面：δ_design 与 σ 对预算同为约 ×2.9")],
    "第十九轮详述": [
        ("A_RSI_第十九轮_覆盖缺口.png",
         "独立 MC 反查：五判定分支覆盖缺口 88/90、最坏 0.9018"),
        ("A_RSI_第十九轮_预算倒推.png",
         "预算倒推 δ_max(B,σ)、n_crit=206.191 与 α 方案核验")],
    "第二十轮详述": [
        ("A_RSI_第二十轮_t口径与六格.png",
         "真实 t 口径复现、6 格完备互斥、V25 硬化与 power 负值缺陷"),
        ("A_RSI_第二十轮_预算不确定性.png",
         "σ 上界不确定性传播（p90=668）与拍板矩阵")],
    "第二十一轮详述": [
        ("A_RSI_第二十一轮_estimand分层.png",
         "两个 estimand 拆分、A7 声明校订与 ×49.09 SNR 恒等式"),
        ("A_RSI_第二十一轮_结论适用域.png",
         "两估计量抽样分布、结论适用域与因果边界")],
    "第二十二轮详述": [
        ("A_RSI_第二十二轮_拍板时序.png",
         "拍板时序回环与 δ_max 漂移：47.55% 低于冻结值"),
        ("A_RSI_第二十二轮_结论等级.png",
         "G_eq 算力门槛与 L0/L1/L2 结论等级注册表")],
}

CSS = """
:root{--ink:#1f2933;--muted:#6b7785;--line:#e3e8ee;--bg:#f6f8fa;--card:#fff;
--blue:#2563b8;--blue-l:#eaf2fb;--red:#c0392b;--red-l:#fdecea;
--green:#1f8a55;--green-l:#eaf7ef;--amber:#b7791f;--amber-l:#fff8e6;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","WenQuanYi Micro Hei",
 "PingFang SC","Microsoft YaHei",sans-serif;
 font-size:15px;line-height:1.78;-webkit-text-size-adjust:100%}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}
.top{background:linear-gradient(135deg,#1f2d3d 0%,#2c4360 100%);color:#fff;
 padding:30px 22px 24px}
.top .inner{max-width:1180px;margin:0 auto}
.top h1{margin:0 0 8px;font-size:26px;letter-spacing:.4px}
.top .sub{margin:0;opacity:.84;font-size:13.5px;line-height:1.7}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
.badge{background:rgba(255,255,255,.13);border:1px solid rgba(255,255,255,.22);
 border-radius:999px;padding:4px 12px;font-size:12px;white-space:nowrap}
.badge.hi{background:rgba(94,214,150,.18);border-color:rgba(94,214,150,.45)}
.wrap{max-width:1180px;margin:0 auto;padding:0 18px;display:flex;gap:26px;
 align-items:flex-start}
nav{width:236px;flex:0 0 236px;position:sticky;top:16px;max-height:calc(100vh - 32px);
 overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:12px;
 padding:16px 14px;margin-top:22px;font-size:13px}
nav .nt{font-weight:700;font-size:12px;color:var(--muted);letter-spacing:1px;
 margin:0 0 10px;padding-left:8px}
nav a{display:block;padding:6px 9px;border-radius:7px;color:#34404d;line-height:1.45}
nav a:hover{background:var(--blue-l);text-decoration:none}
nav a.l3{padding-left:20px;font-size:12.3px;color:var(--muted)}
nav a.active{background:var(--blue-l);color:var(--blue);font-weight:600}
main{flex:1 1 auto;min-width:0;background:var(--card);border:1px solid var(--line);
 border-radius:12px;padding:26px 28px 40px;margin:22px 0 40px;
 box-shadow:0 1px 3px rgba(20,40,70,.04)}
h1,h2,h3,h4{line-height:1.4;scroll-margin-top:20px}
main h1{font-size:24px;margin:0 0 14px}
main h2{font-size:19.5px;margin:34px 0 14px;padding-bottom:9px;
 border-bottom:2px solid var(--blue-l)}
main h3{font-size:16.5px;margin:26px 0 10px;color:#243b55}
main h4{font-size:15px;margin:20px 0 8px}
p{margin:10px 0}
blockquote{margin:14px 0;padding:12px 16px;background:var(--blue-l);
 border-left:4px solid var(--blue);border-radius:0 8px 8px 0;color:#28425e;font-size:13.8px}
blockquote p{margin:4px 0}
ul,ol{padding-left:24px}li{margin:6px 0}
code{font-family:var(--mono);font-size:.89em;background:#eef1f5;
 padding:1.5px 5px;border-radius:4px;color:#1d4d7a;word-break:break-word}
pre{background:#1f2d3d;color:#e8eef5;padding:14px 16px;border-radius:9px;
 overflow-x:auto;font-size:12.6px;line-height:1.65}
pre code{background:none;color:inherit;padding:0;font-size:inherit}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:13.2px;
 display:block;overflow-x:auto;white-space:nowrap}
@media(min-width:860px){table{display:table;white-space:normal}}
th,td{border:1px solid var(--line);padding:8px 11px;text-align:left;
 vertical-align:top;line-height:1.6}
th{background:#f1f5f9;font-weight:650;color:#33445a}
tr:nth-child(even) td{background:#fafbfd}
hr{border:0;border-top:1px solid var(--line);margin:26px 0}
strong{font-weight:650;color:#16283c}
figure{margin:20px 0;padding:0;text-align:center}
figure img{max-width:100%;height:auto;border:1px solid var(--line);
 border-radius:9px;background:#fff}
figcaption{margin-top:8px;font-size:12.6px;color:var(--muted);line-height:1.6}
.callout{margin:16px 0;padding:13px 16px;border-radius:9px;font-size:13.6px;
 line-height:1.75}
.callout.warn{background:var(--amber-l);border-left:4px solid var(--amber)}
.callout.danger{background:var(--red-l);border-left:4px solid var(--red)}
.callout.ok{background:var(--green-l);border-left:4px solid var(--green)}
footer{max-width:1180px;margin:0 auto;padding:0 18px 36px;color:var(--muted);
 font-size:12.6px;line-height:1.8}
footer .box{background:var(--card);border:1px solid var(--line);
 border-radius:12px;padding:16px 20px}
.mobile-toc{display:none}
@media(max-width:900px){
 .wrap{display:block;padding:0 12px}
 nav{display:none}
 .mobile-toc{display:block;margin:16px 12px 0}
 .mobile-toc details{background:var(--card);border:1px solid var(--line);
  border-radius:10px;padding:11px 14px}
 .mobile-toc summary{cursor:pointer;font-weight:650;font-size:14px}
 .mobile-toc a{display:block;padding:6px 4px;font-size:13.2px;border-bottom:1px solid #f0f3f7}
 .mobile-toc a.l3{padding-left:16px;color:var(--muted);font-size:12.4px}
 main{padding:20px 17px 32px;margin:16px 0 28px}
 .top{padding:24px 16px 20px}.top h1{font-size:22px}
 body{font-size:14.5px}
}
@media print{nav,.mobile-toc{display:none}main{border:0;box-shadow:none;margin:0}
 body{background:#fff}.top{background:#1f2d3d!important;-webkit-print-color-adjust:exact}}
"""

JS = """
(function(){
 var links=[].slice.call(document.querySelectorAll('nav a[href^="#"],.mobile-toc a[href^="#"]'));
 var targets=links.map(function(a){return document.querySelector(a.getAttribute('href'));});
 function onScroll(){
  var y=window.scrollY+120,idx=0;
  for(var i=0;i<targets.length;i++){if(targets[i]&&targets[i].offsetTop<=y)idx=i;}
  links.forEach(function(a,i){a.classList.toggle('active',i===idx);});
 }
 window.addEventListener('scroll',onScroll,{passive:true});onScroll();
 links.forEach(function(a){a.addEventListener('click',function(){
  document.querySelectorAll('.mobile-toc details').forEach(function(d){d.open=false;});});});
})();
"""


def slug(i: int) -> str:
    return f"sec-{i}"


def render_markdown(md: str) -> tuple[str, list[dict]]:
    renderer = mistune.HTMLRenderer(escape=True)
    markdown = mistune.create_markdown(renderer=renderer,
                                       plugins=["table", "strikethrough"])
    body = markdown(md)
    toc: list[dict] = []
    counter = [0]

    def add_id(m):
        level = int(m.group(1))
        inner = m.group(2)
        text = re.sub(r"<[^>]+>", "", inner)
        text = html_lib.unescape(text).strip()
        counter[0] += 1
        sid = slug(counter[0])
        if level in (2, 3):
            toc.append({"id": sid, "text": text, "level": level})
        return f'<h{level} id="{sid}">{inner}</h{level}>'

    body = re.sub(r"<h([23])>(.*?)</h\1>", add_id, body, flags=re.S)
    return body, toc


def fig_html(fname: str, caption: str) -> str:
    path = os.path.join(ROOT, fname)
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return (f'<figure><img loading="lazy" alt="{html_lib.escape(caption)}" '
            f'src="data:image/png;base64,{b64}">'
            f'<figcaption>{html_lib.escape(caption)}</figcaption></figure>')


def insert_figures(body: str, toc: list[dict]) -> str:
    # 在目标章节的**下一个同级或更高级标题之前**插入图，实现图文穿插
    for item in toc:
        title = item["text"]
        key = next((k for k in FIGURES if k in title), None)
        if not key:
            continue
        figs = "".join(fig_html(f, c) for f, c in FIGURES[key])
        if not figs:
            continue
        marker = f'<h{item["level"]} id="{item["id"]}">'
        pos = body.find(marker)
        if pos < 0:
            continue
        # 找下一个 h2/h3 作为插入点
        nxt = re.search(r"<h[23] id=", body[pos + len(marker):])
        end = pos + len(marker) + nxt.start() if nxt else len(body)
        body = body[:end] + figs + body[end:]
    return body


def main() -> None:
    ap = argparse.ArgumentParser(description="Build self-contained HTML report")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--md", default=MD)
    args = ap.parse_args()

    md = open(args.md, encoding="utf-8").read()
    body, toc = render_markdown(md)
    body = insert_figures(body, toc)

    p = json.load(open(os.path.join(ROOT, "A_RSI_统一执行协议.json"),
                       encoding="utf-8"))
    version = p["version"]
    now = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M CST")

    nav_items = "".join(
        f'<a class="{"l3" if t["level"] == 3 else "l2"}" '
        f'href="#{t["id"]}">{html_lib.escape(t["text"])}</a>'
        for t in toc)
    badge_line = (f"当前有效协议 {version} · 20 条 pre-flight / 24 条 lint · "
                  f"invariant 15 字段 diffs=0 · 零加门")

    doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="generator" content="A-RSI build_html_report.py">
<title>A-RSI 最终报告 · {version} · 唯一对外口径</title>
<style>{CSS}</style></head><body>
<header class="top"><div class="inner">
<h1>A-RSI 最终报告</h1>
<p class="sub">arXiv:2610.38568 · A-RSI: Adaptive Task Refresh for Zero-Data
 Multimodal Self-Improvement<br>二十二轮研究、复现协议与独立核验 ·
 <b>唯一对外口径</b> · 自包含离线 HTML 版</p>
<div class="badges">
 <span class="badge hi">唯一对外报告</span>
 <span class="badge">{html_lib.escape(badge_line)}</span>
 <span class="badge">生成 {now}</span>
 <span class="badge">未重跑训练 · dry-run 全为 SYNTHETIC</span>
</div></div></header>
<div class="mobile-toc"><details><summary>目录 / 快速跳转</summary>{nav_items}</details></div>
<div class="wrap">
<nav><p class="nt">目录</p>{nav_items}</nav>
<main>
<div class="callout ok"><b>如何读这份报告：</b>它交付的是「在花 GPU 之前，先把实验算清楚、
把论文审干净」的设计与协议资产，不是新模型、也不是 A-RSI 的实验结果。
结论按 <b>L0 设计层 / L1 需算力确认性 / L2 无确认性结论</b> 分级；
本报告的结论属 <b>L0</b>。「结题 / 不可测」仅适用于 E_timing（刷新时机），
不构成对论文 +3.27 headline 的验收或否定。</div>
<div class="callout warn"><b>边界：</b>未加载 Qwen3-VL-8B 权重、未运行 GRPO 训练、
未跑 11 套基准评测；P2 <code>runs/</code> 为空、<code>run_manifest.json</code> 未生成；
论文仓库仍为 <code>Code coming soon</code>。ρ 未实测前用 0；
等效性 ≠ 选时无用；G3 ≠ G_eq。</div>
{body}
</main></div>
<footer><div class="box">
<b>冻结 hash（二十二轮均未改写）</b> · prereg_v10
 <code>dfe29ca653d5d60b</code> · prereg_p2 <code>85fa3ded8fbbf9ac</code> ·
 配置冻结快照 <code>ab3345ade0677d23</code><br>
本 HTML 由 <code>a_rsi_prototype/build_html_report.py</code> 从唯一 Markdown 报告生成，
内嵌全部证据图，无外部 CSS / JS / 字体 / 网络依赖，可离线打开或直接打印为 PDF。
唯一对外口径以 <code>A_RSI_最终报告.md</code> 为准。
</div></footer>
<script>{JS}</script></body></html>"""

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(doc)
    size = os.path.getsize(args.out) / 1024 / 1024
    nfig = doc.count("data:image/png;base64,")
    print(f"HTML report -> {args.out}")
    print(f"  {size:.2f} MB | {len(toc)} TOC entries | {nfig} embedded figures "
          f"| protocol {version}")


if __name__ == "__main__":
    main()
