/*! inertia.js - inertialized transitions for any animated values. MIT License. Part of "alive".
 * Switch to a new animation instantly; the difference from the old one (value and velocity) dies
 * away on a critically damped spring, so there is no pop and no floaty crossfade.
 * (Bollo, "Inertialization", GDC 2016/2018; Holden, "Dead Blending", 2023.)
 *
 *   const t = AliveInertia.transition(halflife = 0.1)
 *   // when switching: t.start(oldValues, oldVelocities, newValues, newVelocities)  (objects of numbers)
 *   // every frame:    out = t.apply(newValues, dt)   -> new values + the decaying offset
 * Also bestEntry(currentPose, clipPoses) picks the frame of the new clip closest to the current pose.
 */
(function (root) {
  'use strict';
  function decay(x0, v0, halflife, t) {
    const y = 4 * Math.LN2 / Math.max(1e-4, halflife) / 2;
    return Math.exp(-y * t) * (x0 + (v0 + x0 * y) * t);
  }
  function transition(halflife = 0.1) {
    let off = {}, t = 0;
    return {
      start(oldV, oldVel, newV, newVel) {
        off = {}; t = 0;
        for (const k in newV) off[k] = [(oldV[k] ?? newV[k]) - newV[k], ((oldVel || {})[k] ?? 0) - ((newVel || {})[k] ?? 0)];
      },
      apply(values, dt) {
        t += dt; const out = {};
        for (const k in values) out[k] = values[k] + (off[k] ? decay(off[k][0], off[k][1], halflife, t) : 0);
        return out;
      },
      get done() { return t > halflife * 5; },
    };
  }
  function bestEntry(pose, clip, weights = {}) {
    let best = 0, cost = Infinity;
    clip.forEach((p, i) => { let c = 0; for (const k in pose) c += (weights[k] ?? 1) * (p[k] - pose[k]) ** 2; if (c < cost) { cost = c; best = i; } });
    return best;
  }
  const api = { decay, transition, bestEntry };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AliveInertia = api;
})(typeof window !== 'undefined' ? window : globalThis);
