/**
 * site-nav.js — Shared Gaia shell, navigation, quick search, and Tree Lens.
 * Renders into <nav id="site-nav"> on every shell-integrated page.
 *
 * Consumer contract (window.GaiaTreeLens):
 *   - Attributes on <html> (document.documentElement):
 *       data-world="ygg" | "arbor"
 *       data-lens="yggdrasil" | "arbor"
 *   - Shareable URL query parameter:
 *       ?lens=arbor | ?lens=yggdrasil
 *       (Also accepts validated ?world=arbor|yggdrasil and ?tree=arbor|yggdrasil;
 *        ?tree=1 is reserved for #treeDialog and is always preserved untouched.)
 *   - Persistence: localStorage['gaia:tree-lens'] ('yggdrasil' | 'arbor')
 *   - CustomEvent on window & document: 'gaia:world-change'
 *       detail: { world, lens, previousWorld, previousLens, source, reducedMotion }
 *   - Public API:
 *       GaiaTreeLens.WORLDS        -> { YGGDRASIL: 'ygg', ARBOR: 'arbor' }
 *       GaiaTreeLens.LENSES        -> { YGGDRASIL: 'yggdrasil', ARBOR: 'arbor' }
 *       GaiaTreeLens.EVENT         -> 'gaia:world-change'
 *       GaiaTreeLens.getWorld()    -> 'ygg' | 'arbor'
 *       GaiaTreeLens.getLens()     -> 'yggdrasil' | 'arbor'
 *       GaiaTreeLens.setWorld(val, opts) -> boolean
 *       GaiaTreeLens.getShareUrl(val)    -> string
 *       GaiaTreeLens.isReducedMotion()   -> boolean
 *       GaiaTreeLens.onChange(fn)        -> unsubscribe()
 */
(function () {
  'use strict';

  // The weekly archive is generator-owned, so load its editorial enhancement
  // from the shared shell rather than editing the generated archive template.
  if (/\/(?:meta\.html|reports\/?(?:index\.html)?|trending\/?(?:index\.html)?)$/.test(location.pathname)) {
    var shellScript = document.currentScript;
    var editorialScript = document.createElement('script');
    editorialScript.src = new URL('editorial-reports.js' + (new URL(shellScript.src).search), shellScript.src).href;
    editorialScript.defer = true;
    document.head.appendChild(editorialScript);
  }

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var STORAGE_KEY = 'gaia:tree-lens';
  var EVENT_NAME = 'gaia:world-change';

  var WORLDS = Object.freeze({ YGGDRASIL: 'ygg', ARBOR: 'arbor' });
  var LENSES = Object.freeze({ YGGDRASIL: 'yggdrasil', ARBOR: 'arbor' });

  function normalizeLens(value) {
    if (typeof value !== 'string') return null;
    var v = value.trim().toLowerCase();
    if (v === 'arbor') return LENSES.ARBOR;
    if (v === 'ygg' || v === 'yggdrasil') return LENSES.YGGDRASIL;
    return null;
  }

  function lensToWorld(lens) {
    return lens === LENSES.ARBOR ? WORLDS.ARBOR : WORLDS.YGGDRASIL;
  }

  function isReducedMotion() {
    return Boolean(
      window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function readStorage() {
    try {
      return normalizeLens(window.localStorage.getItem(STORAGE_KEY));
    } catch (_) {
      return null;
    }
  }

  function writeStorage(lens) {
    try {
      window.localStorage.setItem(STORAGE_KEY, lens);
    } catch (_) {
      /* ignore storage restrictions */
    }
  }

  function readUrlLens(search) {
    try {
      var params = new URLSearchParams(search || window.location.search);
      var fromLens = normalizeLens(params.get('lens'));
      if (fromLens) return fromLens;
      var fromWorld = normalizeLens(params.get('world'));
      if (fromWorld) return fromWorld;
      var fromTree = normalizeLens(params.get('tree'));
      if (fromTree) return fromTree;
    } catch (_) {
      /* ignore malformed search */
    }
    return null;
  }

  function resolveInitialLens() {
    var fromUrl = readUrlLens(window.location.search);
    if (fromUrl) {
      writeStorage(fromUrl);
      return fromUrl;
    }
    var fromStore = readStorage();
    if (fromStore) return fromStore;
    return LENSES.YGGDRASIL;
  }

  function buildShareUrl(targetLens, baseHref) {
    var lens = normalizeLens(targetLens) || currentLens;
    var url = new URL(baseHref || window.location.href);
    url.searchParams.set('lens', lens);
    url.searchParams.delete('world');
    if (normalizeLens(url.searchParams.get('tree')) !== null) {
      url.searchParams.delete('tree');
    }
    return url.toString();
  }

  function applyRootAttributes(lens) {
    var world = lensToWorld(lens);
    var rootEl = document.documentElement;
    rootEl.dataset.world = world;
    rootEl.dataset.lens = lens;
    return world;
  }

  var initialLens = resolveInitialLens();
  var currentLens = initialLens;
  var currentWorld = applyRootAttributes(currentLens);

  var el = document.getElementById('site-nav');

  // ── Path / depth detection ─────────────────────────────────────────────
  var MOUNTS = window.GAIA_MOUNTS || [
    'named', 'en', 'badges', 'u', 'samples', 'graph',
    'evidence', 'share', 'trust', 'api', 'codex', 'trending', 'heroes',
    'reports', 'benchmarks', 'observatory', 'changelog',
  ];
  var segs = window.location.pathname.replace(/\/+$/, '').split('/').filter(Boolean);
  var lastSeg = segs[segs.length - 1] || '';
  var dir = /\.html?$/i.test(lastSeg) ? segs.slice(0, -1) : segs;

  var depth = 0;
  for (var i = 0; i < dir.length; i++) {
    if (MOUNTS.indexOf(dir[i]) !== -1) {
      depth = dir.length - i;
      break;
    }
  }
  var root = depth === 0 ? '' : '../'.repeat(depth);

  var currentPath = window.location.pathname;
  function normalizePath(href) {
    try {
      return new URL(href, window.location.href).pathname.replace(/\/$/, '') || '/';
    } catch (_) {
      return href;
    }
  }
  var normalizedCurrent = currentPath.replace(/\/$/, '') || '/';

  function isActivePath(href, matchPrefix) {
    var target = normalizePath(href);
    if (matchPrefix) {
      return normalizedCurrent === target || normalizedCurrent.indexOf(target + '/') === 0;
    }
    return normalizedCurrent === target;
  }

  function isExploreActive() {
    if (root !== '') return false;
    try {
      var p = new URLSearchParams(window.location.search);
      return p.get('field') === '1' || p.get('hud') === '1';
    } catch (_) {
      return false;
    }
  }

  // ── DOM & SVG helpers (zero innerHTML interpolation) ───────────────────
  function createEl(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        var val = attrs[k];
        if (val === undefined || val === null || val === false) return;
        if (k === 'className') node.className = val;
        else if (k === 'textContent') node.textContent = val;
        else if (k === 'hidden') node.hidden = Boolean(val);
        else node.setAttribute(k, val === true ? '' : String(val));
      });
    }
    if (children) {
      for (var j = 0; j < children.length; j++) {
        var child = children[j];
        if (child === null || child === undefined || child === false) continue;
        node.appendChild(typeof child === 'string' ? document.createTextNode(child) : child);
      }
    }
    return node;
  }

  function createSvg(attrs, shapes) {
    var svg = document.createElementNS(SVG_NS, 'svg');
    Object.keys(attrs).forEach(function (k) {
      if (attrs[k] !== undefined && attrs[k] !== null) {
        svg.setAttribute(k, String(attrs[k]));
      }
    });
    for (var j = 0; j < shapes.length; j++) {
      var spec = shapes[j];
      var child = document.createElementNS(SVG_NS, spec.tag);
      Object.keys(spec.attrs).forEach(function (ak) {
        child.setAttribute(ak, String(spec.attrs[ak]));
      });
      if (spec.text !== undefined) child.textContent = spec.text;
      svg.appendChild(child);
    }
    return svg;
  }

  function createDiamondSeal() {
    return createSvg(
      { class: 'ico nav-seal', viewBox: '0 0 64 64', 'aria-hidden': 'true', focusable: 'false' },
      [
        {
          tag: 'path',
          attrs: {
            d: 'M 32 4 L 60 32 L 32 60 L 4 32 Z',
            fill: 'none',
            stroke: 'currentColor',
            'stroke-width': '2.5',
            'stroke-linejoin': 'miter',
          },
        },
        {
          tag: 'text',
          attrs: {
            x: '32',
            y: '34',
            'font-family': 'EB Garamond, Georgia, serif',
            'font-weight': '600',
            'font-size': '28',
            fill: 'currentColor',
            'text-anchor': 'middle',
            'dominant-baseline': 'central',
          },
          text: 'G',
        },
      ]
    );
  }

  function createYggGlyph() {
    return createSvg(
      { class: 'ln-ygg', viewBox: '0 0 24 24', 'aria-hidden': 'true', focusable: 'false' },
      [
        {
          tag: 'path',
          attrs: {
            d: 'M12 21v-8.5M12 12.5C12 8.6 8.7 6.4 4.6 5.6M12 12.5c0-4.1 3.1-6.6 7.4-7.6M12 16.3c-2.1-1.5-4.6-1.9-6.8-1.4M12 9.2c.2-2 1.1-4 2.6-5.6',
            fill: 'none',
            stroke: 'currentColor',
            'stroke-width': '1.6',
            'stroke-linecap': 'round',
          },
        },
      ]
    );
  }

  function createArborGlyph() {
    return createSvg(
      { class: 'ln-arbor', viewBox: '0 0 24 24', 'aria-hidden': 'true', focusable: 'false' },
      [
        {
          tag: 'path',
          attrs: {
            d: 'M12 21V3.5M12 15.5L6.5 10V6.5M12 11l4.6-4.6h2.4M12 18.5l3.6-3.6v-2.4',
            fill: 'none',
            stroke: 'currentColor',
            'stroke-width': '1.6',
            'stroke-linejoin': 'miter',
            'stroke-linecap': 'square',
          },
        },
      ]
    );
  }

  function createSearchIcon() {
    return createSvg(
      { viewBox: '0 0 24 24', 'aria-hidden': 'true', focusable: 'false' },
      [
        {
          tag: 'circle',
          attrs: { cx: '11', cy: '11', r: '6.5', fill: 'none', stroke: 'currentColor', 'stroke-width': '1.6' },
        },
        {
          tag: 'path',
          attrs: { d: 'M16 16l4.5 4.5', stroke: 'currentColor', 'stroke-width': '1.6', 'stroke-linecap': 'round' },
        },
      ]
    );
  }

  function createStarIcon() {
    return createSvg(
      { viewBox: '0 0 24 24', 'aria-hidden': 'true', focusable: 'false' },
      [
        {
          tag: 'path',
          attrs: {
            d: 'M12 3.2l2.6 5.3 5.9.9-4.25 4.15 1 5.85L12 16.65 6.75 19.4l1-5.85L3.5 9.4l5.9-.9z',
            fill: 'none',
            stroke: 'currentColor',
            'stroke-width': '1.5',
            'stroke-linejoin': 'round',
          },
        },
      ]
    );
  }

  function createChevronIcon() {
    return createSvg(
      { class: 'nav-more-chevron', viewBox: '0 0 16 16', 'aria-hidden': 'true', focusable: 'false' },
      [
        {
          tag: 'path',
          attrs: {
            d: 'M4 6l4 4 4-4',
            fill: 'none',
            stroke: 'currentColor',
            'stroke-width': '1.6',
            'stroke-linecap': 'round',
            'stroke-linejoin': 'round',
          },
        },
      ]
    );
  }

  // ── Route inventories (verified existing routes only; no dead routes) ───
  var PRIMARY_LINKS = [
    {
      kind: 'explore',
      id: 'navGraphBtn',
      label: 'Explore',
      href: root + 'index.html?field=1',
      active: isExploreActive(),
    },
    {
      kind: 'link',
      label: 'Skills',
      href: root + 'named/',
      active: isActivePath(root + 'named/') || isActivePath(root + 'named/report.html'),
    },
    {
      kind: 'link',
      label: 'Leaderboard',
      href: root + 'trust/leaderboard/',
      active: isActivePath(root + 'trust/leaderboard/'),
    },
    {
      kind: 'link',
      label: 'Evidence',
      href: root + 'evidence/',
      // Evidence, the Trust Ledger, the methodology summary and Challenges are one section.
      active: isActivePath(root + 'evidence/') || isActivePath(root + 'trust/') || isActivePath(root + 'trust/ledger/') || isActivePath(root + 'trust/challenges/'),
    },
    {
      kind: 'link',
      label: 'Docs',
      href: root + 'en/',
      active: isActivePath(root + 'en/', true),
    },
  ];

  var MORE_GROUPS = [
    {
      title: 'Registry',
      items: [
        {
          kind: 'tree-btn',
          id: 'treeNavBtn',
          label: 'Skill Tree (outline)',
          desc: 'Canonical text hierarchy & dependencies',
          href: root + 'index.html?tree=1',
        },
        {
          kind: 'link',
          label: 'Contributors',
          desc: 'Profiles, journeys, Origin',
          href: root + 'u/',
        },
        {
          kind: 'link',
          label: 'Hall of Heroes',
          desc: 'Every 4★ and 5★ plate, with its person',
          href: root + 'heroes/',
        },
        {
          kind: 'link',
          label: 'Starless index',
          desc: 'Generic capabilities, no stars',
          href: root + 'starless.html',
        },
      ],
    },
    {
      title: 'Proof',
      items: [
        {
          kind: 'link',
          label: 'Evidence Library',
          desc: 'Every source, graded',
          href: root + 'evidence/',
        },
        {
          kind: 'link',
          label: 'Trust Ledger',
          desc: 'Graded trust records, beside the evidence they sum',
          href: root + 'trust/ledger/',
          worldOnly: 'ygg',
        },
        {
          kind: 'link',
          label: 'Trust Methodology',
          desc: 'The Codex and Trust Magnitude rules',
          href: root + 'codex.html',
        },
        {
          kind: 'link',
          label: 'Challenges',
          desc: 'Assay records and held reviews',
          href: root + 'trust/challenges/',
        },
        {
          kind: 'link',
          label: 'Benchmarks',
          desc: 'Receipts and benchmark evaluations',
          href: root + 'benchmarks/',
        },
      ],
    },
    {
      title: 'Signals',
      items: [
        {
          kind: 'link',
          label: 'Leaderboard',
          desc: 'Every graded skill by Trust Magnitude',
          href: root + 'trust/leaderboard/',
        },
        {
          kind: 'link',
          id: 'metaNavBtn',
          cls: 'nav-meta',
          label: 'Meta reports',
          desc: 'The ledger, explained',
          href: root + 'meta.html',
        },
        {
          kind: 'link',
          label: 'Changelog',
          desc: 'Recorded registry changes',
          href: root + 'changelog/',
        },
        {
          kind: 'link',
          label: 'Weekly reports',
          desc: 'Weekly registry digests',
          href: root + 'reports/',
        },
        {
          kind: 'link',
          label: 'Trending',
          desc: 'Rolling seven-day movement',
          href: root + 'trending/',
        },
        {
          kind: 'link',
          label: 'GitHub badges',
          desc: 'Claim a README badge',
          href: root + 'badges/',
        },
      ],
    },
    {
      title: 'Gaia',
      items: [
        {
          kind: 'link',
          label: 'The Observatory',
          desc: 'One house, three rooms',
          href: root + 'observatory/',
        },
        {
          kind: 'link',
          label: 'API reference',
          desc: 'Static JSON endpoints',
          href: root + 'api/',
        },
        {
          kind: 'link',
          label: 'About',
          desc: 'The founder and the record',
          href: root + 'about.html',
        },
        {
          kind: 'link',
          label: 'Privacy',
          desc: 'Telemetry and site policy',
          href: root + 'privacy.html',
        },
      ],
    },
  ];

  var MOBILE_ITEMS = [
    { label: 'Home', href: root + 'index.html' },
    { label: 'Explore the tree', href: root + 'index.html?field=1', active: isExploreActive() },
    { label: 'Skills', href: root + 'named/' },
    { label: 'Leaderboard', href: root + 'trust/leaderboard/' },
    { label: 'Evidence and trust', href: root + 'evidence/' },
    { label: 'Trust Ledger', href: root + 'trust/ledger/', worldOnly: 'ygg' },
    { label: 'Challenges', href: root + 'trust/challenges/' },
    { label: 'Benchmarks', href: root + 'benchmarks/' },
    { label: 'Hall of Heroes', href: root + 'heroes/' },
    { label: 'Contributors', href: root + 'u/' },
    { label: 'Starless index', href: root + 'starless.html' },
    { label: 'Docs', href: root + 'en/', matchPrefix: true },
    { label: 'Meta reports', href: root + 'meta.html' },
    { label: 'Changelog', href: root + 'changelog/' },
    { label: 'Weekly reports', href: root + 'reports/' },
    { label: 'Trending', href: root + 'trending/' },
    { label: 'GitHub badges', href: root + 'badges/' },
    { label: 'Trust Methodology', href: root + 'codex.html' },
    { label: 'Skill Tree (outline)', href: root + 'index.html?tree=1' },
    { label: 'API reference', href: root + 'api/' },
    { label: 'About', href: root + 'about.html' },
    { label: 'The Observatory', href: root + 'observatory/' },
    { label: 'Star on GitHub ↗', href: 'https://github.com/gaia-research/gaia-skill-tree', external: true },
  ];

  // ── docs/en breadcrumb ─────────────────────────────────────────────────
  var DOCS_PAGE_LABELS = {
    'index.html': null,
    'getting-started.html': 'Getting Started',
    'cli-reference.html': 'CLI Reference',
    'contributing.html': 'Contributing',
    'evidence-classes.html': 'Evidence Classes',
    'faq.html': 'FAQ',
    'fusion.html': 'Fusion',
    'mcp-server.html': 'MCP Server',
    'named-skills.html': 'Named Skills',
    'share-bundles.html': 'Share Bundles',
    'skill-hierarchy.html': 'Skill Hierarchy',
    'timeline-audit.html': 'Timeline Audit',
    'manual-curation-pipeline.html': 'Manual Curation Pipeline',
  };

  function buildBreadcrumb() {
    if (dir.indexOf('en') === -1) return null;
    var isHtml = /\.html?$/i.test(lastSeg);
    var filename = isHtml ? lastSeg : 'index.html';
    var label = DOCS_PAGE_LABELS[filename];
    var docsRoot = root + 'en/';

    var bc = createEl('div', {
      className: 'nav-breadcrumb',
      role: 'navigation',
      'aria-label': 'Breadcrumb',
    });
    bc.appendChild(createEl('span', { className: 'nav-breadcrumb-sep', 'aria-hidden': 'true', textContent: '/' }));
    bc.appendChild(createEl('a', {
      href: docsRoot,
      className: 'nav-breadcrumb-link',
      'aria-current': filename === 'index.html' ? 'page' : undefined,
      textContent: 'Docs',
    }));
    if (label) {
      bc.appendChild(createEl('span', { className: 'nav-breadcrumb-sep', 'aria-hidden': 'true', textContent: '/' }));
      bc.appendChild(createEl('span', {
        className: 'nav-breadcrumb-current',
        'aria-current': 'page',
        textContent: label,
      }));
    }
    return bc;
  }

  // ── Tree Lens state & event bus ────────────────────────────────────────
  var yggBtn = null;
  var arborBtn = null;
  var liveRegion = null;
  var sweepTimer = 0;
  var sweepNode = null;

  function syncWorldDom(lens) {
    var world = lensToWorld(lens);
    if (yggBtn) yggBtn.setAttribute('aria-pressed', world === WORLDS.YGGDRASIL ? 'true' : 'false');
    if (arborBtn) arborBtn.setAttribute('aria-pressed', world === WORLDS.ARBOR ? 'true' : 'false');

    var worldScoped = document.querySelectorAll('[data-world-only]');
    for (var j = 0; j < worldScoped.length; j++) {
      var node = worldScoped[j];
      var required = node.getAttribute('data-world-only');
      var hidden = required !== world;
      node.hidden = hidden;
      if (hidden) node.setAttribute('aria-hidden', 'true');
      else node.removeAttribute('aria-hidden');
    }

    if (isSearchOpen()) {
      renderSearchResults(searchInput ? searchInput.value : '');
    }
  }

  function triggerSweep(world) {
    if (isReducedMotion()) return;
    if (sweepTimer) {
      clearTimeout(sweepTimer);
      sweepTimer = 0;
    }
    if (sweepNode && sweepNode.parentNode) {
      sweepNode.parentNode.removeChild(sweepNode);
    }
    sweepNode = createEl('div', {
      className: 'gaia-lens-sweep',
      'data-to': world,
      'aria-hidden': 'true',
    }, [createEl('div', { className: 'gaia-lens-sweep-band' })]);
    document.body.appendChild(sweepNode);
    sweepTimer = setTimeout(function () {
      if (sweepNode && sweepNode.parentNode) sweepNode.parentNode.removeChild(sweepNode);
      sweepNode = null;
      sweepTimer = 0;
    }, 1100);
  }

  function setWorld(target, opts) {
    var o = opts || {};
    var nextLens = normalizeLens(target);
    if (!nextLens) return false;
    var nextWorld = lensToWorld(nextLens);
    if (nextLens === currentLens && !o.force) return false;

    var prevWorld = currentWorld;
    var prevLens = currentLens;
    currentLens = nextLens;
    currentWorld = applyRootAttributes(nextLens);
    writeStorage(nextLens);
    syncWorldDom(nextLens);

    if (o.history !== false) {
      var nextUrl = buildShareUrl(nextLens);
      if (nextUrl !== window.location.href) {
        try {
          var state = { gaiaWorld: nextWorld, gaiaLens: nextLens };
          if (o.history === 'replace') history.replaceState(state, '', nextUrl);
          else history.pushState(state, '', nextUrl);
        } catch (_) {
          /* ignore history errors */
        }
      }
    }

    if (liveRegion) {
      liveRegion.textContent = nextWorld === WORLDS.ARBOR
        ? 'Arbor lens active. Behavioral projection. Selected skill preserved.'
        : 'Yggdrasil lens active. Standing and evidence. Selected skill preserved.';
    }

    if (o.animate !== false) {
      triggerSweep(nextWorld);
    }

    var detail = {
      world: currentWorld,
      lens: currentLens,
      previousWorld: prevWorld,
      previousLens: prevLens,
      source: o.source || 'api',
      reducedMotion: isReducedMotion(),
    };
    try {
      var ev = new CustomEvent(EVENT_NAME, { detail: detail });
      window.dispatchEvent(ev);
      document.dispatchEvent(new CustomEvent(EVENT_NAME, { detail: detail }));
    } catch (_) {
      /* ignore CustomEvent error */
    }
    return true;
  }

  window.addEventListener('popstate', function (e) {
    var fromUrl = readUrlLens(window.location.search);
    var fromState = e.state ? normalizeLens(e.state.gaiaLens || e.state.gaiaWorld) : null;
    var resolved = fromUrl || fromState || initialLens;
    if (resolved !== currentLens) {
      setWorld(resolved, { history: false, source: 'popstate' });
    }
  });

  window.GaiaTreeLens = Object.freeze({
    WORLDS: WORLDS,
    LENSES: LENSES,
    EVENT: EVENT_NAME,
    getWorld: function () { return currentWorld; },
    getLens: function () { return currentLens; },
    setWorld: function (val, opts) {
      var o = opts ? Object.assign({}, opts) : {};
      if (!o.source) o.source = 'api';
      return setWorld(val, o);
    },
    getShareUrl: function (val) { return buildShareUrl(val); },
    isReducedMotion: isReducedMotion,
    onChange: function (fn) {
      if (typeof fn !== 'function') return function () {};
      var listener = function (ev) { fn(ev.detail); };
      window.addEventListener(EVENT_NAME, listener);
      return function () { window.removeEventListener(EVENT_NAME, listener); };
    },
  });

  if (!el) return;

  // ── Render Header Shell ────────────────────────────────────────────────
  el.textContent = '';

  var navInner = createEl('div', { className: 'nav-in' });

  // Left: Brand + optional /en/* breadcrumb
  var navLeft = createEl('div', { className: 'nav-left' });
  var brandLink = createEl('a', {
    href: root + 'index.html',
    className: 'nav-logo',
    'aria-label': 'Gaia Skill Tree home',
  }, [
    createDiamondSeal(),
    createEl('span', { className: 'nav-wordmark', textContent: 'Gaia Skill Tree' }),
  ]);
  navLeft.appendChild(brandLink);
  var breadcrumb = buildBreadcrumb();
  if (breadcrumb) navLeft.appendChild(breadcrumb);
  navInner.appendChild(navLeft);

  // Primary navigation list
  var navList = createEl('ul', { className: 'nav-primary' });
  PRIMARY_LINKS.forEach(function (item) {
    var li = createEl('li');
    if (item.kind === 'explore') {
      var exploreBtn = createEl('button', {
        type: 'button',
        id: item.id,
        className: 'nav-link nav-graph-trigger',
        'data-graph-trigger': '',
        'aria-current': item.active ? 'page' : undefined,
        textContent: item.label,
      });
      li.appendChild(exploreBtn);
    } else {
      li.appendChild(createEl('a', {
        href: item.href,
        className: 'nav-link',
        'aria-current': item.active ? 'page' : undefined,
        textContent: item.label,
      }));
    }
    navList.appendChild(li);
  });

  var moreBtn = createEl('button', {
    type: 'button',
    className: 'nav-link nav-more-toggle',
    'aria-expanded': 'false',
    'aria-controls': 'navMorePanel',
  }, [
    'More',
    createChevronIcon(),
  ]);
  navList.appendChild(createEl('li', { className: 'nav-more-dropdown' }, [moreBtn]));
  navInner.appendChild(navList);

  // Tools cluster: Search + GitHub Star + Tree Lens + Mobile Menu Toggle
  var tools = createEl('div', { className: 'nav-tools' });

  var searchTrigger = createEl('button', {
    type: 'button',
    id: 'navSearchTrigger',
    className: 'nav-search-trigger',
    'aria-label': 'Search skills and contributors',
    'aria-haspopup': 'dialog',
    'aria-controls': 'navSearchDialog',
    'aria-expanded': 'false',
    'aria-keyshortcuts': 'Meta+K Control+K Slash',
  }, [
    createSearchIcon(),
    createEl('span', { className: 'nav-search-label', textContent: 'Search skills' }),
    createEl('span', { className: 'nav-search-kbd', textContent: '⌘K' }),
  ]);
  tools.appendChild(searchTrigger);

  var ghBtn = createEl('a', {
    href: 'https://github.com/gaia-research/gaia-skill-tree',
    target: '_blank',
    rel: 'noopener',
    className: 'nav-icon-btn nav-gh',
    'aria-label': 'Star Gaia Skill Tree on GitHub (opens in a new tab)',
    title: 'Star on GitHub',
  }, [createStarIcon()]);
  tools.appendChild(ghBtn);

  // Tree Lens switch (always visible on 1440px and 390px)
  yggBtn = createEl('button', {
    type: 'button',
    className: 'nav-lens-btn',
    'data-lens-btn': 'ygg',
    'aria-pressed': currentWorld === WORLDS.YGGDRASIL ? 'true' : 'false',
    title: 'Yggdrasil IV: standing, prestige, evidence',
  }, [
    createYggGlyph(),
    createEl('span', { className: 'nav-lens-text' }, [
      createEl('span', { className: 'nav-lens-name', textContent: 'Yggdrasil' }),
      createEl('span', { className: 'nav-lens-sub', textContent: 'Standing' }),
    ]),
  ]);

  arborBtn = createEl('button', {
    type: 'button',
    className: 'nav-lens-btn',
    'data-lens-btn': 'arbor',
    'aria-pressed': currentWorld === WORLDS.ARBOR ? 'true' : 'false',
    title: 'Arbor I: behavior and interaction',
  }, [
    createArborGlyph(),
    createEl('span', { className: 'nav-lens-text' }, [
      createEl('span', { className: 'nav-lens-name', textContent: 'Arbor' }),
      createEl('span', { className: 'nav-lens-sub', textContent: 'Behavior' }),
    ]),
  ]);

  var lensGroup = createEl('div', {
    className: 'nav-lens',
    role: 'group',
    'aria-label': 'Tree lens',
  }, [yggBtn, arborBtn]);
  tools.appendChild(lensGroup);

  var menuToggle = createEl('button', {
    type: 'button',
    className: 'nav-menu-toggle',
    'aria-label': 'Open navigation menu',
    'aria-expanded': 'false',
    'aria-controls': 'navMobileSheet',
  }, [
    createEl('span'),
    createEl('span'),
    createEl('span'),
  ]);
  tools.appendChild(menuToggle);

  navInner.appendChild(tools);
  el.appendChild(navInner);

  // ── Grouped More Panel ─────────────────────────────────────────────────
  var morePanel = createEl('div', {
    id: 'navMorePanel',
    className: 'nav-more-panel',
    role: 'region',
    'aria-label': 'More destinations',
    hidden: true,
  });
  var moreGrid = createEl('div', { className: 'nav-more-grid' });

  MORE_GROUPS.forEach(function (group) {
    var col = createEl('div', { className: 'nav-more-group' }, [
      createEl('h4', { textContent: group.title }),
    ]);
    var ul = createEl('ul');
    group.items.forEach(function (item) {
      var li = createEl('li', {
        'data-world-only': item.worldOnly || undefined,
      });
      var node;
      if (item.kind === 'tree-btn') {
        node = createEl('button', {
          type: 'button',
          id: item.id,
          className: 'nav-more-item nav-tree',
        }, [
          createEl('strong', { textContent: item.label }),
          createEl('span', { textContent: item.desc }),
        ]);
      } else {
        node = createEl('a', {
          href: item.href,
          id: item.id || undefined,
          className: 'nav-more-item' + (item.cls ? ' ' + item.cls : ''),
          target: item.external ? '_blank' : undefined,
          rel: item.external ? 'noopener' : undefined,
          'aria-current': !item.external && isActivePath(item.href) ? 'page' : undefined,
        }, [
          createEl('strong', { textContent: item.label }),
          createEl('span', { textContent: item.desc }),
        ]);
      }
      li.appendChild(node);
      ul.appendChild(li);
    });
    col.appendChild(ul);
    moreGrid.appendChild(col);
  });

  morePanel.appendChild(moreGrid);
  el.appendChild(morePanel);

  // ── Mobile Sheet ───────────────────────────────────────────────────────
  var closeMobileBtn = createEl('button', {
    type: 'button',
    className: 'nav-mobile-close',
    'aria-label': 'Close navigation menu',
    textContent: '×',
  });
  var mobileDrawer = createEl('div', {
    id: 'navMobileSheet',
    className: 'nav-mobile-drawer',
    role: 'dialog',
    'aria-modal': 'true',
    'aria-label': 'Site menu',
    'aria-hidden': 'true',
  }, [
    createEl('div', { className: 'nav-mobile-sheet-head' }, [
      createEl('span', { className: 'nav-mobile-sheet-title', textContent: 'Destinations' }),
      closeMobileBtn,
    ]),
  ]);

  var mobileList = createEl('ul', { className: 'nav-mobile-list' });
  MOBILE_ITEMS.forEach(function (item) {
    var active = item.active !== undefined
      ? item.active
      : (!item.external && isActivePath(item.href, item.matchPrefix));
    var li = createEl('li', {
      'data-world-only': item.worldOnly || undefined,
    }, [
      createEl('a', {
        href: item.href,
        target: item.external ? '_blank' : undefined,
        rel: item.external ? 'noopener' : undefined,
        'aria-current': active ? 'page' : undefined,
        textContent: item.label,
      }),
    ]);
    mobileList.appendChild(li);
  });
  mobileDrawer.appendChild(mobileList);
  mobileDrawer.appendChild(createEl('p', {
    className: 'nav-mobile-note',
    textContent: 'The Tree lens stays in the header at every width.',
  }));
  el.appendChild(mobileDrawer);

  // Live announcement region for lens changes
  liveRegion = createEl('div', {
    className: 'gaia-sr-only',
    'aria-live': 'polite',
    'aria-atomic': 'true',
  });
  el.appendChild(liveRegion);

  // Sync initial world-scoped visibility (e.g. omit Trust Ledger under Arbor)
  syncWorldDom(currentLens);

  // ── Lens button wiring (preserves focus on clicked button) ─────────────
  yggBtn.addEventListener('click', function () {
    setWorld(LENSES.YGGDRASIL, { source: 'user' });
  });
  arborBtn.addEventListener('click', function () {
    setWorld(LENSES.ARBOR, { source: 'user' });
  });

  // ── Existing consumer wiring: Explore & Skill Tree outline ─────────────
  var graphBtn = el.querySelector('[data-graph-trigger]');
  if (graphBtn && root !== '') {
    graphBtn.addEventListener('click', function () {
      window.location.href = root + 'index.html?field=1';
    });
  }

  var treeBtn = el.querySelector('#treeNavBtn');
  if (treeBtn) {
    treeBtn.addEventListener('click', function (e) {
      closeMore(false);
      if (!document.getElementById('treeDialog')) {
        e.preventDefault();
        window.location.href = root + 'index.html?tree=1';
      }
    });
  }

  // ── More Panel open / close / keyboard ─────────────────────────────────
  function isMoreOpen() {
    return !morePanel.hidden;
  }

  function openMore(focusFirst) {
    if (isMobileOpen()) closeMobile(false);
    morePanel.hidden = false;
    moreBtn.setAttribute('aria-expanded', 'true');
    if (focusFirst) {
      var firstFocusable = morePanel.querySelector('a:not([hidden]), button:not([hidden])');
      var visible = morePanel.querySelectorAll('.nav-more-item');
      for (var k = 0; k < visible.length; k++) {
        var liParent = visible[k].closest('li');
        if (!liParent || !liParent.hidden) {
          firstFocusable = visible[k];
          break;
        }
      }
      if (firstFocusable) firstFocusable.focus();
    }
  }

  function closeMore(restoreFocus) {
    if (!isMoreOpen()) return;
    morePanel.hidden = true;
    moreBtn.setAttribute('aria-expanded', 'false');
    if (restoreFocus) moreBtn.focus();
  }

  moreBtn.addEventListener('click', function (e) {
    e.stopPropagation();
    if (isMoreOpen()) closeMore(false);
    else openMore(e.detail === 0);
  });

  morePanel.addEventListener('click', function (e) {
    if (e.target.closest('a')) closeMore(false);
  });

  // ── Mobile Sheet open / close / focus trap ─────────────────────────────
  function isMobileOpen() {
    return mobileDrawer.classList.contains('open');
  }

  function openMobile() {
    closeMore(false);
    mobileDrawer.classList.add('open');
    mobileDrawer.setAttribute('aria-hidden', 'false');
    menuToggle.setAttribute('aria-expanded', 'true');
    document.body.classList.add('nav-drawer-open');
    closeMobileBtn.focus();
  }

  function closeMobile(restoreFocus) {
    if (!isMobileOpen()) return;
    mobileDrawer.classList.remove('open');
    mobileDrawer.setAttribute('aria-hidden', 'true');
    menuToggle.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('nav-drawer-open');
    if (restoreFocus) menuToggle.focus();
  }

  menuToggle.addEventListener('click', function (e) {
    e.stopPropagation();
    if (isMobileOpen()) closeMobile(true);
    else openMobile();
  });

  closeMobileBtn.addEventListener('click', function () {
    closeMobile(true);
  });

  mobileDrawer.addEventListener('click', function (e) {
    if (e.target.closest('a')) closeMobile(false);
  });

  mobileDrawer.addEventListener('keydown', function (e) {
    if (e.key !== 'Tab' || !isMobileOpen()) return;
    var items = Array.prototype.slice.call(
      mobileDrawer.querySelectorAll('a[href], button:not([disabled])')
    ).filter(function (node) {
      var li = node.closest('li');
      return !li || !li.hidden;
    });
    if (!items.length) return;
    var first = items[0];
    var last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  });

  // ── Global Quick Search Modal (#navSearchDialog) ───────────────────────
  var searchDialog = null;
  var searchInput = null;
  var searchResultsList = null;
  var searchIndexCache = null;
  var searchLoading = false;
  var searchError = false;
  var activeSearchIndex = -1;
  var currentSearchHits = [];
  var lastSearchTrigger = null;

  function ensureSearchDialog() {
    if (searchDialog) return searchDialog;

    searchInput = createEl('input', {
      id: 'navSearchInput',
      type: 'search',
      className: 'gaia-search-input',
      placeholder: 'Search named skills, contributors, or capabilities…',
      'aria-label': 'Search skills, contributors, and capabilities',
      autocomplete: 'off',
      role: 'combobox',
      'aria-autocomplete': 'list',
      'aria-controls': 'navSearchResults',
      'aria-expanded': 'true',
    });

    var closeSearchBtn = createEl('button', {
      type: 'button',
      className: 'gaia-search-close',
      'aria-label': 'Close search',
      textContent: 'Esc',
    });

    searchResultsList = createEl('ul', {
      id: 'navSearchResults',
      className: 'gaia-search-results',
      role: 'listbox',
      'aria-label': 'Search results',
    });

    var box = createEl('div', { className: 'gaia-search-box' }, [
      createEl('div', { className: 'gaia-search-bar' }, [
        createSearchIcon(),
        searchInput,
        closeSearchBtn,
      ]),
      searchResultsList,
      createEl('div', { className: 'gaia-search-foot' }, [
        createEl('span', { textContent: '↑↓ navigate · Enter open · Esc close' }),
        createEl('a', { href: root + 'named/', textContent: 'Open Skills Explorer →' }),
      ]),
    ]);

    searchDialog = createEl('div', {
      id: 'navSearchDialog',
      className: 'gaia-search-dialog',
      role: 'dialog',
      'aria-modal': 'true',
      'aria-label': 'Search skills and contributors',
      hidden: true,
    }, [box]);

    document.body.appendChild(searchDialog);

    closeSearchBtn.addEventListener('click', function () {
      closeSearch(true);
    });

    searchDialog.addEventListener('click', function (e) {
      if (e.target === searchDialog) closeSearch(true);
    });

    searchDialog.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab' || !isSearchOpen()) return;
      var focusables = Array.prototype.slice.call(
        searchDialog.querySelectorAll('input:not([disabled]), button:not([disabled]), a[href]')
      ).filter(function (node) {
        return node.offsetParent !== null;
      });
      if (!focusables.length) return;
      var first = focusables[0];
      var last = focusables[focusables.length - 1];
      if (e.shiftKey && (document.activeElement === first || !searchDialog.contains(document.activeElement))) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    });

    searchInput.addEventListener('input', function () {
      activeSearchIndex = -1;
      renderSearchResults(searchInput.value);
    });

    searchInput.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') {
        if (!currentSearchHits.length) return;
        e.preventDefault();
        activeSearchIndex = (activeSearchIndex + 1) % currentSearchHits.length;
        updateSearchSelection();
      } else if (e.key === 'ArrowUp') {
        if (!currentSearchHits.length) return;
        e.preventDefault();
        activeSearchIndex = (activeSearchIndex - 1 + currentSearchHits.length) % currentSearchHits.length;
        updateSearchSelection();
      } else if (e.key === 'Enter') {
        if (!currentSearchHits.length) return;
        e.preventDefault();
        var target = currentSearchHits[activeSearchIndex >= 0 ? activeSearchIndex : 0];
        if (target && target.href) {
          closeSearch(false);
          window.location.href = target.href;
        }
      }
    });

    return searchDialog;
  }

  function formatSearchTag(item) {
    if (item.kind === 'skill') {
      return currentWorld === WORLDS.ARBOR ? 'capability' : (item.levelLabel || 'named');
    }
    if (item.kind === 'contributor') return 'contributor';
    return 'starless';
  }

  function buildSearchCorpus(searchIndexArr, gaiaJson) {
    var items = [];
    var contributors = Object.create(null);

    if (!Array.isArray(searchIndexArr)) {
      throw new Error('Invalid search-index payload');
    }

    for (var k = 0; k < searchIndexArr.length; k++) {
      var s = searchIndexArr[k];
      if (!s || !s.id) continue;
      var owner = s.contributor || (s.id.indexOf('/') !== -1 ? s.id.split('/')[0] : '');
      var title = s.name || s.id;
      var levelLabel = typeof s.level === 'string' && s.level
        ? s.level
        : (typeof s.level === 'number' ? s.level + '★' : 'named');
      var tokensStr = Array.isArray(s.tokens) ? s.tokens.join(' ') : '';
      items.push({
        kind: 'skill',
        title: s.id,
        sub: title,
        levelLabel: levelLabel,
        href: root + 'named/report.html?id=' + encodeURIComponent(s.id),
        haystack: (s.id + ' ' + title + ' ' + owner + ' ' + tokensStr).toLowerCase(),
      });
      if (owner) {
        contributors[owner] = (contributors[owner] || 0) + 1;
      }
    }

    Object.keys(contributors).sort().forEach(function (handle) {
      items.push({
        kind: 'contributor',
        title: '@' + handle,
        sub: contributors[handle] + ' named implementation' + (contributors[handle] === 1 ? '' : 's'),
        href: root + 'u/' + encodeURIComponent(handle) + '/',
        haystack: ('@' + handle + ' ' + handle).toLowerCase(),
      });
    });

    var nodes = (gaiaJson && gaiaJson.skills) || (gaiaJson && gaiaJson.nodes) || [];
    if (Array.isArray(nodes)) {
      for (var n = 0; n < nodes.length; n++) {
        var g = nodes[n];
        if (!g || !g.id) continue;
        var gName = g.name || g.id;
        items.push({
          kind: 'generic',
          title: gName,
          sub: '/' + g.id + ' · ' + (g.type || 'basic'),
          href: root + 'named/',
          haystack: (g.id + ' ' + gName + ' ' + (g.description || '')).toLowerCase(),
        });
      }
    }
    return items;
  }

  function loadSearchCorpus() {
    if (searchIndexCache || searchLoading) return;
    searchLoading = true;
    searchError = false;
    renderSearchResults(searchInput ? searchInput.value : '');

    var ver = window.GAIA_VERSION ? '?v=' + encodeURIComponent(window.GAIA_VERSION) : '';
    var pNamed = fetch(root + 'api/v1/search-index.json' + ver).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
    var pGaia = fetch(root + 'graph/gaia.json' + ver).then(function (r) {
      return r.ok ? r.json() : null;
    }).catch(function () { return null; });

    Promise.all([pNamed, pGaia]).then(function (res) {
      searchLoading = false;
      searchIndexCache = buildSearchCorpus(res[0], res[1]);
      if (isSearchOpen()) renderSearchResults(searchInput.value);
    }).catch(function () {
      searchLoading = false;
      searchIndexCache = null;
      searchError = true;
      if (isSearchOpen()) renderSearchResults(searchInput.value);
    });
  }

  function updateSearchSelection() {
    if (!searchResultsList) return;
    var options = searchResultsList.querySelectorAll('.gaia-search-item');
    var activeId = '';
    for (var k = 0; k < options.length; k++) {
      var selected = k === activeSearchIndex;
      options[k].setAttribute('aria-selected', selected ? 'true' : 'false');
      if (selected) {
        activeId = options[k].id || '';
        if (typeof options[k].scrollIntoView === 'function') {
          options[k].scrollIntoView({ block: 'nearest' });
        }
      }
    }
    if (searchInput) {
      if (activeId) searchInput.setAttribute('aria-activedescendant', activeId);
      else searchInput.removeAttribute('aria-activedescendant');
    }
  }

  function renderSearchResults(rawQuery) {
    if (!searchResultsList) return;
    searchResultsList.textContent = '';
    currentSearchHits = [];

    if (searchLoading) {
      if (searchInput) searchInput.removeAttribute('aria-activedescendant');
      searchResultsList.appendChild(createEl('li', {
        className: 'gaia-search-empty',
        role: 'presentation',
        textContent: 'Loading live registry index…',
      }));
      return;
    }

    if (searchError) {
      if (searchInput) searchInput.removeAttribute('aria-activedescendant');
      searchResultsList.appendChild(createEl('li', {
        className: 'gaia-search-empty',
        role: 'presentation',
        textContent: 'Named search index is unavailable right now. Use Open Skills Explorer below.',
      }));
      return;
    }

    if (!searchIndexCache) {
      if (searchInput) searchInput.removeAttribute('aria-activedescendant');
      return;
    }

    var q = (rawQuery || '').trim().toLowerCase();
    var matches = [];
    for (var k = 0; k < searchIndexCache.length; k++) {
      var item = searchIndexCache[k];
      if (!q || item.haystack.indexOf(q) !== -1) {
        matches.push(item);
        if (matches.length >= 12) break;
      }
    }

    if (!matches.length) {
      activeSearchIndex = -1;
      if (searchInput) searchInput.removeAttribute('aria-activedescendant');
      searchResultsList.appendChild(createEl('li', {
        className: 'gaia-search-empty',
        role: 'presentation',
        textContent: 'No matching skills or contributors found.',
      }));
      return;
    }

    if (activeSearchIndex >= matches.length) activeSearchIndex = -1;
    currentSearchHits = matches;
    matches.forEach(function (item, idx) {
      var anchor = createEl('a', {
        id: 'navSearchOpt-' + idx,
        href: item.href,
        className: 'gaia-search-item',
        role: 'option',
        'aria-selected': idx === activeSearchIndex ? 'true' : 'false',
      }, [
        createEl('span', { className: 'gaia-search-item-main' }, [
          createEl('span', { className: 'gaia-search-item-title', textContent: item.title }),
          createEl('span', { className: 'gaia-search-item-sub', textContent: item.sub }),
        ]),
        createEl('span', { className: 'gaia-search-item-tag', textContent: formatSearchTag(item) }),
      ]);
      anchor.addEventListener('click', function () {
        closeSearch(false);
      });
      searchResultsList.appendChild(createEl('li', { role: 'none' }, [anchor]));
    });
    updateSearchSelection();
  }

  function isSearchOpen() {
    return Boolean(searchDialog && !searchDialog.hidden);
  }

  function hasOtherOpenDialog() {
    if (document.body.classList.contains('hero-tree-explorer-open')) return true;
    if (document.querySelector('dialog[open]')) return true;
    var modals = document.querySelectorAll('[aria-modal="true"]');
    for (var k = 0; k < modals.length; k++) {
      var m = modals[k];
      if (m === searchDialog || m === mobileDrawer) continue;
      if (m.hidden || m.getAttribute('aria-hidden') === 'true') continue;
      if (
        (m.id === 'skillExplorer' || m.id === 'metaSidebar' || m.id === 'unnamedSkillPopup') &&
        !m.classList.contains('open')
      ) {
        continue;
      }
      var style = window.getComputedStyle ? window.getComputedStyle(m) : null;
      if (style && (style.display === 'none' || style.visibility === 'hidden')) continue;
      return true;
    }
    return false;
  }

  function openSearch(triggerEl) {
    closeMore(false);
    closeMobile(false);
    lastSearchTrigger = triggerEl || document.activeElement;
    ensureSearchDialog();
    searchDialog.hidden = false;
    searchTrigger.setAttribute('aria-expanded', 'true');
    activeSearchIndex = -1;
    loadSearchCorpus();
    renderSearchResults(searchInput.value);
    searchInput.focus();
  }

  function closeSearch(restoreFocus) {
    if (!isSearchOpen()) return;
    searchDialog.hidden = true;
    searchTrigger.setAttribute('aria-expanded', 'false');
    activeSearchIndex = -1;
    if (searchInput) searchInput.removeAttribute('aria-activedescendant');
    if (restoreFocus) {
      var target = lastSearchTrigger && typeof lastSearchTrigger.focus === 'function'
        ? lastSearchTrigger
        : searchTrigger;
      target.focus();
    }
    lastSearchTrigger = null;
  }

  searchTrigger.addEventListener('click', function () {
    if (isSearchOpen()) closeSearch(true);
    else openSearch(searchTrigger);
  });

  // ── Global keyboard & outside-click listeners ──────────────────────────
  document.addEventListener('click', function (e) {
    if (isMoreOpen() && !el.contains(e.target)) {
      closeMore(false);
    }
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (isSearchOpen()) {
        e.preventDefault();
        closeSearch(true);
        return;
      }
      if (isMoreOpen()) {
        e.preventDefault();
        closeMore(true);
        return;
      }
      if (isMobileOpen()) {
        e.preventDefault();
        closeMobile(true);
        return;
      }
    }

    var isModK = (e.metaKey || e.ctrlKey) && !e.altKey && e.key.toLowerCase() === 'k';
    if (isModK) {
      if (!isSearchOpen() && hasOtherOpenDialog()) return;
      e.preventDefault();
      if (isSearchOpen()) closeSearch(true);
      else openSearch(searchTrigger);
      return;
    }

    if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey) {
      var ae = document.activeElement;
      var inField = ae && (
        ae.tagName === 'INPUT' ||
        ae.tagName === 'TEXTAREA' ||
        ae.tagName === 'SELECT' ||
        ae.isContentEditable
      );
      if (!inField && !isSearchOpen() && !hasOtherOpenDialog()) {
        e.preventDefault();
        openSearch(searchTrigger);
      }
    }
  });

  // Link the existing Home Hall to the contributor spotlight without editing Home markup.
  if (root === '') {
    var addSpotlightLink = function () {
      var hall = document.querySelector('.hoh-footer');
      if (!hall) return;
      var link = document.createElement('a');
      link.href = 'u/?view=spotlight';
      link.className = 'btn btn-ghost';
      link.textContent = 'Contributor Spotlight →';
      hall.appendChild(link);
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', addSpotlightLink, { once: true });
    else addSpotlightLink();
  }

  // These pages are generated; load their alternate Arbor view without rewriting HTML.
  if (document.body.matches('.profile-page, .profile-directory-page') && document.currentScript) {
    var peopleSource = new URL('arbor-people.js', document.currentScript.src);
    peopleSource.search = new URL(document.currentScript.src).search;
    var peopleStyles = new URL('../css/arbor-people.css', peopleSource);
    peopleStyles.search = peopleSource.search;
    var sheet = document.createElement('link');
    sheet.rel = 'stylesheet';
    sheet.href = peopleStyles.href;
    document.head.appendChild(sheet);
    var loadPeopleView = function () {
      ['arbor-people.js', 'contributor-spotlight.js'].forEach(function (name) {
        var script = document.createElement('script');
        var source = new URL(name, peopleSource);
        source.search = peopleSource.search;
        script.src = source.href;
        document.head.appendChild(script);
      });
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', loadPeopleView, { once: true });
    else loadPeopleView();
  }
})();
