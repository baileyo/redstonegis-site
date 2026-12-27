// Historical Leases page: the leasing-through-time map. Zoomed out it paints lease_tiles/lease-time-<date>.bin, a grid of the ground
// leased in each year (timeline.py describes the file). From zoom 8 it draws the lease shapes from the same tiles as the Leases page.
(function () {
  'use strict';
  var RED = '#A3242A', GRAY = '#565C65', NOW = [163, 36, 42], PAST = [86, 92, 101];
  var fmt = caseMap.fmt, SHAPES = 8, COARSE = 4.8;  // below COARSE a grid cell is smaller than a screen pixel, so 4 x 4 cells are painted as one
  var GROUPS = ['oil_gas', 'geothermal', 'coal', 'nonenergy'];
  var TYPES = [['', 'All mineral leases'], ['oil_gas', 'Oil and gas, all'], ['og_comp', 'Oil and gas, competitive'], ['og_noncomp', 'Oil and gas, noncompetitive'],
    ['og_sim', 'Oil and gas, simultaneous (lottery)'], ['og_other', 'Oil and gas, other'], ['geothermal', 'Geothermal'], ['coal', 'Coal'], ['nonenergy', 'Other solid minerals']];
  var $ = function (id) { return document.getElementById(id); };
  var index, head, runs, map, grids, timer = 0, records = null;
  if (!$('ht')) return;

  // ---------- what is asked for
  function ask() {
    var to = Number($('ht-year').value);
    return { to: to, from: Math.max(head.first, to - Number($('ht-span').value) + 1), type: $('ht-type').value, open: $('ht-open').checked };
  }
  function inType(series, type) { return !type || series === type || (type === 'oil_gas' && series.indexOf('og_') === 0); }

  // ---------- grid
  function decode(buffer) {
    var bytes = new Uint8Array(buffer), n = new DataView(buffer).getUint32(0, true), at = 4 + n;
    head = JSON.parse(new TextDecoder().decode(bytes.subarray(4, at)));
    runs = head.runs.map(function (r) {
      var cells = new Uint32Array(r[5]), prev = 0;
      for (var i = 0; i < cells.length; i++) {
        var v = 0, shift = 0, b;
        do { b = bytes[at++]; v += (b & 127) << shift; shift += 7; } while (b & 128);
        cells[i] = prev += v;
      }
      return { region: r[0], series: head.series[r[1]], open: r[2], year: r[3], leases: r[4], cells: cells };
    });
  }
  function corners(r, w, h, n) {
    var lon = function (x) { return x / n * 360 - 180; };
    var lat = function (y) { return Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) * 180 / Math.PI; };
    return [[lon(r.x), lat(r.y)], [lon(r.x + w), lat(r.y)], [lon(r.x + w), lat(r.y + h)], [lon(r.x), lat(r.y + h)]];
  }
  function addGrids() {
    grids = [];
    head.regions.forEach(function (r, i) {
      [4, 1].forEach(function (k) {
        var c = document.createElement('canvas'); c.width = Math.ceil(r.w / k); c.height = Math.ceil(r.h / k);
        var id = 'grid-' + i + '-' + k, cx = c.getContext('2d');
        map.addSource(id, { type: 'canvas', canvas: c, animate: false, coordinates: corners(r, c.width * k, c.height * k, head.n) });
        map.addLayer(Object.assign({ id: id, type: 'raster', source: id, maxzoom: k === 4 ? COARSE : SHAPES, paint: { 'raster-fade-duration': 0, 'raster-resampling': 'nearest' } }, k === 4 ? {} : { minzoom: COARSE }));
        grids.push({ id: id, region: i, k: k, w: r.w, cw: c.width, cx: cx, img: cx.createImageData(c.width, c.height),
          past: new Uint8Array(c.width * c.height), now: new Uint8Array(c.width * c.height) });
      });
    });
  }
  function paintGrid(g, q) {
    g.past.fill(0); g.now.fill(0);
    runs.forEach(function (r) {
      if (r.region !== g.region || r.year > q.to || (q.open && !r.open) || !inType(r.series, q.type)) return;
      var into = r.year >= q.from ? g.now : g.past, cells = r.cells, i, c, k = g.k, w = g.w, cw = g.cw;
      if (k === 1) for (i = 0; i < cells.length; i++) into[cells[i]] = 16;
      else for (i = 0; i < cells.length; i++) { c = Math.floor(cells[i] / w / k) * cw + Math.floor(cells[i] % w / k); if (into[c] < 16) into[c]++; }
    });
    var px = g.img.data;
    for (var i = 0, p = 0; i < g.now.length; i++, p += 4) {
      var n = g.now[i], o = g.past[i], rgb = n ? NOW : PAST;
      if (!n && !o) { px[p + 3] = 0; continue; }
      px[p] = rgb[0]; px[p + 1] = rgb[1]; px[p + 2] = rgb[2];
      px[p + 3] = n ? 130 + n * 5 : 50 + o * 3.5;
    }
    g.cx.putImageData(g.img, 0, 0);
    // a still canvas is only read again while it "plays"
    var src = map.getSource(g.id); src.play(); map.once('render', function () { src.pause(); });
  }

  // ---------- shapes
  // the same split as series() in timeline.py
  function isType(group, type) {
    var t = ['downcase', ['get', 't']], has = function (w) { return ['in', w, t]; }, not = function (e) { return ['!', e]; };
    if (group === 'coal' || group === 'nonenergy') return ['all', ['any', has('lease'), has('lse')], not(has('lease/land'))];
    if (group === 'geothermal' || !type || type === 'oil_gas') return ['literal', true];
    var sim = has('simultaneous'), non = has('noncomp'), comp = ['all', has('comp'), not(has('compensatory'))];
    return { og_sim: sim, og_noncomp: ['all', not(sim), non], og_comp: ['all', not(sim), not(non), comp], og_other: ['all', not(sim), not(non), not(comp)] }[type];
  }
  var YEAR = ['to-number', ['slice', ['coalesce', ['get', 'e'], '0000'], 0, 4]];
  var sources = [];
  function addShapes() {
    GROUPS.forEach(function (g) {
      ['closed', 'open'].forEach(function (st) {
        var l = index.layers[g + '-' + st];
        if (!l || !l.tiles) return;
        map.addSource(g + '-' + st, { type: 'vector', url: 'pmtiles://' + new URL('lease_tiles/' + l.tiles, location.href).href });
        sources.push({ id: g + '-' + st, group: g, open: st === 'open' });
      });
    });
    var each = function (kind, spec) {
      sources.forEach(function (s) { map.addLayer(Object.assign({ id: kind + '-' + s.id, source: s.id, 'source-layer': 'cases', minzoom: SHAPES, layout: {} }, spec)); });
    };
    each('past', { type: 'fill', paint: { 'fill-color': GRAY, 'fill-opacity': 0.22 } });
    each('now', { type: 'fill', paint: { 'fill-color': RED, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 8, 0.6, 12, 0.4] } });
    each('edge', { type: 'line', paint: { 'line-color': RED, 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.4, 12, 1.6] } });
    sources.forEach(function (s) {
      map.addLayer({ id: 'label-' + s.id, type: 'symbol', source: s.id, 'source-layer': 'cases', minzoom: caseMap.LABEL, layout: { 'icon-image': ['concat', 'sn:', ['get', 's']], 'icon-padding': 4 } });
    });
  }
  function filterShapes(q) {
    sources.forEach(function (s) {
      var on = (s.open || !q.open) && (!q.type || q.type === s.group || (s.group === 'oil_gas' && q.type.indexOf('og_') === 0));
      ['past', 'now', 'edge', 'label'].forEach(function (k) {
        var id = k + '-' + s.id;
        map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
        if (!on) return;
        var when = k === 'past' ? [['>=', YEAR, head.first], ['<', YEAR, q.from]] : [['>=', YEAR, q.from], ['<=', YEAR, q.to]];
        map.setFilter(id, ['all', isType(s.group, q.type)].concat(when));
      });
    });
  }

  // ---------- draw
  function draw() {
    if (!grids) return;
    var q = ask(), now = 0, past = 0, z = map.getZoom();
    caseMap.closePopup();
    runs.forEach(function (r) {
      if (r.year > q.to || (q.open && !r.open) || !inType(r.series, q.type)) return;
      if (r.year >= q.from) now += r.leases; else past += r.leases;
    });
    var span = q.from === q.to ? String(q.to) : q.from + ' to ' + q.to;
    $('ht-now').textContent = q.to;
    $('ht-year').setAttribute('aria-valuetext', span + ', ' + fmt(now) + ' leases issued');
    $('ht-n-now').textContent = 'Issued ' + span + ': ' + fmt(now) + ' nationwide';
    $('ht-n-past').textContent = q.from > head.first ? 'Issued ' + head.first + ' to ' + (q.from - 1) + ': ' + fmt(past) + ' nationwide' : 'Issued earlier: 0';
    grids.forEach(function (g) {
      g.stale = true;
      if (z < SHAPES && (g.k === 4) === (z < COARSE)) { g.stale = false; paintGrid(g, q); }
    });
    filterShapes(q);
  }
  function zoomed() {
    var z = map.getZoom();
    if (z < SHAPES) grids.forEach(function (g) { if (g.stale && (g.k === 4) === (z < COARSE)) { g.stale = false; paintGrid(g, ask()); } });
  }

  // ---------- play
  function stop() { clearTimeout(timer); timer = 0; $('ht-play').textContent = 'Play'; }
  function step() {
    var y = $('ht-year');
    if (Number(y.value) >= head.last) { stop(); return; }
    y.value = Number(y.value) + 1; draw();
    // wait for the shapes to be drawn, but not for long
    var began = Date.now(), next = function () { if (!timer) return; clearTimeout(timer); timer = setTimeout(step, Math.max(0, 450 - (Date.now() - began))); };
    if (map.getZoom() < SHAPES) { timer = setTimeout(step, 350); return; }
    timer = setTimeout(step, 2500); map.once('idle', next);
  }
  function play() {
    if (timer) { stop(); return; }
    if (Number($('ht-year').value) >= head.last) $('ht-year').value = head.first;
    $('ht-play').textContent = 'Pause'; timer = setTimeout(step, 0);
  }

  function describe() {
    var drawn = index.timeline.leases;
    $('ht-note').textContent = 'The slider shows when leases were issued, by the effective date in BLM MLRS (' + head.as_of + '). It can\'t show when they ended, because BLM\'s data has a closing date for ' +
      (records && records.closed ? 'only ' + Math.round(100 * records.dated / records.closed) + '% of closed leases' : 'few closed leases') +
      '. So gray means the ground was leased at some time since ' + head.first + ', not that it was still leased that year. ' +
      (records ? fmt(records.leases - drawn) + ' of ' + fmt(records.leases) + ' lease records have no effective date or no shape and are not drawn. ' : '') +
      'BLM sometimes replaces the effective date when it closes a lease, so some older leases appear in the year they closed, mostly from 2020 on. ' +
      'In Texas and the Appalachians BLM often draws a much larger area than the lease itself.';
  }

  function start() {
    map = caseMap.create('ht', $('ht-wrap'));
    map.once('load', function () {
      addGrids(); addShapes(); caseMap.lift(map); draw();
      map.on('zoomend', zoomed);
      caseMap.clicks(map, sources.map(function (s) { return 'now-' + s.id; }).concat(sources.map(function (s) { return 'past-' + s.id; })));
      ['ht-year', 'ht-span', 'ht-type', 'ht-open', 'ht-play'].forEach(function (id) { $(id).disabled = false; });
    });
    map.on('error', function (e) { if (e && e.sourceId && sources.some(function (s) { return s.id === e.sourceId; })) $('ht-note').textContent = 'Some shapes did not load. Reload the page to try again.'; });
    var queued = 0;
    $('ht-year').addEventListener('input', function () { stop(); $('ht-now').textContent = this.value; if (!queued) queued = requestAnimationFrame(function () { queued = 0; draw(); }); });
    ['ht-span', 'ht-type', 'ht-open'].forEach(function (id) { $(id).addEventListener('change', draw); });
    $('ht-play').addEventListener('click', play);
    caseMap.zoomTo(map, $('ht-state'));
  }

  var get = function (url, how) { return fetch(url, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw r; return r[how](); }); };
  get('lease_tiles/index.json', 'json')
    .then(function (ix) {
      index = ix;
      if (!ix.timeline) throw { status: 404 };
      return Promise.all([fetch('lease_tiles/' + ix.timeline.file).then(function (r) { if (!r.ok) throw r; return r.arrayBuffer(); }), caseMap.ready(),
        get('lease_data/history.json', 'json').then(function (h) {
          records = { leases: 0, closed: 0, dated: 0 };
          h.series.forEach(function (s) { records.leases += s.leases; records.closed += s.closed_leases; records.dated += s.closed_leases - s.no_close_date; });
        }).catch(function () {})]);
    })
    .then(function (got) {
      decode(got[0]);
      TYPES.forEach(function (t) { var o = document.createElement('option'); o.value = t[0]; o.textContent = t[1]; $('ht-type').appendChild(o); });
      $('ht-year').min = head.first; $('ht-year').max = head.last; $('ht-year').value = head.last;
      $('ht-first').textContent = head.first; $('ht-last').textContent = head.last;
      describe(); start();
    })
    .catch(function (e) { $('ht-note').textContent = e && e.status === 404 ? 'The map for this page has not been published yet.' : 'The map could not be drawn in this browser.'; });
})();
