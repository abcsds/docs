// Family pages: plate switcher, style filter, detail dialog with deep links (#plate or #plate/design-id).
// Without JavaScript every plate section is visible and each knot links straight to its SVG.
(function () {
  "use strict";
  const dataEl = document.getElementById("designs");
  if (!dataEl) return;
  const designs = JSON.parse(dataEl.textContent);
  const sections = [...document.querySelectorAll(".plate-sec")];
  const plateButtons = [...document.querySelectorAll(".switch button[data-plate]")];
  const styleButtons = [...document.querySelectorAll(".styles-filter button")];
  const dialog = document.getElementById("detail");
  let plate = null;
  let style = "";

  function visibleItems() {
    const sec = sections.find((s) => s.dataset.plate === plate);
    return sec ? [...sec.querySelectorAll(".knots li:not([hidden])")] : [];
  }

  function applyStyle() {
    for (const b of styleButtons) b.setAttribute("aria-pressed", String(b.dataset.style === style));
    for (const sec of sections) {
      let shown = 0;
      for (const li of sec.querySelectorAll(".knots li")) {
        const ok = !style || li.dataset.style === style;
        li.hidden = !ok;
        if (ok) shown++;
      }
      const note = sec.querySelector(".shown");
      if (note) note.textContent = style ? `${shown} in ${style}` : "";
      const empty = sec.querySelector(".empty.filtered");
      if (empty) empty.hidden = shown > 0;
    }
  }

  function showPlate(p, push) {
    if (!sections.some((s) => s.dataset.plate === p)) return;
    plate = p;
    for (const s of sections) s.hidden = s.dataset.plate !== p;
    for (const b of plateButtons) b.setAttribute("aria-pressed", String(b.dataset.plate === p));
    if (push) history.replaceState(null, "", "#" + p);
  }

  plateButtons.forEach((b) => b.addEventListener("click", () => showPlate(b.dataset.plate, true)));
  styleButtons.forEach((b) =>
    b.addEventListener("click", () => {
      style = b.dataset.style === style ? "" : b.dataset.style;
      applyStyle();
    })
  );

  // ------------------------------------------------------------ dialog
  const $ = (sel) => dialog.querySelector(sel);
  let current = null;

  function fill(id) {
    const d = designs[id];
    if (!d) return false;
    current = id;
    const proof = $(".proof");
    proof.style.setProperty("--ar", d.ar);
    const img = $(".plate img");
    img.src = d.svg;
    img.alt = d.alt;
    $("h2").textContent = d.title;
    $(".id").textContent = d.id;
    const dl = $("dl");
    dl.replaceChildren();
    for (const [k, v] of d.facts) {
      const dt = document.createElement("dt");
      dt.textContent = k;
      const dd = document.createElement("dd");
      dd.textContent = v;
      dl.append(dt, dd);
    }
    $("a.svg").href = d.svg;
    $("a.svg").setAttribute("download", d.id + ".svg");
    const sheet = $("a.sheet");
    sheet.hidden = !d.sheet;
    if (d.sheet) {
      sheet.href = d.sheet;
      sheet.querySelector("span").textContent = d.sheetNote;
    }
    $(".carve").textContent = d.carve;
    const items = visibleItems();
    const i = items.findIndex((li) => li.dataset.id === id);
    $("button.prev").disabled = i <= 0;
    $("button.next").disabled = i < 0 || i >= items.length - 1;
    return true;
  }

  function open(id, push) {
    const d = designs[id];
    if (!d) return;
    if (d.plate !== plate) showPlate(d.plate, false);
    fill(id);
    if (!dialog.open) dialog.showModal();
    if (push) history.replaceState(null, "", "#" + d.plate + "/" + id);
  }

  function step(delta) {
    const items = visibleItems();
    const i = items.findIndex((li) => li.dataset.id === current);
    const next = items[i + delta];
    if (next) open(next.dataset.id, true);
  }

  document.querySelectorAll(".knots li").forEach((li) => {
    const a = li.querySelector("a.open");
    a.addEventListener("click", (ev) => {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button === 1) return;
      ev.preventDefault();
      open(li.dataset.id, true);
    });
  });
  $("button.prev").addEventListener("click", () => step(-1));
  $("button.next").addEventListener("click", () => step(1));
  $("button.close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (ev) => {
    if (ev.target === dialog) dialog.close();
  });
  dialog.addEventListener("keydown", (ev) => {
    if (ev.key === "ArrowLeft") { ev.preventDefault(); step(-1); }
    if (ev.key === "ArrowRight") { ev.preventDefault(); step(1); }
  });
  dialog.addEventListener("close", () => {
    history.replaceState(null, "", "#" + plate);
    const li = document.querySelector(`.knots li[data-id="${current}"] a.open`);
    if (li) li.focus();
  });

  // ------------------------------------------------------------ initial state from the URL
  const [hp, hid] = decodeURIComponent(location.hash.slice(1)).split("/");
  const first = plateButtons.find((b) => b.getAttribute("aria-pressed") === "true" && !b.disabled) || plateButtons.find((b) => !b.disabled);
  showPlate(sections.some((s) => s.dataset.plate === hp) ? hp : first ? first.dataset.plate : sections[0].dataset.plate, false);
  applyStyle();
  if (hid) open(hid, false);
})();
