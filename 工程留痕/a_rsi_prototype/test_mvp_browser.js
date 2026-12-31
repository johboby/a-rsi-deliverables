/* A-RSI AuditStudio · 真实浏览器渲染守门器（node + puppeteer + Chromium）
 *   node test_mvp_browser.js
 *
 * 为什么要有这一层：第 26 轮 K5（结论等级映射错误、判定格 KPI 文本溢出）
 * 是 jsdom 56 项全过之后，用真实 Chromium 渲染截图才发现的。
 * jsdom 不做布局、不跑真实 CSS 变量、不渲染 SVG 视口 —— 它验证 DOM 行为，
 * 不验证用户眼睛看到的东西。本守门器补上「真实渲染级」防线：
 *   文本级(V22/V23) → 内核级(node 171) → DOM 级(jsdom 59) → 渲染级(本文件)
 *
 * 由 build_mvp_v26.py 在写入 HTML 后调用；失败即拒绝构建。
 */
'use strict';
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer');

const HTML = path.join(__dirname, '..', 'A_RSI_AuditStudio_MVP.html');
const PREVIEW = path.join(__dirname, '..', 'A_RSI_AuditStudio_MVP_预览.png');
const CHROME = ['/usr/local/bin/chromium', '/usr/bin/google-chrome']
  .find(p => fs.existsSync(p));

let pass = 0, fail = 0;
function ck(name, cond, extra) {
  if (cond) { pass++; console.log('  ok  ' + name); }
  else { fail++; console.log('  FAIL ' + name + (extra ? ' → ' + String(extra).slice(0, 240) : '')); }
}

(async () => {
  if (!CHROME) { console.log('RESULT pass=0 fail=1 reason=no_chromium'); process.exit(1); }
  const browser = await puppeteer.launch({
    executablePath: CHROME,
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
  });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1440, height: 1100, deviceScaleFactor: 1 });
    const errs = [], reqs = [];
    page.on('pageerror', e => errs.push(String(e)));
    page.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
    page.on('request', r => { if (/^https?:/.test(r.url())) reqs.push(r.url()); });
    await page.goto('file://' + HTML, { waitUntil: 'load' });
    await new Promise(r => setTimeout(r, 500));

    console.log('=== 真实渲染：无错误 / 无外部请求 ===');
    const base = await page.evaluate(() => ({
      title: document.title,
      kernel: typeof window.MVPKernel,
      data: !!window.MVP_DATA,
      kpis: document.querySelectorAll('#kpis .kpi').length,
      pf: document.querySelectorAll('#pfOut .pfi').length,
      cells: document.querySelectorAll('#cellOut .cell').length,
      cellOn: document.querySelectorAll('#cellOut .cell.on').length,
      surface: document.querySelectorAll('#surface g[data-row]').length,
      polylines: document.querySelectorAll('#powerCurve polyline').length,
      tabs: document.querySelectorAll('.tab').length,
      overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      bodyBg: getComputedStyle(document.body).backgroundColor
    }));
    ck('页面脚本无未捕获异常', errs.length === 0, errs.join(' | '));
    ck('零外部网络请求', reqs.length === 0, reqs.join(' | '));
    ck('内核与数据挂载', base.kernel === 'object' && base.data);
    ck('6 KPI / 20 preflight / 6 格 / 9 曲面格',
       base.kpis === 6 && base.pf === 20 && base.cells === 6 && base.surface === 9,
       JSON.stringify(base));
    ck('恰 1 格高亮、power 曲线 3 条',
       base.cellOn === 1 && base.polylines === 3);
    ck('桌面视口无横向溢出', base.overflowX <= 1, base.overflowX);
    ck('CSS 变量生效（背景非默认白）',
       base.bodyBg !== 'rgba(0, 0, 0, 0)' && base.bodyBg !== '', base.bodyBg);

    console.log('=== K5 回归：结论等级与判定格短 ID ===');
    const k5 = await page.evaluate(() => {
      const cards = [...document.querySelectorAll('#kpis .kpi')];
      const lvl = cards.find(c => /结论等级/.test(c.querySelector('.l').textContent));
      const cell = cards.find(c => /判定格/.test(c.querySelector('.l').textContent));
      return { lvl: lvl ? lvl.querySelector('.n').textContent.trim() : null,
               cell: cell ? cell.querySelector('.n').textContent.trim() : null,
               kpiWidths: cards.map(c => c.querySelector('.n').scrollWidth
                                     - c.querySelector('.n').clientWidth) };
    });
    ck('默认档结论等级 = L0（设计层）', k5.lvl === 'L0', k5.lvl);
    ck('判定格 KPI 显示短 ID（B1–B6）', /^B[1-6]$/.test(k5.cell || ''), k5.cell);
    ck('KPI 数字无文本溢出', k5.kpiWidths.every(w => w <= 1), k5.kpiWidths.join(','));

    console.log('=== 真实交互：配置拦截 / tab / 主题 / 自检 ===');
    await page.evaluate(() => {
      const e = document.querySelector('#fBudget');
      e.value = '200'; e.dispatchEvent(new Event('change', { bubbles: true }));
    });
    const bad = await page.evaluate(() => ({
      no: document.querySelectorAll('#pfOut .pfi.no').length,
      gate: document.querySelector('#gateNote').textContent,
      lvl: [...document.querySelectorAll('#kpis .kpi')]
        .find(c => /结论等级/.test(c.querySelector('.l').textContent))
        .querySelector('.n').textContent.trim()
    }));
    ck('B=200 真实渲染下 P18 拦截且 NONCOMPLIANT',
       bad.no === 1 && /NONCOMPLIANT/.test(bad.gate), JSON.stringify(bad));
    ck('预算不足 → 结论等级 L2', bad.lvl === 'L2', bad.lvl);
    await page.evaluate(() => {
      const e = document.querySelector('#fBudget');
      e.value = '550'; e.dispatchEvent(new Event('change', { bubbles: true }));
    });

    await page.click('.tab[data-p="p4"]');
    await page.click('#btnSelf');
    const self = await page.evaluate(() => ({
      out: document.querySelector('#selfOut').textContent,
      badge: document.querySelector('#kernelBadge').textContent
    }));
    ck('浏览器内自检 COMPLIANT', /COMPLIANT/.test(self.out)
       && !/NONCOMPLIANT/.test(self.out));
    ck('内核 badge 更新为通过', /内核 ✓/.test(self.badge), self.badge);

    await page.click('#themeBtn');
    const dark = await page.evaluate(() => ({
      theme: document.documentElement.getAttribute('data-theme'),
      bg: getComputedStyle(document.body).backgroundColor
    }));
    ck('主题切换真实改变 CSS 变量', dark.theme === 'dark' && dark.bg !== base.bodyBg,
       JSON.stringify(dark));
    await page.click('#themeBtn');

    console.log('=== 移动端视口（390×844）===');
    await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 1 });
    await new Promise(r => setTimeout(r, 250));
    const mob = await page.evaluate(() => ({
      overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      grid: getComputedStyle(document.querySelector('.grid')).gridTemplateColumns,
      kpis: document.querySelectorAll('#kpis .kpi').length,
      tabsScrollable: document.querySelector('#tabs').scrollWidth
                      >= document.querySelector('#tabs').clientWidth
    }));
    ck('移动端无横向溢出', mob.overflowX <= 1, mob.overflowX);
    ck('栅格塌成单列', !/ /.test(mob.grid.trim()) || mob.grid.split(' ').length === 1,
       mob.grid);
    ck('tabs 可横向滚动且 KPI 仍完整', mob.tabsScrollable && mob.kpis === 6);

    console.log('=== 第 28 轮 T4：导出报告真实渲染（不是字符串断言）===');
    // 第 27 轮 R3 给导出报告补了 2 张内联 SVG，但只在 jsdom 里检查了
    // "<svg " 出现 2 次；jsdom 不做布局、不算 computed style，看不见图是否真的
    // 渲染出来、CSS 变量是否解析、是否横向溢出。这里用真实 Chromium 打开下载物。
    await page.setViewport({ width: 1100, height: 900, deviceScaleFactor: 1 });
    await page.click('.tab[data-p="p3"]');
    await page.evaluate(() => {
      window.__exported = null;
      const orig = URL.createObjectURL;
      URL.createObjectURL = function (blob) {
        window.__exported = blob; return orig.call(URL, blob);
      };
    });
    await page.click('#btnExport');
    const exported = await page.evaluate(async () => await window.__exported.text());
    ck('导出报告 > 8KB', exported.length > 8000, exported.length);
    const q = await browser.newPage();
    await q.setViewport({ width: 1100, height: 900, deviceScaleFactor: 1 });
    const eerrs = [], ereqs = [];
    q.on('pageerror', e => eerrs.push(String(e)));
    q.on('request', r => { if (/^https?:/.test(r.url())) ereqs.push(r.url()); });
    await q.setContent(exported, { waitUntil: 'load' });
    const ex = await q.evaluate(() => {
      const svgs = [...document.querySelectorAll('svg')];
      const texts = svgs.flatMap(s => [...s.querySelectorAll('text')].slice(0, 2));
      return {
        title: document.title,
        n_svg: svgs.length,
        svg_sizes: svgs.map(s => { const b = s.getBoundingClientRect();
                                   return [Math.round(b.width), Math.round(b.height)]; }),
        text_colors: texts.map(t => getComputedStyle(t).fill),
        n_polyline: document.querySelectorAll('polyline').length,
        n_table: document.querySelectorAll('table').length,
        overflowX: document.documentElement.scrollWidth
                   - document.documentElement.clientWidth,
        h2: [...document.querySelectorAll('h2')].map(x => x.textContent)
      };
    });
    ck('导出报告 2 张 SVG 且真实可见（宽高 > 0）',
       ex.n_svg === 2 && ex.svg_sizes.every(([w, h]) => w > 100 && h > 100),
       JSON.stringify(ex.svg_sizes));
    ck('导出 SVG 的 CSS 变量解析正确（非默认黑）',
       ex.text_colors.length >= 2
       && ex.text_colors.every(c => c !== 'rgb(0, 0, 0)'),
       ex.text_colors.join(','));
    ck('导出报告含 power 曲线与 3 表格',
       ex.n_polyline >= 3 && ex.n_table === 3,
       `polyline=${ex.n_polyline} table=${ex.n_table}`);
    ck('导出报告四章节齐全且标注版本',
       ex.h2.length === 4 && /v\d+/.test(ex.title), ex.title);
    ck('导出报告无横向溢出 / 零外部请求 / 无脚本错误',
       ex.overflowX <= 1 && ereqs.length === 0 && eerrs.length === 0,
       `over=${ex.overflowX} req=${ereqs.length} err=${eerrs.join('|')}`);
    await q.close();

    console.log('=== 截图与最终错误检查 ===');
    await page.setViewport({ width: 1440, height: 1100, deviceScaleFactor: 1 });
    await page.click('.tab[data-p="p1"]');
    await new Promise(r => setTimeout(r, 250));
    await page.screenshot({ path: PREVIEW, fullPage: false });
    ck('预览截图已生成', fs.existsSync(PREVIEW) && fs.statSync(PREVIEW).size > 20000);
    ck('全程无脚本错误', errs.length === 0, errs.join(' | '));
  } finally {
    await browser.close();
  }
  console.log(`\nRESULT pass=${pass} fail=${fail}`);
  process.exit(fail ? 1 : 0);
})().catch(e => {
  console.error('BROWSER GATE CRASH:', e.message);
  console.log(`RESULT pass=${pass} fail=${fail + 1}`);
  process.exit(1);
});
