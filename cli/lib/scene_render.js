// ACF-247: drive an offline map scene (pane.html ?scene=map&stepped) in headless Chromium + SwiftShader.
// node scene_render.js <chrome> <job.json>
//   job = {url, outdir, width, height, yaws: [camera yaw per frame], targets: [[x, y, z] orbit target per frame], dt: seconds per frame, load_timeout: s}
// Waits until the page has no file request in flight for 4 s (files stream while the engine runs live), then
// holds the page's own loop and, per frame: sets the camera yaw, advances the engine dt in 3 sub-steps, screenshots.
// Prints one JSON line: {dark (near-black pixel share at the end of settle), pos0, pos, load_s, settle, frames, render_s, pending, errors}.
// SCENE_DEBUG=1 also saves <outdir>/../prehold.png (the live frame at the moment the load gate opened).
const puppeteer = require(process.env.ZEP_PUPPETEER || '/opt/claude-tools/lib/node_modules/puppeteer');
const fs = require('fs');
(async () => {
  const [exe, jobFile] = process.argv.slice(2);
  const job = JSON.parse(fs.readFileSync(jobFile, 'utf8'));
  const b = await puppeteer.launch({ executablePath: exe, headless: 'new',
    args: [...(process.env.ZEP_SCENE_GPU === 'cpu' ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']
                                                    : ['--use-angle=vulkan', '--enable-features=Vulkan']),
           '--ignore-gpu-blocklist', '--no-sandbox'] });
  const errs = [];
  try {
    const p = await b.newPage();
    p.on('pageerror', e => errs.push(String((e && e.message) || e)));
    await p.setViewport({ width: job.width, height: job.height });
    const t0 = Date.now();
    await p.goto(job.url, { waitUntil: 'load', timeout: 90000 });
    await p.addStyleTag({ content: 'body > *:not(canvas) { display: none !important; } canvas { display: block !important; }' });
    // Load gate = the file server's own clock (/__stats: requests so far, seconds since the last finished, responses
    // still being written). The page's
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
      if (st.ready && sv.n > 50 && sv.idle >= 10 && !sv.busy) break;
    }
    const load_s = (Date.now() - t0) / 1000;
    const pos0 = await p.evaluate(() => enginePos());
    if (process.env.SCENE_DEBUG) await p.screenshot({ path: `${job.outdir}/../prehold.png` });
    // then hold the page loop; the first frame's camera may still pull in models: step until a round adds none
    const tgt = (k) => (job.targets && job.targets[k]) || null;   // the orbit target per frame (a slide); null = keep
    await p.evaluate((y, t) => { window.sceneHold = true; cam.yaw = y; if (t) CAM0.target = t; }, job.yaws[0], tgt(0));
    // Calm = a round adds no file requests AND the share of near-black pixels holds: the engine uploads fetched
    // textures a few per frame, and an un-textured model draws black - no new requests alone left the tent, a
    // dwarf or the campfire black in stills.
    const dark = async () => {
      const png = await p.screenshot({ encoding: 'base64' });
      return p.evaluate(async (b64) => {
        const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
        const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
        const g = c.getContext('2d'); g.drawImage(img, 0, 0);
        const d = g.getImageData(0, 0, c.width, c.height).data;
        let n = 0;
        for (let i = 0; i < d.length; i += 4) if (d[i] < 6 && d[i + 1] < 6 && d[i + 2] < 6) n++;
        return n / (d.length / 4);
      }, png);
    };
    let calm = 0, settle = 0, lastDark = await dark(), darkShare = lastDark;
    const minRounds = +(process.env.SCENE_SETTLE_MIN || 0);   // debug: force at least this many rounds
    // at least 4 rounds and 3 calm in a row: uploads can stall on a plateau for 2 rounds (7.7% black held, then cleared)
    // while >1 % of the frame is still black, want 6 calm rounds (plateaus of 2 seen, 5.6 % held then cleared)
    const need = () => (lastDark > 0.01 ? 6 : 3);
    for (; settle < 30 && (calm < need() || settle < Math.max(4, minRounds)); settle++) {
      const before = (await stats()).n;
      await p.evaluate(() => sceneStep(1, 10));
      await new Promise(r => setTimeout(r, 1500));
      darkShare = await dark();
      if (process.env.SCENE_DEBUG) console.error(`settle ${settle}: dark ${darkShare.toFixed(4)}`);
      const still = Math.abs(darkShare - lastDark) < 0.002;
      lastDark = darkShare;
      const after = await stats();
      calm = after.n === before && !after.busy && still ? calm + 1 : 0;
    }
    const t1 = Date.now();
    for (let k = 0; k < job.yaws.length; k++) {
      await p.evaluate((y, t, dt) => { cam.yaw = y; if (t) CAM0.target = t; sceneStep(dt, 3); }, job.yaws[k], tgt(k), job.dt);
      await p.screenshot({ path: `${job.outdir}/f${String(k).padStart(4, '0')}.png` });
    }
    console.log(JSON.stringify({ dark: darkShare, pos0, pos: await p.evaluate(() => enginePos()), load_s, settle, frames: job.yaws.length, render_s: (Date.now() - t1) / 1000, pending, errors: errs.slice(0, 5) }));
  } finally { await b.close(); }
})().catch(e => { console.error(String(e && e.stack || e)); process.exit(1); });
