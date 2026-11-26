/* Simulation behind the Kalman filter stepper (Figure 8.1). Shared by the page and by node:
   node experiments/kf_check.js prints the same steps as the figure shows.
   One pedestrian walks across the road at 1.4 m/s, 34 m ahead of an ego car driving at 8 m/s.
   A camera (30 fps, bearing + monocular range) and a radar (20 Hz, range + azimuth + range rate)
   measure it at their own times; an EKF in world coordinates fuses the detections in measurement-time order. */
var KFSIM = (function () {
  'use strict';
  var D2R = Math.PI / 180;
  var CFG = {
    vEgo: 8.0, camX: 1.8, radX: 3.6,                    // ego speed [m/s], sensor mounting x [m] (vehicle frame)
    ped0: [34.0, -3.0], pedV: [0.0, 1.4],               // pedestrian start (world) and velocity [m/s]
    camDt: 1 / 30, radDt: 0.05, radT0: 0.012, tEnd: 0.40,
    camSigAz: 0.15 * D2R, camSigRangeRel: 0.08,         // camera: 0.15 deg bearing, 8 % monocular range
    radSigR: 0.25, radSigAz: 1.0 * D2R, radSigRr: 0.10, // radar: 0.25 m, 1 deg, 0.1 m/s
    sigA: 1.0, sigV0: 1.5,                              // process noise (white acceleration) and initial speed sigma
    camDropAfter: 0.15                                  // "camera drops out" scenario
  };
  function rng(seed) { return function () { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }; }
  function gaussGen(r) { return function () { var u = 0; while (u === 0) u = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r()); }; }

  // ---- small matrix helpers (arrays of rows)
  function T(A) { return A[0].map(function (_, j) { return A.map(function (r) { return r[j]; }); }); }
  function mul(A, B) { return A.map(function (r) { return B[0].map(function (_, j) { var s = 0; for (var k = 0; k < r.length; k++) s += r[k] * B[k][j]; return s; }); }); }
  function add(A, B) { return A.map(function (r, i) { return r.map(function (v, j) { return v + B[i][j]; }); }); }
  function sub(A, B) { return A.map(function (r, i) { return r.map(function (v, j) { return v - B[i][j]; }); }); }
  function eye(n) { var I = []; for (var i = 0; i < n; i++) { I.push([]); for (var j = 0; j < n; j++) I[i].push(i === j ? 1 : 0); } return I; }
  function inv(A) {
    var n = A.length, M = A.map(function (r, i) { return r.concat(eye(n)[i]); });
    for (var c = 0; c < n; c++) {
      var p = c; for (var i = c + 1; i < n; i++) if (Math.abs(M[i][c]) > Math.abs(M[p][c])) p = i;
      var t = M[c]; M[c] = M[p]; M[p] = t;
      var d = M[c][c]; for (var j = 0; j < 2 * n; j++) M[c][j] /= d;
      for (var i2 = 0; i2 < n; i2++) if (i2 !== c) { var f = M[i2][c]; for (var j2 = 0; j2 < 2 * n; j2++) M[i2][j2] -= f * M[c][j2]; }
    }
    return M.map(function (r) { return r.slice(n); });
  }
  function col(v) { return v.map(function (x) { return [x]; }); }
  function vec(C) { return C.map(function (r) { return r[0]; }); }
  function wrap(a) { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; }

  function truth(t) { return [CFG.ped0[0] + CFG.pedV[0] * t, CFG.ped0[1] + CFG.pedV[1] * t]; }
  function sensorPos(t, sx) { return [CFG.vEgo * t + sx, 0]; }

  // measurement models: z = h(x); camera [azimuth, range], radar [range, azimuth, range rate]
  function hCam(x, t) {
    var s = sensorPos(t, CFG.camX), dx = x[0] - s[0], dy = x[1] - s[1], r = Math.hypot(dx, dy);
    return { z: [Math.atan2(dy, dx), r], H: [[-dy / (r * r), dx / (r * r), 0, 0], [dx / r, dy / r, 0, 0]],
             R: [[CFG.camSigAz * CFG.camSigAz, 0], [0, Math.pow(CFG.camSigRangeRel * r, 2)]], ang: [0] };
  }
  function hRad(x, t) {
    var s = sensorPos(t, CFG.radX), dx = x[0] - s[0], dy = x[1] - s[1], r = Math.hypot(dx, dy);
    var ux = x[2] - CFG.vEgo, uy = x[3], c = ux * dy - uy * dx;
    return { z: [r, Math.atan2(dy, dx), (dx * ux + dy * uy) / r],
             H: [[dx / r, dy / r, 0, 0], [-dy / (r * r), dx / (r * r), 0, 0], [dy * c / (r * r * r), -dx * c / (r * r * r), dx / r, dy / r]],
             R: [[CFG.radSigR * CFG.radSigR, 0, 0], [0, CFG.radSigAz * CFG.radSigAz, 0], [0, 0, CFG.radSigRr * CFG.radSigRr]], ang: [1] };
  }

  function events(scenario) {
    var ev = [], t;
    if (scenario !== 'radar') for (t = 0; t <= CFG.tEnd + 1e-9; t += CFG.camDt)
      if (!(scenario === 'drop' && t > CFG.camDropAfter)) ev.push({ t: t, s: 'cam' });
    if (scenario !== 'camera') for (t = CFG.radT0; t <= CFG.tEnd + 1e-9; t += CFG.radDt) ev.push({ t: t, s: 'rad' });
    ev.sort(function (a, b) { return a.t - b.t; });
    return ev;
  }

  // simulate measurements (same noise for every scenario: one generator per sensor)
  function measure(ev) {
    var gc = gaussGen(rng(20261030)), gr = gaussGen(rng(77)), out = {};
    var t, k;
    for (k = 0, t = 0; t <= CFG.tEnd + 1e-9; t += CFG.camDt, k++) {
      var p = truth(t), s = sensorPos(t, CFG.camX), dx = p[0] - s[0], dy = p[1] - s[1], r = Math.hypot(dx, dy);
      out['cam' + k] = [Math.atan2(dy, dx) + CFG.camSigAz * gc(), r * (1 + CFG.camSigRangeRel * gc())];
    }
    for (k = 0, t = CFG.radT0; t <= CFG.tEnd + 1e-9; t += CFG.radDt, k++) {
      var p2 = truth(t), s2 = sensorPos(t, CFG.radX), ex = p2[0] - s2[0], ey = p2[1] - s2[1], r2 = Math.hypot(ex, ey);
      var rr = (ex * (CFG.pedV[0] - CFG.vEgo) + ey * CFG.pedV[1]) / r2;
      out['rad' + k] = [r2 + CFG.radSigR * gr(), Math.atan2(ey, ex) + CFG.radSigAz * gr(), rr + CFG.radSigRr * gr()];
    }
    ev.forEach(function (e) { var idx = Math.round(((e.t - (e.s === 'cam' ? 0 : CFG.radT0)) / (e.s === 'cam' ? CFG.camDt : CFG.radDt))); e.z = out[e.s + idx]; });
    return ev;
  }

  function initFrom(e) {
    // inverse measurement model: position from the first detection, speed unknown (0 +- sigV0)
    var s = sensorPos(e.t, e.s === 'cam' ? CFG.camX : CFG.radX), az, r, sr, sa;
    if (e.s === 'cam') { az = e.z[0]; r = e.z[1]; sa = CFG.camSigAz; sr = CFG.camSigRangeRel * r; }
    else { r = e.z[0]; az = e.z[1]; sa = CFG.radSigAz; sr = CFG.radSigR; }
    var c = Math.cos(az), sn = Math.sin(az);
    var J = [[c, -r * sn], [sn, r * c]], Rp = mul(mul(J, [[sr * sr, 0], [0, sa * sa]]), T(J));
    var v = CFG.sigV0 * CFG.sigV0;
    return { x: [s[0] + r * c, s[1] + r * sn, 0, 0],
             P: [[Rp[0][0], Rp[0][1], 0, 0], [Rp[1][0], Rp[1][1], 0, 0], [0, 0, v, 0], [0, 0, 0, v]] };
  }

  function predict(x, P, dt) {
    var F = [[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]], q = CFG.sigA * CFG.sigA;
    var a = dt * dt * dt * dt / 4, b = dt * dt * dt / 2, c = dt * dt;  // discrete white-noise acceleration
    var Q = [[a * q, 0, b * q, 0], [0, a * q, 0, b * q], [b * q, 0, c * q, 0], [0, b * q, 0, c * q]];
    return { x: vec(mul(F, col(x))), P: add(mul(mul(F, P), T(F)), Q) };
  }

  function update(x, P, e) {
    var m = e.s === 'cam' ? hCam(x, e.t) : hRad(x, e.t);
    var y = e.z.map(function (v, i) { return v - m.z[i]; });
    m.ang.forEach(function (i) { y[i] = wrap(y[i]); });
    var S = add(mul(mul(m.H, P), T(m.H)), m.R), Si = inv(S), K = mul(mul(P, T(m.H)), Si);
    var xn = x.map(function (v, i) { return v + vec(mul(K, col(y)))[i]; });
    var IKH = sub(eye(4), mul(K, m.H));
    var Pn = add(mul(mul(IKH, P), T(IKH)), mul(mul(K, m.R), T(K)));    // Joseph form
    var nis = vec(mul([y], mul(Si, col(y))))[0];
    return { x: xn, P: Pn, nis: nis, y: y, S: S };
  }

  // decompose a 2x2 position covariance into sigmas along / across the line of sight from the ego car
  function losSigmas(x, P, t) {
    var s = sensorPos(t, CFG.camX), dx = x[0] - s[0], dy = x[1] - s[1], r = Math.hypot(dx, dy), u = [dx / r, dy / r], n = [-u[1], u[0]];
    var q = function (a) { return Math.sqrt(a[0] * a[0] * P[0][0] + 2 * a[0] * a[1] * P[0][1] + a[1] * a[1] * P[1][1]); };
    return { along: q(u), across: q(n) };
  }

  function run(scenario, keep) {
    var ev = measure(events(scenario)).filter(keep || function () { return true; }), steps = [], st = null, tPrev = 0;
    ev.forEach(function (e) {
      var rec = { t: e.t, s: e.s, z: e.z, truth: truth(e.t), egoX: CFG.vEgo * e.t };
      if (!st) {
        st = initFrom(e); rec.init = true; rec.prior = null;
      } else {
        var pr = predict(st.x, st.P, e.t - tPrev);
        rec.prior = { x: pr.x, P: pr.P, los: losSigmas(pr.x, pr.P, e.t) };
        var up = update(pr.x, pr.P, e);
        st = { x: up.x, P: up.P }; rec.nis = up.nis;
      }
      // measurement as a position with covariance (for drawing)
      var sx = sensorPos(e.t, e.s === 'cam' ? CFG.camX : CFG.radX), az = e.s === 'cam' ? e.z[0] : e.z[1], r = e.s === 'cam' ? e.z[1] : e.z[0];
      var sr = e.s === 'cam' ? CFG.camSigRangeRel * r : CFG.radSigR, sa = e.s === 'cam' ? CFG.camSigAz : CFG.radSigAz;
      var c = Math.cos(az), sn = Math.sin(az), J = [[c, -r * sn], [sn, r * c]];
      rec.meas = { p: [sx[0] + r * c, sx[1] + r * sn], P: mul(mul(J, [[sr * sr, 0], [0, sa * sa]]), T(J)) };
      rec.post = { x: st.x.slice(), P: st.P.map(function (r) { return r.slice(); }), los: losSigmas(st.x, st.P, e.t) };
      tPrev = e.t; steps.push(rec);
    });
    return steps;
  }

  return { CFG: CFG, run: run, events: events };
})();
if (typeof module !== 'undefined') module.exports = KFSIM;
