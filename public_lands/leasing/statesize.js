// Home page infographic: every state's outline, resized so that its area on screen is proportional to the
// acres of federal oil, gas and geothermal leases in it. Totals come from lease_data/by_state.json (added up on
// each deploy by .github/leasing/by_state.py), outlines of area 1 from state_shapes.json (tools/leasing_state_shapes.py).
(function () {
  'use strict';
  var box = document.getElementById('ss');
  if (!box) return;
  var INK = '#1B1E23', MUT = '#565C65', RED = '#A3242A', LINE = '#DEDBD3';
  var MIN_SIDE = 4;  // a state that would be smaller than a 4 pixel square is named under the graphic instead
  var NS = 'http://www.w3.org/2000/svg';
  var $ = function (id) { return document.getElementById(id); };
  var fmt = function (n) { return Math.round(n).toLocaleString('en-US'); };
  var short = function (n) {
    if (n >= 999500) return (n / 1e6).toFixed(1) + 'M';
    return n >= 1000 ? Math.round(n / 1000) + 'K' : String(Math.round(n));
  };
  var svgEl = function (tag, attrs, text) {
    var el = document.createElementNS(NS, tag);
    for (var k in attrs) el.setAttribute(k, attrs[k]);
    if (text != null) el.textContent = text;
    return el;
  };
  var pct = function (part, all) { var p = part / all * 100; return p >= 1 ? Math.round(p) + '%' : 'under 1%'; };
  var href = function (s) { return 'leases.html#' + s.office + (s.office === s.st ? '' : '/' + s.st); };

  // Where each state starts, as fractions of the width. The large western states push each other well off their true
  // places, so these are set by hand to keep neighbors in the right order. The rest come from the map.
  var PLACE = { WA: [0.07, 0.03], OR: [0.07, 0.12], ID: [0.18, 0.12], MT: [0.36, 0.05], ND: [0.62, 0.08], SD: [0.62, 0.17], NE: [0.62, 0.24],
    WY: [0.42, 0.23], CA: [0.04, 0.33], NV: [0.16, 0.34], UT: [0.31, 0.44], CO: [0.47, 0.43], KS: [0.62, 0.40], OK: [0.62, 0.49], TX: [0.62, 0.58],
    AZ: [0.30, 0.57], NM: [0.45, 0.61], AK: [0.15, 0.63], HI: [0.30, 0.72] };

  // Moves the states apart until none overlap, while each is pulled back to its place on the map.
  function arrange(nodes, W) {
    var step, i, j;
    for (step = 0; step < 900; step++) {
      var pull = step < 600 ? 0.03 * (1 - step / 600) : 0;
      nodes.forEach(function (n) { n.x += (n.hx - n.x) * pull; n.y += (n.hy - n.y) * pull; });
      var moved = false;
      for (i = 0; i < nodes.length; i++) for (j = i + 1; j < nodes.length; j++) {
        var a = nodes[i], b = nodes[j];
        var ox = (a.bw + b.bw) / 2 - Math.abs(a.x - b.x), oy = (a.bh + b.bh) / 2 - Math.abs(a.y - b.y);
        if (ox <= 0.01 || oy <= 0.01) continue;
        moved = true;
        var share = b.bw * b.bh / (a.bw * a.bh + b.bw * b.bh), sgn;  // the bigger one moves less
        if (ox < oy) { sgn = a.x < b.x ? -1 : 1; a.x += sgn * ox * share; b.x -= sgn * ox * (1 - share); }
        else { sgn = a.y < b.y ? -1 : 1; a.y += sgn * oy * share; b.y -= sgn * oy * (1 - share); }
      }
      nodes.forEach(function (n) { n.x = Math.max(n.bw / 2, Math.min(W - n.bw / 2, n.x)); });
      if (!moved && !pull) break;
    }
  }

  function draw(list, shapes, total) {
    var W = Math.max(240, box.clientWidth), phone = W < 520;
    var k = W * (phone ? 0.27 : 0.215) / Math.sqrt(list[0].acres);  // pixels per square root of an acre
    var fs = phone ? 11 : 12, nodes = [], tiny = [];
    list.forEach(function (s) {
      var shp = shapes[s.st], side = k * Math.sqrt(s.acres);
      if (!shp || side < MIN_SIDE) { tiny.push(s); return; }
      var n = { s: s, shp: shp, k: side }, room = shp.label[2] * side * 2;
      n.big = Math.min(26, Math.max(12, room * 0.3));
      n.fit = room >= 30;
      n.out = n.fit ? '' : phone && side < 24 ? s.st : s.st + ' ' + short(s.acres);
      n.lh = n.out ? fs + 3 : 0;
      n.bw = Math.max(shp.w * side, n.out.length * fs * 0.62) + 6;
      n.bh = shp.h * side + n.lh + 6;
      var at = PLACE[s.st] || [0.7 + (shp.at[0] - 0.054) * 1.25, 0.43 + shp.at[1] * 1.6];
      n.x = n.hx = W * at[0]; n.y = n.hy = W * at[1] * (phone ? 1.4 : 1);
      nodes.push(n);
    });
    arrange(nodes, W);
    var top = Math.min.apply(null, nodes.map(function (n) { return n.y - n.bh / 2; }));
    var H = Math.max.apply(null, nodes.map(function (n) { return n.y + n.bh / 2; })) - top;
    box.textContent = '';
    var svg = svgEl('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, height: H, role: 'group', 'aria-label': 'States drawn in proportion to their acres under lease' });
    svg.style.display = 'block';
    nodes.forEach(function (n) {
      var s = n.s, x = n.x, y = n.y - top - n.lh / 2;
      var a = svgEl('a', { href: href(s), 'aria-label': shapeText(s, total) });
      a.setAttribute('class', 'ss-a');
      a.appendChild(svgEl('rect', { x: x - Math.max(24, n.bw) / 2, y: n.y - top - Math.max(24, n.bh) / 2, width: Math.max(24, n.bw), height: Math.max(24, n.bh), fill: 'transparent' }));
      a.appendChild(svgEl('path', { d: n.shp.d, transform: 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ') scale(' + n.k.toFixed(2) + ')' }));
      if (n.fit) {
        var lx = x + n.shp.label[0] * n.k, ly = y + n.shp.label[1] * n.k;
        a.appendChild(svgEl('text', { x: lx, y: ly, 'font-size': n.big, 'font-weight': 700, fill: '#FFFFFF' }, s.st));
        a.appendChild(svgEl('text', { x: lx, y: ly + n.big * 0.95, 'font-size': Math.max(11, n.big * 0.68), 'font-weight': 500, fill: '#FFFFFF' }, short(s.acres)));
      }
      if (n.out) {
        var t = svgEl('text', { x: x, y: y + n.shp.h * n.k / 2 + fs + 1, 'font-size': fs, fill: INK }, n.out);
        a.appendChild(t);
      }
      var show = function () { tip(s, total, x, y - n.shp.h * n.k / 2, W); };
      a.addEventListener('pointerenter', show); a.addEventListener('focus', show);
      a.addEventListener('pointerleave', hide); a.addEventListener('blur', hide);
      svg.appendChild(a);
    });
    box.appendChild(svg); box.appendChild(tipEl);
    hide();
    // the key: a square of a round number of acres, at the same scale
    var key = $('ss-key'), side = k * 1000;
    key.textContent = '';
    var ks = svgEl('svg', { width: side, height: side, 'aria-hidden': 'true' });
    ks.style.flex = 'none';
    ks.appendChild(svgEl('rect', { width: side, height: side, fill: RED }));
    key.appendChild(ks);
    key.appendChild(document.createTextNode('= 1 million acres under lease'));
    $('ss-tiny').textContent = tiny.length ? 'Too small to draw at this scale, with acres: ' + tiny.map(function (s) { return s.name + ' (' + fmt(s.acres) + ')'; }).join(', ') + '.' : '';
  }

  var shapeText = function (s, total) { return s.name + ': ' + fmt(s.acres) + ' acres under lease, ' + pct(s.acres, total) + ' of the total, ' + fmt(s.leases) + (s.leases === 1 ? ' lease' : ' leases'); };
  var tipEl = document.createElement('div');
  tipEl.setAttribute('aria-hidden', 'true');
  tipEl.style.cssText = 'position:absolute;pointer-events:none;background:#FFFFFF;border:1px solid ' + LINE + ';border-radius:8px;padding:8px 12px;font-size:13px;line-height:1.45;color:' + MUT + ';box-shadow:0 4px 14px rgba(27,30,35,.14);width:max-content;max-width:220px;z-index:2';
  function hide() { tipEl.style.display = 'none'; }
  function tip(s, total, x, y, W) {
    tipEl.textContent = '';
    [[fmt(s.acres) + ' acres', 'font-weight:700;color:' + INK + ';font-size:15px'], [s.name + ', ' + pct(s.acres, total) + ' of the total', ''], [fmt(s.leases) + (s.leases === 1 ? ' lease' : ' leases'), '']].forEach(function (l) {
      var d = document.createElement('div'); d.textContent = l[0]; d.style.cssText = l[1]; tipEl.appendChild(d);
    });
    tipEl.style.display = 'block';
    var w = tipEl.offsetWidth, h = tipEl.offsetHeight;
    tipEl.style.left = Math.max(0, Math.min(W - w, x - w / 2)) + 'px';
    tipEl.style.top = (y - h - 6) + 'px';
  }

  function table(list, total) {
    var tb = $('ss-rows');
    tb.textContent = '';
    list.forEach(function (s) {
      var tr = document.createElement('tr'), th = document.createElement('th'), a = document.createElement('a');
      th.setAttribute('scope', 'row'); a.href = href(s); a.textContent = s.name; th.appendChild(a); tr.appendChild(th);
      [fmt(s.acres), pct(s.acres, total), fmt(s.leases)].forEach(function (v) {
        var td = document.createElement('td'); td.textContent = v; td.style.textAlign = 'right'; tr.appendChild(td);
      });
      tb.appendChild(tr);
    });
  }

  var get = function (url) { return fetch(url, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw r; return r.json(); }); };
  Promise.all([get('lease_data/by_state.json'), get('state_shapes.json')]).then(function (got) {
    var by = got[0].by_state, shapes = got[1], total = 0;
    var list = Object.keys(by).map(function (st) {
      var d = by[st]; total += d.acres;
      return { st: st, name: shapes[st] ? shapes[st].name : st, acres: d.acres, leases: d.leases, office: d.office };
    }).filter(function (s) { return s.acres > 0; }).sort(function (a, b) { return b.acres - a.acres; });
    $('ss-head').textContent = list[0].name + ' and ' + list[1].name + ' hold ' + pct(list[0].acres + list[1].acres, total) + ' of the ' +
      (total / 1e6).toFixed(1) + ' million acres under lease.';
    table(list, total);
    $('ss-more').hidden = false;
    var last = 0, redraw = function () { if (box.clientWidth !== last) { last = box.clientWidth; draw(list, shapes, total); } };
    redraw();
    var wait; window.addEventListener('resize', function () { clearTimeout(wait); wait = setTimeout(redraw, 120); });
  }).catch(function () { box.textContent = 'The acres by state could not be loaded. The Leases page lists every lease by state.'; });
})();
