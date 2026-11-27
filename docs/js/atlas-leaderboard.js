/**
 * atlas-leaderboard.js — every graded named skill as one vertical Trust Magnitude bar.
 * Ported from the prototype board Leaderboard.dc.html.
 *
 * Registered as the part 'leaderboard'. Home uses { compact: true };
 * /trust/leaderboard/ uses the full form.
 *
 * Data: docs/api/v1/leaderboard.json, read at runtime. Only graded rows are drawn;
 * a row at one star or below is not yet named and is left out with its holder.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;

  const TYPES = [['all', 'All'], ['peer-review', 'Peer review'], ['repo-own', 'Repo'], ['github-stars-own', 'Stars'], ['social-signal', 'Social'], ['benchmark-result', 'Benchmark'], ['arxiv', 'arXiv'], ['verifier-attestation', 'Verifier'], ['proxy-containment', 'Proxy'], ['fusion-recipe', 'Fusion'], ['self-attestation', 'Self']];
  const GRADE_NAME = { S: 'Platinum', A: 'Gold', B: 'Silver', C: 'Bronze' };
  const GRADE_ORDER = { S: 0, A: 1, B: 2, C: 3 };
  const BRANCH = { standard: 'Standard', unique: 'Unique', suite: 'Suite' };
  const PAGE = 50;

  function rankCls(row) {
    return (row.br === 'unique' && row.lv >= 4) ? 'u' + Math.min(row.lv, 5) : 'r' + row.lv;
  }

  function nice(max) {
    const rough = max / 4;
    const power = Math.pow(10, Math.floor(Math.log10(rough)));
    const frac = rough / power;
    return (frac <= 1 ? 1 : frac <= 2 ? 2 : frac <= 5 ? 5 : 10) * power;
  }

  function shapeRows(data) {
    return (data.rows || []).filter(function (row) {
      return GRADE_ORDER[row.grade] !== undefined && A.levelNum(row.level) >= 2;
    }).map(function (row) {
      const slash = row.id.indexOf('/');
      return {
        id: row.id, c: row.id.slice(0, slash), name: row.id.slice(slash + 1),
        tm: row.trustMagnitude || 0, g: row.grade, lv: A.levelNum(row.level),
        o: row.origin === true, br: row.branch || 'standard', bd: row.typeBreakdown || {},
      };
    });
  }

  function avatarMarkup(row, size) {
    return html`<img class="ph" src="${A.avatar(row.c, size * 2)}" alt="" width="${size}" height="${size}" loading="lazy" decoding="async">${row.o ? html`<img class="wr" src="${A.wreath()}" alt="" loading="lazy" decoding="async">` : ''}`;
  }

  const ARROW = A.raw('<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10h12M11 5l5 5-5 5"/></svg>');
  const SEARCH = A.raw('<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="9" cy="9" r="5.5"/><path d="M13.5 13.5 17 17"/></svg>');
  const PERSON = A.raw('<svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="10" cy="7" r="3.2"/><path d="M3.5 17c.8-3.2 3.3-4.8 6.5-4.8s5.7 1.6 6.5 4.8"/></svg>');

  A.part('leaderboard', function (options) {
    const compact = !!options.compact;
    const H = compact ? 250 : 340;

    function tmOf(state, row) {
      return state.tab === 'all' ? row.tm : (row.bd[state.tab] || 0);
    }

    function filtered(state) {
      const q = state.q.trim().toLowerCase();
      const list = state.rows.filter(function (row) {
        return (!state.contribs.length || state.contribs.indexOf(row.c) >= 0)
          && (state.grade === 'all' || row.g === state.grade)
          && (!q || row.id.toLowerCase().indexOf(q) >= 0)
          && (state.tab === 'all' || (row.bd[state.tab] || 0) > 0);
      });
      return list.slice().sort(function (a, b) {
        if (state.sort === 'grade') { const d = GRADE_ORDER[a.g] - GRADE_ORDER[b.g]; if (d) return d; }
        else if (state.sort === 'contributor') { const d = a.c.localeCompare(b.c); if (d) return d; }
        return tmOf(state, b) - tmOf(state, a);
      });
    }

    function grouping(state, list) {
      if (!state.grouped || compact) return list.map(function (row) { return { r: row, n: 1, mem: [row] }; });
      const groups = {};
      const order = [];
      list.forEach(function (row) {
        const key = row.c + '|' + row.g + '|' + Math.round(row.tm);
        if (!groups[key]) { groups[key] = []; order.push(key); }
        groups[key].push(row);
      });
      return order.map(function (key) { return { r: groups[key][0], n: groups[key].length, mem: groups[key] }; });
    }

    // Yggdrasil IV: an admitted, unresolved challenge marks the skill as contested. The mark
    // and its wording come from challenge-surfaces.js; standing itself does not move.
    function contestMark(state, v, extraClass, style) {
      const C = typeof window !== 'undefined' && window.GaiaChallenges;
      const T = typeof window !== 'undefined' && window.GaiaTrustLifecycle;
      if (!C || !T || !state.contested) return '';
      const entry = C.combineEntries(v.mem.map(function (row) { return state.contested[row.id]; }));
      if (!entry) return '';
      const label = C.contestLabel(entry, { isOrigin: v.r.o });
      const mark = T.components.challengeMark('open', { severity: entry.originContested ? 'material' : 'scoped', size: 'sm', decorative: true });
      return html`<a class="cs-rowmark ${extraClass}" style="${style || ''}" href="${C.pageHref(A.url(''), entry.subjectId)}" aria-label="${label}" title="${label}">${A.raw(mark)}<span class="cs-rowmark__word">Contested</span></a>`;
    }

    function render(state, api) {
      const arbor = api.world === 'arbor';
      const head = compact
        ? html`<div class="lbx-head"><h2 class="h2">Leaderboard</h2><a class="btn btn-ghost" href="${A.href('leaderboard')}">Full leaderboard ${ARROW}</a></div>`
        : html`<div class="stack gap-2">
            <div class="plate"><span class="pl-mark">Standing</span><i class="pl-sep"></i><span>Trust Magnitude, by named skill</span><i class="pl-sep"></i><span>${state.rows.length} graded skills${api.live && state.updated ? ' · built ' + A.fmtDate(state.updated) : ''}</span><i class="pl-rule"></i></div>
            <h1 class="h1" id="lbx-title" tabindex="-1">Leaderboard</h1>
            <p class="lede">Every graded named skill, one bar each. Height is Trust Magnitude, colour is the skill's current star rank, and the golden wreath marks Origin.</p>
          </div>`;

      if (arbor) {
        return html`<div class="wrap lbx ${compact ? 'cmp' : ''}">${head}
          <div class="lbx-note"><p class="small">The leaderboard ranks standing: Trust Magnitude, grade and Origin, which are Yggdrasil readings. Arbor does not rank skills, so switch to Yggdrasil to see it.</p><button class="btn btn-solid" type="button" data-act="${api.ns}toYgg">Switch to Yggdrasil</button></div>
        </div>`;
      }

      if (state.failed) {
        return html`<div class="wrap lbx ${compact ? 'cmp' : ''}">${head}<p class="small" role="status">The leaderboard data could not be loaded. Reload to try again.</p></div>`;
      }

      const list = filtered(state);
      const vis = grouping(state, list);
      const groupedAway = list.length - vis.length;
      const shownBars = compact ? vis.slice(0, 40) : vis;
      const maxTm = Math.max.apply(null, [1].concat(shownBars.map(function (v) { return tmOf(state, v.r); })));
      const step = nice(maxTm);
      const top = Math.ceil(maxTm / step) * step;
      const ticks = [];
      for (let t = 0; t <= top; t += step) ticks.push({ l: String(Math.round(t * 10) / 10), y: Math.round(t / top * H) });

      const bars = shownBars.map(function (v, index) {
        const row = v.r;
        const tm = tmOf(state, row);
        const height = Math.max(3, Math.round(tm / top * H));
        const label = row.name + (v.n > 1 ? ' x' + v.n : '');
        const aria = row.id + ', ' + row.lv + ' stars, ' + tm.toFixed(1) + ' Trust Magnitude, grade ' + row.g + (row.o ? ', Origin' : '') + (v.n > 1 ? ', grouped with ' + (v.n - 1) + ' more' : '');
        return html`<a class="bar ${rankCls(row)} ${height < 34 ? 'sm' : ''}" href="${A.href('dossier', { id: row.id })}" style="height: ${height}px" aria-label="${aria}" data-bar="${index}">
          <span class="av">${avatarMarkup(row, 24)}</span>${height >= 120 ? html`<span class="nm">${label}</span>` : ''}
        </a>${contestMark(state, v, 'lbx-barmark', 'left: ' + (index * 41 + 20) + 'px; bottom: ' + Math.max(0, height - 12) + 'px')}`;
      });

      let tip = '';
      if (state.tip && shownBars[state.tip.index]) {
        const v = shownBars[state.tip.index];
        const row = v.r;
        const typeLabel = (TYPES.filter(function (t) { return t[0] === state.tab; })[0] || [])[1];
        tip = html`<div class="tip" style="left: ${state.tip.x}px" role="status">
          <b>${row.name}</b><span class="fine">${row.id}</span>
          <div class="r"><span>Stars</span><span>${row.lv}★</span></div>
          <div class="r"><span>${state.tab === 'all' ? 'Trust Magnitude' : 'TM, ' + typeLabel}</span><span>${tmOf(state, row).toFixed(2)}</span></div>
          <div class="r"><span>Overall Trust Grade</span><span>${GRADE_NAME[row.g]} (${row.g})</span></div>
          <div class="r"><span>Branch</span><span>${BRANCH[row.br] || 'Standard'}</span></div>
          <div class="r"><span>Origin</span><span class="${row.o ? 'or' : ''}">${row.o ? 'Yes' : 'No'}</span></div>
          ${v.n > 1 ? html`<div class="r"><span>Grouped</span><span>${v.n} skills</span></div>` : ''}
        </div>`;
      }

      const legendCount = {};
      state.rows.forEach(function (row) { const k = rankCls(row); legendCount[k] = (legendCount[k] || 0) + 1; });
      const legend = ['r1', 'r2', 'r3', 'r4', 'u4', 'r5', 'u5'].filter(function (k) { return legendCount[k]; }).map(function (k) {
        return html`<span class="${k}"><i></i>${k[0] === 'u' ? 'Unique ' : ''}${k[1]}★ (${legendCount[k]})</span>`;
      });

      let fullControls = '';
      let gradeChips = '';
      let table = '';
      if (!compact) {
        const count = {};
        state.rows.forEach(function (row) { count[row.c] = (count[row.c] || 0) + 1; });
        const mq = state.msq.trim().toLowerCase();
        const options = Object.keys(count).filter(function (h) { return !mq || h.toLowerCase().indexOf(mq) >= 0; })
          .sort(function (a, b) { return count[b] - count[a] || a.localeCompare(b); })
          .map(function (h) {
            const on = state.contribs.indexOf(h) >= 0;
            return html`<button class="ms-o" type="button" role="option" aria-pressed="${on}" aria-selected="${on}" data-act="${api.ns}toggleContrib" data-handle="${h}"><span class="bx" aria-hidden="true">${on ? '✓' : ''}</span><span>${h}</span><span class="n">${count[h]}</span></button>`;
          });
        const picked = state.contribs.length;
        fullControls = html`<div class="ms">
            <button class="ms-t" type="button" aria-expanded="${state.msOpen}" aria-haspopup="listbox" data-act="${api.ns}toggleMs">${PERSON}<span>${picked ? picked + ' contributor' + (picked > 1 ? 's' : '') : 'Add contributor'}</span><span aria-hidden="true">▾</span></button>
            ${state.msOpen ? html`<div class="ms-d" role="listbox" aria-label="Contributors" aria-multiselectable="true">
              <label class="field"><input type="search" placeholder="Search contributors" aria-label="Search contributors" value="${state.msq}" data-input="${api.ns}msq" autocomplete="off"></label>
              <div class="ms-l">${options}</div>
              <div class="ms-f"><button class="btn btn-quiet" type="button" data-act="${api.ns}clearMs">Clear all</button><span class="fine">${picked ? picked + ' selected' : 'None selected'}</span></div>
            </div>` : ''}
          </div>
          <select class="sel" aria-label="Sort" data-change="${api.ns}sort" value="${state.sort}">
            <option value="tm" ${state.sort === 'tm' ? A.raw('selected') : ''}>Sort: Trust Magnitude</option>
            <option value="grade" ${state.sort === 'grade' ? A.raw('selected') : ''}>Sort: Grade</option>
            <option value="contributor" ${state.sort === 'contributor' ? A.raw('selected') : ''}>Sort: Contributor</option>
          </select>
          <button class="chip" type="button" aria-pressed="${state.grouped}" data-act="${api.ns}toggleGroup" title="Group skills with the same contributor, grade and Trust Magnitude" style="min-height:44px">Grouped</button>`;

        const dist = { S: 0, A: 0, B: 0, C: 0 };
        state.rows.forEach(function (row) { dist[row.g] += 1; });
        const most = Math.max(1, dist.S, dist.A, dist.B, dist.C);
        const chips = [['all', 'All', state.rows.length, 100]].concat(['S', 'A', 'B', 'C'].map(function (g) { return [g, g, dist[g], Math.round(dist[g] / most * 100)]; }));
        gradeChips = html`<div class="dist" role="group" aria-label="Filter by Overall Trust Grade">${chips.map(function (g) {
          return html`<button class="gchip" type="button" aria-pressed="${state.grade === g[0]}" data-act="${api.ns}grade" data-grade="${g[0]}"><i style="height: ${Math.max(4, Math.round(g[3] * 0.22))}px"></i><span>${g[1]}</span><span class="gc">${g[2]}</span></button>`;
        })}</div>`;

        const rows = vis.slice(0, state.shown).map(function (v, i) {
          const row = v.r;
          return html`<div class="tr trl ${rankCls(row)}" role="row">
            <span class="num" role="cell">${i + 1}</span>
            <span class="who" role="cell"><span class="av">${avatarMarkup(row, 28)}</span><a class="c trl-link" href="${A.href('dossier', { id: row.id })}">${row.name}${v.n > 1 ? ' x' + v.n : ''}</a>${contestMark(state, v, 'lbx-rowmark')}</span>
            <span class="c hc" role="cell">${row.c}</span>
            <span class="stz" role="cell"><i></i>${row.lv}★</span>
            <span class="num" role="cell">${row.g}</span>
            <span class="hc ori" role="cell">${row.o ? 'Origin' : ''}</span>
            <span class="num" role="cell" style="text-align:end">${tmOf(state, row).toFixed(1)}</span>
          </div>`;
        });
        const left = vis.length - state.shown;
        table = html`<div class="stack gap-2" style="margin-top:1.5rem">
          <h2 class="h3">Ranked list</h2>
          <div class="tbl" role="table" aria-label="Ranked skills">
            <div class="tr th" role="row"><span role="columnheader">#</span><span role="columnheader">Skill</span><span role="columnheader" class="hc">Contributor</span><span role="columnheader">Stars</span><span role="columnheader">Grade</span><span role="columnheader" class="hc">Origin</span><span role="columnheader" style="text-align:end">TM</span></div>
            ${rows}
          </div>
          ${left > 0 ? html`<div class="fx"><button class="btn btn-ghost" type="button" data-act="${api.ns}more">Show ${Math.min(PAGE, left)} more</button></div>` : ''}
        </div>`;
      }

      return html`<div class="wrap lbx ${compact ? 'cmp' : ''}">${head}
        <div class="ctl">
          <div class="tabs" role="tablist" aria-label="Filter by evidence type">${TYPES.map(function (t) {
            return html`<button role="tab" type="button" aria-selected="${state.tab === t[0]}" data-act="${api.ns}tab" data-tab="${t[0]}">${t[1]}</button>`;
          })}</div>
          <div class="ctl-row">
            <span class="cnt" aria-live="polite"><b>${state.loaded ? list.length : '…'}</b> of ${state.loaded ? state.rows.length : '…'} skills${groupedAway > 0 ? ', ' + groupedAway + ' grouped' : ''}</span>
            <label class="field">${SEARCH}<input type="search" placeholder="Search skills" aria-label="Search skills" value="${state.q}" data-input="${api.ns}q" autocomplete="off"></label>
            ${fullControls}
          </div>
          ${gradeChips}
          <div class="leg" aria-label="Bar colour is star rank">${legend}</div>
        </div>
        <div class="chart">
          <div class="yax" style="height: ${H}px" aria-hidden="true">${ticks.map(function (k) { return html`<b style="bottom: ${k.y}px">${k.l}</b>`; })}</div>
          <div class="scr" data-scroller>
            <div class="plot" style="height: ${H}px">
              ${ticks.map(function (k) { return html`<i class="gl" style="bottom: ${k.y}px"></i>`; })}
              ${bars}
            </div>
          </div>
          ${tip}
        </div>
        ${state.loaded && bars.length === 0 ? html`<p class="small">No skills match these filters.</p>` : ''}
        <div class="otip"><img src="${A.wreath()}" alt="" width="28" height="28" style="width:28px;height:28px;flex:none"><p class="fine"><b style="color:var(--ink-2)">Origin skills</b> are the current highest-merit implementation of a generic skill, chosen automatically. Tied top contenders share Origin. They carry the golden wreath on the avatar.</p></div>
        ${table}
      </div>`;
    }

    function mounted(api) {
      if (window.GaiaChallenges) {
        window.GaiaChallenges.load(A.url('api/v1/'), window.GAIA_VERSION).then(function (result) {
          const contested = window.GaiaChallenges.contestedIndex(result.projection);
          if (Object.keys(contested).length) api.set({ contested: contested });
        }).catch(function () { /* the projection is optional; standing is drawn without it */ });
      }
      // Tooltip: pointer and keyboard focus both raise it; scroll, leave and Escape drop it.
      const el = api.el;
      function showTip(event) {
        const bar = event.target.closest && event.target.closest('[data-bar]');
        if (!bar || !el.contains(bar)) return;
        const chart = bar.closest('.chart');
        const a = bar.getBoundingClientRect();
        const w = chart.getBoundingClientRect();
        const x = Math.round(Math.max(8, Math.min(w.width - 248, a.left - w.left + a.width / 2 - 120)));
        const index = Number(bar.dataset.bar);
        const current = api.state.tip;
        if (current && current.index === index && current.x === x) return;
        api.set({ tip: { x: x, index: index } });
      }
      function hideTip() { if (api.state.tip) api.set({ tip: null }); }
      el.addEventListener('mouseover', showTip);
      el.addEventListener('focusin', showTip);
      el.addEventListener('mouseout', function (event) {
        const bar = event.target.closest && event.target.closest('[data-bar]');
        if (bar && !(event.relatedTarget && bar.contains(event.relatedTarget))) hideTip();
      });
      el.addEventListener('focusout', hideTip);
      el.addEventListener('scroll', hideTip, true);
      document.addEventListener('click', function (event) {
        if (api.state.msOpen && !(event.target.closest && event.target.closest('.ms'))) api.set({ msOpen: false });
      });
      document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && (api.state.msOpen || api.state.tip)) api.set({ msOpen: false, tip: null });
      });
    }

    return {
      load: function () { return A.load('leaderboard'); },
      state: function (data) {
        return { rows: shapeRows(data), updated: data.generatedAt || '', loaded: true, failed: false, tab: 'all', q: '', contribs: [], grade: 'all', sort: 'tm', grouped: true, msOpen: false, msq: '', tip: null, shown: PAGE, contested: null };
      },
      render: render,
      mounted: mounted,
      actions: {
        toYgg: function () { A.setWorld('yggdrasil'); },
        tab: function (api, node) { api.set({ tab: node.dataset.tab, shown: PAGE, tip: null }); },
        grade: function (api, node) { api.set({ grade: node.dataset.grade, shown: PAGE }); },
        toggleMs: function (api) { api.set({ msOpen: !api.state.msOpen }); },
        clearMs: function (api) { api.set({ contribs: [] }); },
        toggleGroup: function (api) { api.set({ grouped: !api.state.grouped }); },
        more: function (api) { api.set({ shown: api.state.shown + PAGE }); },
        toggleContrib: function (api, node) {
          const handle = node.dataset.handle;
          const on = api.state.contribs.indexOf(handle) >= 0;
          api.set({ contribs: on ? api.state.contribs.filter(function (x) { return x !== handle; }) : api.state.contribs.concat(handle), shown: PAGE });
        },
      },
      inputs: {
        q: function (api, node) { api.set({ q: node.value, shown: PAGE }); },
        msq: function (api, node) { api.set({ msq: node.value }); },
        sort: function (api, node) { api.set({ sort: node.value }); },
      },
    };
  });
}());

// The full page at /trust/leaderboard/ is the part on its own.
window.GaiaAtlas.define('leaderboard', {
  parts: { lb: ['leaderboard', {}] },
  render: function (state, api) { return api.parts.lb.render(); },
});
