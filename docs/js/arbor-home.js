(function () {
  'use strict';
  const home = document.getElementById('arbor-home');
  const root = home.querySelector('[data-arbor-scene]');
  const select = document.getElementById('arbor-subject');
  const status = document.getElementById('arbor-status');
  const relations = document.getElementById('arbor-relations');
  let loadPromise;
  let scene;
  let chooseSubject;
  let subjects = [];
  const plates = {
    clear: ['assets/skill-tree-redesign/st-redesign-a1-arbor-plate-1600x1200.webp', 'assets/skill-tree-redesign/st-redesign-a1-arbor-plate-900x1200.webp'],
    hell: ['assets/skill-tree-redesign/st-redesign-a1-arbor-plate-hell-1600x1200.webp', 'assets/skill-tree-redesign/st-redesign-a1-arbor-plate-hell-900x1200.webp']
  };
  home.querySelectorAll('button[data-weather]').forEach(button => button.addEventListener('click', () => {
    const weather = button.dataset.weather;
    root.dataset.weather = weather;
    home.querySelectorAll('button[data-weather]').forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    const plate = plates[weather === 'hell' ? 'hell' : 'clear'];
    root.querySelector('source').srcset = plate[1];
    root.querySelector('img').src = plate[0];
  }));
  async function load() {
    if (loadPromise) return loadPromise;
    loadPromise = loadData();
    return loadPromise;
  }
  async function loadData() {
    try {
      const [runtime, index, graph] = await Promise.all(['graph/arbor/runtime/index.json', 'graph/arbor/skill-index.json', 'graph/arbor/edges.json'].map(async url => {
        const response = await fetch(url);
        if (!response.ok) throw new Error('Arbor data unavailable');
        return response.json();
      }));
      if (!Array.isArray(runtime.subjects) || !Array.isArray(index.docs) || !Array.isArray(graph.edges)) throw new Error('Invalid Arbor data');
      const docs = new Map(index.docs.map(item => [item.id, item]));
      // Unknown rank is redacted too: never expose a holder without a verified public rank.
      const publicName = id => {
        const doc = docs.get(id);
        const rank = doc && parseInt(doc.level, 10);
        return rank >= 2 ? id : 'Classified subject';
      };
      subjects = runtime.subjects.filter(item => item.applicable && typeof item.id === 'string').map(item => ({ ...item, label: publicName(item.id) }));
      const ids = new Set(subjects.map(item => item.id));
      const edges = graph.edges.filter(edge => edge.pairApplicable && ids.has(edge.pair?.from?.id) && ids.has(edge.pair?.to?.id));
      select.replaceChildren();
      const placeholder = document.createElement('option'); placeholder.value = ''; placeholder.textContent = 'Choose a subject'; select.append(placeholder);
      subjects.sort((a, b) => a.label.localeCompare(b.label)).forEach((subject, i) => {
        const option = document.createElement('option'); option.value = String(i); option.textContent = subject.label; select.append(option);
      });
      select.disabled = !subjects.length;
      status.textContent = `${index.docs.length} known skills in the index; ${subjects.length} applicable runtime subjects; ${edges.length} declared relationships between those subjects. Unlisted pairs are not evaluated.`;
      scene = window.GaiaArborScene.mount(root, subjects, edges, choose);
      chooseSubject = choose;
      function choose(id) {
        const i = subjects.findIndex(subject => subject.id === id);
        select.value = i < 0 ? '' : String(i); scene.select(id); relations.replaceChildren();
        if (i < 0) return;
        const pin = document.createElement('p');
        pin.textContent = publicName(id) === id
          ? `Behavioral identity pin: ${subjects[i].behavioralSha256 || 'unknown'}. Hell-Heaven placement: no accepted record.`
          : 'Subject identity and pin are withheld. Hell-Heaven placement: no accepted record.';
        relations.append(pin);
        const matches = edges.filter(edge => edge.pair.from.id === id || edge.pair.to.id === id);
        if (!matches.length) { relations.append('No declared relationship for this subject in the current projection. Other pairs may not have been evaluated.'); return; }
        const list = document.createElement('ul');
        matches.forEach(edge => {
          const li = document.createElement('li');
          const from = edge.pair.from.id, to = edge.pair.to.id;
          // Conditions can themselves contain holder identities. Suppress them when either endpoint is classified.
          const safe = publicName(from) === from && publicName(to) === to;
          li.textContent = `${publicName(from)} ${edge.relation} ${publicName(to)} (${edge.support}). ${safe ? edge.conditions || '' : 'Conditions withheld for classified holder.'}`;
          list.append(li);
        });
        relations.append(list);
      }
      select.addEventListener('change', () => choose(select.value === '' ? '' : subjects[Number(select.value)]?.id));
      selectFromHash();
    } catch (error) {
      loadPromise = null;
      status.textContent = 'Arbor data could not be loaded. Please try again later.';
    }
  }
  function selectFromHash() {
    if (!chooseSubject) return;
    const match = window.location.hash.match(/^#explorer\/(.+)$/);
    if (!match) return;
    let id;
    try { id = decodeURIComponent(match[1]); } catch (_) { return; }
    if (subjects.some(subject => subject.id === id)) chooseSubject(id);
    else {
      chooseSubject('');
      relations.textContent = 'This skill is not available as an Arbor runtime subject in the current projection.';
    }
  }
  window.addEventListener('hashchange', selectFromHash);
  window.GaiaArborHome = {
    async select(id) {
      await load();
      if (!chooseSubject) return;
      if (subjects.some(subject => subject.id === id)) chooseSubject(id);
      else {
        chooseSubject('');
        relations.textContent = 'This skill is not available as an Arbor runtime subject in the current projection.';
      }
      if (!home.hidden) { home.scrollIntoView({ block: 'start' }); select.focus(); }
    },
    async open() {
      home.scrollIntoView({ block: 'start' });
      await load();
      if (!home.hidden) {
        if (!select.disabled) select.focus();
        else { status.tabIndex = -1; status.focus(); }
      }
    }
  };
  function sync() {
    const arbor = window.GaiaTreeLens?.getWorld() === 'arbor';
    home.hidden = !arbor;
    if (arbor) { load().then(selectFromHash); }
  }
  sync();
  // After a user-initiated world switch, move focus to the new world's main heading.
  function focusHeading(detail) {
    if (!detail || detail.source !== 'user') return;
    const heading = document.getElementById(detail.world === 'arbor' ? 'arbor-home-title' : 'heroTreeTitle');
    if (!heading) return;
    heading.tabIndex = -1;
    heading.focus({ preventScroll: true });
  }
  if (window.GaiaTreeLens) window.GaiaTreeLens.onChange(function (detail) { sync(); focusHeading(detail); });
}());
