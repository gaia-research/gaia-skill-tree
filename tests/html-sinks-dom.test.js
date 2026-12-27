'use strict';
// Markup-safety checks for the live scripts that build their surfaces as DOM
// nodes. Every value from data must arrive as text or as an attribute value:
// the fake DOM models no markup parsing, so an innerHTML write is not rendered.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {SVG_NS, makeDocument, inventory, outsideSvg, toHtml, innerHtml} = require('./fixtures/fakeDom.js');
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
          const mark = c.challengeMarkNode(doc, state, opts);
          assert.equal(toHtml(mark), c.challengeMark(state, opts));
          assert.equal(findTag(mark, 'svg').length, 1);
          assert.deepEqual(outsideSvg(mark), []);
        }
      }
    }
  }
  for (const kind of ['open-material', 'rebutted-scoped', 'approved-decision', 'unavailable', 'origin-unknown', HOSTILE]) {
    for (const label of [undefined, HOSTILE]) {
      assert.equal(toHtml(c.stateChipNode(doc, kind, {label})), c.stateChip(kind, {label}));
    }
  }
  const shapeNodes = c.markShapeNodes(doc, 'open', 'material');
  assert.ok(shapeNodes.length > 0);
  for (const shape of shapeNodes) assert.deepEqual(outsideSvg(shape, true), []);
  const shapes = shapeNodes.map(toHtml).join('');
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
    assert.deepEqual(outsideSvg(mount), []);
    assert.ok(mount.textContent.includes(HOSTILE));
  }
  assert.equal(findTag(mounts.admitted, 'p').filter((n) => n.textContent === HOSTILE).length, 1);
  for (const link of findTag(mounts.held, 'a')) assert.equal(link.attrs.href, undefined);

  const cell = mountFor(doc);
  cell.querySelector = (sel) => (sel === 'a' ? {textContent: HOSTILE} : null);
  const entry = {subjectId: HOSTILE, open: 1, originContested: true};
  assert.equal(surfaces.decorateRows({querySelectorAll: () => [cell]}, () => ({entry}), {root: ''}), 1);
  assertInert(cell);
  assert.ok(findTag(cell, 'svg').length > 0);
  assert.deepEqual(outsideSvg(cell), []);
  assert.equal(cell.children[0].attrs.href, 'trust/challenges/#subject-' + encodeURIComponent(HOSTILE));
});

test('challenge bouts list open before resolved, keep history folded and open receipts safely', () => {
  const doc = makeDocument();
  const bout = (claim, isResolved) => ({
    challengeId: claim, claim, status: 'verified-pending', isResolved, materialToOrigin: false,
    verifiedAtUTC: '2026-01-02T00:00:00Z', verifier: {receiptUrl: 'https://example.test/receipt'},
    contributorNoticeRef: 'https://example.test/notice',
    resolution: isResolved ? {receiptUrl: 'https://example.test/resolution'} : null,
    history: [{type: 'verified-publication', atUTC: '2026-01-02T00:00:00Z', actor: ''}]
  });
  const projection = {status: 'verified', subjects: [{subjectId: 'someone/skill', genericSkillRef: 'skill',
    materialOriginContested: false, consequence: {kind: 'unavailable'},
    challenges: [bout('settled c', true), bout('open a', false), bout('settled d', true), bout('open b', false)]}]};
  const review = {caseId: 'r-1', subjectId: 'someone/skill', claim: 'claim', statusLabel: 'Held', reasonLine: '',
    challenger: {name: 'other', version: '1', sourceUrl: 'https://example.test/source'},
    evidenceUrl: 'https://example.test/evidence'};
  const mounts = {admitted: mountFor(doc), held: mountFor(doc)};
  surfaces.renderPage(mounts, {projection, reviews: {reviews: [review], loadFailed: false}}, {root: '../../'});

  const withClass = (root, cls) => { const out = []; root.walk((n) => { if (n.attrs.class === cls) out.push(n); }); return out; };
  assert.deepEqual(withClass(mounts.admitted, 'cs-bout__claim').map((n) => n.textContent),
    ['open a', 'open b', 'settled c', 'settled d']);

  const folds = withClass(mounts.admitted, 'cs-bout__history');
  assert.equal(folds.length, 4);
  for (const fold of folds) {
    assert.equal(fold.tag, 'details');
    assert.deepEqual(fold.children.map((n) => n.tag), ['summary', 'ol']);
  }

  // Four bouts give a receipt and a notice each, plus two resolution receipts.
  assert.equal(withClass(mounts.admitted, 'cs-link').length, 10);
  const links = withClass(mounts.admitted, 'cs-link').concat(withClass(mounts.held, 'cs-link'));
  assert.ok(withClass(mounts.held, 'cs-link').length > 0);
  for (const link of links) {
    assert.equal(link.tag, 'a');
    assert.match(link.attrs.href, /^https:\/\/example\.test\//);
    assert.equal(link.attrs.target, '_blank');
    assert.equal(link.attrs.rel, 'noopener noreferrer');
    const arrow = link.children[link.children.length - 1];
    assert.equal(arrow.tag, 'span');
    assert.equal(arrow.textContent, ' \u2197');
    assert.equal(arrow.attrs['aria-hidden'], 'true');
  }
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
  const use = button.children[0].children[0];
  assert.equal(use.tag, 'use');
  assert.equal(use.attrs.href, HOSTILE + '#copy-check');
  assert.deepEqual([button.children[0].ns, use.ns], [SVG_NS, SVG_NS]);
  assert.deepEqual(outsideSvg(button), []);

  delete sandbox.gaiaIcon;
  sandbox.gaiaFlashCopied(button);
  assert.equal(innerHtml(button), '<svg class="ico" width="14" height="14" aria-hidden="true"></svg>');
  assert.equal(button.children[0].ns, SVG_NS);
});

test('the footer copy button copies agent.md without ui.js, from every depth, and keeps its label without icons', async () => {
  const cases = [['/', 'agent.md'], ['/about.html', 'agent.md'], ['/share/', '../agent.md'], ['/codex/trust-methodology.html', '../agent.md'],
    ['/meta/reports/one.html', '../../agent.md'], ['/u/someone/', '../../agent.md']];
  for (const [pathname, wanted] of cases) {
    for (const icons of [false, true]) {
      const doc = makeDocument();
      const mount = doc.createElement('div');
      doc.getElementById = (id) => (id === 'site-footer-mount' ? mount : null);
      const asked = []; const copied = []; const later = [];
      const sandbox = {document: doc, window: null, location: {pathname}, setTimeout: (run) => later.push(run), Array, Object,
        fetch: (url) => { asked.push(url); return Promise.resolve({ok: true, text: () => Promise.resolve('context')}); },
        navigator: {clipboard: {writeText: (text) => { copied.push(text); return Promise.resolve(); }}}};
      sandbox.window = sandbox;
      if (icons) sandbox.gaiaIcon = () => '';
      const context = vm.createContext(sandbox);
      vm.runInContext(source('mounts.js'), context);
      vm.runInContext(source('site-footer.js'), context);
      const button = findTag(mount, 'button')[0];
      button.style = {}; button.classList = {add() {}, remove() {}}; button.childNodes = [doc.createTextNode(button.textContent)];
      const before = innerHtml(button);
      button.listeners.click();
      await new Promise(setImmediate);
      assert.deepEqual([asked, copied], [[wanted], ['context']]);
      assert.equal(button.attrs['aria-label'], 'Page context copied successfully!');
      if (icons) assert.equal(findTag(button, 'use')[0].attrs.href, wanted.replace('agent.md', 'assets/icons.svg#copy-check'));
      else assert.equal(innerHtml(button), before);
      assert.equal(later.length, 1);
      later[0]();
      const atRest = () => [innerHtml(button), button.attrs['aria-label'], button.disabled, button.style.opacity];
      assert.deepEqual(atRest(), [before, 'Copy page context for agents', false, '']);
      sandbox.fetch = () => Promise.resolve({ok: false, status: 404, text: () => Promise.resolve('not found page')});
      button.listeners.click();
      await new Promise(setImmediate);
      assert.deepEqual(copied, ['context'], 'an error page is never copied');
      assert.deepEqual(atRest(), [before, 'Failed to copy page context', false, '']);
    }
  }
  assert.ok(!source('ui.js').includes('copyAgentFooterBtn'), 'one script owns the button');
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
  const notice = []; main.walk((n) => { if (n.attrs.class === 'stale') notice.push(n); });
  assert.equal(notice.length, 1);
  assert.equal(notice[0].attrs.role, 'status');
  assert.equal(findTag(main, 'svg').length, 1);
  assert.deepEqual(outsideSvg(main), []);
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

  const curveDrawn = () => {
    assert.ok(findTag(mount, 'svg').length > 0, 'the curve is drawn');
    assert.deepEqual(outsideSvg(mount), []);
  };
  const ticked = () => all((n) => n.attrs.type === 'checkbox' && 'checked' in n.attrs).map((n) => n.attrs.id);
  curveDrawn();
  assert.equal(all((n) => n.attrs.type === 'checkbox').length, 8);
  assert.deepEqual(ticked(), ['tm-check-benchmark', 'tm-check-verifier']);
  const preset = (key) => all((n) => n.attrs['data-preset'] === key)[0].listeners.click();
  preset('seedBaseline');
  assert.deepEqual(ticked(), ['tm-check-self']);
  curveDrawn();
  preset('highTmNoWitness');
  assert.deepEqual(ticked(), ['tm-check-proxy', 'tm-check-social']);

  const typed = doc.getElementById('tm-input-stars-num');
  typed.value = HOSTILE;
  typed.listeners.change();
  assertInert(mount);
  assert.ok(!mount.textContent.includes('<img'));
  curveDrawn();

  // #2762: the control in use must stay the same element, or the page takes keyboard focus away from it.
  const slider = doc.getElementById('tm-input-stars');
  for (const stars of [99750, 99500, 99250]) {
    slider.value = stars;
    slider.listeners.input();
    assert.equal(doc.getElementById('tm-input-stars'), slider);
    assert.ok(mount.textContent.includes(stars + '/10'), stars + ' stars are scored');
  }
  const box = doc.getElementById('tm-check-verifier');
  for (const checked of [true, false, true]) {
    box.checked = checked;
    box.listeners.change();
    assert.equal(doc.getElementById('tm-check-verifier'), box);
    assert.equal(doc.getElementById('tm-input-verifier') !== null, checked);
    assert.equal(ticked().includes('tm-check-verifier'), checked);
  }
});
