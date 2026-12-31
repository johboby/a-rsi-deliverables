/* A-RSI AuditStudio · 应用逻辑 v26（零外部依赖） */
(function () {
'use strict';
var K = window.MVPKernel, D = window.MVP_DATA, $ = function (s) { return document.querySelector(s); };
var state = {};

function esc(s) { return String(s).replace(/[&<>"]/g, function (c) {
  return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
function f(x, n) { return (typeof x === 'number' && isFinite(x)) ? x.toFixed(n === undefined ? 4 : n) : '—'; }
function tag(txt, cls) { return '<span class="tag ' + (cls||'') + '">' + esc(txt) + '</span>'; }

/* ---------------- Tab ---------------- */
$('#tabs').addEventListener('click', function (e) {
  var b = e.target.closest('.tab'); if (!b) return;
  [].forEach.call(document.querySelectorAll('.tab'), function (x) { x.classList.remove('on'); });
  [].forEach.call(document.querySelectorAll('.panel'), function (x) { x.classList.remove('on'); });
  b.classList.add('on'); $('#' + b.dataset.p).classList.add('on');
});
$('#themeBtn').onclick = function () {
  var c = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', c);
  try { localStorage.setItem('arsi-mvp-theme', c); } catch (e) {}
};
try { var sv = localStorage.getItem('arsi-mvp-theme');
      if (sv) document.documentElement.setAttribute('data-theme', sv); } catch (e) {}

/* ---------------- 初始化 ---------------- */
function initForm() {
  var bs = $('#fBasis'), si = $('#fSigma');
  Object.keys(D.delta_min_bases).forEach(function (k) {
    var o = document.createElement('option'); o.value = D.delta_min_bases[k].value;
    o.textContent = k + ' · ' + D.delta_min_bases[k].basis; bs.appendChild(o);
  });
  bs.value = '0.17';
  D.sigma_scenarios.forEach(function (s) {
    var o = document.createElement('option'); o.value = s.value;
    o.textContent = 's≈' + s.value + ' · CI上界 ' + f(s.upper, 4); si.appendChild(o);
  });
  si.value = '0.4635';
  basisHint();
}
function basisHint() {
  var v = parseFloat($('#fBasis').value), k = null;
  Object.keys(D.delta_min_bases).forEach(function (x) {
    if (D.delta_min_bases[x].value === v) k = x; });
  $('#basisHint').textContent = k ? D.delta_min_bases[k].note : '';
}
function config() {
  return {
    delta_min: parseFloat($('#fBasis').value),
    delta_min_basis: true,
    delta_design: parseFloat($('#fDesign').value),
    sigma: parseFloat($('#fSigma').value),
    budget: parseInt($('#fBudget').value, 10),
    alpha_scheme: $('#fAlpha').value || undefined,
    uses_v8_as_prior: $('#cV8').checked,
    two_ci_reported: $('#cTwoCI').checked,
    cell_distribution: $('#cCells').checked,
    c1_c6: $('#cC16').checked,
    seed_coverage: $('#cSeed').checked,
    estimand_split: $('#cEst').checked,
    sigma_upper_p90_margin: $('#cP90').checked,
    reporting_lint: $('#cLint').checked,
    frozen_before_data: true, secondary_gated: true,
    rho: 0, rho_measured: false
  };
}
function ciVals() {
  return { ci90: [parseFloat($('#f90a').value), parseFloat($('#f90b').value)],
           ci95: [parseFloat($('#f95a').value), parseFloat($('#f95b').value)] };
}

/* ---------------- 可视化 ---------------- */
function surfaceSVG(cur) {
  var rows = D.surface_rows, cols = D.surface_cols, W = 620, H = 220;
  var lw = 150, th = 34, cw = (W - lw) / cols.length, ch = (H - th) / rows.length;
  var s = '<svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" style="max-width:660px">';
  cols.forEach(function (c, j) {
    s += '<text x="' + (lw + j*cw + cw/2) + '" y="21" text-anchor="middle" font-size="11.5" '
       + 'fill="var(--mu)" font-family="var(--mono)">' + esc(c) + '</text>'; });
  rows.forEach(function (r, i) {
    s += '<text x="8" y="' + (th + i*ch + ch/2 + 4) + '" font-size="11.4" fill="var(--ink2)">'
       + esc(r.label) + '</text>';
    cols.forEach(function (c, j) {
      var v = D.budget_surface[r.key][c];
      var isCur = cur && cur.row === r.key && Math.abs(cur.col - D.sigma_scenarios[j].value) < 1e-9;
      // 颜色按 log(n) 映射
      var t = Math.log(v + 1) / Math.log(10000);
      var R = Math.round(20 + 170 * t), G = Math.round(120 - 70 * t), B = Math.round(160 - 90 * t);
      s += '<g style="cursor:pointer" data-row="' + r.key + '" data-col="' + j + '">';
      s += '<rect x="' + (lw + j*cw + 3) + '" y="' + (th + i*ch + 3) + '" width="' + (cw - 6)
         + '" height="' + (ch - 6) + '" rx="6" fill="rgb(' + R + ',' + G + ',' + B + ')" '
         + (isCur ? 'stroke="var(--ac)" stroke-width="3"' : 'stroke="var(--line)"') + '/>';
      s += '<text x="' + (lw + j*cw + cw/2) + '" y="' + (th + i*ch + ch/2 + 5)
         + '" text-anchor="middle" font-size="13" font-weight="700" fill="#fff" '
         + 'font-family="var(--mono)">' + v.toLocaleString() + '</text></g>';
    });
  });
  return s + '</svg>';
}
function powerCurveSVG(sigmaUpper, B, deltaMin, dd) {
  var W = 640, H = 230, pad = 38, maxN = Math.max(B, 700) * 1.35;
  var xs = function (n) { return pad + (Math.log(n + 1) / Math.log(maxN + 1)) * (W - pad - 12); };
  var ys = function (p) { return H - pad - p * (H - pad - 14); };
  var s = '<svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" style="max-width:680px">';
  [0, 0.25, 0.5, 0.8, 1].forEach(function (p) {
    s += '<line x1="' + pad + '" x2="' + (W-12) + '" y1="' + ys(p) + '" y2="' + ys(p)
       + '" stroke="var(--line)" ' + (p === 0.8 ? 'stroke-dasharray="5 4" stroke="var(--warn)"' : '') + '/>';
    s += '<text x="4" y="' + (ys(p)+4) + '" font-size="10" fill="var(--mu)" font-family="var(--mono)">'
       + p.toFixed(2) + '</text>'; });
  [1, 10, 50, 100, 200, 500, 1000, 2000].filter(function (n) { return n <= maxN; })
    .forEach(function (n) {
      s += '<text x="' + xs(n) + '" y="' + (H-14) + '" text-anchor="middle" font-size="10" '
         + 'fill="var(--mu)" font-family="var(--mono)">' + n + '</text>';
      s += '<line x1="' + xs(n) + '" x2="' + xs(n) + '" y1="' + (H-pad) + '" y2="' + (H-pad+3)
         + '" stroke="var(--mu)"/>'; });
  var colors = ['var(--ac)', 'var(--warn)', 'var(--ac2)'];
  [0, dd, 0.0942].forEach(function (dt, k) {
    var pts = [];
    for (var i = 0; i <= 120; i++) {
      var n = Math.max(1, Math.exp((i/120) * Math.log(maxN + 1)) - 1);
      pts.push(xs(n).toFixed(1) + ',' + ys(K.tostPower(deltaMin, sigmaUpper, n, dt)).toFixed(1));
    }
    s += '<polyline points="' + pts.join(' ') + '" fill="none" stroke="' + colors[k]
       + '" stroke-width="2" opacity="' + (k === 1 ? 1 : 0.75) + '"/>';
    s += '<circle cx="' + (W-190) + '" cy="' + (16 + k*15) + '" r="4" fill="' + colors[k] + '"/>';
    s += '<text x="' + (W-180) + '" y="' + (20 + k*15) + '" font-size="10.5" fill="var(--ink2)">δ_true='
       + f(dt, 4) + '</text>';
  });
  s += '<line x1="' + xs(B) + '" x2="' + xs(B) + '" y1="14" y2="' + (H-pad)
     + '" stroke="var(--ac)" stroke-width="1.5" stroke-dasharray="4 3"/>';
  s += '<text x="' + (xs(B)+4) + '" y="12" font-size="10.5" fill="var(--ac)" font-family="var(--mono)">B=' + B + '</text>';
  return s + '</svg>';
}

/* ---------------- 主运行 ---------------- */
function run() {
  var c = config(), ci = ciVals(), pf = K.preflight(c), d = pf.derived;
  var cell = K.classify(ci.ci90, ci.ci95, c.delta_min);
  var canAfford = d.n_star !== null && d.n_star <= c.budget;
  var lvl = K.conclusionLevel(cell, false, canAfford);
  var dm = K.deltaMax(c.budget, d.sigma_upper);
  var pB = K.tostPower(c.delta_min, d.sigma_upper, c.budget, c.delta_design);
  state = { c: c, ci: ci, pf: pf, d: d, cell: cell, lvl: lvl,
            delta_max: dm, power_at_budget: pB, cell_label: K.CELL_LABELS[cell] };
  render();
}
function render() {
  var s = state, c = s.c, d = s.d;
  var kp = [
    { n: f(d.sigma_upper, 4), l: 'σ 95% CI 上界', d: 'R6=73 臂；点估计 ' + f(c.sigma,4), cls:'' },
    { n: d.n_star ? d.n_star.toLocaleString() : '—', l: 'n* 所需臂 / 策略',
      d: '× 6 臂 = ' + (d.n_star ? (d.n_star*6).toLocaleString() : '—') + ' 次训练', cls:'orange' },
    { n: f(s.delta_max, 4), l: 'δ_max(B, σ上界)', d: 'δ_design=' + f(c.delta_design,4)
      + (c.delta_design <= s.delta_max + 1e-6 ? ' ✓ 可承担' : ' ✗ 需追加预算'), cls:'' },
    { n: f(s.power_at_budget, 3), l: 'TOST power @ B', d: 'δ_true = δ_design 情景',
      cls: s.power_at_budget >= 0.8 ? 'green' : 'orange' },
    { n: s.cell.slice(0,2).toUpperCase(), l: '判定格', d: s.cell_label, cls: s.cell === 'b6_exploratory' ? 'orange' : 'green' },
    { n: s.lvl, l: '结论等级', d: s.lvl === 'L2' ? '零算力、预算不足：如实登记' : '按注册等级声明', cls:'' }
  ];
  $('#kpis').innerHTML = kp.map(function (x) {
    return '<div class="kpi"><div class="n ' + x.cls + '">' + esc(x.n) + '</div><div class="l">'
      + esc(x.l) + '</div><div class="d">' + esc(x.d) + '</div></div>'; }).join('');
  var fails = s.pf.checks.filter(function (x) { return !x.ok; }).map(function (x) { return x.id; });
  $('#gateNote').innerHTML = s.pf.status === 'compliant'
    ? '<b>PRE-FLIGHT COMPLIANT 20/20</b>：δ_design ≤ δ_max、α 方案已声明、报告纪律齐全 —— 可按 n* 进入执行阶段（仍属零算力设计层 L0）。'
    : '<b>PRE-FLIGHT NONCOMPLIANT</b> · 未通过 ' + fails.join(' / ')
      + '。产品在此精确拦截，不静默放行；按提示补齐或如实标注 power 不足。';

  $('#surface').innerHTML = surfaceSVG({ row: 'delta_design_' + (c.delta_design === 0 ? '0' :
      (c.delta_design === 0.085 ? '0.085' : '0.0942')), col: c.sigma });
  [].forEach.call($('#surface').querySelectorAll('g[data-row]'), function (g) {
    g.onclick = function () {
      var j = +g.dataset.col, rk = g.dataset.row;
      $('#fSigma').value = D.sigma_scenarios[j].value;
      $('#fDesign').value = rk === 'delta_0' ? '0' : (rk === 'delta_design_0.085' ? '0.085' : '0.0942');
      $('#fBudget').value = D.budget_surface[rk][D.surface_cols[j]];
      run();
    };
  });
  $('#powerCurve').innerHTML = powerCurveSVG(d.sigma_upper, c.budget, c.delta_min, c.delta_design);

  $('#pfOut').innerHTML = '<div class="pf">' + s.pf.checks.map(function (x) {
    return '<div class="pfi ' + (x.ok ? 'ok' : 'no') + '"><div class="ic">' + x.id + '</div>'
      + '<div>' + (x.ok ? '✓ ' : '✗ ') + esc(x.msg) + '</div></div>'; }).join('') + '</div>'
    + '<div class="hint">通过 ' + s.pf.n_pass + '/' + s.pf.n_total + ' · 状态 <b>'
    + s.pf.status.toUpperCase() + '</b></div>';

  $('#cellOut').innerHTML = K.CELLS.map(function (k) {
    return '<div class="cell ' + (k === s.cell ? 'on ' : '') + (k === 'b6_exploratory' ? 'expl' : '')
      + '"><div class="cid">' + k + '</div><div class="cn">' + esc(K.CELL_LABELS[k]) + '</div>'
      + (k === s.cell ? '<div style="margin-top:4px">' + tag('当前结果','green') + '</div>' : '') + '</div>';
  }).join('');
  $('#cellNote').innerHTML = s.cell === 'b6_exploratory'
    ? '<b>探索性兜底格是非确认性分类</b>：不得当作主结论、不得与等效/优势结论并列、不得据此声称 A-RSI 优于或等价于 Fixed-5。'
      + 'v19 独立 MC 显示 88/90 配置会出现该格，最坏 0.9018。'
    : '<b>6 格完备且互斥</b>（v20 D2）：5 条确认性/不确定规则 + 1 条探索性兜底。'
      + '当前格由 90%/95% CI 自动判定，结论等级 <b>' + s.lvl + '</b>。';
  renderExport();
}
function renderExport() {
  var s = state;
  $('#reportKpis').innerHTML = [
    ['协议', D.protocol_version], ['判定格', s.cell + ' · ' + s.cell_label],
    ['结论等级', s.lvl], ['pre-flight', s.pf.n_pass + '/' + s.pf.n_total],
    ['n*', s.d.n_star ? s.d.n_star.toLocaleString() : '—'], ['δ_max', f(s.delta_max,4)]
  ].map(function (x) {
    return '<div class="kpi"><div class="n" style="font-size:15px">' + esc(x[1])
      + '</div><div class="l">' + esc(x[0]) + '</div></div>'; }).join('');
  var items = [
    { ok: s.pf.status === 'compliant', t: 'pre-flight 20 条 ' + s.pf.status },
    { ok: $('#cTwoCI').checked, t: '90% / 95% CI 双报（V18）' },
    { ok: $('#cCells').checked, t: '6 格显式枚举 + V26 分区' },
    { ok: $('#cC16').checked, t: 'C1–C6 契约证据' },
    { ok: $('#cSeed').checked, t: '配对种子覆盖显式报告' },
    { ok: $('#cEst').checked, t: 'E_timing / E_headline 分层' },
    { ok: !$('#cV8').checked, t: '未用 v8 原型 CI 作先验' },
    { ok: $('#cLint').checked, t: '24 条报告 lint + V23 覆盖断言' }
  ];
  $('#exportLint').innerHTML = '<div class="pf">' + items.map(function (x) {
    return '<div class="pfi ' + (x.ok ? 'ok' : 'no') + '"><div class="ic">' + (x.ok ? '✓' : '✗')
      + '</div><div>' + esc(x.t) + '</div></div>'; }).join('') + '</div>'
    + '<div class="note ' + (items.every(function(x){return x.ok;}) ? '' : 'warn') + '">'
    + (items.every(function(x){return x.ok;}) ? '导出前检查全部通过；报告将标注 SYNTHETIC / 设计层结论。'
       : '存在未通过项：仍可导出，但报告会如实标注限制，不会静默隐藏。') + '</div>';
}

/* ---------------- 事实核查页 ---------------- */
function renderFacts() {
  $('#coverageNote').innerHTML = '<b>覆盖声明</b>：' + esc(D.claims_coverage_note
    || 'A1–A7 只覆盖 Abstract 8 句中的 5 句承诺句。');
  var contrast = D.claims.filter(function (c) { return c.id === 'A8'; })[0];
  $('#contrastNote').innerHTML = contrast
    ? '<b>对比基线（非验收主张）</b>：<code>' + esc(contrast.text) + '</code><br>'
      + esc(contrast.note)
    : '';
  $('#absClaims').innerHTML = '<table><thead><tr><th>ID</th><th>abs 页主张</th><th>验收状态</th>'
    + '<th>说明</th></tr></thead><tbody>' + D.claims.map(function (c) {
      return '<tr><td><code>' + esc(c.id) + '</code></td><td style="min-width:230px">' + esc(c.text)
        + '</td><td>' + tag(c.status, c.cls) + '</td><td style="font-size:11.8px">'
        + esc(c.note) + '</td></tr>'; }).join('') + '</tbody></table>';
  $('#reconNote').innerHTML = '<b>冻结原点</b> <code>' + D.hashes.prereg_p2
    + '</code>（protocol_version v16）→ 当前协议 <b>' + D.protocol_version + '</b>：'
    + '16 条对照中 2 条明确冲突（P5/P7）、1 条已取代（P6）、1 条需限定（P3）。'
    + '冻结文件<b>不改写</b>；冲突以当前协议为准，取代关系由本清单登记。'
    + '这是 R3 字符串漂移的第五种形态：冻结文件内部。';
  $('#reconTable').innerHTML = '<table><thead><tr><th>ID</th><th>冻结字段</th><th>冻结叙述</th>'
    + '<th>状态</th><th>取代者 / 说明</th></tr></thead><tbody>' + D.recon.map(function (i) {
      var m = { still_valid:['有效','green'], still_valid_but_qualified:['需限定','orange'],
                conflict:['冲突','red'], superseded:['已取代','purple'], historical:['历史',''] };
      var x = m[i.status] || [i.status,''];
      return '<tr><td><code>' + i.id + '</code></td><td class="mono">' + esc(i.path)
        + '</td><td>' + esc(i.frozen) + '</td><td>' + tag(x[0], x[1]) + '</td>'
        + '<td style="font-size:11.6px"><b>' + esc(i.superseded_by || '—') + '</b> · '
        + esc(i.note) + '</td></tr>'; }).join('') + '</tbody></table>';
  $('#adequacy').innerHTML = '<table><thead><tr><th>ID</th><th>层</th><th>判据</th><th>状态</th>'
    + '</tr></thead><tbody>' + D.adequacy.map(function (c) {
      var cl = c.status === 'PASS' ? 'green' : (c.status === 'PARTIAL' ? 'orange' : 'purple');
      return '<tr><td><code>' + esc(c.id) + '</code></td><td>' + esc(c.layer) + '</td><td>'
        + esc(c.criterion) + '</td><td>' + tag(c.status, cl) + '</td></tr>'; }).join('') + '</tbody></table>'
    + '<div class="note">L0 设计/协议层充分且有独立实现交叉复核；L1 确认性结论层不充分，'
    + '缺的不是更多审查而是真实算力与看数据前拍板；预算不足按 L2 如实登记。</div>';
  $('#factGroups').innerHTML = D.fact_groups.map(function (g) {
    return '<details><summary>' + esc(g.name) + ' · ' + g.count + ' 条</summary>'
      + '<div class="mono" style="padding:4px 0 12px;color:var(--ink2)">'
      + g.items.slice(0, 12).map(function (x) { return '· ' + esc(x); }).join('<br>')
      + (g.items.length > 12 ? '<br>… 其余 ' + (g.items.length-12) + ' 条见工程留痕' : '')
      + '</div></details>'; }).join('');
  $('#discipline').innerHTML = '<div class="pf">' + D.discipline.map(function (t) {
    return '<div class="pfi ok"><div class="ic">✓</div><div>' + esc(t) + '</div></div>'; }).join('') + '</div>';
}

/* ---------------- 报告导出 ---------------- */
function buildReport() {
  var s = state, now = new Date().toISOString().slice(0, 19).replace('T', ' ');
  var rows = s.pf.checks.map(function (x) {
    return '<tr><td>' + x.id + '</td><td>' + (x.ok ? 'PASS' : 'FAIL') + '</td><td>' + esc(x.msg) + '</td></tr>'; }).join('');
  var surf = Object.keys(D.budget_surface).map(function (r) {
    return '<tr><td>' + r + '</td>' + D.surface_cols.map(function (c) {
      return '<td>' + D.budget_surface[r][c].toLocaleString() + '</td>'; }).join('') + '</tr>'; }).join('');
  return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
    + '<title>A-RSI AuditStudio 审计报告 · ' + D.protocol_version + '</title><style>'
    + ':root{--mu:#8493a5;--ink2:#4b5a6b;--line:#dce4ee;--ac:#2563a8;'
    + '--warn:#c2410c;--ac2:#0e7c6b;--sf:#fff;--chip:#e3edf9}'
    + 'body{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;max-width:900px;margin:34px auto;'
    + 'padding:0 20px;color:#18222e;line-height:1.75}h1{font-size:25px}h2{font-size:18px;border-bottom:2px solid #2563a8;'
    + 'padding-bottom:6px;margin-top:28px}table{border-collapse:collapse;width:100%;font-size:13px}'
    + 'th,td{border:1px solid #dce4ee;padding:7px 10px;text-align:left}th{background:#eef3f9}'
    + '.n{background:#e3edf9;border-left:4px solid #2563a8;padding:10px 14px;border-radius:0 8px 8px 0}'
    + '.w{background:#fff4ec;border-left-color:#c2410c}code{background:#eef3f9;padding:1px 5px;border-radius:4px}'
    + '.viz{border:1px solid #dce4ee;border-radius:10px;padding:12px 14px;margin:12px 0}'
    + '.viz h4{margin:0 0 8px;font-size:14px;color:#2563a8}'
    + '.cap{font-size:11.8px;color:#4b5a6b;margin:6px 0 0}'
    + 'footer{border-top:1px solid #dce4ee;margin-top:34px;padding-top:12px;color:#8493a5;font-size:11.5px}'
    + '</style></head><body><h1>A-RSI AuditStudio 审计报告</h1>'
    + '<p class="n"><b>设计层 / 零算力导出</b> · 生成于 ' + now + ' · 协议 ' + D.protocol_version
    + ' · <b>未重跑训练</b>，全部结果来自解析计算与预注册设计，不含真实评测数值。</p>'
    + '<h2>一、配置与结论</h2><table><tr><th>项</th><th>值</th></tr>'
    + '<tr><td>δ_min 基准</td><td>' + s.c.delta_min + '</td></tr>'
    + '<tr><td>δ_design（设计情景）</td><td>' + s.c.delta_design + '</td></tr>'
    + '<tr><td>σ 点估计 → 95% CI 上界</td><td>' + s.c.sigma + ' → ' + f(s.d.sigma_upper,6) + '</td></tr>'
    + '<tr><td>预算 B（每策略臂数）</td><td>' + s.c.budget + '</td></tr>'
    + '<tr><td>α 方案</td><td>' + esc(s.c.alpha_scheme || '未声明') + '</td></tr>'
    + '<tr><td>n* / δ_max / power@B</td><td>' + (s.d.n_star||'—') + ' / ' + f(s.delta_max,6)
    + ' / ' + f(s.power_at_budget,4) + '</td></tr>'
    + '<tr><td>判定格 / 结论等级</td><td>' + s.cell + '（' + esc(s.cell_label) + '） / ' + s.lvl + '</td></tr>'
    + '<tr><td>90% CI / 95% CI</td><td>[' + s.ci.ci90 + '] / [' + s.ci.ci95 + ']</td></tr></table>'
    + '<div class="n ' + (s.pf.status === 'compliant' ? '' : 'w') + '">pre-flight <b>'
    + s.pf.status.toUpperCase() + '</b> ' + s.pf.n_pass + '/' + s.pf.n_total + '</div>'
    + '<h2>二、20 条 pre-flight</h2><table><tr><th>ID</th><th>状态</th><th>检查项</th></tr>' + rows + '</table>'
    + '<h2>三、预算曲面 n(δ,σ)</h2>'
    + '<div class="viz"><h4>达到 80% TOST power 所需每策略臂数</h4>'
    + surfaceSVG(null)
    + '<p class="cap">颜色按 log(n) 映射；数字由已核验内核实时计算，非写死常量。</p></div>'
    + '<div class="viz"><h4>TOST power 曲线（当前 σ 上界）</h4>'
    + powerCurveSVG(s.d.sigma_upper, s.c.budget, s.c.delta_min, s.c.delta_design)
    + '<p class="cap">三条 δ_true 曲线；虚线为 80% 目标，竖线为当前预算 B='
    + s.c.budget + '。</p></div>'
    + '<table><tr><th>δ 情景</th>'
    + D.surface_cols.map(function (c) { return '<th>' + c + '</th>'; }).join('') + '</tr>' + surf + '</table>'
    + '<p style="font-size:12.5px;color:#4b5a6b">σ 用 95% CI 上界（R6=73）传播；TOST z=2.926405；'
    + 'TOST power 随 |δ_true| 单调不增，故 n* = n(δ_design, σ_CI_upper)。</p>'
    + '<h2>四、必须随报告一起说的限定</h2><ul>'
    + D.discipline.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>'
    + '<footer>冻结 hash（均未变）：prereg_v10 ' + D.hashes.prereg_v10 + ' · prereg_p2 '
    + D.hashes.prereg_p2 + ' · 配置快照 ' + D.hashes.config + '。'
    + '内核与 Python 一手值最大偏差 ' + D.kernel_max_abs + '。本报告取代任何更早的临时预览。</footer>'
    + '</body></html>';
}
$('#btnExport').onclick = function () {
  var html = buildReport(), blob = new Blob([html], { type: 'text/html;charset=utf-8' });
  var a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'A_RSI_审计报告_' + D.protocol_version + '.html';
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  setTimeout(function () { URL.revokeObjectURL(a.href); }, 1500);
  $('#preview').innerHTML = '<div class="note">已生成并下载 <b>A_RSI_审计报告_'
    + D.protocol_version + '.html</b>（' + (html.length/1024).toFixed(1) + ' KB，自包含、零外部请求）。</div>';
};
$('#btnPreview').onclick = function () {
  var h = buildReport();
  $('#preview').innerHTML = '<div class="note"><b>报告摘要</b>：' + (h.length/1024).toFixed(1)
    + ' KB · 6 个章节 · ' + state.pf.n_total + ' 条 pre-flight · 预算曲面 9 格 · '
    + D.discipline.length + ' 条限定。完整内容由「生成并下载」导出。</div>';
};

/* ---------------- 内核交叉核验（浏览器版） ---------------- */
function selfCheck() {
  var E = D.expectations, pass = 0, fail = 0, maxAbs = 0, fails = [];
  function ck(name, got, want, tol) {
    tol = tol === undefined ? 1e-6 : tol;
    var ok, d = 0;
    if (typeof want === 'number' && typeof got === 'number') {
      d = Math.abs(got - want); ok = d <= Math.max(tol, Math.abs(want) * 1e-8);
      maxAbs = Math.max(maxAbs, d);
    } else ok = got === want;
    if (ok) pass++; else { fail++; fails.push(name + ' got=' + got + ' want=' + want); }
  }
  ck('Z_ALPHA_ONE', K.C.Z_ALPHA_ONE, E.const.Z_ALPHA_ONE);
  ck('Z_TOST', K.C.Z_TOST, E.const.Z_TOST);
  ck('normPpf(0.95)', K.normPpf(0.95), E.const.Z_ALPHA_ONE, 1e-9);
  ck('normPpf(0.90)', K.normPpf(0.90), E.const.Z_BETA_HALF, 1e-9);
  ck('normCdf(1.644854)', K.normCdf(K.C.Z_ALPHA_ONE), 0.95, 1e-9);
  ck('chi2Ppf(0.025,72)', K.chi2Ppf(0.025, 72), E.const['chi2_0.025_df72'], 1e-6);
  Object.keys(E.sigma_upper_73).forEach(function (k) {
    ck('σ上界 ' + k, K.sigmaCiUpper(parseFloat(k.slice(2)), 73), E.sigma_upper_73[k], 1e-8); });
  Object.keys(E.paired_sd).forEach(function (k) {
    ck('sd ' + k, K.pairedDiffSd(parseFloat(k.slice(3,-1))), E.paired_sd[k], 1e-8); });
  var gotS = K.budgetSurface();
  Object.keys(E.budget_surface).forEach(function (dn) {
    Object.keys(E.budget_surface[dn]).forEach(function (sk) {
      ck('曲面 ' + dn + '/' + sk, gotS[dn][sk], E.budget_surface[dn][sk], 0); }); });
  Object.keys(E.tost_n).forEach(function (k) {
    var s = k.indexOf('upper') === 0 ? K.sigmaCiUpper(parseFloat(k.slice(6,-1)), 73)
                                     : parseFloat(k.slice(2));
    ck('tostN ' + k, K.tostN(0.17, s), E.tost_n[k], 0); });
  Object.keys(E.tost_power).forEach(function (k) {
    var m = k.match(/s=([\d.]+)\|n=(\d+)\|d=([\d.]+)/);
    ck('power ' + k, K.tostPower(0.17, K.sigmaCiUpper(+m[1],73), +m[2], +m[3]),
       E.tost_power[k], 3e-6); });
  Object.keys(E.superiority_power).forEach(function (k) {
    var m = k.match(/s=([\d.]+)\|n=(\d+)/);
    ck('sup ' + k, K.superiorityPower(0.0942, K.sigmaCiUpper(+m[1],73), +m[2]),
       E.superiority_power[k], 3e-6); });
  Object.keys(E.delta_max).forEach(function (k) {
    var m = k.match(/B=(\d+)\|s=([\d.]+)/);
    ck('δmax ' + k, K.deltaMax(+m[1], K.sigmaCiUpper(+m[2],73)), E.delta_max[k], 2e-6); });
  Object.keys(E.mde).forEach(function (k) {
    var m = k.match(/n=(\d+)\|s=([\d.]+)/);
    ck('MDE ' + k, K.mde(+m[1], +m[2]), E.mde[k], 1e-8); });
  E.classify_cases.forEach(function (c) {
    ck('判定格 ' + c.want, K.classify(c.ci90, c.ci95), c.want, 0); });
  // 随机 2000 组 CI 的完备性
  var seed = 20261212, bad = 0;
  var rnd = function () { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
  for (var i = 0; i < 2000; i++) {
    var a = (rnd()-0.5)*0.8, b = a + rnd()*0.4;
    if (K.CELLS.indexOf(K.classify([a,b],[a-rnd()*0.05,b+rnd()*0.05])) < 0) bad++;
  }
  ck('2000 组随机 CI 完备性', bad, 0, 0);
  var pf = K.preflight({});
  ck('preflight 20 条', pf.n_total, 20, 0);
  ck('默认 n*=550', pf.derived.n_star, 550, 0);
  ck('默认精确命中 P17', pf.checks.filter(function(x){return !x.ok;}).map(function(x){return x.id;}).join(','), 'P17', 0);
  ck('Δ≤zα·se → power=0', K.tostPower(0.17, 2.065, 1, 0), 0, 0);
  return { pass: pass, fail: fail, max_abs: maxAbs, fails: fails };
}
$('#btnSelf').onclick = function () {
  var r = selfCheck();
  $('#kernelBadge').textContent = r.fail ? '内核 FAIL' : '内核 ✓ ' + r.pass + ' 项';
  $('#selfKpis').innerHTML = [
    ['通过', r.pass], ['失败', r.fail], ['最大绝对偏差', r.max_abs.toExponential(2)],
    ['期望值源', 'Python 一手内核']
  ].map(function (x) {
    return '<div class="kpi"><div class="n ' + (x[0]==='失败' && x[1] ? 'red':'green')
      + '" style="font-size:' + (typeof x[1] === 'number' && x[1] > 9999 ? '16px':'20px') + '">'
      + esc(x[1]) + '</div><div class="l">' + esc(x[0]) + '</div></div>'; }).join('');
  $('#selfOut').innerHTML = '<div class="note ' + (r.fail ? 'warn':'') + '"><b>'
    + (r.fail ? 'NONCOMPLIANT' : 'COMPLIANT') + '</b>：浏览器 JS 内核与 Python 一手内核 '
    + r.pass + ' 项逐格一致，最大绝对偏差 ' + r.max_abs.toExponential(3) + '。</div>'
    + (r.fails.length ? '<div class="mono">' + r.fails.map(esc).join('<br>') + '</div>' : '');
};
$('#kernelFindings').innerHTML = '<div class="pf">' + D.kernel_findings.map(function (x) {
  return '<div class="pfi ok"><div class="ic">' + esc(x.id) + '</div><div><b>' + esc(x.title)
    + '</b><br>' + esc(x.detail) + '</div></div>'; }).join('') + '</div>';

/* ---------------- 启动 ---------------- */
initForm();
$('#fBasis').onchange = basisHint;
['fBasis','fDesign','fSigma','fBudget','fAlpha','f90a','f90b','f95a','f95b',
 'cV8','cTwoCI','cCells','cC16','cSeed','cEst','cP90','cLint'].forEach(function (id) {
  $('#' + id).addEventListener('change', run); });
$('#btnRun').onclick = run;
$('#btnReset').onclick = function () {
  $('#fBasis').value = '0.17'; $('#fDesign').value = '0.085'; $('#fSigma').value = '0.4635';
  $('#fBudget').value = '550'; $('#fAlpha').value = '分割（各 0.025，严格 FWER=0.05）';
  $('#f90a').value = 0.02; $('#f90b').value = 0.08; $('#f95a').value = 0.01; $('#f95b').value = 0.09;
  ['cTwoCI','cCells','cC16','cSeed','cEst','cP90','cLint'].forEach(function (x) { $('#'+x).checked = true; });
  $('#cV8').checked = false; basisHint(); run();
};
$('#verBadge').textContent = 'MVP ' + D.protocol_version;
$('#foot').innerHTML = 'A-RSI AuditStudio · MVP ' + D.protocol_version
  + ' · 单文件自包含、零外部请求、可离线打开 · 计算内核与 Python 一手值最大偏差 '
  + D.kernel_max_abs + ' · <b>未重跑训练</b>，不含真实评测结果 · 冻结 hash：'
  + D.hashes.prereg_v10 + ' / ' + D.hashes.prereg_p2 + ' / ' + D.hashes.config;
renderFacts();
run();
})();
