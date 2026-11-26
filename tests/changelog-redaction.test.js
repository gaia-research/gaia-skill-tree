const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');
const { resolve } = require('node:path');

const code = readFileSync(resolve(__dirname, '../docs/changelog/changelog.js'), 'utf8');

function node() {
  return {
    children: [], handlers: {}, textContent: '', value: '',
    setAttribute() {}, focus() {},
    addEventListener(type, callback) { this.handlers[type] = callback; },
    append(...children) { this.children.push(...children); },
    replaceChildren(...children) { this.children = children; },
  };
}

const fieldsAt = (action, previousValue, newValue, index) => ({
  action, previousValue, newValue,
  timestamp: `2026-10-0${index}T00:00:00Z`,
  details: 'private-fragment @classified-actor', contributor: 'classified-actor',
});

async function loadLedger() {
  const els = new Map();
  const byId = id => { if (!els.has(id)) els.set(id, node()); return els.get(id); };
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
  let copied;
  runInNewContext(code, {
    document: { getElementById: byId, createElement: node, documentElement: { dataset: { world: 'arbor' } } },
    window: { addEventListener() {} }, URL, location: { href: 'https://test.invalid/changelog/' },
    navigator: { clipboard: { writeText: async text => { copied = text; } } },
    fetch: async path => ({ ok: !path.endsWith('.html'), json: async () => path.includes('/named/') ? { buckets: { sample: [notPublic, publicSkill] } } : { skills: [] } }),
  });
  await new Promise(setImmediate);
  return { byId, copied: () => copied };
}

function walk(n) {
  if (typeof n === 'string') return n;
  return [n.textContent, n.href, ...n.children.map(walk)].filter(Boolean).join(' ');
}

test('public transitions link to the dossier; pre-named, current demotions and unknowns stay anonymous', async () => {
  const { byId, copied } = await loadLedger();
  const ledger = walk(byId('chronicle'));
  assert.equal((ledger.match(/Public title/g) || []).length, 1);
  assert.equal((ledger.match(/@\[anonymous\]/g) || []).length, 5);
  assert.match(ledger, /named\/report\.html\?id=public-owner%2Fsample&lens=arbor/);
  const unavailable = /classified-owner|classified-title|classified-actor|private-fragment/;
  assert.doesNotMatch(ledger, unavailable);
  await byId('copy').handlers.click();
  assert.doesNotMatch(copied(), unavailable);
  assert.equal((copied().match(/Public title/g) || []).length, 1);
  byId('search').value = 'classified-owner';
  byId('search').handlers.input();
  assert.match(byId('status').textContent, /No changes match/);
});
