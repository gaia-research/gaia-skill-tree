// The Home page's tree entry: ?field=1 (or the older ?hud=1) opens the active world's
// projection (Yggdrasil in 3D, Arbor on its instrument); ?tree=1 belongs to the text outline.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function run(world) {
  let worldOpens = 0, arborOpens = 0;
  const sandbox = { console, URL, URLSearchParams, Promise, Math, JSON, Date, setTimeout };
  sandbox.window = sandbox;
  sandbox.GaiaTreeLens = { getWorld: () => world, onChange() {} };
  sandbox.GaiaArborHome = { open: () => { arborOpens++; } };
  sandbox.GaiaExplorer3D = { open: () => { worldOpens++; } };
  const context = vm.createContext(sandbox);
  for (const name of ['atlas-core.js', 'atlas-leaderboard.js', 'atlas-home.js']) {
    vm.runInContext(fs.readFileSync('docs/js/' + name, 'utf8'), context, { filename: name });
  }
  return { entry: sandbox.GaiaHomeEntry, counts: () => [worldOpens, arborOpens] };
}

test('field and hud ask for the tree; tree stays with the outline', () => {
  const { entry } = run('ygg');
  for (const query of ['?field=1', '?hud=1', '?field', '?lens=arbor&field=true']) assert.equal(entry.wants(query), true, query);
  for (const query of ['', '?tree=1', '?field=0', '?lens=yggdrasil']) assert.equal(entry.wants(query), false, query);
});

test('the entry opens the active projection', () => {
  const arbor = run('arbor');
  arbor.entry.explore();
  assert.deepEqual(arbor.counts(), [0, 1]);
  const ygg = run('ygg');
  ygg.entry.explore();
  assert.deepEqual(ygg.counts(), [1, 0]);
});

test('Explore in the nav and footer is the Tree Explorer page', () => {
  const nav = fs.readFileSync('docs/js/site-nav.js', 'utf8');
  const footer = fs.readFileSync('docs/js/site-footer.js', 'utf8');
  assert.match(nav, /label: 'Explore',\s+href: root \+ 'graph\/'/);
  assert.match(footer, /\['Skill Tree', r \+ 'graph\/'\]/);
  assert.doesNotMatch(nav + footer, /index\.html\?field=1/);
});
