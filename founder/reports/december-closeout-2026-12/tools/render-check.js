// Render the site at the closeout source tip on desktop and phone widths.
// Serves docs/ from a local static server started by the caller (BASE env),
// captures viewport screenshots, console errors and a few rendered counts,
// and checks that the three parity JSON files are served byte-identical to git.
// Usage: BASE=http://127.0.0.1:8765 OUT=<dir> node render-check.js
const { chromium } = require('playwright');
const crypto = require('crypto');
const fs = require('fs');
const { execSync } = require('child_process');

const BASE = process.env.BASE;
const OUT = process.env.OUT;
const TIP = '1a8b762439ccf2b525ce9c51bcd97df207188932';
const pages = [
  ['home', '/'],
  ['skills', '/named/'],
  ['dossier-agent-reach', '/named/report.html?id=panniantong/agent-reach'],
  ['trust-ledger', '/trust/ledger/'],
  ['leaderboard', '/trust/leaderboard/'],
];
const widths = [
  ['desktop', { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 }],
  ['phone', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }],
];
const parityFiles = ['graph/ledger/data.json', 'api/v1/leaderboard.json', 'graph/named/index.json'];

(async () => {
  const receipt = { tip: TIP, base: BASE, capturedAtUtc: new Date().toISOString(), parity: [], captures: [] };
  for (const f of parityFiles) {
    const gitBytes = execSync(`git show ${TIP}:docs/${f}`, { maxBuffer: 1 << 28 });
    const res = await fetch(`${BASE}/${f}`);
    const served = Buffer.from(await res.arrayBuffer());
    const h = (b) => crypto.createHash('sha256').update(b).digest('hex');
    receipt.parity.push({ file: `docs/${f}`, status: res.status, gitSha256: h(gitBytes), servedSha256: h(served), identical: h(gitBytes) === h(served) });
  }
  const browser = await chromium.launch();
  for (const [wname, opts] of widths) {
    const ctx = await browser.newContext(opts);
    for (const [pname, path] of pages) {
      const page = await ctx.newPage();
      const errors = [];
      page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
      page.on('console', (m) => { if (m.type() === 'error') errors.push(`console: ${m.text().slice(0, 200)}`); });
      const resp = await page.goto(BASE + path, { waitUntil: 'networkidle', timeout: 60000 });
      await page.waitForTimeout(2500);
      const file = `${OUT}/${pname}-${wname}.png`;
      await page.screenshot({ path: file });
      const info = await page.evaluate(() => ({
        title: document.title,
        bodyText: document.body.innerText.length,
        tableRows: document.querySelectorAll('tbody tr').length,
        horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
      }));
      receipt.captures.push({ page: pname, path, width: wname, status: resp && resp.status(), screenshot: file, errors, ...info });
      await page.close();
    }
    await ctx.close();
  }
  await browser.close();
  fs.writeFileSync(`${OUT}/render-receipt.json`, JSON.stringify(receipt, null, 1) + '\n');
  for (const c of receipt.captures) console.log(c.width, c.page, c.status, 'rows', c.tableRows, 'overflow', c.horizontalOverflow, 'errors', c.errors.length);
  for (const p of receipt.parity) console.log(p.file, p.status, p.identical);
})();
