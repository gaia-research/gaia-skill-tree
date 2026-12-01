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

// META §6.1: the named grid features each bucket's Origin holder first.
function extract(name, indent, context) {
  // Anchor on the indentation so a same-named helper in another scope is not matched.
  const re = new RegExp('\\n' + indent + 'function ' + name + '\\([^)]*\\) \\{[\\s\\S]*?\\n' + indent + '\\}');
  const m = re.exec(source);
  assert.ok(m, name + ' present');
  const body = m[0].trim().replace(new RegExp('^function ' + name), 'function');
  return vm.runInNewContext('(' + body + ')', context || {});
}

// trustScore lives inside initNamedSkills and reads its sibling levelNum.
const scoreContext = { levelNum: extract('levelNum', '      ') };

function featuredOf(entries) {
  const featuredOrder = extract('featuredOrder', '  ');
  const trustScore = extract('trustScore', '      ', scoreContext);
  return entries.slice().sort((a, b) => featuredOrder(a, b, trustScore))[0].id;
}

test('the named grid features the Origin holder in buckets where trustScore disagrees', () => {
  const index = JSON.parse(fs.readFileSync('docs/graph/named/index.json', 'utf8'));
  const trustScore = extract('trustScore', '      ', scoreContext);
  for (const [ref, origin] of [
    ['design-generation', 'leonxlnx/taste-skill'],
    ['prd-generation', 'addy-osmani/spec-driven-development'],
  ]) {
    const entries = index.buckets[ref];
    assert.ok(entries.find((e) => e.id === origin && e.origin === true), ref + ': ' + origin + ' holds Origin');
    const byScore = entries.slice().sort((a, b) => trustScore(b) - trustScore(a))[0].id;
    assert.notEqual(byScore, origin, ref + ': trustScore alone would feature another skill');
    assert.equal(featuredOf(entries), origin, ref);
    // Input order must not matter.
    assert.equal(featuredOf(entries.slice().reverse()), origin, ref + ' (reversed input)');
  }
});

test('featured order: tied Origin holders by rank then id; no Origin keeps trustScore order', () => {
  const featuredOrder = extract('featuredOrder', '  ');
  const score = (ns) => ns.score;
  const sortIds = (list) => list.slice().sort((a, b) => featuredOrder(a, b, score)).map((e) => e.id);
  assert.deepEqual(sortIds([
    { id: 'z/high', level: '2★', score: 9000 },
    { id: 'b/tied', level: '2★', origin: true, score: 1 },
    { id: 'a/tied', level: '2★', origin: true, score: 0 },
  ]), ['a/tied', 'b/tied', 'z/high']);
  assert.deepEqual(sortIds([
    { id: 'a/x', level: '2★', score: 10 },
    { id: 'b/y', level: '3★', score: 30 },
    { id: 'c/z', level: '2★', score: 20 },
  ]), ['b/y', 'c/z', 'a/x']);
});
