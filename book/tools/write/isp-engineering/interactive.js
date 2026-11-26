/* Interactive figures of ch/isp-engineering.html: Figure 5.4 noise reduction x sharpening (precomputed images and
   measurements from experiments/pipe.py), Figure 7.2 auto-exposure loop after a tunnel exit (model below). */
var IspModels = (function () {
  // Smooth saturation of the mean image level: linear at first, approaches 1 when most pixels clip.
  function sat(x) { return x / Math.pow(1 + Math.pow(x, 4), 0.25); }
  // AE loop. p: {speed 0..1, delay frames, zone (relative dead band), step (scene brightness factor), frames}
  function ae(p) {
    const N = p.frames || 90, T = 0.25, t0 = 15;
    const req = [], applied = [], luma = [];
    let E = T;                                 // scene = 1 before the step: exposure T gives the target
    for (let n = 0; n < N; n++) {
      const scene = n < t0 ? 1 : p.step;
      const Ea = n - p.delay >= 0 ? req[n - p.delay] : E;          // exposure requested p.delay frames ago (>= 1)
      applied.push(Ea);
      const m = sat(Ea * scene);
      luma.push(m);
      let next = n > 0 ? req[n - 1] : E;
      const err = m / T - 1;
      // naive controller: corrects the last request, unaware that earlier requests are still in flight
      if (Math.abs(err) > p.zone) next = (p.aware ? Ea : next) * Math.pow(T / m, p.speed);
      req.push(next);
    }
    // settle: first frame after the step from which luma stays within +-10 % of target
    let settle = null;
    for (let n = t0; n < N; n++) {
      let ok = true;
      for (let k = n; k < N; k++) if (Math.abs(luma[k] / T - 1) > 0.1) { ok = false; break; }
      if (ok) { settle = n - t0; break; }
    }
    let under = 0;
    for (let n = t0 + 1; n < N; n++) under = Math.max(under, 1 - luma[n] / T);
    let cross = 0;
    for (let n = t0 + 2; n < N; n++) if ((luma[n] - T) * (luma[n - 1] - T) < 0) cross++;
    return { luma, applied, settle, undershoot: under, crossings: cross, T, t0 };
  }
  return { ae, sat };
})();
if (typeof module !== 'undefined') module.exports = IspModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grid: '#e6eaef' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 5.4
    const g = $('nrsh-dyn'), im = $('nrsh-img'); if (!g || !im || typeof NRSH_DATA === 'undefined') return;
    const D = NRSH_DATA;
    function bar(y, label, v, vmax, fmt, col) {
      txt(g, 345, y + 7, label, { 'text-anchor': 'start', 'font-size': 6.3 });
      g.appendChild(mk('rect', { x: 440, y: y, width: 120, height: 9, fill: '#f3f5f8', stroke: COL.line, 'stroke-width': 0.5 }));
      g.appendChild(mk('rect', { x: 440, y: y, width: Math.max(1, Math.min(1, v / vmax) * 120), height: 9, fill: col }));
      txt(g, 565, y + 7, fmt(v), { 'text-anchor': 'start', 'font-size': 6.3 });
    }
    function draw() {
      const k = D.nr[+$('nrsh-k').value], a = D.sh[+$('nrsh-a').value];
      out('nrsh-k', k === 0 ? 'off' : 'k = ' + k); out('nrsh-a', a === 0 ? 'off' : a.toFixed(1));
      const c = D.cells[k + '|' + (a === 0 ? '0' : a === 1 ? '1.0' : a.toFixed(1))] || D.cells[k + '|' + a];
      im.setAttribute('href', c.img);
      clear(g);
      txt(g, 450, 22, 'Measured on this image', { 'font-weight': 600, 'font-size': 6.8 });
      bar(36, 'SNR on flat patch', c.snr, 36, v => v.toFixed(1) + ' dB', COL.teal);
      bar(58, 'SFR at 0.25 cy/px', c.mtf50, 1.5, v => v.toFixed(2), COL.amber);
      bar(80, 'texture fidelity', c.tex, 1, v => v.toFixed(2), COL.ink);
      bar(102, 'edge overshoot', c.over, 25, v => v.toFixed(0) + ' %', COL.red);
      txt(g, 450, 136, 'NR range threshold = k x sigma(I) from the noise model;', { 'font-size': 5.9, fill: COL.muted });
      txt(g, 450, 146, 'sharpening = unsharp mask, radius 1 px.', { 'font-size': 5.9, fill: COL.muted });
      $('nrsh-read').textContent = `Noise reduction ${k === 0 ? 'off' : 'k = ' + k}, sharpening ${a === 0 ? 'off' : a.toFixed(1)}: ` +
        `SNR ${c.snr.toFixed(1)} dB, SFR at a quarter of the sampling frequency ${c.mtf50.toFixed(2)}, texture fidelity ${c.tex.toFixed(2)}, ` +
        `edge overshoot ${c.over.toFixed(0)} %.`;
    }
    on(['nrsh-k', 'nrsh-a'], draw); draw();
  })();

  (() => {                                          // Figure 7.2
    const g = $('ae-dyn'); if (!g) return;
    const x0 = 60, y0 = 14, w = 470, h = 160;
    function draw() {
      const speed = +$('ae-speed').value, delay = +$('ae-delay').value, zone = +$('ae-zone').value / 100, step = +$('ae-step').value, aware = $('ae-mode').value === 'aware';
      out('ae-speed', speed.toFixed(2)); out('ae-delay', delay + (delay === 1 ? ' frame' : ' frames'));
      out('ae-zone', '+-' + Math.round(zone * 100) + ' %'); out('ae-step', step + 'x');
      const r = IspModels.ae({ speed, delay, zone, step, aware, frames: 90 });
      clear(g);
      const X = n => x0 + n / 89 * w, Y = v => y0 + h - Math.min(v, 1.05) / 1.05 * h;
      g.appendChild(mk('rect', { x: x0, y: y0, width: w, height: h, fill: 'none', stroke: COL.line, 'stroke-width': 0.8 }));
      g.appendChild(mk('rect', { x: x0, y: Y(r.T * 1.1), width: w, height: Y(r.T * 0.9) - Y(r.T * 1.1), fill: '#e3f2f2' }));
      for (const v of [0, 0.25, 0.5, 0.75, 1]) {
        g.appendChild(mk('line', { x1: x0, x2: x0 + w, y1: Y(v), y2: Y(v), stroke: COL.grid, 'stroke-width': 0.5 }));
        txt(g, x0 - 5, Y(v) + 2, v.toFixed(2), { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 });
      }
      for (let n = 0; n <= 90; n += 15) txt(g, X(Math.min(n, 89)), y0 + h + 11, String(n), { fill: COL.muted, 'font-size': 6 });
      txt(g, x0 + w / 2, y0 + h + 22, 'frame (30 fps: 30 frames = 1 s)', { fill: COL.muted });
      txt(g, x0 - 34, y0 + h / 2, 'mean luma', { fill: COL.muted, transform: `rotate(-90 ${x0 - 34} ${y0 + h / 2})` });
      g.appendChild(mk('line', { x1: X(r.t0), x2: X(r.t0), y1: y0, y2: y0 + h, stroke: COL.amber, 'stroke-dasharray': '3 2', 'stroke-width': 0.9 }));
      txt(g, X(r.t0) + 70, y0 + 12, '<- tunnel exit at frame ' + r.t0 + ': scene ' + step + 'x brighter', { 'text-anchor': 'start', fill: COL.amber, 'font-size': 6.2 });
      g.appendChild(mk('polyline', { points: r.luma.map((v, n) => X(n) + ',' + Y(v)).join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.5 }));
      txt(g, x0 + w + 4, Y(r.T) + 2, 'target', { 'text-anchor': 'start', fill: COL.teal, 'font-size': 6.2 });
      txt(g, x0 + w + 4, Y(r.T) + 10, '+-10 %', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 5.8 });
      const st = r.settle === null ? 'does not settle within 75 frames' : `settles in ${r.settle} frames (${(r.settle / 30 * 1000).toFixed(0)} ms)`;
      $('ae-read').textContent = `${aware ? 'Delay-aware' : 'Naive'} controller, speed ${speed.toFixed(2)}, delay ${delay}, dead band +-${Math.round(zone * 100)} %: the image ${st}; ` +
        `it crosses the target ${r.crossings} times after the step` + (r.undershoot > 0.12 ? `, undershooting by up to ${(r.undershoot * 100).toFixed(0)} %.` : '.');
    }
    on(['ae-speed', 'ae-delay', 'ae-zone', 'ae-step', 'ae-mode'], draw); draw();
  })();
});
