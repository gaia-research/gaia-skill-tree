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
    ['Explore', [['Home', r + 'index.html'], ['Skill Tree', r + 'index.html?field=1'], ['Starless', r + 'starless.html'], ['Meta changelog', r + 'changelog/']]],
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

  const bar = make('div', { class: 'foot-bar' }, [
    make('span', { class: 'foot-fine' }, [
      document.createTextNode('A Gaia Research project · '),
      make('a', { href: 'https://research.gaiaskilltree.com', target: '_blank', rel: 'noopener', text: 'research.gaiaskilltree.com' }),
    ]),
    make('button', { id: 'copyAgentFooterBtn', type: 'button', class: 'foot-copy', 'aria-label': 'Copy page context for agents', text: 'Copy page for agents' }),
  ]);

  el.textContent = '';
  el.appendChild(make('footer', { class: 'foot' }, [
    make('div', { class: 'foot-wrap' }, [make('nav', { 'aria-label': 'Site navigation' }, [grid]), bar]),
  ]));
})();
