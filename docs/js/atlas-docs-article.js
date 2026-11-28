/**
 * atlas-docs-article.js — the written documentation pages under /en/.
 *
 * Marks the section being read in the "On this page" list. The pages are complete without it:
 * the list is plain anchors and the layout is CSS (docs/css/atlas-docs.css).
 */
(function () {
  'use strict';
  const links = Array.prototype.slice.call(document.querySelectorAll('.atlas .otp a[href^="#"]'));
  const marks = links.map(function (link) {
    return { link: link, target: document.getElementById(decodeURIComponent(link.getAttribute('href').slice(1))) };
  }).filter(function (mark) { return mark.target; });
  if (!marks.length) return;

  let current = null;
  let queued = false;

  function update() {
    queued = false;
    const line = window.innerHeight * 0.28;
    let active = marks[0];
    marks.forEach(function (mark) {
      if (mark.target.getBoundingClientRect().top <= line) active = mark;
    });
    if (active === current) return;
    if (current) { current.link.classList.remove('active'); current.link.removeAttribute('aria-current'); }
    active.link.classList.add('active');
    active.link.setAttribute('aria-current', 'location');
    current = active;
    const rail = active.link.parentNode;
    if (rail.scrollHeight > rail.clientHeight) {
      const top = active.link.offsetTop - rail.clientHeight / 2;
      rail.scrollTop = Math.max(0, top);
    }
  }

  function onScroll() {
    if (queued) return;
    queued = true;
    window.requestAnimationFrame(update);
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  update();
}());
