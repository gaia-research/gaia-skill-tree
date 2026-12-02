(function () {
  var version = window.GAIA_VERSION ? '?v=' + window.GAIA_VERSION : '';
  // Derive the site prefix from this shared script's own mount (including /badges/).
  var scriptSrc = document.currentScript && document.currentScript.getAttribute('src');
  var prefix = (scriptSrc && scriptSrc.match(/^(.*)js\/page-ia\.js(?:\?.*)?$/) || [])[1] || '';
  var GRAPH_URL = prefix + 'graph/gaia.json' + version;
  var NAMED_URL = prefix + 'graph/named/index.json' + version;

  // ── SHARED JSON FETCH CACHE ────────────────────────────────────
  // graph/gaia.json is ~733 KB and graph/named/index.json is ~1.29 MB.
  // The homepage loads both skill-graph.js and page-ia.js, which each
  // fetched the same two URLs independently — ~2 MB of duplicate
  // transfer on every load. Both files install this identical, idempotent
  // helper: whoever runs first creates window.GAIA_JSON_CACHE and the
  // other reuses it, so each URL is fetched at most once per page load
  // and both consumers await the same in-flight promise.
  //
  // Deliberately self-contained and duplicated rather than split into a
  // fourth script file — either consumer must work standalone (codex.html,
  // privacy.html and starless.html load page-ia.js without skill-graph.js)
  // with no load-order requirement between them.
  if (!window.GAIA_JSON_CACHE) {
    window.GAIA_JSON_CACHE = {
      inflight: {},
      // Resolves with parsed JSON. Rejections are not cached, so a later
      // caller can retry a URL that failed.
      fetchJson: function (url, init) {
        var store = this.inflight;
        if (!store[url]) {
          store[url] = fetch(url, init).then(function (response) {
            if (!response.ok) throw new Error('HTTP ' + response.status + ' from ' + url);
            var ct = response.headers.get('content-type') || '';
            if (ct.indexOf('json') === -1 && ct.indexOf('text/plain') === -1) {
              return response.text().then(function (body) {
                throw new Error('Expected JSON, got ' + (ct || 'no content-type') + '; body starts: ' + body.slice(0, 80));
              });
            }
            return response.json();
          }).catch(function (err) {
            delete store[url];
            throw err;
          });
        }
        return store[url];
      },
    };
  }

  var TYPE_GLYPH = {
    ultimate: '◆',
    unique: '◉',
    extra: '◇',
    basic: '○',
  };

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function jsStr(str) {
    return String(str == null ? '' : str).replace(/\\/g, '\\\\').replace(/'/g, "\\'");
  }

  function formatDate(isoStr) {
    if (!isoStr) return '';
    var d = new Date(isoStr);
    if (isNaN(d.getTime())) return '';
    var months = ['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
    return d.getDate() + ' ' + months[d.getMonth()] + ' ' + d.getFullYear();
  }

  function levelNum(lvl) {
    if (!lvl) return 0;
    var n = parseInt(String(lvl).replace(/[^\d]/g, ''));
    return isNaN(n) ? 0 : n;
  }

  // Stage 2 — stars are rendered by the shared .rank-badge component.
  // window.rankBadge(level, { variant: 'stars' }) returns the full
  // <span class="rank-badge"…> markup; the previous starsRow helper
  // only produced the inner stars, so call sites that wrapped it in
  // a <span class="hoh-star">…</span> or <span class="ult-stars">…</span>
  // now drop that wrapper.
  function starsBadge(level) {
    return (typeof window.rankBadge === 'function')
      ? window.rankBadge(level, { variant: 'stars' })
      : '';
  }
  // Rubric E1/E2: the chip colours by BRANCH, so the caller must hand one
  // over — .rank-badge[data-branch="unique"] cannot match otherwise.
  //
  // Be precise about how live this is: the only caller renders into
  // #ultimatesList, and that id appears in NO html file in the repo, so the
  // block is currently unmounted. The PR #1764 sandbox review called this
  // "the actual page-ia surface the ladder misses" — that overstated it the
  // same way the comment on the deleted TYPE_COLOR_VAR map did. It is fixed
  // here so that whenever the list is mounted it is correct by construction,
  // not because anything renders wrong today. (The list is also suite-only
  // by construction — see the `ultimates` filter — so an omitted branch
  // would have been correct by coincidence of that filter anyway.)
  function chipBadge(level, branch) {
    return (typeof window.rankBadge === 'function')
      ? window.rankBadge(level, { variant: 'chip', branch: branch || undefined })
      : '';
  }

  function openExplorer(id) {
    if (typeof window.openSkillExplorer === 'function') window.openSkillExplorer(id);
  }

  function openClaim(skill) {
    if (typeof window.openUnnamedPopup === 'function') {
      window.openUnnamedPopup(skill);
    }
  }
  window.openClaim = openClaim;

  var graphPromise = window.GAIA_JSON_CACHE.fetchJson(GRAPH_URL);

  // The homepage ledger has a generated first-paint value. Fetch the named
  // projection alongside the graph so interactive counts update immediately,
  // rather than leaving the ledger dependent on idle time or first input.
  var namedPromise = window.GAIA_JSON_CACHE.fetchJson(NAMED_URL)
    .catch(function () { return null; });

  graphPromise.then(function (graphData) {
    var skills = graphData.skills || [];

    // Set ledger skills count and date immediately
    var elSkills = document.getElementById('ledgerSkills');
    var elDate = document.getElementById('ledgerDate');
    if (elSkills) elSkills.textContent = skills.length;
    var dateStr = formatDate(graphData.generatedAt || (graphData.meta && graphData.meta.updatedAt));
    if (elDate && dateStr) elDate.textContent = dateStr;

    return namedPromise.then(function (namedData) {
      if (!namedData) return;
      var buckets = namedData.buckets || {};

    // Index canonical skills by id (for type lookup)
    var byId = {};
    skills.forEach(function (s) { byId[s.id] = s; });

    // Build "claimed by" map: canonical skill id → named entry.
    // Handles the genericSkillRef-mismatch case (e.g. mattpocock/grill-with-docs
    // points at design-review but the canonical ultimate is grill-with-docs)
    // by also keying off the slug from the named entry's id.
    var claimedBy = {};
    Object.keys(buckets).forEach(function (skillId) {
      (buckets[skillId] || []).forEach(function (e) {
        var primary = e.genericSkillRef || skillId;
        if (!claimedBy[primary]) claimedBy[primary] = e;
        if (e.id && e.id.indexOf('/') !== -1) {
          var slug = e.id.split('/').pop();
          if (byId[slug] && !claimedBy[slug]) claimedBy[slug] = e;
        }
      });
    });
    // Also treat awakened (status != "named") ultimate entries as claimed so they
    // don't surface as free-to-claim in the ultimates list.
    (namedData.awaitingClassification || []).forEach(function (e) {
      var primary = e.genericSkillRef || (e.id && e.id.split('/').pop());
      // Read the emitted branch field (Ygg-II: type is basic|fusion; suite is the branch).
      if (primary && byId[primary] && byId[primary].branch === 'suite' && !claimedBy[primary]) {
        claimedBy[primary] = e;
      }
    });

    // Ygg-II: suite skills have branch === 'suite' (emitted field). Read it
    // directly — never derive from the dead Ygg-I type === 'ultimate'.
    var ultimates = skills.filter(function (s) { return s.branch === 'suite'; });
    var unclaimed = ultimates.filter(function (u) { return !claimedBy[u.id]; });
    var apexCount = ultimates.length - unclaimed.length;

    // Resolve effective level from the named entry because canonical nodes
    // don't carry a level field — only named/claimed entries do.
    // Ultimate platform capstones show their correct 5★ / 6★ tier, defaulting to 5★.
    var levelFor = {};
    ultimates.forEach(function (u) {
      var claim = claimedBy[u.id];
      var canonicalLevel = (claim && claim.level) ? claim.level : '5★';
      levelFor[u.id] = canonicalLevel;
    });

    // Ledger strip
    var elUlts = document.getElementById('ledgerUlts');
    // §8: an "Ultimate" is a 5★+ NAMED skill, not every suite-branch node.
    // Count the named entries with rank>=5 on ANY branch (dedup by id) — the true
    // elite tier the Hall calls Ultimates — rather than ultimates.length (all 15
    // suite-branch canonical nodes), which over-counts the concept. Ultimate is a
    // rank, not a branch: 5★ Unique (Unique Ultimate) counts the same as 5★ Suite,
    // so no branch filter here — otherwise Unique Apex entries were silently dropped.
    var ultSeen = {};
    var ultimateCount = 0;
    function tallyUltimate(e) {
      if (!e || !e.id || ultSeen[e.id]) return;
      var rn = (typeof e.rank === 'number') ? e.rank : 0;
      if (rn >= 5) { ultSeen[e.id] = true; ultimateCount++; }
    }
    Object.keys(buckets).forEach(function (k) { (buckets[k] || []).forEach(tallyUltimate); });
    (namedData.awaitingClassification || []).forEach(tallyUltimate);
    if (elUlts) elUlts.textContent = ultimateCount;

    // Door B caption
    var doorCap = document.getElementById('doorBCaption');
    if (doorCap) doorCap.textContent = ultimates.length + ' ultimate' + (ultimates.length !== 1 ? 's' : '');

    // Path B — all Ultimates (claimed + unclaimed), sorted unclaimed first
    var list = document.getElementById('ultimatesList');
    if (list) {
      var sorted = ultimates.slice().sort(function (a, b) {
        // order by level desc first
        var lvlDiff = levelNum(levelFor[b.id]) - levelNum(levelFor[a.id]);
        if (lvlDiff !== 0) return lvlDiff;
        // then by claimed status (unclaimed first)
        var aClaimed = !!claimedBy[a.id];
        var bClaimed = !!claimedBy[b.id];
        if (aClaimed !== bClaimed) return aClaimed ? 1 : -1;
        // then alphabetically
        return a.id.localeCompare(b.id);
      });

      // Delegate Claim button clicks once (idempotent: only attach if not already)
      if (!list.dataset.claimDelegated) {
        list.addEventListener('click', function (ev) {
          var btn = ev.target.closest && ev.target.closest('.ult-claim');
          if (!btn) return;
          var contributor = btn.dataset.contributor;
          var prefix = (typeof window.gaiaIconBase === 'function') ? window.gaiaIconBase().replace(/assets\/icons\.svg(\?.*)?$/, '') : '';
          window.location.href = contributor
            ? prefix + 'badges/?u=' + encodeURIComponent(contributor) + '#generate-section'
            : prefix + 'badges/#generate-section';
        });
        list.dataset.claimDelegated = '1';
      }

      list.innerHTML = sorted.map(function (u) {
        var claim = claimedBy[u.id];
        var uLevel = levelFor[u.id];
        var levelChip = chipBadge(uLevel, u.branch);
        if (claim) {
          // Phase 8c — claimed Ultimates lead with the named slug in honor red
          // (the second segment of the named id, e.g. /autoresearch). The
          // canonical id moves out of the visible row; hover-title preserves it.
          var claimedSlug = (typeof window.namedSlug === 'function')
            ? window.namedSlug(claim)
            : '/' + u.id;
          var contribLink = (typeof window.handleLink === 'function')
            ? window.handleLink(claim.contributor || '', { extraClass: 'ult-contrib', level: uLevel })
            : '<a class="ult-contrib atlas-handle" href="./u/' + encodeURIComponent(claim.contributor || '') + '/">@' + esc(claim.contributor || '') + '</a>';
          
          var lvlN = levelNum(uLevel);
          var colorStyle = 'color: var(--rank-' + lvlN + '); cursor: pointer;';
          if (lvlN === 6) colorStyle += ' animation: tree-rainbow-glow 4s linear infinite;';
          var clickAttr = ' role="button" tabindex="0" onclick="if(typeof openSkillExplorer===\'function\')openSkillExplorer(\'' + jsStr(claim.id) + '\')" onkeydown="if(event.key===\'Enter\'||event.key===\' \'){event.preventDefault();this.click();}"';

          var originHtml = '';
          if (claim.origin && typeof window.gaiaIcon === 'function') {
            originHtml = '<span class="plaque__origin" data-tooltip="Origin: the highest-merit eligible implementation of its generic skill (named, 2★ or above, not a support skill). Ties share Origin; a generic skill with no eligible implementation has none." aria-label="Origin: the highest-merit eligible implementation of its generic skill (named, 2★ or above, not a support skill). Ties share Origin; a generic skill with no eligible implementation has none.">' +
              window.gaiaIcon('origin-badge', { size: 16 }) +
              '<span class="origin-info" style="margin-left: 3px; color: var(--muted); opacity: 0.7;">' + window.gaiaIcon('info', { size: 10 }) + '</span>' +
              '</span>';
          }
          
          return '<div class="ultimate-item ultimate-item--claimed">' +
            '<span class="ult-glyph">◆</span>' +
            '<span class="ult-slug named-slug" title="' + esc(u.id) + '" style="' + colorStyle + '"' + clickAttr + '>' + esc(claimedSlug) + '</span>' +
            '<div class="ult-contrib-wrap" style="display:inline-flex; align-items:center; flex-shrink:0;">' +
            contribLink + originHtml +
            '</div>' +
            levelChip +
            '<button class="ult-claim" type="button" ' +
              'data-skill-id="' + esc(u.id) + '"' +
              ' data-skill-name="' + esc(u.name || u.id) + '"' +
              ' data-skill-level="' + esc(uLevel || '') + '"' +
              ' data-contributor="' + esc(claim.contributor || '') + '">Claim →</button>' +
            '</div>';
        }
        // Phase 8c — unclaimed Ultimates keep the canonical slug, rendered in
        // muted text (no name to honor yet).
        var slash = '/' + u.id;
        return '<div class="ultimate-item">' +
          '<span class="ult-glyph">◆</span>' +
          '<span class="ult-slug named-slug named-slug--muted" title="' + esc(u.name || '') + '">' + esc(slash) + '</span>' +
          levelChip +
          '<button class="ult-claim" type="button" ' +
            'data-skill-id="' + esc(u.id) + '"' +
            ' data-skill-name="' + esc(u.name || u.id) + '"' +
            ' data-skill-level="' + esc(uLevel || '') + '">Claim →</button>' +
          '</div>';
      }).join('');
    }

    // Hall of Heroes — all qualifying origin entries (§8: no top-N cap).
    // Selection: rank >= 4 (read from emitted `rank` field, never derived from type).
    // Order: rank DESC (6★→5★→4★), within same rank: unique before suite.
    var allOrigin = [];
    // Match the generated namedSkills stat: count every classified entry in
    // the buckets, not only the subset carrying the Origin distinction.
    var totalNamedCount = Object.keys(buckets).reduce(function (count, skillId) {
      return count + (buckets[skillId] || []).length;
    }, 0);
    Object.keys(buckets).forEach(function (skillId) {
      (buckets[skillId] || []).forEach(function (e) {
        if (!e.origin) return;
        // Defensive: never surface a pre-named/demoted (≤1★) skill in the
        // public Hall of Heroes, even if flagged origin.
        if (window.isRedacted && window.isRedacted(e.level)) return;
        // Hall floor: rank >= 5 (homepage HoH only shows 5★+).
        // Read the emitted rank field; fall back to levelNum for entries that
        // pre-date the Phase 2 emission (absent-field defence).
        var emittedRank = (typeof e.rank === 'number') ? e.rank : levelNum(e.level);
        if (emittedRank < 5) return;
        var emittedBranch = e.branch || 'standard';
        allOrigin.push({
          entry: e,
          rank: emittedRank,
          branch: emittedBranch,
        });
      });
    });

    function heroTm(item) {
      return Number((item && item.entry && item.entry.trustMagnitude) || 0);
    }

    // Named count for ledger (count of all origin entries)
    var elNamed = document.getElementById('ledgerNamed');
    if (elNamed) elNamed.textContent = totalNamedCount;

    // Group all of a contributor's qualifying origin skills into a single
    // plate so a contributor's Unique and Suite appear in one plate together,
    // each row coloured by its OWN tier/level via .plaque__stack-row.
    var byContrib = Object.create(null);
    allOrigin.forEach(function (item) {
      var c = item.entry.contributor || '';
      if (!c) return;
      if (!byContrib[c]) byContrib[c] = [];
      byContrib[c].push(item);
    });
    // Within each contributor group: unique before suite (§8 Unique·Suite pair),
    // then rank DESC, then TM DESC.
    function branchSortOrder(b) { return b === 'unique' ? 0 : b === 'suite' ? 1 : 2; }
    Object.keys(byContrib).forEach(function (c) {
      byContrib[c].sort(function (a, b) {
        var rd = b.rank - a.rank;
        if (rd !== 0) return rd;
        var bd = branchSortOrder(a.branch) - branchSortOrder(b.branch);
        if (bd !== 0) return bd;
        return heroTm(b) - heroTm(a);
      });
    });
    // Order contributor plates: rank DESC of primary skill, then unique before suite,
    // then TM DESC. §8: no top-N cap — show ALL qualifying contributors.
    var contribOrder = Object.keys(byContrib).sort(function (a, b) {
      var ai = byContrib[a][0], bi = byContrib[b][0];
      var rd = bi.rank - ai.rank;
      if (rd !== 0) return rd;
      var bd = branchSortOrder(ai.branch) - branchSortOrder(bi.branch);
      if (bd !== 0) return bd;
      return heroTm(bi) - heroTm(ai);
    });
    // §8: no cap — map ALL qualifying contributor groups to plates.
    var top = contribOrder.map(function (c) { return byContrib[c]; });

    var plates = document.getElementById('hohPlates');
    if (plates && top.length) {
      // Phase 9 — Hall of Heroes redesigned plates. Each contributor's
      // group is rendered through plaque.renderHallPlate (atlas crest +
      // faint backdrop + Roman-numeral divider + stack rows). Plates whose
      // primary skill is 6★ get featured: true (larger card, Garamond
      // handle); the first plate is always featured even if no 6★ exists,
      // so the hero never feels flat. Featured plates render in
      // .hoh-featured (responsive 1–2 columns); the rest in .hoh-grid.
      var groupsRendered = top.map(function (group) {
        var skills = group.map(function (it) {
          var e = it.entry;
          return {
            id: e.id,
            name: e.name,
            contributor: e.contributor,
            origin: e.origin,
            level: e.level,
            // Pass emitted branch so plaque.branchOf reads the resolved field
            // directly (Ygg-II: never derive branch from type).
            branch: it.branch,
            genericSkillRef: e.genericSkillRef,
            trustMagnitude: e.trustMagnitude,
            // Fusion Score travels with the skill so the plate can state how
            // much distinct structure the capability composes. It reads very
            // differently on the two branches (see plaque.js _hallFusion),
            // which is exactly why the teaser now shows it.
            fusionScore: e.fusionScore,
            fusionBreakdown: e.fusionBreakdown,
            suiteComponents: e.suiteComponents,
            onclick: '(function(){if(typeof openSkillExplorer===\'function\')openSkillExplorer(\'' +
              jsStr(e.id) + '\');})()',
          };
        });
        return { skills: skills, primaryLevel: levelNum(group[0].entry.level) };
      });

      // Largest Suite Fusion Score in the rendered set, so the composition bar
      // is scaled against this teaser's own maximum rather than a magic number.
      var fusionMax = 1;
      groupsRendered.forEach(function (g) {
        g.skills.forEach(function (s) {
          var v = Number(s.fusionScore);
          if (isFinite(v) && v > fusionMax) fusionMax = v;
        });
      });

      var hasFeatured = groupsRendered.some(function (g) { return g.primaryLevel >= 5; });
      var featured = [];
      var standard = [];
      groupsRendered.forEach(function (g) {
        if (g.primaryLevel >= 5) {
          featured.push(g);
        } else if (!hasFeatured && featured.length < 1) {
          // No 5★ or above in the set — promote the very top group to featured.
          featured.push(g);
        } else {
          standard.push(g);
        }
      });

      var renderGroup = function (g, isFeatured) {
        if (!window.plaque || typeof window.plaque.renderHallPlate !== 'function') {
          // Fallback to mini-stack if the new plate isn't available.
          if (window.plaque && typeof window.plaque.renderMiniStack === 'function') {
            return window.plaque.renderMiniStack(g.skills, { maxRows: 3 });
          }
          return '';
        }
        return window.plaque.renderHallPlate(g.skills, {
          maxRows: isFeatured ? 4 : 3,
          featured: !!isFeatured,
          fusionMax: fusionMax,
        });
      };

      var featuredHtml = featured.length
        ? '<div class="hoh-featured">' +
            featured.map(function (g) { return renderGroup(g, true); }).join('') +
          '</div>'
        : '';
      var standardHtml = standard.length
        ? '<div class="hoh-grid">' +
            standard.map(function (g) { return renderGroup(g, false); }).join('') +
          '</div>'
        : '';
      plates.innerHTML = featuredHtml + standardHtml;
      if (typeof window._wireTrustNotches === 'function') window._wireTrustNotches(plates);
    }

    });
  }).catch(function () {});

  // "Browse all named skills" → now an <a href="named/">, no JS needed.
  // Browse-all is no longer a scroll target since the explorer moved off the home page.
  document.addEventListener('DOMContentLoaded', function () {
    // Footer tree button → proxy to nav tree button
    var treeBtn2 = document.getElementById('treeFooterBtn');
    if (treeBtn2) {
      treeBtn2.addEventListener('click', function () {
        var navTree = document.getElementById('treeNavBtn');
        if (navTree) navTree.click();
      });
    }

    // Cross-page: if landed with #tree, open the Tree dialog
    if (location.hash === '#tree') {
      var navTree = document.getElementById('treeNavBtn');
      if (navTree) setTimeout(function () { navTree.click(); }, 50);
    }

    // Legacy homepage Changelog links resolve to the full ledger with the lens intact.
    if (location.hash === '#meta-report' || location.hash === '#meta') {
      var changelog = new URL('changelog/', location.href);
      changelog.search = location.search;
      location.replace(changelog);
      return;
    }

    // Legacy search-trigger buttons. Most pages no longer ship them; this code
    // is defensive — if the buttons are still present (e.g. cached HTML) we
    // route them at the standalone /named/ page where the explorer search lives.
    function goToSearch() {
      var prefix = (typeof window.gaiaIconBase === 'function') ? window.gaiaIconBase().replace(/assets\/icons\.svg(\?.*)?$/, '') : '';
      window.location.href = prefix + 'named/';
    }
    var navSearch = document.getElementById('navSearchBtn');
    if (navSearch) navSearch.addEventListener('click', goToSearch);
    var navSearchMobileTrigger = document.getElementById('navSearchBtnMobile');
    if (navSearchMobileTrigger) navSearchMobileTrigger.addEventListener('click', goToSearch);

    var navMobileSearch = document.getElementById('navMobileSearch');
    var navSearchBack = document.getElementById('navSearchBack');
    var isSearchMode = false;

    function exitSearchMode() {
      if (!isSearchMode) return;
      isSearchMode = false;
      document.body.classList.remove('search-mode');
      if (navMobileSearch) {
        navMobileSearch.value = '';
        navMobileSearch.dispatchEvent(new Event('input')); // Reset list
        navMobileSearch.blur();
      }
      if (window._preSearchScrollY !== undefined) {
        window.scrollTo(0, window._preSearchScrollY);
      }
    }

    if (navMobileSearch) {
      navMobileSearch.addEventListener('focus', function() {
        if (isSearchMode) return;
        window._preSearchScrollY = window.scrollY;
        isSearchMode = true;
        document.body.classList.add('search-mode');
        window.scrollTo(0, 0);
      });
    }

    if (navSearchBack) {
      navSearchBack.addEventListener('click', exitSearchMode);
    }

    // Exit search mode if clicking outside of the search area and not inside the named skills section.
    // However, since search-mode hides everything except nav and #named, clicking anywhere other
    // than #named, the input itself, or the back button should exit.
    document.addEventListener('click', function(e) {
      if (!isSearchMode) return;
      if (!e.target.closest('#named') && !e.target.closest('nav')) {
        exitSearchMode();
      }
    });

    if (location.hash === '#search') goToSearch();

  });
})();
