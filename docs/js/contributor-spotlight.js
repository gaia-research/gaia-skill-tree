/* Public contributor spotlight, hydrated on the generated directory. */
(() => {
  'use strict';
  const directory = document.body.classList.contains('profile-directory-page');
  const root = new URL(directory ? '../' : '../../', location.href);
  const make = (tag, text) => { const e = document.createElement(tag); if (text != null) e.textContent = text; return e; };
  if (!directory) {
    const timeline = document.getElementById('profile-timeline-section');
    if (!timeline) return;
    const box = make('section'); box.className = 'tm-history-disclosure';
    box.append(make('h2', 'Trust Magnitude over time'), make('p', 'Trust Magnitude is computed live and is not recorded per event. There is no history to plot; this is not an estimate.'));
    const issue = make('a', 'Snapshot history · issue #1194'); issue.href = 'https://github.com/gaia-research/gaia-skill-tree/issues/1194'; box.append(issue); timeline.after(box);
    return;
  }
  const panel = make('section'); panel.className = 'contributor-spotlight';
  const switcher = make('nav'); switcher.setAttribute('aria-label', 'Contributor views');
  const directoryLink = make('a', 'Directory'); directoryLink.href = '?view=directory';
  const spotlightLink = make('a', 'Spotlight'); spotlightLink.href = '?view=spotlight';
  switcher.append(directoryLink, spotlightLink);
  const content = make('div'); panel.append(switcher, content);
  const first = document.querySelector('body > .profile-section');
  if (!first) return;
  first.before(panel);
  let people = null;
  let loading = false;
  let loadFailed = false;
  const world = () => window.GaiaTreeLens?.getWorld() === 'arbor' ? 'arbor' : 'ygg';
  const params = () => new URL(location.href).searchParams;
  function updateUrl(handle) {
    const url = new URL(location.href); url.searchParams.set('view', 'spotlight');
    if (handle) url.searchParams.set('handle', handle); else url.searchParams.delete('handle');
    history.replaceState(null, '', url);
  }
  function render() {
    const active = params().get('view') === 'spotlight';
    document.body.classList.toggle('spotlight-active', active);
    directoryLink.setAttribute('aria-current', active ? 'false' : 'page');
    spotlightLink.setAttribute('aria-current', active ? 'page' : 'false');
    content.replaceChildren();
    if (!active) return;
    const title = make('h1', 'Contributor Spotlight');
    const status = make('p', 'Loading public contributor records…'); status.setAttribute('role', 'status');
    content.append(title, status);
    if (!people) {
      if (loadFailed) {
        status.textContent = 'Contributor records are unavailable.';
        const retry = make('button', 'Try again'); retry.type = 'button';
        retry.addEventListener('click', () => { loadFailed = false; render(); });
        content.append(retry);
      } else load();
      return;
    }
    if (!people.length) { status.textContent = 'No public contributor records are available.'; return; }
    const requested = (params().get('handle') || '').toLowerCase();
    let selected = people.findIndex(p => p.owner.toLowerCase() === requested);
    if (selected < 0 && !requested) selected = 0;
    status.textContent = selected < 0 ? 'The requested contributor is unavailable. Choose a public contributor below.' : `Contributor ${selected + 1} of ${people.length} · alphabetical order`;
    const label = make('label', 'Choose a contributor'); const select = make('select');
    if (selected < 0) { const placeholder = make('option', 'Select a contributor'); placeholder.value = ''; placeholder.selected = true; placeholder.disabled = true; select.append(placeholder); }
    people.forEach((p, i) => { const option = make('option', '@' + p.owner); option.value = i; option.selected = i === selected; select.append(option); });
    label.append(select); select.addEventListener('change', () => { updateUrl(people[Number(select.value)].owner); render(); content.querySelector('select')?.focus(); });
    if (selected < 0) { content.append(label); return; }
    const person = people[selected];
    const stage = make('div'); stage.className = 'spotlight-stage'; stage.setAttribute('aria-live', 'polite');
    stage.append(make('h2', '@' + person.owner));
    const profile = make('a', 'View contributor profile'); profile.href = new URL('u/' + encodeURIComponent(person.owner) + '/?lens=' + (world() === 'arbor' ? 'arbor' : 'yggdrasil'), root).href;
    stage.append(profile, make('p', world() === 'arbor' ? 'Public skill and behavior records' : 'Public named skill records'));
    const list = make('ul');
    person.skills.forEach(skill => {
      const li = make('li'); const a = make('a', skill.title || skill.name || skill.id);
      const url = new URL('named/report.html', root); url.searchParams.set('id', skill.id); url.searchParams.set('lens', world() === 'arbor' ? 'arbor' : 'yggdrasil'); a.href = url.href;
      li.append(a);
      if (world() === 'ygg') li.append(document.createTextNode(' · ' + skill.level));
      else li.append(document.createTextNode(skill.applicable ? ' · Applicable behavior record' : ' · Behavior unmeasured'));
      list.append(li);
    });
    stage.append(list);
    const controls = make('div'); controls.className = 'spotlight-controls';
    [['Previous contributor', -1], ['Next contributor', 1]].forEach(([text, delta]) => {
      const button = make('button', text); button.type = 'button'; button.addEventListener('click', () => { updateUrl(people[(selected + delta + people.length) % people.length].owner); render(); content.querySelectorAll('.spotlight-controls button')[delta < 0 ? 0 : 1]?.focus(); }); controls.append(button);
    });
    content.append(label, stage, controls);
  }
  async function load() {
    if (loading) return; loading = true;
    try {
      const responses = await Promise.all(['skill-index.json', 'runtime/index.json'].map(path => fetch(new URL('graph/arbor/' + path, root))));
      if (responses.some(response => !response.ok)) throw new Error('unavailable');
      const [index, runtime] = await Promise.all(responses.map(response => response.json()));
      const applicable = new Set(runtime.subjects.filter(subject => subject.applicable).map(subject => subject.id));
      const owners = new Map();
      for (const skill of index.docs) {
        if (!(parseInt(skill.level, 10) >= 2) || !/^[a-z0-9-]+$/i.test(skill.contributor || '')) continue;
        const key = skill.contributor.toLowerCase();
        if (!owners.has(key)) owners.set(key, { owner: skill.contributor, skills: [] });
        owners.get(key).skills.push({ ...skill, applicable: applicable.has(skill.id) });
      }
      people = [...owners.values()].sort((a, b) => a.owner.localeCompare(b.owner));
    } catch (_) {
      loadFailed = true;
    } finally {
      loading = false;
      render();
    }
  }
  window.addEventListener('popstate', render);
  window.GaiaTreeLens?.onChange(render);
  render();
})();
