const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync('docs/named/report.html', 'utf8');
const start = html.indexOf('function renderChallengeLine(skill)');
const end = html.indexOf('/* ── Main ── */', start);
assert.ok(start > 0 && end > start, 'renderChallengeLine found in report.html');
const fnSource = html.slice(start, end);

function run(res) {
  const el = { innerHTML: '' };
  const window = {
    GAIA_VERSION: 'test',
    GaiaChallenges: { load: () => Promise.resolve(res) },
  };
  const context = { window, document: { getElementById: () => el }, encodeURIComponent, Promise };
  vm.runInNewContext(fnSource + '; this.renderChallengeLine = renderChallengeLine;', context);
  context.renderChallengeLine({ id: 'octo/skill' });
  return new Promise((resolve) => setImmediate(() => resolve(el.innerHTML)));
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
