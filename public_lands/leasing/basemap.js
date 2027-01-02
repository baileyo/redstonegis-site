// The base map shared by every leasing map: shaded relief with state boundaries and major cities, the Relief / Topo / Imagery buttons,
// and the Public lands button with its key by agency. casemap.js (MapLibre) and sales.js (OpenLayers) each add these to their own map.
// The state lines and cities are in base_map/, made by tools/leasing-basemap/build.js.
window.baseMap = (function () {
  'use strict';
  var HERE = document.currentScript.src;
  var INK = '#1B1E23', TNM = 'https://basemap.nationalmap.gov/arcgis/rest/services/';
  var BASES = [['relief', 'Relief', 'USGSShadedReliefOnly'], ['topo', 'Topo', 'USGSTopo'], ['imagery', 'Imagery', 'USGSImageryOnly']];
  // BLM's Surface Management Agency tiles go to about 1:36,000; closer in, the last level is enlarged
  var LANDS = { tiles: 'https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_SMA_Cached_without_PriUnk/MapServer/tile/{z}/{y}/{x}', maxzoom: 14, opacity: 0.75 };
  // the colors BLM draws them in
  var AGENCIES = [['#FEE679', 'Bureau of Land Management'], ['#CCEBC5', 'Forest Service'], ['#CABDDC', 'National Park Service'], ['#7FCCA7', 'Fish and Wildlife Service'],
    ['#FFFFB3', 'Bureau of Reclamation'], ['#FBB4CE', 'Department of Defense'], ['#E4C49F', 'Other federal'], ['#B3E3EE', 'State'], ['#8FB5BE', 'Local government'],
    ['#FDB46C', 'Indian Affairs (tribal lands)'], ['#CF8C4B', 'Alaska Native lands', '#895A44']];
  var CREDIT = 'Basemap: USGS. Public lands: BLM. State lines: Census Bureau. Cities: GeoNames.';

  // The buttons. onBase(name) and onLands(shown) change the map; the key is shown and hidden here.
  function bar(key, onBase, onLands) {
    var el = document.createElement('div'); el.style.cssText = 'display:flex;flex-wrap:wrap;justify-content:flex-end;gap:6px;max-width:calc(100vw - 140px)';  // on a phone, clear of the zoom buttons
    var group = document.createElement('div'); group.style.cssText = 'display:flex;border-radius:4px;overflow:hidden;box-shadow:0 0 0 1px rgba(0,0,0,.18)';
    var make = function (text) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = text;
      b.style.cssText = 'display:block;width:auto;height:30px;margin:0;padding:0 10px;border:none;border-radius:0;font:600 12px Inter,system-ui,sans-serif;cursor:pointer'; return b;
    };
    var paint = function (b, on) { b.setAttribute('aria-pressed', on); b.style.background = on ? INK : '#FFFFFF'; b.style.color = on ? '#FFFFFF' : INK; };
    BASES.forEach(function (d) {
      var b = make(d[1]); paint(b, d === BASES[0]); group.appendChild(b);
      b.addEventListener('click', function () { Array.prototype.forEach.call(group.children, function (o) { paint(o, o === b); }); onBase(d[0]); });
    });
    var lands = make('Public lands'), shown = false;
    lands.style.borderRadius = '4px'; lands.style.boxShadow = '0 0 0 1px rgba(0,0,0,.18)'; paint(lands, false); key.style.display = 'none';
    lands.addEventListener('click', function () { shown = !shown; paint(lands, shown); key.style.display = shown ? '' : 'none'; onLands(shown); });
    el.appendChild(group); el.appendChild(lands);
    return el;
  }

  function key() {
    var small = window.matchMedia('(max-width:600px)').matches;
    var el = document.createElement('div'); el.setAttribute('role', 'group'); el.setAttribute('aria-label', 'Public lands by managing agency');
    el.style.cssText = 'padding:8px 10px;border-radius:4px;background:rgba(255,255,255,.94);box-shadow:0 0 0 1px rgba(0,0,0,.18);color:' + INK + ';font:' + (small ? '10px/13px' : '12px/18px') + ' Inter,system-ui,sans-serif';
    el.innerHTML = '<div style="font-weight:600">Public Lands by Agency</div>' + AGENCIES.map(function (a) {
      var fill = a[2] ? 'linear-gradient(90deg,' + a[0] + ' 50%,' + a[2] + ' 50%)' : a[0];
      return '<div style="display:flex;align-items:center;gap:6px"><span style="flex:none;width:14px;height:' + (small ? 10 : 12) + 'px;border:1px solid rgba(0,0,0,.3);box-sizing:border-box;background:#FFFFFF"><span style="display:block;height:100%;opacity:' +
        LANDS.opacity + ';background:' + fill + '"></span></span>' + a[1] + '</div>';
    }).join('');
    return el;
  }

  var file = function (name) { return new URL('base_map/' + name + '.json', HERE).href; };
  return { BASES: BASES, TNM: TNM, LANDS: LANDS, CREDIT: CREDIT, INK: INK, bar: bar, key: key, states: file('states'), cities: file('cities') };
})();
