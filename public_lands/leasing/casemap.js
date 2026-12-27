// Shared by the maps of MLRS cases (leasemap.js on Leases, leasetime.js on Historical Leases): the map with the shared base
// (basemap.js) and full screen button, in North America Albers (albers.js), serial number labels, the list of cases under a click, and the "Zoom to" list.
window.caseMap = (function () {
  'use strict';
  var MUT = '#565C65';
  var ML = 'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl', PM = 'https://unpkg.com/pmtiles@4.5.0/dist/pmtiles.js';
  var PICK = 8;      // closer than this no shapes are merged, so a click finds real cases
  var LABEL = 12.5;  // serial numbers from about 1:100,000
  var US = [-125, 24.5, -66.5, 49.5], ROOM = [[-76, -60], [46, 68]];  // ROOM: how far the map can be moved, on albers.js's square; the whole of the US and room around it
  var BOX = { Alaska: [-170, 54, -130, 71.5], Arizona: [-114.9, 31.3, -109, 37.1], California: [-124.5, 32.5, -114.1, 42.1], Colorado: [-109.1, 36.9, -102, 41.1],
    Idaho: [-117.3, 41.9, -111, 49.1], Kansas: [-102.1, 36.9, -94.6, 40.1], Montana: [-116.1, 44.3, -104, 49.1], Nebraska: [-104.1, 39.9, -95.3, 43.1],
    Nevada: [-120.1, 35, -114, 42.1], 'New Mexico': [-109.1, 31.3, -103, 37.1], 'North Dakota': [-104.1, 45.9, -96.5, 49.1], Oklahoma: [-103.1, 33.6, -94.4, 37.1],
    Oregon: [-124.7, 41.9, -116.4, 46.3], 'South Dakota': [-104.1, 42.4, -96.4, 46], Texas: [-106.7, 25.8, -93.5, 36.6], Utah: [-114.1, 36.9, -109, 42.1],
    Washington: [-124.8, 45.5, -116.9, 49.1], Wyoming: [-111.1, 40.9, -104, 45.1], 'Eastern states': [-94.7, 24.5, -67, 49.4] };
  var fmt = function (n) { return Number(n || 0).toLocaleString('en-US'); };
  var esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
  };
  var popup, waiting;

  function load(src) {
    return new Promise(function (ok, no) {
      var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = function () { no(new Error(src)); }; document.head.appendChild(s);
    });
  }
  function ready() {
    if (!waiting) {
      var css = document.createElement('link'); css.rel = 'stylesheet'; css.href = ML + '.css'; document.head.appendChild(css);
      waiting = Promise.all([load(ML + '.js'), load(PM)]).then(function () { maplibregl.addProtocol('pmtiles', new pmtiles.Protocol().tile); albers.protocol(); });
    }
    return waiting;
  }

  // Serial numbers and city names are drawn as small pictures, so the map needs no font server
  function drawLabel(map, id) {
    if (id.indexOf('city:') === 0) { drawCity(map, id); return; }
    if (id.indexOf('sn:') !== 0 || map.hasImage(id)) return;
    var c = document.createElement('canvas'), k = 2, g = c.getContext('2d'), font = '600 ' + 11 * k + 'px Inter, system-ui, sans-serif';
    g.font = font; c.width = Math.ceil(g.measureText(id.slice(3)).width) + 8 * k; c.height = 16 * k;
    g.font = font; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = 3 * k; g.strokeStyle = 'rgba(255,255,255,.92)';
    g.strokeText(id.slice(3), 4 * k, 8 * k); g.fillStyle = '#1B1E23'; g.fillText(id.slice(3), 4 * k, 8 * k);
    map.addImage(id, g.getImageData(0, 0, c.width, c.height), { pixelRatio: k });
  }

  function drawCity(map, id) {
    if (map.hasImage(id)) return;
    var big = id.charAt(5) === '1', name = id.slice(7), k = 2, size = big ? 13 : 12, c = document.createElement('canvas'), g = c.getContext('2d');
    var font = (big ? 600 : 500) + ' ' + size * k + 'px Inter, system-ui, sans-serif';
    g.font = font; c.width = Math.ceil(g.measureText(name).width) + 16 * k; c.height = 18 * k;
    g.font = font; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = 3 * k; g.strokeStyle = 'rgba(255,255,255,.92)';
    g.beginPath(); g.arc(5 * k, 9 * k, (big ? 3 : 2.5) * k, 0, 7); g.stroke(); g.fillStyle = baseMap.INK; g.fill();
    g.strokeText(name, 11 * k, 9 * k); g.fillText(name, 11 * k, 9 * k);
    map.addImage(id, g.getImageData(0, 0, c.width, c.height), { pixelRatio: k });
  }

  function card(p) {
    var line = function (k, v) { return v ? '<div><span style="color:' + MUT + '">' + k + '</span> ' + esc(v) + '</div>' : ''; };
    return '<div style="padding:8px 0;border-top:1px solid #DEDBD3"><strong>' + esc(p.s) + '</strong>' + (p.l ? ' <span style="color:' + MUT + '">' + esc(p.l) + '</span>' : '') +
      '<div>' + esc(p.t) + '</div>' + line('Status', (p.d || '') + (p.p ? ', producing' : '')) + line('Acres', p.a ? fmt(p.a) : '') + line('Effective', p.e) +
      line('Expires', p.x) + line('Closed', p.c) + line('Status date', p.u) + line('Holder', p.n) + '</div>';
  }
  function closePopup() { if (popup) popup.remove(); }
  function at(map, layers, point) {
    layers = layers.filter(function (l) { return map.getLayer(l); });
    return layers.length ? map.queryRenderedFeatures(point, { layers: layers }) : [];
  }
  function click(map, layers, e) {
    var hits = at(map, layers, e.point);
    if (!hits.length) return;
    if (map.getZoom() < PICK) { map.easeTo({ center: e.lngLat, zoom: PICK + 1 }); return; }
    var seen = {}, rows = [];
    hits.forEach(function (f) { if (!seen[f.properties.s]) { seen[f.properties.s] = 1; rows.push(f.properties); } });
    rows.sort(function (a, b) { return (b.e || b.u || '').localeCompare(a.e || a.u || ''); });
    popup = new maplibregl.Popup({ maxWidth: '320px' }).setLngLat(e.lngLat)
      .setHTML('<div style="font-weight:600;padding-right:16px;margin-bottom:6px">' + (rows.length === 1 ? '1 case here' : fmt(rows.length) + ' cases here') + '</div>' +
        rows.slice(0, 40).map(card).join('') + (rows.length > 40 ? '<div>The 40 newest are listed.</div>' : '')).addTo(map);
  }

  function clicks(map, layers) {
    map.on('click', function (e) { click(map, layers, e); });
    map.on('mousemove', function (e) { map.getCanvas().style.cursor = at(map, layers, e.point).length ? 'pointer' : ''; });
  }

  // any element as a map control
  function Box(el) { this.el = el; }
  Box.prototype.onAdd = function () { this.el.classList.add('maplibregl-ctrl'); return this.el; };
  Box.prototype.onRemove = function () { this.el.remove(); };

  var OVER = ['states-casing', 'states', 'cities'];
  function baseControls(map) {
    var show = function (id, on) { map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none'); }, key = baseMap.key();
    map.addControl(new Box(baseMap.bar(key, function (name) {
      baseMap.BASES.forEach(function (b) { show(b[0], b[0] === name); });
      OVER.forEach(function (id) { show(id, name !== 'topo'); });  // the topo map has its own
    }, function (on) { show('lands', on); })), 'top-right');
    map.addControl(new Box(key), 'bottom-right');
  }
  // state lines and cities go over whatever has been added to the map
  function lift(map) { OVER.forEach(function (id) { map.moveLayer(id); }); }

  function Full(wrap, el) { this.wrap = wrap; this.map = el; }
  Full.prototype.onAdd = function (m) {
    var el = document.createElement('div'); el.className = 'maplibregl-ctrl maplibregl-ctrl-group';
    el.appendChild(mapFull(this.wrap, this.map, function (k, on) {
      m.resize(); m.jumpTo({ zoom: m.getZoom() + Math.log(k) / Math.LN2 });
      // the page can't scroll in full screen, so the wheel and one finger move the map without Ctrl
      m.cooperativeGestures[on ? 'disable' : 'enable']();
    }));
    return (this.el = el);
  };
  Full.prototype.onRemove = function () { this.el.remove(); };

  function create(id, wrap) {
    var NONE = { type: 'FeatureCollection', features: [] };
    var sources = { lands: albers.raster('lands', baseMap.LANDS.tiles, baseMap.LANDS.maxzoom),
      states: { type: 'geojson', data: NONE, tolerance: 0.2 }, cities: { type: 'geojson', data: NONE } };
    var layers = baseMap.BASES.map(function (b, i) {
      sources[b[0]] = albers.raster(b[0], baseMap.TNM + b[2] + '/MapServer/tile/{z}/{y}/{x}', 16, { attribution: baseMap.CREDIT + ' Cases: BLM MLRS.' });
      return { id: b[0], type: 'raster', source: b[0], layout: { visibility: i ? 'none' : 'visible' } };
    });
    var width = function (extra) { return ['interpolate', ['linear'], ['zoom'], 3, 0.8 + extra, 10, 1.8 + extra]; };
    layers.push({ id: 'lands', type: 'raster', source: 'lands', layout: { visibility: 'none' }, paint: { 'raster-opacity': baseMap.LANDS.opacity } },
      { id: 'states-casing', type: 'line', source: 'states', layout: { 'line-join': 'round' }, paint: { 'line-color': '#FFFFFF', 'line-opacity': 0.6, 'line-width': width(2) } },
      { id: 'states', type: 'line', source: 'states', layout: { 'line-join': 'round' }, paint: { 'line-color': '#3A3F47', 'line-width': width(0) } },
      { id: 'cities', type: 'symbol', source: 'cities', filter: ['<=', ['get', 'z'], ['zoom']], layout: { 'icon-image': ['concat', 'city:', ['case', ['<=', ['get', 'z'], 4], '1', '0'], ':', ['get', 'n']],
        'icon-anchor': 'left', 'icon-offset': [-5, 0], 'icon-padding': 3, 'symbol-sort-key': ['get', 'z'] } });
    var map = new maplibregl.Map({ container: id, bounds: albers.bounds.apply(null, US), fitBoundsOptions: { padding: 10 }, maxBounds: ROOM, renderWorldCopies: false, minZoom: 1.5, maxZoom: 17, dragRotate: false, cooperativeGestures: true,
      style: { version: 8, sources: sources, layers: layers } });
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left');
    map.addControl(new Full(wrap, document.getElementById(id)), 'top-right');
    baseControls(map);
    map.addControl(new albers.Scale(), 'bottom-left');
    ['states', 'cities'].forEach(function (k) {
      albers.geojson(baseMap[k]).then(function (g) { var set = function () { map.getSource(k).setData(g); }; if (map.getSource(k)) set(); else map.once('load', set); }).catch(function () {});
    });
    map.on('styleimagemissing', function (e) { drawLabel(map, e.id); });
    return map;
  }
  function zoomTo(map, select) {
    Object.keys(BOX).forEach(function (st) { var o = document.createElement('option'); o.value = o.textContent = st; select.appendChild(o); });
    select.addEventListener('change', function () {
      map.fitBounds(albers.bounds.apply(null, this.value ? BOX[this.value] : US), { padding: 10 });
    });
  }

  return { ready: ready, create: create, lift: lift, clicks: clicks, closePopup: closePopup, zoomTo: zoomTo, fmt: fmt, esc: esc, PICK: PICK, LABEL: LABEL };
})();
