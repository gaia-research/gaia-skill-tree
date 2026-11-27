/* Frame the live Overdrive without changing its scenes or scroll machinery. */
(function () {
  'use strict';
  var frame = document.querySelector('.ascension-frame');
  var section = document.getElementById('ascension');
  var controls = frame && frame.querySelector('.ascension-frame-controls');
  var button = controls && controls.querySelector('button');
  var label = frame && frame.querySelector('.ascension-frame-tag');
  if (!frame || !section || !button || !('inert' in section)) return;

  function refreshLayout() {
    window.dispatchEvent(new Event('resize'));
  }

  function setExpanded(expanded) {
    if (!expanded && section.contains(document.activeElement)) button.focus();
    section.inert = !expanded;
    frame.classList.toggle('is-collapsed', !expanded);
    button.setAttribute('aria-expanded', String(expanded));
    button.textContent = expanded ? 'Collapse the section' : 'Show the full section';
    refreshLayout();
  }

  function hashTarget() {
    try { return document.getElementById(decodeURIComponent(location.hash.slice(1))); }
    catch (error) { return null; }
  }

  function openHashTarget() {
    var target = hashTarget();
    if (!target || (target !== section && !section.contains(target))) return false;
    setExpanded(true);
    requestAnimationFrame(function () { target.scrollIntoView(); });
    return true;
  }

  if (label) label.tabIndex = -1;
  controls.hidden = false;
  if (!openHashTarget()) setExpanded(false);
  button.addEventListener('click', function () {
    var expanding = button.getAttribute('aria-expanded') !== 'true';
    setExpanded(expanding);
    if (expanding && label) {
      label.focus({ preventScroll: true });
      window.scrollTo({ top: Math.max(0, frame.getBoundingClientRect().top + window.scrollY - 80), behavior: 'instant' });
    } else if (!expanding) {
      button.focus();
      button.scrollIntoView({ block: 'nearest', behavior: 'instant' });
    }
  });
  window.addEventListener('hashchange', openHashTarget);
  document.addEventListener('click', function (event) {
    var link = event.target.closest('a[href]');
    if (!link || link.origin !== location.origin || link.pathname !== location.pathname || link.search !== location.search || !link.hash) return;
    var target;
    try { target = document.getElementById(decodeURIComponent(link.hash.slice(1))); }
    catch (error) { return; }
    if (target && (target === section || section.contains(target))) setExpanded(true);
  });
  new MutationObserver(function () { refreshLayout(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-world'] });
}());
