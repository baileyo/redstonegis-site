// Shared by the maps of MLRS cases (leasemap.js on Leases, leasetime.js on Historical Leases): the base map with its Topo / Imagery
// and full screen buttons, serial number labels, the list of cases under a click, and the "Zoom to" list.
window.caseMap = (function () {
  'use strict';
  var MUT = '#565C65';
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
      waiting = Promise.all([load(ML + '.js'), load(PM)]).then(function () { maplibregl.addProtocol('pmtiles', new pmtiles.Protocol().tile); });
    }
    return waiting;
  }

  // Serial numbers are drawn as small pictures, so the map needs no font server
  function drawLabel(map, id) {
    if (id.indexOf('sn:') !== 0 || map.hasImage(id)) return;
    var c = document.createElement('canvas'), k = 2, g = c.getContext('2d'), font = '600 ' + 11 * k + 'px Inter, system-ui, sans-serif';
    g.font = font; c.width = Math.ceil(g.measureText(id.slice(3)).width) + 8 * k; c.height = 16 * k;
    g.font = font; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = 3 * k; g.strokeStyle = 'rgba(255,255,255,.92)';
    g.strokeText(id.slice(3), 4 * k, 8 * k); g.fillStyle = '#1B1E23'; g.fillText(id.slice(3), 4 * k, 8 * k);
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
    var raster = function (name) {
      return { type: 'raster', tiles: [TNM + name + '/MapServer/tile/{z}/{y}/{x}'], tileSize: 256, maxzoom: 16, attribution: 'Basemap: USGS The National Map. Cases: BLM MLRS.' };
    };
    var map = new maplibregl.Map({ container: id, bounds: US, fitBoundsOptions: { padding: 10 }, minZoom: 2, maxZoom: 17, dragRotate: false, cooperativeGestures: true,
      style: { version: 8, sources: { topo: raster('USGSTopo'), imagery: raster('USGSImageryOnly') }, layers: [
        { id: 'topo', type: 'raster', source: 'topo' }, { id: 'imagery', type: 'raster', source: 'imagery', layout: { visibility: 'none' } }] } });
    map.touchZoomRotate.disableRotation();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left');
    map.addControl(new Full(wrap, document.getElementById(id)), 'top-right');
    map.addControl(new Toggle(), 'top-right');
    map.addControl(new maplibregl.ScaleControl({ unit: 'imperial' }), 'bottom-left');
    map.on('styleimagemissing', function (e) { drawLabel(map, e.id); });
    return map;
  }
  function zoomTo(map, select) {
    Object.keys(BOX).forEach(function (st) { var o = document.createElement('option'); o.value = o.textContent = st; select.appendChild(o); });
    select.addEventListener('change', function () {
      map.fitBounds(this.value ? [BOX[this.value].slice(0, 2), BOX[this.value].slice(2)] : US, { padding: 10 });
    });
  }

  return { ready: ready, create: create, clicks: clicks, closePopup: closePopup, zoomTo: zoomTo, fmt: fmt, esc: esc, PICK: PICK, LABEL: LABEL };
})();
