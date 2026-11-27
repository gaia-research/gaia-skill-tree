/**
 * docs/share/share.js
 * Fetches a Gaia share bundle from ?b=<url> and renders the sharer's
 * Skill Tree preview + per-skill install rows with copy buttons.
 *
 * Bundle shape (from src/gaia_cli/share.py build_share_bundle):
 *   {
 *     kind:          "gaia-share-bundle",
 *     bundleVersion: "1",
 *     generatedAt:   "<ISO8601>",
 *     sharer:        "<username>",
 *     sourceRepo:    "<url|null>",
 *     tree: {
 *       userId, updatedAt,
 *       unlockedSkills: [{ skillId, level, ... }],
 *       stats: {}
 *     },
 *     skillMeta: {
 *       "<skillId>": {
 *         name, level, type, named, genericRef, prereqs: [...]
 *       }
 *     },
 *     install: [
 *       { id, name, level, type, github?, suiteComponents?, genericSkillRef? }
 *     ]
 *   }
 *
 * Production: loaded only when window.location.search has ?b=.
 * Dev/test:   set window.SHARE_BUNDLE_OVERRIDE to a bundle object before
 *             loading this script to bypass the fetch (see sample.json).
 *
 * No external dependencies. Vanilla JS, no build step.
 */

(function () {
  'use strict';

  /* ── Constants ─────────────────────────────────────────── */

  var BUNDLE_KIND = 'gaia-share-bundle';

  var TIER_SYMBOL = {
    basic:    '○',
    extra:    '◇',
    unique:   '◉',
    ultimate: '◆'
  };

  // Stars strings 0★–6★ as produced by gaia CLI.
  var STAR_LABELS = ['0★', '1★', '2★', '3★', '4★', '5★', '6★'];

  /* ── Helpers ────────────────────────────────────────────── */

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  // Parse a stars string like "3★" or "3" into an integer 0-6, or null.
  function parseStars(levelStr) {
    if (!levelStr) return null;
    var s = String(levelStr).replace('★', '').trim();
    var n = parseInt(s, 10);
    return isNaN(n) ? null : Math.min(6, Math.max(0, n));
  }

  // Install ids and source URLs reach a shell command the visitor will paste,
  // so only the characters a registry id or a github blob URL can contain are
  // accepted. Everything below treats the bundle as hostile.
  var SAFE_ID = /^[A-Za-z0-9][A-Za-z0-9._\/-]*$/;
  var MAX_ID = 200;
  var MAX_URL = 500;
  var SAFE_URL_CHARS = /^https:\/\/github\.com\/[A-Za-z0-9._~%+@\/-]+$/;
  var PLAIN_SHELL = /^[A-Za-z0-9._\/:@%+~-]+$/;

  function isSafeId(id) {
    return typeof id === 'string' && id.length <= MAX_ID && SAFE_ID.test(id) && id.indexOf('..') === -1;
  }

  // https://github.com/... only. The raw string is validated segment by segment
  // (no ".", "..", empty, backslash or percent-encoded segment, which also
  // rules out %2e / %252e traversal), must have the GitHub shape the CLI
  // accepts, and must round-trip through URL unchanged so the string that is
  // copied is exactly the string that was checked.
  var SEGMENT = /^[A-Za-z0-9._-]+$/;
  function isSafeGithubUrl(url) {
    if (typeof url !== 'string' || url.length > MAX_URL || !SAFE_URL_CHARS.test(url)) return false;
    var prefix = 'https://github.com/';
    if (url.indexOf(prefix) !== 0) return false;
    var segs = url.slice(prefix.length).split('/');
    for (var i = 0; i < segs.length; i++) {
      if (!SEGMENT.test(segs[i]) || segs[i] === '.' || segs[i] === '..') return false;
    }
    // /owner/repo, or /owner/repo/(tree|blob)/<branch>/<path...>
    if (segs.length !== 2 && !(segs.length >= 5 && (segs[2] === 'tree' || segs[2] === 'blob'))) return false;
    var u;
    try { u = new URL(url); } catch (e) { return false; }
    return u.protocol === 'https:' && u.hostname === 'github.com' &&
      !u.username && !u.password && !u.port && !u.search && !u.hash &&
      u.href === url && u.pathname === '/' + segs.join('/');
  }

  // POSIX single-quote quoting; a no-op for values that are already plain.
  function shellQuote(value) {
    var v = String(value);
    if (PLAIN_SHELL.test(v)) return v;
    return "'" + v.replace(/'/g, "'\\''") + "'";
  }

  // Produce the gaia install command for a manifest entry, or null when the
  // entry carries neither a safe id nor a safe github URL. Re-validates so the
  // copied command never contains anything the validators would have refused.
  function installCommand(entry) {
    if (!entry || typeof entry !== 'object') return null;
    // Named-skill ids contain "/" (e.g. "mattpocock/grill-me") — install by id.
    if (isSafeId(entry.id)) return 'gaia install ' + shellQuote(entry.id);
    if (isSafeGithubUrl(entry.github)) return 'gaia install ' + shellQuote(entry.github);
    return null;
  }

  // Flash "Copied!" on a button for 1.4 s then restore the original label.
  function flashCopied(btn, originalLabel) {
    btn.setAttribute('data-copied', 'true');
    btn.textContent = 'Copied!';
    setTimeout(function () {
      btn.removeAttribute('data-copied');
      btn.textContent = originalLabel;
    }, 1400);
  }

  function copyText(text, btn, originalLabel) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        flashCopied(btn, originalLabel);
      }).catch(function () {
        legacyCopy(text, btn, originalLabel);
      });
    } else {
      legacyCopy(text, btn, originalLabel);
    }
  }

  function legacyCopy(text, btn, originalLabel) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.cssText = 'position:fixed;opacity:0;pointer-events:none';
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    try {
      document.execCommand('copy');
      flashCopied(btn, originalLabel);
    } catch (e) {/* silent */ }
    document.body.removeChild(ta);
  }

  /* ── Tree preview renderer ──────────────────────────────── */

  // Produce a coloured ASCII tree from skillMeta.
  // Returns an array of HTML spans (one per line) with colour applied inline
  // via data-level attributes (CSS handles the colour via --rank-N tokens).
  function renderTreeLines(skillMeta) {
    var ids = Object.keys(skillMeta);
    if (!ids.length) return [];

    // Find roots: skills not referenced as a prereq of any other.
    var allPrereqs = Object.create(null);
    ids.forEach(function (sid) {
      (skillMeta[sid].prereqs || []).forEach(function (p) { allPrereqs[p] = true; });
    });
    var roots = ids.filter(function (sid) { return !allPrereqs[sid]; }).sort();
    if (!roots.length) roots = ids.slice().sort(); // cycle fallback

    var lines = [];
    var seen = Object.create(null);

    function render(sid, prefix, isLast) {
      var m = skillMeta[sid] || {};
      var type = m.type || 'basic';
      var symbol = TIER_SYMBOL[type] || '○';
      var levelStr = m.level || '?';
      var starNum = parseStars(levelStr);
      var star = (starNum !== null && starNum > 0 && !isArbor()) ? ' ' + levelStr : '';
      var label = symbol + ' ' + sid + star;
      var connector = isLast ? '└── ' : '├── ';

      if (seen[sid]) {
        lines.push(
          '<span class="tree-connector">' + escapeHtml(prefix + connector) + '</span>' +
          '<span class="tree-see-above">' + escapeHtml(label) + ' (see above)</span>'
        );
        return;
      }
      seen[sid] = true;

      var levelAttr = (starNum !== null) ? ' data-level="' + starNum + '"' : '';
      lines.push(
        '<span class="tree-connector">' + escapeHtml(prefix + connector) + '</span>' +
        '<span class="tree-skill"' + levelAttr + '>' + escapeHtml(label) + '</span>'
      );

      var children = (m.prereqs || []).filter(function (p) { return skillMeta[p]; }).sort();
      var childPrefix = prefix + (isLast ? '    ' : '│   ');
      children.forEach(function (child, i) {
        render(child, childPrefix, i === children.length - 1);
      });
    }

    roots.forEach(function (root, i) {
      render(root, '', i === roots.length - 1);
    });

    return lines;
  }

  /* ── Render functions ───────────────────────────────────── */

  function renderHero(sharer) {
    var sharerEl = document.getElementById('share-sharer');
    var subtitleEl = document.getElementById('share-subtitle');
    if (sharerEl) sharerEl.textContent = sharer;
    if (subtitleEl) subtitleEl.removeAttribute('hidden');
  }

  function renderTree(skillMeta, sharer) {
    var block = document.getElementById('share-tree-block');
    if (!block) return;

    var treeLines = renderTreeLines(skillMeta);
    if (!treeLines.length) {
      block.setAttribute('hidden', '');
      return;
    }

    var heading = block.querySelector('.share-tree-block__heading');
    if (heading) heading.textContent = 'Skill Tree — ' + sharer;

    var pre = block.querySelector('.share-tree-block__pre');
    if (pre) pre.innerHTML = treeLines.join('\n');

    block.removeAttribute('hidden');
  }

  function renderSkillRows(manifest) {
    var container = document.getElementById('share-skill-rows');
    var actionsEl = document.getElementById('share-actions');
    var countEl = document.getElementById('share-skill-count');

    if (!container) return;

    if (!manifest || !manifest.length) {
      // Empty bundle — show illustration block, hide actions.
      if (actionsEl) actionsEl.setAttribute('hidden', '');
      container.innerHTML = renderStateBlock(
        '◇',
        'Nothing to share yet.',
        'This Skill Tree has no installable skills. Once skills are named and pushed to a repository, they appear here.'
      );
      return;
    }

    if (countEl) countEl.textContent = manifest.length + ' skill' + (manifest.length !== 1 ? 's' : '');
    if (actionsEl) actionsEl.removeAttribute('hidden');

    var items = manifest.map(function (entry) {
      var type = entry.type || 'basic';
      var glyph = TIER_SYMBOL[type] || '○';
      var name = entry.name || entry.id || '(unknown)';
      var levelStr = entry.level || '?';
      var starNum = parseStars(levelStr);
      var levelAttr = (starNum !== null) ? ' data-level="' + starNum + '"' : '';
      var starsDisplay = (starNum !== null && starNum > 0) ? levelStr : '—';

      // Contributor handle: extract from id if it contains "/"
      var contributor = '';
      if (entry.id && entry.id.indexOf('/') !== -1) {
        contributor = entry.id.split('/')[0];
      }

      var cmd = installCommand(entry);
      var copyBtn = cmd
        ? '<button class="btn-copy-install" type="button" ' +
            'data-cmd="' + escapeHtml(cmd) + '" ' +
            'aria-label="Copy install command for ' + escapeHtml(name) + '">' +
            'Copy install' +
          '</button>'
        : '';

      return '<li class="share-skill-row">' +
        '<span class="share-skill-row__glyph" data-tier="' + escapeHtml(type) + '" aria-hidden="true">' +
          escapeHtml(glyph) +
        '</span>' +
        '<span class="share-skill-row__info">' +
          '<span class="share-skill-row__name"' + levelAttr + '>' + escapeHtml(name) + '</span>' +
          (contributor
            ? '<span class="share-skill-row__contributor" aria-label="Origin Contributor">' + escapeHtml(contributor) + '</span>'
            : '') +
        '</span>' +
        '<span class="share-skill-row__stars" aria-label="Stars">' + escapeHtml(starsDisplay) + '</span>' +
        copyBtn +
      '</li>';
    });

    var ul = document.createElement('ul');
    ul.className = 'share-skill-list';
    ul.setAttribute('aria-label', 'Installable skills');
    ul.innerHTML = items.join('');
    container.innerHTML = '';
    container.appendChild(ul);

    // Wire per-row copy buttons.
    ul.querySelectorAll('.btn-copy-install').forEach(function (btn) {
      btn.addEventListener('click', function () {
        copyText(btn.getAttribute('data-cmd'), btn, 'Copy install');
      });
    });
  }

  function renderFooterNote(generatedAt) {
    var el = document.getElementById('share-footer-note');
    if (!el) return;
    var genEl = el.querySelector('.share-footer-note__generated');
    if (genEl && generatedAt) {
      var d = new Date(generatedAt);
      var dateStr = isNaN(d.getTime()) ? generatedAt : d.toLocaleDateString('en-US', {
        year: 'numeric', month: 'short', day: 'numeric'
      });
      genEl.textContent = 'Generated ' + dateStr;
    }
    el.removeAttribute('hidden');
  }

  /* ── State blocks (empty / error / no-param) ─────────────── */

  function renderStateBlock(glyph, title, body, extra) {
    return '<div class="share-state-block">' +
      '<div class="share-state-block__glyph" aria-hidden="true">' + escapeHtml(glyph) + '</div>' +
      '<p class="share-state-block__title">' + escapeHtml(title) + '</p>' +
      '<p class="share-state-block__body">' + escapeHtml(body) + '</p>' +
      (extra || '') +
    '</div>';
  }

  function showError(title, body, urlStr) {
    hideLoading();
    var container = document.getElementById('share-skill-rows');
    var actions = document.getElementById('share-actions');
    var tree = document.getElementById('share-tree-block');
    var heroSub = document.getElementById('share-subtitle');

    if (actions) actions.setAttribute('hidden', '');
    if (tree) tree.setAttribute('hidden', '');
    if (heroSub) heroSub.setAttribute('hidden', '');

    if (container) {
      var urlBlock = urlStr
        ? '<p class="share-state-block__url">' + escapeHtml(urlStr) + '</p>'
        : '';
      container.innerHTML = renderStateBlock('◇', title, body, urlBlock);
    }
  }

  function hideLoading() {
    var el = document.getElementById('share-loading');
    if (el) el.setAttribute('hidden', '');
  }

  function showContent() {
    var el = document.getElementById('share-content');
    if (el) el.removeAttribute('hidden');
  }

  /* ── Copy-all button ─────────────────────────────────────── */

  function wireCopyAll(manifest) {
    var btn = document.getElementById('share-copy-all-btn');
    if (!btn || !manifest || !manifest.length) {
      if (btn) btn.setAttribute('disabled', '');
      return;
    }
    if (!manifest.some(function (e) { return installCommand(e); })) { btn.setAttribute('disabled', ''); return; }
    var block = manifest.map(function (e) { return installCommand(e); })
      .filter(function (c) { return c; }).join('\n');
    btn.removeAttribute('disabled');
    btn.onclick = function () {
      copyText(block, btn, 'Copy all');
    };
  }

  /* ── Main render ─────────────────────────────────────────── */

  function isArbor() {
    return document.documentElement.getAttribute('data-world') === 'arbor';
  }

  var current = null;

  function renderValidation(skipped, source) {
    var el = document.getElementById('share-validation');
    if (!el) return;
    var msg = 'Structure check passed for ' + source + '. Sources are not fetched and levels are as the sharer reported them.';
    if (skipped && skipped.length) {
      msg += ' ' + skipped.length + ' install entr' + (skipped.length === 1 ? 'y was' : 'ies were') + ' skipped: ' + skipped.slice(0, 3).join('; ') + (skipped.length > 3 ? '; and more' : '') + '.';
    }
    el.textContent = msg;
    el.removeAttribute('hidden');
  }

  // Draws a validated bundle. Returns true on success. A rendering failure is
  // shown as an error state, never thrown, and "Structure check passed" is
  // only written after everything drew.
  function renderBundle(bundle, skipped, source) {
    hideLoading();
    showContent();
    var validation = document.getElementById('share-validation');
    if (validation) { validation.setAttribute('hidden', ''); validation.textContent = ''; }
    try {
      var sharer   = bundle.sharer || (bundle.tree || {}).userId || 'unknown';
      var skillMeta = bundle.skillMeta || {};
      var manifest  = bundle.install || [];
      var generatedAt = bundle.generatedAt || null;

      renderHero(String(sharer));
      renderTree(skillMeta, String(sharer));
      renderSkillRows(manifest);
      wireCopyAll(manifest);
      renderFooterNote(generatedAt);
      current = { bundle: bundle, skipped: skipped, source: source };
      renderValidation(skipped, source || 'this bundle');
      return true;
    } catch (e) {
      current = null;
      showError(
        'This bundle could not be displayed.',
        'It passed the structure check but drawing it failed (' + (e && e.message ? e.message : 'unknown error') +
          '). Ask the sharer to regenerate it with gaia share, or check the JSON for unusual nesting.',
        null
      );
      return false;
    }
  }

  /* ── Bundle fetcher ──────────────────────────────────────── */

  // Structural check only. Returns { bundle, skipped: [reason...] } or throws
  // an Error whose message says exactly what is wrong. It never claims the
  // sources exist or that the levels are true.
  function validateBundle(data, ref) {
    if (!data || typeof data !== 'object' || Array.isArray(data)) {
      throw new Error('Bundle at ' + ref + ' is not a JSON object.');
    }
    if (data.kind !== BUNDLE_KIND) {
      throw new Error('Not a Gaia share bundle (expected kind "' + BUNDLE_KIND + '").');
    }
    if (String(data.bundleVersion) !== '1') {
      throw new Error('Unsupported bundleVersion ' + JSON.stringify(data.bundleVersion) + ' (this page reads version "1").');
    }
    if (!Array.isArray(data.install)) {
      throw new Error('The bundle has no install list (install must be an array).');
    }
    var skillMeta = validateSkillMeta(data.skillMeta);
    if (data.sharer != null && typeof data.sharer !== 'string') {
      throw new Error('sharer must be a string.');
    }
    if (data.generatedAt != null && typeof data.generatedAt !== 'string') {
      throw new Error('generatedAt must be a string.');
    }
    if (data.install.length > 5000) throw new Error('The install list has too many entries.');
    var skipped = [];
    var kept = [];
    data.install.forEach(function (entry, i) {
      var label = 'install[' + i + ']';
      if (!entry || typeof entry !== 'object' || Array.isArray(entry)) { skipped.push(label + ' is not an object'); return; }
      var hasId = entry.id != null && entry.id !== '';
      if (hasId && !isSafeId(entry.id)) {
        // A present but unsafe id is never copied into a command, and the
        // entry is not rescued by its source URL: the pair is inconsistent.
        skipped.push(label + ' has an id with characters a skill id cannot contain');
        return;
      }
      var id = hasId ? entry.id : '';
      var github = isSafeGithubUrl(entry.github) ? entry.github : '';
      if (!id && !github) {
        skipped.push(label + ' has no usable id or https://github.com source URL');
        return;
      }
      // Normalise to the validated values actually used downstream; nothing
      // else from the entry survives.
      kept.push({
        id: id,
        github: github,
        name: typeof entry.name === 'string' ? entry.name.slice(0, 200) : '',
        level: (typeof entry.level === 'string' || typeof entry.level === 'number') ? String(entry.level).slice(0, 20) : '',
        type: typeof entry.type === 'string' ? entry.type.slice(0, 40) : ''
      });
    });
    if (data.install.length && !kept.length) {
      throw new Error('None of the ' + data.install.length + ' install entries are usable: ' + skipped.slice(0, 3).join('; ') + '.');
    }
    return { bundle: Object.assign({}, data, { skillMeta: skillMeta, install: kept }), skipped: skipped };
  }

  // Nested structure check for skillMeta. Returns a normalised copy (own keys
  // only, validated fields only) or throws naming the offending entry.
  function validateSkillMeta(meta) {
    var out = Object.create(null);
    if (meta == null) return out;
    if (typeof meta !== 'object' || Array.isArray(meta)) {
      throw new Error('skillMeta must be an object keyed by skill id.');
    }
    var keys = Object.keys(meta);
    if (keys.length > 5000) throw new Error('skillMeta has too many entries.');
    keys.forEach(function (sid) {
      var label = 'skillMeta[' + JSON.stringify(sid.slice(0, 60)) + ']';
      if (!isSafeId(sid)) throw new Error(label + ' is keyed by an id a skill id cannot contain.');
      var m = meta[sid];
      if (!m || typeof m !== 'object' || Array.isArray(m)) throw new Error(label + ' must be an object.');
      ['name', 'type'].forEach(function (f) {
        if (m[f] != null && typeof m[f] !== 'string') throw new Error(label + '.' + f + ' must be a string.');
      });
      if (m.level != null && typeof m.level !== 'string' && typeof m.level !== 'number') {
        throw new Error(label + '.level must be a string or number.');
      }
      var prereqs = [];
      if (m.prereqs != null) {
        if (!Array.isArray(m.prereqs)) throw new Error(label + '.prereqs must be an array of skill ids.');
        if (m.prereqs.length > 200) throw new Error(label + '.prereqs has too many entries.');
        m.prereqs.forEach(function (p, j) {
          if (!isSafeId(p)) throw new Error(label + '.prereqs[' + j + '] is not a valid skill id.');
          prereqs.push(p);
        });
      }
      out[sid] = {
        name: typeof m.name === 'string' ? m.name.slice(0, 200) : '',
        type: typeof m.type === 'string' ? m.type.slice(0, 40) : '',
        level: (m.level == null) ? '' : String(m.level).slice(0, 20),
        prereqs: prereqs
      };
    });
    return out;
  }

  function fetchBundle(url, onSuccess, onError) {
    var xhr = new XMLHttpRequest();
    xhr.open('GET', url, true);
    xhr.timeout = 30000;
    xhr.onload = function () {
      if (xhr.status === 200) {
        try {
          var data = JSON.parse(xhr.responseText);
          var res = validateBundle(data, url);
          onSuccess(res.bundle, res.skipped);
        } catch (e) {
          onError('malformed', e.message, url);
        }
      } else if (xhr.status === 404) {
        onError('notfound', null, url);
      } else {
        onError('network', 'HTTP ' + xhr.status, url);
      }
    };
    xhr.ontimeout = function () {
      onError('network', 'Request timed out after 30 s.', url);
    };
    xhr.onerror = function () {
      onError('network', null, url);
    };
    xhr.send();
  }

  /* ── Check a bundle you already hold (file or pasted JSON) ── */

  function checkText(text, source) {
    var out = document.getElementById('share-check-result');
    function fail(msg) {
      if (out) { out.textContent = msg; out.setAttribute('data-state', 'error'); out.removeAttribute('hidden'); }
    }
    if (!text || !text.trim()) { fail('Nothing to check: choose a file or paste the bundle JSON.'); return; }
    var data;
    try { data = JSON.parse(text); } catch (e) { fail('Not valid JSON: ' + e.message); return; }
    var res;
    try { res = validateBundle(data, source); } catch (e) { fail('Not accepted: ' + e.message); return; }
    if (out) { out.setAttribute('hidden', ''); out.textContent = ''; }
    if (!renderBundle(res.bundle, res.skipped, source)) {
      fail('Accepted by the structure check but could not be displayed. See the message below the form.');
      return;
    }
    var chk = document.getElementById('share-check');
    if (chk) chk.removeAttribute('open');
    var rows = document.getElementById('share-actions');
    if (rows && rows.scrollIntoView) rows.scrollIntoView({ block: 'nearest' });
  }

  function wireChecker() {
    var file = document.getElementById('share-check-file');
    var area = document.getElementById('share-check-text');
    var btn = document.getElementById('share-check-btn');
    if (file) {
      file.addEventListener('change', function () {
        var f = file.files && file.files[0];
        if (!f) return;
        if (f.size > 2 * 1024 * 1024) {
          checkText('', f.name);
          var out = document.getElementById('share-check-result');
          if (out) out.textContent = 'Not accepted: ' + f.name + ' is larger than 2 MB, which no share bundle should be.';
          return;
        }
        var r = new FileReader();
        r.onload = function () { checkText(String(r.result), f.name); };
        r.onerror = function () {
          var out = document.getElementById('share-check-result');
          if (out) { out.textContent = 'The file could not be read.'; out.setAttribute('data-state', 'error'); out.removeAttribute('hidden'); }
        };
        r.readAsText(f);
      });
    }
    if (btn) btn.addEventListener('click', function () { checkText(area ? area.value : '', 'the pasted bundle'); });
  }

  /* ── Entry point ─────────────────────────────────────────── */

  // Test seam: lets node --test load the validators without a DOM.
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      validateBundle: validateBundle, installCommand: installCommand,
      isSafeId: isSafeId, isSafeGithubUrl: isSafeGithubUrl, shellQuote: shellQuote,
      renderTreeLines: renderTreeLines, renderBundle: renderBundle
    };
    return;
  }

  window.addEventListener('gaia:world-change', function () {
    if (current) renderBundle(current.bundle, current.skipped, current.source);
  });

  function init() {
    // Dev override — allows local testing without a live URL.
    if (window.SHARE_BUNDLE_OVERRIDE) {
      try {
        var ov = validateBundle(window.SHARE_BUNDLE_OVERRIDE, '(override)');
        renderBundle(ov.bundle, ov.skipped, 'the test bundle');
      } catch (e) {
        showError('Invalid bundle', 'The test bundle is malformed: ' + e.message, null);
      }
      return;
    }

    wireChecker();

    var params = new URLSearchParams(window.location.search);
    var bundleUrl = params.get('b');

    if (bundleUrl) {
      var chk = document.getElementById('share-check');
      if (chk) chk.removeAttribute('open');
    }

    if (!bundleUrl) {
      hideLoading();
      showContent();
      showError(
        'No bundle link provided.',
        'Open this page from a gaia share link. Example:',
        null
      );
      // Swap the body text for the no-param case to show the example command.
      var container = document.getElementById('share-skill-rows');
      if (container) {
        var block = container.querySelector('.share-state-block');
        if (block) {
          var bodyEl = block.querySelector('.share-state-block__body');
          if (bodyEl) {
            bodyEl.textContent = 'Open this page from a gaia share link, or run:';
            var cmd = document.createElement('code');
            cmd.className = 'share-state-block__cmd';
            cmd.textContent = 'gaia share\n# then open the printed URL in a browser';
            block.appendChild(cmd);
          }
        }
      }
      return;
    }

    fetchBundle(
      bundleUrl,
      function (bundle, skipped) {
        renderBundle(bundle, skipped, 'the linked bundle');
      },
      function (kind, detail, url) {
        if (kind === 'notfound') {
          showError(
            'Bundle not reachable.',
            'The link may have expired or moved. Ask the sharer to regenerate with gaia share.',
            url
          );
        } else if (kind === 'malformed') {
          showError(
            'Invalid bundle.',
            'The file could not be parsed as a Gaia share bundle. Ask the sharer to regenerate.',
            url
          );
        } else {
          showError(
            'Bundle not reachable.',
            'The link may have expired or moved. Ask the sharer to regenerate with gaia share.',
            url
          );
        }
      }
    );
  }

  // Run after DOM is ready.
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

}());
