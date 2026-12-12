'use strict';
// Minimal DOM for node --test: just enough surface for docs/share/share.js and
// docs/benchmarks/_shared/leaderboard.js, which build nodes with createElement,
// textContent and setAttribute. There is deliberately no innerHTML: a script
// that assigns one is a test failure, because the assignment is not modelled.

class FakeNode {
  constructor(tag) {
    this.tag = tag;
    this.attrs = {};
    this.children = [];
    this.own = '';
    this.className = '';
    this.hidden = false;
    this.listeners = {};
  }
  set textContent(value) { this.children = []; this.own = String(value); }
  get textContent() { return this.own + this.children.map((c) => c.textContent).join(''); }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === 'hidden') this.hidden = true; }
  removeAttribute(k) { delete this.attrs[k]; if (k === 'hidden') this.hidden = false; }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  appendChild(c) { this.children.push(c); return c; }
  replaceChildren(...nodes) { this.own = ''; this.children = nodes; }
  addEventListener(type, fn) { this.listeners[type] = fn; }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  walk(fn) { fn(this); this.children.forEach((c) => c.walk(fn)); }
}

class FakeText {
  constructor(value) { this.tag = '#text'; this.value = String(value); this.attrs = {}; this.children = []; }
  get textContent() { return this.value; }
  walk(fn) { fn(this); }
}

function makeDocument(extra) {
  const byId = {};
  const doc = Object.assign({
    readyState: 'complete',
    documentElement: { getAttribute() { return null; } },
    createElement: (tag) => new FakeNode(tag),
    createTextNode: (value) => new FakeText(value),
    getElementById: (id) => byId[id] || null,
    addElementById(id) { byId[id] = new FakeNode('div'); byId[id].id = id; return byId[id]; },
  }, extra || {});
  return doc;
}

// Every element tag and attribute name under root, for "nothing executable" checks.
function inventory(root) {
  const tags = new Set();
  const attrs = new Set();
  root.walk((n) => { tags.add(n.tag); Object.keys(n.attrs).forEach((a) => attrs.add(a)); });
  return { tags, attrs };
}

module.exports = { FakeNode, FakeText, makeDocument, inventory };
