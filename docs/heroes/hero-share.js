/**
 * hero-share.js — Share button wiring for the Hall of Heroes gallery.
 * Delegates to openHohFullscreenModal (from hoh-modal.js) with the
 * correct skill metadata. Also adds "scroll to stage" on modal close.
 *
 * No page loads this file: the Hall renders from docs/js/atlas-heroes.js, and
 * heroes.js, which drew the buttons handled here, is removed.
 */
(function () {
  'use strict';

  // ── Delegated click handler for .hero-card__share buttons ─────
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('.hero-card__share');
    if (!btn) return;
    e.stopPropagation();

    var handle = btn.getAttribute('data-share-handle') || '';
    var skillId = btn.getAttribute('data-share-skill') || '';
    var skillType = btn.getAttribute('data-share-type') || 'basic';
    var slug = skillId.split('/').pop() || handle;

    // Rank, type and branch ride on the button as data attributes written by
    // the removed heroes.js renderHeroStage. They used to be scraped back out of the
    // rendered stats row, which read the "fused" count as the level and put the
    // wrong rank on every shared plaque; the DOM read is kept only as a
    // fallback for a stage rendered before those attributes existed.
    var stage = btn.closest('.hero-stage');
    var level = btn.getAttribute('data-share-level') || '';
    if (!level && stage) level = stage.getAttribute('data-level') || '';

    var ns = {
      id: skillId,
      contributor: handle,
      name: btn.getAttribute('data-share-name') || slug,
      level: level,
      type: skillType,
      branch: btn.getAttribute('data-share-branch') || '',
      rankWord: btn.getAttribute('data-share-rank-word') || '',
      origin: btn.getAttribute('data-share-origin') === 'true',
      ogPath: 'og/' + handle + '/' + slug + '.svg',
      description: '',
      tags: []
    };

    // Open the share modal
    if (typeof window.openHohFullscreenModal === 'function') {
      window.openHohFullscreenModal(ns);
    }
  });

  // ── "View in Gallery" scroll-to-stage on modal close ──────────
  // After the modal closes, if the user came from a specific hero stage,
  // smoothly scroll it into view so they don't lose context.
  var lastShareStage = null;

  document.addEventListener('click', function (e) {
    var btn = e.target.closest('.hero-card__share');
    if (btn) {
      lastShareStage = btn.closest('.hero-stage');
    }
  });

  // Observe modal close (watch for is-active class removal)
  var modal = document.getElementById('hohFullscreenModal');
  if (modal && typeof MutationObserver !== 'undefined') {
    var obs = new MutationObserver(function (mutations) {
      mutations.forEach(function (m) {
        if (m.attributeName === 'aria-hidden') {
          var hidden = modal.getAttribute('aria-hidden') === 'true';
          if (hidden && lastShareStage) {
            // Brief delay to let the modal exit transition finish
            setTimeout(function () {
              if (lastShareStage && lastShareStage.offsetParent !== null) {
                lastShareStage.scrollIntoView({ behavior: 'smooth', block: 'center' });
              }
              lastShareStage = null;
            }, 300);
          }
        }
      });
    });
    obs.observe(modal, { attributes: true, attributeFilter: ['aria-hidden'] });
  }
})();
