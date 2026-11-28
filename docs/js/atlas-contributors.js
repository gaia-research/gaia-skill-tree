/**
 * atlas-contributors.js — Contributors: profile, spotlight, directory.
 * Ported from the prototype board Contributors.dc.html.
 *
 * The board is one page with three tabs. In production:
 *   contributors  /u/                 Directory, and Spotlight at /u/?view=spotlight
 *   profile       /u/<handle>/        one page per contributor, written by
 *                                     scripts/generateProfilePages.py on every build
 *
 * Data: docs/graph/named/index.json. Only named skills (two stars and above) are listed
 * under a handle; a skill that is not yet named is counted but not shown with its holder.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;

  const SORTS = [['rank', 'Rank'], ['tm', 'Trust Magnitude'], ['origins', 'Origins held'], ['name', 'Handle']];

  // ── Data ───────────────────────────────────────────────────────────────
  function people(reg) {
    const by = {};
    reg.skills.forEach(function (s) {
      if (!s.c) return;
      const p = by[s.c] || (by[s.c] = { c: s.c, skills: [], waiting: 0, origins: 0, top: 0, tm: 0, best: null, levels: {} });
      if (s.redacted) { p.waiting += 1; return; }
      p.skills.push(s);
      p.levels[s.lv] = (p.levels[s.lv] || 0) + 1;
      if (s.o) p.origins += 1;
      if (!p.best || s.lv > p.best.lv || (s.lv === p.best.lv && (s.tm || 0) > (p.best.tm || 0))) p.best = s;
    });
    Object.keys(by).forEach(function (handle) {
      const p = by[handle];
      p.top = p.best ? p.best.lv : 0;
      p.tm = p.best ? (p.best.tm || 0) : 0;
      p.skills.sort(function (a, b) { return (b.lv - a.lv) || ((b.tm || 0) - (a.tm || 0)) || a.slug.localeCompare(b.slug); });
    });
    return by;
  }

  function load() {
    return A.registry().then(function (reg) {
      const by = people(reg);
      const named = Object.keys(by).map(function (h) { return by[h]; }).filter(function (p) { return p.skills.length > 0; });
      named.sort(function (a, b) { return (b.top - a.top) || (b.tm - a.tm) || a.c.localeCompare(b.c); });
      return { by: by, hall: named, handle: A.arg() };
    });
  }

  // ── Shared head and tabs ───────────────────────────────────────────────
  function head(state, api, tab) {
    const arbor = api.world === 'arbor';
    const tabs = [];
    if (tab === 'profile') tabs.push(['profile', 'Profile', A.href('profile', { handle: state.handle })]);
    tabs.push(['spotlight', 'Spotlight', A.href('spotlight')], ['directory', 'Directory', A.href('contributors')]);
    return html`<div class="wrap ch">
        <div class="plate"><span class="pl-mark">Registry</span><i class="pl-sep"></i><span>Named contributors</span><i class="pl-sep"></i><span>${state.hall.length} on the record</span><i class="pl-rule"></i></div>
        <div class="row wrapx ch-row"><h1 class="h1" id="people-title" tabindex="-1">Contributors</h1><a class="btn btn-ghost hall-link" href="${A.href('heroes')}">Enter the Hall of Heroes →</a></div>
        ${arbor ? html`<p class="small lens-note">Attribution is shared across Trees: a contributor's handle and their skills keep their identity under the Arbor lens. The Hall of Heroes is Yggdrasil's ceremony and is not restyled for Arbor; Arbor has no leaderboard.</p>${A.heaven(null, { slim: true })}` : ''}
      </div>
      <div class="wrap">
        <nav class="tabs" aria-label="Contributor views">${tabs.map(function (t) {
          return html`<a href="${t[2]}" ${t[0] === 'profile' ? '' : A.raw('data-act="tab" data-tab="' + t[0] + '"')} aria-current="${t[0] === tab ? 'page' : 'false'}">${t[1]}</a>`;
        })}</nav>
      </div>`;
  }

  // ── Profile ────────────────────────────────────────────────────────────
  function profile(state, api) {
    const arbor = api.world === 'arbor';
    const p = state.by[state.handle] || { c: state.handle, skills: [], waiting: 0, origins: 0, top: 0, levels: {} };
    const most = Math.max.apply(null, [1].concat([1, 2, 3, 4, 5, 6].map(function (lv) { return p.levels[lv] || 0; })));
    const rungs = [2, 3, 4, 5, 6].filter(function (lv) { return lv < 6 || p.levels[6]; });
    return html`${head(state, api, 'profile')}
      <div class="wrap prof">
        <div class="id-card">
          <span class="pav"><img class="ph" src="${A.avatar(p.c, 224)}" alt="@${p.c} on GitHub" width="112" height="112" decoding="async">${p.origins > 0 && !arbor ? html`<img class="wr" src="${A.wreath()}" alt="" decoding="async">` : ''}</span>
          <a class="id-handle" href="https://github.com/${encodeURIComponent(p.c)}" rel="noopener">@${p.c}</a>
          <p class="small">The gold wreath marks a contributor who holds Origin on at least one capability. The portrait comes from GitHub.</p>
          <div class="facts">
            <div><span class="hud">Named skills</span><b>${p.skills.length}</b></div>
            <div><span class="hud">${arbor ? 'Capabilities' : 'Highest rank'}</span><b>${arbor ? Object.keys(p.skills.reduce(function (set, s) { set[s.g] = true; return set; }, {})).length : (p.top ? p.top + '★' : '—')}</b></div>
            <div><span class="hud">Origins held</span><b>${p.origins}</b></div>
          </div>
          ${arbor ? '' : html`<div class="stack gap-1">
            <span class="hud">Skills by rank</span>
            <div class="ladder-h" role="img" aria-label="Skills by rank: ${rungs.map(function (lv) { return lv + ' stars ' + (p.levels[lv] || 0); }).join(', ')}">
              ${rungs.map(function (lv) { return html`<div><span class="num small ladder-n">${p.levels[lv] || 0}</span><i style="height: ${((p.levels[lv] || 0) / most * 88 + 2).toFixed(0)}%; background: var(--rank-${lv})"></i><span class="hud">${lv}★</span></div>`; })}
            </div>
          </div>`}
        </div>
        <div class="stack gap-4">
          <div class="stack gap-2">
            <h2 class="h2">Named skills</h2>
            ${p.skills.length ? html`<div>${p.skills.map(function (s) {
              const branch = s.br === 'unique' ? 'unique' : 'suite';
              return html`<a class="row gap-3 prof-row" href="${A.href('dossier', { id: s.id })}">
                <span class="stack prof-name"><span class="sk-name" data-l="${arbor ? 0 : s.lv}" data-b="${branch}">${arbor ? s.id : '/' + s.slug}</span><span class="fine">${s.title}</span></span>
                <span class="row gap-2">${s.o && !arbor ? html`<span class="hud origin-word">Origin</span>` : ''}${arbor ? html`<span class="starless small">${s.gName}</span>` : html`<span class="rk" data-l="${s.lv}" data-b="${branch}">${A.rankName(s.lv, s.br)}</span>`}</span>
              </a>`;
            })}</div>` : html`<p class="small">No named skill is on the record for this handle yet.</p>`}
            ${p.waiting ? html`<p class="fine">${p.waiting === 1 ? 'One more skill is' : p.waiting + ' more skills are'} awaiting a name and ${p.waiting === 1 ? 'is' : 'are'} not listed here.</p>` : ''}
          </div>
          ${arbor ? '' : html`<div class="panel2">
            <div class="row panel2-head"><h2 class="h3">Trust Magnitude over time</h2><a class="proto-tag" href="https://github.com/gaia-research/gaia-skill-tree/issues/1194" rel="noopener">Proposed · issue #1194</a></div>
            <div class="chart-empty"><span class="small">Trust Magnitude is computed live and not yet stored per event, so there is no history to plot. This panel stays empty until snapshots exist, rather than drawing an estimate.</span></div>
          </div>`}
          <p class="small">Want to add more skills? <a class="link" href="${A.href('submit')}">Register your repo</a></p>
        </div>
      </div>`;
  }

  // ── Spotlight and Directory ────────────────────────────────────────────
  function spotlight(state, api) {
    const arbor = api.world === 'arbor';
    const hall = state.hall;
    const i = Math.max(0, Math.min(hall.length - 1, state.hi));
    const cur = hall[i];
    if (!cur) return html`<div class="wrap"><p class="small">No named contributor is on the record yet.</p></div>`;
    const best = cur.best;
    const branch = best.br === 'unique' ? 'unique' : 'suite';
    return html`<div class="hall">
      <nav class="hall-rail" aria-label="Contributor spotlight">${hall.map(function (h, n) {
        return html`<a href="${A.href('spotlight')}&amp;c=${encodeURIComponent(h.c)}" data-act="pick" data-i="${n}" aria-current="${n === i}"><img class="lav" src="${A.avatar(h.c, 56)}" alt="" width="28" height="28" loading="lazy" decoding="async"><span class="handle small rail-handle">@${h.c}</span>${arbor ? html`<span class="hud">${h.skills.length}</span>` : html`<span class="rk" data-l="${h.top}" data-b="${h.best.br === 'unique' ? 'unique' : 'suite'}">${h.top}★</span>`}</a>`;
      })}</nav>
      <div class="stage" aria-live="polite">
        <div class="med" data-key="${cur.c}"><img class="sav" src="${A.avatar(cur.c, 680)}" alt="@${cur.c} on GitHub" width="340" height="340" decoding="async">${cur.origins > 0 && !arbor ? html`<img class="swr" src="${A.wreath()}" alt="" decoding="async">` : ''}${arbor ? '' : html`<img class="smd" src="${A.medallion(cur.top, best.br)}" alt="${A.rankName(cur.top, best.br)} medallion" width="110" height="110" decoding="async">`}</div>
        <div class="txt" data-key="${cur.c}">
          <span class="hud">Spotlight · ${String(i + 1).padStart(2, '0')} of ${hall.length}</span>
          <a class="id-handle" href="${A.href('profile', { handle: cur.c })}">@${cur.c}</a>
          ${arbor ? '' : html`<div class="row gap-2 wrapx"><span class="rk" data-l="${cur.top}" data-b="${branch}">${A.rankName(cur.top, best.br)}</span><span class="metal" data-g="${best.gr || '-'}">TM ${cur.tm.toFixed(2)}</span></div>`}
          <p class="small">${arbor ? 'A skill on the record: ' : 'Best record: '}<a class="sk-name" data-l="${arbor ? 0 : cur.top}" data-b="${branch}" href="${A.href('dossier', { id: best.id })}">${arbor ? best.id : '/' + best.slug}</a></p>
          <p class="small">${cur.origins} Origin${cur.origins === 1 ? '' : 's'} held across ${cur.skills.length} named skill${cur.skills.length === 1 ? '' : 's'}.</p>
          <div class="row gap-2 wrapx"><button class="btn btn-ghost" type="button" data-act="prev" aria-label="Previous contributor">Previous</button><button class="btn btn-ghost" type="button" data-act="next" aria-label="Next contributor">Next</button><a class="btn btn-quiet" href="${A.href('profile', { handle: cur.c })}">Open profile</a></div>
        </div>
      </div>
    </div>`;
  }

  function directory(state, api) {
    const arbor = api.world === 'arbor';
    const list = state.hall.slice();
    const sort = arbor && (state.sort === 'rank' || state.sort === 'tm') ? 'name' : state.sort;
    if (sort === 'tm') list.sort(function (a, b) { return (b.tm - a.tm) || a.c.localeCompare(b.c); });
    else if (sort === 'origins') list.sort(function (a, b) { return (b.origins - a.origins) || (b.skills.length - a.skills.length) || a.c.localeCompare(b.c); });
    else if (sort === 'name') list.sort(function (a, b) { return a.c.toLowerCase().localeCompare(b.c.toLowerCase()); });
    const sorts = SORTS.filter(function (s) { return !(arbor && (s[0] === 'rank' || s[0] === 'tm')); });
    return html`<div class="wrap dir-bar"><span class="hud">Sort by</span><div class="seg" role="group" aria-label="Sort contributors">${sorts.map(function (s) {
        return html`<button type="button" data-act="sort" data-sort="${s[0]}" aria-pressed="${sort === s[0]}">${s[1]}</button>`;
      })}</div></div>
      <div class="wrap dir">
        ${list.map(function (h) {
          return html`<a href="${A.href('profile', { handle: h.c })}" data-key="${h.c}"><img class="lav lg" src="${A.avatar(h.c, 88)}" alt="" width="44" height="44" loading="lazy" decoding="async"><span class="stack"><span class="handle">@${h.c}</span><span class="fine">${h.skills.length} named${arbor ? '' : ' · highest ' + h.top + '★'}${h.origins ? ' · ' + h.origins + (h.origins === 1 ? ' Origin' : ' Origins') : ''}</span></span></a>`;
        })}
        <p class="fine dir-note">${list.length} contributors hold at least one named skill. A contributor whose skills are all awaiting a name is not listed until one is named.</p>
      </div>`;
  }

  function contributors(state, api) {
    const tab = state.view === 'spotlight' ? 'spotlight' : 'directory';
    return html`${head(state, api, tab)}${tab === 'spotlight' ? spotlight(state, api) : directory(state, api)}`;
  }

  // ── Browser ────────────────────────────────────────────────────────────
  function focusOnSwitch() {
    A.onWorld(function (detail) {
      if (!detail || detail.source !== 'user') return;
      setTimeout(function () { const h = document.getElementById('people-title'); if (h) h.focus({ preventScroll: true }); }, 0);
    });
  }

  function writeUrl(state) {
    try {
      const next = new URL(window.location.href);
      if (state.view === 'spotlight') {
        next.searchParams.set('view', 'spotlight');
        const cur = state.hall[state.hi];
        if (cur) next.searchParams.set('c', cur.c);
      } else {
        next.searchParams.delete('view');
        next.searchParams.delete('c');
      }
      if (next.href !== window.location.href) window.history.replaceState(window.history.state, '', next.href);
    } catch (error) { /* history may be unavailable */ }
  }

  A.define('contributors', {
    load: load,
    state: function (data) { return Object.assign({ view: 'directory', hi: 0, sort: 'rank' }, data); },
    render: contributors,
    mounted: function (api) {
      focusOnSwitch();
      try {
        const params = new URLSearchParams(window.location.search);
        const patch = {};
        if (params.get('view') === 'spotlight') patch.view = 'spotlight';
        const wanted = params.get('c');
        if (wanted) api.state.hall.forEach(function (h, i) { if (h.c === wanted) patch.hi = i; });
        if (Object.keys(patch).length) api.set(patch);
      } catch (error) { /* a malformed query is ignored */ }
    },
    updated: function (api, previous) {
      if (previous.view !== api.state.view || previous.hi !== api.state.hi) writeUrl(api.state);
      const current = api.el.querySelector('.hall-rail [aria-current="true"]');
      if (current && previous.hi !== api.state.hi && current.scrollIntoView) current.scrollIntoView({ block: 'nearest' });
    },
    actions: {
      tab: function (api, node, event) { event.preventDefault(); api.set({ view: node.dataset.tab }); },
      pick: function (api, node, event) { event.preventDefault(); api.set({ hi: +node.dataset.i }); },
      prev: function (api) { const n = api.state.hall.length; api.set({ hi: (api.state.hi - 1 + n) % Math.max(1, n) }); },
      next: function (api) { const n = api.state.hall.length; api.set({ hi: (api.state.hi + 1) % Math.max(1, n) }); },
      sort: function (api, node) { api.set({ sort: node.dataset.sort }); },
    },
  });

  A.define('profile', {
    load: load,
    render: profile,
    mounted: focusOnSwitch,
    actions: {},
  });
}());
