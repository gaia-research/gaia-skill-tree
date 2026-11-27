/**
 * atlas-about.js — About: the founder's story. Ported from the prototype board About.dc.html.
 *
 * The page is written copy, with two live parts: the tally of what is on the record today
 * (docs/graph/gaia.json and docs/graph/named/index.json) and the standing of the three
 * named tools it quotes, read from the registry rather than typed in.
 */
(function () {
  'use strict';
  const A = window.GaiaAtlas;
  const html = A.html;
  const raw = A.raw;

  // Their words, from their own sources. The standing shown beside each is read live.
  const NAMES = [
    { id: 'pbakaus/impeccable', h: 'pbakaus', src: 'https://www.paulbakaus.com/about/', srcLabel: 'paulbakaus.com/about', by: 'Paul Bakaus', quote: 'The thread connecting jQuery UI, Chrome DevTools, Google for Creators, and now Impeccable: each time, a technology shift was happening and the tools hadn’t caught up yet.' },
    { id: 'mattpocock/skills', h: 'mattpocock', src: 'https://github.com/mattpocock/skills', srcLabel: 'github.com/mattpocock/skills', by: 'Matt Pocock', quote: 'These skills are my best effort at condensing these fundamentals into repeatable practices, to help you ship the best apps of your career.' },
    { id: 'garrytan/gstack', h: 'garrytan', src: 'https://github.com/garrytan/gstack', srcLabel: 'github.com/garrytan/gstack', by: 'Garry Tan', quote: 'This is my open source software factory. I use it every day. I’m sharing it because these tools should be available to everyone.' },
  ];

  const TRUST = raw("<dl class=\"ab-trust\">\n        <div class=\"ti\"><span class=\"nu\" aria-hidden=\"true\">i.</span><div><dt>Every change is on the record.</dt><dd>A timeline event is written for every rank change, fusion, and evidence update. No silent edits: the build fails if the timeline can’t explain a skill’s rank.</dd></div></div>\n        <div class=\"ti\"><span class=\"nu\" aria-hidden=\"true\">ii.</span><div><dt>The schema is open and forkable.</dt><dd><code>registry/gaia.json</code> is public, with a published JSON schema. If this repo goes dark, anyone can fork and re-host the record.</dd></div></div>\n        <div class=\"ti\"><span class=\"nu\" aria-hidden=\"true\">iii.</span><div><dt>Every name traces back to a commit.</dt><dd>Each origin skill ties a handle to a real commit history. The people on the record have a reason to keep it accurate.</dd></div></div>\n        <div class=\"ti\"><span class=\"nu\" aria-hidden=\"true\">iv.</span><div><dt>Versioned and locked.</dt><dd>Every change ships in a versioned release. CI keeps the three version manifests in lockstep — no untracked edits.</dd></div></div>\n      </dl>");
  const TIMELINE = raw("<ol class=\"ab-tl\">\n        <li><span class=\"yr\">2013–2019</span><div><h3>B.S. Mechanical Engineering, Cum Laude</h3><p class=\"org\">University of the Philippines, Diliman</p><p class=\"bl\">University Scholar. Graduated with honors. Took the licensure exam in 2020 and registered as a Mechanical Engineer with the Philippine PRC.</p></div></li>\n        <li><span class=\"yr\">2020–2022</span><div><h3>CTO, Academic Gateway EdTech</h3><p class=\"org\">Quezon City, Philippines</p><p class=\"bl\">Stood up the EdTech division from zero through the COVID-19 pandemic. Migrated the LMS to the cloud with redundant backups; minimised downtime to 0%. Held pre-pandemic pricing while annual enrolment grew 10×.</p></div></li>\n        <li><span class=\"yr\">2022–2024</span><div><h3>Chief Product Engineer, AG EdTech</h3><p class=\"org\">Virtual Classroom Project</p><p class=\"bl\">Owned the LMS platform integrating Zoom, Google Classroom, EasyLMS, and Wistia. Automated infrastructure for live and async classes; streamlined ops by 60%, cut peak-season cost by 40%.</p></div></li>\n        <li><span class=\"yr\">2025</span><div><h3>SAP Consultant, Apps &amp; Analytics</h3><p class=\"org\">GECO Philippines · ServiceNow</p><p class=\"bl\">ITSM support for tools used by 50K+ sales executives across SAP CRM, Harmony, Gainsight, ONE360. Architected seven internal dashboards that improved SLA response times by up to 80%.</p></div></li>\n        <li><span class=\"yr\">2025–Now</span><div><h3>M.Eng. in Artificial Intelligence</h3><p class=\"org\">University of the Philippines, Diliman</p><p class=\"bl\">Research focus on interpretable ML for systems data. Co-authored an IEEE paper applying Random Forest with SHAP / LIME interpretability to 172K+ national agricultural inventory records (R²=0.916).</p></div></li>\n        <li><span class=\"yr\">May 2026</span><div><h3>Founded Gaia Skill Tree</h3><p class=\"org\">gaiaskilltree.com · the record</p><p class=\"bl\">An evidence-backed atlas of agent capabilities, establishing the permanent public record of verified skills, origin contributors, and progression trails.</p></div></li>\n        <li><span class=\"yr\">Jul 2026</span><div><h3>Founded Gaia Research Organization</h3><p class=\"org\">research.gaiaskilltree.com · the laboratory</p><p class=\"bl\">Established the open laboratory to measure capability costs, token economics, and harness behavior — housing the Skill Tree as its permanent registry.</p></div></li>\n        <li class=\"now\"><span class=\"yr\">Aug 2026</span><div><h3>Launched Skill Heaven</h3><p class=\"org\">gaia-research.github.io/gaia-skill-heaven · the runtime umbrella</p><p class=\"bl\">Released the runtime umbrella housing Skill Zero (clean launcher), on-demand <code>/summon</code>, and the unified skill entropy line. <strong>You’re reading the record.</strong></p></div></li>\n      </ol>");

  function load() {
    return A.registry().then(function (reg) {
      let evidence = 0;
      (reg.graph.skills || []).forEach(function (s) { evidence += (s.evidence || []).length; });
      const handles = Object.keys(reg.named.byContributor || {}).filter(function (h) { return (reg.named.byContributor[h] || []).length > 0; });
      return {
        tally: {
          generics: reg.counts.generics,
          origins: reg.skills.filter(function (s) { return s.o; }).length,
          contributors: handles.length,
          ultimates: reg.skills.filter(function (s) { return s.lv >= 5; }).length,
          evidence: evidence,
        },
        names: NAMES.map(function (n) {
          const s = reg.byId[n.id];
          const shown = s && !s.redacted ? s : null;
          return Object.assign({}, n, {
            rank: shown ? A.rankName(shown.lv, shown.br) : '',
            lv: shown ? shown.lv : 0,
            br: shown && shown.br === 'unique' ? 'unique' : 'suite',
            skill: shown ? (shown.title || '/' + shown.slug) : '',
            dossier: !!shown,
          });
        }),
      };
    });
  }

  function render(state) {
    const t = state.tally;
    return html`<div class="wrap">
      <section class="ab-front" aria-labelledby="ab-name">
        <div>
          <img class="ab-portrait" src="${A.url('assets/mbtiongson1-avatar.jpg')}" alt="Marcus B. Tiongson at an immersive art installation" width="240" height="240" decoding="async">
          <dl class="ab-meta" aria-label="Identity">
            <dt>Plate</dt><dd>I</dd>
            <dt>Role</dt><dd>Founder, Maintainer</dd>
            <dt>GitHub</dt><dd><a href="https://github.com/mbtiongson1" rel="noopener">@mbtiongson1</a></dd>
            <dt>LinkedIn</dt><dd><a href="https://www.linkedin.com/in/marcus-tiongson" rel="noopener">marcus-tiongson</a></dd>
          </dl>
        </div>
        <div>
          <div class="plate"><span class="pl-mark">About Gaia</span><i class="pl-sep"></i><span>Plate I</span><i class="pl-rule"></i></div>
          <h1 class="ab-name" id="ab-name" tabindex="-1">Marcus B. Tiongson</h1>
          <p class="ab-role">Founder &amp; Maintainer of Gaia, the open, evidence-backed atlas of agent capabilities.</p>
          <p class="ab-statement">I built this because skills should be attributed to the people who proved them. Permanently, not just until the repo goes private.</p>
        </div>
      </section>

      <aside class="ab-sec ab-eco-sec" aria-label="Where the ecosystem explainer lives">
        <p class="ab-eco small">This page is the founder’s story. Looking for what the Skill Tree, Research, and Skill Heaven (housing Skill Zero and Skill Hell) each are and how they relate? <a href="https://research.gaiaskilltree.com/about" rel="noopener">Read the ecosystem explainer <span aria-hidden="true">↗</span></a></p>
      </aside>

      <section class="ab-sec" aria-labelledby="ab-record-h">
        <div class="plate"><span class="pl-mark pl-num">II</span><i class="pl-sep"></i><span>On the Record Today</span><i class="pl-rule"></i></div>
        <h2 class="ab-h" id="ab-record-h">A registry, not a marketplace.</h2>
        <dl class="ab-tally" aria-label="What is on the record today">
          <div class="tc"><dt>Generic refs</dt><dd>${t.generics}</dd></div>
          <div class="tc"><dt>Origin skills</dt><dd>${t.origins}</dd></div>
          <div class="tc"><dt>Contributors</dt><dd>${t.contributors}</dd></div>
          <div class="tc"><dt>Ultimates</dt><dd class="apex">${t.ultimates}</dd></div>
          <div class="tc"><dt>Evidence entries</dt><dd>${t.evidence}</dd></div>
        </dl>
        <p class="fine ab-note">Read from <a href="https://github.com/gaia-research/gaia-skill-tree/blob/main/registry/gaia.json" rel="noopener">registry/gaia.json</a> on every build and again when this page opens. Counts grow with the record.</p>
        <div class="ab-prose">
          <p>Gaia is a registry, not a marketplace. A marketplace asks <em>what you can use</em>. A registry asks <em>what’s on the record</em>: who demonstrated a capability first, and the evidence that proves it.</p>
          <p>Attribution is permanent and public, the way an inventor’s name stays on a patent. Everywhere else, skills get shipped and forgotten. Here they don’t.</p>
        </div>
      </section>

      <section class="ab-sec" aria-labelledby="ab-trust-h">
        <div class="plate"><span class="pl-mark pl-num">III</span><i class="pl-sep"></i><span>What Makes It Last</span><i class="pl-rule"></i></div>
        <h2 class="ab-h" id="ab-trust-h">Built so the record outlives the repo.</h2>
        <p class="ab-lede ab-gap">Four guarantees the record makes to anyone reading it.</p>
        ${TRUST}
      </section>

      <section class="ab-sec" aria-labelledby="ab-names-h">
        <div class="plate"><span class="pl-mark pl-num">IV</span><i class="pl-sep"></i><span>Why These Names</span><i class="pl-rule"></i></div>
        <h2 class="ab-h" id="ab-names-h">The tools that taught Gaia what to keep.</h2>
        <p class="lede ab-gap">These developers don’t work on Gaia. Their public tools are part of why it exists. Gaia catalogued each one by evidence, handle attached — their words below, from their own sources.</p>
        <div class="ab-names">${state.names.map(function (n) {
          return html`<article class="ab-ent">
            <div class="ab-card">
              <img class="ab-av" src="${A.avatar(n.h, 112)}" alt="" width="56" height="56" loading="lazy" decoding="async">
              <div class="stack ab-who">
                <a class="ab-handle" href="${A.href('profile', { handle: n.h })}">@${n.h}</a>
                ${n.rank ? html`<span class="hud ab-rank" data-l="${n.lv}" data-b="${n.br}">${n.rank}</span>` : ''}
                ${n.dossier ? html`<a class="small ab-skill" href="${A.href('dossier', { id: n.id })}">${n.skill}</a>` : ''}
                <a class="ab-src" href="${n.src}" rel="noopener">${n.srcLabel} ↗</a>
              </div>
            </div>
            <blockquote class="ab-quote">${n.quote}<cite>— ${n.by}</cite></blockquote>
          </article>`;
        })}</div>
      </section>

      <section class="ab-sec" aria-labelledby="ab-cta-h">
        <div class="ab-contrib">
          <div>
            <div class="plate"><span class="pl-mark pl-num">V</span><i class="pl-sep"></i><span>Put your work on the record</span><i class="pl-rule"></i></div>
            <h2 class="ab-cta-h" id="ab-cta-h">Bring a repo. Earn a <em>name</em>.</h2>
            <p class="lede">Build skills for agents? Point the CLI at your repo, scan, and push. If the evidence holds, you earn a named entry — your handle, in Honor Red.</p>
            <div class="row wrapx ab-actions">
              <a class="btn btn-solid" href="${A.url('index.html#begin')}">Register your repo</a>
              <a class="btn btn-ghost" href="https://github.com/gaia-research/gaia-skill-tree" rel="noopener">View on GitHub</a>
              <a class="btn btn-ghost" href="${A.url('codex.html')}">Read the curation process</a>
            </div>
          </div>
          <figure class="ab-shell" aria-label="Steps to contribute">
            <figcaption>~/your-repo</figcaption>
            <div class="code">${A.copyButton('Copy the commands')}<span class="ln"><span class="c"># install, then point it at your repo</span></span><span class="ln"><span class="p">$</span> gaia init <span class="f">--user</span> &lt;your-handle&gt;</span><span class="ln"><span class="p">$</span> gaia scan</span><span class="ln"><span class="p">$</span> gaia appraise</span><span class="ln"><span class="p">$</span> gaia push   <span class="c"># opens a draft batch for review</span></span></div>
          </figure>
        </div>
      </section>

      <section class="ab-sec" aria-labelledby="ab-tl-h">
        <div class="plate"><span class="pl-mark pl-num">VI</span><i class="pl-sep"></i><span>How I Got Here</span><i class="pl-rule"></i></div>
        <h2 class="ab-h" id="ab-tl-h">A decade across IT, EdTech, and AI.</h2>
        <p class="lede ab-gap">Mechanical engineer by training. Systems architect by trade. Currently reading for an M.Eng. in AI at UP Diliman, building Gaia in the open in between.</p>
        ${TIMELINE}
        <div class="ab-reach" aria-label="Get in touch">
          <span class="hud">Reach me</span>
          <div class="ab-pills">
            <a class="ab-pill" href="https://www.linkedin.com/in/marcus-tiongson" rel="noopener">LinkedIn <span class="ph">marcus-tiongson</span></a>
            <a class="ab-pill" href="https://github.com/mbtiongson1" rel="noopener">GitHub <span class="ph">@mbtiongson1</span></a>
            <a class="ab-pill" href="mailto:marco.tngsn@gmail.com">Email <span class="ph">marco.tngsn@gmail.com</span></a>
          </div>
        </div>
      </section>

      <div class="ab-close"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M12 2l10 10-10 10L2 12z"/></svg><p>The record is open. Read it.</p></div>
    </div>`;
  }

  A.define('about', {
    load: load,
    render: render,
    mounted: function () {
      A.onWorld(function (detail) {
        if (!detail || detail.source !== 'user') return;
        setTimeout(function () { const h = document.getElementById('ab-name'); if (h) h.focus({ preventScroll: true }); }, 0);
      });
    },
  });
}());
