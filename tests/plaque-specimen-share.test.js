const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const source = fs.readFileSync('docs/js/plaque.js', 'utf8');

function load() {
  const listeners = [];
  const document = {
    addEventListener(type, fn, capture) { listeners.push({ type, fn, capture: capture === true }); },
    querySelector() { return null; },
    getElementById() { return null; },
    documentElement: { getAttribute() { return null; } },
  };
  const modal = [];
  const window = {
    document,
    location: { href: '', pathname: '/named/' },
    _gaiaNamedAll: [],
    openHohFullscreenModal: (payload) => modal.push(payload),
  };
  vm.runInNewContext(source, { window, document, console, encodeURIComponent });
  return { window, listeners, modal };
}

const HOSTILE = [
  'a"b',
  '" onmouseover="alert(1)',
  "x'><img src=x onerror=alert(1)>",
  'q"><script>alert(1)</script>',
  "a');alert(1);//",
  'back\\slash"\nnewline`tick`&amp;',
  '\u2028"\u2029',
];

// Parses every start tag the way an HTML parser would: a quote inside a value
// must never start a new attribute. Returns [{ tag, attrs: [{ name, value }] }].
function parseTags(html) {
  const tags = [];
  const tagRe = /<([a-zA-Z][\w-]*)((?:\s+[\w:-]+(?:="[^"]*")?)*)\s*\/?>/g;
  let m;
  while ((m = tagRe.exec(html))) {
    const attrs = [];
    const attrRe = /\s+([\w:-]+)(?:="([^"]*)")?/g;
    let a;
    while ((a = attrRe.exec(m[2]))) attrs.push({ name: a[1], value: a[2] });
    tags.push({ tag: m[1], attrs });
  }
  return tags;
}
const EVENT_ALLOWED = new Set(['onclick', 'onerror', 'onload']);

test('specimen share button carries no inline handler and escapes the id', () => {
  const { window } = load();
  for (const id of HOSTILE) {
    const html = window.plaque.renderTile({ id, name: 'Hostile', level: '3\u2605', type: 'basic', contributor: 'h' });
    const btn = parseTags(html).find((t) => t.tag === 'button' && t.attrs.some((a) => a.name === 'data-specimen-share'));
    assert.ok(btn, 'share button parses as one intact tag for ' + JSON.stringify(id));
    const names = btn.attrs.map((a) => a.name);
    assert.deepEqual(names, ['type', 'class', 'data-skill-id', 'aria-label', 'data-specimen-share']);
    const value = btn.attrs.find((a) => a.name === 'data-skill-id').value;
    assert.ok(!/["<>]/.test(value), 'no raw quote or bracket in the attribute value');
    const decoded = value.replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
    assert.equal(decoded, id, 'attribute decodes back to the exact id');
  }
});

test('no hostile id adds an attribute or markup through any variant', () => {
  const { window } = load();
  for (const id of HOSTILE) {
    for (const render of ['renderTile', 'renderRow', 'renderMini']) {
      const html = window.plaque[render]({ id, name: 'N', level: '3\u2605', type: 'basic', contributor: 'h' });
      for (const t of parseTags(html)) {
        for (const a of t.attrs) {
          if (/^on/.test(a.name)) assert.ok(EVENT_ALLOWED.has(a.name), render + ' ' + JSON.stringify(id) + ' injected ' + a.name);
          assert.ok(a.name !== 'src' || !/^x$/.test(a.value || ''), 'injected img src');
        }
      }
      assert.ok(!/<img src=x/.test(html) && !/<script>alert/.test(html), render + ' leaked markup');
      for (const handler of html.match(/\son(?:click|error|load)="[^"]*"/g) || []) {
        assert.ok(!/[<>]/.test(handler), 'raw angle bracket in handler: ' + handler);
        assert.ok(!/[\n\u2028\u2029]/.test(handler), 'raw line break in handler');
      }
    }
  }
});

test('inline-handler JS literal round-trips the id through the browser decode path', () => {
  const { window } = load();
  for (const id of HOSTILE) {
    const html = window.plaque.renderTile({ id, name: 'N', level: '3\u2605', type: 'basic', contributor: 'h' });
    const m = /openSkillExplorer\(id\);\}\)\('((?:[^'\\]|\\.)*)'\)/.exec(html);
    assert.ok(m, 'tile click handler present for ' + JSON.stringify(id));
    assert.equal(vm.runInNewContext("'" + m[1] + "'"), id);
  }
});

test('capture-phase delegate opens the modal and stops the tile from opening the Explorer', () => {
  const { window, listeners, modal } = load();
  const delegate = listeners.find((l) => l.type === 'click' && l.capture);
  assert.ok(delegate, 'a capture-phase click delegate is registered');
  window._gaiaNamedAll = [{ id: 'octo/skill', contributor: 'octo', level: '3★', type: 'basic' }];
  const calls = [];
  const btn = { getAttribute: (k) => (k === 'data-skill-id' ? 'octo/skill' : null) };
  const target = { closest: (sel) => (sel.includes('data-specimen-share') ? btn : null) };
  delegate.fn({ target, stopPropagation: () => calls.push('stop'), preventDefault: () => calls.push('prevent') });
  assert.deepEqual(calls, ['stop', 'prevent']);
  assert.equal(modal.length, 1);
  assert.equal(modal[0].id, 'octo/skill');
  // A click that is not on a specimen share button is left alone.
  const other = [];
  delegate.fn({ target: { closest: () => null }, stopPropagation: () => other.push('stop'), preventDefault: () => other.push('prevent') });
  assert.deepEqual(other, []);
  assert.equal(modal.length, 1);
});

test('hostile data-skill-id decodes back to the exact id for the delegate', () => {
  const { window } = load();
  const id = '" onmouseover="alert(1)\'<>';
  const html = window.plaque.renderTile({ id, name: 'N', level: '3★', type: 'basic', contributor: 'h' });
  const attr = /plaque__share-btn" data-skill-id="([^"]*)"/.exec(html)[1];
  const decoded = attr.replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
  assert.equal(decoded, id);
});
