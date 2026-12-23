/**
 * Gaia Benchmark Leaderboard — shared renderer
 *
 * Reads data-benchmark="<slug>" from #lb-content (or falls back to the slug
 * inferred from the URL path) and fetches:
 *   <root>/api/v1/benchmarks/<slug>.json
 *
 * Renders three sections:
 *   1. Verified  — provenance/lane verified (or legacy ci-reproduced/verifier-attested), 2.0x TM lane
 *   2. Reported  — provenance/lane reported (or legacy mirrored), 1.0x TM lane
 *   3. Rejected  — rejected/pending/candidate/unknown rows, 0x TM lane
 *
 * Aesthetic: mirrors scripts/leaderboard.html (grade-banded tables, sortable,
 * mono font, --grade-* tokens).  No new design — Sprint F rewrites this.
 */
(function () {
  'use strict';

  /* ── Helpers ─────────────────────────────────────────────────── */

  function getRootPath() {
    // The site is served from its root on localhost (python -m http.server)
    // and on GitHub Pages (custom domain gaiaskilltree.com), so an absolute
    // path reaches the API regardless of page depth. This avoids the
    // depth-miscount that fetched /benchmarks/api/... instead of /api/...
    if (window.location.protocol !== 'file:') return '/';
    // file:// fallback: walk up to the docs root by counting the segments
    // from the first known mount to the page (…/benchmarks/<slug>/index.html).
    var parts = window.location.pathname.replace(/\/[^/]*$/, '').replace(/\/+$/, '').split('/');
    var mounts = (window.GAIA_MOUNTS || []);
    for (var i = parts.length - 1; i >= 0; i--) {
      if (mounts.indexOf(parts[i]) !== -1) {
        var rel = '';
        for (var j = 0; j < parts.length - i; j++) rel += '../';
        return rel;
      }
    }
    return '../../'; // safe default for /benchmarks/<slug>/
  }

  function scoreColor(score, unit) {
    if (score === null || score === undefined) return '#64748b';
    var pct = unit === 'pct' ? score : score * 100;
    if (pct >= 85) return 'var(--grade-S, #e2d5f8)';
    if (pct >= 70) return 'var(--grade-A, #fbbf24)';
    if (pct >= 50) return 'var(--grade-B, #94a3b8)';
    return 'var(--grade-C, #b87333)';
  }

  function scoreGrade(score, unit) {
    if (score === null || score === undefined) return 'u';
    var pct = unit === 'pct' ? score : score * 100;
    if (pct >= 85) return 'S';
    if (pct >= 70) return 'A';
    if (pct >= 50) return 'B';
    return 'C';
  }

  function fmtScore(score, unit) {
    if (score === null || score === undefined) return '—';
    if (unit === 'pct') return score.toFixed(1) + '%';
    if (unit === 'pass@1') return (score * 100).toFixed(1) + '% pass@1';
    return String(score);
  }

  function fmtDate(iso) {
    if (!iso) return '—';
    try { return iso.slice(0, 10); } catch (e) { return iso; }
  }

  // Builds one element. className and text are optional; text goes in through
  // textContent, so data values are never parsed as markup.
  function makeEl(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  // Returns a node (or a text node) for the skill cell.
  function skillLink(skillId, root) {
    if (!skillId) return document.createTextNode('—');
    var parts = skillId.split('/');
    if (parts.length !== 2) return document.createTextNode(String(skillId));
    var link = makeEl('a', null, skillId);
    link.setAttribute('href', root + 'named/' + parts[0] + '/' + parts[1] + '.html');
    return link;
  }

  // Attestor values are contributor-submitted evidence. Only an http(s)
  // address becomes a link (same scheme rule as A.url in docs/js/atlas-core.js:
  // control characters and spaces dropped, then http or https required);
  // anything else, javascript: and data: included, is shown as plain text.
  function attestorLink(url) {
    if (!url) return document.createTextNode('—');
    var text = String(url);
    var label = text.replace(/^https?:\/\//, '').slice(0, 48);
    var href = text.replace(/[\u0000-\u0020\u007f]+/g, '');
    if (!/^https?:\/\//i.test(href)) return document.createTextNode(label);
    var link = makeEl('a', null, label);
    link.setAttribute('href', href);
    link.setAttribute('target', '_blank');
    link.setAttribute('rel', 'noopener');
    return link;
  }

  /* ── Table builder ────────────────────────────────────────────── */

  function buildTable(rows, unit, root, showRank) {
    if (!rows || !rows.length) return makeEl('p', 'lb-empty', 'No entries.');

    var wrap = makeEl('div', 'lb-table-wrap');
    var table = makeEl('table');
    var headRow = makeEl('tr');
    var heads = ['Skill', 'Score', 'Model', 'Run', 'Attestor'];
    if (showRank) heads.unshift('Rank');
    heads.forEach(function (label) {
      headRow.appendChild(makeEl('th', label === 'Rank' ? 'lb-rank' : null, label));
    });
    var thead = makeEl('thead');
    thead.appendChild(headRow);
    table.appendChild(thead);

    var tbody = makeEl('tbody');
    rows.forEach(function (row, idx) {
      var grade = scoreGrade(row.score, unit);
      var tr = makeEl('tr');
      if (showRank) tr.appendChild(makeEl('td', 'lb-rank lb-mono', String(idx + 1)));

      var skillCell = makeEl('td', 'lb-skill');
      skillCell.appendChild(skillLink(row.skillId, root));
      tr.appendChild(skillCell);

      var scoreCell = makeEl('td', 'lb-score lb-mono');
      scoreCell.setAttribute('style', 'color:' + scoreColor(row.score, unit));
      scoreCell.appendChild(makeEl('span', 'lb-badge lb-badge-' + grade, grade));
      scoreCell.appendChild(document.createTextNode(' ' + fmtScore(row.score, unit)));
      tr.appendChild(scoreCell);

      tr.appendChild(makeEl('td', 'lb-mono lb-dim', String(row.modelRef || '—')));
      tr.appendChild(makeEl('td', 'lb-mono lb-dim', String(fmtDate(row.runAt))));

      var attestorCell = makeEl('td', 'lb-attns');
      attestorCell.appendChild(attestorLink(row.attestor));
      tr.appendChild(attestorCell);

      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    return wrap;
  }

  /* ── Section builder ──────────────────────────────────────────── */

  function buildSection(title, badge, rows, unit, root, opts) {
    opts = opts || {};
    var section = makeEl('section', 'lb-section' + (opts.dim ? ' lb-section-dim' : ''));
    var heading = makeEl('h2', 'lb-section-title');
    heading.appendChild(document.createTextNode(title));
    if (badge) {
      heading.appendChild(document.createTextNode(' '));
      heading.appendChild(makeEl('span', 'lb-badge lb-badge-prov lb-badge-' + badge.cls, badge.text));
    }
    heading.appendChild(document.createTextNode(' '));
    heading.appendChild(makeEl('span', 'lb-count', String(rows.length)));
    section.appendChild(heading);
    if (opts.note) section.appendChild(makeEl('p', 'lb-note', opts.note));
    section.appendChild(buildTable(rows, unit, root, !opts.noRank));
    return section;
  }

  /* ── Search + sort ─────────────────────────────────────────────── */

  var _allRows = [];
  var _unit = '';
  var _root = '';
  var _benchmarkId = '';
  var _searchEl = null;
  var _mount = null;

  function filterRows(rows, query) {
    if (!query) return rows;
    var q = query.toLowerCase();
    return rows.filter(function (r) {
      return (r.skillId || '').toLowerCase().indexOf(q) !== -1 ||
        (r.modelRef || '').toLowerCase().indexOf(q) !== -1;
    });
  }

  function laneOf(row) {
    var p = String(row.provenance || '').toLowerCase();
    if (p === 'verified' || p === 'ci-reproduced' || p === 'verifier-attested') return 'verified';
    if (p === 'reported' || p === 'mirrored') return 'reported';
    return 'rejected';
  }

  function render(rows, query) {
    var filtered = filterRows(rows, query);
    var verified = filtered.filter(function (r) { return laneOf(r) === 'verified'; });
    var reported = filtered.filter(function (r) { return laneOf(r) === 'reported'; });
    var rejected = filtered.filter(function (r) { return laneOf(r) === 'rejected'; });

    // Lanes are row-level: a benchmark page shows whichever of Verified,
    // Reported, and Rejected its own rows populate. No benchmark carries a
    // single global lane.
    var sections = [];

    if (verified.length) {
      sections.push(buildSection('Verified', { text: 'Verified · 2× TM lane', cls: 'verified' }, verified, _unit, _root));
    }
    if (reported.length) {
      sections.push(buildSection(
        'Reported',
        { text: 'Reported · 1× TM lane', cls: 'cited' },
        reported, _unit, _root,
        { note: 'Reported rows are public claims or mirrored benchmark evidence accepted by the human gate. They count at the reported 1.0× lane and do not imply Gaia CI/verifier reproduction.' }
      ));
    }
    if (rejected.length) {
      sections.push(buildSection(
        'Rejected / no score',
        { text: '0× TM lane', cls: 'pending' },
        rejected, _unit, _root,
        {
          dim: true,
          noRank: true,
          note: 'Rejected, pending, unknown, candidate, and catalog-blacklisted rows score zero. They remain visible as audit history.'
        }
      ));
    }

    if (!sections.length) sections.push(makeEl('p', 'lb-empty', 'No entries match your search.'));
    _mount.replaceChildren.apply(_mount, sections);
  }

  function onSearch() {
    render(_allRows, _searchEl ? _searchEl.value : '');
  }

  /* ── Init ─────────────────────────────────────────────────────── */

  function init() {
    _mount = document.getElementById('lb-content');
    if (!_mount) return;

    var slug = _mount.getAttribute('data-benchmark');
    if (!slug) {
      // Infer from URL path: /benchmarks/<slug>/
      var m = window.location.pathname.match(/\/benchmarks\/([^/]+)\//);
      slug = m ? m[1] : '';
    }
    if (!slug) { _mount.replaceChildren(makeEl('p', 'lb-empty', 'Could not determine benchmark slug.')); return; }

    _root = getRootPath();
    var apiUrl = _root + 'api/v1/benchmarks/' + slug + '.json';

    _mount.replaceChildren(makeEl('p', 'lb-loading', 'Loading leaderboard\u2026'));

    _searchEl = document.getElementById('lb-search');
    if (_searchEl) _searchEl.addEventListener('input', onSearch);

    fetch(apiUrl)
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        _allRows = data.rows || [];
        _unit = data.unit || '';
        _benchmarkId = data.benchmarkId || slug;

        // Update meta elements if present
        var metaEl = document.getElementById('lb-meta');
        if (metaEl) {
          var total = _allRows.length;
          metaEl.textContent = total + ' entr' + (total === 1 ? 'y' : 'ies') + ' \u00b7 benchmarkId: ' + _benchmarkId + ' \u00b7 unit: ' + _unit;
        }

        render(_allRows, _searchEl ? _searchEl.value : '');
      })
      .catch(function (err) {
        _mount.replaceChildren(makeEl('p', 'lb-empty', 'Failed to load leaderboard data: ' + String(err)));
      });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
