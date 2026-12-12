(function(){
  var LEVEL_META_SE = null;
  var TYPE_SYMBOL = null;
  var lastActiveElement = null;
  var lastOpenerId = null; // skill id the Explorer was opened for; finds the tile again after a re-render
  // True only when this page session pushed an Explorer history entry; a deep link opened directly has none.
  var explorerPushed = false;
  var explorerGeneration = 0;
  var _currentNs = null; // tracks the skill open in the explorer

  // ── Yggdrasil II PR3b — READ emitted branch, don't recompute ──────
  // _seBranchOf reads the emitted entry.branch (index.json) via the shared
  // GaiaSemantics.branchOf seam; when the field is absent the seam returns the
  // neutral 'standard' default (it guesses nothing from type). All branch-keyed
  // color/glyph logic in this IIFE routes through here so nothing re-derives.
  var SE_UNIQUE = 'unique';
  var SE_SUITE = 'suite';
  function _seBranchOf(entry) {
    if (window.GaiaSemantics && typeof window.GaiaSemantics.branchOf === 'function') {
      return window.GaiaSemantics.branchOf(entry);
    }
    return 'standard';
  }
  // Rank number off a level like "5★" / 5 / "5" → 0..6.
  function _seRankNum(level) {
    var n = parseInt(String(level == null ? '' : level).replace(/\D+/g, ''), 10);
    return isNaN(n) ? 0 : Math.max(0, Math.min(6, n));
  }
  // Unique-branch color token STEM for a rank. The Unique branch forks the same
  // way the Suite branch does — 4★ Unique (violet) → 5★ Unique Ultimate
  // (burnished copper) → 6★ Unique Impossible (ember copper) — so a 5★ skill
  // must NOT render in the 4★ violet. Ranks below 4 fall back to the entry rung.
  function _seUniqueStem(rank) {
    var n = _seRankNum(rank);
    if (n >= 6) return '--rank-6-unique';
    if (n === 5) return '--rank-5-unique';
    return '--rank-4-unique';
  }
  // Branch → dot/slug color token. Apex (6★) is white regardless of branch.
  // `level` is the skill's rank; the Unique branch reads its own ladder rung.
  function _seBranchColor(branch, isApex, level) {
    if (isApex) return '#ffffff';
    if (branch === SE_UNIQUE) return 'var(' + _seUniqueStem(level) + ')';
    if (branch === SE_SUITE) return 'var(--apex-gold)';
    return 'var(--tier-basic)';
  }
  function _seRankWordOf(entry) {
    if (window.GaiaSemantics && typeof window.GaiaSemantics.rankWordOf === 'function') {
      return window.GaiaSemantics.rankWordOf(entry);
    }
    return '';
  }

  function _initMeta(meta) {
    if (!meta) return;
    var lc = meta.levelColors || {};
    var ll = meta.levelLabels || {};
    LEVEL_META_SE = {};
    Object.keys(lc).forEach(function(k) {
      if (k === '0★' || k === '1★') return; // explorer only shows 2★+
      LEVEL_META_SE[k] = { name: ll[k] || k, color: lc[k].hex, bg: lc[k].bg, border: lc[k].border };
    });
    TYPE_SYMBOL = meta.typeSymbols || { basic:'○', extra:'◇', unique:'◉', ultimate:'◆' };
  }

  var REPO_SLUG = (function(){
    var m = location.hostname.match(/^(.+)\.github\.io$/);
    if (m) return m[1] + '/gaia-skill-tree';
    return 'gaia-research/gaia-skill-tree';
  })();

  function esc(v) {
    return String(v == null ? '':''+v)
      .replace(/\\/g,'\\\\').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }

  // Link targets that come from data (registry links, upstream README markdown)
  // keep http(s), mailto, relative and fragment forms; any other scheme
  // (javascript:, data:, vbscript:) returns '' so the caller drops the link.
  // Same scheme rule as A.url in docs/js/atlas-core.js.
  function safeHref(href) {
    var text = String(href == null ? '' : href);
    var probe = text.replace(/[\u0000-\u0020\u007f]+/g, '');
    if (/^[a-z][a-z0-9+.-]*:/i.test(probe) && !/^(https?|mailto):/i.test(probe)) return '';
    return text;
  }

  // Format a number as k (e.g. 60300 → "60.3k")
  function _fmtK(n) {
    var num = parseFloat(n);
    if (isNaN(num)) return String(n);
    if (num >= 1000) return (num / 1000).toFixed(1).replace(/\.0$/, '') + 'k';
    return String(num);
  }

  // Hint which metric fields a curator should add to make a row scoreable.
  var _DRIVER_HINTS = {
    'github-stars-own':     'stars (and skillCountInRepo)',
    'proxy-containment':    'externalStars (≥10000)',
    'verifier-attestation': 'verifiers',
    'benchmark-result':     'base score × lane',
    'arxiv':                'citations',
    'peer-review':          'reviewers',
    'repo-own':             'commits + contributors',
    'self-attestation':     '(self-attestation has flat 10 — no fields needed)',
    'social-signal':        'views (≥1000)',
    'fusion-recipe':        'origins (or gradedOriginCount)',
  };
  function _missingDriversHint(t) { return _DRIVER_HINTS[t] || 'metric fields'; }

  // ── N-11 Research-product CTA (shared helper, Rimuru-Blue bridge) ─────────
  // The skill-fuse TOOL affordance, rendered near the DAG on suite/fusion
  // skills. `/fuse` composes your OWN fusion from origin skills — a generative
  // command, not a "reconstruct this suite" button. The skill name links to
  // its repo; a copyable install command sits below (same .se-copy-btn pattern
  // as the Install block — wire it wherever this is mounted). Uses
  // var(--tier-basic), the Rimuru-Blue cross-brand bridge token (E5). No hex.
  // ctaLabel: optional override for the lead text.
  function _researchProductCta(ctaLabel) {
    var lead = ctaLabel || 'create your own path';
    var repoUrl = 'https://github.com/gaia-research/gaia-skill-tree/blob/main/.agents/skills/skill-fuse/SKILL.md';
    var installCmd = 'gaia install gaia-research/fuse';
    return '<div class="se-research-cta" style="' +
        'margin-top:1rem;padding:.65rem .9rem;' +
        'border:1px solid rgba(var(--tier-basic-rgb,56,189,248),.25);' +
        'border-radius:8px;' +
        'background:rgba(var(--tier-basic-rgb,56,189,248),.06);' +
        'display:flex;flex-direction:column;gap:.5rem;' +
      '">' +
      '<div style="color:var(--tier-basic);font-size:.75rem;font-weight:600;">' +
        'Use <a href="' + repoUrl + '" target="_blank" rel="noopener"' +
          ' style="color:var(--tier-basic);font-weight:800;text-decoration:none;font-family:var(--font-mono);"' +
          ' title="Open the skill-fuse skill on GitHub">/fuse</a> to ' + esc(lead) +
      '</div>' +
      '<div style="display:flex;align-items:center;gap:.4rem;">' +
        '<code style="color:var(--tier-basic);opacity:.85;font-size:.72rem;' +
            'font-family:var(--font-mono);white-space:nowrap;overflow:auto;">' +
          '$ ' + esc(installCmd) +
        '</code>' +
        '<button class="se-copy-btn" title="Copy to clipboard" aria-label="Copy to clipboard"' +
          ' data-cmd="' + esc(installCmd) + '">' + COPY_ICON() + '</button>' +
      '</div>' +
    '</div>';
  }

  // ── Yggdrasil III Fusion Score strip ──────────────────────────────────────
  // A ledger row, not a plaque: neutral tokens only, no grade color, no
  // medallion, no star glyph. The trust notch above it is the graded surface;
  // this one must never be mistaken for a second grade.
  //
  // Every number here is READ from the generated projection. The formula lives
  // in src/gaia_cli/fusionScore.py and nowhere else — if this file ever starts
  // computing a score, tests/test_fusion_score.py fails on purpose.
  function _renderFusionStrip(ns) {
    if (!ns) return '';
    var fs = ns.fusionScore;
    if (fs == null || fs === '') return '';
    var value = Number(fs);
    if (!isFinite(value) || value <= 0) return '';

    var bd = ns.fusionBreakdown || {};
    var direct = bd.directCount || 0;
    var transitive = bd.transitiveCount || 0;
    var depth = bd.maxDepth || 0;
    var nested = bd.nestedSuiteCount || 0;
    var version = ns.fusionScoreVersion || '';
    var display = value % 1 === 0 ? String(Math.round(value)) : value.toFixed(2);

    var tip = [
      'Fusion Score ' + display + (version ? '  (' + version + ')' : ''),
      'How much distinct structure this capability composes.',
      '',
      'WHY THE NUMBERS MOVED',
      'Under Yggdrasil II a fusion-recipe row added its structure straight into',
      'Trust Magnitude, so a large suite carried a large TM. Yggdrasil III fixed',
      'that row at 0 TM — which is why TM fell for suites and fusions even though',
      'no evidence, star, or rank was touched. The structure did not vanish: it is',
      'reported here instead, as its own reading.',
      '',
      'So this is not a second trust number, and not new credit. It is the part of',
      'the old TM that was never evidence in the first place.',
      '',
      'Distinct structural nodes: ' + transitive + ' (' + direct + ' direct)',
      'Deepest level walked: ' + depth,
      'Nested suites in the closure: ' + nested,
      '',
      'Structural reading only. Not an Evidence Type, not a Trust Grade input,',
      'not a Trust Magnitude multiplier. It gates no rank.',
      'Resolved from canonical prerequisites and suite components.',
      'Evidence, stars, and Trust Magnitude are not inputs.'
    ].join('\n');

    function cell(label, val) {
      return '<span class="se-fs-cell">' +
        '<span class="se-fs-cell-label">' + esc(label) + '</span>' +
        '<span class="se-fs-cell-value">' + esc(String(val)) + '</span>' +
      '</span>';
    }

    // role="group" so the aria-label is actually honoured — a bare <div> with
    // an aria-label is ignored by most screen readers.
    return '<div class="se-fusion-strip" role="group" title="' + esc(tip) + '"' +
        ' aria-label="' + esc('Fusion Score ' + display + ', structural reading, independent of Trust Magnitude') + '">' +
      '<span class="se-fs-head">' +
        '<span class="se-fs-key">FUSION SCORE</span>' +
        '<span class="se-fs-value">' + esc(display) + '</span>' +
      '</span>' +
      '<span class="se-fs-cells">' +
        cell('direct', direct) +
        cell('total', transitive) +
        cell('depth', depth) +
        cell('nested', nested) +
      '</span>' +
      // Short enough to sit on the figures row rather than wrapping to a line
      // of its own — the migration line below already carries the long form.
      '<span class="se-fs-note">gates no rank</span>' +
      // The migration line is the whole reason this strip is not quieter. A
      // reader who remembers Yggdrasil II numbers is looking at a Trust
      // Magnitude that dropped and needs to be told, on the surface itself and
      // not in a tooltip, that the missing amount was structure and it is
      // right here. Without this line the strip invites the worst possible
      // reading: "my skill got downgraded."
      '<span class="se-fs-migration">' +
        'New in Yggdrasil III. Structure like this used to be scored ' +
        '<em>inside</em> Trust Magnitude — that is why TM fell for suites and ' +
        'fusions. No evidence, star, or rank changed; the structure simply ' +
        'reports separately now.' +
      '</span>' +
    '</div>';
  }

  // Derive the pre-weight artifact magnitude (for tooltip chain display only).
  // Returns the capped base magnitude — used as input to _deriveWeightedScore.
  // ALWAYS prefers the live formula over stored ev.trustNumber (which may be stale).
  function _deriveTrustNum(ev) {
    if (ev._noScore) return null;
    var TM = window.TM_CONFIG;
    if (!TM) return null;
    var eligibility = TM.scoreEligibility ? TM.scoreEligibility(ev) : { eligible: true };
    if (!eligibility.eligible) return eligibility.structuralOnly ? 0 : null;
    var t = TM.canonicalType(ev.type || '');
    var cfg = TM.TYPES[t];
    if (!cfg) return null;
    // Live formula first
    var d = cfg.describe(ev);
    if (d != null && d.value != null) return Math.round(TM.applyCap(t, d.value) * 10) / 10;
    // No metric drivers: don't fall back to stored trustNumber (it's pre-weight legacy).
    // Return null so the row honestly shows ungraded / no-score.
    return null;
  }

  // Derive the fully-weighted artifact score: base × weight × freshness × creator × engagement.
  // This is what the MAG bar displays — the actual contribution before plateau stacking.
  // Mirrors computeArtifactScoreOrNone() in trustMagnitude.py exactly.
  function _deriveWeightedScore(ev, baselineContext) {
    if (ev._noScore) return null;
    var TM = window.TM_CONFIG;
    if (!TM) return null;

    var t = TM.canonicalType(ev.type || '');
    var eligibility = TM.scoreEligibility ? TM.scoreEligibility(ev) : { eligible: true };
    if (!eligibility.eligible) return eligibility.structuralOnly ? 0 : null;
    var cfg = TM.TYPES[t];
    if (!cfg) return null;

    // Get base (capped) magnitude — prefer live formula over stored trustNumber
    var d = cfg.describe(ev);
    var base = null;
    if (d != null && d.value != null) {
      base = TM.applyCap(t, d.value);
    } else {
      // No metric drivers: don't fabricate a score. The row is honestly missing data.
      return null;
    }

    // × weight
    var score = base * cfg.weight;

    // × freshness
    if (cfg.freshness && cfg.freshness.decayPerYear) {
      var lv = ev.lastVerified || ev.date || null;
      if (lv) {
        var ageYrs = (Date.now() - new Date(lv).getTime()) / (1000 * 365.25 * 24 * 3600);
        var ff = Math.max(0, 1 - cfg.freshness.decayPerYear * ageYrs);
        score *= ff;
      }
    }

    // × creator + engagement (social-signal)
    if (t === 'social-signal') {
      var cm = ev.creatorMultiplier != null ? Number(ev.creatorMultiplier) : 1.0;
      var er = ev.engagementRatio   != null ? Number(ev.engagementRatio)   : 1.0;
      score *= cm * er;
    }

    // × inheritMultiplier (generic-layer rows)
    if (ev._layer === 'generic') {
      var iContracts = {
        'arxiv': 0.70, 'peer-review': 0.30, 'social-signal': 0.35,
        'proxy-containment': 0.25, 'benchmark-result': 0.15
      };
      var im = iContracts[t];
      if (im != null) score *= im;
    }

    var finalScore = Math.round(TM.applyContributionCap(t, score) * 10) / 10;
    if (baselineContext && TM.applySuiteRepositoryBaseline) {
      return TM.applySuiteRepositoryBaseline(finalScore, ev, baselineContext);
    }
    var multiplier = ev._suiteRepositoryCapMultiplier == null ? 1 : ev._suiteRepositoryCapMultiplier;
    return Math.round(finalScore * multiplier * 10) / 10;
  }
  // Build a tooltip showing the FULL multiplier chain, mirroring inspectTrustMagnitude.py:
  //   base × weight × freshness [× mothership] [× creator] [× engagement] [× inheritMult] [× plateau] = final
  // All values read from window.TM_CONFIG — no hardcoded numbers.
  function _magTooltip(ev, tmRaw, skillTm, baselineContext) {
    var TM = window.TM_CONFIG;
    if (!TM) return 'Trust config unavailable. See https://gaiaskilltree.com/codex/trust-methodology.html';

    var t = TM.canonicalType(ev.type || '');
    var cfg = TM.TYPES[t];
    var lines = [];

    if (!cfg) {
      lines.push('Unknown evidence type: ' + (ev.type || '(none)'));
      lines.push('Full methodology: ' + TM.RFC_BASE);
      return lines.join('\n');
    }

    // ── Header: type label + formula ─────────────────────────────
    lines.push(cfg.label.toUpperCase() + ' · ' + cfg.formula);
    lines.push('');

    // ── Full multiplier chain (live formula only — no stale "stored" values) ──
    var d = cfg.describe(ev);
    var eligibility = TM.scoreEligibility ? TM.scoreEligibility(ev) : { eligible: true };
    if (!eligibility.eligible && !eligibility.structuralOnly) {
      lines.push('No positive TM: ' + eligibility.reason + '.');
      lines.push('= MAG —');
      return lines.join('\n');
    }
    if (eligibility.structuralOnly) {
      lines.push('Structural/provenance metadata only; contributes 0 TM.');
      lines.push('= MAG 0.0');
      return lines.join('\n');
    }
    if (t === 'fusion-recipe') {
      lines.push('Structural/provenance metadata only; contributes 0 TM.');
      lines.push('= MAG 0.0');
      return lines.join('\n');
    }
    if (d != null && d.value != null) {
      var baseMag = d.value;
      var capped  = TM.applyCap(t, baseMag);
      var capNote = (cfg.cap != null && baseMag > cfg.cap) ? ' → capped at ' + cfg.cap : '';

      // base
      lines.push('base:          ' + d.expr + ' = ' + baseMag.toFixed(2) + capNote);

      // × weight
      lines.push('× weight:      ' + cfg.weight);

      if (cfg.contributionCap != null) {
        var uncappedContribution = capped * cfg.weight;
        var contributionNote = uncappedContribution > cfg.contributionCap
          ? '  (capped from ' + uncappedContribution.toFixed(1) + ')'
          : '';
        lines.push('final cap:     ' + cfg.contributionCap + contributionNote);
      }

      // × freshness
      if (cfg.freshness && cfg.freshness.decayPerYear) {
        var lv = ev.lastVerified || ev.date || null;
        if (lv) {
          var ageYrs2 = (Date.now() - new Date(lv).getTime()) / (1000 * 365.25 * 24 * 3600);
          var ff = Math.max(0, 1 - cfg.freshness.decayPerYear * ageYrs2);
          lines.push('× freshness:   ' + ff.toFixed(3) + '  (−' + Math.round(cfg.freshness.decayPerYear * 100) + '%/yr; age ' + ageYrs2.toFixed(1) + ' yrs)');
        } else {
          lines.push('× freshness:   1.00  (assumed — no lastVerified date)');
        }
      } else {
        lines.push('× freshness:   1.00  (no decay)');
      }

      // NOTE: github-stars-own mothership divisor is already baked into base magnitude.
      // No separate × mothership step — formula is min(200,stars/1000) ÷ min(skillCount,4).

      // × creator + × engagement (social-signal only)
      if (t === 'social-signal') {
        var cm = ev.creatorMultiplier != null ? Number(ev.creatorMultiplier) : 1.0;
        var er = ev.engagementRatio   != null ? Number(ev.engagementRatio)   : 1.0;
        lines.push('× creator:     ' + cm.toFixed(2));
        lines.push('× engagement:  ' + er.toFixed(2));
      }

      // × inheritMultiplier (generic-layer rows only)
      if (ev._layer === 'generic') {
        var iContracts = {
          'arxiv': 0.70, 'peer-review': 0.30, 'social-signal': 0.35,
          'proxy-containment': 0.25, 'benchmark-result': 0.15
        };
        var im = iContracts[t];
        if (im != null) {
          lines.push('× inheritMult: ' + im + '  (inherited from generic layer)');
        }
      }

      // × plateau
      if (cfg.plateau) {
        if (cfg.plateau.maxRows === 1) {
          lines.push('× plateau:     1.00  (max 1 row)');
        } else {
          lines.push('× plateau:     ' + cfg.plateau.factors.join(' / ') + '  (max ' + cfg.plateau.maxRows + ' rows; by descending score)');
        }
      }

      // Final weighted score that the MAG bar displays
      lines.push('');
      var weighted = Math.round(capped * cfg.weight * 10) / 10;
      if (baselineContext && TM.applySuiteRepositoryBaseline) {
        weighted = TM.applySuiteRepositoryBaseline(weighted, ev, baselineContext);
      }
      lines.push('= MAG ' + weighted.toFixed(1) + '  (displayed on card; pre-plateau approximation)');
      if (TM.suiteRepositoryBaselineNote && TM.isSuiteRepositoryBaselineRow(ev, baselineContext)) {
        var baselineNote = TM.suiteRepositoryBaselineNote(baselineContext);
        if (baselineNote) lines.push(baselineNote);
      }

    } else {
      // No metric drivers — honest empty state. Prompt the curator to add fields.
      lines.push('No metric drivers recorded for this row.');
      lines.push('Add ' + _missingDriversHint(t) + ' to compute a live score.');
    }

    lines.push('');

    // ── Per-row grade context (S/A/B/C floors are convenience labels, not RFC primitives) ──
    if (cfg.gradeCeiling) lines.push('Type ceiling: ' + cfg.gradeCeiling + '  (highest row grade reachable for this type)');
    var gf = cfg.gradeFloors || {};
    var floorStrs = [];
    ['S','A','B','C'].forEach(function(g){ if (gf[g] != null) floorStrs.push(g + '≥' + gf[g]); });
    if (floorStrs.length) lines.push('Row grade floors: ' + floorStrs.join(' · '));
    if (ev.grade) lines.push("This row's grade: " + ev.grade);

    // ── Aggregate context ─────────────────────────────────────────
    lines.push('');
    var aggNote = skillTm != null
      ? 'Skill TM = ' + (Number.isInteger(skillTm) ? skillTm : parseFloat(skillTm).toFixed(1)) + '  (weighted aggregate across all rows)'
      : 'Skill TM = weighted aggregate across all evidence rows';
    lines.push(aggNote);
    lines.push('Full methodology: ' + TM.RFC[cfg.anchor || 'types']);

    return lines.join('\n');
  }

  function effectiveLabel(skill) {
    if (!skill) return '';
    var level = skill.level || '';
    var effective = skill.effectiveLevel || level;
    return effective && effective !== level ? (level + ' → ' + effective) : level;
  }

  function copyText(text, btn) {
    navigator.clipboard.writeText(text).then(function(){
      var orig = btn.textContent;
      btn.textContent = 'Copied!';
      setTimeout(function(){ btn.textContent = orig; }, 1600);
    }).catch(function(){ btn.textContent = 'Error'; setTimeout(function(){ btn.textContent = 'Copy'; }, 1600); });
  }

  // ── DATA RESOLUTION ──────────────────────────────────────────
  function waitForData(cb) {
    // Waits for window._gaiaSkillMap / _gaiaNamedBuckets. Only the retired
    // named-skills.js set them alongside this file; no page that loads this
    // file sets them now, so this times out and the caller's fallback runs.
    var tries = 0;
    function check() {
      if (window._gaiaSkillMap && window._gaiaNamedBuckets) { cb(); return; }
      if (++tries > 40) { cb(); return; }
      setTimeout(check, 150);
    }
    check();
  }

  function findNamedSkill(id) {
    if (!id) return null;
    var buckets = window._gaiaNamedBuckets || {};
    var normId = String(id).trim().toLowerCase();

    // Pass 1: Exact id match (e.g. "garrytan/gstack")
    for (var ref in buckets) {
      var arr = buckets[ref];
      if (Array.isArray(arr)) {
        for (var i = 0; i < arr.length; i++) {
          if (arr[i] && arr[i].id === id) return arr[i];
        }
      }
    }

    // Pass 2: Case-insensitive id or catalogRef match (e.g. "garrytan-gstack")
    for (var ref2 in buckets) {
      var arr2 = buckets[ref2];
      if (Array.isArray(arr2)) {
        for (var j = 0; j < arr2.length; j++) {
          var item2 = arr2[j];
          if (!item2) continue;
          if ((item2.id && item2.id.toLowerCase() === normId) ||
              (item2.catalogRef && item2.catalogRef.toLowerCase() === normId)) {
            return item2;
          }
        }
      }
    }

    // Pass 3: Slug match / second segment of id (e.g. "gstack" from "garrytan/gstack") or genericSkillRef
    for (var ref3 in buckets) {
      var arr3 = buckets[ref3];
      if (Array.isArray(arr3)) {
        for (var k = 0; k < arr3.length; k++) {
          var item3 = arr3[k];
          if (!item3) continue;
          var slug = item3.id && item3.id.indexOf('/') !== -1 ? item3.id.split('/')[1] : item3.id;
          if ((slug && slug.toLowerCase() === normId) ||
              (item3.genericSkillRef && item3.genericSkillRef.toLowerCase() === normId) ||
              (ref3 && ref3.toLowerCase() === normId)) {
            return item3;
          }
        }
      }
    }

    return null;
  }

  function findGeneric(id) {
    return (window._gaiaSkillMap || {})[id] || null;
  }

  // Resolve the doc-root URL prefix for absolute-from-root links (e.g.
  // /evidence/, /u/<handle>/). The same helper exists inside the second IIFE
  // (line ~1982) where it powers the tree-dialog handle links — IIFE scopes
  // don't share lexical bindings, so this duplicate keeps renderDocs from
  // throwing ReferenceError when its caller (renderDocs:619) reaches for it.
  // See CLAUDE.md § Known Skill Explorer Issues.
  function getRootPath() {
    if (typeof window.gaiaIconBase === 'function') {
      return window.gaiaIconBase().replace(/assets\/icons\.svg(\?.*)?$/, '');
    }
    var mounts = ['named', 'en', 'badges', 'u', 'samples', 'graph', 'evidence', 'share', 'trust', 'api', 'codex', 'trending', 'heroes', 'reports', 'benchmarks'];
    var segs = window.location.pathname.replace(/\/+$/, '').split('/').filter(Boolean);
    var dir = /\.html?$/i.test(segs[segs.length - 1]) ? segs.slice(0, -1) : segs;
    var depth = 0;
    for (var i = 0; i < dir.length; i++) {
      if (mounts.indexOf(dir[i]) !== -1) {
        depth = dir.length - i;
        break;
      }
    }
    return depth === 0 ? '' : '../'.repeat(depth);
  }

  // ── RENDER HERO ──────────────────────────────────────────────
  // Stage 3 — hero is the .plaque--detail variant of the shared
  // component family. Markup emission moved entirely to plaque.js;
  // this function now just builds the ns object (merging generic
  // type/level when needed) and hands it to plaque.renderDetail.
  // The "Open Repo" topbar button is still wired here because it
  // lives in the surrounding modal chrome, not in the plaque.
  function renderHero(ns, generic) {
    var type = (generic && generic.type) || ns.type || 'basic';
    var links = ns.links || {};
    // Pre-named/demoted (≤1★): the repo URL exposes the contributor — withhold it.
    var redacted = window.isRedacted && window.isRedacted(ns.level);
    var repoUrl = (!redacted && (links.github || links.npm)) || '';

    var branch = _seBranchOf(ns);

    // Build the entry passed to plaque.renderDetail. Use the generic
    // type if the named entry doesn't carry one. Description falls
    // back to the generic description so the right column is never
    // empty for a wired-up generic skill.
    var detailNs = {
      id: ns.id,
      name: ns.name,
      title: ns.title,
      level: ns.level,
      type: type,
      branch: branch,
      rank: ns.rank,
      rankWord: ns.rankWord,
      medallion: ns.medallion,
      suiteComponents: ns.suiteComponents,
      contributor: ns.contributor,
      origin: ns.origin,
      description: ns.description || (generic && generic.description) || '',
      tags: Array.isArray(ns.tags) ? ns.tags : [],
      links: links,
      genericSkillRef: ns.genericSkillRef,
      // Trust magnitude fields — power the MAG notch at the bottom of the plaque
      overallTrustGrade: ns.overallTrustGrade || ns.trustGrade || null,
      trustMagnitude: ns.trustMagnitude || ns.overallTrustMagnitude || ns.trustNumber || null,
    };

    var heroHtml = (window.plaque && typeof window.plaque.renderDetail === 'function')
      ? window.plaque.renderDetail(detailNs)
      : '';

    document.getElementById('seHero').innerHTML = heroHtml;

    // wire Open Repo button (modal chrome — outside the plaque)
    var openBtn = document.getElementById('seOpenRepo');
    // For suites, links.github may point to a SKILL.md blob URL — strip it
    // down to the repo root so the button actually opens the repo.
    var repoRootUrl = repoUrl;
    if (repoRootUrl && isGithubUrl(repoRootUrl)) {
      repoRootUrl = repoRootUrl
        .replace(/\/blob\/[^/]+\/.*/i, '')
        .replace(/\/tree\/[^/]+\/.*/i, '')
        .replace(/\.git$/, '');
    }
    if (repoRootUrl) { openBtn.onclick = function(){ window.open(repoRootUrl,'_blank','noopener'); }; openBtn.style.display=''; }
    else { openBtn.style.display = 'none'; }

    // Add (i) button to the trust notch so users can see the calculation context
    var heroEl = document.getElementById('seHero');
    if (heroEl) {
      var notch = heroEl.querySelector('.plaque__trust-notch');
      if (notch) {
        var tm = detailNs.trustMagnitude;
        var tg = detailNs.overallTrustGrade;
        if (tm != null && tg) {
          var TM_N = window.TM_CONFIG;
          var tmName = tg === 'S' ? 'Platinum' : tg === 'A' ? 'Gold' : tg === 'B' ? 'Silver' : 'Bronze';
          var tipLines = [
            tmName + ' (' + tg + ') · TM ' + parseFloat(Number(tm).toFixed(1)),
            'Trust Magnitude = sum of per-row artifact scores after all multipliers.',
            'Each row\'s contribution = base × weight × freshness [× creator] [× inheritMult] × plateau.',
          ];

          // Per-row contributions: use _deriveWeightedScore so each number matches the MAG bar.
          // These are pre-plateau individual scores; the actual sum may differ slightly because
          // plateau factors are applied at aggregate time by the backend (not displayed row-by-row).
          var allEv = (ns.evidence || []).concat((generic ? generic.evidence : null) || []);
          var heroScoreContext = TM_N && TM_N.createSuiteRepositoryBaselineContext
            ? TM_N.createSuiteRepositoryBaselineContext(allEv, ns, function (row) {
                return _deriveWeightedScore(row);
              })
            : null;
          if (allEv.length && TM_N) {
            tipLines.push('');
            tipLines.push('Per-row weighted scores (matches each card\'s MAG bar):');
            var rowLines = [];
            var rowSum = 0;
            allEv.forEach(function(ev) {
              if (!ev) return;
              var t = TM_N.canonicalType(ev.type || '');
              var cfg = TM_N.TYPES[t];
              if (!cfg) return;
              var weighted = _deriveWeightedScore(ev, heroScoreContext);
              if (weighted == null) return;
              rowSum += weighted;
              var plateauNote = cfg.plateau && cfg.plateau.maxRows > 1 ? '*' : '';
              rowLines.push('  ' + cfg.label + ': ' + weighted.toFixed(1) + plateauNote);
            });
            // Also synthesize structural fusion row if suiteComponents present.
            var suiteComps = ns.suiteComponents || [];
            var hasFusionEv = allEv.some(function(e){ return (e.type||'') === 'fusion-recipe'; });
            if (suiteComps.length && !hasFusionEv) {
              var synFusion = { type: 'fusion-recipe', origins: suiteComps };
              var fCfg = TM_N.TYPES['fusion-recipe'];
              if (fCfg) {
                var fWeighted = _deriveWeightedScore(synFusion);
                if (fWeighted != null) {
                  rowSum += fWeighted;
                  rowLines.push('  fusion: 0.0 (structural/provenance metadata only)');
                }
              }
            }
            if (rowLines.length) {
              tipLines = tipLines.concat(rowLines);
              tipLines.push('');
              // Show row-sum vs actual TM so the user can see any gap
              var rowSumStr = rowSum.toFixed(1);
              var actualTmStr = parseFloat(Number(tm).toFixed(1)).toString();
              if (Math.abs(rowSum - tm) > 0.5) {
                tipLines.push('Row sum (pre-plateau): ' + rowSumStr);
                tipLines.push('Actual TM: ' + actualTmStr + '  (plateau stacking adjusts the sum)');
                tipLines.push('* plateau: multi-row types discount 2nd+ rows');
              } else {
                tipLines.push('Row sum: ' + rowSumStr + '  ≈ TM ' + actualTmStr);
              }
            }
          }

          if (TM_N) {
            if (TM_N.suiteRepositoryBaselineNote && heroScoreContext && heroScoreContext.suiteRef) {
              tipLines.push('');
              tipLines.push(TM_N.suiteRepositoryBaselineNote(heroScoreContext));
            }
            tipLines.push('');
            tipLines.push('Full methodology: ' + TM_N.RFC.grades);
          }

          var infoBtn = document.createElement('button');
          infoBtn.className = 'se-notch-info';
          infoBtn.type = 'button';
          infoBtn.title = tipLines.join('\n');
          infoBtn.setAttribute('aria-label', 'Trust Magnitude calculation details');
          infoBtn.textContent = 'i';
          notch.appendChild(infoBtn);
        }
      }
      // Yggdrasil III Fusion Score — the structural reading, rendered as a
      // PEER of the trust notch and never inside it. Two independent numbers
      // answering two different questions: the notch says how much evidence
      // corroborates this implementation, the strip below says how much
      // distinct structure it composes. Fusion Score gates no rank and is not
      // an input to Trust Magnitude.
      //
      // The value and its breakdown are read straight off the generated
      // projection (docs/graph/named/index.json). There is deliberately no
      // formula here — fusionScore.py is the single authority, and a second
      // copy in JavaScript is exactly the drift this avoids.
      var fsStrip = _renderFusionStrip(ns);
      if (fsStrip) {
        var fsDiv = document.createElement('div');
        fsDiv.innerHTML = fsStrip;
        heroEl.appendChild(fsDiv);
      }

      // N-11 Site 1: Research CTA below the plaque for suite/fusion skills.
      // Append after the trust notch so it follows the hero without disrupting layout.
      if (Array.isArray(ns.suiteComponents) && ns.suiteComponents.length) {
        var ctaDiv = document.createElement('div');
        ctaDiv.innerHTML = _researchProductCta();
        heroEl.appendChild(ctaDiv);
        // Wire the copyable install command (hero is outside #se-install's handler scope).
        ctaDiv.querySelectorAll('.se-copy-btn').forEach(function(btn){
          btn.onclick = function(){
            navigator.clipboard.writeText(btn.dataset.cmd).then(function(){
              btn.innerHTML = _se_icon('copy-check', 15);
              setTimeout(function(){ btn.innerHTML = COPY_ICON(); }, 1600);
            }).catch(function(){ btn.textContent = '!'; setTimeout(function(){ btn.innerHTML = COPY_ICON(); }, 1600); });
          };
        });
      }
    }
  }

  // ── RENDER DESCRIPTION TAB ───────────────────────────────────
  function renderDescription(ns, generic) {
    var el = document.getElementById('se-description');
    if (!el) return;
    var prereqsHtml = '';
    var derivsHtml = '';
    if (generic) {
      var sm = window._gaiaSkillMap || {};
      if (Array.isArray(generic.prerequisites) && generic.prerequisites.length) {
        prereqsHtml = '<div class="se-docs-block"><h4>Prerequisites</h4><div>' +
          generic.prerequisites.map(function(id){ var s=sm[id]||{name:id}; return '<span class="se-known-agent">' + esc(s.name||id) + '</span>'; }).join('') + '</div></div>';
      }
      if (Array.isArray(generic.derivatives) && generic.derivatives.length) {
        derivsHtml = '<div class="se-docs-block"><h4>Unlocks</h4><div>' +
          generic.derivatives.map(function(id){ var s=sm[id]||{name:id}; return '<span class="se-known-agent">' + esc(s.name||id) + '</span>'; }).join('') + '</div></div>';
      }
    }
    el.innerHTML = '<div class="se-flow-h">' + _se_icon('external-link') + ' About this skill</div>' +
      '<p style="line-height:1.75;margin-bottom:1.5rem">' + esc(ns.description || '') + '</p>' +
      prereqsHtml + derivsHtml;
  }

  // ── RENDER INSTALL TAB ───────────────────────────────────────
  // Stage 1 — sprite-driven copy icons via the shared gaiaIcon() helper.
  function _se_icon(id, size){
    return (typeof window.gaiaIcon === 'function')
      ? window.gaiaIcon(id, { size: size || 15 })
      : '<svg class="ico" width="' + (size || 15) + '" height="' + (size || 15) + '" aria-hidden="true"></svg>';
  }
  function COPY_ICON(){ return _se_icon('copy', 15); }

  // ── SHARED MARKDOWN RENDERER ─────────────────────────────────
  // Normalizes orphan fence markers (a language-tagged opener that appears
  // while already inside a block is treated as a close), renders inline
  // links, and handles code/table/list/paragraph content.
  // opts.isHostTab  — wire the table as a dropdown rather than a plain table
  // opts.tabId      — id suffix for host-tab interactive elements
  function _renderInstallMarkdown(rawLines, opts) {
    opts = opts || {};
    var isHostTab = !!opts.isHostTab;
    var tabId = opts.tabId || '';
    // Repo root used to resolve relative links from upstream READMEs.
    // Strip /blob/<branch>/... so we get https://github.com/owner/repo
    var repoRoot = '';
    if (opts.repoRoot) {
      repoRoot = opts.repoRoot
        .replace(/\/blob\/[^/]+\/.*/i, '')
        .replace(/\/tree\/[^/]+\/.*/i, '')
        .replace(/\.git$/, '')
        .replace(/\/$/, '');
    }

    // Pre-pass: normalize orphaned fence markers.
    // Rule: if a line starts with ``` while inCodeBlock=true AND the line
    // carries a language tag (e.g. ```bash), treat it as a close rather than
    // a new open. This collapses the upstream-README defect in gstack/ruflo.
    var lines = [];
    var inBlock = false;
    for (var p = 0; p < rawLines.length; p++) {
      var pl = rawLines[p];
      var isFence = pl.trim().startsWith('```');
      if (isFence) {
        var hasLang = /^```[a-z]/.test(pl.trim());
        if (inBlock && hasLang) {
          // orphan opener inside a block → emit a plain close instead
          lines.push('```');
          inBlock = false;
        } else {
          lines.push(pl);
          inBlock = !inBlock;
        }
      } else {
        lines.push(pl);
      }
    }

    function renderInline(raw) {
      // Strip markdown backslash escapes; run twice to handle double-escaped
      // sequences like \\_\\_ (common in upstream READMEs to escape __)
      var unescaped = raw.replace(/\\([_*`\\])/g, '$1').replace(/\\([_*`\\])/g, '$1');
      // 1. escape HTML first, then restore intentional markup
      var s = esc(unescaped);
      s = s.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
      s = s.replace(/\*(.*?)\*/g, '<em>$1</em>');
      s = s.replace(/`(.*?)`/g, '<code>$1</code>');
      // markdown links  [text](url) — safe because esc() already ran
      s = s.replace(/\[([^\]]+)\]\(([^)]+)\)/g, function(_, text, href) {
        // Resolve relative paths against the repo root as a GitHub blob URL.
        // Absolute URLs (https://), root-relative (/), and anchors (#) are left as-is.
        var resolvedHref = href;
        if (repoRoot && !/^https?:\/\//.test(href) && href.charAt(0) !== '/' && href.charAt(0) !== '#') {
          resolvedHref = esc(repoRoot) + '/blob/main/' + href;
        }
        resolvedHref = safeHref(resolvedHref);
        if (!resolvedHref) return text;
        return '<a href="' + resolvedHref + '" target="_blank" rel="noopener">' + text + '</a>';
      });
      return s;
    }

    var htmlParts = [];
    var inCodeBlock = false;
    var codeLines = [];
    var tableHeader = null;
    var tableRows = [];

    for (var j = 0; j < lines.length; j++) {
      var line = lines[j];
      var trimmed = line.trim();

      if (trimmed.startsWith('```')) {
        if (inCodeBlock) {
          inCodeBlock = false;
          var codeText = codeLines.join('\n').trim();
          if (isHostTab && (codeText.indexOf('./setup') !== -1 || codeText.indexOf('./install') !== -1)) {
            htmlParts.push('<div class="se-install-block se-install-block--code">' +
              '<pre class="se-install-code"><code id="se-code-' + tabId + '" data-base="' + esc(codeText) + '">' + esc(codeText) + '</code></pre>' +
              '<button class="se-copy-btn" title="Copy to clipboard" aria-label="Copy to clipboard" id="se-copy-' + tabId + '" data-cmd="' + esc(codeText) + '">' + COPY_ICON() + '</button>' +
              '</div>');
          } else {
            htmlParts.push('<div class="se-install-block se-install-block--code">' +
              '<pre class="se-install-code"><code>' + esc(codeText) + '</code></pre>' +
              '<button class="se-copy-btn" title="Copy to clipboard" aria-label="Copy to clipboard" data-cmd="' + esc(codeText) + '">' + COPY_ICON() + '</button>' +
              '</div>');
          }
          codeLines = [];
        } else {
          inCodeBlock = true;
        }
        continue;
      }

      if (inCodeBlock) {
        codeLines.push(line);
        continue;
      }

      // Skip raw HTML tags (e.g. <details>, <summary>) — don't render them
      if (trimmed.startsWith('<') && !trimmed.startsWith('<a ')) {
        continue;
      }

      if (trimmed.startsWith('|')) {
        var cells = line.split('|').map(function(s) { return s.trim(); }).filter(function(s, idx, arr) {
          return idx > 0 && idx < arr.length - 1;
        });
        if (cells.length > 0) {
          if (!tableHeader) {
            tableHeader = cells;
          } else if (cells[0].indexOf('---') === -1) {
            tableRows.push(cells);
          }
        }
        continue;
      }

      if (trimmed === '') {
        htmlParts.push('<p></p>');
        continue;
      }

      if (trimmed.startsWith('- ')) {
        htmlParts.push('<li>' + renderInline(trimmed.slice(2)) + '</li>');
        continue;
      }

      // blockquote  > text — render as prose with any inline code spans
      // extracted as standalone copyable command blocks below the quote.
      // e.g. > Run **`git clone ...`** then do X  →  prose paragraph + code block
      if (trimmed.startsWith('> ')) {
        var bqText = trimmed.slice(2);
        htmlParts.push('<p class="se-blockquote-prose">' + renderInline(bqText) + '</p>');
        // Extract all backtick-delimited spans and emit each as a copyable block
        var codeSpanRe = /`([^`]+)`/g;
        var cspMatch;
        while ((cspMatch = codeSpanRe.exec(bqText)) !== null) {
          var cmdText = cspMatch[1].replace(/\\([_*`\\])/g, '$1').replace(/\\([_*`\\])/g, '$1');
          htmlParts.push('<div class="se-install-block se-install-block--code">' +
            '<pre class="se-install-code"><code>' + esc(cmdText) + '</code></pre>' +
            '<button class="se-copy-btn" title="Copy to clipboard" aria-label="Copy to clipboard" data-cmd="' + esc(cmdText) + '">' + COPY_ICON() + '</button>' +
            '</div>');
        }
        continue;
      }

      htmlParts.push('<p>' + renderInline(line) + '</p>');
    }

    if (tableHeader && tableRows.length > 0) {
      var agentIdx = -1;
      var flagIdx = -1;
      var pathIdx = -1;

      for (var c = 0; c < tableHeader.length; c++) {
        var h = tableHeader[c].toLowerCase();
        if (h.indexOf('agent') !== -1 || h.indexOf('host') !== -1 || h.indexOf('platform') !== -1) agentIdx = c;
        if (h.indexOf('flag') !== -1 || h.indexOf('argument') !== -1 || h.indexOf('option') !== -1) flagIdx = c;
        if (h.indexOf('path') !== -1 || h.indexOf('install') !== -1 || h.indexOf('destination') !== -1) pathIdx = c;
      }

      if (isHostTab && agentIdx !== -1 && flagIdx !== -1) {
        var dropdownHtml = '<div class="se-dropdown-container">' +
          '<span class="se-dropdown-label">Select Host Agent Target:</span>' +
          '<select class="se-hosts-dropdown" id="se-select-' + tabId + '" data-tabid="' + tabId + '">';

        dropdownHtml += '<option value="" data-path="Auto-detects installed agents">Default (Auto-Detect)</option>';
        for (var r = 0; r < tableRows.length; r++) {
          var row = tableRows[r];
          var agentName = row[agentIdx] || '';
          var flagVal = row[flagIdx] || '';
          var pathVal = row[pathIdx] || '';
          dropdownHtml += '<option value="' + esc(flagVal) + '" data-path="' + esc(pathVal) + '">' + esc(agentName) + ' (' + esc(flagVal) + ')' + '</option>';
        }
        dropdownHtml += '</select></div>';
        dropdownHtml += '<div class="se-target-path" id="se-path-' + tabId + '">' +
          '<span>Destination Path:</span>' +
          '<span class="se-mono-path">Auto-detects installed agents</span>' +
          '</div>';

        htmlParts.unshift(dropdownHtml);
      } else {
        var tblHtml = '<div class="se-table-container" style="overflow-x:auto;"><table class="se-markdown-table"><thead><tr>';
        for (var th = 0; th < tableHeader.length; th++) {
          tblHtml += '<th>' + esc(tableHeader[th]) + '</th>';
        }
        tblHtml += '</tr></thead><tbody>';
        for (var tr = 0; tr < tableRows.length; tr++) {
          tblHtml += '<tr>';
          for (var td = 0; td < tableRows[tr].length; td++) {
            tblHtml += '<td>' + renderInline(tableRows[tr][td]) + '</td>';
          }
          tblHtml += '</tr>';
        }
        tblHtml += '</tbody></table></div>';
        htmlParts.push(tblHtml);
      }
    }

    return htmlParts.join('\n');
  }

  // Render a non-suite installBody (plain markdown string, no headings).
  function _renderInstallBody(md, repoRoot) {
    if (!md) return '';
    var lines = md.split('\n');
    var html = _renderInstallMarkdown(lines, { repoRoot: repoRoot || '' });
    if (!html.trim()) return '';
    return '<div class="se-install-custom se-install-body">' + html + '</div>';
  }

  function _renderTabbedInstall(ns) {
    var md = ns.installBody || '';
    if (!md) return '';
    var repoRoot = (ns.links && ns.links.github) || '';

    var lines = md.split('\n');
    var sections = [];
    var currentSection = { heading: '', content: [] };
    var introLines = [];

    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      var match = line.match(/^(###?)\s+(.+)$/);
      if (match) {
        if (currentSection.heading || currentSection.content.length) {
          sections.push(currentSection);
        }
        currentSection = { heading: match[2].trim(), content: [] };
      } else {
        if (currentSection.heading) {
          currentSection.content.push(line);
        } else {
          introLines.push(line);
        }
      }
    }
    if (currentSection.heading || currentSection.content.length) {
      sections.push(currentSection);
    }

    function getTabName(heading) {
      var lower = heading.toLowerCase();
      if (lower.indexOf('step 1') !== -1 || lower.indexOf('machine') !== -1) {
        return 'Machine Setup';
      }
      if (lower.indexOf('step 2') !== -1 || lower.indexOf('team') !== -1) {
        return 'Team Mode';
      }
      if (lower.indexOf('native') !== -1) {
        return 'Native Skills';
      }
      if (lower.indexOf('openclaw') !== -1) {
        return 'OpenClaw';
      }
      if (lower.indexOf('other') !== -1 || lower.indexOf('agent') !== -1 || lower.indexOf('host') !== -1) {
        return 'Host Targets';
      }
      var words = heading.split(/\s+/).filter(Boolean).slice(0, 2);
      return words.map(function(w) {
        return w.charAt(0).toUpperCase() + w.slice(1);
      }).join(' ');
    }

    var introHtml = '';
    var validIntroLines = introLines.filter(function(l) { return l.trim() !== ''; });
    if (validIntroLines.length > 0) {
      var introRendered = _renderInstallMarkdown(introLines, { repoRoot: repoRoot });
      introHtml = '<div class="se-install-intro" style="margin-bottom:0.75rem; font-size:0.85rem; color:var(--muted);">' +
        introRendered +
        '</div>';
    }

    // When there are no tab sections (no ### headings), render the entire
    // body as a single non-tabbed block so skills like mattpocock/skills
    // (one bash fence + prose) still show up properly.
    if (sections.length === 0) {
      return '<div class="se-install-custom">' +
        '<div class="se-flow-h se-install-guide-h">Setup Guide</div>' +
        introHtml +
        '</div>';
    }

    var tabHeadersHtml = '<div class="se-tabs-header">';
    var tabPanelsHtml = '<div class="se-tabs-content">';

    for (var idx = 0; idx < sections.length; idx++) {
      var sec = sections[idx];
      var tName = getTabName(sec.heading);
      var tabId = 'tab-' + idx;
      var activeClass = idx === 0 ? ' active' : '';

      tabHeadersHtml += '<button class="se-tab-btn' + activeClass + '" data-target="' + tabId + '">' + esc(tName) + '</button>';
      
      var isHostTab = tName.toLowerCase().indexOf('host') !== -1 || tName.toLowerCase().indexOf('other') !== -1;
      var panelBody = _renderInstallMarkdown(sec.content, { isHostTab: isHostTab, tabId: tabId, repoRoot: repoRoot });
      tabPanelsHtml += '<div class="se-tab-panel' + activeClass + '" id="' + tabId + '">' + panelBody + '</div>';
    }

    tabHeadersHtml += '</div>';
    tabPanelsHtml += '</div>';

    return '<div class="se-install-custom">' +
      '<div class="se-flow-h se-install-guide-h">Setup Guide</div>' +
      introHtml +
      '<div class="se-install-tabs-container">' +
      tabHeadersHtml +
      tabPanelsHtml +
      '</div>' +
      '</div>';
  }

  function isGithubUrl(url) {
    try {
      var h = new URL(url).hostname;
      return h === 'github.com' || h === 'raw.githubusercontent.com' || h.endsWith('.github.com');
    } catch(e) { return false; }
  }

  function renderInstall(ns) {
    var el = document.getElementById('se-install');
    var id = ns.id;
    var links = ns.links || {};
    var repoUrl = links.github || links.npm || '';
    var cloneUrl = repoUrl && isGithubUrl(repoUrl) ? repoUrl.replace(/\.git$/,'') : repoUrl;
    var skillsAddRef = repoUrl || id;
    if (repoUrl && isGithubUrl(repoUrl)) {
      skillsAddRef = repoUrl
        .replace('/blob/', '/tree/')
        .replace(/\/SKILL\.md$/i, '')
        .replace(/\.git$/, '');
    }

    function installBlock(label, sublabel, cmd, recommended, copyable) {
      var cls = 'se-install-block' + (recommended ? ' recommended' : '');
      return '<div class="' + cls + '">' +
        '<div class="se-install-label">' + label + (sublabel ? '<span>' + sublabel + '</span>' : '') + '</div>' +
        '<code class="se-install-cmd">' + esc(cmd) + '</code>' +
        (copyable !== false ? '<button class="se-copy-btn" title="Copy to clipboard" aria-label="Copy to clipboard" data-cmd="' + esc(cmd) + '">' + COPY_ICON() + '</button>' : '') +
      '</div>';
    }

    // SE-3 fix: do NOT tie suite-install label to a hard-coded star string.
    // A skill is a suite (install --ultimate) if it has suiteComponents, not
    // purely by rank-level string comparison.
    var isUlt = !!(ns.suiteComponents && ns.suiteComponents.length);
    // Pre-named/demoted (≤1★): withhold the handle in the install id, and hide
    // the npx/git-clone methods (their repo URLs expose the contributor). This
    // is lifted once the skill is named (2★+).
    var redacted = window.isRedacted && window.isRedacted(ns.level);
    var installId = (redacted && id.indexOf('/') !== -1)
      ? ((window.REDACTED_BLOCK || '████████') + '/' + id.split('/').slice(1).join('/'))
      : id;
    var gaiaCmd = isUlt ? 'gaia install --ultimate ' + installId : 'gaia install ' + installId;
    var gaiaLabel = isUlt ? '◆ suite install' : '★ recommended';
    // showGaia: a suite skill is always gaia-installable; non-suite requires installable flag or a github link.
    var showGaia = isUlt ? true : (ns.installable !== false);
    var gaiaBlock = showGaia ? installBlock('Gaia', gaiaLabel, gaiaCmd, true) : '';

    if (ns.suiteComponents && ns.suiteComponents.length > 0 && ns.installBody) {
      // N-11 Site 3: Research CTA in the suite install block.
      el.innerHTML = '<div class="se-flow-h">' + COPY_ICON() + ' Installation</div>' +
        gaiaBlock +
        (redacted ? '' : _renderTabbedInstall(ns)) +
        _researchProductCta();
    } else if (redacted) {
      el.innerHTML = '<div class="se-flow-h">' + COPY_ICON() + ' Installation</div>' +
        gaiaBlock +
        '<div class="se-install-note">Source &amp; package install unlock when this skill is named (2★+).</div>';
    } else {
      var npxBlock = showGaia ? installBlock('npx', 'skills package', 'npx skills add ' + skillsAddRef, false) : '';
      el.innerHTML = '<div class="se-flow-h">' + COPY_ICON() + ' Installation</div>' +
        gaiaBlock +
        npxBlock +
        (cloneUrl ? installBlock('Git Clone', '', 'git clone ' + cloneUrl, false) : '') +
        (ns.installBody ? _renderInstallBody(ns.installBody, repoUrl) : '');
    }

    el.querySelectorAll('.se-tab-btn').forEach(function(btn) {
      btn.onclick = function() {
        var container = btn.closest('.se-install-tabs-container');
        container.querySelectorAll('.se-tab-btn').forEach(function(b) {
          b.classList.remove('active');
        });
        container.querySelectorAll('.se-tab-panel').forEach(function(p) {
          p.classList.remove('active');
        });
        btn.classList.add('active');
        var targetId = btn.dataset.target;
        var panel = container.querySelector('#' + targetId);
        if (panel) {
          panel.classList.add('active');
        }
      };
    });

    el.querySelectorAll('.se-hosts-dropdown').forEach(function(sel) {
      sel.onchange = function() {
        var tabId = sel.dataset.tabid;
        var codeEl = el.querySelector('#se-code-' + tabId);
        var copyEl = el.querySelector('#se-copy-' + tabId);
        var pathEl = el.querySelector('#se-path-' + tabId);

        if (!codeEl) return;
        var baseCmd = codeEl.dataset.base;
        var selectedVal = sel.value;
        var selectedOpt = sel.options[sel.selectedIndex];
        var pathVal = selectedOpt ? selectedOpt.dataset.path : 'Auto-detects installed agents';

        var updatedCmd = baseCmd;
        if (selectedVal) {
          updatedCmd = baseCmd.replace(/(\.\/setup|\.\/install)(\s+--host\s+\S+)?/g, '$1 ' + selectedVal);
        } else {
          updatedCmd = baseCmd.replace(/(\.\/setup|\.\/install)(\s+--host\s+\S+)?/g, '$1');
        }

        codeEl.textContent = updatedCmd;
        if (copyEl) {
          copyEl.dataset.cmd = updatedCmd;
        }
        if (pathEl) {
          pathEl.innerHTML = '<span>Destination Path:</span><span class="se-mono-path">' + esc(pathVal) + '</span>';
        }
      };
    });

    el.querySelectorAll('.se-copy-btn').forEach(function(btn){
      btn.onclick = function(){
        navigator.clipboard.writeText(btn.dataset.cmd).then(function(){
          btn.innerHTML = _se_icon('copy-check', 15);
          setTimeout(function(){ btn.innerHTML = COPY_ICON(); }, 1600);
        }).catch(function(){ btn.textContent = '!'; setTimeout(function(){ btn.innerHTML = COPY_ICON(); }, 1600); });
      };
    });
  }

  // ── RENDER DOCS TAB ──────────────────────────────────────────
  function renderDocs(ns, generic) {
    var el = document.getElementById('se-docs');
    var links = ns.links || {};
    // Pre-named/demoted (≤1★): the repo URL exposes the contributor — withhold it.
    var redacted = window.isRedacted && window.isRedacted(ns.level);
    var repoUrl = (!redacted && (links.github || links.npm)) || '';
    var issuesUrl = 'https://github.com/' + REPO_SLUG + '/issues';
    var readmeUrl = repoUrl && isGithubUrl(repoUrl) ? repoUrl.replace(/\.(git|\/?)$/,'') : '';

    // combinedEvidence is what visitors see: every row exactly as recorded, with
    // no deduplication (duplicates are an audit concern, not a rendering one).
    // scoringEvidence keeps the (type + source) dedupe the score baseline has
    // always used, so Trust Magnitude arithmetic is untouched by the display.
    var combinedEvidence = [];
    var scoringEvidence = [];
    var seenKeys = new Set();

    function addEvidences(list, layer) {
      if (Array.isArray(list)) {
        list.forEach(function(ev) {
          if (!ev) return;
          // Tag each row with its layer so the card can show "via generic" hint
          var tagged = layer ? Object.assign({}, ev, { _layer: layer }) : ev;
          // Score baseline dedupes by (type + source) — same source URL can have different types.
          // A later row with a seen key is still shown, marked "duplicate · not counted".
          var key = (ev.type || '') + '|' + (ev.source || '');
          if (seenKeys.has(key)) {
            tagged = Object.assign({}, tagged, { _duplicate: true });
          } else {
            seenKeys.add(key);
            scoringEvidence.push(tagged);
          }
          combinedEvidence.push(tagged);
        });
      }
    }

    addEvidences(ns.evidence, 'named');
    addEvidences(generic ? generic.evidence : null, 'generic');

    // Synthesize the structural fusion-recipe tile from suiteComponents when no
    // row exists on disk. It is metadata only and contributes 0 TM.
    var hasFusionRow = combinedEvidence.some(function(ev) {
      return (ev.type || '') === 'fusion-recipe';
    });
    var suiteComponents = ns.suiteComponents || [];
    if (suiteComponents.length && !hasFusionRow) {
      // suiteComponents remain visible as composition/provenance metadata.
      var syntheticFusion = {
        type: 'fusion-recipe',
        origins: suiteComponents,
        grade: ns.overallTrustGrade || null,
        _isSuite: false,   // it IS a fusion, not a mere install suite
        _synthetic: true,
        _layer: 'named',
      };
      combinedEvidence.unshift(syntheticFusion);
      scoringEvidence.unshift(syntheticFusion);
    }

    var TM_SCORE = window.TM_CONFIG;
    var scoreContext = TM_SCORE && TM_SCORE.createSuiteRepositoryBaselineContext
      ? TM_SCORE.createSuiteRepositoryBaselineContext(scoringEvidence, ns, function (row) {
          return _deriveWeightedScore(row);
        })
      : null;

    var rootPath = getRootPath();
    var evidenceLibraryUrl = rootPath + 'evidence/';

    var evidenceContent = '';
    if (combinedEvidence.length) {
      evidenceContent = '<div class="se-ev-grid">' +
        combinedEvidence.map(function(ev){
          var TM_G = window.TM_CONFIG;
          var gradeChar = TM_G && TM_G.isScoringEligible && !TM_G.isScoringEligible(ev)
            ? '' : (ev.grade || '').toUpperCase().charAt(0);
          // Fallback: if no persisted per-row grade, derive from live weighted score + gradeFloors.
          // Logic lives in TM_CONFIG.effectiveGrade — single source shared with evidence-library.js.
          if (!gradeChar) {
            if (TM_G && TM_G.effectiveGrade) {
              var liveScore = _deriveWeightedScore(ev, scoreContext);
              gradeChar = TM_G.effectiveGrade(ev, liveScore);
            }
          }
          var isUngraded = !gradeChar;
          var trustGrade = isUngraded ? '' : gradeChar;

          // Type normalization
          var rawType = (ev.type || 'repo-own');
          if (rawType === 'repo') rawType = 'repo-own';
          if (rawType === 'github-stars') rawType = 'github-stars-own';

          // Notes
          var notesHtml = ev.notes
            ? '<div class="se-ev-notes">' + esc(ev.notes) + '</div>'
            : '';

          // Metrics chips
          var chips = [];
          if (ev.stars)     chips.push('★ ' + _fmtK(ev.stars));
          if (ev.views)     chips.push('👁 ' + _fmtK(ev.views));
          if (ev.citations) chips.push('📄 ' + ev.citations + ' cit.');
          if (ev.reviewers) chips.push(ev.reviewers + ' reviewers');
          if (ev.commits)   chips.push(ev.commits + ' commits');
          var metricsHtml = chips.length
            ? '<div class="se-ev-metrics">' + chips.map(function(c){ return '<span class="se-ev-metric">' + esc(c) + '</span>'; }).join('') + '</div>'
            : '';

          // Fusion-recipe origins display
          var originsHtml = '';
          if (rawType === 'fusion-recipe' && Array.isArray(ev.origins) && ev.origins.length) {
            var originLabel = 'Origins (' + ev.origins.length + ')';
            originsHtml = '<div class="se-ev-origins">' +
              '<span class="se-ev-origins-label">' + esc(originLabel) + '</span>' +
              '<div class="se-ev-origins-chips">' +
              ev.origins.slice(0, 12).map(function(o){
                var slug = o.indexOf('/') !== -1 ? o.split('/').pop() : o;
                return '<span class="se-ev-origin-chip" title="' + esc(o) + '">/' + esc(slug) + '</span>';
              }).join('') +
              (ev.origins.length > 12 ? '<span class="se-ev-origin-chip" style="opacity:0.5">+' + (ev.origins.length - 12) + ' more</span>' : '') +
              '</div>' +
            '</div>';
          }

          // Freshness indicator — only for decay types (benchmark-result, social-signal, peer-review)
          var decayRates = { 'benchmark-result': 0.5, 'social-signal': 0.5, 'peer-review': 0.125 };
          var freshnessHtml = '';
          var decayRate = decayRates[rawType];
          if (decayRate != null) {
            var lastVerified = ev.lastVerified || ev.date || null;
            if (!lastVerified) {
              freshnessHtml = '<span class="se-ev-freshness se-ev-freshness--unverified" title="No lastVerified date — freshness assumed 1.0 but unconfirmed">unverified</span>';
            } else {
              var ageMs = Date.now() - new Date(lastVerified).getTime();
              var ageYrs = ageMs / (1000 * 365.25 * 24 * 3600);
              var factor = Math.max(0, 1 - decayRate * ageYrs);
              if (factor < 0.75) {
                var pct = Math.round((1 - factor) * 100);
                freshnessHtml = '<span class="se-ev-freshness se-ev-freshness--stale" title="Freshness factor ' + factor.toFixed(2) + ' (−' + pct + '% from age)">stale</span>';
              } else {
                freshnessHtml = '<span class="se-ev-freshness se-ev-freshness--fresh" title="Freshness factor ' + factor.toFixed(2) + '">fresh</span>';
              }
            }
          }

          // MAG bar — shows the fully-weighted artifact score (base × weight × freshness × …).
          // (i) tooltip shows the full multiplier chain so users can verify each step.
          var tmRaw      = _deriveTrustNum(ev);       // pre-weight base (used inside tooltip chain)
          var tmWeighted = _deriveWeightedScore(ev, scoreContext);  // post-weight score — displayed on bar
          var skillTm    = ns.trustMagnitude || ns.overallTrustMagnitude || null;
          var barGrade   = trustGrade;
          var tmDisplay  = tmWeighted != null
            ? (Number.isInteger(tmWeighted) ? String(tmWeighted) : parseFloat(tmWeighted).toFixed(1))
            : '—';
          var magTooltipText = _magTooltip(ev, tmRaw, skillTm, scoreContext);
          var magBarHtml = '<div class="se-ev-mag-bar"' +
            (barGrade ? ' data-trust-grade="' + esc(barGrade) + '"' : ' data-trust-grade="none"') + '>' +
            '<span class="se-ev-mag-label">MAG <span class="se-ev-mag-num">' + esc(tmDisplay) + '</span></span>' +
            '<button class="se-ev-mag-info" type="button" title="' + esc(magTooltipText) + '" aria-label="Evidence score details">i</button>' +
          '</div>';

          // Type pill with (i) tooltip from TM_CONFIG
          var TM_CFG = window.TM_CONFIG;
          var typeCfg = TM_CFG ? TM_CFG.TYPES[rawType] : null;
          var typePillTip = typeCfg
            ? (typeCfg.label.toUpperCase() + ' evidence\nFormula: ' + typeCfg.formula +
               '\nweight ×' + typeCfg.weight +
               (typeCfg.cap != null ? '  ·  per-row cap ' + typeCfg.cap : '') +
               (typeCfg.gradeCeiling ? '  ·  ceiling grade ' + typeCfg.gradeCeiling : '') +
               '\nSee: ' + (TM_CFG.RFC.types || TM_CFG.RFC_BASE))
            : rawType;

          // Layer hint: rows pulled from the generic skill registry show a subtle tag
          var layerHint = (ev._layer === 'generic')
            ? '<span class="se-ev-layer-hint" title="Inherited from the generic skill registry">via generic</span>'
            : '';

          // Ungraded: greyed-out missing treatment matching unnamed skill cards
          // Richness drives collage width: wide if has notes/origins/many metrics, compact otherwise
          var hasRichContent = !!(ev.notes || originsHtml || chips.length >= 2);
          var cardClass = 'se-ev-card' + (isUngraded ? ' se-ev-card--ungraded' : '') + (hasRichContent ? ' se-ev-card--wide' : '');

          var EP = window.GaiaEvidenceProvenance;
          var provenanceHtml = EP
            ? EP.renderProvenance(ev, { pillTip: typePillTip, topExtra: layerHint, metaExtra: freshnessHtml })
            : '<div class="se-ev-card-top"><span class="se-ev-eval ev-prov-none">provenance unavailable</span>' + layerHint + '</div>' +
              '<div class="se-ev-card-meta">' + freshnessHtml + '</div>';

          return '<div class="' + cardClass + '">' +
            '<div class="se-ev-card-body">' +
              // Type label, source host, evaluator, date and link: one shared
              // renderer (evidence-provenance.js) so every surface says the same thing.
              provenanceHtml +
              notesHtml +
              metricsHtml +
              originsHtml +
            '</div>' +
            magBarHtml +
          '</div>';
        }).join('') +
        // Ghost placeholder tiles — show ALL missing evidence types, not just padding.
        // Every type slot entices users to submit that type of evidence.
        (function() {
          // Normalize present types so 'repo' and 'repo-own' are treated the same
          var presentTypes = {};
          combinedEvidence.forEach(function(ev) {
            var t = ev.type || '';
            if (t === 'repo') t = 'repo-own';
            if (t === 'github-stars') t = 'github-stars-own';
            presentTypes[t] = true;
          });

          // All 10 canonical types, in display priority order
          var allTypes = [
            'github-stars-own', 'peer-review', 'arxiv', 'benchmark-result',
            'verifier-attestation', 'social-signal', 'proxy-containment',
            'repo-own', 'fusion-recipe', 'self-attestation',
          ];
          var typeLabels = {
            'github-stars-own': 'stars', 'peer-review': 'peer-review',
            'arxiv': 'arxiv', 'benchmark-result': 'benchmark',
            'verifier-attestation': 'verifier', 'social-signal': 'social',
            'proxy-containment': 'proxy', 'repo-own': 'repo',
            'fusion-recipe': 'fusion', 'self-attestation': 'self',
          };

          var TM_G = window.TM_CONFIG;

          var ghostHtml = '';
          allTypes.forEach(function(sugType) {
            if (presentTypes[sugType]) return;   // already has a real card
            var sugLbl = typeLabels[sugType] || sugType;
            // Short description for ghost pill tooltip
            var ghostCfg = TM_G ? TM_G.TYPES[sugType] : null;
            var pillTip = ghostCfg
              ? (ghostCfg.label.toUpperCase() + ' · ' + ghostCfg.formula)
              : sugType;
            ghostHtml += '<div class="se-ev-card se-ev-card--ghost">' +
              '<div class="se-ev-card-body">' +
                '<div class="se-ev-card-top">' +
                  '<span class="ev-type-pill type-' + sugType + '">' + esc(sugLbl) +
                    '<button class="ev-type-pill-info" type="button" title="' + esc(pillTip) + '" aria-label="' + esc(sugType) + ' info" tabindex="-1">i</button>' +
                  '</span>' +
                '</div>' +
                '<div class="se-ev-card-meta">' +
                  '<span class="se-ev-ghost-hint">No evidence yet</span>' +
                '</div>' +
              '</div>' +
              '<div class="se-ev-mag-bar" data-trust-grade="none">' +
                '<span class="se-ev-mag-label">MAG <span class="se-ev-mag-num">—</span></span>' +
              '</div>' +
            '</div>';
          });
          return ghostHtml;
        })() +
      '</div>';
    } else {
      evidenceContent = '<p style="color: var(--muted); font-style: italic; font-size: 0.85rem; margin: 0.5rem 0 0;">No evidence sources registered for this skill.</p>';
    }

    var trustMethodologyUrl = rootPath + 'codex/trust-methodology.html';

    // GSB entrypoint — muted "coming soon" footnote shown when skill has
    // benchmark-result evidence OR is at 3★+. Wrapped in try/catch so a
    // data-shape surprise cannot cascade into the surrounding render.
    // Rendered inside the Evidence section (as the Benchmark entrypoint)
    // rather than after Links, so users find it where evidence lives.
    var gsbHtml = '';
    try {
      var rankNum = parseInt(String(ns.level || '').replace(/\D+/g, ''), 10) || 0;
      var hasBenchmarkEvidence = (ns.evidence || []).some(function(e) {
        return e && e.type === 'benchmark-result';
      });
      if (hasBenchmarkEvidence || rankNum >= 3) {
        gsbHtml = '<div style="margin-top:1.25rem;padding-top:.75rem;border-top:1px solid var(--border,#252830);font-size:0.8rem;color:var(--muted,#64748b);">' +
          '<a href="' + esc(rootPath) + 'benchmarks/" style="color:var(--muted,#64748b);text-decoration:none;" title="Gaia Skill Bench — coming soon">' +
            'Submit to Gaia Skill Bench →' +
          '</a>' +
          ' <span style="color:var(--muted,#64748b);font-size:0.75rem;">[In Design]</span>' +
        '</div>';
      }
    } catch (e) {
      // GSB entrypoint failed silently — do not cascade
    }

    var evidenceHtml = '<div class="se-docs-block">' +
      '<div class="se-ev-section-header">' +
        '<h4>Evidence</h4>' +
        '<div class="se-ev-header-actions">' +
          '<a href="' + esc(trustMethodologyUrl) + '" target="_blank" rel="noopener" class="se-ev-tm-link" title="How Trust Magnitude is calculated">' +
            'Trust Methodology ↗' +
          '</a>' +
          '<a href="' + esc(evidenceLibraryUrl) + '" class="se-ev-tm-link" title="Browse all evidence">' +
            'Library ↗' +
          '</a>' +
          ((!redacted && ns.contributor && ns.contributor !== 'generic')
            ? '<a id="seSubmitEvidenceInline" href="' +
                'https://github.com/gaia-research/gaia-skill-tree/issues/new' +
                '?labels=evidence' +
                '&title=' + encodeURIComponent('Evidence for ' + (ns.id||'')) +
                '&body=' + encodeURIComponent(
                  '## Evidence Submission for `' + (ns.id||'') + '`\n\n' +
                  '**Skill:** ' + (ns.title||ns.name||ns.id||'') + ' (`' + (ns.id||'') + '`)\n' +
                  '**Contributor:** ' + (ns.contributor||'') + '\n\n' +
                  '### Evidence Row(s)\n\n' +
                  '| Type | Source URL | Notes |\n' +
                  '|------|-----------|-------|\n' +
                  '| (e.g. arxiv, github-stars-own) | https://... | |\n\n' +
                  '### Notes\n' +
                  'Add any context that helps a reviewer verify the source (date accessed, star count at time of submission, etc.).\n\n' +
                  'A maintainer will audit the sources and open a registry PR after the evidence pipeline review. See the [Trust Methodology](https://gaiaskilltree.com/codex/trust-methodology.html) for evidence type definitions.'
                ) + '" ' +
                'target="_blank" rel="noopener" class="se-ev-submit-btn" title="Submit evidence for this skill">' +
                '+ Boost this skill\'s rank' +
              '</a>'
            : '') +
        '</div>' +
      '</div>' +
      evidenceContent +
      gsbHtml +
    '</div>';

    var demeritText = (generic && Array.isArray(generic.demerits) && generic.demerits.length)
      ? ('  ·  Demerits: <strong style="color:var(--apex-gold)">' + esc(generic.demerits.join(', ')) + '</strong>')
      : '';
    var skillDefHtml = generic ? '<div class="se-docs-block"><h4>Generic Skill Definition</h4>' +
      '<p style="line-height:1.75;margin-bottom:.8rem">'+esc(generic.description||'')+'</p>' +
      '<p style="font-size:.82rem;color:var(--muted)">Status: <strong style="color:var(--text)">'+esc(generic.status||'provisional')+'</strong>  ·  Level: <strong style="color:var(--text)">'+esc(effectiveLabel(generic)||'')+'</strong>' + demeritText + '</p>' +
    '</div>' : '';

    var agentsHtml = '';
    if (generic && Array.isArray(generic.knownAgents) && generic.knownAgents.length) {
      agentsHtml = '<div class="se-docs-block"><h4>Known Agents</h4><div>' +
        generic.knownAgents.map(function(a){ return '<span class="se-known-agent">'+esc(a)+'</span>'; }).join('') +
      '</div></div>';
    }

    var repoHref = safeHref(repoUrl);
    var linksHtml = '<div class="se-docs-block"><h4>Links</h4>' +
      (repoHref ? '<p style="margin-bottom:.5rem; display:flex; align-items:center; gap:.25rem;"><a style="color:var(--basic); display:flex; align-items:center; gap:.35rem;" href="'+esc(repoHref)+'" target="_blank" rel="noopener">' + _se_icon('github') + ' Repo ↗</a></p>' : '') +
      (issuesUrl ? '<p><a style="color:var(--basic)" href="'+esc(issuesUrl)+'" target="_blank" rel="noopener">Issues ↗</a></p>' : '') +
    '</div>';

    el.innerHTML = '<div class="se-flow-h">' + _se_icon('external-link') + ' Documentation</div>' + skillDefHtml + evidenceHtml + agentsHtml + linksHtml;
    if (window.GaiaEvidenceProvenance) window.GaiaEvidenceProvenance.bindTips(el);
  }

  // ── RENDER FLOWCHART (upgrade path) ─────────────────────────
  function renderFlowchart(ns, generic) {
    var el = document.getElementById('se-upgrade');
    var sm = window._gaiaSkillMap || {};
    var buckets = window._gaiaNamedBuckets || {};
    var allNamed = window._gaiaNamedAll || [];
    var lm = LEVEL_META_SE;

    var genericId = generic ? generic.id : ns.genericSkillRef || ns.id;
    var genericObj = sm[genericId] || generic || { id: genericId, type: ns.type, level: ns.level, name: ns.name };
    // PR3b: READ emitted branch off the named entry (ns.branch); _fcNs carries
    // the generic type only for the starless recompute fallback in _seBranchOf.
    var _fcRank = parseInt(String((ns && ns.level) || '').replace(/\D+/g, ''), 10) || 0;
    var _fcNs = Object.assign({}, ns, { type: (generic && generic.type) || (ns && ns.type) || 'basic' });
    var _fcBranch = _seBranchOf(ns && ns.branch ? ns : _fcNs);
    var suiteCapstoneId = ns.suiteRef || null;
    var suiteCapstone = suiteCapstoneId ? namedEntryById(suiteCapstoneId) : ns;
    var ownSuiteComponents = Array.isArray(ns.suiteComponents) && ns.suiteComponents.length ? ns.suiteComponents.slice() : [];
    var suiteComponents = [];
    if (ownSuiteComponents.length) {
      suiteComponents = ownSuiteComponents.slice();
    } else if (suiteCapstone && Array.isArray(suiteCapstone.suiteComponents) && suiteCapstone.suiteComponents.length) {
      suiteComponents = suiteCapstone.suiteComponents.slice();
    }

    // Slash-name label: contributor in honor-red, skill name in text.
    function namedEntryById(id) {
      for (var i = 0; i < allNamed.length; i++) {
        if (allNamed[i] && allNamed[i].id === id) return allNamed[i];
      }
      return null;
    }

    function createNodeLabel(labelSource, navType, navTarget, level, extraClass) {
      var parts = String(labelSource).split('/');
      var contrib = parts[0] || '';
      var skillName = parts[1] || labelSource;
      var redacted = window.isRedacted && window.isRedacted(level);
      var inner;
      if (contrib && parts.length > 1) {
        // Pre-named/demoted (≤1★): redact the contributor with the slate block.
        var contribHtml = redacted
          ? '<span class="dag-node-label-contrib plaque__redacted-handle" aria-label="Contributor not yet revealed">████████</span>'
          : '<span class="dag-node-label-contrib">' + esc(contrib) + '</span>';
        inner = contribHtml +
                '<span style="color:var(--muted)">/</span>' +
                '<span class="dag-node-label-name">' + esc(skillName) + '</span>';
      } else {
        inner = '<span class="dag-node-label-name">' + esc(labelSource) + '</span>';
      }
      var navAttr = (navType && navTarget) ? ' data-nav-type="' + esc(navType) + '" data-nav-target="' + esc(navTarget) + '"' : '';
      var cls = 'dag-node-label' + (extraClass ? ' ' + extraClass : '');
      return '<div class="' + cls + '"' + navAttr + '>' + inner + '</div>';
    }

    // Filter chip-set for the flowchart canvas. Path is always present (the
    // whole path). Fusion appears only when the skill actually fuses something
    // — i.e. its node has ≥1 prerequisite (a layer below to spotlight); a
    // basic-type skill with no prerequisites has nothing to fuse, so no Fusion
    // lens. Suite appears only when the skill carries suiteComponents.
    // Read-only: reads emitted prerequisites / suiteComponents; no branch/type
    // derivation, no rank-word resolution — segment labels ARE the lens names.
    // data-tip copy is CONTEXT.md-faithful (hover tooltip via CSS).
    function buildFlowActions() {
      var _gen = genericId ? sm[genericId] : null;
      var hasFusion = !!(_gen && Array.isArray(_gen.prerequisites) && _gen.prerequisites.length);
      return '<div class="se-flow-lens" role="tablist" aria-label="Progression view">' +
        '<button type="button" class="se-lens-chip active" data-lens="path" role="tab" aria-selected="true" data-tip="The skills leading to this one.">' +
          'Path' +
        '</button>' +
        (hasFusion
          ? '<button type="button" class="se-lens-chip" data-lens="fusion" role="tab" aria-selected="false" data-tip="Two or more skills combined into a single, higher-complexity skill.">' +
              _se_icon('sparkle') + 'Fusion' +
            '</button>'
          : '') +
        (suiteComponents.length
          ? '<button type="button" class="se-lens-chip" data-lens="suite" role="tab" aria-selected="false" data-tip="Sibling components installed together as one Suite.">' +
              _se_icon('sparkle') + 'Suite' +
            '</button>'
          : '') +
      '</div>';
    }

    // Wire the lens chips. Called after innerHTML set. Path = reset focus;
    // Fusion/Suite = spotlight the respective subgraph via showFusionOnly.
    function wireFlowActions(fusionFocusId, suiteFocusId) {
      var chips = document.querySelectorAll('.se-lens-chip');
      if (!chips.length) return;
      function setActive(lens) {
        chips.forEach(function(c) {
          var on = c.getAttribute('data-lens') === lens;
          c.classList.toggle('active', on);
          c.setAttribute('aria-selected', on ? 'true' : 'false');
        });
      }
      // Canvas lens state lives on the #se-upgrade container so both the
      // in-canvas node accents AND the sibling count chips can key off it:
      // lens-fusion (origins, violet) vs lens-suite (installed handlers, gold).
      function setLens(lens) {
        var host = document.getElementById('se-upgrade');
        if (host) {
          host.classList.remove('lens-fusion', 'lens-suite');
          if (lens === 'fusion' || lens === 'suite') host.classList.add('lens-' + lens);
        }
      }
      function clearFocus() {
        // Restore the full canvas: drop selection/dim/active-path from a prior
        // spotlight so "Path" shows everything.
        document.querySelectorAll('.git-node.selected').forEach(function(n) { n.classList.remove('selected'); });
        document.querySelectorAll('.git-node.show-label').forEach(function(n) { n.classList.remove('show-label'); });
        document.querySelectorAll('.git-node.suite-lit').forEach(function(n) { n.classList.remove('suite-lit'); });
        document.querySelectorAll('.git-path').forEach(function(p) { p.classList.remove('active-path', 'dimmed'); });
        window._selectedFlowNode = null;
      }
      chips.forEach(function(chip) {
        chip.addEventListener('click', function(e) {
          e.stopPropagation();
          var lens = chip.getAttribute('data-lens');
          setActive(lens);
          setLens(lens);
          if (lens === 'path') {
            clearFocus();
          } else if (lens === 'suite') {
            // Suite lens = highlight the installed deliverable set (canonical
            // nodes the suiteComponents resolve to) as a filter over the path.
            if (window.showSuiteOnly && suiteFocusId) window.showSuiteOnly(suiteFocusId);
            else if (window.showFusionOnly) window.showFusionOnly(suiteFocusId || fusionFocusId);
          } else {
            // Fusion lens = direct prerequisite children (one layer down).
            if (window.showFusionOnly) window.showFusionOnly(fusionFocusId);
          }
        });
      });
    }

    var relatedNodes = {};

    // The path is the skill's prerequisite ANCESTRY — the fusion chain leading
    // UP to this skill. We do NOT walk derivatives: downstream skills are not
    // "the path to this one". A basic-type skill (0 prerequisites) therefore
    // renders as just its own apex node — there is nothing to fuse, so there is
    // nothing to show but the skill itself. Fusion-type skills render their
    // full prerequisite tree. (META.md: basic = 0 prereqs, fusion = ≥1.)
    function collectAncestors(id) {
      if (relatedNodes[id]) return;
      var s = sm[id];
      if (!s) return;
      relatedNodes[id] = s;
      (s.prerequisites || []).forEach(collectAncestors);
    }

    if (genericId) {
      relatedNodes[genericId] = sm[genericId] || {id: genericId, name: ns.name, type: ns.type, level: ns.level, prerequisites: generic ? generic.prerequisites : [], derivatives: generic ? generic.derivatives : []};
      (relatedNodes[genericId].prerequisites || []).forEach(collectAncestors);
    }

    var depth = {};
    function getDepth(id) {
      if (depth[id] !== undefined) return depth[id];
      depth[id] = -1;
      var maxPre = 0;
      var node = relatedNodes[id];
      if (node && node.prerequisites) {
        node.prerequisites.forEach(function(pid) {
          if (relatedNodes[pid]) maxPre = Math.max(maxPre, getDepth(pid) + 1);
        });
      }
      depth[id] = maxPre;
      return maxPre;
    }
    Object.keys(relatedNodes).forEach(getDepth);
    
    var maxD = 0;
    Object.values(depth).forEach(function(d) { if (d > maxD) maxD = d; });
    var ranks = [];
    for (var r = 0; r <= maxD; r++) ranks.push([]);
    var apexNodes = [];
    Object.keys(relatedNodes).forEach(function(id) {
      if (depth[id] >= 0) {
        var s = relatedNodes[id];
        if (s.level && String(s.level).indexOf('6') !== -1) {
          apexNodes.push(id);
        } else {
          // Unique is a BRANCH, not a special layout — unique-branch nodes place
          // by depth like any other skill (a basic unique with 0 prereqs is just
          // its own apex at depth 0). No separate void/unique zone.
          ranks[depth[id]].push(id);
        }
      }
    });
    if (apexNodes.length) {
      ranks.push(apexNodes);
      maxD = ranks.length - 1;
    }

    var edges = [];
    Object.keys(relatedNodes).forEach(function(id) {
      var s = relatedNodes[id];
      (s.prerequisites || []).forEach(function(pid) {
        if (relatedNodes[pid]) edges.push({from: pid, to: id});
      });
    });

    // Suite-aware alternate node identity. Path and Fusion keep the original
    // bucket[0] origin labels. Only the Suite lens swaps lit shared nodes to
    // the suite component's own named entry via CSS (lens-suite).
    var suiteMemberByNode = {};   // generic node id -> suite component named entry
    if (suiteComponents.length) {
      var _smSeen = {};
      (function collectSuiteMembers(compList) {
        (compList || []).forEach(function(compNamedId) {
          if (_smSeen[compNamedId]) return;
          _smSeen[compNamedId] = true;
          var entry = namedEntryById(compNamedId);
          if (!entry) return;
          var gid = entry.genericSkillRef;
          // Owner-preferred: the FIRST component to claim a node wins (suite
          // order), and the capstone's own apex node is never overwritten by
          // a component that happens to share its generic ref.
          if (gid && gid !== genericId && !suiteMemberByNode[gid]) suiteMemberByNode[gid] = entry;
          if (Array.isArray(entry.suiteComponents) && entry.suiteComponents.length) {
            collectSuiteMembers(entry.suiteComponents);
          }
        });
      })(suiteComponents);
    }

    var htmlRows = '';
    var fusionFocusId = genericId;
    var suiteFocusId = null;
    
    function hashString(str) {
      var h = 0;
      for (var i = 0; i < str.length; i++) h = Math.imul(31, h) + str.charCodeAt(i) | 0;
      return Math.abs(h);
    }
    
    for (var ri = 0; ri <= maxD; ri++) {
      var rank = ranks[ri];
      if (!rank || !rank.length) continue;
      
      var rowHtml = rank.map(function(id, idx) {
        var s = relatedNodes[id];
        // Scatter: independent X/Y jitter per node so wrapped rows read as an
        // organic cloud, not a grid. Two decorrelated hashes (id, and id+idx
        // salted) keep X and Y from lining up into diagonals. The bottom row
        // (leaf origins) scatters too — previously it was pinned flat (ri===0
        // ? 0), which is what made the widest rank look orderly.
        var hY = hashString(id);
        var hX = hashString(id + '::' + idx + '::x');
        var staggerY = (hY % 96) - 24;          // -24..+71px vertical drift
        var staggerX = (hX % 44) - 22;          // -22..+22px horizontal jitter

        var isMainSkill = (id === genericId || id === ns.id);
        var extraMainClass = isMainSkill ? ' git-node--main' : '';
        // The apex ("you are here") stays anchored — no scatter on the main node.
        if (isMainSkill) { staggerY = 0; staggerX = 0; }

        // Resolve the node's base data: Path and Fusion use the existing
        // bucket[0] named implementation (usually the origin). Suite-specific
        // component identity is rendered as a second label and only revealed by
        // the Suite lens; the base node/color/navigation stay unchanged.
        var namedBucket = buckets[id];
        var suiteMember = suiteMemberByNode[id];
        var nb = namedBucket && namedBucket.length ? namedBucket[0] : null;
        var hasNamed = !!nb;
        // PR3b: dot color from emitted branch; nodeType only for data-type attr (schema 'basic'|'fusion').
        var nodeType = (nb && nb.type) || s.type || 'basic';
        var nodeLevel = (nb && nb.level) || '';
        var _nodeRank = parseInt(String(nodeLevel).replace(/\D+/g, ''), 10) || 0;
        var nodeBranch = nb ? _seBranchOf(nb) : 'standard';
        var dotColor;
        if (hasNamed) {
          if (nodeBranch === 'unique' && _nodeRank >= 4) {
            dotColor = 'var(' + _seUniqueStem(_nodeRank) + ')';
          } else if (nodeBranch === 'suite' && _nodeRank >= 5) {
            dotColor = 'var(--apex-gold)';
          } else {
            dotColor = 'var(--rank-' + _nodeRank + ', var(--muted))';
          }
        } else {
          dotColor = 'var(--muted)';
        }

        // Label source: slash-form for named, raw id for ghost.
        var labelSource = hasNamed ? nb.id : id;
        var suiteLabelHtml = '';
        var hasSuiteAltLabel = !!(suiteMember && suiteMember.id && suiteMember.id !== labelSource);
        if (hasSuiteAltLabel) {
          suiteLabelHtml = createNodeLabel(
            suiteMember.id,
            'named',
            suiteMember.id,
            suiteMember.level || nodeLevel,
            'dag-node-label--suite'
          );
        }

        // Label-click navigation (named → open skill explorer, ghost → propose
        // dialog) rides on createNodeLabel's data-nav-type / data-nav-target and
        // the delegated click listener below; no inline handler is emitted.

        return '<div class="git-node' + extraMainClass + '"' +
            ' data-id="' + esc(id) + '"' +
            ' data-type="' + esc(nodeType) + '"' +
            ' data-branch="' + esc(nodeBranch) + '"' +
            ' data-level="' + esc(nodeLevel) + '"' +
            ' data-ghost="' + (hasNamed ? 'false' : 'true') + '"' +
            ' data-suite-member="' + (hasSuiteAltLabel ? 'true' : 'false') + '"' +
            ' style="--staggerY:' + staggerY + 'px; --staggerX:' + staggerX + 'px"' +
            '>' +
          '<div class="git-commit-dot" style="--dot-color: ' + dotColor + '"></div>' +
          createNodeLabel(labelSource, hasNamed ? 'named' : 'ghost', hasNamed ? nb.id : id, nodeLevel, hasSuiteAltLabel ? 'dag-node-label--origin' : '') +
          suiteLabelHtml +
        '</div>';
      }).join('');
      
      htmlRows += '<div class="se-flowchart-row" data-depth="' + ri + '">' + rowHtml + '</div>';
    }

    // Suite membership as a FILTER over the canonical path — no synthetic
    // nodes. Every suite component is already a node in this DAG (the path is
    // built from the canonical starless-node prereq graph; a named skill sits
    // in a bucket keyed to its node via genericSkillRef). So the Suite lens
    // just needs the set of GENERIC node ids the components resolve to, then
    // lights those already-rendered nodes. Recursive: a component that is
    // itself a suite contributes its own components' generic ids. Read-only:
    // reads suiteComponents + genericSkillRef; no new graph, no derivation.
    var suiteNodeIds = {};   // generic node id -> true (canonical data-id to light)
    if (suiteComponents.length) {
      var _suiteSeen = {};
      (function collectSuiteNodes(compList) {
        (compList || []).forEach(function(compNamedId) {
          if (_suiteSeen[compNamedId]) return;
          _suiteSeen[compNamedId] = true;
          var entry = namedEntryById(compNamedId);
          if (!entry) return;
          var gid = entry.genericSkillRef;
          // Only nodes actually RENDERED on this path can light — in
          // relatedNodes AND placed at a real depth (depth >= 0). A suite may
          // install skills that aren't prerequisites of the capstone; those
          // aren't on this canvas, so we don't claim or count them.
          if (gid && relatedNodes[gid] && depth[gid] >= 0) suiteNodeIds[gid] = true;
          if (Array.isArray(entry.suiteComponents) && entry.suiteComponents.length) {
            collectSuiteNodes(entry.suiteComponents);  // recurse into nested suites
          }
        });
      })(suiteComponents);
      // The skill itself (apex) is part of its own suite deliverable.
      if (genericId && relatedNodes[genericId] && depth[genericId] >= 0) suiteNodeIds[genericId] = true;
      suiteFocusId = genericId;
    }
    var suiteNodeCount = Object.keys(suiteNodeIds).length;

    // Lens-scoped count chips: each carries data-lens so CSS reveals it only
    // when its lens is active (fusion count under Fusion, suite count under
    // Suite; both hidden under Path). Copy reflects the framing — Fusion counts
    // origins combined, Suite counts installed handler components. Read-only:
    // the counts come from already-collected prerequisites / suiteComponents.
    var fusionLabels = [];
    if (relatedNodes[genericId] && relatedNodes[genericId].prerequisites && relatedNodes[genericId].prerequisites.length >= 2) {
      var _pc = relatedNodes[genericId].prerequisites.length;
      fusionLabels.push('<div class="se-fusion-label" data-lens="fusion">' + _se_icon('sparkle') + ' Fusion of ' + _pc + ' origin skill' + (_pc === 1 ? '' : 's') + '</div>');
    }
    if (suiteComponents.length) {
      // Count = the lit deliverable set on this path (matches suite-lit dots).
      var _sc = suiteNodeCount;
      fusionLabels.push('<div class="se-fusion-label" data-lens="suite">' + _se_icon('sparkle') + ' Suite: ' + _sc + ' skill' + (_sc === 1 ? '' : 's') + ' on this path</div>');
    }
    var fusionHtml = fusionLabels.join('');

    // ── Suite Components side panel ────────────────────────────────────────
    // A compact, transparent, non-obtrusive roster of every declared
    // suiteComponent, parked in a quiet rail OUTSIDE the Progression Path
    // canvas padding (never overlapping / underneath the flowchart) and
    // COLLAPSED by default (native <details> without `open`). It stacks below
    // on narrow/mobile via CSS. Rows list the suite's own deliverables as
    // slash-skill names only — never generic origin names, never full display
    // names. Nested suites are shown with simple indentation + a small
    // "suite" badge.
    //
    // Clicking a row FOCUSES the matching graph node (same behavior as
    // clicking the node itself, via window.selectFlowNode on the component's
    // genericSkillRef) — it NEVER navigates / opens a component explorer. When
    // the component's node isn't on the current path, the row is a soft no-op
    // and is marked unavailable unobtrusively (dimmed, aria-disabled). It does
    // not touch the flowchart data, the Fusion logic, or the lens filters.
    var suiteListHtml = '';
    if (ownSuiteComponents.length) {
      var _slSeen = {};
      var _slRows = [];
      (function collectSuiteList(compList, listDepth) {
        (compList || []).forEach(function(compNamedId) {
          if (_slSeen[compNamedId]) return;      // one row per component
          _slSeen[compNamedId] = true;
          var entry = namedEntryById(compNamedId);
          var slug = String(compNamedId).split('/').pop();
          var nested = !!(entry && Array.isArray(entry.suiteComponents) && entry.suiteComponents.length);
          // Map each component to the generic node it lights, then check the
          // node is actually rendered on this path (relatedNodes is the render
          // set). Only on-path rows get a focus target; off-path rows no-op.
          var nodeRef = (entry && entry.genericSkillRef) || '';
          var onPath = !!(nodeRef && relatedNodes[nodeRef]);
          _slRows.push({
            id: compNamedId,
            slash: '/' + slug,
            depth: Math.min(listDepth, 3),   // clamp indent so deep nests stay readable
            isSuite: nested,
            nodeRef: nodeRef,
            onPath: onPath
          });
          if (nested) collectSuiteList(entry.suiteComponents, listDepth + 1);
        });
      })(ownSuiteComponents, 0);

      var _slItemsHtml = _slRows.map(function(row) {
        var nestBadge = row.isSuite
          ? ' <span class="se-suite-list__badge" title="Nested suite">suite</span>'
          : '';
        // On-path rows carry data-focus-node + button semantics so a click
        // focuses the node. Off-path rows are inert and marked unavailable.
        var focusAttr = (row.onPath && row.nodeRef)
          ? ' data-focus-node="' + esc(row.nodeRef) + '" role="button" tabindex="0" title="Focus this node on the path"'
          : ' aria-disabled="true" title="Not on the current path"';
        var offCls = (row.onPath && row.nodeRef) ? '' : ' se-suite-list__item--off';
        return '<li class="se-suite-list__item' + offCls + '" data-depth="' + row.depth + '"' + focusAttr + '>' +
          '<span class="se-suite-list__slash">' + esc(row.slash) + nestBadge + '</span>' +
        '</li>';
      }).join('');

      suiteListHtml =
        '<details class="se-suite-list" aria-label="Suite components">' +
          '<summary class="se-suite-list__head">' + _se_icon('view-list') +
            '<span>Suite Components</span><span class="se-suite-list__count">' + _slRows.length + '</span>' +
          '</summary>' +
          '<ul class="se-suite-list__scroll">' + _slItemsHtml + '</ul>' +
        '</details>';
    }

    el.innerHTML = '<div class="se-flow-h">' +
        '<span class="se-flow-h__lede">' + _se_icon('sparkle') +
          '<span class="se-flow-eyebrow">Progression</span>' +
          '<span class="se-flow-title">Path</span>' +
        '</span>' + buildFlowActions() + '</div>' +
      '<div class="se-flow-body' + (suiteListHtml ? ' has-suite-list' : '') + '">' +
        '<div class="se-flowchart-wrap" id="seFlowWrap">' +
          '<div class="se-flowchart-rows">' + htmlRows + '</div>' +
          '<svg class="se-flowchart-svg" id="seFlowSvg"></svg>' +
        '</div>' +
        suiteListHtml +
      '</div>' +
      fusionHtml;

    wireFlowActions(fusionFocusId, suiteFocusId);

    // Centralized event delegation for the flowchart
    if (!el._flowWired) {
      el.addEventListener('click', function(e) {
        // Suite Components roster: a row click ONLY focuses the matching graph
        // node (same as clicking that node) — never navigation. Off-path rows
        // have no data-focus-node and are ignored (soft no-op).
        var suiteRow = e.target.closest('.se-suite-list__item[data-focus-node]');
        if (suiteRow) {
          e.stopPropagation();
          var focusRef = suiteRow.getAttribute('data-focus-node');
          if (focusRef && window.selectFlowNode) {
            window.selectFlowNode(focusRef);
            var focusEl = document.querySelector('.git-node[data-id="' + focusRef.replace(/\\/g,'\\\\').replace(/"/g, '\\"') + '"]');
            if (focusEl && focusEl.scrollIntoView) focusEl.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'nearest' });
          }
          return;
        }
        var node = e.target.closest('.git-node');
        if (node && node.dataset.id) {
          if (window.selectFlowNode) window.selectFlowNode(node.dataset.id);
          return;
        }
        var label = e.target.closest('.dag-node-label');
        if (label && label.dataset.navType && label.dataset.navTarget) {
          e.stopPropagation();
          var target = label.dataset.navTarget;
          if (label.dataset.navType === 'named') {
            openExplorer(target);
          } else {
            var sm = window._gaiaSkillMap || {};
            var g = sm[target];
            if (g && typeof window.openUnnamedPopup === 'function') window.openUnnamedPopup(g);
          }
        }
      });
      el.addEventListener('keydown', function(e) {
        // Keyboard parity for focusable suite rows: Enter/Space focuses the
        // node, mirroring the click handler. Still never navigation.
        if (e.key !== 'Enter' && e.key !== ' ' && e.key !== 'Spacebar') return;
        var suiteRow = e.target.closest('.se-suite-list__item[data-focus-node]');
        if (!suiteRow) return;
        e.preventDefault();
        var focusRef = suiteRow.getAttribute('data-focus-node');
        if (focusRef && window.selectFlowNode) {
          window.selectFlowNode(focusRef);
          var focusEl = document.querySelector('.git-node[data-id="' + focusRef.replace(/\\/g,'\\\\').replace(/"/g, '\\"') + '"]');
          if (focusEl && focusEl.scrollIntoView) focusEl.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'nearest' });
        }
      });
      el.addEventListener('mouseover', function(e) {
        var node = e.target.closest('.git-node');
        if (node && node.dataset.id) {
          if (!window._selectedFlowNode && window.highlightPaths) window.highlightPaths(node.dataset.id);
        }
      });
      el.addEventListener('mouseout', function(e) {
        var node = e.target.closest('.git-node');
        if (node && node.dataset.id) {
          if (!window._selectedFlowNode && window.unhighlightPaths) window.unhighlightPaths();
        }
      });
      el._flowWired = true;
    }

    setTimeout(function(){ drawFlowEdges(edges, suiteNodeIds); }, 80);
  }

  function drawFlowEdges(edges, suiteNodeIds) {
    var wrap = document.getElementById('seFlowWrap');
    var svg = document.getElementById('seFlowSvg');
    if (!wrap || !svg) return;
    svg.innerHTML = '';
    var wRect = wrap.getBoundingClientRect();
    var sourceOuts = {};
    var targetIns = {};
    (edges || []).forEach(function(e) {
      sourceOuts[e.from] = (sourceOuts[e.from] || 0) + 1;
      targetIns[e.to] = (targetIns[e.to] || 0) + 1;
    });
    var curSourceOut = {};
    var curTargetIn = {};
    
    // Attach edges for hover highlighting
    window._currentDagEdges = edges || [];
    window.highlightPaths = function(nodeId) {
      document.querySelectorAll('.git-path').forEach(function(p) { p.classList.remove('active-path'); });
      var edgesMap = window._currentDagEdges;
      function trace(id) {
        edgesMap.forEach(function(e) {
          if (e.to === id) {
            var p = document.getElementById('path-' + e.from + '-' + e.to);
            if (p) p.classList.add('active-path');
            trace(e.from); // trace down to prerequisites
          }
        });
      }
      trace(nodeId);
    };
    window.unhighlightPaths = function() {
      if (!window._selectedFlowNode) {
        document.querySelectorAll('.git-path').forEach(function(p) { p.classList.remove('active-path', 'dimmed'); });
        document.querySelectorAll('.git-node.show-label').forEach(function(n) { n.classList.remove('show-label'); });
      }
    };

    if (!window._seClickHandlerAdded) {
      document.addEventListener('click', function(e) {
        var clickedNode = e.target.closest('.git-node');
        if (!clickedNode && !e.target.closest('.se-flowchart-wrap')) {
          window._selectedFlowNode = null;
          document.querySelectorAll('.git-node.selected').forEach(function(n) { n.classList.remove('selected'); });
          document.querySelectorAll('.git-node.show-label').forEach(function(n) { n.classList.remove('show-label'); });
          document.querySelectorAll('.git-path.dimmed').forEach(function(p) { p.classList.remove('dimmed'); });
          window.unhighlightPaths && window.unhighlightPaths();
        }
      });
      window._seClickHandlerAdded = true;
    }

    window.selectFlowNode = function(nodeId) {
      var relatedNodes = window.getSeRelatedNodes(nodeId, edges);

      document.querySelectorAll('.git-node.selected').forEach(function(n) { n.classList.remove('selected'); });
      document.querySelectorAll('.git-node.show-label').forEach(function(n) { n.classList.remove('show-label'); });

      var node = document.querySelector('.git-node[data-id="' + nodeId.replace(/\\/g,'\\\\').replace(/"/g, '\\"') + '"]');
      if (node) {
        node.classList.add('selected');
        window._selectedFlowNode = nodeId;
        window.highlightPaths && window.highlightPaths(nodeId);
        window.dimUnrelatedFlowPaths && window.dimUnrelatedFlowPaths(nodeId, edges);
      }
    };
    window._selectedFlowNode = null;

    var edgeMap = {};
    (edges || []).forEach(function(e) {
      var id = 'path-' + e.from + '-' + e.to;
      if (!edgeMap[id]) edgeMap[id] = e;
    });

    window.getSeRelatedNodes = function(nodeId, edgeList) {
      var related = {};
      related[nodeId] = true;

      function traceUp(id) {
        (edgeList || []).forEach(function(e) {
          if (e.to === id && !related[e.from]) {
            related[e.from] = true;
            traceUp(e.from);
          }
        });
      }

      function traceDown(id) {
        (edgeList || []).forEach(function(e) {
          if (e.from === id && !related[e.to]) {
            related[e.to] = true;
            traceDown(e.to);
          }
        });
      }

      traceUp(nodeId);
      traceDown(nodeId);
      return related;
    };

    window.dimUnrelatedFlowPaths = function(nodeId, edgeList) {
      var relatedNodes = window.getSeRelatedNodes(nodeId, edgeList);
      document.querySelectorAll('.git-path').forEach(function(p) {
        p.classList.remove('dimmed');
      });

      (edgeList || []).forEach(function(e) {
        if (!relatedNodes[e.from] || !relatedNodes[e.to]) {
          var pathId = 'path-' + e.from + '-' + e.to;
          var p = document.getElementById(pathId);
          if (p) p.classList.add('dimmed');
        }
      });

      Object.keys(relatedNodes).forEach(function(id) {
        var node = document.querySelector('.git-node[data-id="' + id.replace(/\\/g,'\\\\').replace(/"/g, '\\"') + '"]');
        if (node) node.classList.add('show-label');
      });
    };

    // Fusion lens: spotlight the focus node and ONLY its direct prerequisite
    // children one layer below — the immediate skills that fuse INTO this node
    // (its makeup). Not the full recursive ancestry; "fusion" means the
    // one-layer-down composition of THIS node. Deeper origins and sibling
    // branches dim. Read-only: walks emitted prereq edges, no derivation.
    // Cross-contributor origins that share a node ARE allowed here (unlike the
    // owner-bounded Suite lens).
    window.showFusionOnly = function(nodeId) {
      var lit = {};
      lit[nodeId] = true;
      (edges || []).forEach(function(e) {
        if (e.to === nodeId) lit[e.from] = true;   // direct children (depth -1)
      });

      document.querySelectorAll('.git-node.selected').forEach(function(n) { n.classList.remove('selected'); });
      document.querySelectorAll('.git-node.show-label').forEach(function(n) { n.classList.remove('show-label'); });
      document.querySelectorAll('.git-node.suite-lit').forEach(function(n) { n.classList.remove('suite-lit'); });
      document.querySelectorAll('.git-path').forEach(function(p) { p.classList.remove('active-path','dimmed'); });

      var focus = document.querySelector('.git-node[data-id="' + nodeId.replace(/\\/g,'\\\\').replace(/"/g, '\\"') + '"]');
      if (focus) focus.classList.add('selected');
      window._selectedFlowNode = nodeId;

      (edges || []).forEach(function(e) {
        var active = (e.to === nodeId && lit[e.from]);
        var p = document.getElementById('path-' + e.from + '-' + e.to);
        if (!p) return;
        if (active) p.classList.add('active-path');
        else p.classList.add('dimmed');
      });

      Object.keys(lit).forEach(function(id) {
        var n = document.querySelector('.git-node[data-id="' + id.replace(/\\/g,'\\\\').replace(/"/g, '\\"') + '"]');
        if (n) n.classList.add('show-label');
      });
    };

    // Suite lens: highlight the installed DELIVERABLE set as a FILTER over the
    // canonical path — no synthetic nodes. suiteNodeIds is the set of generic
    // node ids the components (recursively) resolve to, computed at render time
    // from suiteComponents + genericSkillRef. Those nodes are ALREADY on the
    // canvas (the path is the canonical prereq graph). We light their dots
    // (gold ring) and dim the rest. Owner-bounded by construction (suite
    // recursion never crosses a contributor namespace). Labels reveal on hover
    // — the set can be large. Read-only: the set was built from emitted fields.
    window.showSuiteOnly = function(focusId) {
      var inSuite = suiteNodeIds || {};

      document.querySelectorAll('.git-node.selected').forEach(function(n) { n.classList.remove('selected'); });
      document.querySelectorAll('.git-node.show-label').forEach(function(n) { n.classList.remove('show-label'); });
      document.querySelectorAll('.git-node.suite-lit').forEach(function(n) { n.classList.remove('suite-lit'); });
      document.querySelectorAll('.git-path').forEach(function(p) { p.classList.remove('active-path','dimmed'); });

      var focus = document.querySelector('.git-node[data-id="' + String(focusId).replace(/\\/g,'\\\\').replace(/"/g, '\\"') + '"]');
      if (focus) focus.classList.add('selected');
      window._selectedFlowNode = focusId;

      // Active edges = both endpoints in the suite set; everything else dims.
      (edges || []).forEach(function(e) {
        var inSet = inSuite[e.from] && inSuite[e.to];
        var p = document.getElementById('path-' + e.from + '-' + e.to);
        if (!p) return;
        if (inSet) p.classList.add('active-path');
        else p.classList.add('dimmed');
      });

      // Light the deliverable dots AND reveal their labels — the suite shows
      // exactly which skills install, named.
      Object.keys(inSuite).forEach(function(id) {
        var n = document.querySelector('.git-node[data-id="' + id.replace(/\\/g,'\\\\').replace(/"/g, '\\"') + '"]');
        if (n) { n.classList.add('suite-lit'); n.classList.add('show-label'); }
      });
      if (focus) focus.classList.add('show-label');
    };

    // Layout thrashing optimization: Pre-calculate all node rects in a single pass
    // to avoid interleaved read/write DOM operations inside the loop.
    var nodeRects = {};
    var nodeEls = {};
    (edges || []).forEach(function(e) {
      if (!nodeEls[e.from]) {
        var el = wrap.querySelector('.git-node[data-id="' + e.from + '"]');
        if (el) {
          nodeEls[e.from] = el;
          var dot = el.querySelector('.git-commit-dot');
          nodeRects[e.from] = (dot || el).getBoundingClientRect();
        }
      }
      if (!nodeEls[e.to]) {
        var el = wrap.querySelector('.git-node[data-id="' + e.to + '"]');
        if (el) {
          nodeEls[e.to] = el;
          var dot = el.querySelector('.git-commit-dot');
          nodeRects[e.to] = (dot || el).getBoundingClientRect();
        }
      }
    });

    var fragment = document.createDocumentFragment();

    (edges || []).forEach(function(e, i) {
      var fromEl = nodeEls[e.from];
      var toEl   = nodeEls[e.to];
      if (!fromEl || !toEl || !nodeRects[e.from] || !nodeRects[e.to]) return;

      var fr = nodeRects[e.from];
      var tr = nodeRects[e.to];

      var fx = fr.left + fr.width/2 - wRect.left + wrap.scrollLeft;
      var fy = fr.top + fr.height/2 - wRect.top + wrap.scrollTop;
      var tx = tr.left + tr.width/2 - wRect.left + wrap.scrollLeft;
      var ty = tr.top + tr.height/2 - wRect.top + wrap.scrollTop;

      var dx = tx - fx;
      var dy = ty - fy;

      // Organic S-curve: control points pull vertically out of each endpoint,
      // creating a flowing vein / river-branch appearance instead of sharp elbows.
      var ctrlDist = Math.abs(dy) * 0.25 + Math.abs(dx) * 0.05;
      var d = 'M' + fx + ',' + fy +
              ' C' + fx + ',' + (fy + ctrlDist) +
              ' ' + tx + ',' + (ty - ctrlDist) +
              ' ' + tx + ',' + ty;

      // Edge color follows the RANK of the PARENT node — the higher-rank skill
      // the edge feeds INTO (e.to / toEl), not the prerequisite it comes from.
      // The parent owns the tree, so its rank wins. Ranks only, mirroring the
      // Progression Timeline and the /named/ flow. Read the parent's emitted
      // data-level (e.g. "3★" or "3"); the CSS keys .git-path on [data-rank].
      var toLevel = toEl.getAttribute('data-level') || '';
      var lvlMatch = String(toLevel).match(/\d/);
      var fromRank = lvlMatch ? Math.min(6, parseInt(lvlMatch[0], 10)) : 0;

      var path = document.createElementNS('http://www.w3.org/2000/svg','path');
      path.setAttribute('id', 'path-' + e.from + '-' + e.to);
      path.setAttribute('d', d);
      path.setAttribute('class', 'git-path');
      path.setAttribute('data-rank', String(fromRank));
      fragment.appendChild(path);
    });

    svg.appendChild(fragment);
  }

  // ── RENDER TIMELINE ──────────────────────────────────────────
  var SE_ACTION_ICON = {
    rank_up: '↑', ascend: '✦', name: '@', fuse: '⊕',
    push: '+', evidence: '✓', demote: '↓', propose: '◆',
    bond: '⊙', register: '◎', commit: '·',
    verified: '✓', disputed: '⚠', evidence_added: '⊕'
  };

  function demeritLabel(id) {
    var labels = {
      'niche-integration': 'Niche Integration',
      'experimental-feature': 'Experimental Feature',
      'heavyweight-dependency': 'Heavyweight Dependency',
    };
    return labels[id] || String(id || '').replace(/-/g, ' ');
  }

  function demeritTimelineEvents(generic) {
    if (!generic || !Array.isArray(generic.demerits) || !generic.demerits.length) return [];
    return [{
      date: '2026-05-09',
      action: 'demote',
      msg: 'Demerit noted: ' + generic.demerits.map(demeritLabel).join(', '),
      sha: 'e336695',
    }];
  }

  function structuredTimelineEvents(node) {
    if (!node || !Array.isArray(node.timeline) || !node.timeline.length) return [];
    return node.timeline.map(function(t) {
      return {
        date: (t.timestamp || t.date || '').slice(0, 10),
        action: t.action || 'commit',
        msg: t.details || (t.action ? t.action.replace('_', ' ') : ''),
        sha: '',
        contributor: t.contributor || '',
      };
    });
  }

  function mergeTimeline(evts, generic, ns) {
    var all = (evts || [])
      .concat(demeritTimelineEvents(generic))
      .concat(structuredTimelineEvents(generic))
      .concat(structuredTimelineEvents(ns));
    // Deduplicate by date+action+msg
    var seen = {};
    var deduped = [];
    all.forEach(function(ev) {
      var key = (ev.date || '') + '|' + (ev.action || 'commit') + '|' + (ev.msg || '').slice(0, 60);
      if (!seen[key]) { seen[key] = true; deduped.push(ev); }
    });
    return deduped.sort(function(a, b) {
      return String(b.date || '').localeCompare(String(a.date || ''));
    });
  }

  function renderTimeline(ns, generic) {
    var el = document.getElementById('se-changelog');
    el.innerHTML = '<div class="se-flow-h">' + _se_icon('hud-toggle') + ' Evolution Changelog</div><div class="se-empty">Loading history…</div>';
    var parts = ns.id.split('/');
    var contributor = parts[0], skillName = parts[1] || '';
    var apiUrl = 'https://api.github.com/repos/' + REPO_SLUG +
      '/commits?path=registry%2Fnamed%2F' + contributor + '%2F' + skillName + '.md&per_page=20';
    fetch(apiUrl)
      .then(function(r){ if(!r.ok) throw new Error(r.status); return r.json(); })
      .then(function(commits){
        if (!Array.isArray(commits) || !commits.length) {
          var evts = [];
          if (ns.createdAt) evts.push({ date: ns.createdAt, action: 'push', msg: 'Skill created', sha: '' });
          if (ns.updatedAt && ns.updatedAt !== ns.createdAt) evts.push({ date: ns.updatedAt, action: 'commit', msg: 'Skill updated', sha: '' });
          renderTimelineEvents(el, mergeTimeline(evts, generic, ns));
          return;
        }
        var evts = commits.map(function(c){
          return {
            date: (c.commit && c.commit.author && c.commit.author.date) ? c.commit.author.date.slice(0,10) : '',
            action: 'commit',
            msg: (c.commit && c.commit.message) ? c.commit.message.split('\n')[0] : '',
            sha: c.sha ? c.sha.slice(0,7) : ''
          };
        });
        renderTimelineEvents(el, mergeTimeline(evts, generic, ns));
      })
      .catch(function(){
        var evts = [];
        if (ns.createdAt) evts.push({ date: ns.createdAt, action: 'push', msg: 'Skill created', sha: '' });
        if (ns.updatedAt && ns.updatedAt !== ns.createdAt) evts.push({ date: ns.updatedAt, action: 'commit', msg: 'Skill updated', sha: '' });
        renderTimelineEvents(el, mergeTimeline(evts, generic, ns));
      });
  }

  function renderTimelineEvents(el, evts) {
    if (!evts.length) { el.innerHTML = '<div class="se-flow-h">' + _se_icon('hud-toggle') + ' Evolution Changelog</div><div class="se-empty">No history available.</div>'; return; }

    // Group consecutive events that share the same action type.
    // A group of 1 renders as a normal single event.
    // A group of N>1 renders as an expandable cluster.
    var groups = [];
    evts.forEach(function(ev) {
      var action = ev.action || 'commit';
      var last = groups.length ? groups[groups.length - 1] : null;
      if (last && last.action === action) {
        last.events.push(ev);
      } else {
        groups.push({ action: action, events: [ev] });
      }
    });

    var html = '<div class="se-flow-h">' + _se_icon('hud-toggle') + ' Evolution Changelog</div><div class="se-timeline">';

    groups.forEach(function(group, gi) {
      var action = group.action;
      var icon = SE_ACTION_ICON[action] || '·';
      var actionLabel = action.replace(/_/g, ' ');
      var evs = group.events;

      if (evs.length === 1) {
        // Single event — normal row
        var ev = evs[0];
        var contributorHtml = ev.contributor
          ? '<span class="se-tl-contributor">@' + esc(ev.contributor) + '</span> '
          : '';
        html += '<div class="se-tl-event">' +
          '<div class="se-tl-dot" data-action="' + esc(action) + '"></div>' +
          '<div class="se-tl-body">' +
            '<div class="se-tl-row">' +
              '<span class="se-tl-action" data-action="' + esc(action) + '"><span class="se-tl-action-icon">' + icon + '</span>' + esc(actionLabel) + '</span>' +
              '<span class="se-tl-date">' + esc(ev.date || '') + '</span>' +
            '</div>' +
            '<div class="se-tl-msg">' + contributorHtml + esc(ev.msg || '') + '</div>' +
            (ev.sha ? '<div class="se-tl-sha">' + esc(ev.sha) + '</div>' : '') +
          '</div>' +
        '</div>';
      } else {
        // Grouped cluster — show first event + collapsed rest
        var first = evs[0];
        var last  = evs[evs.length - 1];
        var dateRange = last.date && first.date && last.date !== first.date
          ? esc(last.date) + ' – ' + esc(first.date)
          : esc(first.date || '');
        var groupId = 'se-tl-group-' + gi;

        // Inner collapsed events (all but first)
        var innerHtml = evs.slice(1).map(function(ev) {
          var ch = ev.contributor
            ? '<span class="se-tl-contributor">@' + esc(ev.contributor) + '</span> '
            : '';
          return '<div class="se-tl-group-item">' +
            '<span class="se-tl-date se-tl-group-date">' + esc(ev.date || '') + '</span>' +
            '<div class="se-tl-msg se-tl-group-msg">' + ch + esc(ev.msg || '') + '</div>' +
            (ev.sha ? '<div class="se-tl-sha">' + esc(ev.sha) + '</div>' : '') +
          '</div>';
        }).join('');

        var firstContributor = first.contributor
          ? '<span class="se-tl-contributor">@' + esc(first.contributor) + '</span> '
          : '';

        html += '<div class="se-tl-event se-tl-event--group">' +
          '<div class="se-tl-dot se-tl-dot--group" data-action="' + esc(action) + '">' +
            '<span class="se-tl-group-count">' + evs.length + '</span>' +
          '</div>' +
          '<div class="se-tl-body">' +
            '<div class="se-tl-row">' +
              '<span class="se-tl-action" data-action="' + esc(action) + '"><span class="se-tl-action-icon">' + icon + '</span>' + esc(actionLabel) + '</span>' +
              '<span class="se-tl-group-badge">' + evs.length + ' events</span>' +
              '<span class="se-tl-date">' + dateRange + '</span>' +
            '</div>' +
            '<div class="se-tl-msg">' + firstContributor + esc(first.msg || '') + '</div>' +
            (first.sha ? '<div class="se-tl-sha">' + esc(first.sha) + '</div>' : '') +
            '<details class="se-tl-group-details" id="' + groupId + '">' +
              '<summary class="se-tl-group-toggle">Show all ' + evs.length + ' ' + esc(actionLabel) + ' events</summary>' +
              '<div class="se-tl-group-inner">' + innerHtml + '</div>' +
            '</details>' +
          '</div>' +
        '</div>';
      }
    });

    html += '</div>';
    el.innerHTML = html;
  }

  // ── RENDER TRUST MAGNITUDE ────────────────────────────────────────────
  // Phase 1.5 I6 — TM card in the Skill Explorer modal.
  // Uses data from named-skills.json: trustMagnitude, overallTrustGrade,
  // apexGateStatus (written by generateNamedIndex.py _inject_trust_grades).
  // All referenced helpers (_se_icon, esc) are in THIS IIFE (#1). Mount
  // point #se-tm is declared in SE_BODY_SKELETON above. Wrapped in
  // _safeRender at the call site so a throw here cannot cascade.
  function renderTrustMagnitude(ns) {
    var el = document.getElementById('se-tm');
    if (!el) return;

    var tm = ns.trustMagnitude;
    var grade = ns.overallTrustGrade || null;
    var apexStatus = ns.apexGateStatus || null;

    // Skip the section entirely if TM is zero and no apex status
    if ((tm == null || tm <= 0) && !apexStatus) {
      el.innerHTML = '';
      return;
    }

    var tmDisplay = (tm != null && tm > 0) ? Number(tm).toFixed(1) : '—';
    var gradeAttr = grade ? ' data-grade="' + esc(grade) + '"' : '';
    var gradeLabel = grade ? grade : '—';

    var html = '<div class="se-flow-h">' + _se_icon('hud-toggle') + ' Trust Magnitude</div>';

    html += '<div class="tm-card-value" style="margin: 0.6rem 0 0.85rem;">' +
      '<span class="tm-card-number">' + esc(tmDisplay) + '</span>' +
      '<span class="tm-badge"' + gradeAttr + '>' + esc(gradeLabel) + '</span>' +
    '</div>';

    if (apexStatus) {
      var PREDICATE_LABELS = {
        aGradedOriginsGte5:          'A-graded origins ≥ 5',
        sourceTenureDaysGte180AorS:  'Source tenure ≥ 180 days (A or S)',
        directNestedSuiteGte1:       'Direct nested suite ≥ 1',
        depth2OnlyReachableGte1:     'Depth-2-only reachable ≥ 1',
        overallGradeS:               'Overall grade S',
        apexPromotionPrSigned:       'Apex promotion PR signed',
        crossOrgVerifier:            'Cross-org verifier',
        systemWideCap:               'System-wide cap',
      };
      var FLAGGED_OFF_SE = ['crossOrgVerifier', 'systemWideCap'];

      html += '<div style="font-size:0.7rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);font-family:var(--font-mono);margin-bottom:.5rem;">Apex Gate Predicates</div>';
      html += '<ul class="apex-gate-checklist">';

      var predicates = Object.keys(PREDICATE_LABELS);
      for (var i = 0; i < predicates.length; i++) {
        var key = predicates[i];
        var val = apexStatus[key];
        var predicateLabel = PREDICATE_LABELS[key] || key;
        var icon, iconClass, noteHtml;

        if (val === null || val === undefined || FLAGGED_OFF_SE.indexOf(key) !== -1) {
          icon = '—';
          iconClass = 'apex-off';
          noteHtml = '<span class="apex-predicate-note">feature-flagged off (2026-Q4 review)</span>';
        } else if (val === true) {
          icon = '✓';
          iconClass = 'apex-pass';
          noteHtml = '';
        } else {
          icon = '✗';
          iconClass = 'apex-fail';
          noteHtml = '';
        }

        html += '<li>' +
          '<span class="' + iconClass + '">' + icon + '</span>' +
          '<span>' +
            '<span class="apex-predicate-name">' + esc(predicateLabel) + '</span>' +
            noteHtml +
          '</span>' +
        '</li>';
      }
      html += '</ul>';
    } else {
      html += '<div class="se-empty" style="font-style:italic;">Apex gate status not yet computed for this skill.</div>';
    }

    el.innerHTML = html;
  }

  function renderVariants(ns) {
    var el = document.getElementById('se-upgrade');
    if (!el) return;
    
    // Wire up variant clicks via delegation
    if (!el._wired) {
      el.addEventListener('click', function(e) {
        var item = e.target.closest('.se-variant-item');
        if (item && item.dataset.id) {
          openExplorer(item.dataset.id);
        }
      });
      el._wired = true;
    }

    if (!ns.variants || !ns.variants.length) { el.innerHTML = ''; return; }
    
    var html = '<div class="se-variants-list">' +
      '<div class="se-flow-h">' + _se_icon('view-list') + ' Other Implementations (' + ns.variants.length + ')</div>' +
      '<div class="se-variants-grid">' +
        ns.variants.map(function(v) {
          return '<div class="se-variant-item" data-id="' + esc(v.id) + '">' +
            '<span class="se-variant-handle">@' + esc(v.contributor) + '</span>' +
            '<span class="se-variant-level">' + esc(v.level) + '</span>' +
          '</div>';
        }).join('') +
      '</div></div>';
    el.innerHTML = html;
  }

  // ── MAIN OPEN / CLOSE ────────────────────────────────────────
  // E1: glyph is now branch-derived; TYPE_GLYPH kept only for the 'basic'/'fusion'
  // schema types (the only valid values). Rank-derived branches (suite, unique)
  // override the glyph via GaiaSemantics.
  var TYPE_GLYPH = { basic: '○', fusion: '◆' };

  // Return the correct rank medallion glyph for a skill. Reads the emitted
  // medallion (GaiaSemantics.medallionOf) when present, else the fallback
  // resolver; a starless generic object degrades to the schema TYPE_GLYPH.
  function skillGlyph(skill) {
    if (window.GaiaSemantics && typeof window.GaiaSemantics.medallionOf === 'function') {
      var m = window.GaiaSemantics.medallionOf(skill);
      if (m) return m;
    }
    return TYPE_GLYPH[skill.type] || '○';
  }

  window.openUnnamedPopup = function(skill) {
    var pop = document.getElementById('unnamedSkillPopup');
    if (!pop) return;
    var glyph = skillGlyph(skill);
    // Glyph colour from the emitted/derived branch via the shared branch→token
    // map (_seBranchColor). Standard→--tier-basic, suite→--apex-gold,
    // unique→its own rank rung (--rank-{4,5,6}-unique) — never --tier-<type>
    // (type is basic|fusion only).
    var _uspBranch = _seBranchOf(skill);
    var glyphColor = _seBranchColor(_uspBranch, false, skill && skill.level);
    document.getElementById('uspGlyph').textContent = glyph;
    document.getElementById('uspGlyph').style.color = glyphColor;
    document.getElementById('uspName').textContent = skill.name || skill.id;
    document.getElementById('uspId').textContent = skill.id;
    var cmd = 'gaia propose /' + skill.id + (skill.suiteComponents && skill.suiteComponents.length ? ' --ultimate' : '');
    document.getElementById('uspCmd').textContent = cmd;
    document.getElementById('uspCmd').dataset.cmd = cmd;
    var bodyEl = pop.querySelector('.usp-body');
    if (bodyEl) bodyEl.innerHTML = 'This skill has no named implementation yet. <span class="usp-cta">Be the first to claim it</span> — build a real implementation, submit it for review, and your name goes on the canonical registry forever.';
    var existingLink = pop.querySelector('.usp-details-link');
    if (existingLink) existingLink.remove();
    pop.classList.add('open');
    document.body.style.overflow = 'hidden';
  };

  window.openNamedPopup = function(ns) {
    var pop = document.getElementById('unnamedSkillPopup');
    if (!pop) return;
    var lmEntry = (LEVEL_META_SE && LEVEL_META_SE[ns.level]) || {};
    // Stage 4 — fall back to --tier-basic via the token system (no hardcoded hex).
    var _rootStyle = getComputedStyle(document.documentElement);
    var _fallbackTier = _rootStyle.getPropertyValue('--tier-basic').trim();
    document.getElementById('uspGlyph').textContent = skillGlyph(ns);
    document.getElementById('uspGlyph').style.color = lmEntry.color || _fallbackTier;
    // Phase 8c — wrap contributor mentions in handleLink so they route to
    // the profile page. uspName retains the slug + handle layout but the
    // contributor is now a hover-underlined link.
    var nspContribLink = (typeof window.handleLink === 'function')
      ? window.handleLink(ns.contributor || '', { level: ns.level })
      : '<span class="atlas-handle atlas-handle--inline">@' + esc(ns.contributor || '') + '</span>';
    document.getElementById('uspName').innerHTML = nspContribLink + ' / ' + esc(ns.name || ns.id.split('/')[1] || ns.id);
    // Withhold the handle in the canonical id for pre-named/demoted (≤1★) skills.
    var uspIdText = ns.id;
    if (window.isRedacted && window.isRedacted(ns.level) && ns.id.indexOf('/') !== -1) {
      uspIdText = (window.REDACTED_BLOCK || '████████') + '/' + ns.id.split('/').slice(1).join('/');
    }
    document.getElementById('uspId').textContent = uspIdText;
    var bodyEl = pop.querySelector('.usp-body');
    if (bodyEl) bodyEl.innerHTML = 'Named implementation by ' + nspContribLink + '. Select an install method:';
    var cmd = 'gaia install ' + ns.id;
    document.getElementById('uspCmd').textContent = cmd;
    document.getElementById('uspCmd').dataset.cmd = cmd;
    var existingLink = pop.querySelector('.usp-details-link');
    if (!existingLink) {
      var link = document.createElement('div');
      link.className = 'usp-details-link';
      link.innerHTML = '<a href="#" class="usp-details-anchor">View full details →</a>';
      pop.querySelector('.usp-card').appendChild(link);
      existingLink = link;
    } else {
      existingLink.innerHTML = '<a href="#" class="usp-details-anchor">View full details →</a>';
    }

    // Wire up the link click
    var anchor = existingLink.querySelector('.usp-details-anchor');
    if (anchor) {
      anchor.onclick = function(e) {
        e.preventDefault();
        document.getElementById('unnamedSkillPopup').classList.remove('open');
        document.body.style.overflow = '';
        openExplorer(ns.id);
      };
    }
    pop.classList.add('open');
    document.body.style.overflow = 'hidden';
  };

  // Constant skeleton for the .se-body. Restored after a cold-load placeholder
  // so the render functions always have a complete set of mount points to
  // populate. Replaces an earlier "snapshot the live markup on first open"
  // strategy that could capture a partially-modified DOM and leave subsequent
  // opens missing #se-docs / #se-upgrade / #se-changelog (cascading throws).
  var SE_BODY_SKELETON =
    '<div class="se-hero">' +
      '<div id="seHero"></div>' +
      '<div id="se-upgrade" class="se-flow-section"></div>' +
    '</div>' +
    '<div class="se-flow" id="seFlow">' +
      '<div id="se-install" class="se-flow-section"></div>' +
      '<div id="se-docs" class="se-flow-section"></div>' +
      '<div id="se-tm" class="se-flow-section"></div>' +
      '<div id="se-changelog" class="se-flow-section"></div>' +
    '</div>';
  function _ensureSeLoadingStyles() {
    if (document.getElementById('se-loading-styles')) return;
    var style = document.createElement('style');
    style.id = 'se-loading-styles';
    style.textContent =
      '.skill-explorer-loading,.skill-explorer-error{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1rem;padding:4rem 2rem;text-align:center;color:var(--muted);}' +
      '.skill-explorer-spinner{width:36px;height:36px;border:3px solid var(--border,rgba(255,255,255,.1));border-top-color:var(--rank-5,#fbbf24);border-radius:50%;animation:se-spin 0.8s linear infinite;}' +
      '.se-loading-install{margin-top:.5rem;max-width:min(420px,90%);font-size:12px;opacity:.85;}' +
      '@keyframes se-spin{to{transform:rotate(1turn);}}' +
      '.skill-explorer-error button{margin-left:.5rem;padding:.4rem .9rem;font:inherit;background:var(--rank-5,#fbbf24);color:#0f172a;border:none;border-radius:6px;cursor:pointer;}';
    document.head.appendChild(style);
  }
  function _showSeLoading(explorerEl, id) {
    _ensureSeLoadingStyles();
    var bodyEl = explorerEl.querySelector('.se-body');
    if (!bodyEl) return;
    // No snapshot capture — we restore from SE_BODY_SKELETON, not from a
    // possibly-tainted live capture.
    // Install command is computable from the id alone — render it on the
    // same paint as the spinner so the user sees the value of opening the
    // modal even on a cold data fetch (~6s in the worst case). The full
    // plaque renders over this once data arrives, replacing this row in
    // place without a flash if the cmd matches.
    var preview = '';
    if (id && typeof id === 'string') {
      var safeId = id.replace(/[<>&"']/g, function(c) {
        return { '<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;' }[c];
      });
      var cmd = 'gaia install ' + safeId;
      preview =
        '<div class="se-loading-install plaque__install-row ns-install-row" aria-label="Install command">' +
          '<span class="plaque__install-prompt ns-install-prompt">$</span>' +
          '<span class="plaque__install-cmd ns-install-cmd-txt">' + cmd + '</span>' +
          '<button class="plaque__install-copy ns-install-copy" type="button" aria-label="Copy install command" ' +
            'data-cmd="' + cmd + '">' +
            (typeof window.gaiaIcon === 'function' ? window.gaiaIcon('copy', { size: 13 }) : '') +
          '</button>' +
        '</div>';
    }
    bodyEl.innerHTML =
      '<div class="skill-explorer-loading" data-testid="loading">' +
        '<div class="skill-explorer-spinner" aria-hidden="true"></div>' +
        '<p>Loading skill…</p>' +
        preview +
      '</div>';
    var loadingCopy = bodyEl.querySelector('.se-loading-install .ns-install-copy');
    if (loadingCopy) {
      loadingCopy.addEventListener('click', function(e) {
        e.stopPropagation();
        if (typeof window.nsInstCopy === 'function') { window.nsInstCopy(loadingCopy); }
        else { navigator.clipboard.writeText(loadingCopy.dataset.cmd); }
      });
    }
  }
  function _showSeError(explorerEl, id) {
    _ensureSeLoadingStyles();
    var bodyEl = explorerEl.querySelector('.se-body');
    if (!bodyEl) return;
    bodyEl.innerHTML =
      '<div class="skill-explorer-error" role="alert">' +
        '<p>Couldn\'t load skill data. <button type="button" id="skillExplorerRetry">Try again</button></p>' +
      '</div>';
    var retry = bodyEl.querySelector('#skillExplorerRetry');
    if (retry) retry.onclick = function(){ openExplorer(id); };
  }
  function _restoreSeBody(explorerEl) {
    var bodyEl = explorerEl.querySelector('.se-body');
    if (bodyEl) bodyEl.innerHTML = SE_BODY_SKELETON;
  }

  // Wrap a render call so a thrown exception is logged but does not skip the
  // sections that follow. Falls back to a small "Section unavailable" notice
  // inside the matching mount, leaving the rest of the modal intact.
  function _safeRender(name, mountId, fn) {
    try {
      fn();
    } catch (err) {
      // eslint-disable-next-line no-console
      console.error('[skill-explorer]', name, 'render failed:', err);
      var el = document.getElementById(mountId);
      if (el) {
        el.innerHTML =
          '<div class="se-flow-h">' + esc(name) + ' &mdash; section unavailable</div>' +
          '<div class="se-empty">This section could not render. Open DevTools console for the underlying error.</div>';
      }
    }
  }

  function openExplorer(id) {
    if (window.GaiaArborHome && window.GaiaTreeLens && window.GaiaTreeLens.getWorld() === 'arbor') {
      window.GaiaArborHome.select(id);
      return;
    }
    var explorerEl = document.getElementById('skillExplorer');
    var isNamedPage = !!(document.body && document.body.classList.contains('named-explorer-page'));
    if (!explorerEl || !isNamedPage) {
      var prefix = getRootPath();
      window.location.href = prefix + 'named/#explorer/' + encodeURIComponent(id).replace(/%2F/g, '/');
      return;
    }
    var generation = ++explorerGeneration;
    function isCurrent() {
      return generation === explorerGeneration && explorerEl.classList.contains('open') &&
        window.GaiaTreeLens?.getWorld() !== 'arbor';
    }
    if (!explorerEl.classList.contains('open')) {
      lastActiveElement = document.activeElement;
      lastOpenerId = id;
    }
    // Immediately open modal with loading placeholder — no 6s silent wait.
    explorerEl.classList.add('open');
    explorerEl.scrollTop = 0;
    document.body.style.overflow = 'hidden';
    _showSeLoading(explorerEl, id);
    // Wrap waitForData to distinguish cold-cache timeout vs. success.
    function _waitWithTimeout(cb) {
      var tries = 0;
      function check() {
        if (!isCurrent()) return;
        if (window._gaiaSkillMap && window._gaiaNamedBuckets) {
          cb(true);
          return;
        }
        if (++tries > 40) {
          cb(false);
          return;
        }
        setTimeout(check, 150);
      }
      check();
    }
    _waitWithTimeout(function(success){
      if (!isCurrent()) return;
      if (!success) {
        // Cold-load timeout — show error with retry
        if (explorerEl) _showSeError(explorerEl, id);
        return;
      }
      // Data is ready — restore the original .se-body skeleton so the
      // child ids (#seHero, #se-install, etc.) exist for render functions.
      if (explorerEl) _restoreSeBody(explorerEl);
      // Stage 4 — meta source-of-truth is registry/gaia.json.meta, read from
      // window._gaiaMeta (set by the retired named-skills.js; no current page
      // sets it). No local fallback dicts; if meta is missing, the open is a
      // no-op + console error.
      _initMeta(window._gaiaMeta);
      if (!LEVEL_META_SE) {
        // eslint-disable-next-line no-console
        console.error('[gaia] Explorer meta missing — cannot open detail.');
        if (explorerEl) _showSeError(explorerEl, id);
        return;
      }

      var ns = findNamedSkill(id);
      if (!ns) {
        // fallback: generic skill ref bucket or case-insensitive match
        var buckets = window._gaiaNamedBuckets || {};
        var normId = String(id).trim().toLowerCase();
        if (buckets[id] && buckets[id].length) {
          ns = buckets[id][0];
        } else {
          for (var bKey in buckets) {
            if (bKey.toLowerCase() === normId && buckets[bKey] && buckets[bKey].length) {
              ns = buckets[bKey][0];
              break;
            }
          }
        }
      }
      if (!ns) {
        // no named implementation — close the explorer (it was opened
        // immediately with a loading placeholder) and show the "claim
        // this skill" popup if it's a known generic skill.
        if (explorerEl) {
          explorerEl.classList.remove('open');
          document.body.style.overflow = '';
          _restoreSeBody(explorerEl);
        }
        var genericSkill = (window._gaiaSkillMap || {})[id];
        if (genericSkill) window.openUnnamedPopup(genericSkill);
        return;
      }
      var generic = ns.genericSkillRef ? findGeneric(ns.genericSkillRef) : null;

      var parts = ns.id.split('/');
      var handle = parts[0];
      var skillName = parts[1] || handle;
      var hasSlash = parts.length > 1;

      var handleRedacted = window.isRedacted && window.isRedacted(ns.level);
      var color = (LEVEL_META_SE && LEVEL_META_SE[ns.level]) ? LEVEL_META_SE[ns.level].color : 'inherit';
      // LEVEL_META_SE only carries 2★+; a pre-named/demoted (≤1★) skill keeps
      // its plain rank color (--rank-N) — never type rainbow/glow, never the
      // inherited honor-red.
      // PR3b: READ the emitted branch off the named entry (ns.branch);
      // _nsForBranch carries generic type only for the starless fallback.
      var _effRank = parseInt(String(ns.level || '').replace(/\D+/g, ''), 10) || 0;
      var _nsForBranch = Object.assign({}, ns, { type: (generic && generic.type) || ns.type || 'basic' });
      var _branch = _seBranchOf(ns && ns.branch ? ns : _nsForBranch);
      if (handleRedacted) {
        color = 'var(--rank-' + _effRank + ', var(--tier-basic))';
      } else {
        if (_branch === SE_UNIQUE) { color = 'var(' + _seUniqueStem(_effRank) + ')'; }
        else if (_branch === SE_SUITE) { color = 'var(--apex-gold)'; }
      }

      var bHtml = '';
      if (hasSlash) {
        if (handleRedacted) {
          // Pre-named/demoted: redact the breadcrumb handle (slate block, mono).
          bHtml += window.redactedHandle({ block: true });
        } else {
          bHtml += '<span class="atlas-handle">@' + esc(handle) + '</span>';
        }
        // E4: deprecated red origin-badge suppressed here; the gold wreath avatar
        // frame (plaque__avatar-wreath) is the canonical Yggdrasil II origin mark.
        // Do NOT emit the .plaque__origin inline badge — it renders in honor-red.
        bHtml += '<span style="color:var(--muted); opacity: 0.5; margin: 0 4px;">/</span>';
      }
      var slugStyle = 'font-size: inherit; color: ' + color + ';';
      if (!handleRedacted) {
        // PR3b: animation/glow keyed on the emitted branch, not a dead type enum.
        if (_branch === SE_SUITE) {
          slugStyle += ' animation: tree-rainbow-glow 4s linear infinite;';
        } else if (_branch === SE_UNIQUE) {
          var _uRgb = 'var(' + _seUniqueStem(_effRank) + '-rgb, 124,58,237)';
          slugStyle += ' text-shadow: 0 0 12px rgba(' + _uRgb + ',0.6), 0 0 4px rgba(' + _uRgb + ',0.3);';
        }
      }
      bHtml += '<span class="plaque__slug" style="' + esc(slugStyle) + '">' + esc(skillName) + '</span>';
      document.getElementById('skillExplorer').classList.add('open');
      document.getElementById('seBreadcrumb').innerHTML = bHtml;
      document.getElementById('skillExplorer').scrollTop = 0;
      document.body.style.overflow = 'hidden';

      renderHero(ns, generic);
      _currentNs = ns;
      renderDescription(ns, generic);
      // Each section is wrapped: a thrown exception in one render must not
      // cascade and skip the remaining sections (regression observed where
      // a renderInstall edge-case left Upgrade / Docs / Changelog blank).
      _safeRender('Install',         'se-install',   function(){ renderInstall(ns); });
      _safeRender('Docs',            'se-docs',      function(){ renderDocs(ns, generic); });
      _safeRender('Upgrade',         'se-upgrade',   function(){ renderFlowchart(ns, generic); });
      // Trust Lifecycle & Challenge History (Yggdrasil IV P4 slice)
      // When trustLifecycle is absent, preserves current rendered UI exactly (empty #se-tm).
      _safeRender('Trust Lifecycle', 'se-tm',        function() {
        if (window.GaiaTrustLifecycle && typeof window.GaiaTrustLifecycle.renderLifecycleSection === 'function') {
          window.GaiaTrustLifecycle.renderLifecycleSection('se-tm', ns);
        } else {
          var el = document.getElementById('se-tm');
          if (el) el.innerHTML = '';
        }
      });
      _safeRender('Timeline',        'se-changelog', function(){ renderTimeline(ns, generic); });

      // Accessibility: Move focus to the modal close button
      var closeBtn = document.getElementById('seClose');
      if (closeBtn) closeBtn.focus();

      // SKILL.md docs button
      var docsBtn = document.getElementById('seSkillDocs');
      if (docsBtn) {
        var readmeUrlRaw = '';
        // Suites don't have a top-level SKILL.md at the canonical path — hide the button.
        var isSuiteSkill = Array.isArray(ns.suiteComponents) && ns.suiteComponents.length > 0;
        // Pre-named/demoted (≤1★): the repo URL exposes the contributor — hide it.
        var docsRedacted = window.isRedacted && window.isRedacted(ns.level);
        if (!isSuiteSkill) {
          var repoUrl = (!docsRedacted && (ns.links && (ns.links.github || ns.links.npm))) || '';
          if (repoUrl && isGithubUrl(repoUrl)) {
            var base = repoUrl.replace(/\.(git|\/?)$/, '').replace('github.com', 'raw.githubusercontent.com');
            // If links.github already points directly to a SKILL.md, use it as-is
            // (handles nested skills like hive-mind-coordination).
            if (/\/SKILL\.md$/i.test(repoUrl)) {
              readmeUrlRaw = base.replace(/\/blob\//, '/').replace(/\/tree\//, '/');
            } else {
              readmeUrlRaw = base.replace(/\/blob\//, '/').replace(/\/tree\//, '/') + '/main/SKILL.md';
            }
          }
        }
        if (!readmeUrlRaw) {
          docsBtn.style.display = 'none';
        } else {
          docsBtn.style.display = '';
          docsBtn.onclick = function() {
            if (window.openDocumentDialog) {
              window.openDocumentDialog(ns.id + ' — SKILL.md', readmeUrlRaw, ns.id.replace('/', '_') + '_SKILL.md');
            }
          };
        }
      }

      // Topbar Share button: a pre-named/demoted (≤1★) skill isn't shareable
      // (no OG card / public permalink) — hide it.
      var seShareBtn = document.getElementById('seShare');
      if (seShareBtn) {
        seShareBtn.style.display = (window.isRedacted && window.isRedacted(ns.level)) ? 'none' : '';
      }

      // A Dossier is only shareable for a currently public named skill.
      var seTrustReportBtn = document.getElementById('seTrustReport');
      if (seTrustReportBtn) {
        var canOpenDossier = parseInt(ns.level, 10) >= 2;
        seTrustReportBtn.style.display = canOpenDossier ? '' : 'none';
        seTrustReportBtn.onclick = canOpenDossier ? function () {
          location.assign(getRootPath() + 'named/report.html?id=' + encodeURIComponent(ns.id) + '&lens=yggdrasil');
        } : null;
      }

      // Topbar Submit Evidence button removed — CTA now lives inline in the Evidence
      // section of renderDocs() so it appears in the right context.

      // Push hash (skip if already correct)
      var newHash = '#explorer/' + ns.id;
      var decodedCurrent = location.hash;
      try { decodedCurrent = decodeURIComponent(decodedCurrent); } catch (_) { /* Replace a malformed fragment. */ }
      if (decodedCurrent !== newHash) {
        history.pushState(null, '', newHash);
        explorerPushed = true;
      } else if (location.hash !== newHash) {
        history.replaceState(null, '', newHash);
      }
    });
  }

  function closeExplorer() {
    explorerGeneration++;
    _currentNs = null;
    var el = document.getElementById('skillExplorer');
    if (!el || !el.classList.contains('open')) return;
    el.classList.remove('open');
    document.body.style.overflow = '';
    restoreOpenerFocus();
    lastActiveElement = null;
    lastOpenerId = null;
  }

  // Back, Close and Escape all land here. A mouse click on a tile leaves
  // document.activeElement on BODY, and a list re-render can detach the
  // element that was focused, so when the remembered element is unusable the
  // tile is found again by skill id (never inside the Explorer itself).
  function restoreOpenerFocus() {
    var target = lastActiveElement;
    var usable = target && target !== document.body && target !== document.documentElement &&
      target.isConnected && target.getClientRects().length;
    if (!usable) {
      target = null;
      if (lastOpenerId) {
        var tiles = document.querySelectorAll('article.plaque[data-skill-id]');
        for (var i = 0; i < tiles.length; i++) {
          var t = tiles[i];
          if (t.getAttribute('data-skill-id') !== lastOpenerId) continue;
          if (t.closest('#skillExplorer') || !t.getClientRects().length) continue;
          target = t;
          break;
        }
      }
    }
    if (!target) return;
    // A tile is an article; make it programmatically focusable without adding
    // it to the Tab order.
    if (!target.hasAttribute('tabindex') && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA|SUMMARY)$/.test(target.tagName)) {
      target.setAttribute('tabindex', '-1');
    }
    target.focus();
  }

  // Expose globally for onclick handlers — must be synchronous, before DOMContentLoaded
  window.openSkillExplorer = openExplorer;

  // ── DOM EVENT SETUP (deferred — overlay HTML is parsed after this script) ──
  function initExplorerDOM() {
    var backEl = document.getElementById('seBack');
    if (backEl) {
      backEl.setAttribute('title', 'Back');
      backEl.setAttribute('aria-label', 'Back');
      backEl.onclick = function () {
        var hadEntry = explorerPushed;
        explorerPushed = false;
        closeExplorer();
        if (hadEntry) history.back();
        else if (location.hash.indexOf('#explorer/') === 0) {
          // Opened on a deep link: no in-site entry to return to, so stay on the list.
          history.replaceState(null, '', location.pathname + location.search);
        }
      };
    }

    var closeEl = document.getElementById('seClose');
    if (closeEl) closeEl.onclick = function () {
      closeExplorer();
      if (location.hash.indexOf('#explorer/') === 0) {
        if (explorerPushed) history.pushState(null, '', location.pathname + location.search);
        else history.replaceState(null, '', location.pathname + location.search);
        explorerPushed = false;
      }
    };

    // One share entry for every surface (Explorer topbar, Explorer plaque; Specimens tiles
    // render their own control in plaque.js). Branch and rankWord come from the emitted named-index fields so the
    // modal renders the same plaque as the build-rendered OG card.
    function shareSkill(entry, fallback) {
      if (typeof window.openHohFullscreenModal !== 'function') return;
      var data = entry || {};
      var skillId = data.id || (fallback && fallback.id) || '';
      if (!skillId) return;
      var handle = data.contributor || (fallback && fallback.handle) || skillId.split('/')[0];
      var slug = skillId.split('/').pop();
      window.openHohFullscreenModal({
        id: skillId,
        contributor: handle,
        name: data.name || (fallback && fallback.name) || slug,
        level: data.level || '',
        type: data.type || 'basic',
        branch: data.branch || '',
        rankWord: data.rankWord || '',
        origin: !!data.origin,
        ogPath: (fallback && fallback.ogPath) || (handle && slug ? 'og/' + handle + '/' + slug + '.svg' : ''),
        description: data.description || '',
        tags: Array.isArray(data.tags) ? data.tags : [],
      });
    }

    function namedEntry(skillId) {
      var allNamed = window._gaiaNamedAll || [];
      return allNamed.find(function(s){ return s.id === skillId; }) || null;
    }

    // Topbar Share button → same HOH fullscreen modal as the plaque share button
    var shareBtn = document.getElementById('seShare');
    if (shareBtn) {
      shareBtn.onclick = function() {
        if (!_currentNs) return;
        shareSkill(_currentNs);
      };
    }

    // Delegate plaque__share-btn clicks inside the explorer → HOH fullscreen modal
    var explorerBody = document.getElementById('skillExplorer');
    if (explorerBody) {
      explorerBody.addEventListener('click', function(e) {
        var btn = e.target.closest('.plaque__share-btn');
        if (!btn) return;
        e.stopPropagation();
        var skillId = btn.getAttribute('data-skill-id') || '';
        shareSkill(namedEntry(skillId), {
          id: skillId,
          handle: btn.getAttribute('data-handle') || skillId.split('/')[0],
          name: btn.getAttribute('data-skill-name') || skillId.split('/').pop(),
          ogPath: btn.getAttribute('data-og') || '',
        });
      });
    }

    // Unnamed popup close + copy
    var pop = document.getElementById('unnamedSkillPopup');
    function closeUnnamed() { if (pop) { pop.classList.remove('open'); document.body.style.overflow = ''; } }
    var uspClose = document.getElementById('uspClose');
    if (uspClose) uspClose.onclick = closeUnnamed;
    if (pop) pop.addEventListener('click', function(e){ if (e.target === pop) closeUnnamed(); });
    var uspCopy = document.getElementById('uspCopyBtn');
    // Stage 1 — sprite-driven icons (shared sprite via gaiaIcon helper).
    function _usp_icon(id){
      return (typeof window.gaiaIcon === 'function')
        ? window.gaiaIcon(id, { size: 13 })
        : '<svg class="ico" width="13" height="13" aria-hidden="true"></svg>';
    }
    if (uspCopy) uspCopy.addEventListener('click', function(){
      var cmd = document.getElementById('uspCmd').dataset.cmd || document.getElementById('uspCmd').textContent;
      navigator.clipboard.writeText(cmd).then(function(){
        uspCopy.innerHTML = _usp_icon('copy-check');
        setTimeout(function(){ uspCopy.innerHTML = _usp_icon('copy'); }, 1500);
      });
    });

    function routeHash() {
      if (window.GaiaTreeLens?.getWorld() === 'arbor') {
        closeExplorer();
        return;
      }
      var decodedHash;
      try { decodedHash = decodeURIComponent(location.hash); }
      catch (_) { closeExplorer(); return; }
      var m = decodedHash.match(/^#explorer\/(.+)$/);
      if (m && m[1].trim()) { openExplorer(m[1].trim()); }
      else { closeExplorer(); }
    }
    window.addEventListener('hashchange', routeHash);
    if (window.GaiaTreeLens) window.GaiaTreeLens.onChange(routeHash);
    routeHash();

    // Focus trap and accessibility for skillExplorer
    var explorer = document.getElementById('skillExplorer');
    if (explorer) {
      explorer.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' || e.key === ' ') {
          // Trigger click for role="button" elements (like flow-node)
          if (e.target.getAttribute('role') === 'button' && e.target.tabIndex === 0) {
            e.preventDefault();
            e.target.click();
          }
        }
      });
    }

    document.addEventListener('keydown', function(e) {
      var explorer = document.getElementById('skillExplorer');
      if (!explorer || !explorer.classList.contains('open') || e.defaultPrevented) return;
      // A nested dialog owns Escape and focus until it closes.
      if (document.querySelector('#hohFullscreenModal.is-active, #treeDialog[open]')) return;

      if (e.key === 'Escape') {
        var closeEl = document.getElementById('seClose');
        if (closeEl) closeEl.click();
        return;
      }

      if (e.key === 'Tab') {
        var focusables = explorer.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
        var visibleFocusables = Array.from(focusables).filter(function(el) {
          return !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length) && !el.hasAttribute('disabled');
        });

        if (visibleFocusables.length === 0) {
          e.preventDefault();
          return;
        }

        var first = visibleFocusables[0];
        var last = visibleFocusables[visibleFocusables.length - 1];

        if (e.shiftKey) {
          if (document.activeElement === first) {
            last.focus();
            e.preventDefault();
          }
        } else {
          if (document.activeElement === last) {
            first.focus();
            e.preventDefault();
          }
        }
      }
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initExplorerDOM);
  } else {
    initExplorerDOM();
  }
})();

/* ─── SKILL EXPLORER OVERLAY ─── */
(function() {
  var treeDialog = document.getElementById('treeDialog');
  // Bootstrap guard: tree-dialog UI lives only on the homepage. On profile
  // pages, #treeDialog is absent and any treeDialog.* access below would
  // throw and silently abort the rest of this IIFE (per CLAUDE.md note on
  // skill-graph.js PR #365). Early-return keeps profile pages clean.
  if (!treeDialog) return;
  var treeNavBtn = document.getElementById('treeNavBtn');
  var treeCloseBtn = document.getElementById('treeCloseBtn');
  var treeCopyBtn = document.getElementById('treeCopyBtn');
  var treeDownloadBtn = document.getElementById('treeDownloadBtn');
  var treeDialogPre = document.getElementById('treeDialogPre');
  var treeHeader = treeDialog.querySelector('.tree-dialog-header');
  var treeDialogTitle = document.getElementById('treeDialogTitle');
  var _treeContent = null;

  function _tree_icon(id, size) {
    if (typeof window.gaiaIcon === 'function') {
      return window.gaiaIcon(id, { size: size || 13 });
    }
    var prefix = getRootPath();
    return '<svg class="ico" width="' + (size || 13) + '" height="' + (size || 13) + '" aria-hidden="true"><use href="' + prefix + 'assets/icons.svg#' + id + '"/></svg>';
  }

  if (treeCopyBtn) {
    treeCopyBtn.innerHTML = _tree_icon('copy', 13) + ' <span>Copy</span>';
  }
  if (treeDownloadBtn) {
    treeDownloadBtn.innerHTML = _tree_icon('download', 13) + ' <span>Download</span>';
  }

  var SKELETON = [
    'GAIA SKILL TREE  ─────────  ·  ───────────────────────',
    '══════════════════════════════════════════════════════',
    '──────────────────────────────────────────────────────',
    '══════════════════════════════════════════════════════',
    '',
    '◆ ──────────────────────────────────────────  [──]',
    '──────────────────────────────────────────────────────',
    '  ├─ ◇ ────────────────────  [───]',
    '  │  ├─ ○ ────────────  [─]',
    '  │  ├─ ○ ──────────  [0]',
    '  │  └─ ○ ──────────────────  [─]',
    '  ├─ ◇ ────────────────────────────  [──]',
    '  │  ├─ ◇ ────────────  [───]',
    '  │  │  ├─ ○ ────────────  [─]',
    '  │  │  ├─ ○ ──────────  [─]',
    '  │  │  └─ ○ ─────────────────────  [─]',
    '  │  ├─ ○ ───────────────  [─]',
    '  │  └─ ○ ──────────  [─]',
    '  └─ ◇ ────────────────────────  [──]',
    '     ├─ ○ ───────────────────────────  [─]',
    '     └─ ○ ─────────────────────  [─]',
    '',
    '◆ ──────────────────────────────────────  [──]',
    '──────────────────────────────────────────────────────',
    '  ├─ ○ ─────────────────  [──]',
    '  ├─ ◇ ─────────────────  [───]',
    '  │  ├─ ○ ────────────  [─]',
    '  │  ├─ ○ ──────────  [0]',
    '  │  └─ ○ ──────────────────  [─]',
    '  └─ ○ ─────────────────  [──]',
    '',
    '◆ ────────────────────────────────────────────  [──]',
    '──────────────────────────────────────────────────────',
    '  ├─ ◇ ────────────────────────────  [───]',
    '  │  ├─ ○ ─────────────────  [──]',
    '  │  ├─ ○ ──────────────────────  [─]',
    '  │  └─ ○ ────────────────  [─]',
    '  ├─ ◇ ──────────────────────────  [───]',
    '  │  ├─ ○ ──────────────────  [──]',
    '  │  ├─ ○ ────────────  [─]',
    '  │  └─ ○ ─────────────────────  [─]',
    '  └─ ○ ────────────────────────────────  [──]',
  ].join('\n');

  function openTreeDialog() {
    if (window.GaiaArborHome && window.GaiaTreeLens && window.GaiaTreeLens.getWorld() === 'arbor') {
      window.GaiaArborHome.open();
      return;
    }
    treeDialog.style.cssText = '';
    treeDialogTitle.textContent = 'Gaia Skill Tree';
    window._treeDownloadName = 'gaia-skill-tree.md';
    if (typeof treeDialog.showModal === 'function') treeDialog.showModal();
    else treeDialog.setAttribute('open', '');
    
    if (_treeContent === null) {
      treeDialogPre.textContent = SKELETON;
      treeDialogPre.classList.add('tree-skeleton');
      var prefix = getRootPath();
      // Cache-bust on the page's GAIA_VERSION so a new tree.md ships with the
      // release. Same helper the retired named-skills.js used. Was an
      // undeclared identifier before — would throw ReferenceError silently
      // from this onclick handler and the dialog stayed empty.
      var version = window.GAIA_VERSION ? '?v=' + window.GAIA_VERSION : '';
      fetch(prefix + 'tree.md' + version)
        .then(function(r) { return r.ok ? r.text() : Promise.reject(r.status); })
        .then(function(text) {
          _treeContent = text;
          treeDialogPre.innerHTML = highlightTree(text);
          treeDialogPre.classList.remove('tree-skeleton');
        })
        .catch(function() {
          treeDialogPre.textContent = 'Could not load tree.md.';
          treeDialogPre.classList.remove('tree-skeleton');
        });
    } else {
      treeDialogPre.innerHTML = highlightTree(_treeContent);
    }
  }

  window.openDocumentDialog = function(title, url, downloadName) {
    treeDialog.style.cssText = '';
    treeDialogTitle.textContent = title;
    window._treeDownloadName = downloadName;
    if (typeof treeDialog.showModal === 'function') treeDialog.showModal();
    else treeDialog.setAttribute('open', '');
    
    treeDialogPre.textContent = 'Loading...';
    treeDialogPre.classList.add('tree-skeleton');
    
    fetch(url)
      .then(function(r) { return r.ok ? r.text() : Promise.reject(r.status); })
      .then(function(text) {
        treeDialogPre.textContent = text;
        treeDialogPre.classList.remove('tree-skeleton');
      })
      .catch(function() {
        treeDialogPre.textContent = 'Could not load document.\n(' + url + ')';
        treeDialogPre.classList.remove('tree-skeleton');
      });
  };

  function esc(s) {
    return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  }

  function getRootPath() {
    if (typeof window.gaiaIconBase === 'function') {
      return window.gaiaIconBase().replace(/assets\/icons\.svg(\?.*)?$/, '');
    }
    var mounts = ['named', 'en', 'badges', 'u', 'samples', 'graph', 'evidence', 'share', 'trust', 'api', 'codex', 'trending', 'heroes', 'reports', 'benchmarks'];
    var segs = window.location.pathname.replace(/\/+$/, '').split('/').filter(Boolean);
    var dir = /\.html?$/i.test(segs[segs.length - 1]) ? segs.slice(0, -1) : segs;
    var depth = 0;
    for (var i = 0; i < dir.length; i++) {
      if (mounts.indexOf(dir[i]) !== -1) {
        depth = dir.length - i;
        break;
      }
    }
    return depth === 0 ? '' : '../'.repeat(depth);
  }

  function handleAnchor(handle, inner) {
    if (!handle) return inner;
    // The tree.md text is already redacted at source (handle = "████████" for
    // pre-named/demoted skills). Render it as the slate redaction marker — never
    // an honor-red profile link.
    if (handle === (window.REDACTED_BLOCK || '████████') || handle === '[anonymous]') {
      return '<span class="plaque__redacted-handle" aria-label="Contributor not yet revealed">' + esc(handle) + '</span>';
    }
    var prefix = getRootPath();
    var href = prefix + 'u/' + encodeURIComponent(handle) + '/';
    return '<a class="atlas-handle" href="' + href + '">' + inner + '</a>';
  }

  // ── Token helpers ──────────────────────────────────────────────────────
  function glyphSpan(cls, glyph) {
    return '<span class="' + cls + '">' + glyph + '</span>';
  }

  // Colorize rank pills like [3★], [3★ · Evolved], [3★ · Unclaimed]
  function colorizeRankPills(html) {
    // Match [N★ · Suffix] or plain [N★]
    return html.replace(
      /\[(\d★)(?:(\s·\s)([^\]]+))?\]/g,
      function(_, rank, dot, suffix) {
        var n = rank.charAt(0);
        var inner = '<span class="tree-rank-digit">' + rank + '</span>';
        if (dot && suffix) {
          var suffixClass = suffix.trim() === 'Unclaimed'
            ? 'tree-unclaimed'
            : 'tree-rank-suffix';
          inner += '<span class="tree-rank-sep">' + esc(dot) + '</span>'
                 + '<span class="' + suffixClass + '">' + esc(suffix) + '</span>';
        }
        return '<span class="tree-rank tree-rank-' + n + '">[' + inner + ']</span>';
      }
    );
  }

  // Colorize (↑ see above) shared-prereq markers
  function colorizeShared(html) {
    return html.replace(/\(↑ see above\)/g,
      '<span class="tree-shared">(&#x2191; see above)</span>');
  }

  // Colorize owned marker ✓ and unowned · markers
  function colorizeOwned(html) {
    return html.replace(/^(<span[^>]*>)?(✓)/,
      function(m, pre, mark) { return (pre || '') + '<span class="tree-owned">' + mark + '</span>'; });
  }

  function highlightTree(text) {
    var ultIdx = 0;
    var unqIdx = 0;
    var inBasics = false;
    var lines = text.split('\n');
    var output = [];

    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      // Track when we enter the Basics section
      if (line.indexOf('Basics —') !== -1) {
        inBasics = true;
      }

      // 1. Suite Skill lines (◆) — rank-keyed: 6★=Apex rainbow, 5★=Ultimate gold, 4★=Extra fuchsia
      var m = line.match(/^(\s*[·✓]\s*)?(◆)(\s+)(\S+)(.*)$/);
      if (m && line.indexOf('◉ Unique') === -1 && line.indexOf('○ Basic') === -1) {
        var ownerMark = m[1] ? (m[1].indexOf('✓') >= 0
          ? '<span class="tree-owned">✓</span> '
          : '<span class="tree-unowned">·</span> ') : '';
        var suffix = m[5];
        var suiteRank = suffix.indexOf('6★') >= 0 ? 'vi' : suffix.indexOf('5★') >= 0 ? 'v' : 'iv';
        var suiteGlyphClass = 'tree-glyph-suite--' + suiteRank;
        var glyph = glyphSpan(suiteGlyphClass, m[2]);
        var skillId = m[4];
        var delay = -((ultIdx++ * 0.9) % 4);
        var slash = skillId.indexOf('/');
        var skillHtml;
        var suiteSkillClass = 'tree-suite-skillname--' + suiteRank;
        var suiteIdClass = 'tree-suite-id--' + suiteRank;
        if (slash > 0) {
          var ultHandle = skillId.slice(0, slash);
          skillHtml = handleAnchor(ultHandle, '<span class="tree-suite-contributor">' + esc(ultHandle) + '</span>') +
                      '<span class="tree-suite-slash">/</span>' +
                      '<span class="' + suiteSkillClass + '">' + esc(skillId.slice(slash + 1)) + '</span>';
        } else {
          skillHtml = '<span class="' + suiteIdClass + '">' + esc(skillId) + '</span>';
        }
        var suffixHtml = colorizeRankPills(colorizeShared(esc(suffix)));
        output.push('<span class="tree-suite-line ' + suiteGlyphClass + '" style="animation-delay:' + delay + 's">' +
               ownerMark + glyph + esc(m[3]) + skillHtml + suffixHtml + '</span>');
        continue;
      }

      // 2. Unique Skill lines (◉) — rank-keyed: 6★=Unique Impossible, 5★=Unique Ultimate, 4★=Unique
      var u = line.match(/^(\s*[·✓]\s*)?([\s│├└─]*)(◉)(\s+)(\S+)(.*)$/);
      if (u) {
        var uOwner = u[1] ? (u[1].indexOf('✓') >= 0
          ? '<span class="tree-owned">✓</span> '
          : '<span class="tree-unowned">·</span> ') : '';
        var uPrefix = esc(u[2]);
        var usuffix = u[6];
        var uniRank = usuffix.indexOf('6★') >= 0 ? 'vi' : usuffix.indexOf('5★') >= 0 ? 'v' : 'iv';
        var uGlyphClass = 'tree-glyph-uni--' + uniRank;
        var uGlyph = glyphSpan(uGlyphClass, u[3]);
        var uid = u[5];
        var udelay = -((unqIdx++ * 0.9) % 4);
        var uslash = uid.indexOf('/');
        var uskillHtml;
        var uSkillClass = 'tree-unique-skillname--' + uniRank;
        var uIdClass = 'tree-unique-id--' + uniRank;
        if (uslash > 0) {
          var uHandle = uid.slice(0, uslash);
          uskillHtml = handleAnchor(uHandle, '<span class="tree-unique-contributor">' + esc(uHandle) + '</span>') +
                       '<span class="tree-unique-slash">/</span>' +
                       '<span class="' + uSkillClass + '">' + esc(uid.slice(uslash + 1)) + '</span>';
        } else {
          uskillHtml = '<span class="' + uIdClass + '">' + esc(uid) + '</span>';
        }
        var usuffixHtml = colorizeRankPills(colorizeShared(esc(usuffix)));
        output.push('<span class="tree-unique-line" style="animation-delay:' + udelay + 's">' +
               uOwner + uPrefix + uGlyph + esc(u[4]) + uskillHtml + usuffixHtml + '</span>');
        continue;
      }

      // 2b. Fusion Skill lines (·) — rank-keyed: 6★=Apex, 5★=Ultimate, 4★=Extra, etc.
      var f = line.match(/^(\s*[·✓]\s*)?([\s│├└─]*)(·)(\s+)(\S+)(.*)$/);
      if (f) {
        var fOwner = f[1] ? (f[1].indexOf('✓') >= 0
          ? '<span class="tree-owned">✓</span> '
          : '<span class="tree-unowned">·</span> ') : '';
        var fPrefix = esc(f[2]);
        var fsuffix = f[6];
        var fRank = '';
        if (fsuffix.indexOf('6★') >= 0) fRank = '--vi';
        else if (fsuffix.indexOf('5★') >= 0) fRank = '--v';
        else if (fsuffix.indexOf('4★') >= 0) fRank = '--iv';
        else if (fsuffix.indexOf('3★') >= 0) fRank = '--iii';
        else if (fsuffix.indexOf('2★') >= 0) fRank = '--ii';
        var fGlyphClass = 'tree-glyph-fusion';
        var fGlyph = glyphSpan(fGlyphClass, f[3]);
        var fid = f[5];
        var fdelay = -((unqIdx++ * 0.9) % 4);
        var fslash = fid.indexOf('/');
        var fskillHtml;
        var fSkillClass = 'tree-fusion-skillname' + fRank;
        var fIdClass = 'tree-fusion-id' + fRank;
        if (fslash > 0) {
          var fHandle = fid.slice(0, fslash);
          fskillHtml = handleAnchor(fHandle, '<span class="tree-fusion-contributor">' + esc(fHandle) + '</span>') +
                       '<span class="tree-fusion-slash">/</span>' +
                       '<span class="' + fSkillClass + '">' + esc(fid.slice(fslash + 1)) + '</span>';
        } else {
          fskillHtml = '<span class="' + fIdClass + '">' + esc(fid) + '</span>';
        }
        var fsuffixHtml = colorizeRankPills(colorizeShared(esc(fsuffix)));
        output.push('<span class="tree-fusion-line" style="animation-delay:' + fdelay + 's">' +
               fOwner + fPrefix + fGlyph + esc(f[4]) + fskillHtml + fsuffixHtml + '</span>');
        continue;
      }


      // 3. Basic Skill lines (○)
      var b = line.match(/^(\s*[·✓]\s*)?([\s│├└─]*)(○)(\s+)(\S+)(.*)$/);
      if (b) {
        var bOwner = b[1] ? (b[1].indexOf('✓') >= 0
          ? '<span class="tree-owned">✓</span> '
          : '<span class="tree-unowned">·</span> ') : '';
        var bPrefix = esc(b[2]);
        var bGlyph = glyphSpan('tree-glyph-basic', b[3]);
        var bid = b[5];
        var bsuffix = b[6];
        var bslash = bid.indexOf('/');
        var bskillHtml;
        if (bslash > 0) {
          var bHandle = bid.slice(0, bslash);
          bskillHtml = handleAnchor(bHandle, '<span class="tree-basic-contributor">' + esc(bHandle) + '</span>') +
                       '<span class="tree-basic-slash">/</span>' +
                       '<span class="tree-basic-skillname">' + esc(bid.slice(bslash + 1)) + '</span>';
        } else {
          bskillHtml = '<span class="tree-basic-id">' + esc(bid) + '</span>';
        }
        var bsuffixHtml = colorizeRankPills(colorizeShared(esc(bsuffix)));
        var lineClass = 'tree-basic-line';
        output.push('<span class="' + lineClass + '">' + bOwner + bPrefix + bGlyph + esc(b[4]) + bskillHtml + bsuffixHtml + '</span>');
        continue;
      }

      // 4. Separators and Catch-alls
      if (/^[═─]{3,}/.test(line.trim())) {
        output.push('<span class="tree-sep">' + esc(line) + '</span>');
        continue;
      }

      var out = esc(line);
      // Colorize standalone glyphs in section headers etc.
      out = out.replace(/○/g, glyphSpan('tree-glyph-basic', '○'));
      out = out.replace(/◉/g, glyphSpan('tree-glyph-uni--iv', '◉'));
      out = out.replace(/◆/g, glyphSpan('tree-glyph-suite--v', '◆'));
      out = out.replace(/· =/g, glyphSpan('tree-glyph-fusion', '·') + ' =');
      out = out.replace(/\[N★\]/g, '<span class="tree-rank">[N★]</span>');
      out = colorizeRankPills(out);
      out = colorizeShared(out);
      output.push(out);
    }

    // Wrap basics lines in a container
    var finalOutput = '';
    var inContainer = false;
    for (var j = 0; j < output.length; j++) {
      if (output[j].indexOf('tree-pure-line') !== -1) {
        if (!inContainer) {
          finalOutput += '<div class="tree-pure-container">';
          inContainer = true;
        }
        finalOutput += output[j];
      } else {
        if (inContainer) {
          finalOutput += '</div>';
          inContainer = false;
        }
        finalOutput += output[j] + '\n';
      }
    }
    if (inContainer) finalOutput += '</div>';

    return finalOutput;
  }

  function closeTreeDialog() {
    if (treeDialog.close) treeDialog.close();
    else treeDialog.removeAttribute('open');
  }

  treeNavBtn.addEventListener('click', openTreeDialog);
  treeCloseBtn.addEventListener('click', closeTreeDialog);
  if (window.GaiaTreeLens) window.GaiaTreeLens.onChange(function () {
    if (window.GaiaArborHome && window.GaiaTreeLens.getWorld() === 'arbor' && treeDialog.hasAttribute('open')) closeTreeDialog();
  });

  // Landing here via a nav redirect (mobile drawer link, or the desktop
  // "Skill Tree" button on a non-homepage page — see site-nav.js) carries
  // ?tree=1 instead of a direct click, since #treeDialog didn't exist yet on
  // the page that redirected. Open it once the dialog is available (#828;
  // do not let hud-toggle.js's ?field=1/?hud=1 3D-explorer params claim this).
  try {
    if (new URLSearchParams(window.location.search).get('tree') === '1') {
      openTreeDialog();
    }
  } catch (_) { /* ignore */ }

  treeDialog.addEventListener('click', function(e) {
    if (e.target === treeDialog) closeTreeDialog();
  });

  treeCopyBtn.addEventListener('click', function() {
    var text = _treeContent || treeDialogPre.textContent;
    navigator.clipboard.writeText(text).then(function() {
      treeCopyBtn.innerHTML = _tree_icon('copy-check', 13) + ' <span>Copied!</span>';
      treeCopyBtn.classList.add('copied');
      setTimeout(function() {
        treeCopyBtn.innerHTML = _tree_icon('copy', 13) + ' <span>Copy</span>';
        treeCopyBtn.classList.remove('copied');
      }, 1800);
    });
  });

  treeDownloadBtn.addEventListener('click', function() {
    var text = _treeContent || treeDialogPre.textContent;
    var blob = new Blob([text], { type: 'text/plain' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = window._treeDownloadName || 'gaia-skill-tree.md';
    a.click();
    URL.revokeObjectURL(a.href);
  });

  /* ── drag ── */
  var drag = { on: false, ox: 0, oy: 0, startL: 0, startT: 0 };

  treeHeader.addEventListener('mousedown', function(e) {
    if (e.target.closest('button')) return;
    var rect = treeDialog.getBoundingClientRect();
    treeDialog.style.margin = '0';
    treeDialog.style.position = 'fixed';
    treeDialog.style.left = rect.left + 'px';
    treeDialog.style.top = rect.top + 'px';
    drag.on = true;
    drag.ox = e.clientX;
    drag.oy = e.clientY;
    drag.startL = rect.left;
    drag.startT = rect.top;
    treeHeader.classList.add('dragging');
    e.preventDefault();
  });

  document.addEventListener('mousemove', function(e) {
    if (!drag.on) return;
    var W = window.innerWidth, H = window.innerHeight;
    var dw = treeDialog.offsetWidth, dh = treeDialog.offsetHeight;
    var l = Math.max(0, Math.min(W - dw, drag.startL + e.clientX - drag.ox));
    var t = Math.max(0, Math.min(H - dh, drag.startT + e.clientY - drag.oy));
    treeDialog.style.left = l + 'px';
    treeDialog.style.top = t + 'px';
  });

  document.addEventListener('mouseup', function() {
    if (!drag.on) return;
    drag.on = false;
    treeHeader.classList.remove('dragging');
  });
})();
