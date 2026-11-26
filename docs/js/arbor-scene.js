/* Arbor scene: data and layout are separate. Positions are presentation only. */
(function () {
  'use strict';
  const ns = 'http://www.w3.org/2000/svg';
  function svg(name, attrs) {
    const node = document.createElementNS(ns, name);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    return node;
  }
  function mount(root, subjects, edges, onSelect) {
    const map = root.querySelector('.arbor-scene-map');
    const positions = new Map();
    const ordered = subjects.slice().sort((a, b) => a.id.localeCompare(b.id));
    ordered.forEach((subject, i) => {
      const columns = Math.ceil(Math.sqrt(ordered.length * 1.5));
      const rows = Math.ceil(ordered.length / columns);
      positions.set(subject.id, { x: 55 + (i % columns) * 690 / Math.max(1, columns - 1), y: 55 + Math.floor(i / columns) * 410 / Math.max(1, rows - 1) });
    });
    map.replaceChildren();
    edges.forEach(edge => {
      const from = positions.get(edge.pair?.from?.id), to = positions.get(edge.pair?.to?.id);
      if (!from || !to) return;
      const line = svg('line', { x1: from.x, y1: from.y, x2: to.x, y2: to.y, class: 'arbor-edge', 'data-relation': edge.relation });
      const title = svg('title', {});
      title.textContent = `${edge.pair.from.id} ${edge.relation} ${edge.pair.to.id} (${edge.support})`;
      line.append(title);
      map.append(line);
    });
    const nodes = new Map();
    ordered.forEach(subject => {
      const p = positions.get(subject.id);
      const node = svg('rect', { x: p.x - 7, y: p.y - 7, width: 14, height: 14, class: 'arbor-node', tabindex: '0', role: 'button', 'aria-label': `Select ${subject.id}` });
      const title = svg('title', {}); title.textContent = subject.id; node.append(title);
      node.addEventListener('click', () => onSelect(subject.id));
      node.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onSelect(subject.id); } });
      map.append(node); nodes.set(subject.id, node);
    });
    return { select(id) { nodes.forEach((node, key) => node.classList.toggle('is-selected', key === id)); } };
  }
  window.GaiaArborScene = { mount };
}());
