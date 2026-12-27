// Full screen mode for the site's maps. mapFull(wrap, mapEl, resize) returns the button to put on the map: it opens the
// map and its legend over the whole screen, and then reads "Return to page". wrap is the element that holds both.
// resize(k) is called once the new size is in place; the map should measure itself again and zoom by the factor k, so the
// same ground fills the new size. Where the browser has no full screen for page elements (iPhone), the map fills the window.
(function () {
  'use strict';
  var css = document.createElement('style');
  css.textContent =
    // three times, to win over OpenLayers' larger type on touch screens
    '.mapfull-btn.mapfull-btn.mapfull-btn{display:flex;align-items:center;justify-content:center;gap:6px;width:auto;height:32px;margin:0;padding:0 10px;border:none;border-radius:4px;background:#FFFFFF;color:#1B1E23;font:600 12px Inter,system-ui,sans-serif;white-space:nowrap;cursor:pointer}' +
    '.mapfull-btn.mapfull-btn:hover{background:#EFEDE6}' +
    '.mapfull .mapfull-btn.mapfull-btn{height:40px;padding:0 14px;background:#A3242A;color:#FFFFFF;font-size:14px}' +
    '.mapfull .mapfull-btn.mapfull-btn:hover{background:#7E171B}' +
    '.mapfull{position:fixed!important;inset:0;z-index:1000;box-sizing:border-box;width:100%;height:100%;margin:0!important;padding:12px;background:#FFFFFF;display:flex!important;flex-direction:column;flex-wrap:nowrap!important}' +
    '.mapfull .mapfull-map{flex:1 1 0!important;height:auto!important;min-height:0}' +
    // Leases: the legend is a panel beside the map, or under it on a narrow screen
    '.mapfull.mapfull-side{flex-direction:row}' +
    '.mapfull-side.mapfull>.mapfull-panel{flex:0 0 290px!important;overflow-y:auto}' +
    '.mapfull-side.mapfull>:not(.mapfull-panel){flex:1 1 0!important;display:flex;flex-direction:column}' +
    '@media (max-width:760px){.mapfull{padding:8px}.mapfull.mapfull-side{flex-direction:column-reverse}.mapfull-side.mapfull>.mapfull-panel{flex:0 0 36%!important}}';
  document.head.appendChild(css);
  var icon = function (d) {
    return '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="' + d + '"/></svg>';
  };
  var OPEN = icon('M1 5V1h4M9 1h4v4M13 9v4H9M5 13H1V9') + '<span>Full screen</span>';
  var BACK = icon('M5 1v4H1M13 5H9V1M9 13V9h4M1 9h4v4') + '<span>Return to page</span>';

  window.mapFull = function (wrap, mapEl, resize) {
    var btn = document.createElement('button'), on = false, zoom = 1, scroll = 0;
    btn.type = 'button'; btn.className = 'mapfull-btn'; btn.innerHTML = OPEN;
    mapEl.classList.add('mapfull-map');
    var native = function () { return document.fullscreenElement === wrap; };
    var settle = function (done) { requestAnimationFrame(function () { requestAnimationFrame(done); }); };

    function enter() {
      var w = mapEl.clientWidth, h = mapEl.clientHeight;
      on = true; scroll = window.scrollY;
      wrap.classList.add('mapfull'); document.documentElement.style.overflow = 'hidden'; btn.innerHTML = BACK;
      var ready = function () {
        settle(function () {
          if (!on) return;
          zoom = Math.max(1, Math.min(mapEl.clientWidth / w, mapEl.clientHeight / h));
          resize(zoom, true);
        });
      };
      var ask = wrap.requestFullscreen && document.fullscreenEnabled ? wrap.requestFullscreen() : null;
      if (ask) ask.then(ready, ready); else ready();
    }
    function leave() {
      if (!on) return;
      var k = zoom;
      on = false; zoom = 1;
      wrap.classList.remove('mapfull'); document.documentElement.style.overflow = ''; btn.innerHTML = OPEN;
      window.scrollTo({ top: scroll, behavior: 'instant' });
      settle(function () { resize(1 / k, false); });
    }
    btn.addEventListener('click', function () {
      if (!on) enter(); else if (native()) document.exitFullscreen(); else leave();
    });
    // Esc leaves the browser's own full screen without a key event, so follow the change itself
    document.addEventListener('fullscreenchange', function () { if (on && !native()) leave(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && on && !native()) leave(); });
    return btn;
  };
})();
