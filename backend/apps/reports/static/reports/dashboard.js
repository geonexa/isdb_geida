/*
 * GEIDA project dashboard (the web report). Reads the JSON in #geida-dashboard and builds:
 *  - the map (Leaflet): basemap, area of influence, every map layer of the report's analyses, a legend for the
 *    layers shown, feature details on click;
 *  - the layer list: grouped by category and analysis, a checkbox and opacity per layer;
 *  - the panel: Overview (key figures, project), Analyses (figures, charts with a hover readout, sortable and
 *    searchable tables, data sources) and Results (indicators: baseline, target, evidence).
 * Everything is in the page: no requests besides the basemap tiles.
 */
(function () {
  "use strict";
  var el = document.getElementById("geida-dashboard");
  if (!el) return;
  var D;
  try { D = JSON.parse(el.textContent); } catch (e) { return; }
  var AREA = "#0B3B47";
  var COLORS = ["#0B3B47", "#C9A25B", "#2F8F4E", "#B5527A", "#2B7BB9", "#D9822B", "#5B5F97", "#3E7C7B", "#8C6D46",
                "#7A9A01", "#A23B72", "#6C757D"];

  // Helpers ---------------------------------------------------------------------------------------------------
  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function fmt(v) {
    if (typeof v !== "number" || !isFinite(v)) return v == null ? "" : String(v);
    var a = Math.abs(v);
    if (a >= 1000) return Math.round(v).toLocaleString("en");
    if (a >= 10) return String(+v.toFixed(1));
    return String(+v.toFixed(2));
  }
  function h(tag, attrs, html) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "class") n.className = attrs[k];
      else if (k === "style") n.style.cssText = attrs[k];
      else n.setAttribute(k, attrs[k]);
    });
    if (html != null) n.innerHTML = html;
    return n;
  }
  function boundsOf(b) { return b ? L.latLngBounds([b[1], b[0]], [b[3], b[2]]) : null; }
  function label(k) { return (k.charAt(0).toUpperCase() + k.slice(1)).replace(/_/g, " "); }

  var analyses = D.analyses || [];
  var byId = {};
  analyses.forEach(function (a) { byId[a.id] = a; });

  // Map -------------------------------------------------------------------------------------------------------
  var map = null, tiles = {}, current = (D.base && D.base.basemap) || "satellite", areaLayer = null, home = null;
  var layers = {};          // id -> {spec, analysis, leaflet, on, opacity}
  if (window.L) {
    map = L.map("db-map", { zoomSnap: 0.25, zoomDelta: 0.5, zoomControl: false, worldCopyJump: true, preferCanvas: false });
    map.attributionControl.setPrefix(false);
    L.control.zoom({ position: "topright" }).addTo(map);
    L.control.scale({ imperial: false, position: "bottomright" }).addTo(map);
    var bm = (D.base && D.base.basemaps) || {};
    Object.keys(bm).forEach(function (k) {
      tiles[k] = L.tileLayer(bm[k].url, { maxNativeZoom: bm[k].max_zoom, maxZoom: 19, attribution: esc(bm[k].attribution) });
    });
    if (!tiles[current]) current = Object.keys(tiles)[0];
    if (tiles[current]) tiles[current].addTo(map);
    map.createPane("area").style.zIndex = 450;
    if (D.base && D.base.area) {
      areaLayer = L.layerGroup([
        L.geoJSON(D.base.area, { pane: "area", interactive: false, style: { color: "#fff", weight: 4.5, opacity: 0.8, fill: false } }),
        L.geoJSON(D.base.area, { pane: "area", interactive: false, style: { color: AREA, weight: 2.2, fill: false } })
      ]).addTo(map);
    }
    home = boundsOf(D.base && D.base.view);
    if (home) map.fitBounds(home, { padding: [16, 16] }); else map.setView([15, 30], 3);

    var Home = L.Control.extend({
      options: { position: "topright" },
      onAdd: function () {
        var b = L.DomUtil.create("button", "db-icon");
        b.type = "button"; b.title = "Back to the project area"; b.setAttribute("aria-label", b.title); b.innerHTML = "&#x2302;";
        b.style.cssText = "width:34px;height:34px;background:#fff;border:2px solid rgba(0,0,0,.2);border-radius:4px;font-size:16px";
        L.DomEvent.on(b, "click", function (e) { L.DomEvent.stop(e); if (home) map.fitBounds(home, { padding: [16, 16] }); });
        return b;
      }
    });
    map.addControl(new Home());
  }

  function featureColor(props, st) {
    var color = st.color || "#1f77b4", width = st.width || 1.6;
    if (st.property && st.classes) {
      var v = props ? props[st.property] : undefined;
      for (var i = 0; i < st.classes.length; i++) {
        var c = st.classes[i];
        if (c.value === v || String(c.value) === String(v)) { color = c.color || color; width = c.width || width; break; }
      }
    }
    return { color: color, width: width };
  }

  function makeLayer(L_, spec, a) {
    var rec = { spec: spec, analysis: a, on: false, opacity: spec.kind === "raster" ? 0.9 : null, leaflet: null };
    if (spec.kind === "raster") {
      rec.leaflet = L.imageOverlay(spec.image, boundsOf(spec.bounds), { opacity: rec.opacity, className: "db-raster" });
    } else {
      var st = spec.style || {}, feats = spec.data.features || [];
      var hasPoly = feats.some(function (f) { return f.geometry && /Polygon/.test(f.geometry.type); });
      rec.opacity = hasPoly ? (st.opacity != null ? st.opacity : 0.45) : 1;
      var many = feats.length > 2000;
      var renderer = feats.length > 3000 ? L.canvas({ padding: 0.3 }) : undefined;
      rec.style = function (f) {
        var s = featureColor(f.properties, st);
        var t = f.geometry ? f.geometry.type : "";
        if (/Polygon/.test(t)) return { color: st.outline || s.color, weight: Math.min(s.width, 2), fillColor: s.color, fillOpacity: rec.opacity, opacity: Math.min(1, rec.opacity + 0.4) };
        if (/Point/.test(t)) return { radius: many ? 3 : 5, color: "#fff", weight: 1, opacity: rec.opacity, fillColor: s.color, fillOpacity: 0.95 * rec.opacity };
        return { color: s.color, weight: s.width, opacity: rec.opacity, lineCap: "round", lineJoin: "round" };
      };
      rec.leaflet = L.geoJSON(spec.data, {
        renderer: renderer, style: rec.style,
        pointToLayer: function (f, ll) { return L.circleMarker(ll, L.extend({ renderer: renderer }, rec.style(f))); },
        onEachFeature: function (f, l) {
          var p = f.properties || {};
          var rows = Object.keys(p).filter(function (k) { return k.charAt(0) !== "_" && p[k] !== null && p[k] !== ""; }).map(function (k) {
            return "<tr><th>" + esc(label(k)) + "</th><td>" + esc(fmt(p[k])) + "</td></tr>";
          }).join("");
          l.bindPopup("<div class='db-pop'><strong>" + esc(spec.title) + "</strong><span style='color:#5C5C60;font-size:11px'>" +
                      esc(a.title) + "</span>" + (rows ? "<table>" + rows + "</table>" : "") + "</div>", { maxWidth: 320 });
        }
      });
    }
    return rec;
  }

  analyses.forEach(function (a) {
    (a.layers || []).forEach(function (spec) {
      if (!map) return;
      try { layers[spec.id] = makeLayer(L, spec, a); } catch (e) { if (window.console) console.warn("Layer unavailable", spec.id, e); }
    });
  });

  function setLayer(id, on) {
    var r = layers[id];
    if (!r || !map) return;
    r.on = on;
    if (on) r.leaflet.addTo(map); else map.removeLayer(r.leaflet);
    var box = document.querySelector("input[data-layer='" + id + "']");
    if (box) box.checked = on;
    var op = document.querySelector("[data-op='" + id + "']");
    if (op) op.hidden = !on;
    renderLegend();
    if (on) {
      (r.spec.marks || []).forEach(function (m) { if (layers[m] && !layers[m].on) setLayer(m, true); });
      if (r.spec.fit) fitShown();
    }
  }
  // The area of influence, and all of every layer shown that reaches beyond it.
  function fitShown() {
    var b = home ? L.latLngBounds(home.getSouthWest(), home.getNorthEast()) : null;
    Object.keys(layers).forEach(function (id) {
      var f = layers[id].on && boundsOf(layers[id].spec.fit);
      if (f) b = b ? b.extend(f) : f;
    });
    if (b) map.fitBounds(b, { padding: [16, 16] });
    return !!b;
  }
  function setOpacity(id, v) {
    var r = layers[id];
    if (!r) return;
    r.opacity = v;
    if (r.leaflet.setOpacity) r.leaflet.setOpacity(v); else r.leaflet.setStyle(r.style);
  }
  function layerBounds(r) {
    if (r.spec.kind === "raster") return boundsOf(r.spec.bounds);
    try { var b = r.leaflet.getBounds(); return b.isValid() ? b : null; } catch (e) { return null; }
  }
  // Show one analysis on the map: its layers on (the first one if none is on yet), zoomed to them.
  function showAnalysis(aid, only) {
    var a = byId[aid];
    if (!a || !map) return;
    var ids = (a.layers || []).map(function (l) { return l.id; }).filter(function (id) { return layers[id]; });
    if (!ids.length) return;
    if (only) Object.keys(layers).forEach(function (id) { if (layers[id].on && ids.indexOf(id) < 0) setLayer(id, false); });
    if (!ids.some(function (id) { return layers[id].on; })) setLayer(ids[0], true);
    var b = null;
    ids.forEach(function (id) { if (layers[id].on) { var lb = layerBounds(layers[id]); if (lb) b = b ? b.extend(lb) : lb; } });
    if (!fitShown() && b) map.fitBounds(b, { padding: [16, 16] });
  }

  // Legend for the layers shown
  function renderLegend() {
    var box = document.getElementById("db-legend");
    if (!box) return;
    var html = "";
    Object.keys(layers).forEach(function (id) {
      var r = layers[id];
      if (!r.on) return;
      var items = (r.spec.legend || []).filter(function (i) { return i && i.color; }).slice(0, 14);
      html += "<h4>" + esc(r.spec.title) + (r.spec.unit ? " <span style='font-weight:400;color:#5C5C60'>(" + esc(r.spec.unit) + ")</span>" : "") + "</h4>";
      if (items.length) {
        html += "<ul>" + items.map(function (i) {
          return "<li><i style='background:" + esc(i.color) + "'></i>" + esc(i.label) + "</li>";
        }).join("") + "</ul>";
      }
    });
    box.innerHTML = html;
    box.hidden = !html;
  }

  // Basemap picker: as on GEIDA's maps (frontend shared/components/BasemapPicker)
  (function () {
    var box = document.getElementById("db-basemap"), ids = Object.keys(tiles);
    if (!box || ids.length < 2) return;
    var names = { satellite: "Satellite", light: "Light" };
    function name(k) { return esc(names[k] || label(k)); }
    function thumb(k) { return "<img src='" + esc(D.base.basemaps[k].url.replace("{z}/{y}/{x}", "3/3/4")) + "' alt=''>"; }
    box.innerHTML = "<button type='button' class='db-bmp-btn' aria-expanded='false' aria-controls='db-bmp-menu'></button>" +
      "<div class='db-bmp-menu' id='db-bmp-menu' role='radiogroup' aria-label='Basemap' hidden>" + ids.map(function (k) {
        return "<button type='button' role='radio' class='db-bmp-opt' data-k='" + esc(k) + "'>" + thumb(k) + "<span>" + name(k) + "</span></button>";
      }).join("") + "</div>";
    var btn = box.firstChild, menu = box.lastChild;
    function open(on) { menu.hidden = !on; btn.setAttribute("aria-expanded", String(on)); }
    function show() {
      btn.innerHTML = thumb(current) + "<span><small>Basemap</small><strong>" + name(current) + "</strong></span>";
      menu.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-checked", String(b.getAttribute("data-k") === current)); });
    }
    btn.addEventListener("click", function () { open(menu.hidden); });
    menu.addEventListener("click", function (e) {
      var b = e.target.closest("[data-k]");
      if (!b) return;
      map.removeLayer(tiles[current]);
      current = b.getAttribute("data-k"); tiles[current].addTo(map); tiles[current].bringToBack();
      show(); open(false); btn.focus();
    });
    document.addEventListener("mousedown", function (e) { if (!box.contains(e.target)) open(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") open(false); });
    show(); box.hidden = false;
  })();

  // Layer list ------------------------------------------------------------------------------------------------
  var tree = document.getElementById("db-layer-tree");
  if (tree) {
    var html = "";
    if (areaLayer) {
      html += "<label class='db-layer'><input type='checkbox' data-area checked><span>Area of influence" +
              (D.project.area ? " <span style='color:#5C5C60'>(" + esc(fmt(D.project.area.km2)) + " km²)</span>" : "") + "</span></label>";
    }
    (D.categories || []).forEach(function (c) {
      var inCat = analyses.filter(function (a) { return a.category_id === c.id && (a.layers || []).some(function (l) { return layers[l.id]; }); });
      if (!inCat.length) return;
      html += "<div class='db-group'><h3><i class='db-dot' style='background:" + esc(c.color) + "'></i>" + esc(c.title) + "</h3>";
      inCat.forEach(function (a) {
        html += "<div class='db-an'><button type='button' class='db-an-title' data-open='" + a.id + "'>" + esc(a.title) + "</button>";
        a.layers.forEach(function (l) {
          if (!layers[l.id]) return;
          html += "<label class='db-layer'><input type='checkbox' data-layer='" + esc(l.id) + "'><span>" + esc(l.title) +
                  "</span><span class='db-op' data-op='" + esc(l.id) + "' hidden>Opacity <input type='range' min='0' max='1' step='0.05' value='" +
                  layers[l.id].opacity + "' data-opacity='" + esc(l.id) + "' aria-label='Opacity of " + esc(l.title) + "'></span></label>";
        });
        html += "</div>";
      });
      html += "</div>";
    });
    if (!Object.keys(layers).length) html += "<p class='db-empty'>The analyses in this report have no map layers.</p>";
    tree.innerHTML = html;
    tree.addEventListener("change", function (e) {
      var t = e.target;
      if (t.hasAttribute("data-layer")) setLayer(t.getAttribute("data-layer"), t.checked);
      else if (t.hasAttribute("data-area") && areaLayer) t.checked ? areaLayer.addTo(map) : map.removeLayer(areaLayer);
    });
    tree.addEventListener("input", function (e) {
      if (e.target.hasAttribute("data-opacity")) setOpacity(e.target.getAttribute("data-opacity"), +e.target.value);
    });
    tree.addEventListener("click", function (e) {
      var b = e.target.closest("[data-open]");
      if (b) { openAnalysis(+b.getAttribute("data-open")); showAnalysis(+b.getAttribute("data-open"), false); }
    });
  }
  var lt = document.querySelector(".db-layers-toggle");
  if (lt) lt.addEventListener("click", function () {
    var list = document.getElementById("db-layer-list");
    list.hidden = !list.hidden;
    lt.setAttribute("aria-expanded", String(!list.hidden));
  });
  if (window.matchMedia && window.matchMedia("(max-width: 900px)").matches && lt) lt.click();

  // Charts ----------------------------------------------------------------------------------------------------
  var NS = "http://www.w3.org/2000/svg";
  function svgEl(tag, attrs) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    return n;
  }
  function niceStep(span) {
    var raw = span / 5 || 1, p = Math.pow(10, Math.floor(Math.log10(raw)));
    return [1, 2, 2.5, 5, 10].map(function (k) { return k * p; }).filter(function (s) { return s >= raw; })[0];
  }

  // The place on the map that belongs to the hovered chart value (charts along a line).
  var placeMark = null;
  function showPlace(p) {
    if (!map) return;
    if (!p) { if (placeMark) map.removeLayer(placeMark); placeMark = null; return; }
    if (placeMark) placeMark.setLatLng([p[1], p[0]]);
    else placeMark = L.marker([p[1], p[0]], { interactive: false, keyboard: false, zIndexOffset: 1000,
      icon: L.divIcon({ className: "", iconSize: [18, 18], html: "<div style='box-sizing:border-box;width:18px;height:18px;border-radius:50%;background:#D7263D;border:3px solid #fff;box-shadow:0 1px 6px rgba(0,0,0,.5)'></div>" }) }).addTo(map);
  }
  function seriesChart(c) {
    var wrap = h("div", { class: "db-chart" });
    var series = c.series || [], xs = series.length ? series[0].points.map(function (p) { return p[0]; }) : [];
    var hidden = {};
    var W = 420, H = 220, Lm = 46, R = 10, T = 10, B = 34;
    var svg = svgEl("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": c.title || "Chart", "font-family": "Outfit, sans-serif", "font-size": "10" });
    var tip = h("div", { class: "tip" }); tip.hidden = true;
    wrap.appendChild(svg); wrap.appendChild(tip);

    function draw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var shown = series.filter(function (s, k) { return !hidden[k]; });
      var vals = [];
      shown.forEach(function (s) { s.points.forEach(function (p) { if (typeof p[1] === "number") vals.push(p[1]); }); });
      if (!xs.length || !vals.length) return;
      var lo = c.zero === false ? Math.min.apply(null, vals) : Math.min(0, Math.min.apply(null, vals)), hi = Math.max.apply(null, vals);
      if (hi === lo) hi = lo + 1;
      var step = niceStep(hi - lo);
      lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step;
      var n = xs.length, xw = (W - Lm - R) / n;
      var X = function (i) { return Lm + xw * (i + 0.5); };
      var Y = function (v) { return T + (H - T - B) * (1 - (v - lo) / (hi - lo)); };
      for (var t = lo; t <= hi + step / 2; t += step) {
        svg.appendChild(svgEl("line", { x1: Lm, x2: W - R, y1: Y(t), y2: Y(t), stroke: "#E9E9E9" }));
        var tx = svgEl("text", { x: Lm - 5, y: Y(t) + 3, "text-anchor": "end", fill: "#5C5C60" }); tx.textContent = fmt(t); svg.appendChild(tx);
      }
      var every = c.x_every || Math.max(1, Math.ceil(n / 6));
      xs.forEach(function (x, i) {
        if (i % every) return;
        var tx = svgEl("text", { x: X(i), y: H - B + 14, "text-anchor": "middle", fill: "#5C5C60" }); tx.textContent = x; svg.appendChild(tx);
      });
      if (c.x_label) { var xl = svgEl("text", { x: (Lm + W - R) / 2, y: H - 4, "text-anchor": "middle", fill: "#2A2A2E", "font-weight": "600" }); xl.textContent = c.x_label; svg.appendChild(xl); }
      if (c.kind === "bar" && series.length === 1) {
        var base = Y(Math.max(lo, 0));
        series[0].points.forEach(function (p, i) {
          if (typeof p[1] !== "number") return;
          svg.appendChild(svgEl("rect", { x: X(i) - xw * 0.35, y: Math.min(Y(p[1]), base), width: xw * 0.7, height: Math.abs(Y(p[1]) - base), fill: COLORS[0] }));
        });
      } else {
        series.forEach(function (s, k) {
          if (hidden[k]) return;
          var d = "", pen = false;
          s.points.forEach(function (p, i) {
            if (typeof p[1] !== "number") { pen = false; return; }
            d += (pen ? "L" : "M") + X(i).toFixed(1) + " " + Y(p[1]).toFixed(1); pen = true;
          });
          svg.appendChild(svgEl("path", { d: d, fill: "none", stroke: COLORS[k % COLORS.length], "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
        });
      }
      var cursor = svgEl("line", { y1: T, y2: H - B, stroke: "#121114", "stroke-dasharray": "3 3", visibility: "hidden" });
      svg.appendChild(cursor);
      var hit = svgEl("rect", { x: Lm, y: T, width: W - Lm - R, height: H - T - B, fill: "transparent" });
      svg.appendChild(hit);
      function move(ev) {
        var r = svg.getBoundingClientRect();
        var sx = (ev.clientX - r.left) * W / r.width;
        var i = Math.max(0, Math.min(n - 1, Math.floor((sx - Lm) / xw)));
        cursor.setAttribute("x1", X(i)); cursor.setAttribute("x2", X(i)); cursor.setAttribute("visibility", "visible");
        var lines = series.map(function (s, k) {
          if (hidden[k]) return "";
          var v = s.points[i] ? s.points[i][1] : null;
          return "<div><span style='display:inline-block;width:8px;height:8px;background:" + COLORS[k % COLORS.length] + ";margin-right:4px'></span>" +
                 (series.length > 1 ? esc(s.name) + ": " : "") + "<b>" + (typeof v === "number" ? esc(fmt(v)) + (c.unit ? " " + esc(c.unit) : "") : "no data") + "</b></div>";
        }).join("");
        showPlace(c.places && c.places[i]);
        tip.innerHTML = "<div>" + esc(xs[i]) + "</div>" + lines;
        tip.hidden = false;
        var half = tip.offsetWidth / 2 + 2, px = X(i) * r.width / W;
        tip.style.left = Math.max(half, Math.min(r.width - half, px)) + "px";
        tip.style.top = ((T + 2) * r.height / H) + "px";
      }
      hit.addEventListener("mousemove", move);
      hit.addEventListener("mouseleave", function () { tip.hidden = true; cursor.setAttribute("visibility", "hidden"); showPlace(null); });
    }
    draw();
    if (series.length > 1) {
      var lg = h("div", { class: "db-chart-legend" });
      series.forEach(function (s, k) {
        var item = h("span", { title: "Show or hide" }, "<i style='background:" + COLORS[k % COLORS.length] + "'></i>" + esc(s.name));
        item.addEventListener("click", function () { hidden[k] = !hidden[k]; item.classList.toggle("off", !!hidden[k]); draw(); });
        lg.appendChild(item);
      });
      wrap.appendChild(lg);
    }
    return wrap;
  }

  function barChart(bar) {
    var wrap = h("div", { class: "db-chart" });
    var items = bar.items, top = Math.max.apply(null, items.map(function (i) { return i.value; })) || 1;
    var rowH = 20, gap = 5, labW = 150, barW = 200, W = labW + barW + 64, H = items.length * (rowH + gap);
    var svg = svgEl("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "font-family": "Outfit, sans-serif", "font-size": "11" });
    items.forEach(function (it, i) {
      var y = i * (rowH + gap), w = Math.max(1.5, barW * Math.max(it.value, 0) / top);
      var lab = it.label.length > 26 ? it.label.slice(0, 25) + "…" : it.label;
      var t1 = svgEl("text", { x: labW - 6, y: y + rowH * 0.7, "text-anchor": "end", fill: "#2A2A2E" }); t1.textContent = lab;
      var title = svgEl("title", {}); title.textContent = it.label + ": " + fmt(it.value) + (bar.unit ? " " + bar.unit : "");
      var r = svgEl("rect", { x: labW, y: y, width: w, height: rowH, fill: it.color || COLORS[0] }); r.appendChild(title);
      var t2 = svgEl("text", { x: labW + w + 5, y: y + rowH * 0.7, fill: "#121114", "font-weight": "600" });
      t2.textContent = fmt(it.value) + (bar.unit === "%" ? "%" : bar.unit ? " " + bar.unit : "");
      svg.appendChild(t1); svg.appendChild(r); svg.appendChild(t2);
    });
    wrap.appendChild(svg);
    return wrap;
  }

  // Tables: sort by column, filter by text, download CSV
  function table(t) {
    var box = h("div", { class: "db-block" });
    box.appendChild(h("h4", {}, esc(t.title)));
    var tools = h("div", { class: "db-table-tools" });
    var q = h("input", { type: "search", placeholder: "Filter rows", "aria-label": "Filter " + (t.title || "table") });
    var dl = h("button", { type: "button" }, "CSV");
    if (t.rows.length > 8) tools.appendChild(q);
    tools.appendChild(dl);
    box.appendChild(tools);
    var wrap = h("div", { class: "db-table-wrap" });
    var tb = h("table", { class: "db-table" });
    var head = "<thead><tr>" + t.columns.map(function (c, i) {
      return "<th data-col='" + i + "' class='" + (c.num ? "num" : "") + "' tabindex='0'>" + esc(c.label) + (c.unit ? " (" + esc(c.unit) + ")" : "") + "</th>";
    }).join("") + "</tr></thead>";
    tb.innerHTML = head + "<tbody></tbody>";
    wrap.appendChild(tb);
    box.appendChild(wrap);
    var rows = t.rows.slice(), sortCol = -1, dir = 1;
    function render() {
      var f = (q.value || "").toLowerCase();
      var shown = rows.filter(function (r) { return !f || r.some(function (c) { return String(c[0]).toLowerCase().indexOf(f) >= 0; }); });
      tb.tBodies[0].innerHTML = shown.map(function (r) {
        return "<tr>" + r.map(function (c, i) { return "<td class='" + (t.columns[i].num ? "num" : "") + "'>" + esc(c[0]) + "</td>"; }).join("") + "</tr>";
      }).join("");
    }
    function sortBy(i) {
      dir = sortCol === i ? -dir : (t.columns[i].num ? -1 : 1); sortCol = i;
      rows.sort(function (a, b) {
        var x = a[i][1] != null ? a[i][1] : a[i][0], y = b[i][1] != null ? b[i][1] : b[i][0];
        if (typeof x === "number" && typeof y === "number") return (x - y) * dir;
        return String(x).localeCompare(String(y), undefined, { numeric: true }) * dir;
      });
      tb.querySelectorAll("th").forEach(function (th, k) { th.setAttribute("aria-sort", k === i ? (dir > 0 ? "ascending" : "descending") : "none"); });
      render();
    }
    tb.tHead.addEventListener("click", function (e) { var th = e.target.closest("th"); if (th) sortBy(+th.getAttribute("data-col")); });
    tb.tHead.addEventListener("keydown", function (e) { var th = e.target.closest("th"); if (th && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); sortBy(+th.getAttribute("data-col")); } });
    q.addEventListener("input", render);
    dl.addEventListener("click", function () {
      var csv = [t.columns.map(function (c) { return c.label + (c.unit ? " (" + c.unit + ")" : ""); })]
        .concat(rows.map(function (r) { return r.map(function (c) { return c[1] != null ? c[1] : c[0]; }); }))
        .map(function (r) { return r.map(function (v) { v = String(v == null ? "" : v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }).join(","); }).join("\n");
      var a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
      a.download = (D.project.code + "_" + (t.title || "table")).replace(/[^\w\-]+/g, "_") + ".csv";
      document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
    });
    render();
    if (t.more) box.appendChild(h("p", { class: "db-note" }, "First " + t.rows.length + " rows; " + t.more + " more in the run's downloads."));
    if (t.note) box.appendChild(h("p", { class: "db-note" }, esc(t.note)));
    return box;
  }

  // Tabs ------------------------------------------------------------------------------------------------------
  function selectTab(name) {
    document.querySelectorAll(".db-tabs [role=tab]").forEach(function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-tab") === name)); });
    document.querySelectorAll(".db-tab").forEach(function (p) { p.hidden = p.getAttribute("data-pane") !== name; });
  }
  document.querySelectorAll(".db-tabs [role=tab]").forEach(function (b) {
    b.addEventListener("click", function () { selectTab(b.getAttribute("data-tab")); });
  });

  function tiles_(metrics, a) {
    return metrics.map(function (m) {
      return "<div class='db-tile' style='border-left-color:" + esc(a ? a.color : AREA) + "'>" +
             (a ? "<button type='button' data-open='" + a.id + "' title='Open " + esc(a.title) + "'>" : "<div>") +
             "<div class='v'>" + esc(m.value) + (m.unit ? "<small>" + esc(m.unit) + "</small>" : "") + "</div>" +
             "<div class='l'>" + esc(m.label) + "</div>" + (a ? "<div class='s'>" + esc(a.title) + "</div>" : "") +
             (a ? "</button>" : "</div>") + "</div>";
    }).join("");
  }

  // Overview
  (function () {
    var box = document.getElementById("db-overview");
    if (!box) return;
    var nLayers = Object.keys(layers).length;
    var html = "<dl class='db-facts db-about'>" + [
      ["Project code", D.project.code], ["Country", D.project.country], ["Report date", D.report.date], ["Prepared by", D.report.author],
    ].filter(function (f) { return f[1]; }).map(function (f) { return "<dt>" + esc(f[0]) + "</dt><dd>" + esc(f[1]) + "</dd>"; }).join("") + "</dl>";
    html += "<div class='db-tiles'>";
    html += "<div class='db-tile db-tile-hero'><div class='v'>" + (D.project.area ? esc(fmt(D.project.area.km2)) + "<small>km²</small>" : "–") +
            "</div><div class='l'>Area of influence" + (D.project.area && D.project.area.method ? " · " + esc(D.project.area.method) : "") + "</div></div>";
    html += "<div class='db-tile'><div class='v'>" + analyses.length + "</div><div class='l'>Analyses</div></div>";
    html += "<div class='db-tile'><div class='v'>" + nLayers + "</div><div class='l'>Map layers</div></div>";
    html += "</div>";
    if (D.report.summary) html += "<h3 class='db-section-title'>Summary</h3><p class='db-summary'>" + esc(D.report.summary) + "</p>";
    var key = [];
    analyses.forEach(function (a) { (a.metrics || []).slice(0, 2).forEach(function (m) { key.push([m, a]); }); });
    if (key.length) {
      html += "<h3 class='db-section-title'>Key figures</h3><div class='db-tiles'>" +
              key.slice(0, 12).map(function (p) { return tiles_([p[0]], p[1]); }).join("") + "</div>";
    }
    if ((D.categories || []).length) {
      html += "<h3 class='db-section-title'>Analyses by category</h3><div class='db-cats'>" + D.categories.map(function (c) {
        return "<button type='button' class='db-chip' data-cat='" + esc(c.id) + "'><i class='db-dot' style='background:" + esc(c.color) + "'></i>" +
               esc(c.title) + " · " + c.count + "</button>";
      }).join("") + "</div>";
    }
    var facts = (D.project.facts || []).filter(function (f) { return f.label !== "Project code" && f.label !== "Country"; });
    if (facts.length) {
      html += "<h3 class='db-section-title'>Project</h3><dl class='db-facts'>" + facts.map(function (f) {
        return "<dt>" + esc(f.label) + "</dt><dd>" + esc(f.value) + "</dd>";
      }).join("") + "</dl>";
    }
    if ((D.project.components || []).length) {
      html += "<h3 class='db-section-title'>Components</h3><ul class='db-sources' style='font-size:13px;color:#2A2A2E'>" +
              D.project.components.map(function (c) { return "<li>" + esc(c.name) + "</li>"; }).join("") + "</ul>";
    }
    box.innerHTML = html;
    box.addEventListener("click", function (e) {
      var b = e.target.closest("[data-open]");
      if (b) { openAnalysis(+b.getAttribute("data-open")); showAnalysis(+b.getAttribute("data-open"), true); return; }
      var c = e.target.closest("[data-cat]");
      if (c) { filterCat(c.getAttribute("data-cat")); selectTab("analyses"); }
    });
  })();

  // Analyses
  var cards = {}, filterBox = null, ready = false;
  function filterCat(cat) {
    Object.keys(cards).forEach(function (id) { cards[id].hidden = !!cat && byId[id].category_id !== cat; });
    if (filterBox) filterBox.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", String((b.getAttribute("data-f") || "") === (cat || ""))); });
  }
  function openAnalysis(id) {
    selectTab("analyses");
    filterCat("");
    var c = cards[id];
    if (!c) return;
    c.open = true;
    c.scrollIntoView({ block: "start", behavior: "smooth" });
  }
  (function () {
    var box = document.getElementById("db-analyses");
    if (!box) return;
    if (!analyses.length) { box.innerHTML = "<p class='db-empty'>No analyses in this report.</p>"; return; }
    if ((D.categories || []).length > 1) {
      filterBox = h("div", { class: "db-filter", role: "group", "aria-label": "Filter by category" },
        "<button type='button' data-f='' aria-pressed='true'>All</button>" + D.categories.map(function (c) {
          return "<button type='button' data-f='" + esc(c.id) + "' aria-pressed='false'>" + esc(c.title) + "</button>";
        }).join(""));
      filterBox.addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) filterCat(b.getAttribute("data-f")); });
      box.appendChild(filterBox);
    }
    analyses.forEach(function (a, n) {
      var d = h("details", { class: "db-card", style: "--cat:" + a.color });
      if (n === 0) d.open = true;
      d.appendChild(h("summary", {}, "<span class='c'>" + esc(a.category) + " · " + esc(a.date) + "</span><span class='t'>" + esc(a.title) +
                      "</span>" + (a.question ? "<span class='q'>" + esc(a.question) + "</span>" : "")));
      var body = h("div", { class: "db-card-body" });
      if ((a.layers || []).some(function (l) { return layers[l.id]; })) {
        var act = h("div", { class: "db-card-actions" });
        var show = h("button", { type: "button", class: "db-link" }, "Show on map");
        show.addEventListener("click", function () { showAnalysis(a.id, true); });
        act.appendChild(show);
        body.appendChild(act);
      }
      if (a.summary) body.appendChild(h("p", { class: "db-summary" }, esc(a.summary)));
      if ((a.metrics || []).length) body.appendChild(h("div", { class: "db-tiles" }, tiles_(a.metrics, null).replace(/border-left-color:[^']*/g, "border-left-color:" + esc(a.color))));
      (a.charts || []).forEach(function (c) {
        var blk = h("div", { class: "db-block" }, "<h4>" + esc(c.title) + (c.unit ? " <span style='font-weight:400;color:#5C5C60'>(" + esc(c.unit) + ")</span>" : "") + "</h4>");
        blk.appendChild(seriesChart(c));
        if (c.note) blk.appendChild(h("p", { class: "db-note" }, esc(c.note)));
        body.appendChild(blk);
      });
      (a.tables || []).forEach(function (t) {
        if (t.bar) {
          var blk = h("div", { class: "db-block" }, "<h4>" + esc(t.title) + "</h4>");
          blk.appendChild(barChart(t.bar));
          body.appendChild(blk);
        }
        body.appendChild(table(t));
      });
      if ((a.datasets || []).length) {
        body.appendChild(h("div", { class: "db-block" }, "<h4>Data</h4><ul class='db-sources'>" + a.datasets.map(function (s) {
          return "<li>" + esc(s.title) + (s.resolution ? ", " + esc(s.resolution) : "") + (s.date ? ", " + esc(s.date) : "") + "</li>";
        }).join("") + "</ul>"));
      }
      d.appendChild(body);
      d.addEventListener("toggle", function () { if (ready && d.open && (a.layers || []).length) showAnalysis(a.id, false); });
      cards[a.id] = d;
      box.appendChild(d);
    });
  })();

  // Results framework
  (function () {
    var box = document.getElementById("db-results");
    if (!box) return;
    var inds = D.project.indicators || [];
    if (!inds.length) { box.innerHTML = "<p class='db-empty'>No indicators recorded for this project.</p>"; return; }
    box.innerHTML = inds.map(function (i) {
      return "<div class='db-ind'><div class='lv'>" + esc(i.level) + "</div><div class='st'>" + (i.cri ? "<span class='db-cri'>CRI " + esc(i.cri) + "</span>" : "") +
             esc(i.statement) + (i.unit ? " <span style='color:#5C5C60;font-weight:400'>(" + esc(i.unit) + ")</span>" : "") + "</div>" +
             "<dl><div><dt>Baseline</dt><dd>" + (esc(i.baseline) || "–") + "</dd></div><div><dt>Target</dt><dd>" + (esc(i.target) || "–") +
             "</dd></div><div><dt>Evidence</dt><dd>" + (esc(i.evidence) || "–") + "</dd></div></dl></div>";
    }).join("");
  })();

  // Start with the first raster layer (a full-coverage picture), else the first layer of any kind.
  var ids = Object.keys(layers);
  var start = ids.filter(function (id) { return layers[id].spec.kind === "raster" && layers[id].spec.legend && layers[id].spec.legend.length; })[0] || ids[0];
  if (start) setLayer(start, true);
  setTimeout(function () { ready = true; }, 0);
  if (map) setTimeout(function () { map.invalidateSize(); }, 100);
})();
