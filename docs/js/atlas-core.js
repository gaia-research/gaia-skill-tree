/**
 * atlas-core.js — the small view and data layer every redesigned page shares.
 *
 * One set of page templates serves two callers:
 *   - the build (scripts/atlas/prerender.mjs, run by scripts/build_docs.py) renders
 *     each page to real HTML from the current generated data, so a page reads,
 *     links and indexes without JavaScript;
 *   - the browser hydrates that HTML in place, then keeps it fresh: it re-reads the
 *     live JSON, follows the Tree lens and runs the interactive parts.
 *
 * Exposes window.GaiaAtlas:
 *   html`...`, raw(), esc()      escaped templating (every hole is escaped unless raw)
 *   define(name, view)           register a page view
 *   part(name, factory)          register a reusable part (used by several pages)
 *   url(path), href(route, o)    page-relative URLs for data and navigation
 *   load(name)                   cached read of one live generated file
 *   registry()                   the registry read once, shaped for the pages
 *   rankName, meterPct, fmtDate, medallion, avatar, wreath
 *
 * A page is <main class="atlas" data-atlas-page="NAME" data-root="../">. Pages read
 * live generated data only (docs/graph, docs/api/v1, docs/meta). Nothing here
 * carries a figure, a name or a ranking of its own.
 *
 * Load after mounts.js and site-nav.js (it reads window.GaiaTreeLens).
 */
(function () {
  'use strict';

  // ── Page root ──────────────────────────────────────────────────────────
  // The prefix from this page back to the site root: '' at the root, '../' one
  // level down. The page states it on <main data-root>, so the same value is
  // used when the build renders the page and when the browser hydrates it.
  const hasDom = typeof document !== 'undefined' && !!document.querySelector;
  let pageRoot = '';

  function setRoot(value) {
    pageRoot = String(value || '');
  }

  /**
   * A site path made relative to this page, or an absolute http(s) address unchanged. Paths can
   * come from data (a report's url in posts.json), so any other scheme (javascript:, data:)
   * and protocol-relative forms are refused: they resolve to the page root instead.
   */
  function url(path) {
    const text = String(path == null ? '' : path).replace(/[\u0000-\u0020\u007f]+/g, '');
    if (/^https?:\/\//i.test(text)) return text;
    if (/^[a-z][a-z0-9+.-]*:/i.test(text) || text.indexOf('//') === 0 || text.indexOf('\\') >= 0) return pageRoot || './';
    return pageRoot + text.replace(/^\//, '');
  }

  /** The two subject ids of an applicable Arbor edge, or null when the record is malformed. */
  function edgeEnds(edge) {
    const pair = edge && edge.pairApplicable && edge.pair;
    const from = pair && pair.from && pair.from.id;
    const to = pair && pair.to && pair.to.id;
    return typeof from === 'string' && from && typeof to === 'string' && to ? { from: from, to: to } : null;
  }

  /**
   * What is on record behind an Arbor edge, read only from the published projection:
   * how many observations it has, whether a governed interpretation exists, a short
   * label for the pair, and where the interpretation record can be read.
   */
  function edgeEvidence(edge) {
    const obs = edge && Array.isArray(edge.observationSources) ? edge.observationSources.length : 0;
    const source = edge && typeof edge.interpretationSource === 'string' && /^[a-f0-9]{64}$/.test(edge.interpretationSource) ? edge.interpretationSource : '';
    const label = obs ? obs + (obs === 1 ? ' observation' : ' observations') + (source ? ' · governed reading' : ' · not yet interpreted') : 'unmeasured';
    return {
      obs: obs,
      read: !!source,
      label: label,
      href: source ? 'https://github.com/gaia-research/gaia-skill-tree/blob/main/registry/arbor/sources/edge-interpretations/' + source + '.json' : '',
    };
  }

  // ── Escaped templating ─────────────────────────────────────────────────
  function Raw(text) { this.text = text; }
  function raw(text) { return new Raw(text == null ? '' : String(text)); }

  function esc(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function fill(value) {
    if (value == null) return '';
    if (value === true || value === false) return String(value); // for aria-pressed and friends
    if (value instanceof Raw) return value.text;
    if (Array.isArray(value)) return value.map(fill).join('');
    return esc(value);
  }

  /** html`<p>${text}</p>` returns a Raw; holes are escaped unless they are Raw or arrays of Raw. */
  function html(strings) {
    let out = strings[0];
    for (let i = 1; i < strings.length; i++) out += fill(arguments[i]) + strings[i];
    return new Raw(out);
  }

  // ── DOM morph ──────────────────────────────────────────────────────────
  // Positional reconciliation. Elements keep their identity when the tag (and
  // data-key, where given) matches, so focus, scroll, canvases and running
  // animations survive a re-render. Nodes marked data-keep are never touched
  // after they are first inserted: they belong to another script.
  function sameNode(a, b) {
    if (a.nodeType !== b.nodeType) return false;
    if (a.nodeType !== 1) return true;
    if (a.tagName !== b.tagName) return false;
    return (a.getAttribute('data-key') || '') === (b.getAttribute('data-key') || '');
  }

  function syncAttributes(from, to) {
    const next = to.attributes;
    for (let i = 0; i < next.length; i++) {
      if (from.getAttribute(next[i].name) !== next[i].value) from.setAttribute(next[i].name, next[i].value);
    }
    // data-live-* attributes are set by scripts after render (a stage seen once, an orb near
    // an edge). They belong to the running page, so a re-render leaves them alone.
    const prev = from.attributes;
    for (let i = prev.length - 1; i >= 0; i--) {
      if (!to.hasAttribute(prev[i].name) && prev[i].name.indexOf('data-live-') !== 0) from.removeAttribute(prev[i].name);
    }
    if (from.tagName === 'INPUT' || from.tagName === 'TEXTAREA' || from.tagName === 'SELECT') {
      const wanted = to.getAttribute('value');
      if (wanted !== null && from.value !== wanted && document.activeElement !== from) from.value = wanted;
      if (from.type === 'checkbox' || from.type === 'radio') from.checked = to.hasAttribute('checked');
    }
  }

  function morphChildren(from, to) {
    let a = from.firstChild;
    let b = to.firstChild;
    while (b) {
      const nextB = b.nextSibling;
      if (a && sameNode(a, b)) {
        if (a.nodeType === 1) {
          if (!a.hasAttribute('data-keep')) {
            syncAttributes(a, b);
            morphChildren(a, b);
          }
        } else if (a.nodeValue !== b.nodeValue) {
          a.nodeValue = b.nodeValue;
        }
        a = a.nextSibling;
      } else {
        // Look ahead for a keyed match before inserting, so a keyed node moves instead of being rebuilt.
        let found = null;
        if (b.nodeType === 1 && b.hasAttribute('data-key')) {
          for (let scan = a; scan; scan = scan.nextSibling) {
            if (sameNode(scan, b)) { found = scan; break; }
          }
        }
        if (found) {
          from.insertBefore(found, a);
          if (!found.hasAttribute('data-keep')) {
            syncAttributes(found, b);
            morphChildren(found, b);
          }
        } else {
          from.insertBefore(b, a);
        }
      }
      b = nextB;
    }
    while (a) {
      const nextA = a.nextSibling;
      from.removeChild(a);
      a = nextA;
    }
  }

  function morph(target, markup) {
    const template = document.createElement('template');
    template.innerHTML = markup instanceof Raw ? markup.text : String(markup);
    morphChildren(target, template.content);
  }

  // ── Views ──────────────────────────────────────────────────────────────
  /**
   * A view is:
   *   load:     () => Promise<data>      every live file the page reads
   *   state:    (data) => object         initial state built from that data
   *   render:   (state, api) => Raw      pure: the build calls it too. It may
   *                                      instead return { slot: Raw } to fill the
   *                                      page's [data-atlas-slot] elements, when
   *                                      hand-kept markup sits between them
   *   actions:  { name(api, el, event) } for elements carrying data-act="name"
   *   inputs:   { name(api, el, event) } for data-input / data-change="name"
   *   parts:    { key: partName | [partName, options] }
   *   mounted:  (api) => void            browser only, once after hydration
   *   updated:  (api, previousState)     browser only, after every later render
   * api is { state, set(patch), world, el, parts }. A part has the same shape; its
   * state lives at state[key], its actions are addressed as "key:name", and the
   * page draws it with api.parts[key].render().
   */
  const views = {};
  const partFactories = {};

  function define(name, view) { views[name] = view; }
  function part(name, factory) { partFactories[name] = factory; }

  function buildParts(view) {
    const out = {};
    Object.keys(view.parts || {}).forEach(function (key) {
      const spec = view.parts[key];
      const name = Array.isArray(spec) ? spec[0] : spec;
      const options = Array.isArray(spec) ? spec[1] : {};
      if (!partFactories[name]) throw new Error('atlas part not loaded: ' + name);
      out[key] = partFactories[name](options || {});
    });
    return out;
  }

  function loadAll(view, parts) {
    const keys = Object.keys(parts);
    return Promise.all([view.load ? view.load() : null].concat(keys.map(function (key) {
      return parts[key].load ? parts[key].load() : null;
    }))).then(function (results) {
      // Without a state function the loaded data is the state.
      const state = Object.assign({}, view.state ? view.state(results[0]) : results[0]);
      keys.forEach(function (key, i) {
        state[key] = Object.assign({}, parts[key].state ? parts[key].state(results[i + 1]) : {});
      });
      return state;
    });
  }

  function makeApi(view, parts, state, world, el, onSet) {
    // live is false while the build renders the page and true in the browser.
    const api = { el: el, state: state, world: world, parts: {}, ns: '', live: !!el };
    api.set = function (patch) {
      const previous = api.state;
      api.state = Object.assign({}, previous, typeof patch === 'function' ? patch(previous) : patch);
      if (onSet) onSet(previous);
    };
    Object.keys(parts).forEach(function (key) {
      const scoped = {
        el: el,
        ns: key + ':',
        live: !!el,
        get world() { return api.world; },
        get state() { return api.state[key]; },
        set: function (patch) {
          const current = api.state[key];
          const next = {};
          next[key] = Object.assign({}, current, typeof patch === 'function' ? patch(current) : patch);
          api.set(next);
        },
        render: function () { return parts[key].render(api.state[key], scoped); },
      };
      api.parts[key] = scoped;
    });
    return api;
  }

  /** Build-time render of one page in the default world. Returns the markup string. */
  function renderStatic(name, root) {
    const view = views[name];
    if (!view) return Promise.reject(new Error('atlas page not defined: ' + name));
    setRoot(root);
    const parts = buildParts(view);
    return loadAll(view, parts).then(function (state) {
      const api = makeApi(view, parts, state, 'ygg', null, null);
      const out = view.render(api.state, api);
      if (out instanceof Raw) return out.text;
      const slots = {};
      Object.keys(out).forEach(function (key) { slots[key] = out[key].text; });
      return slots;
    });
  }

  /** The page's argument (<main data-atlas-arg>), e.g. the handle of a profile page. */
  let pageArg = typeof window !== 'undefined' && window.GAIA_ATLAS_ARG ? String(window.GAIA_ATLAS_ARG) : '';
  function arg() { return pageArg; }

  /** Browser: hydrate the prerendered page, then keep it live. */
  function hydrate(el) {
    const view = views[el.getAttribute('data-atlas-page')];
    if (!view) return Promise.resolve(null);
    setRoot(el.getAttribute('data-root'));
    pageArg = el.getAttribute('data-atlas-arg') || '';
    const parts = buildParts(view);
    // Until the live data arrives the built HTML stays on screen untouched. If the
    // data cannot be read at all, the built page is still the page.
    return loadAll(view, parts).then(function (state) {
      let queued = false;
      let rendered = false;
      let before = null;

      const api = makeApi(view, parts, state, currentWorld(), el, function (previous) {
        if (!before) before = previous;
        schedule();
      });

      function schedule() {
        if (queued) return;
        queued = true;
        Promise.resolve().then(paint);
      }

      function paint() {
        queued = false;
        const previous = before;
        before = null;
        api.world = currentWorld();
        const out = view.render(api.state, api);
        if (out instanceof Raw) morph(el, out);
        else Object.keys(out).forEach(function (key) {
          const slot = el.querySelector('[data-atlas-slot="' + key + '"]');
          if (slot) morph(slot, out[key]);
        });
        if (!rendered) {
          rendered = true;
          el.removeAttribute('data-pending');
          el.setAttribute('data-atlas-live', '');
          if (view.mounted) view.mounted(api);
          Object.keys(parts).forEach(function (key) { if (parts[key].mounted) parts[key].mounted(api.parts[key]); });
        } else {
          if (view.updated) view.updated(api, previous || api.state);
          Object.keys(parts).forEach(function (key) { if (parts[key].updated) parts[key].updated(api.parts[key]); });
        }
      }

      function dispatch(kind, attribute, event) {
        const node = event.target.closest('[' + attribute + ']');
        if (!node || !el.contains(node)) return;
        const address = node.getAttribute(attribute).split(':');
        const owner = address.length > 1 ? parts[address[0]] : view;
        const scope = address.length > 1 ? api.parts[address[0]] : api;
        const handler = owner && owner[kind] && owner[kind][address[address.length - 1]];
        if (handler) handler(scope, node, event);
      }

      el.addEventListener('click', function (event) { dispatch('actions', 'data-act', event); });
      el.addEventListener('input', function (event) { dispatch('inputs', 'data-input', event); });
      el.addEventListener('change', function (event) { dispatch('inputs', 'data-change', event); });
      onWorld(function () { schedule(); });
      paint();
      return api;
    }).catch(function (error) {
      if (typeof console !== 'undefined') console.warn('Gaia Atlas: live data unavailable, showing the built page.', error);
      el.removeAttribute('data-pending');
      showStale(el);
      return null;
    });
  }

  function element(tag, attributes, text) {
    const node = document.createElement(tag);
    Object.keys(attributes).forEach(function (name) { node.setAttribute(name, attributes[name]); });
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function svgElement(tag, attributes) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    Object.keys(attributes).forEach(function (name) { node.setAttribute(name, attributes[name]); });
    return node;
  }

  /**
   * The live data could not be read: the built page stays, and says so. The build stamps
   * the registry snapshot date on <main data-snapshot>, so the fallback names its date.
   */
  function showStale(el) {
    if (el.querySelector('.stale')) return;
    const snapshot = el.getAttribute('data-snapshot');
    const note = document.createElement('div');
    note.className = 'wrap';
    // Built as nodes: the snapshot date only ever reaches the page as text. The text
    // nodes between elements keep the spacing the built pages have.
    const stale = element('div', { 'class': 'stale', role: 'status' });
    const icon = svgElement('svg', { width: '20', height: '20', viewBox: '0 0 24 24', 'aria-hidden': 'true' });
    icon.appendChild(svgElement('path', { d: 'M12 3L22 20H2Z', fill: 'none', stroke: 'currentColor', 'stroke-width': '1.5' }));
    icon.appendChild(svgElement('path', { d: 'M12 9v5M12 16.5v.5', stroke: 'currentColor', 'stroke-width': '1.8', 'stroke-linecap': 'round' }));
    const body = element('div', { 'class': 'stale-body' });
    body.append(
      element('b', {}, 'The live registry did not load'),
      '\n          ',
      element('span', { 'class': 'small' }, 'Showing ' + (snapshot ? 'the registry snapshot from ' + fmtDate(snapshot) : 'this page as it was built') + '. Ranks and evidence may be out of date.'));
    const retry = element('button', { type: 'button', 'class': 'btn btn-ghost' }, 'Try again');
    retry.addEventListener('click', function () { window.location.reload(); });
    stale.append('\n        ', icon, '\n        ', body, '\n        ', retry, '\n      ');
    note.appendChild(stale);
    el.insertBefore(note, el.firstChild);
  }

  function start() {
    const el = document.querySelector('main[data-atlas-page]');
    if (el) hydrate(el);
  }

  // ── World ──────────────────────────────────────────────────────────────
  function currentWorld() {
    if (!hasDom) return 'ygg';
    return window.GaiaTreeLens ? window.GaiaTreeLens.getWorld() : (document.documentElement.dataset.world || 'ygg');
  }

  function onWorld(fn) {
    if (hasDom && window.GaiaTreeLens) return window.GaiaTreeLens.onChange(fn);
    return function () {};
  }

  function setWorld(world) {
    if (hasDom && window.GaiaTreeLens) window.GaiaTreeLens.setWorld(world, { source: 'user' });
  }

  // ── Routes ─────────────────────────────────────────────────────────────
  // The prototype's route names, resolved to the live site's pages.
  const ROUTES = {
    home: 'index.html',
    atlas: 'graph/',
    skills: 'named/',
    evidence: 'evidence/',
    ledger: 'trust/ledger/',
    methodology: 'codex/trust-methodology.html',
    challenges: 'trust/challenges/',
    benchmarks: 'benchmarks/',
    contributors: 'u/',
    spotlight: 'u/?view=spotlight',
    heroes: 'heroes/',
    docs: 'en/',
    start: 'en/getting-started.html',
    submit: 'en/contributing.html',
    observatory: 'observatory/',
    reports: 'meta.html',
    weekly: 'reports/',
    trending: 'trending/',
    leaderboard: 'trust/leaderboard/',
    changelog: 'changelog/',
    about: 'about.html',
    badges: 'badges/',
    starless: 'starless.html',
  };

  function href(route, opts) {
    const o = opts || {};
    if (route === 'dossier') return url('named/report.html') + '?id=' + encodeURIComponent(o.id || '');
    if (route === 'profile') return url('u/' + encodeURIComponent(o.handle || '') + '/');
    if (route === 'capability') return url('named/') + '?generic=' + encodeURIComponent(o.id || '');
    return url(ROUTES[route] || route);
  }

  // ── Live data ──────────────────────────────────────────────────────────
  const FILES = {
    graph: 'graph/gaia.json',
    named: 'graph/named/index.json',
    ledger: 'graph/ledger/data.json',
    leaderboard: 'api/v1/leaderboard.json',
    arborRuntime: 'graph/arbor/runtime/index.json',
    arborIndex: 'graph/arbor/skill-index.json',
    arborEdges: 'graph/arbor/edges.json',
    posts: 'meta/posts.json',
    weekly: 'api/v1/reports/index.json',
  };
  const cache = {};

  function load(name) {
    const path = FILES[name] || name;
    if (!cache[path]) {
      cache[path] = fetch(url(path), { cache: 'no-cache' }).then(function (response) {
        if (!response.ok) throw new Error(path + ' ' + response.status);
        return response.json();
      });
      cache[path].catch(function () { delete cache[path]; });
    }
    return cache[path];
  }

  // ── Formatting ─────────────────────────────────────────────────────────
  const RANK_NAMES = { 0: 'Basic', 1: 'Awakened', 2: 'Named', 3: 'Evolved', 4: 'Extra', 5: 'Ultimate', 6: 'Apex' };
  const RANK_NAMES_UNIQUE = { 4: 'Unique', 5: 'Unique Ultimate', 6: 'Unique Impossible' };
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  function levelNum(level) {
    if (typeof level === 'number') return level | 0;
    const match = String(level == null ? '' : level).match(/\d+/);
    return match ? parseInt(match[0], 10) : 0;
  }

  function rankWord(level, branch) {
    return level >= 4 && branch === 'unique' ? RANK_NAMES_UNIQUE[level] : RANK_NAMES[level];
  }

  function rankName(level, branch) {
    return rankWord(level, branch) + ' · ' + level + '★';
  }

  /** Position on the log Trust Magnitude bar, 0 to 500. */
  function meterPct(tm) {
    return Math.min(100, Math.log(1 + (tm || 0)) / Math.log(501) * 100).toFixed(1);
  }

  /** '2026-11-24' or an ISO timestamp -> '24 Nov 2026'. */
  function fmtDate(value) {
    const parts = String(value || '').slice(0, 10).split('-');
    return parts.length === 3 && MONTHS[+parts[1] - 1] ? (+parts[2]) + ' ' + MONTHS[+parts[1] - 1] + ' ' + parts[0] : String(value || '');
  }

  const MEDALLION_SUITE = { 1: 'c1-suite-awakened', 2: 'c2-suite-named', 3: 'c3-suite-evolved', 4: 'c4-suite-extra', 5: 'c5-suite-ultimate', 6: 'c6-suite-apex' };
  const MEDALLION_UNIQUE = { 4: 'd4-unique', 5: 'd5-unique-ultimate', 6: 'd6-unique-impossible' };

  /** The approved rank medallion art for a level and branch. */
  function medallion(level, branch) {
    const name = (branch === 'unique' && MEDALLION_UNIQUE[level]) || MEDALLION_SUITE[level] || MEDALLION_SUITE[1];
    return url('assets/ascension-overdrive/aov4-' + name + '-badge.webp');
  }

  function avatar(handle, size) {
    return 'https://avatars.githubusercontent.com/' + encodeURIComponent(handle || '') + '?s=' + (size || 96);
  }

  function wreath() {
    return url('assets/origin-wreath-gold.svg');
  }

  // ── Copy ────────────────────────────────────────────────────────────────
  /**
   * The copy button for the code or prompt block it sits in (.code or pre). One page-wide
   * handler serves every such button, so a block is copyable before and after hydration.
   * What is copied is what a person would type: prompts ($) and comments are left out.
   */
  /**
   * The way into Skill Heaven, the runtime that consumes Arbor. One component for every Arbor
   * surface. With a public named skill it says how to use that skill there (install the plugin
   * once, summon with the skill's id as the search text); without one it is the same two steps
   * for any skill. /summon is a search by intent, so the copy never promises an exact-id install. A skill
   * that is withheld or below two stars is never named: the general form is drawn instead.
   * The skill is looked up by id in the shared registry; the caller's own fields are not trusted.
   * options.slim draws one line with the link, for places that only have room for a note.
   */
  const HEAVEN_URL = 'https://gaia-research.github.io/gaia-skill-heaven/';
  const HEAVEN_INSTALL = 'claude plugin install skill-heaven@gaia-skill-heaven';
  const HEAVEN_OUT = raw('<svg viewBox="0 0 20 20" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 5H5v10h10v-3M11 4h5v5M16 4l-7 7"/></svg>');
  function heaven(target, options) {
    // Only the id is taken from the caller. Level and withholding come from the loaded registry,
    // so a forged or stale object cannot put a withheld skill's id on the card. Before the
    // registry has loaded, nothing is named.
    const id = typeof target === 'string' ? target : (target && typeof target.id === 'string' ? target.id : '');
    const current = id && publicById && Object.prototype.hasOwnProperty.call(publicById, id) ? publicById[id] : null;
    const skill = current && !current.redacted && current.lv >= 2 ? current : null;
    const named = !!skill;
    const go = html`<a class="btn btn-ghost hvn-go" href="${HEAVEN_URL}" target="_blank" rel="noopener">Open Skill Heaven ${HEAVEN_OUT}</a>`;
    if (options && options.slim) {
      return html`<p class="hvn hvn-slim small"><span class="hud hvn-k">Runtime</span><span>Skill Heaven is the runtime that consumes Arbor: it summons a skill into one session and installs nothing.</span><a class="link hvn-link" href="${HEAVEN_URL}" target="_blank" rel="noopener">Open Skill Heaven ${HEAVEN_OUT}</a></p>`;
    }
    return html`<aside class="hvn${options && options.tight ? ' hvn-tight' : ''}" aria-label="${named ? 'Use this skill in Skill Heaven' : 'Skill Heaven, the runtime'}">
      <div class="hvn-head">
        <div class="stack gap-1"><span class="hud hvn-k">Runtime · Skill Heaven</span><h2 class="h4 hvn-title">${named ? 'Use it in Skill Heaven' : 'Summon these skills in Skill Heaven'}</h2></div>
        ${go}
      </div>
      <p class="small">${named ? 'Skill Heaven is the runtime that consumes Arbor. It brings this skill into one session and installs nothing.' : 'Skill Heaven is the runtime that consumes Arbor. It brings one skill into one session, when the task needs it, and installs nothing.'}</p>
      <ol class="hvn-steps">
        <li><span class="hud">1 · Install the plugin, once</span><div class="code">${copyButton('Copy the plugin install command')}<span class="ln">${HEAVEN_INSTALL}</span></div></li>
        <li><span class="hud">${named ? '2 · Summon in Skill Heaven: search for this skill' : '2 · Summon in Skill Heaven: search for a skill'}</span><div class="code">${copyButton('Copy the summon command')}<span class="ln">/summon ${named ? skill.id : html`<span class="c-cmt">contributor/skill</span>`}</span></div></li>
      </ol>
      <p class="fine">/summon reads its text as a search and brings the best match into the session. It does not install anything, and it does not promise one exact skill.</p>
    </aside>`;
  }

  function copyButton(label) {
    return html`<button class="copy copy-block" type="button" data-copy aria-label="${label || 'Copy'}">Copy</button>`;
  }

  function copyText(block) {
    const lines = block.querySelectorAll('.ln');
    const read = function (node) {
      const clone = node.cloneNode(true);
      Array.prototype.forEach.call(clone.querySelectorAll('.c, .c-cmt, .p, [data-copy]'), function (drop) { drop.remove(); });
      return clone.textContent.replace(/\s+$/, '');
    };
    if (!lines.length) return read(block).trim();
    return Array.prototype.map.call(lines, read).filter(function (line) { return line.trim(); }).join('\n');
  }

  if (hasDom) {
    document.addEventListener('click', function (event) {
      const button = event.target.closest && event.target.closest('button[data-copy]');
      if (!button) return;
      const block = button.closest('.code, pre');
      const text = button.getAttribute('data-copy') || (block ? copyText(block) : '');
      if (!text) return;
      const done = function (word) {
        button.textContent = word;
        window.setTimeout(function () { button.textContent = 'Copy'; }, 1600);
      };
      try {
        navigator.clipboard.writeText(text).then(function () { done('Copied'); }, function () { done('Copy failed'); });
      } catch (error) { done('Copy failed'); }
    });
  }

  // ── Contested mark (Yggdrasil IV) ───────────────────────────────────────
  // An admitted, unresolved challenge marks a skill as contested. The mark and its wording
  // come from challenge-surfaces.js and trust-lifecycle.js; standing itself does not move.
  // contested is GaiaChallenges.contestedIndex(projection); ids are the skills one drawn
  // element stands for. Returns '' when there is nothing to mark or the modules are absent.
  function contestMark(contested, ids, isOrigin, className, style) {
    const C = typeof window !== 'undefined' && window.GaiaChallenges;
    const T = typeof window !== 'undefined' && window.GaiaTrustLifecycle;
    if (!C || !T || !contested) return '';
    const entry = C.combineEntries(ids.map(function (id) { return contested[id]; }));
    if (!entry) return '';
    const label = C.contestLabel(entry, { isOrigin: isOrigin });
    const mark = T.components.challengeMark('open', { severity: entry.originContested ? 'material' : 'scoped', size: 'sm', decorative: true });
    return html`<a class="cs-rowmark ${className || ''}" style="${style || ''}" href="${C.pageHref(url(''), entry.subjectId)}" aria-label="${label}" title="${label}">${raw(mark)}<span class="cs-rowmark__word">Contested</span></a>`;
  }

  /** Browser only: read the challenge projection, resolve to the contested index (or null). */
  function loadContested() {
    if (!hasDom || !window.GaiaChallenges || typeof window.GaiaChallenges.load !== 'function') return Promise.resolve(null);
    return window.GaiaChallenges.load(url('api/v1/'), window.GAIA_VERSION).then(function (result) {
      const index = window.GaiaChallenges.contestedIndex(result.projection);
      return { result: result, contested: Object.keys(index).length ? index : null };
    }, function () { return null; });
  }

  // ── Registry, shaped once ──────────────────────────────────────────────
  // A named skill at one star or below is not yet named: its holder is withheld
  // on every public surface (mirror of src/gaia_cli/redaction.py).
  function isRedacted(level) {
    return levelNum(level) <= 1;
  }

  let registryPromise = null;
  let publicById = null;

  function registry() {
    if (registryPromise) return registryPromise;
    registryPromise = Promise.all([load('graph'), load('named')]).then(function (parts) {
      const graph = parts[0];
      const named = parts[1];
      const generics = {};
      (graph.skills || []).forEach(function (skill) { generics[skill.id] = skill; });

      const skills = [];
      const grades = { S: 0, A: 0, B: 0, C: 0, '-': 0 };
      let evidenceRows = 0;
      // A skill listed as awaiting classification is withheld, even when a bucket also lists
      // it at two stars or more: the withholding wins. Every view reads this one registry, so
      // none of them can name it.
      const awaiting = {};
      (named.awaitingClassification || []).forEach(function (entry) {
        if (entry && typeof entry.id === 'string') awaiting[entry.id] = true;
      });
      Object.keys(named.buckets || {}).forEach(function (bucket) {
        (named.buckets[bucket] || []).forEach(function (entry) {
          // A record without an id cannot be addressed, linked or sorted: it is skipped.
          if (!entry || typeof entry.id !== 'string' || !entry.id) return;
          const withheld = awaiting[entry.id] === true;
          // A withheld record reads as unnamed to every check, whether it tests the level or the flag.
          const level = withheld ? Math.min(levelNum(entry.level), 1) : levelNum(entry.level);
          const generic = entry.genericSkillRef || bucket;
          const parts = String(entry.id || '').split('/');
          (entry.evidence || []).forEach(function (row) {
            evidenceRows += 1;
            const grade = row.grade && grades[row.grade] !== undefined ? row.grade : '-';
            grades[grade] += 1;
          });
          skills.push({
            id: entry.id,
            slug: parts[1] || entry.id,
            c: entry.contributor || parts[0] || '',
            title: entry.title || entry.name || '',
            description: entry.description || '',
            lv: level,
            br: entry.branch === 'unique' ? 'unique' : (entry.branch === 'suite' ? 'suite' : 'standard'),
            tm: typeof entry.trustMagnitude === 'number' ? entry.trustMagnitude : null,
            // Only the four metals are grades; anything else (including the word 'ungraded') is none.
            gr: grades[entry.overallTrustGrade] !== undefined && entry.overallTrustGrade !== '-' ? entry.overallTrustGrade : '-',
            o: entry.origin === true,
            g: generic,
            gName: generics[generic] ? generics[generic].name : generic,
            type: entry.type || (generics[generic] && generics[generic].type) || '',
            redacted: withheld || isRedacted(level),
            updated: entry.updatedAt || '',
            entry: entry,
          });
        });
      });

      const byId = {};
      skills.forEach(function (skill) { byId[skill.id] = skill; });
      // Ids a rename left behind (named index `aliases`, derived from rename events). Only an
      // alias whose target is a current record is kept, so a link never resolves to nothing.
      const aliases = {};
      const published = named.aliases && typeof named.aliases === 'object' ? named.aliases : {};
      Object.keys(published).forEach(function (old) {
        const target = published[old];
        if (typeof target === 'string' && Object.prototype.hasOwnProperty.call(byId, target) && !byId[old]) aliases[old] = target;
      });
      // The current id for an id that may be old (a published link, a frozen review record).
      function resolveId(id) {
        return Object.prototype.hasOwnProperty.call(aliases, id) ? aliases[id] : id;
      }
      // Ids renamed away and later taken by another record (named index `reusedIds`): a record
      // filed under one may concern either skill, so it is attached to neither.
      const reused = {};
      (Array.isArray(named.reusedIds) ? named.reusedIds : []).forEach(function (id) { if (typeof id === 'string') reused[id] = true; });
      // The current id a review or challenge subject joins, or null when the id is reused.
      function reviewSubject(id) {
        return Object.prototype.hasOwnProperty.call(reused, id) ? null : resolveId(id);
      }
      const levels = {};
      skills.forEach(function (skill) { levels[skill.lv] = (levels[skill.lv] || 0) + 1; });
      const contributors = {};
      skills.forEach(function (skill) { if (!skill.redacted && skill.c) contributors[skill.c] = true; });

      const ranked = skills.slice().sort(function (a, b) {
        return (b.lv - a.lv) || ((b.tm || 0) - (a.tm || 0)) || a.id.localeCompare(b.id);
      });

      // Kept for parts that draw synchronously and must check a skill against the record itself.
      publicById = byId;
      return {
        graph: graph,
        named: named,
        generics: generics,
        skills: skills,
        byId: byId,
        aliases: aliases,
        resolveId: resolveId,
        reviewSubject: reviewSubject,
        ranked: ranked,
        plates: ranked.filter(function (skill) { return skill.lv >= 4; }),
        counts: {
          // The day the registry last changed: the newest updatedAt among named skills. Not the
          // file's generatedAt, which moves on every build and would restamp every built page.
          snapshot: skills.reduce(function (latest, skill) { return skill.updated > latest ? skill.updated : latest; }, '').slice(0, 10),
          // When the data files were last generated. Shown only by a live page (see snapshot above).
          generated: String(graph.generatedAt || named.generatedAt || '').slice(0, 10),
          generics: (graph.skills || []).length,
          named: skills.length,
          contributors: Object.keys(contributors).length,
          levels: levels,
          evidence: evidenceRows,
          grades: grades,
        },
      };
    });
    registryPromise.catch(function () { registryPromise = null; });
    return registryPromise;
  }

  window.GaiaAtlas = Object.freeze({
    html: html,
    raw: raw,
    esc: esc,
    edgeEnds: edgeEnds,
    edgeEvidence: edgeEvidence,
    copyButton: copyButton,
    heaven: heaven,
    morph: morph,
    define: define,
    part: part,
    renderStatic: renderStatic,
    hydrate: hydrate,
    url: url,
    href: href,
    load: load,
    registry: registry,
    world: currentWorld,
    onWorld: onWorld,
    setWorld: setWorld,
    levelNum: levelNum,
    rankWord: rankWord,
    rankName: rankName,
    meterPct: meterPct,
    fmtDate: fmtDate,
    medallion: medallion,
    avatar: avatar,
    wreath: wreath,
    isRedacted: isRedacted,
    arg: arg,
    contestMark: contestMark,
    loadContested: loadContested,
  });

  // Page scripts load after this file and register their views; hydrate once they have.
  if (hasDom) {
    // Deferred scripts run while readyState is 'interactive', before DOMContentLoaded.
    if (document.readyState === 'complete') start();
    else document.addEventListener('DOMContentLoaded', start, { once: true });
  }
}());
