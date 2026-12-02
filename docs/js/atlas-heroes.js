/**
 * atlas-heroes.js — the Hall of Heroes: every named skill the registry ranks 4★ or above,
 * one plate per stage, people first. Ported from the prototype board Heroes.dc.html.
 *
 * Data: docs/graph/named/index.json (rank, branch, Trust Magnitude, Fusion Score, suite
 * components). The Hall records standing, so it always reads as Yggdrasil; under the Arbor
 * lens it says so and offers the switch.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;
  const raw = A.raw;

  const NAME = { suite: { 4: 'Extra', 5: 'Ultimate', 6: 'Apex' }, unique: { 4: 'Unique', 5: 'Unique Ultimate', 6: 'Unique Impossible' } };
  const DESC = { suite: 'Fused from named components into one capstone.', unique: 'Carried to this rank on its own, with no suite beneath it.' };
  const GLYPH = { suite: '◆', unique: '◉' };
  const ORDER = [['unique', 6], ['suite', 6], ['unique', 5], ['suite', 5], ['unique', 4], ['suite', 4]];
  const FUSION_TIP = 'Fusion Score: how much distinct structure this capability composes. A structural reading only, independent of Trust Magnitude. It grants no credit and gates no rank.';
  const PREV = raw('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 4 3.5 8.5 8 13M4.5 8.5h8" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"></path></svg>');
  const NEXT = raw('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m8 4 4.5 4.5L8 13M3.5 8.5h8" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"></path></svg>');
  const LINK = raw('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6.5 9.5l3-3M5 7.5 3.6 8.9a2.5 2.5 0 0 0 3.5 3.5L8.5 11M11 8.5l1.4-1.4a2.5 2.5 0 0 0-3.5-3.5L7.5 5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg>');

  function rankOf(branch, level) { return NAME[branch][level] + ' · ' + level + '★'; }
  function scoreText(value) { return value % 1 === 0 ? String(Math.round(value)) : value.toFixed(2); }
  function pad(n) { return String(n).padStart(2, '0'); }

  function load() {
    return Promise.all([A.registry(), A.load('posts')]).then(function (parts) {
      const reg = parts[0];
      const held = {};
      reg.skills.forEach(function (s) { held[s.c] = (held[s.c] || 0) + 1; });
      const plates = [];
      ORDER.forEach(function (o) {
        reg.plates.filter(function (s) { return (s.br === 'suite' ? 'suite' : 'unique') === o[0] && s.lv === o[1]; }).forEach(function (s) {
          const entry = s.entry || {};
          const breakdown = entry.fusionBreakdown || {};
          plates.push({
            id: s.id, slug: s.slug, title: s.title, c: s.c, o: s.o, gName: s.gName, lv: s.lv, br: o[0], tm: s.tm, gr: s.gr,
            held: held[s.c] || 0, fs: entry.fusionScore || 0, direct: breakdown.directCount || 0, nodes: breakdown.transitiveCount || 0,
            components: (entry.suiteComponents || []).length,
          });
        });
      });
      const reports = ((parts[1] && parts[1].posts) || []).filter(function (post) { return post.type === 'report' && post.url; });
      // The note on this page names Yggdrasil IV, so it links to that report; the newest report is only the fallback.
      const report = reports.filter(function (post) { return /^Yggdrasil IV\b/.test(post.title || ''); })[0] || reports[0] || null;
      return { plates: plates, report: report };
    });
  }

  function stage(p, i, total, fusionMost) {
    const suite = p.br === 'suite';
    const rank = rankOf(p.br, p.lv);
    const sub = suite
      ? [p.nodes ? p.nodes + ' nodes composed' : '', p.components ? p.components + ' named components' : ''].filter(Boolean).join(' · ')
      : (p.fs === 0 ? 'composes no distinct structure' : p.nodes + ' nodes composed');
    const score = p.fs > 0 ? '+' + scoreText(p.fs) : '0';
    return html`<article class="stage" id="plate-${p.c}-${p.slug}" data-stage="${i}" data-b="${p.br}" aria-label="Plate ${i + 1} of ${total}: /${p.slug} by @${p.c}, ${rank}">
      <span class="hud plate-no">Plate ${pad(i + 1)} / ${total}</span>
      <div class="crest-wrap">
        ${suite ? html`<span class="diamond" aria-hidden="true"></span>` : ''}
        <span class="crest-av">
          <span class="ring" aria-hidden="true"></span>
          <img class="av-img" src="${A.avatar(p.c, 480)}" alt="@${p.c} on GitHub" width="240" height="240" loading="lazy" decoding="async">
          ${p.o ? html`<img class="av-wreath" src="${A.wreath()}" alt="" aria-hidden="true" loading="lazy" decoding="async">` : ''}
          <img class="av-med" src="${A.medallion(p.lv, p.br)}" alt="${rank} medallion" width="96" height="96" loading="lazy" decoding="async">
        </span>
      </div>
      <div class="txt">
        <span class="branchmark"><span class="gl" data-b="${p.br}" aria-hidden="true">${GLYPH[p.br]}</span>${suite ? 'Suite' : 'Unique'} branch</span>
        <span class="rk" data-l="${p.lv}" data-b="${p.br}">${rank}</span>
        <h3 class="stage-slug" data-l="${p.lv}" data-b="${p.br}">/${p.slug}</h3>
        ${p.title ? html`<p class="stage-title">${p.title}</p>` : ''}
        <div class="by small"><span>by <a class="handle" href="${A.href('profile', { handle: p.c })}">@${p.c}</a></span>${p.o ? html`<span class="origin"><svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 19c-3-3-4-7-2-11M17 19c3-3 4-7 2-11" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"></path></svg>Origin of ${p.gName}</span>` : ''}</div>
        <dl class="stats">
          <div><dt>Trust Magnitude · grade</dt><dd>${p.tm == null ? '—' : p.tm.toFixed(2)} <span class="metal stat-metal" data-g="${p.gr || '-'}">${p.gr || '-'}</span></dd></div>
          <div><dt>Named skills</dt><dd>${p.held}</dd></div>
          ${suite ? '' : html`<div><dt>Fused</dt><dd>${p.direct}</dd></div>`}
        </dl>
        ${suite
          ? html`<div class="fu-s" title="${FUSION_TIP}"><span class="hud">Fusion Score</span><span class="v">${score}</span><span class="hud">${sub}</span><span class="fu-bar" aria-hidden="true"><i style="width: ${Math.max(2, Math.min(100, Math.round(p.fs / fusionMost * 100)))}%"></i></span></div>`
          : html`<div class="fu" title="${FUSION_TIP}"><span class="hud">Fusion Score</span><span class="v">${score}</span><span class="hud">${sub}</span></div>`}
        <div class="acts">
          <a class="btn btn-gold" href="${A.href('dossier', { id: p.id })}">View skill entry</a>
          <button class="btn btn-quiet btn-share plaque__share-btn" type="button" data-skill-id="${p.id}" aria-label="Share the /${p.slug} plaque">${LINK}Share plaque</button>
        </div>
      </div>
    </article>`;
  }

  function render(state, api) {
    const plates = state.plates;
    const total = plates.length;
    const active = Math.min(state.active, Math.max(0, total - 1));
    const current = plates[active] || { slug: '', c: '', br: 'unique', lv: 5 };
    const fusionMost = Math.max.apply(null, [1].concat(plates.filter(function (p) { return p.br === 'suite'; }).map(function (p) { return p.fs; })));
    const uniques = plates.filter(function (p) { return p.br === 'unique'; }).length;
    const low = state.allOpen ? 0 : Math.max(0, Math.min(total - 7, active - 3));
    const high = state.allOpen ? total : Math.min(total, low + 7);

    const rows = [];
    let i = 0;
    ORDER.forEach(function (o) {
      const group = plates.filter(function (p) { return p.br === o[0] && p.lv === o[1]; });
      if (!group.length) return;
      rows.push(html`<header class="tier" data-b="${o[0]}" data-l="${o[1]}">
        <span class="gl" data-b="${o[0]}" aria-hidden="true">${GLYPH[o[0]]}</span>
        <h2 class="tier-name">${rankOf(o[0], o[1])}</h2>
        <p class="small">${DESC[o[0]]}</p>
        <span class="hud">${group.length} ${group.length === 1 ? 'plate' : 'plates'}</span>
      </header>`);
      group.forEach(function (p) { rows.push(stage(p, i, total, fusionMost)); i += 1; });
    });

    return html`<div class="hh world-ygg">
      <div class="hh-astro" aria-hidden="true"><img src="${A.url('assets/ascension-overdrive/aov4-astrolabe-substrate.webp')}" alt="" width="1100" height="1100" decoding="async"></div>
      <header class="wrap-narrow hh-intro">
        ${api.world === 'arbor' ? html`<div class="lensnote"><span class="small">You are in the Arbor lens. The Hall records standing, and Arbor does not rank, so the Hall always shows Yggdrasil.</span><button class="btn btn-ghost" type="button" data-act="toYgg">Switch to Yggdrasil</button></div>` : ''}
        <aside class="shift" role="note" aria-label="Meta shift"><span class="shift-pill">Yggdrasil IV</span><span class="small"><b>Meta shift:</b> challenge-driven, reversible trust. Held reviews never change standing.</span><a class="lk" href="${state.report ? A.url(state.report.url) : A.href('reports')}">Read the report →</a></aside>
        <h1 class="hh-title" id="hall-title" tabindex="-1">Hall of Heroes</h1>
        <p class="hh-motto">Skills are catalogued. Names are earned.</p>
        <p class="lede">Every named implementation the registry ranks 4★ or above.</p>
        <p class="small hh-fork">The ladder forks here. A <b data-b="suite">Suite</b> fuses named components into one capstone. A <b data-b="unique">Unique</b> reached the rank with nothing beneath it. Both carry a Fusion Score, and it reads very differently on each.</p>
        <div class="tally" aria-label="Plates by branch"><span><span class="gl" data-b="unique" aria-hidden="true">◉</span> <b>${uniques}</b>Unique</span><span><span class="gl" data-b="suite" aria-hidden="true">◆</span> <b>${total - uniques}</b>Suite</span><span><b>${total}</b>plates</span></div>
        <div class="hint hud"><span>Scroll to enter the ledger</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 6l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"></path></svg></div>
      </header>

      <div class="mbar" aria-label="Hall ledger position">
        <img src="${A.avatar(current.c, 52)}" alt="" width="26" height="26" decoding="async">
        <span class="sl">/${current.slug} <span class="hud">· ${pad(active + 1)} / ${total}</span></span>
        <button class="sq" type="button" data-act="prev" aria-label="Previous plate">${PREV}</button>
        <button class="sq" type="button" data-act="next" aria-label="Next plate">${NEXT}</button>
      </div>

      <div class="hh-body">
        <aside class="rail" aria-label="Hall ledger">
          <div class="rail-in">
            <span class="rail-track" aria-hidden="true"><i style="height: ${total ? ((active + 1) / total * 100).toFixed(1) : 0}%"></i></span>
            <span class="hud">Hall ledger</span>
            <strong class="rail-cur">/${current.slug}</strong>
            <span class="hud">${rankOf(current.br, current.lv)} · Plate ${pad(active + 1)} / ${total}</span>
            <ol class="rail-list" data-rail>${plates.slice(low, high).map(function (p, j) {
              const n = low + j;
              return html`<li data-key="${p.id}"><a href="#plate-${p.c}-${p.slug}" data-act="go" data-i="${n}" aria-current="${n === active}"><img src="${A.avatar(p.c, 56)}" alt="" width="28" height="28" loading="lazy" decoding="async"><span class="gl" data-b="${p.br}" aria-hidden="true">${GLYPH[p.br]}</span><span class="sl">/${p.slug}</span></a></li>`;
            })}</ol>
            <div class="rail-ctl">
              <button class="sq" type="button" data-act="prev" aria-label="Previous plate">${PREV}</button>
              <button class="sq" type="button" data-act="next" aria-label="Next plate">${NEXT}</button>
              <button class="all" type="button" data-act="toggleAll" aria-expanded="${state.allOpen}">${state.allOpen ? 'Show nearby' : 'All ' + total + ' plates'}</button>
            </div>
          </div>
        </aside>

        <div class="stages">
          ${rows}
          <footer class="hh-foot">
            <a class="link" href="${A.href('home')}">← Back to the tree</a>
            <a class="link" href="${A.href('skills')}">Browse every named skill →</a>
          </footer>
        </div>
      </div>
    </div>`;
  }

  // ── Browser ────────────────────────────────────────────────────────────
  function goTo(api, i) {
    const total = api.state.plates.length;
    if (!total) return;
    const k = (i + total) % total;
    const el = api.el.querySelector('[data-stage="' + k + '"]');
    const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (el) {
      el.setAttribute('data-live-seen', '');
      el.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'center' });
    }
    api.set({ active: k });
  }

  function keepRailInView(api) {
    const list = api.el.querySelector('[data-rail]');
    if (!list) return;
    const current = list.querySelector('[aria-current="true"]');
    if (!current) return;
    const top = current.offsetTop - list.offsetTop;
    if (top < list.scrollTop + 8 || top > list.scrollTop + list.clientHeight - 48) list.scrollTop = Math.max(0, top - list.clientHeight / 2 + 20);
  }

  A.define('heroes', {
    load: load,
    state: function (data) { return Object.assign({ active: 0, allOpen: false }, data); },
    render: render,
    mounted: function (api) {
      // One IntersectionObserver for every stage, never a scroll listener. It marks a stage as
      // seen (for the one-time entrance) and makes the stage crossing the middle band the
      // active plate.
      const stages = api.el.querySelectorAll('[data-stage]');
      const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (reduced || typeof IntersectionObserver === 'undefined') {
        stages.forEach(function (el) { el.setAttribute('data-live-seen', ''); });
      }
      if (typeof IntersectionObserver !== 'undefined') {
        const observer = new IntersectionObserver(function (entries) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            entry.target.setAttribute('data-live-seen', '');
            const i = +entry.target.getAttribute('data-stage');
            if (i !== api.state.active) api.set({ active: i });
          });
        }, { rootMargin: '-45% 0px -45% 0px', threshold: 0 });
        stages.forEach(function (el) { observer.observe(el); });
      }
    },
    updated: function (api) { keepRailInView(api); },
    actions: {
      toYgg: function () { A.setWorld('yggdrasil'); },
      prev: function (api) { goTo(api, api.state.active - 1); },
      next: function (api) { goTo(api, api.state.active + 1); },
      go: function (api, node, event) { event.preventDefault(); goTo(api, +node.dataset.i); },
      toggleAll: function (api) { api.set({ allOpen: !api.state.allOpen }); },
    },
  });
}());
