// docs.albertobarradas.com — theme toggle + tag filtering. Progressive enhancement.
(function () {
  "use strict";
  var root = document.documentElement;

  /* Theme toggle — system default, manual override persisted. CSS swaps the icon. */
  try {
    var saved = localStorage.getItem("theme");
    if (saved === "dark" || saved === "light") root.setAttribute("data-theme", saved);
  } catch (e) {}
  function systemDark() { return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches; }
  function effective() { return root.getAttribute("data-theme") || (systemDark() ? "dark" : "light"); }
  var btn = document.getElementById("theme-toggle");
  if (btn) {
    btn.addEventListener("click", function () {
      var next = effective() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
    });
  }

  /* Tag filtering */
  var cards = [].slice.call(document.querySelectorAll(".card"));
  var chips = [].slice.call(document.querySelectorAll(".chip"));
  var sections = [].slice.call(document.querySelectorAll(".sec"));
  var note = document.getElementById("filter-note");
  var empty = document.getElementById("empty-state");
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
      s.classList.toggle("hidden", s.querySelectorAll(".card:not(.hidden)").length === 0);
    });
    var arch = document.querySelector(".archive");
    if (arch && active && arch.querySelectorAll(".card:not(.hidden)").length) arch.setAttribute("open", "");
    chips.forEach(function (ch) {
      var t = ch.getAttribute("data-tag") || "";
      ch.classList.toggle("active", t === active || (ch.classList.contains("reset") && !active));
    });
    if (note) note.textContent = active ? shown + " matching “" + active + "”" : "";
    if (empty) empty.classList.toggle("show", shown === 0);
  }

  function setTag(t) { active = (t === active) ? "" : t; apply(); }

  chips.forEach(function (ch) { ch.addEventListener("click", function () { setTag(ch.getAttribute("data-tag") || ""); }); });
  var clearBtn = document.getElementById("clear-filter");
  if (clearBtn) clearBtn.addEventListener("click", function () { setTag(""); });
  document.querySelectorAll(".card .tag").forEach(function (t) {
    t.addEventListener("click", function (e) { e.preventDefault(); setTag(t.getAttribute("data-tag") || ""); });
  });

  apply();

  /* Copy deep-link to a card or section */
  document.querySelectorAll(".copy").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.preventDefault(); e.stopPropagation();
      var id = btn.getAttribute("data-anchor");
      var url = location.origin + location.pathname + "#" + id;
      function done() { btn.classList.add("copied"); setTimeout(function () { btn.classList.remove("copied"); }, 1300); }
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
