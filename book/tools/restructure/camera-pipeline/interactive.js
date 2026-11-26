/* Interactive figures of ch/camera-pipeline.html: Figure 3.4 SNR of a green pixel versus scene illuminance. */
var CpModels = (function () {
  // Green electrons per second per um^2 per lux of sensor-plane illuminance, D65 light, peak QE 0.6
  // (from supplement/experiments/cp_numbers.py, real Nikon D5100 green sensitivity shape).
  const GEFF = 2327.2;
  function electrons(lux, p) {        // p: pitch_um, fnum, t_ms; 18 % grey Lambertian scene, lens T = 0.9
    const plane = lux * 0.18 * 0.9 / (4 * p.fnum * p.fnum);
    return plane * GEFF * p.pitch_um * p.pitch_um * p.t_ms / 1000;
  }
  function snr(lux, p) {
    const ne = electrons(lux, p);
    return ne / Math.sqrt(ne + p.read * p.read);
  }
  function luxAt(target, p) {         // scene lux where SNR reaches target (bisection on a log scale)
    let lo = -4, hi = 6;
    for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (snr(Math.pow(10, m), p) < target) lo = m; else hi = m; }
    return Math.pow(10, (lo + hi) / 2);
  }
  return { electrons, snr, luxAt };
})();
if (typeof module !== 'undefined') module.exports = CpModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grid: '#e3e7ed' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const fmtLux = v => v < 0.1 ? v.toFixed(3) : v < 1 ? v.toFixed(2) : v < 10 ? v.toFixed(1) : Math.round(v).toString();

  (() => {                                          // Figure 3.4
    const g = $('snr-dyn'); if (!g) return;
    const x0 = 60, x1 = 585, y0 = 195, y1 = 20;     // plot box; x: 0.01..10000 lx, y: 0.1..300 SNR
    const X = lux => x0 + (Math.log10(lux) + 2) / 6 * (x1 - x0);
    const Y = s => y0 - (Math.log10(Math.max(s, 0.1)) + 1) / Math.log10(3000) * (y0 - y1);
    const REF = { pitch_um: 3.0, fnum: 1.6, t_ms: 33, read: 2.0 };
    function curve(p, col, w, dash) {
      const pts = [];
      for (let i = 0; i <= 120; i++) { const lux = Math.pow(10, -2 + i / 20); pts.push(X(lux).toFixed(1) + ',' + Y(CpModels.snr(lux, p)).toFixed(1)); }
      const a = { points: pts.join(' '), fill: 'none', stroke: col, 'stroke-width': w };
      if (dash) a['stroke-dasharray'] = dash;
      g.appendChild(mk('polyline', a));
    }
    function draw() {
      const p = { pitch_um: +$('snr-pitch').value, fnum: +$('snr-f').value, t_ms: +$('snr-t').value, read: +$('snr-r').value };
      out('snr-pitch', p.pitch_um.toFixed(1) + ' µm'); out('snr-f', 'f/' + p.fnum.toFixed(1));
      out('snr-t', p.t_ms + ' ms'); out('snr-r', p.read.toFixed(1) + ' e⁻');
      clear(g);
      g.appendChild(mk('rect', { x: x0, y: y1, width: x1 - x0, height: y0 - y1, fill: '#fff', stroke: COL.line }));
      [0.01, 0.1, 1, 10, 100, 1000, 10000].forEach(l => {
        g.appendChild(mk('line', { x1: X(l), x2: X(l), y1: y1, y2: y0, stroke: COL.grid, 'stroke-width': 0.5 }));
        txt(g, X(l), y0 + 10, l >= 1 ? String(l) : String(l), { fill: COL.muted, 'font-size': 5.8 });
      });
      [[0.1, '0.1'], [1, '1'], [10, '10'], [100, '100']].forEach(([s, l]) => {
        g.appendChild(mk('line', { x1: x0, x2: x1, y1: Y(s), y2: Y(s), stroke: s === 1 || s === 10 ? '#cfd6df' : COL.grid, 'stroke-width': 0.6 }));
        txt(g, x0 - 4, Y(s) + 2, l, { fill: COL.muted, 'font-size': 5.8, 'text-anchor': 'end' });
      });
      txt(g, (x0 + x1) / 2, y0 + 21, 'scene illuminance (lux), 18 % grey object', { fill: COL.muted });
      txt(g, 18, (y0 + y1) / 2 - 4, 'SNR', { fill: COL.muted });
      txt(g, 18, (y0 + y1) / 2 + 5, '(green)', { fill: COL.muted, 'font-size': 5.8 });
      [['moonlit road', 0.1], ['street lamps', 10], ['overcast day', 1000]].forEach(([s, l]) => txt(g, X(l), y1 + 9, s, { fill: COL.muted, 'font-size': 5.8 }));
      curve(REF, COL.line, 1.1, '4 3');
      curve(p, COL.teal, 1.6);
      const l1 = CpModels.luxAt(1, p), l10 = CpModels.luxAt(10, p);
      [[l1, 1, 'SNR1'], [l10, 10, 'SNR10']].forEach(([l, s, lab]) => {
        if (l < 0.01 || l > 10000) return;
        g.appendChild(mk('circle', { cx: X(l), cy: Y(s), r: 2.6, fill: '#fff', stroke: COL.red, 'stroke-width': 1.1 }));
        txt(g, X(l) + 6, Y(s) + 10, lab + ' ' + fmtLux(l) + ' lx', { fill: COL.red, 'text-anchor': 'start', 'font-size': 6 });
      });
      txt(g, x1 - 4, y0 - 6, 'dashed: 3.0 µm, f/1.6, 33 ms, 2 e⁻', { fill: COL.muted, 'text-anchor': 'end', 'font-size': 5.8 });
      const e1 = CpModels.electrons(1, p), s1 = CpModels.snr(1, p), e10 = CpModels.electrons(10, p), s10 = CpModels.snr(10, p);
      $('snr-read').innerHTML = `At <b>1 lx</b> a grey object gives <b>${e1.toFixed(1)} e⁻</b> per green pixel (SNR ${s1.toFixed(1)}); ` +
        `at <b>10 lx</b> ${e10.toFixed(0)} e⁻ (SNR ${s10.toFixed(1)}). SNR&nbsp;1 is reached at <b>${fmtLux(l1)} lx</b>, SNR&nbsp;10 at <b>${fmtLux(l10)} lx</b>.`;
    }
    on(['snr-pitch', 'snr-f', 'snr-t', 'snr-r'], draw); draw();
  })();
});
