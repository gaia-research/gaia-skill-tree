/* The preference changes the index only; every article remains directly accessible. */
(function () {
  'use strict';
  var key = 'gaia-docs-mode';
  var mode = 'builder';
  try {
    var saved = localStorage.getItem(key);
    if (saved === 'builder' || saved === 'developer') mode = saved;
  } catch (_) { /* Storage may be unavailable. */ }
  var buttons = document.querySelectorAll('[data-docs-mode]');
  var search = document.getElementById('docs-search');
  function render() {
    buttons.forEach(function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.docsMode === mode));
    });
    document.querySelectorAll('[data-builder][data-developer]').forEach(function (item) {
      item.textContent = item.dataset[mode];
    });
    var query = search.value.trim().toLowerCase();
    var count = 0;
    document.querySelectorAll('.docs-group').forEach(function (group) {
      var visible = 0;
      group.querySelectorAll('li').forEach(function (item) {
        var match = (!item.hasAttribute('data-developer-only') || mode === 'developer') &&
          (!query || item.textContent.toLowerCase().includes(query));
        item.hidden = !match;
        if (match) { visible++; count++; }
      });
      group.hidden = !visible;
    });
    document.getElementById('docs-no-results').hidden = count !== 0;
  }
  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      mode = button.dataset.docsMode;
      try { localStorage.setItem(key, mode); } catch (_) { /* Keep this session usable. */ }
      render();
    });
  });
  search.addEventListener('input', render);
  render();
}());
