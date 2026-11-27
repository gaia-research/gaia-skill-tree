const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const source = fs.readFileSync('docs/js/named-skills.js', 'utf8');

// readyState 'loading' keeps initNamedSkills from running, so only the
// top-level helpers are defined.
function load() {
  const window = { addEventListener() {} };
  const document = { readyState: 'loading', addEventListener() {}, getElementById() { return null; } };
  vm.runInNewContext(source, { window, document, console });
  return window;
}

test('no inline handler in named-skills.js is built from data', () => {
  // The only on* attributes left are fixed strings (the ghost plaque handler).
  const handlers = source.match(/\bon(?:click|mouseenter|mouseleave|mouseover|error|load)=/g) || [];
  assert.deepEqual(handlers, [], 'no on*= attribute literals remain');
  assert.ok(!/function nsClick/.test(source), 'the unused data-built nsClick helper is gone');
  const node = source.slice(source.indexOf("return '<div class=\"git-node\""), source.indexOf("'</div>';", source.indexOf("return '<div class=\"git-node\"")));
  assert.ok(!/onclick|onmouse/.test(node));
  const ghost = /dagOpts\.onclick = ('(?:[^'\\]|\\.)*');/.exec(source);
  assert.ok(ghost, 'ghost handler present');
  assert.ok(!/\+\s*(?:String\(|id\b|esc\()/.test(ghost[0]), 'ghost handler is a fixed string, no concatenated data');
});

test('esc escapes single quotes, double quotes and angle brackets', () => {
  const m = /function esc\(str\) \{[\s\S]*?\n  \}/.exec(source);
  assert.ok(m);
  const esc = vm.runInNewContext('(' + m[0].replace(/^function esc/, 'function') + ')');
  const out = esc('a"b\'c<d>&e');
  assert.ok(!/["'<>]/.test(out), out);
  assert.match(out, /&#39;/);
});

test('ghost opener reads the id from data-id and only opens a known ghost skill', () => {
  const window = load();
  const opened = [];
  window.openUnnamedPopup = (g) => opened.push(g);
  const hostile = '" onmouseover="alert(1)\'';
  window._gaiaSkillMap = { [hostile]: { id: hostile }, safe: { id: 'safe' } };
  const el = (id) => ({ closest: (sel) => (sel === '.git-node' ? { getAttribute: (k) => (k === 'data-id' ? id : null) } : null) });
  window.nsOpenGhost(el(hostile));
  window.nsOpenGhost(el('safe'));
  window.nsOpenGhost(el('missing'));
  window.nsOpenGhost({ closest: () => null });
  window.nsOpenGhost(null);
  assert.deepEqual(opened.map((g) => g.id), [hostile, 'safe']);
});
