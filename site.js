(function () {
  "use strict";
  var DATA = JSON.parse(document.getElementById("data").textContent);
  var OFFERS = DATA.offers;
  var PAGE = 48;
  // Discount steps shared by the toolbar dropdown and the filter panel.
  var OFF_STEPS = ["", "10", "20", "30", "40", "50"];
  var offLabel = function (v) { return v ? v + "%+ off" : "Any"; };
  var shown = PAGE;
  var money = function (n) { return "$" + (Math.round(n * 100) / 100).toFixed(n % 1 ? 2 : 0); };
  var esc = function (s) {
    return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; });
  };

  // ---- State <-> URL. Parameter names are public: never rename them. ----
  var LISTS = ["store", "type", "mat"];
  function readState() {
    var q = new URLSearchParams(location.search);
    var s = { q: q.get("q") || "", min: q.get("min") || "", max: q.get("max") || "", off: q.get("off") || "",
              sort: q.get("sort") || "off", teams: q.get("teams") || "", stock: q.get("stock") || "", only: q.get("only") || "" };
    LISTS.forEach(function (k) { s[k] = (q.get(k) || "").split(",").filter(Boolean); });
    return s;
  }
  var state = readState();
  function writeState() {
    var q = new URLSearchParams();
    ["q", "min", "max", "off", "teams", "stock", "only"].forEach(function (k) { if (state[k]) q.set(k, state[k]); });
    LISTS.forEach(function (k) { if (state[k].length) q.set(k, state[k].join(",")); });
    if (state.sort !== "off") q.set("sort", state.sort);
    var s = q.toString();
    history.replaceState(null, "", s ? "?" + s.replace(/%2C/g, ",") : location.pathname);
  }
  var slug = function (s) { return s.toLowerCase().replace(/&/g, "and").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); };

  // ---- Filtering ----
  function matches(o, skip) {
    if (skip !== "store" && state.store.length && state.store.indexOf(slug(o.store)) < 0) return false;
    if (skip !== "type" && state.type.length && state.type.indexOf(slug(o.category)) < 0) return false;
    if (skip !== "mat" && state.mat.length && state.mat.indexOf(slug(o.material || "other")) < 0) return false;
    if (state.teams === "hide" && o.collection) return false;
    if (state.teams === "only" && !o.collection) return false;
    if (state.stock && !o.in_stock) return false;
    if (state.min && o.price < +state.min) return false;
    if (state.max && o.price > +state.max) return false;
    if (state.off && o.pct_off < +state.off) return false;
    if (state.only && !o[state.only]) return false;
    if (state.q) {
      var hay = (o.title + " " + o.brand + " " + o.category + " " + (o.colors || []).join(" ") + " " + (o.collection || "")).toLowerCase();
      var words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
      for (var i = 0; i < words.length; i++) if (hay.indexOf(words[i]) < 0) return false;
    }
    return true;
  }
  var SORTS = {
    off: function (a, b) { return b.pct_off - a.pct_off || a.price - b.price; },
    price: function (a, b) { return a.price - b.price; },
    "price-desc": function (a, b) { return b.price - a.price; },
    save: function (a, b) { return (b.was - b.price) - (a.was - a.price); },
    "new": function (a, b) { return (b.first_seen || "").localeCompare(a.first_seen || "") || b.pct_off - a.pct_off; }
  };

  // ---- Filter panel ----
  var panel = document.getElementById("filters");
  function counts(field, key, fn) {
    var c = {};
    OFFERS.forEach(function (o) { if (matches(o, key)) { var v = fn(o); c[v] = (c[v] || 0) + 1; } });
    return c;
  }
  function chipGroup(title, key, values, valueOf) {
    var c = counts(null, key, valueOf);
    var html = '<div class="fgroup"><h2>' + esc(title) + '</h2><div class="chips">';
    values.forEach(function (label) {
      var id = slug(label), on = state[key].indexOf(id) >= 0, n = c[label] || 0;
      if (!n && !on) return;
      html += '<button type="button" class="chip" data-key="' + key + '" data-val="' + id + '" aria-pressed="' + on + '">' +
        esc(label) + '<span class="n">' + n + "</span></button>";
    });
    return html + "</div></div>";
  }
  function renderPanel() {
    var focus = document.activeElement && document.activeElement.id;
    var html = '<div class="fgroup"><h2>Search</h2><input class="search" id="q" type="search" placeholder="Florentine, tote, black…" value="' + esc(state.q) + '"></div>';
    html += chipGroup("Bag type", "type", DATA.categories, function (o) { return o.category; });
    html += chipGroup("Store", "store", DATA.stores, function (o) { return o.store; });
    html += chipGroup("Material", "mat", ["Leather", "Fabric", "Other"], function (o) { return o.material || "Other"; });
    html += '<div class="fgroup"><h2>Price</h2><div class="row">' +
      '<input type="number" id="min" inputmode="numeric" min="0" placeholder="Min $" value="' + esc(state.min) + '" aria-label="Minimum price">' +
      '<span>–</span><input type="number" id="max" inputmode="numeric" min="0" placeholder="Max $" value="' + esc(state.max) + '" aria-label="Maximum price"></div></div>';
    html += '<div class="fgroup"><h2>Discount</h2><div class="chips">';
    OFF_STEPS.forEach(function (v) {
      html += '<button type="button" class="chip" data-off="' + v + '" aria-pressed="' + (state.off === v) + '">' + offLabel(v) + "</button>";
    });
    html += "</div></div>";
    html += '<div class="fgroup"><h2>Show</h2><div class="chips">';
    [["", "All deals"], ["new", "New today"], ["drop", "Price drops"], ["lowest", "Lowest seen"]].forEach(function (p) {
      html += '<button type="button" class="chip" data-only="' + p[0] + '" aria-pressed="' + (state.only === p[0]) + '">' + p[1] + "</button>";
    });
    html += "</div>";
    html += '<label class="check"><input type="checkbox" id="stock"' + (state.stock ? " checked" : "") + "> In stock only</label>";
    html += '<label class="check"><input type="checkbox" id="teams"' + (state.teams === "hide" ? " checked" : "") + "> Hide team &amp; college bags</label>";
    html += '<button type="button" class="reset" id="reset">Clear all filters</button></div>';
    panel.innerHTML = html;
    if (focus) { var el = document.getElementById(focus); if (el) { el.focus(); if (el.setSelectionRange && el.type === "search") el.setSelectionRange(el.value.length, el.value.length); } }
  }

  panel.addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (!b) return;
    if (b.id === "reset") {
      LISTS.forEach(function (k) { state[k] = []; });
      ["q", "min", "max", "off", "teams", "stock", "only"].forEach(function (k) { state[k] = ""; });
    }
    else if (b.dataset.key) {
      var list = state[b.dataset.key], i = list.indexOf(b.dataset.val);
      if (i >= 0) list.splice(i, 1); else list.push(b.dataset.val);
    } else if (b.dataset.off !== undefined) state.off = b.dataset.off;
    else if (b.dataset.only !== undefined) state.only = b.dataset.only;
    update(true);
  });
  var typing;
  panel.addEventListener("input", function (e) {
    var t = e.target;
    if (t.id === "q" || t.id === "min" || t.id === "max") {
      state[t.id] = t.value.trim();
      clearTimeout(typing);
      typing = setTimeout(function () { update(true); }, 200);
    }
  });
  panel.addEventListener("change", function (e) {
    if (e.target.id === "stock") state.stock = e.target.checked ? "1" : "";
    if (e.target.id === "teams") state.teams = e.target.checked ? "hide" : "";
    update(true);
  });
  var offEl = document.getElementById("off");
  function renderOff() {
    // An older link may carry a step no longer offered (?off=60): keep it selectable.
    var steps = OFF_STEPS.indexOf(state.off) >= 0 ? OFF_STEPS : OFF_STEPS.concat([state.off]);
    offEl.innerHTML = steps.map(function (v) {
      return '<option value="' + esc(v) + '">' + offLabel(v) + "</option>";
    }).join("");
    offEl.value = state.off;
  }
  offEl.addEventListener("change", function () { state.off = offEl.value; update(true); });
  var sortEl = document.getElementById("sort");
  sortEl.value = SORTS[state.sort] ? state.sort : "off";
  sortEl.addEventListener("change", function () { state.sort = sortEl.value; update(true); });

  // ---- Cards ----
  function spark(points) {
    if (!points || points.length < 2) return "";
    var w = 90, h = 22, lo = Math.min.apply(null, points), hi = Math.max.apply(null, points), span = hi - lo || 1;
    var d = points.map(function (p, i) {
      return (i ? "L" : "M") + (i * w / (points.length - 1)).toFixed(1) + " " + (h - 2 - (p - lo) / span * (h - 4)).toFixed(1);
    }).join(" ");
    return '<svg class="spark" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + " " + h + '" role="img" aria-label="Price over the last ' +
      points.length + ' days, from ' + money(points[0]) + " to " + money(points[points.length - 1]) + '"><path d="' + d +
      '" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>';
  }
  // Shopify's CDN resizes on request; a card needs about 480px.
  function thumb(url) {
    return url.indexOf("cdn.shopify.com") >= 0 ? url + (url.indexOf("?") >= 0 ? "&" : "?") + "width=480" : url;
  }
  function card(o) {
    var badges = "";
    if (o.new) badges += '<span class="badge">New</span>';
    if (o.drop) badges += '<span class="badge drop">Dropped from ' + money(o.prev) + "</span>";
    if (o.lowest) badges += '<span class="badge lowest">Lowest seen</span>';
    if (!o.in_stock) badges += '<span class="badge out">Sold out</span>';
    var colors = o.colors && o.colors.length ? '<span class="colors">' + (o.colors.length > 3 ? o.colors.length + " colors" : esc(o.colors.join(", "))) + "</span>" : "";
    return '<li class="card"><a class="pic" href="' + esc(o.url) + '" target="_blank" rel="noopener">' +
      (o.image ? '<img loading="lazy" src="' + esc(thumb(o.image)) + '" alt="">' : "") +
      '<span class="off">' + o.pct_off + "% off</span></a>" +
      '<div class="body"><span class="meta">' + esc(o.store === o.brand ? o.brand : o.brand + " · " + o.store) + " · " + esc(o.category) + "</span>" +
      '<a class="title" href="' + esc(o.url) + '" target="_blank" rel="noopener">' + esc(o.title) + "</a>" +
      colors + (badges ? '<div class="badges">' + badges + "</div>" : "") +
      '<div class="prices"><span class="price">' + money(o.price) + '</span><span class="was">' + money(o.was) + '</span><span class="save">Save ' + money(Math.round(o.was - o.price)) + "</span></div>" +
      spark(o.h) + "</div></li>";
  }

  var grid = document.getElementById("grid"), more = document.getElementById("more"), countEl = document.getElementById("count");
  var current = [];
  function update(resetPaging) {
    if (resetPaging) shown = PAGE;
    var by = SORTS[state.sort] || SORTS.off;
    // Sold-out bags go last whatever the sort: a cheap bag you can't buy isn't a deal.
    current = OFFERS.filter(function (o) { return matches(o); })
      .sort(function (a, b) { return (b.in_stock ? 1 : 0) - (a.in_stock ? 1 : 0) || by(a, b); });
    countEl.textContent = current.length === OFFERS.length ? current.length + " bags on sale" : current.length + " of " + OFFERS.length + " bags";
    grid.innerHTML = current.length ? current.slice(0, shown).map(card).join("") : '<li class="empty">No bags match these filters.</li>';
    more.hidden = current.length <= shown;
    renderPanel();
    renderOff();
    writeState();
  }
  more.addEventListener("click", function () { shown += PAGE; update(false); });
  update(false);
})();
