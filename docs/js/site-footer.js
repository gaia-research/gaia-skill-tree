/**
 * site-footer.js — single source of truth for the main site footer.
 * Renders into <div id="site-footer-mount"> on every page.
 * Auto-detects root path depth from window.location.
 */
(function () {
  const el = document.getElementById('site-footer-mount');
  if (!el) return;

  // Fallback mirrors docs/js/mounts.js — keep in lockstep. Every top-level
  // docs/ subdirectory that uses site-nav or site-footer must appear here so
  // path-depth math still resolves when mounts.js hasn't loaded yet.
  const MOUNTS = window.GAIA_MOUNTS || [
    'named', 'en', 'badges', 'u', 'samples', 'graph',
    'evidence', 'share', 'trust', 'api', 'codex', 'trending', 'heroes',
    'reports', 'benchmarks',
  ];
  const segs = window.location.pathname.replace(/\/+$/, '').split('/').filter(Boolean);
  const dir = /\.html?$/i.test(segs[segs.length - 1]) ? segs.slice(0, -1) : segs;
  let depth = 0;
  for (let i = 0; i < dir.length; i++) {
    if (MOUNTS.includes(dir[i])) { depth = dir.length - i; break; }
  }
  const r = depth === 0 ? '' : '../'.repeat(depth);

  // The footer the redesign stamped: five plain columns and one closing bar. Group names and
  // links are the live site's own; nothing here is decorative.
  const GROUPS = [
    ['Explore', [['Home', r + 'index.html'], ['Skill Tree', r + 'graph/'], ['Starless', r + 'starless.html'], ['Meta changelog', r + 'changelog/']]],
    ['Registry', [['The Codex', r + 'codex.html'], ['Named skills', r + 'named/'], ['Contributors', r + 'u/'], ['GitHub badges', r + 'badges/']]],
    ['Signals', [['Benchmarks', r + 'benchmarks/'], ['Weekly reports', r + 'reports/'], ['Trending', r + 'trending/'], ['Hall of Heroes', r + 'heroes/']]],
    ['Build', [['Docs home', r + 'en/'], ['Getting started', r + 'en/getting-started.html'], ['CLI reference', r + 'en/cli-reference.html'], ['Push a skill', r + 'index.html#begin'], ['GitHub', 'https://github.com/gaia-research/gaia-skill-tree', true], ['Open issues', 'https://github.com/gaia-research/gaia-skill-tree/issues', true]]],
    ['Gaia', [['About Gaia', r + 'about.html'], ['The Gaia ecosystem', r + 'observatory/'], ['@mbtiongson1', 'https://github.com/mbtiongson1', true, 'foot-handle'], ['Privacy', r + 'privacy.html']]],
  ];

  function make(tag, attrs, children) {
    const node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (key) {
      if (key === 'text') node.textContent = attrs[key];
      else node.setAttribute(key, attrs[key]);
    });
    (children || []).forEach(function (child) { node.appendChild(child); });
    return node;
  }

  const grid = make('div', { class: 'foot-grid' }, GROUPS.map(function (group) {
    return make('div', {}, [
      make('h4', { text: group[0] }),
      make('ul', {}, group[1].map(function (link) {
        const attrs = { href: link[1], text: link[0] };
        if (link[2]) { attrs.target = '_blank'; attrs.rel = 'noopener'; }
        if (link[3]) attrs.class = link[3];
        return make('li', {}, [make('a', attrs)]);
      })),
    ]);
  }));

  const copyLabel = 'Copy page context for agents';
  const copyButton = make('button', { id: 'copyAgentFooterBtn', type: 'button', class: 'foot-copy', 'aria-label': copyLabel, text: 'Copy page for agents' });

  // Pages that load icons.js show an icon while copying; every other page keeps the label.
  function showIcon(id, className) {
    if (typeof window.gaiaIconBase !== 'function') return;
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    const attrs = { class: className, 'aria-hidden': 'true', width: 15, height: 15 };
    Object.keys(attrs).forEach(function (key) { svg.setAttribute(key, attrs[key]); });
    const use = document.createElementNS(ns, 'use');
    use.setAttribute('href', window.gaiaIconBase() + '#' + id);
    svg.appendChild(use);
    copyButton.replaceChildren(svg);
  }

  // The button works here, not in ui.js, because most pages with this footer do not load ui.js.
  copyButton.addEventListener('click', function () {
    if (copyButton.disabled) return;
    const label = Array.from(copyButton.childNodes);
    function restore() { copyButton.replaceChildren.apply(copyButton, label); }
    function laterReset(run) { setTimeout(function () { copyButton.setAttribute('aria-label', copyLabel); run(); }, 1800); }
    copyButton.disabled = true;
    copyButton.style.opacity = '0.5';
    copyButton.setAttribute('aria-label', 'Fetching page context...');
    showIcon('copy', 'ico');
    fetch(r + 'agent.md' + (window.GAIA_VERSION ? '?v=' + window.GAIA_VERSION : ''))
      .then(function (response) {
        if (!response.ok) throw new Error(response.status);
        return response.text();
      })
      .then(function (text) {
        return window.copyToClipboard ? window.copyToClipboard(text) : navigator.clipboard.writeText(text);
      })
      .then(function () {
        showIcon('copy-check', 'ico ico--ok');
        copyButton.style.opacity = '';
        copyButton.setAttribute('aria-label', 'Page context copied successfully!');
        copyButton.classList.add('copied');
        laterReset(function () { restore(); copyButton.classList.remove('copied'); copyButton.disabled = false; });
      })
      .catch(function () {
        restore();
        copyButton.style.opacity = '';
        copyButton.setAttribute('aria-label', 'Failed to copy page context');
        copyButton.disabled = false;
        laterReset(function () {});
      });
  });

  const bar = make('div', { class: 'foot-bar' }, [
    make('span', { class: 'foot-fine' }, [
      document.createTextNode('A Gaia Research project · '),
      make('a', { href: 'https://research.gaiaskilltree.com', target: '_blank', rel: 'noopener', text: 'research.gaiaskilltree.com' }),
    ]),
    copyButton,
  ]);

  el.textContent = '';
  el.appendChild(make('footer', { class: 'foot' }, [
    make('div', { class: 'foot-wrap' }, [make('nav', { 'aria-label': 'Site navigation' }, [grid]), bar]),
  ]));
})();
