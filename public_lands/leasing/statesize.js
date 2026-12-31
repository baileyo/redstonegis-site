// Home page infographic: every state's outline, resized so that its area on screen is proportional to its acres of
// federal oil, gas and geothermal leases, its acres of public land, or the percent of it that is public land.
// Leases come from lease_data/by_state.json (added up on each deploy by .github/leasing/by_state.py), public land by
// agency from public_land.json (Congressional Research Service report R42346, copied by hand; replace it when a new
// edition comes out), outlines of area 1 from state_shapes.json (tools/leasing_state_shapes.py).
(function () {
  'use strict';
  var box = document.getElementById('ss');
  if (!box) return;
  var INK = '#1B1E23', MUT = '#565C65', RED = '#A3242A', GREEN = '#2F6B45', LINE = '#DEDBD3';
  var MIN_SIDE = 4;  // a state that would be smaller than a 4 pixel square is named under the graphic instead
  var NS = 'http://www.w3.org/2000/svg';
  var AGENCY = { BLM: 'Bureau of Land Management land', FS: 'Forest Service land', FWS: 'Fish and Wildlife Service land', NPS: 'National Park Service land', DOD: 'Department of Defense land' };
  var view = { by: 'leased', agency: '', min: 0 };  // by: leased, acres or percent
  var states = [], agencies = [], shapes = {}, shown = [];

  var $ = function (id) { return document.getElementById(id); };
  var fmt = function (n) { return Math.round(n).toLocaleString('en-US'); };
  var short = function (n) {
    if (n >= 99.95e6) return Math.round(n / 1e6) + 'M';
    if (n >= 999500) return (n / 1e6).toFixed(1) + 'M';
    return n >= 1000 ? Math.round(n / 1000) + 'K' : String(Math.round(n));
  };
  var pct = function (part, all) { var p = part / all * 100; return p >= 1 ? Math.round(p) + '%' : 'under 1%'; };
  var share = function (p) { return p >= 9.95 ? Math.round(p) + '%' : p >= 0.05 ? p.toFixed(1) + '%' : p > 0 ? 'under 0.1%' : '0%'; };
  var svgEl = function (tag, attrs, text) {
    var el = document.createElementNS(NS, tag);
    for (var k in attrs) el.setAttribute(k, attrs[k]);
    if (text != null) el.textContent = text;
    return el;
  };
  var href = function (s) { return 'leases.html#' + s.office + (s.office === s.st ? '' : '/' + s.st); };
  var landName = function () { return AGENCY[view.agency] || 'public land'; };
  var value = function (s) { return view.by === 'leased' ? s.leased : view.by === 'acres' ? s.pub : s.percent; };
  var label = function (v) { return view.by === 'percent' ? share(v) : short(v); };

  // Where each state starts, as fractions of the width. With leases, the large western states push each other well off
  // their true places, so these are set by hand to keep neighbors in the right order. The rest come from the map.
  var PLACE = { WA: [0.07, 0.03], OR: [0.07, 0.12], ID: [0.18, 0.12], MT: [0.36, 0.05], ND: [0.62, 0.08], SD: [0.62, 0.17], NE: [0.62, 0.24],
    WY: [0.42, 0.23], CA: [0.04, 0.33], NV: [0.16, 0.34], UT: [0.31, 0.44], CO: [0.47, 0.43], KS: [0.62, 0.40], OK: [0.62, 0.49], TX: [0.62, 0.58],
    AZ: [0.30, 0.57], NM: [0.45, 0.61], AK: [0.15, 0.63], HI: [0.30, 0.72] };
  // The same for public land, where the East is as crowded and the western states are nearer one size.
  var EDGE = { WA: [0.07, 0.04], OR: [0.07, 0.14], ID: [0.2, 0.1], MT: [0.35, 0.06], WY: [0.36, 0.18], CA: [0.05, 0.36], NV: [0.16, 0.31], UT: [0.28, 0.33],
    CO: [0.41, 0.31], AZ: [0.23, 0.48], NM: [0.37, 0.46], AK: [0.15, 0.68], HI: [0.36, 0.7] };
  function place(st, at) {
    if (view.by === 'leased') return PLACE[st] || [0.7 + (at[0] - 0.054) * 1.25, 0.43 + at[1] * 1.6];
    return EDGE[st] || [0.5 + at[0] * 1.4, 0.3 + at[1] * 1.5];
  }

  // Moves the states apart until none overlap, while each is pulled back to its place on the map.
  function arrange(nodes, W, phone) {
    for (var step = 0; step < 1500; step++) {
      var pull = step < 600 ? 0.03 * (1 - step / 600) : 0, moved = false;
      nodes.forEach(function (n) { n.x += (n.hx - n.x) * pull; n.y += (n.hy - n.y) * pull; });
      for (var i = 0; i < nodes.length; i++) for (var j = i + 1; j < nodes.length; j++) {
        var a = nodes[i], b = nodes[j];
        var ox = (a.bw + b.bw) / 2 - Math.abs(a.x - b.x), oy = (a.bh + b.bh) / 2 - Math.abs(a.y - b.y);
        if (ox <= 0.01 || oy <= 0.01) continue;
        moved = true;
        var part = b.bw * b.bh / (a.bw * a.bh + b.bw * b.bh), sgn;  // the bigger one moves less
        // the graphic can grow taller but not wider, so a phone, or a row that stays jammed, moves states up and down more
        if (ox < oy * (phone ? 0.5 : step < 700 ? 1 : 0.5)) { sgn = a.x < b.x ? -1 : 1; a.x += sgn * ox * part; b.x -= sgn * ox * (1 - part); }
        else { sgn = a.y < b.y ? -1 : 1; a.y += sgn * oy * part; b.y -= sgn * oy * (1 - part); }
      }
      nodes.forEach(function (n) { n.x = Math.max(n.bw / 2, Math.min(W - n.bw / 2, n.x)); });
      if (!moved && !pull) return true;
    }
    return false;
  }

  function draw(list, shrink) {
    shrink = shrink || 1;
    var W = Math.max(240, box.clientWidth), phone = W < 520, fs = phone ? 11 : 12, nodes = [], tiny = [];
    var sum = list.reduce(function (t, s) { return t + value(s); }, 0), color = view.by === 'leased' ? RED : GREEN;
    // pixels per square root of an acre (or of a percent): the biggest state, and all of them together, have to fit
    var k = Math.min(W * (phone ? 0.27 : 0.215) / Math.sqrt(value(list[0])), W * Math.sqrt((phone ? view.by === 'percent' ? 0.22 : 0.28 : 0.2) / sum)) * shrink;
    list.forEach(function (s) {
      var shp = shapes[s.st], side = k * Math.sqrt(value(s));
      if (side < MIN_SIDE) { tiny.push(s); return; }
      var n = { s: s, shp: shp, k: side }, room = shp.label[2] * side * 2, text = label(value(s));
      n.big = Math.min(26, Math.max(12, room * 0.3));
      n.fit = room >= 30;
      n.out = n.fit ? '' : phone && side < 24 ? s.st : s.st + ' ' + text;
      n.lh = n.out ? fs + 3 : 0;
      n.bw = Math.max(shp.w * side, n.out.length * fs * 0.62) + 6;
      n.bh = shp.h * side + n.lh + 6;
      var at = place(s.st, shp.at);
      n.x = n.hx = W * at[0]; n.y = n.hy = W * at[1] * (!phone ? 1 : view.by === 'leased' ? 1.4 : 1.9);
      nodes.push(n);
    });
    if (!arrange(nodes, W, phone) && shrink > 0.6) { draw(list, shrink * 0.93); return; }  // still overlapping: draw them all smaller
    var top = Math.min.apply(null, nodes.map(function (n) { return n.y - n.bh / 2; }));
    var H = Math.max.apply(null, nodes.map(function (n) { return n.y + n.bh / 2; })) - top;
    box.textContent = '';
    var svg = svgEl('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, height: H, role: 'group', 'aria-label': 'States drawn in proportion to their ' + (view.by === 'leased' ? 'acres under lease' : view.by === 'acres' ? 'acres of ' + landName() : 'percent of ' + landName()) });
    svg.style.display = 'block';
    nodes.forEach(function (n) {
      var s = n.s, x = n.x, y = n.y - top - n.lh / 2, about = facts(s).join(', ');
      var a = s.leases ? svgEl('a', { href: href(s), 'aria-label': about }) : svgEl('g', { tabindex: 0, role: 'img', 'aria-label': about });
      a.setAttribute('class', 'ss-a' + (view.by === 'leased' ? '' : ' ss-pub') + (s.leases ? '' : ' ss-none'));
      a.appendChild(svgEl('rect', { x: x - n.bw / 2, y: n.y - top - n.bh / 2, width: n.bw, height: n.bh, fill: 'transparent' }));
      a.appendChild(svgEl('path', { d: n.shp.d, transform: 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ') scale(' + n.k.toFixed(2) + ')' }));
      if (n.fit) {
        var lx = x + n.shp.label[0] * n.k, ly = y + n.shp.label[1] * n.k;
        a.appendChild(svgEl('text', { x: lx, y: ly, 'font-size': n.big, 'font-weight': 700, fill: '#FFFFFF' }, s.st));
        a.appendChild(svgEl('text', { x: lx, y: ly + n.big * 0.95, 'font-size': Math.max(11, n.big * 0.68), 'font-weight': 500, fill: '#FFFFFF' }, label(value(s))));
      } else a.appendChild(svgEl('text', { x: x, y: y + n.shp.h * n.k / 2 + fs + 1, 'font-size': fs, fill: INK }, n.out));
      var show = function () { tip(s, x, y - n.shp.h * n.k / 2, y + n.shp.h * n.k / 2 + n.lh, W); };
      a.addEventListener('pointerenter', show); a.addEventListener('focus', show);
      a.addEventListener('pointerleave', hide); a.addEventListener('blur', hide);
      svg.appendChild(a);
    });
    box.appendChild(svg); box.appendChild(tipEl);
    hide();
    // the key: a square of a round number, at the same scale
    var units = view.by === 'percent' ? [50, 25, 10, 5, 1] : [1e8, 5e7, 2.5e7, 1e7, 5e6, 1e6, 5e5, 1e5, 5e4, 1e4];
    var unit = units.filter(function (u) { return k * Math.sqrt(u) <= 66; })[0] || units[units.length - 1];
    var key = $('ss-key'), side = k * Math.sqrt(unit);
    key.textContent = '';
    var ks = svgEl('svg', { width: side, height: side, 'aria-hidden': 'true' });
    ks.style.flex = 'none';
    ks.appendChild(svgEl('rect', { width: side, height: side, fill: color }));
    key.appendChild(ks);
    key.appendChild(document.createTextNode(view.by === 'percent' ? '= ' + unit + '% of a state' : '= ' + (unit >= 1e6 ? unit / 1e6 + ' million' : fmt(unit)) + ' acres' + (view.by === 'leased' ? ' under lease' : '')));
    $('ss-tiny').textContent = !tiny.length ? '' : tiny.length > 12 ? tiny.length + ' more states are too small to draw at this scale. Their numbers are in the table below.' :
      'Too small to draw at this scale: ' + tiny.map(function (s) { return s.name + ' (' + (view.by === 'percent' ? share(s.percent) : fmt(value(s)) + ' acres') + ')'; }).join(', ') + '.';
  }

  // the name, then the measure on show, then the others
  function facts(s) {
    var lease = s.leases ? fmt(s.leased) + ' acres under lease' : 'No current leases';
    var land = fmt(s.pub) + ' acres of ' + landName(), part = share(s.percent) + ' of the state is ' + landName();
    return [s.name].concat(view.by === 'leased' ? [lease, pct(s.leased, s.allLeased) + ' of all leased acres', fmt(s.leases) + (s.leases === 1 ? ' lease' : ' leases'), part] :
      view.by === 'acres' ? [land, part, lease] : [part, land, lease]);
  }
  var tipEl = document.createElement('div');
  tipEl.setAttribute('aria-hidden', 'true');
  tipEl.style.cssText = 'position:absolute;pointer-events:none;background:#FFFFFF;border:1px solid ' + LINE + ';border-radius:8px;padding:8px 12px;font-size:13px;line-height:1.45;color:' + MUT + ';box-shadow:0 4px 14px rgba(27,30,35,.14);width:max-content;max-width:250px;z-index:2';
  function hide() { tipEl.style.display = 'none'; }
  function tip(s, x, above, below, W) {
    tipEl.textContent = '';
    facts(s).forEach(function (l, i) {
      var d = document.createElement('div'); d.textContent = l; tipEl.appendChild(d);
      if (i < 2) d.style.cssText = 'color:' + INK + (i ? ';font-weight:700;font-size:14px' : '');
    });
    tipEl.style.display = 'block';
    var w = tipEl.offsetWidth, h = tipEl.offsetHeight;
    tipEl.style.left = Math.max(0, Math.min(W - w, x - w / 2)) + 'px';
    tipEl.style.top = (above - h - 6 >= -60 ? above - h - 6 : below + 6) + 'px';
  }

  function table(list) {
    var tb = $('ss-rows');
    tb.textContent = '';
    $('ss-land').textContent = (view.agency || 'Public land') + ' acres';
    list.forEach(function (s) {
      var tr = document.createElement('tr'), th = document.createElement('th'), name = document.createElement(s.leases ? 'a' : 'span');
      th.setAttribute('scope', 'row'); name.textContent = s.name; if (s.leases) name.href = href(s);
      th.appendChild(name); tr.appendChild(th);
      [fmt(s.leased), fmt(s.leases), fmt(s.pub), share(s.percent)].forEach(function (v) {
        var td = document.createElement('td'); td.textContent = v; td.style.textAlign = 'right'; tr.appendChild(td);
      });
      tb.appendChild(tr);
    });
  }

  function headline(list) {
    var add = function (l) { return l.reduce(function (t, s) { return t + value(s); }, 0); };
    var total = add(states), n = list.length, many = n === 1 ? '1 state' : n + ' states';
    if (!n) return 'No state is at least ' + view.min + '% ' + landName() + '.';
    if (view.by === 'percent') return view.min ? many + (n === 1 ? ' is' : ' are') + ' at least ' + view.min + '% ' + landName() + '.' :
      list[0].name + ' has the largest share: ' + share(list[0].percent) + ' of the state is ' + landName() + '.';
    var of = ' of the ' + (total / 1e6).toFixed(1) + ' million acres ' + (view.by === 'leased' ? 'under lease' : 'of ' + landName()) + '.';
    if (view.min) return many + ' with at least ' + view.min + '% ' + landName() + (n === 1 ? ' holds ' : ' hold ') + pct(add(list), total) + of;
    return list[0].name + ' and ' + list[1].name + ' hold ' + pct(value(list[0]) + value(list[1]), total) + of;
  }

  function paint() {
    if (shown.length) { draw(shown); return; }
    box.textContent = 'No states to show. Choose a lower percent or another agency.';
    $('ss-key').textContent = $('ss-tiny').textContent = '';
  }
  function update() {
    var i = agencies.indexOf(view.agency);
    states.forEach(function (s) {
      s.pub = i < 0 ? s.agency.reduce(function (t, a) { return t + a; }, 0) : s.agency[i];
      s.percent = s.pub / s.land * 100;
    });
    var fits = states.filter(function (s) { return s.percent >= view.min; }).sort(function (a, b) { return value(b) - value(a) || b.pub - a.pub; });
    shown = fits.filter(function (s) { return value(s) > 0; });
    Array.prototype.forEach.call($('ss-by').children, function (b) {
      var on = b.getAttribute('data-by') === view.by;
      b.setAttribute('aria-pressed', on); b.style.background = on ? INK : '#FFFFFF'; b.style.color = on ? '#FFFFFF' : INK;
    });
    $('ss-agency').value = view.agency; $('ss-min').value = String(view.min);
    $('ss-sub').textContent = 'Each state is sized by ' + (view.by === 'leased' ? 'its acres of current federal oil, gas and geothermal leases' :
      view.by === 'acres' ? 'its acres of ' + landName() : 'the percent of it that is ' + landName()) + ', not by its land area.';
    $('ss-head').textContent = headline(shown);
    $('ss-src').hidden = view.by === 'leased' && !view.min;
    table(fits);
    paint();
  }

  var get = function (url) { return fetch(url, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw r; return r.json(); }); };
  Promise.all([get('lease_data/by_state.json'), get('state_shapes.json'), get('public_land.json')]).then(function (got) {
    var by = got[0].by_state, land = got[2].states, all = 0;
    shapes = got[1]; agencies = got[2].agencies;
    Object.keys(by).forEach(function (st) { all += by[st].acres; });
    states = Object.keys(land).map(function (st) {
      var d = by[st] || { acres: 0, leases: 0 };
      return { st: st, name: shapes[st].name, leased: d.acres, allLeased: all, leases: d.leases, office: d.office, land: land[st].land, agency: land[st].acres };
    });
    $('ss-by').addEventListener('click', function (e) {
      var to = e.target.getAttribute('data-by');
      if (!to) return;
      view.by = to;
      if (to === 'leased') view.agency = '';  // the lease files do not say which agency manages the surface
      update();
    });
    $('ss-agency').addEventListener('change', function () { view.agency = this.value; if (view.agency && view.by === 'leased') view.by = 'acres'; update(); });
    $('ss-min').addEventListener('change', function () { view.min = Number(this.value); update(); });
    $('ss-tools').hidden = $('ss-more').hidden = false;
    var last = box.clientWidth, wait;
    update();
    window.addEventListener('resize', function () {
      clearTimeout(wait);
      wait = setTimeout(function () { if (box.clientWidth !== last) { last = box.clientWidth; paint(); } }, 120);
    });
  }).catch(function (e) {
    if (window.console) console.error(e);
    box.textContent = 'The acres by state could not be loaded. The Leases page lists every lease by state.';
  });
})();
