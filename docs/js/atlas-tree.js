/**
 * atlas-tree.js — Tree Explorer (/graph/). Ported from the prototype board Atlas.dc.html.
 *
 * One stage, two readings of the same registry. Yggdrasil: the capability graph with the
 * four- and five-star skills in the rail, and the way into the full 3D explorer. Arbor: the
 * instrument with its pinned runtime subjects, no stars and no rank colour. The rail, the
 * inspector and the counts come from the live registry; the scene is js/atlas-scene.js.
 *
 * Redaction: a skill at one star or below has no named holder, so it is never listed or
 * opened here; an Arbor subject whose skill is not yet named keeps its place but not its name.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;

  const WEATHERS = [['heaven', 'Heaven'], ['hell', 'Hell'], ['ultra', 'Ultra']];
  const WEATHER_NAME = { heaven: 'Heaven', hell: 'Hell', ultra: 'Ultra' };
  const DENSITIES = [['far', 'Far'], ['mid', 'Mid'], ['near', 'Near']];
  const LENS = A.raw('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.6"></circle><path d="M16 16l4.5 4.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"></path></svg>');
  const GLOBE = A.raw('<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.2"></circle><ellipse cx="8" cy="8" rx="2.6" ry="6" fill="none" stroke="currentColor" stroke-width="1.2"></ellipse></svg>');

  let scene = null;

  // ── Data ───────────────────────────────────────────────────────────────
  function load() {
    return Promise.all([A.registry(), A.load('arborRuntime'), A.load('arborIndex'), A.load('arborEdges')]).then(function (parts) {
      const reg = parts[0];
      const docs = {};
      (parts[2].docs || []).forEach(function (doc) { docs[doc.id] = doc; });
      // A subject whose skill is not yet named keeps its place but not its name.
      function open(id) { const doc = docs[id]; return !!doc && A.levelNum(doc.level) >= 2; }
      const subjects = (parts[1].subjects || []).filter(function (s) { return s.applicable && typeof s.id === 'string'; })
        .map(function (s) { return { id: s.id, open: open(s.id) }; })
        .sort(function (a, b) { return (a.open === b.open ? 0 : a.open ? -1 : 1) || a.id.localeCompare(b.id); });
      const pinned = {};
      subjects.forEach(function (s) { pinned[s.id] = true; });
      const relCount = {};
      (parts[3].edges || []).forEach(function (edge) {
        const ends = A.edgeEnds(edge);
        if (!ends || !pinned[ends.from] || !pinned[ends.to]) return;
        relCount[ends.from] = (relCount[ends.from] || 0) + 1;
        relCount[ends.to] = (relCount[ends.to] || 0) + 1;
      });
      return { reg: reg, subjects: subjects, relCount: relCount };
    });
  }

  function evidenceRows(skill) { return ((skill.entry && skill.entry.evidence) || []).length; }

  function arborList(state) {
    return state.subjects.filter(function (s) { return s.open && state.reg.byId[s.id]; }).map(function (s) { return state.reg.byId[s.id]; });
  }

  // The skill the inspector shows: the one chosen, else the first of the current world's rail.
  function current(state, arbor) {
    const pool = arbor ? arborList(state) : state.reg.plates;
    const chosen = state.skill && state.reg.byId[state.skill];
    if (chosen && !chosen.redacted && (!arbor || pool.indexOf(chosen) >= 0)) return chosen;
    return pool[0] || null;
  }

  // ── Render ─────────────────────────────────────────────────────────────
  function render(state, api) {
    const arbor = api.world === 'arbor';
    const reg = state.reg;
    const c = reg.counts;
    const q = state.q.trim().toLowerCase();
    const pool = arbor ? arborList(state) : reg.plates;
    const list = pool.filter(function (s) { return !q || (s.id + ' ' + s.gName + ' ' + (s.title || '')).toLowerCase().indexOf(q) >= 0; });
    const s = current(state, arbor);
    const gen = state.gen;
    const weather = arbor ? state.weather : 'none';
    const hidden = state.subjects.length - arborList(state).length;

    const rail = html`<aside class="ax-rail" aria-label="Find a skill">
        <label class="field">${LENS}<span class="sr-only">Filter skills</span><input type="search" placeholder="${arbor ? 'Filter ' + pool.length + ' pinned subjects' : 'Filter 4★ and 5★ skills'}" value="${state.q}" data-input="q" autocomplete="off"></label>
        <div class="ax-group">${arbor ? 'Pinned subjects' : 'Four and five stars'}</div>
        <ul class="ax-list">
          ${list.map(function (it) {
            const rels = state.relCount[it.id] || 0;
            return html`<li data-key="${it.id}"><button type="button" data-act="pick" data-id="${it.id}" aria-current="${!gen && s && it.id === s.id}">
              <span class="nm"><span class="sk-name ax-name" data-l="${arbor ? 0 : it.lv}" data-b="${it.br === 'unique' ? 'unique' : 'suite'}">${arbor ? it.id : '/' + it.slug}</span><span class="fine">${arbor ? it.gName : '@' + it.c + ' · ' + it.gName}</span></span>
              <span class="hud ax-tag">${arbor ? (rels ? rels + ' rel' : '') : it.lv + '★'}</span>
            </button></li>`;
          })}
          ${list.length ? '' : html`<li class="fine ax-none">No skill matches. Try a contributor handle or a capability.</li>`}
          ${arbor && hidden && !q ? html`<li class="fine ax-none">${hidden} more pinned ${hidden === 1 ? 'subject is' : 'subjects are'} not yet named, so ${hidden === 1 ? 'it keeps its' : 'they keep their'} place on the instrument without a name.</li>` : ''}
        </ul>
      </aside>`;

    const stage = html`<div class="ax-stage" data-wx="${weather}">
        <div class="scene" data-scene data-keep style="height: 760px">
          <canvas tabindex="0" role="img" aria-label="${arbor ? 'The Arbor instrument: pinned subjects and their declared relations. The list beside it holds the same subjects.' : 'The Gaia capability graph, drawn as a tree: ' + c.generics + ' generic capabilities, Basic capabilities as roots and Fusions as the crown. The list beside it holds the four and five star skills.'}"></canvas>
          <div class="scene-tip" hidden></div>
        </div>
        <div class="ax-legend">
          ${arbor ? html`<div class="legend" aria-label="Arbor legend">
              <span>○ □ ◇ capability, fixture position</span><span>◉ ringed terminal</span><span>● pinned subject</span><span>◆ trunk junction</span><span>◎ selected</span>
              <span><svg width="26" height="8" aria-hidden="true"><path d="M1 2h24M1 6h24" stroke="currentColor" stroke-width="1.2"></path></svg>duplicates</span>
              <span><svg width="26" height="8" aria-hidden="true"><path d="M1 4h24M10 1l3 3-3 3" stroke="currentColor" stroke-width="1.2" fill="none"></path></svg>unlocks</span>
              <span><svg width="26" height="8" aria-hidden="true"><path d="M1 4h24" stroke="currentColor" stroke-width="1.6" stroke-dasharray="1.5 4" stroke-linecap="round"></path></svg>recovers</span>
            </div>` : html`<div class="legend" aria-label="Yggdrasil legend">
              <span><i class="lg-0"></i>0–1★</span><span><i class="lg-2"></i>Named</span><span><i class="lg-3"></i>Evolved</span><span><i class="lg-4"></i>Extra</span><span><i class="lg-4u"></i>Unique</span><span><i class="lg-5"></i>Ultimate</span><span>○ roots are Basic, the crown is Fusion</span>
            </div>`}
          <span class="hint fine ax-hint">Drag to orbit · scroll to zoom · arrow keys move the selection</span>
        </div>
      </div>`;

    let inspector;
    if (gen) {
      inspector = html`<div class="stack gap-3">
          <span class="hud">Generic capability</span>
          <h2 class="h3 starless ax-title">${gen.name}</h2>
          <dl class="dl">
            <dt>Type</dt><dd>${gen.type === 'fusion' ? '◇ Fusion' : '○ Basic'}</dd>
            ${arbor ? '' : html`<dt>Effective rank</dt><dd>${gen.rank ? gen.rank + '★ (from named children)' : 'No named implementation yet'}</dd>`}
            <dt>Prerequisites</dt><dd>${gen.prereqs}</dd>
            <dt>Depth</dt><dd>${gen.depth}</dd>
          </dl>
          <p class="fine">${arbor ? 'A generic capability carries no behavior of its own. Arbor reads the pinned subjects that implement it.' : 'A generic capability is starless. Its effective rank is the highest star among its named implementations.'}</p>
          <a class="btn btn-ghost" href="${A.href('skills')}">See named implementations</a>
        </div>`;
    } else if (s) {
      const branch = s.br === 'unique' ? 'unique' : 'suite';
      inspector = html`<div class="stack gap-3">
          <div class="stack gap-1">
            <span class="hud">${arbor ? 'Arbor subject' : 'Named skill'}</span>
            <h2 class="h3 ax-title">${arbor ? s.id : '/' + s.slug}</h2>
            ${s.title ? html`<span class="small">${s.title}</span>` : ''}
            <a class="handle small" href="${A.href('profile', { handle: s.c })}">@${s.c}</a>
          </div>
          ${arbor ? html`<div class="stack gap-2">
              <div class="lens-row"><span>Pinned subject</span><span class="hud ax-val">yes</span></div>
              <div class="lens-row"><span>Claims lens</span><span class="unknown">no accepted record</span></div>
              <div class="lens-row"><span>Hell-Heaven lens</span><span class="unknown">not measured</span></div>
              <div class="lens-row"><span>Declared relations</span><span class="hud ax-val">${state.relCount[s.id] || 0}</span></div>
              <p class="fine">No stars, no rank: Arbor does not rank. Standing lives in the Yggdrasil lens.</p>
            </div>` : html`<div class="stack gap-3">
              <div class="row gap-2 wrapx"><span class="rk" data-l="${s.lv}" data-b="${branch}">${A.rankName(s.lv, s.br)}</span><span class="metal" data-g="${s.gr || '-'}">${s.gr || '-'}</span></div>
              <div class="stack gap-1">
                <div class="row ax-split"><span class="hud">Trust Magnitude</span><span class="num small ax-val">${s.tm != null ? Number(s.tm).toFixed(2) : 'n/a'}</span></div>
                <div class="meter"><i style="width: ${A.meterPct(s.tm)}%"></i><b style="left: 48.2%"></b><b style="left: 62.9%"></b><b style="left: 74.3%"></b><b style="left: 88.8%"></b></div>
                <div class="row hud ax-split"><span>C 20</span><span>B 50</span><span>A 100</span><span>S 250</span></div>
              </div>
              <dl class="dl">
                <dt>Capability</dt><dd><span class="starless">${s.gName}</span></dd>
                <dt>Evidence</dt><dd>${evidenceRows(s)} ${evidenceRows(s) === 1 ? 'row' : 'rows'}</dd>
                <dt>Origin</dt><dd>${s.o ? 'Current holder of this capability' : 'Not the current holder'}</dd>
              </dl>
            </div>`}
          ${s.description ? html`<p class="small">${s.description}</p>` : ''}
          <div class="row gap-2 wrapx">
            <a class="btn btn-solid" href="${A.href('dossier', { id: s.id })}">Open dossier</a>
            <button class="btn btn-ghost" type="button" data-act="lens">${arbor ? 'See its standing' : 'See its behavior'}</button>
          </div>
          ${arbor ? A.heaven(s, { tight: true }) : ''}
        </div>`;
    } else {
      inspector = html`<div class="stack gap-3"><p class="small">${arbor ? 'No pinned subject is named yet.' : 'No skill has reached four stars yet.'}</p>${arbor ? A.heaven(null, { tight: true }) : ''}</div>`;
    }

    return html`<div class="wrap ax-top">
        <div class="stack gap-2">
          <div class="plate"><span class="pl-mark">${arbor ? 'Instrument' : 'Plate II'}</span><i class="pl-sep"></i><span>${arbor ? 'Arbor I' : 'Tree Explorer'}</span><i class="pl-sep"></i><span>${arbor ? state.subjects.length + ' pinned subjects · presentation layout' : c.generics + ' capabilities · ' + c.named + ' named'}</span><i class="pl-rule"></i></div>
          <h1 class="h1" id="tree-title" tabindex="-1">${arbor ? 'The Arbor instrument' : 'Tree Explorer'}</h1>
        </div>
        <div class="row gap-2 wrapx">
          ${arbor ? html`<div class="wx" data-wx="${state.weather}" role="group" aria-label="Runtime weather">
            ${WEATHERS.map(function (w) { return html`<button type="button" data-act="weather" data-weather="${w[0]}" aria-pressed="${state.weather === w[0]}">${w[1]}</button>`; })}
          </div>` : ''}
          <div class="seg" role="group" aria-label="Detail density">
            ${DENSITIES.map(function (d) { return html`<button type="button" data-act="density" data-density="${d[0]}" aria-pressed="${state.density === d[0]}">${d[1]}</button>`; })}
          </div>
          ${arbor ? '' : html`<a class="btn btn-solid ax-3d" href="${A.url('index.html?field=1')}" data-explore-3d>${GLOBE}Explore in 3D</a>`}
        </div>
      </div>
      <div class="ax">
        ${rail}
        ${stage}
        <aside class="ax-insp" aria-label="Inspector" aria-live="polite">${inspector}</aside>
      </div>
      ${A.raw(window.GaiaAtlasScene ? window.GaiaAtlasScene.weatherFxMarkup : '')}`;
  }

  function sceneProps(api) {
    const arbor = api.world === 'arbor';
    const s = current(api.state, arbor);
    return {
      world: api.world,
      weather: arbor ? api.state.weather : 'none',
      mode: 'explore', align: 'center', density: api.state.density,
      focus: api.state.gen ? api.state.gen.id : (s ? s.g : ''),
      subject: s ? s.id : '',
    };
  }

  A.define('tree', {
    load: load,
    state: function (data) {
      return Object.assign({ skill: '', gen: null, density: 'mid', weather: 'heaven', q: '' }, data);
    },
    render: render,
    mounted: function (api) {
      try {
        const id = new URLSearchParams(window.location.search).get('id') || '';
        const wanted = id && api.state.reg.byId[id.slice(0, 200)];
        if (wanted && !wanted.redacted && wanted.lv >= 2) api.set({ skill: wanted.id });
      } catch (error) { /* a malformed query selects nothing */ }
      const host = api.el.querySelector('[data-scene]');
      if (!host || !window.GaiaAtlasScene) return;
      const props = sceneProps(api);
      props.onSelect = function (sel) {
        if (sel.kind === 'subject') {
          const skill = api.state.reg.byId[sel.id];
          if (skill && !skill.redacted && skill.lv >= 2) api.set({ skill: sel.id, gen: null });
        } else {
          api.set({ gen: sel });
        }
      };
      window.GaiaAtlasScene.mount(host, props).then(function (made) {
        scene = made;
        scene.update(sceneProps(api));
      }).catch(function () {});
    },
    updated: function (api, previous) {
      if (scene) scene.update(sceneProps(api));
      if (previous.weather !== api.state.weather && api.world === 'arbor') {
        const live = api.el.querySelector('[data-wx-live]');
        if (live) live.textContent = 'Runtime weather: ' + WEATHER_NAME[api.state.weather];
        window.GaiaAtlasScene.weatherFx(api.el.querySelector('[data-wxfx]'), api.state.weather, [api.el.querySelector('.ax-stage')]);
      }
    },
    actions: {
      pick: function (api, node) { api.set({ skill: node.dataset.id, gen: null }); },
      density: function (api, node) { api.set({ density: node.dataset.density }); },
      weather: function (api, node) { if (node.dataset.weather !== api.state.weather) api.set({ weather: node.dataset.weather }); },
      lens: function (api) { A.setWorld(api.world === 'arbor' ? 'ygg' : 'arbor'); },
    },
    inputs: { q: function (api, node) { api.set({ q: node.value }); } },
  });
}());
