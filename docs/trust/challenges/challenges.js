/*
 * /trust/challenges/challenges.js
 *
 * Reads the two public challenge artifacts and renders them with
 * GaiaChallenges (docs/js/challenge-surfaces.js). Fails closed: a load or
 * contract failure shows a quiet statement and no challenge.
 */
(function () {
  'use strict';

  var ROOT = '../../';
  var admitted = document.getElementById('csAdmittedList');
  var held = document.getElementById('csHeldList');
  var tipMount = document.getElementById('csAdmittedTip');
  var main = document.getElementById('csMain');

  function scrollToHash() {
    var raw = window.location.hash ? window.location.hash.slice(1) : '';
    if (!raw) return;
    var id;
    try { id = decodeURIComponent(raw); } catch (e) { return; }
    var target = document.getElementById(id);
    if (target && typeof target.scrollIntoView === 'function') target.scrollIntoView();
  }

  if (!window.GaiaChallenges || !window.GaiaTrustLifecycle) {
    if (admitted) admitted.innerHTML = '<p class="cs-empty" data-state="failed">The challenge projection could not be loaded, so nothing is shown here.</p>';
    if (held) held.innerHTML = '<p class="cs-empty" data-state="failed">The held reviews could not be loaded.</p>';
    return;
  }

  var keyList = document.getElementById('csKeyList');
  if (keyList) {
    var comps = window.GaiaTrustLifecycle.components;
    var keyItems = [
      ['open', 'scoped', 'Open, scoped', 'A shallow notch: one capability under test.'],
      ['open', 'material', 'Open, material', 'A deep notch past centre: Origin is contested.'],
      ['rebutted', 'scoped', 'Technically rebutted', 'Struck steel with an inlaid chevron. Permanent on the record.'],
      ['upstream', 'scoped', 'Resolved upstream', 'Answered by improving the skill: a plinth bar beneath.']
    ];
    keyList.innerHTML = keyItems.map(function (k) {
      return '<li>' + comps.challengeMark(k[0], {severity: k[1], size: 'lg', decorative: true}) +
        '<h3>' + k[2] + '</h3><p>' + k[3] + '</p></li>';
    }).join('');
  }

  window.GaiaChallenges.load(ROOT + 'api/v1/', window.GAIA_VERSION).then(function (data) {
    var line = document.getElementById('csSourceLine');
    if (line) {
      line.textContent = data.projection.status === 'verified'
        ? 'gaia-challenge-projection/v1 \u00b7 ' + data.projection.subjects.length + ' subject' + (data.projection.subjects.length === 1 ? '' : 's')
        : data.projection.loadFailed
          ? 'gaia-challenge-projection/v1 \u00b7 could not be loaded'
          : 'gaia-challenge-projection/v1 \u00b7 source status: unavailable \u00b7 0 subjects';
    }
    window.GaiaChallenges.renderPage({ admitted: admitted, held: held }, data,
      { root: ROOT, bindTipsOn: main });
    if (data.projection.status === 'verified' && tipMount) {
      tipMount.innerHTML = window.GaiaChallenges.contestedTip();
      window.GaiaTrustLifecycle.components.bindTips(main);
    }
    scrollToHash();
  });
})();
