/* Adaptive contributor views; generated Yggdrasil directories and profiles remain untouched. */
(() => {
  'use strict';
  const directory = document.body.classList.contains('profile-directory-page');
  const heading = document.querySelector('.profile-main .profile-handle');
  const handle = heading?.textContent.trim();
  if (!directory && !handle) return;
  const root = new URL(directory ? '../' : '../../', location.href);
  const main = document.createElement('main');
  main.className = 'arbor-people';
  const footer = document.getElementById('site-footer-mount');
  document.body.insertBefore(main, footer?.parentNode === document.body ? footer : null);
  const el = (tag, text) => {
    const element = document.createElement(tag);
    if (text != null) element.textContent = text;
    return element;
  };
  function link(text, path) {
    const a = el('a', text), target = new URL(path, root);
    target.searchParams.set('lens', 'arbor');
    a.href = target.href;
    return a;
  }
  const data = async path => {
    const response = await fetch(new URL('graph/arbor/' + path, root));
    if (!response.ok) throw new Error('Arbor projection unavailable');
    return response.json();
  };
  let rendered = false;
  let loading = false;
  async function show() {
    if (window.GaiaTreeLens?.getWorld() !== 'arbor' || rendered || loading) return;
    loading = true;
    main.replaceChildren();
    if (!directory) main.append(link('← All contributors', 'u/'));
    main.append(el('h1', directory ? 'Contributors in Arbor' : '@' + handle));
    main.append(el('p', directory ? 'Find people by contributor or public skill. Profiles show recorded behavior, not standing.' : 'Public skill records in Arbor. This view does not rank behavior.'));
    const status = el('p', 'Loading Arbor records…');
    status.setAttribute('role', 'status');
    main.append(status);
    try {
      const [index, runtime] = await Promise.all([data('skill-index.json'), data('runtime/index.json')]);
      const pinned = new Set(runtime.subjects.filter(subject => subject.applicable).map(subject => subject.id));
      const byOwner = new Map();
      for (const skill of index.docs) {
        const owner = skill.contributor;
        if (!(parseInt(skill.level, 10) >= 2) || !/^[a-z0-9-]+$/i.test(owner || '')) continue;
        const key = owner.toLowerCase();
        if (!byOwner.has(key)) byOwner.set(key, { owner, skills: [] });
        byOwner.get(key).skills.push(skill);
      }
      status.textContent = '';
      if (directory) {
        const label = el('label', 'Search contributors or public skills');
        const input = el('input'); input.type = 'search'; label.append(input);
        const records = el('ul');
        main.append(label, records);
        const people = [...byOwner.values()].sort((a, b) => a.owner.localeCompare(b.owner));
        const render = () => {
          const match = input.value.trim().toLowerCase();
          const selected = people.filter(person => person.owner.toLowerCase().includes(match) || person.skills.some(skill => [skill.id, skill.name, skill.genericSkillRef].join(' ').toLowerCase().includes(match)));
          records.replaceChildren(...selected.map(person => {
            const row = el('li');
            const count = person.skills.filter(skill => pinned.has(skill.id)).length;
            row.append(link('@' + person.owner, 'u/' + encodeURIComponent(person.owner) + '/'), el('p', `${person.skills.length} public skill records · ${count} applicable behavior records`));
            return row;
          }));
          status.textContent = selected.length ? `${selected.length} contributors` : 'No contributors match this search.';
        };
        input.addEventListener('input', render);
        render();
      } else {
        const skills = byOwner.get(handle.toLowerCase())?.skills || [];
        const list = el('ul');
        main.append(el('h2', 'Skill records'), list);
        if (!skills.length) status.textContent = 'No public Arbor skill records for this contributor.';
        skills.sort((a, b) => a.id.localeCompare(b.id)).forEach(skill => {
          const row = el('li');
          const target = 'named/report.html?id=' + encodeURIComponent(skill.id);
          row.append(link(skill.title || skill.name || skill.id, target), el('p', pinned.has(skill.id) ? 'Applicable behavioral record' : 'Behavior unmeasured in this projection.'));
          list.append(row);
        });
      }
      rendered = true;
    } catch (_) {
      status.textContent = 'Arbor contributor records are unavailable.';
      const retry = el('button', 'Try again');
      retry.type = 'button';
      retry.addEventListener('click', show);
      main.append(retry);
    } finally {
      loading = false;
    }
  }
  window.GaiaTreeLens?.onChange(show);
  show();
})();
