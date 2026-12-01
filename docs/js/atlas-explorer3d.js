/**
 * atlas-explorer3d.js — Yggdrasil in 3D. Ported from the prototype board Explorer3D.dc.html
 * (live layout, Uniques as fruit).
 *
 * The renderer, camera, labels, lens and inspector are the board's own code. What changed is
 * where the field comes from: the board read a file exported once; this builds the same field
 * in the browser, every time it opens, from the current registry (docs/graph/gaia.json and
 * the named index) through the site's deterministic layout (js/world-tree-layout.js). A skill
 * that lands in the registry is in the tree on the next page load.
 *
 * Any element carrying data-explore-3d opens it full screen; Escape or "Leave 3D" closes it.
 * Yggdrasil only: Arbor shows no rank and has its own explorer. A skill at one star or below
 * shows no holder.
 *
 * GaiaExplorer3D.open({ focus }) / .close()
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  if (!A || typeof document === 'undefined') return;

  // ── Palette: rank colour comes from the generated tokens ─────────────────
  // Index: 0-1 unranked, 2 Named, 3 Evolved, 4 Extra, 5 Ultimate, 6 Apex, 7 Unique,
  // 8 Unique Ultimate, 9 Unique Impossible. INK is the same hue lifted for text on the dark field.
  const RANK_TOKENS = ['rank-0', 'rank-0', 'rank-2', 'rank-3', 'rank-4', 'rank-5', 'rank-6', 'rank-4-unique', 'rank-5-unique', 'rank-6-unique'];
  let RGB = [];
  let INK = [];
  let GOLD = '';
  let HONOR = '';
  function readRgb(name, fallback) {
    const value = window.getComputedStyle(document.documentElement).getPropertyValue('--' + name + '-rgb').trim().replace(/\s+/g, '');
    return /^\d+,\d+,\d+$/.test(value) ? value : fallback;
  }
  function lift(rgb) {
    return rgb.split(',').map(function (part) { const v = Number(part); return Math.round(v + (255 - v) * 0.36); }).join(',');
  }
  function readPalette() {
    HONOR = readRgb('honor-red', '239,68,68');
    RGB = RANK_TOKENS.map(function (name) { return readRgb(name, '160,160,160'); });
    INK = RGB.map(lift);
    GOLD = readRgb('apex-gold', RGB[5]);
  }

  // ── The field, built from the live registry ───────────────────────────────
  // The same derivation the board's export made: the site's field pose for every capability,
  // the structural routes, then Uniques hung as fruit under a bough of the crown they belong to.
  function starsOf(label) { const n = parseInt(label, 10); return Number.isFinite(n) ? n : 0; }
  function round1(v) { return Math.round(v * 10) / 10; }
  function shorten(text, max) {
    const t = String(text || '').replace(/\s+/g, ' ').trim();
    if (t.length <= max) return t;
    const cut = t.slice(0, max);
    return cut.slice(0, cut.lastIndexOf(' ')) + '…';
  }

  function buildField(registry) {
    const layoutApi = window.GaiaWorldTreeLayout;
    if (!layoutApi) throw new Error('world-tree-layout.js is not loaded');
    const skills = (registry.graph.skills || []).map(function (s) { return Object.assign({}, s, { effectiveRank: starsOf(s.namedMaxLevel) }); });
    const L = layoutApi.buildWorldTreeLayout({ skills: skills }, { width: 760, height: 680 });
    const idx = {};
    skills.forEach(function (s, i) { idx[s.id] = i; });

    // Origin holders per capability, from the registry's own derivation. Unnamed skills carry none.
    const origins = {};
    const counts = {};
    registry.skills.forEach(function (s) {
      counts[s.g] = (counts[s.g] || 0) + 1;
      if (s.o && !s.redacted && s.lv >= 2) (origins[s.g] = origins[s.g] || []).push(s);
    });
    const holders = [];
    const holderIndex = {};
    Object.keys(origins).forEach(function (g) {
      origins[g].forEach(function (s) { if (!(s.c in holderIndex)) { holderIndex[s.c] = -1; } });
    });
    Object.keys(holderIndex).sort().forEach(function (handle, i) { holderIndex[handle] = i; holders.push(handle); });

    const nodes = skills.map(function (s) {
      const fp = L.fieldPose[s.id] || { x: 0, y: 0, z: 0, phase: 0 };
      const held = origins[s.id] || [];
      const first = held[0] || null;
      const br = s.branch === 'suite' ? 1 : s.branch === 'unique' ? 2 : 0;
      return [
        s.id, s.name || s.id, s.type === 'fusion' ? 1 : 0, br, s.effectiveRank,
        round1(fp.x), round1(fp.y), round1(fp.z || 0), Math.round((fp.phase || 0) * 100) / 100,
        first ? holderIndex[first.c] : -1,
        first ? first.slug : '',
        first ? (first.title || '') : '',
        shorten(s.summary || s.description, 150),
        counts[s.id] || 0,
        held.map(function (h) { return holderIndex[h.c]; }),
      ];
    });

    const structural = new Set(L.structuralEdgeKeys || []);
    const edges = (L.edges || []).map(function (e) {
      if (!(e.source in idx) || !(e.target in idx)) return null;
      return [idx[e.source], idx[e.target], structural.has(e.source + '\u0000' + e.target) ? 1 : 0];
    }).filter(Boolean);

    const ghostKeys = [];
    const ghostIndex = {};
    const routes = {};
    Object.keys(L.structuralRoutes || {}).forEach(function (key) {
      const pair = key.split('\u0000');
      routes[idx[pair[0]] + ':' + idx[pair[1]]] = L.structuralRoutes[key].map(function (w) {
        if (w.kind === 'node') return idx[w.id];
        if (!(w.key in ghostIndex)) { ghostIndex[w.key] = ghostKeys.length; ghostKeys.push(w.key); }
        return -(ghostIndex[w.key] + 1);
      });
    });
    const ghosts = ghostKeys.map(function (k) { const g = L.ghostPose[k]; return [round1(g.x), round1(g.y), round1(g.z || 0)]; });

    const D = {
      avRows: Math.max(1, Math.ceil(holders.length / 8)),
      counts: { skills: nodes.length, links: edges.length, unique: nodes.filter(function (n) { return n[3] === 2; }).length, holders: holders.length },
      holders: holders, nodes: nodes, edges: edges, ghosts: ghosts, routes: routes,
      cluster: skills.map(function (s) { return s.cluster || 0; }),
    };
    addShapes(D);
    return D;
  }

  /* Two shapes over the same nodes (the live layout, and the hero tree by cluster and depth), each
     with Uniques either where the layout puts them or hung as fruit. World coordinates: X right,
     Y up, Z depth. */
  function addShapes(D) {
    const nodes = D.nodes, N = nodes.length, cluster = D.cluster;
    const parents = nodes.map(function () { return []; }), children = nodes.map(function () { return []; });
    D.edges.forEach(function (e) { parents[e[1]].push(e[0]); children[e[0]].push(e[1]); });
    const isU = nodes.map(function (n) { return n[3] === 2 && n[4] >= 4; });
    const type = nodes.map(function (n) { return n[2]; }), rank = nodes.map(function (n) { return n[4]; });
    const byId = function (a, b) { return nodes[a][0] < nodes[b][0] ? -1 : 1; };

    const liveD = new Float64Array(N * 3);
    nodes.forEach(function (n, i) { liveD[i * 3] = n[5]; liveD[i * 3 + 1] = -n[6]; liveD[i * 3 + 2] = n[7]; });
    const groups = {};
    nodes.forEach(function (n, i) { if (isU[i]) { const k = n[5] + ',' + n[6] + ',' + n[7]; (groups[k] = groups[k] || []).push(i); } });
    Object.keys(groups).forEach(function (k) {
      const g = groups[k];
      g.sort(function (a, b) { return rank[b] - rank[a] || byId(a, b); });
      g.forEach(function (i, j) { if (!j) return; const a = j * 2.39996323, r = 23 * Math.sqrt(j); liveD[i * 3] += Math.cos(a) * r; liveD[i * 3 + 2] += Math.sin(a) * r; liveD[i * 3 + 1] += ((j % 3) - 1) * 6; });
    });

    const S = 300;
    const depth = new Array(N).fill(-1);
    function dep(i, seen) { if (depth[i] >= 0) return depth[i]; if (!type[i]) { depth[i] = 0; return 0; } if (seen[i]) return 1; seen[i] = 1; let m = 0; parents[i].forEach(function (p) { m = Math.max(m, dep(p, seen)); }); seen[i] = 0; depth[i] = m + 1; return depth[i]; }
    for (let i = 0; i < N; i++) dep(i, {});
    const deriv = children.map(function (c) { return c.length; });
    const angC = function (c) { return (c / 8) * Math.PI * 2 + 0.35; };
    const hu = new Array(N), ang = new Array(N).fill(0), hParent = new Array(N).fill(-1);
    const byCl = {};
    nodes.forEach(function (n, i) { if (!type[i]) (byCl[cluster[i]] = byCl[cluster[i]] || []).push(i); });
    Object.keys(byCl).forEach(function (c) {
      const arr = byCl[c].sort(function (a, b) { return deriv[b] - deriv[a] || byId(a, b); });
      arr.forEach(function (i, k) {
        const t = (k + 1) / (arr.length + 1);
        const a = angC(+c) + (hash01(nodes[i][0], 1) - 0.5) * 1.0 * Math.sqrt(t);
        const r = 0.10 + 0.80 * Math.pow(t, 0.72);
        const y = -0.06 - 0.36 * Math.pow(t, 1.3) - hash01(nodes[i][0], 2) * 0.07;
        ang[i] = a; hu[i] = [Math.cos(a) * r, y, Math.sin(a) * r * 0.7];
      });
    });
    const crownR = [0, 0.66, 0.74, 0.60, 0.42, 0.22];
    const fus = []; for (let i = 0; i < N; i++) if (type[i]) fus.push(i);
    fus.sort(function (a, b) { return depth[a] - depth[b] || byId(a, b); });
    fus.forEach(function (i) {
      let p = -1;
      parents[i].forEach(function (q) { if (p < 0 || depth[q] > depth[p] || (depth[q] === depth[p] && rank[q] > rank[p])) p = q; });
      hParent[i] = p;
      const h1 = hash01(nodes[i][0], 3), h2 = hash01(nodes[i][0], 4), h3 = hash01(nodes[i][0], 5);
      const d = Math.min(depth[i], 5);
      const a = p >= 0 ? ang[p] + (h1 - 0.5) * (type[p] ? 0.8 : 1.5) : angC(cluster[i]);
      ang[i] = a;
      const y = 0.48 + (d - 1) * 0.2 + (h2 - 0.5) * 0.15;
      const r = crownR[d] * (0.5 + 0.5 * h3) + 0.05;
      hu[i] = [Math.cos(a) * r, y, Math.sin(a) * r * 0.7];
    });
    const heroD = new Float64Array(N * 3);
    for (let i = 0; i < N; i++) { const p = hu[i] || [0, 0, 0]; heroD[i * 3] = p[0] * S; heroD[i * 3 + 1] = p[1] * S; heroD[i * 3 + 2] = p[2] * S; }

    /* fruit: hang each Unique under a bough it belongs to; at most three hang from one bough */
    function fruit(P, inCrown, axis) {
      const F = Float64Array.from(P), anchor = new Array(N).fill(-1);
      const crown = []; for (let i = 0; i < N; i++) if (!isU[i] && inCrown(i)) crown.push(i);
      const score = function (i) { return rank[i] * 100 + P[i * 3 + 1] * 0.1; };
      const load = {}, order = [];
      for (let u = 0; u < N; u++) if (isU[u]) order.push(u);
      order.sort(function (a, b) { return rank[b] - rank[a] || byId(a, b); });
      order.forEach(function (u) {
        const byScore = function (arr) { return arr.slice().sort(function (a, b) { return score(b) - score(a) || byId(a, b); }); };
        const byHash = function (arr) { return arr.slice().sort(function (a, b) { return hash01(nodes[u][0] + nodes[a][0], 7) - hash01(nodes[u][0] + nodes[b][0], 7) || byId(a, b); }); };
        const c = [].concat(
          byScore(parents[u].filter(function (p) { return !isU[p] && inCrown(p); })),
          byScore(children[u].filter(function (p) { return !isU[p] && inCrown(p); })),
          byHash(crown.filter(function (p) { return cluster[p] === cluster[u] && rank[p] >= 2; })),
          byHash(crown.filter(function (p) { return rank[p] >= 2; })));
        if (!c.length) return;
        const pick = c.find(function (p) { return (load[p] || 0) < 3; });
        anchor[u] = pick != null ? pick : c[0];
        load[anchor[u]] = (load[anchor[u]] || 0) + 1;
      });
      const by = {};
      for (let u = 0; u < N; u++) if (anchor[u] >= 0) (by[anchor[u]] = by[anchor[u]] || []).push(u);
      Object.keys(by).forEach(function (key) {
        const a = +key, list = by[a].sort(function (x, y) { return rank[y] - rank[x] || byId(x, y); });
        const ax = P[a * 3], ay = P[a * 3 + 1], az = P[a * 3 + 2];
        let ox = ax - axis[0], oz = az - axis[2]; const ol = Math.hypot(ox, oz);
        if (ol < 8) { const t = hash01(nodes[a][0], 11) * Math.PI * 2; ox = Math.cos(t); oz = Math.sin(t); } else { ox /= ol; oz /= ol; }
        list.forEach(function (u, k) {
          const turn = (k - (list.length - 1) / 2) * 0.95, cx = Math.cos(turn), sx = Math.sin(turn);
          const dx = ox * cx - oz * sx, dz = ox * sx + oz * cx;
          const out = 9 + 5 * k, drop = 24 + 7 * (k % 2) + hash01(nodes[u][0], 13) * 6;
          F[u * 3] = ax + dx * out; F[u * 3 + 1] = ay - drop; F[u * 3 + 2] = az + dz * out;
        });
      });
      /* relax: fruit keep 22 apart from each other and 11 from any other skill */
      const us = []; for (let u = 0; u < N; u++) if (anchor[u] >= 0) us.push(u);
      for (let it = 0; it < 60; it++) {
        us.forEach(function (u) {
          for (let j = 0; j < N; j++) {
            if (j === u) continue;
            const min = isU[j] ? 22 : 11;
            const dx = F[u * 3] - F[j * 3], dy = F[u * 3 + 1] - F[j * 3 + 1], dz = F[u * 3 + 2] - F[j * 3 + 2], d = Math.hypot(dx, dy, dz);
            if (d >= min || d === 0) continue;
            const push = (min - d) * (isU[j] ? 0.5 : 1), hl = Math.hypot(dx, dz) || 1;
            F[u * 3] += dx / hl * push * 0.8; F[u * 3 + 2] += dz / hl * push * 0.8; F[u * 3 + 1] -= push * 0.35;
          }
        });
      }
      return { F: F, anchor: anchor };
    }
    const liveF = fruit(liveD, function (i) { return nodes[i][6] < 100; }, [0, 0, 0]);
    const heroF = fruit(heroD, function (i) { return type[i] === 1; }, [0, 0, 0]);
    const flat = function (a) { return Array.from(a, round1); };
    const anchors = function (f) { const o = {}; f.anchor.forEach(function (a, u) { if (a >= 0) o[u] = a; }); return o; };
    D.shapes = {
      live: { layout: flat(liveD), fruit: flat(liveF.F), anchor: anchors(liveF) },
      hero: { layout: flat(heroD), fruit: flat(heroF.F), anchor: anchors(heroF), parent: hParent, ang: ang.map(function (a) { return Math.round(a * 1000) / 1000; }), unit: S },
    };
  }

  /** The site's layout module; loaded on demand where the page did not include it. */
  function layoutModule() {
    if (window.GaiaWorldTreeLayout) return Promise.resolve();
    return new Promise(function (resolve, reject) {
      const script = document.createElement('script');
      script.src = A.url('js/world-tree-layout.js') + (window.GAIA_VERSION ? '?v=' + window.GAIA_VERSION : '');
      script.onload = resolve;
      script.onerror = function () { reject(new Error('world-tree-layout.js did not load')); };
      document.head.appendChild(script);
    });
  }

  let fieldPromise = null;
  function fieldData() {
    if (!fieldPromise) {
      fieldPromise = Promise.all([A.registry(), layoutModule()]).then(function (parts) { return buildField(parts[0]); })
        .catch(function (error) { fieldPromise = null; throw error; });
    }
    return fieldPromise;
  }

  // ── Avatars: one sheet, 8 columns of 64 px cells, filled as each holder's picture arrives ──
  function avatarSheet(holders) {
    const canvas = document.createElement('canvas');
    canvas.width = COLS * 64;
    canvas.height = Math.max(1, Math.ceil(holders.length / COLS)) * 64;
    const sheet = { canvas: canvas, loaded: [], onLoad: null };
    const ctx = canvas.getContext('2d');
    holders.forEach(function (handle, i) {
      const image = new Image();
      image.crossOrigin = 'anonymous';
      image.decoding = 'async';
      image.onload = function () {
        ctx.drawImage(image, (i % COLS) * 64, Math.floor(i / COLS) * 64, 64, 64);
        sheet.loaded[i] = true;
        if (sheet.onLoad) sheet.onLoad();
      };
      image.src = A.avatar(handle, 96);
    });
    return sheet;
  }
  let holderNames = [];
  function avStyle(h) { return { url: A.avatar(holderNames[h] || '', 96) }; }

  // ── A small host for the board's component ────────────────────────────────
  // The board is written as a component with state, a values function and a bound template
  // ({{path}} bindings, sc-if, sc-for, ref, on* handlers). Lite renders that template to markup,
  // morphs it into place and routes events to the handlers of the current render.
  const VOID = { area: 1, br: 1, col: 1, embed: 1, hr: 1, img: 1, input: 1, link: 1, meta: 1, source: 1, track: 1, wbr: 1 };
  const EVENTS = { onclick: 'click', oninput: 'input', onkeydown: 'keydown', onkeyup: 'keyup', onfocus: 'focusin', onblur: 'focusout', onmouseenter: 'mouseover', onmouseleave: 'mouseout' };
  let templateRoot = null;

  function lookup(scope, path) {
    let value = scope;
    const parts = path.split('.');
    for (let i = 0; i < parts.length; i++) { if (value == null) return undefined; value = value[parts[i]]; }
    return value;
  }
  function single(text) { const m = /^\{\{\s*([\w.]+)\s*\}\}$/.exec(text); return m ? m[1] : null; }
  function fill(text, scope) {
    return text.replace(/\{\{\s*([\w.]+)\s*\}\}/g, function (all, path) { const v = lookup(scope, path); return v == null ? '' : String(v); });
  }

  class Lite {
    constructor(props) { this.props = props || {}; this.state = {}; this.host = null; this.pending = false; this.handlers = []; }
    setState(patch) {
      Object.assign(this.state, patch);
      if (!this.host || this.pending) return;
      this.pending = true;
      Promise.resolve().then(() => {
        this.pending = false;
        if (!this.host) return;
        this.paint();
        if (this.componentDidUpdate) this.componentDidUpdate();
      });
    }
    renderNode(node, scope, out) {
      if (node.nodeType === 3) { out.push(A.esc(fill(node.nodeValue, scope))); return; }
      if (node.nodeType !== 1) return;
      const tag = node.localName;
      if (tag === 'sc-if') {
        if (lookup(scope, single(node.getAttribute('value')) || '')) this.renderChildren(node, scope, out);
        return;
      }
      if (tag === 'sc-for') {
        const list = lookup(scope, single(node.getAttribute('list')) || '') || [];
        const name = node.getAttribute('as');
        list.forEach((item) => { const inner = Object.create(scope); inner[name] = item; this.renderChildren(node, inner, out); });
        return;
      }
      out.push('<' + tag);
      Array.prototype.forEach.call(node.attributes, (attr) => {
        const name = attr.name;
        if (name.indexOf('hint-') === 0) return;
        const path = single(attr.value);
        if (EVENTS[name] || name === 'ref') {
          const fn = path ? lookup(scope, path) : null;
          if (typeof fn !== 'function') return;
          if (name === 'ref') out.push(' data-x3-ref="' + path + '"');
          else { this.handlers.push(fn); out.push(' data-x3-' + EVENTS[name] + '="' + (this.handlers.length - 1) + '"'); }
          return;
        }
        let value;
        if (path) { value = lookup(scope, path); if (value == null) return; value = String(value); }
        else value = fill(attr.value, scope);
        out.push(' ' + name + '="' + A.esc(value) + '"');
      });
      out.push('>');
      if (VOID[tag]) return;
      this.renderChildren(node, scope, out);
      out.push('</' + tag + '>');
    }
    renderChildren(node, scope, out) {
      for (let child = node.firstChild; child; child = child.nextSibling) this.renderNode(child, scope, out);
    }
    paint() {
      if (!templateRoot) templateRoot = new DOMParser().parseFromString('<body>' + TEMPLATE + '</body>', 'text/html').body;
      this.handlers = [];
      const scope = this.renderVals();
      scope.wreath = A.wreath();
      scope.gexf = A.url('graph/gaia.gexf');
      const out = [];
      this.renderChildren(templateRoot, scope, out);
      A.morph(this.host, out.join(''));
      Array.prototype.forEach.call(this.host.querySelectorAll('[data-x3-ref]'), (el) => { const ref = lookup(scope, el.getAttribute('data-x3-ref')); if (typeof ref === 'function') ref(el); });
      // A typed value lives on the property; keep it in step with the state the template printed.
      Array.prototype.forEach.call(this.host.querySelectorAll('input[value]'), (el) => { const v = el.getAttribute('value'); if (el.value !== v) el.value = v; });
      if (this.canvas && scope.cvAria) this.canvas.setAttribute('aria-label', scope.cvAria);
    }
    listen() {
      this.onEvent = (event) => {
        const attribute = 'data-x3-' + event.type;
        let el = event.target && event.target.closest ? event.target.closest('[' + attribute + ']') : null;
        while (el && this.host.contains(el)) {
          // mouseover and mouseout stand in for enter and leave: ignore moves inside the element
          if ((event.type === 'mouseover' || event.type === 'mouseout') && event.relatedTarget && el.contains(event.relatedTarget)) return;
          const fn = this.handlers[Number(el.getAttribute(attribute))];
          if (fn) fn(event);
          if (event.cancelBubble) return;
          if (event.type !== 'keydown' && event.type !== 'keyup') return;
          el = el.parentElement ? el.parentElement.closest('[' + attribute + ']') : null;
        }
      };
      Object.keys(EVENTS).forEach((key) => this.host.addEventListener(EVENTS[key], this.onEvent));
    }
    mount(host) {
      this.host = host;
      this.listen();
      this.paint();
      this.componentDidMount();
    }
    unmount() {
      if (!this.host) return;
      this.componentWillUnmount();
      Object.keys(EVENTS).forEach((key) => this.host.removeEventListener(EVENTS[key], this.onEvent));
      this.host = null;
    }
  }

  // ── The board's component, as written ─────────────────────────────────────

  const GLYPHS = ['○', '◇', '◆', '◉'];
  const STRUCT = ['Basic', 'Fusion', 'Suite', 'Unique'];
  const COLS = 8;
  let ROWS = 6;
  const NEAR = 6;
  function ci8(index) { return index >= 8; }
  /* altitude stops in world height, per shape */
  const ALTS = {
    live: { top: 300, bot: -290, marks: [{ y: 250, label: 'Crown' }, { y: 120, label: 'Boughs' }, { y: -40, label: 'Heartwood' }, { y: -150, label: 'Collar' }, { y: -235, label: 'Roots' }] },
    hero: { top: 430, bot: -160, marks: [{ y: 340, label: 'Crown' }, { y: 195, label: 'Boughs' }, { y: 70, label: 'Trunk' }, { y: -12, label: 'Ground' }, { y: -95, label: 'Roots' }] }
  };

  function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
  function easeOut(k) { return 1 - Math.pow(1 - k, 4); }
  function easeInOut(k) { return k < 0.5 ? 8 * k * k * k * k : 1 - Math.pow(-2 * k + 2, 4) / 2; }
  function rng(seed) { let a = seed >>> 0; return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function wordFor(br, rk) {
    if (rk >= 4 && br === 2) return ['Unique', 'Unique Ultimate', 'Unique Impossible'][Math.min(2, rk - 4)];
    if (rk >= 4) return ['Extra', 'Ultimate', 'Apex'][Math.min(2, rk - 4)];
    return ['Unclaimed', 'Awakened', 'Named', 'Evolved'][rk];
  }
  function colorIndex(br, rk) { if (br === 2 && rk >= 4) return 7 + Math.min(2, rk - 4); return rk <= 1 ? 0 : Math.min(6, rk); }
  function structOf(type, br, rk) { if (br === 2 && rk >= 4) return 3; if (br === 1) return 2; return type ? 1 : 0; }
  function starsText(rk) { return rk ? rk + '★' : '0★'; }

  function hash01(s, salt) { let h = 2166136261 ^ (salt || 0); for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return ((h >>> 0) % 100000) / 100000; }
  function bounds(A, N) {
    let minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9, minZ = 1e9, maxZ = -1e9;
    for (let i = 0; i < N; i++) { const x = A[i * 3], y = A[i * 3 + 1], z = A[i * 3 + 2]; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; if (z < minZ) minZ = z; if (z > maxZ) maxZ = z; }
    return { c: [(minX + maxX) / 2, (minY + maxY) / 2, (minZ + maxZ) / 2], R: Math.max(maxX - minX, maxY - minY, maxZ - minZ) / 2, minY: minY, maxY: maxY };
  }
  function buildModel(D) {
    const nodes = D.nodes, N = nodes.length;
    const ci = new Uint8Array(N), sc = new Uint8Array(N), rk = new Uint8Array(N), br = new Uint8Array(N), rw = new Float32Array(N), ph = new Float32Array(N), hd = new Int16Array(N), ty = new Uint8Array(N);
    nodes.forEach(function (n, i) {
      rk[i] = n[4]; br[i] = n[3]; ty[i] = n[2]; ci[i] = colorIndex(n[3], n[4]); sc[i] = structOf(n[2], n[3], n[4]);
      /* Uniques are sized like every other skill of their rank: there are 31 now, not 3 */
      rw[i] = (n[4] === 0 ? 2.5 : 2.3 * Math.exp(0.25 * n[4])) * 0.92;
      ph[i] = n[8]; hd[i] = n[9];
    });
    /* two shapes (live layout, hero tree) and two Unique placements (layout default, fruit) */
    const sh = D.shapes, F32 = function (a) { return Float32Array.from(a); };
    const PS = { live: { layout: F32(sh.live.layout), fruit: F32(sh.live.fruit) }, hero: { layout: F32(sh.hero.layout), fruit: F32(sh.hero.fruit) } };
    const anc = { live: new Int16Array(N).fill(-1), hero: new Int16Array(N).fill(-1) };
    Object.keys(sh.live.anchor).forEach(function (u) { anc.live[+u] = sh.live.anchor[u]; });
    Object.keys(sh.hero.anchor).forEach(function (u) { anc.hero[+u] = sh.hero.anchor[u]; });
    const bL = bounds(PS.live.layout, N), bH = bounds(PS.hero.layout, N);
    /* ring siblings on the live outside anchors (for the layout placement copy) */
    const groups = {}; const sib = new Int16Array(N);
    nodes.forEach(function (n, i) { if (sc[i] === 3) { const k = n[5] + ',' + n[6] + ',' + n[7]; (groups[k] = groups[k] || []).push(i); } });
    Object.keys(groups).forEach(function (k) { groups[k].forEach(function (i) { sib[i] = groups[k].length - 1; }); });
    const G = D.ghosts.length, GP = new Float32Array(G * 3);
    D.ghosts.forEach(function (g, j) { GP[j * 3] = g[0]; GP[j * 3 + 1] = -g[1]; GP[j * 3 + 2] = g[2]; });
    const parents = [], children = [];
    for (let i = 0; i < N; i++) { parents.push([]); children.push([]); }
    const E = D.edges.length, es = new Int32Array(E), et = new Int32Array(E), ek = new Uint8Array(E);
    const routes = [];
    D.edges.forEach(function (e, j) {
      es[j] = e[0]; et[j] = e[1]; ek[j] = e[2];
      parents[e[1]].push(e[0]); children[e[0]].push(e[1]);
      const r = e[2] ? D.routes[e[0] + ':' + e[1]] : null;
      /* routes run target to source in the layout; store source to target so flow reads prerequisite to unlock */
      routes.push(r ? r.slice().reverse().map(function (w) { return w >= 0 ? w : N + (-w - 1); }) : null);
    });
    /* the live layout's own tree: each fusion's structural parent, the height where its route meets the
       trunk, and the trunk's span (the waypoints on the axis) */
    const sPar = new Int16Array(N).fill(-1), sEntry = new Float32Array(N).fill(NaN);
    const onAxis = function (w) { return w >= N && Math.hypot(GP[(w - N) * 3], GP[(w - N) * 3 + 2]) < 12; };
    let ty0 = 1e9, ty1 = -1e9;
    for (let g = 0; g < G; g++) if (Math.hypot(GP[g * 3], GP[g * 3 + 2]) < 12) { ty0 = Math.min(ty0, GP[g * 3 + 1]); ty1 = Math.max(ty1, GP[g * 3 + 1]); }
    if (ty0 > ty1) { ty0 = -140; ty1 = 260; }
    routes.forEach(function (r, j) {
      if (!r) return; const b = et[j]; sPar[b] = es[j];
      for (let k = r.length - 1; k >= 0; k--) if (onAxis(r[k])) { sEntry[b] = GP[(r[k] - N) * 3 + 1]; break; }
    });
    const search = nodes.map(function (n, i) { return (n[1] + ' ' + n[0] + ' ' + wordFor(br[i], rk[i]) + ' ' + STRUCT[sc[i]] + ' ' + (n[9] >= 0 ? '@' + D.holders[n[9]] + ' ' + n[10] + ' ' + n[11] : '') + ' ' + n[12]).toLowerCase(); });
    const holderNodes = D.holders.map(function () { return []; });
    nodes.forEach(function (n, i) { (n[14] || (n[9] >= 0 ? [n[9]] : [])).forEach(function (h) { holderNodes[h].push(i); }); });
    if (D.avRows) ROWS = D.avRows;
    return { D: D, N: N, G: G, P: new Float32Array(N * 3), PS: PS, anc: anc, bL: bL, bH: bH, GP: GP, ci: ci, sc: sc, rk: rk, br: br, ty: ty, rw: rw, ph: ph, hd: hd, sib: sib, parents: parents, children: children, E: E, es: es, et: et, ek: ek, routes: routes, search: search, holderNodes: holderNodes, hParent: sh.hero.parent, hAng: sh.hero.ang, sPar: sPar, sEntry: sEntry, trunk: [ty0, ty1], hUnit: sh.hero.unit || 300, nWood: Array.prototype.filter.call(ek, function (k) { return k; }).length };
  }

  /* The hero tree's wood, as in the home hero: a twisted trunk, a root fibre from the trunk base to every
     Basic, a branch from each fusion's deepest prerequisite (or from the trunk), and quiet grafts for the
     other fusion-to-fusion prerequisites. Built from the hero positions; rebuilt when Uniques change place. */
  /* wood styles: [trunk, root fibre, branch, other prerequisite]. The live layout keeps its link weights */
  const LIVE_WOOD = { al: [0.42, 0.24, 0.36, 0.12], lw: [1.2, 0.85, 1.05, 0.75] };
  const HERO_WOOD = { al: [0.5, 0.2, 0.4, 0.11], lw: [1.25, 0.8, 1.05, 0.65] };
  function bez3(a, c1, c2, b, n) {
    const out = new Float32Array((n + 1) * 3);
    for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t, w0 = u * u * u, w1 = 3 * u * u * t, w2 = 3 * u * t * t, w3 = t * t * t; for (let k = 0; k < 3; k++) out[i * 3 + k] = w0 * a[k] + w1 * c1[k] + w2 * c2[k] + w3 * b[k]; }
    return out;
  }
  /* The live layout drawn with the hero's wood: the same positions and colors, but every link grows like a
     branch instead of riding the routed rails. A twisted trunk spans the layout's axis waypoints; a root
     fibre runs from the trunk base to every Basic; each fusion grows from its structural parent, or from
     the trunk at the height where its route met it; every other prerequisite is a quiet strand that bows
     through the heartwood. */
  function liveWood(M, P, fruit) {
    /* the trunk stops at bough height, as the hero's stops at the crown base; higher attachments grow from its top */
    const N = M.N, out = [], S = 300, y0 = M.trunk[0], y1 = Math.min(M.trunk[1], 150);
    const at = function (i) { return [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]; };
    const hung = function (i) { return fruit && M.sc[i] === 3; };
    for (let s = 0; s < 9; s++) {
      const ph0 = s / 9 * Math.PI * 2, pts = new Float32Array(17 * 3);
      for (let k = 0; k <= 16; k++) { const f = k / 16, y = y0 - 10 + (y1 - y0 + 10) * f, tw = ph0 + y / S * 3.2, rr = (0.05 - 0.028 * f) * S; pts[k * 3] = Math.cos(tw) * rr; pts[k * 3 + 1] = y; pts[k * 3 + 2] = Math.sin(tw) * rr * 0.7; }
      out.push({ k: 0, ci: -1, pts: pts, a: -1, b: -1 });
    }
    for (let i = 0; i < N; i++) {
      if (hung(i)) continue;
      const B = at(i), g = Math.atan2(B[2], B[0]);
      if (!M.ty[i]) {
        const base = [Math.cos(g) * 0.03 * S, y0 - 6, Math.sin(g) * 0.02 * S];
        out.push({ k: 1, ci: M.ci[i], pts: bez3(base, [base[0] * 3, base[1] - 0.03 * S, base[2] * 3], [B[0] * 0.6, B[1] + 0.05 * S, B[2] * 0.6], B, 10), a: -1, b: i });
        continue;
      }
      const p = M.sPar[i];
      let A;
      if (p >= 0 && M.ty[p] && !hung(p)) A = at(p);
      else { const ye = Math.max(y0, Math.min(y1, isFinite(M.sEntry[i]) ? M.sEntry[i] : B[1] - 60)); A = [Math.cos(g) * 0.035 * S, Math.min(ye, B[1] - 8), Math.sin(g) * 0.025 * S]; }
      const c1 = [A[0] + (B[0] - A[0]) * 0.15, A[1] + (B[1] - A[1]) * 0.75 + 0.05 * S, A[2] + (B[2] - A[2]) * 0.15];
      const c2 = [B[0] - (B[0] - A[0]) * 0.25, B[1] - 0.04 * S, B[2] - (B[2] - A[2]) * 0.25];
      out.push({ k: 2, ci: M.ci[i], pts: bez3(A, c1, c2, B, 10), a: p, b: i });
    }
    for (let e = 0; e < M.E; e++) {
      if (M.ek[e]) continue;
      const a = M.es[e], b = M.et[e]; if (hung(a) || hung(b)) continue;
      const A = at(a), B = at(b), dy = B[1] - A[1];
      out.push({ k: 3, ci: M.ci[b], pts: bez3(A, [A[0] * 0.4, A[1] + dy * 0.35, A[2] * 0.4], [B[0] * 0.4, B[1] - dy * 0.35, B[2] * 0.4], B, 8), a: a, b: b });
    }
    return out;
  }
  function heroWood(M, P, fruit) {
    const S = M.hUnit, N = M.N, out = [], top = 0.46 * S;
    const at = function (i) { return [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]; };
    const hung = function (i) { return fruit && M.sc[i] === 3; };
    for (let s = 0; s < 9; s++) {
      const ph0 = s / 9 * Math.PI * 2, pts = new Float32Array(17 * 3);
      for (let k = 0; k <= 16; k++) { const y = (-0.05 + 0.51 * k / 16), tw = ph0 + y * 3.2, rr = 0.045 - 0.02 * (k / 16); pts[k * 3] = Math.cos(tw) * rr * S; pts[k * 3 + 1] = y * S; pts[k * 3 + 2] = Math.sin(tw) * rr * 0.7 * S; }
      out.push({ k: 0, ci: -1, pts: pts, a: -1, b: -1 });
    }
    for (let i = 0; i < N; i++) {
      const g = M.hAng[i];
      if (!M.ty[i]) {
        if (hung(i)) continue;
        const B = at(i), base = [Math.cos(g) * 0.03 * S, -0.04 * S, Math.sin(g) * 0.02 * S];
        out.push({ k: 1, ci: M.ci[i], pts: bez3(base, [base[0] * 3, base[1] - 0.02 * S, base[2] * 3], [B[0] * 0.6, B[1] + 0.05 * S, B[2] * 0.6], B, 10), a: -1, b: i });
        continue;
      }
      if (hung(i)) continue;
      const p = M.hParent[i], B = at(i);
      let A;
      if (p < 0 || !M.ty[p] || hung(p)) { const y0 = (0.22 + hash01(M.D.nodes[i][0], 6) * (0.46 - 0.22)) * S; A = [Math.cos(g) * 0.035 * S, y0, Math.sin(g) * 0.025 * S]; }
      else A = at(p);
      const c1 = [A[0] + (B[0] - A[0]) * 0.15, A[1] + (B[1] - A[1]) * 0.75 + 0.05 * S, A[2] + (B[2] - A[2]) * 0.15];
      const c2 = [B[0] - (B[0] - A[0]) * 0.25, B[1] - 0.04 * S, B[2] - (B[2] - A[2]) * 0.25];
      out.push({ k: 2, ci: M.ci[i], pts: bez3(A, c1, c2, B, 10), a: p, b: i });
    }
    for (let i = 0; i < N; i++) {
      if (!M.ty[i]) continue;
      M.parents[i].forEach(function (q) {
        if (q === M.hParent[i] || !M.ty[q]) return;
        const A = at(q), B = at(i), m = [(A[0] + B[0]) / 2 * 1.15, Math.max(A[1], B[1]) + 0.06 * S, (A[2] + B[2]) / 2 * 1.15];
        out.push({ k: 3, ci: M.ci[i], pts: bez3(A, m, m, B, 8), a: q, b: i });
      });
    }
    return out;
  }

  function lineageOf(M, i) {
    const set = new Set([i]);
    const up = [i], down = [i];
    while (up.length) { const k = up.pop(); M.parents[k].forEach(function (p) { if (!set.has(p)) { set.add(p); up.push(p); } }); }
    const dn = new Set();
    while (down.length) { const k = down.pop(); M.children[k].forEach(function (c) { if (!dn.has(c)) { dn.add(c); set.add(c); down.push(c); } }); }
    return set;
  }

  /* ── Sprites: every glow, corona, flare and disk is painted once here. The frame loop only calls
     drawImage, so no gradient objects are created while the tree moves. ── */
  function mk(s) { const c = document.createElement('canvas'); c.width = c.height = s; return c; }
  function radial(s, stops) { const c = mk(s), g = c.getContext('2d'), h = s / 2, gr = g.createRadialGradient(h, h, 0, h, h, h); stops.forEach(function (st) { gr.addColorStop(st[0], st[1]); }); g.fillStyle = gr; g.fillRect(0, 0, s, s); return c; }
  /* every node is round; a fusion carries a fine inner ring where it used to be a diamond */
  function coreSprite(rgb, ink, ringed) {
    const s = 64, c = mk(s), g = c.getContext('2d'), h = s / 2;
    const gr = g.createRadialGradient(h * 0.72, h * 0.68, 0, h, h, h);
    gr.addColorStop(0, 'rgba(255,255,255,.95)'); gr.addColorStop(0.22, 'rgba(' + ink + ',1)'); gr.addColorStop(0.7, 'rgba(' + rgb + ',1)'); gr.addColorStop(1, 'rgba(' + rgb + ',.82)');
    g.fillStyle = gr; g.beginPath(); g.arc(h, h, h - 1, 0, Math.PI * 2); g.fill();
    if (ringed) { g.strokeStyle = 'rgba(12,8,4,.42)'; g.lineWidth = 3.2; g.beginPath(); g.arc(h, h, h * 0.62, 0, Math.PI * 2); g.stroke(); }
    return c;
  }
  function buildSprites() {
    const S = { glow: [], core: [], ring: [] };
    for (let k = 0; k < 10; k++) {
      S.glow[k] = radial(64, [[0, 'rgba(' + RGB[k] + ',.9)'], [0.16, 'rgba(' + RGB[k] + ',.42)'], [0.45, 'rgba(' + RGB[k] + ',.12)'], [1, 'rgba(' + RGB[k] + ',0)']]);
      S.core[k] = coreSprite(RGB[k], INK[k], false);
      S.ring[k] = coreSprite(RGB[k], INK[k], true);
    }
    S.gold = radial(64, [[0, 'rgba(' + GOLD + ',.95)'], [0.2, 'rgba(' + GOLD + ',.45)'], [1, 'rgba(' + GOLD + ',0)']]);
    /* 4★ Extra: burning dwarf */
    S.dwCorona = radial(128, [[0, 'rgba(232,121,249,.0)'], [0.12, 'rgba(232,121,249,.55)'], [0.4, 'rgba(167,139,250,.26)'], [1, 'rgba(167,139,250,0)']]);
    S.dwBody = radial(64, [[0, 'rgba(255,236,252,1)'], [0.45, 'rgba(240,140,250,1)'], [0.96, 'rgba(167,139,250,.95)'], [1, 'rgba(167,139,250,0)']]);
    S.ember = radial(64, [[0, 'rgba(255,240,252,1)'], [0.6, 'rgba(232,121,249,.35)'], [1, 'rgba(232,121,249,0)']]);
    /* 5★ Ultimate: golden sun with waving flares */
    S.sunCorona = radial(256, [[0, 'rgba(253,230,160,.6)'], [0.3, 'rgba(251,191,36,.34)'], [0.65, 'rgba(236,120,40,.13)'], [1, 'rgba(236,120,40,0)']]);
    S.sunBody = radial(64, [[0, 'rgba(255,248,226,1)'], [0.5, 'rgba(251,191,36,1)'], [0.96, 'rgba(236,130,40,.95)'], [1, 'rgba(236,130,40,0)']]);
    S.flares = (function () {
      const s = 256, c = mk(s), g = c.getContext('2d'), h = s / 2; g.translate(h, h);
      for (let f = 0; f < 8; f++) {
        const a = Math.PI * 2 * f / 8, len = h * (0.78 + 0.22 * ((f * 5) % 3) / 2), cone = Math.PI * 0.075;
        const lg = g.createLinearGradient(0, 0, Math.cos(a) * len, Math.sin(a) * len);
        lg.addColorStop(0, 'rgba(253,230,160,.5)'); lg.addColorStop(0.4, 'rgba(251,191,36,.26)'); lg.addColorStop(1, 'rgba(236,120,40,0)');
        g.fillStyle = lg; g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a - cone) * len, Math.sin(a - cone) * len); g.lineTo(Math.cos(a + cone) * len, Math.sin(a + cone) * len); g.closePath(); g.fill();
      }
      return c;
    })();
    /* 6★ Apex: pulsar */
    S.beams = (function () {
      const s = 256, c = mk(s), g = c.getContext('2d'), h = s / 2; g.translate(h, h);
      for (let b = 0; b < 2; b++) { const a = b * Math.PI, cone = Math.PI * 0.055; const lg = g.createLinearGradient(0, 0, Math.cos(a) * h, Math.sin(a) * h); lg.addColorStop(0, 'rgba(255,255,255,.6)'); lg.addColorStop(0.35, 'rgba(255,240,180,.27)'); lg.addColorStop(1, 'rgba(255,215,0,0)'); g.fillStyle = lg; g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a - cone) * h, Math.sin(a - cone) * h); g.lineTo(Math.cos(a + cone) * h, Math.sin(a + cone) * h); g.closePath(); g.fill(); }
      return c;
    })();
    S.white = radial(128, [[0, 'rgba(255,255,255,.85)'], [0.15, 'rgba(255,255,245,.52)'], [0.4, 'rgba(255,245,210,.22)'], [0.7, 'rgba(255,230,160,.08)'], [1, 'rgba(255,215,0,0)']]);
    S.pulsarCorona = radial(128, [[0, 'rgba(255,215,0,.48)'], [0.35, 'rgba(255,170,0,.22)'], [0.7, 'rgba(255,120,0,.08)'], [1, 'rgba(255,80,0,0)']]);
    /* Unique: black holes, one set per Unique rank */
    S.bh = [];
    [7, 8, 9].forEach(function (k) {
      const rgb = RGB[k], ink = INK[k];
      const halo = radial(256, [[0, 'rgba(0,0,0,.94)'], [0.12, 'rgba(0,0,0,.86)'], [0.3, 'rgba(8,3,16,.55)'], [0.55, 'rgba(26,8,48,.2)'], [0.8, 'rgba(' + rgb + ',.07)'], [1, 'rgba(' + rgb + ',0)']]);
      const arms = (function () {
        const s = 256, c = mk(s), g = c.getContext('2d'), h = s / 2; g.translate(h, h); g.lineCap = 'round';
        for (let a = 0; a < 3; a++) {
          const a0 = Math.PI * 2 * a / 3; g.beginPath();
          for (let j = 0; j <= 28; j++) { const f = j / 28, rr = h * (0.18 + f * 0.74), aa = a0 + f * Math.PI * 1.5; if (!j) g.moveTo(Math.cos(aa) * rr, Math.sin(aa) * rr); else g.lineTo(Math.cos(aa) * rr, Math.sin(aa) * rr); }
          g.strokeStyle = 'rgba(0,0,0,.55)'; g.lineWidth = h * 0.085; g.stroke();
          g.strokeStyle = 'rgba(' + rgb + ',.18)'; g.lineWidth = h * 0.018; g.stroke();
        }
        return c;
      })();
      const disk = (function () {
        const s = 512, c = mk(s), g = c.getContext('2d'), h = s / 2;
        const gr = g.createRadialGradient(h, h, h * 0.3, h, h, h);
        gr.addColorStop(0, 'rgba(255,244,236,0)'); gr.addColorStop(0.035, 'rgba(255,240,230,.96)'); gr.addColorStop(0.16, 'rgba(' + ink + ',.86)'); gr.addColorStop(0.42, 'rgba(' + rgb + ',.48)'); gr.addColorStop(0.75, 'rgba(' + rgb + ',.14)'); gr.addColorStop(1, 'rgba(' + rgb + ',0)');
        g.fillStyle = gr; g.fillRect(0, 0, s, s);
        g.globalCompositeOperation = 'destination-in';
        const lg = g.createLinearGradient(0, 0, s, 0); lg.addColorStop(0, 'rgba(0,0,0,1)'); lg.addColorStop(0.5, 'rgba(0,0,0,.7)'); lg.addColorStop(1, 'rgba(0,0,0,.32)');
        g.fillStyle = lg; g.fillRect(0, 0, s, s);
        return c;
      })();
      const streak = (function () {
        const s = 512, c = mk(s), g = c.getContext('2d'), h = s / 2, r = rng(k * 977);
        g.translate(h, h); g.lineCap = 'round';
        for (let j = 0; j < 150; j++) { const rr = h * (0.33 + r() * 0.6), a0 = r() * Math.PI * 2, len = 0.25 + r() * 1.2; g.beginPath(); g.arc(0, 0, rr, a0, a0 + len); g.strokeStyle = 'rgba(255,236,226,' + (0.05 + r() * 0.2).toFixed(2) + ')'; g.lineWidth = 0.8 + r() * 2.2; g.stroke(); }
        return c;
      })();
      const lens = (function () {
        const s = 512, c = mk(s), g = c.getContext('2d'), h = s / 2;
        const gr = g.createRadialGradient(h, h, h * 0.58, h, h, h * 0.86);
        gr.addColorStop(0, 'rgba(255,244,236,0)'); gr.addColorStop(0.08, 'rgba(255,240,232,.9)'); gr.addColorStop(0.3, 'rgba(' + ink + ',.62)'); gr.addColorStop(0.7, 'rgba(' + rgb + ',.2)'); gr.addColorStop(1, 'rgba(' + rgb + ',0)');
        g.fillStyle = gr; g.fillRect(0, 0, s, s);
        g.globalCompositeOperation = 'destination-in';
        const lg = g.createLinearGradient(0, 0, s, 0); lg.addColorStop(0, 'rgba(0,0,0,1)'); lg.addColorStop(1, 'rgba(0,0,0,.42)');
        g.fillStyle = lg; g.fillRect(0, 0, s, s);
        return c;
      })();
      S.bh.push({ halo: halo, arms: arms, disk: disk, streak: streak, lens: lens });
    });
    return S;
  }

  class Explorer extends Lite {
    constructor(p) {
      super(p);
      const roomy = typeof window !== 'undefined' && window.innerWidth >= 1200;
      this.state = {
        ready: false, failed: false, q: '', resOpen: false, active: 0, sel: -1, person: -1,
        mode: 'orbit', labels: 1, lens: roomy, auto: true, meter: !!p.debug || (typeof location !== 'undefined' && /[?&]debug=frames/.test(location.search)), spread: 100,
        shape: p.shape === 'hero' ? 'hero' : 'live', uni: p.uniques === 'layout' ? 'layout' : 'fruit',
        filt: {}, sfilt: {}, wood: true, graft: true, coll: [], collOpen: false, copied: '', announce: ''
      };
      this.M = null; this.S = null; this.ctx = null; this.raf = 0; this.t = 0; this.last = 0;
      this.cam = { tx: 0, ty: 0, tz: 0, d: 700, yaw: 0, pitch: 0.06 };
      this.keys = {}; this.drag = null; this.pointers = new Map(); this.hover = -1; this.mx = -1; this.my = -1;
      this.flight = null; this.lastInput = 0; this.q2 = 2; this.dprEff = 1; this.ivEma = 16; this.costEma = 3; this.qTimer = 0;
      this.hoverPreview = null; this.visible = true; this.openAt = 0; this.tipOn = false; this.meterAt = 0;
      this.lastClick = { t: 0, i: -1 };
      this.rootRef = (el) => { this.root = el; };
      this.cvRef = (el) => { this.canvas = el; };
      this.qRef = (el) => { this.qEl = el; };
      this.tipRef = (el) => { this.tipEl = el; };
      this.tipNameRef = (el) => { this.tipName = el; };
      this.tipMetaRef = (el) => { this.tipMeta = el; };
      this.altRef = (el) => { this.altEl = el; };
      this.meterRef = (el) => { this.meterEl = el; };
      this.loop = (t) => this.frame(t);
    }

    componentDidMount() {
      this.reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (this.reduced) this.setState({ auto: false });
      this.inline = this.props.inline !== false;
      if (!this.inline) { this.prevOverflow = document.documentElement.style.overflow; document.documentElement.style.overflow = 'hidden'; }
      this.S = buildSprites();
      this.load();
      const c = this.canvas; if (!c) return;
      this.ctx = c.getContext('2d', { alpha: true });
      this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(this.root);
      this.io = new IntersectionObserver((es) => { this.visible = es[0].isIntersecting; if (this.visible) this.kick(); }, { threshold: 0 }); this.io.observe(this.root);
      this.onVis = () => { if (!document.hidden) { this.last = 0; this.kick(); } }; document.addEventListener('visibilitychange', this.onVis);
      this.onWheel = (e) => { e.preventDefault(); this.input(); const k = Math.exp(Math.max(-60, Math.min(60, e.deltaY)) * 0.0022); if (this.state.mode === 'fly') this.move(0, 0, -(k - 1) * 420); else this.cam.d = Math.max(14, Math.min(1900, this.cam.d * k)); this.kick(); };
      this.onDown = (e) => {
        this.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
        try { c.setPointerCapture(e.pointerId); } catch (err) {}
        if (this.pointers.size === 2) { const p = Array.from(this.pointers.values()); this.pinch = { d: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y), camD: this.cam.d }; this.drag = null; return; }
        this.drag = { x: e.clientX, y: e.clientY, yaw: this.cam.yaw, pitch: this.cam.pitch, moved: false, tx: this.cam.tx, ty: this.cam.ty, tz: this.cam.tz };
        this.flight = null; this.input();
      };
      this.onMove = (e) => {
        const r = c.getBoundingClientRect(); this.mx = e.clientX - r.left; this.my = e.clientY - r.top;
        if (this.pointers.has(e.pointerId)) this.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (this.pinch && this.pointers.size === 2) {
          const p = Array.from(this.pointers.values()), d = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y);
          this.cam.d = Math.max(14, Math.min(1900, this.pinch.camD * this.pinch.d / Math.max(20, d))); this.input(); this.kick(); return;
        }
        if (this.drag) {
          const dx = e.clientX - this.drag.x, dy = e.clientY - this.drag.y;
          if (Math.abs(dx) + Math.abs(dy) > 4) { this.drag.moved = true; c.dataset.drag = 'true'; }
          if (this.drag.moved) {
            if (this.state.mode === 'fly') {
              /* look around: keep the eye fixed, turn the head */
              const eye = this.eye();
              this.cam.yaw = this.drag.yaw + dx * 0.0042; this.cam.pitch = Math.max(-1.35, Math.min(1.35, this.drag.pitch - dy * 0.0036));
              const f = this.fwd(); this.cam.tx = eye[0] + f[0] * this.cam.d; this.cam.ty = eye[1] + f[1] * this.cam.d; this.cam.tz = eye[2] + f[2] * this.cam.d;
            } else {
              /* as the previous tree turned: dragging right carries the front to the left, dragging down pulls it down */
              this.cam.yaw = this.drag.yaw - dx * 0.0058; this.cam.pitch = Math.max(-1.35, Math.min(1.35, this.drag.pitch - dy * 0.0042));
            }
            this.input();
          }
        }
        this.kick();
      };
      this.onUp = (e) => {
        this.pointers.delete(e.pointerId);
        if (this.pinch) { if (this.pointers.size < 2) this.pinch = null; this.drag = null; c.dataset.drag = 'false'; return; }
        const d = this.drag; this.drag = null; c.dataset.drag = 'false';
        if (d && !d.moved) {
          const now = performance.now(), i = this.hover;
          if (i >= 0 && this.lastClick.i === i && now - this.lastClick.t < 320) this.flyTo(i);
          else if (i >= 0) this.select(i, false);
          else if (this.state.sel >= 0 || this.state.person >= 0) this.clearSel();
          this.lastClick = { t: now, i: i };
        }
        this.kick();
      };
      this.onLeave = () => { this.mx = -1; this.my = -1; this.kick(); };
      c.addEventListener('wheel', this.onWheel, { passive: false });
      c.addEventListener('pointerdown', this.onDown); c.addEventListener('pointermove', this.onMove); c.addEventListener('pointerup', this.onUp); c.addEventListener('pointercancel', this.onUp); c.addEventListener('pointerleave', this.onLeave);
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { this.lw = null; this.kick(); });
      this.resize();
      if (this.state.lens && this.W < 1200) this.setState({ lens: false });
      if (!this.inline) setTimeout(() => { try { c.focus({ preventScroll: true }); } catch (e) {} }, 60);
    }
    componentWillUnmount() {
      cancelAnimationFrame(this.raf); this.raf = 0;
      if (this.ro) this.ro.disconnect(); if (this.io) this.io.disconnect();
      document.removeEventListener('visibilitychange', this.onVis);
      const c = this.canvas;
      if (c) { c.removeEventListener('wheel', this.onWheel); c.removeEventListener('pointerdown', this.onDown); c.removeEventListener('pointermove', this.onMove); c.removeEventListener('pointerup', this.onUp); c.removeEventListener('pointercancel', this.onUp); c.removeEventListener('pointerleave', this.onLeave); }
      if (!this.inline) document.documentElement.style.overflow = this.prevOverflow || '';
      clearTimeout(this.copyT); clearTimeout(this.reT);
    }
    load() {
      this.setState({ failed: false });
      fieldData().then((D) => {
        this.M = buildModel(D);
        holderNames = D.holders;
        this.av = avatarSheet(D.holders); this.av.onLoad = () => this.kick();
        this.M.woodL = heroWood(this.M, this.M.PS.hero.layout, false); this.M.woodF = heroWood(this.M, this.M.PS.hero.fruit, true);
        this.M.lwoodL = liveWood(this.M, this.M.PS.live.layout, false); this.M.lwoodF = liveWood(this.M, this.M.PS.live.fruit, true);
        this.shM = null; this.stepShapes(0);
        this.alpha = new Float32Array(this.M.N).fill(1); this.target = new Float32Array(this.M.N).fill(1);
        this.cs = { x: new Float32Array(this.M.N + this.M.G), y: new Float32Array(this.M.N + this.M.G), z: new Float32Array(this.M.N + this.M.G) };
        this.sx = new Float32Array(this.M.N); this.sy = new Float32Array(this.M.N); this.sr = new Float32Array(this.M.N); this.sa = new Float32Array(this.M.N);
        this.order = []; this.buckets = []; for (let b = 0; b < 60; b++) this.buckets.push([]);
        this.stars = (function () { const r = rng(4242), out = []; for (let i = 0; i < 760; i++) { const u = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - u * u); out.push([s * Math.cos(a), u, s * Math.sin(a), r()]); } return out; })();
        this.overview(true);
        this.openAt = performance.now();
        this.setState({ ready: true });
        const f = this.props.startFocus; if (f) { const i = this.M.D.nodes.findIndex((n) => n[0] === f); if (i >= 0) setTimeout(() => this.select(i, true), 400); }
        this.recompute(); this.kick();
      }).catch(() => this.setState({ failed: true }));
    }
    componentDidUpdate() { this.recompute(); this.kick(); }

    /* ── camera ── */
    fwd() { const c = this.cam, cp = Math.cos(c.pitch); return [Math.sin(c.yaw) * cp, Math.sin(c.pitch), Math.cos(c.yaw) * cp]; }
    eye() { const f = this.fwd(), c = this.cam; return [c.tx - f[0] * c.d, c.ty - f[1] * c.d, c.tz - f[2] * c.d]; }
    move(dx, dy, dz) { /* dx right, dy world up, dz forward */ const c = this.cam, f = this.fwd(), rx = Math.cos(c.yaw), rz = -Math.sin(c.yaw); c.tx += rx * dx + f[0] * dz; c.ty += dy + f[1] * dz; c.tz += rz * dx + f[2] * dz; }
    input() { this.lastInput = performance.now(); }
    focal() { return Math.min(this.H, this.W * 1.4) * 0.92; }
    overview(instant) {
      if (!this.M) return;
      const M = this.M, F = this.focal(), fit = Math.min(this.W * (this.W < 760 ? 0.4 : 0.47), this.H * 0.43);
      const c = this.cen || M.bL.c, R = this.Rb || M.bL.R;
      const to = { tx: c[0], ty: c[1] + 8, tz: c[2], d: Math.max(300, F * R * 1.04 / fit), yaw: 0.0, pitch: 0.06 };
      this.go(to, instant);
    }
    go(to, instant) {
      if (instant || this.reduced) { Object.assign(this.cam, to); this.flight = null; this.kick(); return; }
      const c = this.cam; let dy = to.yaw - c.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
      const dist = Math.hypot(to.tx - c.tx, to.ty - c.ty, to.tz - c.tz) + Math.abs(to.d - c.d);
      this.flight = { t0: performance.now(), dur: Math.min(1700, 700 + dist * 0.9), from: Object.assign({}, c), to: Object.assign({}, to, { yaw: c.yaw + dy }) };
      this.kick();
    }
    flyTo(i, close) {
      const M = this.M; if (!M) return;
      const r = M.rw[i], F = this.focal(), want = close ? (M.sc[i] === 3 ? 74 : 46) : (M.sc[i] === 3 ? 30 : 20);
      const d = Math.max(18, Math.min(900, r * F / want));
      const p = this.pos(i);
      this.go({ tx: p[0], ty: p[1], tz: p[2], d: d, yaw: this.cam.yaw, pitch: Math.max(-0.5, Math.min(0.5, this.cam.pitch)) });
      if (this.state.sel !== i) this.select(i, false);
    }
    frameSet(list) {
      if (!list.length) return;
      let x = 0, y = 0, z = 0; list.forEach((i) => { const p = this.pos(i); x += p[0]; y += p[1]; z += p[2]; });
      x /= list.length; y /= list.length; z /= list.length;
      let rr = 0; list.forEach((i) => { const p = this.pos(i); rr = Math.max(rr, Math.hypot(p[0] - x, p[1] - y, p[2] - z)); });
      const F = this.focal(), fit = Math.min(this.W * 0.3, this.H * 0.32);
      this.go({ tx: x, ty: y, tz: z, d: Math.max(120, F * (rr + 40) / fit), yaw: this.cam.yaw, pitch: this.cam.pitch });
    }
    pos(i) { const M = this.M, k = this.state.spread / 100, c = this.cen; return [c[0] + (M.P[i * 3] - c[0]) * k, c[1] + (M.P[i * 3 + 1] - c[1]) * k, c[2] + (M.P[i * 3 + 2] - c[2]) * k]; }
    toAltitude(y) {
      const M = this.M; if (!M) return;
      const F = this.focal(), c = this.cen;
      this.go({ tx: c[0], ty: y, tz: c[2], d: Math.max(160, F * 260 / Math.min(this.W * 0.6, this.H)), yaw: this.cam.yaw, pitch: 0.02 });
    }

    /* ── shapes: live layout and hero tree; Unique placement: layout default or fruit ── */
    updateP() {
      const M = this.M, a = easeInOut(this.shM), u = easeInOut(this.unM), P = M.P, n3 = M.N * 3;
      const L0 = M.PS.live.layout, L1 = M.PS.live.fruit, H0 = M.PS.hero.layout, H1 = M.PS.hero.fruit;
      for (let j = 0; j < n3; j++) { const l = L0[j] + (L1[j] - L0[j]) * u, h = H0[j] + (H1[j] - H0[j]) * u; P[j] = l + (h - l) * a; }
      const cL = M.bL.c, cH = M.bH.c;
      this.cen = [cL[0] + (cH[0] - cL[0]) * a, cL[1] + (cH[1] - cL[1]) * a, cL[2] + (cH[2] - cL[2]) * a];
      this.Rb = M.bL.R + (M.bH.R - M.bL.R) * a; this.shE = a; this.unE = u;
    }
    stepShapes(dt) {
      const s = this.state, shT = s.shape === 'hero' ? 1 : 0, unT = s.uni === 'fruit' ? 1 : 0;
      if (this.shM == null) { this.shM = shT; this.unM = unT; this.updateP(); return false; }
      if (this.shM === shT && this.unM === unT) return false;
      const st = this.reduced ? 1 : dt / 1.1;
      this.shM = this.shM < shT ? Math.min(shT, this.shM + st) : Math.max(shT, this.shM - st);
      this.unM = this.unM < unT ? Math.min(unT, this.unM + st) : Math.max(unT, this.unM - st);
      this.updateP(); return true;
    }

    /* ── selection and filters ── */
    select(i, fly) {
      const n = this.M.D.nodes[i];
      this.setState({ sel: i, person: -1, resOpen: false, announce: n[1] + ', ' + wordFor(this.M.br[i], this.M.rk[i]) + ', selected' });
      if (fly) this.flyTo(i);
    }
    clearSel() { this.setState({ sel: -1, person: -1 }); }
    /* Fly to a named skill picked at random, as the previous tree's button did. Only capabilities
       with a public holder are in the draw (the field carries no one else), and only those the
       current filters show. */
    random() {
      const M = this.M; if (!M) return;
      const pool = [];
      for (let i = 0; i < M.N; i++) if (M.hd[i] >= 0 && this.target[i] >= 0.5 && i !== this.state.sel) pool.push(i);
      if (!pool.length) return;
      const i = pool[Math.floor(Math.random() * pool.length)];
      this.input(); this.select(i, false); this.flyTo(i, true);
    }
    selectPerson(h) {
      const list = this.M.holderNodes[h];
      this.setState({ person: h, sel: -1, resOpen: false, q: '', announce: '@' + this.M.D.holders[h] + ', ' + list.length + ' skills lit' });
      this.frameSet(list);
    }
    matches(q) {
      const M = this.M; if (!M || !q) return null;
      const s = q.toLowerCase().trim(); if (!s) return null;
      if (s[0] === '@') { const h = s.slice(1); return { people: M.D.holders.map((x, k) => k).filter((k) => M.D.holders[k].toLowerCase().indexOf(h) >= 0), nodes: [] }; }
      const term = s[0] === '/' ? s.slice(1) : s, idOnly = s[0] === '/';
      const toks = term.split(/\s+/).filter(Boolean);
      const scored = [];
      for (let i = 0; i < M.N; i++) {
        const hay = idOnly ? M.D.nodes[i][0] : M.search[i];
        if (!toks.every((t) => hay.indexOf(t) >= 0)) continue;
        const nm = M.D.nodes[i][1].toLowerCase();
        const sc = (nm.indexOf(term) === 0 ? 30 : nm.indexOf(term) >= 0 ? 18 : 0) + M.rk[i] * 2 + (M.sc[i] === 3 ? 2 : 0);
        scored.push([i, sc]);
      }
      scored.sort((a, b) => b[1] - a[1]);
      return { people: [], nodes: scored.map((x) => x[0]) };
    }
    passes(i, filt, sfilt) {
      const M = this.M, fk = Object.keys(filt).filter((k) => filt[k]), sk = Object.keys(sfilt).filter((k) => sfilt[k]);
      if (fk.length) { const r = M.rk[i], key = r <= 1 ? 'r01' : r <= 3 ? 'r' + r : (M.sc[i] === 3 ? 'u' : 's') + r; if (!filt[key]) return false; }
      if (sk.length && !sfilt[M.sc[i]]) return false;
      return true;
    }
    recompute() {
      const M = this.M; if (!M || !this.target) return;
      const s = this.state, T = this.target;
      const pv = this.hoverPreview;
      const filt = pv && pv.kind === 'r' ? (function () { const o = {}; o[pv.key] = true; return o; })() : s.filt;
      const sfilt = pv && pv.kind === 's' ? (function () { const o = {}; o[pv.key] = true; return o; })() : s.sfilt;
      const lin = s.sel >= 0 ? (this.linFor === s.sel ? this.lin : (this.lin = lineageOf(M, s.sel), this.linFor = s.sel, this.lin)) : null;
      const pset = s.person >= 0 ? new Set(M.holderNodes[s.person]) : null;
      const m = s.sel < 0 && s.person < 0 ? this.matches(s.q) : null;
      const mset = m && m.nodes.length ? new Set(m.nodes) : (m && m.people.length ? new Set([].concat.apply([], m.people.map((h) => M.holderNodes[h]))) : null);
      let any = false;
      for (let i = 0; i < M.N; i++) {
        let v = this.passes(i, filt, sfilt) ? 1 : 0.07;
        if (lin && !lin.has(i)) v = Math.min(v, 0.14);
        if (pset && !pset.has(i)) v = Math.min(v, 0.1);
        if (mset && !mset.has(i)) v = Math.min(v, 0.1);
        if (m && !mset) v = Math.min(v, 0.1);
        T[i] = v; if (v < 1) any = true;
      }
      this.dimmed = any; this.focusSet = lin || pset || mset; this.targetRev = (this.targetRev || 0) + 1;
    }

    /* ── frame ── */
    kick() { if (!this.raf && this.M && this.ctx) this.raf = requestAnimationFrame(this.loop); }
    resize() {
      const c = this.canvas; if (!c || !this.root) return;
      const r = this.root.getBoundingClientRect();
      this.W = Math.max(1, r.width); this.H = Math.max(1, r.height);
      this.base = Math.min(window.devicePixelRatio || 1, 2);
      this.applyDpr(true);
      this.kick();
    }
    applyDpr(force) {
      const moving = this.moving;
      let d = this.q2 === 2 ? this.base : this.q2 === 1 ? Math.min(this.base, 1.25) : Math.min(this.base, 1) * 0.75;
      if (moving && this.q2 === 2) d = Math.min(d, 1.25);
      if (!force && Math.abs(d - this.dprEff) < 0.01) return;
      this.dprEff = d; const c = this.canvas;
      c.width = Math.round(this.W * d); c.height = Math.round(this.H * d);
    }
    stepCamera(now, dt) {
      const c = this.cam, K = this.keys;
      let moving = false;
      if (this.flight) {
        const f = this.flight, k = clamp01((now - f.t0) / f.dur), e = easeInOut(k);
        ['tx', 'ty', 'tz', 'yaw', 'pitch'].forEach((p) => { c[p] = f.from[p] + (f.to[p] - f.from[p]) * e; });
        c.d = Math.exp(Math.log(f.from.d) + (Math.log(f.to.d) - Math.log(f.from.d)) * e);
        if (k >= 1) this.flight = null; moving = true;
      }
      const sp = (K.shift ? 2.6 : 1) * (this.state.mode === 'fly' ? 150 : Math.max(70, c.d * 0.85)) * dt;
      let mx = 0, my = 0, mz = 0;
      if (K.w) mz += sp; if (K.s) mz -= sp; if (K.a) mx -= sp; if (K.d) mx += sp; if (K.e) my += sp; if (K.q) my -= sp;
      if (mx || my || mz) { this.flight = null; if (this.state.mode === 'orbit' && !mx && !my) c.d = Math.max(14, Math.min(1900, c.d - mz)); else this.move(mx, my, mz); moving = true; this.input(); }
      const turn = 1.25 * dt;
      if (K.arrowleft) { c.yaw -= turn; moving = true; } if (K.arrowright) { c.yaw += turn; moving = true; }
      if (K.arrowup) { c.pitch = Math.min(1.35, c.pitch + turn * 0.8); moving = true; } if (K.arrowdown) { c.pitch = Math.max(-1.35, c.pitch - turn * 0.8); moving = true; }
      if ((K.arrowleft || K.arrowright || K.arrowup || K.arrowdown)) this.input();
      const idle = now - this.lastInput > 2600 && !this.drag && !this.flight;
      if (this.state.auto && !this.reduced && idle && this.state.mode === 'orbit') c.yaw += dt * 0.055;
      if (this.drag && this.drag.moved) moving = true;
      if (now - this.lastInput < 160) moving = true;
      this.moving = moving;
    }
    manageQuality(now, iv) {
      this.ivEma = this.ivEma * 0.92 + iv * 0.08;
      if (now - this.qTimer < 1400) return;
      if (this.ivEma > 26 && this.q2 > 0) { this.q2--; this.qTimer = now; this.applyDpr(true); }
      else if (this.ivEma < 18.5 && this.costEma < 7 && this.q2 < 2 && now - this.qTimer > 5000) { this.q2++; this.qTimer = now; this.applyDpr(true); }
    }
    frame(now) {
      this.raf = 0;
      const M = this.M, ctx = this.ctx; if (!M || !ctx || !this.W) return;
      const t0 = performance.now();
      const iv = this.last ? Math.min(250, now - this.last) : 16.7;
      const dt = Math.min(0.05, iv / 1000); this.last = now;
      if (!this.reduced) this.t += dt;
      const reshaping = this.stepShapes(dt);
      this.stepCamera(now, dt);
      this.manageQuality(now, iv);
      this.applyDpr(false);
      const W = this.W, H = this.H, F = this.focal(), t = this.t, S = this.S, s0 = this.state;
      const mix = this.reduced ? 1 : easeOut(clamp01((now - this.openAt) / 1500));
      const k = this.state.spread / 100;
      /* node alphas ease toward their filter targets */
      let settling = reshaping;
      for (let i = 0; i < M.N; i++) { const a = this.alpha[i], b = this.target[i]; if (Math.abs(a - b) > 0.004) { this.alpha[i] = this.reduced ? b : a + (b - a) * 0.16; settling = true; } }
      /* hover: the node under the pointer, its prerequisites and what builds on it stay lit; the
         rest falls back. Marks are rewritten only when the hovered node changes. */
      /* a node the filters have hidden is neither lit nor picked, even with the pointer still on it */
      if (this.hover >= 0 && this.target[this.hover] < 0.5) { this.hover = -1; this.tipFor = -2; if (this.canvas) this.canvas.dataset.hover = 'false'; }
      const hv = this.hover >= 0 && !this.drag && !this.pinch ? this.hover : -1;
      if (hv >= 0 && hv !== this.hoverLit) {
        const mark = this.hmark || (this.hmark = new Uint8Array(M.N)); mark.fill(0); mark[hv] = 2;
        /* only what the filters show can be lit: a hidden node stays hidden, with no link and no label */
        const T = this.target, up = M.parents[hv], dn = M.children[hv];
        for (let j = 0; j < up.length; j++) if (T[up[j]] >= 0.5) mark[up[j]] = 1;
        for (let j = 0; j < dn.length; j++) if (T[dn[j]] >= 0.5) mark[dn[j]] = 1;
        this.hoverLit = hv; this.hoverT = this.targetRev || 0;
      } else if (hv >= 0 && this.hoverT !== (this.targetRev || 0)) this.hoverLit = -2; /* filters changed under the pointer: rebuild next frame */
      const heT = hv >= 0 ? 1 : 0;
      this.hoverE = this.reduced ? heT : (this.hoverE || 0) + (heT - (this.hoverE || 0)) * 0.22;
      if (Math.abs(heT - this.hoverE) > 0.01) settling = true; else { this.hoverE = heT; if (!heT) this.hoverLit = -1; }
      const he = this.hoverLit >= 0 ? this.hoverE : 0, hmark = this.hmark;
      ctx.setTransform(this.dprEff, 0, 0, this.dprEff, 0, 0);
      ctx.clearRect(0, 0, W, H);
      const c = this.cam, cyw = Math.cos(c.yaw), syw = Math.sin(c.yaw), cp = Math.cos(c.pitch), sp = Math.sin(c.pitch);
      const eye = this.eye(), ex = eye[0], ey = eye[1], ez = eye[2];
      const wide = W > 760, offT = (wide && s0.lens ? 134 : 0) - (wide && (s0.sel >= 0 || s0.person >= 0) ? 190 : 0);
      this.offX = this.offX == null ? offT : this.offX + (offT - this.offX) * (this.reduced ? 1 : 0.12);
      if (Math.abs(offT - this.offX) > 0.5) settling = true;
      const offYT = !wide && (s0.lens || s0.sel >= 0 || s0.person >= 0) ? -H * 0.24 : 0;
      this.offY = this.offY == null ? offYT : this.offY + (offYT - this.offY) * (this.reduced ? 1 : 0.12);
      if (Math.abs(offYT - this.offY) > 0.5) settling = true;
      const hx = W / 2 + this.offX, hy = H / 2 + this.offY;
      this.hx = hx;
      /* camera-space positions for nodes and armature ghosts */
      const cs = this.cs, cen = this.cen;
      this.tf = { ex: ex, ey: ey, ez: ez, cyw: cyw, syw: syw, cp: cp, sp: sp, k: k, mix: mix, cen: cen, F: F, hx: hx, hy: hy };
      const N = M.N, tot = N + M.G;
      for (let j = 0; j < tot; j++) {
        const src = j < N ? M.P : M.GP, o = (j < N ? j : j - N) * 3;
        const px = cen[0] + (src[o] - cen[0]) * k, py = cen[1] + (src[o + 1] - cen[1]) * k, pz = cen[2] + (src[o + 2] - cen[2]) * k * mix;
        const dx = px - ex, dy = py - ey, dz = pz - ez;
        const x1 = dx * cyw - dz * syw, z1 = dx * syw + dz * cyw;
        cs.x[j] = x1; cs.y[j] = dy * cp - z1 * sp; cs.z[j] = dy * sp + z1 * cp;
      }
      const fogFar = Math.max(1100, c.d * 2.2);
      /* Black holes bend what lies behind them: stars, nodes and wood. A Unique Ultimate does so
         at any distance; a 4★ Unique only on close approach, so the field stays calm around the
         thirty-odd of them. Each lens is {x, y, z, R, re (Einstein radius), reach}. */
      const lensSet = this.lenses || (this.lenses = []); lensSet.length = 0;
      const ghosts = this.ghosts || (this.ghosts = []); ghosts.length = 0;
      for (let i = 0; i < N; i++) {
        const z = cs.z[i];
        if (z <= NEAR) { this.sr[i] = 0; continue; }
        const sx = hx + cs.x[i] * F / z, sy = hy - cs.y[i] * F / z, r = M.rw[i] * F / z;
        this.sx[i] = sx; this.sy[i] = sy; this.sr[i] = r;
        const fog = Math.max(0.24, Math.min(1, 1.18 - z / fogFar)), nf = clamp01((z - NEAR) / (NEAR * 4));
        this.sa[i] = he > 0 ? (hmark[i] ? Math.max(this.alpha[i] * fog, 0.85 * he) * nf : this.alpha[i] * fog * nf * (1 - 0.76 * he)) : this.alpha[i] * fog * nf;
        if (M.sc[i] === 3 && this.sa[i] > 0.05 && lensSet.length < 4) {
          const deep = ci8(M.ci[i]), R = Math.min(r, 230);
          if ((deep ? R > 2.4 : R > 18) && sx > -R * 8 && sx < W + R * 8 && sy > -R * 8 && sy < H + R * 8) {
            const re = deep ? Math.max(R * 2.5, 16) : R * 1.7;
            lensSet.push({ i: i, x: sx, y: sy, z: z, R: R, re: re, reach: re * (deep ? 5.5 : 4), deep: deep, a: this.sa[i] });
          }
        }
      }
      /* nodes behind a lens slide outward along its radius and swell a little; close ones also
         throw a small inverted image on the far side of the ring */
      if (lensSet.length) {
        for (let n = 0; n < lensSet.length; n++) {
          const L = lensSet[n];
          for (let j = 0; j < N; j++) {
            if (j === L.i || this.sr[j] <= 0 || cs.z[j] <= L.z + 0.5) continue;
            const dx = this.sx[j] - L.x, dy = this.sy[j] - L.y, d = Math.hypot(dx, dy);
            if (d >= L.reach || d < 0.5) continue;
            const f = 1 - (d / L.reach) * (d / L.reach), root = Math.sqrt(d * d + 4 * L.re * L.re), nd = d + ((d + root) / 2 - d) * f * f;
            this.sx[j] = L.x + dx / d * nd; this.sy[j] = L.y + dy / d * nd;
            this.sr[j] *= Math.min(1.45, nd / d);
            if (L.deep && this.q2 >= 1 && d < L.re * 2.4) {
              const gm = (root - d) / 2;
              if (gm > L.R * 1.3) ghosts.push([L.x - dx / d * gm, L.y - dy / d * gm, Math.max(1, this.sr[j] * 0.55 * gm / L.re), M.ci[j], this.sa[j] * L.a * 0.6 * gm / L.re]);
            }
          }
        }
      }
      this.drawStars(ctx, cyw, syw, cp, sp, F, hx, hy, lensSet);
      this.drawEdges(ctx, F, hx, hy, mix, t);
      for (let n = 0; n < ghosts.length; n++) { const g = ghosts[n], gr = g[2] * 2.6; ctx.globalAlpha = Math.min(1, g[4]); ctx.drawImage(S.glow[g[3]], g[0] - gr, g[1] - gr, gr * 2, gr * 2); }
      /* nodes far to near */
      const order = this.order; order.length = 0;
      for (let i = 0; i < N; i++) { const r = this.sr[i]; if (r <= 0) continue; const sx = this.sx[i], sy = this.sy[i], m = r * (M.sc[i] === 3 ? 9 : 6) + 4; if (sx < -m || sx > W + m || sy < -m || sy > H + m) continue; order.push(i); }
      order.sort((a, b) => cs.z[b] - cs.z[a]);
      const q = this.q2;
      for (let n = 0; n < order.length; n++) {
        const i = order[n], a = this.sa[i]; if (a < 0.01) continue;
        const x = this.sx[i], y = this.sy[i], ph = M.ph[i];
        const ci = M.ci[i];
        let r = this.sr[i];
        if (M.sc[i] === 3) { this.drawHole(ctx, x, y, Math.min(r, 230), a, t, ph, ci - 7, q); continue; }
        r = Math.min(r, 54);
        if (r < 1.1) { ctx.globalAlpha = a * 0.9; ctx.fillStyle = 'rgb(' + INK[ci] + ')'; ctx.fillRect(x - 1, y - 1, 2, 2); continue; }
        if (ci === 4 && M.sc[i] === 2) this.drawDwarf(ctx, x, y, r, a, t, ph);
        else if (ci === 5) this.drawSun(ctx, x, y, r, a, t, ph, q);
        else if (ci === 6) this.drawPulsar(ctx, x, y, r, a, t, ph);
        else if (M.rk[i] === 0 && M.hd[i] < 0) { ctx.globalAlpha = a * 0.75; ctx.strokeStyle = 'rgb(' + INK[0] + ')'; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(x, y, Math.max(1.6, r * 0.8), 0, Math.PI * 2); ctx.stroke(); }
        else {
          if (r > 1.8) { ctx.globalAlpha = a * (ci <= 1 ? 0.28 : 0.55); const g = r * 3.4; ctx.drawImage(S.glow[ci], x - g, y - g, g * 2, g * 2); }
          ctx.globalAlpha = a; ctx.drawImage(M.sc[i] === 1 ? S.ring[ci] : S.core[ci], x - r, y - r, r * 2, r * 2);
        }
        if (mix < 1) { ctx.globalAlpha = (1 - mix) * a; const g = r * 3; ctx.drawImage(S.gold, x - g, y - g, g * 2, g * 2); }
      }
      /* Lite tier (slow frames, most phones): the extra field and mirror images are skipped, so the
         hole darkens its whole neighbourhood instead, over nodes in front of it too, and is then
         drawn again on top. Two sprite draws and one hole. */
      if (q < 1) {
        for (let n = 0; n < lensSet.length; n++) {
          const L = lensSet[n]; if (!L.deep) continue;
          const wide = Math.min(Math.max(L.R * 9, 70), Math.max(W, H) * 0.9);
          const halo = (S.bh[M.ci[L.i] - 7] || S.bh[1]).halo;
          ctx.globalAlpha = Math.min(1, L.a * 1.15); ctx.drawImage(halo, L.x - wide, L.y - wide, wide * 2, wide * 2);
          ctx.globalAlpha = L.a * 0.8; ctx.drawImage(halo, L.x - wide * 0.6, L.y - wide * 0.6, wide * 1.2, wide * 1.2);
          this.drawHole(ctx, L.x, L.y, L.R, L.a, t, M.ph[L.i], M.ci[L.i] - 7, q);
        }
      }
      ctx.globalAlpha = 1;
      this.pickHover();
      this.drawLabels(ctx, W, H);
      this.drawSelection(ctx, W, H, t, now);
      this.hud(now);
      const cost = performance.now() - t0; this.costEma = this.costEma * 0.9 + cost * 0.1;
      this.frameCost = cost;
      const animate = !this.reduced && this.visible && !document.hidden;
      if (animate || this.flight || this.moving || settling || mix < 1 || Object.keys(this.keys).some((x) => this.keys[x])) this.raf = requestAnimationFrame(this.loop);
    }
    drawStars(ctx, cyw, syw, cp, sp, F, hx, hy, lens) {
      const st = this.stars, W = this.W, H = this.H, nl = lens.length;
      const arcs = this.arcs || (this.arcs = []); arcs.length = 0;
      for (let band = 0; band < 3; band++) {
        ctx.fillStyle = band === 0 ? 'rgba(236,228,214,.28)' : band === 1 ? 'rgba(236,228,214,.5)' : 'rgba(250,244,232,.8)';
        ctx.beginPath();
        for (let j = band; j < st.length; j += 3) {
          const s = st[j], x1 = s[0] * cyw - s[2] * syw, z1 = s[0] * syw + s[2] * cyw, y2 = s[1] * cp - z1 * sp, z2 = s[1] * sp + z1 * cp;
          if (z2 <= 0.05) continue;
          let x = hx + x1 * F / z2, y = hy - y2 * F / z2;
          if (x < 0 || x > W || y < 0 || y > H) continue;
          let streak = false;
          for (let n = 0; n < nl; n++) {
            const L = lens[n], dx = x - L.x, dy = y - L.y, d = Math.hypot(dx, dy);
            if (d >= L.reach || d < 0.5) continue;
            const f = 1 - (d / L.reach) * (d / L.reach), root = Math.sqrt(d * d + 4 * L.re * L.re), nd = d + ((d + root) / 2 - d) * f * f;
            if (L.deep && d < L.re * 2.6) {
              /* near the ring a star smears along it; its mirror image sits inside the ring */
              const ang = Math.atan2(dy, dx), len = Math.min(L.re * 0.9, 1.5 * nd / d), gm = (root - d) / 2;
              arcs.push(L.x, L.y, nd, ang, len / (2 * nd), band);
              if (gm > L.R * 1.28) arcs.push(L.x, L.y, gm, ang + Math.PI, Math.min(0.5, len / (2 * gm)), 0);
              streak = true; break;
            }
            x = L.x + dx / d * nd; y = L.y + dy / d * nd;
          }
          if (streak) continue;
          const z = band === 2 ? 1.6 : 1.1; ctx.rect(x, y, z, z);
        }
        ctx.fill();
      }
      /* Faint background light that only a deep lens magnifies into view: a second, denser field
         drawn solely inside the lens's reach, so the ring has something to smear. */
      if (this.q2 >= 1) {
        let deep = false; for (let n = 0; n < nl; n++) if (lens[n].deep) deep = true;
        if (deep) {
          const dust = this.dust || (this.dust = (function () { const r = rng(9091), out = new Float32Array(3400 * 3); for (let i = 0; i < 3400; i++) { const u = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - u * u); out[i * 3] = s * Math.cos(a); out[i * 3 + 1] = u; out[i * 3 + 2] = s * Math.sin(a); } return out; })());
          ctx.fillStyle = 'rgba(236,228,214,.42)'; ctx.beginPath();
          for (let j = 0; j < dust.length; j += 3) {
            const x1 = dust[j] * cyw - dust[j + 2] * syw, z1 = dust[j] * syw + dust[j + 2] * cyw, z2 = dust[j + 1] * sp + z1 * cp;
            if (z2 <= 0.05) continue;
            const x = hx + x1 * F / z2, y = hy - (dust[j + 1] * cp - z1 * sp) * F / z2;
            for (let n = 0; n < nl; n++) {
              const L = lens[n]; if (!L.deep) continue;
              const dx = x - L.x, dy = y - L.y, lim = L.re * 3.4;
              if (dx > lim || dx < -lim || dy > lim || dy < -lim) continue;
              const d = Math.hypot(dx, dy); if (d >= lim || d < 0.5) continue;
              const root = Math.sqrt(d * d + 4 * L.re * L.re), nd = (d + root) / 2, gm = (root - d) / 2;
              if (d < L.re * 2.2) {
                const ang = Math.atan2(dy, dx), len = Math.min(L.re * 0.8, 1.3 * nd / d);
                arcs.push(L.x, L.y, nd, ang, len / (2 * nd), (j / 3) % 3 === 0 ? 1 : 0);
                if (gm > L.R * 1.28) arcs.push(L.x, L.y, gm, ang + Math.PI, Math.min(0.5, len / (2 * gm)), 0);
              } else if ((j / 3) % 2 === 0) ctx.rect(L.x + dx / d * nd, L.y + dy / d * nd, 1, 1);
              break;
            }
          }
          ctx.fill();
        }
      }
      if (arcs.length) {
        ctx.lineCap = 'round';
        for (let band = 0; band < 3; band++) {
          ctx.strokeStyle = band === 0 ? 'rgba(236,228,214,.34)' : band === 1 ? 'rgba(236,228,214,.6)' : 'rgba(250,244,232,.9)';
          ctx.lineWidth = band === 2 ? 1.5 : 1.1;
          ctx.beginPath();
          for (let k = 0; k < arcs.length; k += 6) {
            if (arcs[k + 5] !== band) continue;
            const r = arcs[k + 2], a0 = arcs[k + 3], da = arcs[k + 4];
            ctx.moveTo(arcs[k] + Math.cos(a0 - da) * r, arcs[k + 1] + Math.sin(a0 - da) * r);
            ctx.arc(arcs[k], arcs[k + 1], r, a0 - da, a0 + da);
          }
          ctx.stroke();
        }
      }
    }
    /* Where a screen point behind a lens appears. Writes this.bx, this.by; returns true when moved. */
    bend(x, y, z) {
      const lens = this.lenses; let moved = false;
      for (let n = 0; n < lens.length; n++) {
        const L = lens[n]; if (z <= L.z + 0.5) continue;
        const dx = x - L.x, dy = y - L.y, d = Math.hypot(dx, dy);
        if (d >= L.reach || d < 0.5) continue;
        const f = 1 - (d / L.reach) * (d / L.reach), nd = d + ((d + Math.sqrt(d * d + 4 * L.re * L.re)) / 2 - d) * f * f;
        x = L.x + dx / d * nd; y = L.y + dy / d * nd; moved = true;
      }
      this.bx = x; this.by = y; return moved;
    }
    edgeBucket(ci, z, kind) { const fog = 1.18 - z / Math.max(1100, this.cam.d * 2.2); const band = fog > 0.75 ? 0 : fog > 0.45 ? 1 : 2; return (kind * 10 + ci) * 3 + band; }
    drawEdges(ctx, F, hx, hy, mix, t) {
      const M = this.M, cs = this.cs, s = this.state, B = this.buckets;
      const shE = this.shE || 0, la = 1 - Math.min(1, shE / 0.55), ha = clamp01((shE - 0.45) / 0.55);
      const lin = this.state.sel >= 0 ? this.lin : null;
      const hot = [];
      for (let b = 0; b < B.length; b++) B[b].length = 0;
      for (let e = 0; e < M.E; e++) {
        const a = M.es[e], b = M.et[e], kind = M.ek[e];
        if (lin && lin.has(a) && lin.has(b)) hot.push(e);
      }
      const he = this.hoverLit >= 0 ? (this.hoverE || 0) : 0;
      const dimK = (this.dimmed ? 0.3 : 1) * (1 - 0.6 * he);
      ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      const fr = (this.unE || 0) >= 0.5;
      if (la >= 0.01) this.drawWood(ctx, la * dimK, mix, fr ? M.lwoodF : M.lwoodL, LIVE_WOOD);
      if (ha >= 0.01) this.drawWood(ctx, ha * dimK, mix, fr ? M.woodF : M.woodL, HERO_WOOD);
      this.drawStems(ctx, F, hx, hy, dimK);
      if (hot.length) {
        /* lineage: brighter, with a slow flow from prerequisite to unlock. Both shapes draw every true
           prerequisite link as an arc, since the wood shows each fusion's branch from one parent only */
        ctx.lineWidth = 1.6;
        ctx.setLineDash([7, 9]); ctx.lineDashOffset = this.reduced ? 0 : -t * 24;
        for (let n = 0; n < hot.length; n++) {
          const e = hot[n]; ctx.strokeStyle = 'rgba(' + INK[M.ci[M.et[e]]] + ',.82)';
          ctx.beginPath();
          this.arcPath(ctx, M.es[e], M.et[e]);
          ctx.stroke();
        }
        ctx.setLineDash([]);
      }
      if (he > 0.02) {
        /* the hovered node's own links: prerequisites in their colour, dependents in bone */
        const h = this.hoverLit, up = M.parents[h], dn = M.children[h];
        ctx.lineWidth = 1.5;
        const mk = this.hmark;
        if (up.length) { ctx.strokeStyle = 'rgba(' + INK[M.ci[h]] + ',' + (0.9 * he).toFixed(3) + ')'; ctx.beginPath(); for (let j = 0; j < up.length; j++) if (mk[up[j]]) this.arcPath(ctx, up[j], h); ctx.stroke(); }
        if (dn.length) { ctx.strokeStyle = 'rgba(250,246,236,' + (0.78 * he).toFixed(3) + ')'; ctx.beginPath(); for (let j = 0; j < dn.length; j++) if (mk[dn[j]]) this.arcPath(ctx, h, dn[j]); ctx.stroke(); }
      }
    }
    arcPath(ctx, a, b) {
      if (this.sr[a] <= 0 || this.sr[b] <= 0) return;
      const x0 = this.sx[a], y0 = this.sy[a], x1 = this.sx[b], y1 = this.sy[b], mx = (x0 + x1) / 2, my = (y0 + y1) / 2, dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy) || 1;
      const bend = Math.min(60, L * 0.18);
      ctx.moveTo(x0, y0); ctx.quadraticCurveTo(mx - dy / L * bend, my + dx / L * bend, x1, y1);
    }
    /* project a polyline of world points through the current camera; returns false when wholly behind */
    projPoly(pts) {
      const T = this.tf, n = pts.length / 3;
      if (!this.px || this.px.length < n) { this.px = new Float32Array(64); this.py = new Float32Array(64); this.pz = new Float32Array(64); }
      const c = T.cen; let any = false;
      for (let j = 0; j < n; j++) {
        const wx = c[0] + (pts[j * 3] - c[0]) * T.k, wy = c[1] + (pts[j * 3 + 1] - c[1]) * T.k, wz = c[2] + (pts[j * 3 + 2] - c[2]) * T.k * T.mix;
        const dx = wx - T.ex, dy = wy - T.ey, dz = wz - T.ez, x1 = dx * T.cyw - dz * T.syw, z1 = dx * T.syw + dz * T.cyw, y2 = dy * T.cp - z1 * T.sp, z2 = dy * T.sp + z1 * T.cp;
        this.px[j] = x1; this.py[j] = y2; this.pz[j] = z2; if (z2 > NEAR) any = true;
      }
      return any ? n : 0;
    }
    polyPath(ctx, n) {
      const T = this.tf, F = T.F;
      let pen = false;
      for (let j = 0; j < n; j++) {
        const z = this.pz[j];
        if (z <= NEAR) { pen = false; continue; }
        const x = T.hx + this.px[j] * F / z, y = T.hy - this.py[j] * F / z;
        if (pen) ctx.lineTo(x, y); else { ctx.moveTo(x, y); pen = true; }
      }
    }
    drawWood(ctx, ha, mix, wood, st) {
      const s = this.state;
      if (!wood) return;
      const WB = this.wb || (this.wb = Array.from({ length: 4 * 11 * 3 }, () => []));
      for (let b = 0; b < WB.length; b++) WB[b].length = 0;
      const fogFar = Math.max(1100, this.cam.d * 2.2), T = this.tf, F = T.F;
      /* project each polyline once into a screen-space cache; NaN marks a point behind the near plane */
      let need = 0; for (let e = 0; e < wood.length; e++) need += wood[e].pts.length / 3;
      if (!this.wxy || this.wxy.length < need * 2) this.wxy = new Float32Array(need * 2 + 64);
      if (!this.wo || this.wo.length < wood.length * 2) this.wo = new Int32Array(wood.length * 2);
      if (!this.wz || this.wz.length < need) this.wz = new Float32Array(need + 32);
      const XY = this.wxy, WO = this.wo, WZ = this.wz, lens = this.lenses || [], nl = lens.length; let off = 0;
      if (!this.wl || this.wl.length < wood.length) this.wl = new Uint8Array(wood.length);
      const WL = this.wl;
      for (let e = 0; e < wood.length; e++) {
        const w = wood[e];
        if (w.k === 3 ? !s.graft : !s.wood) continue;
        if (w.b >= 0 && this.target[w.b] < 0.5) continue;
        if (w.a >= 0 && this.target[w.a] < 0.5) continue;
        const n = this.projPoly(w.pts); if (!n) continue;
        WO[e * 2] = off; WO[e * 2 + 1] = n;
        let near = 0;
        for (let j = 0; j < n; j++) {
          const z = this.pz[j]; WZ[off >> 1] = z;
          if (z <= NEAR) { XY[off++] = NaN; XY[off++] = NaN; continue; }
          const x = T.hx + this.px[j] * F / z, y = T.hy - this.py[j] * F / z; XY[off++] = x; XY[off++] = y;
          for (let q = 0; q < nl && !near; q++) { const L = lens[q]; if (z > L.z + 0.5 && Math.abs(x - L.x) < L.reach * 1.3 && Math.abs(y - L.y) < L.reach * 1.3) near = 1; }
        }
        WL[e] = near;
        const zm = this.pz[n >> 1], fog = 1.18 - zm / fogFar, band = fog > 0.75 ? 0 : fog > 0.45 ? 1 : 2;
        WB[(w.k * 11 + w.ci + 1) * 3 + band].push(e);
      }
      for (let bk = 0; bk < WB.length; bk++) {
        const list = WB[bk]; if (!list.length) continue;
        const band = bk % 3, kc = Math.floor(bk / 3), k = Math.floor(kc / 11), ci = kc % 11 - 1;
        const base = st.al[k] * [1, 0.62, 0.34][band] * ha;
        const rgb = k === 0 || ci < 0 || mix < 1 ? '227,182,98' : RGB[ci];
        ctx.strokeStyle = 'rgba(' + rgb + ',' + base.toFixed(3) + ')';
        ctx.lineWidth = k === 2 && ci >= 4 ? st.lw[k] * 1.3 : st.lw[k];
        ctx.beginPath();
        for (let n = 0; n < list.length; n++) {
          const e = list[n], o = WO[e * 2], m = WO[e * 2 + 1]; let pen = false;
          if (WL[e]) {
            let lx = 0, ly = 0, lz = 0;
            for (let j = 0; j < m; j++) {
              const x = XY[o + j * 2]; if (x !== x) { pen = false; continue; }
              const y = XY[o + j * 2 + 1], z = WZ[(o >> 1) + j];
              if (pen) {
                const cuts = Math.max(1, Math.min(10, Math.ceil(Math.hypot(x - lx, y - ly) / 9)));
                for (let c = 1; c <= cuts; c++) { const u = c / cuts; this.bend(lx + (x - lx) * u, ly + (y - ly) * u, lz + (z - lz) * u); ctx.lineTo(this.bx, this.by); }
              } else { this.bend(x, y, z); ctx.moveTo(this.bx, this.by); pen = true; }
              lx = x; ly = y; lz = z;
            }
            continue;
          }
          for (let j = 0; j < m; j++) { const x = XY[o + j * 2]; if (x !== x) { pen = false; continue; } const y = XY[o + j * 2 + 1]; if (pen) ctx.lineTo(x, y); else { ctx.moveTo(x, y); pen = true; } }
        }
        ctx.stroke();
      }
    }
    drawStems(ctx, F, hx, hy, dimK) {
      /* a fruit hangs from its bough on a short stem */
      const M = this.M, u = this.unE || 0; if (u < 0.02) return;
      const anc = (this.shE || 0) < 0.5 ? M.anc.live : M.anc.hero, P = M.P, c = this.tf.cen, k = this.tf.k;
      ctx.strokeStyle = 'rgba(227,182,98,' + (0.5 * u * dimK).toFixed(3) + ')'; ctx.lineWidth = 1.1;
      ctx.beginPath();
      const pts = this.stemPts || (this.stemPts = new Float32Array(9));
      for (let i = 0; i < M.N; i++) {
        const a = anc[i]; if (a < 0) continue;
        if (this.target[i] < 0.5 && this.target[a] < 0.5) continue;
        const ax = P[a * 3], ay = P[a * 3 + 1], az = P[a * 3 + 2], fx = P[i * 3], fy = P[i * 3 + 1], fz = P[i * 3 + 2];
        pts[0] = ax; pts[1] = ay; pts[2] = az;
        pts[3] = ax + (fx - ax) * 0.55; pts[4] = ay - 2; pts[5] = az + (fz - az) * 0.55;
        pts[6] = fx; pts[7] = fy + M.rw[i] * 1.1; pts[8] = fz;
        const n = this.projPoly(pts); if (n !== 3 || this.pz[0] <= NEAR || this.pz[1] <= NEAR || this.pz[2] <= NEAR) continue;
        const X = (j) => this.tf.hx + this.px[j] * F / this.pz[j], Y = (j) => this.tf.hy - this.py[j] * F / this.pz[j];
        this.bend(X(0), Y(0), this.pz[0]); const x0 = this.bx, y0 = this.by;
        this.bend(X(1), Y(1), this.pz[1]); const x1 = this.bx, y1 = this.by;
        this.bend(X(2), Y(2), this.pz[2]);
        ctx.moveTo(x0, y0); ctx.quadraticCurveTo(x1, y1, this.bx, this.by);
      }
      ctx.stroke();
    }
    edgePath(ctx, e, F, hx, hy) {
      const M = this.M, cs = this.cs, r = M.routes[e];
      const pts = r || [M.es[e], M.et[e]];
      let allIn = true; for (let j = 0; j < pts.length; j++) if (cs.z[pts[j]] <= NEAR) { allIn = false; break; }
      if (allIn) {
        const X = (j) => hx + cs.x[pts[j]] * F / cs.z[pts[j]], Y = (j) => hy - cs.y[pts[j]] * F / cs.z[pts[j]];
        ctx.moveTo(X(0), Y(0));
        if (pts.length === 2) { ctx.lineTo(X(1), Y(1)); return; }
        for (let j = 1; j < pts.length - 1; j++) { const x = X(j), y = Y(j); ctx.quadraticCurveTo(x, y, (x + X(j + 1)) / 2, (y + Y(j + 1)) / 2); }
        ctx.lineTo(X(pts.length - 1), Y(pts.length - 1));
        return;
      }
      /* clip each leg against the near plane while flying through the tree */
      for (let j = 0; j < pts.length - 1; j++) {
        let ax = cs.x[pts[j]], ay = cs.y[pts[j]], az = cs.z[pts[j]], bx = cs.x[pts[j + 1]], by = cs.y[pts[j + 1]], bz = cs.z[pts[j + 1]];
        if (az <= NEAR && bz <= NEAR) continue;
        if (az <= NEAR) { const u = (NEAR + 0.01 - az) / (bz - az); ax += (bx - ax) * u; ay += (by - ay) * u; az = NEAR + 0.01; }
        else if (bz <= NEAR) { const u = (NEAR + 0.01 - bz) / (az - bz); bx += (ax - bx) * u; by += (ay - by) * u; bz = NEAR + 0.01; }
        ctx.moveTo(hx + ax * F / az, hy - ay * F / az); ctx.lineTo(hx + bx * F / bz, hy - by * F / bz);
      }
    }
    drawDwarf(ctx, x, y, r, a, t, ph) {
      const S = this.S, fl = 0.78 + 0.22 * (0.5 * Math.sin(t * 8.3 + ph) + 0.3 * Math.sin(t * 5.1 + ph * 1.7) + 0.2 * Math.sin(t * 12.7 + ph * 0.5));
      const R = r * 4.6 * fl; ctx.globalAlpha = a; ctx.drawImage(S.dwCorona, x - R, y - R, R * 2, R * 2);
      ctx.drawImage(S.dwBody, x - r, y - r, r * 2, r * 2);
      const wx = Math.cos(t * 3.1 + ph) * r * 0.28 + Math.cos(t * 6.7 + ph) * r * 0.13, wy = Math.sin(t * 2.7 + ph) * r * 0.28 + Math.sin(t * 5.9 + ph) * r * 0.13, er = r * 0.62 * (0.8 + 0.35 * fl);
      ctx.globalAlpha = a * fl; ctx.drawImage(S.ember, x + wx - er, y + wy - er, er * 2, er * 2);
    }
    /* Suite Ultimate: a sun, as large and as alive as the Unique Ultimate's black hole. Back to
       front: corona, two flare wheels turning against each other, prominences looping off the
       limb, the body with a hot rim, and wind streaming outward (the hole draws matter in). */
    drawSun(ctx, x, y, r, a, t, ph, q) {
      const S = this.S, br = 0.92 + 0.12 * Math.sin(t * 1.3 + ph) + 0.05 * Math.sin(t * 3.7 + ph * 1.4);
      const L = r * 6.2 * (1 + 0.12 * Math.sin(t * 2 + ph)), fine = r >= 7 && q >= 1;
      const R = r * 8.4 * br; ctx.globalAlpha = a; ctx.drawImage(S.sunCorona, x - R, y - R, R * 2, R * 2);
      ctx.save(); ctx.translate(x, y);
      ctx.rotate(t * 0.3 + ph); ctx.globalAlpha = a * 0.95; ctx.drawImage(S.flares, -L, -L, L * 2, L * 2);
      ctx.rotate(-t * 0.52 + 0.39); ctx.globalAlpha = a * (0.46 + 0.2 * Math.sin(t * 2.6 + ph)); ctx.drawImage(S.flares, -L * 0.82, -L * 0.82, L * 1.64, L * 1.64);
      ctx.restore();
      const body = r * 1.14;
      if (fine) {
        ctx.strokeStyle = 'rgba(253,214,120,.9)'; ctx.lineCap = 'round';
        for (let i = 0; i < 3; i++) {
          const an = ph + i * 2.09 + t * 0.07, lift = 0.5 + 0.5 * Math.sin(t * 0.6 + i * 2.2 + ph), pr = body * (0.34 + 0.2 * lift);
          ctx.globalAlpha = a * (0.3 + 0.5 * lift); ctx.lineWidth = Math.max(1, r * 0.09);
          ctx.beginPath(); ctx.arc(x + Math.cos(an) * body, y + Math.sin(an) * body, pr, an - 1.75, an + 1.75); ctx.stroke();
        }
      }
      ctx.globalAlpha = a; ctx.drawImage(S.sunBody, x - body, y - body, body * 2, body * 2);
      ctx.globalCompositeOperation = 'lighter';
      ctx.strokeStyle = 'rgba(255,246,222,.9)'; ctx.lineWidth = Math.max(1, r * 0.06); ctx.globalAlpha = a * 0.8 * br; ctx.beginPath(); ctx.arc(x, y, body * 0.97, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = 'rgba(251,191,36,.55)'; ctx.lineWidth = Math.max(1.4, r * 0.18); ctx.globalAlpha = a * 0.6 * br; ctx.beginPath(); ctx.arc(x, y, body + Math.max(1.2, r * 0.12), 0, Math.PI * 2); ctx.stroke();
      ctx.globalCompositeOperation = 'source-over';
      if (fine) {
        ctx.fillStyle = 'rgb(255,236,180)';
        for (let i = 0; i < 9; i++) {
          const out = ((t * 0.13 + i / 9 + ph * 0.07) % 1 + 1) % 1, o = r * (1.3 + 4.4 * out), an = ph + i * 2.4 + out * 0.9;
          ctx.globalAlpha = a * 0.85 * Math.sin(Math.PI * out);
          ctx.beginPath(); ctx.arc(x + Math.cos(an) * o, y + Math.sin(an) * o, Math.max(0.8, r * 0.07 * (1.3 - out)), 0, Math.PI * 2); ctx.fill();
        }
      }
      ctx.globalAlpha = 1;
    }
    drawPulsar(ctx, x, y, r, a, t, ph) {
      const S = this.S, spin = t * 1.3 + ph, strobe = Math.pow(Math.max(0, Math.sin(t * 2.4 + ph)), 8);
      let R = r * 7.5 * (0.85 + 0.15 * Math.sin(t * 0.9 + ph)); ctx.globalAlpha = a; ctx.drawImage(S.pulsarCorona, x - R, y - R, R * 2, R * 2);
      const L = r * 5.8; ctx.save(); ctx.translate(x, y); ctx.rotate(spin); ctx.drawImage(S.beams, -L, -L, L * 2, L * 2); ctx.restore();
      ctx.fillStyle = 'rgba(255,248,220,.95)';
      for (let i = 0; i < 5; i++) { const o = r * (1.7 + i * 0.55), an = spin * (1.6 - i * 0.22) + Math.PI * 2 * i / 5; ctx.globalAlpha = a * (0.55 + 0.45 * Math.sin(t * 2.2 + i * 1.4)); ctx.beginPath(); ctx.arc(x + Math.cos(an) * o, y + Math.sin(an) * o * 0.72, Math.max(0.8, r * 0.16), 0, Math.PI * 2); ctx.fill(); }
      R = r * 5 * (0.9 + 0.1 * Math.sin(t * 1.6 + ph) + 0.28 * strobe); ctx.globalAlpha = a; ctx.drawImage(S.white, x - R, y - R, R * 2, R * 2);
      ctx.drawImage(S.core[6], x - r, y - r, r * 2, r * 2);
    }
    drawHole(ctx, x, y, r, a, t, ph, u, q) {
      /* Unique: calmer and denser as rank climbs (5★ spins slower, fewer particles) */
      if (u >= 1 && r >= 3) { this.drawSingularity(ctx, x, y, r, a, t, ph, u, q); return; }
      /* a 4★ Unique is the quiet one: a small dark well, a thin ring, three slow motes */
      const cfg = [{ spin: 0.7, parts: 3, pa: 0.34 }, { spin: 0.78, parts: 6, pa: 0.45 }, { spin: 0.6, parts: 4, pa: 0.32 }][u] || { spin: 0.7, parts: 3, pa: 0.34 };
      const calm = u === 0;
      const S = this.S.bh[u] || this.S.bh[0], spin = t * 1.9 * cfg.spin + ph, rgb = RGB[7 + u], ink = INK[7 + u];
      const H = Math.min(r * (r >= 18 ? 6 : calm ? 3.3 : 4.6), Math.max(this.W, this.H) * 0.7);
      ctx.globalAlpha = a * (r >= 18 ? 0.85 : calm ? 0.46 : 0.72); ctx.drawImage(S.halo, x - H, y - H, H * 2, H * 2);
      if (r >= 18) {
        /* close approach: lensed accretion disk, photon ring, Doppler-bright left limb */
        const D = r * 5, tilt = 0.2, big = D * 1.2;
        const half = (top) => {
          ctx.save(); ctx.beginPath(); if (top) ctx.rect(x - big, y - big, big * 2, big); else ctx.rect(x - big, y, big * 2, big); ctx.clip();
          ctx.translate(x, y); ctx.scale(1, tilt);
          ctx.globalAlpha = a; ctx.drawImage(S.disk, -D, -D, D * 2, D * 2);
          ctx.rotate(spin * 0.35); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = a * 0.85; ctx.drawImage(S.streak, -D, -D, D * 2, D * 2);
          ctx.restore();
        };
        half(true);
        const L = r * 1.93; ctx.globalAlpha = a; ctx.drawImage(S.lens, x - L, y - L, L * 2, L * 2);
        ctx.fillStyle = 'rgb(0,0,0)'; ctx.beginPath(); ctx.arc(x, y, r * 1.06, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = 'rgba(' + ink + ',.9)'; ctx.lineWidth = Math.max(1, r * 0.035); ctx.beginPath(); ctx.arc(x, y, r * 1.1, 0, Math.PI * 2); ctx.stroke();
        half(false);
        ctx.globalAlpha = 1;
        return;
      }
      if (r > 2.2) {
        ctx.save(); ctx.translate(x, y); ctx.rotate(spin * 0.3); ctx.scale(1, 0.45); ctx.rotate(spin * 0.7);
        ctx.globalAlpha = a * (calm ? 0.26 : 0.5); const A = r * (calm ? 3.8 : 5); ctx.drawImage(S.arms, -A, -A, A * 2, A * 2); ctx.restore();
      }
      if (r > 3.5 && q >= 1) {
        ctx.fillStyle = 'rgb(' + ink + ')';
        for (let i = 0; i < cfg.parts; i++) {
          const an = Math.PI * 2 * i / cfg.parts + spin * (0.9 + (i % 4) * 0.15), o = r * (1.55 + 0.2 * Math.sin(spin * 0.9 + i * 0.7));
          ctx.globalAlpha = a * 0.65 * Math.max(0, cfg.pa * 0.7 + cfg.pa * 0.6 * Math.sin(spin * 2 + i * 1.1));
          ctx.beginPath(); ctx.arc(x + Math.cos(an) * o, y + Math.sin(an) * o * 0.35, Math.max(0.7, r * 0.12), 0, Math.PI * 2); ctx.fill();
        }
      }
      ctx.globalAlpha = a; ctx.strokeStyle = 'rgba(' + ink + (calm ? ',.5)' : ',.75)'); ctx.lineWidth = r > 4 && !calm ? 1.3 : 1; ctx.beginPath(); ctx.arc(x, y, r * 1.12, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = 'rgb(0,0,0)'; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 1;
    }
    /* Unique Ultimate and above: a black hole with a hard event horizon. Back to front: the well
       that darkens the field, the far half of the tilted disk, the disk's own image bent over the
       pole, the shadow, the photon ring with its approaching limb burning brighter, the near half
       of the disk, and matter falling in. Lensing of what lies behind is done in the frame loop. */
    drawSingularity(ctx, x, y, r, a, t, ph, u, q) {
      const S = this.S.bh[u] || this.S.bh[1], rgb = RGB[7 + u], ink = INK[7 + u], spin = t * 0.9 + ph;
      const breath = 1 + 0.035 * Math.sin(t * 1.1 + ph), lim = Math.max(this.W, this.H) * 0.8;
      /* the ring where the field behind gathers */
      const re = Math.max(r * 2.5, 16);
      ctx.strokeStyle = 'rgba(' + ink + ',.5)'; ctx.lineWidth = Math.max(1, r * 0.05); ctx.globalAlpha = a * 0.16 * breath; ctx.beginPath(); ctx.arc(x, y, re, 0, Math.PI * 2); ctx.stroke();
      const well = Math.min(r * 6.4, lim); ctx.globalAlpha = a * 0.92; ctx.drawImage(S.halo, x - well, y - well, well * 2, well * 2);
      ctx.globalCompositeOperation = 'lighter';
      const aura = Math.min(r * 5.2 * breath, lim); ctx.globalAlpha = a * 0.5; ctx.drawImage(this.S.glow[7 + u], x - aura, y - aura, aura * 2, aura * 2);
      ctx.globalCompositeOperation = 'source-over';
      const D = r * 4.2, tilt = 0.24, big = D * 1.2, fine = r >= 7;
      const half = (top) => {
        ctx.save(); ctx.beginPath(); if (top) ctx.rect(x - big, y - big, big * 2, big); else ctx.rect(x - big, y, big * 2, big); ctx.clip();
        ctx.translate(x, y); ctx.rotate(-0.16); ctx.scale(1, tilt);
        ctx.globalAlpha = a; ctx.drawImage(S.disk, -D, -D, D * 2, D * 2);
        if (fine) { ctx.rotate(spin * 0.5); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = a * 0.9; ctx.drawImage(S.streak, -D, -D, D * 2, D * 2); }
        ctx.restore();
      };
      half(true);
      const L = r * 2.1; ctx.globalAlpha = a; ctx.drawImage(S.lens, x - L, y - L, L * 2, L * 2);
      /* the shadow, wider than the body it hides */
      const sh = r * 1.14;
      ctx.fillStyle = 'rgb(0,0,0)'; ctx.beginPath(); ctx.arc(x, y, sh, 0, Math.PI * 2); ctx.fill();
      /* photon ring: a hot hairline on the shadow's edge, a wider coloured ring just outside */
      ctx.globalCompositeOperation = 'lighter';
      ctx.strokeStyle = 'rgba(' + rgb + ',.55)'; ctx.lineWidth = Math.max(1.6, r * 0.2); ctx.globalAlpha = a * 0.7 * breath; ctx.beginPath(); ctx.arc(x, y, sh + Math.max(1.2, r * 0.13), 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = 'rgba(255,246,238,.96)'; ctx.lineWidth = Math.max(1, r * 0.06); ctx.globalAlpha = a; ctx.beginPath(); ctx.arc(x, y, sh, 0, Math.PI * 2); ctx.stroke();
      ctx.lineWidth = Math.max(1.4, r * 0.13); ctx.globalAlpha = a * 0.85; ctx.beginPath(); ctx.arc(x, y, sh + Math.max(0.4, r * 0.03), Math.PI * 0.62, Math.PI * 1.38); ctx.stroke();
      ctx.globalCompositeOperation = 'source-over';
      half(false);
      if (fine && q >= 1) {
        /* matter spiralling in: each mote tightens its orbit, speeds up and dims as it nears the horizon */
        ctx.fillStyle = 'rgb(' + ink + ')';
        for (let i = 0; i < 9; i++) {
          const fall = ((t * 0.11 + i / 9 + ph * 0.07) % 1 + 1) % 1, o = r * (3.7 - 2.5 * fall * fall), an = ph + i * 2.4 + fall * fall * 9;
          ctx.globalAlpha = a * 0.9 * Math.sin(Math.PI * Math.min(1, fall * 1.15));
          ctx.beginPath(); ctx.arc(x + Math.cos(an - 0.16) * o, y + Math.sin(an) * o * tilt * 1.15, Math.max(0.8, r * 0.07 * (1.4 - fall)), 0, Math.PI * 2); ctx.fill();
        }
      }
      ctx.globalAlpha = 1;
    }
    pickHover() {
      const M = this.M; let best = -1, bd = 1e9;
      if (this.mx >= 0 && !this.drag) {
        for (let n = this.order.length - 1; n >= 0; n--) {
          const i = this.order[n]; if (this.sa[i] < 0.2 || this.target[i] < 0.5) continue;
          const d = Math.hypot(this.sx[i] - this.mx, this.sy[i] - this.my), lim = Math.max(9, Math.min(this.sr[i], 60) * (M.sc[i] === 3 ? 1.5 : 1.2) + 4);
          if (d < lim && d < bd) { bd = d; best = i; }
        }
      }
      if (best !== this.hover) { this.hover = best; if (this.canvas) this.canvas.dataset.hover = best >= 0 ? 'true' : 'false'; this.tipFor = -2; }
    }
    /* A label leads with the named skill that holds the capability (@author /skill), as the
       previous tree did; a capability nobody holds yet reads by its own name. Built once. */
    labels() {
      if (this.lab && this.labFor === this.M) return this.lab;
      const D = this.M.D, hs = [], sk = [];
      for (let i = 0; i < this.M.N; i++) { const n = D.nodes[i], held = n[9] >= 0 && n[10]; hs.push(held ? '@' + D.holders[n[9]] + ' ' : ''); sk.push(held ? '/' + n[10] : n[1]); }
      this.labFor = this.M; this.lw = null;
      return (this.lab = { h: hs, s: sk });
    }
    labelW(i, font) {
      const L = this.labels();
      if (!this.lw) { const N = this.M.N; this.lw = new Float32Array(N).fill(-1); this.lwBold = new Float32Array(N).fill(-1); this.lhw = new Float32Array(N); this.lhwBold = new Float32Array(N); }
      const arr = font ? this.lwBold : this.lw;
      if (arr[i] < 0) {
        this.ctx.font = font ? '600 13px "Bricolage Grotesque", system-ui, sans-serif' : '500 12px "Bricolage Grotesque", system-ui, sans-serif';
        const hw = L.h[i] ? this.ctx.measureText(L.h[i]).width : 0;
        (font ? this.lhwBold : this.lhw)[i] = hw; arr[i] = hw + this.ctx.measureText(L.s[i]).width;
      }
      return arr[i];
    }
    drawLabels(ctx, W, H) {
      const M = this.M, s = this.state, mode = s.labels, placed = [], LB = this.labels();
      const cand = [];
      const add = (i, pri) => { if (this.sr[i] > 0 && this.sa[i] > 0.12) cand.push([i, pri]); };
      if (s.sel >= 0) { add(s.sel, 1000); M.parents[s.sel].concat(M.children[s.sel]).forEach((j) => add(j, 500 + M.rk[j])); }
      if (this.hover >= 0) { if (this.hover === s.sel || !this.tipEl) add(this.hover, 900); /* the tooltip names the hovered node */ const up = M.parents[this.hover], dn = M.children[this.hover], mk = this.hoverLit === this.hover ? this.hmark : null; if (mk) { for (let j = 0; j < up.length; j++) if (mk[up[j]]) add(up[j], 700 + M.rk[up[j]]); for (let j = 0; j < dn.length; j++) if (mk[dn[j]]) add(dn[j], 700 + M.rk[dn[j]]); } }
      if (this.focusSet && s.sel < 0) this.focusSet.forEach((j) => add(j, 300 + M.rk[j] * 5 + this.sr[j]));
      if (mode > 0) {
        for (let n = 0; n < this.order.length; n++) {
          const i = this.order[n], r = this.sr[i];
          if (this.sa[i] < 0.45) continue;
          if (mode === 1 && !(M.rk[i] >= 3 || M.sc[i] >= 2) ) continue;
          if (r < (mode === 1 ? 2.4 : 1.7)) continue;
          add(i, M.rk[i] * 10 + (M.sc[i] === 3 ? 6 : 0) + Math.min(r, 30));
        }
      }
      cand.sort((a, b) => b[1] - a[1]);
      const seen = new Set();
      ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
      for (let n = 0; n < cand.length && placed.length < 90; n++) {
        const i = cand[n][0]; if (seen.has(i)) continue; seen.add(i);
        const strong = i === s.sel || i === this.hover;
        const isSel = i === s.sel, avOk = isSel && M.hd[i] >= 0 && this.av && this.av.loaded[M.hd[i]];
        const tw = this.labelW(i, strong), w = tw + (avOk ? 32 : 0), r = Math.min(this.sr[i], M.sc[i] === 3 ? 40 : 30);
        const off = isSel ? (M.sc[i] === 3 && this.sr[i] >= 18 ? Math.min(this.sr[i], 230) * 2.05 + 16 : Math.min(this.sr[i], 120) * (M.sc[i] === 3 ? 1.35 : 1.15) + 22) : r * (M.sc[i] === 3 ? 1.5 : 1.1) + 7;
        let x = this.sx[i] + off, y = this.sy[i];
        if (x + w > W - 12) x = this.sx[i] - off - w;
        if (x < 8) x = 8;
        const box = [x - 3, y - (avOk ? 14 : 9), x + w + 3, y + (avOk ? 14 : 9) + (strong && LB.h[i] ? 14 : 0)];
        if (!strong) { let hit = false; for (let p = 0; p < placed.length; p++) { const b = placed[p]; if (box[0] < b[2] && box[2] > b[0] && box[1] < b[3] && box[3] > b[1]) { hit = true; break; } } if (hit) continue; }
        if (box[2] < 0 || box[0] > W || box[3] < 0 || box[1] > H) continue;
        if (!strong && (box[1] < (W < 760 ? 122 : 66) || box[3] > H - 78)) continue;
        placed.push(box);
        ctx.font = strong ? '600 13px "Bricolage Grotesque", system-ui, sans-serif' : '500 12px "Bricolage Grotesque", system-ui, sans-serif';
        ctx.globalAlpha = strong ? 1 : Math.min(1, this.sa[i] * 1.15);
        if (avOk) {
          /* the person behind it, beside its name */
          const h = M.hd[i], sz = 26, c = h % COLS, rr = Math.floor(h / COLS), ay = y - sz / 2;
          ctx.save(); ctx.beginPath(); ctx.arc(x + sz / 2, y, sz / 2, 0, Math.PI * 2); ctx.clip(); ctx.drawImage(this.av.canvas, c * 64, rr * 64, 64, 64, x, ay, sz, sz); ctx.restore();
          ctx.strokeStyle = 'rgba(' + GOLD + ',.95)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(x + sz / 2, y, sz / 2 + 1.5, 0, Math.PI * 2); ctx.stroke();
          x += 32;
        }
        const hText = LB.h[i], sText = LB.s[i], hw = hText ? (strong ? this.lhwBold : this.lhw)[i] : 0;
        ctx.strokeStyle = 'rgba(14,12,9,.88)'; ctx.lineWidth = 3.2;
        if (hText) { ctx.strokeText(hText, x, y); ctx.fillStyle = 'rgb(' + HONOR + ')'; ctx.fillText(hText, x, y); }
        ctx.strokeText(sText, x + hw, y);
        ctx.fillStyle = hText ? 'rgb(' + INK[M.ci[i]] + ')' : (strong ? 'rgb(250,246,236)' : 'rgb(222,214,198)'); ctx.fillText(sText, x + hw, y);
        if (strong && hText) {
          /* the capability it implements, second */
          ctx.font = '500 11px "Bricolage Grotesque", system-ui, sans-serif';
          ctx.strokeText(M.D.nodes[i][1], x, y + 15); ctx.fillStyle = 'rgb(200,192,176)'; ctx.fillText(M.D.nodes[i][1], x, y + 15);
        }
      }
      ctx.globalAlpha = 1;
    }
    drawSelection(ctx, W, H, t, now) {
      const s = this.state, M = this.M, i = s.sel; if (i < 0) return;
      const col = 'rgba(250,246,236,';
      if (this.sr[i] > 0 && this.sx[i] > -20 && this.sx[i] < W + 20 && this.sy[i] > -20 && this.sy[i] < H + 20) {
        const hole = M.sc[i] === 3, big = hole && this.sr[i] >= 18;
        const x = this.sx[i], y = this.sy[i], R = big ? Math.min(this.sr[i], 230) * 2.05 : Math.min(this.sr[i], 120) * (hole ? 1.35 : 1.15) + 8;
        ctx.strokeStyle = col + '.92)'; ctx.lineWidth = 1.2;
        if (!big) { ctx.beginPath(); ctx.arc(x, y, R, 0, Math.PI * 2); ctx.stroke(); }
        ctx.beginPath(); [[-1, 0], [1, 0], [0, -1], [0, 1]].forEach((v) => { ctx.moveTo(x + v[0] * (R + 4), y + v[1] * (R + 4)); ctx.lineTo(x + v[0] * (R + 10), y + v[1] * (R + 10)); }); ctx.stroke();
        return;
      }
      /* off screen or behind: a chevron on the edge points the way */
      const cs = this.cs; let dx = cs.x[i], dy = -cs.y[i]; if (cs.z[i] <= 0) { dx = -dx; dy = -dy; }
      const cx0 = this.hx || W / 2, ang = Math.atan2(dy, dx), mgx = Math.min(cx0, W - cx0) - 46, mgy = H / 2 - 90, sc = Math.min(mgx / Math.abs(Math.cos(ang) || 1e-6), mgy / Math.abs(Math.sin(ang) || 1e-6));
      const x = cx0 + Math.cos(ang) * sc, y = H / 2 + Math.sin(ang) * sc;
      ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.fillStyle = col + '.9)'; ctx.beginPath(); ctx.moveTo(12, 0); ctx.lineTo(-6, -8); ctx.lineTo(-2, 0); ctx.lineTo(-6, 8); ctx.closePath(); ctx.fill(); ctx.restore();
      ctx.font = '500 12px "Bricolage Grotesque", system-ui, sans-serif'; ctx.textBaseline = 'middle';
      const w = this.labelW(i, false), lx = Math.max(10, Math.min(W - w - 10, x - w / 2)), ly = y + (y > H / 2 ? -20 : 20);
      const far = this.labels().h[i] + this.labels().s[i];
      ctx.lineWidth = 3.2; ctx.strokeStyle = 'rgba(14,12,9,.88)'; ctx.strokeText(far, lx, ly); ctx.fillStyle = 'rgb(250,246,236)'; ctx.fillText(far, lx, ly);
    }
    hud(now) {
      const M = this.M, i = this.hover;
      if (this.tipEl) {
        if (i >= 0 && i !== this.state.sel) {
          if (this.tipFor !== i) {
            const n = M.D.nodes[i];
            const held = n[9] >= 0 && n[10];
            this.tipName.textContent = held ? '@' + M.D.holders[n[9]] + ' /' + n[10] : GLYPHS[M.sc[i]] + ' ' + n[1];
            this.tipMeta.textContent = (held ? GLYPHS[M.sc[i]] + ' ' + n[1] + ' · ' : '') + wordFor(M.br[i], M.rk[i]) + ' · ' + starsText(M.rk[i]) + (held ? '' : ' · no named skill yet');
            this.tipFor = i;
          }
          const x = Math.min(this.W - 270, this.sx[i] + 16), y = Math.max(70, this.sy[i] - 52);
          this.tipEl.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
          if (!this.tipOn) { this.tipEl.dataset.on = 'true'; this.tipOn = true; }
        } else if (this.tipOn) { this.tipEl.dataset.on = 'false'; this.tipOn = false; }
      }
      if (this.altEl) {
        const AL = ALTS[this.state.shape] || ALTS.live, k = clamp01((AL.top - this.eye()[1]) / (AL.top - AL.bot));
        const hpx = this.altEl.parentElement ? this.altEl.parentElement.clientHeight : 300;
        this.altEl.style.transform = 'translateY(' + (k * hpx).toFixed(1) + 'px)';
      }
      if (this.meterEl && now - this.meterAt > 500) {
        this.meterAt = now;
        this.meterEl.textContent = this.costEma.toFixed(1) + ' ms draw · ' + Math.round(1000 / Math.max(1, this.ivEma)) + ' fps · ' + ['lite', 'balanced', 'full'][this.q2] + ' · ' + this.dprEff.toFixed(2) + 'x';
      }
    }

    renderVals() {
      const s = this.state, M = this.M, D = M ? M.D : null;
      const set = (o) => this.setState(o);
      const toggleIn = (obj, key) => { const o = Object.assign({}, obj); o[key] = !o[key]; return o; };
      const preview = (pv) => { this.hoverPreview = pv; this.recompute(); this.kick(); };
      const counts = {};
      if (M) for (let i = 0; i < M.N; i++) { const r = M.rk[i], key = r <= 1 ? 'r01' : r <= 3 ? 'r' + r : (M.sc[i] === 3 ? 'u' : 's') + r; counts[key] = (counts[key] || 0) + 1; counts['sc' + M.sc[i]] = (counts['sc' + M.sc[i]] || 0) + 1; }
      const rowFor = (key, label, color, glyph, aria) => ({ key: key, label: label, color: color, glyph: glyph, n: counts[key] || 0, aria: aria || label,
        pressed: s.filt[key] ? 'true' : 'false', disabled: counts[key] ? 'false' : 'true',
        toggle: () => { if (counts[key]) { this.hoverPreview = null; set({ filt: toggleIn(s.filt, key) }); } },
        enter: () => { if (counts[key]) preview({ kind: 'r', key: key }); }, leave: () => preview(null) });
      const ladder = [rowFor('r01', 'Awakened or unclaimed', 'rgb(' + RGB[0] + ')', '●'), rowFor('r2', 'Named · 2★', 'rgb(' + RGB[2] + ')', '●'), rowFor('r3', 'Evolved · 3★', 'rgb(' + RGB[3] + ')', '●')];
      const fork = [rowFor('s4', 'Extra', 'rgb(' + RGB[4] + ')', '◆', '4★ Extra, Suite'), rowFor('u4', 'Unique', 'rgb(' + INK[7] + ')', '◉', '4★ Unique'),
        rowFor('s5', 'Ultimate', 'rgb(' + RGB[5] + ')', '◆', '5★ Ultimate, Suite'), rowFor('u5', 'Unique Ult.', 'rgb(' + INK[8] + ')', '◉', '5★ Unique Ultimate'),
        rowFor('s6', 'Apex', 'rgb(' + RGB[6] + ')', '◆', '6★ Apex, Suite, none yet'), rowFor('u6', 'Impossible', 'rgb(' + INK[9] + ')', '◉', '6★ Unique Impossible, none yet')];
      const structs = [0, 1, 2, 3].map((k) => ({ glyph: GLYPHS[k], label: STRUCT[k], n: counts['sc' + k] || 0, pressed: s.sfilt[k] ? 'true' : 'false',
        toggle: () => { this.hoverPreview = null; set({ sfilt: toggleIn(s.sfilt, k) }); }, enter: () => preview({ kind: 's', key: k }), leave: () => preview(null) }));
      const noFilters = !Object.keys(s.filt).some((k) => s.filt[k]) && !Object.keys(s.sfilt).some((k) => s.sfilt[k]) && s.wood && s.graft;

      /* search */
      const m = M && s.q ? this.matches(s.q) : null;
      let results = [];
      if (m) {
        if (m.people.length) results = m.people.slice(0, 8).map((h) => { const a = avStyle(h, 28); return { kind: 'p', isPerson: true, isSkill: false, name: '@' + D.holders[h], sub: 'Origin on ' + M.holderNodes[h].length + ' skill' + (M.holderNodes[h].length === 1 ? '' : 's'), right: '', avUrl: a.url, go: () => this.selectPerson(h) }; });
        else results = m.nodes.slice(0, 8).map((i) => { const n = D.nodes[i]; return { kind: 'n', isPerson: false, isSkill: true, glyph: GLYPHS[M.sc[i]], color: 'rgb(' + INK[M.ci[i]] + ')', name: n[1], sub: n[9] >= 0 ? '@' + D.holders[n[9]] + '/' + n[10] : 'No named skill yet', right: starsText(M.rk[i]), go: () => { this.setState({ q: '' }); this.select(i, true); } }; });
      }
      const act = Math.min(s.active, Math.max(0, results.length - 1));
      results.forEach((r, k) => { r.domId = 'x3-opt-' + k; r.active = k === act ? 'true' : 'false'; });
      const resShow = !!(s.resOpen && s.q && m);

      /* inspector */
      let sv = {}, pv = {};
      const rowOf = (j) => ({ glyph: GLYPHS[M.sc[j]], color: 'rgb(' + INK[M.ci[j]] + ')', name: D.nodes[j][1], stars: starsText(M.rk[j]), go: () => this.select(j, true) });
      if (M && s.sel >= 0) {
        const i = s.sel, n = D.nodes[i], h = n[9], has = h >= 0, a = has ? avStyle(h, 40) : { url: '' };
        const hero = s.shape === 'hero', fruitOn = s.uni === 'fruit', anchorI = (hero ? M.anc.hero : M.anc.live)[i];
        const Y = (hero ? M.PS.hero.layout : M.PS.live.layout)[i * 3 + 1];
        const where = M.sc[i] === 3 && fruitOn && anchorI >= 0 ? 'Hanging from ' + D.nodes[anchorI][1]
          : M.sc[i] === 3 && !hero ? 'Outside the trunk, in the Unique ring'
          : hero ? (Y < -10 ? 'Roots, with the Basic skills' : Y < 140 ? 'Low crown, beside the trunk' : Y < 260 ? 'Boughs' : 'Crown')
          : (Y > 150 ? 'Crown' : Y > 0 ? 'Upper boughs' : Y > -110 ? 'Lower boughs, near the heartwood' : Y > -170 ? 'Collar' : 'Roots');
        const named = this.namedId(i);
        const inColl = s.coll.indexOf(i) >= 0;
        const lin = this.linFor === i && this.lin ? this.lin.size - 1 : lineageOf(M, i).size - 1;
        const sortRows = (arr) => arr.slice().sort((x, y) => M.rk[y] - M.rk[x]).slice(0, 12).map(rowOf);
        sv = {
          name: n[1], id: n[0], glyph: GLYPHS[M.sc[i]], color: 'rgb(' + INK[M.ci[i]] + ')', rankWord: wordFor(M.br[i], M.rk[i]), stars: starsText(M.rk[i]),
          hasHolder: has, vacant: !has, h: has ? D.holders[h] : '', slug: n[10], avUrl: a.url,
          originLine: (n[14] && n[14].length > 1 ? 'Shares Origin with ' + n[14].filter((k) => k !== h).map((k) => '@' + D.holders[k]).slice(0, 2).join(', ') + (n[14].length > 3 ? ' and ' + (n[14].length - 3) + ' more' : '') : 'Holds Origin' + (n[11] ? ' · “' + n[11] + '”' : '')), personAria: has ? 'Show every skill @' + D.holders[h] + ' holds Origin on' : '',
          openPerson: () => { if (has) this.selectPerson(h); },
          vacantLine: n[13] ? 'No holder yet. Origin needs a named skill at 2★ or above, and support skills never hold it. The first eligible (non-support) named skill to reach 2★ takes Origin.' : 'No named skill yet, so no holder. Push a repository that implements it. The first eligible (non-support) named skill to reach 2★ takes Origin.',
          isHole: M.sc[i] === 3, anchorLine: fruitOn && anchorI >= 0 ? 'It hangs as fruit from ' + D.nodes[anchorI][1] + (M.parents[i].indexOf(anchorI) >= 0 ? ', one of its prerequisites.' : M.children[i].indexOf(anchorI) >= 0 ? ', which builds on it.' : ', a bough in its own cluster.') : hero ? 'The hero tree places it by type, like any other skill.' : 'Uniques sit outside the trunk; ' + (M.sib[i] ? 'this one shares its anchor with ' + M.sib[i] + (M.sib[i] === 1 ? ' other.' : ' others.') : 'this one holds its anchor alone.'),
          summary: n[12] || 'No summary in the graph yet.', structLabel: GLYPHS[M.sc[i]] + ' ' + STRUCT[M.sc[i]] + (M.sc[i] >= 2 ? ' (rank branch, ' + (n[2] ? 'fusion' : 'basic') + ' type)' : ''),
          where: where, named: n[13] ? n[13] + ' in this bucket' : 'None yet', lineage: lin + ' skills before or after it',
          fly: () => this.flyTo(i, true), flyLabel: M.sc[i] === 3 ? 'Approach the event horizon' : 'Fly to it',
          dossier: () => { if (this.props.pick) { this.props.pick({ id: named, generic: n[0] }); if (this.props.onClose) this.props.onClose(); } else this.setState({ announce: 'The dossier opens inside the site prototype.' }); },
          canCollect: !!named && M.rk[i] >= 2, inColl: inColl ? 'true' : 'false', collectLabel: inColl ? 'In collection' : 'Add to collection',
          collect: () => { const c = s.coll.slice(); const k = c.indexOf(i); if (k >= 0) c.splice(k, 1); else c.push(i); set({ coll: c }); },
          cmd: named && M.rk[i] >= 2 ? 'gaia skills install ' + named : 'gaia push',
          copy: () => this.copy(named && M.rk[i] >= 2 ? 'gaia skills install ' + named : 'gaia push', 'one'),
          needs: sortRows(M.parents[i]), unlocks: sortRows(M.children[i]), nNeeds: M.parents[i].length, nUnlocks: M.children[i].length,
          noNeeds: !M.parents[i].length, noUnlocks: !M.children[i].length
        };
      }
      if (M && s.person >= 0) {
        const h = s.person, list = M.holderNodes[h].slice().sort((x, y) => M.rk[y] - M.rk[x]), a = avStyle(h, 66);
        pv = { h: D.holders[h], avUrl: a.url, avAlt: '@' + D.holders[h] + ' on GitHub', line: 'Origin on ' + list.length + ' skill' + (list.length === 1 ? '' : 's') + ' in this tree', items: list.map(rowOf), frame: () => this.frameSet(M.holderNodes[h]) };
      }

      const AL = ALTS[s.shape] || ALTS.live, altH = AL.top - AL.bot;
      const alts = AL.marks.map((a) => ({ label: a.label, top: ((AL.top - a.y) / altH * 100).toFixed(1), aria: 'Fly to the ' + a.label.toLowerCase(), go: () => this.toAltitude(a.y) }));
      const collItems = M ? s.coll.map((i) => ({ id: this.namedId(i), aria: 'Remove ' + this.namedId(i) + ' from the collection', remove: () => set({ coll: s.coll.filter((x) => x !== i) }) })) : [];
      const fly = s.mode === 'fly';
      const inline = this.props.inline !== false;
      return {
        inlineAttr: inline ? 'true' : 'false', role: inline ? 'region' : 'dialog', modal: inline ? 'false' : 'true',
        leaveLabel: inline ? 'Whole tree' : 'Leave 3D', leaveAria: inline ? 'Back to the whole tree' : 'Leave the 3D tree',
        leave: () => { if (!inline && this.props.onClose) this.props.onClose(); else { this.clearSel(); this.overview(false); } },
        loading: !s.ready && !s.failed, failed: s.failed, retry: () => this.load(),
        cvAria: M ? 'Yggdrasil in 3D: ' + M.N + ' skills on prerequisite links. Use the search, the lens and the skill panel to explore without a pointer.' : 'Yggdrasil in 3D, loading',
        nSkills: D ? D.counts.skills : '317', nLinks: D ? D.counts.links : '501', nUnique: D ? D.counts.unique : '31',
        q: s.q, onQ: (e) => { this.setState({ q: e.target.value, resOpen: true, active: 0, sel: e.target.value ? -1 : s.sel, person: e.target.value ? -1 : s.person }); },
        onQFocus: () => this.setState({ resOpen: true }),
        onQKey: (e) => {
          if (e.key === 'ArrowDown') { e.preventDefault(); this.setState({ active: Math.min(results.length - 1, act + 1) }); }
          else if (e.key === 'ArrowUp') { e.preventDefault(); this.setState({ active: Math.max(0, act - 1) }); }
          else if (e.key === 'Enter') { if (results[act]) { e.preventDefault(); results[act].go(); } }
          else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); if (s.q) this.setState({ q: '', resOpen: false }); else if (this.qEl) this.qEl.blur(); }
        },
        resOpen: resShow ? 'true' : 'false', resShow: resShow, results: results, noResults: resShow && !results.length, activeId: resShow && results.length ? 'x3-opt-' + act : '',
        isOrbit: fly ? 'false' : 'true', isFly: fly ? 'true' : 'false', setOrbit: () => set({ mode: 'orbit' }), setFly: () => set({ mode: 'fly', auto: false }),
        labelsText: ['Labels off', 'Ranked labels', 'All labels'][s.labels], labelsAria: 'Labels: ' + ['off', 'ranked skills only', 'all skills'][s.labels] + '. Press to change.', cycleLabels: () => set({ labels: (s.labels + 1) % 3 }),
        lensOpen: s.lens ? 'true' : 'false', lensShow: !!s.lens, toggleLens: () => set({ lens: !s.lens }),
        ladder: ladder, fork: fork, structs: structs, woodOn: s.wood ? 'true' : 'false', graftOn: s.graft ? 'true' : 'false',
        nWood: M ? M.nWood : 160, nGraft: M ? M.E - M.nWood : 341,
        toggleWood: () => set({ wood: !s.wood }), toggleGraft: () => set({ graft: !s.graft }),
        noFilters: noFilters ? 'true' : 'false', resetFilters: () => { this.hoverPreview = null; set({ filt: {}, sfilt: {}, wood: true, graft: true }); },
        inspNode: s.sel >= 0 && !!M, inspPerson: s.person >= 0 && !!M, inspOpen: s.sel >= 0 || s.person >= 0 ? 'true' : 'false', s: sv, p: pv, clearSel: () => this.clearSel(),
        copyLabel: s.copied === 'one' ? 'Copied' : 'Copy', copyAllLabel: s.copied === 'all' ? 'Copied' : 'Copy install commands',
        alts: alts, altRef: this.altRef,
        autoOn: s.auto ? 'true' : 'false', autoRunning: !!s.auto, autoStopped: !s.auto, autoAria: s.auto ? 'Stop the slow turn' : 'Start the slow turn', toggleAuto: () => { this.input(); set({ auto: !s.auto }); },
        resetView: () => { this.clearSel(); this.overview(false); }, random: () => this.random(), zoomIn: () => this.nudge(1), zoomOut: () => this.nudge(-1),
        spread: s.spread, onSpread: (e) => set({ spread: +e.target.value }),
        hintA: fly ? 'Drag to look ·' : 'Drag to orbit ·', hintB: fly ? 'to fly · Q E down, up' : 'to move · scroll to zoom',
        meterShow: !!s.meter,
        isLive: s.shape === 'live' ? 'true' : 'false', isHero: s.shape === 'hero' ? 'true' : 'false', isFruit: s.uni === 'fruit' ? 'true' : 'false', isUniLayout: s.uni === 'layout' ? 'true' : 'false',
        uniLayoutLabel: s.shape === 'hero' ? 'By type' : 'Outside ring',
        shapeLive: () => { if (s.shape !== 'live') { set({ shape: 'live' }); this.reframe(); } }, shapeHero: () => { if (s.shape !== 'hero') { set({ shape: 'hero' }); this.reframe(); } },
        uniFruit: () => set({ uni: 'fruit' }), uniLayout: () => set({ uni: 'layout' }),
        collShow: s.coll.length > 0, collCount: s.coll.length, collOpen: s.collOpen ? 'true' : 'false', collOpenShow: !!s.collOpen && s.coll.length > 0, toggleColl: () => set({ collOpen: !s.collOpen }),
        collItems: collItems, copyAll: () => this.copy(s.coll.map((i) => 'gaia skills install ' + this.namedId(i)).join('\n'), 'all'), clearColl: () => set({ coll: [], collOpen: false }),
        announce: s.announce,
        rootRef: this.rootRef, cvRef: this.cvRef, qRef: this.qRef, tipRef: this.tipRef, tipNameRef: this.tipNameRef, tipMetaRef: this.tipMetaRef, meterRef: this.meterRef,
        onKey: (e) => this.onKeyDown(e), onKeyUp: (e) => { const k = e.key.toLowerCase(); if (this.keys[k]) this.keys[k] = false; if (k === 'shift') this.keys.shift = false; }
      };
    }
    reframe() {
      clearTimeout(this.reT);
      this.reT = setTimeout(() => { if (!this.M) return; if (this.state.sel >= 0) this.flyTo(this.state.sel); else if (this.state.person >= 0) this.frameSet(this.M.holderNodes[this.state.person]); else this.overview(false); }, this.reduced ? 0 : 650);
    }
    namedId(i) { const n = this.M.D.nodes[i]; return n[9] >= 0 && n[10] ? this.M.D.holders[n[9]] + '/' + n[10] : ''; }
    nudge(dir) { this.input(); if (this.state.mode === 'fly') this.go({ tx: this.cam.tx + this.fwd()[0] * 120 * dir, ty: this.cam.ty + this.fwd()[1] * 120 * dir, tz: this.cam.tz + this.fwd()[2] * 120 * dir, d: this.cam.d, yaw: this.cam.yaw, pitch: this.cam.pitch }); else this.go(Object.assign({}, this.cam, { d: Math.max(14, Math.min(1900, this.cam.d * (dir > 0 ? 0.7 : 1.4))) })); }
    copy(text, which) {
      const done = () => { this.setState({ copied: which, announce: 'Copied to the clipboard' }); clearTimeout(this.copyT); this.copyT = setTimeout(() => this.setState({ copied: '' }), 1600); };
      try { navigator.clipboard.writeText(text).then(done, () => this.setState({ announce: 'Copy failed. Select the command and copy it by hand.' })); } catch (e) { this.setState({ announce: 'Copy failed. Select the command and copy it by hand.' }); }
    }
    onKeyDown(e) {
      const tag = e.target && e.target.tagName;
      const typing = tag === 'INPUT' || tag === 'TEXTAREA';
      const k = e.key.toLowerCase();
      if (k === 'tab' && !this.inline && this.root) {
        const f = Array.from(this.root.querySelectorAll('button, input, a[href], canvas[tabindex]')).filter((el) => el.offsetParent !== null);
        if (f.length) { const first = f[0], last = f[f.length - 1]; if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); } else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); } }
        return;
      }
      if (k === 'escape') {
        if (typing) return;
        e.preventDefault();
        if (this.state.q) this.setState({ q: '', resOpen: false });
        else if (this.state.sel >= 0 || this.state.person >= 0) this.clearSel();
        else if (this.state.lens && this.W < 760) this.setState({ lens: false });
        else if (!this.inline && this.props.onClose) this.props.onClose();
        return;
      }
      if (typing) return;
      if (k === '/' ) { e.preventDefault(); if (this.qEl) this.qEl.focus(); return; }
      if (['w', 'a', 's', 'd', 'q', 'e', 'arrowleft', 'arrowright', 'arrowup', 'arrowdown'].indexOf(k) >= 0) {
        if (tag === 'BUTTON' && k.indexOf('arrow') === 0) return;
        e.preventDefault(); this.keys[k] = true; this.keys.shift = e.shiftKey; this.input(); this.kick(); return;
      }
      if (k === 'r') { this.clearSel(); this.overview(false); }
      else if (k === 'f' && this.state.sel >= 0) this.flyTo(this.state.sel, true);
      else if (k === 'l') this.setState({ labels: (this.state.labels + 1) % 3 });
      else if (k === 'x') this.random();
      else if (k === ' ' && tag !== 'BUTTON') { e.preventDefault(); this.input(); this.setState({ auto: !this.state.auto }); }
      else if (k === '+' || k === '=') this.nudge(1);
      else if (k === '-') this.nudge(-1);
      else if (k === '`') this.setState({ meter: !this.state.meter });
    }
  }

  // The board's markup, bound to the values above.
  const TEMPLATE = "<div class=\"x3\" data-world=\"ygg\" data-weather=\"none\" data-inline=\"{{inlineAttr}}\" data-lens=\"{{lensOpen}}\" data-insp=\"{{inspOpen}}\" ref=\"{{rootRef}}\" role=\"{{role}}\" aria-modal=\"{{modal}}\" aria-label=\"Yggdrasil in 3D\" onKeyDown=\"{{onKey}}\" onKeyUp=\"{{onKeyUp}}\">\n  <canvas class=\"x3-cv\" ref=\"{{cvRef}}\" tabindex=\"0\" role=\"img\" data-keep=\"\"></canvas>\n  <div class=\"x3-scrim\" aria-hidden=\"true\"></div>\n\n  <sc-if value=\"{{loading}}\" hint-placeholder-val=\"{{false}}\"><div class=\"x3-state\"><p>Loading the tree</p></div></sc-if>\n  <sc-if value=\"{{failed}}\" hint-placeholder-val=\"{{false}}\"><div class=\"x3-state\"><div style=\"text-align: center\"><p>The tree did not load. Check the connection and try again.</p><button class=\"x3-btn\" onClick=\"{{retry}}\">Try again</button></div></div></sc-if>\n\n  <header class=\"x3-top\">\n    <button class=\"x3-btn x3-leave\" onClick=\"{{leave}}\" aria-label=\"{{leaveAria}}\" title=\"Leave 3D (Esc)\">\n      <svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M10 3.5L5.5 8l4.5 4.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"></path></svg><span>{{leaveLabel}}</span>\n    </button>\n    <div class=\"x3-title\"><b>Yggdrasil</b><span>{{nSkills}} skills · {{nLinks}} links · <i>{{nUnique}} Unique</i></span></div>\n    <div class=\"x3-search\">\n      <label>\n        <svg class=\"lead\" viewBox=\"0 0 24 24\" aria-hidden=\"true\"><circle cx=\"11\" cy=\"11\" r=\"6.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\"></circle><path d=\"M16 16l4.5 4.5\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\"></path></svg>\n        <span class=\"x3-sr\">Find a skill or a person in the tree</span>\n        <input ref=\"{{qRef}}\" type=\"text\" role=\"combobox\" aria-autocomplete=\"list\" aria-expanded=\"{{resOpen}}\" aria-controls=\"x3-results\" aria-activedescendant=\"{{activeId}}\" placeholder=\"Find a skill, or @person\" value=\"{{q}}\" onInput=\"{{onQ}}\" onKeyDown=\"{{onQKey}}\" onFocus=\"{{onQFocus}}\" autocomplete=\"off\" spellcheck=\"false\">\n        <span class=\"k\"><kbd>/</kbd></span>\n      </label>\n      <sc-if value=\"{{resShow}}\" hint-placeholder-val=\"{{false}}\">\n        <ul class=\"x3-results x3-surf\" id=\"x3-results\" role=\"listbox\" aria-label=\"Matches\">\n          <sc-for list=\"{{results}}\" as=\"r\" hint-placeholder-count=\"5\">\n            <li role=\"presentation\"><button class=\"x3-res\" id=\"{{r.domId}}\" role=\"option\" aria-selected=\"{{r.active}}\" onClick=\"{{r.go}}\" tabindex=\"-1\">\n              <sc-if value=\"{{r.isPerson}}\" hint-placeholder-val=\"{{false}}\"><span class=\"x3-av\" style=\"width: 28px; height: 28px; background-image: url('{{r.avUrl}}')\" aria-hidden=\"true\"></span></sc-if>\n              <sc-if value=\"{{r.isSkill}}\" hint-placeholder-val=\"{{true}}\"><span class=\"g\" style=\"color: {{r.color}}\" aria-hidden=\"true\">{{r.glyph}}</span></sc-if>\n              <span class=\"t\"><b>{{r.name}}</b><span>{{r.sub}}</span></span>\n              <span class=\"r\">{{r.right}}</span>\n            </button></li>\n          </sc-for>\n          <sc-if value=\"{{noResults}}\" hint-placeholder-val=\"{{false}}\"><li class=\"x3-noresult\">Nothing in the tree matches “{{q}}”. Try a capability, a skill id, or @ and a GitHub handle.</li></sc-if>\n        </ul>\n      </sc-if>\n    </div>\n    <div class=\"x3-tools\">\n      <div class=\"x3-seg wide\" role=\"group\" aria-label=\"Camera\">\n        <button onClick=\"{{setOrbit}}\" aria-pressed=\"{{isOrbit}}\" title=\"Drag turns the tree around a point\">Orbit</button>\n        <button onClick=\"{{setFly}}\" aria-pressed=\"{{isFly}}\" title=\"Drag looks around, WASD moves you through the tree\">Fly</button>\n      </div>\n      <button class=\"x3-btn wide\" onClick=\"{{cycleLabels}}\" aria-label=\"{{labelsAria}}\" title=\"Cycle labels (L)\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M2.5 4h11M2.5 8h7M2.5 12h9\" stroke=\"currentColor\" stroke-width=\"1.4\" stroke-linecap=\"round\"></path></svg><span class=\"x3-lbltext\">{{labelsText}}</span></button>\n      <button class=\"x3-btn\" onClick=\"{{toggleLens}}\" aria-expanded=\"{{lensOpen}}\" aria-controls=\"x3-lens\" title=\"Ranks and filters\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M2 4h12M4.5 8h7M7 12h2\" stroke=\"currentColor\" stroke-width=\"1.5\" stroke-linecap=\"round\"></path></svg><span>Lens</span></button>\n      <a class=\"x3-btn x3-icon wide\" href=\"{{gexf}}\" download=\"\" title=\"Download the graph as GEXF\" aria-label=\"Download the graph as GEXF\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M8 2.5v8M4.5 7.5L8 11l3.5-3.5M3 13.5h10\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.5\" stroke-linecap=\"round\" stroke-linejoin=\"round\"></path></svg></a>\n    </div>\n  </header>\n\n  <sc-if value=\"{{lensShow}}\" hint-placeholder-val=\"{{true}}\">\n    <aside class=\"x3-lens x3-surf\" id=\"x3-lens\" aria-label=\"Ranks and filters\">\n      <button class=\"x3-btn x3-icon ghost x3-lclose\" onClick=\"{{toggleLens}}\" aria-label=\"Close ranks and filters\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M4 4l8 8M12 4l-8 8\" stroke=\"currentColor\" stroke-width=\"1.5\" stroke-linecap=\"round\"></path></svg></button>\n      <section>\n        <h3>Rank</h3>\n        <p>Color is the best named skill’s rank. Press a row to filter.</p>\n        <sc-for list=\"{{ladder}}\" as=\"r\" hint-placeholder-count=\"3\">\n          <button class=\"x3-row\" onClick=\"{{r.toggle}}\" onMouseEnter=\"{{r.enter}}\" onMouseLeave=\"{{r.leave}}\" onFocus=\"{{r.enter}}\" onBlur=\"{{r.leave}}\" aria-pressed=\"{{r.pressed}}\" aria-disabled=\"{{r.disabled}}\"><span class=\"gl\" style=\"color: {{r.color}}\" aria-hidden=\"true\">●</span><span>{{r.label}}</span><span class=\"n\">{{r.n}}</span></button>\n        </sc-for>\n        <div class=\"x3-forkhead\" aria-hidden=\"true\"><span>◆ Suite</span><span>◉ Unique</span></div>\n        <div class=\"x3-fork\">\n          <sc-for list=\"{{fork}}\" as=\"r\" hint-placeholder-count=\"6\">\n            <button class=\"x3-row\" onClick=\"{{r.toggle}}\" onMouseEnter=\"{{r.enter}}\" onMouseLeave=\"{{r.leave}}\" onFocus=\"{{r.enter}}\" onBlur=\"{{r.leave}}\" aria-pressed=\"{{r.pressed}}\" aria-disabled=\"{{r.disabled}}\" aria-label=\"{{r.aria}}\"><span class=\"gl\" style=\"color: {{r.color}}\" aria-hidden=\"true\">{{r.glyph}}</span><span>{{r.label}}</span><span class=\"n\">{{r.n}}</span></button>\n          </sc-for>\n        </div>\n      </section>\n      <section>\n        <h3>Structure</h3>\n        <sc-for list=\"{{structs}}\" as=\"r\" hint-placeholder-count=\"4\">\n          <button class=\"x3-row\" onClick=\"{{r.toggle}}\" onMouseEnter=\"{{r.enter}}\" onMouseLeave=\"{{r.leave}}\" onFocus=\"{{r.enter}}\" onBlur=\"{{r.leave}}\" aria-pressed=\"{{r.pressed}}\"><span class=\"gl\" aria-hidden=\"true\">{{r.glyph}}</span><span>{{r.label}}</span><span class=\"n\">{{r.n}}</span></button>\n        </sc-for>\n      </section>\n      <section>\n        <h3>Links</h3>\n        <button class=\"x3-row\" onClick=\"{{toggleWood}}\" aria-pressed=\"{{woodOn}}\"><span class=\"gl\" aria-hidden=\"true\">┃</span><span>Trunk and boughs</span><span class=\"n\">{{nWood}}</span></button>\n        <button class=\"x3-row\" onClick=\"{{toggleGraft}}\" aria-pressed=\"{{graftOn}}\"><span class=\"gl\" aria-hidden=\"true\">╱</span><span>Other prerequisites</span><span class=\"n\">{{nGraft}}</span></button>\n        <div class=\"x3-foot\"><button class=\"x3-btn\" onClick=\"{{resetFilters}}\" aria-disabled=\"{{noFilters}}\">Clear filters</button></div>\n      </section>\n    </aside>\n  </sc-if>\n\n  <sc-if value=\"{{inspNode}}\" hint-placeholder-val=\"{{false}}\">\n    <aside class=\"x3-insp x3-surf\" aria-label=\"Selected skill\">\n      <div class=\"x3-ih\">\n        <span class=\"x3-chip\" style=\"color: {{s.color}}\">{{s.glyph}} {{s.rankWord}} · {{s.stars}}</span>\n        <button class=\"x3-btn x3-icon ghost\" onClick=\"{{clearSel}}\" aria-label=\"Close skill details\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M4 4l8 8M12 4l-8 8\" stroke=\"currentColor\" stroke-width=\"1.5\" stroke-linecap=\"round\"></path></svg></button>\n      </div>\n      <h2 class=\"x3-name\">{{s.name}}</h2>\n      <p class=\"x3-id\">/{{s.id}}</p>\n      <sc-if value=\"{{s.hasHolder}}\" hint-placeholder-val=\"{{true}}\">\n        <button class=\"x3-person\" onClick=\"{{s.openPerson}}\" style=\"width: 100%; cursor: pointer; text-align: left; color: inherit; font: inherit\" aria-label=\"{{s.personAria}}\">\n          <span class=\"x3-avw\" style=\"width: 55px; height: 55px\"><span class=\"x3-av\" style=\"width: 40px; height: 40px; background-image: url('{{s.avUrl}}')\"></span><img class=\"x3-wr\" src=\"{{wreath}}\" alt=\"\" aria-hidden=\"true\"></span>\n          <span class=\"pt\"><b>@{{s.h}}</b><span class=\"slug\">/{{s.slug}}</span><span class=\"fine\">{{s.originLine}}</span></span>\n        </button>\n      </sc-if>\n      <sc-if value=\"{{s.vacant}}\" hint-placeholder-val=\"{{false}}\">\n        <div class=\"x3-vacant\"><span class=\"seat\" aria-hidden=\"true\">{{s.glyph}}</span><span>{{s.vacantLine}}</span></div>\n      </sc-if>\n      <sc-if value=\"{{s.isHole}}\" hint-placeholder-val=\"{{false}}\">\n        <div class=\"x3-bh\"><b style=\"color: {{s.color}}\">{{s.rankWord}}.</b> Carried to this rank alone, with no suite beneath it. {{s.anchorLine}}</div>\n      </sc-if>\n      <p class=\"x3-sum\">{{s.summary}}</p>\n      <dl class=\"x3-facts\">\n        <dt>Structure</dt><dd>{{s.structLabel}}</dd>\n        <dt>Where</dt><dd>{{s.where}}</dd>\n        <dt>Named skills</dt><dd>{{s.named}}</dd>\n        <dt>Lineage</dt><dd>{{s.lineage}}</dd>\n      </dl>\n      <div class=\"x3-acts\">\n        <button class=\"x3-btn solid\" onClick=\"{{s.fly}}\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M2.5 8h9M8.5 4.5L12 8l-3.5 3.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"></path></svg>{{s.flyLabel}}</button>\n        <sc-if value=\"{{s.hasHolder}}\" hint-placeholder-val=\"{{true}}\"><button class=\"x3-btn\" onClick=\"{{s.dossier}}\">Open dossier</button></sc-if>\n        <sc-if value=\"{{s.canCollect}}\" hint-placeholder-val=\"{{true}}\"><button class=\"x3-btn\" onClick=\"{{s.collect}}\" aria-pressed=\"{{s.inColl}}\">{{s.collectLabel}}</button></sc-if>\n      </div>\n      <div class=\"x3-cmd\"><code>{{s.cmd}}</code><button class=\"x3-btn\" onClick=\"{{s.copy}}\">{{copyLabel}}</button></div>\n      <div class=\"x3-lin\">\n        <h3><span>Needs</span><span>{{s.nNeeds}}</span></h3>\n        <ul>\n          <sc-for list=\"{{s.needs}}\" as=\"r\" hint-placeholder-count=\"2\">\n            <li><button onClick=\"{{r.go}}\"><span style=\"color: {{r.color}}\" aria-hidden=\"true\">{{r.glyph}}</span><span>{{r.name}}</span><span class=\"r\">{{r.stars}}</span></button></li>\n          </sc-for>\n        </ul>\n        <sc-if value=\"{{s.noNeeds}}\" hint-placeholder-val=\"{{false}}\"><p class=\"none\">A root capability. Nothing comes before it.</p></sc-if>\n      </div>\n      <div class=\"x3-lin\">\n        <h3><span>Unlocks</span><span>{{s.nUnlocks}}</span></h3>\n        <ul>\n          <sc-for list=\"{{s.unlocks}}\" as=\"r\" hint-placeholder-count=\"2\">\n            <li><button onClick=\"{{r.go}}\"><span style=\"color: {{r.color}}\" aria-hidden=\"true\">{{r.glyph}}</span><span>{{r.name}}</span><span class=\"r\">{{r.stars}}</span></button></li>\n          </sc-for>\n        </ul>\n        <sc-if value=\"{{s.noUnlocks}}\" hint-placeholder-val=\"{{false}}\"><p class=\"none\">Nothing builds on it yet.</p></sc-if>\n      </div>\n    </aside>\n  </sc-if>\n\n  <sc-if value=\"{{inspPerson}}\" hint-placeholder-val=\"{{false}}\">\n    <aside class=\"x3-insp x3-surf\" aria-label=\"Selected person\">\n      <div class=\"x3-ih\">\n        <span class=\"x3-chip\" style=\"color: var(--accent-ink)\">Origin holder</span>\n        <button class=\"x3-btn x3-icon ghost\" onClick=\"{{clearSel}}\" aria-label=\"Close person details\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M4 4l8 8M12 4l-8 8\" stroke=\"currentColor\" stroke-width=\"1.5\" stroke-linecap=\"round\"></path></svg></button>\n      </div>\n      <div style=\"display: flex; align-items: center; gap: 1rem; margin-top: 1rem\">\n        <span class=\"x3-avw\" style=\"width: 90px; height: 90px\"><span class=\"x3-av\" style=\"width: 66px; height: 66px; background-image: url('{{p.avUrl}}')\" role=\"img\" aria-label=\"{{p.avAlt}}\"></span><img class=\"x3-wr\" src=\"{{wreath}}\" alt=\"\" aria-hidden=\"true\"></span>\n        <div><h2 class=\"x3-name\" style=\"margin: 0\">@{{p.h}}</h2><p class=\"x3-id\" style=\"margin-top: .3rem\">{{p.line}}</p></div>\n      </div>\n      <p class=\"x3-sum\">Their skills are lit across the tree. Pick one to fly there.</p>\n      <ul class=\"x3-plist x3-lin\">\n        <sc-for list=\"{{p.items}}\" as=\"r\" hint-placeholder-count=\"3\">\n          <li><button onClick=\"{{r.go}}\"><span style=\"color: {{r.color}}\" aria-hidden=\"true\">{{r.glyph}}</span><span>{{r.name}}</span><span class=\"r\">{{r.stars}}</span></button></li>\n        </sc-for>\n      </ul>\n      <div class=\"x3-acts\"><button class=\"x3-btn\" onClick=\"{{p.frame}}\">Frame all of them</button></div>\n    </aside>\n  </sc-if>\n\n  <div class=\"x3-alt\" aria-label=\"Altitude in the tree\" role=\"group\">\n    <span class=\"cap\">Altitude</span>\n    <span class=\"rail\" aria-hidden=\"true\"></span>\n    <span class=\"cam\" ref=\"{{altRef}}\" aria-hidden=\"true\" data-keep=\"\"><svg viewBox=\"0 0 13 13\"><path d=\"M1 6.5L11.5 1v11z\" fill=\"currentColor\" style=\"color: var(--accent)\"></path></svg></span>\n    <sc-for list=\"{{alts}}\" as=\"a\" hint-placeholder-count=\"4\">\n      <button style=\"top: {{a.top}}%\" onClick=\"{{a.go}}\" aria-label=\"{{a.aria}}\">{{a.label}}</button>\n    </sc-for>\n  </div>\n\n  <div class=\"x3-dock x3-surf\" role=\"toolbar\" aria-label=\"Camera controls\">\n    <button class=\"x3-btn ghost x3-icon\" onClick=\"{{toggleAuto}}\" aria-pressed=\"{{autoOn}}\" aria-label=\"{{autoAria}}\" title=\"Slow turn (Space)\">\n      <sc-if value=\"{{autoRunning}}\" hint-placeholder-val=\"{{true}}\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M5.5 3.5v9M10.5 3.5v9\" stroke=\"currentColor\" stroke-width=\"1.7\" stroke-linecap=\"round\"></path></svg></sc-if>\n      <sc-if value=\"{{autoStopped}}\" hint-placeholder-val=\"{{false}}\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M5 3.2l7.5 4.8L5 12.8z\" fill=\"currentColor\"></path></svg></sc-if>\n    </button>\n    <button class=\"x3-btn ghost x3-icon\" onClick=\"{{resetView}}\" aria-label=\"Back to the whole tree\" title=\"Whole tree (R)\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M3.2 6.2A5 5 0 1 1 3 9.5\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.5\" stroke-linecap=\"round\"></path><path d=\"M2.8 2.8v3.6h3.6\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.5\" stroke-linecap=\"round\" stroke-linejoin=\"round\"></path></svg></button>\n    <button class=\"x3-btn ghost x3-icon\" onClick=\"{{random}}\" aria-label=\"Fly to a random named skill\" title=\"Random skill (X)\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M8 1.8l1.5 4.2 4.2 1.5-4.2 1.5L8 13.2 6.5 9 2.3 7.5 6.5 6z\" fill=\"currentColor\"></path><path d=\"M13 11.6l.5 1.4 1.4.5-1.4.5-.5 1.4-.5-1.4-1.4-.5 1.4-.5z\" fill=\"currentColor\"></path></svg></button>\n    <button class=\"x3-btn ghost x3-icon\" onClick=\"{{zoomOut}}\" aria-label=\"Move back\" title=\"Move back (S)\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M3.5 8h9\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\"></path></svg></button>\n    <button class=\"x3-btn ghost x3-icon\" onClick=\"{{zoomIn}}\" aria-label=\"Move closer\" title=\"Move closer (W)\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M3.5 8h9M8 3.5v9\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\"></path></svg></button>\n    <span class=\"sep\" aria-hidden=\"true\"></span>\n    <label class=\"x3-spread\"><span>Spread</span><input type=\"range\" min=\"70\" max=\"160\" value=\"{{spread}}\" onInput=\"{{onSpread}}\" aria-label=\"Spread the tree apart\"></label>\n    <span class=\"sep wide\" aria-hidden=\"true\"></span>\n    <span class=\"x3-keys\" aria-hidden=\"true\">{{hintA}} <kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> {{hintB}}</span>\n\n  </div>\n\n  <div class=\"x3-coll\">\n    <sc-if value=\"{{collOpenShow}}\" hint-placeholder-val=\"{{false}}\">\n      <div class=\"x3-tray x3-surf\" id=\"x3-tray\">\n        <ul>\n          <sc-for list=\"{{collItems}}\" as=\"c\" hint-placeholder-count=\"2\">\n            <li><span>{{c.id}}</span><button class=\"x3-btn ghost\" onClick=\"{{c.remove}}\" aria-label=\"{{c.aria}}\">Remove</button></li>\n          </sc-for>\n        </ul>\n        <div style=\"display: flex; gap: .4rem\"><button class=\"x3-btn\" onClick=\"{{copyAll}}\">{{copyAllLabel}}</button><button class=\"x3-btn ghost\" onClick=\"{{clearColl}}\">Empty</button></div>\n      </div>\n    </sc-if>\n    <sc-if value=\"{{collShow}}\" hint-placeholder-val=\"{{false}}\">\n      <button class=\"x3-btn\" onClick=\"{{toggleColl}}\" aria-expanded=\"{{collOpen}}\" aria-controls=\"x3-tray\"><svg viewBox=\"0 0 16 16\" aria-hidden=\"true\"><path d=\"M3 4.5h10l-1 8H4z M6 4.5V3.2h4v1.3\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.4\" stroke-linejoin=\"round\"></path></svg>Collection · {{collCount}}</button>\n    </sc-if>\n  </div>\n\n  <div class=\"x3-tip x3-surf\" ref=\"{{tipRef}}\" aria-hidden=\"true\" data-keep=\"\"><b ref=\"{{tipNameRef}}\"></b><span ref=\"{{tipMetaRef}}\"></span></div>\n  <sc-if value=\"{{meterShow}}\" hint-placeholder-val=\"{{false}}\"><div class=\"x3-meter x3-surf\" ref=\"{{meterRef}}\" aria-live=\"off\" data-keep=\"\">measuring</div></sc-if>\n  <div class=\"x3-sr\" aria-live=\"polite\">{{announce}}</div>\n</div>";

  // ── Open and close ─────────────────────────────────────────────────────────
  let current = null;
  let host = null;
  let opener = null;

  function close() {
    if (!current) return;
    current.unmount();
    current = null;
    host.remove();
    host = null;
    if (opener && opener.focus && document.contains(opener)) opener.focus();
    opener = null;
  }

  function open(options) {
    if (current || document.documentElement.dataset.world === 'arbor') return;
    readPalette();
    opener = document.activeElement;
    host = document.createElement('div');
    host.className = 'x3-host';
    document.body.appendChild(host);
    current = new Explorer({
      inline: false,
      startFocus: (options && options.focus) || '',
      onClose: close,
      pick: function (target) { window.location.href = A.href('dossier', { id: target.id }); },
    });
    current.mount(host);
  }

  document.addEventListener('click', function (event) {
    const trigger = event.target.closest && event.target.closest('[data-explore-3d]');
    if (!trigger) return;
    event.preventDefault();
    open({ focus: trigger.getAttribute('data-explore-3d') || '' });
  });

  if (A.onWorld) A.onWorld(function () { close(); });

  window.GaiaExplorer3D = { open: open, close: close };
}());
