// ACF-244: screenshot model-viewer panes (WebGL via SwiftShader in headless Chromium).
// node shoot.js <chrome> <jobs.json>   jobs = [{url, out, wait_ms}]
const puppeteer = require(process.env.ZEP_PUPPETEER || '/opt/claude-tools/lib/node_modules/puppeteer');
(async () => {
  const [exe, jobsFile] = process.argv.slice(2);
  const jobs = JSON.parse(require('fs').readFileSync(jobsFile, 'utf8'));
  const b = await puppeteer.launch({ executablePath: exe, headless: 'new',
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'] });
  try {
    for (const j of jobs) {
      const p = await b.newPage();
      await p.setViewport({ width: j.size || 900, height: j.size || 900 });
      // any error = no picture: a missing texture draws black, and a card with one must never be written (ACI-522)
      const errs = new Set();
      const file = u => decodeURIComponent(u.replace(/^.*\/modelviewer\//, '').split('?')[0]);
      const ours = u => !u.endsWith('/favicon.ico');   // the browser's own request, not part of the picture
      p.on('pageerror', e => errs.add(e.message));
      p.on('response', r => { if (r.status() >= 400 && ours(r.url())) errs.add(`missing file (${r.status()}): ${file(r.url())}`); });
      p.on('requestfailed', r => { if (ours(r.url())) errs.add(`file not loaded (${(r.failure() || {}).errorText}): ${file(r.url())}`); });
      await p.goto(j.url, { waitUntil: 'load', timeout: 90000 });
      // the pane's own overlay (scale bar, zoom buttons, status) is not part of the picture
      await p.addStyleTag({ content: 'body > *:not(canvas) { display: none !important; } canvas { display: block !important; }' });
      await new Promise(r => setTimeout(r, j.wait_ms || 15000));
      // the pane's status line reads 'loading N…' until every file is in, or says why the viewer crashed
      const state = () => p.$eval('#status', e => e.textContent).catch(() => '');
      for (let k = 0; k < 30 && (await state()).startsWith('loading'); k++) await new Promise(r => setTimeout(r, 1000));
      const st = await state();
      if (/^(loading|viewer crashed|WebGL)/.test(st)) errs.add(st);
      if (!errs.size) await p.screenshot({ path: j.out });
      console.log(JSON.stringify({ out: j.out, errors: [...errs] }));
      await p.close();
    }
  } finally { await b.close(); }
})();
