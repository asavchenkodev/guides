/* Interactive figures of ch/packaging-release.html: Figure 5.2 pipeline wall time (DAG list scheduling on N runners),
   Figure 9.2 rolling update of a Deployment (maxSurge, maxUnavailable, readiness delay, bad release). */
var PrModels = (function () {
  // ---- Figure 5.2: the framegrab pipeline ------------------------------------------------------------
  const LEGS = [
    { name: 'x86 gcc', build: 9, test: 4 },
    { name: 'x86 clang', build: 8, test: 4 },
    { name: 'aarch64', build: 12, test: 6, nativeBuild: 9, nativeTest: 3 },
    { name: 'ASan+UBSan', build: 11, test: 7 },
    { name: 'x86 debug', build: 6, test: 4 },
    { name: 'riscv64', build: 14, test: 8 },
  ];
  function pipelineJobs(p) {
    const jobs = [{ id: 'lint', label: 'lint', dur: 1, deps: [] }];
    const hit = p.hit;
    for (let i = 0; i < p.legs; i++) {
      const L = LEGS[i], nat = p.native && L.nativeBuild;
      const b = nat ? L.nativeBuild : L.build, t = nat ? L.nativeTest : L.test;
      jobs.push({ id: 'leg' + i, label: L.name, dur: 0.5 + b * (1 - 0.8 * hit) + t, deps: ['lint'], leg: true });
    }
    jobs.push({ id: 'pkg-x86', label: 'pkg x86', dur: 2, deps: ['leg0'] });
    const pk = ['pkg-x86'];
    if (p.legs >= 3) { jobs.push({ id: 'pkg-arm', label: 'pkg arm', dur: 2, deps: ['leg2'] }); pk.push('pkg-arm'); }
    jobs.push({ id: 'integ', label: 'integration', dur: 6, deps: pk });
    jobs.push({ id: 'publish', label: 'publish', dur: 1, deps: ['integ'].concat(jobs.filter(j => j.leg).map(j => j.id)) });
    return jobs;
  }
  function schedule(p) {
    const jobs = pipelineJobs(p), byId = {}, done = {};
    jobs.forEach(j => byId[j.id] = j);
    const free = new Array(p.runners).fill(0), out = [];
    let left = jobs.slice();
    while (left.length) {
      const ready = left.filter(j => j.deps.every(d => d in done));
      ready.forEach(j => j.ready = Math.max(0, ...j.deps.map(d => done[d])));
      ready.sort((a, b) => a.ready - b.ready || b.dur - a.dur);
      const j = ready[0];
      let r = 0; for (let k = 1; k < free.length; k++) if (free[k] < free[r]) r = k;
      const start = Math.max(j.ready, free[r]);
      free[r] = start + j.dur; done[j.id] = start + j.dur;
      out.push({ id: j.id, label: j.label, runner: r, start, end: start + j.dur, wait: start - j.ready });
      left = left.filter(x => x !== j);
    }
    // critical path with unlimited runners
    const ef = {};
    jobs.forEach(j => ef[j.id] = Math.max(0, ...j.deps.map(d => ef[d])) + j.dur);
    const wall = Math.max(...out.map(o => o.end));
    const minutes = out.reduce((s, o) => s + (o.end - o.start), 0);
    const queued = out.reduce((s, o) => s + o.wait, 0);
    return { jobs: out, wall, minutes, critical: ef.publish, queued };
  }

  // ---- Figure 9.2: rolling update -------------------------------------------------------------------
  function rolling(p) {
    const N = p.n, surge = p.surge, unav = p.unav, ready = p.startup, bad = !!p.bad;
    let oldR = N; const fresh = [];           // start times of new pods
    const series = []; let t = 0, minCap = N, peak = N, done = -1;
    const newReady = () => fresh.filter(s => !bad && t - s >= ready).length;
    for (t = 0; t <= p.tmax; t++) {
      // new replica set: scale up within maxSurge
      const total = oldR + fresh.length, room = N + surge - total;
      for (let k = 0; k < Math.min(room, N - fresh.length); k++) fresh.push(t);
      // old replica set: scale down while ready pods stay >= N - maxUnavailable
      const avail = oldR + newReady();
      const canKill = Math.min(oldR, Math.max(0, avail - (N - unav)));
      oldR -= canKill;
      const nr = newReady();
      series.push({ t, old: oldR, ready: nr, pending: fresh.length - nr });
      minCap = Math.min(minCap, oldR + nr); peak = Math.max(peak, oldR + fresh.length);
      if (done < 0 && oldR === 0 && nr === N) { done = t; break; }
    }
    return { series, minCap, peak, done, stuck: done < 0 };
  }
  return { LEGS, pipelineJobs, schedule, rolling };
})();
if (typeof module !== 'undefined') module.exports = PrModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', navy: '#dfe7f2', tealbg: '#d7efef', amberbg: '#fbecd3', redbg: '#f6dcd8' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const f1 = v => (Math.round(v * 10) / 10).toString();

  (() => {                                          // Figure 5.2
    const g = $('pp-dyn'); if (!g) return;
    function draw() {
      const p = { legs: +$('pp-legs').value, runners: +$('pp-run').value, hit: +$('pp-hit').value / 100, native: $('pp-native').checked };
      out('pp-legs', p.legs + (p.legs === 1 ? ' leg' : ' legs')); out('pp-run', p.runners + (p.runners === 1 ? ' runner' : ' runners'));
      out('pp-hit', Math.round(p.hit * 100) + ' %');
      const m = PrModels.schedule(p);
      clear(g);
      const x0 = 62, x1 = 590, top = 14, bot = 196, T = Math.max(40, Math.ceil(m.wall / 10) * 10);
      const X = v => x0 + v / T * (x1 - x0), rh = Math.min(20, (bot - top) / p.runners);
      for (let k = 0; k <= T; k += 10) {
        g.appendChild(mk('line', { x1: X(k), y1: top, x2: X(k), y2: bot, stroke: COL.line, 'stroke-width': 0.5, 'stroke-dasharray': '2 3' }));
        txt(g, X(k), bot + 10, k + ' min', { fill: COL.muted, 'font-size': 6 });
      }
      for (let r = 0; r < p.runners; r++) txt(g, x0 - 6, top + r * rh + rh * 0.62, 'runner ' + (r + 1), { 'text-anchor': 'end', 'font-size': 6, fill: COL.muted });
      m.jobs.forEach(j => {
        const y = top + j.runner * rh + 1.5, w = X(j.end) - X(j.start);
        const fill = j.id.startsWith('leg') ? COL.tealbg : j.id === 'lint' || j.id === 'publish' ? COL.amberbg : COL.navy;
        g.appendChild(mk('rect', { x: X(j.start), y, width: Math.max(1, w), height: rh - 3, rx: 2, fill, stroke: COL.ink, 'stroke-width': 0.6 }));
        if (w > 26) txt(g, X(j.start) + w / 2, y + (rh - 3) / 2 + 2.2, j.label, { 'font-size': Math.min(6.2, rh * 0.4) });
      });
      g.appendChild(mk('line', { x1: X(m.wall), y1: top - 4, x2: X(m.wall), y2: bot, stroke: COL.red, 'stroke-width': 1.2 }));
      txt(g, Math.min(X(m.wall), x1 - 20), top - 6, f1(m.wall) + ' min', { fill: COL.red, 'font-weight': 600 });
      g.appendChild(mk('line', { x1: X(m.critical), y1: bot - 2, x2: X(m.critical), y2: bot + 2, stroke: COL.teal, 'stroke-width': 2 }));
      txt(g, 300, 222, 'Teal: build-and-test legs · blue: packaging and integration · amber: lint and publish · teal tick: critical path with unlimited runners',
        { fill: COL.muted, 'font-size': 6 });
      $('pp-read').textContent = `Wall-clock time ${f1(m.wall)} min (critical path ${f1(m.critical)} min with unlimited runners), ` +
        `${f1(m.minutes)} runner-minutes, jobs waited ${f1(m.queued)} min in total for a free runner.`;
    }
    on(['pp-legs', 'pp-run', 'pp-hit', 'pp-native'], draw); draw();
  })();

  (() => {                                          // Figure 9.2
    const g = $('ru-dyn'); if (!g) return;
    function draw() {
      let surge = +$('ru-surge').value, unav = +$('ru-unav').value;
      if (surge === 0 && unav === 0) { unav = 1; $('ru-unav').value = 1; }
      const p = { n: 10, surge, unav, startup: +$('ru-start').value, bad: $('ru-bad').checked, tmax: 400 };
      out('ru-surge', surge); out('ru-unav', unav); out('ru-start', p.startup + ' s');
      const m = PrModels.rolling(p);
      clear(g);
      const x0 = 40, x1 = 590, top = 12, bot = 180, T = m.stuck ? 300 : Math.max(60, Math.ceil((m.done + 5) / 30) * 30);
      const X = t => x0 + t / T * (x1 - x0), Y = v => bot - v / 15 * (bot - top);
      for (let v = 0; v <= 15; v += 5) {
        g.appendChild(mk('line', { x1: x0, y1: Y(v), x2: x1, y2: Y(v), stroke: COL.line, 'stroke-width': 0.5, 'stroke-dasharray': '2 3' }));
        txt(g, x0 - 4, Y(v) + 2, String(v), { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 });
      }
      for (let t = 0; t <= T; t += T / 6) txt(g, X(t), bot + 10, Math.round(t) + ' s', { fill: COL.muted, 'font-size': 6 });
      const ser = m.series.filter(s => s.t <= T);
      const area = (f0, f1c, fill, stroke) => {
        const up = ser.map(s => X(s.t) + ',' + Y(f1c(s))), dn = ser.slice().reverse().map(s => X(s.t) + ',' + Y(f0(s)));
        g.appendChild(mk('polygon', { points: up.concat(dn).join(' '), fill, stroke, 'stroke-width': 0.6 }));
      };
      if (ser.length > 1) {
        area(s => 0, s => s.old, COL.navy, COL.ink);
        area(s => s.old, s => s.old + s.ready, COL.tealbg, COL.teal);
        area(s => s.old + s.ready, s => s.old + s.ready + s.pending, COL.amberbg, COL.amber);
      }
      g.appendChild(mk('line', { x1: x0, y1: Y(10), x2: x1, y2: Y(10), stroke: COL.ink, 'stroke-width': 0.8 }));
      txt(g, x1 - 2, Y(10) - 3, 'desired 10', { 'text-anchor': 'end', 'font-size': 6 });
      g.appendChild(mk('line', { x1: x0, y1: Y(m.minCap), x2: x1, y2: Y(m.minCap), stroke: COL.red, 'stroke-width': 0.8, 'stroke-dasharray': '4 2' }));
      txt(g, x1 - 2, Y(m.minCap) + 8, 'min ready ' + m.minCap, { 'text-anchor': 'end', 'font-size': 6, fill: COL.red });
      txt(g, 300, 208, 'Blue: old pods serving · teal: new pods ready · amber: new pods started, not ready yet', { fill: COL.muted, 'font-size': 6 });
      $('ru-read').textContent = m.stuck
        ? `The new pods never become ready: the rollout stalls with ${m.minCap} of 10 pods serving and ${m.peak} pods running, ` +
          `until the progress deadline (600 s by default) marks it failed. Nothing rolls back on its own.`
        : `Rollout finishes after ${m.done} s. Serving capacity never drops below ${m.minCap} of 10; at most ${m.peak} pods run at once ` +
          `(${m.peak - 10} extra).`;
    }
    on(['ru-surge', 'ru-unav', 'ru-start', 'ru-bad'], draw); draw();
  })();
});
