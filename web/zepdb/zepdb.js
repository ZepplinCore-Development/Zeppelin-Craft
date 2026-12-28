/* Zeppelin Database (ACF-258) - search box + ?type=id dispatch.
   nginx rewrites /db/?<type>=N server-side; this is the fallback for a host
   without the rewrite, and the landing-page search (?q=). */
(function () {
  var base = document.querySelector('header .brand').getAttribute('href'); // relative path to /db/
  var p = new URLSearchParams(location.search);
  var MODULES = {achievement: true, item: true};
  var types = ['achievement', 'item', 'spell', 'quest', 'npc', 'object'];
  for (var i = 0; i < types.length; i++) {
    // Leading digits only: Discord's unfurler keeps trailing text, e.g. "?achievement=5104)!"
    var m = /^(\d+)/.exec(p.get(types[i]) || ''), v = m && m[1];
    if (v) {
      location.replace(MODULES[types[i]] ? base + types[i] + '/' + v + '.html'
        : (window.ZEPDB_FALLBACK || '') + '?' + types[i] + '=' + v);
      return;
    }
  }
  var q = p.get('q'), out = document.getElementById('results');
  var input = document.querySelector('.search input');
  if (q && input) input.value = q;
  if (!q || !out) return;
  fetch(base + 'search.json').then(function (r) { return r.json(); }).then(function (rows) {
    var t = q.toLowerCase(), hits = rows.filter(function (r) {
      return String(r[1]) === q || r[2].toLowerCase().indexOf(t) >= 0; });
    // exact name or number first, then names that start with the text
    var rank = function (r) { var n = r[2].toLowerCase(); return n === t || String(r[1]) === q ? 0 : n.indexOf(t) === 0 ? 1 : 2; };
    hits.sort(function (a, b) { return rank(a) - rank(b); });
    var total = hits.length;
    hits = hits.slice(0, 200);
    var esc = function (s) { var d = document.createElement('div'); d.textContent = s; return d.innerHTML; };
    out.innerHTML = '<h2>' + total + ' result' + (total === 1 ? '' : 's') + ' for "' + esc(q) + '"' + (total > 200 ? ' (first 200 shown)' : '') + '</h2><ul>' +
      hits.map(function (r) {
        return '<li><a' + (r.length > 5 ? ' class="q' + r[5] + '"' : '') + ' href="' + base + r[0] + '/' + r[1] + '.html"><img class="ico s" src="' + base + 'icons/' +
          encodeURIComponent(r[3]) + '.png" alt="">' + esc(r[2]) + '</a> ' + (r[4] ? '<span class="tag ' + r[4].toLowerCase() + '">' + r[4] + '</span>' : '') +
          '<span class="n">' + r[0] + '</span></li>';
      }).join('') + '</ul>';
  });
})();
