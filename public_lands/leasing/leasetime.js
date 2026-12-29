// Historical Leases page: the leasing-through-time map. Zoomed out it paints lease_tiles_albers/lease-time-3-<date>.bin, a grid of the ground
// leased by year (timeline.py describes the file). From zoom 8 it draws the lease shapes from the same tiles as the Leases page.
//
// A lease is in one of three states for the period shown (state() for the grid, filterShapes() for the shapes, the same rule):
//   active   issued in the period, or issued earlier and still open today, or closed on a known date in the period or after it
//   maybe    closed, but BLM's data doesn't say when, and the period is within the lease's usual first term
//   ended    any other lease issued before the period
(function () {
  'use strict';
  var RED = '#A3242A', PURPLE = '#7A3FA8', GRAY = '#565C65';
  var STATES = [{ id: 'ended', rgb: [86, 92, 101], alpha: 50, more: 3.5 }, { id: 'maybe', rgb: [122, 63, 168], alpha: 120, more: 5 }, { id: 'active', rgb: [163, 36, 42], alpha: 140, more: 5 }];  // the last one present wins a cell
  var TERM = { oil_gas: 10, geothermal: 10, coal: 20, nonenergy: 20 };  // usual first term, years
  var fmt = caseMap.fmt, SHAPES = 8, COARSE = 4.8;  // below COARSE a grid cell is smaller than a screen pixel, so 4 x 4 cells are painted as one
  var GROUPS = ['oil_gas', 'geothermal', 'coal', 'nonenergy'];
  var TYPES = [['', 'All mineral leases'], ['oil_gas', 'Oil and gas, all'], ['og_comp', 'Oil and gas, competitive'], ['og_noncomp', 'Oil and gas, noncompetitive'],
    ['og_sim', 'Oil and gas, simultaneous (lottery)'], ['og_other', 'Oil and gas, other'], ['geothermal', 'Geothermal'], ['coal', 'Coal'], ['nonenergy', 'Other solid minerals']];
  var $ = function (id) { return document.getElementById(id); };
  var index, head, runs, cover, map, grids, timer = 0, records = null, length = 20;  // length: years in a custom period
  if (!$('ht')) return;

  // ---------- what is asked for
  function ask() {
    var to = Number($('ht-year').value), span = $('ht-span').value;
    var years = span === 'all' ? to - head.first + 1 : span === 'custom' ? length : Number(span);
    return { to: to, from: Math.max(head.first, to - years + 1), type: $('ht-type').value, open: $('ht-open').checked };
  }
  function term(series) { return TERM[series.indexOf('og_') === 0 ? 'oil_gas' : series]; }
  // 0 ended, 1 maybe, 2 active, -1 not issued yet or not asked for
  function state(r, q) {
    if (r.year > q.to || (q.open && !r.open) || !inType(r.series, q.type)) return -1;
    if (r.year >= q.from || r.open || r.end >= q.from) return 2;
    return !r.end && q.from < head.last && r.year + term(r.series) >= q.from ? 1 : 0;  // it had closed by the last year
  }
  function inType(series, type) { return !type || series === type || (type === 'oil_gas' && series.indexOf('og_') === 0); }

  // ---------- grid
  function decode(buffer) {
    var bytes = new Uint8Array(buffer), n = new DataView(buffer).getUint32(0, true), at = 4 + n, head, runs;
    head = JSON.parse(new TextDecoder().decode(bytes.subarray(4, at)));
    runs = head.runs.map(function (r) {
      var cells = new Uint32Array(r[5]), prev = 0;
      for (var i = 0; i < cells.length; i++) {
        var v = 0, shift = 0, b;
        do { b = bytes[at++]; v += (b & 127) << shift; shift += 7; } while (b & 128);
        cells[i] = prev += v;
      }
      return { region: r[0], series: head.series[r[1]], open: r[2], year: r[3], leases: r[4], cells: cells, end: r[6] || 0 };
    });
    return { head: head, runs: runs };
  }
  function corners(r, w, h, n) {
    var lon = function (x) { return x / n * 360 - 180; };
    var lat = function (y) { return Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) * 180 / Math.PI; };
    return [[lon(r.x), lat(r.y)], [lon(r.x + w), lat(r.y)], [lon(r.x + w), lat(r.y + h)], [lon(r.x), lat(r.y + h)]];
  }
  // The grid of the map's projection. Each UTM zone has its own file, for the lands around its states only, so the figures on the page
  // always come from the Albers one (head and runs), which has every lease.
  var covers = {};
  function getCover(zone) {
    return covers[zone] = covers[zone] || fetch('lease_tiles_albers/' + index.timeline.zones[zone]).then(function (r) { if (!r.ok) throw r; return r.arrayBuffer(); }).then(decode);
  }
  function clear() {
    (grids || []).forEach(function (g) { map.removeLayer(g.id); map.removeSource(g.id); });
    sources.forEach(function (s) {
      ['ended', 'maybe', 'active', 'edge', 'label'].forEach(function (k) { map.removeLayer(k + '-' + s.id); });
      map.removeSource(s.id);
    });
    grids = []; sources = [];
  }
  function addGrids() {
    cover.head.regions.forEach(function (r, i) {
      [4, 1].forEach(function (k) {
        var c = document.createElement('canvas'); c.width = Math.ceil(r.w / k); c.height = Math.ceil(r.h / k);
        var id = 'grid-' + i + '-' + k, cx = c.getContext('2d');
        map.addSource(id, { type: 'canvas', canvas: c, animate: false, coordinates: corners(r, c.width * k, c.height * k, cover.head.n) });
        map.addLayer(Object.assign({ id: id, type: 'raster', source: id, maxzoom: k === 4 ? COARSE : SHAPES, paint: { 'raster-fade-duration': 0, 'raster-resampling': 'nearest' } }, k === 4 ? {} : { minzoom: COARSE }));
        grids.push({ id: id, region: i, k: k, w: r.w, cw: c.width, cx: cx, img: cx.createImageData(c.width, c.height),
          full: STATES.map(function () { return new Uint8Array(c.width * c.height); }) });
      });
    });
  }
  function paintGrid(g, q) {
    g.full.forEach(function (f) { f.fill(0); });
    cover.runs.forEach(function (r) {
      var st = r.region === g.region ? state(r, q) : -1;
      if (st < 0) return;
      var into = g.full[st], cells = r.cells, i, c, k = g.k, w = g.w, cw = g.cw;
      if (k === 1) for (i = 0; i < cells.length; i++) into[cells[i]] = 16;
      else for (i = 0; i < cells.length; i++) { c = Math.floor(cells[i] / w / k) * cw + Math.floor(cells[i] % w / k); if (into[c] < 16) into[c]++; }
    });
    var px = g.img.data;
    for (var i = 0, p = 0; i < g.full[0].length; i++, p += 4) {
      var st = g.full[2][i] ? 2 : g.full[1][i] ? 1 : 0, n = g.full[st][i], s = STATES[st];
      if (!n) { px[p + 3] = 0; continue; }
      px[p] = s.rgb[0]; px[p + 1] = s.rgb[1]; px[p + 2] = s.rgb[2]; px[p + 3] = s.alpha + n * s.more;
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
  var yearOf = function (p) { return ['to-number', ['slice', ['coalesce', ['get', p], '0000'], 0, 4]]; }, YEAR = yearOf('e'), END = yearOf('c');
  var sources = [];
  function addShapes() {
    GROUPS.forEach(function (g) {
      ['closed', 'open'].forEach(function (st) {
        var url = caseMap.tilesOf(map, index.layers[g + '-' + st]);
        if (!url) return;
        map.addSource(g + '-' + st, { type: 'vector', url: url });
        sources.push({ id: g + '-' + st, group: g, open: st === 'open' });
      });
    });
    var each = function (kind, spec) {
      sources.forEach(function (s) { map.addLayer(Object.assign({ id: kind + '-' + s.id, source: s.id, 'source-layer': 'cases', minzoom: SHAPES, layout: {} }, spec)); });
    };
    each('ended', { type: 'fill', paint: { 'fill-color': GRAY, 'fill-opacity': 0.22 } });
    each('maybe', { type: 'fill', paint: { 'fill-color': PURPLE, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 8, 0.5, 12, 0.35] } });
    each('active', { type: 'fill', paint: { 'fill-color': RED, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 8, 0.6, 12, 0.4] } });
    each('edge', { type: 'line', paint: { 'line-color': RED, 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.4, 12, 1.6] } });
    sources.forEach(function (s) {
      map.addLayer({ id: 'label-' + s.id, type: 'symbol', source: s.id, 'source-layer': 'cases', minzoom: caseMap.LABEL, layout: { 'icon-image': ['concat', 'sn:', ['get', 's']], 'icon-padding': 4 } });
    });
  }
  function filterShapes(q) {
    sources.forEach(function (s) {
      var on = (s.open || !q.open) && (!q.type || q.type === s.group || (s.group === 'oil_gas' && q.type.indexOf('og_') === 0));
      var active = s.open ? ['literal', true] : ['any', ['>=', YEAR, q.from], ['>=', END, q.from]];
      var maybe = ['all', ['!', active], ['==', END, 0], ['literal', q.from < head.last], ['>=', ['+', YEAR, TERM[s.group]], q.from]];
      var when = { active: active, edge: active, label: active, maybe: maybe, ended: ['all', ['!', active], ['!', maybe]] };
      ['ended', 'maybe', 'active', 'edge', 'label'].forEach(function (k) {
        var id = k + '-' + s.id;
        map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
        if (!on) return;
        map.setFilter(id, ['all', isType(s.group, q.type), ['>=', YEAR, head.first], ['<=', YEAR, q.to], when[k]]);
      });
    });
  }

  // ---------- draw
  function draw() {
    if (!grids) return;
    var q = ask(), n = [0, 0, 0], issued = 0, z = map.getZoom();
    caseMap.closePopup();
    runs.forEach(function (r) {
      var st = state(r, q);
      if (st < 0) return;
      n[st] += r.leases;
      if (r.year >= q.from) issued += r.leases;
    });
    var span = q.from === q.to ? String(q.to) : q.from + ' to ' + q.to;
    period(q);
    $('ht-year').setAttribute('aria-valuetext', span + ', ' + fmt(n[2]) + ' leases active');
    $('ht-n-active').textContent = issued === n[2] ? 'Issued ' + span + ': ' + fmt(n[2]) :
      'Active ' + span + ': ' + fmt(n[2]) + ', of which ' + fmt(issued) + ' issued ' + (q.from === q.to ? 'that year' : 'in those years');
    $('ht-n-maybe').textContent = 'May still be active, closing date unknown: ' + fmt(n[1]);
    $('ht-n-ended').textContent = 'Leased earlier: ' + fmt(n[0]);
    grids.forEach(function (g) {
      g.stale = true;
      if (z < SHAPES && (g.k === 4) === (z < COARSE)) { g.stale = false; paintGrid(g, q); }
    });
    filterShapes(q);
  }
  function period(q) {
    $('ht-now').textContent = q.from === q.to ? q.to : q.from + '\u2013' + q.to;
    if (document.activeElement !== $('ht-from')) $('ht-from').value = q.from;
    if (document.activeElement !== $('ht-to')) $('ht-to').value = q.to;
  }
  // a custom period keeps its length while the slider moves it
  function custom(changed) {
    var year = function (id) { return Math.min(head.last, Math.max(head.first, Math.round(Number($(id).value)) || (id === 'ht-from' ? head.first : head.last))); };
    var from = year('ht-from'), to = year('ht-to');
    if (from > to) { if (changed === 'ht-from') to = from; else from = to; }
    stop(); length = to - from + 1; $('ht-from').value = from; $('ht-to').value = to; $('ht-year').value = to; draw();
  }
  function spanChosen() {
    var on = $('ht-span').value === 'custom', shown = Number($('ht-to').value) - Number($('ht-from').value) + 1;
    $('ht-custom').style.display = on ? 'flex' : 'none';
    if (on && shown > 1 && shown < head.last - head.first) length = shown;  // start from the period on screen
    draw();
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
    if (Number($('ht-year').value) >= head.last) $('ht-year').value = $('ht-span').value === 'custom' && length < head.last - head.first ? head.first + length - 1 : head.first;
    $('ht-play').textContent = 'Pause'; timer = setTimeout(step, 0);
  }

  function describe() {
    var drawn = index.timeline.leases, closed = 0, dated = 0, inAlaska = 0;
    runs.forEach(function (r) { if (!r.open) { closed += r.leases; if (r.end) { dated += r.leases; if (r.region === 1) inAlaska += r.leases; } } });
    $('ht-note').textContent = 'A lease is red from the year it was issued until the year it closed, by the dates in BLM MLRS (' + head.as_of + '). BLM\'s data has a closing date for only ' +
      fmt(dated) + ' of the ' + fmt(closed) + ' closed leases drawn here' + (inAlaska * 2 > dated ? ', most of them in Alaska' : '') +
      '. A closed lease with no closing date is red in the year it was issued, then purple for its usual first term (10 years for oil, gas and geothermal, 20 for coal and other solid minerals), then gray. ' +
      'Some purple leases ended sooner, and some gray ones kept producing for longer. ' +
      (records ? fmt(records.leases - drawn) + ' of ' + fmt(records.leases) + ' lease records have no effective date or no shape and are not drawn. ' : '') +
      'BLM sometimes replaces the effective date when it closes a lease, so some older leases appear in the year they closed, mostly from 2020 on. ' +
      'In Texas and the Appalachians BLM often draws a much larger area than the lease itself.';
  }

  function start() {
    map = caseMap.create('ht', $('ht-wrap'));
    map.once('load', function () {
      var all = cover, show = function () { clear(); addGrids(); addShapes(); caseMap.lift(map); draw(); };
      show();
      map.on('projection', function () {
        var zone = map.proj.zone;
        clear();  // what is there belongs to the last projection
        (zone ? getCover(zone) : Promise.resolve(all)).then(function (c) { if (map.proj.zone === zone) { cover = c; show(); } })
          .catch(function () { $('ht-note').textContent = 'Some shapes did not load. Reload the page to try again.'; });
      });
      map.on('zoomend', zoomed);
      caseMap.clicks(map, function () { return [].concat.apply([], ['active-', 'maybe-', 'ended-'].map(function (k) { return sources.map(function (s) { return k + s.id; }); })); });
      ['ht-year', 'ht-span', 'ht-type', 'ht-open', 'ht-play', 'ht-from', 'ht-to'].forEach(function (id) { $(id).disabled = false; });
    });
    map.on('error', function (e) { if (e && e.sourceId && sources.some(function (s) { return s.id === e.sourceId; })) $('ht-note').textContent = 'Some shapes did not load. Reload the page to try again.'; });
    var queued = 0;
    $('ht-year').addEventListener('input', function () { stop(); period(ask()); if (!queued) queued = requestAnimationFrame(function () { queued = 0; draw(); }); });
    ['ht-type', 'ht-open'].forEach(function (id) { $(id).addEventListener('change', draw); });
    $('ht-span').addEventListener('change', spanChosen);
    ['ht-from', 'ht-to'].forEach(function (id) { $(id).addEventListener('change', function () { custom(id); }); });
    $('ht-play').addEventListener('click', play);
    caseMap.zoomTo(map, $('ht-state'));
  }

  var get = function (url, how) { return fetch(url, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw r; return r[how](); }); };
  get('lease_tiles_albers/index.json', 'json')
    .then(function (ix) {
      index = ix;
      if (!ix.timeline) throw { status: 404 };
      return Promise.all([fetch('lease_tiles_albers/' + ix.timeline.file).then(function (r) { if (!r.ok) throw r; return r.arrayBuffer(); }), caseMap.ready(),
        get('lease_data/history.json', 'json').then(function (h) {
          records = { leases: 0, closed: 0, dated: 0 };
          h.series.forEach(function (s) { records.leases += s.leases; records.closed += s.closed_leases; records.dated += s.closed_leases - s.no_close_date; });
        }).catch(function () {})]);
    })
    .then(function (got) {
      cover = decode(got[0]); head = cover.head; runs = cover.runs;
      TYPES.forEach(function (t) { var o = document.createElement('option'); o.value = t[0]; o.textContent = t[1]; $('ht-type').appendChild(o); });
      ['ht-year', 'ht-from', 'ht-to'].forEach(function (id) { $(id).min = head.first; $(id).max = head.last; $(id).value = head.last; });
      $('ht-first').textContent = head.first; $('ht-last').textContent = head.last;
      describe(); start();
    })
    .catch(function (e) { $('ht-note').textContent = e && e.status === 404 ? 'The map for this page has not been published yet.' : 'The map could not be drawn in this browser.'; });
})();
