// Render a Lottie JSON to PNG frames with the real lottie-web player (to check an export frame by frame).
//   node tools/render_lottie.mjs animation.json out_frames/ [--fps 30] [--width 600] [--bg #ffffff]
// Needs: playwright (Chromium) and lottie-web (npm i lottie-web) resolvable from the current folder.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
const require = createRequire(path.join(process.cwd(), 'x.js'));
const { chromium } = require('playwright');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const [inp, out] = args;
if (!inp || !out) { console.error('usage: node render_lottie.mjs anim.json out_dir [--fps 30] [--width 600] [--bg #fff]'); process.exit(1); }
const lottiePath = require.resolve('lottie-web/build/player/lottie.min.js');
const data = JSON.parse(fs.readFileSync(inp, 'utf8'));
const W = +opt('width', data.w), H = Math.round(W * data.h / data.w), bg = opt('bg', '#ffffff');
const fps = +opt('fps', data.fr);
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: W, height: H } });
const errs = []; p.on('pageerror', e => errs.push(e.message));
await p.setContent(`<body style="margin:0;background:${bg}"><div id="a" style="width:${W}px;height:${H}px"></div></body>`);
await p.addScriptTag({ path: lottiePath });
await p.evaluate(d => { window.anim = lottie.loadAnimation({ container: document.getElementById('a'), renderer: 'svg', loop: false, autoplay: false, animationData: d }); }, data);
const n = Math.round((data.op - data.ip) / data.fr * fps);
for (let i = 0; i < n; i++) {
  await p.evaluate(f => window.anim.goToAndStop(f, true), data.ip + i * data.fr / fps);
  await p.screenshot({ path: path.join(out, `f_${String(i).padStart(4, '0')}.png`) });
}
console.log(`rendered ${n} frames to ${out}` + (errs.length ? `; page errors: ${errs[0]}` : ''));
await b.close();
