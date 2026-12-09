/* Arquivo completo de tweets — carregamento por ano, com busca e filtro.
   Os dados vivem em /data/tweets-YYYY.json (copiados do arquivo oficial
   do X/Twitter). Nada é alterado no cliente; só exibição. */
(function () {
  "use strict";

  var YEARS = window.TWEET_YEARS || {};
  var BASE = window.TWEET_BASE || "/";
  if (BASE.slice(-1) !== "/") BASE += "/";
  var CHUNK = 100;

  var yearButtons = document.getElementById("yearButtons");
  var typeFilter = document.getElementById("typeFilter");
  var searchInput = document.getElementById("searchInput");
  var statusEl = document.getElementById("archiveStatus");
  var resultsEl = document.getElementById("archiveResults");
  var loadMoreBtn = document.getElementById("loadMore");

  var cache = {};          // ano -> array de tweets
  var currentYear = null;
  var filtered = [];
  var shown = 0;

  function fmtDate(iso) {
    if (typeof iso !== "string" || iso.length < 16) return iso || "";
    return iso.slice(8, 10) + "/" + iso.slice(5, 7) + "/" + iso.slice(0, 4) +
      " " + iso.slice(11, 16);
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }

  function buildYearButtons() {
    var years = Object.keys(YEARS).map(Number).sort(function (a, b) { return b - a; });
    years.forEach(function (y) {
      var b = el("button", null, y + " (" + YEARS[String(y)] + ")");
      b.type = "button";
      b.setAttribute("data-year", String(y));
      b.addEventListener("click", function () { loadYear(y); });
      yearButtons.appendChild(b);
    });
  }

  function setActiveYear(y) {
    var btns = yearButtons.querySelectorAll("button");
    btns.forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-year") === String(y));
    });
  }

  function applyFilters() {
    var type = typeFilter.value;
    var q = searchInput.value.trim().toLowerCase();
    var items = cache[String(currentYear)] || [];
    filtered = items.filter(function (t) {
      if (type !== "todos" && t.tipo !== type) return false;
      if (q && (t.texto || "").toLowerCase().indexOf(q) === -1) return false;
      return true;
    });
    shown = 0;
    resultsEl.innerHTML = "";
    renderChunk();
  }

  function renderChunk() {
    var frag = document.createDocumentFragment();
    var end = Math.min(shown + CHUNK, filtered.length);
    for (var i = shown; i < end; i++) {
      frag.appendChild(tweetNode(filtered[i]));
    }
    resultsEl.appendChild(frag);
    shown = end;
    statusEl.textContent = "Mostrando " + shown + " de " + filtered.length +
      " posts de " + currentYear + ".";
    loadMoreBtn.hidden = shown >= filtered.length;
  }

  function tweetNode(t) {
    var art = el("article", "tweet");
    var p = el("p", null, t.texto || "");
    art.appendChild(p);
    var meta = el("p", "meta", fmtDate(t.data));
    if (t.tipo === "retweet") {
      var b = el("span", "badge badge-rt", "retweet" +
        (t.retweet_de ? " de " + t.retweet_de : ""));
      meta.appendChild(b);
    } else if (t.tipo === "resposta") {
      var b2 = el("span", "badge badge-reply", "resposta" +
        (t.resposta_a ? " a " + t.resposta_a : ""));
      meta.appendChild(b2);
    }
    art.appendChild(meta);
    return art;
  }

  function loadYear(y) {
    currentYear = y;
    setActiveYear(y);
    statusEl.textContent = "Carregando " + y + "…";
    resultsEl.innerHTML = "";
    loadMoreBtn.hidden = true;
    if (cache[String(y)]) { applyFilters(); return; }
    fetch(BASE + "data/tweets-" + y + ".json")
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (data) {
        cache[String(y)] = Array.isArray(data) ? data : [];
        applyFilters();
      })
      .catch(function (err) {
        statusEl.textContent = "Não consegui carregar o arquivo de " + y +
          " (" + err.message + "). Tente de novo.";
      });
  }

  var debounce = null;
  searchInput.addEventListener("input", function () {
    clearTimeout(debounce);
    debounce = setTimeout(function () {
      if (currentYear) applyFilters();
    }, 250);
  });
  typeFilter.addEventListener("change", function () {
    if (currentYear) applyFilters();
  });
  loadMoreBtn.addEventListener("click", renderChunk);

  buildYearButtons();
})();
