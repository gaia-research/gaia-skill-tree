'use strict';
// Minimal DOM for node --test: just enough surface for docs/share/share.js and
// docs/benchmarks/_shared/leaderboard.js, which build nodes with createElement,
// textContent and setAttribute. There is deliberately no innerHTML: a script
// that assigns one is a test failure, because the assignment is not modelled.

const HTML_NS = 'http://www.w3.org/1999/xhtml';
const SVG_NS = 'http://www.w3.org/2000/svg';

class FakeNode {
  constructor(tag, ns = HTML_NS) {
    this.tag = tag;
    this.ns = ns;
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
  append(...nodes) { nodes.forEach((n) => this.children.push(typeof n === 'string' ? new FakeText(n) : n)); }
  insertBefore(c, before) {
    const at = this.children.indexOf(before);
    this.children.splice(at < 0 ? this.children.length : at, 0, c);
    return c;
  }
  get nodeName() { return this.tag; }
  // A test may assign its own childNodes, for text the children list does not hold.
  get childNodes() { return this.nodes || this.children; }
  set childNodes(nodes) { this.nodes = nodes; }
  get attributes() { return Object.keys(this.attrs).map((name) => ({ name, value: this.attrs[name] })); }
  replaceChild(c, old) { this.children[this.children.indexOf(old)] = c; return old; }
  removeChild(c) { this.children = this.children.filter((child) => child !== c); return c; }
  get firstChild() { return this.children[0] || null; }
  replaceChildren(...nodes) { this.own = ''; this.children = nodes; }
  addEventListener(type, fn) { this.listeners[type] = fn; }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  walk(fn) { fn(this); this.children.forEach((c) => c.walk(fn)); }
}

class FakeText {
  constructor(value) { this.tag = '#text'; this.value = String(value); this.attrs = {}; this.children = []; }
  get nodeName() { return this.tag; }
  get data() { return this.value; }
  set data(value) { this.value = String(value); }
  get textContent() { return this.value; }
  walk(fn) { fn(this); }
}

function makeDocument(extra) {
  const byId = {};
  const doc = Object.assign({
    readyState: 'complete',
    documentElement: { getAttribute() { return null; } },
    createElement: (tag) => new FakeNode(tag),
    createElementNS: (ns, tag) => new FakeNode(tag, ns),
    createTextNode: (value) => new FakeText(value),
    getElementById: (id) => byId[id] || null,
    addElementById(id) { byId[id] = new FakeNode('div'); byId[id].id = id; return byId[id]; },
  }, extra || {});
  return doc;
}

// Markup-like text of a fake tree, so a test can assert on structure. Attributes
// keep the order they were set in; text and attribute values are escaped.
const ENTITIES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const escapeText = (value) => String(value).replace(/[&<>"']/g, (c) => ENTITIES[c]);

function toHtml(node) {
  if (node.tag === '#text') return escapeText(node.value);
  const attrs = Object.assign(node.className ? { class: node.className } : {}, node.attrs);
  const open = '<' + node.tag + Object.keys(attrs).map((k) => ' ' + k + '="' + escapeText(attrs[k]) + '"').join('');
  if ((node.tag === 'path' || node.tag === 'line') && !node.children.length) return open + '/>';
  return open + '>' + innerHtml(node) + '</' + node.tag + '>';
}

function innerHtml(node) {
  return escapeText(node.own) + node.children.map(toHtml).join('');
}

// Every element tag and attribute name under root, for "nothing executable" checks.
function inventory(root) {
  const tags = new Set();
  const attrs = new Set();
  root.walk((n) => { tags.add(n.tag); Object.keys(n.attrs).forEach((a) => attrs.add(a)); });
  return { tags, attrs };
}

// Tags of elements that sit in an <svg> subtree (the svg itself included) but were
// not created in the SVG namespace: a browser keeps them in the tree and draws
// nothing. Pass insideSvg for shapes that are about to be appended to an svg.
function outsideSvg(root, insideSvg) {
  const wrong = [];
  const visit = (node, inSvg) => {
    if (node.tag === '#text') return;
    const here = inSvg || node.tag === 'svg';
    if (here && node.ns !== SVG_NS) wrong.push(node.tag);
    node.children.forEach((child) => visit(child, here));
  };
  visit(root, insideSvg === true);
  return wrong;
}

module.exports = { FakeNode, FakeText, SVG_NS, makeDocument, inventory, outsideSvg, toHtml, innerHtml };
