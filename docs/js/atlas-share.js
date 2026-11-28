/**
 * atlas-share.js — the share view for one named skill. Ported from the prototype board
 * Share.dc.html.
 *
 * Any element carrying class "plaque__share-btn" and data-skill-id opens it. The card is
 * drawn from the live registry record, so its rank, Trust Magnitude and Origin are the
 * current ones. A skill at one star or below has no named holder and no share view.
 *
 * The card downloads as PNG (drawn to a canvas) or SVG (self-contained). The README panel
 * shows the generated badge from badges/_assets, which begins at two stars.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  if (!A) return;

  /**
   * The public record a share view may draw for this id, or null. Only the id is taken from
   * the caller: level, holder and every other field come from the current registry, so a
   * fabricated or stale object cannot open a card for a withheld skill.
   */
  function resolve(target) {
    const id = typeof target === 'string' ? target : (target && typeof target.id === 'string' ? target.id : '');
    if (!id) return Promise.resolve(null);
    return A.registry().then(function (registry) {
      const current = registry.byId[id];
      return current && !current.redacted && current.lv >= 2 ? current : null;
    }).catch(function () { return null; });
  }
  window.GaiaAtlasShare = { resolve: resolve };
  if (typeof document === 'undefined') return;

  const html = A.html;
  const SITE = 'https://gaiaskilltree.com/';
  const IDLE = 2200;
  const GOLD = 'oklch(0.80 0.115 82';

  let host = null;
  let plate = null;
  let state = null;
  let opener = null;
  let idleTimer = 0;
  let toastTimer = 0;
  let resizer = null;
  let reduced = false;

  function treeImage() { return A.url('assets/world-tree/yggdrasil-backdrop-941.webp'); }

  function tmText(p) { return p.tm == null ? '—' : Number(p.tm).toFixed(2); }

  function toPlate(skill) {
    return {
      id: skill.id, slug: skill.slug, c: skill.c, title: skill.title || '', lv: skill.lv, br: skill.br === 'unique' ? 'unique' : 'suite',
      tm: skill.tm, gr: skill.gr || '', o: !!skill.o, gName: skill.gName || '',
      rank: A.rankName(skill.lv, skill.br), av: A.avatar(skill.c, 400), med: A.medallion(skill.lv, skill.br),
    };
  }

  const ICON = {
    close: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"></path></svg>',
    min: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 12h10" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"></path></svg>',
    copy: '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="5" y="5" width="8" height="8" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.4"></rect><path d="M3 10.5V4a1 1 0 0 1 1-1h6.5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"></path></svg>',
    down: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.5v8M4.5 7 8 10.5 11.5 7M3 13.5h10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"></path></svg>',
    link: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6.5 9.5l3-3M5 7.5 3.6 8.9a2.5 2.5 0 0 0 3.5 3.5L8.5 11M11 8.5l1.4-1.4a2.5 2.5 0 0 0-3.5-3.5L7.5 5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"></path></svg>',
    x: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l10 10M13 3 3 13" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"></path></svg>',
    ig: '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="2.5" y="2.5" width="11" height="11" rx="3" fill="none" stroke="currentColor" stroke-width="1.4"></rect><circle cx="8" cy="8" r="2.6" fill="none" stroke="currentColor" stroke-width="1.4"></circle><circle cx="11.4" cy="4.6" r=".8" fill="currentColor"></circle></svg>',
    brand: '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M32 4 60 32 32 60 4 32Z" fill="none" stroke="currentColor" stroke-width="2.5"></path><text x="32" y="34" font-family="EB Garamond, Georgia, serif" font-weight="600" font-size="28" fill="currentColor" text-anchor="middle" dominant-baseline="central">G</text></svg>',
  };

  function permalink(p) { return SITE + 'u/' + p.c + '/#' + p.id.replace('/', '-'); }
  function badgePath(p) { return 'badges/_assets/' + p.c + '/' + p.slug + '.svg'; }
  function markdown(p) { return '[![Gaia](' + SITE + badgePath(p) + ')](' + SITE + 'u/' + p.c + '/)'; }

  function render() {
    const p = plate;
    const tree = treeImage();
    const generic = p.gName.length > 26 ? p.gName.slice(0, 25).trim() + '…' : p.gName;
    return html`<div class="sh" role="dialog" aria-modal="true" aria-labelledby="sh-title">
      <div class="sh-bg" aria-hidden="true" data-keep><img src="${tree}" alt="" decoding="async"></div>
      <header class="sh-top chrome">
        <span class="brand">${A.raw(ICON.brand)}Gaia Skill Tree</span>
        <button type="button" class="sq" data-share="close" aria-label="Close the share view">${A.raw(ICON.close)}</button>
      </header>

      <div class="sh-stage">
        <h2 id="sh-title" class="sr">Share the /${p.slug} plaque by @${p.c}</h2>
        <div class="og-fit">
          <div class="og" role="img" aria-label="Share card: /${p.slug} by @${p.c}, ${p.rank}, Trust Magnitude ${p.tm == null ? 'not computed' : tmText(p)}">
            <img class="og-tree" src="${tree}" alt="" decoding="async">
            <span class="og-frame" aria-hidden="true"></span>
            <div class="og-crest">
              <span class="ring" aria-hidden="true"></span>
              <img class="ph" src="${p.av}" alt="" decoding="async">
              ${p.o ? html`<img class="wr" src="${A.wreath()}" alt="" decoding="async">` : ''}
              <img class="md" src="${p.med}" alt="" decoding="async">
            </div>
            <div class="og-txt">
              <span class="og-kick">${p.lv >= 4 ? 'Gaia Skill Tree · Hall of Heroes' : 'Gaia Skill Tree · Named skill'}</span>
              <span class="og-rank" data-l="${p.lv}" data-b="${p.br}">${p.rank}</span>
              <p class="og-slug" data-long="${p.slug.length > 13}">/${p.slug}</p>
              ${p.title ? html`<span class="og-title">${p.title}</span>` : ''}
              <span class="og-by">@${p.c}</span>
              <div class="og-stats"><span><em>Trust Magnitude</em><b>${tmText(p)} · Grade ${p.gr || '-'}</b></span>${p.o && generic ? html`<span><em>Origin of</em><b>${generic}</b></span>` : ''}</div>
            </div>
            <div class="og-foot"><span>gaiaskilltree.com/u/${p.c}</span><b>Gaia</b></div>
          </div>
        </div>
      </div>

      ${state.confirm ? html`<div class="confirm chrome" role="group" aria-label="Confirm contributor"><span>Are you <b>@${p.c}</b>?</span><button type="button" class="pill yes" data-share="yes">Yes</button><button type="button" class="pill" data-share="no" aria-label="No, dismiss">No</button></div>` : ''}

      ${state.readme === 'open' ? html`<section class="readme chrome" aria-label="Add the badge to your README">
        <div class="readme-h"><span class="h4">Add to your README.md</span><span class="row gap-1"><button type="button" class="mini" data-share="minimize" aria-label="Minimize">${A.raw(ICON.min)}</button><button type="button" class="mini" data-share="closeReadme" aria-label="Close">${A.raw(ICON.close)}</button></span></div>
        <div class="badge-box"><img src="${A.url(badgePath(p))}" alt="${p.c}/${p.slug} on Gaia" height="28" data-share-badge></div>
        <div class="code"><code>${markdown(p)}</code><button type="button" class="mini" data-share="copyMd" aria-label="Copy the markdown">${A.raw(ICON.copy)}</button></div>
        <p class="fine">This works only in @${p.c}'s repositories: the badge links to their profile.</p>
        <a class="link" href="${A.href('badges')}">Get all your badges →</a>
      </section>` : ''}
      ${state.readme === 'min' ? html`<button type="button" class="pill restore chrome" data-share="restore">README badge</button>` : ''}

      <div class="sh-bar chrome">
        <div class="dl">
          <button type="button" class="sq" data-share="toggleDl" aria-label="Download the card" aria-expanded="${state.dl}" aria-haspopup="dialog">${A.raw(ICON.down)}</button>
          ${state.dl ? html`<div class="pop" role="dialog" aria-label="Choose a download format">
            <span class="fine">1200 × 630 · for social sharing</span>
            <button type="button" data-share="png"><span class="fmt">PNG</span><span class="fine">Recommended</span></button>
            <button type="button" data-share="svg"><span class="fmt">SVG</span><span class="fine">Vector, self-contained</span></button>
          </div>` : ''}
        </div>
        <button type="button" class="sq" data-share="copyLink" aria-label="Copy the link">${A.raw(ICON.link)}</button>
        <button type="button" class="sq" data-share="shareX" aria-label="Share on X">${A.raw(ICON.x)}</button>
        <button type="button" class="sq" data-share="shareIg" aria-label="Save the image and open Instagram">${A.raw(ICON.ig)}</button>
      </div>

      ${state.toast ? html`<div class="toast" role="status">${state.toast}</div>` : ''}
    </div>`;
  }

  function root() { return host && host.firstElementChild; }

  function paint() {
    if (!host) return;
    A.morph(host, render());
    fit();
    const badge = host.querySelector('[data-share-badge]');
    if (badge && !badge.dataset.bound) {
      badge.dataset.bound = '1';
      badge.addEventListener('error', function () {
        const box = badge.parentNode;
        if (box) box.innerHTML = '<span class="fine">The badge for this skill has not been generated yet.</span>';
      });
    }
  }

  function set(patch) {
    Object.keys(patch).forEach(function (key) { state[key] = patch[key]; });
    paint();
  }

  function fit() {
    const frame = host && host.querySelector('.og-fit');
    const card = host && host.querySelector('.og');
    if (frame && card) card.style.transform = 'scale(' + (frame.clientWidth / 1200) + ')';
  }

  // After a short idle the controls fade and only the plaque remains.
  function wake() {
    const el = root();
    if (!el) return;
    el.classList.remove('idle');
    window.clearTimeout(idleTimer);
    idleTimer = window.setTimeout(function () {
      const current = root();
      if (current && state && !state.dl && state.readme !== 'open' && !current.contains(document.activeElement)) current.classList.add('idle');
    }, IDLE);
  }

  function say(text) {
    window.clearTimeout(toastTimer);
    set({ toast: text });
    toastTimer = window.setTimeout(function () { if (state) set({ toast: '' }); }, 3200);
  }

  function copy(text, done) {
    const fail = function () { say('Copying is blocked here. ' + text); };
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function () { say(done); }, fail);
      else fail();
    } catch (error) { fail(); }
  }

  function save(blob, name) {
    try {
      const link = document.createElement('a');
      link.href = URL.createObjectURL(blob);
      link.download = name;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(function () { URL.revokeObjectURL(link.href); }, 4000);
      say('Saved ' + name + '.');
    } catch (error) { say('Downloads are blocked here.'); }
  }

  function loadImage(src) {
    return new Promise(function (resolve, reject) {
      const image = new Image();
      image.crossOrigin = 'anonymous';
      image.onload = function () { resolve(image); };
      image.onerror = reject;
      image.src = src;
    });
  }

  function toDataUrl(src) {
    return fetch(src).then(function (response) {
      if (!response.ok) throw new Error(src + ' ' + response.status);
      return response.blob();
    }).then(function (blob) {
      return new Promise(function (resolve, reject) {
        const reader = new FileReader();
        reader.onload = function () { resolve(reader.result); };
        reader.onerror = reject;
        reader.readAsDataURL(blob);
      });
    });
  }

  function tokens() {
    const style = window.getComputedStyle(root() || document.documentElement);
    const read = function (name) { return style.getPropertyValue(name).trim(); };
    return {
      ink: read('--ink'), ink2: read('--ink-2'), ink3: read('--ink-3'), red: read('--honor-red'), gold: read('--apex-gold'),
      r1: read('--rank-1'), r2: read('--rank-2'), r3: read('--rank-3'), r4: read('--rank-4'), r5: read('--rank-5'),
      r4u: read('--rank-4-unique-ink'), r5u: read('--rank-5-unique-ink'),
      mono: read('--f-hud') || 'monospace', display: read('--f-display') || 'serif', ui: read('--f-ui') || 'sans-serif',
    };
  }

  function rankColor(T, p) {
    if (p.lv <= 3) return [T.ink3, T.r1, T.r2, T.r3][Math.max(0, p.lv)];
    return p.br === 'unique' ? (p.lv >= 5 ? T.r5u : T.r4u) : (p.lv >= 5 ? T.r5 : T.r4);
  }

  function kicker(p) { return p.lv >= 4 ? 'GAIA SKILL TREE · HALL OF HEROES' : 'GAIA SKILL TREE · NAMED SKILL'; }

  /* PNG: the same composition drawn to a 1200 × 630 canvas in the browser. */
  function png() {
    const p = plate;
    const T = tokens();
    const canvas = document.createElement('canvas');
    canvas.width = 1200;
    canvas.height = 630;
    const x = canvas.getContext('2d');
    const fonts = document.fonts && document.fonts.ready ? document.fonts.ready.catch(function () {}) : Promise.resolve();
    const images = [p.av, p.med, A.wreath(), treeImage()].map(function (src) { return loadImage(src).catch(function () { return null; }); });
    return Promise.all([fonts].concat(images)).then(function (all) {
      const av = all[1];
      const md = all[2];
      const wr = all[3];
      const tr = all[4];
      const ground = x.createLinearGradient(0, 0, 1200, 630);
      ground.addColorStop(0, 'oklch(0.19 0.01 75)');
      ground.addColorStop(1, 'oklch(0.13 0.008 75)');
      x.fillStyle = ground;
      x.fillRect(0, 0, 1200, 630);
      if (tr) { x.globalAlpha = 0.14; x.drawImage(tr, 760, -120, 900 * tr.width / tr.height, 900); x.globalAlpha = 1; }
      const glow = x.createRadialGradient(300, 315, 0, 300, 315, 460);
      glow.addColorStop(0, GOLD + ' / .16)');
      glow.addColorStop(1, GOLD + ' / 0)');
      x.fillStyle = glow;
      x.fillRect(0, 0, 1200, 630);
      x.strokeStyle = GOLD + ' / .5)'; x.lineWidth = 1.5; x.strokeRect(24.5, 24.5, 1151, 581);
      x.strokeStyle = GOLD + ' / .16)'; x.lineWidth = 1; x.strokeRect(32.5, 32.5, 1135, 565);
      x.save(); x.beginPath(); x.arc(300, 315, 170, 0, Math.PI * 2); x.clip(); if (av) x.drawImage(av, 130, 145, 340, 340); x.restore();
      x.strokeStyle = GOLD + ' / .6)'; x.lineWidth = 2; x.beginPath(); x.arc(300, 315, 182, 0, Math.PI * 2); x.stroke();
      if (p.o && wr) x.drawImage(wr, 82, 97, 436, 436);
      if (md) x.drawImage(md, 390, 385, 116, 116);
      x.textBaseline = 'alphabetic';
      x.fillStyle = T.ink3; x.font = '18px ' + T.mono; x.fillText(kicker(p), 560, 112);
      x.fillStyle = rankColor(T, p); x.font = '20px ' + T.mono; x.fillText(p.rank, 560, 150);
      let size = 92;
      x.font = 'italic 500 ' + size + 'px ' + T.display;
      while (x.measureText('/' + p.slug).width > 570 && size > 44) { size -= 4; x.font = 'italic 500 ' + size + 'px ' + T.display; }
      x.fillStyle = T.ink; x.fillText('/' + p.slug, 556, 236);
      let y = 236;
      if (p.title) {
        x.fillStyle = T.ink2; x.font = '30px ' + T.display;
        let title = p.title;
        while (x.measureText(title).width > 570 && title.length > 4) title = title.slice(0, -2);
        if (title !== p.title) title = title.trim() + '…';
        y += 50; x.fillText(title, 560, y);
      }
      x.fillStyle = T.red; x.font = '600 28px ' + T.ui; y += 52; x.fillText('@' + p.c, 560, y);
      x.fillStyle = T.ink3; x.font = '15px ' + T.mono; y += 62; x.fillText('TRUST MAGNITUDE', 560, y);
      x.fillStyle = T.ink; x.font = '22px ' + T.mono; x.fillText(tmText(p) + ' · ' + (p.gr || '-'), 560, y + 30);
      x.fillStyle = T.ink3; x.font = '18px ' + T.mono; x.fillText('gaiaskilltree.com/u/' + p.c, 70, 574);
      x.fillStyle = T.gold; x.font = '600 24px ' + T.display; x.textAlign = 'right'; x.fillText('Gaia', 1130, 574);
      return new Promise(function (resolve, reject) {
        canvas.toBlob(function (blob) { if (blob) resolve(blob); else reject(new Error('empty canvas')); }, 'image/png');
      });
    }).then(function (blob) { save(blob, p.c + '-' + p.slug + '.png'); });
  }

  /* SVG: images embedded as data URLs so the file stands alone. */
  function svg() {
    const p = plate;
    const T = tokens();
    const esc = A.esc;
    const sources = [p.av, p.med, A.wreath()].map(function (src) { return toDataUrl(src).catch(function () { return ''; }); });
    return Promise.all(sources).then(function (all) {
      const av = all[0];
      const md = all[1];
      const wr = all[2];
      const text = '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">' +
        '<defs><linearGradient id="bg" x2="1" y2="1"><stop offset="0" stop-color="oklch(0.19 0.01 75)"/><stop offset="1" stop-color="oklch(0.13 0.008 75)"/></linearGradient><clipPath id="cl"><circle cx="300" cy="315" r="170"/></clipPath></defs>' +
        '<rect width="1200" height="630" fill="url(#bg)"/><rect x="24.5" y="24.5" width="1151" height="581" rx="6" fill="none" stroke="' + GOLD + ' / .5)" stroke-width="1.5"/>' +
        (av ? '<image href="' + av + '" x="130" y="145" width="340" height="340" clip-path="url(#cl)" preserveAspectRatio="xMidYMid slice"/>' : '') +
        '<circle cx="300" cy="315" r="182" fill="none" stroke="' + GOLD + ' / .6)" stroke-width="2"/>' +
        (p.o && wr ? '<image href="' + wr + '" x="82" y="97" width="436" height="436"/>' : '') + (md ? '<image href="' + md + '" x="390" y="385" width="116" height="116"/>' : '') +
        '<text x="560" y="112" font-family="' + esc(T.mono) + '" font-size="18" fill="' + T.ink3 + '">' + kicker(p) + '</text>' +
        '<text x="560" y="150" font-family="' + esc(T.mono) + '" font-size="20" fill="' + rankColor(T, p) + '">' + esc(p.rank) + '</text>' +
        '<text x="556" y="236" font-family="' + esc(T.display) + '" font-style="italic" font-size="' + (p.slug.length > 13 ? 66 : 92) + '" fill="' + T.ink + '">/' + esc(p.slug) + '</text>' +
        (p.title ? '<text x="560" y="286" font-family="' + esc(T.display) + '" font-size="30" fill="' + T.ink2 + '">' + esc(p.title.length > 40 ? p.title.slice(0, 39) + '…' : p.title) + '</text>' : '') +
        '<text x="560" y="338" font-family="' + esc(T.ui) + '" font-weight="600" font-size="28" fill="' + T.red + '">@' + esc(p.c) + '</text>' +
        '<text x="560" y="400" font-family="' + esc(T.mono) + '" font-size="15" fill="' + T.ink3 + '">TRUST MAGNITUDE</text>' +
        '<text x="560" y="430" font-family="' + esc(T.mono) + '" font-size="22" fill="' + T.ink + '">' + tmText(p) + ' · ' + esc(p.gr || '-') + '</text>' +
        '<text x="70" y="574" font-family="' + esc(T.mono) + '" font-size="18" fill="' + T.ink3 + '">gaiaskilltree.com/u/' + esc(p.c) + '</text>' +
        '<text x="1130" y="574" text-anchor="end" font-family="' + esc(T.display) + '" font-weight="600" font-size="24" fill="' + T.gold + '">Gaia</text></svg>';
      save(new Blob([text], { type: 'image/svg+xml' }), p.c + '-' + p.slug + '.svg');
    });
  }

  const failed = function () { say('The card could not be drawn here.'); };

  const ACTIONS = {
    close: function () { close(); },
    yes: function () { set({ confirm: false, readme: 'open' }); },
    no: function () { set({ confirm: false }); },
    minimize: function () { set({ readme: 'min' }); },
    closeReadme: function () { set({ readme: 'closed' }); },
    restore: function () { set({ readme: 'open' }); },
    copyMd: function () { copy(markdown(plate), 'Markdown copied. Paste it into your README.'); },
    toggleDl: function () { set({ dl: !state.dl }); },
    png: function () { set({ dl: false }); png().catch(failed); },
    svg: function () { set({ dl: false }); svg().catch(failed); },
    copyLink: function () { copy(permalink(plate), 'Link copied.'); },
    shareX: function () {
      const url = 'https://twitter.com/intent/tweet?text=' + encodeURIComponent('/' + plate.slug + ' · @' + plate.c + ' on Gaia') + '&url=' + encodeURIComponent(permalink(plate));
      window.open(url, '_blank', 'noopener');
    },
    // Instagram takes an image, not a link: save the card, then open the app's site.
    shareIg: function () {
      png().then(function () { say('Card saved. Add it to your Instagram story or post.'); window.open('https://www.instagram.com/', '_blank', 'noopener'); }).catch(failed);
    },
  };

  function focusables() {
    const el = root();
    if (!el) return [];
    return Array.prototype.filter.call(el.querySelectorAll('button, [href], [tabindex]:not([tabindex="-1"])'), function (node) {
      return !node.disabled && node.offsetParent !== null;
    });
  }

  function onKey(event) {
    if (!host) return;
    wake();
    if (event.key === 'Escape') {
      event.preventDefault();
      if (state.dl) set({ dl: false }); else close();
      return;
    }
    if (event.key !== 'Tab') return;
    const list = focusables();
    if (!list.length) return;
    const at = list.indexOf(document.activeElement);
    if (event.shiftKey && at <= 0) { event.preventDefault(); list[list.length - 1].focus(); }
    else if (!event.shiftKey && at === list.length - 1) { event.preventDefault(); list[0].focus(); }
  }

  function onMove(event) {
    wake();
    const el = root();
    const backdrop = el && el.querySelector('.sh-bg');
    if (reduced || !backdrop) return;
    const box = el.getBoundingClientRect();
    const dx = (event.clientX - box.left - box.width / 2) / (box.width / 2);
    const dy = (event.clientY - box.top - box.height / 2) / (box.height / 2);
    backdrop.style.transform = 'translate3d(' + (dx * -25).toFixed(1) + 'px,' + (dy * -25).toFixed(1) + 'px,0)';
  }

  function onClick(event) {
    const node = event.target.closest('[data-share]');
    if (!node || !host.contains(node)) return;
    const action = ACTIONS[node.getAttribute('data-share')];
    if (action) action();
  }

  /** Open the share view for a skill id. Nothing opens unless the registry holds a public record for it. */
  function open(target, from) {
    return resolve(target).then(function (skill) {
      if (skill) show(skill, from);
      return !!skill;
    });
  }

  function show(skill, from) {
    if (host) close();
    plate = toPlate(skill);
    state = { confirm: plate.lv >= 2, readme: 'closed', dl: false, toast: '' };
    opener = from || document.activeElement;
    reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    host = document.createElement('div');
    host.className = 'atlas atlas-share';
    document.body.appendChild(host);
    document.documentElement.classList.add('atlas-share-open');
    host.addEventListener('click', onClick);
    host.addEventListener('pointermove', onMove);
    host.addEventListener('pointerdown', wake);
    document.addEventListener('keydown', onKey);
    paint();
    if (window.ResizeObserver) {
      resizer = new ResizeObserver(fit);
      resizer.observe(host.querySelector('.og-fit'));
    }
    const first = host.querySelector('[data-share="close"]');
    if (first) first.focus();
    wake();
  }

  function close() {
    if (!host) return;
    window.clearTimeout(idleTimer);
    window.clearTimeout(toastTimer);
    if (resizer) { resizer.disconnect(); resizer = null; }
    document.removeEventListener('keydown', onKey);
    host.remove();
    host = null;
    state = null;
    plate = null;
    document.documentElement.classList.remove('atlas-share-open');
    if (opener && opener.focus && document.contains(opener)) opener.focus();
    opener = null;
  }

  document.addEventListener('click', function (event) {
    const button = event.target.closest && event.target.closest('.plaque__share-btn[data-skill-id]');
    if (!button) return;
    event.preventDefault();
    open(button.getAttribute('data-skill-id'), button);
  });

  if (A.onWorld) A.onWorld(function () { close(); });

  window.GaiaAtlasShare = { open: open, close: close, resolve: resolve };
}());
