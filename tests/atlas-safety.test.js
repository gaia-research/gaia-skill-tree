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

// ── Redaction, on a tiny registry ───────────────────────────────────────────
// public/skill is named. hidden/one is at one star. both/listed sits in a public bucket at
// three stars AND in awaitingClassification: the withholding wins everywhere.
const path = require('node:path');
const NAMED = {
  buckets: { one: [
    { id: 'public/skill', contributor: 'public', level: '3★', genericSkillRef: 'one', overallTrustGrade: 'B', trustMagnitude: 60 },
    { id: 'hidden/one', contributor: 'hidden', level: '1★', genericSkillRef: 'one' },
    { id: 'both/listed', contributor: 'both', level: '3★', genericSkillRef: 'one', overallTrustGrade: 'B', trustMagnitude: 70 },
  ] },
  awaitingClassification: [{ id: 'both/listed', contributor: 'both', level: '3★' }],
};
const FILES = {
  'graph/gaia.json': { skills: [{ id: 'one', name: 'One' }] },
  'graph/named/index.json': NAMED,
  'api/v1/leaderboard.json': { rows: ['public/skill', 'hidden/one', 'both/listed'].map((id) => ({ id, trustMagnitude: 60, grade: 'B', level: '3★', branch: 'standard', typeBreakdown: {} })) },
  'graph/ledger/data.json': { rows: ['public/skill', 'hidden/one', 'both/listed'].map((id) => ({ skillId: id, tm: 60, grade: 'B', currentStars: '3★', branch: 'standard' })) },
};

function fixture(files) {
  const sandbox = { console, URL, URLSearchParams, Promise, Math, JSON, Date, setTimeout };
  sandbox.window = sandbox;
  sandbox.fetch = (resource) => {
    const clean = String(resource).split('?')[0].replace(/^(\.\.\/)+/, '');
    const found = Object.prototype.hasOwnProperty.call(FILES, clean);
    return Promise.resolve({ ok: found, status: found ? 200 : 404, json: () => Promise.resolve(found ? FILES[clean] : {}) });
  };
  const context = vm.createContext(sandbox);
  for (const name of files) vm.runInContext(fs.readFileSync(path.join('docs/js', name), 'utf8'), context, { filename: name });
  return sandbox;
}

test('the registry withholds a skill that is awaiting classification, even when a bucket lists it', async () => {
  const reg = await fixture(['atlas-core.js']).GaiaAtlas.registry();
  assert.equal(reg.byId['public/skill'].redacted, false);
  assert.equal(reg.byId['both/listed'].redacted, true);
  assert.ok(reg.byId['both/listed'].lv < 2, 'a level check alone also fails closed');
  assert.equal(reg.counts.contributors, 1);
  assert.ok(!reg.plates.some((s) => s.id === 'both/listed'));
});

test('the share view opens only for the registry\'s own public record', async () => {
  const share = fixture(['atlas-core.js', 'atlas-share.js']).GaiaAtlasShare;
  assert.equal((await share.resolve('public/skill')).id, 'public/skill');
  // A caller cannot vouch for a record: a fabricated five-star object for a withheld id opens nothing.
  for (const id of ['hidden/one', 'both/listed', 'nobody/nothing']) {
    assert.equal(await share.resolve({ id, lv: 5, redacted: false, c: 'x', slug: 'y' }), null, id);
    assert.equal(await share.resolve(id), null, id);
  }
  // What comes back is the registry's record, not the caller's object.
  const forged = { id: 'public/skill', lv: 6, title: 'Forged' };
  const real = await share.resolve(forged);
  assert.equal(real.lv, 3);
  assert.notEqual(real.title, 'Forged');
  for (const bad of [null, undefined, {}, { id: 7 }, '']) assert.equal(await share.resolve(bad), null);
});

test('leaderboard and Trust Ledger rows follow the registry, not the projection', async () => {
  const sandbox = fixture(['evidence-provenance.js', 'atlas-core.js', 'atlas-leaderboard.js', 'atlas-evidence.js']);
  const A = sandbox.GaiaAtlas;
  const board = await A.renderStatic('leaderboard', '');
  const ledger = await A.renderStatic('ledger', '');
  for (const [name, markup] of [['leaderboard', board], ['ledger', ledger]]) {
    assert.ok(markup.includes('public/skill'), name + ' lists the public skill');
    assert.ok(!markup.includes('both/listed') && !markup.includes('both%2Flisted') && !markup.includes('@both'), name + ' hides the skill awaiting classification');
    assert.ok(!markup.includes('hidden/one'), name + ' hides the one-star skill');
  }
});
