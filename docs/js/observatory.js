(function () {
  'use strict';
  var base = '../assets/skill-tree-redesign/';
  // One asset swap point for both worlds, including the flat fallback.
  var seals = { ygg: 'st-redesign-a5-keystone-ygg', arbor: 'st-redesign-a5-keystone-arbor' };
  var rooms = {
    tree: { angle: 180, host: 'gaiaskilltree.com', name: 'Gaia Skill Tree', description: 'The record. Skills, evidence and the people behind each claim.', detail: 'Yggdrasil reads standing; Arbor reads behavior. Both are part of this record.', href: '../' },
    research: { angle: 300, host: 'research.gaiaskilltree.com', name: 'Gaia Research', description: 'The laboratory. Benchmarks, census and the methods behind Gaia’s numbers.', detail: 'Results are measured, version-pinned and dated before they enter the record through review.', href: 'https://research.gaiaskilltree.com/', poster: 'milim-poster.webp', alt: 'Milim, the Gaia Research mascot' },
    heaven: { angle: 60, host: 'Skill Heaven', name: 'Gaia Skill Heaven', description: 'The runtime. Summon a skill into a session when needed.', detail: 'Skill Heaven brings together Skill Zero and Skill Hell.', href: 'https://gaia-research.github.io/gaia-skill-heaven/', poster: 'lucy-v5-zero.webp', alt: 'Lucy, the Skill Heaven persona' }
  };
  var root = document.querySelector('.observatory');
  var room = document.querySelector('.obs-room');
  var dome = document.querySelector('.obs-dome');
  var poster = document.getElementById('room-poster');
  var seal = document.getElementById('obs-seal');
  var current = 'tree', rotation = 0;
  // Only the seal tilts: the floor and its apertures remain one rigid plane.
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  function resetTilt() {
    seal.style.removeProperty('--seal-tilt-x');
    seal.style.removeProperty('--seal-tilt-y');
  }
  function motionChanged() { if (!finePointer.matches || reducedMotion.matches) resetTilt(); }
  dome.addEventListener('pointermove', function (event) {
    if (!finePointer.matches || reducedMotion.matches || event.pointerType !== 'mouse') return;
    var rect = dome.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    var x = Math.max(-1, Math.min(1, (event.clientX - rect.left) / rect.width * 2 - 1));
    var y = Math.max(-1, Math.min(1, (event.clientY - rect.top) / rect.height * 2 - 1));
    seal.style.setProperty('--seal-tilt-x', (-y * 6).toFixed(2) + 'deg');
    seal.style.setProperty('--seal-tilt-y', (x * 6).toFixed(2) + 'deg');
  }, { passive: true });
  dome.addEventListener('pointerleave', resetTilt);
  if (finePointer.addEventListener) finePointer.addEventListener('change', motionChanged);
  if (reducedMotion.addEventListener) reducedMotion.addEventListener('change', motionChanged);
  function setWorld(world) {
    var stem = base + seals[world === 'arbor' ? 'arbor' : 'ygg'];
    seal.srcset = stem + '-112.webp 112w, ' + stem + '-192.webp 192w, ' + stem + '-320.webp 320w';
    seal.sizes = '(max-width: 640px) 24vw, 160px';
    seal.onerror = function () { seal.onerror = null; seal.removeAttribute('srcset'); seal.src = stem + '-flat.svg'; };
    seal.src = stem + '-flat.svg';
  }
  function renderPoster() {
    var data = rooms[current];
    var enabled = document.querySelector('input[name="presence"]:checked').value === 'quiet';
    if (enabled && data.poster) {
      poster.alt = data.alt;
      poster.src = base + data.poster;
      poster.hidden = false;
    } else {
      poster.hidden = true;
      poster.removeAttribute('src');
      poster.alt = '';
    }
  }
  function select(key) {
    var data = rooms[key];
    current = key;
    var target = 180 - data.angle;
    rotation += ((target - rotation) % 360 + 540) % 360 - 180;
    dome.style.setProperty('--obs-rotation', rotation + 'deg');
    room.dataset.room = key;
    document.getElementById('room-host').textContent = data.host;
    document.getElementById('room-title').textContent = data.name;
    document.getElementById('room-description').textContent = data.description;
    document.getElementById('room-detail').textContent = data.detail;
    var link = document.getElementById('room-link');
    link.href = data.href;
    link.textContent = 'Visit ' + data.name + ' →';
    document.querySelectorAll('.obs-selectors button').forEach(function (button) { button.setAttribute('aria-pressed', String(button.dataset.room === key)); });
    renderPoster();
  }
  document.querySelectorAll('[data-room].obs-aperture, .obs-selectors button').forEach(function (control) {
    control.addEventListener('click', function () { select(control.dataset.room); });
    if (control.classList.contains('obs-aperture')) control.addEventListener('keydown', function (event) { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); select(control.dataset.room); } });
  });
  document.querySelectorAll('input[name="presence"]').forEach(function (input) { input.addEventListener('change', renderPoster); });
  document.querySelectorAll('input[name="light"]').forEach(function (input) { input.addEventListener('change', function () { root.dataset.light = input.value; }); });
  var lens = window.GaiaTreeLens;
  setWorld(lens ? lens.getWorld() : 'ygg');
  if (lens) lens.onChange(function (detail) { setWorld(detail.world); });
  select('tree');
}());
