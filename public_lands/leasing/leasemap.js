// Leases page: every MLRS case of one type on a map. The shapes are map tiles in lease_tiles_albers/, one PMTiles file per type
// and status, built by the "Lease map tiles" workflow from mlrs_map.py on Aurelius1. The browser reads only the pieces it needs.
(function () {
  'use strict';
  var RED = '#A3242A', BLUE = '#2E5E80';
  var fmt = caseMap.fmt, esc = caseMap.esc;
  var $ = function (id) { return document.getElementById(id); };
  var note = function (t) { $('lm-note').textContent = t; };
  var index, map, type;
  if (!$('lm')) return;

  function layer(status) { return index.layers[type + '-' + status] || { cases: 0, mapped: 0 }; }

  function describe() {
    ['open', 'closed'].forEach(function (st) { $('lm-n-' + st).textContent = fmt(layer(st).cases); });
    var bare = layer('open').cases - layer('open').mapped + layer('closed').cases - layer('closed').mapped;
    note('From BLM MLRS, ' + layer('open').as_of + '. ' + (bare ? fmt(bare) + ' cases of this type have no shape in BLM\'s data and are not drawn. ' : '') +
      'Where there is no federal survey grid, as in Texas and the Appalachians, BLM often draws a much larger area than the lease itself.');
  }

  function draw() {
    caseMap.closePopup();
    // closed first, so existing cases sit on top
    ['closed', 'open'].forEach(function (st) {
      ['label', 'line', 'fill'].forEach(function (l) { if (map.getLayer(st + '-' + l)) map.removeLayer(st + '-' + l); });
      if (map.getSource(st)) map.removeSource(st);
      var url = caseMap.tilesOf(map, layer(st));
      if (!$('lm-' + st).checked || !url) return;
      var color = st === 'open' ? RED : BLUE;
      map.addSource(st, { type: 'vector', url: url });
      var base = { source: st, 'source-layer': 'cases' };
      map.addLayer(Object.assign({ id: st + '-fill', type: 'fill', paint: { 'fill-color': color,
        'fill-opacity': ['interpolate', ['linear'], ['zoom'], 4, st === 'open' ? 0.75 : 0.45, 10, st === 'open' ? 0.35 : 0.15] } }, base));
      map.addLayer(Object.assign({ id: st + '-line', type: 'line', minzoom: 8, paint: { 'line-color': color,
        'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.4, 12, 1.4] } }, base));
      map.addLayer(Object.assign({ id: st + '-label', type: 'symbol', minzoom: caseMap.LABEL,
        layout: { 'icon-image': ['concat', 'sn:', ['get', 's']], 'icon-padding': 4 } }, base));
    });
    caseMap.lift(map);
    describe();
  }

  function start() {
    map = caseMap.create('lm', $('lm-wrap'));
    caseMap.clicks(map, ['open-fill', 'closed-fill']);
    map.on('error', function (e) { if (e && (e.sourceId === 'open' || e.sourceId === 'closed')) note('Some shapes did not load. Reload the page to try again.'); });
    map.once('load', function () { draw(); map.on('projection', draw); });

    $('lm-types').addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      type = b.getAttribute('data-id');
      this.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      describe(); if (map.getSource('topo')) draw();
    });
    ['open', 'closed'].forEach(function (st) { $('lm-' + st).addEventListener('change', draw); });
    caseMap.zoomTo(map, $('lm-state'));
  }

  fetch('lease_tiles_albers/index.json', { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw r; return r.json(); })
    .then(function (ix) {
      index = ix; type = ix.groups[0].id;
      $('lm-types').innerHTML = ix.groups.map(function (g) {
        var n = ix.layers[g.id + '-open'];
        return '<button type="button" data-id="' + esc(g.id) + '" aria-pressed="' + (g.id === type) + '"><span>' + esc(g.name) + '</span><span>' + fmt(n ? n.cases : 0) + '</span></button>';
      }).join('');
      return caseMap.ready().then(start);
    })
    .catch(function (e) { note(e && e.status === 404 ? 'The map shapes have not been published yet.' : 'The map could not be drawn in this browser.'); });
})();
