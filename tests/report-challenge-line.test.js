const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

// The dossier's challenge line is drawn by docs/js/atlas-dossier.js. It is a pure function of
// the projection the shared fail-closed reader returns, so it is exercised here directly.
function load() {
  const sandbox = { console, URL, Promise, Math, JSON, encodeURIComponent };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  for (const name of ['atlas-core.js', 'atlas-dossier.js']) {
    vm.runInContext(fs.readFileSync('docs/js/' + name, 'utf8'), sandbox, { filename: name });
  }
  return sandbox.GaiaAtlasDossier;
}

const dossier = load();

function run(res) {
  return Promise.resolve(dossier.challengeLine(res, 'octo/skill', '../trust/challenges/').text);
}

const review = { subjectId: 'octo/skill' };
const UNAVAILABLE = { status: 'unavailable', subjects: [], loadFailed: true };
const VERIFIED_EMPTY_FOR_SKILL = { status: 'verified', subjects: [{ subjectId: 'other/x', challenges: [{ isResolved: false }], materialOriginContested: false }] };

test('unavailable projection never says no public challenge on file', async () => {
  const out = await run({ projection: UNAVAILABLE, reviews: { reviews: [], loadFailed: false } });
  assert.doesNotMatch(out, /no public challenge on file/i);
  assert.match(out, /challenge source is unavailable/i);
});

test('unavailable projection plus a review record still shows the notice and labels the review', async () => {
  const out = await run({ projection: UNAVAILABLE, reviews: { reviews: [review], loadFailed: false } });
  assert.match(out, /challenge source is unavailable/i);
  assert.match(out, /1 admission review record on file/);
  assert.doesNotMatch(out, /no public challenge on file/i);
});

test('verified projection with no subject asserts absence', async () => {
  const out = await run({ projection: VERIFIED_EMPTY_FOR_SKILL, reviews: { reviews: [], loadFailed: false } });
  assert.match(out, /No public challenge on file\./);
  assert.doesNotMatch(out, /unavailable/i);
});

test('verified projection with a review keeps both statements', async () => {
  const out = await run({ projection: VERIFIED_EMPTY_FOR_SKILL, reviews: { reviews: [review], loadFailed: false } });
  assert.match(out, /No public challenge on file\./);
  assert.match(out, /1 admission review record on file/);
});

test('verified open challenge is reported as contested', async () => {
  const proj = { status: 'verified', subjects: [{ subjectId: 'octo/skill', challenges: [{ isResolved: false }, { isResolved: true }], materialOriginContested: false }] };
  const out = await run({ projection: proj, reviews: { reviews: [], loadFailed: false } });
  assert.match(out, /Contested<\/b> by 1 open admitted challenge/);
  assert.match(out, /1 resolved admitted challenge/);
});

test('an unavailable projection ignores any subject it carries', async () => {
  const proj = { status: 'unavailable', subjects: [{ subjectId: 'octo/skill', challenges: [{ isResolved: false }] }] };
  const out = await run({ projection: proj, reviews: { reviews: [], loadFailed: false } });
  assert.doesNotMatch(out, /Contested/);
  assert.match(out, /unavailable/);
});
