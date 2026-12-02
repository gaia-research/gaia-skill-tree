/**
 * atlas-dossier.js — the skill dossier at /named/report.html?id=<contributor>/<slug>.
 * Ported from the prototype board Dossier.dc.html.
 *
 * The route is a query parameter, so one file serves every skill. The build renders
 * what is true without an id: an index of every dossier on the record. In the browser
 * the id is read from the address and the full record is drawn from live data:
 *   docs/graph/named/index.json          the named skill, its evidence and timeline
 *   docs/graph/gaia.json                 its generic capability
 *   docs/api/v1/leaderboard.json         Trust Magnitude by evidence type
 *   docs/graph/arbor/**                  pinned identity, lenses, declared relations
 *   docs/api/v1/challenges/*.json        the challenge record (through challenge-surfaces.js)
 *
 * A skill at one star or below is not yet named and has no public dossier.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;
  const raw = A.raw;

  const GRADE_NAME = { S: 'Platinum', A: 'Gold', B: 'Silver', C: 'Bronze', '-': 'Ungraded' };
  const GRADE_FLOOR = [['C', 20], ['B', 50], ['A', 100], ['S', 250]];
  const CEILING = { S: 6, A: 4, B: 3, C: 2, '-': 1 };
  const ACTIONS = {
    evidence_added: 'Evidence added', evidence_graded: 'Evidence graded', evidence_removed: 'Evidence removed',
    migrate_trust_magnitude: 'Trust Magnitude migrated', recalibrate_trust_magnitude: 'Trust Magnitude recalibrated',
    demote: 'Demoted', rank_up: 'Ranked up', calibrate: 'Calibrated', verified: 'Verified',
    type_change: 'Type changed', note: 'Note', upstream_synced: 'Upstream synced', upstream_deprecated: 'Upstream deprecated',
    add: 'Added to the registry', suite_ref_set: 'Suite set', installation_updated: 'Installation updated',
    rename: 'Renamed', name: 'Named', propose: 'Proposed',
  };
  const RANK_ACTIONS = { demote: true, rank_up: true, calibrate: true, name: true };
  const APEX = {
    aGradedOriginsGte5: 'Five A-graded origins', directNestedSuiteGte1: 'One directly nested Suite',
    depth2OnlyReachableGte1: 'One depth-two-only origin', overallGradeS: 'Overall Trust Grade S',
    sourceTenureDaysGte180AorS: 'A or S source held 180 days', apexPromotionPrSigned: 'Promotion pull request signed',
  };
  const JOURNEY = 12;
  const LINK = raw('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6.5 9.5l3-3M5 7.5 3.6 8.9a2.5 2.5 0 0 0 3.5 3.5L8.5 11M11 8.5l1.4-1.4a2.5 2.5 0 0 0-3.5-3.5L7.5 5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg>');
  const WREATH = raw('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 19c-3-3-4-7-2-11M17 19c3-3 4-7 2-11M6 12c1.5.3 2.6 1.2 3 2.5M18 12c-1.5.3-2.6 1.2-3 2.5M5.5 8.5c1.3 0 2.3.7 2.8 1.8M18.5 8.5c-1.3 0-2.3.7-2.8 1.8" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"></path></svg>');
  const TICKS = raw('<i class="tick t1"></i><i class="tick t2"></i><i class="tick t3"></i><i class="tick t4"></i>');

  function requestedId() {
    if (typeof window.location === 'undefined') return '';
    try { return (new URLSearchParams(window.location.search).get('id') || '').slice(0, 200); } catch (error) { return ''; }
  }

  // ── Data ───────────────────────────────────────────────────────────────
  function load() {
    const requested = requestedId();
    return Promise.all([A.registry(), A.load('leaderboard'), A.load('arborRuntime'), A.load('arborEdges')]).then(function (parts) {
      const reg = parts[0];
      // A link published before a rename names the old id: the dossier is the current record's.
      const id = requested && reg.resolveId ? reg.resolveId(requested) : requested;
      const skill = id ? reg.byId[id] : null;
      const shown = skill && !skill.redacted ? skill : null;
      const base = { id: id, reg: reg, skill: shown, hall: reg.plates, total: reg.counts.named, snapshot: reg.counts.snapshot };
      if (!shown) return base;

      const row = (parts[1].rows || []).filter(function (r) { return r.id === id; })[0];
      const subject = (parts[2].subjects || []).filter(function (s) { return s.id === id && s.applicable; })[0] || null;
      const relations = (parts[3].edges || []).filter(function (edge) {
        const ends = A.edgeEnds(edge);
        return !!ends && (ends.from === id || ends.to === id);
      }).map(function (edge) {
        const other = edge.pair.from.id === id ? edge.pair.to.id : edge.pair.from.id;
        const otherSkill = reg.byId[other];
        const open = !!otherSkill && !otherSkill.redacted;
        const ev = A.edgeEvidence(edge);
        return {
          obs: ev.obs, evidence: ev.label, readHref: open ? ev.href : '',
          from: edge.pair.from.id === id || open ? edge.pair.from.id : 'Classified subject',
          to: edge.pair.to.id === id || open ? edge.pair.to.id : 'Classified subject',
          rel: edge.relation, claim: edge.support || '',
          cond: open ? (edge.conditions || '') : 'Conditions withheld: the other subject is not yet named.',
        };
      });
      const generic = reg.generics[shown.g] || {};
      const siblings = reg.skills.filter(function (s) { return s.g === shown.g && s.id !== id && !s.redacted; })
        .sort(function (a, b) { return (b.lv - a.lv) || ((b.tm || 0) - (a.tm || 0)); });
      const extra = Object.assign(base, {
        breakdown: row ? (row.typeBreakdown || {}) : {},
        subject: subject, relations: relations, generic: generic, siblings: siblings, record: null,
      });
      if (!subject || !subject.contentSha256) return extra;
      // The subject's own runtime record carries the lens states.
      const parts2 = id.split('/');
      return A.load('graph/arbor/runtime/' + parts2[0] + '/' + parts2.slice(1).join('/') + '/' + subject.contentSha256 + '.json')
        .then(function (record) { extra.record = record; return extra; }, function () { return extra; });
    });
  }

  // ── Challenge record ───────────────────────────────────────────────────
  // Availability is reported on its own: an unavailable projection can neither confirm
  // nor deny a challenge, whatever the review records say. Never a standing, and never
  // "contested" unless an admitted, unresolved challenge says so.
  // `join` maps a subject id on a record to the current skill id (renamed ids resolve through
  // the published aliases; a reused id joins nothing). Without it, ids must match exactly.
  function challengeLine(result, id, page, join) {
    const current = typeof join === 'function' ? join : function (subjectId) { return subjectId; };
    const projection = (result && result.projection) || { status: 'unavailable', subjects: [] };
    let subject = null;
    (projection.subjects || []).forEach(function (s) { if (current(s.subjectId) === id) subject = s; });
    const reviewSet = result && result.reviews;
    const reviews = ((reviewSet && reviewSet.reviews) || []).filter(function (r) { return current(r.subjectId) === id; });
    const verified = projection.status === 'verified';
    const parts = [];
    if (verified && subject) {
      const open = subject.challenges.filter(function (c) { return !c.isResolved; }).length;
      const done = subject.challenges.length - open;
      if (open) parts.push(html`<b>Contested</b> by ${open} open admitted challenge${open === 1 ? '' : 's'}${subject.materialOriginContested ? ', including one that contests Origin' : ', Origin not affected'}. Trust Magnitude, stars and rank are unchanged until an approved decision. `);
      if (done) parts.push(html`${done} resolved admitted challenge${done === 1 ? '' : 's'}. `);
    }
    if (verified && !subject) parts.push(html`No public challenge on file. `);
    if (!verified) parts.push(html`The challenge source is unavailable, so admitted challenges for this skill cannot be confirmed or ruled out. `);
    if (reviews.length) parts.push(html`${reviews.length} admission review record${reviews.length === 1 ? '' : 's'} on file (held or rejected at triage), no effect on standing. `);
    else if (reviewSet && reviewSet.loadFailed) parts.push(html`Admission review records could not be loaded. `);
    const link = (verified && subject) || reviews.length
      ? html`<a class="link" href="${page}#subject-${encodeURIComponent(id)}">Open the record</a>`
      : html`<a class="link" href="${page}">All challenges</a>`;
    return html`<b>Challenge record:</b> ${parts}${link}`;
  }

  // ── Index (the built page) ─────────────────────────────────────────────
  function index(state, missing) {
    return html`<div class="wrap">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="${A.href('skills')}">Skills</a><span aria-hidden="true">/</span><span class="crumb-here">Dossiers</span></nav>
      <section class="blk dossier-index">
        <div class="stack gap-3">
          <div class="plate"><span class="pl-mark">Specimen</span><i class="pl-sep"></i><span>Skill dossiers</span><i class="pl-sep"></i><span>${state.total} named skills</span><i class="pl-rule"></i></div>
          <h1 class="h1" id="dossier-title" tabindex="-1">${missing ? 'No public dossier for that skill' : 'Skill dossiers'}</h1>
          <p class="lede">${missing ? 'Either the id is not on the record, or the skill is not yet named: a skill at one star or below has no public dossier.' : 'One dossier per named skill: its Trust Magnitude and the evidence behind it, every event on its timeline, and how Arbor reads it.'} Choose one from the Hall below, or search <a class="link" href="${A.href('skills')}">all ${state.total} named skills</a>.</p>
        </div>
        <div class="rows" role="list">${state.hall.map(function (s) {
          const branch = s.br === 'unique' ? 'unique' : 'suite';
          return html`<a class="idx-row" role="listitem" href="${A.href('dossier', { id: s.id })}">
            <span class="sk-name" data-l="${s.lv}" data-b="${branch}">/${s.slug}</span>
            <span class="handle small">@${s.c}</span>
            <span class="starless small">${s.gName}</span>
            <span class="rk" data-l="${s.lv}" data-b="${branch}">${A.rankName(s.lv, s.br)}</span>
          </a>`;
        })}</div>
      </section>
    </div>`;
  }

  // ── Specimen head ──────────────────────────────────────────────────────
  function specimen(state, arbor) {
    const s = state.skill;
    const entry = state.reg.byId[s.id].entry;
    const branch = s.br === 'unique' ? 'unique' : 'suite';
    const command = 'gaia skills install ' + s.id;
    const github = entry.links && entry.links.github ? String(entry.links.github) : '';
    const events = (entry.timeline || []).length;
    const pinned = !!state.subject;
    const vitrine = arbor
      ? html`<div class="vitrine arbor enter" aria-hidden="true">${TICKS}
          <svg viewBox="0 0 120 120"><path d="M60 112V8M60 80L30 50V30M60 58l24-24h14M60 96l20-20v-12" fill="none" stroke="var(--prism-blue)" stroke-width="1.6"></path><circle cx="98" cy="34" r="5" fill="var(--ink)"></circle><circle cx="98" cy="34" r="11" fill="none" stroke="var(--prism-violet)" stroke-width="1"></circle><rect x="27" y="27" width="6" height="6" fill="none" stroke="var(--ink-3)"></rect><rect x="77" y="61" width="6" height="6" fill="none" stroke="var(--ink-3)"></rect></svg>
        </div>`
      : html`<div class="vitrine enter">${TICKS}<img src="${A.medallion(s.lv, s.br)}" alt="${A.rankWord(s.lv, s.br)} rank medallion" width="240" height="240"></div>`;
    return html`<section class="spec" aria-label="Specimen">
      ${vitrine}
      <div class="stack gap-3 enter enter-1">
        <div class="plate"><span class="pl-mark">${arbor ? 'Subject' : 'Specimen'}</span><i class="pl-sep"></i><span>${s.id}</span><i class="pl-sep"></i><span>${arbor ? (pinned ? 'behavioral identity pinned' : 'not pinned') : events + ' timeline events'}</span><i class="pl-rule"></i></div>
        <h1 class="spec-name" id="dossier-title" tabindex="-1" data-l="${arbor ? 0 : s.lv}" data-b="${branch}">${arbor ? s.id : '/' + s.slug}</h1>
        <p class="lede spec-title">${s.title}</p>
        <div class="who-row">
          <span class="dav"><img class="ph" src="${A.avatar(s.c, 104)}" alt="@${s.c} on GitHub" width="52" height="52" decoding="async">${!arbor && s.o ? html`<img class="wr" src="${A.wreath()}" alt="" decoding="async">` : ''}</span>
          <span class="stack"><a class="handle" href="${A.href('profile', { handle: s.c })}">@${s.c}</a><span class="fine">Contributor</span></span>
          ${!arbor && s.o ? html`<span class="wreath">${WREATH}Origin of ${s.gName}</span>` : ''}
          ${arbor ? '' : html`<span class="rk" data-l="${s.lv}" data-b="${branch}">${A.rankName(s.lv, s.br)}</span>`}
        </div>
        <p class="body">${s.description}</p>
        <div class="row gap-2 wrapx">
          ${entry.installable === false
            ? html`<span class="unknown">No public install path on record</span>`
            : html`<button class="btn btn-solid" type="button" data-act="copyInstall">${state.copied ? 'Copied: ' + command : 'Copy install command'}</button>`}
          <button class="btn btn-ghost" type="button" data-act="swapLens">${arbor ? 'See its standing in Yggdrasil' : 'See its behavior in Arbor'}</button>
          ${arbor ? '' : html`<button class="btn btn-quiet share-quiet plaque__share-btn" type="button" data-skill-id="${s.id}">${LINK}Share plaque</button>`}
        </div>
        ${/^https:\/\//.test(github) ? html`<a class="hud src-link" href="${github}" rel="noopener">${github.replace(/^https?:\/\//, '')}</a>` : ''}
      </div>
    </section>`;
  }

  // ── Yggdrasil body ─────────────────────────────────────────────────────
  function standing(state) {
    const s = state.skill;
    const entry = state.reg.byId[s.id].entry;
    const grade = s.gr || '-';
    const ceiling = CEILING[grade] || 1;
    const breakdown = Object.keys(state.breakdown).filter(function (k) { return state.breakdown[k] > 0; }).sort(function (a, b) { return state.breakdown[b] - state.breakdown[a]; });
    const most = Math.max.apply(null, [1].concat(breakdown.map(function (k) { return state.breakdown[k]; })));
    // One renderer names where an evidence row came from, on every surface (evidence-provenance.js).
    const P = window.GaiaEvidenceProvenance;
    const evidence = P.markDuplicates(entry.evidence || []);
    const timeline = (entry.timeline || []).slice().reverse();
    const shownEvents = state.allEvents ? timeline : timeline.slice(0, JOURNEY);
    const prereqs = (state.generic.prerequisites || []).map(function (id) { return (state.reg.generics[id] || {}).name || id; });
    const gate = entry.apexGateStatus || {};
    const apex = Object.keys(APEX).filter(function (k) { return gate[k] === true || gate[k] === false; });
    const branchLabel = s.lv >= 4 ? (s.br === 'unique' ? '◉ Unique' : '◆ Suite') : 'Shared ladder (below 4★)';

    return html`<div class="body-grid">
      <div>
        <section class="blk" aria-labelledby="assay-h">
          <div class="blk-head"><h2 class="h2" id="assay-h">Trust assay</h2><span class="hud">ledger ${A.fmtDate(state.snapshot)}</span></div>
          <div class="assay-grid">
            <div class="stack gap-2">
              <div class="meter assay-meter" role="img" aria-label="Trust Magnitude ${s.tm != null ? s.tm.toFixed(2) : 'not computed'} on a scale of 0 to 500"><i style="width: ${A.meterPct(s.tm)}%"></i>${GRADE_FLOOR.map(function (f) { return html`<b style="left: ${A.meterPct(f[1])}%"></b>`; })}</div>
              <div class="row hud assay-scale"><span>0</span>${GRADE_FLOOR.map(function (f) { return html`<span>${f[0]} ${f[1]}</span>`; })}<span>500</span></div>
            </div>
            <div class="stack assay-read"><span class="tm-big">${s.tm != null ? s.tm.toFixed(2) : 'n/a'}</span><span class="metal" data-g="${grade}">${grade === '-' ? 'Ungraded' : 'Grade ' + grade}</span></div>
          </div>
          <p class="small">${grade === '-' ? 'Ungraded evidence' : 'Grade ' + grade} allows up to ${ceiling}★. ${s.lv > ceiling ? 'Its stored rank is shown at the ceiling.' : 'Its rank of ' + s.lv + '★ sits within that ceiling.'}</p>
          ${breakdown.length ? html`<div class="breakdown" aria-label="Trust Magnitude by evidence type">${breakdown.map(function (k) {
            return html`<div class="bd-row"><span class="evt" data-t="${k}">${k}</span><span class="bd-bar"><i style="width: ${(state.breakdown[k] / most * 100).toFixed(0)}%"></i></span><span class="num small bd-n">${state.breakdown[k].toFixed(1)}</span></div>`;
          })}</div>` : ''}
          <div class="row gap-2 challenge-line">
            <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3H19L21 5V19L19 21H5L3 19V5Z" fill="none" stroke="var(--ink-3)" stroke-width="1.3"></path></svg>
            <span class="small" role="status">${state.challenge ? challengeLine(state.challenge, s.id, A.href('challenges'), state.reg.reviewSubject) : html`<b>Challenge record:</b> loading. <a class="link" href="${A.href('challenges')}">All challenges</a>`}</span>
          </div>
        </section>

        <section class="blk" aria-labelledby="ev-h">
          <div class="blk-head"><h2 class="h2" id="ev-h">Evidence</h2><span class="hud">${evidence.length} ${evidence.length === 1 ? 'row' : 'rows'}</span></div>
          ${evidence.length ? html`<div role="list">${evidence.map(function (e) {
            const g = GRADE_NAME[e.grade] ? e.grade : '-';
            const d = P.describe(e);
            return html`<div class="ev-row" role="listitem">
              <span class="metal ev-metal" data-g="${g}">${GRADE_NAME[g]}</span>
              <span class="stack gap-1"><span class="evt" data-t="${d.type}">${d.typeLabel}</span><span class="fine">${A.raw(P.renderDate(e))}</span></span>
              <span class="stack gap-1 c3">${A.raw(P.renderSource(e))}<span class="fine ev-facts">${A.raw(P.renderEvaluator(e))}${A.raw(P.renderDuplicate(e))}${e.notes ? html`<span>${e.notes}</span>` : ''}</span></span>
              <span class="c4">${d.href ? html`<a class="link ev-open" href="${d.href}" rel="noopener noreferrer">Inspect</a>` : ''}</span>
            </div>`;
          })}</div>` : html`<p class="small">No evidence rows are on record for this skill.</p>`}
          <a class="link" href="${A.href('evidence')}">Open the Evidence Library</a>
        </section>

        <section class="blk" aria-labelledby="tl-h">
          <div class="blk-head"><h2 class="h2" id="tl-h">The journey</h2><span class="hud">${timeline.length} events${timeline.length > shownEvents.length ? ' · last ' + shownEvents.length + ' shown' : ''}</span></div>
          <p class="small">Every rank change is on the record, demotions included.</p>
          <ol class="tl">${shownEvents.map(function (t) {
            const action = String(t.action || '');
            return html`<li data-k="${RANK_ACTIONS[action] ? 'rank' : 'ev'}"><span class="row gap-2"><span class="hud">${A.fmtDate(t.timestamp)}</span><span class="small tl-label">${ACTIONS[action] || action.replace(/_/g, ' ')}</span></span><span class="fine tl-details">${t.details || ''}</span></li>`;
          })}</ol>
          ${timeline.length > JOURNEY ? html`<div><button class="btn btn-ghost" type="button" data-act="toggleEvents">${state.allEvents ? 'Show the last ' + JOURNEY : 'Show all ' + timeline.length + ' events'}</button></div>` : ''}
        </section>
      </div>

      <aside class="side" aria-label="Classification">
        <div class="mini">${treeBar(state)}<div class="scene" data-scene data-keep style="height: 300px"><canvas tabindex="0" role="img" aria-label="Where this capability sits in the tree."></canvas><div class="scene-tip" hidden></div></div></div>
        <div class="side-card">
          <h2 class="h4">Classification</h2>
          <dl class="dl">
            <dt>Capability</dt><dd><span class="starless">${s.gName}</span></dd>
            <dt>Type</dt><dd>${state.generic.type === 'fusion' ? '◇ Fusion' : '○ Basic'}</dd>
            <dt>Branch</dt><dd>${branchLabel}</dd>
            <dt>Builds on</dt><dd>${prereqs.length ? prereqs.join(', ') : 'No prerequisites (a root capability)'}</dd>
          </dl>
          <p class="fine">${state.generic.summary || ''}</p>
        </div>
        ${s.lv >= 5 && apex.length ? html`<div class="side-card">
          <div class="row apex-head"><h2 class="h4">Apex gate</h2><span class="hud">${apex.filter(function (k) { return gate[k]; }).length} of ${apex.length} met</span></div>
          <div>${apex.map(function (k) { return html`<div class="pred"><span>${APEX[k]}</span><b class="${gate[k] ? 'ok' : 'no'}">${gate[k] ? 'met' : 'not met'}</b></div>`; })}</div>
          <p class="fine">Apex needs every predicate at once.</p>
        </div>` : ''}
        ${state.siblings.length ? html`<div class="side-card">
          <h2 class="h4">Other implementations</h2>
          <div class="stack gap-1">${state.siblings.slice(0, 12).map(function (x) { return html`<a class="hud sib" href="${A.href('dossier', { id: x.id })}">${x.id}</a>`; })}</div>
        </div>` : ''}
      </aside>
    </div>`;
  }

  // The tree panel has two views: near, on this skill and what it links to, and far, the whole tree.
  function treeBar(state) {
    const near = state.treeView !== 'far';
    return html`<div class="mini-bar"><span class="hud">Tree</span><div class="seg" role="group" aria-label="Tree view"><button type="button" aria-pressed="${near}" data-act="treeView" data-view="near">This skill</button><button type="button" aria-pressed="${!near}" data-act="treeView" data-view="far">Whole tree</button></div></div>`;
  }

  // ── Arbor body ─────────────────────────────────────────────────────────
  function lensState(lens) {
    return lens && lens.status === 'present';
  }

  function behavior(state) {
    const s = state.skill;
    const subject = state.subject;
    const record = state.record || {};
    const lenses = record.lenses || {};
    const applicability = record.applicability || {};
    const instruction = applicability.instruction || {};
    const claims = lensState(lenses.claims) ? ((lenses.claims.profile || {}).claims || []).length : 0;
    const relations = state.relations;
    const observed = relations.filter(function (r) { return r.obs > 0; }).length;
    const row = function (name, present, word, note) {
      return html`<div><span>${name}</span><span class="state ${present ? 'present' : ''}">${word}</span><span class="${note.mono ? 'hud lens-mono' : 'fine'}">${note.text}</span></div>`;
    };
    return html`<div class="body-grid">
      <div>
        <section class="blk" aria-labelledby="lens-h">
          <div class="blk-head"><h2 class="h2" id="lens-h">Runtime lenses</h2><span class="hud">${record.schema || 'gaia.arbor-runtime'}</span></div>
          <div class="lens-tbl">
            ${row('Behavioral identity', true, 'pinned', { mono: true, text: (applicability.canonical || 'pinned') + ' · ' + String(subject.behavioralSha256 || '').slice(0, 16) + '…' })}
            ${row('Instruction baseline', !!instruction.status, String(instruction.status || 'unknown').replace(/-/g, ' '), { text: instruction.status ? 'The instructions have a recorded baseline.' : 'No baseline is recorded.' })}
            ${row('Claims', claims > 0, claims > 0 ? 'present' : 'absent', { text: claims > 0 ? claims + (claims === 1 ? ' source-declared claim, unmeasured.' : ' source-declared claims, unmeasured.') : 'No accepted claims record.' })}
            ${row('Hell-Heaven', lensState(lenses.hellHeaven), lensState(lenses.hellHeaven) ? 'present' : 'absent', { text: lensState(lenses.hellHeaven) ? 'An accepted record exists.' : 'No accepted record. Not measured, which is not the same as safe.' })}
            ${row('Interactions', relations.length > 0, relations.length ? 'present' : 'none', { text: relations.length ? relations.length + (relations.length === 1 ? ' declared relation, ' : ' declared relations, ') + (observed ? observed + ' observed' : 'unmeasured') : 'No relation declared.' })}
          </div>
        </section>

        <section class="blk" aria-labelledby="rel-h">
          <div class="blk-head"><h2 class="h2" id="rel-h">Declared relations</h2><span class="hud">${observed ? observed + ' of ' + relations.length + ' observed' + (observed < relations.length ? ' · rest unmeasured' : '') : 'expert-declared · unmeasured'}</span></div>
          ${relations.length ? html`<div class="stack gap-2">${relations.map(function (r) {
            return html`<div class="rel-card">
              <div class="row gap-2 wrapx"><span class="slug">${r.from}</span><span class="state">${r.rel}</span><span class="slug">${r.to}</span></div>
              <p class="small">${r.cond}</p>
              <span class="hud">claim · ${r.claim} · ${r.evidence} · never grants a stamp</span>
              ${r.readHref ? html`<a class="fine" href="${r.readHref}" rel="noopener">Read the governed interpretation record</a>` : ''}
            </div>`;
          })}</div>` : html`<p class="small">No relation is declared for this skill. Absence means not evaluated.</p>`}
        </section>

        <section class="blk" aria-labelledby="stamp-h">
          <div class="blk-head"><h2 class="h2" id="stamp-h">Hell-Heaven stamp</h2></div>
          <div class="slot">
            <svg width="64" height="64" viewBox="0 0 46 46" aria-hidden="true"><rect x="3" y="3" width="40" height="40" rx="3" fill="none" stroke="var(--ink-3)" stroke-dasharray="2 3"></rect></svg>
            <div class="stack gap-1"><span class="h4">Not measured</span><p class="small">A stamp appears here only after a benchmark receipt is observed and a governed interpretation is accepted. Nothing is inferred from Yggdrasil standing.</p></div>
          </div>
        </section>
      </div>
      <aside class="side" aria-label="Position in Arbor">
        <div class="mini">${treeBar(state)}<div class="scene" data-scene data-keep style="height: 320px"><canvas tabindex="0" role="img" aria-label="Where this subject sits in the Arbor presentation layout."></canvas><div class="scene-tip" hidden></div></div></div>
        <div class="side-card">
          <h2 class="h4">Identity, shared across Trees</h2>
          <dl class="dl">
            <dt>Skill ID</dt><dd class="hud id-value">${s.id}</dd>
            <dt>Contributor</dt><dd><a class="handle" href="${A.href('profile', { handle: s.c })}">@${s.c}</a></dd>
            <dt>Capability</dt><dd><span class="starless">${s.gName}</span></dd>
          </dl>
          <p class="fine">Standing, evidence grades and Origin live in the Yggdrasil lens. Arbor neither reads nor changes them.</p>
        </div>
        ${A.heaven(s, { tight: true })}
      </aside>
    </div>`;
  }

  function render(state, api) {
    if (!state.skill) return index(state, !!state.id);
    const arbor = api.world === 'arbor';
    const s = state.skill;
    let body;
    if (!arbor) body = standing(state);
    else if (state.subject) body = behavior(state);
    else {
      body = html`<div class="missing not-pinned">
        <h2 class="h3">Not pinned in Arbor yet</h2>
        <p class="small">This skill has no behavioral identity record, so Arbor shows no position, relations or stamps for it. That is an absence of evaluation, not a finding.</p>
        <div class="row gap-2"><button class="btn btn-ghost" type="button" data-act="swapLens">See its standing in Yggdrasil</button></div>
      </div>
      ${A.heaven(s)}`;
    }
    return html`<div class="wrap">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="${A.href('skills')}">Skills</a><span aria-hidden="true">/</span><span class="starless">${s.gName}</span><span aria-hidden="true">/</span><span class="crumb-here">${arbor ? s.id : '/' + s.slug}</span></nav>
      ${specimen(state, arbor)}
      ${body}
    </div>`;
  }

  // ── Browser ────────────────────────────────────────────────────────────
  let scene = null;
  let sceneHost = null;
  let scenePending = null;   // the host a mount is under way for
  let sceneProps = null;     // the newest props, applied when that mount resolves


  function syncScene(api) {
    const host = api.el.querySelector('[data-scene]');
    if (!host || !window.GaiaAtlasScene) return;
    const s = api.state.skill;
    const props = { world: api.world, weather: api.world === 'arbor' ? 'heaven' : 'none', mode: 'mini', density: 'far', still: true, focus: s.g, subject: s.id, view: api.state.treeView === 'far' ? 'far' : 'near' };
    sceneProps = props;
    if (host === sceneHost && scene) { scene.update(props); return; }
    // A mount for this host is already under way: it takes the newest props when it resolves.
    if (host === scenePending) return;
    // The two lenses draw their scene in different places, so a lens change mounts it afresh.
    if (scene) scene.destroy();
    scene = null;
    sceneHost = host;
    scenePending = host;
    window.GaiaAtlasScene.mount(host, props).then(function (made) {
      if (scenePending === host) scenePending = null;
      // Superseded while it mounted (the lens changed): this scene is not the page's.
      if (sceneHost !== host) { made.destroy(); return; }
      scene = made;
      if (sceneProps !== props) made.update(sceneProps);
    }).catch(function () { if (scenePending === host) scenePending = null; });
  }

  A.define('dossier', {
    load: load,
    state: function (data) { return Object.assign({ copied: false, allEvents: false, challenge: null, treeView: 'near' }, data); },
    render: render,
    mounted: function (api) {
      const s = api.state.skill;
      if (!s) return;
      document.title = '/' + s.slug + ' by @' + s.c + ' | Gaia Skill Tree';
      syncScene(api);
      const unavailable = { projection: { status: 'unavailable', subjects: [] }, reviews: { reviews: [], loadFailed: true } };
      if (window.GaiaChallenges && typeof window.GaiaChallenges.load === 'function') {
        window.GaiaChallenges.load(A.url('api/v1/'), window.GAIA_VERSION).then(function (result) { api.set({ challenge: result }); }, function () { api.set({ challenge: unavailable }); });
      } else {
        api.set({ challenge: unavailable });
      }
      A.onWorld(function (detail) {
        if (!detail || detail.source !== 'user') return;
        setTimeout(function () { const h = document.getElementById('dossier-title'); if (h) h.focus({ preventScroll: true }); }, 0);
      });
    },
    updated: function (api) { if (api.state.skill) syncScene(api); },
    actions: {
      copyInstall: function (api) {
        try { navigator.clipboard.writeText('gaia skills install ' + api.state.skill.id); } catch (error) { /* clipboard unavailable */ }
        api.set({ copied: true });
      },
      swapLens: function (api) { A.setWorld(api.world === 'arbor' ? 'yggdrasil' : 'arbor'); },
      treeView: function (api, node) { api.set({ treeView: node.dataset.view === 'far' ? 'far' : 'near' }); },
      toggleEvents: function (api) { api.set({ allEvents: !api.state.allEvents }); },
    },
  });

  window.GaiaAtlasDossier = { challengeLine: challengeLine };
}());
