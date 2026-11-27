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
    function add(parent, tag, className, text) {
      var el = document.createElement(tag);
      if (className) el.className = className;
      if (text) el.textContent = text;
      parent.appendChild(el);
      return el;
    }
    var plate = add(header, 'p', 'editorial-plate', 'Signals ');
    add(plate, 'span', '', ' / ').setAttribute('aria-hidden', 'true');
    plate.appendChild(document.createTextNode(' The ledger, explained'));
    add(header, 'h1', '', 'Reports');
    add(header, 'p', 'editorial-intro', 'Reports explain a shift. The changelog lists every skill change behind them, newest first.');
    add(header, 'a', 'editorial-changelog', 'Full changelog of skills →').href = new URL('changelog/', root).href;
    var nav = add(header, 'nav', 'editorial-families');
    nav.setAttribute('aria-label', 'Report families');
    [['meta', 'meta.html', 'Meta reports'], ['weekly', 'reports/', 'Weekly'], ['trending', 'trending/', 'Trending']].forEach(function (item) {
      var link = add(nav, 'a', '', item[2]);
      link.href = new URL(item[1], root).href;
      if (family === item[0]) link.setAttribute('aria-current', 'page');
    });
    hero.insertBefore(header, hero.firstChild);

    if (family === 'weekly') {
      document.querySelectorAll('.reports-row').forEach(function (row) {
        var title = row.querySelector('.rr-title');
        var meta = row.querySelector('.rr-meta');
        if (!title || !meta) return;
        var date = document.createElement('span');
        date.className = 'editorial-date';
        date.textContent = meta.firstElementChild ? meta.firstElementChild.textContent : '';
        row.insertBefore(date, title);
        title.setAttribute('aria-label', 'Weekly report ' + date.textContent);
        if (title.firstElementChild) title.firstElementChild.textContent = 'Weekly report';
      });
      // Show the real compile date from the archive index; keep the ISO week when unavailable.
      fetch(new URL('api/v1/reports/index.json', root).href).then(function (r) { return r.ok ? r.json() : null; }).then(function (idx) {
        if (!idx || !idx.reports) return;
        var byId = {};
        idx.reports.forEach(function (r) { byId[r.reportId] = r.generatedAt; });
        document.querySelectorAll('.reports-row').forEach(function (row) {
          var date = row.querySelector('.editorial-date');
          var m = date && /(\d{4})-W(\d{2})/.exec(date.textContent);
          var when = m && byId[m[1] + '-' + m[2]] && new Date(byId[m[1] + '-' + m[2]]);
          if (!when || isNaN(when)) return;
          date.textContent = when.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
          date.title = 'ISO week ' + m[1] + '-W' + m[2];
        });
      }).catch(function () {});
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
}());
