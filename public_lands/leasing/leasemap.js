// Leases page: every MLRS case of one type on a map. The shapes are map tiles in lease_tiles/, one PMTiles file per type
// and status, built by the "Lease map tiles" workflow from mlrs_map.py on Aurelius1. The browser reads only the pieces it needs.
(function () {
  'use strict';
  var RED = '#A3242A', BLUE = '#2E5E80', MUT = '#565C65';
  var ML = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl', PM = 'https://unpkg.com/pmtiles@4.5.0/dist/pmtiles.js';
  var TNM = 'https://basemap.nationalmap.gov/arcgis/rest/services/';
  var PICK = 8;      // closer than this no shapes are merged, so a click finds real cases
  var LABEL = 12.5;  // serial numbers from about 1:100,000
  var US = [[-125, 24.5], [-66.5, 49.5]];
  var BOX = { Alaska: [-170, 54, -130, 71.5], Arizona: [-114.9, 31.3, -109, 37.1], California: [-124.5, 32.5, -114.1, 42.1], Colorado: [-109.1, 36.9, -102, 41.1],
    Idaho: [-117.3, 41.9, -111, 49.1], Kansas: [-102.1, 36.9, -94.6, 40.1], Montana: [-116.1, 44.3, -104, 49.1], Nebraska: [-104.1, 39.9, -95.3, 43.1],
    Nevada: [-120.1, 35, -114, 42.1], 'New Mexico': [-109.1, 31.3, -103, 37.1], 'North Dakota': [-104.1, 45.9, -96.5, 49.1], Oklahoma: [-103.1, 33.6, -94.4, 37.1],
    Oregon: [-124.7, 41.9, -116.4, 46.3], 'South Dakota': [-104.1, 42.4, -96.4, 46], Texas: [-106.7, 25.8, -93.5, 36.6], Utah: [-114.1, 36.9, -109, 42.1],
    Washington: [-124.8, 45.5, -116.9, 49.1], Wyoming: [-111.1, 40.9, -104, 45.1], 'Eastern states': [-94.7, 24.5, -67, 49.4] };
  var $ = function (id) { return document.getElementById(id); };
  var fmt = function (n) { return Number(n || 0).toLocaleString('en-US'); };
  var esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
  };
  var note = function (t) { $('lm-note').textContent = t; };
  var index, map, popup, type;
  if (!$('lm')) return;

  function load(src) {
    return new Promise(function (ok, no) {
      var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = function () { no(new Error(src)); }; document.head.appendChild(s);
    });
  }
  function layer(status) { return index.layers[type + '-' + status] || { cases: 0, mapped: 0 }; }

  function describe() {
    ['open', 'closed'].forEach(function (st) { $('lm-n-' + st).textContent = fmt(layer(st).cases); });
    var bare = layer('open').cases - layer('open').mapped + layer('closed').cases - layer('closed').mapped;
    note('From BLM MLRS, ' + layer('open').as_of + '. ' + (bare ? fmt(bare) + ' cases of this type have no shape in BLM\'s data and are not drawn. ' : '') +
      'Where there is no federal survey grid, as in Texas and the Appalachians, BLM often draws a much larger area than the lease itself.');
  }

  // Serial numbers are drawn as small pictures, so the map needs no font server
  function drawLabel(id) {
    if (id.indexOf('sn:') !== 0 || map.hasImage(id)) return;
    var c = document.createElement('canvas'), k = 2, g = c.getContext('2d'), font = '600 ' + 11 * k + 'px Inter, system-ui, sans-serif';
    g.font = font; c.width = Math.ceil(g.measureText(id.slice(3)).width) + 8 * k; c.height = 16 * k;
    g.font = font; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = 3 * k; g.strokeStyle = 'rgba(255,255,255,.92)';
    g.strokeText(id.slice(3), 4 * k, 8 * k); g.fillStyle = '#1B1E23'; g.fillText(id.slice(3), 4 * k, 8 * k);
    map.addImage(id, g.getImageData(0, 0, c.width, c.height), { pixelRatio: k });
  }

  function draw() {
    if (popup) popup.remove();
    // closed first, so existing cases sit on top
    ['closed', 'open'].forEach(function (st) {
      ['label', 'line', 'fill'].forEach(function (l) { if (map.getLayer(st + '-' + l)) map.removeLayer(st + '-' + l); });
      if (map.getSource(st)) map.removeSource(st);
      if (!$('lm-' + st).checked || !layer(st).tiles) return;
      var color = st === 'open' ? RED : BLUE;
      map.addSource(st, { type: 'vector', url: 'pmtiles://' + new URL('lease_tiles/' + layer(st).tiles, location.href).href });
      var base = { source: st, 'source-layer': 'cases' };
      map.addLayer(Object.assign({ id: st + '-fill', type: 'fill', paint: { 'fill-color': color,
        'fill-opacity': ['interpolate', ['linear'], ['zoom'], 4, st === 'open' ? 0.75 : 0.45, 10, st === 'open' ? 0.35 : 0.15] } }, base));
      map.addLayer(Object.assign({ id: st + '-line', type: 'line', minzoom: 8, paint: { 'line-color': color,
        'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.4, 12, 1.4] } }, base));
      map.addLayer(Object.assign({ id: st + '-label', type: 'symbol', minzoom: LABEL,
        layout: { 'icon-image': ['concat', 'sn:', ['get', 's']], 'icon-padding': 4 } }, base));
    });
    describe();
  }

  function card(p) {
    var line = function (k, v) { return v ? '<div><span style="color:' + MUT + '">' + k + '</span> ' + esc(v) + '</div>' : ''; };
    return '<div style="padding:8px 0;border-top:1px solid #DEDBD3"><strong>' + esc(p.s) + '</strong>' + (p.l ? ' <span style="color:' + MUT + '">' + esc(p.l) + '</span>' : '') +
      '<div>' + esc(p.t) + '</div>' + line('Status', (p.d || '') + (p.p ? ', producing' : '')) + line('Acres', p.a ? fmt(p.a) : '') + line('Effective', p.e) +
      line('Expires', p.x) + line('Status date', p.u) + line('Holder', p.n) + '</div>';
  }
  function click(e) {
    var layers = ['open-fill', 'closed-fill'].filter(function (l) { return map.getLayer(l); });
    var hits = layers.length ? map.queryRenderedFeatures(e.point, { layers: layers }) : [];
    if (!hits.length) return;
    if (map.getZoom() < PICK) { map.easeTo({ center: e.lngLat, zoom: PICK + 1 }); return; }
    var seen = {}, rows = [];
    hits.forEach(function (f) { if (!seen[f.properties.s]) { seen[f.properties.s] = 1; rows.push(f.properties); } });
    rows.sort(function (a, b) { return (b.e || b.u || '').localeCompare(a.e || a.u || ''); });
    popup = new maplibregl.Popup({ maxWidth: '320px' }).setLngLat(e.lngLat)
      .setHTML('<div style="font-weight:600;padding-right:16px;margin-bottom:6px">' + (rows.length === 1 ? '1 case here' : fmt(rows.length) + ' cases here') + '</div>' +
        rows.slice(0, 40).map(card).join('') + (rows.length > 40 ? '<div>The 40 newest are listed.</div>' : '')).addTo(map);
  }

  function Toggle() {}
  Toggle.prototype.onAdd = function (m) {
    var el = document.createElement('div'); el.className = 'maplibregl-ctrl maplibregl-ctrl-group'; el.style.display = 'flex';
    ['topo', 'imagery'].forEach(function (b) {
      var x = document.createElement('button'); x.type = 'button'; x.textContent = b === 'topo' ? 'Topo' : 'Imagery';
      x.style.cssText = 'width:auto;padding:0 10px;font:600 12px Inter,system-ui,sans-serif'; el.appendChild(x);
      var paint = function (on) { x.setAttribute('aria-pressed', on); x.style.background = on ? '#1B1E23' : ''; x.style.color = on ? '#fff' : ''; };
      paint(b === 'topo');
      x.addEventListener('click', function () {
        ['topo', 'imagery'].forEach(function (k) { m.setLayoutProperty(k, 'visibility', k === b ? 'visible' : 'none'); });
        Array.prototype.forEach.call(el.children, function (o) { var on = o === x; o.setAttribute('aria-pressed', on); o.style.background = on ? '#1B1E23' : ''; o.style.color = on ? '#fff' : ''; });
      });
    });
    return (this.el = el);
  };
  Toggle.prototype.onRemove = function () { this.el.remove(); };

  function Full() {}
  Full.prototype.onAdd = function (m) {
    var el = document.createElement('div'); el.className = 'maplibregl-ctrl maplibregl-ctrl-group';
    el.appendChild(mapFull($('lm-wrap'), $('lm'), function (k, on) {
      m.resize(); m.jumpTo({ zoom: m.getZoom() + Math.log(k) / Math.LN2 });
      // the page can't scroll in full screen, so the wheel and one finger move the map without Ctrl
      m.cooperativeGestures[on ? 'disable' : 'enable']();
    }));
    return (this.el = el);
  };
  Full.prototype.onRemove = function () { this.el.remove(); };

  function start() {
    var protocol = new pmtiles.Protocol();
    maplibregl.addProtocol('pmtiles', protocol.tile);
    var raster = function (name) {
      return { type: 'raster', tiles: [TNM + name + '/MapServer/tile/{z}/{y}/{x}'], tileSize: 256, maxzoom: 16, attribution: 'Basemap: USGS The National Map. Cases: BLM MLRS.' };
    };
    map = new maplibregl.Map({ container: 'lm', bounds: US, fitBoundsOptions: { padding: 10 }, minZoom: 2, maxZoom: 17, dragRotate: false, cooperativeGestures: true,
      style: { version: 8, sources: { topo: raster('USGSTopo'), imagery: raster('USGSImageryOnly') }, layers: [
        { id: 'topo', type: 'raster', source: 'topo' }, { id: 'imagery', type: 'raster', source: 'imagery', layout: { visibility: 'none' } }] } });
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left');
    map.addControl(new Full(), 'top-right');
    map.addControl(new Toggle(), 'top-right');
    map.addControl(new maplibregl.ScaleControl({ unit: 'imperial' }), 'bottom-left');
    map.on('styleimagemissing', function (e) { drawLabel(e.id); });
    map.on('click', click);
    map.on('mousemove', function (e) {
      var layers = ['open-fill', 'closed-fill'].filter(function (l) { return map.getLayer(l); });
      map.getCanvas().style.cursor = layers.length && map.queryRenderedFeatures(e.point, { layers: layers }).length ? 'pointer' : '';
    });
    map.on('error', function (e) { if (e && e.sourceId && e.sourceId !== 'topo' && e.sourceId !== 'imagery') note('Some shapes did not load. Reload the page to try again.'); });
    map.once('load', draw);

    $('lm-types').addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      type = b.getAttribute('data-id');
      this.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      describe(); if (map.getSource('topo')) draw();
    });
    ['open', 'closed'].forEach(function (st) { $('lm-' + st).addEventListener('change', draw); });
    Object.keys(BOX).forEach(function (st) { var o = document.createElement('option'); o.value = o.textContent = st; $('lm-state').appendChild(o); });
    var go = function (st) { map.fitBounds(st ? [BOX[st].slice(0, 2), BOX[st].slice(2)] : US, { padding: 10 }); };
    $('lm-state').addEventListener('change', function () { go(this.value); });
  }

  fetch('lease_tiles/index.json', { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw r; return r.json(); })
    .then(function (ix) {
      index = ix; type = ix.groups[0].id;
      $('lm-types').innerHTML = ix.groups.map(function (g) {
        var n = ix.layers[g.id + '-open'];
        return '<button type="button" data-id="' + esc(g.id) + '" aria-pressed="' + (g.id === type) + '"><span>' + esc(g.name) + '</span><span>' + fmt(n ? n.cases : 0) + '</span></button>';
      }).join('');
      var css = document.createElement('link'); css.rel = 'stylesheet'; css.href = ML + '.css'; document.head.appendChild(css);
      return Promise.all([load(ML + '.js'), load(PM)]).then(start);
    })
    .catch(function (e) { note(e && e.status === 404 ? 'The map shapes have not been published yet.' : 'The map could not be drawn in this browser.'); });
})();
