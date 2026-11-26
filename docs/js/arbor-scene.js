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
      const mid = (from.x + to.x) / 2;
      const line = svg('path', { d: `M ${from.x} ${from.y} H ${mid} V ${to.y} H ${to.x}`, fill: 'none', class: 'arbor-edge', 'data-relation': edge.relation });
      const title = svg('title', {});
      title.textContent = `${edge.relation}, ${edge.support}`;
      line.append(title);
      map.append(line);
    });
    const nodes = new Map();
    ordered.forEach(subject => {
      const p = positions.get(subject.id);
      const node = svg('circle', { cx: p.x, cy: p.y, r: 7, class: 'arbor-node', tabindex: '0', role: 'button', 'aria-label': `Select ${subject.label}` });
      const title = svg('title', {}); title.textContent = subject.label; node.append(title);
      node.addEventListener('click', () => onSelect(subject.id));
      node.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onSelect(subject.id); } });
      map.append(node); nodes.set(subject.id, node);
    });
    return { select(id) { nodes.forEach((node, key) => node.classList.toggle('is-selected', key === id)); } };
  }
  window.GaiaArborScene = { mount };
}());
