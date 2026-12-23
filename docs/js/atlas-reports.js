/**
 * atlas-reports.js — Reports: meta reports, weekly reports, trending.
 * Ported from the prototype board Reports.dc.html.
 *
 * The board is one page with three tabs. In production each is its own route and the
 * tabs are links; the page states which one it is in <main data-atlas-arg>:
 *   meta      /meta.html      meta reports, from docs/meta/posts.json
 *   weekly    /reports/       weekly reports, from docs/api/v1/reports/index.json
 *   trending  /trending/      the rolling window, from docs/api/v1/trending/{7d,30d}.json
 *
 * Trending is a rolling window that recomputes every day, so the build does not draw it:
 * the built page explains it and the browser reads today's window. A report opens its own
 * page, which keeps its own layout.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;

  const ARROW = A.raw('<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.5"></path></svg>');
  const TABS = [['meta', 'Meta reports', 'meta.html'], ['weekly', 'Weekly', 'reports/'], ['trending', 'Trending', 'trending/']];

  function load() {
    return Promise.all([A.load('posts'), A.load('weekly')]).then(function (parts) {
      const posts = ((parts[0] && parts[0].posts) || []).filter(function (p) { return p.url && p.title; })
        .sort(function (a, b) { return String(b.date).localeCompare(String(a.date)); });
      const weekly = ((parts[1] && parts[1].reports) || []).filter(function (r) { return /^\d{4}-\d{2}$/.test(String(r.reportId)); })
        .sort(function (a, b) { return String(b.reportId).localeCompare(String(a.reportId)); });
      return { tab: A.arg() || 'meta', posts: posts, weekly: weekly };
    });
  }

  function head(state) {
    const plate = state.tab === 'weekly' ? state.weekly.length + ' weekly reports' : state.tab === 'trending' ? 'A rolling window' : state.posts.length + ' meta reports';
    return html`<div class="wrap rh">
        <div class="plate"><span class="pl-mark">Signals</span><i class="pl-sep"></i><span>The ledger, explained</span><i class="pl-sep"></i><span>${plate}</span><i class="pl-rule"></i></div>
        <h1 class="h1" id="reports-title" tabindex="-1">Reports</h1>
        <p class="small rh-note">Reports explain a shift. The changelog lists every skill change behind them, newest first.</p>
        <div><a class="btn btn-ghost" href="${A.href('changelog')}">Full changelog of skills ${ARROW}</a></div>
      </div>`;
  }

  function tabs(state) {
    return html`<nav class="tabs" aria-label="Report families">${TABS.map(function (t) {
      return html`<a href="${A.url(t[2])}" aria-current="${t[0] === state.tab ? 'page' : 'false'}">${t[1]}</a>`;
    })}</nav>`;
  }

  function meta(state) {
    const first = state.posts[0];
    if (!first) return html`<p class="small list-note">No meta report has been published yet.</p>`;
    return html`<div>
      <div class="feat">
        <div class="stack gap-2"><span class="hud">${A.fmtDate(first.date)} · featured</span><h2 class="feat-title"><a href="${A.url(first.url)}">${first.title}</a></h2>${first.summary ? html`<p class="body">${first.summary}</p>` : ''}</div>
        <p class="small">Meta reports explain a shift in the registry after it lands: what changed, why, and which records moved. Each one links back to the timeline events it describes.</p>
      </div>
      <div class="list">${state.posts.slice(1).map(function (p) {
        return html`<article><span class="hud">${A.fmtDate(p.date)}</span><h3><a href="${A.url(p.url)}">${p.title}</a></h3><span class="fine">${p.label || 'Meta report'}</span></article>`;
      })}</div>
      <p class="fine list-note">Each title opens the report's own page, which keeps its own layout.</p>
    </div>`;
  }

  function weekly(state) {
    if (!state.weekly.length) return html`<div class="trend-empty"><div class="stack gap-2"><h2 class="h3">No weekly report yet</h2><p class="small">Weekly reports are compiled from the ledger each Monday. The first one will be listed here.</p></div><div></div></div>`;
    const first = state.weekly[0];
    const title = function (r) { return 'Week ' + r.isoWeek + ', ' + r.isoYear; };
    return html`<div>
      <div class="feat">
        <div class="stack gap-2"><span class="hud">${A.fmtDate(first.generatedAt)} · latest</span><h2 class="feat-title"><a href="${A.url('reports/' + first.reportId + '/')}">${title(first)}</a></h2></div>
        <p class="small">Weekly reports use the same list as meta reports: date, title, family. Each issue is compiled mechanically from the ledger: what trended, what ascended and what was contested that week.</p>
      </div>
      <div class="list">${state.weekly.slice(1).map(function (r) {
        return html`<article><span class="hud">${A.fmtDate(r.generatedAt)}</span><h3><a href="${A.url('reports/' + r.reportId + '/')}">${title(r)}</a></h3><span class="fine">Weekly report · <a class="link json-link" href="${A.url('api/v1/reports/' + r.reportId + '.json')}">JSON</a></span></article>`;
      })}</div>
      <p class="fine list-note">${state.weekly.length} weekly reports, one per ISO week. Each opens its own page, which keeps its own layout.</p>
    </div>`;
  }

  function trending(state, api) {
    if (api.world === 'arbor') {
      return html`<div class="trend-empty"><div class="stack gap-2"><h2 class="h3">Trending reads standing</h2><p class="small">Trending pairs a skill with its change in Trust Magnitude, which is a Yggdrasil reading. Arbor does not rank skills, so switch to Yggdrasil to see the window.</p><div><button class="btn btn-solid" type="button" data-act="toYgg">Switch to Yggdrasil</button></div></div><div></div></div>`;
    }
    const rows = state.window ? state.window.rows : null;
    if (!rows) {
      return html`<div class="trend-empty"><div class="stack gap-2"><h2 class="h3">Trending is a rolling window</h2><p class="small">Seven-day movement recomputes every day, so this page is read fresh each time it opens. Each row pairs a skill with its change in Trust Magnitude and new evidence, never a popularity score.</p></div><div class="stack gap-2"><span class="hud">${state.windowFailed ? 'The window could not be read' : "Reading today's window"}</span><div class="spark" aria-hidden="true"></div><span class="fine">${state.windowFailed ? 'Reload to try again.' : 'This appears once the page has loaded.'}</span></div></div>`;
    }
    return html`<div>
      <div class="feat">
        <div class="stack gap-2"><span class="hud">${state.span === '30d' ? 'Thirty days' : 'Seven days'} · read ${A.fmtDate(state.window.generatedAt)}${state.window.comparedWith ? ' · compared with ' + A.fmtDate(state.window.comparedWith) : ''}</span><h2 class="feat-title">${rows.length ? rows.length + (rows.length === 1 ? ' skill moved' : ' skills moved') : 'Nothing moved in this window'}</h2></div>
        <div class="stack gap-2"><p class="small">Each row pairs a named skill with its change in Trust Magnitude over the window. It is movement on the record, never a popularity score.</p><div class="seg" role="group" aria-label="Window"><button type="button" data-act="span" data-span="7d" aria-pressed="${state.span === '7d'}">Seven days</button><button type="button" data-act="span" data-span="30d" aria-pressed="${state.span === '30d'}">Thirty days</button></div></div>
      </div>
      <div class="list">${rows.map(function (r) {
        return html`<article><span class="hud">${r.delta >= 0 ? '+' : ''}${r.delta.toFixed(2)} TM${r.isNew ? ' · new' : ''}</span><h3><a href="${A.href('dossier', { id: r.id })}">/${r.slug}</a> <span class="handle small">@${r.c}</span></h3><span class="fine">now ${r.tm.toFixed(2)} · grade ${r.grade}</span></article>`;
      })}</div>
      <p class="fine list-note">Read from <a class="link json-link" href="${A.url('api/v1/trending/' + state.span + '.json')}">/api/v1/trending/${state.span}.json</a>. A skill that is not yet named is not listed.</p>
    </div>`;
  }

  function render(state, api) {
    const body = state.tab === 'weekly' ? weekly(state) : state.tab === 'trending' ? trending(state, api) : meta(state);
    return html`${head(state)}<div class="wrap">${tabs(state)}${body}</div>`;
  }

  function readWindow(api, span) {
    A.load('api/v1/trending/' + span + '.json').then(function (data) {
      const rows = (data.skills || []).filter(function (s) { return A.levelNum(s.level) >= 2 && typeof s.id === 'string' && s.id.indexOf('/') > 0; }).map(function (s) {
        return { id: s.id, slug: s.id.split('/').slice(1).join('/'), c: s.id.split('/')[0], delta: Number(s.tmDelta) || 0, tm: Number(s.trustMagnitude) || 0, grade: s.overallTrustGrade || '-', isNew: s.new === true };
      });
      api.set({ window: { rows: rows, generatedAt: data.generatedAt || '', comparedWith: data.comparedWith || '' }, span: span, windowFailed: false });
    }).catch(function () { api.set({ windowFailed: true }); });
  }

  A.define('reports', {
    load: load,
    state: function (data) { return Object.assign({ span: '7d', window: null, windowFailed: false }, data); },
    render: render,
    mounted: function (api) {
      if (api.state.tab === 'trending') readWindow(api, '7d');
      A.onWorld(function (detail) {
        if (!detail || detail.source !== 'user') return;
        setTimeout(function () { const h = document.getElementById('reports-title'); if (h) h.focus({ preventScroll: true }); }, 0);
      });
    },
    actions: {
      toYgg: function () { A.setWorld('yggdrasil'); },
      span: function (api, node) { if (node.dataset.span !== api.state.span) readWindow(api, node.dataset.span); },
    },
  });
}());
