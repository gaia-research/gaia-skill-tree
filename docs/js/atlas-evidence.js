// Evidence policy authority: docs/agents/curation-authority-map.md
/**
 * atlas-evidence.js — Evidence and trust. Ported from the prototype board Evidence.dc.html.
 *
 * The board is one page with four tabs. In production each tab is its own route, so each
 * has an address and its own built HTML; the tabs are links between them:
 *   evidence     /evidence/              Evidence Library: every named-skill evidence row
 *   ledger       /trust/ledger/          Trust Ledger: every graded record (Yggdrasil only)
 *   method       /trust/                 Trust Methodology, numbers read from tm-config.js
 *   challenges   /trust/challenges/      the challenge projection and held reviews
 *
 * Data: docs/graph/named/index.json (evidence rows), docs/graph/ledger/data.json,
 * docs/api/v1/challenges/*.json (through challenge-surfaces.js).
 *
 * A skill at one star or below is not yet named: its rows are counted, but listed without
 * the holder, the source or the notes, any of which could name them.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;
  const raw = A.raw;

  const GRADES = [['S', 'Platinum'], ['A', 'Gold'], ['B', 'Silver'], ['C', 'Bronze'], ['-', 'Ungraded']];
  const GRADE_NAME = { S: 'Platinum', A: 'Gold', B: 'Silver', C: 'Bronze', '-': 'Ungraded' };
  const FLOORS = [['C', 20, 'up to 2★'], ['B', 50, 'up to 3★'], ['A', 100, 'up to 4★'], ['S', 250, 'up to 6★, with the gate']];
  const PAGE = 60;
  const LENS = raw('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.6"></circle><path d="M16 16l4.5 4.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"></path></svg>');
  const TABS = [['evidence', 'Evidence Library', 'evidence'], ['ledger', 'Trust Ledger', 'ledger'], ['method', 'Methodology', 'trust/'], ['challenges', 'Challenges', 'challenges']];

  // One renderer names where an evidence row came from, on every surface (evidence-provenance.js).
  const P = window.GaiaEvidenceProvenance;

  // ── Data ───────────────────────────────────────────────────────────────
  function load() {
    return Promise.all([A.registry(), A.load('ledger')]).then(function (parts) {
      const reg = parts[0];
      const rows = [];
      const types = {};
      reg.skills.forEach(function (s) {
        P.markDuplicates((s.entry && s.entry.evidence) || []).forEach(function (e) {
          const grade = GRADE_NAME[e.grade] && e.grade !== '-' ? e.grade : '-';
          const type = e.type || 'unspecified';
          types[type] = (types[type] || 0) + 1;
          rows.push({
            grade: grade, type: type, typeRecorded: e.type, date: String(e.date || ''),
            src: s.redacted ? '' : String(e.source || ''), notes: s.redacted ? '' : String(e.notes || ''),
            // The recorded row, for the shared provenance renderer. Withheld with the source until the skill is named.
            ev: s.redacted ? null : e,
            id: s.id, slug: s.slug, lv: s.lv, br: s.br, redacted: s.redacted,
          });
        });
      });
      rows.sort(function (a, b) { return b.date.localeCompare(a.date) || a.slug.localeCompare(b.slug); });
      // The ledger projection is not the authority on who may be named: a row is listed only
      // when the registry's current record for that skill is public (named, two stars or more).
      const ledger = (parts[1].rows || []).filter(function (r) {
        const current = r && typeof r.skillId === 'string' ? reg.byId[r.skillId] : null;
        return !!current && !current.redacted && current.lv >= 2 && A.levelNum(r.currentStars) >= 2;
      }).map(function (r) {
        return { id: r.skillId, tm: r.tm || 0, gr: GRADE_NAME[r.grade] && r.grade !== '-' ? r.grade : '-', lv: A.levelNum(r.currentStars), br: r.branch || 'standard', o: r.origin === true };
      }).sort(function (a, b) { return b.tm - a.tm || a.id.localeCompare(b.id); });
      return {
        rows: rows, types: types, counts: reg.counts, ledger: ledger,
        summary: parts[1].summary || {}, withheld: (parts[1].rows || []).length - ledger.length,
        apexHeld: reg.counts.levels[6] || 0,
      };
    });
  }

  // ── Shared head and tabs ───────────────────────────────────────────────
  function head(state, api, tab) {
    const arbor = api.world === 'arbor';
    const total = state.summary.total || state.ledger.length;
    return html`<div class="wrap ev-head">
        <div class="plate"><span class="pl-mark">${tab === 'method' ? 'Trust Methodology' : 'The Codex'}</span><i class="pl-sep"></i><span>Evidence and trust</span><i class="pl-sep"></i><span>${state.counts.evidence} named-skill rows${arbor ? '' : ' · ' + total + ' ledger records'}</span><i class="pl-rule"></i></div>
        <h1 class="h1" id="evidence-title" tabindex="-1">Evidence and trust</h1>
        <p class="lede">Every rank in the registry is backed by evidence you can open. The metal is the grade; the ledger is the sum; the Codex is the method.</p>
        ${arbor ? html`<p class="small lens-note">You are viewing through the Arbor lens. Evidence grades belong to Yggdrasil standing and keep their meaning here; Arbor adds no grades of its own. The Trust Ledger sits beside this library under the Yggdrasil lens. Benchmark receipts that Arbor will read live under <a class="link" href="${A.href('benchmarks')}">Benchmarks and stamps</a>.</p>${A.heaven(null, { slim: true })}` : ''}
      </div>
      <div class="wrap">
        <nav class="tabs" aria-label="Evidence sections">${TABS.filter(function (t) { return !(arbor && t[0] === 'ledger' && tab !== 'ledger'); }).map(function (t) {
          return html`<a href="${A.href(t[2])}" aria-current="${t[0] === tab ? 'page' : 'false'}">${t[1]}</a>`;
        })}</nav>
      </div>`;
  }

  // ── Library ────────────────────────────────────────────────────────────
  function library(state, api) {
    const c = state.counts;
    const metals = GRADES.map(function (m) {
      const n = c.grades[m[0]] || 0;
      return { g: m[0], name: m[1], n: n, pct: c.evidence ? (n / c.evidence * 100).toFixed(1) : '0' };
    });
    const typeMost = Math.max.apply(null, [1].concat(Object.keys(state.types).map(function (k) { return state.types[k]; })));
    const types = Object.keys(state.types).sort(function (a, b) { return state.types[b] - state.types[a] || a.localeCompare(b); });
    const q = state.q.trim().toLowerCase();
    const rows = state.rows.filter(function (r) {
      return (!state.g || r.grade === state.g) && (!state.t || r.type === state.t)
        && (!q || (r.src + ' ' + r.notes + ' ' + (r.redacted ? r.slug : r.id)).toLowerCase().indexOf(q) >= 0);
    });
    const shown = rows.slice(0, state.shown);
    const filtered = !!(state.g || state.t || q);

    return html`${head(state, api, 'evidence')}
      <div class="wrap">
        <div class="stack gap-3 lib-top">
          <div class="alloy" role="img" aria-label="Grade distribution: ${metals.map(function (m) { return m.name + ' ' + m.n; }).join(', ')}">${metals.map(function (m) { return html`<div class="ingot" data-g="${m.g}" style="flex: ${m.n} 1 0; height: 100%"></div>`; })}</div>
          <div class="metal-key">${metals.map(function (m) {
            return html`<button class="stack gap-1 metal-pick" type="button" data-act="grade" data-grade="${m.g}" aria-pressed="${state.g === m.g}"><span class="metal" data-g="${m.g}">${m.name}${state.g === m.g ? ' · filtered' : ''}</span><span class="num metal-n">${m.n}</span><span class="fine">${m.pct}%</span></button>`;
          })}</div>
        </div>
        <div class="lib">
          <aside class="stack gap-3" aria-label="Evidence types">
            <h2 class="h4">Evidence types</h2>
            <div class="types">${types.map(function (t) {
              return html`<button type="button" aria-pressed="${state.t === t}" data-act="type" data-type="${t}"><span class="evt" data-t="${t}">${t}</span><span class="num small type-n">${state.types[t]}</span><span class="bar"><i style="width: ${(state.types[t] / typeMost * 100).toFixed(0)}%"></i></span></button>`;
            })}</div>
            <p class="fine">Counts cover all ${c.evidence} named-skill evidence rows on the record, as of ${A.fmtDate(c.snapshot)}.</p>
          </aside>
          <div class="stack gap-2">
            <div class="row gap-2 wrapx lib-bar">
              <label class="field grow lib-search">${LENS}<span class="sr-only">Search evidence</span><input type="search" placeholder="Search sources, skills, notes" value="${state.q}" data-input="q" autocomplete="off"></label>
              ${filtered ? html`<button class="btn btn-quiet" type="button" data-act="clear">Clear filters</button>` : ''}
            </div>
            <span class="small lib-count" role="status">${rows.length} ${rows.length === 1 ? 'row' : 'rows'}${state.g ? ' · ' + GRADE_NAME[state.g] : ''}${state.t ? ' · ' + state.t : ''}${rows.length > shown.length ? ' · first ' + shown.length + ' shown' : ''}</span>
            <div role="list">${shown.map(function (e) {
              const name = e.redacted
                ? html`<span class="sk-name ev-skill">/${e.slug}</span>`
                : html`<a class="sk-name ev-skill" data-l="${e.lv}" data-b="${e.br === 'unique' ? 'unique' : 'suite'}" href="${A.href('dossier', { id: e.id })}">/${e.slug}</a>`;
              const source = e.redacted
                ? html`<span class="fine">Source and notes are withheld until this skill is named.</span>`
                : html`${A.raw(P.renderSource(e.ev))}<span class="fine ev-facts">${A.raw(P.renderEvaluator(e.ev))}${A.raw(P.renderDuplicate(e.ev))}${e.notes ? html`<span>${e.notes}</span>` : ''}</span>`;
              return html`<div class="row-ev" role="listitem">
                <span class="metal ev-metal" data-g="${e.grade}">${GRADE_NAME[e.grade]}</span>
                <span class="stack gap-1">${name}<span class="fine">${e.date ? html`<time datetime="${e.date}">${e.date}</time>` : 'undated'}</span></span>
                <span class="evt ev-type" data-t="${e.type}">${P.typeLabel(e.typeRecorded)}</span>
                <span class="stack gap-1 c4">${source}</span>
              </div>`;
            })}</div>
            ${rows.length === 0 ? html`<p class="small lib-empty">No row matches these filters. Clear a filter or search a different source.</p>` : ''}
            ${rows.length > shown.length ? html`<div class="more"><button class="btn btn-ghost" type="button" data-act="more">Show ${Math.min(PAGE, rows.length - shown.length)} more</button></div>` : ''}
          </div>
        </div>
      </div>`;
  }

  // ── Ledger ─────────────────────────────────────────────────────────────
  function ledger(state, api) {
    if (api.world === 'arbor') {
      return html`${head(state, api, 'ledger')}
        <div class="wrap ledger-wrap"><div class="lens-gate"><p class="small">The Trust Ledger sums standing: Trust Magnitude and grade, which are Yggdrasil readings. Arbor does not grade skills, so switch to Yggdrasil to see it.</p><button class="btn btn-solid" type="button" data-act="toYgg">Switch to Yggdrasil</button></div></div>`;
    }
    const s = state.summary;
    const shown = state.ledger.slice(0, state.shown);
    const cells = [['Records', s.total, null], ['S', s.S, 'S'], ['A', s.A, 'A'], ['B', s.B, 'B'], ['C', s.C, 'C'], ['Ungraded', s.ungraded, '-']];
    return html`${head(state, api, 'ledger')}
      <div class="wrap stack gap-4 ledger-wrap">
        <div class="sumgrid" aria-label="Ledger grade summary">${cells.map(function (cell) {
          return html`<div>${cell[2] ? html`<span class="metal sum-metal" data-g="${cell[2]}">${cell[0]}</span>` : html`<span class="hud">${cell[0]}</span>`}<span class="num sum-n">${cell[1] == null ? '—' : cell[1]}</span></div>`;
        })}</div>
        <div class="scroll-x">
          <table class="ledger">
            <thead><tr><th scope="col">#</th><th scope="col">Skill</th><th scope="col" class="hide-sm">Branch</th><th scope="col">Stars</th><th scope="col">Trust Magnitude</th><th scope="col" class="r">Grade</th></tr></thead>
            <tbody>${shown.map(function (r, i) {
              const branch = r.br === 'unique' ? 'unique' : 'suite';
              return html`<tr>
                <td class="num led-n">${String(i + 1).padStart(2, '0')}</td>
                <td><a class="sk-name" data-l="${r.lv}" data-b="${branch}" href="${A.href('dossier', { id: r.id })}">${r.id}</a>${A.contestMark(state.contested, [r.id], r.o, 'led-mark')}</td>
                <td class="hide-sm hud led-branch">${r.br === 'unique' ? '◉ Unique' : r.br === 'suite' ? '◆ Suite' : 'shared'}</td>
                <td><span class="rk" data-l="${r.lv}" data-b="${branch}">${A.rankName(r.lv, r.lv >= 4 ? r.br : 'standard')}</span></td>
                <td><div class="row gap-2"><div class="meter sm grow led-meter"><i style="width: ${A.meterPct(r.tm)}%"></i>${FLOORS.map(function (f) { return html`<b style="left: ${A.meterPct(f[1])}%"></b>`; })}</div><span class="num small led-tm">${r.tm.toFixed(2)}</span></div></td>
                <td class="r"><span class="metal led-grade" data-g="${r.gr}">${r.gr}</span></td>
              </tr>`;
            })}</tbody>
          </table>
        </div>
        ${state.ledger.length > shown.length ? html`<div class="more"><button class="btn btn-ghost" type="button" data-act="more">Show ${Math.min(PAGE, state.ledger.length - shown.length)} more</button></div>` : ''}
        <p class="fine">${shown.length} of ${state.ledger.length} named records shown, highest Trust Magnitude first.${state.withheld > 0 ? ' ' + state.withheld + ' more ' + (state.withheld === 1 ? 'record belongs to a skill' : 'records belong to skills') + ' not yet named and ' + (state.withheld === 1 ? 'is' : 'are') + ' counted above but not listed.' : ''} The meter is logarithmic from 0 to 500 with notches at the C, B, A and S floors.</p>
      </div>`;
  }

  // ── Trust Methodology: every number is read from the live scoring configuration ─────────
  // (docs/js/tm-config.js, the frontend source of truth that mirrors src/gaia_cli/trustMagnitude.py).
  // Nothing numeric is typed here: a change to the configuration changes this page at the next
  // build and in the browser. Star ceilings and the Apex predicates are rules of the Codex, not
  // scoring parameters, so they are written out.
  const STAR_CEILING = { C: 'up to 2★', B: 'up to 3★', A: 'up to 4★', S: 'up to 6★, with the gate' };
  const TYPE_NAMES = { 'github-stars-own': 'GitHub stars, own repository', 'proxy-containment': 'Proxy containment', 'verifier-attestation': 'Verifier attestation', 'benchmark-result': 'Benchmark result', arxiv: 'arXiv paper', 'peer-review': 'Peer review', 'repo-own': 'Own repository activity', 'self-attestation': 'Self attestation', 'social-signal': 'Social signal', 'fusion-recipe': 'Fusion recipe', 'npm-downloads': 'npm downloads', engagement: 'Engagement, without views' };

  function num(value) { return String(Math.round(value * 1000) / 1000); }
  function listOf(items) { return items.length > 1 ? items.slice(0, -1).join(', ') + ' and ' + items[items.length - 1] : items.join(''); }

  function typeRows(TM, published) {
    return Object.keys(TM.TYPES).map(function (key) {
      const c = TM.TYPES[key];
      const factors = (c.plateau && c.plateau.factors) || [1];
      const rows = c.plateau ? c.plateau.maxRows : 1;
      const repeat = rows <= 1 ? 'best row only' : 'up to ' + rows + ' rows: ' + factors.map(function (f) { return '×' + num(f); }).join(', ') + (rows > factors.length ? ', then ×' + num(factors[factors.length - 1]) : '');
      const declared = (published || []).filter(function (p) { return p && p.id === key; })[0];
      const fresh = ENGINE_FRESHNESS[key] ? engineFreshness(key, declared) : (c.freshness ? '−' + num(c.freshness.decayPerYear * 100) + '% a year' : 'none');
      const floorList = ['S', 'A', 'B', 'C'].filter(function (g) { return c.gradeFloors && c.gradeFloors[g] != null; });
      const floors = floorList.length ? floorList.map(function (g) { return html`<span class="tm-floor">${g} ${num(c.gradeFloors[g])}</span>`; }) : 'ungraded';
      const cap = c.contributionCap != null ? 'contributes ' + num(c.contributionCap) : (c.cap == null ? 'none' : num(c.cap));
      return html`<tr>
        <th scope="row"><span class="tm-type">${TYPE_NAMES[key] || key}</span><span class="hud">${key}</span></th>
        <td class="tm-formula">${c.formula}</td>
        <td class="num">×${num(c.weight)}</td>
        <td class="num">${cap}</td>
        <td>${repeat}</td>
        <td>${fresh}</td>
        <td class="num">${floors}</td>
        <td class="num">${c.gradeCeiling || (floorList.length ? 'S' : 'n/a')}</td>
      </tr>`;
    });
  }

  // Types the engine scores that the site's configuration does not describe. Their parameters
  // come from the registry's published type list, as declared there.
  // Where the engine and the published type list disagree, the page shows what the engine
  // computes and says what the list declares (issue #2549). Engagement: the engine's decay
  // table (trustMagnitude._freshnessFactor) has no entry for it, so no decay is applied.
  const ENGINE_FRESHNESS = { engagement: 'none' };

  function engineFreshness(id, published) {
    return html`${ENGINE_FRESHNESS[id]} applied by the engine. The published contract declares: ${(published && published.freshness) || 'nothing'} (<a class="link" href="https://github.com/gaia-research/gaia-skill-tree/issues/2549">#2549</a>)`;
  }

  function publishedRows(TM, published) {
    return (published || []).filter(function (p) { return p && typeof p.id === 'string' && !TM.TYPES[p.id] && !(TM.ALIASES && TM.ALIASES[p.id]); }).map(function (p) {
      const plateau = Array.isArray(p.plateau) && p.plateau.length ? p.plateau : [1];
      const rows = Number(p.maxEntriesPerSkill) || plateau.length;
      const repeat = rows <= 1 ? 'best row only' : 'up to ' + rows + ' rows: ' + plateau.map(function (f) { return '×' + num(Number(f)); }).join(', ');
      return html`<tr class="tm-published">
        <th scope="row"><span class="tm-type">${TYPE_NAMES[p.id] || p.id}</span><span class="hud">${p.id}</span><span class="hud tm-flag">engine only</span></th>
        <td class="tm-formula">${p.magnitude || ''}</td>
        <td class="num">×${num(Number(p.weight))}</td>
        <td class="num">${p.cap == null ? 'none' : num(Number(p.cap))}</td>
        <td>${repeat}</td>
        <td>${ENGINE_FRESHNESS[p.id] ? engineFreshness(p.id, p) : (p.freshness || 'not declared')}</td>
        <td>not in the site configuration</td>
        <td class="num">${p.gradeCeiling || 'n/a'}</td>
      </tr>`;
    });
  }

  function method(state, api) {
    const TM = window.TM_CONFIG || null;
    const extra = TM ? publishedRows(TM, state.published) : [];
    const extraIds = TM ? (state.published || []).filter(function (p) { return p && typeof p.id === 'string' && !TM.TYPES[p.id] && !(TM.ALIASES && TM.ALIASES[p.id]); }).map(function (p) { return p.id; }) : [];
    const extraList = A.raw(listOf(extraIds.map(function (id) { return '<span class="hud">' + A.esc(id) + '</span>'; })));
    const grades = TM ? TM.OVERALL_GRADES.slice().sort(function (a, b) { return a.floor - b.floor; }) : [];
    const floorOf = function (g) { const found = grades.filter(function (x) { return x.grade === g; })[0]; return found ? num(found.floor) : ''; };
    const Y = TM ? TM.YGGDRASIL_III : null;
    const sNote = TM ? ((TM.OVERALL_GRADES.filter(function (g) { return g.grade === 'S'; })[0] || {}).note || '') : '';
    const named = function (keys) { return listOf(keys.map(function (k) { return (TYPE_NAMES[k] || k).toLowerCase(); })); };
    return html`${head(state, api, 'method')}
      <div class="wrap codex">
        <nav class="toc" aria-label="On this page"><span class="hud toc-h">On this page</span><a href="#m1">Per-row score</a><a href="#types">Evidence types</a><a href="#m2">Trust Magnitude</a><a href="#m3">Grades and floors</a><a href="#m4">The S diversity gate</a><a href="#m5">The Apex gate</a></nav>
        <article class="article">
          <h2 class="h2 first" id="m1">Per-row score</h2>
          <p class="body">Every evidence row is scored once, in this order: the type's raw magnitude, its cap, its weight, decay for age, a discount if the row is inherited from the capability, then the repeat factor for its place among rows of the same type.</p>
          <div class="formula"><span class="ln">row_score = min(magnitude, cap) × weight × freshness</span><span class="ln">            × inherit × repeat</span><span class="ln c">magnitude: the type's formula in the table below</span><span class="ln c">freshness: 1 − decay × years since last verified, never below 0</span><span class="ln c">inherit:   1 for own rows, less for inherited rows</span><span class="ln c">repeat:    by rank among rows of one type, best first</span></div>
          <p class="body">A social signal is the one exception to that order, and its table formula already shows it: the cap applies to the view term alone, and the creator and engagement multipliers apply after the cap. They are not applied a second time. Its repeat factors are ranked per creator.</p>
          ${TM ? html`<h2 class="h2" id="types">Evidence types</h2>
          <p class="body">The ${Object.keys(TM.TYPES).length} evidence types in the site's scoring configuration, with each one's magnitude formula and parameters${extraIds.length ? ', followed by ' + extraIds.length + ' more that only the registry engine scores today' : ''}. A per-row grade is read from the row's own score against that type's floors, and never rises above the type's ceiling.</p>
          <div class="tm-scroll" tabindex="0" role="region" aria-label="Evidence type parameters">
            <table class="tm-types">
              <thead><tr><th scope="col">Type</th><th scope="col">Magnitude</th><th scope="col">Weight</th><th scope="col">Cap</th><th scope="col">Repeat rows</th><th scope="col">Freshness decay</th><th scope="col">Per-row grade floors</th><th scope="col">Ceiling</th></tr></thead>
              <tbody>${typeRows(TM, state.published)}${extra}</tbody>
            </table>
          </div>
          ${extraIds.length ? html`<p class="body tm-gap"><b class="rule-mark">Not yet in the site configuration.</b> The registry engine also scores ${extraList}. A row of ${extraIds.length === 1 ? 'that type' : 'those types'} counts toward Trust Magnitude in the registry, but the site's scoring configuration does not describe ${extraIds.length === 1 ? 'it' : 'them'}, so the site cannot show ${extraIds.length === 1 ? 'its' : 'their'} per-row arithmetic or per-row grade. The rows marked engine only are read from the registry's published type list, as declared there, not from the configuration. Tracked as <a class="link" href="https://github.com/gaia-research/gaia-skill-tree/issues/2549">issue #2549</a>.</p>` : ''}
          <p class="fine">Benchmark lanes: ${Y.benchmarkVerifiedLanes.join(', ')} score as verified; ${Y.benchmarkReportedLanes.join(', ')} score as reported; ${Y.benchmarkRejectedLanes.join(', ')} score nothing.</p>` : ''}
          <h2 class="h2" id="m2">Trust Magnitude</h2>
          <p class="body">A skill's Trust Magnitude is the sum of its row scores over its own and inherited rows, deduplicated by source URL, with the social-signal rows capped as a group.</p>
          <div class="formula"><span class="ln">TM(skill) = Σ non-social row scores</span><span class="ln">          + min(Σ social-signal row scores, ${TM && TM.TYPES['social-signal'] ? num(TM.TYPES['social-signal'].cap) : '80'})</span><span class="ln c">over the skill's own rows and inherited rows, deduplicated by source</span></div>
          <p class="body">Two caps apply across rows. First, a skill's social-signal rows together cannot add more than ${TM && TM.TYPES['social-signal'] ? html`<span class="num">${num(TM.TYPES['social-signal'].cap)}</span>` : '80'}, however many creators they come from. <b class="rule-mark">Engine rule.</b> The engine applies this to the summed social rows; the site configuration holds the figure only as the type's per-row cap, which is the same number (<a class="link" href="https://github.com/gaia-research/gaia-skill-tree/issues/2549">#2549</a>).</p>
          ${TM ? html`<p class="body">Second, a skill that is a component of a suite and cites the suite's own repository cannot draw more than <span class="num">${num(Y.suiteRepositoryBaselineCap)}</span> in total from that repository's ${named(Y.suiteRepositoryBaselineTypes)} rows, which keeps a shared repository just under the grade B floor of <span class="num">${floorOf('B')}</span>.</p>` : ''}
          <h2 class="h2" id="m3">Grades and floors</h2>
          <p class="body">The overall grade is read from Trust Magnitude and sets a ceiling on stars. The floors are read from the configuration; the star ceiling beside each is a <b class="rule-mark">Codex rule</b> (<a class="link" href="${A.href('methodology')}#grade-thresholds">grade thresholds in the Codex</a>).</p>
          ${TM ? html`<div class="floors">${grades.map(function (g) { return html`<div><span class="metal floor-metal" data-g="${g.grade}">${g.grade}</span><span class="num floor-n">TM ≥ ${num(g.floor)}</span><span class="fine">${g.name} · ${STAR_CEILING[g.grade] || ''}</span></div>`; })}</div>`
            : html`<div class="floors">${FLOORS.map(function (f) { return html`<div><span class="metal floor-metal" data-g="${f[0]}">${f[0]}</span><span class="num floor-n">TM ≥ ${f[1]}</span><span class="fine">${f[2]}</span></div>`; })}</div>`}
          <h2 class="h2" id="m4">The S diversity gate</h2>
          <p class="body">Magnitude alone cannot reach S. ${TM ? html`At <span class="num">${floorOf('S')}</span> or more, the configuration states the gate as: <q>${sNote}</q>. The independent witness is a positive, eligible ${named(TM.S_WITNESS_TYPES).replace(/ and /, ' or ')} row.` : 'A skill also needs three distinct positive-scoring evidence types and at least one independent witness: a benchmark result, a verifier attestation or a peer review.'} A fusion recipe is structural metadata: it scores nothing and is not one of the distinct types.</p>
          <h2 class="h2" id="m5">The Apex gate</h2>
          <p class="body">Apex, the sixth star, requires six predicates at once: five A-graded origins, one directly nested Suite, one depth-two-only origin, an overall grade of S, an A or S source held for 180 days, and a signed promotion pull request. ${state.apexHeld ? (state.apexHeld === 1 ? 'One record meets' : state.apexHeld + ' records meet') + ' all six today.' : 'No record meets all six today.'}</p>
          <p class="fine"><b class="rule-mark">Codex rule.</b> The six predicates and their thresholds are rules of the Codex, written here, not scoring parameters: <a class="link" href="${A.href('methodology')}#apex-gate">the Apex gate in the Codex</a>.</p>
          <p class="fine">${TM ? 'What this page reads from the site\'s scoring configuration, at build and again in the browser: each type\'s magnitude formula, weight, cap, repeat factors, decay and per-row grade floors, the benchmark lanes, the suite repository cap, the overall grade floors and the wording of the S gate. What it writes out as Codex rules: the order of operations, the star ceiling of each grade and the Apex predicates. ' : ''}The ruling text, a worked example and the closed gameability vectors are in <a class="link" href="${A.href('methodology')}">the Codex's Trust Methodology chapter</a>; the rule book itself is <a class="link" href="${A.url('codex.html')}">the Codex</a>.</p>
        </article>
      </div>`;
  }

  // ── Challenges ─────────────────────────────────────────────────────────
  const MARKS = [
    ['Open · scoped', 'A shallow notch: one capability under test.', 'Open, scoped challenge mark', '<path d="M5 3H10L12 9L14 3H19L21 5V19L19 21H5L3 19V5Z" fill="var(--challenge-slate)" stroke="var(--challenge)" stroke-width=".9"></path><path class="heat" d="M6 19L11 14M9 19L14 14M12 19L17 14M15 19L19 15" stroke="var(--challenge)" stroke-width=".7"></path>'],
    ['Open · material', 'A deep notch past centre: Origin is contested.', 'Open, material challenge mark', '<path d="M5 3H9L12 15L15 3H19L21 5V19L19 21H5L3 19V5Z" fill="var(--challenge-slate)" stroke="var(--challenge)" stroke-width=".9"></path><path class="heat" d="M5 19L9 15M7 20L11 16M15 20L19 16M17 18L20 15" stroke="var(--challenge)" stroke-width=".7"></path>'],
    ['Rebutted', 'Struck steel with an inlaid chevron. Permanent.', 'Rebutted challenge hallmark', '<path d="M5 3H19L21 5V19L19 21H5L3 19V5Z" fill="var(--challenge-steel)" stroke="var(--challenge-deep)" stroke-width=".9"></path><path d="M8 13L12 9L16 13" fill="none" stroke="var(--challenge-deep)" stroke-width="1.6"></path>'],
    ['Resolved upstream', 'Answered by improving the skill: a plinth bar beneath.', 'Resolved upstream hallmark', '<path d="M5 3H19L21 5V19L19 21H5L3 19V5Z" fill="var(--challenge-steel)" stroke="var(--challenge-deep)" stroke-width=".9"></path><path d="M8 12L12 8L16 12" fill="none" stroke="var(--challenge-deep)" stroke-width="1.6"></path><path d="M7 17H17" stroke="var(--challenge-deep)" stroke-width="1.6"></path>'],
  ];

  function challengeStatus(result) {
    if (!result) return ['The challenge projection is being read.', 'gaia-challenge-projection/v1'];
    const projection = result.projection || { status: 'unavailable', subjects: [] };
    if (projection.status === 'verified') {
      const n = projection.subjects.length;
      return [n ? n + (n === 1 ? ' subject has' : ' subjects have') + ' an admitted challenge on record.' : 'No public challenge is on record.', 'gaia-challenge-projection/v1 · ' + n + (n === 1 ? ' subject' : ' subjects')];
    }
    return projection.loadFailed
      ? ['The challenge projection could not be loaded, so nothing is shown here.', 'gaia-challenge-projection/v1 · could not be loaded']
      : ['No challenge can be confirmed or ruled out: the challenge projection reports its source as unavailable.', 'gaia-challenge-projection/v1 · source status: unavailable · 0 subjects'];
  }

  function challenges(state, api) {
    const status = challengeStatus(state.challenge);
    return html`${head(state, api, 'challenges')}
      <div class="wrap stack gap-4 challenges-wrap" id="csMain">
        <div class="row gap-2 ch-status">
          <span class="small ch-line" role="status">${status[0]}</span>
          <span class="hud">${status[1]}</span>
        </div>
        ${api.world === 'arbor' ? html`<p class="small lens-note">A challenge keeps one meaning in every Tree, but the standing it is measured against (Trust Magnitude, grade, Origin) is Yggdrasil standing. Arbor has none, so no challenge here changes anything in Arbor.</p>` : ''}
        <section class="stack gap-2" id="csAdmitted" aria-labelledby="ch-admitted-h">
          <h2 class="h2" id="ch-admitted-h">Admitted challenges</h2>
          <p class="body">A challenge is a public, independently verified test of one claim a skill makes. It is listed here only after the trusted receipt issuer has admitted it. Admission changes no Trust Magnitude, star, grade or Origin: standing moves only by an approved decision.</p>
          <div id="csAdmittedList" data-keep aria-live="polite"><p class="small">The admitted challenges are read from <a class="link" href="${A.url('api/v1/challenges/index.json')}">/api/v1/challenges/index.json</a> when the page loads.</p></div>
        </section>
        <section class="stack gap-2" aria-labelledby="ch-key-h">
          <h2 class="h2" id="ch-key-h">How a challenge reads</h2>
          <p class="body">A verified technical challenge is struck like an assay. Severity is geometry, never colour alone. Answered marks stay on the record. These are the four states; this key is a legend, not a record, and none of these marks is a challenge on file.</p>
        </section>
        <div class="marks">${MARKS.map(function (m) {
          return html`<div class="mark-card"><svg viewBox="0 0 24 24" role="img" aria-label="${m[2]}">${raw(m[3])}</svg><h3 class="h4">${m[0]}</h3><p class="small">${m[1]}</p></div>`;
        })}</div>
        <section class="stack gap-2" id="csHeld" aria-labelledby="ch-held-h">
          <h2 class="h2" id="ch-held-h">Admission held, no effect on standing</h2>
          <p class="body">Review records for leads whose admission was held, or that were rejected or deferred at triage. None is an admitted challenge, and none asserts a dispute or changes a Trust Magnitude, star, grade, Origin or ranking. The assessment shown is the reviewer's own finding, with independence declared and not authenticated.</p>
          <div id="csHeldList" data-keep aria-live="polite"><p class="small">The review records are read from <a class="link" href="${A.url('api/v1/challenges/reviews.json')}">/api/v1/challenges/reviews.json</a> when the page loads.</p></div>
        </section>
      </div>`;
  }

  // ── Views ──────────────────────────────────────────────────────────────
  function focusOnSwitch() {
    A.onWorld(function (detail) {
      if (!detail || detail.source !== 'user') return;
      setTimeout(function () { const h = document.getElementById('evidence-title'); if (h) h.focus({ preventScroll: true }); }, 0);
    });
  }

  function readQuery(api) {
    try {
      const params = new URLSearchParams(window.location.search);
      const patch = {};
      if (params.get('q')) patch.q = params.get('q').slice(0, 160);
      if (GRADE_NAME[params.get('g')]) patch.g = params.get('g');
      if (params.get('t') && api.state.types[params.get('t')]) patch.t = params.get('t');
      if (Object.keys(patch).length) api.set(patch);
    } catch (error) { /* a malformed query is ignored */ }
  }

  function writeQuery(state) {
    try {
      const next = new URL(window.location.href);
      [['q', state.q.trim()], ['g', state.g], ['t', state.t]].forEach(function (pair) {
        if (pair[1]) next.searchParams.set(pair[0], pair[1]); else next.searchParams.delete(pair[0]);
      });
      if (next.href !== window.location.href) window.history.replaceState(window.history.state, '', next.href);
    } catch (error) { /* history may be unavailable */ }
  }

  const base = {
    load: load,
    state: function (data) { return Object.assign({ g: '', t: '', q: '', shown: PAGE, contested: null, challenge: null }, data); },
  };

  A.define('evidence', Object.assign({}, base, {
    render: library,
    mounted: function (api) { readQuery(api); focusOnSwitch(); },
    updated: function (api, previous) { if (previous.q !== api.state.q || previous.g !== api.state.g || previous.t !== api.state.t) writeQuery(api.state); },
    actions: {
      grade: function (api, node) { api.set({ g: api.state.g === node.dataset.grade ? '' : node.dataset.grade, shown: PAGE }); },
      type: function (api, node) { api.set({ t: api.state.t === node.dataset.type ? '' : node.dataset.type, shown: PAGE }); },
      clear: function (api) { api.set({ g: '', t: '', q: '', shown: PAGE }); },
      more: function (api) { api.set({ shown: api.state.shown + PAGE }); },
    },
    inputs: { q: function (api, node) { api.set({ q: node.value, shown: PAGE }); } },
  }));

  A.define('ledger', Object.assign({}, base, {
    render: ledger,
    mounted: function (api) {
      focusOnSwitch();
      A.loadContested().then(function (found) { if (found && found.contested) api.set({ contested: found.contested }); });
    },
    actions: {
      toYgg: function () { A.setWorld('yggdrasil'); },
      more: function (api) { api.set({ shown: api.state.shown + PAGE }); },
    },
  }));

  // The Trust Methodology page also reads the registry's published type list: it names every
  // type the engine scores, including the ones the site's own configuration does not carry yet.
  A.define('method', Object.assign({}, base, {
    load: function () {
      return Promise.all([load(), A.load('api/v1/evidence-types.json').catch(function () { return null; })]).then(function (parts) {
        return Object.assign({}, parts[0], { published: parts[1] && Array.isArray(parts[1].types) ? parts[1].types : [] });
      });
    },
    render: method,
    mounted: focusOnSwitch,
  }));

  A.define('challenges', Object.assign({}, base, {
    render: challenges,
    mounted: function (api) {
      focusOnSwitch();
      const admitted = document.getElementById('csAdmittedList');
      const held = document.getElementById('csHeldList');
      const failed = { projection: { status: 'unavailable', subjects: [], loadFailed: true }, reviews: { reviews: [], loadFailed: true } };
      function draw(result) {
        // The lists are drawn by the shared, fail-closed challenge components.
        if (window.GaiaChallenges && typeof window.GaiaChallenges.renderPage === 'function') {
          window.GaiaChallenges.renderPage({ admitted: admitted, held: held }, result, { root: A.url(''), bindTipsOn: api.el });
        }
        api.set({ challenge: result });
        const raw0 = window.location.hash ? window.location.hash.slice(1) : '';
        if (!raw0) return;
        let id = '';
        try { id = decodeURIComponent(raw0); } catch (error) { return; }
        const target = document.getElementById(id);
        if (target && typeof target.scrollIntoView === 'function') target.scrollIntoView();
      }
      if (window.GaiaChallenges && typeof window.GaiaChallenges.load === 'function') {
        window.GaiaChallenges.load(A.url('api/v1/'), window.GAIA_VERSION).then(draw, function () { draw(failed); });
      } else {
        draw(failed);
      }
    },
  }));
}());
