/* Interactive figure of Chapter 15 (data engine): Figure 15.2 fleet trigger designer. */
var DeModels = (function () {
  const FLEET_H = 10000 * 1.5;                      // 10 000 vehicles x 1.5 h of driving per day
  function trigger(p) {
    // p: rate (events per 100 h), ff (false fires per 100 h), rec (trigger recall), ver ('none'|'ver'),
    //    budget (clips per day), want (examples needed)
    const v = p.ver === 'ver' ? { keepT: 0.8, keepF: 0.05 } : { keepT: 1, keepF: 1 };
    const events = FLEET_H * p.rate / 100;
    const tf = events * p.rec * v.keepT;
    const ff = FLEET_H * p.ff / 100 * v.keepF;
    const fires = tf + ff, prec = fires > 0 ? tf / fires : 0;
    const up = Math.min(p.budget, fires), useful = up * prec;
    return { events, tf, ff, fires, prec, up, useful, dropped: fires - up,
             days: useful > 0 ? p.want / useful : Infinity, fleetH: FLEET_H };
  }
  function precCurve(p) {                           // precision against false fires per 100 h (log 0.1..1000)
    const xs = [], ys = [];
    for (let i = 0; i <= 80; i++) {
      const lf = -1 + 4 * i / 80; xs.push(lf);
      ys.push(trigger(Object.assign({}, p, { ff: Math.pow(10, lf) })).prec);
    }
    return { xs, ys };
  }
  return { trigger, precCurve };
})();
if (typeof module !== 'undefined') module.exports = DeModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grid: '#e6eaef' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.2, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const n0 = v => v >= 100 ? Math.round(v).toLocaleString('en-US') : v >= 10 ? v.toFixed(0) : v.toFixed(1);

  (() => {                                          // Figure 15.2
    const g = $('de-trig-dyn'); if (!g) return;
    const RATES = [0.1, 0.3, 1, 3, 10];
    function draw() {
      const rate = RATES[+$('de-rate').value], ff = Math.pow(10, +$('de-ff').value), rec = +$('de-rec').value;
      const ver = $('de-ver').value, budget = +$('de-bud').value, want = 2000;
      out('de-rate', rate + ' per 100 h'); out('de-ff', n0(ff) + ' per 100 h');
      out('de-rec', Math.round(rec * 100) + '%'); out('de-bud', budget.toLocaleString('en-US') + ' clips/day');
      const p = { rate, ff, rec, ver, budget, want }, m = DeModels.trigger(p);
      clear(g);
      // left panel: precision vs false fires (log x)
      const X0 = 52, Y0 = 22, W = 270, H = 132;
      const X = lf => X0 + (lf + 1) / 4 * W, Y = v => Y0 + H - v * H;
      g.appendChild(mk('rect', { x: X0, y: Y0, width: W, height: H, fill: '#fff', stroke: COL.line, 'stroke-width': 0.7 }));
      txt(g, X0, Y0 - 7, 'Precision of the uploads', { 'text-anchor': 'start', 'font-weight': 700, 'font-size': 6.8 });
      [0, 0.25, 0.5, 0.75, 1].forEach(v => {
        g.appendChild(mk('line', { x1: X0, y1: Y(v), x2: X0 + W, y2: Y(v), stroke: COL.grid, 'stroke-width': 0.5 }));
        txt(g, X0 - 3, Y(v) + 2, Math.round(v * 100) + '%', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.6 });
      });
      [-1, 0, 1, 2, 3].forEach(lf => txt(g, X(lf), Y0 + H + 8, ['0.1', '1', '10', '100', '1000'][lf + 1], { fill: COL.muted, 'font-size': 5.6 }));
      txt(g, X0 + W / 2, Y0 + H + 17, 'false fires per 100 h of driving (log scale)', { fill: COL.muted, 'font-size': 5.8 });
      const other = Object.assign({}, p, { ver: ver === 'ver' ? 'none' : 'ver' });
      [[other, COL.line, '3 2'], [p, COL.teal, null]].forEach(([q, c, d]) => {
        const cv = DeModels.precCurve(q);
        const a = { points: cv.xs.map((x, i) => X(x).toFixed(1) + ',' + Y(cv.ys[i]).toFixed(1)).join(' '), fill: 'none', stroke: c, 'stroke-width': 1.3 };
        if (d) a['stroke-dasharray'] = d;
        g.appendChild(mk('polyline', a));
      });
      const lx = X(Math.log10(ff));
      g.appendChild(mk('circle', { cx: lx, cy: Y(m.prec), r: 2.6, fill: COL.red, stroke: '#fff', 'stroke-width': 0.6 }));
      txt(g, X0 + W - 4, Y0 + 9, ver === 'ver' ? 'solid: with on-board check' : 'solid: trigger alone', { 'text-anchor': 'end', fill: COL.teal, 'font-size': 5.8 });
      txt(g, X0 + W - 4, Y0 + 17, ver === 'ver' ? 'dashed: trigger alone' : 'dashed: with on-board check', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 });
      // right panel: daily clips
      const BX = 370, BW = 200, BY = 40, BH = 22;
      txt(g, BX, Y0 - 7, 'Clips per day from the fleet', { 'text-anchor': 'start', 'font-weight': 700, 'font-size': 6.8 });
      const maxv = Math.max(m.fires, budget) * 1.05, S = v => v / maxv * BW;
      const segs = [[m.up * m.prec, COL.teal, 'useful'], [m.up * (1 - m.prec), COL.amber, 'not useful'], [m.dropped, COL.line, 'over budget']];
      let x = BX;
      segs.forEach(([v, c]) => { if (v > 0) { g.appendChild(mk('rect', { x, y: BY, width: Math.max(0.6, S(v)), height: BH, fill: c })); x += S(v); } });
      const bx = BX + S(budget);
      g.appendChild(mk('line', { x1: bx, y1: BY - 6, x2: bx, y2: BY + BH + 6, stroke: COL.ink, 'stroke-width': 1, 'stroke-dasharray': '2 1.5' }));
      txt(g, Math.min(bx, BX + BW - 18), BY - 9, 'budget', { fill: COL.ink, 'font-size': 5.8 });
      let ly = BY + BH + 16;
      segs.forEach(([v, c, lab]) => {
        g.appendChild(mk('rect', { x: BX, y: ly - 5, width: 6, height: 6, fill: c }));
        txt(g, BX + 10, ly, lab + ': ' + n0(v), { 'text-anchor': 'start', 'font-size': 6 });
        ly += 10;
      });
      txt(g, BX, ly + 6, 'events in the fleet: ' + n0(m.events) + ' per day', { 'text-anchor': 'start', 'font-size': 6, fill: COL.muted });
      txt(g, BX, ly + 16, 'caught by the trigger: ' + n0(m.tf) + ' per day', { 'text-anchor': 'start', 'font-size': 6, fill: COL.muted });
      $('de-trig-read').textContent = `The fleet drives ${m.fleetH.toLocaleString('en-US')} h a day and meets ${n0(m.events)} such events. ` +
        `The trigger fires ${n0(m.fires)} times a day with ${(m.prec * 100).toFixed(m.prec < 0.1 ? 1 : 0)}% precision; ` +
        `${n0(m.up)} clips are uploaded and ${n0(m.useful)} of them show the event. ` +
        (isFinite(m.days) ? `Collecting ${want.toLocaleString('en-US')} examples takes about ${m.days < 10 ? m.days.toFixed(1) : Math.round(m.days)} days.` : 'No useful clips arrive.');
    }
    on(['de-rate', 'de-ff', 'de-rec', 'de-ver', 'de-bud'], draw); draw();
  })();
});
