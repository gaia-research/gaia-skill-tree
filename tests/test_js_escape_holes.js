'use strict';

// Hostile registry values must stay inert in the markup that evidence-library.js and
// skill-explorer.js build: text and attribute holes are escaped, link targets cannot carry
// a script scheme, and no value is placed inside an inline on*= handler (the click
// behaviour those handlers carried is bound with addEventListener and reads data-*).
// skill-graph.js builds its collection cards inside the canvas closure; its hostile cases
// are exercised in a browser instead (see the unit's proof record).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const HOSTILE = '"><img src=x onerror="globalThis.pwned=1">\'';

function makeDom(opts) {
  opts = opts || {};
  const writes = [];
  const byId = {};
  function element(id) {
    const classes = new Set(id === 'body' ? (opts.bodyClasses || []) : []);
    return {
      id,
      attrs: {},
      dataset: {},
      style: {},
      listeners: {},
      clicks: 0,
      textContent: '',
      _html: '',
      classList: {
        add: (...c) => c.forEach(x => classes.add(x)),
        remove: (...c) => c.forEach(x => classes.delete(x)),
        toggle: (c, on) => { const v = on === undefined ? !classes.has(c) : on; if (v) classes.add(c); else classes.delete(c); return v; },
        contains: c => classes.has(c),
      },
      get innerHTML() { return this._html; },
      set innerHTML(v) { this._html = String(v); writes.push({ id, html: this._html }); },
      addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
      querySelector(sel) { return (opts.query && opts.query(id, sel)) || null; },
      querySelectorAll() { return []; },
      appendChild(c) { return c; },
      remove() {},
      focus() {},
      click() { this.clicks += 1; },
      closest() { return null; },
      setAttribute(k, v) { this.attrs[k] = String(v); },
      getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },
      removeAttribute(k) { delete this.attrs[k]; },
      hasAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k); },
      getBoundingClientRect() { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }; },
      getClientRects() { return []; },
    };
  }
  const document = {
    readyState: 'complete',
    body: element('body'),
    documentElement: element('html'),
    head: element('head'),
    getElementById(id) {
      if ((opts.missing || []).includes(id)) return null;
      return byId[id] || (byId[id] = element(id));
    },
    querySelector() { return null; },
    querySelectorAll(sel) { return opts.docQueryAll ? opts.docQueryAll(sel) : []; },
    createElement(tag) { return element('new:' + tag); },
    addEventListener() {},
  };
  return { document, writes, byId, element };
}

function sandboxFor(dom, extra) {
  const sandbox = Object.assign({
    console, URL, URLSearchParams, Promise, Math, JSON, Date, Set, Map, Object, Array, String, Number,
    setTimeout: () => 0, clearTimeout() {},
    document: dom.document,
    location: { hostname: 'localhost', pathname: '/index.html', hash: '', search: '', href: 'http://localhost/index.html', assign() {} },
    history: { pushState() {}, replaceState() {}, back() {} },
    navigator: { clipboard: { written: [], writeText(t) { this.written.push(t); return Promise.resolve(); } } },
    getComputedStyle: () => ({ getPropertyValue: () => '' }),
    fetch: () => Promise.reject(new Error('offline')),
    addEventListener() {},
  }, extra || {});
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  return vm.createContext(sandbox);
}

function run(file, context) {
  const source = fs.readFileSync(path.join(__dirname, '..', 'docs', 'js', file), 'utf8');
  vm.runInContext(source, context, { filename: file });
}

const flush = () => new Promise(resolve => setImmediate(resolve));

// Every tag and attribute name in a markup string. Attribute values are double-quoted (or bare)
// and an escaped value carries no raw quote, so a tag ends at the first '>' outside a value.
// The tag is matched by a linear scanner, not one nested-quantifier regular expression: a
// quoted value and a bare value can both match the same text, which backtracks exponentially.
function markupNames(html) {
  const tags = [];
  const attrs = [];
  const space = ch => ch !== undefined && /\s/.test(ch);
  const nameChar = ch => ch !== undefined && !space(ch) && !'=>"\'/'.includes(ch);
  const run = (from, test) => {
    let i = from;
    while (i < html.length && test(html[i])) i++;
    return i;
  };
  // Furthest position known to hold no further quote of a kind, so an unclosed quote is scanned once.
  const noQuoteFrom = { '"': Infinity, "'": Infinity };
  const closeQuote = (quote, from) => {
    if (from >= noQuoteFrom[quote]) return -1;
    const at = html.indexOf(quote, from);
    if (at < 0) noQuoteFrom[quote] = from;
    return at;
  };
  // Ends (in priority order) of one ` name[=value]` attribute starting at p; empty when there is none.
  const attrEnds = p => {
    const afterSpace = run(p, space);
    if (afterSpace === p) return [];
    const nameEnd = run(afterSpace, nameChar);
    if (nameEnd === afterSpace) return [];
    if (html[nameEnd] !== '=') return [nameEnd];
    const ends = [];
    const quote = html[nameEnd + 1];
    if (quote === '"' || quote === "'") {
      const close = closeQuote(quote, nameEnd + 2);
      if (close >= 0) ends.push(close + 1);
    }
    const bareEnd = run(nameEnd + 1, ch => !space(ch) && ch !== '>');
    if (bareEnd > nameEnd + 1) ends.push(bareEnd);
    return ends;
  };
  // End of the closing `\s*\/?>` at p, or -1.
  const closeAt = p => {
    let i = run(p, space);
    if (html[i] === '/') i++;
    return html[i] === '>' ? i + 1 : -1;
  };
  // Depth-first over attribute end positions, preferring another attribute over closing the tag.
  const matchTag = nameEnd => {
    const seen = new Set();
    const stack = [{ close: false, at: nameEnd }];
    while (stack.length) {
      const { close, at } = stack.pop();
      if (close) {
        const tagEnd = closeAt(at);
        if (tagEnd >= 0) return { attrEnd: at, tagEnd };
        continue;
      }
      if (seen.has(at)) continue;
      seen.add(at);
      stack.push({ close: true, at });
      const ends = attrEnds(at);
      for (let i = ends.length - 1; i >= 0; i--) stack.push({ close: false, at: ends[i] });
    }
    return null;
  };
  let from = 0;
  while (from < html.length) {
    const open = html.indexOf('<', from);
    if (open < 0) break;
    from = open + 1;
    if (!/[a-zA-Z]/.test(html[from] || '')) continue;
    const nameEnd = run(from, ch => /[\w-]/.test(ch));
    const found = matchTag(nameEnd);
    if (!found) continue;
    tags.push(html.slice(from, nameEnd).toLowerCase());
    const attrRe = /\s+([^\s=>"'\/]+)/g;
    const bare = html.slice(nameEnd, found.attrEnd).replace(/="[^"]*"|='[^']*'|=[^\s>]+/g, '');
    let a;
    while ((a = attrRe.exec(bare))) attrs.push(a[1].toLowerCase());
    from = found.tagEnd;
  }
  return { tags, attrs };
}

function assertInert(html, label) {
  const { tags, attrs } = markupNames(html);
  assert.ok(tags.length > 0, label + ' rendered markup');
  assert.deepEqual(attrs.filter(a => a.startsWith('on')), [], label + ' carries no on* attribute');
  assert.deepEqual(tags.filter(t => t === 'img' || t === 'script'), [], label + ' carries no injected element');
}

test('evidence-library: hostile type, grade and metric values render escaped, with no inline handler', async () => {
  const gaia = {
    skills: [{
      id: 'gen-a', name: 'Generic A',
      evidence: [
        { type: HOSTILE, source: 'https://example.org/a', grade: HOSTILE, stars: HOSTILE, views: HOSTILE, citations: HOSTILE, reviewers: HOSTILE, commits: HOSTILE },
        { type: 'repo-own', source: 'https://example.org/b', grade: 'A', stars: 1200 },
      ],
    }],
  };
  const named = { buckets: {} };
  const response = body => Promise.resolve({ ok: true, json: () => Promise.resolve(body) });
  const tabs = [];
  const dom = makeDom({ docQueryAll: sel => tabs.filter(t => sel === '[' + t.attr + ']') });
  const ctx = sandboxFor(dom, { fetch: url => response(String(url).includes('named') ? named : gaia) });
  run('evidence-library.js', ctx);
  await flush(); await flush();

  const stats = dom.byId.evStats.innerHTML;
  const chart = dom.byId.evChart.innerHTML;
  const index = dom.byId.evIndex.innerHTML;
  for (const [name, html] of [['stats', stats], ['chart', chart], ['index', index]]) {
    assertInert(html, name);
  }
  assert.ok(stats.includes('data-jump-type="&quot;&gt;&lt;img src=x onerror=&quot;globalThis.pwned=1&quot;&gt;&#039;"'), 'type escaped into data-jump-type');
  assert.ok(stats.includes('<div class="ev-stat-label">&quot;&gt;&lt;img'), 'type escaped as text');
  assert.ok(stats.includes('data-jump-type="repo-own"'), 'legitimate type kept verbatim');
  assert.ok(chart.includes('data-jump-grade="A"'), 'grade rows carry their grade');
  assert.ok(index.includes('data-trust-grade="&quot;"'), 'single-character hostile grade escaped');
  assert.ok(index.includes('aria-label="&quot;&gt;&lt;img'), 'stars escaped in attribute');
  assert.ok(index.includes('★ 1.2k</span>'), 'legitimate stars still formatted');

  // The delegated listeners click the first element whose data-type / data-grade equals the
  // stored value, compared as a string (no selector is built from it).
  const decoy = Object.assign(dom.element('decoy'), { attr: 'data-type' });
  decoy.setAttribute('data-type', 'repo-own');
  const target = Object.assign(dom.element('target'), { attr: 'data-type' });
  target.setAttribute('data-type', HOSTILE);
  const gradeTab = Object.assign(dom.element('grade'), { attr: 'data-grade' });
  gradeTab.setAttribute('data-grade', 'A');
  tabs.push(decoy, target, gradeTab);
  const card = { getAttribute: k => (k === 'data-jump-type' ? HOSTILE : null) };
  dom.byId.evStats.listeners.click.forEach(fn => fn({ target: { closest: sel => (sel === '[data-jump-type]' ? card : null) } }));
  assert.equal(target.clicks, 1);
  assert.equal(decoy.clicks, 0);
  const row = { getAttribute: k => (k === 'data-jump-grade' ? 'A' : null) };
  dom.byId.evChart.listeners.click.forEach(fn => fn({ target: { closest: sel => (sel === '[data-jump-grade]' ? row : null) } }));
  assert.equal(gradeTab.clicks, 1);
  assert.equal(ctx.pwned, undefined);
});

function openExplorerWith(ns, extraBuckets) {
  let seBody = null;
  let copyBtn = null;
  const dom = makeDom({
    bodyClasses: ['named-explorer-page'],
    missing: ['treeDialog', 'seFlowWrap'],
    query: (id, sel) => {
      if (sel === '.se-body') return seBody;
      if (id === 'se-body' && sel === '.se-loading-install .ns-install-copy') return copyBtn;
      return null;
    },
  });
  seBody = dom.element('se-body');
  copyBtn = dom.element('loading-copy');
  const ctx = sandboxFor(dom, {
    _gaiaMeta: { levelColors: { '3★': { hex: 'red"><img src=x onerror="globalThis.pwned=1">', bg: 'x', border: 'x' } }, levelLabels: { '3★': 'Three' } },
    _gaiaSkillMap: {},
    _gaiaNamedBuckets: Object.assign({ gen: [ns] }, extraBuckets || {}),
    _gaiaNamedAll: [ns],
  });
  run('skill-explorer.js', ctx);
  ctx.openSkillExplorer(ns.id);
  return { dom, ctx, seBody, copyBtn };
}

test('skill-explorer: README links refuse script schemes, http(s), mailto and relative links still render', () => {
  const ns = {
    id: 'acme/widget', name: 'Widget', level: '3★', contributor: 'acme', genericSkillRef: 'gen',
    links: {},
    installBody: [
      '[bad](javascript:location=name)',
      '[spaced]( JavaScript:location=name)',
      '[tabbed](java\tscript:location=name)',
      '[data](data:text/html,x)',
      '[good](https://example.org/docs)',
      '[rel](docs/setup.md)',
      '[mail](mailto:a@example.org)',
    ].join('\n'),
  };
  const { dom, ctx } = openExplorerWith(ns);
  const install = dom.byId['se-install'].innerHTML;
  assertInert(install, 'install');
  assert.doesNotMatch(install, /href="[^"]*(javascript|data|vbscript):/i);
  for (const text of ['bad', 'spaced', 'tabbed', 'data']) assert.match(install, new RegExp('<p>' + text + '</p>'), 'refused link keeps its text: ' + text);
  assert.match(install, /<a href="https:\/\/example\.org\/docs" target="_blank" rel="noopener">good<\/a>/);
  assert.match(install, /<a href="mailto:a@example\.org" target="_blank" rel="noopener">mail<\/a>/);
  assert.match(install, /<a href="docs\/setup\.md" target="_blank" rel="noopener">rel<\/a>/);
  assert.equal(ctx.pwned, undefined);
});

test('skill-explorer: a script-scheme repo link is dropped from Links and cannot root README links', () => {
  const ns = {
    id: 'acme/widget', name: 'Widget', level: '3★', contributor: 'acme', genericSkillRef: 'gen',
    links: { github: 'javascript:alert(1)//"><img src=x onerror="globalThis.pwned=1">' },
    installBody: '[rel](docs/setup.md)',
  };
  const { dom, ctx } = openExplorerWith(ns);
  const install = dom.byId['se-install'].innerHTML;
  assertInert(install, 'install');
  assert.match(install, /<p>rel<\/p>/, 'relative link resolved against a script-scheme root is refused');
  const docs = dom.byId['se-docs'].innerHTML;
  assertInert(docs, 'docs');
  assert.doesNotMatch(docs, /javascript:/i, 'hostile repo link is dropped');
  assert.match(docs, /Issues ↗/);
  assert.equal(ctx.pwned, undefined);
});

test('skill-explorer: a GitHub repo root still resolves relative README links and the Repo link', () => {
  const ns = {
    id: 'acme/widget', name: 'Widget', level: '3★', contributor: 'acme', genericSkillRef: 'gen',
    links: { github: 'https://github.com/acme/widget/blob/main/SKILL.md' },
    installBody: '[rel](docs/setup.md)',
  };
  const { dom } = openExplorerWith(ns);
  assert.match(dom.byId['se-install'].innerHTML, /<a href="https:\/\/github\.com\/acme\/widget\/blob\/main\/docs\/setup\.md" target="_blank" rel="noopener">rel<\/a>/);
  assert.match(dom.byId['se-docs'].innerHTML, /href="https:\/\/github\.com\/acme\/widget\/blob\/main\/SKILL\.md" target="_blank" rel="noopener">/);
});

test('skill-explorer: hostile level colour stays inside the breadcrumb style attribute', () => {
  const ns = { id: 'acme/widget', name: 'Widget', level: '3★', contributor: 'acme', genericSkillRef: 'gen', links: {} };
  const { dom, ctx } = openExplorerWith(ns);
  const crumb = dom.byId.seBreadcrumb.innerHTML;
  assertInert(crumb, 'breadcrumb');
  assert.ok(crumb.includes('style="font-size: inherit; color: red&quot;&gt;&lt;img src=x onerror=&quot;globalThis.pwned=1&quot;&gt;;"'));
  assert.equal(ctx.pwned, undefined);
});

test('skill-explorer: the loading copy button and the path labels carry no inline handler', () => {
  const ns = { id: 'acme/widget', name: 'Widget', level: '3★', contributor: 'acme', genericSkillRef: 'gen', links: {} };
  const { dom, ctx, copyBtn } = openExplorerWith(ns);
  const loading = dom.writes.map(w => w.html).find(h => h.includes('se-loading-install'));
  assert.ok(loading, 'loading placeholder rendered');
  assertInert(loading, 'loading');
  assert.ok(loading.includes('data-cmd="gaia install acme/widget"'));
  // The copy behaviour moved to a listener: it stops propagation and copies data-cmd verbatim.
  copyBtn.dataset.cmd = 'gaia install acme/widget';
  let stopped = false;
  copyBtn.listeners.click.forEach(fn => fn({ stopPropagation() { stopped = true; } }));
  assert.equal(stopped, true);
  assert.deepEqual(ctx.navigator.clipboard.written, ['gaia install acme/widget']);
  const path = dom.byId['se-upgrade'].innerHTML;
  assert.ok(path.includes('data-nav-type="named" data-nav-target="acme/widget"'), 'label navigation rides on data-nav-*');
  assertInert(path, 'path');
});
