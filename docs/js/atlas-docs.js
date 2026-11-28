/**
 * atlas-docs.js — Docs (/en/): the landing page. Ported from the prototype board Docs.dc.html.
 *
 * The landing lists the documentation pages and filters them by search and by reading mode
 * (Builder or Developer, remembered in localStorage as 'gaia-docs-mode'). The article pages
 * under /en/ are written documents: they share this board's article layout through
 * docs/css/atlas-docs.css and need no view of their own.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;

  const MODE_KEY = 'gaia-docs-mode';
  const LENS = A.raw('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.6"></circle><path d="M16 16l4.5 4.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"></path></svg>');
  const PATH = [
    ['Install', 'curl … | sh', 'Python 3.10 or newer.', 'install'],
    ['Initialise', 'gaia init', 'Your handle, permanently.', 'init'],
    ['Scan', 'gaia scan', 'Finds skills you already hold.', 'scan'],
    ['Propose', 'gaia push', 'Sends structure to canon.', 'push'],
    ['See your tree', 'gaia tree', 'Renders it locally.', 'tree'],
  ];
  // file, group, title, Builder line, Developer line, Developer-only
  const PAGES = [
    ['getting-started.html', 'Start', 'Getting started', 'Install the CLI and scan your repository.', 'Install, initialise, scan and submit for intake.', false],
    ['cli-reference.html', 'Start', 'CLI reference', 'Commands and examples.', 'Commands, flags and options for the CLI.', false],
    ['skill-hierarchy.html', 'Start', 'Skill hierarchy', 'How skills combine and stars are earned.', 'Types, branches and the star ladder.', false],
    ['contributing.html', 'Contribute', 'Contributing', 'Ways to contribute to the registry.', 'Intake and maintainer contribution workflows.', false],
    ['named-skills.html', 'Contribute', 'Named skills and Origin', 'Learn about named skills and attribution.', 'Named implementations and merit-derived Origin.', false],
    ['manual-curation-pipeline.html', 'Contribute', 'Manual curation pipeline', 'Curation workflow.', 'Review, evidence and ingestion workflows.', true],
    ['evidence-classes.html', 'Trust', 'Evidence and trust', 'What counts as evidence.', 'Evidence types and grades.', false],
    ['timeline-audit.html', 'Trust', 'Timeline audit and repair', 'Audit a timeline.', 'Audit and repair rank timelines.', true],
    ['mcp-server.html', 'Integrate', 'MCP server', 'Give your agent access to skills.', 'Skill Heaven summon and integration.', false],
    ['share-bundles.html', 'Integrate', 'Share bundles', 'Share your tree in a file.', 'Bundle format and install flow.', false],
    ['fusion.html', 'Integrate', 'Skill fusion', 'Combine skills you hold.', 'Fusion recipes and local fusion.', false],
    ['faq.html', 'Help', 'FAQ', 'Answers to common questions.', 'Answers linked to relevant documentation.', false],
  ];
  const GROUPS = ['Start', 'Contribute', 'Trust', 'Integrate', 'Help'];

  function render(state) {
    const dev = state.mode === 'developer';
    const q = state.q.trim().toLowerCase();
    const groups = GROUPS.map(function (name) {
      return { name: name, items: PAGES.filter(function (p) {
        return p[1] === name && (dev || !p[5]) && (!q || (p[2] + ' ' + p[3] + ' ' + p[4]).toLowerCase().indexOf(q) >= 0);
      }) };
    }).filter(function (g) { return g.items.length; });
    return html`<div class="wrap dh">
        <div class="stack gap-3">
          <div class="plate"><span class="pl-mark">Docs</span><i class="pl-sep"></i><span>gaiaskilltree.com/en</span><i class="pl-sep"></i><span>${PAGES.length} pages</span><i class="pl-rule"></i></div>
          <h1 class="h1" id="docs-title" tabindex="-1">Build with Gaia</h1>
          <p class="lede">${dev ? 'Reference for the CLI, the registry and the curation pipeline.' : 'Install the CLI, scan your agent repository, and put the skills you already have on the record.'}</p>
          <label class="field dh-search">${LENS}<span class="sr-only">Search the docs</span><input type="search" placeholder="Search the docs" value="${state.q}" data-input="q" autocomplete="off"></label>
        </div>
        <div class="mode">
          <span class="hud">Reading as</span>
          <div class="seg" role="group" aria-label="Documentation mode">
            <button type="button" data-act="mode" data-mode="builder" aria-pressed="${!dev}">Builder</button>
            <button type="button" data-act="mode" data-mode="developer" aria-pressed="${dev}">Developer</button>
          </div>
          <p class="fine mode-note">${dev ? 'Full technical detail, including the curation pipeline and audit tooling.' : 'Plain steps and use cases. Switch to Developer for flags, schemas and the curation pipeline.'}</p>
        </div>
      </div>
      <div class="wrap stack gap-3">
        <h2 class="h3">Start here: five commands, in order</h2>
        <ol class="path">${PATH.map(function (step, i) {
          return html`<li><a href="${A.url('en/getting-started.html')}#${step[3]}"><span class="hud">${i + 1}</span><b>${step[0]}</b><code>${step[1]}</code><span class="fine">${step[2]}</span></a></li>`;
        })}</ol>
      </div>
      <div class="wrap index">
        ${groups.map(function (g) {
          return html`<div data-key="${g.name}">
            <h3>${g.name}</h3>
            <ul>${g.items.map(function (p) { return html`<li><a href="${A.url('en/' + p[0])}"><b>${p[2]}</b><span class="small">${dev ? p[4] : p[3]}</span></a></li>`; })}</ul>
          </div>`;
        })}
        ${groups.length ? '' : html`<p class="small" role="status">No page matches "${state.q.trim()}". Try a command name such as scan or push.</p>`}
      </div>`;
  }

  A.define('docs', {
    state: function () { return { mode: 'builder', q: '' }; },
    render: render,
    mounted: function (api) {
      try {
        const saved = window.localStorage.getItem(MODE_KEY);
        if (saved === 'developer') api.set({ mode: 'developer' });
      } catch (error) { /* storage may be unavailable */ }
    },
    actions: {
      mode: function (api, node) {
        api.set({ mode: node.dataset.mode });
        try { window.localStorage.setItem(MODE_KEY, node.dataset.mode); } catch (error) { /* keep this session usable */ }
      },
    },
    inputs: { q: function (api, node) { api.set({ q: node.value }); } },
  });
}());
