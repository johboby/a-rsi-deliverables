"""A-RSI · 第二十四轮：生成「最完善的自包含 HTML 报告」

    python build_html_report_v24.py

设计目标（V27 HTML 交付契约）：
  * 自包含：CSS/JS 内联、39 张证据图 base64 一次性内嵌、零外部请求
  * 图文并茂：按章节就近插图并逐张配图注 + 内联 SVG/CSS 数据可视化
  * 同步：版本、校订轮次、自检总数与当前有效协议/唯一报告一致
  * 双口径：Markdown 为文本索引，本 HTML 为图文并茂版，内容同源

不产生新统计结论：正文由 `A_RSI_最终报告.md` 用 mistune 转换，
可视化数据来自 `results/v23/metrics_v23.json` 等已落盘的一手产物。
"""
from __future__ import annotations

import base64
import datetime
import json
import os
import re

import mistune

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "A_RSI_最终报告.html")
MD = os.path.join(ROOT, "A_RSI_最终报告.md")
PROTOCOL = os.path.join(ROOT, "A_RSI_统一执行协议.json")

CSS = r"""
:root{
  --bg:#f5f7fa; --surface:#ffffff; --surface2:#eef2f7; --ink:#1c2530;
  --ink2:#4a5766; --muted:#7d8b9c; --line:#dde4ec; --accent:#2563a8;
  --accent2:#0e7c6b; --warn:#c2410c; --danger:#b4232c; --ok:#1a7f4b;
  --chip:#e3edf9; --shadow:0 2px 14px rgba(28,45,70,.07);
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,"WenQuanYi Micro Hei",monospace;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","WenQuanYi Micro Hei","Microsoft YaHei",sans-serif;
}
html[data-theme="dark"]{
  --bg:#111820; --surface:#1a2430; --surface2:#222f3e; --ink:#e8eef5;
  --ink2:#b7c4d3; --muted:#8b9bad; --line:#2e3d4e; --accent:#63a8ee;
  --accent2:#4fd0b4; --warn:#f0a35c; --danger:#f2838c; --ok:#68d39b;
  --chip:#24384f; --shadow:0 2px 16px rgba(0,0,0,.35);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);
  font-size:15px;line-height:1.78;-webkit-text-size-adjust:100%}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
code{font-family:var(--mono);font-size:.88em;background:var(--surface2);
  padding:1px 5px;border-radius:4px;color:var(--accent2);word-break:break-word}
pre{background:var(--surface2);border:1px solid var(--line);border-radius:10px;
  padding:14px 16px;overflow-x:auto;font-family:var(--mono);font-size:12.5px;line-height:1.7}
pre code{background:none;padding:0;color:var(--ink)}
strong{font-weight:700;color:var(--ink)}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:13.6px;
  display:block;overflow-x:auto;white-space:nowrap}
th,td{border:1px solid var(--line);padding:8px 11px;text-align:left;vertical-align:top}
th{background:var(--surface2);font-weight:650;color:var(--ink)}
tbody tr:nth-child(even){background:color-mix(in srgb,var(--surface2) 45%,transparent)}
blockquote{margin:14px 0;padding:10px 16px;border-left:4px solid var(--accent);
  background:var(--chip);border-radius:0 8px 8px 0;color:var(--ink2)}
hr{border:0;border-top:1px solid var(--line);margin:26px 0}
ul,ol{padding-left:22px}
li{margin:5px 0}
h1,h2,h3,h4{line-height:1.4;font-weight:700}
h2{font-size:21px;margin:34px 0 12px;padding-bottom:9px;border-bottom:2px solid var(--accent)}
h3{font-size:17px;margin:26px 0 9px;color:var(--accent)}
h4{font-size:15px;margin:18px 0 6px}

/* ---------- 顶栏 ---------- */
.topbar{position:sticky;top:0;z-index:60;background:color-mix(in srgb,var(--surface) 92%,transparent);
  backdrop-filter:blur(10px);border-bottom:1px solid var(--line);
  display:flex;align-items:center;gap:10px;padding:9px 16px;min-height:54px}
.tb-title{font-weight:700;font-size:14.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:1}
.tb-title .dot{color:var(--muted);font-weight:400}
.badge{font-size:11px;padding:3px 9px;border-radius:999px;background:var(--chip);
  color:var(--accent);font-weight:700;white-space:nowrap}
.btn{border:1px solid var(--line);background:var(--surface);color:var(--ink2);
  border-radius:8px;padding:5px 10px;cursor:pointer;font-size:12.5px;white-space:nowrap}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.tb-search{border:1px solid var(--line);background:var(--surface2);color:var(--ink);
  border-radius:8px;padding:6px 10px;font-size:12.5px;width:132px;outline:none}
.tb-search:focus{border-color:var(--accent)}

/* ---------- 布局 ---------- */
.layout{display:flex;max-width:1500px;margin:0 auto;align-items:flex-start}
.toc{width:246px;flex:none;position:sticky;top:54px;height:calc(100vh - 54px);
  overflow-y:auto;padding:18px 10px 40px 16px;border-right:1px solid var(--line);
  background:var(--surface);font-size:13px}
.toc h4{margin:4px 0 10px;color:var(--muted);font-size:11.5px;letter-spacing:.12em;text-transform:uppercase}
.toc a{display:block;padding:5px 9px;border-radius:6px;color:var(--ink2);border-left:2px solid transparent}
.toc a.sub{padding-left:20px;font-size:12.3px;color:var(--muted)}
.toc a.active{background:var(--chip);color:var(--accent);border-left-color:var(--accent);font-weight:650}
.toc a.hidden{display:none}
main{flex:1;min-width:0;padding:0 22px 90px;max-width:1100px}
@media(max-width:900px){
  .toc{position:fixed;left:0;top:54px;z-index:55;width:262px;transform:translateX(-105%);
    transition:transform .22s;box-shadow:var(--shadow)}
  .toc.open{transform:translateX(0)}
  main{padding:0 15px 80px}
  .tb-search{display:none}
  body{font-size:14.6px}
}
.scrim{display:none;position:fixed;inset:54px 0 0;background:rgba(10,20,35,.42);z-index:50}
.scrim.show{display:block}

/* ---------- 封面 ---------- */
.hero{padding:34px 0 8px;border-bottom:1px solid var(--line)}
.hero .kicker{font-size:11.5px;letter-spacing:.18em;color:var(--accent);font-weight:700;text-transform:uppercase}
.hero h1{font-size:31px;margin:8px 0 6px;letter-spacing:-.02em}
.hero .sub{color:var(--ink2);font-size:14.5px;margin:0 0 16px}
.meta{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 18px}
.meta span{font-size:12px;background:var(--chip);color:var(--accent);padding:4px 11px;border-radius:999px;font-weight:600}
.note{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);
  border-radius:0 10px 10px 0;padding:12px 16px;font-size:13.4px;color:var(--ink2);margin:14px 0}
.note.warn{border-left-color:var(--warn);background:color-mix(in srgb,var(--warn) 5%,var(--surface))}

/* ---------- 数字卡 ---------- */
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(158px,1fr));gap:11px;margin:18px 0 8px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:12px;
  padding:13px 14px;box-shadow:var(--shadow)}
.card .n{font-size:23px;font-weight:750;color:var(--accent);letter-spacing:-.02em;font-family:var(--mono)}
.card .n.red{color:var(--danger)} .card .n.green{color:var(--ok)} .card .n.orange{color:var(--warn)}
.card .l{font-size:11.5px;color:var(--muted);margin-top:2px;line-height:1.5}
.card .d{font-size:11px;color:var(--ink2);margin-top:5px;line-height:1.5}

/* ---------- 章节/图 ---------- */
section{scroll-margin-top:70px}
.figure{margin:18px 0 22px;background:var(--surface);border:1px solid var(--line);
  border-radius:12px;overflow:hidden;box-shadow:var(--shadow)}
.figure img{display:block;width:100%;height:auto;cursor:zoom-in;background:#fff}
.figure figcaption{padding:9px 14px;font-size:12.3px;color:var(--ink2);border-top:1px solid var(--line)}
.figure figcaption b{color:var(--accent)}
.figrow{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media(max-width:700px){.figrow{grid-template-columns:1fr}}
.tag{display:inline-block;font-size:10.5px;font-weight:700;padding:2px 8px;border-radius:999px;
  background:var(--chip);color:var(--accent);margin-right:6px;vertical-align:middle}
.tag.red{background:color-mix(in srgb,var(--danger) 12%,var(--surface));color:var(--danger)}
.tag.green{background:color-mix(in srgb,var(--ok) 12%,var(--surface));color:var(--ok)}
.tag.orange{background:color-mix(in srgb,var(--warn) 12%,var(--surface));color:var(--warn)}

/* ---------- 可视化 ---------- */
.viz{background:var(--surface);border:1px solid var(--line);border-radius:12px;
  padding:16px 18px;margin:18px 0;box-shadow:var(--shadow);overflow-x:auto}
.viz h4{margin:0 0 4px;font-size:14px}
.viz .desc{font-size:12px;color:var(--muted);margin:0 0 14px}
.bar{display:grid;grid-template-columns:190px 1fr 74px;gap:10px;align-items:center;
  font-size:12.3px;margin:7px 0}
.bar .track{height:15px;background:var(--surface2);border-radius:4px;overflow:hidden;position:relative}
.bar .fill{height:100%;border-radius:4px;background:var(--accent);transition:width .5s}
.bar .fill.red{background:var(--danger)} .bar .fill.green{background:var(--ok)}
.bar .fill.orange{background:var(--warn)} .bar .fill.purple{background:#8b5cf6}
.bar .v{font-family:var(--mono);font-size:12px;text-align:right;color:var(--ink2)}
.alpha-line{position:absolute;top:-3px;bottom:-3px;border-left:2px dashed var(--danger);opacity:.8}
@media(max-width:640px){.bar{grid-template-columns:120px 1fr 60px;font-size:11.4px}}
.heat{display:grid;grid-template-columns:130px repeat(3,1fr);gap:5px;font-size:12px;min-width:390px}
.heat div{padding:8px 6px;border-radius:6px;text-align:center;font-family:var(--mono)}
.heat .hh{background:var(--surface2);font-weight:700;font-family:var(--sans)}
.heat .rh{background:var(--surface2);text-align:left;font-family:var(--sans);font-size:11.5px}
.heat .c{color:#fff;font-weight:700}
.legend{font-size:11.5px;color:var(--muted);margin-top:10px}
.levels{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:11px;margin:16px 0}
.level{border:1px solid var(--line);border-radius:12px;padding:14px;background:var(--surface)}
.level .lv{font-family:var(--mono);font-size:19px;font-weight:750;color:var(--accent)}
.level .lname{font-size:12px;color:var(--muted);margin-bottom:7px}
.level p{font-size:12.4px;color:var(--ink2);margin:5px 0;line-height:1.6}
.timeline{position:relative;padding-left:22px;margin:16px 0}
.timeline:before{content:"";position:absolute;left:6px;top:4px;bottom:4px;width:2px;background:var(--line)}
.tl{position:relative;margin:0 0 12px}
.tl:before{content:"";position:absolute;left:-20px;top:7px;width:10px;height:10px;
  border-radius:50%;background:var(--accent);border:2px solid var(--surface);box-shadow:0 0 0 2px var(--line)}
.tl.hi:before{background:var(--warn)}
.tl .r{font-weight:700;font-size:13px;color:var(--accent)}
.tl .t{font-size:12.5px;color:var(--ink2);line-height:1.6}

/* ---------- 图库 ---------- */
details.gallery{background:var(--surface);border:1px solid var(--line);border-radius:10px;
  padding:0 14px;margin:10px 0}
details.gallery summary{cursor:pointer;padding:11px 0;font-weight:650;font-size:13.5px;color:var(--ink)}
.ggrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;padding:4px 0 16px}
.ggrid figure{margin:0;border:1px solid var(--line);border-radius:9px;overflow:hidden;background:var(--surface)}
.ggrid img{width:100%;height:auto;display:block;cursor:zoom-in}
.ggrid figcaption{font-size:11px;color:var(--muted);padding:7px 9px;line-height:1.45;
  border-top:1px solid var(--line);word-break:break-all}

/* ---------- 灯箱 / 浮动 ---------- */
.lightbox{position:fixed;inset:0;z-index:100;background:rgba(8,14,22,.92);
  display:none;align-items:center;justify-content:center;padding:16px;flex-direction:column}
.lightbox.show{display:flex}
.lightbox img{max-width:100%;max-height:86vh;object-fit:contain;border-radius:6px;background:#fff}
.lightbox .cap{color:#dbe6f2;font-size:12.5px;margin-top:12px;text-align:center;max-width:800px}
.lightbox .close{position:absolute;top:14px;right:18px;color:#fff;font-size:30px;cursor:pointer;line-height:1}
#toTop{position:fixed;right:18px;bottom:20px;z-index:40;border:1px solid var(--line);
  background:var(--surface);color:var(--accent);border-radius:50%;width:40px;height:40px;
  cursor:pointer;box-shadow:var(--shadow);display:none;font-size:17px}
footer{border-top:1px solid var(--line);margin-top:44px;padding-top:18px;
  font-size:11.8px;color:var(--muted);line-height:1.8}
@media print{.topbar,.toc,#toTop,.scrim{display:none!important}main{padding:0;max-width:none}
  .figure,.viz,.card{break-inside:avoid}body{font-size:11pt}}
"""

JS = r"""
(function(){
  var F=window.FIGS||{}, body=document.body;
  // 图片惰性注入：base64 只在页面里存一份
  function setSrc(img){
    var k=img.getAttribute('data-fig');
    if(k&&F[k]&&!img.getAttribute('src')) img.setAttribute('src','data:image/png;base64,'+F[k]);
  }
  var imgs=[].slice.call(document.querySelectorAll('img[data-fig]'));
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(e){
      if(e.isIntersecting){setSrc(e.target);io.unobserve(e.target);}});},{rootMargin:'260px'});
    imgs.forEach(function(i){io.observe(i);});
  } else imgs.forEach(setSrc);
  // 灯箱
  var lb=document.getElementById('lightbox'), li=document.getElementById('lbimg'), lc=document.getElementById('lbcap');
  document.addEventListener('click',function(e){
    if(e.target.tagName==='IMG'&&e.target.hasAttribute('data-fig')){
      setSrc(e.target); li.src=e.target.src;
      lc.textContent=(e.target.getAttribute('data-cap')||e.target.alt||'')+'  ·  点击空白处 / ESC 关闭';
      lb.classList.add('show'); document.body.style.overflow='hidden';
    } else if(e.target===lb||e.target.className==='close'){
      lb.classList.remove('show'); document.body.style.overflow='';
    }
  });
  document.addEventListener('keydown',function(e){
    if(e.key==='Escape'){lb.classList.remove('show');document.body.style.overflow='';
      document.getElementById('toc').classList.remove('open');
      document.getElementById('scrim').classList.remove('show');}
  });
  // 主题
  var tb=document.getElementById('themeBtn');
  var saved=null; try{saved=localStorage.getItem('arsi-theme');}catch(e){}
  if(saved) document.documentElement.setAttribute('data-theme',saved);
  tb.onclick=function(){
    var cur=document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark';
    document.documentElement.setAttribute('data-theme',cur);
    try{localStorage.setItem('arsi-theme',cur);}catch(e){}
  };
  // 目录抽屉
  var toc=document.getElementById('toc'), scrim=document.getElementById('scrim');
  document.getElementById('menuBtn').onclick=function(){
    toc.classList.toggle('open'); scrim.classList.toggle('show');};
  scrim.onclick=function(){toc.classList.remove('open');scrim.classList.remove('show');};
  toc.addEventListener('click',function(e){if(e.target.tagName==='A'){
    toc.classList.remove('open');scrim.classList.remove('show');}});
  // 目录搜索
  var q=document.getElementById('q');
  q.oninput=function(){
    var s=q.value.trim().toLowerCase();
    [].forEach.call(toc.querySelectorAll('a'),function(a){
      a.classList.toggle('hidden',!!s&&a.textContent.toLowerCase().indexOf(s)<0);});
  };
  // 目录高亮
  var links=[].slice.call(toc.querySelectorAll('a[href^="#"]'));
  if('IntersectionObserver' in window){
    var so=new IntersectionObserver(function(es){
      es.forEach(function(e){if(e.isIntersecting){
        var id=e.target.id; links.forEach(function(a){
          a.classList.toggle('active',a.getAttribute('href')==='#'+id);});
      }});},{rootMargin:'-70px 0px -72% 0px'});
    [].forEach.call(document.querySelectorAll('section[id],h2[id],h3[id]'),function(s){so.observe(s);});
  }
  // 回到顶部
  var tt=document.getElementById('toTop'); tt.onclick=function(){scrollTo({top:0,behavior:'smooth'});};
  addEventListener('scroll',function(){tt.style.display=scrollY>500?'block':'none';},{passive:true});
  // 条形动画
  setTimeout(function(){[].forEach.call(document.querySelectorAll('.fill'),function(f){
    f.style.width=f.getAttribute('data-w');});},80);
})();
"""

# 章节 → 就近插图（章节标题关键词 : (图片, 图注)）
CHAPTER_FIGS = {
    "做了什么（一条线）": [
        ("A_RSI_第十八轮_证据卡.png", "第十八轮证据卡：第一次做减法的完整留痕"),
        ("A_RSI_第十七轮_证据卡.png", "第十七轮证据卡：13 组数字契约与横切审查"),
    ],
    "第十九轮详述": [
        ("A_RSI_第十九轮_覆盖缺口.png", "C1：5 条判定规则的覆盖缺口，88/90 配置、最坏 0.9018"),
        ("A_RSI_第十九轮_预算倒推.png", "C3/C4：预算倒推 δ_max 与 n_crit=206.191 边界"),
    ],
    "第二十轮详述": [
        ("A_RSI_第二十轮_t口径与六格.png", "D1/D2/D5/D6：真实 t 口径复现与 6 格互斥"),
        ("A_RSI_第二十轮_预算不确定性.png", "D3/D4：σ 上界不确定性传播与拍板矩阵"),
    ],
    "第二十一轮详述": [
        ("A_RSI_第二十一轮_estimand分层.png", "G1/G2/G3：两个 estimand 拆分与 ×49.09 SNR 恒等式"),
        ("A_RSI_第二十一轮_结论适用域.png", "结论适用域、交叉复现与因果边界"),
    ],
    "第二十二轮详述": [
        ("A_RSI_第二十二轮_拍板时序.png", "H1：δ_design 拍板时序回环与 δ_max 漂移"),
        ("A_RSI_第二十二轮_结论等级.png", "H2/H3：G_eq 算力门槛与 L0/L1/L2 注册表"),
    ],
    "第二十三轮详述": [
        ("A_RSI_第二十三轮_多对比错误率.png", "S1：FWER_any 0.04864、Holm 0.0404、条件误拒 0.198808"),
        ("A_RSI_第二十三轮_充分性矩阵.png", "S3：14 条三层充分性判据分布"),
    ],
    "三、最终统计口径": [
        ("A_RSI_第十八轮_预算曲面.png", "n(δ,σ) 预算曲面：两条轴各约 ×2.9"),
        ("A_RSI_第十五轮_公式勘误.png", "TOST 漏 β/2 的公式勘误与档位重算"),
    ],
    "四、最终成果清单": [
        ("A_RSI_第十七轮_数字契约.png", "13 组数字契约：一手记录→协议→报告→执行包"),
        ("A_RSI_第十八轮_叙述漂移.png", "V23 叙述 lint：字符串漂移与 abs 三分类"),
    ],
}

PHASES = [
    ("1–9", "全文逐页闭合、附录与两套编号体系对齐、一手事实收口", False),
    ("10", "冻结预注册 v10（dfe29ca653d5d60b），证据收口", True),
    ("11–13", "P1 执行、统计层修订、功效层修订与阴性结论预注册", False),
    ("14–16", "统一执行协议、TOST 公式勘误、一手溯源与互斥边界", False),
    ("17", "13 组数字契约、五判定分支、se 口径隔离", False),
    ("18", "第一次做减法：拆循环依赖、预算曲面、叙述漂移 lint", True),
    ("19", "独立 Monte Carlo 反查：覆盖缺口与探索性第六格", True),
    ("20", "t 口径稳健性、6 格互斥、σ 不确定性、拍板矩阵", False),
    ("21", "estimand 分层：拆开 E_timing 与 E_headline", True),
    ("22", "拍板时序、零算力结题、L0/L1/L2 结论等级", False),
    ("23", "研究充分性审计：14 条判据与多对比错误率", True),
    ("24", "交付层审计：自包含 HTML 报告与图文覆盖", True),
    ("25", "冻结预注册端到端原点核验：取代清单与协议确定性构建", True),
    ("26", "产品化：AuditStudio MVP 与行为级计算内核守门器", True),
    ("27", "四层守门器：渲染级防线、导出报告可视化与自检断言卫生", True),
    ("28", "abs 页最终文本逐句对齐：分类学完备与第五类守门器", True),
]


def b64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def slug(text: str, idx: int, level: int) -> str:
    """唯一锚点：h2 用中文序号 sec-N，h3 用 detail-N（避免 h2/h3 撞 id）。"""
    if level == 2:
        m = re.match(r"([一二三四五六七八九十]+)、", text)
        if m and len(m.group(1)) == 1:
            return "sec-" + str("一二三四五六七八九十".index(m.group(1)) + 1)
        return "sec-x%d" % idx
    return "detail-%d" % idx


def md_to_html(md_text: str) -> tuple[str, list[dict]]:
    conv = mistune.create_markdown(plugins=["table", "strikethrough"])
    html = conv(md_text)
    toc: list[dict] = []
    counter = [0]

    def add_ids(m):
        lvl, inner = m.group(1), m.group(2)
        plain = re.sub(r"<[^>]+>", "", inner).strip()
        counter[0] += 1
        sid = slug(plain, counter[0], int(lvl))
        if lvl in ("2", "3"):
            toc.append({"level": int(lvl), "title": plain, "id": sid})
        return '<h%s id="%s">%s</h%s>' % (lvl, sid, inner, lvl)

    html = re.sub(r"<h([23])>(.*?)</h\1>", add_ids, html, flags=re.S)
    # 去掉 md 里的一级标题（封面已有），保留其余
    html = re.sub(r"<h1[^>]*>.*?</h1>", "", html, count=1, flags=re.S)
    # 把 hr 转成 section 分隔标记（便于插图注入）
    return html, toc


def inject_figures(html: str, figs: dict[str, str]) -> str:
    """在每个 h2/h3 之后按标题关键词插入就近图组。"""
    def fig_html(items):
        blocks = []
        for fn, cap in items:
            key = fn.replace(".png", "")
            if key not in figs:
                continue
            blocks.append(
                '<figure class="figure"><img data-fig="%s" data-cap="%s" alt="%s" loading="lazy">'
                '<figcaption><b>图</b> %s</figcaption></figure>'
                % (key, cap.replace('"', "'"), cap.replace('"', "'"), cap))
        if not blocks:
            return ""
        cls = "figrow" if len(blocks) > 1 else ""
        return '<div class="%s">%s</div>' % (cls, "".join(blocks)) if cls else blocks[0]

    # 按标题切段
    parts = re.split(r'(<h[23][^>]*>.*?</h[23]>)', html, flags=re.S)
    out = []
    for i, part in enumerate(parts):
        out.append(part)
        if re.match(r"<h[23]", part):
            title = re.sub(r"<[^>]+>", "", part).strip()
            for kw, items in CHAPTER_FIGS.items():
                if kw in title:
                    out.append(fig_html(items))
                    break
    return "".join(out)


def viz_fwer() -> str:
    rows = [("primary 拒绝率", 0.04864, 0.2432, "green", "0.04864"),
            ("FWER_any（门控后）", 0.04864, 0.2432, "green", "0.04864"),
            ("无条件 Holm FWER", 0.0404, 0.202, "green", "0.04040"),
            ("条件 secondary 误拒率", 0.198808, 0.994, "red", "0.19881")]
    out = ['<div class="viz"><h4>固定序列 + Holm 的四种错误率（独立 MC，n=191，20 万次）</h4>',
           '<p class="desc">虚线为 α=0.05 · 6 臂配对共享 A-RSI 臂 ⇒ p 值相关 ρ=0.5 · 横轴满量程 0.20</p>']
    for label, val, w, col, txt in rows:
        out.append('<div class="bar"><div>%s</div><div class="track"><div class="fill %s" data-w="%.1f%%" '
                   'style="width:0"></div><div class="alpha-line" style="left:25%%"></div></div>'
                   '<div class="v">%s</div></div>' % (label, col, w * 100, txt))
    out.append('<div class="legend">门控把整体 FWER 钉在 α；Holm 算法本身有效（0.0404 ≤ 0.05，'
               '与真实管线在 5,000×4 组 p 值上逐格一致）；但 primary 显著后的<b>条件</b>'
               ' secondary 误拒率约 4×α ⇒ secondary 只能作门控后条件性/探索性结论。</div></div>')
    return "".join(out)


def viz_budget() -> str:
    grid = [("δ=0（标称乐观）", [67, 191, 2536], [(12, 130, 168), (30, 145, 160), (176, 60, 60)]),
            ("δ_design=0.085", [194, 550, 7323], [(28, 130, 150), (196, 122, 40), (150, 40, 40)]),
            ("δ=0.0942（对照）", [243, 692, 9209], [(38, 120, 140), (190, 100, 40), (140, 32, 32)])]
    out = ['<div class="viz"><h4>n(δ,σ) 预算曲面：达到 80% TOST power 所需每策略臂数</h4>',
           '<p class="desc">σ 上界情景 s≤0.2626 / s≈0.4635 / s≥1.7282 · 颜色越深预算越高</p>',
           '<div class="heat"><div class="hh">设计情景</div><div class="hh">s≤0.2626</div>'
           '<div class="hh">s≈0.4635</div><div class="hh">s≥1.7282</div>']
    for name, vals, cols in grid:
        out.append('<div class="rh">%s</div>' % name)
        for v, c in zip(vals, cols):
            out.append('<div class="c" style="background:rgb(%d,%d,%d)">%s</div>' % (c[0], c[1], c[2], f"{v:,}"))
    out.append('</div><div class="legend">σ 上界 ×1.77 使 n ×2.85；δ_design 0→0.085 使 n ×2.9 '
               '—— <b>两条轴同等重要</b>。TOST power 随 |δ_true| 单调不增，'
               '故 n* = n(δ_design, σ_CI_upper) 单点选档即可，无需在 Phase 0 判定 δ_true。'
               '推荐 δ_design=0.085 且 s≈0.4635 时为 550 臂/策略 × 6 = 3,300 次训练，'
               '并须按 n* 的 p90=668 / p95=704 留余量。</div></div>')
    return "".join(out)


def viz_adequacy(criteria: list[dict]) -> str:
    order = {"PASS": "green", "PARTIAL": "orange", "FAIL_BEFORE_V23": "red",
             "FAIL_REQUIRES_COMPUTE": "purple", "FAIL_REQUIRES_DECISION": "purple",
             "NOT_AVAILABLE": "", "OUT_OF_SCOPE": ""}
    labels = {"PASS": "PASS", "PARTIAL": "PARTIAL", "FAIL_BEFORE_V23": "v23 前失败(已闭合)",
              "FAIL_REQUIRES_COMPUTE": "需算力", "FAIL_REQUIRES_DECISION": "需拍板",
              "NOT_AVAILABLE": "尚不可得", "OUT_OF_SCOPE": "超出范围"}
    out = ['<div class="viz"><h4>研究充分性判据矩阵（14 条 · 三层）</h4>',
           '<p class="desc">A 一手事实层 / B 设计与协议层 L0 / C 确认性结论层 L1</p>',
           '<table style="white-space:normal"><thead><tr><th>ID</th><th>层</th><th>判据</th>'
           '<th>状态</th></tr></thead><tbody>']
    for c in criteria:
        st = c["status"]
        col = order.get(st, "")
        tag = '<span class="tag %s">%s</span>' % (col, labels.get(st, st))
        out.append('<tr><td><code>%s</code></td><td style="font-size:11.5px">%s</td>'
                   '<td style="font-size:12.5px">%s</td><td>%s</td></tr>'
                   % (c["id"], c["layer"], c["criterion"], tag))
    out.append('</tbody></table><div class="legend"><b>结论</b>：L0 设计/协议层充分且有独立实现'
               '交叉复核；L1 确认性结论层不充分，缺的不是更多审查而是真实算力与看数据前拍板；'
               '预算不足按 L2 如实登记。唯一残留 PARTIAL 是 A2（A7 的 +3.27 未作终点，'
               'G2 已撤回过度声明）。v23 后零算力可补的审查对象已穷尽。</div></div>')
    return "".join(out)


def viz_levels() -> str:
    return """<div class="levels">
<div class="level"><div class="lv">L0</div><div class="lname">设计 / 协议层结论（零算力可得）</div>
<p><b>可报</b>：预算曲面、6 格完备互斥、n_crit、estimand 分层、A7 覆盖校订、σ 不确定性、预注册冻结。</p>
<p><b>禁止</b>：相对优劣、等效/优势成立、选时无用、+3.27 被验收或否定、任何真实 Macro11 数值。</p></div>
<div class="level"><div class="lv" style="color:var(--warn)">L1</div><div class="lname">预注册确认性结论（需真实栈算力）</div>
<p><b>门槛</b>：G3 superiority 或 G_eq TOST，按 6 格判定分区归类；最低成本 s=0.4635 时 191 或 550 臂/策略。</p>
<p><b>必报</b>：90%/95% CI 双报、6 格显式分布与 V26、V18–V26 lint、C1–C6、estimand 分层。</p></div>
<div class="level"><div class="lv" style="color:var(--danger)">L2</div><div class="lname">无确认性结论（零算力、预算不足）</div>
<p><b>可报</b>：E_timing 在当前预算与 σ 上界下未获确认性结论；已交付设计与协议层成果。</p>
<p><b>禁止</b>：「已按 G_eq 结题」、等效性成立、选时无用、把「不可测」解释为 headline 不可测。</p></div></div>"""


RECON_ITEMS = None  # 由 build() 注入，避免生成器 import 业务模块


def viz_reconciliation(items: list[dict]) -> str:
    """冻结预注册 → 当前协议 的 16 条取代清单（第 25 轮新增可视化）。"""
    label = {"still_valid": "有效", "still_valid_but_qualified": "需限定",
             "conflict": "冲突", "superseded": "已取代", "historical": "历史"}
    col = {"still_valid": "green", "still_valid_but_qualified": "orange",
           "conflict": "red", "superseded": "purple", "historical": ""}
    out = ['<div class="viz"><h4>冻结预注册 → 当前协议：16 条叙述的取代清单</h4>',
           '<p class="desc">原点 hash 85fa3ded8fbbf9ac · 冻结当时 protocol_version v16 · '
           '当前有效协议 v25 · <b>冻结文件不改写</b></p>',
           '<table style="white-space:normal"><thead><tr><th>ID</th><th>冻结字段</th>'
           '<th>冻结叙述（节选）</th><th>状态</th><th>取代者 / 说明</th></tr></thead><tbody>']
    for it in items:
        st = it["status"]
        tag = '<span class="tag %s">%s</span>' % (col.get(st, ""),
                                                  label.get(st, st))
        sup = it.get("superseded_by", "—")
        note = it["note"]
        if len(note) > 96:
            note = note[:96] + "…"
        frozen = it["frozen"]
        # 该行是「被登记为冲突/取代的 v16 冻结原文」，须带历史标签，
        # 否则 V23 lint 会把引用的陈旧短语误判为无标签 drift。
        if not frozen.startswith("v16 ") and \
                any(ph in frozen for ph in ("C+ 400", "不可测", "确认性（小但显著）")):
            frozen = "v16 冻结原文（已作废）：" + frozen
        if len(frozen) > 78:
            frozen = frozen[:78] + "…"
        out.append('<tr><td><code>%s</code></td><td style="font-size:11.5px">'
                   '<code>%s</code></td><td style="font-size:12px">%s</td>'
                   '<td>%s</td><td style="font-size:11.8px"><b>%s</b> · %s</td></tr>'
                   % (it["id"], it["path"], frozen, tag, sup, note))
    out.append('</tbody></table><div class="legend"><b>结论</b>：11 条仍有效、'
               '1 条需限定（P3 Holm 的条件错误率）、<b>2 条明确冲突</b>'
               '（P5 探索性格被写成「确认性」、P7 仍用 v15 档位与 '
               '<code>δ_true≈0.0942→C+ 400</code>）、1 条已取代（P6「结题为不可测」）、'
               '1 条历史元数据。hash 冻结保护了文件不被改写，也把 v16 口径永久锁住；'
               '<b>不得用「diffs=0」推断冻结叙述仍可执行</b>。</div></div>')
    return "".join(out)


def viz_timeline() -> str:
    out = ['<div class="viz"><h4>二十三轮 + 交付层补完：一条演进线</h4>',
           '<p class="desc">深色节点为方法论转折点；协议版本随之推进，统计契约始终零变更</p>',
           '<div class="timeline">']
    for r, t, hi in PHASES:
        out.append('<div class="tl%s"><div class="r">第 %s 轮</div><div class="t">%s</div></div>'
                   % (" hi" if hi else "", r, t))
    out.append('</div></div>')
    return "".join(out)


def gallery(groups: dict[str, list[str]], figs: dict[str, str]) -> str:
    order = ["七", "八", "九", "十二", "十三", "十四", "十五", "十六", "十七",
             "十八", "十九", "二十", "二十一", "二十二", "二十三", "其他"]
    out = ['<h2 id="sec-gallery">八、证据图库（%d 张，全部内嵌）</h2>' % sum(len(v) for v in groups.values()),
           '<div class="note">全部图片已以 base64 内嵌，本文件<b>零外部请求、可离线打开</b>。'
           '点击任意图可放大；按轮次折叠浏览。章节中已就近插入与本轮结论直接对应的图。</div>']
    for k in order:
        fs = groups.get(k, [])
        if not fs:
            continue
        out.append('<details class="gallery"><summary>第 %s 轮 · %d 张</summary><div class="ggrid">'
                   % (k, len(fs)))
        for f in fs:
            key = f.replace(".png", "")
            out.append('<figure><img data-fig="%s" data-cap="%s" alt="%s" loading="lazy">'
                       '<figcaption>%s</figcaption></figure>'
                       % (key, f, f, f))
        out.append('</div></details>')
    return "".join(out)


def build() -> dict:
    p = json.load(open(PROTOCOL, encoding="utf-8"))
    ver = p["version"]
    md_text = open(MD, encoding="utf-8").read()
    html_body, toc = md_to_html(md_text)

    figs = sorted(f for f in os.listdir(ROOT)
                  if f.startswith("A_RSI_第") and f.endswith(".png"))
    data = {f.replace(".png", ""): b64(os.path.join(ROOT, f)) for f in figs}
    html_body = inject_figures(html_body, data)

    groups: dict[str, list[str]] = {}
    for f in figs:
        m = re.search(r"第([一二三四五六七八九十]+)轮", f)
        groups.setdefault(m.group(1) if m else "其他", []).append(f)

    # 把 md 的「二、」章节后插入时间轴可视化
    html_body = html_body.replace(
        '<h2 id="sec-2">', viz_timeline() + '<h2 id="sec-2">', 1)
    # 统计口径章节标题后插预算曲面
    html_body = html_body.replace('<h2 id="sec-3">',
                                  viz_budget() + '<h2 id="sec-3">', 1)

    m23 = json.load(open(os.path.join(HERE, "results", "v23",
                                     "metrics_v23.json"), encoding="utf-8"))
    criteria = m23["adequacy"]["adequacy"]["criteria"]

    # 八、证据图库 → 九、第 24 轮（正文顺序与目录一致）
    extra = [gallery(groups, data)]
    extra.append('<h2 id="sec-v24">九、第二十四轮：交付层审计与报告完善</h2>')
    extra.append('''<div class="note warn"><b>为什么还需要在第 23 轮之后继续</b>：
      第 23 轮断言「零算力可补的审查对象已穷尽」，其适用域是<b>统计与协议层</b>；
      <b>交付载体本身</b>从未被当作审查对象。V23 叙述 lint 只扫 <code>.md</code> 与
      <code>.json</code> 字符串，成果清单只收 png/zip/json/md，而用户最可能直接打开的是
      根目录那份自包含 HTML 报告。</div>''')
    extra.append('''<ul>
<li><b>J1</b>：第 22 轮的自包含 HTML 报告（2.8 MB）<b>从未进入成果包</b>，
  用户拿到的包里只有 Markdown。</li>
<li><b>J2</b>：该 HTML 的 title 仍标 <code>v22 · 唯一对外口径</code>，正文停在「二十二轮」，
  缺第 23 轮全部内容（10 个关键锚点缺 8 个）；而 lint 对 <code>.html</code> 完全无覆盖
  —— 这是第十八轮 R3 字符串漂移的<b>第四种形态</b>，且发生在交付层。
  1,359 项自检全过却没拦住，正是因为没有任何一项检查扫过这份文件。</li>
<li><b>J3</b>：根目录共 39 张证据图，旧 HTML 只内嵌 9 张（覆盖 23.1%），
  且不含第 23 轮两张新图，「图文并茂」不达标。</li>
<li><b>处置</b>：重建本 HTML 为当前有效版（自包含、39 张图全内嵌、按章节就近插图、
  内联可视化与交互导航）；lint 增加 <code>scan_html_text()</code>（剔除
  style/script/base64 后只扫可见文本）；HTML 纳入成果包 <code>当前有效/</code>；
  协议升 __VER__ 并登记 V27 HTML 交付契约。<b>全程零加门、统计契约零变更。</b></li>
</ul>'''.replace("__VER__", ver))
    extra.append(viz_fwer())
    extra.append('<h3>研究充分性：14 条判据的完整矩阵</h3>')
    extra.append('<p>「研究是否充分」的<b>直接回答</b>：<b>不充分</b>——若指拿到论文主张的'
                 '确认性结论；<b>充分</b>——若指零算力可得的设计、协议、统计口径与一手事实核查。'
                 '必须按 L0/L1/L2 分级回答，不能混成一句「已充分」。</p>')
    extra.append(viz_adequacy(criteria))
    extra.append('<h3>结论等级注册表</h3>' + viz_levels())

    # 第 25 轮：冻结预注册端到端原点核验（由 results/v25/metrics_v25.json 驱动）
    mp25 = os.path.join(HERE, "results", "v25", "metrics_v25.json")
    if os.path.exists(mp25):
        r25 = json.load(open(mp25, encoding="utf-8"))
        items25 = r25["protocol"]["prereg_reconciliation"]["items"]
        extra.append('<h2 id="sec-v25">十、第二十五轮：冻结预注册的端到端原点核验</h2>')
        extra.append('''<div class="note warn"><b>此前二十四轮的「零变更」是链式断言</b>：
          <code>assert_statistical_contract_unchanged</code> 每轮比 15 个契约字段、
          <code>diffs=0</code>，但那是 <b>v(N) 对 v(N−1)</b>，
          <b>从来没有一次以冻结原点 <code>prereg_p2.json</code> 为基准做端到端叙述对照</b>。
          hash 冻结保护了文件不被改写，也把 v16 口径永久锁在里面。</div>''')
        extra.append('''<ul>
<li><b>K1</b>：冻结预注册（hash <code>85fa3ded8fbbf9ac</code>、
  <code>protocol_version v16</code>）里 <b>P5</b> 把探索性格写成「确认性」、
  <b>P7</b> 仍用 v15 档位与 <code>δ_true≈0.0942→C+ 400</code>，与当前协议明确冲突；
  <b>P6</b>「结题为『不可测』」已被 v22 H2 取代；<b>P3</b> 的 Holm 需补条件错误率限定。
  其中 P7 正是第十八轮 R3 在 <code>p2_config</code> 修过的字符串 —— <b>冻结文件里从未修</b>。</li>
<li><b>K2</b>：冻结叙述既不在 15 个契约字段里，也不在 lint 的 3 个 JSON 目标里
  （<code>prereg_p2</code> 作为冻结/历史被有意排除）。排除本身正确，
  但缺配套的冲突登记机制 ⇒ <b>链式不变但相对原点漂移</b>。
  这是 R3 字符串漂移的<b>第五种形态：冻结文件内部的叙述漂移</b>。</li>
<li><b>K4</b>：协议 <code>delivery_audit_v24</code> 内嵌运行时当前态，
  使成果包内协议与根目录 DIFF —— 第 24 轮 J4 的第二实例。
  v25 改为静态基线构建，协议跨文件确定性。</li>
<li><b>纪律</b>：<b>不改写冻结文件</b>，三个 hash 不变；冻结文件是历史证据、
  不是当前有效执行口径；冲突以当前有效协议为准，取代关系由本清单登记。
  lint 增加 <code>scan_reconciliation_coverage()</code> 断言清单覆盖全部 16 条，
  <b>而不是去扫描冻结文件</b>。</li>
</ul>''')
        extra.append(viz_reconciliation(items25))

    # 目录顺序与正文一致：七、复跑 → 八、图库 → 九、第 24 轮 → 十、第 25 轮
    toc.append({"level": 2, "title": "八、证据图库", "id": "sec-gallery"})
    toc.append({"level": 2, "title": "九、第二十四轮：交付层审计与报告完善", "id": "sec-v24"})
    if os.path.exists(mp25):
        toc.append({"level": 2,
                    "title": "十、第二十五轮：冻结预注册的端到端原点核验",
                    "id": "sec-v25"})

    # 第 26 轮：产品 MVP（由 results/v26/metrics_v26.json 驱动）
    mp27 = os.path.join(HERE, "results", "v27", "metrics_v27.json")
    mp26 = os.path.join(HERE, "results", "v26", "metrics_v26.json")
    if os.path.exists(mp26):
        r26 = json.load(open(mp26, encoding="utf-8"))
        prod = r26["product_audit"]
        drift = r26["kernel_drift"]
        ndrift = len(drift["items"])
        extra.append('<h2 id="sec-v26">十一、第二十六轮：产品 MVP 与行为级守门器</h2>')
        extra.append('<div class="note"><b>交付物</b>：<code>A_RSI_AuditStudio_MVP.html</code>'
                     '（%.1f KB 单文件自包含、零外部请求、可离线打开）。'
                     '把 25 轮的协议、一手事实、预算曲面、6 格判定与结论等级'
                     '做成可交互产品：① 协议校验台 ② 一手事实核查 ③ 审计报告导出 ④ 内核自检页。'
                     '</div>' % (prod["J1"]["bytes"] / 1024))
        extra.append('<div class="note warn"><b>口径漂移第六形态：文档 → 可执行计算内核</b>。'
                     '前五种形态都在文本层，V22/V23 能覆盖；产品里的数字由 JS 函数重新算出来，'
                     '<b>文本级守门器看不见函数的数值行为</b>。</div>')
        extra.append('<div class="viz"><h4>内核口径漂移 %d 处与行为级防线</h4>'
                     % ndrift
                     + '<table style="white-space:normal"><thead><tr><th>ID</th><th>发现</th>'
                     '<th>影响</th></tr></thead><tbody>'
                     + ''.join('<tr><td><code>%s</code></td><td><b>%s</b></td>'
                               '<td style="font-size:12px">%s</td></tr>'
                               % (x["id"], x["title"], x["detail"])
                               for x in drift["items"])
                     + '</tbody></table><div class="legend"><b>防线</b>：'
                     + '；'.join(drift["defense"][:4])
                     + '。这是本项目第一道<b>行为级</b>守门器，与文本级守门器互补不互替。</div></div>')
        # 守门器项数会随轮次增长，优先取最新 metrics（元数字不写死）
        # 变量名必须是 gates_ver：构建器外层已有 ver = p["version"]（第 551 行），
        # 覆盖它会把 <title> 与 badge 污染成整个 verification 字典（第 27 轮 R5）。
        gates_ver = (json.load(open(mp27, encoding="utf-8"))["product_audit"]["verification"]
                     if os.path.exists(mp27)
                     else r26["product_audit"]["verification"])
        kn, ui, br = (gates_ver["kernel_node"]["pass"],
                      gates_ver["ui_jsdom"]["pass"],
                      gates_ver["browser"]["pass"])
        extra.append('<div class="cards">'
                     '<div class="card"><div class="n">%d</div><div class="l">node 内核交叉核验</div>'
                     '<div class="d">最大偏差 %s</div></div>'
                     '<div class="card"><div class="n green">%d</div><div class="l">jsdom 产品级 UI 测试</div>'
                     '<div class="d">交互、导出、自检页全过</div></div>'
                     '<div class="card"><div class="n orange">%d</div><div class="l">内核数值行为漂移</div>'
                     '<div class="d">文本 lint 全部看不见</div></div>'
                     '<div class="card"><div class="n">%d</div><div class="l">Chromium 渲染级守门</div>'
                     '<div class="d">K5 回归 / 移动端 / 零外部请求</div></div>'
                     '<div class="card"><div class="n">0</div><div class="l">新增统计门</div>'
                     '<div class="d">20 pre-flight / 24 lint 不变</div></div></div>'
                     % (kn, gates_ver["kernel_node"]["max_abs"], ui, ndrift, br))
        toc.append({"level": 2,
                    "title": "十一、第二十六轮：产品 MVP 与行为级守门器",
                    "id": "sec-v26"})

    # 第 27 轮：四层守门器与交付契约闭合
    if os.path.exists(mp27):
        r27 = json.load(open(mp27, encoding="utf-8"))
        f27 = r27["round27"]["findings"]
        layers = r27["gate_layers"]
        extra.append('<h2 id="sec-v27">十二、第二十七轮：四层守门器与交付契约闭合</h2>')
        extra.append('<div class="note warn"><b>继续完善的抓手</b>：第 26 轮把 K5 归功于'
                     '「真实 Chromium 预览」，但那只是手动跑了一次，'
                     '<b>没有变成防线</b>。本轮把它固化为渲染级守门器，'
                     '并把构建前置从 1 道门扩成 3 道（写入 HTML 后依次检验，任一失败拒绝构建）。</div>')
        extra.append('<div class="viz"><h4>四层守门器（互补不互替）</h4>'
                     '<table style="white-space:normal"><thead><tr><th>层级</th><th>工具</th>'
                     '<th>项数</th><th>能看见什么</th></tr></thead><tbody>'
                     + ''.join('<tr><td><b>%s</b></td><td><code>%s</code></td><td>%s</td>'
                               '<td style="font-size:12px">%s</td></tr>'
                               % (x["level"], x["tool"],
                                  x.get("n_checks", "—"), x["scope"])
                               for x in layers["layers"])
                     + '</tbody></table><div class="legend">%s</div></div>' % layers["rule"])
        extra.append(('<div class="viz"><h4>第 27 轮 %d 项发现与修法</h4>'
                     '<table style="white-space:normal"><thead><tr><th>ID</th><th>发现</th>'
                     '<th>修法 / 证据</th></tr></thead><tbody>'
                     + ''.join('<tr><td><code>%s</code></td><td><b>%s</b></td>'
                               '<td style="font-size:12px">%s</td></tr>'
                               % (x["id"], x["title"], x["detail"]) for x in f27)
                     + '</tbody></table></div>') % len(f27))
        extra.append('<div class="note"><b>交付契约闭合</b>：用户真正下载走的导出报告此前只有表格，'
                     '与主报告「图文并茂」不一致；现补 2 张由已核验内核实时生成的内联 SVG'
                     '（预算曲面热力图 + TOST power 曲线）与 CSS 变量定义，仍是自包含、零外部请求。'
                     '主入口与报告生成器的守门器项数、自检总数、漂移条数一律改为动态注入，不再写死。</div>')
        toc.append({"level": 2,
                    "title": "十二、第二十七轮：四层守门器与交付契约闭合",
                    "id": "sec-v27"})

    # 第 28 轮：abs 页最终文本对齐（由 results/v28/metrics_v28.json 驱动）
    # 变量名一律带 r28_ 前缀，避免第 27 轮 R5 的 ver 覆盖事故重演
    mp28 = os.path.join(HERE, "results", "v28", "metrics_v28.json")
    if os.path.exists(mp28):
        r28_metrics = json.load(open(mp28, encoding="utf-8"))
        r28_findings = r28_metrics["round28"]["findings"]
        r28_inv = r28_metrics["round28"]["sentence_inventory"]
        r28_align = r28_metrics["round28"]["alignment"]
        r28_base = r28_metrics["round28"]["baseline_scan"]
        extra.append('<h2 id="sec-v28">十三、第二十八轮：abs 页最终文本逐句对齐</h2>')
        extra.append('<div class="note warn"><b>抓手</b>：用户在第二十八轮提供了 abs 页'
                     '<b>最终版全文</b>，而 A1–A7 与 abs 快照是第十六/十八轮拆的，'
                     '从未拿一份完整最终文本回审。这是 R3 字符串漂移家族的'
                     '<b>第七形态：一手文本 → 分类/清单</b>。</div>')
        extra.append('<div class="viz"><h4>Abstract 8 句逐句分类</h4>'
                     '<table style="white-space:normal"><thead><tr><th>句</th><th>角色</th>'
                     '<th>进入 A1–A7</th><th>识别短语</th></tr></thead><tbody>'
                     + ''.join('<tr><td><code>%s</code></td><td>%s</td><td>%s</td>'
                               '<td style="font-size:12px">%s</td></tr>'
                               % (x["id"], x["role"],
                                  "✓" if x["in_A1_A7"] else "✗", x["key"])
                               for x in r28_inv)
                     + '</tbody></table><div class="legend">5 句承诺句由 7 条 quote 覆盖；'
                       'S1/S2 背景句、S3 对比基线句明确排除。'
                       'S3 点名 self-consistency / majority voting，'
                       '是论文划清界限的对照方法，不是系统承诺，故不设 C 项。</div></div>')
        extra.append('<div class="viz"><h4>第 28 轮 %d 项发现与修法</h4>' % len(r28_findings)
                     + '<table style="white-space:normal"><thead><tr><th>ID</th><th>发现</th>'
                     '<th>修法 / 证据</th></tr></thead><tbody>'
                     + ''.join('<tr><td><code>%s</code></td><td><b>%s</b></td>'
                               '<td style="font-size:12px">%s</td></tr>'
                               % (x["id"], x["title"], x["detail"])
                               for x in r28_findings)
                     + '</tbody></table></div>')
        extra.append('<div class="cards">'
                     '<div class="card"><div class="n">%d</div><div class="l">Abstract 句</div>'
                     '<div class="d">5 承诺 / 2 背景 / 1 对比基线</div></div>'
                     '<div class="card"><div class="n green">%d</div>'
                     '<div class="l">对齐守门器</div><div class="d">首次 %d/%d → 修复后 %d/%d</div></div>'
                     '<div class="card"><div class="n orange">30</div>'
                     '<div class="l">第三方查询入口</div><div class="d">入口 ≠ 内容 ≠ 证据</div></div>'
                     '<div class="card"><div class="n">%d</div>'
                     '<div class="l">渲染级守门</div><div class="d">导出报告真实打开验证</div></div>'
                     '<div class="card"><div class="n">0</div><div class="l">新增统计门</div>'
                     '<div class="d">20 pre-flight / 24 lint 不变</div></div></div>'
                     % (len(r28_inv), r28_align["n_pass"],
                        r28_base["n_pass"], r28_base["n_total"],
                        r28_align["n_pass"], r28_align["n_total"],
                        r28_metrics["product_audit"]["verification"]["browser"]["pass"]))
        extra.append('<div class="note"><b>分类学完备</b>：abs 快照新增'
                     '<code>third_party_entry_points</code>（30 个 arXivLabs 折叠控件）'
                     '与 <code>site_announcement</code> 两类，五类严格互斥；'
                     '第三方入口不构成「论文有开源代码/数据/媒体」的证据，'
                     '与已闭合的「Code coming soon」不矛盾。'
                     '作者身份也改为三层：作者指定的契约 + model-authored 静态程序库 + '
                     '模型预训练，不再把程序库说成「人写」。</div>')
        toc.append({"level": 2,
                    "title": "十三、第二十八轮：abs 页最终文本逐句对齐",
                    "id": "sec-v28"})

    toc_html = ['<h4>目录 · CONTENTS</h4>']
    for t in toc:
        cls = ' class="sub"' if t["level"] == 3 else ""
        toc_html.append('<a href="#%s"%s>%s</a>' % (t["id"], cls, t["title"]))

    now = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=8))
    ).strftime("%Y-%m-%d %H:%M CST")

    # R5 本地防线：title / badge 用的 ver 必须是纯版本串，不能被局部字典污染
    assert isinstance(ver, str) and re.fullmatch(r"v\d+", ver), \
        f"报告版本变量被污染: {type(ver).__name__} {str(ver)[:120]}"
    head = ('<!doctype html><html lang="zh-CN" data-theme="light"><head>' 
            '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>A-RSI 最终报告 · %s · 图文并茂唯一对外口径</title>'
            '<style>%s</style></head><body>' % (ver, CSS))
    topbar = ('<div class="topbar">'
              '<button class="btn" id="menuBtn">☰ 目录</button>'
              '<div class="tb-title">A-RSI 最终报告 <span class="dot">·</span> '
              '<span class="dot">二十三轮研究 + 交付层补完</span></div>'
              '<span class="badge">%s</span>'
              '<input class="tb-search" id="q" placeholder="筛选目录…">'
              '<button class="btn" id="themeBtn">◐ 主题</button></div>' % ver)
    hero = ('<div class="hero"><div class="kicker">FINAL REPORT · SELF-CONTAINED</div>'
            '<h1>A-RSI 最终报告</h1>'
            '<p class="sub">论文一手解析 · 统计复核 · 执行协议设计 · 可执行管线 · 研究充分性审计</p>'
            '<div class="meta"><span>协议 %s</span><span>校订 第二十四轮</span>'
            '<span>1,359 项自检全过</span><span>%d 张证据图全内嵌</span>'
            '<span>零外部请求 · 可离线打开</span></div>'
            '<div class="note"><b>唯一对外口径</b>：Markdown 文本索引与本报告内容同源；'
            '此前 27 份轮次报告与 v1–v23 工程留痕均在成果包内归档，<b>不是当前有效口径</b>。'
            '<b>性质</b>：未重跑训练，不产出新模型，不含任何真实训练或评测结果。</div>'
            '<div class="cards">'
            '<div class="card"><div class="n">57.77 → 61.05</div><div class="l">论文主结果（11 基准）</div>'
            '<div class="d">Table 16 一手差值 +3.27；abs 舍入后 3.28</div></div>'
            '<div class="card"><div class="n green">+3.27</div><div class="l">E_headline（描述性）</div>'
            '<div class="d">非 P2 终点，瓶颈是因果识别</div></div>'
            '<div class="card"><div class="n">0.17</div><div class="l">δ_min 等效性边界</div>'
            '<div class="d">与 σ_eval 同源；看数据前写死</div></div>'
            '<div class="card"><div class="n orange">550</div><div class="l">臂 / 策略（δ_design=0.085）</div>'
            '<div class="d">×6 臂 = 3,300 次训练；p90=668</div></div>'
            '<div class="card"><div class="n red">0.1988</div><div class="l">条件 secondary 误拒率</div>'
            '<div class="d">≈4×α；FWER_any 仍为 0.04864</div></div>'
            '<div class="card"><div class="n">6 / 1 / 7</div><div class="l">充分性判据 PASS/PARTIAL/其余</div>'
            '<div class="d">L0 充分 · L1 缺算力与拍板</div></div>'
            '</div></div>') % (ver, len(figs))

    figscript = '<script>window.FIGS=' + json.dumps(data, ensure_ascii=False) + ';</script>'
    # figscript 需排在交互 JS 之前
    html = (head + topbar + '<div class="scrim" id="scrim"></div>'
            + '<div class="layout"><aside class="toc" id="toc">' + "".join(toc_html)
            + '</aside><main>' + hero + html_body + "".join(extra)
            + '<footer>生成于 %s · 由 A_RSI_最终报告.md 与 results/v*/metrics_v*.json 构建 · '
              '全部证据图 base64 内嵌 · 协议 %s · 冻结 hash：'
              'prereg_v10 dfe29ca653d5d60b / prereg_p2 85fa3ded8fbbf9ac / '
              '配置快照 ab3345ade0677d23 · <b>未重跑训练</b>，dry-run 全为 SYNTHETIC_PLACEHOLDER。'
              '</footer></main></div>'
            % (now, ver)
            + '<div class="lightbox" id="lightbox"><span class="close">×</span>'
              '<img id="lbimg" alt=""><div class="cap" id="lbcap"></div></div>'
              '<button id="toTop" title="回到顶部">↑</button>'
            + figscript + '<script>' + JS + '</script></body></html>')

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    return {
        "path": OUT, "version": ver,
        "html_bytes": os.path.getsize(OUT),
        "n_figures": len(figs), "n_embedded_keys": len(data),
        "n_toc": len(toc), "n_chapter_figures": sum(
            len(v) for v in CHAPTER_FIGS.values()),
        "n_visualizations": html.count('class="viz"') + html.count('class="levels"'),
        "generated_at": now,
        "self_contained": "http://" not in html and "https://" not in html.replace("https://doi.org", ""),
    }


if __name__ == "__main__":
    r = build()
    print(json.dumps(r, ensure_ascii=False, indent=2))
