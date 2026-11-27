(function () {
  'use strict';
  const root = document.getElementById('arbor-skills');
  if (!root) return;
  let dataPromise;
  let generation = 0;
  const node = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  // The index's `classified` means mapped to a capability; public standing is separate.
  const isPublic = doc => doc && parseInt(doc.level, 10) >= 2;
  const label = doc => isPublic(doc) ? doc.id : 'Classified subject';
  const link = (text, href) => { const a = node('a', text); a.href = href; return a; };
  const dossierUrl = id => './report.html?lens=arbor&id=' + encodeURIComponent(id);
  function section(parent, title, text) {
    const el = node('section', null, 'arbor-section');
    el.append(node('h2', title));
    if (text) el.append(node('p', text));
    parent.append(el);
    return el;
  }
  function safeUrl(value) {
    try { const url = new URL(value); return ['https:', 'http:'].includes(url.protocol) && !url.username && !url.password ? url.href : null; } catch (_) { return null; }
  }
  function load() {
    if (!dataPromise) dataPromise = Promise.all(['runtime/index.json', 'skill-index.json', 'edges.json'].map(async path => {
      const response = await fetch('../graph/arbor/' + path);
      if (!response.ok) throw new Error('Unavailable');
      return response.json();
    })).then(([runtime, index, graph]) => {
      if (!Array.isArray(runtime.subjects) || !Array.isArray(index.docs) || !Array.isArray(graph.edges)) throw new Error('Invalid data');
      return { subjects: runtime.subjects, docs: index.docs, edges: graph.edges, byId: new Map(index.docs.map(doc => [doc.id, doc])) };
    }).catch(error => { dataPromise = null; throw error; });
    return dataPromise;
  }
  function requestedId() {
    const query = new URLSearchParams(location.search).get('id');
    if (query !== null) return query;
    const match = location.hash.match(/^#explorer\/(.+)$/);
    if (!match) return '';
    try { return decodeURIComponent(match[1]); } catch (_) { return ''; }
  }
  function renderList(data) {
    root.replaceChildren();
    root.append(node('p', 'ARBOR / FIELD INDEX', 'arbor-kicker'), node('h1', 'Skills in relation'), node('p', 'Explore named skills and the behavioral records available for them.', 'arbor-intro'));
    const controls = node('div', null, 'arbor-controls');
    const searchLabel = node('label', 'Search public skills');
    const search = node('input'); search.type = 'search'; search.placeholder = 'Name, contributor or capability'; searchLabel.append(search);
    const filterLabel = node('label', 'Record');
    const filter = node('select');
    [['all', 'All skills'], ['pinned', 'Runtime pin available'], ['relations', 'Declared relations']].forEach(([value, text]) => { const option = node('option', text); option.value = value; filter.append(option); });
    const viewLabel = node('label', 'View');
    const view = node('select');
    [['list', 'All subjects'], ['capability', 'By capability']].forEach(([value, text]) => { const option = node('option', text); option.value = value; view.append(option); });
    viewLabel.append(view);
    filterLabel.append(filter); controls.append(searchLabel, filterLabel, viewLabel); root.append(controls);
    const count = node('p', '', 'arbor-count'); count.setAttribute('aria-live', 'polite');
    const list = node('div', null, 'arbor-list'); root.append(count, list);
    const pinned = new Set(data.subjects.filter(s => s.applicable).map(s => s.id));
    const related = new Set(data.edges.filter(e => e.pairApplicable).flatMap(e => [e.pair?.from?.id, e.pair?.to?.id]));
    function update() {
      const q = search.value.trim().toLowerCase();
      const matches = data.docs.filter(doc => {
        const searchable = isPublic(doc) ? [doc.id, doc.name, doc.description, doc.genericSkillRef, ...(doc.tags || [])].join(' ').toLowerCase() : 'classified subject';
        return searchable.includes(q) && (filter.value === 'all' || (filter.value === 'pinned' ? pinned : related).has(doc.id));
      }).sort((a, b) => label(a).localeCompare(label(b)));
      count.textContent = matches.length + (matches.length === 1 ? ' subject' : ' subjects'); list.replaceChildren();
      if (!matches.length) list.append(node('p', 'No subjects match these filters.'));
      const rowFor = doc => {
        const row = node('article', null, 'arbor-row');
        const heading = node('h2');
        heading.append(isPublic(doc) ? link(label(doc), dossierUrl(doc.id)) : node('span', label(doc)));
        row.append(heading, node('p', isPublic(doc) ? (doc.description || 'No description recorded.') : 'Identity withheld.', 'arbor-description'));
        row.append(node('p', pinned.has(doc.id) ? 'Behavioral pin available' : 'Behavioral profile unmeasured', 'arbor-meta'));
        return row;
      };
      if (view.value !== 'capability') { matches.forEach(doc => list.append(rowFor(doc))); return; }
      // Grouped by the generic capability each public subject implements. No standing is shown.
      const groups = new Map();
      matches.forEach(doc => {
        const key = isPublic(doc) ? (doc.genericSkillRef || 'Unmapped') : 'Classified subjects';
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push(doc);
      });
      [...groups.entries()].sort((a, b) => (a[0] === 'Classified subjects') - (b[0] === 'Classified subjects') || b[1].length - a[1].length || a[0].localeCompare(b[0])).forEach(([key, docs]) => {
        const group = node('div', null, 'arbor-capability'); group.setAttribute('role', 'group');
        const head = node('h2', key); head.className = 'arbor-capability-name'; group.setAttribute('aria-label', key);
        group.append(head, node('p', docs.length + (docs.length === 1 ? ' subject' : ' subjects'), 'arbor-meta'));
        docs.forEach(doc => group.append(rowFor(doc)));
        list.append(group);
      });
    }
    search.addEventListener('input', update); filter.addEventListener('change', update); view.addEventListener('change', update); update();
  }
  async function renderDossier(data, id, current) {
    root.replaceChildren(); root.append(link('← All skills', './?lens=arbor'));
    if (!id) { root.append(node('h1', 'No subject selected'), node('p', 'Choose a skill from the index to open its dossier.')); return; }
    const doc = data.byId.get(id);
    if (!isPublic(doc)) { root.append(node('h1', doc ? 'Classified subject' : 'Subject not found'), node('p', doc ? 'This identity is withheld.' : 'No exact match in the public index.')); return; }
    root.append(node('p', 'ARBOR / DOSSIER', 'arbor-kicker'), node('h1', doc.id), node('p', doc.description || 'No description recorded.', 'arbor-intro'));
    const subject = data.subjects.find(item => item.id === id && item.applicable);
    const profile = section(root, 'Behavioral profile', subject ? 'Loading the applicable runtime record…' : 'No applicable runtime profile is available. Behavior is unmeasured.');
    if (subject) {
      try {
        const path = id.split('/').map(encodeURIComponent).join('/') + '/' + encodeURIComponent(subject.contentSha256) + '.json';
        const response = await fetch('../graph/arbor/runtime/' + path);
        if (!response.ok) throw new Error('Unavailable');
        const record = await response.json();
        if (current !== generation) return;
        profile.replaceChildren(node('h2', 'Behavioral profile'));
        const claims = record.lenses?.claims?.profile?.claims;
        if (Array.isArray(claims) && claims.length) claims.forEach(claim => {
          const item = node('div', null, 'arbor-relation');
          item.append(node('h3', claim.facet || 'Declared claim'));
          if (claim.conditions) item.append(node('p', claim.conditions));
          item.append(node('p', 'Support: ' + (claim.support || 'unmeasured'), 'arbor-meta'));
          profile.append(item);
        });
        else profile.append(node('p', 'No accepted behavioral claims record.'));
        profile.append(node('p', 'Behavioral identity pin: ' + (subject.behavioralSha256 || 'unavailable'), 'arbor-pin'));
        profile.append(node('p', 'Hell-Heaven placement: not issued.'));
      } catch (_) { if (current === generation) profile.append(node('p', 'Runtime record unavailable.')); }
    } else profile.append(node('p', 'Hell-Heaven placement: not issued.'));
    if (current !== generation) return;
    const relations = section(root, 'Declared relationships');
    const edges = data.edges.filter(e => e.pairApplicable && (e.pair?.from?.id === id || e.pair?.to?.id === id));
    if (!edges.length) relations.append(node('p', 'No declared relationships in this projection. Other pairs have not necessarily been evaluated.'));
    if (edges.length && window.GaiaArborScene) {
      const map = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      map.setAttribute('class', 'arbor-scene-map arbor-neighborhood');
      map.setAttribute('viewBox', '0 0 800 520');
      map.setAttribute('role', 'group');
      map.setAttribute('aria-label', 'Declared neighborhood');
      const feedback = node('p', 'The highlighted node is this skill.');
      feedback.setAttribute('role', 'status');
      relations.append(map, feedback);
      const peers = [...new Set(edges.flatMap(edge => [edge.pair.from.id, edge.pair.to.id]))]
        .map(peer => ({ id: peer, label: label(data.byId.get(peer)) }));
      const scene = window.GaiaArborScene.mount(relations, peers, edges, peer => {
        if (peer === id) feedback.textContent = 'This node is the current skill.';
        else if (isPublic(data.byId.get(peer))) location.assign(dossierUrl(peer));
        else feedback.textContent = 'This subject remains classified.';
      });
      scene.select(id);
    }
    edges.forEach(edge => {
      const from = data.byId.get(edge.pair.from.id), to = data.byId.get(edge.pair.to.id);
      const item = node('div', null, 'arbor-relation');
      [from, to].forEach((endpoint, i) => {
        if (i) item.append(document.createTextNode(' ' + edge.relation + ' '));
        item.append(isPublic(endpoint) ? link(label(endpoint), dossierUrl(endpoint.id)) : node('span', 'Classified subject'));
      });
      item.append(node('p', 'Support: ' + (edge.support || 'unmeasured')));
      if (isPublic(from) && isPublic(to) && edge.conditions) item.append(node('p', edge.conditions));
      relations.append(item);
    });
    const sources = section(root, 'Sources and installation');
    let found = false;
    Object.entries(doc.links || {}).forEach(([kind, value]) => {
      const url = safeUrl(value); if (!url) return;
      const a = link(kind === 'github' ? 'Source / installation instructions' : kind, url); a.target = '_blank'; a.rel = 'noopener noreferrer'; sources.append(a, document.createElement('br')); found = true;
    });
    if (!found) sources.append(node('p', 'No public source or installation link recorded.'));
  }
  async function sync() {
    const active = window.GaiaTreeLens?.getWorld() === 'arbor';
    root.hidden = !active;
    const current = ++generation;
    if (!active) return;
    root.replaceChildren(node('p', 'Loading Arbor records…'));
    try {
      const data = await load(); if (current !== generation) return;
      const id = requestedId();
      if (root.dataset.page === 'dossier' || id) await renderDossier(data, id, current);
      else renderList(data);
    } catch (_) { if (current === generation) root.replaceChildren(node('h1', 'Arbor data unavailable'), node('p', 'The records could not be loaded. Please try again later.')); }
  }
  if (root.dataset.page === 'skills') {
    window.GaiaArborHome = {
      select(id) { location.hash = '#explorer/' + encodeURIComponent(id); },
      open() { root.scrollIntoView({ block: 'start' }); }
    };
  }
  window.addEventListener('hashchange', sync);
  window.GaiaTreeLens?.onChange(sync);
  sync();
}());
