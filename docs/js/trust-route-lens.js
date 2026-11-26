/* Shared lens behavior for trust routes and evidence navigation. */
(function () {
  'use strict';
  var lens = window.GaiaTreeLens;
  if (!lens) return;
  var button = document.querySelector('[data-switch-yggdrasil]');
  if (button) {
    button.addEventListener('click', function () {
      lens.setWorld('yggdrasil', { source: 'user' });
      var heading = document.querySelector('[data-trust-heading]');
      if (heading) heading.focus();
    });
  }
}());
