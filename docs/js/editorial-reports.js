/* Shared report-family presentation. The weekly archive is generated; enhance it
 * in place without replacing its live links or its generator-owned content. */
(function () {
  'use strict';
  var source = document.currentScript;
  var css = document.createElement('link');
  css.rel = 'stylesheet';
  css.href = new URL('../css/editorial-reports.css' + new URL(source.src).search, source.src).href;
  document.head.appendChild(css);

  function init() {
    var path = location.pathname;
    var family = /\/meta\.html$/.test(path) ? 'meta' : /\/reports\/?(?:index\.html)?$/.test(path) ? 'weekly' : 'trending';
    var hero = document.querySelector(family === 'meta' ? '.process-hero' : family === 'weekly' ? '.reports-hero' : '.trending-hero');
    if (!hero) return;
    document.body.classList.add('editorial-reports', 'editorial-' + family);
    var root = new URL('../', source.src);
    var header = document.createElement('div');
    header.className = 'editorial-header';
    header.innerHTML = '<p class="editorial-plate">Signals <span aria-hidden="true"> / </span> The ledger, explained</p>' +
      '<h1>Reports</h1><p class="editorial-intro">Reports explain a shift. The changelog lists every skill change behind them, newest first.</p>' +
      '<a class="editorial-changelog" href="' + new URL('changelog/', root).href + '">Full changelog of skills →</a>' +
      '<nav class="editorial-families" aria-label="Report families">' +
      [['meta', 'meta.html', 'Meta reports'], ['weekly', 'reports/', 'Weekly'], ['trending', 'trending/', 'Trending']].map(function (item) {
        return '<a href="' + new URL(item[1], root).href + '"' + (family === item[0] ? ' aria-current="page"' : '') + '>' + item[2] + '</a>';
      }).join('') + '</nav>';
    hero.insertBefore(header, hero.firstChild);

    if (family === 'weekly') {
      document.querySelectorAll('.reports-row').forEach(function (row) {
        var title = row.querySelector('.rr-title');
        var meta = row.querySelector('.rr-meta');
        if (!title || !meta) return;
        var date = document.createElement('span');
        date.className = 'editorial-date';
        date.textContent = meta.firstElementChild ? meta.firstElementChild.textContent : '';
        var label = document.createElement('span');
        label.className = 'editorial-family';
        label.textContent = 'Weekly report';
        row.insertBefore(date, title);
        row.insertBefore(label, meta);
        title.firstElementChild.textContent = 'Weekly report · ' + title.firstElementChild.textContent;
      });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
}());
