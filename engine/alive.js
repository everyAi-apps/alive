/*! alive.js - tiny character motion engine. MIT License. Part of the "alive" animation skill.
 * Pose-to-pose moves with bezier easing, squash/stretch with volume kept,
 * second-order-dynamics springs for follow-through, breathing, blinks and an idle scheduler.
 * No dependencies. Works in browsers and in any JS runtime with a frame callback.
 */
(function (root) {
  'use strict';
  const PI = Math.PI;

  // ---------- easing ----------
  function bezier(x1, y1, x2, y2) {
    // cubic-bezier(x1,y1,x2,y2) like CSS; solve x(t)=x with Newton + bisection
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sx = t => ((ax * t + bx) * t + cx) * t, sy = t => ((ay * t + by) * t + cy) * t;
    const dx = t => (3 * ax * t + 2 * bx) * t + cx;
    return x => {
      if (x <= 0) return 0; if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 6; i++) { const e = sx(t) - x, d = dx(t); if (Math.abs(e) < 1e-6) break; if (Math.abs(d) < 1e-6) break; t -= e / d; }
      if (t < 0 || t > 1 || Math.abs(sx(t) - x) > 1e-4) { let lo = 0, hi = 1; t = x; for (let i = 0; i < 30; i++) { if (sx(t) < x) lo = t; else hi = t; t = (lo + hi) / 2; } }
      return sy(t);
    };
  }
  const ease = {
    linear: t => t,
    hold: t => (t < 1 ? 0 : 1),
    inOut: bezier(.42, 0, .58, 1),
    out: bezier(.2, .7, .4, 1),        // launch, arrive
    in: bezier(.55, 0, .85, .45),      // fall, leave
    snap: bezier(.3, 1.4, .5, 1),      // fast arrival with overshoot
    elastic: (t, a = 1, p = .38) => (t <= 0 ? 0 : t >= 1 ? 1 : a * Math.pow(2, -10 * t) * Math.sin((t - p / 4) * (2 * PI) / p) + 1),
    bezier,
  };

  // ---------- second-order dynamics spring ----------
  // f: frequency (Hz), z: damping (0 rings, 1 critical), r: initial response (<0 anticipates, >1 overshoots)
  class Second {
    constructor(f = 2, z = 0.5, r = 0, x0 = 0) { this.set(f, z, r); this.xp = x0; this.y = x0; this.yd = 0; }
    set(f, z, r) { this.k1 = z / (PI * f); this.k2 = 1 / ((2 * PI * f) * (2 * PI * f)); this.k3 = r * z / (2 * PI * f); return this; }
    update(T, x, xd) {
      if (T <= 0) return this.y;
      if (xd === undefined) { xd = (x - this.xp) / T; this.xp = x; }
      const k2s = Math.max(this.k2, T * T / 2 + T * this.k1 / 2, T * this.k1);
      this.y += T * this.yd;
      this.yd += T * (x + this.k3 * xd - this.y - this.k1 * this.yd) / k2s;
      return this.y;
    }
    kick(v) { this.yd += v; return this; }
  }

  // spring settings from other systems -> [f, z] for Second(f, z, r)
  const fromApple = (duration, bounce = 0) => [1 / duration, bounce >= 0 ? 1 - bounce : 1 / (1 + bounce)];
  const fromPhysics = (stiffness, damping, mass = 1) => [Math.sqrt(stiffness / mass) / (2 * PI), damping / (2 * Math.sqrt(stiffness * mass))];

  // squash/stretch keeping area: give sy, get sx
  const keepVolume = sy => 1 / Math.sqrt(Math.max(sy, 0.05));

  // ---------- pose-to-pose moves ----------
  // A move is a list of keys: { t: seconds, ...props, ease: name|fn (curve INTO this key) }
  // Props are numbers (y, sy, rot, x, look, ...). Missing props hold the previous value.
  // Each property is its own track: a key only affects the properties it names, and the ease of a key
  // shapes the segment of that property arriving at it. So height can ease once from launch to apex while
  // squash/stretch keys come and go, which avoids stalls mid-move.
  function sample(keys, t) {
    const props = new Set();
    for (const k of keys) for (const p in k) if (p !== 't' && p !== 'ease' && typeof k[p] === 'number') props.add(p);
    const out = {};
    for (const p of props) {
      let prev = null, next = null;
      for (const k of keys) {
        if (typeof k[p] !== 'number') continue;
        if (k.t <= t) prev = k; else { next = k; break; }
      }
      if (!prev) { out[p] = next[p]; continue; }
      if (!next) { out[p] = prev[p]; continue; }
      const e = typeof next.ease === 'function' ? next.ease : (ease[next.ease] || ease.inOut);
      out[p] = prev[p] + (next[p] - prev[p]) * e((t - prev.t) / Math.max(next.t - prev.t, 1e-6));
    }
    return out;
  }

  // Built-in moves (y in px up = negative, sy = vertical scale, rot = degrees). Scale with opts.size.
  const MOVES = {
    hop: [
      { t: 0, y: 0, sy: 1 },
      { t: .12, y: 0, sy: .80, ease: 'out' },                 // anticipation squash, feet still down
      { t: .20, sy: 1.16, ease: 'out' },                      // launch stretch (squash track only)
      { t: .40, y: -110, sy: 1.0, ease: 'out' },              // apex: one ease-out for the whole rise
      { t: .56, sy: 1.12, ease: 'in' },                       // stretched while falling
      { t: .60, y: 0, sy: .80, ease: 'in' },                  // contact: one ease-in for the whole fall
      { t: .74, sy: 1.06, ease: 'out' },                      // rebound
      { t: .90, sy: .98, ease: 'inOut' },
      { t: 1.02, y: 0, sy: 1, ease: 'inOut' },
    ],
    pop: [ // arrive / reward pop
      { t: 0, sy: 1, s: 1 }, { t: .08, sy: .9, s: .96, ease: 'out' }, { t: .2, sy: 1.08, s: 1.12, ease: 'out' },
      { t: .32, sy: .97, s: .98, ease: 'inOut' }, { t: .45, sy: 1, s: 1, ease: 'inOut' },
    ],
    cheer: [
      { t: 0, y: 0, sy: 1, arms: 0 }, { t: .1, y: 0, sy: .82, arms: -.2, ease: 'out' },
      { t: .24, y: -50, sy: 1.15, arms: 1, ease: 'out' }, { t: .5, y: -56, sy: 1.02, arms: 1, ease: 'inOut' },
      { t: .66, y: 0, sy: .84, arms: .8, ease: 'in' }, { t: .82, y: 0, sy: 1.04, arms: .4, ease: 'out' },
      { t: 1.0, y: 0, sy: 1, arms: 0, ease: 'inOut' },
    ],
    spin: [
      { t: 0, rot: 0, sy: 1, y: 0 }, { t: .14, rot: -18, sy: .84, y: 0, ease: 'out' },           // wind up the other way
      { t: .3, rot: 120, sy: 1.12, y: -60, ease: 'in' }, { t: .5, rot: 300, sy: 1.08, y: -70, ease: 'linear' },
      { t: .66, rot: 372, sy: .86, y: 0, ease: 'out' }, { t: .82, rot: 356, sy: 1.04, y: 0, ease: 'inOut' },
      { t: .98, rot: 360, sy: 1, y: 0, ease: 'inOut' },
    ],
    look: [ { t: 0, look: 0 }, { t: .06, look: -.1, ease: 'out' }, { t: .3, look: 1.1, ease: 'out' }, { t: .4, look: 1, ease: 'inOut' } ],
    lookBack: [ { t: 0, look: 1 }, { t: .3, look: -0.05, ease: 'inOut' }, { t: .4, look: 0, ease: 'inOut' } ],
  };

  // ---------- character controller ----------
  // apply(state) is called every frame with:
  // { x, y, rot, sx, sy, s, look, arms, blink (0..1), parts: {name: value}, breathe }
  function Character(opts) {
    const o = Object.assign({ size: 1, idle: true, idleMin: 1.6, idleMax: 3.8, blinkMin: 2, blinkMax: 6,
      breatheAmp: .02, breathePeriod: 3.2, stepped: false, steppedFps: 12, springs: true, seed: 1,
      parts: { head: [2.5, .5, 1], ears: [3, .35, 0], tail: [1.6, .3, 0], arms: [2.8, .45, .5] } }, opts);
    let rng = o.seed >>> 0 || 1; const rand = () => ((rng = (rng * 1664525 + 1013904223) >>> 0) / 4294967296);
    const springs = {}; for (const k in o.parts) springs[k] = new Second(...o.parts[k]);
    const S = { x: 0, y: 0, rot: 0, sx: 1, sy: 1, s: 1, look: 0, arms: 0, blink: 0, parts: {}, breathe: 0 };
    const queue = []; let cur = null, curT = 0, time = 0, lastIdle = null, nextIdle = 2, nextBlink = 1.5, blinkT = -1, lastY = 0, lastSy = 1;
    const listeners = [];
    const api = {
      state: S, opts: o, moves: MOVES,
      // vary (0..0.3): every play is a little different (amplitudes scaled per play), like a real character
      play(name, keys, vary = o.vary || 0) {
        let ks = keys || MOVES[name];
        if (vary > 0) {
          const amp = 1 + (rand() * 2 - 1) * vary, sq = 1 + (rand() * 2 - 1) * vary, tm = 1 + (rand() * 2 - 1) * vary * 0.4;
          ks = ks.map(k => { const c = Object.assign({}, k, { t: k.t * tm }); if (typeof c.y === 'number') c.y *= amp; if (typeof c.sy === 'number') c.sy = 1 + (c.sy - 1) * sq; if (typeof c.rot === 'number') c.rot *= amp; return c; });
        }
        queue.push({ name, keys: ks }); nextIdle = time + o.idleMin + rand() * (o.idleMax - o.idleMin); return api; },
      blink() { blinkT = 0; return api; },
      on(fn) { listeners.push(fn); return api; },
      busy: () => !!cur || queue.length > 0,
      step(dt) {
        dt = Math.min(dt, 1 / 20); time += dt;
        // pick move
        if (!cur && queue.length) { cur = queue.shift(); curT = 0; listeners.forEach(f => f('start', cur.name)); }
        let pose = { y: 0, sy: 1, rot: 0, s: 1, arms: 0, look: S._lookBase || 0 };
        if (cur) {
          curT += dt; let t = curT;
          if (o.stepped) t = Math.floor(t * o.steppedFps) / o.steppedFps;     // for "stiff" comparisons only
          Object.assign(pose, sample(cur.keys, t));
          if (cur.name === 'look') S._lookBase = 1; if (cur.name === 'lookBack') S._lookBase = 0;
          if (curT >= cur.keys[cur.keys.length - 1].t) { listeners.forEach(f => f('end', cur.name)); cur = null; blinkT = blinkT < 0 && rand() < .5 ? 0 : blinkT; }
        }
        // breathing: moving hold
        const br = Math.sin(time * 2 * PI / o.breathePeriod) * o.breatheAmp + Math.sin(time * 2 * PI / (o.breathePeriod * 2.7)) * o.breatheAmp * .35;
        S.breathe = br;
        const sy = (pose.sy || 1) * (1 + br);
        S.y = pose.y * o.size; S.sy = sy; S.sx = keepVolume(sy); S.rot = pose.rot || 0; S.s = pose.s || 1; S.look = pose.look || 0; S.arms = pose.arms || 0;
        // springs driven by body velocity
        const vy = (S.y - lastY) / dt, vs = (sy - lastSy) / dt; lastY = S.y; lastSy = sy;
        const drive = Math.max(-45, Math.min(45, vy * .07 + vs * 22));
        if (o.springs) for (const k in springs) {
          const target = k === 'ears' ? -drive : k === 'tail' ? drive * .8 + Math.sin(time * 1.7) * 6 : drive * .6;
          S.parts[k] = springs[k].update(dt, target);
        } else for (const k in springs) S.parts[k] = 0;
        // blinks: on events and on a random timer
        if (blinkT < 0 && time > nextBlink) { blinkT = 0; nextBlink = time + o.blinkMin + rand() * (o.blinkMax - o.blinkMin); if (rand() < .15) nextBlink = time + .35; }
        if (blinkT >= 0) { blinkT += dt; const f = blinkT; S.blink = f < .05 ? f / .05 : f < .1 ? 1 : f < .17 ? 1 - (f - .1) / .07 : 0; if (f >= .17) blinkT = -1; }
        // idle variants with considered randomness
        if (o.idle && !api.busy() && time > nextIdle) {
          const pool = (o.idles || ['look', 'hop', 'blink', 'ear', 'tail', 'pop']).filter(n => n !== lastIdle);
          const subtle = ['blink', 'ear', 'tail', 'look'];
          const pick = rand() < .7 ? (pool.filter(n => subtle.includes(n))[Math.floor(rand() * 4)] || pool[0]) : pool[Math.floor(rand() * pool.length)];
          lastIdle = pick;
          if (pick === 'blink') api.blink();
          else if (pick === 'ear') springs.ears && springs.ears.kick(-180);
          else if (pick === 'tail') springs.tail && springs.tail.kick(160);
          else if (pick === 'look') { api.play(S._lookBase ? 'lookBack' : 'look'); blinkT = 0; }
          else if (MOVES[pick]) api.play(pick);
          nextIdle = time + o.idleMin + rand() * (o.idleMax - o.idleMin);
        }
        if (o.apply) o.apply(S);
        return S;
      },
      // drive with requestAnimationFrame
      start() { let last = null; const loop = ts => { if (last != null) api.step((ts - last) / 1000); last = ts; api._raf = requestAnimationFrame(loop); }; api._raf = requestAnimationFrame(loop); return api; },
      stop() { cancelAnimationFrame(api._raf); return api; },
    };
    return api;
  }

  const Alive = { ease, bezier, Second, fromApple, fromPhysics, keepVolume, sample, MOVES, Character };
  if (typeof module !== 'undefined' && module.exports) module.exports = Alive; else root.Alive = Alive;
})(typeof window !== 'undefined' ? window : globalThis);
