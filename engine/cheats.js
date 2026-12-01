/*! cheats.js - live cartoon cheats for any moving DOM/SVG element. MIT License. Part of "alive".
 * smear(el): when the element moves faster than a threshold, it leaves 1-2 frames of echoes
 *            (multiples) along its path at falling opacity, like hand-drawn smear frames.
 * snap(el, prop): adds a one-frame overshoot when a fast move stops (the "snap" of a pose hit).
 * Respects prefers-reduced-motion (no echoes). No dependencies.
 *
 *   const off = AliveCheats.smear(document.querySelector('#hero'), { threshold: 0.12, ghosts: 2 });
 *   off();   // stop
 */
(function (root) {
  'use strict';
  function center(el) { const r = el.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r.height]; }
  function smear(el, o = {}) {
    const th = o.threshold ?? 0.12, ghosts = o.ghosts ?? 2, base = o.opacity ?? 0.45;
    const reduce = root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let prev = center(el), raf = 0, history = [];
    function tick() {
      const c = center(el);
      const speed = Math.hypot(c[0] - prev[0], c[1] - prev[1]) / Math.max(1, c[2]);
      history.unshift(el.cloneNode(true)); history.length = Math.min(history.length, ghosts + 1);
      if (!reduce && speed > th && el.parentNode) {
        for (let g = 1; g <= ghosts && g < history.length; g++) {
          const ghost = history[g].cloneNode(true);
          ghost.removeAttribute('id'); ghost.style.opacity = String(base / g); ghost.style.pointerEvents = 'none';
          ghost.setAttribute('aria-hidden', 'true');
          el.parentNode.insertBefore(ghost, el);
          root.requestAnimationFrame(() => root.requestAnimationFrame(() => ghost.remove()));  // gone after ~2 frames
        }
      }
      prev = c;
      raf = root.requestAnimationFrame(tick);
    }
    raf = root.requestAnimationFrame(tick);
    return () => root.cancelAnimationFrame(raf);
  }
  function snap(el, o = {}) {
    // watches the element's transform; when a fast move ends, pushes 1 frame of overshoot then settles
    const amount = o.amount ?? 0.06;
    let prev = center(el), v = 0, raf = 0;
    function tick() {
      const c = center(el); const nv = Math.hypot(c[0] - prev[0], c[1] - prev[1]);
      if (v > c[2] * 0.08 && nv < v * 0.2) {
        const t = el.style.transform || '';
        el.style.transform = t + ` scale(${1 + amount}, ${1 - amount})`;
        root.requestAnimationFrame(() => { el.style.transform = t; });
      }
      v = nv; prev = c; raf = root.requestAnimationFrame(tick);
    }
    raf = root.requestAnimationFrame(tick);
    return () => root.cancelAnimationFrame(raf);
  }
  const api = { smear, snap };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AliveCheats = api;
})(typeof window !== 'undefined' ? window : globalThis);
