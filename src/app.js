/* ==========================================================================
   Атлас риска · Мексика 2000–2026 — интерактив
   ========================================================================== */
(function () {
  'use strict';
  var D = window.ATLAS_DATA;
  if (!D) { return; }

  var NS = 'http://www.w3.org/2000/svg';
  var YEARS = D.meta.years;
  var LAST = YEARS.length - 1;
  var MAPW = D.geo.width, MAPH = D.geo.height;

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function svgEl(tag, attrs, text) {
    var el = document.createElementNS(NS, tag);
    if (attrs) { for (var k in attrs) { if (attrs[k] !== undefined && attrs[k] !== null) el.setAttribute(k, attrs[k]); } }
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]; });
  }

  var nfInt = new Intl.NumberFormat('ru-RU');
  var nf1 = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  var nf2 = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  function fmtInt(v) { return nfInt.format(Math.round(v)); }
  function fmt1(v) { return nf1.format(v); }
  function fmtRate(v) { return nf1.format(v); }
  function fmtPct1(v) { return nf1.format(v); }
  function pctChange(cur, prev) {
    if (prev === null || prev === undefined || prev === 0 || cur === null || cur === undefined) return null;
    return (cur - prev) / prev * 100;
  }
  function deltaSpan(d, opts) {
    if (d === null || d === undefined) return '';
    opts = opts || {};
    var cls = d > 0.05 ? 'up' : d < -0.05 ? 'down' : 'flat';
    var arrow = d > 0.05 ? '▲' : d < -0.05 ? '▼' : '•';
    var body = (d > 0 ? '+' : d < 0 ? '−' : '') + fmtPct1(Math.abs(d)) + '%';
    if (opts.points) body = (d > 0 ? '+' : d < 0 ? '−' : '') + fmt1(Math.abs(d)) + ' п.п.';
    return '<span class="delta ' + cls + '">' + arrow + ' ' + body + '</span>';
  }
  function plural(n, one, few, many) {
    var n10 = n % 10, n100 = n % 100;
    if (n10 === 1 && n100 !== 11) return one;
    if (n10 >= 2 && n10 <= 4 && (n100 < 12 || n100 > 14)) return few;
    return many;
  }

  /* ---------- derived ---------- */
  var stateByCode = {}, stateIndex = {};
  D.states.forEach(function (s, i) { stateByCode[s.code] = s; stateIndex[s.code] = i; });
  var cartels = D.cartels.meta, cartelById = {};
  cartels.forEach(function (c, i) { c.order = i; cartelById[c.id] = c; });
  var hotById = {}, tourById = {};
  D.hotspots.forEach(function (h) { hotById[h.id] = h; });
  D.tourists.forEach(function (t) { tourById[t.id] = t; });
  var TOUR_LABEL = { safe: 'относительно безопасно', caution: 'умеренный риск', avoid: 'не рекомендуется' };
  var LEVEL_TEXT = { 3: 'опорный штат', 2: 'сильное присутствие', 1: 'ячейки' };

  function eraOf(year) {
    for (var i = 0; i < D.narrative.eras.length; i++) { var e = D.narrative.eras[i]; if (year >= e.from && year <= e.to) return e; }
    return D.narrative.eras[D.narrative.eras.length - 1];
  }
  function cartelEntries(year, code) { return (D.cartels.byYear[String(year)] || {})[code] || []; }
  // CJNG is the dominant group of 2026: on equal presence levels it leads every label, tooltip and drawer
  function cartelRank(id) { return id === 'CJNG' ? -1 : cartelById[id].order; }
  function sortEntries(entries) {
    return entries.slice().sort(function (a, b) { return b[1] - a[1] || (cartelRank(a[0]) - cartelRank(b[0])); });
  }
  var ranked = { rate: {}, count: {} };
  ['rate', 'count'].forEach(function (m) {
    YEARS.forEach(function (y, yi) {
      var arr = D.states.slice().sort(function (a, b) { return (m === 'rate' ? b.rates[yi] - a.rates[yi] : b.counts[yi] - a.counts[yi]); });
      var rank = {};
      arr.forEach(function (s, i) { rank[s.code] = i + 1; });
      ranked[m][yi] = { order: arr, rank: rank };
    });
  });

  /* ---------- colour scales ---------- */
  function hexToRgb(h) { var n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  function rgbCss(c) { return 'rgb(' + Math.round(c[0]) + ',' + Math.round(c[1]) + ',' + Math.round(c[2]) + ')'; }
  var SCALE_DEFS = {
    rate: { max: 100, exp: 0.8, stops: [[0, '#1e2a4a'], [8, '#33356b'], [18, '#5f3a73'], [30, '#8f3f68'], [45, '#c24a55'], [62, '#e9683f'], [80, '#fb9a3c'], [100, '#ffd27a']], ticks: [0, 10, 25, 50, 75, 100], tickLabels: ['0', '10', '25', '50', '75', '100+'], title: 'Ставка · на 100 тыс.', unit: 'на 100 тыс. жителей' },
    count: { max: 3400, exp: 0.5, stops: [[0, '#1e2a4a'], [60, '#33356b'], [180, '#5f3a73'], [420, '#8f3f68'], [800, '#c24a55'], [1400, '#e9683f'], [2300, '#fb9a3c'], [3400, '#ffd27a']], ticks: [0, 100, 400, 900, 1600, 2500, 3400], tickLabels: ['0', '100', '400', '900', '1 600', '2 500', '3 400'], title: 'Число убийств за год', unit: 'убийств за год' }
  };
  var SCALES = {};
  Object.keys(SCALE_DEFS).forEach(function (k) {
    var d = SCALE_DEFS[k];
    var arr = d.stops.map(function (s) { return { p: Math.pow(s[0] / d.max, d.exp), v: s[0], rgb: hexToRgb(s[1]) }; });
    SCALES[k] = { max: d.max, exp: d.exp, arr: arr, stops: d.stops, ticks: d.ticks, tickLabels: d.tickLabels, title: d.title, unit: d.unit };
  });
  function scalePos(metric, v) { return Math.pow(clamp(v / SCALES[metric].max, 0, 1), SCALES[metric].exp); }
  function colorFor(metric, v) {
    var sc = SCALES[metric], t = scalePos(metric, v), a = sc.arr;
    if (t <= a[0].p) return rgbCss(a[0].rgb);
    for (var i = 1; i < a.length; i++) {
      if (t <= a[i].p) {
        var f = (t - a[i - 1].p) / (a[i].p - a[i - 1].p || 1);
        return rgbCss([a[i - 1].rgb[0] + (a[i].rgb[0] - a[i - 1].rgb[0]) * f, a[i - 1].rgb[1] + (a[i].rgb[1] - a[i - 1].rgb[1]) * f, a[i - 1].rgb[2] + (a[i].rgb[2] - a[i - 1].rgb[2]) * f]);
      }
    }
    return rgbCss(a[a.length - 1].rgb);
  }
  function gradientStopsCss(metric) {
    return SCALES[metric].arr.map(function (s) { return rgbCss(s.rgb) + ' ' + (s.p * 100).toFixed(2) + '%'; }).join(', ');
  }

  /* ---------- state ---------- */
  var S = {
    yearIdx: LAST, metric: 'rate',
    layers: { choro: true, hotspots: true, cartels: true, tourism: true },
    cartel: null, selected: null, travelFilter: 'all',
    z: 1, cx: MAPW / 2, cy: MAPH / 2, playing: false,
    focusHot: null, focusTour: null, dragMoved: false
  };
  var playTimer = null;

  /* ---------- SVG roots ---------- */
  var svg = $('#map');
  var layers = {
    graticule: $('#graticule'), neighbours: $('#neighbours'), states: $('#states'), stateLabels: $('#stateLabels'),
    hot: $('#hotspotLayer'), cartel: $('#cartelLayer'), tour: $('#touristLayer'), label: $('#labelLayer'), countries: $('#countryLabels')
  };
  var stateEls = {}, stateLabelEls = {};
  var tooltip = $('#tooltip');
  var toastEl = $('#toast'), toastTimer = null;

  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.hidden = false;
    requestAnimationFrame(function () { toastEl.classList.add('is-visible'); });
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toastEl.classList.remove('is-visible');
      setTimeout(function () { toastEl.hidden = true; }, 260);
    }, 2800);
  }

  /* ---------- static map base ---------- */
  function buildBaseMap() {
    D.geo.graticule.forEach(function (d) { layers.graticule.appendChild(svgEl('path', { d: d, 'class': 'graticule' })); });
    D.geo.neighbours.forEach(function (n) { layers.neighbours.appendChild(svgEl('path', { d: n.d, 'class': 'neighbour' })); });
    D.states.forEach(function (st) {
      var p = svgEl('path', { d: st.d, 'class': 'state', 'data-tip': 'state', 'data-id': st.code, role: 'button', tabindex: '0', 'aria-label': st.ru + ': открыть подробности' });
      layers.states.appendChild(p);
      stateEls[st.code] = p;
      var t = svgEl('text', { 'class': 'state-label', x: st.label[0], y: st.label[1], 'text-anchor': 'middle', 'dominant-baseline': 'central' }, st.ru);
      layers.stateLabels.appendChild(t);
      stateLabelEls[st.code] = t;
    });
    // generous invisible hit areas for tiny states (CDMX, Tlaxcala, Morelos, Colima, Aguascalientes, Querétaro)
    D.states.forEach(function (st) {
      if (st.area >= 0.8) return;
      layers.states.appendChild(svgEl('path', { d: st.d, 'class': 'state-hit', 'data-tip': 'state', 'data-id': st.code, 'aria-hidden': 'true' }));
    });
    D.geo.countryLabels.forEach(function (c) {
      layers.countries.appendChild(svgEl('text', { 'class': 'country-label', x: c.x, y: c.y, 'font-size': c.size, 'text-anchor': c.anchor || 'middle' }, c.text));
    });
  }

  /* ---------- view / zoom ---------- */
  function applyView() {
    var w = MAPW / S.z, h = MAPH / S.z, x = S.cx - w / 2, y = S.cy - h / 2;
    svg.setAttribute('viewBox', x.toFixed(2) + ' ' + y.toFixed(2) + ' ' + w.toFixed(2) + ' ' + h.toFixed(2));
  }
  function clampView() {
    S.z = clamp(S.z, 1, 9);
    if (S.z <= 1.0005) { S.z = 1; S.cx = MAPW / 2; S.cy = MAPH / 2; return; }
    var hw = MAPW / (2 * S.z), hh = MAPH / (2 * S.z);
    S.cx = clamp(S.cx, hw, MAPW - hw); S.cy = clamp(S.cy, hh, MAPH - hh);
  }
  function setView(z, cx, cy, silent) {
    S.z = clamp(z, 1, 9);
    if (S.z <= 1.0005) { S.z = 1; S.cx = MAPW / 2; S.cy = MAPH / 2; } else { S.cx = cx; S.cy = cy; }
    clampView(); applyView(); updateStateLabels();
    if (!silent) renderOverlay();
  }
  function zoomBy(factor, px, py) {
    var nz = clamp(S.z * factor, 1, 9);
    if (nz === S.z) return;
    if (px === undefined) { px = S.cx; py = S.cy; }
    var k = nz / S.z;
    S.cx = px - (px - S.cx) / k;
    S.cy = py - (py - S.cy) / k;
    setView(nz, S.cx, S.cy);
  }
  function clientToMap(clientX, clientY) {
    var r = svg.getBoundingClientRect();
    var w = MAPW / S.z, h = MAPH / S.z, x0 = S.cx - w / 2, y0 = S.cy - h / 2;
    return { x: x0 + (clientX - r.left) / r.width * w, y: y0 + (clientY - r.top) / r.height * h };
  }
  function focusStateOnMap(code, z) {
    var st = stateByCode[code];
    if (!st) return;
    setView(z || 2.5, st.label[0], st.label[1]);
  }

  /* ---------- choropleth ---------- */
  function renderChoropleth() {
    var y = S.yearIdx, year = YEARS[y], sel = S.cartel, cartelMode = S.layers.cartels && !!sel;
    D.states.forEach(function (st) {
      var path = stateEls[st.code];
      var fill = S.layers.choro ? colorFor(S.metric, S.metric === 'rate' ? st.rates[y] : st.counts[y]) : '#1c2938';
      path.setAttribute('fill', fill);
      var entries = cartelMode ? cartelEntries(year, st.code) : [];
      var has = cartelMode && entries.some(function (e) { return e[0] === sel; });
      var strong = cartelMode && entries.some(function (e) { return e[0] === sel && e[1] === 3; });
      path.classList.toggle('is-dim', !!(cartelMode && !has));
      path.classList.toggle('is-focus', !!(cartelMode && has));
      path.classList.toggle('is-selected', S.selected === st.code);
      if (cartelMode && has) {
        path.style.setProperty('--hl', cartelById[sel].color);
        path.style.setProperty('--hlw', strong ? '2.2px' : '1.4px');
      } else {
        path.style.removeProperty('--hl'); path.style.removeProperty('--hlw');
      }
    });
  }

  /* state names appear only when zoomed in (≥ 1.55×) and dim when a cartel filter is active */
  function updateStateLabels() {
    var show = S.z >= 1.55, year = YEARS[S.yearIdx], K = overlayK();
    var sel = S.layers.cartels && S.cartel ? S.cartel : null;
    D.states.forEach(function (st) {
      var t = stateLabelEls[st.code];
      t.style.display = show ? '' : 'none';
      if (!show) return;
      t.setAttribute('font-size', (11.5 * K / S.z).toFixed(2));
      t.style.strokeWidth = (3.4 * K / S.z).toFixed(2) + 'px';
      t.style.opacity = sel ? (cartelEntries(year, st.code).some(function (e) { return e[0] === sel; }) ? '1' : '.2') : '1';
    });
  }

  /* ---------- overlay: hotspots, cartels, tourists, labels ---------- */
  function rectsOverlap(a, b, m) {
    m = m || 0;
    return !(a.x1 + m <= b.x0 || a.x0 - m >= b.x1 || a.y1 + m <= b.y0 || a.y0 - m >= b.y1);
  }

  /* overlay unit scale: on narrow screens the same 1000×640 map is drawn much smaller,
     so pills, markers and labels get a size boost to stay legible and tappable */
  function overlayK() {
    var w = svg.getBoundingClientRect().width;
    if (!w) return 1;
    return clamp(600 / w, 1, 1.85);
  }
  function stampBoxMap() {
    var st = $('#yearStamp'); if (!st) return null;
    var r = svg.getBoundingClientRect(), q = st.getBoundingClientRect();
    if (!r.width || !q.width) return null;
    var w = MAPW / S.z, h = MAPH / S.z, x0 = S.cx - w / 2, y0 = S.cy - h / 2;
    return {
      x0: x0 + (q.left - r.left) / r.width * w - 6, y0: y0 + (q.top - r.top) / r.height * h - 6,
      x1: x0 + (q.right - r.left) / r.width * w + 6, y1: y0 + (q.bottom - r.top) / r.height * h + 6
    };
  }

  function renderOverlay() {
    var y = S.yearIdx, year = YEARS[y], z = S.z, sel = S.cartel;
    var cartelMode = S.layers.cartels && !!sel;
    var K = overlayK();
    var u = K / Math.pow(z, 0.9);       // near-constant screen unit for pills/diamonds
    var stamp = stampBoxMap();          // where the year stamp sits, in map coordinates
    var obstacles = [];                 // boxes occupied by pills, taken from labels
    var hotInfo = [], tourInfo = [];

    /* ---- hotspots ---- */
    layers.hot.innerHTML = '';
    if (S.layers.hotspots) {
      D.hotspots.forEach(function (h) {
        var w = h.w[y];
        if (w < 6) return;
        var R = (5.5 + w * 0.37) * Math.pow(K, 0.5) / Math.pow(z, 0.42);
        var rc = (1.8 + w * 0.032) * Math.pow(K, 0.55) / Math.pow(z, 0.72);
        var g = svgEl('g', {
          'class': 'hotspot' + (cartelMode ? ' is-dim' : ''), 'data-tip': 'hot', 'data-id': h.id,
          transform: 'translate(' + h.x + ',' + h.y + ')',
          opacity: (0.3 + 0.7 * Math.min(1, w / 72)).toFixed(2)
        });
        if (w >= 46) g.appendChild(svgEl('circle', { 'class': 'hot-pulse', r: rc.toFixed(2), style: 'stroke-width:' + (1.1 * Math.min(1, 1 / Math.pow(z, 0.3))).toFixed(2) + 'px' }));
        g.appendChild(svgEl('circle', { 'class': 'hot-halo', r: R.toFixed(2), fill: 'url(#hotGrad)' }));
        g.appendChild(svgEl('circle', { 'class': 'hot-ring', r: (R * 0.4).toFixed(2) }));
        g.appendChild(svgEl('circle', { 'class': 'hot-core', r: rc.toFixed(2) }));
        layers.hot.appendChild(g);
        hotInfo.push({ h: h, w: w, rc: rc, x: h.x, y: h.y });
      });
    }

    /* ---- cartel pills, dots ---- */
    layers.cartel.innerHTML = '';
    if (S.layers.cartels) {
      D.states.forEach(function (st) {
        var all = sortEntries(cartelEntries(year, st.code));
        var entries = sel ? all.filter(function (e) { return e[0] === sel; }) : all;
        if (!entries.length) return;
        var lx = st.label[0], ly = st.label[1];
        var fs = 9.4 * u, ph = 14.2 * u, padX = 4.7 * u, rad = 4.2 * u, dotR = 2.5 * u, gap = 5.8 * u;
        var top = entries[0], others = entries.slice(1);
        // on phones at the default zoom pills are big, so only level-3 states get one until the user zooms in
        var showPill = !!sel || top[1] >= ((K > 1.3 && z < 1.25) ? 3 : 2);
        var pillW = 0;
        var g = svgEl('g', { 'class': 'cartel-pill', 'data-tip': 'cartel', 'data-id': st.code, transform: 'translate(' + lx + ',' + ly + ')' });
        var blockW = 0, blockTop = -ph / 2, blockBottom = ph / 2;
        if (showPill) {
          var color = cartelById[top[0]].color;
          pillW = top[0].length * fs * 0.64 + padX * 2;
          var yOff = 0;
          if (sel && all.length > 1) yOff = -((Math.ceil(others.length / 5)) * (gap + 0.5 * u)) / 2; // centre cluster when dots wrap below
          g.appendChild(svgEl('rect', { 'class': 'pill-bg', x: (-pillW / 2).toFixed(2), y: (yOff - ph / 2).toFixed(2), width: pillW.toFixed(2), height: ph.toFixed(2), rx: rad.toFixed(2), fill: color }));
          g.appendChild(svgEl('text', { 'class': 'pill-text', x: '0', y: (yOff + fs * 0.02).toFixed(2), 'font-size': fs.toFixed(2) }, top[0]));
          blockW = Math.max(blockW, pillW);
          blockTop = Math.min(blockTop, yOff - ph / 2);
          blockBottom = Math.max(blockBottom, yOff + ph / 2);
          var dots = others;
          if (dots.length) {
            var perRow = 5, rows = Math.ceil(dots.length / perRow);
            for (var r = 0; r < rows; r++) {
              var rowDots = dots.slice(r * perRow, (r + 1) * perRow);
              var rowW = rowDots.length * gap;
              blockW = Math.max(blockW, rowW);
              var cy = yOff + ph / 2 + 5.4 * u + r * (gap + 0.4 * u);
              blockBottom = Math.max(blockBottom, cy + dotR);
              rowDots.forEach(function (d, i) {
                g.appendChild(svgEl('circle', { 'class': 'cartel-dot', cx: (-rowW / 2 + gap * (i + 0.5)).toFixed(2), cy: cy.toFixed(2), r: dotR.toFixed(2), fill: cartelById[d[0]].color }));
              });
            }
          }
        } else {
          // only cells (level 1): dots without a pill
          var n = Math.min(entries.length, 10), perRow2 = Math.min(6, n), rows2 = Math.ceil(n / perRow2);
          for (var r2 = 0; r2 < rows2; r2++) {
            var row = entries.slice(r2 * perRow2, (r2 + 1) * perRow2);
            var rw = row.length * gap;
            blockW = Math.max(blockW, rw);
            var cy2 = -((rows2 - 1) * (gap + 0.4 * u)) / 2 + r2 * (gap + 0.4 * u);
            blockTop = Math.min(blockTop, cy2 - dotR); blockBottom = Math.max(blockBottom, cy2 + dotR);
            row.forEach(function (d, i) {
              g.appendChild(svgEl('circle', { 'class': 'cartel-dot', cx: (-rw / 2 + gap * (i + 0.5)).toFixed(2), cy: cy2.toFixed(2), r: dotR.toFixed(2), fill: cartelById[d[0]].color }));
            });
          }
        }
        // invisible hit area
        g.insertBefore(svgEl('rect', { x: (-blockW / 2 - 2 * u).toFixed(2), y: (blockTop - 1.5 * u).toFixed(2), width: (blockW + 4 * u).toFixed(2), height: (blockBottom - blockTop + 3 * u).toFixed(2), fill: 'transparent' }), g.firstChild);
        layers.cartel.appendChild(g);
        obstacles.push({ x0: lx - blockW / 2 - 1.5, y0: ly + blockTop - 1.5, x1: lx + blockW / 2 + 1.5, y1: ly + blockBottom + 1.5 });
      });
    }

    /* ---- tourists ---- */
    layers.tour.innerHTML = '';
    if (S.layers.tourism) {
      var sortedTour = D.tourists.slice().sort(function (a, b) { return a.priority - b.priority || (a.id < b.id ? -1 : 1); });
      var placedTour = [];
      sortedTour.forEach(function (t) {
        var base = t.priority === 1 ? 7.6 : t.priority === 2 ? 6.3 : 5.2;
        var s = base * K / Math.pow(z, 0.8); // near-constant on screen, larger on narrow screens
        if (cartelMode) {
          // keep all visible but dim
        } else if (t.priority === 3 && z < 1.3) {
          for (var i = 0; i < placedTour.length; i++) {
            var p = placedTour[i];
            if (Math.hypot(p.x - t.x, p.y - t.y) < (p.s + s) * 1.12) return;
          }
        }
        placedTour.push({ t: t, x: t.x, y: t.y, s: s });
        var col = t.type === 'safe' ? '#5eead4' : t.type === 'caution' ? '#fbbf24' : '#fb7185';
        var g = svgEl('g', { 'class': 'tourist t-' + t.type + (cartelMode ? ' is-dim' : ''), 'data-tip': 'tour', 'data-id': t.id, transform: 'translate(' + t.x + ',' + t.y + ')' });
        g.appendChild(svgEl('path', { 'class': 'tour-shape', d: 'M0,' + (-s).toFixed(2) + 'L' + s.toFixed(2) + ',0L0,' + s.toFixed(2) + 'L' + (-s).toFixed(2) + ',0Z', fill: col }));
        g.appendChild(svgEl('circle', { 'class': 'tour-core', r: (s * 0.24).toFixed(2) }));
        layers.tour.appendChild(g);
        tourInfo.push({ t: t, x: t.x, y: t.y, s: s });
      });
    }

    /* ---- labels (greedy, collision-avoiding) ---- */
    layers.label.innerHTML = '';
    var hard = obstacles.concat(tourInfo.map(function (o) { return { x0: o.x - o.s * 1.15, y0: o.y - o.s * 1.15, x1: o.x + o.s * 1.15, y1: o.y + o.s * 1.15 }; }));
    hotInfo.forEach(function (o) { hard.push({ x0: o.x - o.rc * 1.5, y0: o.y - o.rc * 1.5, x1: o.x + o.rc * 1.5, y1: o.y + o.rc * 1.5 }); });
    var cands = [];
    hotInfo.forEach(function (o) {
      var minW = z < 1.3 ? 30 : 9;
      if (o.w >= minW) cands.push({ kind: 'hot', score: 55 + o.w, o: o, text: o.h.name, cls: 'lab-hot', fs: 12 * u, weight: 700 });
    });
    tourInfo.forEach(function (o) {
      var t = o.t;
      var show = t.priority === 1 || z >= 1.55 || (t.priority === 2 && z >= 1.18);
      if (show) cands.push({ kind: 'tour', score: t.priority === 1 ? 165 : t.priority === 2 ? 110 : 80, o: o, text: t.name.replace(/\s*\(.*?\)\s*/g, ' ').trim(), cls: 'lab-tour lab-' + t.type + (t.priority === 3 ? ' lab-minor' : ''), fs: (t.priority === 1 ? 11.4 : 10.6) * u, weight: 650 });
    });
    cands.sort(function (a, b) { return b.score - a.score; });
    var maxLabels = z < 1.3 ? 11 : z < 2 ? 26 : 40;
    var used = 0, usedNames = {};
    for (var c = 0; c < cands.length && used < maxLabels; c++) {
      var cd = cands[c], o = cd.o, fs = cd.fs, tw = cd.text.length * fs * 0.54, th = fs * 1.08;
      var nameKey = cd.text.toLowerCase();
      if (usedNames[nameKey]) continue; // a hotspot and a tourist spot with the same name share one label (e.g. Акапулько)
      var pad = cd.kind === 'hot' ? Math.max(o.rc * 1.4, 5 * u) + 3 * u : o.s + 3.2 * u;
      var tries = cd.kind === 'hot'
        ? [{ ax: o.x + pad, ay: o.y - th * 0.55, al: 'start' }, { ax: o.x - pad, ay: o.y - th * 0.55, al: 'end' }, { ax: o.x, ay: o.y - pad - th * 0.4, al: 'middle' }, { ax: o.x, ay: o.y + pad + th * 0.75, al: 'middle' }]
        : [{ ax: o.x + pad, ay: o.y - th * 0.5, al: 'start' }, { ax: o.x - pad, ay: o.y - th * 0.5, al: 'end' }, { ax: o.x, ay: o.y - o.s - 3.4 * u - th * 0.15, al: 'middle' }, { ax: o.x, ay: o.y + o.s + 3.4 * u + th * 0.86, al: 'middle' }];
      for (var k = 0; k < tries.length; k++) {
        var tr = tries[k];
        var x0 = tr.al === 'start' ? tr.ax : tr.al === 'end' ? tr.ax - tw : tr.ax - tw / 2;
        var box = { x0: x0, y0: tr.ay, x1: x0 + tw, y1: tr.ay + th };
        if (box.x0 < 5 || box.y0 < 10 || box.x1 > MAPW - 5 || box.y1 > MAPH - 4) continue; // inside the map frame
        if (stamp && rectsOverlap(box, stamp, 1)) continue;                             // clear of the year stamp
        var hit = false;
        for (var j = 0; j < hard.length; j++) { if (rectsOverlap(box, hard[j], 1.2)) { hit = true; break; } }
        if (hit) continue;
        var tEl = svgEl('text', { 'class': 'map-label ' + cd.cls, x: tr.ax.toFixed(2), y: (tr.ay + th * 0.8).toFixed(2), 'text-anchor': tr.al, 'font-size': fs.toFixed(2), 'font-weight': cd.weight, style: 'stroke-width:' + (2.9 * u).toFixed(2) + 'px' }, cd.text);
        layers.label.appendChild(tEl);
        hard.push(box); used++; usedNames[nameKey] = 1;
        break;
      }
    }

    if (tooltip && !tooltip.hidden) { /* tooltip content refreshed on next pointer move */ }
    updateStatus();
  }

  /* ---------- status, legend, stamp ---------- */
  function updateStatus() {
    var el = $('#mapStatus'); if (!el) return;
    var active = ['choro', 'hotspots', 'cartels', 'tourism'].filter(function (k) { return S.layers[k]; }).length;
    var parts = [S.metric === 'rate' ? 'ставка на 100 тыс.' : 'число убийств', 'слоёв: ' + active + '/4'];
    if (S.cartel) parts.push((S.layers.cartels ? 'фильтр: ' : 'фильтр скрыт: ') + S.cartel);
    el.textContent = parts.join(' · ');
  }

  function buildLegend() {
    var y = S.yearIdx, m = S.metric, sc = SCALES[m];
    var html = '<div class="lg-scale">';
    if (S.layers.choro) {
      html += '<div class="lg-title"><span>' + esc(sc.title) + '</span><span>' + YEARS[y] + '</span></div>';
      html += '<div class="lg-grad" style="background:linear-gradient(90deg,' + gradientStopsCss(m) + ')"></div>';
      html += '<div class="lg-ticks">' + sc.ticks.map(function (t, i) { return '<span style="left:' + (scalePos(m, t) * 100).toFixed(2) + '%">' + sc.tickLabels[i] + '</span>'; }).join('') + '</div>';
    } else {
      html += '<div class="lg-title"><span>Раскраска штатов выключена</span></div><div class="lg-off">Включите слой «Раскраска штатов», чтобы увидеть ставку или число убийств по цвету.</div>';
    }
    html += '</div><div class="lg-items">';
    var items = [];
    if (S.layers.hotspots) items.push('<span class="lg-item"><i class="lg-hot"></i>очаг насилия: размер — индекс 0–100</span>');
    if (S.layers.cartels) items.push('<span class="lg-item"><i class="lg-pill"></i>' + (S.cartel ? 'выбранный картель · точка — штат присутствия' : 'картель (уровень 3) · точки — другие группы') + '</span>');
    if (S.layers.tourism) {
      items.push('<span class="lg-item"><i class="lg-dia safe"></i>туризм: безопасно</span>');
      items.push('<span class="lg-item"><i class="lg-dia caution"></i>умеренный риск</span>');
      items.push('<span class="lg-item"><i class="lg-dia avoid"></i>высокий риск</span>');
    }
    html += items.join('') + '</div>';
    if (S.layers.tourism && S.yearIdx !== LAST) html += '<div class="lg-extra">Туристические метки — оценка 2025–2026, не зависят от выбранного года.</div>';
    $('#mapLegend').innerHTML = html;
  }

  /* ---------- year stamp ---------- */
  function updateStamp() {
    var y = S.yearIdx, year = YEARS[y];
    $('#stampYear').textContent = year;
    var note = year === 2026 ? 'янв–ноя · новая методология' : (S.metric === 'rate' ? fmtRate(D.national.rates[y]) + ' на 100 тыс.' : fmtInt(D.national.counts[y]) + ' убийств');
    $('#stampNote').textContent = note;
    var i25 = YEARS.indexOf(2025);
    $('#hero2025').textContent = fmtInt(D.national.counts[i25]);
    $('#hero2025sub').innerHTML = deltaSpan(pctChange(D.national.counts[i25], D.national.counts[i25 - 1])) + ' к ' + YEARS[i25 - 1] + ' · SESNSP';
    $('#hero2026').textContent = fmtInt(D.national.counts[LAST]);
  }

  /* ---------- timeline ---------- */
  function buildTimeline() {
    var bars = $('#tlBars'); bars.innerHTML = '';
    bars.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('.tl-bar') : null;
      if (!b) return;
      stopPlay();
      setYear(+b.dataset.idx);
    });
    var counts = D.national.counts, max = Math.max.apply(null, counts);
    YEARS.forEach(function (y, i) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'tl-bar' + (i === LAST ? ' is-partial' : '');
      b.dataset.idx = i; b.dataset.year = y;
      b.setAttribute('aria-label', y + ' год: ' + fmtInt(counts[i]) + ' убийств' + (i === LAST ? ', январь–ноябрь' : ''));
      b.title = y + ': ' + fmtInt(counts[i]) + ' убийств · ' + fmtRate(D.national.rates[i]) + ' на 100 тыс.';
      var f = document.createElement('span'); f.className = 'tl-bar-fill';
      f.style.setProperty('--h', Math.max(2, counts[i] / max * 100).toFixed(1) + '%');
      b.appendChild(f); bars.appendChild(b);
    });
    var ticks = $('#tlTicks'); ticks.innerHTML = '';
    YEARS.forEach(function (y) {
      var s = document.createElement('span');
      s.textContent = (y === 2000 || (y % 5 === 0 && y !== 2025) || y === 2026) ? y : '';
      ticks.appendChild(s);
    });
    $('#tlAxis').innerHTML = '<span>2000</span><span>2019 · пик: 29 499 убийств</span><span>2026 · янв–ноя</span>';
    var slider = $('#yearSlider');
    slider.max = String(LAST);
    slider.addEventListener('input', function () { stopPlay(); setYear(+slider.value); });
  }

  function updateTimelineUI() {
    var y = S.yearIdx, year = YEARS[y], era = eraOf(year), n = D.national;
    $('#tlYear').textContent = year;
    $('#tlEra').textContent = era.title;
    $('#tlCount').innerHTML = fmtInt(n.counts[y]) + ' убийств' + (year === 2026 ? ' <span style="color:var(--amber)">· янв–ноя</span>' : '');
    $('#tlRate').textContent = fmtRate(n.rates[y]) + ' на 100 тыс.' + (year === 2026 ? ' · аннуализировано' : '');
    $$('.tl-bar').forEach(function (b, i) { b.classList.toggle('is-active', i === y); b.setAttribute('aria-current', i === y ? 'true' : 'false'); });
    var slider = $('#yearSlider'); slider.value = String(y); slider.setAttribute('aria-valuetext', year + ' год');
  }

  /* ---------- side panel ---------- */
  function kpiTile(label, value, sub, valCls) {
    return '<div class="kpi-tile"><span class="kpi-label">' + esc(label) + '</span><strong class="kpi-value' + (valCls ? ' ' + valCls : '') + '">' + esc(value) + '</strong><span class="kpi-sub">' + (sub || '') + '</span></div>';
  }

  function updateSidePanel() {
    var y = S.yearIdx, year = YEARS[y], n = D.national, era = eraOf(year), narr = D.narrative.years[String(year)];
    var rl = ranked.rate[y], cl = ranked.count[y];
    var rateTop = rl.order[0], countTop = cl.order[0], rateMin = rl.order[rl.order.length - 1];
    var html = '';
    // 1. count
    var sub1;
    if (year === 2026) sub1 = 'неполный год · новая методология RNID';
    else if (y > 0) sub1 = deltaSpan(pctChange(n.counts[y], n.counts[y - 1])) + ' к ' + YEARS[y - 1];
    else sub1 = 'базовый год ряда';
    html += kpiTile('Убийств' + (year === 2026 ? ' · янв–ноя' : ''), fmtInt(n.counts[y]), sub1, year === 2026 ? 'is-alert' : '');
    // 2. rate
    var sub2;
    if (year === 2026) sub2 = 'аннуализировано ×12/11';
    else if (y > 0) sub2 = deltaSpan(n.rates[y] - n.rates[y - 1], { points: true }) + ' к ' + YEARS[y - 1];
    else sub2 = 'на 100 тыс. жителей';
    html += kpiTile('Ставка на 100 тыс.', fmtRate(n.rates[y]), sub2);
    // 3. leader by count
    html += '<div class="kpi-tile"><span class="kpi-label">Лидер по числу убийств</span><strong class="kpi-value kpi-name">' + esc(countTop.ru) + '</strong><span class="kpi-sub">' + fmtInt(countTop.counts[y]) + ' убийств · ' + fmtRate(countTop.rates[y]) + ' на 100 тыс.</span></div>';
    // 4. leader by rate
    html += '<div class="kpi-tile"><span class="kpi-label">Лидер по ставке</span><strong class="kpi-value kpi-name">' + esc(rateTop.ru) + '</strong><span class="kpi-sub">' + fmtRate(rateTop.rates[y]) + ' на 100 тыс. · ' + fmtInt(rateTop.counts[y]) + ' убийств</span></div>';
    // 5. lowest rate (wide)
    html += '<div class="kpi-tile kpi-wide"><span class="kpi-label">Мин. ставка</span><span class="kpi-sub">' + esc(rateMin.ru) + ' — ' + fmtRate(rateMin.rates[y]) + ' на 100 тыс.</span></div>';
    $('#kpiBlock').innerHTML = html;

    var eraIdx = D.narrative.eras.indexOf(era);
    $('#narrEra').textContent = 'Эпоха ' + (eraIdx + 1) + ' · ' + era.from + '–' + era.to;
    $('#narrTag').textContent = year === 2026 ? 'янв–ноя · новая методология' : 'SESNSP · ' + year;
    $('#narrTitle').textContent = narr.title;
    $('#narrText').textContent = narr.text;
    $('#narrEvents').innerHTML = narr.events.map(function (e) { return '<li>' + esc(e) + '</li>'; }).join('');
  }

  /* CJNG is the dominant group of 2026 in our model, so it leads the chip row and the card grid */
  function cartelsForDisplay() {
    if (!cartelById.CJNG) return cartels.slice();
    return [cartelById.CJNG].concat(cartels.filter(function (c) { return c.id !== 'CJNG'; }));
  }

  /* ---------- cartel chips ---------- */
  function buildChips() {
    var box = $('#cartelChips'); box.innerHTML = '';
    cartelsForDisplay().forEach(function (c) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'chip'; b.dataset.id = c.id;
      b.innerHTML = '<i class="chip-dot" style="background:' + c.color + '"></i><span>' + esc(c.abbr) + '</span><span class="chip-count"></span>';
      box.appendChild(b);
    });
    box.addEventListener('click', function (e) {
      var chip = e.target.closest('.chip'); if (!chip) return;
      toggleCartel(chip.dataset.id);
    });
    var clear = $('#clearCartel');
    if (clear) clear.addEventListener('click', function () { if (S.cartel) { S.cartel = null; updateChips(); refreshMap(); } });
  }

  function cartelCounts(year, id) {
    var yd = D.cartels.byYear[String(year)], n = 0, strong = 0;
    D.states.forEach(function (st) {
      var en = yd[st.code] || [];
      if (en.some(function (e) { return e[0] === id; })) n++;
      if (en.some(function (e) { return e[0] === id && e[1] === 3; })) strong++;
    });
    return { n: n, strong: strong };
  }

  function updateChips() {
    var year = YEARS[S.yearIdx];
    $$('#cartelChips .chip').forEach(function (chip) {
      var id = chip.dataset.id, c = cartelById[id], cc = cartelCounts(year, id);
      chip.querySelector('.chip-count').textContent = String(cc.n);
      chip.classList.toggle('is-active', S.cartel === id);
      chip.classList.toggle('is-off', cc.n === 0);
      chip.setAttribute('aria-pressed', S.cartel === id ? 'true' : 'false');
      chip.title = c.name + ' · ' + year + ': ' + cc.n + ' ' + plural(cc.n, 'штат', 'штата', 'штатов') + (cc.strong ? ', из них опорных: ' + cc.strong : '');
    });
    var clear = $('#clearCartel'); if (clear) clear.hidden = !S.cartel;
  }

  function toggleCartel(id) {
    S.cartel = S.cartel === id ? null : id;
    if (S.cartel && !S.layers.cartels) {
      S.layers.cartels = true;
      var cb = $('input[data-layer="cartels"]'); if (cb) cb.checked = true;
    }
    updateChips(); hideTooltip(); refreshMap();
    if (S.cartel) {
      var cc = cartelCounts(YEARS[S.yearIdx], S.cartel);
      if (cc.n === 0) toast(cartelById[S.cartel].abbr + ' в ' + YEARS[S.yearIdx] + ' году не отмечен ни в одном штате');
    }
  }

  function refreshMap() {
    renderChoropleth(); updateStateLabels(); renderOverlay(); buildLegend(); updateStamp();
  }

  function setYear(idx) {
    idx = clamp(Math.round(idx), 0, LAST);
    if (idx === S.yearIdx) return;
    S.yearIdx = idx;
    hideTooltip();
    updateTimelineUI(); updateSidePanel(); updateChips(); refreshMap();
    if (drawerOpen && S.selected) renderDrawer();
  }

  /* ---------- autoplay ---------- */
  function startPlay() {
    if (S.yearIdx >= LAST) setYear(0);
    S.playing = true;
    var btn = $('#playBtn'); btn.classList.add('is-playing'); btn.setAttribute('aria-pressed', 'true'); btn.setAttribute('aria-label', 'Пауза');
    clearInterval(playTimer);
    playTimer = setInterval(function () {
      if (S.yearIdx >= LAST) { stopPlay(); return; }
      setYear(S.yearIdx + 1);
      if (S.yearIdx >= LAST) stopPlay();
    }, 1050);
  }
  function stopPlay() {
    S.playing = false; clearInterval(playTimer); playTimer = null;
    var btn = $('#playBtn');
    if (btn) { btn.classList.remove('is-playing'); btn.setAttribute('aria-pressed', 'false'); btn.setAttribute('aria-label', 'Воспроизвести хронологию'); }
  }
  function togglePlay() { if (S.playing) stopPlay(); else startPlay(); }

  /* ---------- tooltip ---------- */
  function tooltipHTML(kind, id) {
    var y = S.yearIdx, year = YEARS[y];
    if (kind === 'state') {
      var st = stateByCode[id], ent = sortEntries(cartelEntries(year, id));
      var fill = S.layers.choro ? colorFor(S.metric, S.metric === 'rate' ? st.rates[y] : st.counts[y]) : '#3b4d62';
      var h = '<div class="tt-head"><i class="tt-swatch" style="background:' + fill + '"></i><strong>' + esc(st.ru) + '</strong><span class="tt-tag">' + year + '</span></div>';
      h += '<div class="tt-row"><span>Убийств</span><b>' + fmtInt(st.counts[y]) + (year === 2026 ? ' · янв–ноя' : '') + '</b></div>';
      h += '<div class="tt-row"><span>Ставка</span><b>' + fmtRate(st.rates[y]) + (year === 2026 ? ' · аннуал.' : '') + ' на 100 тыс.</b></div>';
      h += '<div class="tt-row"><span>Место в стране</span><b>#' + ranked.rate[y].rank[id] + ' по ставке · #' + ranked.count[y].rank[id] + ' по числу</b></div>';
      if (ent.length) h += '<div class="tt-chips">' + ent.map(function (e) { var c = cartelById[e[0]]; return '<span class="tt-chip"><i style="background:' + c.color + '"></i>' + esc(c.abbr) + ' · ' + e[1] + '</span>'; }).join('') + '</div>';
      else h += '<div class="tt-note">Присутствие картелей в этом году не отмечено.</div>';
      h += '<div class="tt-hint">Клик — подробности штата</div>';
      return h;
    }
    if (kind === 'hot') {
      var hot = hotById[id], w = hot.w[y];
      return '<div class="tt-head"><strong>' + esc(hot.name) + '</strong><span class="tt-tag">' + year + '</span></div>' +
        '<div class="tt-row"><span>Индекс очага</span><b>' + fmtRate(w) + ' / 100</b></div>' +
        '<div class="tt-row"><span>Штат</span><b>' + esc(stateByCode[hot.state].ru) + '</b></div>' +
        '<div class="tt-note">' + esc(hot.note) + '</div><div class="tt-hint">Экспертный индекс, не официальная статистика · клик — штат</div>';
    }
    if (kind === 'tour') {
      var t = tourById[id];
      return '<div class="tt-head"><strong>' + esc(t.name) + '</strong></div>' +
        '<div><span class="tt-badge ' + t.type + '">' + TOUR_LABEL[t.type] + '</span> <span class="tt-tag" style="display:inline">' + esc(t.region) + '</span></div>' +
        '<div class="tt-note" style="margin-top:6px">' + esc(t.note) + '</div><div class="tt-hint">Оценка 2025–2026 · клик — штат</div>';
    }
    if (kind === 'cartel') {
      var stc = stateByCode[id], entc = sortEntries(cartelEntries(year, id));
      var hh = '<div class="tt-head"><strong>' + esc(stc.ru) + '</strong><span class="tt-tag">' + year + '</span></div>';
      if (entc.length) hh += entc.map(function (e) { var c = cartelById[e[0]]; return '<div class="tt-row"><span><i class="tt-swatch" style="display:inline-block;margin-right:5px;background:' + c.color + '"></i>' + esc(c.abbr) + ' · ' + esc(c.name) + '</span><b>' + e[1] + '</b></div>'; }).join('');
      hh += '<div class="tt-note">Уровень: 3 — опорный, 2 — сильное присутствие, 1 — ячейки.</div><div class="tt-hint">Клик — подробности штата</div>';
      return hh;
    }
    return '';
  }

  function positionTooltip(clientX, clientY) {
    var wrap = $('#mapWrap'), wr = wrap.getBoundingClientRect();
    var tw = tooltip.offsetWidth, th = tooltip.offsetHeight;
    var x = clientX - wr.left + 16, y = clientY - wr.top + 16;
    if (x + tw > wr.width - 6) x = clientX - wr.left - tw - 14;
    if (y + th > wr.height - 6) y = clientY - wr.top - th - 12;
    x = clamp(x, 6, Math.max(6, wr.width - tw - 6)); y = clamp(y, 6, Math.max(6, wr.height - th - 6));
    tooltip.style.transform = 'translate(' + Math.round(x) + 'px,' + Math.round(y) + 'px)';
  }

  var hoverKey = null, hoverState = null;
  function setHoverState(code) {
    if (hoverState === code) return;
    if (hoverState && stateEls[hoverState]) stateEls[hoverState].classList.remove('is-hover');
    hoverState = code;
    if (code && stateEls[code]) stateEls[code].classList.add('is-hover');
  }
  function hideTooltip() { hoverKey = null; setHoverState(null); if (tooltip) tooltip.hidden = true; }
  function handleHover(e) {
    if (drag.active && drag.moved) return;
    var t = e.target && e.target.closest ? e.target.closest('[data-tip]') : null;
    if (!t || !svg.contains(t)) { hideTooltip(); return; }
    var kind = t.getAttribute('data-tip'), id = t.getAttribute('data-id');
    setHoverState(kind === 'state' || kind === 'cartel' ? id : null);
    var key = kind + ':' + id;
    if (key !== hoverKey) {
      hoverKey = key;
      tooltip.innerHTML = tooltipHTML(kind, id);
      tooltip.hidden = false;
    }
    positionTooltip(e.clientX, e.clientY);
  }

  /* ---------- zoom & pan ---------- */
  var drag = { active: false, moved: false, sx: 0, sy: 0, cx: 0, cy: 0, id: null };
  var suppressClick = false;

  function initMapInteractions() {
    svg.addEventListener('pointerdown', function (e) {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      drag.active = true; drag.moved = false; drag.sx = e.clientX; drag.sy = e.clientY; drag.cx = S.cx; drag.cy = S.cy; drag.id = e.pointerId;
    });
    svg.addEventListener('pointermove', function (e) {
      if (drag.active && e.pointerId === drag.id) {
        var dx = e.clientX - drag.sx, dy = e.clientY - drag.sy;
        if (!drag.moved && Math.hypot(dx, dy) > 5) {
          drag.moved = true;
          svg.classList.add('is-dragging'); $('#mapWrap').classList.add('is-dragging');
          try { svg.setPointerCapture(e.pointerId); } catch (err) { /* noop */ }
          hideTooltip();
        }
        if (drag.moved) {
          if (S.z <= 1) return;
          var r = svg.getBoundingClientRect();
          var kx = (MAPW / S.z) / r.width, ky = (MAPH / S.z) / r.height;
          S.cx = drag.cx - dx * kx; S.cy = drag.cy - dy * ky;
          clampView(); applyView();
          return;
        }
      }
      if (e.pointerType !== 'touch') handleHover(e);
    });
    function endDrag(e) {
      if (!drag.active) return;
      if (drag.id !== null && e && e.pointerId !== undefined && e.pointerId !== drag.id) return;
      if (drag.moved) { suppressClick = true; setTimeout(function () { suppressClick = false; }, 60); }
      drag.active = false; drag.moved = false;
      svg.classList.remove('is-dragging'); $('#mapWrap').classList.remove('is-dragging');
      try { if (svg.hasPointerCapture && svg.hasPointerCapture(drag.id)) svg.releasePointerCapture(drag.id); } catch (err) { /* noop */ }
    }
    svg.addEventListener('pointerup', endDrag);
    svg.addEventListener('pointercancel', endDrag);
    svg.addEventListener('pointerleave', function () { if (!drag.active) hideTooltip(); });

    svg.addEventListener('wheel', function (e) {
      e.preventDefault();
      var p = clientToMap(e.clientX, e.clientY);
      var unit = e.deltaMode === 1 ? 0.05 : e.deltaMode === 2 ? 0.5 : 0.0015;
      var factor = Math.exp(-e.deltaY * unit);
      zoomBy(clamp(factor, 0.6, 1.6), p.x, p.y);
      hideTooltip();
    }, { passive: false });

    svg.addEventListener('click', function (e) {
      if (suppressClick) { suppressClick = false; return; }
      var t = e.target && e.target.closest ? e.target.closest('[data-tip]') : null;
      if (!t) return;
      var kind = t.getAttribute('data-tip'), id = t.getAttribute('data-id');
      if (kind === 'state' || kind === 'cartel') openDrawer(id);
      else if (kind === 'hot') { var h = hotById[id]; if (h) openDrawer(h.state, { hot: id }); }
      else if (kind === 'tour') { var tr = tourById[id]; if (tr) openDrawer(tr.state, { tour: id }); }
    });
    svg.addEventListener('keydown', function (e) {
      if ((e.key === 'Enter' || e.key === ' ') && e.target && e.target.classList && e.target.classList.contains('state')) {
        e.preventDefault(); e.stopPropagation(); openDrawer(e.target.getAttribute('data-id'));
      }
    });

    $('#zoomIn').addEventListener('click', function () { zoomBy(1.45); });
    $('#zoomOut').addEventListener('click', function () { zoomBy(1 / 1.45); });
    $('#zoomReset').addEventListener('click', function () { setView(1, MAPW / 2, MAPH / 2); });
  }

  /* ---------- drawer ---------- */
  var drawer = $('#stateDrawer'), drawerInner = $('#drawerInner'), drawerBackdrop = $('#drawerBackdrop');
  var drawerOpen = false, drawerFocus = {}, lastFocus = null;

  function openDrawer(code, focus) {
    if (!stateByCode[code]) return;
    lastFocus = document.activeElement;
    S.selected = code; drawerFocus = focus || {}; drawerOpen = true;
    renderChoropleth();
    drawer.hidden = false; drawerBackdrop.hidden = false;
    drawer.setAttribute('aria-hidden', 'false');
    renderDrawer();
    var dbody = $('.drawer-body', drawer); if (dbody) dbody.scrollTop = 0;
    hideTooltip();
    requestAnimationFrame(function () {
      drawer.classList.add('is-open'); drawerBackdrop.classList.add('is-open');
    });
    document.body.classList.add('no-scroll');
    var closeBtn = $('[data-close-drawer]', drawer);
    if (closeBtn) closeBtn.focus({ preventScroll: true });
  }

  function closeDrawer() {
    if (!drawerOpen) return;
    drawerOpen = false; S.selected = null; drawerFocus = {};
    drawer.classList.remove('is-open'); drawerBackdrop.classList.remove('is-open');
    drawer.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('no-scroll');
    renderChoropleth();
    setTimeout(function () {
      if (!drawerOpen) { drawer.hidden = true; drawerBackdrop.hidden = true; }
    }, 380);
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus({ preventScroll: true }); } catch (e) { /* noop */ } }
  }

  function niceStep(raw) {
    var steps = [2, 5, 10, 20, 25, 50, 100];
    for (var i = 0; i < steps.length; i++) { if (steps[i] >= raw) return steps[i]; }
    return 100;
  }

  function buildStateChart(st) {
    var W = 430, H = 172, ml = 36, mr = 12, mt = 12, mb = 24;
    var iw = W - ml - mr, ih = H - mt - mb;
    var maxV = Math.max.apply(null, st.rates.concat(D.national.rates));
    var step = niceStep(maxV / 4), top = Math.ceil((maxV + step * 0.15) / step) * step;
    var x = function (i) { return ml + iw * i / LAST; };
    var yv = function (v) { return mt + ih * (1 - clamp(v / top, 0, 1)); };
    var parts = [];
    for (var t = 0; t <= top + 0.001; t += step) {
      parts.push('<line x1="' + ml + '" x2="' + (W - mr) + '" y1="' + yv(t).toFixed(1) + '" y2="' + yv(t).toFixed(1) + '" stroke="rgba(148,163,184,.14)" stroke-width="1"/>');
      parts.push('<text class="chart-tick" x="' + (ml - 6) + '" y="' + (yv(t) + 3).toFixed(1) + '" text-anchor="end">' + t + '</text>');
    }
    [2000, 2005, 2010, 2015, 2020, 2026].forEach(function (yr) {
      var i = yr - 2000;
      parts.push('<text class="chart-tick" x="' + x(i).toFixed(1) + '" y="' + (H - 6) + '" text-anchor="' + (i === 0 ? 'start' : i === LAST ? 'end' : 'middle') + '">' + yr + '</text>');
    });
    parts.push('<line x1="' + x(S.yearIdx).toFixed(1) + '" x2="' + x(S.yearIdx).toFixed(1) + '" y1="' + mt + '" y2="' + (mt + ih) + '" stroke="rgba(255,255,255,.3)" stroke-width="1" stroke-dasharray="2 3"/>');
    var pts = st.rates.map(function (v, i) { return x(i).toFixed(1) + ',' + yv(v).toFixed(1); });
    parts.push('<path d="M' + x(0).toFixed(1) + ',' + yv(0).toFixed(1) + ' L' + pts.join(' L') + ' L' + x(LAST).toFixed(1) + ',' + yv(0).toFixed(1) + ' Z" fill="rgba(255,106,61,.12)"/>');
    parts.push('<polyline points="' + pts.join(' ') + '" fill="none" stroke="#ff7a58" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>');
    var npts = D.national.rates.map(function (v, i) { return x(i).toFixed(1) + ',' + yv(v).toFixed(1); });
    parts.push('<polyline points="' + npts.join(' ') + '" fill="none" stroke="#9fb0c3" stroke-width="1.5" stroke-dasharray="4 4" stroke-linejoin="round"/>');
    parts.push('<circle cx="' + x(S.yearIdx).toFixed(1) + '" cy="' + yv(st.rates[S.yearIdx]).toFixed(1) + '" r="4.2" fill="#ff7a58" stroke="#0b131d" stroke-width="1.6"/>');
    parts.push('<circle cx="' + x(S.yearIdx).toFixed(1) + '" cy="' + yv(D.national.rates[S.yearIdx]).toFixed(1) + '" r="3.4" fill="#cbd5e1" stroke="#0b131d" stroke-width="1.4"/>');
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Ставка убийств в штате и по стране, 2000–2026">' + parts.join('') + '</svg>';
  }

  function renderDrawer() {
    var code = S.selected; if (!code) return;
    var st = stateByCode[code], y = S.yearIdx, year = YEARS[y], prevY = y > 0 ? YEARS[y - 1] : null;
    var allowYoY = year !== 2026 && prevY !== null;
    var dCount = allowYoY ? pctChange(st.counts[y], st.counts[y - 1]) : null;
    var dRate = allowYoY ? st.rates[y] - st.rates[y - 1] : null;
    var rateRank = ranked.rate[y].rank[code], countRank = ranked.count[y].rank[code];
    var h = '';

    h += '<div class="drawer-head"><div><p class="eyebrow">Штат · ' + (year === 2026 ? 'янв–ноя 2026' : year) + '</p><h2 id="drawerTitle">' + esc(st.ru) + '</h2>' +
      '<p class="drawer-sub">Код ' + code + ' · ' + (year === 2026 ? 'ставка аннуализирована ×12/11' : 'SESNSP, умышленные убийства') + '</p></div>' +
      '<div class="drawer-actions"><button class="icon-btn" type="button" data-zoom-state="' + code + '" aria-label="Приблизить штат на карте" title="Приблизить на карте">⌖</button>' +
      '<button class="icon-btn" type="button" data-close-drawer aria-label="Закрыть подробности" title="Закрыть (Esc)">×</button></div></div>';

    h += '<div class="drawer-body">';

    // stats
    h += '<div class="d-stats">';
    h += '<div class="d-stat"><span class="kpi-label">Ставка на 100 тыс.</span><strong class="kpi-value">' + fmtRate(st.rates[y]) + '</strong><span class="kpi-sub">' +
      (year === 2026 ? 'аннуализировано ×12/11' : (prevY ? deltaSpan(dRate, { points: true }) + ' к ' + prevY : 'на 100 тыс. жителей')) + '</span></div>';
    h += '<div class="d-stat"><span class="kpi-label">Убийств' + (year === 2026 ? ' · янв–ноя' : '') + '</span><strong class="kpi-value">' + fmtInt(st.counts[y]) + '</strong><span class="kpi-sub">' +
      (year === 2026 ? 'неполный год' : (prevY ? deltaSpan(dCount) + ' к ' + prevY : 'базовый год ряда')) + '</span></div>';
    h += '<div class="d-stat"><span class="kpi-label">Место по ставке</span><strong class="kpi-value">#' + rateRank + '</strong><span class="kpi-sub">из 32 штатов' + (rateRank === 1 ? ' · максимум в стране' : rateRank === 32 ? ' · минимум в стране' : '') + '</span></div>';
    h += '<div class="d-stat"><span class="kpi-label">Место по числу</span><strong class="kpi-value">#' + countRank + '</strong><span class="kpi-sub">из 32 штатов' + (countRank === 1 ? ' · больше всех в стране' : countRank === 32 ? ' · меньше всех в стране' : '') + '</span></div>';
    h += '</div>';
    if (year === 2026) h += '<p class="d-note">Годовое изменение не рассчитывается: доступны данные за январь–ноябрь по новой методологии RNID. Абсолютное число случаев неполное, ставка аннуализирована (×12/11).</p>';
    else if (year === 2000) h += '<p class="d-note">2000 год — начало ряда, сравнение с предыдущим годом недоступно. Население — проекции CONAPO.</p>';

    // chart
    h += '<section class="d-sec"><div class="d-sec-head"><h3 class="d-sec-title">Ставка убийств по годам</h3><span class="d-sec-sub">на 100 тыс. жителей · 2000–2026</span></div>' +
      '<div class="chart-wrap">' + buildStateChart(st) + '<div class="chart-legend"><span><i class="cl-line"></i>' + esc(st.ru) + '</span><span><i class="cl-line nat"></i>Мексика в целом</span></div></div></section>';

    // cartels
    var ent = sortEntries(cartelEntries(year, code));
    h += '<section class="d-sec"><div class="d-sec-head"><h3 class="d-sec-title">Картели в ' + year + ' году</h3><span class="d-sec-sub">3 — опорный штат · 2 — сильное присутствие / борьба · 1 — ячейки</span></div>';
    if (ent.length) {
      ent.forEach(function (e) {
        var c = cartelById[e[0]];
        h += '<div class="d-cartel" style="--cc:' + c.color + '"><div class="d-cartel-head"><i class="d-swatch" style="background:' + c.color + '"></i><span class="d-cartel-name">' + esc(c.abbr) + ' · ' + esc(c.name) + '</span><span class="d-level-tag">уровень ' + e[1] + '</span></div>' +
          '<div class="d-level-bar">' + [1, 2, 3].map(function (l) { return '<i class="' + (l <= e[1] ? 'on' : '') + '"></i>'; }).join('') + '<span>' + LEVEL_TEXT[e[1]] + '</span></div></div>';
      });
    } else {
      h += '<div class="d-empty">В ' + year + ' году открытые источники не фиксируют устойчивого присутствия картелей на территории штата. Это не значит, что групп там нет: малые ячейки могли не попасть в сводку.</div>';
    }
    h += '</section>';

    // hotspots
    var hots = D.hotspots.filter(function (x) { return x.state === code; }).sort(function (a, b) { return b.w[y] - a.w[y]; });
    var hotsShown = hots.filter(function (x) { return x.w[y] >= 6; });
    h += '<section class="d-sec"><div class="d-sec-head"><h3 class="d-sec-title">Очаги насилия</h3><span class="d-sec-sub">экспертный индекс 0–100, не официальная статистика</span></div>';
    if (hotsShown.length) {
      hotsShown.forEach(function (x) {
        h += '<div class="d-hot' + (drawerFocus.hot === x.id ? ' is-focus' : '') + '"><div class="d-hot-top"><strong>' + esc(x.name) + '</strong><span>' + fmtRate(x.w[y]) + ' / 100</span></div>' +
          '<div class="d-hot-bar"><span class="d-hot-fill" style="width:' + Math.min(100, x.w[y]).toFixed(1) + '%"></span></div><p>' + esc(x.note) + '</p></div>';
      });
    } else if (hots.length) {
      h += '<div class="d-empty">В ' + year + ' году интенсивность очагов этого штата в нашей модели ниже порога отображения на карте (6 из 100).</div>';
    } else {
      h += '<div class="d-empty">В нашей модели для этого штата отдельные городские очаги не выделялись — смотрите ставку убийств по штату в целом.</div>';
    }
    h += '</section>';

    // tourists
    var tours = D.tourists.filter(function (t) { return t.state === code; });
    h += '<section class="d-sec"><div class="d-sec-head"><h3 class="d-sec-title">Туристические места</h3><span class="d-sec-sub">оценка на 2025–2026, не зависит от года</span></div>';
    if (tours.length) {
      tours.forEach(function (t) {
        h += '<div class="d-tour' + (drawerFocus.tour === t.id ? ' is-focus' : '') + '"><div class="d-tour-top"><span class="tr-badge ' + t.type + '">' + TOUR_LABEL[t.type] + '</span><strong>' + esc(t.name) + '</strong></div>' +
          '<p>' + esc(t.note) + '</p><p class="d-tip"><b>Совет:</b> ' + esc(t.tip) + '</p></div>';
      });
    } else {
      h += '<div class="d-empty">Направлений из нашей туристической подборки в этом штате нет. Оценки сделаны только для популярных у путешественников мест.</div>';
    }
    h += '</section>';

    h += '<p class="d-note">Данные: SESNSP (умышленные убийства), CONAPO (население), открытые источники по картелям и безопасности. Срез — 22.12.2026. <button class="inline-link" type="button" data-open="method">Методология →</button></p>';
    h += '</div>';

    drawerInner.innerHTML = h;
    var gear = $('[data-zoom-state]', drawer);
    if (gear) gear.addEventListener('click', function () { closeDrawer(); focusStateOnMap(code, 2.6); scrollToAtlas(true); toast('Карта приближена: ' + st.ru); });
  }

  /* ---------- scroll / toast helpers ---------- */
  function prefersReduced() { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
  function scrollToAtlas(instant) {
    var el = $('#atlas'); if (!el) return;
    el.scrollIntoView({ behavior: (instant || prefersReduced()) ? 'auto' : 'smooth', block: 'start' });
  }

  /* ---------- chronicle: overall summary ---------- */
  function buildSummary() {
    var n = D.national, i25 = YEARS.indexOf(2025), i26 = LAST;
    var peakIdx = 0; for (var i = 1; i < n.counts.length; i++) { if (n.counts[i] > n.counts[peakIdx]) peakIdx = i; }
    var peakYear = YEARS[peakIdx], peakVal = n.counts[peakIdx];
    var c25 = n.counts[i25], c00 = n.counts[0];
    var r25 = ranked.rate[i25], k25 = ranked.count[i25];
    var topR = r25.order[0], minR = r25.order[r25.order.length - 1];
    var ratio = Math.round(topR.rates[i25] / minR.rates[i25]);
    var sumTop = function (order, k) { return order.slice(0, k).reduce(function (s, st) { return s + st.counts[i25]; }, 0); };
    var top5 = Math.round(sumTop(k25.order, 5) / c25 * 100), top10 = Math.round(sumTop(k25.order, 10) / c25 * 100);
    var dropPeak = Math.abs(pctChange(c25, peakVal)), vs2000 = pctChange(c25, c00);
    var r26 = ranked.rate[i26].order, k26 = ranked.count[i26].order;

    function hotTop(year, k) {
      var yi = YEARS.indexOf(year);
      return D.hotspots.slice().sort(function (a, b) { return b.w[yi] - a.w[yi]; }).slice(0, k).map(function (h) { return h.name; });
    }
    var h26 = hotTop(2026, 3), h25 = hotTop(2025, 2), h18 = hotTop(2018, 3), h10 = hotTop(2010, 1)[0];

    var strong26 = {};
    D.states.forEach(function (st) {
      cartelEntries(2026, st.code).forEach(function (e) { if (e[1] === 3) strong26[e[0]] = (strong26[e[0]] || 0) + 1; });
    });
    var byStrong = cartels.slice().sort(function (a, b) { return (strong26[b.id] || 0) - (strong26[a.id] || 0) || a.order - b.order; });
    var leadC = byStrong[0], secondC = byStrong[1];
    var activeN = cartels.filter(function (c) { return c.to >= 2026; }).length;

    var tc = { safe: 0, caution: 0, avoid: 0 };
    D.tourists.forEach(function (t) { tc[t.type]++; });
    var avoidNames = D.tourists.filter(function (t) { return t.type === 'avoid'; }).map(function (t) { return t.name; }).join(', ');

    var stats = [
      { v: fmtInt(peakVal), l: 'убийств — рекорд ' + peakYear + ' года', cls: ' is-hot' },
      { v: '−' + fmt1(dropPeak) + '%', l: 'снижение с пика к 2025 году: ' + fmtInt(peakVal) + ' → ' + fmtInt(c25), cls: ' is-cool' },
      { v: ratio + '×', l: 'разрыв ставок в 2025 году: ' + esc(topR.ru) + ' — ' + fmtRate(topR.rates[i25]) + ', ' + esc(minR.ru) + ' — ' + fmtRate(minR.rates[i25]), cls: '' },
      { v: top5 + '%', l: 'всех убийств 2025 года приходится на пять штатов', cls: '' }
    ];
    var statsHtml = stats.map(function (s) {
      return '<div class="sum-stat' + s.cls + '"><strong>' + s.v + '</strong><span>' + s.l + '</span></div>';
    }).join('');

    var points = [
      {
        h: 'Пик пройден, но цена войны остаётся высокой',
        p: 'В ' + peakYear + ' году в Мексике убили <b>' + fmtInt(peakVal) + '</b> человек — рекорд за 27 лет. К 2025-му число убийств снизилось до <b>' + fmtInt(c25) + '</b> (−' + fmt1(dropPeak) + '% к пику), однако это на <b>' + fmt1(vs2000) + '% больше, чем в 2000-м</b>, и примерно уровень 2016 года.'
      },
      {
        h: 'Насилие сжато в несколько штатов',
        p: 'Пять штатов дают <b>' + top5 + '%</b> всех убийств 2025 года, десять — <b>' + top10 + '%</b>. Разрыв в ставке между ' + esc(topR.ru) + ' (' + fmtRate(topR.rates[i25]) + ' на 100 тыс.) и ' + esc(minR.ru) + ' (' + fmtRate(minR.rates[i25]) + ') — <b>' + ratio + ' раз</b>. В январе–ноябре 2026-го по ставке впереди ' + esc(r26[0].ru) + ', ' + esc(r26[1].ru) + ' и ' + esc(r26[2].ru) + ', по числу убийств — ' + esc(k26[0].ru) + '.'
      },
      {
        h: 'Эпицентры кочуют по стране',
        p: 'В 2010 году главным очагом насилия был ' + esc(h10) + ' (индекс 100), в 2018-м — ' + h18.map(esc).join(', ') + ', в 2025-м — ' + h25.map(esc).join(' и ') + '. В 2026-м на первое место вышел ' + esc(h26[0]) + ', за ним — ' + esc(h26[1]) + ' и ' + esc(h26[2]) + ': насилие следует за переделом рынков, а не за границами штатов.'
      },
      {
        h: 'Картели не исчезли — они дробятся',
        p: 'Из ' + cartels.length + ' ключевых групп нашей выборки <b>' + activeN + '</b> действуют до сих пор. ' + esc(leadC.abbr) + ' — самая разветвлённая: по нашей оценке, <b>' + (strong26[leadC.id] || 0) + ' опорных ' + plural(strong26[leadC.id] || 0, 'штат', 'штата', 'штатов') + '</b> из 32. У ' + esc(secondC.abbr) + ' после раскола «Чапитос» и «Майо» — ' + (strong26[secondC.id] || 0) + ' ' + plural(strong26[secondC.id] || 0, 'опорный штат', 'опорных штата', 'опорных штатов') + ' (Синалоа, Дуранго, Сонора). Остальные — осколки прежних империй: CDG, CDN, CU, CSRL, «Лос Рохос», «Геррерос Унидос».'
      },
      {
        h: 'Безопасность — вопрос географии, а не только времени',
        p: '<b>' + tc.safe + ' из ' + D.tourists.length + '</b> мест туристической подборки отнесены к относительно безопасным: Юкатан, юг Кинтана-Роо, Кампече, Оахака, Керетаро, Мехико, Пуэрто-Вальярта. Ещё <b>' + tc.caution + '</b> — зона умеренного риска: Канкун, Тулум, Плайя-дель-Кармен, Лос-Кабос, Масатлан, Гуанахуато. В «красной» зоне — ' + esc(avoidNames) + '.'
      },
      {
        h: 'Цифрам нужна осторожность',
        p: 'В 2025 году INEGI насчитал <b>29 488</b> убийств по свидетельствам о смерти — на 21,2% больше, чем 24 348 убийств и фемицидов у SESNSP. В 2026-м действует новая методология RNID, а данные неполные. Параллельно вымогательство достигло 11-летнего максимума: насилие всё чаще не заканчивается убийством, а превращается в «налог» на бизнес.'
      }
    ];
    var pointsHtml = points.map(function (pt, idx) {
      return '<li><span class="sum-n">0' + (idx + 1) + '</span><div><h4>' + pt.h + '</h4><p>' + pt.p + '</p></div></li>';
    }).join('');

    var rows = r25.order.slice(0, 6).map(function (st) {
      return '<div class="sum-row"><span class="sum-row-name">' + esc(st.ru) + '</span><span class="sum-row-bar"><i style="width:' + Math.max(4, st.rates[i25] / topR.rates[i25] * 100).toFixed(1) + '%"></i></span><span class="sum-row-val">' + fmtRate(st.rates[i25]) + '</span></div>';
    }).join('');

    $('#summaryBlock').innerHTML =
      '<div class="sum-top">' +
        '<div class="sum-intro"><span class="sum-kicker">Общая сводка</span>' +
          '<h3>Война с картелями стала тише, но не закончилась</h3>' +
          '<p>С 2019 года число убийств в Мексике снизилось почти на треть, и 2025-й стал самым спокойным годом с середины 2010-х. Но насилие никуда не ушло: оно сконцентрировано в нескольких штатах, следует за переделом рынков и всё чаще принимает форму вымогательства, а не убийства.</p>' +
        '</div>' +
        '<div class="sum-stats">' + statsHtml + '</div>' +
      '</div>' +
      '<div class="sum-body">' +
        '<ol class="sum-points">' + pointsHtml + '</ol>' +
        '<aside class="sum-rank" aria-label="Шесть штатов с самой высокой ставкой убийств в 2025 году">' +
          '<div class="sum-rank-head"><h4>Портрет 2025 года</h4><span>ставка на 100 тыс.</span></div>' +
          '<p class="sum-rank-sub">Шесть штатов с самой высокой ставкой убийств</p>' +
          '<div class="sum-rows">' + rows + '</div>' +
          '<p class="sum-rank-foot">Минимум — <b>' + esc(minR.ru) + '</b>: ' + fmtRate(minR.rates[i25]) + ' на 100 тыс. и ' + fmtInt(minR.counts[i25]) + ' ' + plural(minR.counts[i25], 'убийство', 'убийства', 'убийств') + ' за год. В январе–ноябре 2026-го по ставке впереди снова ' + esc(r26[0].ru) + ' и ' + esc(r26[1].ru) + ', а по числу убийств — ' + esc(k26[0].ru) + '.</p>' +
        '</aside>' +
      '</div>';
  }

  /* ---------- chronicle: year-by-year timeline ---------- */
  function buildChronology() {
    var jump = $('#chronJump'), list = $('#chronList');
    jump.innerHTML = ''; list.innerHTML = '';
    D.narrative.eras.forEach(function (era, ei) {
      var color = ERA_COLORS[ei % ERA_COLORS.length];
      var jb = document.createElement('button');
      jb.type = 'button'; jb.className = 'chron-jump-btn'; jb.style.setProperty('--era-c', color);
      jb.innerHTML = '<i></i>' + era.from + '–' + String(era.to).slice(2);
      jb.setAttribute('aria-label', 'Перейти к эпохе «' + era.title + '»');
      jb.addEventListener('click', function () {
        var g = $('#ce' + ei);
        if (g) g.scrollIntoView({ behavior: prefersReduced() ? 'auto' : 'smooth', block: 'start' });
      });
      jump.appendChild(jb);

      var cards = YEARS.filter(function (y) { return y >= era.from && y <= era.to; }).map(function (y) {
        var narr = D.narrative.years[String(y)];
        return '<article class="chron-card">' +
          '<button class="ch-year" type="button" data-chron-year="' + y + '" aria-label="Открыть ' + y + ' год на карте">' + y + '</button>' +
          '<span class="ch-go" aria-hidden="true">на карте →</span>' +
          '<h4 class="ch-title">' + esc(narr.title) + '</h4>' +
          '<p class="ch-text">' + esc(narr.text) + '</p>' +
          '<ul class="ch-events">' + narr.events.map(function (e) { return '<li>' + esc(e) + '</li>'; }).join('') + '</ul>' +
          '</article>';
      }).join('');
      var group = document.createElement('section');
      group.className = 'chron-era'; group.id = 'ce' + ei; group.style.setProperty('--era-c', color);
      group.innerHTML = '<div class="ce-head"><span class="ce-num">ЭПОХА 0' + (ei + 1) + '</span><h4 class="ce-title">' + esc(era.title) + '</h4><span class="ce-years">' + era.from + '–' + era.to + '</span></div><div class="ce-cards">' + cards + '</div>';
      list.appendChild(group);
    });
    list.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-chron-year]') : null;
      if (!b) return;
      openChronYear(+b.getAttribute('data-chron-year'));
    });
  }
  function openChronYear(year) {
    var idx = YEARS.indexOf(year);
    if (idx < 0) return;
    stopPlay();
    setYear(idx);
    scrollToAtlas();
    toast('Хроника: на карте открыт ' + year + ' год');
  }

  /* ---------- chronicle cards ---------- */
  var ERA_COLORS = ['#ffb347', '#ff5a36', '#b197fc', '#ff8a5b', '#5eead4'];
  function buildEras() {
    var grid = $('#eraGrid'); grid.innerHTML = '';
    D.narrative.eras.forEach(function (era, i) {
      var ys = YEARS.indexOf(era.from), ye = YEARS.indexOf(era.to);
      var slice = D.national.counts.slice(ys, ye + 1);
      var mx = Math.max.apply(null, slice);
      var bars = slice.map(function (v, k) { return '<i class="' + (k === slice.length - 1 ? 'is-last' : '') + '" style="height:' + Math.max(4, v / mx * 100).toFixed(1) + '%"></i>'; }).join('');
      var c0 = D.national.counts[ys], c1 = D.national.counts[ye];
      var stat;
      if (era.to === 2026) {
        stat = '<b>' + fmtInt(c0) + '</b> в 2024 → <b>' + fmtInt(c1) + '</b> за янв–ноя 2026';
      } else {
        stat = '<b>' + fmtInt(c0) + '</b> → <b>' + fmtInt(c1) + '</b> убийств ' + deltaSpan(pctChange(c1, c0));
      }
      var art = document.createElement('article');
      art.className = 'era-card';
      art.style.setProperty('--era-c', ERA_COLORS[i % ERA_COLORS.length]);
      art.innerHTML = '<div class="era-top"><span class="era-num">ЭПОХА 0' + (i + 1) + '</span><span class="era-years">' + era.from + '–' + era.to + '</span></div>' +
        '<h3>' + esc(era.title) + '</h3><p class="era-tag">' + esc(era.tagline) + '</p>' +
        '<p class="era-text">' + esc(era.summary) + '</p>' +
        '<div class="era-spark" aria-hidden="true">' + bars + '</div>' +
        '<div class="era-foot"><span class="era-stat">' + stat + '</span>' +
        '<button class="era-btn" type="button">Открыть ' + era.from + ' год →</button></div>';
      art.addEventListener('click', function () { openEra(era); });
      grid.appendChild(art);
    });
  }
  function openEra(era) {
    stopPlay();
    setYear(YEARS.indexOf(era.from));
    scrollToAtlas();
    toast('Эпоха «' + era.title + '»: на карте открыт ' + era.from + ' год');
  }

  /* ---------- cartel cards ---------- */
  function buildCartelCards() {
    var grid = $('#cartelGrid'); grid.innerHTML = '';
    var maxPresence = 0;
    cartels.forEach(function (c) { D.cartels.presence[c.id].forEach(function (v) { if (v > maxPresence) maxPresence = v; }); });
    cartelsForDisplay().forEach(function (c) {
      var pres = D.cartels.presence[c.id], mx = Math.max.apply(null, pres);
      var active = c.to >= YEARS[LAST];
      var isLead = c.id === 'CJNG';
      var bars = pres.map(function (v, i) {
        return '<i class="' + (v === mx && mx > 0 ? 'is-peak' : '') + '" style="height:' + (v / maxPresence * 100).toFixed(1) + '%" title="' + YEARS[i] + ': ' + v + ' ' + plural(v, 'штат', 'штата', 'штатов') + '"></i>';
      }).join('');
      var art = document.createElement('article');
      art.className = 'cartel-card' + (isLead ? ' is-lead' : ''); art.style.setProperty('--cc', c.color);
      art.setAttribute('data-cartel', c.id);
      art.innerHTML = '<div class="cc-head"><span class="cc-badge">' + esc(c.abbr) + '</span><span class="cc-head-right">' +
        (isLead ? '<span class="cc-lead" title="Больше всего опорных штатов в нашей оценке на 2026 год">№ 1 в 2026</span>' : '') +
        '<span class="cc-status' + (active ? ' is-active' : '') + '">' + (active ? 'действует' : 'прекратил существование') + ' · ' + c.from + '–' + c.to + '</span></span></div>' +
        '<h3>' + esc(c.name) + '</h3><p class="cc-full">' + esc(c.full) + '</p>' +
        '<p class="cc-summary">' + esc(c.summary) + '</p>' +
        '<dl class="cc-meta"><div class="cc-meta-row"><dt>Лидеры</dt><dd>' + esc(c.leaders) + '</dd></div><div class="cc-meta-row"><dt>Районы</dt><dd>' + esc(c.areas) + '</dd></div></dl>' +
        '<div class="cc-spark" aria-hidden="true">' + bars + '</div>' +
        '<div class="cc-foot"><span class="cc-stats">присутствие в 2026: <b>' + c.presence2026 + '</b> ' + plural(c.presence2026, 'штат', 'штата', 'штатов') + ' · опорных: <b>' + c.strong2026 + '</b><br>пик влияния: <b>' + c.peakYear + '</b> · шкала 2000–2026</span>' +
        '<button class="cc-btn" type="button" data-cartel-map="' + c.id + '">Показать на карте →</button></div>';
      grid.appendChild(art);
    });
    grid.addEventListener('click', function (e) {
      var b = e.target.closest('[data-cartel-map]'); if (!b) return;
      showCartelOnMap(b.getAttribute('data-cartel-map'));
    });
  }
  function showCartelOnMap(id) {
    var c = cartelById[id]; if (!c) return;
    stopPlay();
    S.layers.cartels = true;
    var cb = $('input[data-layer="cartels"]'); if (cb) cb.checked = true;
    S.cartel = id;
    setYear(YEARS.indexOf(c.peakYear));
    updateChips(); hideTooltip(); refreshMap();
    scrollToAtlas();
    var cc = cartelCounts(c.peakYear, id);
    toast(c.abbr + ': пик влияния — ' + c.peakYear + ' год, ' + cc.n + ' ' + plural(cc.n, 'штат', 'штата', 'штатов') + (cc.strong ? ', опорных: ' + cc.strong : ''));
  }

  /* ---------- travel section ---------- */
  var TRAVEL_DEFS = [['all', 'Все места', null], ['safe', 'Относительно безопасно', 'safe'], ['caution', 'Умеренный риск', 'caution'], ['avoid', 'Высокий риск', 'avoid']];
  var TOUR_ORDER = { safe: 0, caution: 1, avoid: 2 };
  function buildTravel() {
    var tabs = $('#travelTabs');
    tabs.innerHTML = TRAVEL_DEFS.map(function (d) {
      var n = d[2] ? D.tourists.filter(function (t) { return t.type === d[2]; }).length : D.tourists.length;
      return '<button class="tt-tab' + (d[0] === 'all' ? ' is-active' : '') + '" type="button" role="tab" aria-selected="' + (d[0] === 'all') + '" data-tfilter="' + d[0] + '">' + d[1] + ' <span class="tt-n">' + n + '</span></button>';
    }).join('');
    tabs.addEventListener('click', function (e) {
      var b = e.target.closest('.tt-tab'); if (!b) return;
      S.travelFilter = b.getAttribute('data-tfilter');
      $$('.tt-tab', tabs).forEach(function (x) { var on = x === b; x.classList.toggle('is-active', on); x.setAttribute('aria-selected', on ? 'true' : 'false'); });
      renderTravelGrid();
    });
    renderTravelGrid();
  }
  function renderTravelGrid() {
    var list = D.tourists.slice().sort(function (a, b) {
      return TOUR_ORDER[a.type] - TOUR_ORDER[b.type] || a.priority - b.priority || a.name.localeCompare(b.name, 'ru');
    });
    if (S.travelFilter !== 'all') list = list.filter(function (t) { return t.type === S.travelFilter; });
    var grid = $('#travelGrid');
    if (!list.length) { grid.innerHTML = '<div class="tr-empty">В этой категории пока нет мест.</div>'; return; }
    grid.innerHTML = list.map(function (t) {
      var st = stateByCode[t.state];
      return '<article class="tr-card" data-type="' + t.type + '"><div class="tr-head"><span class="tr-badge ' + t.type + '">' + TOUR_LABEL[t.type] + '</span><span class="tr-region">' + esc(t.region) + '</span></div>' +
        '<h3>' + esc(t.name) + '</h3><p class="tr-state">Штат: ' + esc(st.ru) + ' · ставка ' + fmtRate(st.rates[LAST]) + ' на 100 тыс. (янв–ноя 2026, аннуал.)</p>' +
        '<p class="tr-note">' + esc(t.note) + '</p>' +
        '<div class="tr-tip"><b>Совет</b>' + esc(t.tip) + '</div>' +
        '<div class="tr-foot"><span class="tr-prio">' + (t.priority === 1 ? '★ ключевое направление' : t.priority === 2 ? 'популярное направление' : 'дополнительное направление') + '</span>' +
        '<button class="tr-btn" type="button" data-tour-map="' + t.id + '">Показать на карте →</button></div></article>';
    }).join('');
    grid.onclick = function (e) {
      var b = e.target.closest('[data-tour-map]'); if (!b) return;
      showTouristOnMap(b.getAttribute('data-tour-map'));
    };
  }
  var tourOpenTimer = null;
  function showTouristOnMap(id) {
    var t = tourById[id]; if (!t) return;
    stopPlay();
    S.layers.tourism = true;
    var cb = $('input[data-layer="tourism"]'); if (cb) cb.checked = true;
    if (S.cartel) { S.cartel = null; }
    setYear(LAST);
    updateChips(); hideTooltip(); refreshMap();
    focusStateOnMap(t.state, 2.2);
    scrollToAtlas(true);
    clearTimeout(tourOpenTimer);
    tourOpenTimer = setTimeout(function () { openDrawer(t.state, { tour: id }); }, prefersReduced() ? 0 : 380);
    toast(t.name + ': метка на карте выделена, оценка 2025–2026');
  }

  /* ---------- method modal ---------- */
  var modal = $('#methodModal'), modalOpen = false, lastFocusModal = null;
  function buildMethod() {
    var h = '<div class="m-block"><h3>Как устроен атлас</h3><ul class="m-list">' + D.narrative.methodology.map(function (p) { return '<li>' + esc(p) + '</li>'; }).join('') + '</ul></div>';
    h += '<div class="m-block"><h3>Два предупреждения</h3><div class="m-callout">' + esc(D.meta.hotspotNote) + '</div><div class="m-callout" style="margin-top:8px">' + esc(D.meta.touristNote) + '</div></div>';
    h += '<div class="m-block"><h3>Источники</h3>';
    D.narrative.sources.forEach(function (g) {
      h += '<div class="src-group"><h4>' + esc(g.group) + '</h4><ul class="src-list">' + g.items.map(function (it) {
        return '<li>' + (it.url ? '<a href="' + esc(it.url) + '" target="_blank" rel="noopener noreferrer">' + esc(it.label) + '</a>' : esc(it.label)) + '</li>';
      }).join('') + '</ul></div>';
    });
    h += '</div><p class="d-note">Атлас работает офлайн: все данные, стили и скрипты встроены в один HTML-файл, внешние картографические тайлы и шрифты не загружаются. Срез данных и текстов — 22 декабря 2026 года.</p>';
    $('#methodBody').innerHTML = h;
  }
  function openMethod() {
    if (modalOpen) return;
    modalOpen = true; lastFocusModal = document.activeElement;
    hideTooltip();
    modal.hidden = false; document.body.classList.add('no-scroll');
    var c = $('.modal-close', modal); if (c) c.focus({ preventScroll: true });
  }
  function closeMethod() {
    if (!modalOpen) return;
    modalOpen = false; modal.hidden = true;
    if (!drawerOpen) document.body.classList.remove('no-scroll');
    if (lastFocusModal && lastFocusModal.focus) { try { lastFocusModal.focus({ preventScroll: true }); } catch (e) { /* noop */ } }
  }

  /* ---------- keyboard ---------- */
  function onKey(e) {
    if (e.key === 'Escape') {
      if (modalOpen) { closeMethod(); return; }
      if (drawerOpen) { closeDrawer(); return; }
      hideTooltip(); return;
    }
    if (modalOpen) {
      if (e.key === 'Tab') {
        var f = $$('button, a[href], input, [tabindex]:not([tabindex="-1"])', modal).filter(function (el) { return el.offsetParent !== null; });
        if (f.length) {
          var first = f[0], last = f[f.length - 1];
          if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
          else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
        }
      }
      return;
    }
    var t = e.target, tag = t && t.tagName ? t.tagName.toLowerCase() : '';
    if (tag === 'input' || tag === 'textarea' || tag === 'select' || (t && t.isContentEditable)) return;
    if (drawerOpen) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); stopPlay(); setYear(S.yearIdx - 1); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); stopPlay(); setYear(S.yearIdx + 1); }
    else if (e.key === ' ' || e.code === 'Space') {
      if (tag === 'button' || tag === 'a' || tag === 'summary') return;
      e.preventDefault(); togglePlay();
    } else if (e.key === 'Home') { e.preventDefault(); stopPlay(); setYear(0); }
    else if (e.key === 'End') { e.preventDefault(); stopPlay(); setYear(LAST); }
  }

  /* ---------- init ---------- */
  function init() {
    drawer.hidden = true; drawerBackdrop.hidden = true; modal.hidden = true;
    buildBaseMap();
    buildTimeline();
    buildChips();
    buildMethod();
    buildSummary();
    buildEras();
    buildChronology();
    buildCartelCards();
    buildTravel();
    initMapInteractions();

    $('#playBtn').addEventListener('click', togglePlay);

    $$('.ms-btn').forEach(function (b) {
      b.addEventListener('click', function () {
        var m = b.getAttribute('data-metric'); if (m === S.metric) return;
        S.metric = m;
        $$('.ms-btn').forEach(function (x) { var on = x === b; x.classList.toggle('is-active', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); });
        hideTooltip(); refreshMap();
      });
    });

    $$('input[data-layer]').forEach(function (cb) {
      cb.addEventListener('change', function () {
        S.layers[cb.getAttribute('data-layer')] = cb.checked;
        hideTooltip(); refreshMap();
      });
    });

    drawerBackdrop.addEventListener('click', closeDrawer);
    drawer.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('[data-close-drawer]')) closeDrawer();
    });
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      if (t.closest('[data-open="method"]')) { e.preventDefault(); openMethod(); return; }
      if (t.closest('[data-close="method"]')) { closeMethod(); }
    });
    document.addEventListener('keydown', onKey);

    var resizeTimer = null;
    window.addEventListener('resize', function () {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(function () { updateStateLabels(); renderOverlay(); }, 160);
    });

    updateTimelineUI(); updateSidePanel(); updateChips();
    applyView(); refreshMap();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
