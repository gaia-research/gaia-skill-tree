/**
 * atlas-changelog.js — the Changelog: every recorded change to a skill, newest first.
 * Ported from the prototype board Changelog.dc.html.
 *
 * Data: the timelines in docs/graph/gaia.json and docs/graph/named/index.json, and the meta
 * posts (docs/meta/posts.json) for the report markers.
 *
 * What is shown about a named skill is narrower than the board drew, on purpose. The
 * prototype printed each event's free-text details and its actor; the live changelog does
 * not, and this port keeps the live rule:
 *   - A currently public name is not evidence it was public at the time of an event. A
 *     named skill is identified only on a recorded public-to-public rank change (both
 *     values two stars or above) of a skill that is named today.
 *   - Every other named-skill event reads "Classified skill", with no holder.
 *   - Event details and actors are never shown, searched or exported.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;

  const PAGE = 120;
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const FAMILIES = [['all', 'All'], ['promoted', 'Promoted'], ['demoted', 'Demoted'], ['origin', 'Origin'], ['named', 'Named'], ['evidence', 'Evidence'], ['added', 'Added'], ['fused', 'Fused'], ['trust', 'Trust'], ['upstream', 'Upstream'], ['other', 'Other']];
  const LABEL = {};
  FAMILIES.forEach(function (f) { LABEL[f[0]] = f[1]; });
  const SEARCH = A.raw('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-3.5-3.5"></path></svg>');

  function count(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }

  // ── Events ─────────────────────────────────────────────────────────────
  function rank(value) {
    const match = /^([0-6])\s*★?$/.exec(String(value == null ? '' : value).trim());
    return match ? Number(match[1]) : null;
  }

  function rankChange(t) {
    if (['rank_up', 'demote', 'ascend'].indexOf(t.action) < 0) return null;
    const before = rank(t.previousValue);
    const after = rank(t.newValue);
    if (before !== null && after !== null) return [before, after];
    // Older calibration events predate the structured fields. Accept only the emitted formats.
    const legacy = /^(?:Calibrated level|Level updated) from ([0-6])★ to ([0-6])★(?:\.|$| per )/i.exec(t.details || '');
    return legacy ? [Number(legacy[1]), Number(legacy[2])] : null;
  }

  function classify(t, change) {
    const action = String(t.action || '');
    if (/^origin status (?:set to true|removed)\b/i.test(t.details || '')) return 'origin';
    if (change && change[0] !== change[1]) return change[0] < change[1] ? 'promoted' : 'demoted';
    if (action === 'demote') return 'demoted';
    if (action === 'rank_up' || action === 'ascend') return 'promoted';
    if (action === 'name') return 'named';
    if (action === 'evidence' || action.indexOf('evidence_') === 0) return 'evidence';
    if (['propose', 'add', 'push', 'register'].indexOf(action) >= 0) return 'added';
    if (['fuse', 'bond', 'suite_ref_set'].indexOf(action) >= 0) return 'fused';
    if (['recalibrate_trust_magnitude', 'migrate_trust_magnitude'].indexOf(action) >= 0) return 'trust';
    if (action.indexOf('upstream_') === 0) return 'upstream';
    return 'other';
  }

  function eventsOf(skill, named, out, awaiting) {
    if (!Array.isArray(skill.timeline)) return;
    skill.timeline.forEach(function (t) {
      const stamp = String(t.timestamp || t.date || '');
      const parsed = Date.parse(stamp);
      const iso = Number.isFinite(parsed) ? new Date(parsed).toISOString() : '';
      const change = rankChange(t);
      const family = classify(t, change);
      // A record awaiting classification is never named, whatever level or history it carries.
      const publicName = named && !awaiting && !!iso && rank(skill.level) >= 2
        && !!change && change.every(function (value) { return value >= 2; })
        && /^[\w-]+\/[\w.-]+$/.test(skill.id);
      out.push({
        key: skill.id, // in-memory statistics only; never searched, drawn or exported
        skill: named && !publicName ? 'Classified skill' : String(skill.name || skill.id),
        id: publicName ? skill.id : '',
        kind: named ? (publicName ? 'named' : 'classified') : 'generic',
        type: skill.type === 'fusion' ? 'fusion' : 'basic',
        contributor: publicName ? skill.id.split('/')[0] : '',
        change: publicName ? change : null,
        family: family, iso: iso, day: iso.slice(0, 10), month: iso.slice(0, 7),
      });
    });
  }

  function build(graph, named, posts) {
    const events = [];
    (graph.skills || []).forEach(function (s) { eventsOf(s, false, events); });
    const seen = {};
    let all = [];
    Object.keys(named.buckets || {}).forEach(function (k) { all = all.concat(named.buckets[k] || []); });
    const awaiting = {};
    (named.awaitingClassification || []).forEach(function (s) { if (s && s.id) awaiting[s.id] = true; });
    all.concat(named.awaitingClassification || []).forEach(function (s) {
      if (!s || typeof s.id !== 'string' || !s.id || seen[s.id]) return;
      seen[s.id] = true;
      eventsOf(s, true, events, awaiting[s.id] === true);
    });
    events.sort(function (a, b) { return a.iso === b.iso ? 0 : (a.iso > b.iso ? -1 : 1); });
    const reports = {};
    ((posts && posts.posts) || []).forEach(function (post) {
      if (post.type !== 'report' || !post.url || !/^\d{4}-\d{2}-\d{2}$/.test(String(post.date))) return;
      (reports[post.date] = reports[post.date] || []).push({ title: String(post.title || ''), url: String(post.url) });
    });
    const touched = {};
    events.forEach(function (e) { touched[e.key] = true; });
    return { events: events, reports: reports, touched: Object.keys(touched).length };
  }

  function load() {
    return Promise.all([A.load('graph'), A.load('named'), A.load('posts')]).then(function (parts) {
      return build(parts[0], parts[1], parts[2]);
    });
  }

  function matching(state, anyFamily) {
    const q = state.q.trim().toLowerCase();
    return state.events.filter(function (e) {
      return (state.month === 'all' || e.month === state.month)
        && (anyFamily || state.fam === 'all' || e.family === state.fam)
        && (!q || (e.skill + ' ' + e.contributor + ' ' + LABEL[e.family]).toLowerCase().indexOf(q) >= 0);
    });
  }

  function markdownText(value) {
    return String(value).replace(/\s+/g, ' ').replace(/[\\`*_[\]<>]/g, '\\$&');
  }

  function markdown(rows) {
    return '# Gaia changelog\n\n' + rows.map(function (e) {
      return '- ' + (e.iso || 'Date unavailable') + ' · ' + LABEL[e.family] + ' · ' + markdownText(e.skill) + (e.contributor ? ' · @' + markdownText(e.contributor) : '');
    }).join('\n') + '\n';
  }

  function dayText(day) {
    const date = new Date(day + 'T00:00:00Z');
    return DAYS[date.getUTCDay()] + ' ' + A.fmtDate(day);
  }

  // ── Page ───────────────────────────────────────────────────────────────
  function render(state, api) {
    const arbor = api.world === 'arbor';
    const base = matching(state, true);
    const rows = state.fam === 'all' ? base : base.filter(function (e) { return e.family === state.fam; });
    const shown = rows.slice(0, state.shown);
    const dated = state.events.filter(function (e) { return e.iso; });
    const range = dated.length ? A.fmtDate(dated[dated.length - 1].day) + ' to ' + A.fmtDate(dated[0].day) : 'No dated events';
    const perFamily = {};
    base.forEach(function (e) { perFamily[e.family] = (perFamily[e.family] || 0) + 1; });
    const perMonth = {};
    state.events.forEach(function (e) { if (e.month) perMonth[e.month] = (perMonth[e.month] || 0) + 1; });

    const items = [];
    let lastMonth = null;
    let lastDay = null;
    shown.forEach(function (e, i) {
      const month = e.month || 'undated';
      const day = e.day || 'undated';
      if (month !== lastMonth) {
        lastMonth = month;
        lastDay = null;
        let n = 0;
        for (let k = i; k < rows.length && (rows[k].month || 'undated') === month; k++) n += 1;
        items.push(html`<div class="it it-month"><div class="it-m"><h2>${e.month ? MONTHS[+e.month.slice(5, 7) - 1] + ' ' + e.month.slice(0, 4) : 'Date unavailable'}</h2><span class="hud">${n} ${n === 1 ? 'event' : 'events'}</span></div></div>`);
      }
      if (day !== lastDay) {
        lastDay = day;
        items.push(html`<div class="it"><div class="it-d"><span class="hud">${e.day ? dayText(e.day) : 'Date unavailable'}</span><i class="day-rule"></i></div></div>`);
        (state.reports[e.day] || []).forEach(function (report) {
          items.push(html`<div class="it"><div class="it-r"><i></i><span class="hud">Meta report</span><a class="it-r-link" href="${A.url(report.url)}">${report.title}</a></div></div>`);
        });
      }
      const verb = e.change && !arbor && e.change[0] !== e.change[1]
        ? LABEL[e.family] + ' ' + e.change[0] + '★ to ' + e.change[1] + '★'
        : LABEL[e.family];
      const name = e.id
        ? html`<a class="sk-b" href="${A.href('dossier', { id: e.id })}">${e.skill}</a>`
        : html`<span class="sk-t ${e.kind === 'classified' ? 'is-classified' : ''}">${e.skill}</span>`;
      items.push(html`<div class="it"><div class="it-e f-${e.family}">
        <span class="ev-v"><i></i>${verb}</span>
        <div class="ev-m">
          <span class="ev-sk">${name}<span class="ev-ty">${e.kind === 'generic' ? e.type + ' · generic' : e.kind === 'named' ? 'named' : 'classified'}</span></span>
          ${e.kind === 'classified' ? html`<p class="ev-dt">Identity withheld: public standing at this event is not established.</p>` : ''}
          ${e.iso ? html`<time class="fine" datetime="${e.iso}">${e.iso.slice(11, 16)} UTC</time>` : ''}
        </div>
        <span class="ev-who">${e.kind === 'classified' ? html`<span class="h">@[anonymous]</span>` : e.contributor ? html`<a class="h handle" href="${A.href('profile', { handle: e.contributor })}">@${e.contributor}</a><img class="av" src="${A.avatar(e.contributor, 44)}" alt="" width="22" height="22" loading="lazy" decoding="async">` : ''}</span>
      </div></div>`);
    });

    const months = Object.keys(perMonth).sort().reverse();
    const rest = rows.length - shown.length;

    return html`<div class="wrap ch-head">
        <div class="plate"><span class="pl-mark">Registry</span><i class="pl-sep"></i><span>Full changelog of skills</span><i class="pl-sep"></i><span>${range}</span><i class="pl-rule"></i></div>
        <h1 class="h1" id="changelog-title" tabindex="-1">Changelog</h1>
        <p class="lede">Every recorded change to a skill, newest first: promotions and demotions, Origin moves, evidence, fusions, renames and Trust Magnitude recalibrations. Read straight from the skill timelines in the registry.</p>
        <div class="ch-stats">
          <div class="ch-stat"><b>${count(state.events.length)}</b><span class="fine">events</span></div>
          <div class="ch-stat"><b>${count(state.touched)}</b><span class="fine">skills touched</span></div>
          <div class="ch-stat"><b>${Object.keys(state.reports).length}</b><span class="fine">meta reports marked</span></div>
        </div>
      </div>
      <div class="wrap">
        <div class="ch-ctl">
          <div class="ch-row">
            <label class="field">${SEARCH}<input type="search" placeholder="Search a skill or contributor" aria-label="Search a skill or contributor" value="${state.q}" data-input="q" autocomplete="off"></label>
            <select class="ch-sel" aria-label="Jump to month" data-change="month" value="${state.month}">
              <option value="all" ${state.month === 'all' ? A.raw('selected') : ''}>All months</option>
              ${months.map(function (k) { return html`<option value="${k}" ${state.month === k ? A.raw('selected') : ''}>${MONTHS[+k.slice(5) - 1]} ${k.slice(0, 4)} (${count(perMonth[k])})</option>`; })}
            </select>
            <div class="ch-act">
              <button class="btn btn-ghost" type="button" data-act="copy">${state.copied ? 'Copied' : 'Copy as Markdown'}</button>
              <button class="btn btn-ghost" type="button" data-act="download">Download .md</button>
            </div>
          </div>
          <div class="ch-chips" role="group" aria-label="Filter by kind of change">${FAMILIES.map(function (f) {
            return html`<button class="chip" type="button" aria-pressed="${state.fam === f[0]}" data-act="family" data-family="${f[0]}">${f[1]} <span class="n">${f[0] === 'all' ? base.length : (perFamily[f[0]] || 0)}</span></button>`;
          })}</div>
        </div>
        <div class="ch-list">
          ${items}
          ${rows.length === 0 ? html`<div class="ch-empty stack gap-2"><h2 class="h3">No changes match</h2><p class="small">Clear the search or pick another kind of change or month.</p></div>` : ''}
        </div>
        ${rows.length ? html`<div class="ch-more">${rest > 0 ? html`<button class="btn btn-solid" type="button" data-act="more">Show more</button>` : ''}<span class="fine" role="status">Showing ${count(shown.length)} of ${count(rows.length)} events</span></div>` : ''}
      </div>`;
  }

  A.define('changelog', {
    load: load,
    state: function (data) { return Object.assign({ q: '', fam: 'all', month: 'all', shown: PAGE, copied: false }, data); },
    render: render,
    mounted: function () {
      A.onWorld(function (detail) {
        if (!detail || detail.source !== 'user') return;
        setTimeout(function () { const h = document.getElementById('changelog-title'); if (h) h.focus({ preventScroll: true }); }, 0);
      });
    },
    actions: {
      family: function (api, node) { api.set({ fam: node.dataset.family, shown: PAGE }); },
      more: function (api) { api.set({ shown: api.state.shown + PAGE }); },
      copy: function (api) {
        const text = markdown(matching(api.state, false));
        const done = function () { api.set({ copied: true }); setTimeout(function () { api.set({ copied: false }); }, 1800); };
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, function () {});
      },
      download: function (api) {
        const blob = new Blob([markdown(matching(api.state, false))], { type: 'text/markdown;charset=utf-8' });
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = 'gaia-meta-changelog.md';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        setTimeout(function () { URL.revokeObjectURL(link.href); }, 1000);
      },
    },
    inputs: {
      q: function (api, node) { api.set({ q: node.value, shown: PAGE }); },
      month: function (api, node) { api.set({ month: node.value, shown: PAGE }); },
    },
  });

  window.GaiaAtlasChangelog = { build: build, matching: matching, markdown: markdown };
}());
