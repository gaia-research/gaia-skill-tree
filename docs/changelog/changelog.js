(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const labels = {all:'All', promoted:'Promoted', demoted:'Demoted', origin:'Origin', named:'Named', evidence:'Evidence', added:'Added', fused:'Fused', trust:'Trust', upstream:'Upstream', other:'Other'};
  let events = [], reports = [], family = 'all', limit = 120, loaded = false;
  const fmt = (date, opts) => new Intl.DateTimeFormat('en', {...opts, timeZone:'UTC'}).format(date);
  const el = (tag, text, cls) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };
  const rank = value => {
    const match = /^([0-6])\s*★?$/.exec(String(value ?? '').trim());
    return match ? Number(match[1]) : null;
  };
  function rankChange(t) {
    if (!['rank_up', 'demote', 'ascend'].includes(t.action)) return null;
    const before = rank(t.previousValue), after = rank(t.newValue);
    if (before !== null && after !== null) return [before, after];
    // Older calibration events predate the structured fields. Accept only the emitted formats.
    const legacy = /^(?:Calibrated level|Level updated) from ([0-6])★ to ([0-6])★(?:\.|$| per )/i.exec(t.details || '');
    return legacy ? [Number(legacy[1]), Number(legacy[2])] : null;
  }
  function classify(t, change) {
    const action = String(t.action || '');
    if (/^origin status (?:set to true|removed)\b/i.test(t.details || '')) return 'origin';
    if (change && change[0] !== change[1]) return change[0] < change[1] ? 'promoted' : 'demoted';
    if (action === 'demote') return 'demoted';
    if (action === 'rank_up' || action === 'ascend') return 'promoted';
    if (action === 'name') return 'named';
    if (action === 'evidence' || action.startsWith('evidence_')) return 'evidence';
    if (['propose','add','push','register'].includes(action)) return 'added';
    if (['fuse','bond','suite_ref_set'].includes(action)) return 'fused';
    if (['recalibrate_trust_magnitude','migrate_trust_magnitude'].includes(action)) return 'trust';
    if (action.startsWith('upstream_')) return 'upstream';
    return 'other';
  }
  function addSkill(skill, named) {
    if (!Array.isArray(skill.timeline)) return;
    skill.timeline.forEach(t => {
      const parsed = Date.parse(t.timestamp || t.date || '');
      const date = Number.isFinite(parsed) ? new Date(parsed) : null;
      const change = rankChange(t), family = classify(t, change);
      // A currently public name is not evidence it was public at the time of this event.
      // Only display a named identity on a recorded public-to-public transition.
      const publicName = named && date && rank(skill.level) >= 2 &&
        change && change.every(value => value >= 2) &&
        /^[\w-]+\/[\w.-]+$/.test(skill.id);
      events.push({
        key: skill.id, // in-memory dedup/statistics only; never search, render or export this key
        skill: named && !publicName ? 'Classified skill' : String(skill.name || skill.id),
        dossier: publicName ? '../named/report.html?id=' + encodeURIComponent(skill.id) : '',
        kind: named ? (publicName ? 'Named skill' : 'Classified') : 'Generic skill',
        contributor: publicName ? skill.id.split('/')[0] : '',
        family, date,
        summary: named && !publicName ? 'Identity withheld: public standing at this event is not established.' : '',
      });
    });
  }
  async function json(path) { const r = await fetch(path); if (!r.ok) throw new Error(path); return r.json(); }
  async function loadReports() {
    try {
      const r = await fetch('../meta.html'); if (!r.ok) return;
      const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
      reports = Array.from(doc.querySelectorAll('.meta-report-card')).map(card => {
        const date = card.querySelector('.meta-report-date'), title = card.querySelector('.meta-report-title'), link = card.querySelector('a.meta-report-link');
        if (!date || !title || !link) return null;
        const d = new Date(date.textContent.trim());
        if (!Number.isFinite(d.getTime())) return null;
        const href = new URL(link.getAttribute('href'), new URL('../meta.html', location.href));
        const archive = new URL('../meta/reports/', location.href);
        if (href.origin !== archive.origin || !href.pathname.startsWith(archive.pathname)) return null;
        return {day:d.toISOString().slice(0,10), title:title.textContent.trim(), href:href.href};
      }).filter(Boolean);
    } catch (_) { /* Reports are optional; the ledger remains available. */ }
  }
  function filtered(ignoreFamily = false) {
    const q = $('search').value.trim().toLowerCase(), month = $('month').value;
    return events.filter(e => (!month || (e.date ? e.date.toISOString().slice(0,7) : 'undated') === month) && (ignoreFamily || family === 'all' || e.family === family) && (!q || [e.skill,e.contributor,labels[e.family]].some(x => x.toLowerCase().includes(q))));
  }
  const markdownText = value => value.replace(/\s+/g, ' ').replace(/[\\`*_[\]<>]/g, '\\$&');
  function markdown(rows) {
    return '# Gaia changelog\n\n' + rows.map(e => `- ${e.date ? e.date.toISOString() : 'Date unavailable'} · ${labels[e.family]} · ${markdownText(e.skill)}${e.contributor ? ' · @' + markdownText(e.contributor) : ''}`).join('\n') + '\n';
  }
  function render() {
    if (!loaded) return;
    const base = filtered(true), rows = filtered();
    $('families').replaceChildren(...Object.keys(labels).map(key => { const n = el('button', `${labels[key]} ${key === 'all' ? base.length : base.filter(e => e.family === key).length}`); n.type='button'; n.setAttribute('aria-pressed', String(key === family)); n.addEventListener('click', () => { family=key; limit=120; render(); const active = $('families').querySelector('[aria-pressed="true"]'); if (active) active.focus(); }); return n; }));
    const root = $('chronicle'); root.replaceChildren();
    let lastMonth = '', lastDay = '';
    rows.slice(0,limit).forEach(e => {
      const day = e.date ? e.date.toISOString().slice(0,10) : 'undated', month = day.slice(0,7);
      if (month !== lastMonth) { root.append(el('h2',e.date ? fmt(e.date,{month:'long',year:'numeric'}) : 'Date unavailable','month-heading')); lastMonth=month; lastDay=''; }
      if (day !== lastDay) {
        root.append(el('h3', e.date ? fmt(e.date,{weekday:'short',day:'numeric',month:'short',year:'numeric'}) : 'Date unavailable','day-heading'));
        reports.filter(r => r.day === day).forEach(r => { const p=el('p',null,'report-marker'), a=el('a',r.title); a.href=r.href; p.append('Meta report · ',a); root.append(p); }); lastDay=day;
      }
      const row=el('article',null,'event'), kind=el('span',labels[e.family],'event-kind'), main=el('div',null,'event-main');
      if (e.dossier) {
        const link = el('a', e.skill, 'event-dossier');
        const url = new URL(e.dossier, location.href);
        url.searchParams.set('lens', document.documentElement.dataset.world === 'arbor' ? 'arbor' : 'yggdrasil');
        link.href = url.href;
        main.append(link);
      } else main.append(el('strong', e.skill));
      main.append(el('small', ' · ' + e.kind));
      if (e.summary) main.append(el('p', e.summary));
      if (e.date) { const time=el('time',e.date.toISOString()); time.dateTime=e.date.toISOString(); main.append(time); }
      row.append(kind,main,el('span',e.kind === 'Classified' ? '@[anonymous]' : (e.contributor ? '@'+e.contributor : ''),'event-who')); root.append(row);
    });
    $('status').textContent = rows.length ? `Showing ${Math.min(limit,rows.length).toLocaleString()} of ${rows.length.toLocaleString()} events.` : 'No changes match. Try another search, month or filter.';
    $('more').hidden = rows.length <= limit;
  }
  $('search').addEventListener('input',()=>{limit=120;render();}); $('month').addEventListener('change',()=>{limit=120;render();});
  $('more').addEventListener('click', () => {
    const oldLimit = limit;
    limit += 120;
    render();
    const firstNew = $('chronicle').querySelectorAll('.event')[oldLimit];
    if (firstNew) { firstNew.tabIndex = -1; firstNew.focus(); }
  });
  window.addEventListener('gaia:world-change', render);
  $('copy').addEventListener('click',async()=>{try {await navigator.clipboard.writeText(markdown(filtered())); $('status').textContent='Markdown copied.';} catch (_) {$('status').textContent='Copy unavailable. Use Download .md instead.';}});
  $('download').addEventListener('click',()=>{const url=URL.createObjectURL(new Blob([markdown(filtered())],{type:'text/markdown;charset=utf-8'})); const a=el('a'); a.href=url; a.download='gaia-meta-changelog.md'; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);});
  Promise.all([json('../graph/gaia.json'),json('../graph/named/index.json'),loadReports()]).then(([graph,named])=>{
    if (!Array.isArray(graph.skills) || !named.buckets) throw new Error('Invalid registry data');
    graph.skills.forEach(s=>addSkill(s,false));
    const seen = new Set(); Object.values(named.buckets).flat().concat(named.awaitingClassification || []).forEach(s=>{if (!s || !s.id || seen.has(s.id)) return; seen.add(s.id); addSkill(s,true);});
    events.sort((a,b)=>(b.date ? b.date.getTime() : -Infinity)-(a.date ? a.date.getTime() : -Infinity));
    const months = new Map(); events.forEach(e=>{const k=e.date ? e.date.toISOString().slice(0,7) : 'undated'; months.set(k,(months.get(k)||0)+1);});
    months.forEach((count,k)=>{const option=el('option',`${k === 'undated' ? 'Date unavailable' : fmt(new Date(k+'-01T00:00:00Z'),{month:'long',year:'numeric'})} (${count})`);option.value=k;$('month').append(option);});
    $('stats').textContent=`${events.length.toLocaleString()} events · ${new Set(events.map(e=>e.key)).size.toLocaleString()} skills touched`;
    loaded=true;
    $('copy').disabled = $('download').disabled = false;
    render();
  }).catch(()=>{$('status').textContent='Registry timelines are unavailable. Please try again later.';});
})();
