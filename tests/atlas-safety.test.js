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

function fixture(files, data) {
  const served = data || FILES;
  const sandbox = { console, URL, URLSearchParams, Promise, Math, JSON, Date, setTimeout };
  sandbox.window = sandbox;
  sandbox.fetch = (resource) => {
    const clean = String(resource).split('?')[0].replace(/^(\.\.\/)+/, '');
    const found = Object.prototype.hasOwnProperty.call(served, clean);
    return Promise.resolve({ ok: found, status: found ? 200 : 404, json: () => Promise.resolve(found ? served[clean] : {}) });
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

// ── Founder pass 2 ──────────────────────────────────────────────────────────
test('the Skill Heaven entrance names a skill only when the registry holds it as public', async () => {
  const A = fixture(['atlas-core.js']).GaiaAtlas;
  const markup = (part) => part.text;
  const registry = await A.registry();
  const open = markup(A.heaven(registry.byId['public/skill']));
  assert.ok(open.includes('/summon public/skill'), 'a public skill gets its own summon line');
  assert.ok(open.includes('claude plugin install skill-heaven@gaia-skill-heaven'));
  assert.ok(open.includes('search') && open.includes('does not promise one exact skill'), 'the summon line is labelled as a search');
  const link = new URL(open.match(/class="btn btn-ghost hvn-go" href="([^"]+)"/)[1]);
  assert.ok(link.origin === 'https://gaia-research.github.io' && link.pathname.startsWith('/gaia-skill-heaven/') && open.includes('rel="noopener"'));
  for (const id of ['hidden/one', 'both/listed']) {
    const closed = markup(A.heaven(registry.byId[id]));
    assert.ok(!closed.includes(id) && !closed.includes(id.split('/')[0] + '/'), id + ' is not named');
    assert.ok(closed.includes('/summon'), 'the general form is drawn instead');
  }
  // A forged object cannot name a skill: only its id is read, and the registry decides.
  for (const forged of [{ id: 'hidden/one', lv: 3, redacted: false }, { id: 'both/listed', lv: 5, redacted: false }, { id: 'ghost/unknown', lv: 3 }, { id: 'x/<b>', lv: 3 }, { id: '__proto__', lv: 3 }]) {
    const card = markup(A.heaven(forged));
    assert.ok(!card.includes(forged.id) && card.includes('contributor/skill'), forged.id + ' is not named from a forged object');
  }
  assert.ok(markup(A.heaven({ id: 'public/skill', lv: 0, redacted: true })).includes('/summon public/skill'), 'the public record wins over the caller\'s fields');
  assert.ok(markup(A.heaven('public/skill')).includes('/summon public/skill'), 'an id alone is enough');
  for (const bad of [null, undefined, {}, { id: 7, lv: 3 }]) assert.ok(markup(A.heaven(bad)).includes('contributor/skill'));
  // Before the registry has loaded, nothing is named.
  assert.ok(!markup(fixture(['atlas-core.js']).GaiaAtlas.heaven({ id: 'public/skill', lv: 3 })).includes('public/skill'));
  assert.ok(markup(A.heaven(null, { slim: true })).includes('Open Skill Heaven'));
});

test('leaderboard names take the slash form, and Home groups a contributor\'s same-scored skills', async () => {
  const twin = (slug) => ({ id: 'public/' + slug, contributor: 'public', level: '3★', genericSkillRef: 'one', overallTrustGrade: 'B', trustMagnitude: 60 });
  const files = Object.assign({}, FILES, {
    'graph/named/index.json': { buckets: { one: [twin('skill'), twin('twin'), { id: 'other/solo', contributor: 'other', level: '3★', genericSkillRef: 'one', overallTrustGrade: 'B', trustMagnitude: 60 }] } },
    'api/v1/leaderboard.json': { rows: ['public/skill', 'public/twin', 'other/solo'].map((id) => ({ id, trustMagnitude: 60, grade: 'B', level: '3★', branch: 'standard', typeBreakdown: {} })) },
  });
  const sandbox = fixture(['atlas-core.js', 'atlas-leaderboard.js'], files);
  const A = sandbox.GaiaAtlas;
  const full = await A.renderStatic('leaderboard', '');
  assert.ok(full.includes('>/skill x2<') && full.includes('>/solo<'), 'bars and the ranked list read /name');
  assert.ok(full.includes('@public') && full.includes('@other'), 'handles keep the at sign');
  A.define('compactboard', { parts: { lb: ['leaderboard', { compact: true }] }, render: (state, api) => api.parts.lb.render() });
  const compact = await A.renderStatic('compactboard', '');
  assert.equal((compact.match(/data-bar=/g) || []).length, 2, 'two bars: the grouped pair and the other contributor');
  assert.ok(compact.includes('/skill x2') && compact.includes('1 grouped'));
});

test('grouping uses the exact score shown, never a rounded one', async () => {
  const row = (slug, tm, repo) => ({ id: 'mattpocock/' + slug, trustMagnitude: tm, grade: 'B', level: '3★', branch: 'standard', typeBreakdown: { 'repo-own': repo } });
  const entry = (slug) => ({ id: 'mattpocock/' + slug, contributor: 'mattpocock', level: '3★', genericSkillRef: 'one', overallTrustGrade: 'B' });
  const files = Object.assign({}, FILES, {
    'graph/named/index.json': { buckets: { one: ['diagnose', 'to-tickets', 'same-a', 'same-b'].map(entry) } },
    // diagnose and to-tickets differ by a tenth overall; same-a and same-b tie overall but differ by evidence type.
    'api/v1/leaderboard.json': { rows: [row('diagnose', 94.92, 10), row('to-tickets', 94.82, 10), row('same-a', 60, 30), row('same-b', 60, 31)] },
  });
  const sandbox = fixture(['atlas-core.js', 'atlas-leaderboard.js'], files);
  const all = await sandbox.GaiaAtlas.renderStatic('leaderboard', '');
  assert.ok(all.includes('>/diagnose<') && all.includes('>/to-tickets<'), '94.92 and 94.82 keep their own bars');
  assert.ok(all.includes('>/same-a x2<'), 'an exact tie groups');
  assert.ok(all.includes('1 grouped'));
  // The Repo tab shows each skill's repo score, so the grouping follows that score instead:
  // diagnose and to-tickets tie there (10 each) and group; same-a (30) and same-b (31) split.
  sandbox.GaiaAtlas.define('repoboard', { parts: { lb: ['leaderboard', {}] }, render: (state, api) => { state.lb.tab = 'repo-own'; return api.parts.lb.render(); } });
  const repo = await sandbox.GaiaAtlas.renderStatic('repoboard', '');
  assert.ok(repo.includes('role="tab" type="button" aria-selected="true" data-act="lb.tab" data-tab="repo-own"') || /aria-selected="true"[^>]*data-tab="repo-own"/.test(repo), 'the Repo tab is the active one');
  assert.ok(repo.includes('>/same-a<') && repo.includes('>/same-b<'), '30 and 31 keep their own bars on Repo');
  assert.ok(repo.includes('>/diagnose x2<') && !repo.includes('>/to-tickets<'), 'an exact tie on the Repo score groups');
  assert.ok(repo.includes('1 grouped'));
});

// ── Founder pass 3 ──────────────────────────────────────────────────────────
test('the Trust Methodology page reads its numbers from the live scoring configuration', async () => {
  // The published type list names one type that the site configuration is made to lack here.
  const published = { types: [{ id: 'arxiv', magnitude: 'ignored: the configuration has it', weight: 9 }, { id: 'engagement', magnitude: 'min(60.0, 15.0 * log10(likes))', weight: 0.7, cap: 60, gradeCeiling: 'B', freshness: 'declared decay', plateau: [1, 0.5, 0.25], maxEntriesPerSkill: 3 }] };
  const sandbox = fixture(['tm-config.js', 'evidence-provenance.js', 'atlas-core.js', 'atlas-evidence.js'], Object.assign({}, FILES, { 'api/v1/evidence-types.json': published }));
  const TM = sandbox.TM_CONFIG;
  const engagement = TM.TYPES.engagement;
  delete TM.TYPES.engagement;
  const page = await sandbox.GaiaAtlas.renderStatic('method', '');
  for (const key of Object.keys(TM.TYPES)) assert.ok(page.includes('>' + key + '<'), key + ' has a row');
  assert.ok(page.includes(TM.TYPES['github-stars-own'].formula.replace(/&/g, '&amp;')));
  assert.ok(page.includes('TM ≥ ' + TM.OVERALL_GRADES[0].floor) && page.includes(String(TM.SUITE_COMPONENT_REPOSITORY_CAP)));
  // Change the configuration and the page follows: nothing numeric is typed into the view.
  TM.OVERALL_GRADES.forEach((g) => { if (g.grade === 'S') g.floor = 777; });
  TM.TYPES.arxiv.weight = 3.25; TM.TYPES.arxiv.cap = 4321;
  TM.YGGDRASIL_III.suiteRepositoryBaselineCap = 12.5;
  const changed = await sandbox.GaiaAtlas.renderStatic('method', '');
  assert.ok(changed.includes('TM ≥ 777') && !changed.includes('TM ≥ 250'));
  assert.ok(changed.includes('×3.25') && changed.includes('>4321<') && changed.includes('>12.5<'));
  // The math is stated once: the general formula carries no creator or engagement term of its
  // own (the social type's formula already shows them), and the page does not claim that every
  // number comes from the configuration.
  const formula = page.slice(page.indexOf('class="formula"'), page.indexOf('</div>', page.indexOf('class="formula"')));
  assert.ok(formula.includes('min(magnitude, cap) × weight × freshness') && !/creator|engagement/.test(formula));
  assert.ok(!page.includes('Every number on this page') && page.includes('Codex rule'));
  // The sum caps the social rows as a group, as the engine does.
  assert.ok(page.includes('min(Σ social-signal row scores, ' + TM.TYPES['social-signal'].cap + ')'));
  // A type the engine scores and the configuration lacks is shown from the published list, marked,
  // and the gap is stated with its issue; a type the configuration has is never taken from that list.
  assert.ok(page.includes('>engagement<') && page.includes('engine only') && page.includes('min(60.0, 15.0 * log10(likes))') && page.includes('none applied by the engine. The published contract declares: declared decay'));
  assert.ok(page.includes('Not yet in the site configuration') && page.includes('issues/2549'));
  assert.ok(!page.includes('ignored: the configuration has it') && !page.includes('×9'));
  // Once the configuration carries the type, the note and the mark go away by themselves. The
  // decay that the engine and the published list disagree on is still stated.
  TM.TYPES.engagement = Object.assign({}, engagement, { formula: 'now in the configuration' });
  const closed = await sandbox.GaiaAtlas.renderStatic('method', '');
  assert.ok(!closed.includes('engine only') && !closed.includes('Not yet in the site configuration') && closed.includes('now in the configuration'));
  assert.ok(closed.includes('none applied by the engine. The published contract declares: declared decay'));
  assert.ok(page.includes(TM.OVERALL_GRADES.filter((g) => g.grade === 'S')[0].note.replace(/&/g, '&amp;').replace(/≥/g, '≥')), 'the S gate is quoted from the configuration');
});

test('the Skills filter offers six stars', async () => {
  const sandbox = fixture(['atlas-core.js', 'atlas-skills.js'], Object.assign({}, FILES, { 'graph/arbor/runtime/index.json': { subjects: [] }, 'graph/arbor/edges.json': { edges: [] } }));
  const page = await sandbox.GaiaAtlas.renderStatic('skills', '');
  const text = typeof page === 'string' ? page : Object.values(page).join('');
  assert.ok(/data-[a-z-]*="l6"/.test(text) && text.includes('6★'), 'a 6★ chip is drawn');
});

// META §6.1, founder ruling 2026-12-01: By capability lists a capability's Origin holders first,
// then rank, Trust Magnitude and id. A support skill ranked above the Origin holder would lead
// the bucket on rank alone; it must not here. The Ledger keeps the registry's ranked order.
test('By capability lists Origin holders first; the Ledger keeps rank order', async () => {
  const named = { buckets: { one: [
    { id: 'support/high', contributor: 'support', level: '4★', genericSkillRef: 'one', overallTrustGrade: 'A', trustMagnitude: 120, origin: false, role: 'variant' },
    { id: 'origin/low', contributor: 'origin', level: '3★', genericSkillRef: 'one', overallTrustGrade: 'B', trustMagnitude: 60, origin: true, role: 'origin' },
    { id: 'other/three', contributor: 'other', level: '3★', genericSkillRef: 'one', overallTrustGrade: 'B', trustMagnitude: 90, origin: false, role: 'variant' },
  ] } };
  const sandbox = fixture(['atlas-core.js'], Object.assign({}, FILES, { 'graph/named/index.json': named, 'graph/arbor/runtime/index.json': { subjects: [] }, 'graph/arbor/edges.json': { edges: [] } }));
  const A = sandbox.GaiaAtlas;
  // Keep the Skills page definition so it can be drawn with a chosen view.
  let skills = null;
  sandbox.GaiaAtlas = Object.assign({}, A, { define: (name, view) => { if (name === 'skills') skills = view; A.define(name, view); } });
  vm.runInContext(fs.readFileSync(path.join('docs/js', 'atlas-skills.js'), 'utf8'), sandbox, { filename: 'atlas-skills.js' });
  sandbox.GaiaAtlas = A;
  const drawn = async (view) => {
    A.define('skills-' + view, Object.assign({}, skills, { state: (data) => Object.assign(skills.state(data), { view }) }));
    const out = await A.renderStatic('skills-' + view, '');
    return typeof out === 'string' ? out : Object.values(out).join('');
  };
  const order = (markup) => ['support/high', 'origin/low', 'other/three']
    .map((id) => [id, markup.indexOf('/' + id.split('/')[1])])
    .filter((pair) => pair[1] >= 0).sort((a, b) => a[1] - b[1]).map((pair) => pair[0]);
  const capText = await drawn('cap');
  const groupStart = capText.indexOf('class="cap-group"');
  assert.ok(groupStart >= 0, 'the By capability view is drawn');
  assert.deepEqual(order(capText.slice(groupStart)), ['origin/low', 'support/high', 'other/three']);
  const ledgerText = await drawn('ledger');
  assert.deepEqual(order(ledgerText.slice(ledgerText.indexOf('class="rows"'))), ['support/high', 'other/three', 'origin/low']);
});
