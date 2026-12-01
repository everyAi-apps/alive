/*! matcher.js - motion matching over Alive motion DNA, live. MIT License. Part of "alive".
 * Ask for an intent; the character picks the clip and the frame inside it that best continues what
 * it is doing, and blends in with inertialization. Same algorithm and choices as tools/dna_match.py.
 *
 *   const db = AliveMatch.build(rig, { 'feedback/nod_yes': recipe, ... }, { fps: 30 })
 *   const ctl = AliveMatch.controller(db, { halflife: 0.1 })
 *   ctl.want('feedback', 1.2)          // intent: a recipe name, its group, or its short name
 *   every frame: const pose = ctl.step()   // part -> {x, y, rot, s, sx, sy}; feed your renderer
 * Needs engine/dna.js (AliveDNA.poseAt).
 */
(function (root) {
  'use strict';
  const DNA = (typeof module !== 'undefined' && module.exports) ? require('./dna.js') : root.AliveDNA;
  const PROPS = ['x', 'y', 'rot', 's', 'sx', 'sy'];
  const SQ = { s: 1, sx: 1, sy: 1 };

  function headUnits(rig) {
    const h = rig.parts.find(p => p.name === 'head');
    if (h) return Math.max(1, h.bbox[3] - h.bbox[1]);
    let y0 = Infinity, y1 = -Infinity; for (const p of rig.parts) { y0 = Math.min(y0, p.bbox[1]); y1 = Math.max(y1, p.bbox[3]); }
    return Math.max(1, (y1 - y0) / 3);
  }
  function rest(rig) { const o = {}; for (const p of rig.parts) { o[p.name] = {}; for (const k of PROPS) o[p.name][k] = SQ[k] ? 1 : 0; } return o; }
  function features(rig, frames, hu) {
    const names = rig.parts.map(p => p.name);
    const full = frames.map(f => {
      const v = [];
      for (const n of names) { const q = f[n]; v.push(q.y / hu * 4, q.rot / 45, (q.s - 1) * 4, (q.sx - 1) * 4, (q.sy - 1) * 4); }
      return v;
    });
    const xs = frames.map(f => names.map(n => f[n].x / hu * 4));
    const both = full.map((v, i) => v.concat(xs[i]));
    return both.map((row, i) => {
      const j = frames.length > 1 ? (i === 0 ? 1 : i) : 0;
      const vel = both[j].map((v, k) => (v - both[Math.max(0, j - 1)][k]) * 3);
      return full[i].concat(vel);
    });
  }
  function build(rig, recipes, o = {}) {
    const fps = o.fps || 30, ints = o.intensities || [0.6, 1.0, 1.4], hu = headUnits(rig);
    const clips = [{ name: 'idle', group: 'idle', intensity: 1, frames: [rest(rig)] }];
    for (const name of Object.keys(recipes).sort()) {
      const r = recipes[name];
      for (const i of ints) {
        const d = DNA.dials(r, i), dur = r.duration * d.time, n = Math.max(2, Math.round(dur * fps) + 1);
        const frames = [];
        for (let k = 0; k < n; k++) {
          const p = DNA.poseAt(r, rig, k / (n - 1), { intensity: i, dir: 1 });
          for (const part of rig.parts) if (part.parent) { p[part.name].x = 0; p[part.name].y = 0; }
          frames.push(p);
        }
        clips.push({ name, group: name.split('/')[0], intensity: i, frames });
      }
    }
    for (const c of clips) c.feat = features(rig, c.frames, hu);
    return { rig, fps, hu, clips };
  }
  const matches = (c, intent) => intent === c.name || intent === c.group || intent === c.name.split('/').pop();
  function decay(x0, v0, hl, t) { const y = 4 * Math.LN2 / Math.max(1e-4, hl) / 2; return Math.exp(-y * t) * (x0 + (v0 + x0 * y) * t); }

  function controller(db, o = {}) {
    const hl = o.halflife ?? 0.1, fps = db.fps, rig = db.rig;
    let ci = 0, fi = 0, off = [], tOff = 0, out = rest(rig), prev = out, t = 0;
    const switches = [];
    function jump(c, f, cost, why) {
      const fr = db.clips[c].frames, dst = fr[f];
      const dprev = f > 0 ? fr[f - 1] : (fr.length > 1 ? fr[1] : fr[0]), sgn = f > 0 ? 1 : -1;
      off = [];
      for (const n in dst) for (const k of PROPS) {
        let x0 = out[n][k] - dst[n][k]; if (k === 'rot') x0 = ((x0 + 180) % 360 + 360) % 360 - 180;
        const vs = (out[n][k] - prev[n][k]) * fps;
        const vd = fr.length > 1 ? sgn * (dst[n][k] - dprev[n][k]) * fps : 0;
        if (Math.abs(x0) > 1e-9 || Math.abs(vs - vd) > 1e-9) off.push([n, k, x0, vs - vd]);
      }
      tOff = 0; ci = c; fi = f;
      switches.push({ t: Math.round(t * 1e4) / 1e4, clip: db.clips[c].name, intensity: db.clips[c].intensity, frame: f, cost: Math.round(cost * 1e4) / 1e4, why });
    }
    function search(intent, intensity) {
      let cand = db.clips.map((c, i) => i).filter(i => matches(db.clips[i], intent));
      if (!cand.length) throw new Error('no clip for intent ' + intent);
      if (intensity != null) {
        const b = Math.min(...cand.map(i => Math.abs(db.clips[i].intensity - intensity)));
        cand = cand.filter(i => Math.abs(db.clips[i].intensity - intensity) < b + 1e-6);
      }
      const cur = features(rig, [prev, out], db.hu)[1];
      let best = null;
      for (const i of cand) {
        const F = db.clips[i].feat, m = Math.max(1, Math.floor((F.length - 1) / 2));
        for (let j = 0; j < m; j++) {
          let s = 0; for (let k = 0; k < cur.length; k++) s += (F[j][k] - cur[k]) ** 2;
          const cost = Math.sqrt(s) + 0.08 * j;
          if (!best || cost < best[0] - 1e-9) best = [cost, i, j];
        }
      }
      return best;
    }
    return {
      want(intent, intensity) { const [c, i, j] = search(intent, intensity); jump(i, j, c, 'intent'); },
      step() {
        if (fi >= db.clips[ci].frames.length) { if (ci !== 0) jump(0, 0, 0, 'ended'); else fi = 0; }
        const base = db.clips[ci].frames[fi], pose = {};
        for (const n in base) pose[n] = { ...base[n] };
        for (const [n, k, x0, v0] of off) pose[n][k] += decay(x0, v0, hl, tOff);
        tOff += 1 / fps; fi++; prev = out; out = pose; t += 1 / fps;
        return pose;
      },
      get switches() { return switches; },
      get current() { return { clip: db.clips[ci].name, frame: fi }; },
    };
  }
  function run(db, script, dur) {
    const ctl = controller(db), fps = db.fps;
    script = script.slice().sort((a, b) => a[0] - b[0]);
    if (dur == null) dur = (script.length ? script[script.length - 1][0] : 0) + Math.max(...db.clips.map(c => c.frames.length)) / fps + 0.5;
    const n = Math.round(dur * fps) + 1, frames = []; let si = 0;
    for (let k = 0; k < n; k++) {
      while (si < script.length && script[si][0] <= k / fps + 1e-9) { ctl.want(script[si][1], script[si][2]); si++; }
      frames.push(ctl.step());
    }
    return { frames, switches: ctl.switches };
  }
  const api = { build, controller, run, features, decay };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AliveMatch = api;
})(typeof window !== 'undefined' ? window : globalThis);
