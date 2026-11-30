// capture_rive.mjs - render a Rive state machine in headless Chromium, fire a view-model trigger,
// and save frames for tools/analyze_motion.py and tools/strip.py.
//
//   node tools/capture_rive.mjs file.riv --sm Main --trigger hop --frames 16 --dt 60 --out frames/hop
//     [--w 480 --h 700] [--bg "#1b1d2a"] [--rive path/to/rive.js] [--wasm path/to/rive.wasm]
//
// Needs: playwright (with Chromium) and the @rive-app/canvas build (rive.js + rive.wasm) on disk.
// No network is used: everything is served from a local HTTP server.
// MIT License. Part of the "alive" animation skill.
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
// resolve playwright from the current project, NODE_PATH or a global install
const require = createRequire(path.join(process.cwd(), 'noop.js'));
const { chromium } = require('playwright');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const riv = args[0];
if (!riv) { console.error('usage: node tools/capture_rive.mjs file.riv --sm Main --trigger hop --out frames/hop'); process.exit(2); }
const sm = opt('sm', 'State Machine 1'), trig = opt('trigger', null), N = +opt('frames', 16), dt = +opt('dt', 60);
const W = +opt('w', 480), H = +opt('h', 700), bg = opt('bg', '#1b1d2a'), out = opt('out', 'frames');
const riveJs = path.resolve(opt('rive', 'rive.js')), wasm = path.resolve(opt('wasm', 'rive.wasm'));
fs.mkdirSync(out, { recursive: true });

const page = `<!doctype html><html><body style="margin:0;background:${bg}">
<canvas id="c" width="${W}" height="${H}" style="width:${W}px;height:${H}px"></canvas>
<script src="/rive.js"></script><script>
rive.RuntimeLoader.setWasmUrl('/rive.wasm');
const r = new rive.Rive({ src: '/file.riv', canvas: document.getElementById('c'), stateMachines: ${JSON.stringify(sm)},
  autoplay: true, autoBind: true,
  layout: new rive.Layout({ fit: rive.Fit.Contain, alignment: rive.Alignment.BottomCenter }),
  onLoad: () => { r.resizeDrawingSurfaceToCanvas(); window.VM = r.viewModelInstance; window.R = r; window.ready = true; } });
</script></body></html>`;
const files = { '/': [page, 'text/html'], '/rive.js': [riveJs, 'text/javascript'], '/rive.wasm': [wasm, 'application/wasm'], '/file.riv': [path.resolve(riv), 'application/octet-stream'] };
const srv = http.createServer((q, s) => {
  const f = files[q.url.split('?')[0]]; if (!f) { s.statusCode = 404; return s.end(); }
  s.setHeader('Content-Type', f[1]); f[0] === page ? s.end(page) : fs.createReadStream(f[0]).pipe(s);
}).listen(0);
const port = srv.address().port;

const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: W, height: H } });
await p.goto(`http://localhost:${port}/`);
await p.waitForFunction(() => window.ready, null, { timeout: 15000 });
await p.waitForTimeout(1200);
const props = await p.evaluate(() => window.VM ? window.VM.properties.map(x => x.name + ':' + x.type) : []);
console.log('view model:', props.join(' ') || '(none)');
if (trig) {
  const ok = await p.evaluate(t => { try { window.VM.trigger(t).trigger(); return true; } catch (e) { return false; } }, trig);
  if (!ok) console.error('could not fire trigger', trig);
}
for (let i = 0; i < N; i++) {
  await p.screenshot({ path: path.join(out, `f_${String(i).padStart(3, '0')}.png`) });
  await p.waitForTimeout(dt);
}
await b.close(); srv.close();
console.log(`saved ${N} frames to ${out} at ~${dt} ms. Next: python3 tools/analyze_motion.py ${out} --dt ${dt / 1000}`);
