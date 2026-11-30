// Render any animation page to MP4 and/or GIF (for social posts, store previews, reviews).
//   node tools/render_video.mjs page.html out.mp4 [--gif out.gif] [--fps 30] [--duration 2.5]
//        [--width 720 --height 720] [--selector '#stage'] [--scale 2]
// The page is stepped frame by frame (no dropped frames), using the first that exists:
//   window.renderAt(t)  ->  Web Animations (document.getAnimations())  ->  lottie (window.anim)
// Needs: playwright (Chromium) and ffmpeg.
import { createRequire } from 'module';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { execFileSync } from 'child_process';
const require = createRequire(path.join(process.cwd(), 'x.js'));
const { chromium } = require('playwright');
const a = process.argv.slice(2);
const opt = (k, d) => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : d; };
const [page, out] = a;
if (!page || !out) { console.error('usage: node render_video.mjs page.html out.mp4 [--gif out.gif] [--fps 30] [--duration s]'); process.exit(1); }
const fps = +opt('fps', 30), W = +opt('width', 720), H = +opt('height', 720), scale = +opt('scale', 1);
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'alive-vid-'));
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: scale });
const url = /^https?:/.test(page) ? page : 'file://' + path.resolve(page);
await p.goto(url); await p.waitForTimeout(300);
const dur = +opt('duration', await p.evaluate(() => window.DURATION || (document.getAnimations()[0]?.effect.getTiming().duration / 1000) || (window.anim ? window.anim.totalFrames / window.anim.frameRate : 2)));
const sel = opt('selector', null);
const el = sel ? await p.$(sel) : null;
const n = Math.round(dur * fps);
for (let i = 0; i < n; i++) {
  const t = i / fps;
  await p.evaluate(t => {
    if (window.renderAt) return window.renderAt(t);
    const an = document.getAnimations();
    if (an.length) return an.forEach(x => { x.pause(); x.currentTime = t * 1000; });
    if (window.anim) window.anim.goToAndStop(t * window.anim.frameRate, true);
  }, t);
  const f = path.join(tmp, `f_${String(i).padStart(5, '0')}.jpg`);
  if (el) await el.screenshot({ path: f, type: 'jpeg', quality: 92 }); else await p.screenshot({ path: f, type: 'jpeg', quality: 92 });
}
await b.close();
const inArgs = ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', path.join(tmp, 'f_%05d.jpg')];
const tmpOut = out.replace(/\.mp4$/, '.part.mp4');
execFileSync('ffmpeg', [...inArgs, '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmpOut]);
fs.renameSync(tmpOut, out);
const gif = opt('gif', null);
if (gif) execFileSync('ffmpeg', [...inArgs, '-vf', `fps=${Math.min(fps, 20)},scale=${Math.min(W * scale, 400)}:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=64:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4`, gif]);
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`wrote ${out}${gif ? ' and ' + gif : ''}: ${n} frames, ${dur.toFixed(2)} s at ${fps} fps`);
