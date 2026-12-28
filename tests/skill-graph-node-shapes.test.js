'use strict';

// The older 3D graph (`gaia graph` pages load docs/js/skill-graph.js without a tree
// layout, #1230) draws a fusion as the open diamond and a basic as a circle. The page
// script runs here unchanged on a canvas context that records every painted path, so
// these tests fail when the drawn shape is wrong, not only when the source text changes.

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const FILE = path.join(__dirname, '..', 'docs', 'js', 'skill-graph.js');
const SOURCE = fs.readFileSync(FILE, 'utf8');
const COLOR = {
  '--tier-basic-rgb': '11, 12, 13',
  '--tier-fusion-rgb': '21, 22, 23',
  '--honor-red-rgb': '31, 32, 33',
};
const SEGMENTS = ['moveTo', 'lineTo', 'arc', 'arcTo', 'ellipse', 'rect', 'roundRect', 'quadraticCurveTo', 'bezierCurveTo', 'closePath'];

// Keeps one entry per drawImage, fill or stroke; a paint carries its path and colour.
function recordingContext() {
  const log = [];
  let segments = [];
  const ctx = {
    log,
    beginPath() { segments = []; },
    drawImage(image, x, y, w, h) { log.push({ op: 'glow', x: x + w / 2, y: y + h / 2 }); },
    fill() { log.push({ op: 'fill', color: ctx.fillStyle, path: segments.slice() }); },
    stroke() { log.push({ op: 'stroke', color: ctx.strokeStyle, path: segments.slice() }); },
    createRadialGradient: () => ({ addColorStop() {} }),
    measureText: () => ({ width: 10 }),
  };
  SEGMENTS.forEach((name) => { ctx[name] = (...args) => { segments.push({ name, args }); }; });
  ['clearRect', 'fillRect', 'setTransform', 'save', 'restore', 'scale', 'translate', 'fillText'].forEach((name) => { ctx[name] = () => {}; });
  return ctx;
}

// Just enough of a page for the script to build its controls around the canvas.
function makeElement(created) {
  const found = new Map();
  const ctx = recordingContext();
  const el = {
    style: { setProperty() {}, removeProperty() {} },
    dataset: {},
    listeners: {},
    classList: { add() {}, remove() {}, toggle() {}, contains: () => false },
    addEventListener(type, fn) { (el.listeners[type] = el.listeners[type] || []).push(fn); },
    removeEventListener() {},
    setAttribute() {},
    getAttribute: () => null,
    removeAttribute() {},
    appendChild: (child) => child,
    append() {},
    contains: () => false,
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 600 }),
    querySelectorAll: () => [],
    querySelector(selector) {
      if (!found.has(selector)) found.set(selector, makeElement(created));
      return found.get(selector);
    },
    getContext: () => ctx,
  };
  created.push(el);
  return el;
}

// Runs the page script on one skill and returns what the next full frame paints for it.
async function paint(skill, options) {
  const created = [];
  const hero = makeElement(created);
  const canvas = makeElement(created);
  canvas.parentElement = hero;
  const warnings = [];
  let frames = [];
  const files = {
    'graph/gaia.json': { skills: [Object.assign({ id: 'sample', name: 'Sample', prerequisites: [] }, skill)] },
    'graph/named/index.json': { buckets: { sample: [{ id: 'someone/sample', origin: true, level: '2★' }] } },
  };
  const window = {
    // Reduced motion: no idle rotation, so the frame is the same on every run.
    matchMedia: (query) => ({ matches: query.includes('reduced-motion'), addEventListener() {} }),
    addEventListener() {},
    removeEventListener() {},
    location: { search: '', href: 'http://localhost/', pathname: '/' },
  };
  vm.runInNewContext(SOURCE, {
    window,
    document: {
      documentElement: makeElement(created),
      body: makeElement(created),
      getElementById: (id) => ({ hero, canvas3d: canvas })[id] || null,
      createElement: () => makeElement(created),
      querySelector: () => null,
      querySelectorAll: () => [],
      addEventListener() {},
      removeEventListener() {},
    },
    getComputedStyle: () => ({ getPropertyValue: (name) => COLOR[name] || '' }),
    requestAnimationFrame: (fn) => frames.push(fn),
    cancelAnimationFrame() {},
    requestIdleCallback: (fn) => fn(),
    setTimeout() {},
    performance: { now: () => 0 },
    fetch: async (url) => ({ ok: true, headers: { get: () => 'application/json' }, json: async () => files[url] }),
    URLSearchParams,
    console: { warn: (...args) => warnings.push(args.map(String).join(' ')) },
  }, { filename: FILE });
  await new Promise((resolve) => setImmediate(resolve));
  assert.deepEqual(warnings, [], 'the page script loads the graph');

  if (options && options.namedSkillsOn) {
    const button = created.find((el) => el.className === 'graph-redpill');
    button.listeners.click.forEach((fn) => fn());
  }
  const log = canvas.getContext().log;
  log.length = 0;
  frames.splice(0).forEach((fn) => fn(16));
  // The background stars come first. Each node then starts with its glow.
  const start = log.findIndex((entry) => entry.op === 'glow');
  assert.ok(start >= 0, 'the frame paints the node');
  const [glow, ...paints] = log.slice(start);
  assert.ok(paints.length > 0 && paints.every((entry) => entry.op !== 'glow'), 'one node, one glow, then its body');
  return { center: glow, paints };
}

const names = (entry) => entry.path.map((segment) => segment.name);
const rgba = (token) => new RegExp('^rgba\\(' + COLOR[token].replace(/\s/g, '') + ',');

function assertOpenDiamond({ center, paints }, token) {
  assert.equal(paints.length, 1, 'the outline is the only paint: no body, no highlight');
  const [outline] = paints;
  assert.equal(outline.op, 'stroke', 'the diamond is open, not filled');
  assert.match(outline.color, rgba(token));
  assert.deepEqual(names(outline), ['moveTo', 'lineTo', 'lineTo', 'lineTo', 'closePath']);
  const corners = outline.path.slice(0, 4).map(({ args }) => [args[0] - center.x, args[1] - center.y]);
  const size = Math.max(...corners.flat());
  assert.ok(size > 0.5, 'the diamond is large enough to see');
  // Top, right, bottom, left: a square standing on its corner, around the node.
  [[0, -size], [size, 0], [0, size], [-size, 0]].forEach((want, i) => {
    want.forEach((value, axis) => {
      assert.ok(Math.abs(corners[i][axis] - value) < 1e-6, `corner ${i} is ${corners[i]}, want ${want}`);
    });
  });
}

function assertCircle({ center, paints }, token) {
  paints.forEach((entry) => assert.deepEqual(names(entry), ['arc'], 'a round node has no straight edges'));
  const body = paints[0];
  assert.equal(body.op, 'fill');
  assert.match(body.color, rgba(token));
  const [x, y, radius, from, to] = body.path[0].args;
  assert.ok(Math.abs(x - center.x) < 1e-6 && Math.abs(y - center.y) < 1e-6, 'the circle sits on the node');
  assert.ok(radius > 0.5, 'the circle is large enough to see');
  assert.equal(to - from, Math.PI * 2, 'the circle is complete');
}

test('a basic skill is a filled circle', async () => {
  assertCircle(await paint({ type: 'basic' }), '--tier-basic-rgb');
});

test('a fusion is a closed four-point diamond outline without a circle', async () => {
  assertOpenDiamond(await paint({ type: 'fusion' }), '--tier-fusion-rgb');
});

test('an older graph file that says extra or composite gives the same diamond', async () => {
  const want = await paint({ type: 'fusion' });
  for (const type of ['extra', 'composite']) {
    const got = await paint({ type });
    assertOpenDiamond(got, '--tier-fusion-rgb');
    assert.deepEqual(got, want, type);
  }
});

test('from afar a Unique fusion is a diamond and a Unique basic is a circle', async () => {
  const unique = { branch: 'unique', namedMaxLevel: '4★' };
  assertOpenDiamond(await paint({ type: 'fusion', ...unique }), '--tier-fusion-rgb');
  assertCircle(await paint({ type: 'basic', ...unique }), '--tier-basic-rgb');
});

test('with Named Skills on, a named fusion is a red diamond', async () => {
  assertOpenDiamond(await paint({ type: 'fusion', namedMaxLevel: '2★' }, { namedSkillsOn: true }), '--honor-red-rgb');
});
