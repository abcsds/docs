// docs.albertobarradas.com — masthead behaviour, theme toggle, tag filtering, deep links.
// Masthead + theme logic mirror albertobarradas.com's main.min.js (greedy-nav, localStorage "theme"),
// reimplemented without jQuery. Progressive enhancement: the page is usable without it.
(function () {
  "use strict";
  var root = document.documentElement;
  var $ = function (s, ctx) { return (ctx || document).querySelector(s); };
  var $$ = function (s, ctx) { return [].slice.call((ctx || document).querySelectorAll(s)); };

  /* ---------- Theme: light/dark, "system" until the visitor toggles ---------- */
  var icon = $("#theme-icon");
  var darkMq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  function stored() { try { return localStorage.getItem("theme"); } catch (e) { return null; } }
  function setTheme(t) {
    if (t === "dark") {
      root.setAttribute("data-theme", "dark");
      if (icon) { icon.classList.remove("fa-sun"); icon.classList.add("fa-moon"); }
    } else {
      root.removeAttribute("data-theme");
      if (icon) { icon.classList.remove("fa-moon"); icon.classList.add("fa-sun"); }
    }
  }
  var s0 = stored();
  setTheme(s0 === "dark" || s0 === "light" ? s0 : (darkMq && darkMq.matches ? "dark" : "light"));
  if (darkMq && darkMq.addEventListener) {
    darkMq.addEventListener("change", function (e) { if (!stored()) setTheme(e.matches ? "dark" : "light"); });
  }
  var toggle = $("#theme-toggle a");
  function flip() {
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    try { localStorage.setItem("theme", next); } catch (e) {}
    setTheme(next);
  }
  if (toggle) {
    toggle.addEventListener("click", flip);
    toggle.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); flip(); }
    });
  }

  /* ---------- Greedy nav: links that do not fit move into the hamburger menu ---------- */
  var nav = $("#site-nav"), btn = $("#site-nav button"), vlinks = $("#site-nav .visible-links"),
      hlinks = $("#site-nav .hidden-links"), tail = $("#site-nav .visible-links > .persist.tail"), breaks = [];
  function movable() { return [].slice.call(vlinks.children).filter(function (li) { return !li.classList.contains("persist"); }); }
  function room() { return btn.classList.contains("hidden") ? nav.offsetWidth : nav.offsetWidth - btn.offsetWidth - 30; }
  function updateNav() {
    var avail = room(), m;
    if (vlinks.offsetWidth > avail) {
      while (vlinks.offsetWidth > avail && (m = movable()).length > 0) {
        breaks.push(vlinks.offsetWidth);
        hlinks.insertBefore(m[m.length - 1], hlinks.firstChild);
        avail = room();
        btn.classList.remove("hidden");
      }
    } else {
      while (breaks.length > 0 && avail > breaks[breaks.length - 1]) {
        if (hlinks.firstElementChild) {
          if (tail) vlinks.insertBefore(hlinks.firstElementChild, tail);
          else vlinks.appendChild(hlinks.firstElementChild);
        }
        breaks.pop();
      }
      if (breaks.length < 1) {
        btn.classList.add("hidden"); btn.classList.remove("close"); hlinks.classList.add("hidden");
      }
    }
    btn.setAttribute("count", breaks.length);
    // As main.min.js: body clears the fixed masthead; the desktop sidebar too (unless "Follow" shows).
    var mast = $(".masthead"), sidebar = $(".sidebar"), follow = $(".author__urls-wrapper button");
    if (mast) document.body.style.paddingTop = mast.offsetHeight + "px";
    if (sidebar && mast) sidebar.style.paddingTop = follow && follow.offsetParent !== null ? "" : mast.offsetHeight + "px";
  }

  /* ---------- Fixed footer: reserve its full outer height below the content (main.min.js) ---------- */
  function fitFooter() {
    var foot = $(".page__footer");
    if (!foot) return;
    var cs = getComputedStyle(foot);
    document.body.style.paddingBottom = "0";
    document.body.style.marginBottom = (foot.offsetHeight + parseFloat(cs.marginTop) + parseFloat(cs.marginBottom)) + "px";
  }
  window.addEventListener("resize", fitFooter);
  window.addEventListener("load", fitFooter);
  fitFooter();

  /* ---------- Sidebar "Follow" button (narrow screens) toggles the author links ---------- */
  var followBtn = $(".author__urls-wrapper button"), authorUrls = $(".author__urls");
  if (followBtn && authorUrls) {
    followBtn.addEventListener("click", function () {
      var shown = getComputedStyle(authorUrls).display !== "none";
      authorUrls.style.display = shown ? "none" : "block";
      followBtn.classList.toggle("open");
    });
    window.addEventListener("resize", function () {
      if (getComputedStyle(authorUrls).display === "none" && window.innerWidth >= 925) authorUrls.style.display = "block";
    });
  }
  if (nav && btn && vlinks && hlinks) {
    btn.addEventListener("click", function () { hlinks.classList.toggle("hidden"); btn.classList.toggle("close"); });
    window.addEventListener("resize", updateNav);
    window.addEventListener("load", updateNav);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(updateNav);
    updateNav();
  }

  /* ---------- Tag filtering ---------- */
  var cards = $$(".docs-grid .grid__item");
  var chips = $$(".docs-filter .docs-tag");
  var sections = $$(".docs-section");
  var note = $("#filter-note");
  var empty = $("#empty-state");
  var active = "";

  function cardTags(c) { return (c.getAttribute("data-tags") || "").split(" ").filter(Boolean); }

  function apply() {
    var shown = 0;
    cards.forEach(function (c) {
      var match = !active || cardTags(c).indexOf(active) !== -1;
      c.classList.toggle("hidden", !match);
      if (match) shown++;
    });
    sections.forEach(function (s) {
      s.classList.toggle("hidden", s.querySelectorAll(".grid__item:not(.hidden)").length === 0);
    });
    var arch = $(".docs-archive");
    if (arch && active && arch.querySelectorAll(".grid__item:not(.hidden)").length) arch.setAttribute("open", "");
    chips.forEach(function (ch) {
      ch.setAttribute("aria-pressed", (ch.getAttribute("data-tag") || "") === active ? "true" : "false");
    });
    if (note) note.textContent = active ? shown + " matching “" + active + "”" : "";
    if (empty) empty.classList.toggle("show", shown === 0);
  }

  function setTag(t) { active = (t === active) ? "" : t; apply(); }

  chips.forEach(function (ch) { ch.addEventListener("click", function () { setTag(ch.getAttribute("data-tag") || ""); }); });
  var clearBtn = $("#clear-filter");
  if (clearBtn) clearBtn.addEventListener("click", function () { active = ""; apply(); });

  apply();

  /* ---------- Permalink icons copy a deep link to their card or section ---------- */
  $$(".docs-permalink").forEach(function (a) {
    a.addEventListener("click", function (e) {
      e.preventDefault(); e.stopPropagation();   // also inside the archive's <summary>
      var id = (a.getAttribute("href") || "").slice(1);
      var url = location.origin + location.pathname + "#" + id;
      function done() { a.classList.add("copied"); setTimeout(function () { a.classList.remove("copied"); }, 1300); }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(done, done);
      } else {
        var t = document.createElement("textarea");
        t.value = url; t.style.position = "fixed"; t.style.opacity = "0";
        document.body.appendChild(t); t.focus(); t.select();
        try { document.execCommand("copy"); } catch (err) {}
        document.body.removeChild(t); done();
      }
      if (history.replaceState) history.replaceState(null, "", "#" + id);
    });
  });
})();
