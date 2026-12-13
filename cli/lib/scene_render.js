// ACF-247: drive an offline map scene (pane.html ?scene=map&stepped) in headless Chromium + SwiftShader.
// node scene_render.js <chrome> <job.json>
//   job = {url, outdir, width, height, yaws: [camera yaw per frame], dt: seconds per frame, load_timeout: s}
// Waits until the page has no file request in flight for 4 s (files stream while the engine runs live), then
// holds the page's own loop and, per frame: sets the camera yaw, advances the engine dt in 3 sub-steps, screenshots.
// Prints one JSON line: {pos0, pos, load_s, settle, frames, render_s, pending, errors}.
// SCENE_DEBUG=1 also saves <outdir>/../prehold.png (the live frame at the moment the load gate opened).
const puppeteer = require(process.env.ZEP_PUPPETEER || '/opt/claude-tools/lib/node_modules/puppeteer');
const fs = require('fs');
(async () => {
  const [exe, jobFile] = process.argv.slice(2);
  const job = JSON.parse(fs.readFileSync(jobFile, 'utf8'));
  const b = await puppeteer.launch({ executablePath: exe, headless: 'new',
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
  const errs = [];
  try {
    const p = await b.newPage();
    p.on('pageerror', e => errs.push(String((e && e.message) || e)));
    await p.setViewport({ width: job.width, height: job.height });
    const t0 = Date.now();
    await p.goto(job.url, { waitUntil: 'load', timeout: 90000 });
    await p.addStyleTag({ content: 'body > *:not(canvas) { display: none !important; } canvas { display: block !important; }' });
    // Load gate = the file server's own clock (/__stats: requests so far, seconds since the last). The page's
    // `pending` misses the engine's fetch() calls, and on SwiftShader (~9 fps) the engine post-loads a few files
    // a frame, so requests come in bursts with long silent gaps: wait for 10 s of server silence.
    const stats = () => p.evaluate(() => xfetch('__stats', { cache: 'no-store' }).then(r => r.json()));
    let pending = -1;
    while ((Date.now() - t0) / 1000 < job.load_timeout) {
      await new Promise(r => setTimeout(r, 1000));
      const st = await p.evaluate(() => ({ pending, ready, failed, status: document.getElementById('status').textContent }));
      if (st.failed) throw new Error('viewer: ' + st.status + ' ' + errs.join(' | '));
      pending = st.pending;
      const sv = await stats();
      if (st.ready && sv.n > 50 && sv.idle >= 10) break;
    }
    const load_s = (Date.now() - t0) / 1000;
    const pos0 = await p.evaluate(() => enginePos());
    if (process.env.SCENE_DEBUG) await p.screenshot({ path: `${job.outdir}/../prehold.png` });
    // then hold the page loop; the first frame's camera may still pull in models: step until a round adds none
    await p.evaluate((y) => { window.sceneHold = true; cam.yaw = y; }, job.yaws[0]);
    let calm = 0, settle = 0;
    for (; settle < 30 && calm < 2; settle++) {
      const before = (await stats()).n;
      await p.evaluate(() => sceneStep(1, 10));
      await new Promise(r => setTimeout(r, 1500));
      calm = (await stats()).n === before ? calm + 1 : 0;
    }
    const t1 = Date.now();
    for (let k = 0; k < job.yaws.length; k++) {
      await p.evaluate((y, dt) => { cam.yaw = y; sceneStep(dt, 3); }, job.yaws[k], job.dt);
      await p.screenshot({ path: `${job.outdir}/f${String(k).padStart(4, '0')}.png` });
    }
    console.log(JSON.stringify({ pos0, pos: await p.evaluate(() => enginePos()), load_s, settle, frames: job.yaws.length, render_s: (Date.now() - t1) / 1000, pending, errors: errs.slice(0, 5) }));
  } finally { await b.close(); }
})().catch(e => { console.error(String(e && e.stack || e)); process.exit(1); });
