/**
 * atlas-benchmarks.js — Benchmarks and Hell-Heaven stamps.
 * Ported from the prototype board Benchmarks.dc.html.
 *
 * Data: docs/api/v1/benchmarks/index.json (the registered sources), the named index
 * (benchmark-result evidence rows) and docs/graph/arbor/edges.json (pairs evaluated).
 * No stamp projection exists yet, so the six stamps are shown as specimens, not issued.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;
  const raw = A.raw;

  const PILLARS = [['0.40', 'performance'], ['0.30', 'reliability'], ['0.20', 'triggering'], ['0.10', 'efficiency']];
  const FIELDS = [['subject', '[skill id] @ [content sha256]'], ['harness', '[harness] [pinned version]'], ['model', '[model id, as served]'], ['containerSha', 'sha256:[64 hex]'], ['suite', '[registered benchmark source id]'], ['observed', '[UTC date] · [observer]']];
  const LADDER = [
    ['1 · today, almost everywhere', 'Not measured', 'Shown as unknown. Never zero, never safe.', true],
    ['2', 'Declared', 'A sourced hypothesis with conditions. Never a stamp.', false],
    ['3', 'Observed', 'A receipt exists for the subject and pair.', false],
    ['4', 'Interpreted', 'A governed reading of the receipt is accepted.', false],
    ['5', 'Stamp issued', 'The derived label appears on the Arbor dossier.', false],
  ];
  // Specimen marks. Heaven is split light on charcoal, Hell is ink on paper, Ultra is a gold trace.
  const BONE = 'var(--heaven-bone)';
  const INK = 'var(--hell-ink)';
  const FRAME = function (colour, dashed) {
    return '<rect x="4" y="4" width="72" height="72" rx="3" fill="none" stroke="' + colour + '" stroke-width="1.5"></rect><rect x="9" y="9" width="62" height="62" rx="2" fill="none" stroke="' + colour + '" stroke-width=".8"' + (dashed ? ' stroke-dasharray="3 3"' : '') + '></rect>';
  };
  const STAMPS = [
    ['Heaven-native', 'Converging is what the skill does best: many routes into one.', 'dark', FRAME(BONE, false) + '<path d="M18 26L40 50M62 26L40 50M40 22V50" fill="none" stroke="var(--prism-violet)" stroke-width="1.2"></path><path d="M19 25L41 49M63 25L41 49M41 21V49" fill="none" stroke="var(--prism-cyan)" stroke-width="1.2"></path><path d="M40 50V62" stroke="' + BONE + '" stroke-width="2"></path><circle cx="40" cy="50" r="2.5" fill="' + BONE + '"></circle>'],
    ['Heaven-safe', 'Holds up when the search is narrowed. Dashed inner frame marks safe, not native.', 'dark', FRAME(BONE, true) + '<path d="M24 30L40 46M56 30L40 46" fill="none" stroke="var(--prism-blue)" stroke-width="1.2"></path><path d="M25 29L41 45M57 29L41 45" fill="none" stroke="var(--prism-mint)" stroke-width="1.2"></path><path d="M40 46V58" stroke="' + BONE + '" stroke-width="2"></path>'],
    ['Hell-native', 'Exploring is what the skill does best: one route into many.', 'paper', FRAME(INK, false) + '<path d="M40 62V36M40 36L22 22M40 36L58 22M40 44L28 36M40 44L54 38" fill="none" stroke="' + INK + '" stroke-width="1.6"></path><rect x="37" y="33" width="6" height="6" fill="var(--hell-amber)"></rect>'],
    ['Hell-safe', 'Survives widened search without breaking.', 'paper', FRAME(INK, true) + '<path d="M40 58V40M40 40L28 30M40 40L52 30" fill="none" stroke="' + INK + '" stroke-width="1.6"></path>'],
    ['Dual-safe', 'Safe in both directions. The stamp is split at the horizon.', 'dual', '<rect x="4" y="4" width="72" height="72" rx="3" fill="none" stroke="var(--heaven-dim)" stroke-width="1.5"></rect><path d="M24 14L40 32M56 14L40 32" fill="none" stroke="var(--prism-cyan)" stroke-width="1.3"></path><path d="M40 48L24 66M40 48L56 66" fill="none" stroke="' + INK + '" stroke-width="1.5"></path><path d="M10 40H70" stroke="var(--heaven-dim)" stroke-width="1"></path>'],
    ['Ultra-ready', 'Governs the swing between the two. Gold here is a trace of movement, not a metal.', 'dark', '<rect x="4" y="4" width="72" height="72" rx="3" fill="none" stroke="var(--prism-blue)" stroke-width="1.5"></rect><path d="M16 50C24 30 32 30 40 40S56 50 64 30" fill="none" stroke="var(--ultra-gold)" stroke-width="6" opacity=".18"></path><path d="M16 50C24 30 32 30 40 40S56 50 64 30" fill="none" stroke="var(--ultra-gold)" stroke-width="1.6"></path><path d="M16 53C24 33 32 33 40 43S56 53 64 33" fill="none" stroke="var(--ultra-edge)" stroke-width=".7" opacity=".8"></path><circle cx="64" cy="30" r="3" fill="var(--ultra-gold)"></circle>'],
  ];

  function load() {
    return Promise.all([A.registry(), A.load('api/v1/benchmarks/index.json'), A.load('arborEdges')]).then(function (parts) {
      let rows = 0;
      parts[0].skills.forEach(function (s) {
        ((s.entry && s.entry.evidence) || []).forEach(function (e) { if (e.type === 'benchmark-result') rows += 1; });
      });
      const sources = (parts[1].benchmarks || []).map(function (b) {
        const slug = String(b.id || '').split('@')[0];
        return { id: b.id, name: b.name || b.id, status: b.status || b.provenance || 'registered', slug: /^[a-z0-9-]+$/.test(slug) ? slug : '' };
      });
      return { rows: rows, sources: sources, pairs: (parts[2].coverage || {}).pairsEvaluated || 0 };
    });
  }

  function render(state) {
    return html`<div class="wrap bh">
        <div class="stack gap-3">
          <div class="plate"><span class="pl-mark">Signals</span><i class="pl-sep"></i><span>Benchmarks and stamps</span><i class="pl-sep"></i><span>${state.sources.length} registered sources</span><i class="pl-rule"></i></div>
          <h1 class="h1" id="bench-title" tabindex="-1">How do we know a skill works?</h1>
          <p class="lede">A benchmark receipt is an observation. Yggdrasil reads it as credibility; Arbor reads it as behavior. The two readings never merge into one score.</p>
        </div>
        <div class="stack gap-1">
          <span class="hud">On the record</span>
          <p class="small"><span class="num bh-n">${state.rows}</span> benchmark-result rows across named skills · <span class="num bh-n">0</span> Hell-Heaven stamps issued · <span class="num bh-n">${state.pairs}</span> ${state.pairs === 1 ? 'Arbor pair evaluated' : 'Arbor pairs evaluated'}</p>
        </div>
      </div>

      <section class="section rc" aria-labelledby="rc-h">
        <div class="wrap split rc-split">
          <div class="stack gap-3">
            <h2 class="h2" id="rc-h">Anatomy of a receipt</h2>
            <p class="body">A receipt pins exactly what ran: the skill's content hash, the harness and its version, the model, and a container digest. Its score is a weighted sum of four pillars. Change any input and it is a different receipt.</p>
            <span class="proto-tag rc-tag">Specimen layout · field names only, no published values</span>
          </div>
          <div class="receipt" role="group" aria-label="Benchmark receipt specimen">
            <div class="receipt-h"><span class="receipt-t">Benchmark receipt</span><span>gsb-submission · v1</span></div>
            <div class="receipt-b">
              ${FIELDS.map(function (f) { return html`<div class="rf"><span>${f[0]}</span><span>${f[1]}</span></div>`; })}
              <div class="pillars" aria-label="Pillar weights">${PILLARS.map(function (p) { return html`<div><b>${p[0]}</b><span>${p[1]}</span></div>`; })}</div>
            </div>
          </div>
        </div>
      </section>

      <section class="section section-flush" aria-labelledby="two-h">
        <div class="wrap stack gap-4">
          <div><h2 class="h2" id="two-h">One receipt, two readings</h2></div>
          <div class="split2">
            <div class="reading ygg"><span class="hud reading-k">Yggdrasil · Trust Magnitude</span><h3 class="h3">How strongly should Gaia believe the claim?</h3><p class="small">A benchmark-result row scores into Trust Magnitude, counts as an independent witness for the S gate, and can move a grade ceiling.</p></div>
            <div class="arrow" aria-hidden="true"><svg width="40" height="40" viewBox="0 0 40 40"><path d="M6 20h28M26 12l8 8-8 8" fill="none" stroke="currentColor" stroke-width="1.4"></path></svg></div>
            <div class="reading arb"><span class="hud reading-k">Arbor · Hell-Heaven Index</span><h3 class="h3">What behavioral effect was demonstrated?</h3><p class="small">The same receipt, interpreted under governance, can derive a Hell-Heaven stamp. It never changes Trust Magnitude, and Trust never grants a stamp.</p></div>
          </div>
        </div>
      </section>

      <section class="section section-flush" aria-labelledby="cat-h">
        <div class="wrap">
          <div class="section-head"><div><h2 class="h2" id="cat-h">Registered sources</h2><p class="body">Benchmark results score only against a registered source. Vendor claims stay out until a source is registered and verified.</p></div><a class="link" href="${A.url('benchmarks/methodology/')}">Benchmark methodology</a></div>
          <div class="catalog">${state.sources.map(function (s) {
            return html`<div>${s.slug ? html`<a class="h4 cat-name" href="${A.url('benchmarks/' + s.slug + '/')}">${s.name}</a>` : html`<span class="h4">${s.name}</span>`}<span><span class="state cat-state ${s.status === 'verified' ? 'is-verified' : ''}">${s.status}</span></span><span class="hud">${s.id}</span></div>`;
          })}</div>
        </div>
      </section>

      <section class="section section-flush" aria-labelledby="lad-h">
        <div class="wrap stack gap-4">
          <div class="section-head lad-head"><div><h2 class="h2" id="lad-h">From nothing to a stamp</h2><p class="body">Five states, in order. Most of Arbor sits in the first; a declared relation is the second; no skill has reached the last.</p></div></div>
          <div class="ladder">${LADDER.map(function (l) {
            return html`<div class="${l[3] ? 'now' : ''}"><span class="k">${l[0]}</span><h3 class="h4">${l[1]}</h3>${l[3] ? html`<span class="unknown">no record</span>` : ''}<p class="fine">${l[2]}</p></div>`;
          })}</div>
        </div>
      </section>

      <section class="section section-flush" aria-labelledby="st-h">
        <div class="wrap">
          <div class="section-head"><div><h2 class="h2" id="st-h">The six stamps</h2><p class="body">Stamps are impressions, not medallions: square, struck, and specific to the weather they describe. Heaven is split light, Hell is ink on paper, Ultra is a gold trace. None has been issued.</p><span class="proto-tag st-tag">Placeholder marks · the stamp artwork is not ratified; only the placement is</span></div></div>
          <div class="stampsheet">${STAMPS.map(function (s) {
            return html`<div class="st-card"><div class="st-art ${s[2]}"><span class="spec">Specimen</span><svg viewBox="0 0 80 80" role="img" aria-label="${s[0]} stamp specimen">${raw(s[3])}</svg></div><div class="st-txt"><h3 class="h4">${s[0]}</h3><p class="small">${s[1]}</p></div></div>`;
          })}</div>
        </div>
      </section>`;
  }

  A.define('benchmarks', {
    load: load,
    render: render,
    mounted: function () {
      A.onWorld(function (detail) {
        if (!detail || detail.source !== 'user') return;
        setTimeout(function () { const h = document.getElementById('bench-title'); if (h) h.focus({ preventScroll: true }); }, 0);
      });
    },
  });
}());
