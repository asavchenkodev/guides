/* Interactive figures of ch/software-quality.html:
   Figure 5.2 line coverage vs mutation score (kill matrix from experiments/mutation_matrix.py);
   Figure 10.3 canary size vs detection time and extra failed requests. */
var SqModels = (function () {
  // ---- Figure 5.2: data printed by experiments/mutation_matrix.py
  const MUT = {
    lines: ['def shipping_fee(subtotal, country, express):', '    if subtotal >= 5000:', '        fee = 0',
      '    elif country == "DE":', '        fee = 499', '    else:', '        fee = 999', '    if express:',
      '        fee += 1000', '    return fee'],
    executable: [2, 3, 4, 5, 7, 8, 9, 10],
    mutants: [{ line: 2, label: '>= becomes >' }, { line: 2, label: '5000 becomes 50000' },
      { line: 3, label: '0 becomes 1' }, { line: 4, label: '== becomes !=' }, { line: 5, label: '499 becomes 0' },
      { line: 7, label: '999 becomes 0' }, { line: 8, label: 'condition negated' }, { line: 9, label: '+= becomes -=' }],
    tests: {
      smoke: { lines: [2, 3, 4, 5, 7, 8, 9, 10], kills: [] },
      de_small: { lines: [2, 4, 5, 8, 10], kills: [3, 4, 6] },
      free: { lines: [2, 3, 8, 10], kills: [1, 2, 6] },
      boundary: { lines: [2, 3, 8, 10], kills: [0, 1, 2, 6] },
      express: { lines: [2, 4, 7, 8, 9, 10], kills: [3, 5, 6, 7] },
      fr_small: { lines: [2, 4, 7, 8, 10], kills: [3, 5, 6] },
    },
  };
  function mutation(selected) {          // selected: array of test names
    const cov = new Set(), killedBy = MUT.mutants.map(() => []);
    for (const t of selected) {
      MUT.tests[t].lines.forEach(l => cov.add(l));
      MUT.tests[t].kills.forEach(k => killedBy[k].push(t));
    }
    const killed = killedBy.filter(a => a.length).length;
    return { cov, covered: MUT.executable.filter(l => cov.has(l)).length, total: MUT.executable.length,
      killedBy, killed, mutants: MUT.mutants.length };
  }
  // ---- Figure 10.3: canary analysis model
  const CN = { R: 200, p0: 0.005, z: 3, check: 60, bake: 3600 };
  function canary(f, pNew) {            // f: canary share of traffic (0..1), pNew: error rate of the new build
    const d = pNew - CN.p0;
    const n = CN.z * CN.z * CN.p0 * (1 - CN.p0) / (d * d);         // canary requests until the excess is z sigma
    const tRaw = n / (f * CN.R);
    const t = Math.max(CN.check, tRaw);   // at least one minute of data
    const missed = t > CN.bake;
    const extra = missed ? null : f * CN.R * t * d;
    return { n, t, missed, extra, canaryRps: f * CN.R };
  }
  return { MUT, mutation, CN, canary };
})();
if (typeof module !== 'undefined') module.exports = SqModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', MONO = 'JetBrains Mono, Menlo, Consolas, monospace';
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e',
    green: '#2e8b57', greenBg: '#e3f3ea', redBg: '#f8e4e1', grey: '#eef1f5' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const pct = (a, b) => Math.round(100 * a / b) + ' %';

  (() => {                                          // Figure 5.2
    const g = $('mt-dyn'); if (!g) return;
    const names = Object.keys(SqModels.MUT.tests);
    function draw() {
      const sel = names.filter(n => $('mt-' + n) && $('mt-' + n).checked);
      const m = SqModels.mutation(sel), M = SqModels.MUT;
      clear(g);
      const LY = i => 26 + i * 16, MY = k => 26 + k * 18;
      txt(g, 31, 12, 'cov.', { 'font-size': 5.8, fill: COL.muted });
      txt(g, 42, 12, 'shipping_fee.py', { 'text-anchor': 'start', 'font-size': 6, fill: COL.muted });
      txt(g, 296, 12, 'mutants (each one is a single small edit of the code)', { 'text-anchor': 'start', 'font-size': 6, fill: COL.muted });
      M.lines.forEach((s, i) => {
        const ln = i + 1, y = LY(i);
        txt(g, 22, y, String(ln), { 'text-anchor': 'end', 'font-size': 6, fill: COL.muted });
        if (M.executable.includes(ln)) {
          const c = m.cov.has(ln);
          g.appendChild(mk('rect', { x: 28, y: y - 9, width: 6, height: 12, rx: 1, fill: c ? COL.green : COL.redBg, stroke: c ? COL.green : COL.red, 'stroke-width': 0.6 }));
        }
        txt(g, 42, y, s.replace(/ /g, ' '), { 'text-anchor': 'start', 'font-family': MONO, 'font-size': 6.4 });
      });
      M.mutants.forEach((mu, k) => {
        const y = MY(k), by = m.killedBy[k], dead = by.length > 0;
        g.appendChild(mk('path', { d: `M236,${LY(mu.line - 1) - 2} C262,${LY(mu.line - 1) - 2} 262,${y - 2} 288,${y - 2}`, fill: 'none', stroke: COL.line, 'stroke-width': 0.6, 'stroke-dasharray': '2 2' }));
        g.appendChild(mk('circle', { cx: 296, cy: y - 2, r: 4, fill: dead ? COL.green : COL.red }));
        txt(g, 305, y, 'L' + mu.line + '  ' + mu.label, { 'text-anchor': 'start', 'font-size': 6.2 });
        txt(g, 420, y, dead ? 'killed by ' + by.join(', ') : 'survives: no test notices', { 'text-anchor': 'start', 'font-size': 6, fill: dead ? COL.green : COL.red, 'font-weight': dead ? 400 : 600 });
      });
      txt(g, 150, 190, `line coverage ${m.covered}/${m.total} = ${pct(m.covered, m.total)}`, { 'font-weight': 700, fill: COL.ink, 'font-size': 7 });
      txt(g, 430, 190, `mutation score ${m.killed}/${m.mutants} = ${pct(m.killed, m.mutants)}`, { 'font-weight': 700, fill: m.killed === m.mutants ? COL.green : COL.red, 'font-size': 7 });
      const surv = M.mutants.filter((_, k) => !m.killedBy[k].length).map(x => '“' + x.label + '” on line ' + x.line);
      $('mt-read').textContent = sel.length === 0 ? 'No tests selected: nothing runs, nothing is checked.'
        : `Tests: ${sel.join(', ')}. Line coverage ${pct(m.covered, m.total)}, mutation score ${pct(m.killed, m.mutants)}. ` +
          (surv.length ? `Surviving: ${surv.slice(0, 3).join('; ')}${surv.length > 3 ? ' and ' + (surv.length - 3) + ' more' : ''}.` : 'Every mutant is killed: each small edit makes some test fail.');
    }
    on(names.map(n => 'mt-' + n), draw); draw();
  })();

  (() => {                                          // Figure 10.3
    const g = $('cn-dyn'); if (!g) return;
    const FR = [0.5, 1, 2, 5, 10, 25, 50], PN = [0.6, 0.75, 1, 2, 5, 20, 100];
    const P = [{ x0: 50, x1: 270, title: 'time until the canary analysis fails the build' },
      { x0: 345, x1: 565, title: 'extra failed requests before rollback' }];
    const y0 = 28, y1 = 168, lmin = Math.log10(0.5), lmax = Math.log10(50);
    const X = (p, fpc) => p.x0 + (p.x1 - p.x0) * (Math.log10(fpc) - lmin) / (lmax - lmin);
    const YT = min => y1 - (y1 - y0) * Math.min(min, 70) / 70;
    const YE = e => y1 - (y1 - y0) * (Math.log10(Math.max(1, Math.min(e, 1e5)))) / 5;
    function axes(p, left) {
      g.appendChild(mk('line', { x1: p.x0, y1, x2: p.x1, y2: y1, stroke: COL.ink, 'stroke-width': 0.8 }));
      g.appendChild(mk('line', { x1: p.x0, y1: y0, x2: p.x0, y2: y1, stroke: COL.ink, 'stroke-width': 0.8 }));
      txt(g, (p.x0 + p.x1) / 2, 14, p.title, { 'font-weight': 600 });
      FR.forEach(v => { g.appendChild(mk('line', { x1: X(p, v), y1, x2: X(p, v), y2: y1 + 3, stroke: COL.ink, 'stroke-width': 0.7 })); txt(g, X(p, v), y1 + 11, v + ' %', { 'font-size': 5.8, fill: COL.muted }); });
      txt(g, (p.x0 + p.x1) / 2, y1 + 22, 'canary share of traffic (log scale)', { 'font-size': 6, fill: COL.muted });
      if (left) {
        [0, 15, 30, 45, 60].forEach(v => txt(g, p.x0 - 4, YT(v) + 2, v + ' min', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted }));
        g.appendChild(mk('line', { x1: p.x0, y1: YT(60), x2: p.x1, y2: YT(60), stroke: COL.red, 'stroke-width': 0.8, 'stroke-dasharray': '4 2' }));
        txt(g, p.x1, YT(60) - 3, 'canary ends after 60 min', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.red });
      } else {
        [1, 10, 100, 1000, 10000, 100000].forEach(v => txt(g, p.x0 - 4, YE(v) + 2, v >= 1000 ? (v / 1000) + 'k' : String(v), { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted }));
      }
    }
    function draw() {
      const f = FR[+$('cn-f').value], pn = PN[+$('cn-p').value];
      out('cn-f', f + ' %'); out('cn-p', pn + ' %');
      clear(g); axes(P[0], true); axes(P[1], false);
      const ptsT = [], ptsE = [];
      for (let i = 0; i <= 80; i++) {
        const fpc = Math.pow(10, lmin + (lmax - lmin) * i / 80), r = SqModels.canary(fpc / 100, pn / 100);
        ptsT.push(X(P[0], fpc).toFixed(1) + ',' + YT(r.t / 60).toFixed(1));
        if (!r.missed) ptsE.push(X(P[1], fpc).toFixed(1) + ',' + YE(r.extra).toFixed(1));
        }
      g.appendChild(mk('polyline', { points: ptsT.join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.5 }));
      if (ptsE.length) g.appendChild(mk('polyline', { points: ptsE.join(' '), fill: 'none', stroke: COL.amber, 'stroke-width': 1.5 }));
      const r = SqModels.canary(f / 100, pn / 100);
      g.appendChild(mk('circle', { cx: X(P[0], f), cy: YT(r.t / 60), r: 3.6, fill: r.missed ? COL.red : COL.teal }));
      if (!r.missed) {
        g.appendChild(mk('circle', { cx: X(P[1], f), cy: YE(r.extra), r: 3.6, fill: COL.amber }));
        txt(g, X(P[1], f) + 6, YE(r.extra) - 5, '≈ ' + Math.round(r.extra), { 'text-anchor': 'start', 'font-weight': 700, fill: COL.amber });
      } else {
        txt(g, (P[1].x0 + P[1].x1) / 2, 60, 'not detected within the canary:', { fill: COL.red, 'font-weight': 600 });
        txt(g, (P[1].x0 + P[1].x1) / 2, 70, 'the bad build is promoted to everyone', { fill: COL.red, 'font-weight': 600 });
      }
      txt(g, X(P[0], f) + 6, YT(r.t / 60) - 5, r.missed ? 'missed' : Math.round(r.t / 60) + ' min', { 'text-anchor': 'start', 'font-weight': 700, fill: r.missed ? COL.red : COL.teal });
      $('cn-read').textContent = r.missed
        ? `At ${f} % canary (${r.canaryRps} requests/s) a build that fails ${pn} % of requests instead of 0.5 % needs about ${Math.round(r.n)} canary requests to stand out, which takes ${Math.round(r.n / r.canaryRps / 60)} minutes: longer than the 60-minute canary, so it is promoted.`
        : `At ${f} % canary (${r.canaryRps} requests/s) a build that fails ${pn} % of requests instead of 0.5 % stands out after about ${Math.round(r.n)} canary requests; the analysis fails it after ${Math.round(r.t / 60)} min, by which time about ${Math.round(r.extra)} extra requests have failed for users.`;
    }
    on(['cn-f', 'cn-p'], draw); draw();
  })();
});
