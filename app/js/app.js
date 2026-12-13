/* my-tv-home — clock, weather, dock, and D-pad focus navigation.
   Works offline for clock/dock/backgrounds; weather refreshes online and caches. */
(function () {
  "use strict";
  var CFG = window.TVHOME_CONFIG;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (id) { return document.getElementById(id); };

  /* ---------------- Clock ---------------- */
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function tick() {
    var now = new Date();
    var L = CFG.locale;
    var t = new Intl.DateTimeFormat(L.dateLocale, {
      hour: "2-digit", minute: "2-digit", hour12: !L.hour24, timeZone: L.timeZone
    }).format(now);
    $("clock").textContent = t;
    $("date").textContent = new Intl.DateTimeFormat(L.dateLocale, {
      weekday: "long", day: "numeric", month: "long", timeZone: L.timeZone
    }).format(now);
    var h = parseInt(new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hour12: false, timeZone: L.timeZone }).format(now), 10);
    var gi = h < 5 ? 0 : h < 12 ? 1 : h < 18 ? 2 : 3;
    var greet = L.lang === "fr"
      ? ["Bonne nuit", "Bonjour", "Bon après-midi", "Bonsoir"]
      : ["Good night", "Good morning", "Good afternoon", "Good evening"];
    $("greeting").textContent = greet[gi];
  }

  /* ---------------- Weather (Open-Meteo) ---------------- */
  var WX = { // weather_code -> [glyph, label]
    0: ["☀", "Clear"], 1: ["☀", "Mainly clear"], 2: ["⛅", "Partly cloudy"],
    3: ["☁", "Overcast"], 45: ["☁", "Fog"], 48: ["☁", "Rime fog"],
    51: ["☔", "Light drizzle"], 53: ["☔", "Drizzle"], 55: ["☔", "Drizzle"],
    61: ["☔", "Light rain"], 63: ["☔", "Rain"], 65: ["☔", "Heavy rain"],
    71: ["❄", "Light snow"], 73: ["❄", "Snow"], 75: ["❄", "Heavy snow"],
    80: ["☔", "Showers"], 81: ["☔", "Showers"], 82: ["☔", "Heavy showers"],
    95: ["⛈", "Thunderstorm"], 96: ["⛈", "Thunderstorm"], 99: ["⛈", "Thunderstorm"]
  };
  function wxText(code) { return WX[code] || ["☁", "—"]; }
  function renderWeather(d, stale) {
    var g = wxText(d.code);
    $("wxGlyph").textContent = g[0];
    $("wxTemp").textContent = Math.round(d.temp) + "°";
    $("wxCity").textContent = CFG.weather.city;
    $("wxRange").textContent = (d.lo != null && d.hi != null)
      ? Math.round(d.lo) + "° / " + Math.round(d.hi) + "°" : "";
    $("weather").classList.toggle("stale", !!stale);
    $("weather").title = g[1] + (stale ? " (offline — last update)" : "");
  }
  function loadWeather() {
    var cached = null;
    try { cached = JSON.parse(localStorage.getItem("wx") || "null"); } catch (e) {}
    if (cached) renderWeather(cached.data, Date.now() - cached.at > 3 * 3600e3);

    var w = CFG.weather;
    var url = "https://api.open-meteo.com/v1/forecast?latitude=" + w.lat +
      "&longitude=" + w.lon + "&current=temperature_2m,weather_code" +
      "&daily=temperature_2m_max,temperature_2m_min&forecast_days=1" +
      "&timezone=" + encodeURIComponent(w.tz) +
      "&temperature_unit=" + (w.units === "fahrenheit" ? "fahrenheit" : "celsius");
    fetch(url).then(function (r) { return r.json(); }).then(function (j) {
      var data = {
        temp: j.current.temperature_2m, code: j.current.weather_code,
        hi: j.daily.temperature_2m_max[0], lo: j.daily.temperature_2m_min[0]
      };
      renderWeather(data, false);
      try { localStorage.setItem("wx", JSON.stringify({ at: Date.now(), data: data })); } catch (e) {}
    }).catch(function () { if (!cached) $("wxTemp").textContent = "—"; });
  }

  /* ---------------- Backgrounds ---------------- */
  var bgIndex = 0, bgTimer = null;
  function buildBackgrounds() {
    var bg = $("bg");
    CFG.backgrounds.forEach(function (b, i) {
      var d = document.createElement("div");
      d.className = "bg-layer"; d.style.backgroundImage = "url('" + b.file + "')";
      d.dataset.i = i; bg.appendChild(d);
    });
    try { bgIndex = Math.min(CFG.backgrounds.length - 1, parseInt(localStorage.getItem("bgIndex") || "0", 10)) || 0; } catch (e) {}
    setBackground(bgIndex);
    if (!reduce && CFG.backgrounds.length > 1) {
      bgTimer = setInterval(function () { setBackground((bgIndex + 1) % CFG.backgrounds.length); }, 120000);
    }
  }
  function setBackground(i) {
    bgIndex = i;
    var layers = document.querySelectorAll(".bg-layer");
    layers.forEach(function (el, k) { el.classList.toggle("active", k === i); });
    try { localStorage.setItem("bgIndex", String(i)); } catch (e) {}
  }

  /* ---------------- Toast ---------------- */
  var toastTimer = null;
  function toast(msg) {
    var t = $("toast"); t.textContent = msg; t.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(function () { t.hidden = true; }, 2600);
  }

  /* ---------------- Launch ---------------- */
  function launchApp(app) {
    if (window.TVHome && window.TVHome.launchApp) {
      try { window.TVHome.launchApp(app.package); return; }
      catch (e) { toast("Couldn't open " + app.name); return; }
    }
    toast("Launch " + app.name + "  —  preview, no device bridge");
  }

  /* ---------------- Focus engine ---------------- */
  // zones: "dock" (dock items) and "picker" (thumbnails). One active rail at a time.
  var zone = "dock", dockEls = [], thumbEls = [], dockIx = 0, pickIx = 0;

  function focusDock(i) {
    if (!dockEls.length) return;
    dockIx = Math.max(0, Math.min(dockEls.length - 1, i));
    dockEls.forEach(function (el, k) { el.classList.toggle("focused", k === dockIx); });
    dockEls[dockIx].scrollIntoView({ inline: "center", block: "nearest", behavior: reduce ? "auto" : "smooth" });
  }
  function focusThumb(i) {
    if (!thumbEls.length) return;
    pickIx = Math.max(0, Math.min(thumbEls.length - 1, i));
    thumbEls.forEach(function (el, k) { el.classList.toggle("focused", k === pickIx); });
    thumbEls[pickIx].scrollIntoView({ inline: "center", block: "nearest", behavior: reduce ? "auto" : "smooth" });
  }

  function buildDock() {
    var dock = $("dock");
    CFG.apps.forEach(function (app) {
      var item = document.createElement("div"); item.className = "dock-item";
      var tile = document.createElement("div"); tile.className = "tile";
      tile.style.setProperty("--tint", app.tint);
      var mark = document.createElement("span"); mark.className = "mark"; mark.textContent = app.mark;
      tile.appendChild(mark);
      var label = document.createElement("div"); label.className = "label"; label.textContent = app.name;
      item.appendChild(tile); item.appendChild(label);
      item._action = function () { launchApp(app); };
      dock.appendChild(item); dockEls.push(item);
    });
    // trailing control: backgrounds
    var ctl = document.createElement("div"); ctl.className = "dock-item";
    var ctile = document.createElement("div"); ctile.className = "tile control";
    var cmark = document.createElement("span"); cmark.className = "mark"; cmark.textContent = "▣";
    ctile.appendChild(cmark);
    var clabel = document.createElement("div"); clabel.className = "label";
    clabel.textContent = (CFG.locale.lang === "fr" ? "Fonds d'écran" : "Backgrounds");
    ctl.appendChild(ctile); ctl.appendChild(clabel);
    ctl._action = openPicker;
    dock.appendChild(ctl); dockEls.push(ctl);
  }

  /* ---------------- Backgrounds picker ---------------- */
  function buildThumbs() {
    var wrap = $("thumbs");
    CFG.backgrounds.forEach(function (b, i) {
      var t = document.createElement("div"); t.className = "thumb";
      t.style.backgroundImage = "url('" + b.file + "')";
      var n = document.createElement("span"); n.className = "thumb-name"; n.textContent = b.title || ("Background " + (i + 1));
      t.appendChild(n); wrap.appendChild(t); thumbEls.push(t);
    });
  }
  function openPicker() {
    thumbEls.forEach(function (el, k) { el.classList.toggle("current", k === bgIndex); });
    $("bgPicker").hidden = false; zone = "picker"; focusThumb(bgIndex);
    if (window.TVHome && window.TVHome.setOverlayOpen) window.TVHome.setOverlayOpen(true);
  }
  function closePicker() {
    $("bgPicker").hidden = true; zone = "dock";
    focusDock(dockEls.length - 1); // return focus to the Backgrounds control
    if (window.TVHome && window.TVHome.setOverlayOpen) window.TVHome.setOverlayOpen(false);
  }

  /* ---------------- Key handling ---------------- */
  function activate() {
    if (zone === "dock") { var el = dockEls[dockIx]; if (el && el._action) el._action(); }
    else if (zone === "picker") { setBackground(pickIx); thumbEls.forEach(function (el, k) { el.classList.toggle("current", k === pickIx); }); closePicker(); }
  }
  function onKey(e) {
    var k = e.key, c = e.keyCode;
    var LEFT = k === "ArrowLeft" || c === 37, RIGHT = k === "ArrowRight" || c === 39;
    var UP = k === "ArrowUp" || c === 38, DOWN = k === "ArrowDown" || c === 40;
    var OK = k === "Enter" || c === 13 || c === 23, BACK = k === "Escape" || k === "GoBack" || c === 27 || c === 4 || c === 10009;
    if (!(LEFT || RIGHT || UP || DOWN || OK || BACK)) return;
    e.preventDefault();
    if (zone === "dock") {
      if (LEFT) focusDock(dockIx - 1);
      else if (RIGHT) focusDock(dockIx + 1);
      else if (OK) activate();
    } else if (zone === "picker") {
      if (LEFT) focusThumb(pickIx - 1);
      else if (RIGHT) focusThumb(pickIx + 1);
      else if (OK) activate();
      else if (BACK) closePicker();
    }
  }

  /* ---------------- Boot ---------------- */
  function boot() {
    tick(); setInterval(tick, 1000 * 15);
    buildBackgrounds();
    buildDock(); buildThumbs();
    loadWeather(); setInterval(loadWeather, 15 * 60 * 1000);
    document.addEventListener("keydown", onKey);
    // Called by the Android shell's hardware Back button when an overlay is open.
    window.__closeOverlay = function () { closePicker(); };
    window.__select = function () { activate(); };
    focusDock(0);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
