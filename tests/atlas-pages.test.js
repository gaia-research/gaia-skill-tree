'use strict';
// The redesigned pages: one set of templates renders at build time and hydrates in the browser.
// These tests run the views the way scripts/atlas/prerender.mjs does: in a bare context, no DOM.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { spawnSync } = require('node:child_process');

const ROOT = path.join(__dirname, '..');
const DOCS = path.join(ROOT, 'docs');

function context(files, extra) {
  const overrides = extra || {};
  const sandbox = Object.assign({
    console, URL, Promise, Math, JSON, Date,
    fetch(resource) {
      const clean = String(resource).split('?')[0].replace(/^(\.\.\/)+/, '');
      if (overrides.files && overrides.files[clean] !== undefined) {
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(overrides.files[clean]) });
      }
      const file = path.join(DOCS, clean);
      const found = fs.existsSync(file);
      return Promise.resolve({ ok: found, status: found ? 200 : 404, json: () => Promise.resolve(JSON.parse(fs.readFileSync(file, 'utf8'))) });
    },
  }, overrides.globals || {});
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  files.forEach((name) => vm.runInContext(fs.readFileSync(path.join(DOCS, 'js', name), 'utf8'), sandbox, { filename: name }));
  return sandbox;
}

test('html`` escapes every hole unless it is raw', () => {
  const A = context(['atlas-core.js']).GaiaAtlas;
  const hostile = '"><img src=x onerror=alert(1)>';
  const out = A.html`<a title="${hostile}">${hostile}</a>${A.raw('<b>kept</b>')}${[A.html`<i>${'<'}</i>`]}`.text;
  assert.ok(!out.includes('<img'), out);
  assert.ok(out.includes('&lt;img src=x onerror=alert(1)&gt;'));
  assert.ok(out.includes('&quot;&gt;'));
  assert.ok(out.includes('<b>kept</b>'));
  assert.ok(out.includes('<i>&lt;</i>'));
  assert.strictEqual(A.html`${true}|${false}|${null}|${undefined}|${0}`.text, 'true|false|||0');
});

test('page-relative URLs follow the page root', async () => {
  const A = context(['atlas-core.js', 'atlas-leaderboard.js']).GaiaAtlas;
  const deep = await A.renderStatic('leaderboard', '../../');
  assert.ok(deep.includes('href="../../named/report.html?id=garrytan%2Fgstack"') || /href="\.\.\/\.\.\/named\/report\.html\?id=/.test(deep));
  assert.ok(!/href="\/(?!\/)/.test(deep), 'no root-absolute links in a built page');
});

// The registry the leaderboard joins its rows to: a row is drawn only when the registry's
// current record for that skill is public.
function registryFiles(levels) {
  const bucket = Object.keys(levels).map((id) => ({ id, contributor: id.split('/')[0], level: levels[id], genericSkillRef: 'one' }));
  return { 'graph/gaia.json': { skills: [{ id: 'one', name: 'One' }] }, 'graph/named/index.json': { buckets: { one: bucket } } };
}

test('the leaderboard draws graded named skills only and never a holder at one star', async () => {
  const rows = [
    { id: 'alpha/top', trustMagnitude: 120, grade: 'A', level: '4★', origin: true, branch: 'suite', typeBreakdown: { 'repo-own': 120 } },
    { id: 'beta/named', trustMagnitude: 30, grade: 'C', level: '2★', origin: false, branch: 'standard', typeBreakdown: {} },
    { id: 'hidden/awakened', trustMagnitude: 13, grade: 'ungraded', level: '1★', origin: true, branch: 'standard', typeBreakdown: {} },
    { id: 'hidden/graded-awakened', trustMagnitude: 25, grade: 'C', level: '1★', origin: true, branch: 'standard', typeBreakdown: {} },
  ];
  rows.push({ id: 'stale/demoted', trustMagnitude: 90, grade: 'B', level: '3★', origin: false, branch: 'standard', typeBreakdown: {} });
  rows.push({ id: 'ghost/unknown', trustMagnitude: 80, grade: 'B', level: '3★', origin: false, branch: 'standard', typeBreakdown: {} });
  rows.push({ trustMagnitude: 70, grade: 'B', level: '3★' });
  const files = Object.assign({ 'api/v1/leaderboard.json': { generatedAt: '2026-01-02T00:00:00Z', rows } },
    registryFiles({ 'alpha/top': '4★', 'beta/named': '2★', 'hidden/awakened': '1★', 'hidden/graded-awakened': '1★', 'stale/demoted': '1★' }));
  const A = context(['atlas-core.js', 'atlas-leaderboard.js'], { files }).GaiaAtlas;
  const out = await A.renderStatic('leaderboard', '');
  assert.ok(out.includes('alpha/top') && out.includes('beta/named'));
  assert.ok(!out.includes('hidden/') && !out.includes('awakened'), 'one-star rows are left out with their holders');
  assert.ok(!out.includes('stale/') && !out.includes('ghost/'), 'a row the registry no longer shows as public is left out, and so is one it does not know');
  assert.ok(out.includes('2 graded skills'));
  assert.ok(!out.includes('2026'), 'a built page carries no build date');
});

test('an admitted, unresolved challenge marks the skill as contested', async () => {
  const rows = [{ id: 'alpha/top', trustMagnitude: 120, grade: 'A', level: '4★', origin: true, branch: 'suite', typeBreakdown: {} }];
  const sandbox = context(['atlas-core.js', 'atlas-leaderboard.js'], {
    files: Object.assign({ 'api/v1/leaderboard.json': { rows } }, registryFiles({ 'alpha/top': '4★' })),
    globals: {
      GaiaTrustLifecycle: { components: { challengeMark: () => '<svg data-mark></svg>' } },
      GaiaChallenges: {
        combineEntries: (list) => { const found = list.filter(Boolean); return found.length ? { subjectId: found[0].subjectId, open: found.length, originContested: true } : null; },
        contestLabel: () => 'Origin contested <by> one challenge',
        pageHref: (rootPrefix, id) => rootPrefix + 'trust/challenges/#subject-' + encodeURIComponent(id),
      },
    },
  });
  const A = sandbox.GaiaAtlas;
  // The projection arrives after hydration; draw the same state the browser reaches.
  const original = await A.renderStatic('leaderboard', '');
  assert.ok(!original.includes('cs-rowmark'), 'no mark without a contested index');
  A.define('contested', {
    parts: { lb: ['leaderboard', {}] },
    render(state, api) { state.lb.contested = { 'alpha/top': { subjectId: 'alpha/top', open: 1, originContested: true } }; return api.parts.lb.render(); },
  });
  const markup = await A.renderStatic('contested', '');
  assert.ok(markup.includes('cs-rowmark lbx-rowmark'));
  assert.ok(markup.includes('cs-rowmark lbx-barmark'));
  assert.ok(markup.includes('trust/challenges/#subject-alpha%2Ftop'));
  assert.ok(markup.includes('Origin contested &lt;by&gt; one challenge'), 'the label is escaped');
});

test('Home is built from live data and withholds subjects that are not yet named', async () => {
  const A = context(['atlas-core.js', 'atlas-leaderboard.js', 'atlas-home.js']).GaiaAtlas;
  const out = await A.renderStatic('home', '');
  assert.deepStrictEqual(Object.keys(out).sort(), ['bottom', 'top']);
  const named = JSON.parse(fs.readFileSync(path.join(DOCS, 'graph/named/index.json'), 'utf8'));
  const graph = JSON.parse(fs.readFileSync(path.join(DOCS, 'graph/gaia.json'), 'utf8'));
  const count = Object.values(named.buckets).reduce((n, bucket) => n + bucket.length, 0);
  assert.ok(out.top.includes('Search ' + graph.skills.length + ' capabilities and ' + count + ' named skills'));
  assert.ok(!/onclick=|onerror=|javascript:/i.test(out.top + out.bottom), 'no inline handlers');
  // Every one-star named skill must be absent by id from the built page.
  const hidden = Object.values(named.buckets).flat().filter((entry) => parseInt(entry.level, 10) <= 1).map((entry) => entry.id);
  hidden.forEach((id) => assert.ok(!(out.top + out.bottom).includes(id), id + ' must not be shown'));
});

// Founder ruling 2026-12-01: the Tree Explorer's drag turns the tree the way Yggdrasil in 3D reads,
// and its wheel zooms on the 3D view's curve. The dossier's small tree keeps the older turn.
test('the Tree Explorer drag and wheel follow Yggdrasil in 3D', () => {
  const S = context(['atlas-scene.js']).GaiaAtlasScene;
  const start = { yaw: 0, pitch: 0.08 };
  const right = S.dragPose('explore', start, 100, 0);
  const down = S.dragPose('explore', start, 0, 50);
  assert.ok(right.yaw < 0, 'explore: dragging right turns the yaw negative');
  assert.strictEqual(right.pitch, 0.08, 'a level drag leaves the pitch alone');
  assert.ok(down.pitch > 0.08, 'explore: dragging down raises the pitch');
  assert.strictEqual(S.dragPose('explore', start, 0, 5000).pitch, 0.5, 'pitch stays inside its range');
  assert.strictEqual(S.dragPose('explore', start, 0, -5000).pitch, -0.35);
  const mini = S.dragPose('mini', start, 100, 50);
  assert.ok(mini.yaw > 0 && mini.pitch < 0.08, 'the dossier tree keeps the previous turn');
  // Wheel: down moves away, up moves closer, in proportion to the delta, inside 0.6 to 3.
  assert.ok(S.wheelZoom(1, 100) < 1 && S.wheelZoom(1, -100) > 1);
  assert.ok(Math.abs(S.wheelZoom(1, 4) - 1) < Math.abs(S.wheelZoom(1, 40) - 1), 'a small delta zooms less');
  assert.strictEqual(S.wheelZoom(1, 60), S.wheelZoom(1, 600), 'one event moves at most one step');
  assert.strictEqual(S.wheelZoom(0.61, 1000), 0.6);
  assert.strictEqual(S.wheelZoom(2.99, -1000), 3);
});

test('the committed pages match a fresh build', () => {
  const result = spawnSync(process.execPath, [path.join(ROOT, 'scripts/atlas/prerender.mjs'), '--check'], { encoding: 'utf8' });
  assert.strictEqual(result.status, 0, result.stdout + result.stderr);
});

// Review N2 (#2615/#2617): a link published before a rename (#explorer/<old>, report.html?id=<old>)
// resolves through the named index's `aliases` to the current record. A link-target fix only.
function aliasFiles() {
  return {
    'graph/gaia.json': { skills: [{ id: 'one', name: 'One' }] },
    'graph/named/index.json': {
      buckets: { one: [{ id: 'newco/tool', contributor: 'newco', level: '3★', genericSkillRef: 'one', title: 'Tool' }] },
      aliases: { 'oldco/tool': 'newco/tool', 'oldco/gone': 'nobody/missing' },
    },
    'api/v1/leaderboard.json': { rows: [] },
    'graph/arbor/runtime/index.json': { subjects: [] },
    'graph/arbor/edges.json': { edges: [] },
  };
}

function captureViews(files, globals) {
  const sandbox = context(['atlas-core.js'], { files: files, globals: globals });
  const views = {};
  const core = sandbox.GaiaAtlas;  // frozen: page scripts get a copy whose define records the view
  sandbox.GaiaAtlas = Object.assign({}, core, { define(name, view) { views[name] = view; return core.define(name, view); } });
  return { sandbox, views };
}

test('legacy ids resolve through the published aliases, and only to a current record', async () => {
  const A = context(['atlas-core.js'], { files: aliasFiles() }).GaiaAtlas;
  const reg = await A.registry();
  assert.strictEqual(reg.resolveId('oldco/tool'), 'newco/tool');
  assert.strictEqual(reg.resolveId('newco/tool'), 'newco/tool');
  assert.strictEqual(reg.resolveId('oldco/gone'), 'oldco/gone', 'an alias to no current record is ignored');
});

test('an #explorer deep link to a renamed skill opens the current dossier', async () => {
  let replaced = '';
  const { sandbox, views } = captureViews(aliasFiles(), {
    location: { hash: '#explorer/oldco/tool', href: 'https://example.test/named/#explorer/oldco/tool', search: '',
                replace(url) { replaced = url; } },
  });
  vm.runInContext(fs.readFileSync(path.join(DOCS, 'js', 'atlas-skills.js'), 'utf8'), sandbox, { filename: 'atlas-skills.js' });
  const state = views.skills.state(await views.skills.load());
  views.skills.mounted({ state: state, set() {}, el: null });
  assert.ok(replaced.endsWith('named/report.html?id=newco%2Ftool'), replaced);
});

test('report.html?id=<old id> loads the renamed skill', async () => {
  const { sandbox, views } = captureViews(aliasFiles(), {
    location: { hash: '', href: 'https://example.test/named/report.html?id=oldco%2Ftool', search: '?id=oldco%2Ftool' },
    URLSearchParams,
  });
  vm.runInContext(fs.readFileSync(path.join(DOCS, 'js', 'atlas-dossier.js'), 'utf8'), sandbox, { filename: 'atlas-dossier.js' });
  const state = await views.dossier.load();
  assert.ok(state.skill, 'the dossier finds a skill');
  assert.strictEqual(state.skill.id, 'newco/tool');
});

test('the dossier counts admission reviews filed under an old id, never under a reused one', async () => {
  const files = aliasFiles();
  files['graph/named/index.json'] = {
    buckets: { one: [
      { id: 'newco/tool', contributor: 'newco', level: '3★', genericSkillRef: 'one', title: 'Tool' },
      { id: 'reused/id', contributor: 'reused', level: '3★', genericSkillRef: 'one', title: 'Reused' },
    ] },
    aliases: { 'oldco/tool': 'newco/tool' },
    reusedIds: ['reused/id'],
  };
  const challenge = {
    projection: { status: 'verified', subjects: [] },
    reviews: { reviews: [{ subjectId: 'oldco/tool' }, { subjectId: 'newco/tool' }, { subjectId: 'reused/id' }] },
  };
  async function line(search) {
    const { sandbox, views } = captureViews(files, {
      location: { hash: '', href: 'https://example.test/named/report.html' + search, search: search },
      URLSearchParams,
    });
    ['evidence-provenance.js', 'atlas-dossier.js'].forEach((name) => vm.runInContext(fs.readFileSync(path.join(DOCS, 'js', name), 'utf8'), sandbox, { filename: name }));
    const state = views.dossier.state(await views.dossier.load());
    state.challenge = challenge;
    return views.dossier.render(state, { world: 'yggdrasil', state: state }).text;
  }
  const renamed = await line('?id=newco%2Ftool');
  assert.ok(renamed.includes('2 admission review records on file'), 'the old-id review joins the renamed record');
  const reused = await line('?id=reused%2Fid');
  assert.ok(!reused.includes('admission review record'), 'a reused id carries no review');
});

test('edgeEvidence reads observations and the governed reading from the projection only', () => {
  const A = context(['atlas-core.js']).GaiaAtlas;
  const sha = 'a'.repeat(64);
  // An edge with no observation reads "unmeasured" and offers no link.
  for (const edge of [undefined, null, {}, { observationSources: [] }, { observationSources: 'x', interpretationSource: sha }]) {
    const ev = A.edgeEvidence(edge);
    assert.strictEqual(ev.obs, 0);
    assert.strictEqual(ev.label, 'unmeasured');
  }
  // Observed but not yet interpreted: never described as read under governance.
  const pending = A.edgeEvidence({ observationSources: [sha], interpretationSource: null });
  assert.deepStrictEqual([pending.obs, pending.read, pending.href], [1, false, '']);
  assert.strictEqual(pending.label, '1 observation · not yet interpreted');
  // Observed and interpreted: the link is a fixed prefix plus a validated digest.
  const read = A.edgeEvidence({ observationSources: [sha, 'b'.repeat(64)], interpretationSource: sha });
  assert.strictEqual(read.label, '2 observations · governed reading');
  assert.ok(read.read && read.href.endsWith('/registry/arbor/sources/edge-interpretations/' + sha + '.json'));
  // A malformed digest never reaches an href.
  const hostile = A.edgeEvidence({ observationSources: [sha], interpretationSource: 'javascript:alert(1)' });
  assert.deepStrictEqual([hostile.read, hostile.href], [false, '']);
});
