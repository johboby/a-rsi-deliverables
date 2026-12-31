/* A-RSI AuditStudio · 产品级 UI 测试（node + jsdom）
 *   node test_mvp_ui.js
 * 真实加载自包含 HTML、执行内联脚本、模拟点击与配置变更。
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const HTML = path.join(__dirname, '..', 'A_RSI_AuditStudio_MVP.html');
let pass = 0, fail = 0;
function ck(name, cond, extra) {
  if (cond) { pass++; console.log('  ok  ' + name); }
  else { fail++; console.log('  FAIL ' + name + (extra ? ' → ' + extra : '')); }
}

const errors = [];
const dom = new JSDOM(fs.readFileSync(HTML, 'utf8'), {
  runScripts: 'dangerously', pretendToBeVisual: true, url: 'file:///mvp/index.html'
});
const w = dom.window, d = w.document;
w.addEventListener('error', e => errors.push(String(e.error || e.message)));
// URL.createObjectURL 在 jsdom 不存在，导出用桩
let exported = null;
w.Blob = function (parts, opts) { this.parts = parts; this.type = (opts||{}).type || ''; };
w.URL.createObjectURL = function (blob) { exported = blob; return 'blob:mock'; };
w.URL.revokeObjectURL = function () {};
w.HTMLAnchorElement.prototype.click = function () {};
const $ = s => d.querySelector(s), $$ = s => [].slice.call(d.querySelectorAll(s));
function set(id, v) {
  const el = $('#' + id); el.value = v;
  el.dispatchEvent(new w.Event('change', { bubbles: true }));
}
function click(sel) { const el = $(sel); el.dispatchEvent(new w.MouseEvent('click', { bubbles: true })); }

console.log('=== 加载与无脚本错误 ===');
ck('jsdom 加载成功且内核挂载', !!w.MVPKernel && !!w.MVP_DATA);
ck('页面脚本无未捕获异常', errors.length === 0, errors.join(' | '));
ck('版本 badge 与协议一致', $('#verBadge').textContent === 'MVP ' + w.MVP_DATA.protocol_version);
ck('4 个 tab / 4 个面板', $$('.tab').length === 4 && $$('.panel').length === 4);
ck('默认仅 p1 可见', $('#p1').classList.contains('on') && !$('#p2').classList.contains('on'));

console.log('=== ① 协议校验台默认渲染 ===');
ck('6 张 KPI 卡', $$('#kpis .kpi').length === 6);
ck('默认 n*=550 出现在页面', /550/.test($('#kpis').textContent));
ck('20 条 pre-flight', $$('#pfOut .pfi').length === 20);
ck('默认 pre-flight 20/20（α 方案已选）',
   $('#pfOut').textContent.indexOf('通过 20/20') >= 0,
   $('#pfOut').textContent.slice(-120));
ck('6 格分区全部渲染且恰 1 格高亮',
   $$('#cellOut .cell').length === 6 && $$('#cellOut .cell.on').length === 1);
ck('默认判定格为 b4_small_significant',
   $('#cellOut .cell.on .cid').textContent === 'b4_small_significant',
   $('#cellOut .cell.on .cid').textContent);
ck('预算曲面 SVG 含 9 个可点格', $$('#surface g[data-row]').length === 9);
ck('曲面数字与期望一致（67/191/550/692）',
   /550/.test($('#surface').textContent) && /692/.test($('#surface').textContent)
   && /67/.test($('#surface').textContent));
ck('power 曲线 SVG 有 3 条 polyline', $$('#powerCurve polyline').length === 3);
ck('gateNote 为 COMPLIANT', /COMPLIANT 20\/20/.test($('#gateNote').textContent));
ck('默认档结论等级为 L0（设计层，v26 K5）',
   /L0/.test($('#kpis').textContent), $('#kpis').textContent.replace(/\s+/g,' ').slice(-160));
ck('判定格 KPI 显示短 ID 不溢出',
   $$('#kpis .kpi .n').some(x => /^B[1-6]$/.test(x.textContent.trim())));

console.log('=== 配置交互：真实拦截 ===');
set('fBudget', '200');
ck('B=200 → P18 变红',
   $$('#pfOut .pfi.no').length === 1 && /P18/.test($('#pfOut .pfi.no .ic').textContent),
   $('#pfOut').textContent.slice(-160));
ck('B=200 → gate NONCOMPLIANT', /NONCOMPLIANT/.test($('#gateNote').textContent));
ck('B=200 预算不足 → 结论等级 L2', /L2/.test($('#kpis').textContent));
ck('B=200 → δ_max KPI 变化', /0\.0192/.test($('#kpis').textContent),
   $('#kpis').textContent.replace(/\s+/g,' ').slice(0,220));
$('#cV8').checked = true; $('#cV8').dispatchEvent(new w.Event('change', { bubbles: true }));
ck('勾选禁用先验 → P5 也被拦截', $$('#pfOut .pfi.no').length === 2);
$('#cV8').checked = false; $('#cV8').dispatchEvent(new w.Event('change', { bubbles: true }));
set('fAlpha', '');
set('fBudget', '400');
ck('B=400 且未声明 α → P17 拦截',
   $$('#pfOut .pfi.no').some(x => /P17/.test(x.textContent)));
set('fAlpha', '分割（各 0.025，严格 FWER=0.05）');
set('fBudget', '550');
ck('恢复推荐配置 → 20/20', $('#pfOut').textContent.indexOf('通过 20/20') >= 0);

console.log('=== CI 输入驱动 6 格分类 ===');
function setCI(a, b, c, e) {
  set('f90a', a); set('f90b', b); set('f95a', c); set('f95b', e);
}
const cases = [
  [[-0.05,0.06,-0.08,0.09], 'b1_equivalence'],
  [[-0.20,0.22,-0.28,0.30], 'b2_indeterminate'],
  [[0.22,0.40,0.19,0.43], 'b3_positive'],
  [[0.10,0.24,0.07,0.27], 'b6_exploratory'],
  [[-0.40,-0.22,-0.43,-0.19], 'b5_reverse']
];
for (const [ci, want] of cases) {
  setCI(...ci);
  ck('CI ' + ci.join(',') + ' → ' + want,
     $('#cellOut .cell.on .cid').textContent === want,
     $('#cellOut .cell.on .cid').textContent);
  if (want === 'b6_exploratory')
    ck('探索性格给出非确认性提示', /非确认性/.test($('#cellNote').textContent),
       $('#cellNote').textContent.slice(0, 160));
}
setCI(0.02, 0.08, 0.01, 0.09);

console.log('=== 曲面点击联动 ===');
const g = $$('#surface g[data-row]').find(x => x.dataset.row === 'delta_design_0.085'
                                            && x.dataset.col === '0');
g.dispatchEvent(new w.MouseEvent('click', { bubbles: true }));
ck('点击 s=0.2626 / δ=0.085 格 → B 变为 194', $('#fBudget').value === '194',
   $('#fBudget').value);
ck('σ 下拉切到 0.2626', $('#fSigma').value === '0.2626');
set('fSigma', '0.4635'); set('fBudget', '550'); set('fDesign', '0.085');

console.log('=== ② 事实核查页 ===');
click('.tab[data-p="p2"]');
ck('切到 p2', $('#p2').classList.contains('on') && !$('#p1').classList.contains('on'));
ck('A1–A8 八条主张（含对比基线，动态下限）',
   $$('#absClaims tbody tr').length >= 7);
ck('A8 登记为对比基线（非验收主张）',
   /对比基线（非验收主张）/.test($('#absClaims').textContent)
   && /self-consistency/.test($('#absClaims').textContent));
ck('覆盖声明与对比基线说明可见',
   /覆盖声明/.test($('#coverageNote').textContent)
   && /对比基线/.test($('#contrastNote').textContent)
   && /排除/.test($('#coverageNote').textContent));
ck('A7 标 overclaimed_withdrawn', /overclaimed_withdrawn/.test($('#absClaims').textContent));
ck('16 条取代清单', $$('#reconTable tbody tr').length === 16);
ck('清单含 P5/P7 冲突标记', $$('#reconTable .tag.red').length === 2);
ck('14 条充分性判据', $$('#adequacy tbody tr').length === 14);
ck('一手事实分组可折叠', $$('#factGroups details').length >= 4);
ck('分组计数合计 143',
   w.MVP_DATA.fact_groups.reduce((a, x) => a + x.count, 0) === 143);
ck('报告纪律条目已渲染', $$('#discipline .pfi').length >= 9);

console.log('=== ③ 报告生成 ===');
click('.tab[data-p="p3"]');
ck('导出前检查 8 项', $$('#exportLint .pfi').length === 8);
ck('导出前检查全通过', $$('#exportLint .pfi.no').length === 0);
click('#btnPreview');
ck('预览摘要出现', /报告摘要/.test($('#preview').textContent));
click('#btnExport');
ck('触发 Blob 下载', exported !== null);
const txt = exported ? exported.parts.join('') : '';
ck('导出报告自包含（无外部资源引用）',
   !/<script[^>]+src=|<link[^>]+href=/i.test(txt));
ck('导出报告含 20 条 pre-flight', /二、20 条 pre-flight/.test(txt));
ck('导出报告含预算曲面与纪律', /预算曲面/.test(txt) && /必须随报告一起说的限定/.test(txt));
ck('导出报告标注未重跑训练', /未重跑训练/.test(txt));
ck('导出报告含 2 张内联 SVG 图（曲面 + power 曲线）',
   (txt.match(/<svg /g) || []).length === 2, (txt.match(/<svg /g)||[]).length);
ck('导出报告 SVG 用 CSS 变量且已定义变量',
   /:root\{--mu:/.test(txt) && /var\(--mu\)/.test(txt));
ck('导出报告图注说明由内核实时计算', /由已核验内核实时计算/.test(txt));
ck('导出报告含三个冻结 hash',
   /dfe29ca653d5d60b/.test(txt) && /85fa3ded8fbbf9ac/.test(txt)
   && /ab3345ade0677d23/.test(txt));
ck('导出报告含当前协议版本', new RegExp(w.MVP_DATA.protocol_version).test(txt));

console.log('=== ④ 内核自检页 ===');
click('.tab[data-p="p4"]');
ck('内核发现 4 条', $$('#kernelFindings .pfi').length === 4);
click('#btnSelf');
ck('自检 COMPLIANT', /COMPLIANT/.test($('#selfOut').textContent)
   && !/NONCOMPLIANT/.test($('#selfOut').textContent));
ck('自检 KPI 4 张', $$('#selfKpis .kpi').length === 4);
ck('内核 badge 更新为通过', /内核 ✓/.test($('#kernelBadge').textContent),
   $('#kernelBadge').textContent);
ck('自检最大偏差 ~1e-10', /1\.4\d\d[eE]-10/.test($('#selfOut').textContent),
   $('#selfOut').textContent.slice(0, 220));

console.log('=== 主题切换与最终错误检查 ===');
click('#themeBtn');
ck('主题切到 dark', d.documentElement.getAttribute('data-theme') === 'dark');
ck('全程无未捕获异常', errors.length === 0, errors.join(' | '));

console.log('=== 导出内容检查（同步） ===');
if (exported) {
  const txt2 = exported.parts.join('');
  ck('导出报告 > 4KB', txt2.length > 4000, String(txt2.length));
}

let finished = false;
function finish() {
  if (finished) return; finished = true;
  console.log(`\nRESULT pass=${pass} fail=${fail}`);
  process.exit(fail ? 1 : 0);
}
finish();
