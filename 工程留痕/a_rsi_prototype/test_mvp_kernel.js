/* A-RSI AuditStudio · 产品计算内核独立交叉核验（node）
 *
 *   node test_mvp_kernel.js
 *
 * 期望值全部来自 results/v26/expected_kernel.json（Python 一手内核实算）。
 * 本脚本不 import 任何 Python 模块，也不读 HTML —— 只测 mvp_kernel.js。
 * 目的：拦住「文档 → 产品」口径迁移（R3 家族第六形态）。
 */
'use strict';
const K = require('./mvp_kernel.js');
const E = require('./results/v26/expected_kernel.json');

let pass = 0, fail = 0, maxRel = 0, maxAbs = 0;
function ck(name, got, want, tol) {
  tol = tol === undefined ? 1e-6 : tol;
  let ok, d;
  if (typeof want === 'number' && typeof got === 'number') {
    d = Math.abs(got - want);
    ok = d <= Math.max(tol, Math.abs(want) * 1e-8);
    maxAbs = Math.max(maxAbs, d);
    if (Math.abs(want) > 1e-12) maxRel = Math.max(maxRel, d / Math.abs(want));
  } else ok = got === want;
  if (ok) pass++; else {
    fail++;
    console.log(`  FAIL ${name}: got ${got} want ${want} (Δ=${d})`);
  }
}
function near(name, got, want, tol) { ck(name, got, want, tol || 2e-6); }

console.log('=== 常数与分位数 ===');
near('Z_ALPHA_ONE', K.C.Z_ALPHA_ONE, E.const.Z_ALPHA_ONE);
near('Z_TOST', K.C.Z_TOST, E.const.Z_TOST);
near('Z_95', K.C.Z_95, E.const.Z_95);
near('Z_BETA_HALF', K.C.Z_BETA_HALF, E.const.Z_BETA_HALF);
near('SIGMA_EVAL', K.C.SIGMA_EVAL, E.const.SIGMA_EVAL);
near('normPpf(0.95)', K.normPpf(0.95), E.const.Z_ALPHA_ONE, 1e-9);
near('normPpf(0.90)', K.normPpf(0.90), E.const.Z_BETA_HALF, 1e-9);
near('normPpf(0.975)', K.normPpf(0.975), E.const.Z_95, 1e-9);
near('normCdf(1.644854)', K.normCdf(K.C.Z_ALPHA_ONE), 0.95, 1e-7);
near('normCdf(0)', K.normCdf(0), 0.5, 1e-9);
near('chi2Ppf(0.025,72)', K.chi2Ppf(0.025, 72), E.const['chi2_0.025_df72'], 1e-6);
near('ci_upper_factor_73', K.sigmaCiUpper(1, 73), E.const.ci_upper_factor_73, 1e-8);

console.log('=== σ CI 上界与配对差 sd ===');
for (const [k, v] of Object.entries(E.sigma_upper_73)) {
  const s = parseFloat(k.slice(2));
  near(`sigmaCiUpper(${s},73)`, K.sigmaCiUpper(s, 73), v, 1e-8);
}
for (const [k, v] of Object.entries(E.paired_sd)) {
  const s = parseFloat(k.slice(3, -1));
  near(`pairedDiffSd(${s})`, K.pairedDiffSd(s), v, 1e-8);
}

console.log('=== 预算曲面 9 格（核心卖点） ===');
{
  const got = K.budgetSurface();
  for (const [dn, row] of Object.entries(E.budget_surface))
    for (const [sk, want] of Object.entries(row))
      ck(`surface[${dn}][${sk}]`, got[dn][sk], want, 0);
}

console.log('=== TOST n（点估计 / 上界） ===');
for (const [k, v] of Object.entries(E.tost_n)) {
  const s = k.startsWith('upper') ? K.sigmaCiUpper(parseFloat(k.slice(6, -1)), 73)
                                  : parseFloat(k.slice(2));
  ck(`tostN[${k}]`, K.tostN(0.17, s), v, 0);
}

console.log('=== TOST power 网格 (72 格) ===');
for (const [k, want] of Object.entries(E.tost_power)) {
  const m = k.match(/s=([\d.]+)\|n=(\d+)\|d=([\d.]+)/);
  const u = K.sigmaCiUpper(parseFloat(m[1]), 73);
  near(`power ${k}`, K.tostPower(0.17, u, +m[2], parseFloat(m[3])), want, 3e-6);
}
console.log('=== superiority power (18 格) ===');
for (const [k, want] of Object.entries(E.superiority_power)) {
  const m = k.match(/s=([\d.]+)\|n=(\d+)\|d=([\d.]+)/);
  const u = K.sigmaCiUpper(parseFloat(m[1]), 73);
  near(`sup ${k}`, K.superiorityPower(0.0942, u, +m[2]), want, 3e-6);
}

console.log('=== δ_max 反推 (18 格) ===');
for (const [k, want] of Object.entries(E.delta_max)) {
  const m = k.match(/B=(\d+)\|s=([\d.]+)/);
  const u = K.sigmaCiUpper(parseFloat(m[2]), 73);
  near(`deltaMax ${k}`, K.deltaMax(+m[1], u), want, 2e-6);
}
console.log('=== MDE (6 格) ===');
for (const [k, want] of Object.entries(E.mde)) {
  const m = k.match(/n=(\d+)\|s=([\d.]+)/);
  near(`mde ${k}`, K.mde(+m[1], parseFloat(m[2])), want, 1e-8);
}

console.log('=== 6 格判定分区（完备且互斥） ===');
for (const c of E.classify_cases)
  ck(`classify ${c.want}`, K.classify(c.ci90, c.ci95), c.want, 0);
// 穷举 CI 组合验证 sum(masks)=1：随机 2000 组
{
  let bad = 0;
  let seed = 20261212;
  const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff;
                      return seed / 0x7fffffff; };
  for (let i = 0; i < 2000; i++) {
    const a = (rnd() - 0.5) * 0.8, b = a + rnd() * 0.4;
    const c = a - rnd() * 0.05, d = b + rnd() * 0.05;
    const cell = K.classify([a, b], [c, d]);
    if (K.CELLS.indexOf(cell) < 0) bad++;
  }
  ck('2000 组随机 CI 均落在 6 格内（完备性）', bad, 0, 0);
  ck('CELLS 恰好 6 格', K.CELLS.length, 6, 0);
}

console.log('=== pre-flight 20 条 ===');
{
  const r = K.preflight({});
  ck('默认配置 20 条', r.n_total, 20, 0);
  // 默认 B=550 ≥ 207：P17 精确提醒「两拒绝域重叠须声明 α 方案」
  ck('默认配置精确命中 P17', r.checks.filter(x => !x.ok).map(x => x.id).join(','), 'P17', 0);
  ck('声明 α 方案后默认配置 compliant',
     K.preflight({ alpha_scheme: '分割（各 0.025）' }).status, 'compliant', 0);
  ck('默认 n_star = 550', r.derived.n_star, 550, 0);
  near('默认 σ 上界', r.derived.sigma_upper, E.sigma_upper_73['s=0.4635'], 1e-8);
  const low = K.preflight({ budget: 200 });
  ck('预算 200 臂时 P18 精确拦截（δ_max=0.0192 < 0.085）',
     low.checks.filter(x => !x.ok).map(x => x.id).join(','), 'P18', 0);
  ck('预算 200 臂判 noncompliant', low.status, 'noncompliant', 0);
  const bad = K.preflight({ uses_v8_as_prior: true, delta_design: 0.19 });
  ck('坏配置 noncompliant', bad.status, 'noncompliant', 0);
  ck('坏配置精确命中 P3/P5/P18',
     bad.checks.filter(x => !x.ok).map(x => x.id).sort().join(','),
     'P17,P18,P3,P5', 0);
}

console.log('=== 边界与作废值 ===');
ck('Δ ≤ zα·se 时 power=0（v20 D6）',
   K.tostPower(0.17, 2.065, 1, 0), 0, 0);
ck('n≥207 触发 P17 需 α 声明',
   K.preflight({ budget: 400, sigma_upper_p90_margin: true })
     .checks.find(x => x.id === 'P17').ok, false, 0);
ck('结论等级：设计层预算可承担 → L0（v26 K5）',
   K.conclusionLevel('b4_small_significant', false, true), 'L0', 0);
ck('结论等级：预算不足 → L2',
   K.conclusionLevel('b4_small_significant', false, false), 'L2', 0);
ck('结论等级：真实栈 → L1',
   K.conclusionLevel('b1_equivalence', true, true), 'L1', 0);
ck('结论等级：探索性格恒为 L0',
   K.conclusionLevel('b6_exploratory', true, true), 'L0', 0);
ck('137/136 区分 β/2 与 β（v15 勘误）',
   K.tostN(0.17, 0.4635) > Math.ceil(
     K.C.Z_TOST_WRONG ** 2 * K.pairedDiffSd(0.4635) ** 2 / 0.17 ** 2), true, 0);

console.log(`\nRESULT pass=${pass} fail=${fail} max_abs=${maxAbs.toExponential(3)} `
            + `max_rel=${maxRel.toExponential(3)}`);
process.exit(fail ? 1 : 0);
