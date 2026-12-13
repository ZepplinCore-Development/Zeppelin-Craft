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
      const errs = [];
      p.on('pageerror', e => errs.push(e.message));
      p.on('response', r => { if (r.status() >= 400) errs.push(`${r.status()} ${r.url()}`); });
      await p.goto(j.url, { waitUntil: 'load', timeout: 90000 });
      // the pane's own overlay (scale bar, zoom buttons, status) is not part of the picture
      await p.addStyleTag({ content: 'body > *:not(canvas) { display: none !important; } canvas { display: block !important; }' });
      await new Promise(r => setTimeout(r, j.wait_ms || 15000));
      await p.screenshot({ path: j.out });
      console.log(JSON.stringify({ out: j.out, errors: errs.slice(0, 5) }));
      await p.close();
    }
  } finally { await b.close(); }
})();
