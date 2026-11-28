const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const vm = require('node:vm');
const { resolve } = require('node:path');

// The Changelog is drawn by docs/js/atlas-changelog.js. Its view is run here the way the build
// runs it (no DOM), against a registry that holds one skill that is not public and one that is.
const fieldsAt = (action, previousValue, newValue, index) => ({
  action, previousValue, newValue,
  timestamp: `2026-10-0${index}T00:00:00Z`,
  details: 'private-fragment @classified-actor', contributor: 'classified-actor',
});

const notPublic = {
  id: 'classified-owner/first', name: 'classified-title', level: '1★',
  timeline: [fieldsAt('rank_up', '2★', '3★', 8)],
};
const publicSkill = {
  id: 'public-owner/sample', name: 'Public title', level: '3★',
  timeline: [
    fieldsAt('note', null, null, 1), fieldsAt('rank_up', '1★', '2★', 2),
    fieldsAt('demote', '2★', '1★', 3), fieldsAt('rank_up', null, null, 4),
    fieldsAt('rank_up', '2★', '3★', 5),
  ],
};
const FILES = {
  'graph/gaia.json': { skills: [] },
  'graph/named/index.json': { buckets: { sample: [notPublic, publicSkill] } },
  'meta/posts.json': { posts: [] },
};

function load() {
  const sandbox = {
    console, URL, Promise, Math, JSON, Date, Number,
    fetch: (resource) => {
      const clean = String(resource).split('?')[0].replace(/^(\.\.\/)+/, '');
      return Promise.resolve({ ok: clean in FILES, status: clean in FILES ? 200 : 404, json: () => Promise.resolve(FILES[clean]) });
    },
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  for (const name of ['atlas-core.js', 'atlas-changelog.js']) {
    vm.runInContext(readFileSync(resolve(__dirname, '../docs/js', name), 'utf8'), sandbox, { filename: name });
  }
  return sandbox;
}

const unavailable = /classified-owner|classified-title|classified-actor|private-fragment/;

test('public transitions link to the dossier; pre-named, current demotions and unknowns stay anonymous', async () => {
  const sandbox = load();
  const ledger = await sandbox.GaiaAtlas.renderStatic('changelog', '../');
  assert.equal((ledger.match(/Public title/g) || []).length, 1);
  assert.equal((ledger.match(/@\[anonymous\]/g) || []).length, 5);
  assert.match(ledger, /named\/report\.html\?id=public-owner%2Fsample/);
  assert.doesNotMatch(ledger, unavailable);
});

test('the Markdown export and the search never carry a withheld identity', () => {
  const sandbox = load();
  const built = sandbox.GaiaAtlasChangelog.build(FILES['graph/gaia.json'], FILES['graph/named/index.json'], FILES['meta/posts.json']);
  const state = Object.assign({ q: '', fam: 'all', month: 'all' }, built);
  const copied = sandbox.GaiaAtlasChangelog.markdown(sandbox.GaiaAtlasChangelog.matching(state, false));
  assert.doesNotMatch(copied, unavailable);
  assert.equal((copied.match(/Public title/g) || []).length, 1);
  const searched = sandbox.GaiaAtlasChangelog.matching(Object.assign({}, state, { q: 'classified-owner' }), false);
  assert.equal(searched.length, 0, 'a withheld holder cannot be found by search');
  const actor = sandbox.GaiaAtlasChangelog.matching(Object.assign({}, state, { q: 'classified-actor' }), false);
  assert.equal(actor.length, 0, 'an event actor cannot be found by search');
});

test('a public transition shows its rank change under Yggdrasil only', async () => {
  const sandbox = load();
  const ledger = await sandbox.GaiaAtlas.renderStatic('changelog', '../');
  assert.match(ledger, /Promoted 2★ to 3★/);
  assert.equal((ledger.match(/★ to /g) || []).length, 1, 'no other event states a rank');
});
