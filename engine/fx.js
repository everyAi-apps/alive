/* Alive FX: a small, dependency-free effects kit for celebrations, rewards and transitions.
 *
 * Every effect is a pure function of time: draw(ctx, t, opts) paints frame t (seconds) on a
 * Canvas 2D context. Same opts + same seed = same frames, so effects can be scrubbed, captured
 * to video (tools/render_video.mjs) and ported to Reanimated/Skia/Godot by reading the maths.
 *
 *   const fx = AliveFX.create(canvas, { palette: AliveFX.palette({ primary:'#e88269', accent:'#f2b632' }) });
 *   fx.play('burst', { x: 200, y: 260, tier: 'big' });           // or fx.play('wings', {...})
 *   AliveFX.EFFECTS -> names; AliveFX.TIERS -> durations and sizes by rarity
 *
 * Effects: burst, ring, confetti, flood, wings (paper | feather | blade | flame), sparks, smoke,
 *          glow, shockwave, trail, flash, charge, foxfire
 * Rules built in: one flash at most per play (accessibility: under 3 per second), reduced motion
 * plays a short glow instead of motion, sizes and durations scale with tier.
 * MIT License. Part of Alive.
 */
(function (root) {
  'use strict';
  const TAU = Math.PI * 2;
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const ease = {
    out: u => 1 - Math.pow(1 - u, 3), in: u => u * u * u, io: u => (u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2),
    back: u => { const c = 1.7; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); },
    outQuint: u => 1 - Math.pow(1 - u, 5),
  };
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function hexToRgb(h) { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join(''); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); }
  function rgba(h, a) { const [r, g, b] = hexToRgb(h); return `rgba(${r},${g},${b},${a})`; }
  function mix(a, b, u) { const A = hexToRgb(a), B = hexToRgb(b); return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * u).toString(16).padStart(2, '0')).join(''); }

  /* Tiers: rarity decides size and length (references/timing.md). size = share of the shorter screen side. */
  const TIERS = {
    tiny: { dur: 0.35, size: 0.12, count: 6 }, small: { dur: 0.6, size: 0.22, count: 12 },
    medium: { dur: 0.9, size: 0.33, count: 20 }, big: { dur: 1.4, size: 0.5, count: 32 }, epic: { dur: 2.4, size: 0.8, count: 48 },
  };

  /* Palette by role; generic white/black stay generic. */
  function palette(p = {}) {
    const primary = p.primary || '#e88269', accent = p.accent || '#f2b632';
    return {
      primary, accent, light: p.light || mix(accent, '#ffffff', .65), dark: p.dark || mix(primary, '#1a1020', .55),
      paper: p.paper || '#fbf3e6', white: '#ffffff', shadow: p.shadow || 'rgba(20,12,8,.25)',
      list: p.list || [primary, accent, mix(primary, accent, .5), p.paper || '#fbf3e6', mix(accent, '#ffffff', .4)],
    };
  }

  function base(o, ctx) {
    const tier = TIERS[o.tier || 'medium'];
    const S = Math.min(ctx.canvas.width, ctx.canvas.height) / (o.dpr || 1);
    return { tier, R: (o.size || tier.size) * S * .5, dur: o.duration || tier.dur, count: o.count || tier.count, rand: rng(o.seed || 7) };
  }

  /* ---- effects: (ctx, t, o, P) where t is seconds since start; return true while alive ---- */
  const E = {};

  E.burst = (ctx, t, o, P) => { // radial particles that pop out fast and drift to a stop
    const { R, dur, count, rand } = base(o, ctx); if (t > dur) return false;
    for (let i = 0; i < count; i++) {
      const a = (i / count) * TAU + (rand() - .5) * .5, sp = .55 + rand() * .55, sz = (.04 + rand() * .05) * R;
      const u = clamp(t / (dur * (.7 + rand() * .3))), d = ease.outQuint(u) * R * sp;
      const fade = 1 - ease.in(u), col = P.list[i % P.list.length];
      ctx.save(); ctx.translate(o.x + Math.cos(a) * d, o.y + Math.sin(a) * d + u * u * R * .15); ctx.rotate(a + u * 3);
      ctx.fillStyle = rgba(col, fade);
      if (o.shape === 'star') star(ctx, sz * (1 - u * .5)); else if (o.shape === 'paper') { ctx.fillRect(-sz, -sz * .6, sz * 2, sz * 1.2); }
      else { ctx.beginPath(); ctx.arc(0, 0, sz * (1 - u * .6), 0, TAU); ctx.fill(); }
      ctx.restore();
    }
    return true;
  };

  E.ring = (ctx, t, o, P) => { // expanding outline that thins and fades
    const { R, dur } = base(o, ctx); const d = dur * .8; if (t > d) return false;
    const u = clamp(t / d), r = R * (.25 + .85 * ease.out(u));
    ctx.strokeStyle = rgba(o.color || P.accent, (1 - u) * .9); ctx.lineWidth = Math.max(1, R * .08 * (1 - u));
    ctx.beginPath(); ctx.arc(o.x, o.y, r, 0, TAU); ctx.stroke(); return true;
  };

  E.shockwave = (ctx, t, o, P) => { // two rings, the second lagging: reads as force
    const a = E.ring(ctx, t, o, P), b = E.ring(ctx, t - .08, { ...o, size: (o.size || base(o, ctx).tier.size) * .8 }, P);
    return a || b || t < .1;
  };

  E.confetti = (ctx, t, o, P) => { // paper pieces: burst up, drag, gravity, flutter and flip
    const { R, dur, count, rand } = base(o, ctx); const life = dur * 2.2; if (t > life) return false;
    const n = Math.round(count * 1.5), g = R * 1.9, drag = 1.7;
    for (let i = 0; i < n; i++) {
      const a = -Math.PI / 2 + (rand() - .5) * 2.0, v = R * (2.4 + rand() * 1.8), w = R * (.05 + rand() * .05), h = w * (.55 + rand() * .3);
      const k = Math.exp(-drag * t), vx = Math.cos(a) * v, vy = Math.sin(a) * v;
      const x = o.x + vx * (1 - k) / drag + Math.sin(t * (5 + rand() * 4) + i) * R * .06;
      const y = o.y + vy * (1 - k) / drag + g * (t / drag - (1 - k) / (drag * drag));
      const flip = Math.cos(t * (7 + rand() * 6) + i), fade = 1 - clamp((t - life * .7) / (life * .3));
      ctx.save(); ctx.translate(x, y); ctx.rotate(t * (2 + rand() * 3) + i); ctx.scale(1, Math.max(.08, Math.abs(flip)));
      ctx.fillStyle = rgba(P.list[i % P.list.length], fade); ctx.fillRect(-w / 2, -h / 2, w, h);
      ctx.fillStyle = rgba('#000000', .12 * fade * (flip < 0 ? 1 : 0)); ctx.fillRect(-w / 2, -h / 2, w, h); // back side is darker
      ctx.restore();
    }
    return true;
  };

  E.flood = (ctx, t, o, P) => { // full-screen colour flood in ~2 frames, holds, fades
    const hold = o.hold != null ? o.hold : 1.2, rise = o.rise || .067, fall = o.fall || .45; if (t > rise + hold + fall) return false;
    const a = t < rise ? t / rise : t < rise + hold ? 1 : 1 - (t - rise - hold) / fall;
    const W = ctx.canvas.width, H = ctx.canvas.height, g = ctx.createRadialGradient(o.x, o.y, 0, o.x, o.y, Math.hypot(W, H) * .6);
    g.addColorStop(0, rgba(P.light, a)); g.addColorStop(.4, rgba(P.primary, a)); g.addColorStop(1, rgba(P.dark, a));
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    if (o.rays !== false) { // slow paper rays
      ctx.save(); ctx.translate(o.x, o.y); ctx.rotate(t * .15); const L = Math.hypot(W, H);
      for (let k = 0; k < 14; k++) { const b = k / 14 * TAU; ctx.fillStyle = rgba('#ffffff', a * (k % 2 ? .06 : .13)); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(b) * L, Math.sin(b) * L); ctx.lineTo(Math.cos(b + TAU / 56) * L, Math.sin(b + TAU / 56) * L); ctx.fill(); }
      ctx.restore();
    }
    return true;
  };

  E.wings = (ctx, t, o, P) => { // a fan of petals/feathers that bursts open from the back, flutters, folds away
    const { R } = base(o, ctx); const hold = o.hold != null ? o.hold : 1.4, open = .14, close = .3; if (t > open + hold + close + .1) return false;
    const style = o.style || 'paper', n = o.petals || 5, ang = o.angles || [14, -6, -27, -47, -66], len = o.lengths || [.95, 1.3, 1.5, 1.35, 1.0];
    for (const side of [-1, 1]) for (let i = 0; i < n; i++) {
      const st = i * .015; let u = t < open + hold ? ease.back(clamp((t - st) / open)) : 1 - ease.io(clamp((t - open - hold - (n - 1 - i) * .03) / close));
      if (t < st) u = 0; if (u <= .01) continue;
      const a = (-95 + (ang[i % ang.length] + 95) * u + Math.sin(t * TAU * 7.5 + i * 1.3) * 2.2 * u) * Math.PI / 180;
      const L = R * len[i % len.length] * (.12 + .88 * u), w = L * (style === 'blade' ? .12 : style === 'feather' ? .26 : .2);
      ctx.save(); ctx.translate(o.x, o.y); ctx.scale(side, 1); ctx.rotate(a);
      petal(ctx, L, w, style, i, P, t); ctx.restore();
    }
    return true;
  };

  function petal(ctx, L, w, style, i, P, t) {
    const lightC = i === 2 ? P.white : P.light, darkC = P.primary;
    if (style === 'feather') { // rounded feather with a quill
      ctx.fillStyle = lightC; ctx.beginPath(); ctx.moveTo(0, 0); ctx.quadraticCurveTo(L * .5, -w * 1.3, L, -w * .2); ctx.quadraticCurveTo(L * .55, w * .9, 0, 0); ctx.fill();
      ctx.strokeStyle = rgba(darkC, .5); ctx.lineWidth = Math.max(1, w * .06); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(L * .95, -w * .2); ctx.stroke(); return;
    }
    if (style === 'flame') { // licking flame tongue
      const f = Math.sin(t * 18 + i) * .08;
      ctx.fillStyle = P.accent; ctx.beginPath(); ctx.moveTo(0, -w * .3); ctx.bezierCurveTo(L * .3, -w * (1.1 + f), L * .7, -w * .2, L, -w * (.7 + f)); ctx.bezierCurveTo(L * .7, w * .5, L * .3, w * .6, 0, w * .3); ctx.fill();
      ctx.fillStyle = rgba('#ffffff', .55); ctx.beginPath(); ctx.moveTo(0, -w * .1); ctx.bezierCurveTo(L * .3, -w * .5, L * .5, -w * .1, L * .7, -w * .4); ctx.bezierCurveTo(L * .45, w * .2, L * .2, w * .2, 0, w * .1); ctx.fill(); return;
    }
    if (style === 'blade') { ctx.fillStyle = lightC; ctx.beginPath(); ctx.moveTo(0, -w); ctx.lineTo(L, 0); ctx.lineTo(0, w); ctx.closePath(); ctx.fill(); ctx.fillStyle = rgba(darkC, .35); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(L, 0); ctx.lineTo(0, w); ctx.fill(); return; }
    // paper: two facets and a crease
    const up = [[0, 0], [0, -w * .3], [L * .3, -w * .85], [L * .46, -w * .5], [L * .7, -w * .78], [L * .82, -w * .42], [L, -w * .62]], lo = [[0, 0], [L, -w * .62], [L * .8, w * .05], [L * .6, w * .4], [L * .34, w * .5], [0, w * .3]];
    poly(ctx, up, lightC); poly(ctx, lo, darkC);
    ctx.strokeStyle = 'rgba(255,248,236,.8)'; ctx.lineWidth = Math.max(1, w * .03); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(L, -w * .62); ctx.stroke();
  }
  function poly(ctx, pts, fill) { ctx.fillStyle = fill; ctx.beginPath(); pts.forEach(([x, y], k) => (k ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); ctx.fill(); }
  function star(ctx, r) { ctx.beginPath(); for (let k = 0; k < 10; k++) { const a = k / 10 * TAU - Math.PI / 2, rr = k % 2 ? r * .45 : r; ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); } ctx.closePath(); ctx.fill(); }

  E.sparks = (ctx, t, o, P) => { // bright streaks with gravity; length follows speed
    const { R, dur, count, rand } = base(o, ctx); if (t > dur) return false;
    ctx.lineCap = 'round';
    for (let i = 0; i < count; i++) {
      const a = -Math.PI / 2 + (rand() - .5) * (o.spread || 2.6), v = R * (1.5 + rand() * 1.8), g = R * 3;
      const p = tt => [o.x + Math.cos(a) * v * tt, o.y + Math.sin(a) * v * tt + .5 * g * tt * tt];
      const u = t / dur, [x1, y1] = p(t), [x0, y0] = p(Math.max(0, t - .045));
      ctx.strokeStyle = rgba(i % 3 ? P.accent : P.white, 1 - u); ctx.lineWidth = Math.max(1, R * .025 * (1 - u));
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    }
    return true;
  };

  E.smoke = (ctx, t, o, P) => { // soft puffs that expand, rise, slow and fade
    const { R, dur, count, rand } = base(o, ctx); const life = dur * 1.6; if (t > life) return false;
    for (let i = 0; i < Math.ceil(count / 2); i++) {
      const a = (rand() - .5) * Math.PI * 1.2 - Math.PI / 2, sp = R * (.4 + rand() * .5), u = clamp(t / life), d = ease.out(u) * sp;
      const r = R * (.12 + .25 * ease.out(u)) * (.7 + rand() * .6), x = o.x + Math.cos(a) * d, y = o.y + Math.sin(a) * d - u * R * .3;
      const g = ctx.createRadialGradient(x, y, 0, x, y, r); const c = o.color || P.paper;
      g.addColorStop(0, rgba(c, .55 * (1 - u))); g.addColorStop(1, rgba(c, 0)); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
    }
    return true;
  };

  E.glow = (ctx, t, o, P) => { // a soft halo that swells and fades (also the reduced-motion stand-in)
    const { R, dur } = base(o, ctx); if (t > dur) return false; const u = t / dur, a = Math.sin(u * Math.PI);
    const g = ctx.createRadialGradient(o.x, o.y, 0, o.x, o.y, R); g.addColorStop(0, rgba(o.color || P.light, .8 * a)); g.addColorStop(1, rgba(o.color || P.light, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(o.x, o.y, R, 0, TAU); ctx.fill(); return true;
  };

  E.charge = (ctx, t, o, P) => { // particles drawn INTO a point before a big change (anticipation)
    const { R, dur, count, rand } = base(o, ctx); const d = o.duration || .6; if (t > d) return false;
    for (let i = 0; i < count; i++) {
      const a = rand() * TAU, st = rand() * .4 * d, u = clamp((t - st) / (d - st)); if (u <= 0) continue;
      const r = R * (1.1 - ease.in(u)); ctx.fillStyle = rgba(P.light, Math.sin(u * Math.PI));
      ctx.beginPath(); ctx.arc(o.x + Math.cos(a) * r, o.y + Math.sin(a) * r, Math.max(1, R * .025), 0, TAU); ctx.fill();
    }
    return E.glow(ctx, t, { ...o, duration: d }, P) || true;
  };

  E.flash = (ctx, t, o, P) => { // ONE frame-ish screen flash; never repeat within a second
    const d = o.duration || .1; if (t > d) return false; ctx.fillStyle = rgba(o.color || P.light, (1 - t / d) * .75);
    ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height); return true;
  };

  E.foxfire = (ctx, t, o, P) => { // spirit flames orbiting a point (in front and behind)
    const { R } = base(o, ctx); const hold = o.hold != null ? o.hold : 1.5; if (t > hold + .4) return false;
    const ob = t < .45 ? ease.out(t / .45) : t > hold ? 1 - (t - hold) / .4 : 1, n = o.count || 9;
    for (let k = 0; k < n; k++) {
      const a = t * .9 + k * TAU / n, dep = Math.sin(a), x = o.x + Math.cos(a) * R * 1.1 * ob, y = o.y + dep * R * .5 * ob, s = R * .08 * (.75 + .3 * dep) * (1 + Math.sin(t * 13 + k) * .06);
      const g = ctx.createRadialGradient(x, y, 0, x, y, s * 2.4); g.addColorStop(0, rgba(P.light, .7 * ob)); g.addColorStop(1, rgba(P.light, 0)); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, s * 2.4, 0, TAU); ctx.fill();
      ctx.fillStyle = rgba(P.white, ob); ctx.beginPath(); ctx.moveTo(x, y - s * 1.6); ctx.bezierCurveTo(x + s * .7, y - s * .8, x + s, y + s * .2, x, y + s * .7); ctx.bezierCurveTo(x - s, y + s * .2, x - s * .7, y - s * .8, x, y - s * 1.6); ctx.fill();
    }
    return true;
  };

  E.trail = (ctx, t, o, P) => { // a fading ribbon behind a moving point: o.path(t) -> [x,y]
    const life = o.life || .45, d = o.duration || 2; if (t > d + life) return false;
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    for (let k = 0; k < 18; k++) {
      const t1 = t - k * life / 18, t0 = t1 - life / 18; if (t0 < 0 || t1 > d) continue;
      const [x0, y0] = o.path(t0), [x1, y1] = o.path(t1); ctx.strokeStyle = rgba(o.color || P.paper, .55 * (1 - k / 18));
      ctx.lineWidth = (o.width || 8) * (1 - k / 18); ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    }
    return true;
  };

  /* Recipes: measured sequences that combine effects (times in seconds from the trigger). */
  const RECIPES = {
    // matched to a famous streak celebration's timing, drawn with your own parts and palette
    'big-transform': [['charge', 0, { duration: .5 }], ['flash', .5], ['flood', .52, { hold: 1.5 }], ['wings', .55, { hold: 1.4 }], ['foxfire', .6, { hold: 1.4 }]],
    'level-up': [['charge', 0, { duration: .35 }], ['ring', .35], ['burst', .37, { shape: 'star' }], ['confetti', .4]],
    'like': [['ring', 0, { tier: 'small' }], ['burst', .02, { tier: 'small' }]],
    'coin': [['sparks', 0, { tier: 'small' }], ['glow', 0, { tier: 'small' }]],
    'land': [['smoke', 0, { tier: 'small' }], ['shockwave', 0, { tier: 'tiny' }]],
  };

  function create(canvas, cfg = {}) {
    const ctx = canvas.getContext('2d'), P = cfg.palette || palette(), live = [];
    const reduce = cfg.reducedMotion != null ? cfg.reducedMotion : (root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches);
    let lastFlash = -9, clock = 0, raf = 0;
    function play(name, o = {}) {
      if (RECIPES[name]) { RECIPES[name].forEach(([e, at, extra]) => live.push({ name: e, start: clock + at, o: { ...o, ...(extra || {}) } })); kick(); return; }
      if (reduce && name !== 'glow') { name = 'glow'; o = { ...o, tier: 'small' }; }
      if (name === 'flash') { if (clock - lastFlash < 1) return; lastFlash = clock; }
      live.push({ name, start: clock, o }); kick();
    }
    function drawAt(t) { // pure render of every live effect at clock t (for scrubbing/capture)
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      for (let i = live.length - 1; i >= 0; i--) { const f = live[i]; const lt = t - f.start; if (lt < 0) continue; if (!E[f.name](ctx, lt, f.o, P) && !cfg.keep) live.splice(i, 1); }
    }
    let last = 0;
    function tick(now) { const dt = last ? Math.min(.05, (now - last) / 1000) : 1 / 60; last = now; clock += dt; drawAt(clock); raf = live.length ? requestAnimationFrame(tick) : (last = 0, 0); }
    function kick() { if (!raf && root.requestAnimationFrame) raf = requestAnimationFrame(tick); }
    return { play, drawAt, get clock() { return clock; }, set clock(v) { clock = v; }, palette: P, live };
  }

  const api = { create, palette, TIERS, EFFECTS: Object.keys(E), RECIPES, effects: E, ease, rng };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AliveFX = api;
})(typeof window !== 'undefined' ? window : globalThis);
