(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const labels = {all:'All', promoted:'Promoted', demoted:'Demoted', origin:'Origin', named:'Named', evidence:'Evidence', added:'Added', fused:'Fused', trust:'Trust', upstream:'Upstream', other:'Other'};
  let events = [], reports = [], family = 'all', limit = 120, loaded = false;
  const fmt = (date, opts) => new Intl.DateTimeFormat('en', {...opts, timeZone:'UTC'}).format(date);
  const el = (tag, text, cls) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };
  function classify(t) {
    const action = String(t.action || '').toLowerCase();
    if (/origin status set to true/i.test(t.details || '')) return 'origin';
    if (action === 'demote') return 'demoted';
    if (action === 'rank_up' || action === 'ascend') {
      const a = String(t.previousValue ?? '').match(/\d+/), b = String(t.newValue ?? '').match(/\d+/);
      const arrow = String(t.details || '').match(/(\d+)\s*★\s*(?:→|->|to)\s*(\d+)\s*★/i);
      if (a && b && +b[0] < +a[0] || arrow && +arrow[2] < +arrow[1]) return 'demoted';
      return 'promoted';
    }
    if (action === 'name') return 'named';
    if (action === 'evidence' || action.startsWith('evidence_')) return 'evidence';
    if (['propose','add','push','register'].includes(action)) return 'added';
    if (['fuse','bond','suite_ref_set'].includes(action)) return 'fused';
    if (['recalibrate_trust_magnitude','migrate_trust_magnitude'].includes(action)) return 'trust';
    if (action.startsWith('upstream_')) return 'upstream';
    return 'other';
  }
  function addSkill(skill, named) {
    (skill.timeline || []).forEach(t => {
      const raw = t.timestamp || t.date || '', parsed = Date.parse(raw), date = Number.isFinite(parsed) ? new Date(parsed) : null;
      const created = Date.parse(skill.createdAt || '');
      const redacted = named && (!(parseInt(skill.level, 10) > 1) || !date || (Number.isFinite(created) && parsed < created));
      // Suppress details as well as identifiers for pre-named and demoted skills: historical text can contain the handle.
      events.push({id:skill.id, skill:redacted ? 'Classified skill' : (skill.name || skill.id), kind:named ? 'Named skill' : 'Generic skill', contributor:redacted ? '' : (t.contributor || ''), details:redacted ? 'Details withheld for a pre-named or demoted skill.' : String(t.details || '').replace(/\s*\(gaia dev [^)]*\)/g, '').replace(/(?:\/Users\/|\/home\/)[^\s)]+/g, '[local path]'), action:String(t.action || 'change'), family:classify(t), date, raw, redacted});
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
        return {day:d.toISOString().slice(0,10), title:title.textContent.trim(), href:new URL(link.getAttribute('href'), new URL('../meta.html', location.href)).href};
      }).filter(Boolean);
    } catch (_) { /* Reports are optional; the ledger remains available. */ }
  }
  function filtered(ignoreFamily = false) {
    const q = $('search').value.trim().toLowerCase(), month = $('month').value;
    return events.filter(e => (!month || (e.date ? e.date.toISOString().slice(0,7) : 'undated') === month) && (ignoreFamily || family === 'all' || e.family === family) && (!q || [e.skill,e.contributor,e.details,e.action].some(x => x.toLowerCase().includes(q))));
  }
  function markdown(rows) { return '# Gaia changelog\n\n' + rows.map(e => `- ${e.date ? e.date.toISOString() : 'Date unavailable'} · ${e.action.replace(/_/g,' ')} · ${e.skill}${e.contributor ? ' · @'+e.contributor : ''} — ${e.details}`).join('\n') + '\n'; }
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
      main.append(el('strong',e.skill),el('small',' · '+e.kind+' · '+e.action.replace(/_/g,' ')),el('p',e.details));
      if (e.date) { const time=el('time',e.date.toISOString()); time.dateTime=e.date.toISOString(); main.append(time); }
      row.append(kind,main,el('span',e.redacted ? '@[anonymous]' : (e.contributor ? '@'+e.contributor : ''),'event-who')); root.append(row);
    });
    $('status').textContent = rows.length ? `Showing ${Math.min(limit,rows.length).toLocaleString()} of ${rows.length.toLocaleString()} events.` : 'No changes match. Try another search, month or filter.';
    $('more').hidden = rows.length <= limit;
  }
  $('search').addEventListener('input',()=>{limit=120;render();}); $('month').addEventListener('change',()=>{limit=120;render();}); $('more').addEventListener('click',()=>{limit+=120;render();});
  $('copy').addEventListener('click',async()=>{try {await navigator.clipboard.writeText(markdown(filtered())); $('status').textContent='Markdown copied.';} catch (_) {$('status').textContent='Copy unavailable. Use Download .md instead.';}});
  $('download').addEventListener('click',()=>{const url=URL.createObjectURL(new Blob([markdown(filtered())],{type:'text/markdown;charset=utf-8'})); const a=el('a'); a.href=url; a.download='gaia-meta-changelog.md'; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);});
  Promise.all([json('../graph/gaia.json'),json('../graph/named/index.json'),loadReports()]).then(([graph,named])=>{
    if (!Array.isArray(graph.skills) || !named.buckets) throw new Error('Invalid registry data');
    graph.skills.forEach(s=>addSkill(s,false));
    const seen = new Set(); Object.values(named.buckets).flat().concat(named.awaitingClassification || []).forEach(s=>{if (!s || !s.id || seen.has(s.id)) return; seen.add(s.id); addSkill(s,true);});
    events.sort((a,b)=>(b.date ? b.date.getTime() : -Infinity)-(a.date ? a.date.getTime() : -Infinity));
    const months = new Map(); events.forEach(e=>{const k=e.date ? e.date.toISOString().slice(0,7) : 'undated'; months.set(k,(months.get(k)||0)+1);});
    months.forEach((count,k)=>{const option=el('option',`${k === 'undated' ? 'Date unavailable' : fmt(new Date(k+'-01T00:00:00Z'),{month:'long',year:'numeric'})} (${count})`);option.value=k;$('month').append(option);});
    $('stats').textContent=`${events.length.toLocaleString()} events · ${new Set(events.map(e=>e.id)).size.toLocaleString()} skills touched`;
    loaded=true; render();
  }).catch(()=>{$('status').textContent='Registry timelines are unavailable. Please try again later.';});
})();
