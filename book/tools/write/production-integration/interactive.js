/* Interactive figures of ch/production-integration.html:
   Figure 3.2 start-up critical path, Figure 5.3 flash-time calculator, Figure 7.3 A/B update with failure injection,
   Figure 12.2 leak detection in a soak test.
   The models are plain functions so that experiments/check_interactive.js can run them in node and check the numbers
   quoted in the text. */
var ProdModels = (function () {
  /* ---------------------------------------------------------------- Figure 3.2: start-up dependency graph */
  function startup(o) {
    o = o || {};
    const N = [
      { id: 'rom', label: 'Boot ROM, verify bootloader', d: 60, deps: [] },
      { id: 'bl', label: 'Bootloader: DDR, load images', d: 350, deps: ['rom'] },
      { id: 'hyp', label: 'Hypervisor', d: 120, deps: ['bl'] },
      { id: 'kern', label: 'OS kernel and core drivers', d: 450, deps: ['hyp'] },
      { id: 'mcu', label: 'Safety MCU start-up (Classic)', d: 180, deps: [] },
      { id: 'can', label: 'Gear signal via MCU and SPI', d: 120, deps: ['mcu', 'kern'] },
      { id: 'stor', label: o.verity ? 'Mount rootfs, verify all of it' : 'Mount rootfs (verity on demand)', d: o.verity ? 1400 : 150, deps: ['kern'] },
      { id: 'cal', label: 'Load camera calibration', d: 40, deps: o.calboot ? ['kern'] : ['stor'] },
      { id: 'ser', label: 'Camera link lock, sensor init', d: 400, deps: o.early ? ['bl'] : ['kern'] },
      { id: 'disp', label: 'Display pipeline', d: 250, deps: ['kern'] },
      { id: 'log', label: 'Logging daemon, network config', d: 650, deps: ['stor'] },
      { id: 'app', label: 'Rear-view application start', d: 200, deps: ['cal', 'ser', 'disp', 'can'].concat(o.logdep ? ['log'] : []) },
      { id: 'first', label: 'First frame on the display', d: 70, deps: ['app'] },
    ];
    const by = {};
    N.forEach(n => { by[n.id] = n; });
    N.forEach(n => {
      n.s = n.deps.length ? Math.max(...n.deps.map(d => by[d].f)) : 0;
      n.f = n.s + n.d;
    });
    const crit = new Set();
    let cur = by.first;
    while (cur) {
      crit.add(cur.id);
      if (!cur.deps.length) break;
      cur = cur.deps.map(d => by[d]).reduce((a, b) => (b.f > a.f ? b : a));
    }
    N.forEach(n => { n.crit = crit.has(n.id); });
    return { nodes: N, total: by.first.f, path: N.filter(n => n.crit).map(n => n.id) };
  }

  /* ---------------------------------------------------------------- Figure 5.3: flash time */
  const LINKS = {
    can500: { kind: 'can', name: 'CAN 500 kbit/s', cf: 231e-6, small: 231e-6, ffData: 6, cfData: 7, maxMsg: 4095 },
    canfd2: { kind: 'can', name: 'CAN FD 500 kbit/s / 2 Mbit/s', cf: 345e-6, small: 108e-6, ffData: 62, cfData: 63, maxMsg: 4095 },
    canfd5: { kind: 'can', name: 'CAN FD 500 kbit/s / 5 Mbit/s', cf: 178e-6, small: 79e-6, ffData: 62, cfData: 63, maxMsg: 4095 },
    doip100: { kind: 'eth', name: 'DoIP 100BASE-T1', rate: 100e6 },
    doip1000: { kind: 'eth', name: 'DoIP 1000BASE-T1', rate: 1000e6 },
  };
  const MEM = {
    mcu: { name: 'MCU internal flash', erase: 1.0, prog: 0.5, verify: 20 },
    soc: { name: 'SoC storage (UFS/eMMC)', erase: 0, prog: 40, verify: 300 },
  };
  function flash(p) {
    const L = LINKS[p.link], M = MEM[p.mem];
    const bytes = p.sizeMB * 1048576;
    let blk = p.blk;
    if (L.kind === 'can') blk = Math.min(blk, L.maxMsg - 2);
    const nBlk = Math.ceil(bytes / blk);
    let tTrans;
    if (L.kind === 'can') {
      const msg = blk + 2;
      const nCF = Math.ceil(Math.max(0, msg - L.ffData) / L.cfData);
      const nFC = 1 + (p.bs > 0 ? Math.floor(Math.max(0, nCF - 1) / p.bs) : 0);
      const turn = 0.5e-3;                         // receiver's reaction before it sends a flow control frame
      tTrans = L.small + nFC * (L.small + turn) + nCF * Math.max(L.cf, p.stmin * 1e-3);
    } else {
      const doip = blk + 2 + 8 + 4;               // UDS SID + counter, DoIP header, source and target address
      const seg = Math.ceil(doip / 1460);
      tTrans = (doip + seg * 78) * 8 / L.rate + 0.1e-3;
    }
    const tResp = L.kind === 'can' ? L.small + 1.0e-3 : 1.0e-3;      // response frame + tester and ECU handling
    const tProg = blk / (M.prog * 1048576);
    const perBlk = (p.pipe ? Math.max(tTrans, tProg) : tTrans + tProg) + tResp;
    const fixed = 4.0;                               // sessions, security, reset into the bootloader and out again
    const erase = M.erase > 0 ? p.sizeMB / M.erase : 0;
    const verify = p.sizeMB / M.verify;
    const transfer = nBlk * (tTrans + tResp);
    const progVisible = nBlk * perBlk - transfer;    // programming time not hidden behind the transfer
    const total = fixed + erase + nBlk * perBlk + verify;
    const net = bytes / (nBlk * tTrans);             // payload rate on the link while a block is moving
    return { blk, nBlk, tTrans, tProg, perBlk, fixed, erase, verify, transfer, prog: Math.max(0, progVisible), total, net,
             linkName: L.name, memName: M.name };
  }

  /* ---------------------------------------------------------------- Figure 7.3: A/B update */
  function ab(fail) {
    const F = [];
    const st = { A: { v: '4.11', s: 'running' }, B: { v: '4.10', s: 'standby' }, active: 'A', trial: 0, count: 0, limit: 3 };
    const snap = (title, text, kind) => F.push({ title, text, kind: kind || 'ok', A: Object.assign({}, st.A), B: Object.assign({}, st.B),
                                                 active: st.active, trial: st.trial, count: st.count, limit: st.limit });
    snap('Running 4.11 from slot A',
      'The ECU runs version 4.11 from slot A. Slot B holds the previous version 4.10, kept as a fallback since the last update. The update client has been told by the backend that 4.12 is available for this vehicle.');
    if (fail === 'sig') {
      st.B.s = 'standby';
      snap('Download and verify: signature invalid',
        'The package is downloaded into a staging area and its signature and hash are checked against the OEM key before a single byte is written to a slot. Here the check fails (a corrupted or tampered package). The package is discarded, an event is reported to the backend, and nothing on the ECU has changed: slot A keeps running.', 'bad');
      snap('Result: no change, retry later', 'The campaign marks this vehicle as failed with a reason code; the backend can offer the package again. Verification before installation is why a bad download can never brick the ECU.', 'ok');
      return F;
    }
    snap('Download and verify the package',
      'The package (often a delta against the installed version, to save bandwidth) is downloaded in the background while the car is used. Its signature and hash are checked against the OEM key, and the dependencies are checked: does 4.12 need a matching version of the MCU software or of another ECU?');
    st.B = { v: '4.12', s: 'writing' };
    if (fail === 'pwr-install') {
      snap('Install into slot B: power lost',
        'Installation writes 4.12 into the inactive slot B while A keeps running. Halfway through, the supply is cut (battery disconnected in a workshop, or a long crank). Slot B is now half written.', 'bad');
      st.B = { v: '4.12?', s: 'invalid' };
      snap('Next power-on: A boots as before',
        'The boot target was never changed, so the bootloader starts slot A as usual. The update client finds slot B incomplete (its hash does not match), marks it invalid and restarts the installation from the stored package. The driver noticed nothing.', 'ok');
      return F;
    }
    snap('Install into slot B (inactive)',
      'The new image is written into slot B while the function keeps running from slot A, with a lower priority so that the camera pipeline does not drop frames. Afterwards slot B is read back and its hash compared with the manifest.');
    st.B.s = 'ready'; st.trial = 1; st.count = 0;
    snap('Mark B as trial boot target',
      'The update client sets the boot target to B but only as a trial: an "upgrade available" flag is set and the boot counter is cleared. Slot A is not touched. Activation usually waits for a safe moment: vehicle parked, ignition off, or the driver accepts on the screen.');
    st.count = 1; st.active = 'B'; st.B.s = 'trial'; st.A.s = 'fallback';
    if (fail === 'boot') {
      st.B.s = 'crashing';
      snap('Reboot: B fails to boot',
        'The bootloader sees the trial flag, increments the boot counter to 1 and starts slot B. The new kernel hangs during start-up (a driver incompatible with this hardware revision), the watchdog is not served and resets the SoC.', 'bad');
      st.count = 2;
      snap('Second and third attempt',
        'On each reset the bootloader increments the counter and tries B again: 2, then 3. Both attempts fail the same way. A transient fault would have had its chance here.', 'bad');
      st.count = 3; st.active = 'A'; st.A.s = 'running'; st.B.s = 'bad'; st.trial = 0;
      snap('Counter reaches the limit: roll back to A',
        'With the counter at the limit of 3 the bootloader runs its alternative boot command: it switches the target back to A and boots 4.11. The update client reports a failed update with the reason "boot limit reached"; a diagnostic event records it. The vehicle lost perhaps half a minute, not its camera.', 'ok');
      return F;
    }
    snap('Reboot into B (count 1)',
      'At the next activation the bootloader sees the trial flag, increments the boot counter to 1 and starts slot B. Each boot stage verifies the next one\'s signature, exactly as for slot A.');
    if (fail === 'health') {
      st.B.s = 'unhealthy';
      snap('Health check fails',
        'B boots, but within the health-check window the camera service cannot open its streams (the new version expects a different calibration format). Health management reports the failure to the update client instead of committing.', 'bad');
      st.active = 'A'; st.A.s = 'running'; st.B.s = 'bad'; st.trial = 0; st.count = 0;
      snap('Rollback: target back to A, reboot',
        'The update client sets the boot target back to A and reboots. 4.11 runs again, the failure with its logs is uploaded, and the campaign stops for this vehicle type until the fault is understood. Rollback works because A was never overwritten and the user data was not migrated irreversibly.', 'ok');
      return F;
    }
    if (fail === 'pwr-commit') {
      snap('Power lost before commit',
        'B booted and its services came up, but the ignition was switched off before the health check finished and before the commit. The trial flag is still set.', 'bad');
      st.count = 2;
      snap('Next power-on: B again (count 2)',
        'The bootloader sees the trial flag, increments the counter to 2 (below the limit of 3) and boots B again. This time the health check completes. Counting boots rather than failing at the first interruption is what makes the scheme tolerant of ordinary interruptions.', 'ok');
    } else {
      snap('Health check passes',
        'Within the health-check window all supervised services report alive, the camera streams run, diagnostics answer and the communication with the MCU is up. Some systems also wait for one complete drive cycle before committing.', 'ok');
    }
    st.B.s = 'running'; st.trial = 0; st.count = 0;
    snap('Commit: B is the new good slot',
      'The update client clears the trial flag and the counter: B is now the confirmed boot target. Slot A with 4.11 stays as the fallback until the next update overwrites it. The new software version is reported to the backend and visible in the version DIDs.', 'ok');
    return F;
  }

  /* ---------------------------------------------------------------- Figure 12.2: leak detection */
  function rng(seed) {
    let s = seed >>> 0;
    return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  }
  function leak(p) {
    const r = rng(p.seed || 7);
    const gauss = () => { let u = 0; while (u === 0) u = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r()); };
    const n = Math.max(3, Math.floor(p.hours * 60 / p.interval) + 1);
    const t = [], y = [];
    for (let i = 0; i < n; i++) {
      const h = i * p.interval / 60;
      t.push(h);
      y.push(512 + p.rate / 1024 * h + p.sigma * gauss());
    }
    const tm = t.reduce((a, b) => a + b) / n, ym = y.reduce((a, b) => a + b) / n;
    let sxx = 0, sxy = 0;
    for (let i = 0; i < n; i++) { sxx += (t[i] - tm) ** 2; sxy += (t[i] - tm) * (y[i] - ym); }
    const b = sxy / sxx, a = ym - b * tm;
    let sse = 0;
    for (let i = 0; i < n; i++) sse += (y[i] - a - b * t[i]) ** 2;
    const se = Math.sqrt(sse / (n - 2) / sxx);
    const lo = b - 1.96 * se, hi = b + 1.96 * se;
    // smallest leak this test could detect reliably: about (1.96 + 1.64) standard errors (95 % confidence, 95 % power)
    const seTheory = p.sigma / Math.sqrt(sxx);
    return { t, y, a, b, se, lo, hi, n, detect: lo > 0, mdl: 3.6 * seTheory * 1024 };
  }
  return { startup, flash, ab, leak, LINKS, MEM };
})();
if (typeof module !== 'undefined') module.exports = ProdModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif', MONO = 'ui-monospace, Menlo, Consolas, monospace';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (t != null) n.textContent = t; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', grey: '#f3f6f9', teal: '#0f8b8d', tealD: '#0b6466', tealBg: '#e9f5f5',
                red: '#c4473a', redBg: '#fbeceb', green: '#3f8f4a', greenD: '#2f6e37', greenBg: '#f1f6ee', amber: '#d48a1e', amberD: '#9a5c08',
                amberBg: '#fdf4e6', violet: '#6a55c2', violetBg: '#efecfa', navyBg: '#eaf0f8' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: h, rx: 2 }, o || {})));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.muted, 'stroke-width': 0.8 }, o || {})));
  const circ = (g, cx, cy, r, o) => g.appendChild(mk('circle', Object.assign({ cx, cy, r }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const val = id => { const e = $(id); return e ? (e.type === 'checkbox' ? e.checked : e.value) : null; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const secs = v => v < 1 ? (v * 1000).toFixed(0) + ' ms' : v < 120 ? v.toFixed(1) + ' s' : (v / 60).toFixed(1) + ' min';

  /* ---------------------------------------------------------------- Figure 3.2 */
  (() => {
    const g = $('boot-dyn');
    if (!g) return;
    function draw() {
      const r = ProdModels.startup({ verity: val('boot-verity'), logdep: val('boot-log'), early: val('boot-early'), calboot: val('boot-cal') });
      clear(g);
      const x0 = 150, x1 = 590, T = 3500, X = t => x0 + t / T * (x1 - x0), rh = 12, y0 = 18;
      r.nodes.forEach((n, i) => {
        const y = y0 + i * (rh + 4);
        txt(g, x0 - 6, y + 8.6, n.label, { 'text-anchor': 'end', 'font-size': 6, fill: n.crit ? COL.red : COL.ink, 'font-weight': n.crit ? 700 : 400 });
        line(g, x0, y + rh / 2, x1, y + rh / 2, { stroke: COL.line, 'stroke-width': 0.4, 'stroke-dasharray': '1 2' });
        rect(g, X(n.s), y, X(n.f) - X(n.s), rh, { fill: n.crit ? COL.redBg : COL.tealBg, stroke: n.crit ? COL.red : COL.teal, 'stroke-width': n.crit ? 1.1 : 0.7 });
        txt(g, X(n.f) + 3, y + 8.4, n.d + ' ms', { 'font-size': 5.4, fill: COL.muted });
      });
      const yb = y0 + r.nodes.length * (rh + 4) + 2;
      line(g, x0, yb, x1, yb, { stroke: COL.muted });
      for (let t = 0; t <= T; t += 500) {
        line(g, X(t), yb - 2, X(t), yb + 2, { stroke: COL.muted });
        txt(g, X(t), yb + 9, (t / 1000).toFixed(1) + ' s', { 'text-anchor': 'middle', 'font-size': 5.6, fill: COL.muted });
      }
      line(g, X(2000), 10, X(2000), yb, { stroke: COL.red, 'stroke-dasharray': '3 2', 'stroke-width': 1 });
      txt(g, X(2000) + 3, 12, 'requirement 2.0 s', { 'font-size': 5.8, fill: COL.red, 'font-weight': 700 });
      const ok = r.total <= 2000;
      $('boot-read').innerHTML = '<b>First frame after ' + (r.total / 1000).toFixed(2) + ' s</b> ' +
        (ok ? '(meets the 2.0 s requirement, ' + (2000 - r.total) + ' ms margin). ' : '(<b style="color:#c4473a">misses the 2.0 s requirement by ' + (r.total - 2000) + ' ms</b>). ') +
        'Critical path (red): ' + r.nodes.filter(n => n.crit).map(n => n.label).join(' → ') + '.';
    }
    on(['boot-verity', 'boot-log', 'boot-early', 'boot-cal'], draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 5.3 */
  (() => {
    const g = $('flash-dyn');
    if (!g) return;
    const SIZES = [0.25, 0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048];
    const BLKS = [256, 1024, 4093, 16384, 65536, 1048576];
    function draw() {
      const link = val('fl-link'), can = link.startsWith('can');
      const p = { sizeMB: SIZES[+val('fl-size')], link, blk: BLKS[+val('fl-blk')], stmin: +val('fl-stmin'), bs: 0,
                  mem: val('fl-mem'), pipe: val('fl-pipe') };
      out('fl-size', p.sizeMB >= 1 ? p.sizeMB + ' MB' : p.sizeMB * 1024 + ' KB');
      out('fl-blk', p.blk >= 1048576 ? '1 MB' : p.blk >= 1024 ? Math.round(p.blk / 1024) + ' KB' + (p.blk === 4093 ? ' (4093 B)' : '') : p.blk + ' B');
      out('fl-stmin', can ? p.stmin + ' ms' : 'n/a');
      $('fl-stmin').disabled = !can;
      const r = ProdModels.flash(p);
      clear(g);
      const parts = [['fixed steps', r.fixed, COL.grey, COL.line], ['erase', r.erase, COL.amberBg, COL.amber],
                     ['transfer', r.transfer, COL.tealBg, COL.teal], ['programming (not hidden)', r.prog, COL.violetBg, COL.violet],
                     ['verify', r.verify, COL.greenBg, COL.green]];
      const x0 = 14, W = 572, sc = W / r.total;
      let x = x0;
      parts.forEach(([n, v, f, s]) => { if (v > 0) { rect(g, x, 16, v * sc, 26, { fill: f, stroke: s, 'stroke-width': 0.8, rx: 0 }); x += v * sc; } });
      txt(g, x0, 10, 'Total ' + secs(r.total) + ' for ' + (p.sizeMB >= 1 ? p.sizeMB + ' MB' : p.sizeMB * 1024 + ' KB') + ' over ' + r.linkName + ' into ' + r.memName,
        { 'font-weight': 700, 'font-size': 6.6 });
      let lx = x0;
      parts.forEach(([n, v, f, s]) => {
        rect(g, lx, 52, 8, 8, { fill: f, stroke: s, 'stroke-width': 0.8 });
        const label = n + ' ' + secs(v) + ' (' + Math.round(v / r.total * 100) + ' %)';
        txt(g, lx + 11, 58.5, label, { 'font-size': 5.8 });
        lx += 18 + label.length * 3.05;
      });
      const big = parts.slice(1).reduce((a, b) => (b[1] > a[1] ? b : a));
      $('fl-read').innerHTML = r.nBlk + ' blocks of ' + r.blk + ' bytes; each block needs ' + secs(r.tTrans) + ' on the link and ' +
        secs(r.tProg) + ' to program. Payload rate on the link while a block moves: <b>' + (r.net / 1024 >= 1024 ? (r.net / 1048576).toFixed(1) + ' MB/s' : (r.net / 1024).toFixed(1) + ' KB/s') +
        '</b>. The largest share is <b>' + big[0] + '</b>' + (big[0] === 'transfer' && can && p.stmin > 0 ? ': with STmin set, the receiver throttles the sender.' :
        big[0] === 'transfer' ? ': the link is the bottleneck, so a faster bus or a gateway closer to the ECU helps most.' :
        big[0].startsWith('programming') ? ': the memory, not the link, limits the speed; programming one block while the next arrives hides most of it.' :
        big[0] === 'erase' ? ': erase happens before any data moves; erasing sector by sector during the download can hide it.' : '.');
    }
    on(['fl-size', 'fl-link', 'fl-blk', 'fl-stmin', 'fl-mem', 'fl-pipe'], draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 7.3 */
  (() => {
    const g = $('ab-dyn');
    if (!g) return;
    let i = 0, frames = [];
    const SC = { running: [COL.greenBg, COL.green], standby: [COL.grey, COL.line], fallback: [COL.grey, COL.line], writing: [COL.amberBg, COL.amber],
                 ready: [COL.navyBg, COL.ink], trial: [COL.amberBg, COL.amber], crashing: [COL.redBg, COL.red], unhealthy: [COL.redBg, COL.red],
                 bad: [COL.redBg, COL.red], invalid: [COL.redBg, COL.red] };
    function slot(x, name, s, active) {
      const [f, k] = SC[s.s] || [COL.grey, COL.line];
      rect(g, x, 22, 150, 62, { fill: f, stroke: k, 'stroke-width': active ? 1.8 : 0.9, rx: 5 });
      txt(g, x + 8, 36, 'Slot ' + name, { 'font-weight': 700, 'font-size': 7.4 });
      txt(g, x + 8, 52, 'version ' + s.v, { 'font-size': 6.6, 'font-family': MONO });
      txt(g, x + 8, 66, 'state: ' + s.s, { 'font-size': 6.6, fill: k === COL.line ? COL.muted : k, 'font-weight': 700 });
      if (active) txt(g, x + 142, 36, 'boot target', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.ink, 'font-weight': 700 });
    }
    function draw() {
      frames = ProdModels.ab(val('ab-fail'));
      i = Math.max(0, Math.min(i, frames.length - 1));
      const fr = frames[i];
      clear(g);
      txt(g, 14, 12, 'Step ' + (i + 1) + ' of ' + frames.length + ': ' + fr.title, { 'font-weight': 700, 'font-size': 7, fill: fr.kind === 'bad' ? COL.red : COL.ink });
      slot(14, 'A', fr.A, fr.active === 'A');
      slot(184, 'B', fr.B, fr.active === 'B');
      rect(g, 360, 22, 226, 62, { fill: '#fff', stroke: COL.line, rx: 5 });
      txt(g, 368, 36, 'Bootloader environment', { 'font-weight': 700, 'font-size': 6.8 });
      const env = [['boot_target', fr.active], ['upgrade_available', fr.trial], ['bootcount', fr.count], ['bootlimit', fr.limit]];
      env.forEach(([k, v], j) => {
        txt(g, 368, 50 + j * 9, k, { 'font-family': MONO, 'font-size': 6 });
        txt(g, 480, 50 + j * 9, String(v), { 'font-family': MONO, 'font-size': 6, 'font-weight': 700 });
      });
      for (let j = 0; j < frames.length; j++) {
        circ(g, 20 + j * 14, 96, 4, { fill: j === i ? (frames[j].kind === 'bad' ? COL.red : COL.teal) : j < i ? COL.line : '#fff',
                                       stroke: frames[j].kind === 'bad' ? COL.red : COL.muted, 'stroke-width': 0.7 });
      }
      $('ab-read').textContent = fr.text;
      $('ab-prev').disabled = i === 0;
      $('ab-next').disabled = i === frames.length - 1;
    }
    $('ab-prev').addEventListener('click', () => { i--; draw(); });
    $('ab-next').addEventListener('click', () => { i++; draw(); });
    $('ab-fail').addEventListener('change', () => { i = 0; draw(); });
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 12.2 */
  (() => {
    const g = $('leak-dyn');
    if (!g) return;
    const HOURS = [1, 2, 4, 8, 12, 24, 48, 72, 168, 500];
    function draw() {
      const p = { rate: +val('lk-rate'), sigma: +val('lk-sigma'), hours: HOURS[+val('lk-hours')], interval: 1, seed: 11 };
      out('lk-rate', p.rate + ' KB/h'); out('lk-sigma', p.sigma + ' MB'); out('lk-hours', p.hours + ' h');
      const r = ProdModels.leak(p);
      clear(g);
      const x0 = 46, x1 = 586, y0 = 14, y1 = 150;
      const ymin = Math.min(...r.y), ymax = Math.max(...r.y), pad = (ymax - ymin) * 0.08 + 0.1;
      const X = t => x0 + t / p.hours * (x1 - x0), Y = v => y1 - (v - ymin + pad) / (ymax - ymin + 2 * pad) * (y1 - y0);
      line(g, x0, y1, x1, y1); line(g, x0, y0, x0, y1);
      for (let k = 0; k <= 4; k++) {
        const v = ymin - pad + k / 4 * (ymax - ymin + 2 * pad);
        txt(g, x0 - 4, Y(v) + 2, v.toFixed(1), { 'text-anchor': 'end', 'font-size': 5.4, fill: COL.muted });
        line(g, x0, Y(v), x1, Y(v), { stroke: COL.line, 'stroke-width': 0.3 });
      }
      for (let k = 0; k <= 4; k++) txt(g, X(k / 4 * p.hours), y1 + 9, (k / 4 * p.hours).toFixed(p.hours < 8 ? 1 : 0) + ' h', { 'text-anchor': 'middle', 'font-size': 5.4, fill: COL.muted });
      txt(g, x0 - 34, y0 - 4, 'RSS (MB)', { 'font-size': 5.6, fill: COL.muted });
      const step = Math.max(1, Math.floor(r.n / 400));
      for (let k = 0; k < r.n; k += step) circ(g, X(r.t[k]), Y(r.y[k]), 0.9, { fill: COL.teal, opacity: 0.6 });
      line(g, X(0), Y(r.a), X(p.hours), Y(r.a + r.b * p.hours), { stroke: r.detect ? COL.red : COL.ink, 'stroke-width': 1.4 });
      const kb = v => (v * 1024).toFixed(1);
      $('leak-read').innerHTML = 'Fitted slope <b>' + kb(r.b) + ' KB/h</b>, 95 % interval ' + kb(r.lo) + ' to ' + kb(r.hi) + ' KB/h from ' + r.n +
        ' samples. ' + (r.detect ? '<b style="color:#c4473a">Leak detected</b>: the interval excludes zero.' : '<b>No leak can be claimed</b>: the interval includes zero.') +
        ' Smallest leak this test finds reliably: about <b>' + r.mdl.toFixed(r.mdl < 10 ? 1 : 0) + ' KB/h</b>.';
    }
    on(['lk-rate', 'lk-sigma', 'lk-hours'], draw);
    draw();
  })();
});
