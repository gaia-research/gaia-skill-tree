/**
 * atlas-home.js — Home: the Yggdrasil and Arbor compositions.
 * Ported from the prototype board Home.dc.html.
 *
 * The page has two slots. `top` runs from the hero to the review line; `bottom`
 * from the evidence metals to the Observatory threshold. The locked Ascension
 * Overdrive section sits between them in the page's own HTML, unchanged.
 *
 * Data: the registry (docs/graph), the Arbor runtime files (docs/graph/arbor) and
 * the meta posts (docs/meta/posts.json). Every count on the page is computed here.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;
  const raw = A.raw;

  const ARROW = raw('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.5"></path></svg>');
  const LENS = raw('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.6"></circle><path d="M16 16l4.5 4.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"></path></svg>');
  const LINK = raw('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6.5 9.5l3-3M5 7.5 3.6 8.9a2.5 2.5 0 0 0 3.5 3.5L8.5 11M11 8.5l1.4-1.4a2.5 2.5 0 0 0-3.5-3.5L7.5 5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg>');
  const GLOBE = raw('<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.2"></circle><ellipse cx="8" cy="8" rx="2.6" ry="6" fill="none" stroke="currentColor" stroke-width="1.2"></ellipse></svg>');

  const INSTALL = {
    unix: 'curl -fsSL https://gaiaskilltree.com/install.sh | sh',
    win: 'iex (irm https://gaiaskilltree.com/install.ps1)',
  };

  // Specimen marks for the six Hell-Heaven stamps. They are placements, not issued stamps.
  const STAMPS = [
    { label: 'Heaven-native', mark: 'M12 30h22M14 24l9-9 9 9M23 15v15' },
    { label: 'Heaven-safe', mark: 'M12 26h22M15 20l8-6 8 6M18 32h10' },
    { label: 'Hell-native', mark: 'M12 16h22M14 22l9 9 9-9M23 31V16' },
    { label: 'Hell-safe', mark: 'M12 20h22M15 26l8 6 8-6M18 14h10' },
    { label: 'Dual-safe', mark: 'M12 16h22M12 30h22M23 12v22' },
    { label: 'Ultra-ready', mark: 'M12 32l11-18 11 18M17 24h12' },
  ];
  const WEATHERS = [['heaven', 'Heaven'], ['hell', 'Hell'], ['ultra', 'Ultra']];
  const WEATHER_NAME = { heaven: 'Heaven', hell: 'Hell', ultra: 'Ultra' };
  const REL_PATH = { duplicates: 'M2 6H138M2 12H138', unlocks: 'M2 9H138M64 4l6 5-6 5M100 4l6 5-6 5', recovers: 'M2 9H138' };
  const METALS = [['S', 'Platinum'], ['A', 'Gold'], ['B', 'Silver'], ['C', 'Bronze'], ['-', 'Ungraded']];

  function plural(n, one, many) { return n + ' ' + (n === 1 ? one : many); }

  // ── Data ───────────────────────────────────────────────────────────────
  function load() {
    return Promise.all([A.registry(), A.load('arborRuntime'), A.load('arborIndex'), A.load('arborEdges'), A.load('posts')]).then(function (parts) {
      const reg = parts[0];
      const docs = {};
      (parts[2].docs || []).forEach(function (doc) { docs[doc.id] = doc; });
      // A subject whose skill is not yet named keeps its place but not its name or pin.
      function open(id) {
        const doc = docs[id];
        return !!doc && A.levelNum(doc.level) >= 2;
      }
      const subjects = (parts[1].subjects || []).filter(function (s) { return s.applicable && typeof s.id === 'string'; }).map(function (s) {
        return { id: s.id, open: open(s.id), sha: String(s.behavioralSha256 || '').slice(0, 12) };
      }).sort(function (a, b) { return (a.open === b.open ? 0 : a.open ? -1 : 1) || a.id.localeCompare(b.id); });
      const pinned = {};
      subjects.forEach(function (s) { pinned[s.id] = true; });
      const relations = (parts[3].edges || []).filter(function (edge) {
        return edge.pairApplicable && edge.pair && pinned[edge.pair.from.id] && pinned[edge.pair.to.id];
      }).map(function (edge) {
        const from = edge.pair.from.id;
        const to = edge.pair.to.id;
        const safe = open(from) && open(to);
        return { from: from, to: to, fromOpen: open(from), toOpen: open(to), rel: edge.relation, claim: edge.support || '', cond: safe ? (edge.conditions || '') : 'Conditions withheld: one of these subjects is not yet named.' };
      });
      const coverage = parts[3].coverage || {};
      // The skill both lenses are shown reading: the first named subject of a declared relation.
      const exampleId = (relations.filter(function (r) { return r.fromOpen; })[0] || {}).from || (subjects.filter(function (s) { return s.open; })[0] || {}).id || '';
      return {
        reg: reg,
        subjects: subjects,
        relations: relations,
        pairsEvaluated: coverage.pairsEvaluated || 0,
        example: exampleId ? reg.byId[exampleId] || null : null,
        exampleRelations: relations.filter(function (r) { return r.from === exampleId || r.to === exampleId; }).length,
        posts: ((parts[4] && parts[4].posts) || []).filter(function (post) { return post.type === 'report' && post.url; }),
      };
    });
  }

  // ── Hero ───────────────────────────────────────────────────────────────
  function weatherControl(state) {
    return html`<div class="wx" data-wx="${state.weather}" role="group" aria-label="Runtime weather on the Arbor instrument">
      ${WEATHERS.map(function (w) { return html`<button type="button" data-act="weather" data-weather="${w[0]}" aria-pressed="${state.weather === w[0]}">${w[1]}</button>`; })}
    </div>`;
  }

  function hero(state, world, live) {
    const c = state.reg.counts;
    const arbor = world === 'arbor';
    const focus = state.example;
    const copy = arbor
      ? html`<div class="hero-col" style="max-width: 500px">
          <div class="plate enter"><span class="pl-mark">Lens</span><i class="pl-sep"></i><span>Arbor I</span><i class="pl-sep"></i><span>Behavioral projection</span><i class="pl-rule"></i></div>
          <h1 class="display enter enter-1" id="home-title" tabindex="-1">Arbor</h1>
          <p class="lede enter enter-2">Arbor reads what a capability does to an agent, and what changes when two of them meet. It does not rank, and it shows nothing it has not observed.</p>
          <div class="readout enter enter-3" role="list" aria-label="Arbor coverage">
            <div role="listitem"><span class="hud">Pinned subjects</span><b>${state.subjects.length}</b></div>
            <div role="listitem"><span class="hud">Declared relations</span><b>${state.relations.length}</b></div>
            <div role="listitem"><span class="hud">Observed pairs</span><b class="${state.pairsEvaluated ? '' : 'zero'}">${state.pairsEvaluated}</b></div>
            <div role="listitem"><span class="hud">Hell-Heaven stamps</span><b class="zero">0</b></div>
          </div>
          <div class="row gap-2 wrapx enter enter-4">
            <a class="btn btn-solid" href="${A.href('atlas')}">Open the instrument</a>
            <a class="btn btn-ghost" href="${A.href('benchmarks')}">How stamps are earned</a>
          </div>
          <div class="show-sm-wx stack gap-1"><span class="hud">Runtime weather</span>${weatherControl(state)}</div>
        </div>`
      : html`<div class="hero-col">
          <div class="plate enter"><span class="pl-mark">Plate I</span><i class="pl-sep"></i><span>The World Tree</span><i class="pl-sep"></i><span>Updated ${A.fmtDate(live && c.generated ? c.generated : c.snapshot)}</span><i class="pl-rule"></i></div>
          <h1 class="display hero-title enter enter-1" id="home-title" tabindex="-1">Gaia<span class="gold-line">Skill Tree</span></h1>
          <p class="lede enter enter-2">See what agents can do, who proved it first, and the evidence behind every claim.</p>
          <a class="search-cta enter enter-3" href="${A.href('skills')}" data-act="search">${LENS}<span>Search ${c.generics} capabilities and ${c.named} named skills</span><span class="kbd">⌘K</span></a>
          <div class="install enter enter-4">
            <div class="row gap-2">
              <div class="seg" role="group" aria-label="Install command">
                <button type="button" data-act="os" data-os="unix" aria-pressed="${state.os === 'unix'}">macOS / Linux</button>
                <button type="button" data-act="os" data-os="win" aria-pressed="${state.os === 'win'}">Windows</button>
              </div>
            </div>
            <div class="install-row"><code>${INSTALL[state.os]}</code><button class="copy" type="button" data-act="copyInstall" aria-label="Copy install command">${state.copied ? 'Copied' : 'Copy'}</button></div>
          </div>
          <div class="row gap-3 wrapx enter enter-5">
            <a class="link" href="${A.href('atlas')}">Explore the tree ${ARROW}</a>
            <a class="link" href="${A.href('submit')}">Submit a skill ${ARROW}</a>
          </div>
        </div>`;

    const strip = arbor
      ? html`<span><b>${c.generics}</b>capabilities in view</span><span><b>${state.subjects.length}</b>pinned</span><span><b>${state.pairsEvaluated}</b>pairs evaluated</span><span>Absence means not evaluated, never safe</span>`
      : html`<span><b>${c.generics}</b>capabilities</span><span><b>${c.named}</b>named skills</span><span><b>${c.contributors}</b>contributors</span><span><b>${c.levels[5] || 0}</b>Ultimate</span>${c.levels[6] ? html`<span class="apex"><b>${c.levels[6]}</b>Apex</span>` : html`<span class="apex"><b>Apex</b>unclaimed</span>`}<span>Ledger ${A.fmtDate(c.snapshot)}</span>`;

    return html`<section class="hero" data-w="${world}" aria-label="${arbor ? 'Arbor instrument' : 'The World Tree'}">
      <div class="hero-scene">
        <div class="scene" data-scene data-keep style="height: 800px" data-focus="${focus ? focus.g : ''}" data-subject="${focus ? focus.id : ''}">
          <img class="scene-backdrop" src="${A.url('assets/world-tree/yggdrasil-backdrop-941.webp')}" alt="" aria-hidden="true" width="941" height="1672" style="right: 6%; top: -8%; height: 116%">
          <canvas tabindex="0" role="img" aria-label="The Gaia capability graph, drawn as a tree: ${c.generics} generic capabilities, Basic capabilities as roots and Fusions as the crown."></canvas>
          <div class="scene-tip" hidden></div>
        </div>
      </div>
      <div class="hero-scrim" aria-hidden="true"></div>
      ${arbor ? '' : html`<a class="tree-cta fade" href="${A.href('atlas')}" data-explore-3d>${GLOBE}Explore in 3D</a>`}
      <div class="hero-frame" data-wx="${arbor ? state.weather : 'heaven'}" aria-hidden="true"></div>
      ${arbor ? html`<div class="frame-top fade" data-wx="${state.weather}"><span class="proto-tag">Presentation layout · positions are not observations</span></div>
        <div class="frame-hud fade" data-wx="${state.weather}">
          <div class="stack gap-1"><span class="hud">Runtime weather</span>${weatherControl(state)}</div>
          <div class="row gap-2 wrapx">
            <span class="row gap-1 hud"><svg width="30" height="8" aria-hidden="true"><path d="M1 2h28M1 6h28" stroke="currentColor" stroke-width="1.2"></path></svg>duplicates</span>
            <span class="row gap-1 hud"><svg width="30" height="8" aria-hidden="true"><path d="M1 4h28M12 1l3 3-3 3" stroke="currentColor" stroke-width="1.2" fill="none"></path></svg>unlocks</span>
            <span class="row gap-1 hud"><svg width="30" height="8" aria-hidden="true"><path d="M1 4h28" stroke="currentColor" stroke-width="1.6" stroke-dasharray="1.5 4" stroke-linecap="round"></path></svg>recovers</span>
          </div>
        </div>` : ''}
      <div class="wrap hero-copy">${copy}</div>
      <div class="strip"><div class="wrap strip-in">${strip}</div></div>
    </section>`;
  }

  // ── Yggdrasil composition ──────────────────────────────────────────────
  function hall(state) {
    const reg = state.reg;
    const c = reg.counts;
    const fives = reg.plates.filter(function (s) { return s.lv === 5; }).slice(0, 3);
    const apex = reg.plates.filter(function (s) { return s.lv >= 6; });
    const pedestals = fives.map(function (s) {
      const unique = s.br === 'unique';
      const rank = A.rankWord(5, s.br);
      return html`<div class="ped">
        <a class="ped-open" href="${A.href('dossier', { id: s.id })}" aria-label="Open ${s.id}, ${rank}, five stars"></a>
        <div class="ped-av">
          <img class="ph" src="${A.avatar(s.c, 264)}" alt="" width="132" height="132" loading="lazy" decoding="async">
          ${s.o ? html`<img class="wr" src="${A.wreath()}" alt="" loading="lazy" decoding="async">` : ''}
          <img class="md" src="${A.medallion(5, s.br)}" alt="" width="58" height="58" loading="lazy" decoding="async">
        </div>
        <div class="meta">
          <span class="sk-name" data-l="5" data-b="${unique ? 'unique' : 'suite'}">/${s.slug}</span>
          <a class="handle small" href="${A.href('profile', { handle: s.c })}">@${s.c}</a>
          <span class="rk" data-l="5" data-b="${unique ? 'unique' : 'suite'}">${rank} · 5★</span>
          <span class="row gap-1"><span class="metal" data-g="${s.gr}">${s.gr} · ${(s.tm || 0).toFixed(2)}</span></span>
        </div>
        <button class="ped-share plaque__share-btn" type="button" data-skill-id="${s.id}" aria-label="Share the /${s.slug} plaque">${LINK}Share plaque</button>
      </div>`;
    });
    const fours = c.levels[4] || 0;
    const fivesCount = c.levels[5] || 0;
    return html`<section class="section" aria-labelledby="hall-h">
      <div class="wrap hall">
        <div class="stack gap-3">
          <h2 class="h1" id="hall-h">Hall of Heroes</h2>
          <p class="body">${plural(reg.plates.length, 'named skill stands', 'named skills stand')} in the Hall at four stars or more, each with the person who made it. ${fivesCount} hold five and ${fours} hold four. ${apex.length ? plural(apex.length, 'record has', 'records have') + ' reached the sixth rung, Apex.' : 'The sixth rung, Apex, asks for six predicates at once, and no record has met them yet.'}</p>
          <div class="row gap-3 wrapx">
            <a class="btn btn-ghost" href="${A.href('heroes')}">Enter the Hall</a>
            <a class="link" href="${A.href('contributors')}">All ${c.contributors} contributors ${ARROW}</a>
          </div>
        </div>
        <div class="pedestals">
          ${pedestals}
          ${apex.length ? '' : html`<div class="ped apex" aria-label="Apex, six stars, unclaimed">
            <div class="ped-av"><img src="${A.medallion(6, 'suite')}" alt="" width="132" height="132" loading="lazy"></div>
            <div class="meta"><span class="sk-name apex-name">Apex · 6★</span><span class="fine">Unclaimed</span><span class="fine">Six predicates, all at once</span></div>
          </div>`}
        </div>
      </div>
    </section>`;
  }

  const ASSAY = [
    ['Intake', 'gaia push opens a proposal. Nothing is ranked yet.', false],
    ['Topology review', 'A curator approves where the skill sits in the tree.', true],
    ['Evidence pipeline', 'Stars, benchmarks, an adversarial audit and link checks.', false],
    ['Ingest and appraise', 'Verified rows land; Trust Magnitude is computed.', false],
    ['Calibration', 'Canon sets the rank, within the grade\'s ceiling.', true],
  ];

  function review() {
    return html`<section class="section section-flush" aria-labelledby="rev-h">
      <div class="wrap">
        <div class="section-head"><div>
          <h2 class="h2" id="rev-h">How a skill is reviewed</h2>
          <p class="body">Five stations, in order. Two of them are human gates. Every station leaves an event on the skill's timeline.</p>
        </div></div>
        <ol class="assay">${ASSAY.map(function (step, i) {
          return html`<li class="${step[2] ? 'human' : ''}"><span class="no">${i + 1}</span><div class="stack gap-1"><h3 class="h4">${step[0]}</h3><p class="small">${step[1]}</p></div></li>`;
        })}</ol>
      </div>
    </section>`;
  }

  function evidence(state) {
    const c = state.reg.counts;
    const metals = METALS.map(function (m) {
      const n = c.grades[m[0]] || 0;
      return { g: m[0], name: m[1], n: n, pct: c.evidence ? (n / c.evidence * 100).toFixed(1) : '0' };
    });
    return html`<section class="section" aria-labelledby="ev-h">
      <div class="wrap stack gap-4">
        <div class="section-head" style="margin-bottom: 0">
          <div>
            <h2 class="h2" id="ev-h">Evidence, graded like metal</h2>
            <p class="body">Every evidence row carries a grade. The metal shows it at a glance, the same in every Tree: Platinum, Gold, Silver, Bronze, or ungraded.</p>
          </div>
          <a class="link" href="${A.href('evidence')}">Open the Evidence Library ${ARROW}</a>
        </div>
        <div class="alloy" role="img" aria-label="Evidence grade distribution: ${metals.map(function (m) { return m.name + ' ' + m.n; }).join(', ')}">
          ${metals.map(function (m) { return html`<div class="ingot" data-g="${m.g}" style="flex: ${m.n} 1 0"></div>`; })}
        </div>
        <div class="metals">
          ${metals.map(function (m) { return html`<div><span class="metal" data-g="${m.g}" style="align-self: flex-start">${m.name}</span><span class="num metal-n">${m.n}</span><span class="fine">${m.pct}% of ${c.evidence} named-skill rows</span></div>`; })}
        </div>
      </div>
    </section>`;
  }

  function reports(state) {
    const first = state.posts[0];
    if (!first) return '';
    return html`<section class="section section-flush" aria-labelledby="rep-h">
      <div class="wrap reports">
        <div class="rep-feature">
          <div class="stack gap-2">
            <span class="hud">${first.label || 'Meta report'} · ${A.fmtDate(first.date)}</span>
            <h2 class="h2 rep-title" id="rep-h">${first.title}</h2>
          </div>
          <div class="row gap-3 wrapx">
            <a class="link" href="${A.url(first.url)}">Read the report ${ARROW}</a>
            <a class="link" href="${A.href('changelog')}">Full changelog of skills ${ARROW}</a>
          </div>
        </div>
        <ul class="rep-list">
          ${state.posts.slice(1, 6).map(function (post) { return html`<li><span class="hud">${A.fmtDate(post.date)}</span><a class="rep-link" href="${A.url(post.url)}">${post.title}</a></li>`; })}
          <li><span class="hud">Archive</span><a class="link" href="${A.href('reports')}">All ${state.posts.length} meta reports ${ARROW}</a></li>
        </ul>
      </div>
    </section>`;
  }

  // ── Arbor composition ──────────────────────────────────────────────────
  function subjectName(id, open) {
    return open
      ? html`<a class="sk-name" href="${A.href('dossier', { id: id })}">${id}</a>`
      : html`<span class="sk-name classified">Classified subject</span>`;
  }

  function arbor(state) {
    const ex = state.example;
    const twoQ = ex ? html`<section class="section" aria-label="Two lenses, one skill">
      <div class="wrap stack gap-4">
        <div class="two-q">
          <div>
            <span class="hud">Yggdrasil asks</span>
            <p class="q">What has this capability earned?</p>
            <p class="small">Standing, evidence and Origin for <a class="link" href="${A.href('dossier', { id: ex.id })}">/${ex.slug}</a>. Switch the lens to read them.</p>
          </div>
          <div>
            <span class="hud">Arbor asks</span>
            <p class="q arb">What does this capability do?</p>
            <p class="small">${ex.id} · pinned subject · ${plural(state.exampleRelations, 'declared relation', 'declared relations')} · Hell-Heaven: no accepted record</p>
          </div>
        </div>
        <p class="fine">The same skill keeps its identity in both Trees. Its position, measurements and vocabulary change with the lens. Neither answer feeds the other.</p>
      </div>
    </section>` : '';

    return html`${twoQ}
      <section class="section section-flush" aria-labelledby="rel-h">
        <div class="wrap">
          <div class="section-head">
            <div>
              <h2 class="h2" id="rel-h">Declared relations</h2>
              <p class="body">A declared relation is a source-backed hypothesis with stated conditions. It is not an observation and it never earns a stamp. ${state.relations.length === 1 ? 'There is one on record.' : 'There are ' + state.relations.length + ' on record.'}</p>
            </div>
            <span class="proto-tag">Real records · expert-declared · unmeasured</span>
          </div>
          <div>${state.relations.map(function (r) {
            return html`<div class="rel-row">
              ${subjectName(r.from, r.fromOpen)}
              <div class="rel-glyph">
                <svg viewBox="0 0 140 18" preserveAspectRatio="none" aria-hidden="true"><path d="${REL_PATH[r.rel] || 'M2 9H138'}" stroke="currentColor" stroke-width="1.4" fill="none" stroke-dasharray="${r.rel === 'recovers' ? '1.5 5' : 'none'}" stroke-linecap="round"></path></svg>
                <span class="hud rel-kind">${r.rel}</span>
              </div>
              ${subjectName(r.to, r.toOpen)}
              <div class="stack gap-1"><p class="small">${r.cond}</p><span class="hud">claim · ${r.claim}</span></div>
            </div>`;
          })}</div>
        </div>
      </section>

      <section class="section section-flush" aria-labelledby="wx-h">
        <div class="wrap">
          <div class="section-head"><div>
            <h2 class="h2" id="wx-h">Runtime weather</h2>
            <p class="body">Heaven, Hell and Ultra are conditions applied to the instrument. The Tree underneath stays Arbor; only the weather changes. Try them on the instrument above.</p>
          </div></div>
          <div class="wx-grid">
            <div class="wx-card">
              <svg class="wx-art" viewBox="0 0 300 120" preserveAspectRatio="none" aria-hidden="true" style="background: var(--heaven-panel)"><path d="M20 100H110L140 70H280" stroke="var(--prism-blue)" stroke-width="1.4" fill="none"></path><path d="M20 102H110L140 72H280" stroke="var(--prism-violet)" stroke-width="1" fill="none" opacity=".8"></path><path d="M20 98H110L140 68H280" stroke="var(--prism-cyan)" stroke-width="1" fill="none" opacity=".8"></path><path d="M60 100V40M200 70V20M240 70v40" stroke="var(--heaven-dim)" stroke-width="1" fill="none" opacity=".4"></path><circle cx="280" cy="70" r="4" fill="var(--heaven-bone)"></circle></svg>
              <div class="wx-txt"><h3 class="h3">Heaven converges</h3><p class="small">Search narrows to selected routes. Split light travels the chosen branch; the alternatives dim.</p></div>
            </div>
            <div class="wx-card">
              <svg class="wx-art" viewBox="0 0 300 120" preserveAspectRatio="none" aria-hidden="true" style="background: var(--hell-paper)"><path d="M20 100H110L140 70H280M60 100V40l20-20M200 70V20M240 70v40" stroke="var(--hell-ink)" stroke-width="1.2" fill="none"></path><rect x="137" y="67" width="6" height="6" fill="var(--hell-amber)"></rect><circle cx="280" cy="70" r="4" fill="var(--hell-ink)"></circle></svg>
              <div class="wx-txt"><h3 class="h3">Hell explores</h3><p class="small">An impact cut inverts the instrument to ink on paper. The topology holds; the spectrum inverts with it.</p></div>
            </div>
            <div class="wx-card">
              <svg class="wx-art" viewBox="0 0 300 120" preserveAspectRatio="none" aria-hidden="true" style="background: var(--heaven-panel)"><path d="M20 100H110L140 70H280M60 100V40M200 70V20M240 70v40" stroke="var(--prism-blue)" stroke-width="1.1" fill="none" opacity=".6"></path><path d="M60 100H110L140 70H230" stroke="var(--ultra-gold)" stroke-width="6" fill="none" opacity=".12"></path><path d="M60 100H110L140 70H230" stroke="var(--ultra-gold)" stroke-width="1.4" fill="none"></path><path d="M60 102.5H110L140 72.5H230" stroke="var(--ultra-edge)" stroke-width=".8" fill="none" opacity=".8"></path></svg>
              <div class="wx-txt"><h3 class="h3">Ultra governs</h3><p class="small">A long-horizon governor that moves between the two. Its gold is a passing wake of light, never the material of the Tree.</p></div>
            </div>
          </div>
        </div>
      </section>

      <section class="section section-flush" aria-labelledby="st-h">
        <div class="wrap">
          <div class="section-head">
            <div>
              <h2 class="h2" id="st-h">Hell-Heaven stamps</h2>
              <p class="body">A stamp is derived from an observed, interpreted benchmark receipt. It is never a contributor claim. None has been issued, so every skill reads as not measured.</p>
            </div>
            <a class="link" href="${A.href('benchmarks')}">How a stamp is earned ${ARROW}</a>
          </div>
          <div class="stamps">${STAMPS.map(function (s) {
            return html`<div class="stamp">
              <svg viewBox="0 0 46 46" aria-hidden="true"><rect x="3" y="3" width="40" height="40" rx="3" fill="none" stroke="var(--line-2)" stroke-dasharray="2 3"></rect><path d="${s.mark}" fill="none" stroke="var(--ink-3)" stroke-width="1.4"></path></svg>
              <span class="small stamp-name">${s.label}</span><span class="hud">Specimen · not issued</span>
            </div>`;
          })}</div>
        </div>
      </section>

      <section class="section section-flush" aria-labelledby="sub-h">
        <div class="wrap">
          <div class="section-head"><div>
            <h2 class="h2" id="sub-h">Pinned subjects</h2>
            <p class="body">Each subject is pinned to a behavioral identity hash. Its instructions have a baseline; its claims and Hell-Heaven lenses have no accepted record yet. A subject whose skill is not yet named is listed without its name or pin.</p>
          </div></div>
          <div class="subjects">${state.subjects.map(function (s) {
            return html`<div>${subjectName(s.id, s.open)}<span class="hud">${s.open ? s.sha : 'withheld'}</span></div>`;
          })}</div>
        </div>
      </section>`;
  }

  // ── Shared ─────────────────────────────────────────────────────────────
  function begin(state, world) {
    const arborWorld = world === 'arbor';
    const tab = state.tab;
    let body;
    if (tab === 'submit') {
      body = html`<div class="code" role="group" aria-label="Submit commands">${A.copyButton('Copy the submit commands')}<span class="ln"><span class="c-cmd">gaia</span> push   <span class="c-cmt"># proposes your structure to canon</span></span><span class="ln c-cmt"># curators review topology, then evidence</span><span class="ln c-cmt"># rank is assigned by canon, never self-declared</span></div>
        <p class="fine">A pushed skill appears in both Trees once canon accepts it. Arbor pins it separately. <a class="link" href="${A.href('submit')}">How to submit ${ARROW}</a></p>`;
    } else if (tab === 'prompt') {
      body = html`<div class="code code-wrap" role="group" aria-label="Agent prompt">${A.copyButton('Copy the agent prompt')}<span class="ln">Read https://gaiaskilltree.com/llms.txt, then scan this repository with the Gaia CLI and tell me which skills I hold, which fusions I am one prerequisite away from, and what evidence would raise each skill's Trust Magnitude.</span></div>
        <p class="fine">Works with any agent that can run a shell and read a URL.</p>`;
    } else {
      body = html`<div class="code" role="group" aria-label="Install commands">${A.copyButton('Copy the install commands')}<span class="ln c-cmt"># install, then read your own repo</span><span class="ln"><span class="c-cmd">curl</span> -fsSL https://gaiaskilltree.com/install.sh | sh</span><span class="ln"><span class="c-cmd">gaia</span> init</span><span class="ln"><span class="c-cmd">gaia</span> scan   <span class="c-cmt"># skills and fusions you already hold</span></span><span class="ln"><span class="c-cmd">gaia</span> tree   <span class="c-cmt"># renders your tree locally</span></span></div>
        <p class="fine">Nothing leaves your machine until you run gaia push. <a class="link" href="${A.href('start')}">Getting started ${ARROW}</a></p>`;
    }
    const tabs = [['install', 'Install the CLI'], ['submit', 'Submit a repo'], ['prompt', 'Prompt your agent']];
    return html`<section class="section section-flush" aria-labelledby="begin-h" id="begin">
      <div class="wrap console">
        <div class="stack gap-3">
          <h2 class="h2" id="begin-h">${arborWorld ? 'One skill, both Trees' : 'Put your skills on the record'}</h2>
          <p class="body">${arborWorld ? 'Arbor reads the same canonical skills as Yggdrasil. Install the CLI and submit once; Arbor pins accepted skills as subjects on its own schedule.' : 'Scan your own repository, see which skills and fusions you already hold, then propose them to canon. Rank is assigned by review, never self-declared.'}</p>
        </div>
        <div class="console-box">
          <div class="tabs" role="tablist" aria-label="Ways to begin">${tabs.map(function (t) {
            return html`<button role="tab" type="button" id="begin-tab-${t[0]}" aria-controls="begin-panel" aria-selected="${tab === t[0]}" data-act="tab" data-tab="${t[0]}">${t[1]}</button>`;
          })}</div>
          <div class="console-body" role="tabpanel" id="begin-panel" aria-labelledby="begin-tab-${tab}">${body}</div>
        </div>
      </div>
    </section>`;
  }

  function observatory() {
    return html`<section class="section-tight" aria-labelledby="obs-h" id="threshold">
      <div class="wrap stack gap-3">
        <div class="row gap-3 wrapx obs-head">
          <h2 class="h3" id="obs-h">One house, three rooms</h2>
          <a class="link" href="${A.href('observatory')}">Enter the Observatory ${ARROW}</a>
        </div>
        <div class="threshold">
          <div class="aperture"><i class="slit slit-tree"></i><span class="hud">gaiaskilltree.com</span><h3 class="h3 room">Gaia Skill Tree</h3><p class="small">The record. Skills, evidence, standing.</p></div>
          <div class="aperture"><i class="slit slit-research"></i><span class="hud">research.gaiaskilltree.com</span><h3 class="h3 room">Gaia Research</h3><p class="small">The laboratory. Benchmarks and methods.</p></div>
          <div class="aperture"><i class="slit slit-heaven"></i><span class="hud">Skill Heaven</span><h3 class="h3 room">Gaia Skill Heaven</h3><p class="small">The runtime. One skill, summoned when needed.</p></div>
        </div>
      </div>
    </section>`;
  }

  const WXFX = raw('<p class="wx-live" aria-live="polite" data-wx-live></p><div class="wxfx" data-wxfx data-keep aria-hidden="true"><i class="fx-sheet"></i><i class="fx-sheet2"></i><i class="fx-burst"></i><i class="fx-wedge"></i><i class="fx-wedge2"></i><i class="fx-slice"></i><i class="fx-slice"></i><i class="fx-slice"></i><i class="fx-slice"></i><i class="fx-slice"></i><i class="fx-scan"></i><i class="fx-mark"></i><b class="fx-stamp">Ultra</b></div>');

  function render(state, api) {
    const world = api.world;
    const arborWorld = world === 'arbor';
    return {
      top: html`${hero(state, world, api.live)}
        ${arborWorld ? html`<div class="fade" data-key="arbor">${arbor(state)}</div>` : html`<div class="fade" data-key="ygg">${hall(state)}<section class="section section-flush" aria-label="Leaderboard">${api.parts.lb.render()}</section></div>`}
        ${begin(state, world)}
        ${arborWorld ? '' : review()}`,
      bottom: html`${arborWorld ? '' : html`${evidence(state)}${reports(state)}`}
        ${observatory()}
        ${WXFX}`,
    };
  }

  // ── Runtime weather transition ─────────────────────────────────────────
  // An impact frame (hard cuts, no easing), then a glitch (slice tear, scanlines, a shear of at
  // most 8px), resolving into the new weather. Transform and opacity only, through the Web
  // Animations API, so a new change cancels the running one and the overlay never stacks.
  // Flash budget: at most 3 in any second (WCAG 2.3.1); a change that would exceed it plays the
  // glitch without the impact sheets. Reduced motion replaces all of it with a 150 ms crossfade.
  const FX = { heaven: { dur: 520, n: 1, amp: 14 }, hell: { dur: 480, n: 1, amp: 26 }, ultra: { dur: 640, n: 2, amp: 22 } };
  const fxLog = [];

  function fxRun(el, dur, frames, hard) {
    if (!el) return;
    el.animate(frames.map(function (k) { return Object.assign({ offset: Math.min(1, k[0] / dur), easing: hard ? 'steps(1, end)' : 'linear' }, k[1]); }), { duration: dur, fill: 'none', id: 'wxfx' });
  }

  function fxPlay(root, to, shear) {
    if (!root || !root.animate) return;
    root.getAnimations({ subtree: true }).forEach(function (a) { a.cancel(); });
    (shear || []).forEach(function (s) { if (s) s.getAnimations().forEach(function (a) { if (a.id === 'wxfx') a.cancel(); }); });
    root.dataset.to = to;
    const q = function (c) { return root.querySelector(c); };
    const P = FX[to] || FX.heaven;
    const D = P.dur;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      fxRun(q('.fx-sheet'), 150, [[0, { opacity: 0 }], [60, { opacity: 0.22 }], [150, { opacity: 0 }]], false);
      return;
    }
    const now = performance.now();
    while (fxLog.length && now - fxLog[0].t > 1000) fxLog.shift();
    const calm = fxLog.reduce(function (a, r) { return a + r.n; }, 0) + P.n > 3;
    if (!calm) fxLog.push({ t: now, n: P.n });
    const O = function (o, t) { return t ? { opacity: o, transform: t } : { opacity: o }; };
    if (!calm) {
      if (to === 'heaven') {
        fxRun(q('.fx-sheet'), D, [[0, O(0.42)], [46, O(0.3)], [92, O(0.36)], [120, O(0)], [D, O(0)]], true);
        fxRun(q('.fx-wedge'), D, [[0, O(0.85, 'rotate(-28deg) translateX(-6%)')], [46, O(0.85, 'rotate(-28deg) translateX(3%) scaleY(.6)')], [92, O(0.6, 'rotate(-28deg) translateX(8%) scaleY(.3)')], [120, O(0, 'rotate(-28deg)')], [D, O(0, 'rotate(-28deg)')]], true);
      } else if (to === 'hell') {
        fxRun(q('.fx-sheet'), D, [[0, O(0.9)], [60, O(0)], [D, O(0)]], true);
        fxRun(q('.fx-wedge'), D, [[0, O(1, 'rotate(-28deg)')], [60, O(0, 'rotate(-28deg)')], [D, O(0, 'rotate(-28deg)')]], true);
        fxRun(q('.fx-wedge2'), D, [[0, O(0, 'rotate(-28deg)')], [60, O(0.92, 'rotate(-28deg) translateX(-4%) scaleY(.5)')], [110, O(0, 'rotate(-28deg)')], [D, O(0, 'rotate(-28deg)')]], true);
        fxRun(q('.fx-mark'), D, [[0, O(1, 'scale(1)')], [60, O(1, 'scale(1.6) rotate(45deg)')], [110, O(0)], [D, O(0)]], true);
      } else {
        fxRun(q('.fx-sheet'), D, [[0, O(0.55)], [58, O(0)], [D, O(0)]], true);
        fxRun(q('.fx-wedge'), D, [[0, O(0.9, 'rotate(-28deg)')], [58, O(0, 'rotate(-28deg)')], [D, O(0, 'rotate(-28deg)')]], true);
        fxRun(q('.fx-sheet2'), D, [[0, O(0)], [58, O(0.78)], [124, O(0)], [D, O(0)]], true);
        fxRun(q('.fx-wedge2'), D, [[0, O(0, 'rotate(-28deg)')], [58, O(0.9, 'rotate(-28deg) translateX(-3%)')], [124, O(0, 'rotate(-28deg)')], [D, O(0, 'rotate(-28deg)')]], true);
      }
    }
    if (to === 'ultra') {
      fxRun(q('.fx-stamp'), D, [[0, O(0, 'scale(1.3)')], [58, O(1, 'scale(1.22) skewX(-8deg)')], [104, O(1, 'scale(1.04) skewX(3deg)')], [150, O(1, 'scale(1)')], [400, O(calm ? 0.7 : 1, 'scale(1)')], [D, O(0, 'scale(.98)')]], false);
      fxRun(q('.fx-burst'), D, [[0, O(0, 'scale(.6)')], [118, O(0, 'scale(.6)')], [124, O(0.75, 'scale(.8)')], [420, O(0.3, 'scale(1.15)')], [580, O(0, 'scale(1.25)')], [D, O(0, 'scale(1.25)')]], false);
    }
    // glitch: slices tear on 46 ms steps, scanlines decay
    const g0 = calm ? 0 : (to === 'ultra' ? 124 : 110);
    const amp = P.amp;
    root.querySelectorAll('.fx-slice').forEach(function (s, i) {
      s.style.top = (8 + Math.random() * 82).toFixed(1) + '%';
      s.style.height = (0.4 + Math.random() * (to === 'hell' ? 3.2 : 4.2)).toFixed(2) + '%';
      const a = amp * (0.6 + Math.random() * 0.6) * (i % 2 ? 1 : -1);
      const frames = [[0, O(0, 'translateX(0)')]];
      if (g0) frames.push([g0, O(0, 'translateX(0)')]);
      for (let k = 0; k < 6; k++) frames.push([g0 + k * 46 + (i % 3) * 8, O(0.85 * (1 - k * 0.12), 'translateX(' + (k % 2 ? -a * 0.7 : a) * (1 - k * 0.14) + 'px)')]);
      frames.push([Math.min(D - 1, g0 + 300), O(0, 'translateX(0)')], [D, O(0, 'translateX(0)')]);
      fxRun(s, D, frames, true);
    });
    const sc = to === 'ultra' ? 0.6 : 1;
    fxRun(q('.fx-scan'), D, [[0, O(calm ? 0.3 : 0)], [g0, O(0.6 * sc)], [g0 + 92, O(0.45 * sc)], [g0 + 184, O(0.3 * sc)], [g0 + (to === 'ultra' ? 230 : 300), O(0)], [D, O(0)]], true);
    (shear || []).forEach(function (s) {
      fxRun(s, D, [[0, { transform: 'none' }], [g0, { transform: 'translate3d(-8px, 1px, 0) skewX(3deg)' }], [g0 + 46, { transform: 'translate3d(6px, -2px, 0) skewX(-2deg)' }], [g0 + 92, { transform: 'translate3d(-3px, 0, 0)' }], [g0 + 138, { transform: 'none' }], [D, { transform: 'none' }]], true);
    });
  }

  // ── Scene ──────────────────────────────────────────────────────────────
  let scene = null;
  let chosen = null; // a subject picked through the bridge, kept across re-renders

  function sceneProps(api) {
    const host = api.el.querySelector('[data-scene]');
    return {
      world: api.world,
      weather: api.world === 'arbor' ? api.state.weather : 'none',
      mode: 'hero', align: 'hero',
      focus: chosen ? chosen.focus : (host ? host.getAttribute('data-focus') : ''),
      subject: chosen ? chosen.subject : (host ? host.getAttribute('data-subject') : ''),
    };
  }

  // The tree explorer has one way in for each world: Yggdrasil opens in 3D, Arbor shows its
  // instrument (this page's hero). The nav's Explore and ?field=1 (or the older ?hud=1) use it.
  function exploreTree() {
    if (A.world() === 'arbor') { if (window.GaiaArborHome) window.GaiaArborHome.open(); return; }
    if (window.GaiaExplorer3D) window.GaiaExplorer3D.open();
  }

  function mounted(api) {
    arborBridge(api);
    document.addEventListener('click', function (event) {
      const trigger = event.target.closest && event.target.closest('[data-graph-trigger]');
      if (!trigger) return;
      event.preventDefault();
      exploreTree();
    });
    try {
      const params = new URLSearchParams(window.location.search);
      const on = function (key) { return params.has(key) && /^(|1|true|on)$/i.test(params.get(key) || ''); };
      if (on('field') || on('hud')) setTimeout(exploreTree, 0);
    } catch (error) { /* a malformed query opens nothing */ }
    // After a visitor switches the lens, focus follows to the new world's heading.
    A.onWorld(function (detail) {
      if (!detail || detail.source !== 'user') return;
      setTimeout(function () {
        const heading = document.getElementById('home-title');
        if (heading) heading.focus({ preventScroll: true });
      }, 0);
    });
    const host = api.el.querySelector('[data-scene]');
    if (host && window.GaiaAtlasScene) {
      const props = sceneProps(api);
      props.onSelect = function (sel) {
        if (sel.kind === 'subject') {
          const subject = api.state.subjects.filter(function (s) { return s.id === sel.id; })[0];
          if (subject && subject.open) window.location.href = A.href('dossier', { id: sel.id });
        } else if (window.GaiaExplorer3D) {
          window.GaiaExplorer3D.open({ focus: sel.id });
        } else {
          window.location.href = A.href('atlas');
        }
      };
      window.GaiaAtlasScene.mount(host, props).then(function (made) {
        scene = made;
        scene.update(sceneProps(api));
      }).catch(function () {});
    }
  }

  // Other scripts (the nav's Explore, the Skill Explorer) ask the Arbor instrument to open or
  // to show a subject. The instrument is this page's hero.
  function arborBridge(api) {
    function reveal() {
      const hero = api.el.querySelector('.hero');
      if (hero) hero.scrollIntoView({ block: 'start' });
      const canvas = api.el.querySelector('[data-scene] canvas');
      if (canvas) canvas.focus({ preventScroll: true });
    }
    window.GaiaArborHome = {
      open: function () { reveal(); },
      select: function (id) {
        const subject = api.state.subjects.filter(function (s) { return s.id === id; })[0];
        if (subject) chosen = { subject: id, focus: (api.state.reg.byId[id] || {}).g || '' };
        if (scene && subject) scene.update(chosen);
        reveal();
      },
    };
  }

  function updated(api, previous) {
    if (scene) scene.update(sceneProps(api));
    if (previous.weather !== api.state.weather && api.world === 'arbor') {
      const live = api.el.querySelector('[data-wx-live]');
      if (live) live.textContent = 'Runtime weather: ' + WEATHER_NAME[api.state.weather];
      fxPlay(api.el.querySelector('[data-wxfx]'), api.state.weather, [api.el.querySelector('.hero-scene')]);
    }
  }

  A.define('home', {
    parts: { lb: ['leaderboard', { compact: true }] },
    load: load,
    state: function (data) {
      return Object.assign({ os: 'unix', copied: false, tab: 'install', weather: 'heaven' }, data);
    },
    render: render,
    mounted: mounted,
    updated: updated,
    actions: {
      os: function (api, node) { api.set({ os: node.dataset.os, copied: false }); },
      tab: function (api, node) { api.set({ tab: node.dataset.tab }); },
      weather: function (api, node) { if (node.dataset.weather !== api.state.weather) api.set({ weather: node.dataset.weather }); },
      copyInstall: function (api) {
        try { navigator.clipboard.writeText(INSTALL[api.state.os]); } catch (error) { /* clipboard unavailable */ }
        api.set({ copied: true });
      },
      search: function (api, node, event) {
        const trigger = document.getElementById('navSearchTrigger');
        if (!trigger) return;
        event.preventDefault();
        trigger.click();
      },
    },
  });
}());
