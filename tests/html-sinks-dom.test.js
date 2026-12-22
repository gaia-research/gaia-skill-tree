'use strict';
// Markup-safety checks for the live scripts that build their surfaces as DOM
// nodes. Every value from data must arrive as text or as an attribute value:
// the fake DOM models no markup parsing, so an innerHTML write is not rendered.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {makeDocument, inventory, toHtml, innerHtml} = require('./fixtures/fakeDom.js');
const lifecycle = require('../docs/js/trust-lifecycle.js');
const surfaces = require('../docs/js/challenge-surfaces.js');

const HOSTILE = '<img src=x onerror=alert(1)>"\'&';
const SCRIPT_URL = 'javascript:alert(1)';
const source = (name) => fs.readFileSync(path.join(__dirname, '../docs/js', name), 'utf8');

function assertInert(root) {
  const seen = inventory(root);
  for (const tag of ['img', 'script', 'iframe']) assert.ok(!seen.tags.has(tag), 'created <' + tag + '>');
  for (const name of seen.attrs) assert.ok(!/^on/.test(name), 'event attribute ' + name);
  root.walk((n) => {
    for (const name of ['href', 'src']) assert.ok(!/^\s*javascript:/i.test(n.attrs[name] || ''), name + ' = ' + n.attrs[name]);
  });
}

const mountFor = (doc) => Object.assign(doc.createElement('div'), {ownerDocument: doc});
const findTag = (root, tag) => { const out = []; root.walk((n) => { if (n.tag === tag) out.push(n); }); return out; };

test('the node builders for marks and chips match the markup builders', () => {
  const doc = makeDocument();
  const c = lifecycle.components;
  for (const state of ['open', 'rebutted', 'upstream', 'bogus']) {
    for (const severity of ['scoped', 'material']) {
      for (const size of ['sm', 'xl', undefined]) {
        for (const decorative of [true, false]) {
          const opts = {severity, size, decorative, label: decorative ? undefined : HOSTILE};
          assert.equal(toHtml(c.challengeMarkNode(doc, state, opts)), c.challengeMark(state, opts));
        }
      }
    }
  }
  for (const kind of ['open-material', 'rebutted-scoped', 'approved-decision', 'unavailable', 'origin-unknown', HOSTILE]) {
    for (const label of [undefined, HOSTILE]) {
      assert.equal(toHtml(c.stateChipNode(doc, kind, {label})), c.stateChip(kind, {label}));
    }
  }
  const shapes = c.markShapeNodes(doc, 'open', 'material').map(toHtml).join('');
  assert.ok(c.markSvg('open', 'material').includes('aria-hidden="true">' + shapes + '</svg>'));
});

test('hostile challenge, review and history values render as text; script URLs are not linked', () => {
  const doc = makeDocument();
  const challenge = {
    challengeId: 'c-1', claim: HOSTILE, status: HOSTILE, isResolved: false, materialToOrigin: true,
    verifiedAtUTC: HOSTILE, pinnedVersion: HOSTILE, pinnedSha: '', comparator: HOSTILE, baseline: HOSTILE,
    verifier: {receiptUrl: SCRIPT_URL}, contributorNoticeRef: SCRIPT_URL, resolution: {receiptUrl: ' ' + SCRIPT_URL},
    history: [{type: 'verified-publication', atUTC: HOSTILE, actor: HOSTILE}]
  };
  const projection = {status: 'verified', subjects: [{subjectId: HOSTILE, genericSkillRef: HOSTILE,
    materialOriginContested: true, consequence: {kind: 'unavailable'}, challenges: [challenge]}]};
  const review = {caseId: HOSTILE, subjectId: HOSTILE, claim: HOSTILE, statusLabel: HOSTILE, reasonLine: HOSTILE,
    comparator: HOSTILE, challenger: {name: HOSTILE, version: HOSTILE, sourceUrl: SCRIPT_URL}, outcome: HOSTILE,
    suggestedAction: HOSTILE, independence: HOSTILE, experimentResult: HOSTILE, holdReason: HOSTILE,
    disclosure: HOSTILE, evidenceUrl: SCRIPT_URL};
  const mounts = {admitted: mountFor(doc), held: mountFor(doc)};
  surfaces.renderPage(mounts, {projection, reviews: {reviews: [review], loadFailed: false}}, {root: '../../'});
  const history = mountFor(doc);
  assert.equal(surfaces.renderHistory(history, projection, {root: '../../'}), 1);
  for (const mount of [mounts.admitted, mounts.held, history]) {
    assertInert(mount);
    assert.ok(mount.textContent.includes(HOSTILE));
  }
  assert.equal(findTag(mounts.admitted, 'p').filter((n) => n.textContent === HOSTILE).length, 1);
  for (const link of findTag(mounts.held, 'a')) assert.equal(link.attrs.href, undefined);

  const cell = mountFor(doc);
  cell.querySelector = (sel) => (sel === 'a' ? {textContent: HOSTILE} : null);
  const entry = {subjectId: HOSTILE, open: 1, originContested: true};
  assert.equal(surfaces.decorateRows({querySelectorAll: () => [cell]}, () => ({entry}), {root: ''}), 1);
  assertInert(cell);
  assert.equal(cell.children[0].attrs.href, 'trust/challenges/#subject-' + encodeURIComponent(HOSTILE));
});

test('the copy button icon keeps a hostile icon base inside one attribute', () => {
  const doc = makeDocument();
  Object.assign(doc, {readyState: 'loading', addEventListener() {}, querySelectorAll: () => [], querySelector: () => null});
  const sandbox = {document: doc, setTimeout: () => 0, window: null};
  sandbox.window = sandbox;
  sandbox.gaiaIcon = () => '';
  sandbox.gaiaIconBase = () => HOSTILE;
  vm.runInContext(source('ui.js'), vm.createContext(sandbox));
  const button = doc.createElement('button');
  button.classList = {add() {}, remove() {}};
  sandbox.gaiaFlashCopied(button);
  assertInert(button);
  assert.deepEqual(button.children.map((n) => n.tag), ['svg']);
  assert.equal(button.children[0].children[0].attrs.href, HOSTILE + '#copy-check');

  delete sandbox.gaiaIcon;
  sandbox.gaiaFlashCopied(button);
  assert.equal(innerHtml(button), '<svg class="ico" width="14" height="14" aria-hidden="true"></svg>');
});

test('the Atlas stale notice renders a hostile snapshot date as text', async () => {
  const doc = makeDocument();
  doc.readyState = 'loading';
  doc.addEventListener = () => {};
  doc.querySelector = () => null;
  let reloaded = 0;
  const sandbox = {document: doc, console: {warn() {}}, Promise, location: {reload() { reloaded += 1; }}};
  sandbox.window = sandbox;
  vm.runInContext(source('atlas-core.js'), vm.createContext(sandbox));
  const atlas = sandbox.GaiaAtlas;
  atlas.define('broken', {load: () => Promise.reject(new Error('offline')), render: () => atlas.raw('')});
  const main = doc.createElement('main');
  main.attrs = {'data-atlas-page': 'broken', 'data-root': '', 'data-snapshot': HOSTILE};
  await atlas.hydrate(main);
  assert.equal(main.children.length, 1);
  assertInert(main);
  assert.ok(main.textContent.includes('Showing the registry snapshot from ' + HOSTILE + '. Ranks'));
  findTag(main, 'button')[0].listeners.click();
  assert.equal(reloaded, 1);
});

test('the Trust Magnitude calculator builds nodes and coerces typed values to numbers', () => {
  const doc = makeDocument();
  const mount = doc.createElement('div');
  const all = (test_) => { const out = []; mount.walk((n) => { if (test_(n)) out.push(n); }); return out; };
  mount.querySelectorAll = (sel) => all((n) => ('.' + n.attrs.class) === sel);
  doc.getElementById = (id) => (id === 'tm-calculator-mount' ? mount : all((n) => n.attrs.id === id)[0] || null);
  vm.runInContext(source('tm-calculator.js'), vm.createContext({document: doc, window: {}}));

  assertInert(mount);
  assert.deepEqual(mount.children.map((n) => n.attrs.class), ['tm-calc-presets', 'tm-calc-grid']);
  assert.equal(mount.querySelectorAll('.tm-calc-preset-btn').length, 5);

  const typed = doc.getElementById('tm-input-stars-num');
  typed.value = HOSTILE;
  typed.listeners.change();
  assertInert(mount);
  assert.ok(!mount.textContent.includes('<img'));
});
