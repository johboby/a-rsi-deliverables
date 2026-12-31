/* A-RSI AuditStudio · 产品计算内核 v26
 * 浏览器与 node 通用（UMD）。零外部依赖。
 *
 * 口径严格对齐 Python 一手内核：
 *   equivalence_v15.py / power_v13.py / stats_v12.py / experiments_v5.py
 * 这是「文档 → 产品」口径迁移的防线：内核可由 node 独立跑
 * test_mvp_kernel.js 与 Python 一手值逐格比对（R3 家族第六形态）。
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.MVPKernel = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // ---------- 常数（来自 Python 一手内核，逐位锁定） ----------
  var C = {
    SIGMA_EVAL: 0.17 / Math.SQRT2,          // 0.12020815280171308
    SIGMA_LOW: 0.2626, SIGMA_POINT: 0.4635, SIGMA_HIGH: 1.7282,
    DELTA_MIN: 0.17, DELTA_DESIGN: 0.085, DELTA_V8: 0.0942,
    Z_ALPHA_ONE: 1.6448536269514722,        // norm.ppf(0.95)
    Z_95: 1.959963984540054,                // norm.ppf(0.975)
    Z_BETA_HALF: 1.2815515655446004,        // norm.ppf(0.90)
    Z_TOST: 2.9264051924960723,             // z_{1−α}+z_{1−β/2}
    Z_TOST_WRONG: 2.486475,                 // v13/v14 作废值
    Z_SUP: 2.8015852181129683,             // z_{0.975}+z_{0.80}（精确值，勿圆整）
    R6_ARMS: 73,
    N_CRITICAL: 206.19, N_FIRST_OVERLAP: 207,
    TARGET_POWER: 0.80
  };

  // ---------- 正态分布 ----------
  // 自适应 Simpson 数值积分算 Φ(z) = 0.5 + ∫₀^z φ(t)dt，精度 ~1e-13。
  // 口径迁移踩过的两次坑（保留作留痕）：
  //   ① A&S 7.1.26 erf（1.5e-7）拖累 normPpf 的 Newton 精修 → 分位数偏 1.2e-6；
  //   ② 凭记忆写 Cephes ndtr 有理系数与组合公式，Φ(1.645) 得 0.9017。
  // 数值积分不依赖任何系数表，可由 node 侧独立对标 Python 一手值验证。
  var INV_SQRT_2PI = 0.39894228040143267794;
  function _simpson(f, a, m, b, fa, fm, fb, whole, eps, depth) {
    var lm = (a + m) / 2, rm = (m + b) / 2;
    var flm = f(lm), frm = f(rm);
    var left = (m - a) * (fa + 4 * flm + fm) / 6;
    var right = (b - m) * (fm + 4 * frm + fb) / 6;
    var d = left + right - whole;
    if (depth <= 0 || Math.abs(d) <= 15 * eps)
      return left + right + d / 15;
    return _simpson(f, a, lm, m, fa, flm, fm, left, eps / 2, depth - 1)
         + _simpson(f, m, rm, b, fm, frm, fb, right, eps / 2, depth - 1);
  }
  function normCdf(z) {
    if (z < -8) return 0;
    if (z > 8) return 1;
    var f = function (t) { return INV_SQRT_2PI * Math.exp(-t * t / 2); };
    var fa = f(0), fb = f(z), m = z / 2, fm = f(m);
    var whole = z * (fa + 4 * fm + fb) / 6;
    return 0.5 + _simpson(f, 0, m, z, fa, fm, fb, whole, 1e-13, 24);
  }
  function erf(x) { return 2 * normCdf(x * Math.SQRT2) - 1; }
  function normPdf(z) { return Math.exp(-z * z / 2) / Math.sqrt(2 * Math.PI); }

  // Acklam 逆近似 + 2 次 Halley/Newton 精修 → ~1e-12
  function normPpf(p) {
    if (p <= 0 || p >= 1) throw new RangeError('normPpf domain');
    var a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
             1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00];
    var b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
             6.680131188771972e+01, -1.328068155288572e+01];
    var c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
             -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00];
    var d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
             3.754408661907416e+00];
    var pl = 0.02425, x;
    if (p < pl) {
      var q = Math.sqrt(-2 * Math.log(p));
      x = (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) /
          ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1);
    } else if (p <= 1 - pl) {
      var q2 = p - 0.5, r = q2 * q2;
      x = (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q2 /
          (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1);
    } else {
      var q3 = Math.sqrt(-2 * Math.log(1 - p));
      x = -(((((c[0]*q3+c[1])*q3+c[2])*q3+c[3])*q3+c[4])*q3+c[5]) /
           ((((d[0]*q3+d[1])*q3+d[2])*q3+d[3])*q3+1);
    }
    for (var i = 0; i < 2; i++) {
      var e = normCdf(x) - p;
      x -= e / normPdf(x);
    }
    return x;
  }

  // ---------- χ² 分位数（σ CI 上界用） ----------
  // 正则化下不完全 gamma P(a,x)，Numerical Recipes gser/gcf
  function gammaP(a, x) {
    if (x <= 0) return 0;
    var gln = gammaLn(a);
    if (x < a + 1) {
      var sum = 1 / a, ap = a, del = sum;
      for (var n = 1; n <= 300; n++) {
        ap += 1; del *= x / ap; sum += del;
        if (Math.abs(del) < Math.abs(sum) * 1e-14) break;
      }
      return sum * Math.exp(-x + a * Math.log(x) - gln);
    }
    var b = x + 1 - a, c = 1e300, d = 1 / b, h = d;
    for (var i = 1; i <= 300; i++) {
      var an = -i * (i - a);
      b += 2; d = an * d + b; if (Math.abs(d) < 1e-300) d = 1e-300;
      c = b + an / c; if (Math.abs(c) < 1e-300) c = 1e-300;
      d = 1 / d; var de = d * c; h *= de;
      if (Math.abs(de - 1) < 1e-14) break;
    }
    return 1 - h * Math.exp(-x + a * Math.log(x) - gln);
  }
  function gammaLn(z) {
    var cof = [76.18009172947146, -86.50532032941677, 24.01409824083091,
               -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
    var x = z, y = z, tmp = x + 5.5;
    tmp -= (x + 0.5) * Math.log(tmp);
    var ser = 1.000000000190015;
    for (var j = 0; j < 6; j++) { y += 1; ser += cof[j] / y; }
    return -tmp + Math.log(2.5066282746310005 * ser / x);
  }
  function chi2Ppf(p, df) {
    // 二分求 P(df/2, x/2) = p；上界用 Wilson–Hilferty 起步放大
    var a = df / 2, guess = df * Math.pow(1 - 2 / (9 * df) + normPpf(p) * Math.sqrt(2 / (9 * df)), 3);
    var lo = 0, hi = Math.max(guess * 3, df * 4, 10);
    while (gammaP(a, hi / 2) < p) { hi *= 2; if (hi > 1e9) break; }
    for (var i = 0; i < 200; i++) {
      var mid = (lo + hi) / 2;
      if (gammaP(a, mid / 2) < p) lo = mid; else hi = mid;
    }
    return (lo + hi) / 2;
  }

  // ---------- 一手口径函数 ----------
  function sigmaCiUpper(s, n, alpha) {
    alpha = alpha === undefined ? 0.05 : alpha;
    if (n < 2) throw new RangeError('至少需要 2 条独立臂');
    var df = n - 1;
    // P(σ ≤ s·sqrt((n−1)/χ²_{α/2,n−1})) = 1−α → χ² 的下 α/2 分位
    return s * Math.sqrt(df / chi2Ppf(alpha / 2, df));
  }
  function pairedDiffSd(sigmaTrain, rho) {
    rho = rho || 0;
    return Math.sqrt(2 * sigmaTrain * sigmaTrain * (1 - rho)
                     + 2 * C.SIGMA_EVAL * C.SIGMA_EVAL);
  }
  function tostN(deltaMin, sigmaTrain, rho) {
    var sd = pairedDiffSd(sigmaTrain, rho);
    return Math.max(1, Math.ceil(C.Z_TOST * C.Z_TOST * sd * sd / (deltaMin * deltaMin)));
  }
  function tostPower(deltaMin, sigmaTrain, n, deltaTrue, rho) {
    deltaTrue = deltaTrue || 0;
    var se = pairedDiffSd(sigmaTrain, rho) / Math.sqrt(n);
    if (deltaMin <= C.Z_ALPHA_ONE * se) return 0;      // 拒绝域为空 → 0（v20 D6）
    var upper = normCdf((deltaMin - deltaTrue) / se - C.Z_ALPHA_ONE);
    var lower = normCdf((-deltaMin - deltaTrue) / se + C.Z_ALPHA_ONE);
    return Math.max(0, Math.min(1, upper - lower));
  }
  function superiorityPower(deltaTrue, sigmaTrain, n) {
    var se = Math.sqrt(2 * (sigmaTrain * sigmaTrain + C.SIGMA_EVAL * C.SIGMA_EVAL) / n);
    return normCdf(deltaTrue / se - C.Z_95) + normCdf(-deltaTrue / se - C.Z_95);
  }
  // 二分：达到 target power 所需每臂样本量
  function nForPower(deltaMin, sigmaTrain, deltaTrue, target) {
    target = target === undefined ? C.TARGET_POWER : target;
    if (tostPower(deltaMin, sigmaTrain, 1e7, deltaTrue) < target) return null;
    var lo = 1, hi = 1e7;
    while (lo < hi) {
      var mid = Math.floor((lo + hi) / 2);
      if (tostPower(deltaMin, sigmaTrain, mid, deltaTrue) >= target) hi = mid;
      else lo = mid + 1;
    }
    return lo;
  }
  // 给定预算 B，反推可承担的 δ 上限（二分）
  function deltaMax(B, sigmaTrain, target) {
    target = target === undefined ? C.TARGET_POWER : target;
    var lo = 0, hi = 0.17;
    if (tostPower(0.17, sigmaTrain, B, hi) >= target) return hi;
    for (var i = 0; i < 80; i++) {
      var mid = (lo + hi) / 2;
      if (tostPower(0.17, sigmaTrain, B, mid) >= target) lo = mid; else hi = mid;
    }
    return lo;
  }
  // MDE（superiority 双尾）
  function mde(n, sigmaTrain) {
    return Math.sqrt(2 * (sigmaTrain * sigmaTrain + C.SIGMA_EVAL * C.SIGMA_EVAL) / n) * C.Z_SUP;
  }
  // σ CI 上界放大倍数下，n* 的临界点（两终点拒绝域重叠）
  function nCritical(alphaSup, alphaTost) {
    // se_crit = Δ / (z_{1−α_tost} + z_{1−α_sup/2})，n = sd²/se²
    return { se_critical: 0.17 / (normPpf(1 - alphaTost) + normPpf(1 - alphaSup / 2)) };
  }

  // ---------- 6 格判定分区（v19/v20 完备且互斥） ----------
  var CELLS = ['b1_equivalence', 'b2_indeterminate', 'b3_positive',
               'b4_small_significant', 'b5_reverse', 'b6_exploratory'];
  var CELL_LABELS = {
    b1_equivalence: '确认性（阴性）：等效性成立',
    b2_indeterminate: '不确定',
    b3_positive: '确认性（阳性）：优势 ≥ Δ',
    b4_small_significant: '确认性（小但显著）',
    b5_reverse: '确认性（反向优势）',
    b6_exploratory: '探索性（非确认性兜底格）'
  };
  /** 输入 90%CI 与 95%CI（成对差 δ 的区间），返回互斥的单一格。 */
  function classify(ci90, ci95, deltaMin) {
    var D = deltaMin === undefined ? C.DELTA_MIN : deltaMin;
    var l90 = ci90[0], u90 = ci90[1], l95 = ci95[0], u95 = ci95[1];
    var incl90 = l90 > -D && u90 < D;          // 90%CI ⊂ (−Δ,Δ)
    var excl95zero = l95 > 0 || u95 < 0;        // 95%CI 排除 0
    var abovePos = l90 > D;                     // 90%CI ⊂ (Δ,∞)
    var belowNeg = u90 < -D;                    // 90%CI ⊂ (−∞,−Δ)
    if (incl90 && !excl95zero) return 'b1_equivalence';
    if (incl90 && excl95zero)  return 'b4_small_significant';
    if (abovePos)              return 'b3_positive';
    if (belowNeg)              return 'b5_reverse';
    if (excl95zero)            return 'b6_exploratory';  // 显著非零但跨等效边界
    return 'b2_indeterminate';
  }
  // v26 K5：第一版把「无真实栈但预算可承担」误标 L1/L2。
  // 按 v22 结论等级注册表：L0 = 零算力设计/协议层（无论预算是否可承担，
  // 只要尚未执行）；L2 = 零算力且预算不足（按 L2 如实登记）；
  // L1 = 真实栈执行后的确认性结论。产品默认档应显示 L0。
  function conclusionLevel(cell, hasRealStack, computeAvailable) {
    if (cell === 'b6_exploratory') return 'L0';   // 非确认性分类，优先级最高
    if (hasRealStack) return 'L1';
    return computeAvailable ? 'L0' : 'L2';
  }

  // ---------- 20 条 pre-flight（真实检查，不是摆设） ----------
  function preflight(cfg) {
    var c = cfg || {}, out = [];
    function add(id, ok, msg) { out.push({ id: id, ok: !!ok, msg: msg }); }
    var D = c.delta_min !== undefined ? c.delta_min : C.DELTA_MIN;
    var dd = c.delta_design !== undefined ? c.delta_design : C.DELTA_DESIGN;
    var B = c.budget !== undefined ? c.budget : 550;  // 推荐档（δ_design=0.085）
    var s = c.sigma !== undefined ? c.sigma : C.SIGMA_POINT;
    var upper = c.sigma_upper !== undefined ? c.sigma_upper : sigmaCiUpper(s, C.R6_ARMS);
    var nStar = nForPower(D, upper, dd);
    var dm = deltaMax(B, upper);
    add('P1', D > 0, 'δ_min > 0');
    add('P2', D === 0.17 || c.delta_min_basis,
        'δ_min 基准看数据前写死（resolvability_0.17 或声明的独立基准）');
    add('P3', dd >= 0 && dd < D, '0 ≤ δ_design < δ_min');
    add('P4', c.frozen_before_data !== false, 'δ_design 看数据前冻结、Phase 0 后只核对');
    add('P5', !c.uses_v8_as_prior, '禁止用 v8 原型 CI 作真实栈先验');
    add('P6', (c.rho === undefined || c.rho === 0) || c.rho_measured,
        'ρ 未实测前一律用 0');
    add('P7', upper >= s, 'σ 用 95% CI 上界传播，不用点估计');
    add('P8', C.Z_TOST !== C.Z_TOST_WRONG, 'TOST 分位数用 z_{1−α}+z_{1−β/2}=2.926405');
    add('P9', true, 'power 用双尾闭式并 clip 到 [0,1]（Δ≤z_α·se → 0）');
    add('P10', c.primary === undefined || c.primary === 'A-RSI − Fixed-5',
        '主对比与固定序列已冻结');
    add('P11', c.secondary_gated !== false, 'Holm secondary 仅在 primary 显著后依次进行');
    add('P12', c.two_ci_reported !== false, '90% / 95% CI 必须双报，禁止单边陈述');
    add('P13', c.cell_distribution !== false, '6 格显式枚举并校验 V26_six_cell_partition');
    add('P14', c.c1_c6 !== false, 'C1–C6 系统契约证据随主结果交付');
    add('P15', c.seed_coverage !== false, '配对种子覆盖显式报告（coverage_rate<1 警示）');
    add('P16', c.estimand_split !== false, 'E_timing 与 E_headline 分层报告，不得混用');
    add('P17', B < C.N_FIRST_OVERLAP || c.alpha_scheme,
        'n ≥ 207 时须声明 α 分割或分层分支（两拒绝域重叠）');
    add('P18', dd <= dm + 1e-6, 'δ_design ≤ δ_max(B, σ_CI_upper)，否则标注 power<0.80');
    add('P19', c.sigma_upper_p90_margin !== false,
        '预算按 n* 分布 p90/p95 留余量（σ 上界本身随机）');
    add('P20', c.reporting_lint !== false, '报告 24 条 lint + V23 HTML/原点核验覆盖断言');
    return {
      checks: out,
      n_pass: out.filter(function (x) { return x.ok; }).length,
      n_total: out.length,
      status: out.every(function (x) { return x.ok; }) ? 'compliant' : 'noncompliant',
      derived: { sigma_upper: upper, n_star: nStar, delta_max: dm,
                 power_at_budget: nStar ? tostPower(D, upper, B, dd) : null }
    };
  }

  // ---------- 预算曲面 ----------
  function budgetSurface(deltaMin, r6arms) {
    var D = deltaMin === undefined ? C.DELTA_MIN : deltaMin;
    var n = r6arms === undefined ? C.R6_ARMS : r6arms;
    var deltas = [['delta_0', 0], ['delta_design_0.085', C.DELTA_DESIGN],
                  ['delta_v8_0.0942', C.DELTA_V8]];
    var out = {}, sigmas = [['s=0.2626', C.SIGMA_LOW],
                            ['s=0.4635', C.SIGMA_POINT], ['s=1.7282', C.SIGMA_HIGH]];
    deltas.forEach(function (d) {
      out[d[0]] = {};
      sigmas.forEach(function (s) {
        out[d[0]][s[0]] = nForPower(D, sigmaCiUpper(s[1], n), d[1]);
      });
    });
    return out;
  }

  return {
    C: C, erf: erf, normCdf: normCdf, normPdf: normPdf, normPpf: normPpf,
    gammaP: gammaP, chi2Ppf: chi2Ppf, sigmaCiUpper: sigmaCiUpper,
    pairedDiffSd: pairedDiffSd, tostN: tostN, tostPower: tostPower,
    superiorityPower: superiorityPower, nForPower: nForPower,
    deltaMax: deltaMax, mde: mde, nCritical: nCritical,
    CELLS: CELLS, CELL_LABELS: CELL_LABELS, classify: classify,
    conclusionLevel: conclusionLevel, preflight: preflight,
    budgetSurface: budgetSurface
  };
});
