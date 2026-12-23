const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { makeDocument, inventory } = require('./fixtures/fakeDom.js');

const source = fs.readFileSync('docs/benchmarks/_shared/leaderboard.js', 'utf8');

// Runs the shared leaderboard renderer against a fake page whose API answers
// with `payload`, and resolves to the mount element once it has rendered.
async function renderRows(rows, failWith) {
  const document = makeDocument();
  const mount = document.addElementById('lb-content');
  mount.setAttribute('data-benchmark', 'fx');
  const window = { location: { protocol: 'http:', pathname: '/benchmarks/fx/' } };
  const fetch = () => (failWith
    ? Promise.reject(failWith)
    : Promise.resolve({ ok: true, json: () => Promise.resolve({ benchmarkId: 'fx', unit: 'pct', rows }) }));
  vm.runInNewContext(source, { window, document, fetch, console });
  await new Promise((resolve) => setTimeout(resolve, 0));
  return mount;
}

function attestorCells(mount) {
  const cells = [];
  mount.walk((n) => { if (n.className === 'lb-attns') cells.push(n); });
  return cells;
}

const HOSTILE = '<img src=x onerror=alert(1)>';

test('http and https attestors become links that open safely', async () => {
  const mount = await renderRows([
    { skillId: 'a/b', score: 90, provenance: 'verified', attestor: 'https://github.com/o/r/actions/runs/1' },
    { skillId: 'c/d', score: 80, provenance: 'verified', attestor: 'http://example.org/x?a=1&b=2' },
  ]);
  const [one, two] = attestorCells(mount);
  assert.equal(one.children[0].tag, 'a');
  assert.equal(one.children[0].attrs.href, 'https://github.com/o/r/actions/runs/1');
  assert.equal(one.children[0].attrs.target, '_blank');
  assert.equal(one.children[0].attrs.rel, 'noopener');
  assert.equal(one.children[0].textContent, 'github.com/o/r/actions/runs/1');
  assert.equal(two.children[0].attrs.href, 'http://example.org/x?a=1&b=2');
});

test('javascript:, data: and other schemes are shown as text, never linked', async () => {
  const bad = ['javascript:alert(1)', 'JaVaScRiPt:alert(1)', ' \tjavascript:alert(1)', 'java\nscript:alert(1)',
    'data:text/html,<script>alert(1)</script>', 'vbscript:x', '//evil.example/x', 'ftp://x.y/z', HOSTILE];
  const mount = await renderRows(bad.map((attestor, i) => ({ skillId: 'p/q' + i, score: 1, provenance: 'reported', attestor })));
  const cells = attestorCells(mount);
  assert.equal(cells.length, bad.length);
  cells.forEach((cell, i) => {
    assert.equal(cell.children.length, 1, bad[i]);
    assert.equal(cell.children[0].tag, '#text', bad[i]);
    assert.equal(cell.children[0].value, bad[i].slice(0, 48), bad[i]);
  });
  const { tags, attrs } = inventory(mount);
  assert.ok(!tags.has('img') && !tags.has('script'));
  for (const a of attrs) assert.doesNotMatch(a, /^on/i);
  // The only anchors are the skill links, and they stay inside named/.
  mount.walk((n) => { if (n.tag === 'a') assert.match(n.attrs.href, /^\/named\//); });
});

test('hostile skill ids, models and dates stay text and attribute values', async () => {
  const mount = await renderRows([
    { skillId: HOSTILE + '/y"z', score: 55, modelRef: '<script>alert(1)</script>', runAt: HOSTILE, provenance: 'verified', attestor: 'https://ok.example/"onclick="x' },
    { skillId: 'a"onmouseover="alert(1)/b', score: 80, modelRef: 'm', runAt: '2026', provenance: 'rejected', attestor: null },
  ]);
  const { tags, attrs } = inventory(mount);
  assert.ok(!tags.has('img') && !tags.has('script') && !tags.has('b'));
  for (const a of attrs) assert.doesNotMatch(a, /^on/i, a);
  const hrefs = [];
  mount.walk((n) => { if (n.tag === 'a') hrefs.push(n.attrs.href); });
  assert.deepEqual(hrefs, [
    '/named/' + HOSTILE + '/y"z.html',
    'https://ok.example/"onclick="x',
    '/named/a"onmouseover="alert(1)/b.html',
  ]);
  assert.ok(mount.textContent.includes(HOSTILE));
  assert.ok(mount.textContent.includes('<script>alert(1)</script>'));
});

test('a failing fetch shows the error as text', async () => {
  const mount = await renderRows(null, new Error(HOSTILE));
  const { tags } = inventory(mount);
  assert.ok(!tags.has('img'));
  assert.ok(mount.textContent.includes('Failed to load leaderboard data'));
  assert.ok(mount.textContent.includes(HOSTILE));
});

test('lanes, ranks and empty state render as before', async () => {
  const mount = await renderRows([
    { skillId: 'a/b', score: 90, provenance: 'ci-reproduced' },
    { skillId: 'c/d', score: 60, provenance: 'mirrored' },
    { skillId: 'e/f', score: null, provenance: 'pending' },
  ]);
  const titles = [];
  mount.walk((n) => { if (n.tag === 'h2') titles.push(n.children[0].value); });
  assert.deepEqual(titles, ['Verified', 'Reported', 'Rejected / no score']);
  const counts = [];
  mount.walk((n) => { if (n.className === 'lb-count') counts.push(n.textContent); });
  assert.deepEqual(counts, ['1', '1', '1']);
  const empty = await renderRows([]);
  assert.equal(empty.textContent, 'No entries match your search.');
});
