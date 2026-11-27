// Rules the atlas views must keep whatever the data says (independent review, 2026-11-28):
// links built from data cannot carry a script scheme, a record awaiting classification is never
// named, and a malformed record is skipped instead of breaking the page.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function load(files) {
  const sandbox = { console, URL, URLSearchParams, Promise, Math, JSON, Date, setTimeout };
  sandbox.window = sandbox;
  const context = vm.createContext(sandbox);
  for (const name of files) vm.runInContext(fs.readFileSync('docs/js/' + name, 'utf8'), context, { filename: name });
  return sandbox;
}

test('A.url keeps site paths and http(s), and refuses every other scheme', () => {
  const A = load(['atlas-core.js']).GaiaAtlas;
  assert.equal(A.url('meta/reports/a.html'), 'meta/reports/a.html');
  assert.equal(A.url('/named/'), 'named/');
  assert.equal(A.url('https://example.org/x'), 'https://example.org/x');
  for (const bad of ['javascript:alert(1)', ' JavaScript:alert(1)', 'java\nscript:alert(1)', 'data:text/html,x', 'vbscript:x', '//evil.example/x', '\\\\evil\\x']) {
    assert.equal(A.url(bad), './', bad);
  }
});

test('A.edgeEnds returns both ids or null', () => {
  const A = load(['atlas-core.js']).GaiaAtlas;
  assert.deepEqual({ ...A.edgeEnds({ pairApplicable: true, pair: { from: { id: 'a/b' }, to: { id: 'c/d' } } }) }, { from: 'a/b', to: 'c/d' });
  for (const bad of [null, {}, { pairApplicable: true }, { pairApplicable: true, pair: { from: { id: 'a/b' } } }, { pairApplicable: false, pair: { from: { id: 'a' }, to: { id: 'b' } } }, { pairApplicable: true, pair: { from: {}, to: { id: 'b' } } }]) {
    assert.equal(A.edgeEnds(bad), null);
  }
});

test('a record awaiting classification is never named in the changelog', () => {
  const build = load(['atlas-core.js', 'atlas-changelog.js']).GaiaAtlasChangelog.build;
  const timeline = [{ timestamp: '2026-10-01T00:00:00Z', action: 'rank_up', previousValue: '2★', newValue: '3★' }];
  const named = {
    buckets: { one: [{ id: 'public/skill', name: 'Public Skill', level: '3★', timeline: timeline }] },
    awaitingClassification: [{ id: 'hidden/skill', name: 'Hidden Skill', level: '3★', timeline: timeline }, { name: 'no id', timeline: timeline }],
  };
  const out = build({ skills: [] }, named, { posts: [] });
  const events = out.events || out;
  const text = JSON.stringify(events.map((e) => [e.skill, e.id, e.contributor, e.kind]));
  assert.ok(!text.includes('Hidden Skill') && !text.includes('hidden'), text);
  assert.ok(events.some((e) => e.kind === 'classified'));
});

test('the share view and the projections check the registry record themselves', () => {
  const share = fs.readFileSync('docs/js/atlas-share.js', 'utf8');
  assert.match(share, /function open\(skill, from\) \{[\s\S]{0,200}skill\.redacted \|\| !\(skill\.lv >= 2\)\) return;/);
  for (const name of ['atlas-evidence.js', 'atlas-leaderboard.js']) {
    assert.match(fs.readFileSync('docs/js/' + name, 'utf8'), /!current\.redacted && current\.lv >= 2/, name);
  }
});
