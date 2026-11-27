/**
 * atlas-observatory.js — The Observatory: one house, three rooms.
 * Ported from the prototype board Observatory.dc.html.
 *
 * The page describes the three Gaia sites and links between them. It reads no registry
 * data. Each room keeps its own light; a link into another room takes that room's colour.
 * Nothing is imported across rooms: hyperlinks and sibling lockups only.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;
  const raw = A.raw;

  const GOLD = 'oklch(0.80 0.115 82)';
  const ROOMS = [
    { key: 'tree', name: 'Gaia Skill Tree', host: 'gaiaskilltree.com', link: null, angle: 180, grad: 'lt-tree', c: GOLD, short: 'The record. Skills, evidence, standing.',
      what: 'The record. Every capability, who demonstrated it, and the evidence behind each claim.', detail: 'This room holds more than one Tree. Yggdrasil reads standing; Arbor reads behavior. You are standing in it now.',
      bg: 'oklch(0.14 0.01 70)', light: 'radial-gradient(ellipse 70% 60% at 50% 60%, rgba(227,182,98,.28), transparent 70%)', swatch: ['var(--apex-gold)', GOLD, 'var(--heaven-bone)'] },
    { key: 'res', name: 'Gaia Research', host: 'research.gaiaskilltree.com', link: 'https://research.gaiaskilltree.com/', angle: 300, grad: 'lt-res', c: 'var(--research-blue)', short: 'The laboratory. Benchmarks and methods.',
      what: 'The laboratory. Benchmarks, census and the methods that produce Gaia’s numbers.', detail: 'Results here are measured, version-pinned and dated, then flow into the record through review. The lab decides nothing on the record’s behalf.',
      bg: 'oklch(0.13 0.02 260)', light: 'linear-gradient(180deg, rgba(56,189,248,.28), rgba(236,72,153,.18) 80%)', swatch: ['var(--research-blue)', 'var(--research-pink)', 'oklch(0.18 0.03 262)'] },
    { key: 'hvn', name: 'Gaia Skill Heaven', host: 'Skill Heaven', link: 'https://gaia-research.github.io/gaia-skill-heaven/', angle: 60, grad: 'lt-hvn', c: 'var(--prism-violet)', short: 'The runtime. One skill, summoned when needed.',
      what: 'The runtime. One skill summoned into one session, nothing installed.', detail: 'Its line runs from Skill Zero through Heaven and Hell to Ultra. The same weather Arbor will measure is lived there.',
      bg: 'oklch(0.20 0.004 330)', light: 'linear-gradient(180deg, rgba(165,138,224,.30), rgba(95,194,214,.22) 50%, rgba(224,148,200,.18))', swatch: ['var(--prism-violet)', 'var(--prism-blue)', 'var(--prism-cyan)', 'var(--prism-rose)'] },
  ];

  // Keystone extrusion planes: z in seal units (1 unit = 1% of the seal), k = 0 near the face, 1 at the back.
  function layers(from, to, n) {
    const out = [];
    for (let j = 0; j < n; j++) out.push({ z: +(from + (to - from) * (j + 1) / n).toFixed(2), k: +((j + 1) / n).toFixed(2) });
    return out.reverse();
  }
  const OUTER = layers(0, -22, 11);
  const INNER = layers(-5, -16, 5);
  const LETTER = layers(2, -16, 7);
  const TICKS = [];
  for (let a = 0; a < 360; a += 6) TICKS.push({ a: a, y2: a % 30 === 0 ? 34 : 26 });

  const DEFS = raw('<defs>'
    + '<linearGradient id="lt-tree" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color: var(--apex-gold); stop-opacity: 0"></stop><stop offset=".5" style="stop-color: oklch(0.80 0.115 82); stop-opacity: .85"></stop><stop offset="1" style="stop-color: var(--apex-gold); stop-opacity: .15"></stop></linearGradient>'
    + '<linearGradient id="lt-res" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color: var(--research-blue); stop-opacity: .1"></stop><stop offset=".5" style="stop-color: var(--research-blue); stop-opacity: .8"></stop><stop offset="1" style="stop-color: var(--research-pink); stop-opacity: .7"></stop></linearGradient>'
    + '<linearGradient id="lt-hvn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" style="stop-color: var(--prism-violet); stop-opacity: .2"></stop><stop offset=".35" style="stop-color: var(--prism-blue); stop-opacity: .8"></stop><stop offset=".65" style="stop-color: var(--prism-cyan); stop-opacity: .8"></stop><stop offset="1" style="stop-color: var(--prism-rose); stop-opacity: .5"></stop></linearGradient>'
    + '<radialGradient id="floorglow" cx=".5" cy=".5" r=".5"><stop offset="0" style="stop-color: oklch(0.80 0.115 82); stop-opacity: .12"></stop><stop offset="1" style="stop-color: oklch(0.80 0.115 82); stop-opacity: 0"></stop></radialGradient>'
    + '</defs>');
  const FACE_INNER = raw('<svg viewBox="0 0 100 100"><polygon class="f1" points="23.5,50 50,23.5 50,25.8 25.8,50"></polygon><polygon class="f4" points="25.8,50 50,25.8 50,28.1 28.1,50"></polygon><polygon class="f2" points="50,23.5 76.5,50 74.2,50 50,25.8"></polygon><polygon class="f3" points="50,25.8 74.2,50 71.9,50 50,28.1"></polygon><polygon class="f4" points="76.5,50 50,76.5 50,74.2 74.2,50"></polygon><polygon class="f1" points="74.2,50 50,74.2 50,71.9 71.9,50"></polygon><polygon class="f3" points="50,76.5 23.5,50 25.8,50 50,74.2"></polygon><polygon class="f2" points="50,74.2 25.8,50 28.1,50 50,71.9"></polygon></svg>');
  const FACE_OUTER = raw('<svg viewBox="0 0 100 100"><polygon class="f1" points="2,50 50,2 50,6.6 6.6,50"></polygon><polygon class="f4" points="6.6,50 50,6.6 50,11.2 11.2,50"></polygon><polygon class="f2" points="50,2 98,50 93.4,50 50,6.6"></polygon><polygon class="f3" points="50,6.6 93.4,50 88.8,50 50,11.2"></polygon><polygon class="f4" points="98,50 50,98 50,93.4 93.4,50"></polygon><polygon class="f1" points="93.4,50 50,93.4 50,88.8 88.8,50"></polygon><polygon class="f3" points="50,98 2,50 6.6,50 50,93.4"></polygon><polygon class="f2" points="50,93.4 6.6,50 11.2,50 50,88.8"></polygon><path class="ridge" d="M50 6.6 93.4 50 50 93.4 6.6 50Z"></path></svg>');
  const LETTER_FACE = raw('<svg viewBox="0 0 100 100"><defs><linearGradient id="ks-gfill" x1="0" y1="0" x2="1" y2="1"><stop offset="0" style="stop-color: var(--ks-hi)"></stop><stop offset=".55" style="stop-color: var(--ks-f2)"></stop><stop offset="1" style="stop-color: var(--ks-f3)"></stop></linearGradient></defs><text class="ks-g" x="50" y="65.4" text-anchor="middle" fill="url(#ks-gfill)">G</text></svg>');
  const OUT = raw('<svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3h8v8M13 3L3 13" fill="none" stroke="currentColor" stroke-width="1.5"></path></svg>');

  function render(state) {
    const i = state.i;
    const quiet = state.presence === 'quiet';
    const cur = ROOMS[i];
    return html`<div class="wrap obs">
        <div class="dome-wrap" data-dome>
          <svg class="dome" viewBox="0 0 600 600" role="group" aria-label="The Observatory: three apertures">
            ${DEFS}
            <circle cx="300" cy="300" r="290" fill="url(#floorglow)"></circle>
            <g class="rot" style="transform: rotate(${state.rot}deg)">
              <circle cx="300" cy="300" r="282" fill="none" stroke="var(--line-2)" stroke-width="1"></circle>
              <circle cx="300" cy="300" r="270" fill="none" stroke="var(--line)" stroke-width="1"></circle>
              <circle cx="300" cy="300" r="190" fill="none" stroke="var(--line)" stroke-width="1" stroke-dasharray="2 6"></circle>
              <circle cx="300" cy="300" r="110" fill="none" stroke="var(--line-2)" stroke-width="1"></circle>
              ${TICKS.map(function (t) { return html`<line x1="300" y1="18" x2="300" y2="${t.y2}" stroke="var(--line-2)" stroke-width="1" transform="rotate(${t.a} 300 300)"></line>`; })}
              ${ROOMS.map(function (r, k) {
                return html`<g class="slit" transform="rotate(${r.angle} 300 300)" tabindex="0" role="button" aria-pressed="${k === i}" aria-label="Face ${r.name}" data-act="room" data-room="${k}">
                  <rect x="282" y="34" width="36" height="150" rx="18" fill="url(#${r.grad})" opacity="${k === i ? 1 : 0.55}"></rect>
                  <rect class="slit-rim" x="282" y="34" width="36" height="150" rx="18" fill="none" stroke="var(--line-2)" stroke-width="1"></rect>
                </g>`;
              })}
            </g>
            <path d="M300 556 L292 572 H308 Z" fill="var(--ink-2)"></path>
          </svg>
          <div class="dome-center"><div class="keystone">
            <div class="ks-stage" aria-hidden="true">
              <div class="ks-glow"></div>
              <div class="ks-cast"></div>
              <div class="ks-tilt" data-tilt data-keep><div class="ks-sway">
                ${OUTER.map(function (l) { return html`<div class="ks-pl ks-ext o" style="--z: ${l.z}; --k: ${l.k}"></div>`; })}
                <div class="ks-pl ks-field" style="--z: -16"></div>
                ${INNER.map(function (l) { return html`<div class="ks-pl ks-ext i" style="--z: ${l.z}; --k: ${l.k}"></div>`; })}
                <div class="ks-pl" style="--z: -5">${FACE_INNER}</div>
                ${LETTER.map(function (l) { return html`<div class="ks-pl ks-gx" style="--z: ${l.z}; --k: ${l.k}"><svg viewBox="0 0 100 100"><text class="ks-g" x="50" y="65.4" text-anchor="middle">G</text></svg></div>`; })}
                <div class="ks-pl" style="--z: 2">${LETTER_FACE}</div>
                <div class="ks-pl" style="--z: 0">${FACE_OUTER}</div>
                <div class="ks-pl ks-sheen" style="--z: 2.5"><i></i></div>
              </div></div>
            </div>
            <p class="ks-word">Gaia</p>
            <div class="ks-rule" aria-hidden="true"><i></i><b></b><i></i></div>
          </div></div>
        </div>

        <div class="room" data-key="${cur.key}">
          <div class="plate"><span class="pl-mark">The Observatory</span><i class="pl-sep"></i><span>${cur.host}</span><i class="pl-rule"></i></div>
          <div class="window" style="background: ${cur.bg}">
            <div class="light" style="background: ${cur.light}"></div>
            ${cur.key === 'tree' ? html`<img class="tree" src="${A.url('assets/world-tree/yggdrasil-backdrop-941.webp')}" alt="" aria-hidden="true" width="941" height="1672" decoding="async">` : ''}
            ${quiet && cur.key === 'res' ? html`<img class="fig" src="${A.url('assets/skill-tree-redesign/milim-poster.webp')}" alt="Milim Nova, the Gaia Research mascot, standing small in the laboratory light" height="96" decoding="async">` : ''}
            ${quiet && cur.key === 'hvn' ? (state.motion
              ? html`<video class="fig" data-key="lucy-rest" src="${A.url('assets/skill-tree-redesign/lucy-zero-rest.webm')}" poster="${A.url('assets/skill-tree-redesign/lucy-zero-rest-poster.webp')}" height="96" autoplay loop muted playsinline aria-label="Lucy, the Skill Heaven persona, seated at rest"></video>`
              : html`<img class="fig" src="${A.url('assets/skill-tree-redesign/lucy-zero-rest-poster.webp')}" alt="Lucy, the Skill Heaven persona, seated at rest" height="96" decoding="async">`) : ''}
            <div class="floor"></div>
          </div>
          <div class="swatch" aria-hidden="true">${cur.swatch.map(function (c) { return html`<i style="background: ${c}"></i>`; })}</div>
          <h1 class="h2 room-name" id="observatory-title" tabindex="-1">${cur.name}</h1>
          <p class="lede room-what">${cur.what}</p>
          <p class="small">${cur.detail}</p>
          ${cur.link
            ? html`<a class="bridge" style="--room-c: ${cur.c}" href="${cur.link}" rel="noopener">${cur.host} ${OUT}</a>`
            : html`<a class="bridge" style="--room-c: ${cur.c}" href="${A.href('home')}">${cur.host}, the room you are in</a>`}
        </div>
      </div>

      <div class="wrap">
        <div class="rooms-list" role="group" aria-label="Choose a room">${ROOMS.map(function (r, k) {
          return html`<button type="button" data-act="room" data-room="${k}" aria-pressed="${k === i}" style="--room-c: ${r.c}">
            <span class="hud">${r.host}</span>
            <span class="h3 room-tab">${r.name}</span>
            <span class="small">${r.short}</span>
          </button>`;
        })}</div>
        <div class="row gap-3 wrapx obs-foot">
          <p class="fine obs-note">Each room keeps its own light. A link into another room takes that room's colour. Nothing is imported across rooms: hyperlinks and sibling lockups only.</p>
          <div class="row gap-2"><span class="hud">Character presence</span><div class="seg" role="group" aria-label="Character presence"><button type="button" data-act="presence" data-presence="quiet" aria-pressed="${quiet}">Quiet</button><button type="button" data-act="presence" data-presence="off" aria-pressed="${!quiet}">Off</button></div></div>
        </div>
      </div>`;
  }

  function face(api, k) {
    // Rotate the dome so the chosen aperture faces the viewer (the pointer at the bottom).
    const target = 180 - ROOMS[k].angle;
    const delta = ((target - api.state.rot) % 360 + 540) % 360 - 180;
    api.set({ i: k, rot: api.state.rot + delta });
  }

  A.define('observatory', {
    // motion: Lucy at rest plays (R3, a 24 s loop) once the browser says motion is welcome; the
    // built page and reduced motion show her poster.
    state: function () { return { i: 0, rot: 0, presence: 'quiet', motion: false }; },
    render: render,
    mounted: function (api) {
      api.el.addEventListener('keydown', function (event) {
        const slit = event.target.closest && event.target.closest('.slit[data-room]');
        if (!slit || (event.key !== 'Enter' && event.key !== ' ')) return;
        event.preventDefault();
        face(api, +slit.getAttribute('data-room'));
      });
      // The keystone follows the pointer on desktop only; reduced motion keeps it still.
      const fine = window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches;
      const still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (!still) api.set({ motion: true });
      const wrap = api.el.querySelector('[data-dome]');
      const tilt = api.el.querySelector('[data-tilt]');
      if (!fine || still || !wrap || !tilt) return;
      let frame = 0;
      wrap.addEventListener('pointermove', function (event) {
        const box = wrap.getBoundingClientRect();
        const x = Math.max(-1, Math.min(1, (event.clientX - box.left - box.width / 2) / (box.width / 2)));
        const y = Math.max(-1, Math.min(1, (event.clientY - box.top - box.height / 2) / (box.height / 2)));
        if (frame) return;
        frame = requestAnimationFrame(function () {
          frame = 0;
          tilt.style.transform = 'rotateY(' + (x * 10).toFixed(2) + 'deg) rotateX(' + (-y * 8).toFixed(2) + 'deg)';
        });
      });
      wrap.addEventListener('pointerleave', function () { tilt.style.transform = ''; });
    },
    actions: {
      room: function (api, node) { face(api, +node.getAttribute('data-room')); },
      presence: function (api, node) { api.set({ presence: node.dataset.presence }); },
    },
  });
}());
