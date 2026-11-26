/* Interactive figures of ch/functional-safety.html: E2E receiver (4.2), FTA calculator (5.2),
   SOTIF threshold trade-off (8.1) and TARA calculator (9.2). Numbers match experiments/numbers.py. */
document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif', MONO = 'ui-monospace, Menlo, Consolas, monospace';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, txt) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (txt != null) n.textContent = txt; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', grey: '#f3f6f9', teal: '#0f8b8d', tealD: '#0b6466', tealBg: '#e9f5f5',
                red: '#c4473a', redBg: '#fbeceb', green: '#3f8f4a', greenD: '#2f6e37', greenBg: '#f1f6ee', amber: '#d48a1e', amberD: '#9a5c08',
                amberBg: '#fdf4e6', violet: '#6a55c2', violetBg: '#efecfa', navyBg: '#eaf0f8' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.6, fill: COL.ink }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: h, rx: 3 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const fmtFit = v => v >= 100 ? v.toFixed(0) : v >= 1 ? v.toFixed(2) : v >= 0.01 ? v.toFixed(3) : v.toExponential(1);

  /* ---------------------------------------------------------------- Figure 4.2: E2E receiver */
  (() => {
    const g = $('e2e-dyn');
    if (!g) return;
    const MAXDELTA = 2, WIN = 4;
    const ST = { OK: ['OK', COL.green, COL.greenBg], LOST: ['OK, some lost', COL.green, COL.greenBg],
                 REP: ['REPEATED', COL.amberD, COL.amberBg], SEQ: ['WRONG SEQUENCE', COL.red, COL.redBg],
                 ERR: ['ERROR', COL.red, COL.redBg], NND: ['NO NEW DATA', COL.amberD, COL.amberBg] };
    let tx, last, log, win, sm, cycle;
    function reset() { tx = 0; last = null; log = []; win = []; sm = 'NODATA'; cycle = 0; }
    function receive(msg, sent) {
      let st;
      if (!msg) st = 'NND';
      else if (!msg.crc || !msg.id) st = 'ERR';
      else if (last === null) { st = 'OK'; last = msg.c; }
      else {
        const d = (msg.c - last + 16) % 16;
        st = d === 0 ? 'REP' : d === 1 ? 'OK' : d <= MAXDELTA ? 'LOST' : 'SEQ';
        if (d !== 0) last = msg.c;
      }
      cycle++;
      if (sm === 'NODATA' && msg && st !== 'ERR') sm = 'INIT';
      if (sm !== 'NODATA') {
        win.push(st); if (win.length > WIN) win.shift();
      }
      const ok = win.filter(s => s === 'OK' || s === 'LOST').length, err = win.length - ok;
      if (sm === 'INIT' && ok >= 2 && err <= 1) sm = 'VALID';
      else if (sm === 'VALID' && err > 1) sm = 'INVALID';
      else if (sm === 'INVALID' && ok >= 3 && err === 0) sm = 'VALID';
      log.push({ cycle, sent, rx: msg ? (msg.crc && msg.id ? String(msg.c) : msg.c + (msg.id ? ' (bad CRC)' : ' (other ID)')) : '—', st });
      if (log.length > 9) log.shift();
    }
    const act = {
      ok() { const c = tx; tx = (tx + 1) % 16; receive({ c, crc: true, id: true }, String(c)); },
      lose1() { tx = (tx + 1) % 16; act.ok(); },
      lose3() { tx = (tx + 3) % 16; act.ok(); },
      repeat() { const c = (tx + 15) % 16; receive({ c, crc: true, id: true }, c + ' (old copy)'); },
      corrupt() { const c = tx; tx = (tx + 1) % 16; receive({ c, crc: false, id: true }, c + ' (bit flipped)'); },
      masq() { receive({ c: 7, crc: true, id: false }, 'other signal'); },
      stall() { receive(null, '—'); },
      reset() { reset(); }
    };
    function draw() {
      clear(g);
      txt(g, 10, 14, 'Receiver log (newest at the bottom)', { 'font-weight': 700, 'font-size': 7 });
      const cx = [14, 46, 128, 214];
      ['cycle', 'sent counter', 'received', 'check status'].forEach((h, i) => txt(g, cx[i], 28, h, { fill: COL.muted, 'font-size': 6.2 }));
      log.forEach((r, i) => {
        const y = 42 + i * 19, s = ST[r.st];
        rect(g, 10, y - 10, 290, 16, { fill: i % 2 ? '#fff' : COL.grey, stroke: 'none' });
        txt(g, cx[0], y, String(r.cycle), { 'font-family': MONO, 'font-size': 6.4 });
        txt(g, cx[1], y, r.sent, { 'font-family': MONO, 'font-size': 6.4 });
        txt(g, cx[2], y, r.rx, { 'font-family': MONO, 'font-size': 6.4 });
        rect(g, cx[3] - 3, y - 9, 86, 13, { fill: s[2], stroke: s[1], 'stroke-width': 0.8 });
        txt(g, cx[3] + 40, y, s[0], { fill: s[1], 'font-size': 6.2, 'font-weight': 700, 'text-anchor': 'middle' });
      });
      if (!log.length) txt(g, 14, 48, 'Press "Send normally" to start the stream.', { fill: COL.muted });
      // state machine
      const X = 330;
      txt(g, X, 14, 'State machine over the last 4 statuses', { 'font-weight': 700, 'font-size': 7 });
      const pos = { NODATA: [X, 28], INIT: [X + 120, 28], VALID: [X + 120, 80], INVALID: [X, 80] };
      const line = (x1, y1, x2, y2) => g.appendChild(mk('line', { x1, y1, x2, y2, stroke: COL.muted, 'stroke-width': 0.9, 'marker-end': 'url(#f42-aha)' }));
      const lab = (x, y, s, a) => txt(g, x, y, s, { 'font-size': 5.8, fill: COL.muted, 'text-anchor': a || 'middle' });
      line(X + 81, 41, X + 118, 41); lab(X + 100, 37, 'first msg');
      line(X + 160, 55, X + 160, 78); lab(X + 164, 70, '≥ 2 OK, ≤ 1 error', 'start');
      line(X + 119, 88, X + 82, 88); lab(X + 100, 84, '> 1 error');
      line(X + 81, 100, X + 118, 100); lab(X + 100, 116, '3 OK, 0 errors');
      Object.entries(pos).forEach(([k, [x, y]]) => {
        const on = k === sm, c = k === 'VALID' ? [COL.green, COL.greenBg] : k === 'INVALID' ? [COL.red, COL.redBg] : [COL.muted, COL.grey];
        rect(g, x, y, 80, 26, { fill: on ? c[1] : '#fff', stroke: on ? c[0] : COL.line, 'stroke-width': on ? 1.8 : 0.8 });
        txt(g, x + 40, y + 16, k, { 'text-anchor': 'middle', 'font-weight': on ? 700 : 400, fill: on ? c[0] : COL.muted, 'font-size': 7 });
      });
      txt(g, X, 138, 'Window', { fill: COL.muted, 'font-size': 6.2 });
      for (let i = 0; i < WIN; i++) {
        const s = win[win.length - WIN + i];
        const st = s ? ST[s] : null;
        rect(g, X + 34 + i * 40, 128, 36, 14, { fill: st ? st[2] : '#fff', stroke: st ? st[1] : COL.line, 'stroke-width': 0.8 });
        txt(g, X + 52 + i * 40, 138, st ? (s === 'LOST' ? 'OK*' : s === 'NND' ? 'NND' : st[0].split(' ')[0]) : '', { 'text-anchor': 'middle', 'font-size': 5.6, fill: st ? st[1] : COL.muted });
      }
      const valid = sm === 'VALID';
      rect(g, X, 154, 214, 40, { fill: valid ? COL.greenBg : COL.redBg, stroke: valid ? COL.green : COL.red });
      txt(g, X + 107, 170, valid ? 'Brake system uses the AEB requests' : 'Brake system ignores the AEB',
          { 'text-anchor': 'middle', 'font-weight': 700, fill: valid ? COL.greenD : COL.red });
      txt(g, X + 107, 184, valid ? 'stream valid; single faults tolerated' : 'safe state for SG1: no automatic braking',
          { 'text-anchor': 'middle', 'font-size': 6.2, fill: COL.muted });
      txt(g, 10, 226, 'Counter 0–15, maximum accepted jump 2 (one lost message). Data ID is part of the CRC, never sent. Any non-OK status counts as an error in the window.',
          { 'font-size': 6.1, fill: COL.muted });
    }
    document.querySelectorAll('[data-e2e]').forEach(b => b.addEventListener('click', () => { act[b.dataset.e2e](); draw(); }));
    reset(); draw();
  })();

  /* ---------------------------------------------------------------- Figure 5.2: FTA calculator */
  (() => {
    const g = $('ftac-dyn');
    if (!g) return;
    function compute() {
      const lc = +$('fta-lc').value, dcc = +$('fta-dcc').value, lr = +$('fta-lr').value, dcr = +$('fta-dcr').value;
      const beta = +$('fta-beta').value, T = +$('fta-t').value, dcm = +$('fta-dcm').value;
      const cu = lc * (1 - dcc), ru = lr * (1 - dcr);
      const indep = (1 - beta) ** 2 * cu * ru * 1e-9 * T, ccf = beta * Math.min(cu, ru), logic = 100 * (1 - dcm), e2e = 0.01;
      return { cu, ru, indep, ccf, logic, e2e, top: indep + ccf + logic + e2e };
    }
    function draw() {
      const r = compute();
      clear(g);
      const X0 = 196, X1 = 548, LO = -8, HI = 3;
      const X = v => X0 + (Math.log10(Math.max(v, 1e-8)) - LO) / (HI - LO) * (X1 - X0);
      const rows = [['Independent pair (camera AND radar)', r.indep, COL.teal, COL.tealBg],
                    ['Common cause (β × smaller channel)', r.ccf, COL.amberD, COL.amberBg],
                    ['Decision element residual', r.logic, COL.ink, COL.navyBg],
                    ['Output path (E2E residual)', r.e2e, COL.muted, COL.grey],
                    ['Total for SG1', r.top, r.top < 100 ? COL.greenD : COL.red, r.top < 100 ? COL.greenBg : COL.redBg]];
      for (let e = LO; e <= HI; e++) {
        const x = X(10 ** e);
        g.appendChild(mk('line', { x1: x, y1: 14, x2: x, y2: 150, stroke: COL.grey, 'stroke-width': 0.8 }));
        txt(g, x, 162, e === 0 ? '1' : '10' + (e < 0 ? '⁻' : '') + '⁰¹²³⁴⁵⁶⁷⁸⁹'[Math.abs(e)], { 'text-anchor': 'middle', 'font-size': 6, fill: COL.muted });
      }
      txt(g, (X0 + X1) / 2, 174, 'rate of violating SG1 (FIT, logarithmic)', { 'text-anchor': 'middle', 'font-size': 6.2, fill: COL.muted });
      rows.forEach(([name, v, c, bg], i) => {
        const y = 18 + i * 26;
        txt(g, 10, y + 10, name, { 'font-size': 6.6, 'font-weight': i === 4 ? 700 : 400 });
        rect(g, X0, y, X(v) - X0, 15, { fill: bg, stroke: c, 'stroke-width': 0.9 });
        txt(g, Math.min(X(v) + 4, X1 - 40), y + 11, fmtFit(v) + ' FIT', { 'font-size': 6.4, fill: c, 'font-weight': 700 });
      });
      const xt = X(100);
      g.appendChild(mk('line', { x1: xt, y1: 10, x2: xt, y2: 150, stroke: COL.red, 'stroke-width': 1, 'stroke-dasharray': '3 2' }));
      txt(g, xt - 3, 9, 'ASIL C target 100 FIT', { 'text-anchor': 'end', 'font-size': 6, fill: COL.red });
      const share = r.top > 0 ? (r.ccf + r.logic) / r.top * 100 : 0;
      txt(g, 10, 186, `Undetected rates: camera ${fmtFit(r.cu)} FIT, radar ${fmtFit(r.ru)} FIT. Common cause and decision element make ${share.toFixed(0)} % of the total.`,
          { 'font-size': 6.4, fill: COL.ink });
    }
    ['fta-lc', 'fta-lr'].forEach(id => Guide.range('#' + id, draw, v => v + ' FIT'));
    ['fta-dcc', 'fta-dcr'].forEach(id => Guide.range('#' + id, draw, v => (v * 100).toFixed(0) + ' %'));
    Guide.range('#fta-beta', draw, v => (v * 100).toFixed(1) + ' %');
    Guide.range('#fta-dcm', draw, v => (v * 100).toFixed(1) + ' %');
    $('fta-t').addEventListener('change', draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 8.1: SOTIF trade-off */
  (() => {
    const g = $('sot-dyn');
    if (!g) return;
    const erfc = x => { // Abramowitz-Stegun 7.1.26 with sign handling, accurate to ~1e-7
      const z = Math.abs(x), t = 1 / (1 + 0.5 * z);
      const r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 +
                t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))));
      return x >= 0 ? r : 2 - r;
    };
    const Q = x => 0.5 * erfc(x / Math.SQRT2);
    const COND = { day: [5.5, 0.97, 'day, dry'], night: [3.5, 0.95, 'night, rain'], nightfix: [5.0, 0.95, 'night, rain, improved'] };
    function draw() {
      const tau = +$('sot-tau').value, radar = $('sot-radar').checked, [mu, prp] = COND[$('sot-cond').value];
      const fa = 1e5 * Q(tau) * (radar ? 0.02 : 1), miss = 1 - Q(tau - mu) * (radar ? prp : 1);
      clear(g);
      // left: distributions
      const X0 = 14, X1 = 296, Y0 = 18, Y1 = 176, S0 = -4, S1 = 9;
      const X = s => X0 + (s - S0) / (S1 - S0) * (X1 - X0), H = 120;
      const pdf = (s, m) => Math.exp(-0.5 * (s - m) ** 2);
      rect(g, X0, Y0, X1 - X0, Y1 - Y0, { fill: '#fff', stroke: COL.line, 'stroke-width': 0.8 });
      const curve = (m, from, to) => { const p = []; for (let s = from; s <= to + 1e-9; s += 0.05) p.push(X(s).toFixed(1) + ',' + (Y1 - H * pdf(s, m)).toFixed(1)); return p; };
      const area = (m, from, to, fill, stroke) => {
        if (to <= from) return;
        const p = curve(m, from, to);
        g.appendChild(mk('path', { d: `M${X(from)},${Y1} L${p.join(' L')} L${X(to)},${Y1} Z`, fill, stroke: 'none', 'fill-opacity': 0.85 }));
      };
      area(0, Math.max(tau, S0), S1, COL.redBg); area(mu, S0, Math.min(tau, S1), COL.amberBg);
      g.appendChild(mk('path', { d: 'M' + curve(0, S0, S1).join(' L'), fill: 'none', stroke: COL.muted, 'stroke-width': 1.1 }));
      g.appendChild(mk('path', { d: 'M' + curve(mu, S0, S1).join(' L'), fill: 'none', stroke: COL.teal, 'stroke-width': 1.3 }));
      g.appendChild(mk('line', { x1: X(tau), y1: Y0, x2: X(tau), y2: Y1, stroke: COL.ink, 'stroke-width': 1.2 }));
      txt(g, X(tau) + 3, Y1 - 5, 'threshold ' + tau.toFixed(1), { 'font-size': 6.4, 'font-weight': 700 });
      txt(g, X(0), Y1 - H - 4, 'irrelevant candidates (10⁵)', { 'text-anchor': 'middle', 'font-size': 6, fill: COL.muted });
      txt(g, X(mu), Y1 - H - 14, 'real pedestrians, ' + COND[$('sot-cond').value][2], { 'text-anchor': 'middle', 'font-size': 6, fill: COL.tealD });
      for (let s = -4; s <= 9; s += 2) txt(g, X(s), Y1 + 9, String(s), { 'text-anchor': 'middle', 'font-size': 6, fill: COL.muted });
      txt(g, (X0 + X1) / 2, Y1 + 19, 'camera score (red: tail above the threshold, amber: pedestrians below it)', { 'text-anchor': 'middle', 'font-size': 6, fill: COL.muted });
      // right: meters
      const MX0 = 340, MX1 = 548;
      txt(g, MX0, 24, 'Unjustified full brakes per 10⁶ km', { 'font-weight': 700, 'font-size': 6.8 });
      const L = v => MX0 + (Math.log10(Math.max(v, 1e-3)) + 3) / 6 * (MX1 - MX0);
      const okFa = fa <= 0.1;
      rect(g, MX0, 32, MX1 - MX0, 18, { fill: COL.grey, stroke: COL.line, 'stroke-width': 0.8 });
      rect(g, MX0, 32, L(fa) - MX0, 18, { fill: okFa ? COL.greenBg : COL.redBg, stroke: okFa ? COL.green : COL.red, 'stroke-width': 0.9 });
      g.appendChild(mk('line', { x1: L(0.1), y1: 28, x2: L(0.1), y2: 54, stroke: COL.red, 'stroke-width': 1, 'stroke-dasharray': '3 2' }));
      [-3, -2, -1, 0, 1, 2, 3].forEach(e => txt(g, L(10 ** e), 62, e === 0 ? '1' : '10' + (e < 0 ? '⁻' : '') + '⁰¹²³'[Math.abs(e)], { 'text-anchor': 'middle', 'font-size': 5.8, fill: COL.muted }));
      txt(g, MX0, 76, (fa < 0.01 ? fa.toFixed(4) : fa < 1 ? fa.toFixed(3) : fa.toFixed(1)) + (okFa ? '  ≤ 0.1: AC1 met' : '  > 0.1: AC1 violated'),
          { 'font-weight': 700, fill: okFa ? COL.greenD : COL.red });
      txt(g, MX0, 110, 'Missed AEB-relevant pedestrians', { 'font-weight': 700, 'font-size': 6.8 });
      const M = v => MX0 + v * (MX1 - MX0), okM = miss <= 0.10;
      rect(g, MX0, 118, MX1 - MX0, 18, { fill: COL.grey, stroke: COL.line, 'stroke-width': 0.8 });
      rect(g, MX0, 118, M(miss) - MX0, 18, { fill: okM ? COL.greenBg : COL.redBg, stroke: okM ? COL.green : COL.red, 'stroke-width': 0.9 });
      g.appendChild(mk('line', { x1: M(0.1), y1: 114, x2: M(0.1), y2: 140, stroke: COL.red, 'stroke-width': 1, 'stroke-dasharray': '3 2' }));
      [0, 0.25, 0.5, 0.75, 1].forEach(v => txt(g, M(v), 148, (v * 100) + ' %', { 'text-anchor': 'middle', 'font-size': 5.8, fill: COL.muted }));
      txt(g, MX0, 162, (miss * 100).toFixed(1) + ' %' + (okM ? '  ≤ 10 %: AC2 met' : '  > 10 %: AC2 not met in this condition'),
          { 'font-weight': 700, fill: okM ? COL.greenD : COL.red });
      txt(g, MX0, 190, radar ? 'Radar confirms 2 % of irrelevant candidates' : 'Camera alone decides', { 'font-size': 6.2, fill: COL.muted });
      txt(g, MX0, 200, radar ? 'and ' + (prp * 100).toFixed(0) + ' % of real pedestrians.' : '(no second channel, no radar misses).', { 'font-size': 6.2, fill: COL.muted });
      txt(g, 14, 222, 'Illustrative model: Gaussian scores, 10⁵ irrelevant candidates per 10⁶ km (numbers.py, section 5).', { 'font-size': 6, fill: COL.muted });
    }
    Guide.range('#sot-tau', draw, v => v.toFixed(1));
    $('sot-radar').addEventListener('change', draw);
    $('sot-cond').addEventListener('change', draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 9.2: TARA calculator */
  (() => {
    const g = $('tara-dyn');
    if (!g) return;
    const F = { time: [0, 1, 4, 17, 19], expert: [0, 3, 6, 8], know: [0, 3, 7, 11], window: [0, 1, 4, 10], equip: [0, 4, 7, 9] };
    const NAMES = { time: 'elapsed time', expert: 'expertise', know: 'knowledge', window: 'window', equip: 'equipment' };
    const KEYS = Object.keys(F);
    const RISK = { Severe: [2, 3, 4, 5], Major: [1, 2, 3, 4], Moderate: [1, 2, 2, 3], Negligible: [1, 1, 1, 1] };
    const FI = ['Very low', 'Low', 'Medium', 'High'];
    // indices into the option lists: [time, expert, know, window, equip], impact; before and after controls
    const PRE = [
      ['Severe', [2, 2, 1, 0, 0], [4, 2, 3, 0, 0]],
      ['Severe', [2, 2, 1, 2, 2], [3, 2, 2, 2, 2]],
      ['Major', [2, 2, 1, 1, 0], [2, 3, 1, 1, 2]],
      ['Major', [1, 1, 1, 1, 0], [2, 2, 3, 1, 0]],
      ['Severe', [2, 2, 1, 0, 0], [4, 3, 3, 0, 0]],
      ['Major', [1, 1, 0, 2, 0], [3, 2, 2, 2, 2]],
    ];
    const feas = v => v <= 13 ? 'High' : v <= 19 ? 'Medium' : v <= 24 ? 'Low' : 'Very low';
    function load() {
      const [imp, before, after] = PRE[+$('tara-preset').value];
      const v = $('tara-after').checked ? after : before;
      KEYS.forEach((k, i) => { $('tara-' + k).selectedIndex = v[i]; });
      $('tara-impact').value = imp;
      draw();
    }
    function draw() {
      clear(g);
      const pts = KEYS.map(k => F[k][$('tara-' + k).selectedIndex]);
      const sum = pts.reduce((a, b) => a + b, 0), fe = feas(sum), imp = $('tara-impact').value;
      const risk = RISK[imp][FI.indexOf(fe)];
      // attack potential bar, 0..50
      const X0 = 14, X1 = 300, X = v => X0 + Math.min(v, 50) / 50 * (X1 - X0);
      txt(g, X0, 14, `Attack potential = ${pts.join(' + ')} = ${sum}`, { 'font-weight': 700, 'font-size': 7 });
      const bands = [[0, 13, 'High', COL.redBg, COL.red], [14, 19, 'Medium', COL.amberBg, COL.amberD], [20, 24, 'Low', COL.navyBg, COL.ink], [25, 50, 'Very low', COL.greenBg, COL.greenD]];
      bands.forEach(([a, b, n, bg, c]) => {
        rect(g, X(a), 52, X(b + 1) - X(a) - 1, 14, { fill: bg, stroke: 'none', rx: 0 });
        txt(g, (X(a) + X(b + 1)) / 2, 62, n, { 'text-anchor': 'middle', 'font-size': 6, fill: c, 'font-weight': fe === n ? 700 : 400 });
      });
      const segC = [COL.teal, COL.violet, COL.amber, COL.ink, COL.red];
      let acc = 0;
      pts.forEach((p, i) => {
        if (p > 0) rect(g, X(acc), 24, X(acc + p) - X(acc), 20, { fill: segC[i], stroke: '#fff', 'stroke-width': 0.8, rx: 0, 'fill-opacity': 0.75 });
        if (p >= 3) txt(g, (X(acc) + X(acc + p)) / 2, 37, NAMES[KEYS[i]].split(' ')[0], { 'text-anchor': 'middle', 'font-size': 5.6, fill: '#fff', 'font-weight': 700 });
        acc += p;
      });
      [0, 10, 20, 30, 40, 50].forEach(v => txt(g, X(v), 76, String(v), { 'text-anchor': 'middle', 'font-size': 5.8, fill: COL.muted }));
      txt(g, X0, 96, `Feasibility: ${fe}.  Impact: ${imp}.  Risk value: ${risk}`, { 'font-weight': 700, 'font-size': 7.2, fill: risk >= 4 ? COL.red : risk === 3 ? COL.amberD : COL.greenD });
      txt(g, X0, 110, risk >= 3 ? 'Typical policy: reduce with controls (or avoid).' : 'Typical policy: may be retained with a recorded claim.',
          { 'font-size': 6.3, fill: COL.muted });
      txt(g, X0, 124, 'Which factor did the controls move? Compare the coloured', { 'font-size': 6.3, fill: COL.muted });
      txt(g, X0, 134, 'segments with and without controls.', { 'font-size': 6.3, fill: COL.muted });
      // matrix
      const MX = 318, MY = 22, CW = 46, CH = 26;
      txt(g, MX + 2 * CW + 40, 12, 'Risk matrix (ISO/SAE 21434 Annex H example)', { 'text-anchor': 'middle', 'font-size': 6.2, fill: COL.muted });
      ['Severe', 'Major', 'Moderate', 'Negligible'].forEach((r, i) => {
        txt(g, MX + 36, MY + i * CH + 16, r, { 'text-anchor': 'end', 'font-size': 6, fill: COL.muted });
        FI.forEach((f, j) => {
          const v = RISK[r][j], on = r === imp && f === fe;
          const bg = v >= 4 ? COL.redBg : v === 3 ? COL.amberBg : COL.greenBg;
          rect(g, MX + 40 + j * CW, MY + i * CH, CW - 2, CH - 2, { fill: bg, stroke: on ? COL.ink : COL.line, 'stroke-width': on ? 2 : 0.6, rx: 2 });
          txt(g, MX + 40 + j * CW + CW / 2 - 1, MY + i * CH + 16, String(v), { 'text-anchor': 'middle', 'font-size': 7, 'font-weight': on ? 700 : 400 });
        });
      });
      FI.forEach((f, j) => txt(g, MX + 40 + j * CW + CW / 2 - 1, MY + 4 * CH + 9, f, { 'text-anchor': 'middle', 'font-size': 5.6, fill: COL.muted }));
      txt(g, MX + 40 + 2 * CW, MY + 4 * CH + 20, 'attack feasibility', { 'text-anchor': 'middle', 'font-size': 5.8, fill: COL.muted });
    }
    $('tara-preset').addEventListener('change', load);
    $('tara-after').addEventListener('change', load);
    KEYS.concat(['impact']).forEach(k => $('tara-' + k).addEventListener('change', draw));
    load();
  })();
});
