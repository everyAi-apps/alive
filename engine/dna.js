/*! dna.js - play Alive motion DNA recipes live, at any intensity, on any rigged SVG/DOM character.
 * MIT License. Part of the "alive" animation skill. No dependencies.
 *
 * Same maths as tools/dna.py, so a recipe looks the same exported or played live:
 *   travel x intensity^1.2, angles x intensity^0.9, squash x intensity^0.6, duration x (1 + time*(i-1)).
 * Plus what only a live player can do:
 *   - lookAt(x, y): head and eyes turn toward a point (a touch, a button) on a damped spring
 *   - intensity can come from app state (streak length, how good the result was): one recipe,
 *     a whole range of reactions
 *   - reduced motion: travel and spins drop out, small gestures stay (prefers-reduced-motion)
 *
 *   const ch = AliveDNA.character(svgRoot, rig)        // rig = rig.json (parts, pivots, parents)
 *   ch.play(recipe, { intensity: 0.7, dir: 1 }).then(() => ...)
 *   ch.lookAt(x, y)                                     // artboard coordinates, or null to stop
 * Interrupts are inertialized (1.4): play() while another recipe is running (or settling) starts
 * the new one at once and the old-minus-new difference in pose and velocity dies away on a
 * critically damped spring ({ blend: 0.1 } = halflife in seconds, 0 = hard cut). No pop.
 * Parts are found as elements with id = part name (tools/export_code.py --target web writes them).
 */
(function (root) {
  'use strict';
  function bez(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sx = t => ((ax * t + bx) * t + cx) * t, sy = t => ((ay * t + by) * t + cy) * t;
    return x => { if (x <= 0) return 0; if (x >= 1) return 1; let lo = 0, hi = 1, t = x; for (let i = 0; i < 30; i++) { if (sx(t) < x) lo = t; else hi = t; t = (lo + hi) / 2; } return sy(t); };
  }
  const EASE = { lin: bez(0, 0, 1, 1), in: bez(.55, 0, 1, .45), out: bez(0, .55, .45, 1), io: bez(.45, 0, .55, 1), back: bez(.34, 1.56, .64, 1),
    snap: bez(.1, .9, .2, 1), anticip: bez(.36, 0, .66, -.56), soft: bez(.25, .1, .25, 1) };
  const ROLE = { arm: 'limb', wing: 'limb', hand: 'limb', paw: 'limb', fin: 'limb', leg: 'leg', foot: 'leg', tail: 'tail', ear: 'ear', head: 'head', body: 'root' };
  const TRAVEL = { x: 1, y: 1 }, SQUASH = { s: 1, sx: 1, sy: 1 };

  function role(name) {
    const m = /^([a-zA-Z]+?)([LR])?(?:-(\d+))?$/.exec(name) || [];
    return { base: (m[1] || name).toLowerCase(), side: m[2] || '', idx: +(m[3] || 1) };
  }
  function track(tr, u) {
    if (u <= tr[0][0]) return tr[0][1];
    for (let i = 0; i < tr.length - 1; i++) {
      const a = tr[i], b = tr[i + 1];
      if (a[0] <= u && u <= b[0]) { const w = (u - a[0]) / ((b[0] - a[0]) || 1); return a[1] + (b[1] - a[1]) * (EASE[b[2] || 'io'] || EASE.io)(w); }
    }
    return tr[tr.length - 1][1];
  }
  function dials(recipe, i) {
    const k = recipe.intensity || {};
    return { travel: Math.pow(i, k.travel ?? 1.2), angle: Math.pow(i, k.angle ?? 0.9), squash: Math.pow(i, k.squash ?? 0.6), time: Math.max(0.4, 1 + (k.time ?? 0.12) * (i - 1)) };
  }
  // full spins stay whole turns (1.3 x 360 would end tilted); intensity adds turns once it rounds to more
  function angleScale(tr, a) {
    const end = tr[tr.length - 1][1];
    if (Math.abs(end) >= 359.5 && Math.abs(end) % 360 < 0.5) { const n = Math.round(Math.abs(end) / 360); return Math.max(1, Math.round(n * a)) / n; }
    return a;
  }
  function tier(i) { return i < 0.4 ? 'none' : i < 0.8 ? 'small' : i < 1.15 ? 'medium' : 'big'; }

  /** Pose of every part at progress u (0..1) - pure, also usable with your own renderer. */
  function poseAt(recipe, rig, u, opts = {}) {
    const i = opts.intensity ?? 1, dir = opts.dir ?? 1, d = dials(recipe, i), reduce = !!opts.reduce;
    const hb = rig.parts.find(p => p.name === 'head');
    const hu = hb ? hb.bbox[3] - hb.bbox[1] : rig.artboard[1] / 3;
    const out = {};
    for (const p of rig.parts) {
      const r = role(p.name), side = r.side || (p.pivot[0] < rig.artboard[0] / 2 ? 'L' : 'R');
      const rl = !p.parent ? 'root' : (ROLE[r.base] || r.base);
      const q = { x: 0, y: 0, rot: 0, s: 1, sx: 1, sy: 1 };
      let tr = (recipe.tracks || {})[rl] || {};
      if (recipe.one_side && rl === 'limb') { const want = dir === 1 ? recipe.one_side : (recipe.one_side === 'L' ? 'R' : 'L'); if (side !== want) tr = {}; }
      for (const prop in tr) {
        let v = track(tr[prop], Math.max(0, u - (r.idx - 1) * 0.04));
        if (TRAVEL[prop]) { v *= hu * d.travel * (prop === 'x' ? dir : 1); if (reduce) v *= 0.12; }
        else if (prop === 'rot') {
          v *= angleScale(tr[prop], d.angle) * (r.idx > 1 ? 0.6 : 1);
          if ((rl === 'limb' || rl === 'leg' || rl === 'ear') && side === 'R' && !recipe.same_side) v = -v;
          if (rl === 'root' || rl === 'head' || rl === 'tail') v *= dir;
          if (reduce) v = rl === 'root' && Math.abs(v) > 30 ? 0 : v * 0.5;
        } else if (SQUASH[prop]) { v = 1 + (v - 1) * d.squash; if (reduce) v = 1 + Math.max(-0.05, Math.min(0.05, v - 1)); }
        q[prop] = v;
      }
      out[p.name] = q;
    }
    return out;
  }

  function AliveDecay(x0, v0, hl, t) { const y = 4 * Math.LN2 / Math.max(1e-4, hl) / 2; return Math.exp(-y * t) * (x0 + (v0 + x0 * y) * t); }

  function character(svg, rig, opts = {}) {
    const els = {}, pivots = {};
    for (const p of rig.parts) { els[p.name] = svg.querySelector('#' + CSS.escape(p.name)); pivots[p.name] = p.pivot; }
    const reduce = () => opts.reduce ?? (root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches);
    let gaze = null, gazeRot = 0, gazeVel = 0, current = null, raf = 0, lastT = 0;
    const base = {};
    const REST = { x: 0, y: 0, rot: 0, s: 1, sx: 1, sy: 1 }, PR = ['x', 'y', 'rot', 's', 'sx', 'sy'];
    let out = {}, prevOut = {}, off = [], offT = 0, offHL = 0.1;
    const full = pose => { const o = {}; for (const p of rig.parts) o[p.name] = { ...REST, ...(pose[p.name] || {}) }; return o; };
    function blendFrom(newPose, newVel, hl) {
      off = []; offT = 0; offHL = hl;
      if (!hl) return;
      for (const n in newPose) for (const k of PR) {
        const a = (out[n] || REST)[k], b = newPose[n][k], va = ((out[n] || REST)[k] - (prevOut[n] || out[n] || REST)[k]) * 60;
        let x0 = a - b; if (k === 'rot') x0 = ((x0 + 180) % 360 + 360) % 360 - 180; // a finished spin is not unwound
        if (Math.abs(x0) > 1e-6 || Math.abs(va - newVel[n][k]) > 1e-6) off.push([n, k, x0, va - newVel[n][k]]);
      }
    }
    function apply(pose) {
      for (const n in els) {
        const el = els[n]; if (!el) continue;
        const q = pose[n] || base[n] || { x: 0, y: 0, rot: 0, s: 1, sx: 1, sy: 1 };
        let rot = q.rot;
        if (n === 'head') rot += gazeRot;
        const [px, py] = pivots[n];
        el.setAttribute('transform', `translate(${px + q.x} ${py + q.y}) rotate(${rot}) scale(${q.s * q.sx} ${q.s * q.sy}) translate(${-px} ${-py})`);
      }
    }
    function tick(now) {
      // gaze spring: the head turns toward the target, settles a little after it
      const head = rig.parts.find(p => p.name === 'head');
      if (head) {
        let target = 0;
        if (gaze) { const [hx, hy] = head.pivot; target = Math.max(-18, Math.min(18, Math.atan2(gaze[0] - hx, hy - gaze[1] + 1e-6) * 57.3 * 0.35)); }
        const k = 120, c = 16, dt = 1 / 60;
        gazeVel += (k * (target - gazeRot) - c * gazeVel) * dt; gazeRot += gazeVel * dt;
      }
      let pose = {};
      if (current) {
        const u = Math.min(1, (now - current.t0) / current.dur);
        pose = poseAt(current.recipe, rig, u, { ...current.opts, reduce: reduce() });
        if (u >= 1) { const done = current.done; current = null; done(); }
      }
      pose = full(pose);
      const dt = lastT ? Math.min(0.1, (now - lastT) / 1000) : 1 / 60; lastT = now;
      if (off.length) {
        offT += dt;
        for (const [n, k, x0, v0] of off) pose[n][k] += AliveDecay(x0, v0, offHL, offT);
        if (offT > offHL * 6) off = [];
      }
      prevOut = out; out = pose;
      apply(pose);
      raf = root.requestAnimationFrame(tick);
    }
    raf = root.requestAnimationFrame(tick);
    return {
      play(recipe, o = {}) {
        const i = o.intensity ?? 1, d = dials(recipe, i);
        const dur = recipe.duration * d.time / (o.speed ?? 1) * 1000;
        const p0 = full(poseAt(recipe, rig, 0, { ...o, reduce: reduce() })), p1 = full(poseAt(recipe, rig, Math.min(1, 1000 / 60 / dur), { ...o, reduce: reduce() }));
        const v0 = {}; for (const n in p0) { v0[n] = {}; for (const k of PR) v0[n][k] = (p1[n][k] - p0[n][k]) * 60; }
        if (current) { const done = current.done; current = null; done(); }
        blendFrom(p0, v0, o.blend ?? 0.1);
        return new Promise(res => { current = { recipe, opts: o, t0: performance.now(), dur, done: res }; if (o.onCue) for (const c of recipe.cues || []) if (i >= (c.min_intensity || 0)) setTimeout(() => o.onCue({ ...c, tier: tier(i) }), c.t * dur); });
      },
      lookAt(x, y) { gaze = x == null ? null : [x, y]; },
      get pose() { return out; },
      stop() { root.cancelAnimationFrame(raf); },
    };
  }
  const api = { character, poseAt, dials, tier, EASE, decay: AliveDecay };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AliveDNA = api;
})(typeof window !== 'undefined' ? window : globalThis);
