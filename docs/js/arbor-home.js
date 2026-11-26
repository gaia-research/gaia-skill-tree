(function () {
  'use strict';
  const home = document.getElementById('arbor-home');
  const root = home.querySelector('[data-arbor-scene]');
  const select = document.getElementById('arbor-subject');
  const status = document.getElementById('arbor-status');
  const relations = document.getElementById('arbor-relations');
  let loaded = false;
  const plates = {
    clear: ['assets/skill-tree-redesign/st-redesign-a1-arbor-plate-1600x1200.webp', 'assets/skill-tree-redesign/st-redesign-a1-arbor-plate-900x1200.webp'],
    hell: ['assets/skill-tree-redesign/st-redesign-a1-arbor-plate-hell-1600x1200.webp', 'assets/skill-tree-redesign/st-redesign-a1-arbor-plate-hell-900x1200.webp']
  };
  home.querySelectorAll('[data-weather]').forEach(button => {
    if (button.tagName !== 'BUTTON') return;
    button.addEventListener('click', () => {
      const weather = button.dataset.weather;
      root.dataset.weather = weather;
      home.querySelectorAll('button[data-weather]').forEach(item => item.setAttribute('aria-pressed', String(item === button)));
      const plate = plates[weather === 'hell' ? 'hell' : 'clear'];
      root.querySelector('source').srcset = plate[1];
      root.querySelector('img').src = plate[0];
    });
  });
  async function load() {
    if (loaded) return;
    loaded = true;
    try {
      const results = await Promise.all(['graph/arbor/runtime/index.json', 'graph/arbor/skill-index.json', 'graph/arbor/edges.json'].map(async url => {
        const response = await fetch(url);
        if (!response.ok) throw new Error('Arbor data unavailable');
        return response.json();
      }));
      const [runtime, index, graph] = results;
      if (!Array.isArray(runtime.subjects) || !Array.isArray(index.docs) || !Array.isArray(graph.edges)) throw new Error('Invalid Arbor data');
      const subjects = runtime.subjects.filter(item => item.applicable && typeof item.id === 'string');
      const names = new Map(index.docs.map(item => [item.id, item.name]));
      const edges = graph.edges.filter(edge => edge.pairApplicable && edge.pair?.from?.id && edge.pair?.to?.id);
      select.replaceChildren();
      const placeholder = document.createElement('option'); placeholder.value = ''; placeholder.textContent = 'Choose a subject'; select.append(placeholder);
      subjects.sort((a, b) => a.id.localeCompare(b.id)).forEach(subject => {
        const option = document.createElement('option'); option.value = subject.id; option.textContent = `${names.get(subject.id) || subject.id} (${subject.id})`; select.append(option);
      });
      select.disabled = !subjects.length;
      status.textContent = subjects.length ? `${subjects.length} applicable runtime subjects. ${edges.length} declared relationships. ${graph.coverage?.absenceMeaning === 'not-evaluated' ? 'Other pairs are not evaluated.' : 'Coverage is unknown.'}` : 'No applicable runtime subjects are available.';
      const scene = window.GaiaArborScene.mount(root, subjects, edges, choose);
      function choose(id) {
        select.value = id; scene.select(id); relations.replaceChildren();
        const matches = edges.filter(edge => edge.pair.from.id === id || edge.pair.to.id === id);
        if (!matches.length) { relations.textContent = 'No declared relationship for this subject in the current projection. Other relationships may not have been evaluated.'; return; }
        const list = document.createElement('ul');
        matches.forEach(edge => { const li = document.createElement('li'); li.textContent = `${edge.pair.from.id} ${edge.relation} ${edge.pair.to.id} (${edge.support}). ${edge.conditions || ''}`; list.append(li); });
        relations.append(list);
      }
      select.addEventListener('change', () => { if (select.value) choose(select.value); else { scene.select(''); relations.replaceChildren(); } });
    } catch (error) { status.textContent = 'Arbor data could not be loaded. Please try again later.'; }
  }
  function sync() {
    const arbor = window.GaiaTreeLens?.getWorld() === 'arbor';
    home.hidden = !arbor;
    if (arbor) load();
  }
  sync();
  if (window.GaiaTreeLens) window.GaiaTreeLens.onChange(sync);
}());
