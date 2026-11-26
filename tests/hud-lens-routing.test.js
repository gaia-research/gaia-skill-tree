const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const source = fs.readFileSync('docs/js/hud-toggle.js', 'utf8');
function run(world, query) {
  let worldOpens = 0, arborOpens = 0, closes = 0;
  let changed, click;
  const hero = { dataset: {}, style: { setProperty() {} } };
  const button = { addEventListener(type, fn) { if (type === 'click') click = fn; } };
  const window = {
    location: { search: query },
    GaiaTreeLens: { getWorld: () => world, onChange: fn => { changed = fn; } },
    GaiaArborHome: { open: () => { arborOpens++; } },
    gaiaWorldTree: { open: () => { worldOpens++; }, close: () => { closes++; } },
    matchMedia: () => ({ matches: true })
  };
  const document = { readyState: 'complete', getElementById: id => id === 'hero' ? hero : button };
  vm.runInNewContext(source, { window, document, URLSearchParams, setTimeout: fn => fn() });
  return { counts: () => [worldOpens, arborOpens, closes], click, changed };
}

test('field and hud open the active projection', () => {
  for (const query of ['?field=1', '?hud=1']) {
    assert.deepEqual(run('arbor', query).counts(), [0, 1, 0]);
    assert.deepEqual(run('ygg', query).counts(), [1, 0, 0]);
  }
});
test('tree remains owned by the outline and clicks follow the lens', () => {
  const arbor = run('arbor', '?tree=1');
  assert.deepEqual(arbor.counts(), [0, 0, 0]);
  arbor.click(); arbor.changed();
  assert.deepEqual(arbor.counts(), [0, 1, 1]);
  const ygg = run('ygg', '?tree=1');
  ygg.click();
  assert.deepEqual(ygg.counts(), [1, 0, 0]);
});
