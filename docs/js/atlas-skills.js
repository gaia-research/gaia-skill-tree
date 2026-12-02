/**
 * atlas-skills.js — Skills: Ledger, Specimens, By capability, Flow.
 * Ported from the prototype board Skills.dc.html.
 *
 * Data: the registry (docs/graph/gaia.json, docs/graph/named/index.json) and, for the
 * Arbor lens, the pinned runtime subjects and declared relations (docs/graph/arbor).
 * The whole record is listed, not a sample.
 *
 * A named skill at one star or below is not yet named: its holder is withheld. It is
 * listed by its slug with no handle, no portrait and no link that would carry the handle.
 *
 * The view, the search and the filters live in the URL (?view=, ?q=, ?f=), so a filtered
 * list can be linked to.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;
  const raw = A.raw;

  const LENS = raw('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.6"></circle><path d="M16 16l4.5 4.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"></path></svg>');
  const LINK = raw('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6.5 9.5l3-3M5 7.5 3.6 8.9a2.5 2.5 0 0 0 3.5 3.5L8.5 11M11 8.5l1.4-1.4a2.5 2.5 0 0 0-3.5-3.5L7.5 5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg>');
  const REDACTED = '████████';
  const VIEWS = [['ledger', 'Ledger'], ['plates', 'Specimens'], ['cap', 'By capability'], ['flow', 'Flow']];
  const FACETS_YGG = [['l6', '6★'], ['l5', '5★'], ['l4', '4★'], ['l3', '3★'], ['l2', '2★ and below'], ['suite', '◆ Suite branch'], ['unique', '◉ Unique branch'], ['origin', 'Origin holders']];
  const FACETS_ARBOR = [['pinned', 'Pinned subjects'], ['rel', 'With declared relations'], ['fusion', '◇ Fusion capability'], ['basic', '○ Basic capability']];

  function glyph(s) {
    if (s.lv >= 4 && s.br === 'unique') return ['◉', 'var(--rank-4-unique-ink)'];
    if (s.br === 'suite' && s.lv >= 4) return ['◆', 'var(--rank-' + s.lv + ')'];
    return s.gType === 'fusion' ? ['◇', 'var(--tier-fusion)'] : ['○', 'var(--tier-basic)'];
  }

  function rankColor(rank, unique) {
    if (rank >= 4 && unique) return rank >= 6 ? 'var(--rank-6-unique)' : 'var(--rank-' + rank + '-unique-ink)';
    return rank >= 5 ? 'var(--apex-gold)' : 'var(--rank-' + rank + ')';
  }

  // ── Data ───────────────────────────────────────────────────────────────
  function load() {
    return Promise.all([A.registry(), A.load('arborRuntime'), A.load('arborEdges')]).then(function (parts) {
      const reg = parts[0];
      const pinned = {};
      (parts[1].subjects || []).forEach(function (s) { if (s.applicable) pinned[s.id] = true; });
      const relCount = {};
      (parts[2].edges || []).forEach(function (edge) {
        const ends = A.edgeEnds(edge);
        if (!ends) return;
        [ends.from, ends.to].forEach(function (id) { relCount[id] = (relCount[id] || 0) + 1; });
      });
      const skills = reg.ranked.map(function (s) {
        const generic = reg.generics[s.g] || {};
        return Object.assign({}, s, { gType: generic.type || s.type || 'basic', pinned: !!pinned[s.id], rels: relCount[s.id] || 0, entry: null });
      });

      // The capability graph, for Flow: every generic, its prerequisites, its depth.
      const generics = reg.graph.skills || [];
      const index = {};
      generics.forEach(function (g, i) { index[g.id] = i; });
      const par = generics.map(function (g) {
        return (g.prerequisites || []).map(function (id) { return index[id]; }).filter(function (i) { return i != null; });
      });
      const chi = generics.map(function () { return []; });
      par.forEach(function (list, i) { list.forEach(function (p) { chi[p].push(i); }); });
      const depth = new Array(generics.length).fill(-1);
      function dep(i) {
        if (depth[i] >= 0) return depth[i];
        depth[i] = 0;
        let most = -1;
        par[i].forEach(function (p) { most = Math.max(most, dep(p)); });
        depth[i] = most + 1;
        return depth[i];
      }
      for (let i = 0; i < generics.length; i++) dep(i);
      let edges = 0;
      par.forEach(function (list) { edges += list.length; });

      return {
        skills: skills,
        resolveId: reg.resolveId,
        total: reg.counts.named,
        flow: { g: generics.map(function (g) { return { id: g.id, name: g.name || g.id, fusion: g.type === 'fusion' }; }), index: index, par: par, chi: chi, depth: depth, edges: edges },
      };
    });
  }

  // ── Filtering ──────────────────────────────────────────────────────────
  function matches(s, state, arbor) {
    const q = state.q.trim().toLowerCase();
    const f = state.f;
    // The holder of a skill that is not yet named is not searchable either.
    const text = ((s.redacted ? s.slug : s.id) + ' ' + s.gName + ' ' + (s.title || '')).toLowerCase();
    if (q && text.indexOf(q) < 0) return false;
    if (arbor) {
      if (f.pinned && !s.pinned) return false;
      if (f.rel && !s.rels) return false;
      if ((f.fusion || f.basic) && !((f.fusion && s.gType === 'fusion') || (f.basic && s.gType === 'basic'))) return false;
      return true;
    }
    const anyLevel = f.l6 || f.l5 || f.l4 || f.l3 || f.l2;
    if (anyLevel && !((f.l6 && s.lv >= 6) || (f.l5 && s.lv === 5) || (f.l4 && s.lv === 4) || (f.l3 && s.lv === 3) || (f.l2 && s.lv <= 2))) return false;
    if ((f.suite || f.unique) && !((f.suite && s.br === 'suite') || (f.unique && s.br === 'unique'))) return false;
    if (f.origin && !s.o) return false;
    return true;
  }

  function shownName(s, arbor) {
    if (arbor) return (s.redacted ? REDACTED : s.c) + '/' + s.slug;
    return '/' + s.slug;
  }

  function pinLabel(s) {
    return s.pinned ? (s.rels ? 'pinned · ' + s.rels + ' declared' : 'pinned') : 'not yet pinned';
  }

  function holder(s) {
    return s.redacted
      ? html`<span class="small withheld" aria-label="Contributor not yet revealed">@[anonymous]</span>`
      : html`<span class="handle small">@${s.c}</span>`;
  }

  function portrait(s, className, size) {
    return s.redacted
      ? html`<span class="${className} lav-none" aria-hidden="true"></span>`
      : html`<img class="${className}" src="${A.avatar(s.c, size * 2)}" alt="" width="${size}" height="${size}" loading="lazy" decoding="async">`;
  }

  /** A row or card opens the dossier, unless that link would carry a withheld handle. */
  function opener(s, className, inner, extra) {
    return s.redacted
      ? html`<div class="${className} is-closed" ${raw(extra || '')}>${inner}</div>`
      : html`<a class="${className}" href="${A.href('dossier', { id: s.id })}" ${raw(extra || '')}>${inner}</a>`;
  }

  // ── Ledger ─────────────────────────────────────────────────────────────
  function ledgerRow(s, arbor, inGroup) {
    const gl = glyph(s);
    const level = arbor ? 0 : s.lv;
    const branch = s.br === 'unique' ? 'unique' : 'suite';
    const mark = arbor
      ? html`<span class="gl" aria-hidden="true">${s.pinned ? '●' : '□'}</span>`
      : html`<span class="gl" aria-hidden="true" style="color: ${gl[1]}">${gl[0]}</span>`;
    const who = html`<span class="who"><span class="sk-name" data-l="${level}" data-b="${branch}">${shownName(s, arbor)}</span><span class="fine">${s.title || ''}</span></span>`;
    const by = html`<span class="who c3"><span class="row gap-2">${portrait(s, 'lav', 22)}${holder(s)}</span>${inGroup ? '' : html`<span class="starless small">${s.gName}</span>`}</span>`;
    if (inGroup) {
      return opener(s, 'srow ' + (arbor ? 'arow' : ''), html`${mark}${who}${by}
        <span class="c4"><span class="hud">${arbor ? pinLabel(s) : (s.o ? 'Origin' : '')}</span></span>
        ${arbor ? html`<span><span class="unknown">Hell-Heaven not measured</span></span>` : html`<span><span class="rk" data-l="${s.lv}" data-b="${branch}">${A.rankName(s.lv, s.br)}</span></span>`}`, 'role="listitem"');
    }
    const inner = arbor
      ? html`${mark}${who}${by}
        <span class="c4"><span class="hud pin">${pinLabel(s)}</span></span>
        <span><span class="unknown">Hell-Heaven not measured</span></span>`
      : html`${mark}${who}${by}
        <span class="c4"><span class="rk" data-l="${s.lv}" data-b="${branch}">${A.rankName(s.lv, s.br)}</span></span>
        <span><span class="row gap-2"><span class="meter sm grow"><i style="width: ${A.meterPct(s.tm)}%"></i></span><span class="num small tm">${s.tm != null ? s.tm.toFixed(2) : 'n/a'}</span></span></span>
        <span class="metal gr" data-g="${s.gr || '-'}">${s.gr || '-'}</span>`;
    return opener(s, 'srow ' + (arbor ? 'arow' : ''), inner, 'role="listitem"');
  }

  // ── Specimens ──────────────────────────────────────────────────────────
  function plateCard(s, arbor) {
    const branch = s.br === 'unique' ? 'unique' : 'suite';
    const hasMedallion = !arbor && s.lv >= 1;
    const head = hasMedallion
      ? html`<span class="pc-av">${portrait(s, 'ph2', 84)}${s.o && !s.redacted ? html`<img class="wr" src="${A.wreath()}" alt="" loading="lazy" decoding="async">` : ''}<img class="md" src="${A.medallion(s.lv, s.br)}" alt="${A.rankName(s.lv, s.br)} medallion" width="44" height="44" loading="lazy" decoding="async"></span>`
      : html`<span class="ph">${arbor ? (s.pinned ? 'pinned' : 'unpinned') : 'no medallion'}</span>`;
    return html`<div class="plate-card">
      ${s.redacted ? '' : html`<a class="pc-open" href="${A.href('dossier', { id: s.id })}" aria-label="Open /${s.slug} by @${s.c}"></a>`}
      ${head}
      <span class="sk-name" data-l="${arbor ? 0 : s.lv}" data-b="${branch}">${shownName(s, arbor)}</span>
      <span class="fine">${s.title || ''}</span>
      ${holder(s)}
      ${arbor ? html`<span class="hud">${pinLabel(s)}</span>` : html`<span class="row gap-1 wrapx"><span class="rk" data-l="${s.lv}" data-b="${branch}">${A.rankName(s.lv, s.br)}</span><span class="metal gr-sm" data-g="${s.gr || '-'}">${s.gr || '-'}</span></span>`}
      ${arbor || s.redacted || s.lv < 2 ? '' : html`<button class="pc-share plaque__share-btn" type="button" data-skill-id="${s.id}" aria-label="Share the /${s.slug} plaque">${LINK}Share plaque</button>`}
    </div>`;
  }

  // ── By capability ──────────────────────────────────────────────────────
  // Within a capability its Origin holders lead, then rank, Trust Magnitude and id (META §6.1, the
  // same order as originFirstSortKey in scripts/generateNamedIndex.py). Only this view reorders:
  // the Ledger, Specimens and Flow keep the registry's ranked order. Arbor has no rank and keeps its own.
  function isOrigin(s) { return s.o === true || !!(s.entry && s.entry.role === 'origin'); }
  function originFirst(a, b) {
    return (isOrigin(b) - isOrigin(a)) || (b.lv - a.lv) || ((b.tm || 0) - (a.tm || 0)) || a.id.localeCompare(b.id);
  }

  function byCapability(rows, arbor) {
    const groups = {};
    rows.forEach(function (s) {
      const g = groups[s.g] || (groups[s.g] = { name: s.gName, type: s.gType, items: [], top: 0 });
      g.items.push(s);
      g.top = Math.max(g.top, s.lv);
    });
    if (!arbor) Object.keys(groups).forEach(function (key) { groups[key].items.sort(originFirst); });
    const order = Object.keys(groups).sort(function (a, b) {
      return (arbor ? 0 : groups[b].top - groups[a].top) || groups[b].items.length - groups[a].items.length || groups[a].name.localeCompare(groups[b].name);
    });
    return html`<div>${order.map(function (key) {
      const g = groups[key];
      const meta = (g.type === 'fusion' ? '◇ Fusion' : '○ Basic') + (arbor ? '' : ' · effective rank ' + g.top + '★') + ' · ' + g.items.length + ' shown';
      return html`<div class="cap-group" data-key="${key}">
        <div class="cap-head"><h2 class="starless cap-name">${g.name}</h2><span class="hud">${meta}</span></div>
        <div class="rows" role="list">${g.items.map(function (s) { return ledgerRow(s, arbor, true); })}</div>
      </div>`;
    })}</div>`;
  }

  // ── Flow ───────────────────────────────────────────────────────────────
  // One orb per generic capability, showing its highest-standing named skill among the
  // rows that match. Lines are drawn after layout, from each prerequisite to what is built on it.
  function flowModel(state, rows, arbor) {
    const fl = state.flow;
    const featured = new Array(fl.g.length).fill(null);
    rows.forEach(function (s) {
      const i = fl.index[s.g];
      if (i == null) return;
      const c = featured[i];
      if (!c || (s.o && !c.o) || (s.o === c.o && s.lv > c.lv)) featured[i] = s;
    });
    function label(i) {
      const c = featured[i];
      return c ? (c.redacted ? REDACTED : c.c) + '/' + c.slug : fl.g[i].id;
    }
    function rankOf(i) { return featured[i] ? featured[i].lv : 0; }
    function uniqueOf(i) { return !!featured[i] && featured[i].br === 'unique'; }
    const zones = [];
    if (arbor) {
      const most = Math.max.apply(null, fl.depth);
      for (let d = most; d >= 0; d--) {
        const ids = [];
        fl.depth.forEach(function (value, i) { if (value === d) ids.push(i); });
        ids.sort(function (x, y) { return (featured[y] ? 1 : 0) - (featured[x] ? 1 : 0) || label(x).localeCompare(label(y)); });
        const named = ids.filter(function (i) { return featured[i]; }).length;
        zones.push({ word: 'Layer ' + d, kind: d === 0 ? 'No prerequisites' : '', color: 'var(--ink-2)', ids: ids, med: '', named: named });
      }
    } else {
      const by = {};
      fl.g.forEach(function (g, i) {
        const r = rankOf(i);
        const key = r >= 4 ? r + (uniqueOf(i) ? 'u' : 's') : String(r);
        (by[key] = by[key] || []).push(i);
      });
      const sorter = function (x, y) { return (rankOf(y) - rankOf(x)) || label(x).localeCompare(label(y)); };
      for (let r = 6; r >= 0; r--) {
        if (r < 4) {
          const ids = (by[String(r)] || []).slice().sort(sorter);
          if (!ids.length && r > 0) continue;
          zones.push({ word: A.rankWord(r, 'suite') + ' · ' + r + '★', kind: r === 0 ? 'Starless' : '', color: rankColor(r, false), ids: ids, med: r > 0 ? A.medallion(r, 'suite') : '' });
          continue;
        }
        ['u', 's'].forEach(function (b) {
          const ids = (by[r + b] || []).slice().sort(sorter);
          if (!ids.length) return;
          zones.push({ word: A.rankWord(r, b === 'u' ? 'unique' : 'suite') + ' · ' + r + '★', kind: b === 'u' ? 'Standalone' : 'Suite', color: rankColor(r, b === 'u'), ids: ids, med: A.medallion(r, b === 'u' ? 'unique' : 'suite') });
        });
      }
    }
    let namedNodes = 0;
    featured.forEach(function (c) { if (c) namedNodes += 1; });
    return { zones: zones, featured: featured, label: label, namedNodes: namedNodes };
  }

  function flowView(state, model, arbor) {
    const fl = state.flow;
    return html`<div class="flow" data-flow>
      <svg class="flow-svg" data-keep aria-hidden="true"></svg>
      <div class="flow-legend hud" role="note">
        <span class="lg"><i></i>${arbor ? 'Named skill (one per capability)' : 'Named skill, ring colour is its rank'}</span>
        <span class="lg"><i class="d"></i>No named skill yet</span>
        ${arbor ? html`<span class="lg"><i class="pin"></i>Pinned subject</span>` : ''}
        <span>${arbor ? 'Layers count the longest chain of prerequisites beneath a capability. Lines run from a prerequisite up to what is built on it.' : 'Lines run from a prerequisite up to the skill built on it. Each capability shows its highest-ranked implementation.'}</span>
      </div>
      ${model.zones.map(function (z) {
        return html`<section class="zone" style="--zc: ${z.color}">
          <div class="zone-h">
            ${z.med && !arbor ? html`<img class="zm" src="${z.med}" alt="" width="24" height="24" loading="lazy">` : ''}
            <span class="zone-word">${z.word}</span>
            ${z.kind ? html`<span class="zone-kind">${z.kind}</span>` : ''}
            <span class="hud">${z.ids.length} ${z.ids.length === 1 ? 'skill' : 'skills'}${arbor && z.named ? ' · ' + z.named + ' with a named skill' : ''}</span>
          </div>
          <div class="zone-nodes">${z.ids.map(function (i) {
            const c = model.featured[i];
            const colour = arbor ? (c ? (c.pinned ? 'var(--accent)' : 'var(--ink-2)') : 'var(--ink-3)') : (c ? z.color : 'var(--ink-3)');
            let hash = 0;
            const id = fl.g[i].id;
            for (let k = 0; k < id.length; k++) hash = (Math.imul(31, hash) + id.charCodeAt(k)) | 0;
            const aria = c
              ? model.label(i) + (arbor ? '' : ', ' + A.rankName(c.lv, c.br)) + (c.o && !arbor ? ', Origin' : '')
              : fl.g[i].name + ', no named skill yet';
            return html`<button class="orb ${c ? '' : 'ghost'}" type="button" data-i="${i}" data-oc="${colour}" style="--oc: ${colour}; --sy: ${Math.abs(hash) % 14}px" aria-label="${aria}"><span class="o">${c && !c.redacted ? html`<img src="${A.avatar(c.c, 56)}" alt="" loading="lazy" decoding="async">` : ''}</span><span class="lab" aria-hidden="true">${model.label(i)}</span></button>`;
          })}</div>
        </section>`;
      })}
      <div class="flow-read" aria-live="polite">
        <div class="fr-main"><span class="fr-name" data-k="name">Trace a skill's lineage</span><span class="small" data-k="sub">Hover, focus or tap an orb to light the prerequisites beneath it and the skills built on it. Click a named skill to open it.</span><span class="hud" data-k="meta"></span></div>
        <a class="btn btn-ghost fr-open" data-k="open" hidden href="${A.href('skills')}">Open skill</a>
        <button class="btn btn-ghost" type="button" data-k="clr" hidden data-act="clearSel">Clear selection</button>
      </div>
    </div>`;
  }

  // ── Page ───────────────────────────────────────────────────────────────
  function render(state, api) {
    const arbor = api.world === 'arbor';
    const view = state.view;
    const source = arbor
      ? state.skills.slice().sort(function (a, b) { return (b.pinned - a.pinned) || (b.rels - a.rels) || (a.id < b.id ? -1 : 1); })
      : state.skills;
    const rows = source.filter(function (s) { return matches(s, state, arbor); });
    const facets = arbor ? FACETS_ARBOR : FACETS_YGG;
    const model = view === 'flow' ? flowModel(state, rows, arbor) : null;
    liveModel = model;

    let countLabel;
    if (view === 'flow') countLabel = 'Showing ' + state.flow.g.length + ' generic skills · ' + model.namedNodes + ' with a named skill · ' + state.flow.edges + ' prerequisite links · ' + rows.length + ' of ' + state.total + ' named skills match';
    else countLabel = 'Showing ' + rows.length + ' of ' + state.total + ' named skills on the record';

    let body;
    // Six stars exist as a rank (Apex on the Suite branch, Impossible on the Unique branch) and
    // nobody holds one yet. Asking for them shows the empty seat; a 6★ record replaces it by itself.
    const sixHeld = source.some(function (s) { return s.lv >= 6; });
    if (!arbor && state.f.l6 && !sixHeld && !rows.length && !state.q.trim()) {
      body = html`<div class="apex-seat" role="status" aria-label="Apex, six stars, unclaimed">
        <div class="apex-seal"><img src="${A.medallion(6, 'suite')}" alt="" width="148" height="148" loading="lazy"></div>
        <div class="stack gap-1"><span class="sk-name apex-name">Apex · 6★</span><span class="small">Unclaimed</span><span class="fine">Six predicates, all at once</span></div>
        <p class="fine apex-note">Apex is the sixth star on the Suite branch; on the Unique branch it is called Impossible. No skill holds either today. <a class="link" href="${A.url('trust/')}#m5">Read the six predicates</a></p>
      </div>`;
    } else if (!rows.length) {
      body = html`<div class="empty"><h2 class="h3">Nothing on the record matches${state.q.trim() ? ' "' + state.q.trim() + '"' : ' these filters'}</h2><p class="small empty-note">Try a contributor handle or a capability name. Generic capabilities without a named implementation live in the <a class="link" href="${A.href('starless')}">Starless index</a>.</p><button class="btn btn-ghost" type="button" data-act="clear">Clear search and filters</button></div>`;
    } else if (view === 'plates') {
      body = html`<div class="plates">${rows.map(function (s) { return plateCard(s, arbor); })}</div>`;
    } else if (view === 'cap') {
      body = byCapability(rows, arbor);
    } else if (view === 'flow') {
      body = flowView(state, model, arbor);
    } else {
      body = html`<div class="rows" role="list">${rows.map(function (s) { return ledgerRow(s, arbor, false); })}</div>`;
    }

    return html`<div class="wrap sk-head">
        <div class="stack gap-3">
          <div class="plate"><span class="pl-mark">${arbor ? 'Arbor I' : 'Plate III'}</span><i class="pl-sep"></i><span>${arbor ? 'Subjects and capabilities' : 'Named implementations'}</span><i class="pl-sep"></i><span>${state.total} records</span><i class="pl-rule"></i></div>
          <h1 class="h1" id="skills-title" tabindex="-1">${arbor ? 'Skills, as Arbor reads them' : 'Named skills'}</h1>
          <p class="lede">${arbor ? 'The same skills with no stars attached. Arbor lists what it has pinned and what it has declared, and marks everything else as not measured.' : 'Contributor implementations of each generic capability, ranked by evidence. Every rank links to the proof behind it.'}</p>
        </div>
        <div class="stack gap-2 sk-aside">
          ${arbor ? A.heaven(null, { slim: true }) : html`<p class="small">Your handle appears in <span class="handle">Honor Red</span> on every skill you hold.</p>`}
          <a class="btn btn-ghost" href="${A.href('submit')}">Register your repo</a>
        </div>
      </div>

      <div class="toolbar">
        <div class="wrap toolbar-in">
          <div class="row gap-2 wrapx">
            <label class="field grow sk-search">${LENS}<span class="sr-only">Search skills</span><input type="search" placeholder="Search skills, capabilities, contributors" value="${state.q}" data-input="q" autocomplete="off"></label>
            <div class="seg" role="group" aria-label="View">${VIEWS.map(function (v) {
              return html`<button type="button" data-act="view" data-view="${v[0]}" aria-pressed="${view === v[0]}">${v[1]}</button>`;
            })}</div>
          </div>
          <div class="facets" role="group" aria-label="Filters">${facets.map(function (f) {
            return html`<button class="chip" type="button" aria-pressed="${!!state.f[f[0]]}" data-act="facet" data-facet="${f[0]}">${f[1]}</button>`;
          })}</div>
        </div>
      </div>

      <div class="wrap sk-body">
        <div class="count"><span class="small" role="status">${countLabel}</span></div>
        ${body}
      </div>`;
  }

  // ── Flow, in the browser ───────────────────────────────────────────────
  let liveModel = null;   // the model the last render drew
  let hovered = null;
  let selected = null;
  let drawKey = '';
  let orbEls = {};
  let pathEls = [];

  function related(flow, i) {
    const set = {};
    set[i] = true;
    (function up(k) { flow.par[k].forEach(function (p) { if (!set[p]) { set[p] = true; up(p); } }); }(i));
    (function down(k) { flow.chi[k].forEach(function (c) { if (!set[c]) { set[c] = true; down(c); } }); }(i));
    return set;
  }

  function light(api, i) {
    const el = api.el.querySelector('[data-flow]');
    if (!el) return;
    const set = i != null ? related(api.state.flow, i) : null;
    el.classList.toggle('focus', !!set);
    Object.keys(orbEls).forEach(function (k) {
      orbEls[k].classList.toggle('rel', !!set && !!set[k]);
      orbEls[k].classList.toggle('cur', i != null && +k === i);
    });
    pathEls.forEach(function (p) {
      p.classList.toggle('on', !!set && !!set[p.getAttribute('data-a')] && !!set[p.getAttribute('data-b')]);
    });
  }

  function readout(api, i) {
    const el = api.el.querySelector('[data-flow]');
    if (!el || !liveModel) return;
    const q = function (k) { return el.querySelector('[data-k="' + k + '"]'); };
    const flow = api.state.flow;
    const arbor = api.world === 'arbor';
    const open = q('open');
    const clear = q('clr');
    if (i == null) {
      q('name').textContent = "Trace a skill's lineage";
      q('sub').textContent = 'Hover, focus or tap an orb to light the prerequisites beneath it and the skills built on it. Click a named skill to open it.';
      q('meta').textContent = '';
      open.hidden = true;
      clear.hidden = selected == null;
      return;
    }
    const g = flow.g[i];
    const c = liveModel.featured[i];
    const type = g.fusion ? '◇ Fusion capability' : '○ Basic capability';
    q('name').textContent = c ? liveModel.label(i) : g.name;
    q('sub').textContent = (c ? [g.name, type] : [type, 'No named skill yet']).join(' · ');
    const meta = [];
    if (c && !arbor) {
      meta.push(A.rankName(c.lv, c.br));
      meta.push(c.gr && c.gr !== '-' && c.tm != null ? 'TM ' + c.tm.toFixed(2) + ' · grade ' + c.gr : 'not yet graded');
      if (c.o) meta.push('Origin');
    }
    if (c && arbor) meta.push(c.pinned ? 'pinned subject' : 'not yet pinned');
    meta.push(flow.par[i].length + ' prerequisite' + (flow.par[i].length === 1 ? '' : 's'), flow.chi[i].length + ' built on it');
    q('meta').textContent = meta.join(' · ');
    const canOpen = !!c && !c.redacted;
    open.hidden = !canOpen;
    if (canOpen) open.setAttribute('href', A.href('dossier', { id: c.id }));
    clear.hidden = selected == null;
  }

  function drawFlow(api) {
    const el = api.el.querySelector('[data-flow]');
    if (!el) { drawKey = ''; return; }
    const orbs = el.querySelectorAll('.orb[data-i]');
    if (!orbs.length) return;
    const box = el.getBoundingClientRect();
    const key = box.width.toFixed(0) + '|' + box.height.toFixed(0) + '|' + orbs.length + '|' + api.world + '|' + Array.prototype.map.call(orbs, function (b) { return b.getAttribute('data-i'); }).join(',').length;
    const svg = el.querySelector(':scope > svg.flow-svg');
    if (svg && key === drawKey) { light(api, hovered != null ? hovered : selected); return; }
    drawKey = key;
    if (!svg) return;
    svg.setAttribute('width', box.width);
    svg.setAttribute('height', box.height);
    const pos = {};
    const colour = {};
    orbEls = {};
    orbs.forEach(function (b) {
      const i = +b.getAttribute('data-i');
      const o = b.querySelector('.o').getBoundingClientRect();
      pos[i] = [o.left + o.width / 2 - box.left, o.top + o.height / 2 - box.top];
      colour[i] = b.getAttribute('data-oc');
      orbEls[i] = b;
      if (pos[i][0] < 110) b.setAttribute('data-live-edge', 'l');
      else if (pos[i][0] > box.width - 110) b.setAttribute('data-live-edge', 'r');
      else b.removeAttribute('data-live-edge');
    });
    const narrow = box.width < 640;
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    pathEls = [];
    api.state.flow.par.forEach(function (parents, i) {
      parents.forEach(function (p) {
        const f = pos[p];
        const t = pos[i];
        if (!f || !t) return;
        const dy = t[1] - f[1];
        const dx = t[0] - f[0];
        const sign = dy >= 0 ? 1 : -1;
        const c = Math.abs(dy) * (narrow ? 0.12 : 0.25) + Math.abs(dx) * (narrow ? 0.03 : 0.05);
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('data-a', p);
        path.setAttribute('data-b', i);
        path.style.setProperty('--pc', colour[i] || 'var(--ink-3)');
        path.setAttribute('d', 'M' + f[0].toFixed(1) + ',' + f[1].toFixed(1) + ' C' + f[0].toFixed(1) + ',' + (f[1] + sign * c).toFixed(1) + ' ' + t[0].toFixed(1) + ',' + (t[1] - sign * c).toFixed(1) + ' ' + t[0].toFixed(1) + ',' + t[1].toFixed(1));
        svg.appendChild(path);
        pathEls.push(path);
      });
    });
    light(api, hovered != null ? hovered : selected);
    readout(api, hovered != null ? hovered : selected);
  }

  // ── URL state ──────────────────────────────────────────────────────────
  function readUrl() {
    const out = {};
    try {
      const params = new URLSearchParams(window.location.search);
      const view = params.get('view');
      if (VIEWS.some(function (v) { return v[0] === view; })) out.view = view;
      if (params.get('q')) out.q = params.get('q').slice(0, 120);
      const known = FACETS_YGG.concat(FACETS_ARBOR).map(function (f) { return f[0]; });
      const f = {};
      (params.get('f') || '').split(',').forEach(function (key) { if (known.indexOf(key) >= 0) f[key] = true; });
      if (Object.keys(f).length) out.f = f;
    } catch (error) { /* a malformed query is ignored */ }
    return out;
  }

  function writeUrl(state) {
    try {
      const next = new URL(window.location.href);
      const set = function (key, value) { if (value) next.searchParams.set(key, value); else next.searchParams.delete(key); };
      set('view', state.view === 'ledger' ? '' : state.view);
      set('q', state.q.trim());
      set('f', Object.keys(state.f).filter(function (key) { return state.f[key]; }).join(','));
      if (next.href !== window.location.href) window.history.replaceState(window.history.state, '', next.href);
    } catch (error) { /* history may be unavailable */ }
  }

  function orbOf(event) {
    return event.target.closest ? event.target.closest('.orb[data-i]') : null;
  }

  A.define('skills', {
    load: load,
    state: function (data) {
      return Object.assign({ q: '', view: 'ledger', f: {} }, data);
    },
    render: render,
    mounted: function (api) {
      // The old explorer deep link (#explorer/<id>) now opens the dossier page.
      const legacy = window.location.hash.match(/^#explorer\/(.+)$/);
      if (legacy) {
        let id = '';
        try { id = decodeURIComponent(legacy[1]); } catch (error) { id = ''; }
        // A link published before a rename names the old id: follow it to the current record.
        if (api.state.resolveId) id = api.state.resolveId(id);
        const skill = api.state.skills.filter(function (s) { return s.id === id; })[0];
        if (skill && !skill.redacted) { window.location.replace(A.href('dossier', { id: id })); return; }
      }
      const fromUrl = readUrl();
      if (Object.keys(fromUrl).length) api.set(fromUrl);

      const el = api.el;
      function enter(event) {
        const orb = orbOf(event);
        if (!orb) return;
        hovered = +orb.getAttribute('data-i');
        light(api, hovered);
        readout(api, hovered);
      }
      function leave(event) {
        const orb = orbOf(event);
        if (!orb || (event.relatedTarget && orb.contains(event.relatedTarget))) return;
        hovered = null;
        light(api, selected);
        readout(api, selected);
      }
      el.addEventListener('mouseover', enter);
      el.addEventListener('focusin', enter);
      el.addEventListener('mouseout', leave);
      el.addEventListener('focusout', leave);
      el.addEventListener('click', function (event) {
        const orb = orbOf(event);
        if (!orb || !liveModel) return;
        const i = +orb.getAttribute('data-i');
        const c = liveModel.featured[i];
        const coarse = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
        selected = selected === i && !c ? null : i;
        light(api, i);
        readout(api, i);
        // A fine pointer opens the skill at once; a touch selects first, then offers "Open skill".
        if (c && !c.redacted && !coarse) window.location.href = A.href('dossier', { id: c.id });
      });
      if (typeof ResizeObserver !== 'undefined') new ResizeObserver(function () { drawFlow(api); }).observe(el);
      A.onWorld(function (detail) {
        if (!detail || detail.source !== 'user') return;
        setTimeout(function () { const h = document.getElementById('skills-title'); if (h) h.focus({ preventScroll: true }); }, 0);
      });
    },
    updated: function (api, previous) {
      if (previous.view !== api.state.view || previous.q !== api.state.q || previous.f !== api.state.f) writeUrl(api.state);
      if (api.state.view !== 'flow') { hovered = null; selected = null; drawKey = ''; }
      drawFlow(api);
    },
    actions: {
      view: function (api, node) { api.set({ view: node.dataset.view }); },
      facet: function (api, node) {
        const next = Object.assign({}, api.state.f);
        next[node.dataset.facet] = !next[node.dataset.facet];
        api.set({ f: next });
      },
      clear: function (api) { api.set({ q: '', f: {} }); },
      clearSel: function (api) { selected = null; light(api, null); readout(api, hovered); },
    },
    inputs: {
      q: function (api, node) { api.set({ q: node.value }); },
    },
  });
}());
