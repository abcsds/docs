#!/usr/bin/env python3
"""Build the docs.albertobarradas.com gallery from site.toml.

Usage: generate.py [SRCDIR] [OUTDIR]
  SRCDIR defaults to the directory containing this script.
  OUTDIR defaults to "./result".

Reads SRCDIR/site.toml, emits OUTDIR/index.html, and copies SRCDIR/assets,
SRCDIR/kbs and SRCDIR/CNAME into OUTDIR. Pure stdlib (works in a Nix sandbox).
"""
from __future__ import annotations

import hashlib
import html
import shutil
import sys
import tomllib
from pathlib import Path


# Privacy-friendly analytics (Plausible). Single source of truth: injected into the
# generated index.html AND into every hosted KB page at build time.
# Script for the dedicated docs.albertobarradas.com Plausible site (its own dashboard).
PLAUSIBLE = """<!-- Privacy-friendly analytics by Plausible -->
<script async src="https://an.barcha.xyz/js/pa-lfciuTg5sDO7qh0l5w95T.js"></script>
<script>
  window.plausible=window.plausible||function(){(plausible.q=plausible.q||[]).push(arguments)},plausible.init=plausible.init||function(i){plausible.o=i||{}};
  plausible.init()
</script>"""

IMG_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}

# Inline SVGs (no emoji-as-icon) for the theme toggle.
SVG_MOON = ('<svg class="ic moon" width="17" height="17" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
            'aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>')
SVG_SUN = ('<svg class="ic sun" width="17" height="17" viewBox="0 0 24 24" fill="none" '
           'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
           'aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
           '<path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>')

ARROW = ('<svg class="arr" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<path d="M7 17L17 7M9 7h8v8"/></svg>')

LINK_SVG = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.72"/>'
            '<path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.72-1.72"/></svg>')


def copy_btn(anchor: str, label: str) -> str:
    return (f'<button class="copy" type="button" data-anchor="{esc(anchor)}" '
            f'aria-label="Copy link to {esc(label)}" title="Copy link">{LINK_SVG}</button>')


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def inject_analytics(page_html: str) -> str:
    """Insert the Plausible snippet before </head>, idempotently."""
    if "an.barcha.xyz" in page_html:
        return page_html
    lower = page_html.lower()
    idx = lower.rfind("</head>")
    if idx == -1:
        idx = lower.find("<body")
    if idx == -1:
        return PLAUSIBLE + "\n" + page_html
    return page_html[:idx] + PLAUSIBLE + "\n" + page_html[idx:]


def monogram(title: str) -> str:
    parts = [p for p in title.replace("-", " ").split() if p and p[0].isalnum()]
    if not parts:
        return "•"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def repo_slug(p: dict) -> str:
    repo = p.get("repo")
    if repo:
        return repo.split("/")[-1].lower()
    return "".join(c for c in p.get("title", "").lower() if c.isalnum())


def tag_chips(tags: list) -> str:
    return "".join(
        f'<button type="button" class="tag" data-tag="{esc(str(t).lower())}">{esc(t)}</button>'
        for t in (tags or [])
    )


def data_tags(tags: list) -> str:
    return " ".join(str(t).lower() for t in (tags or []))


def _media(slug: str, title: str, thumbs: dict) -> tuple[str, str, str]:
    """Return (extra_class, media_html, watermark_html) for a card."""
    if slug in thumbs:
        img = (f'<img class="card-img" src="assets/thumbs/{esc(thumbs[slug])}" '
               f'alt="{esc(title)} preview" loading="lazy">')
        return "", img, ""
    wm = f'<span class="wm" aria-hidden="true">{esc(monogram(title))}</span>'
    return " noimg", "", wm


def project_card(p: dict, thumbs: dict) -> str:
    slug = repo_slug(p)
    extra, media, wm = _media(slug, p["title"], thumbs)
    if p.get("featured"):
        extra += " featured"
    url = esc(p.get("url", "#"))
    title_link = (f'<a class="stretched" href="{url}" target="_blank" '
                  f'rel="noopener">{esc(p["title"])}</a>')
    repo = p.get("repo")
    code = (f'<a class="lnk code" href="https://github.com/{esc(repo)}" target="_blank" '
            f'rel="noopener">Code{ARROW}</a>') if repo else ""
    note = f'<p class="note">{esc(p["note"])}</p>' if p.get("note") else ""
    return f"""      <article class="card{extra}" id="p-{esc(slug)}" data-tags="{esc(data_tags(p.get('tags')))}">
        {media}{wm}
        {copy_btn('p-' + slug, p['title'])}
        <div class="overlay">
          <h3>{title_link}</h3>
          <p class="blurb">{esc(p.get('blurb', ''))}</p>
          {note}
          <div class="tags">{tag_chips(p.get('tags'))}</div>
          <div class="links">{code}</div>
        </div>
      </article>"""


def kb_card(k: dict, thumbs: dict) -> str:
    slug = k["slug"]
    extra, media, wm = _media(slug, k["title"], thumbs)
    extra += " kb"
    kind = esc(k.get("kind", "Knowledge base"))
    title_link = f'<a class="stretched" href="kbs/{esc(slug)}/">{esc(k["title"])}</a>'
    return f"""      <article class="card{extra}" id="kb-{esc(slug)}" data-tags="{esc(data_tags(k.get('tags')))}">
        {media}{wm}
        {copy_btn('kb-' + slug, k['title'])}
        <div class="overlay">
          <span class="kind">{kind}</span>
          <h3>{title_link}</h3>
          <p class="blurb">{esc(k.get('blurb', ''))}</p>
          <div class="tags">{tag_chips(k.get('tags'))}</div>
          <div class="links"><span class="lnk read">Read{ARROW}</span></div>
        </div>
      </article>"""


def build(src: Path, out: Path) -> None:
    data = tomllib.loads((src / "site.toml").read_text(encoding="utf-8"))
    site = data.get("site", {})
    sec = data.get("sections", {})
    order = sec.get("order", [])
    labels = sec.get("labels", {})
    blurbs = sec.get("blurbs", {})

    thumbs: dict[str, str] = {}
    tdir = src / "assets" / "thumbs"
    if tdir.is_dir():
        for f in sorted(tdir.iterdir()):
            if f.suffix.lower() in IMG_EXTS:
                thumbs[f.stem.lower()] = f.name

    # Content-hash versions bust browser caches when an asset changes.
    def _ver(rel: str) -> str:
        p = src / rel
        return hashlib.md5(p.read_bytes()).hexdigest()[:8] if p.is_file() else "1"
    css_ver = _ver("assets/style.css")
    js_ver = _ver("assets/app.js")

    projects = data.get("project", [])
    kbs = data.get("kb", [])

    by_section: dict[str, list[str]] = {s: [] for s in order}
    for p in projects:
        if p.get("section") in by_section:
            by_section[p["section"]].append(project_card(p, thumbs))
    for k in kbs:
        if k.get("section") in by_section:
            by_section[k["section"]].append(kb_card(k, thumbs))

    total = sum(len(v) for v in by_section.values())
    kb_total = len(kbs)
    proj_total = total - kb_total

    sections_html = []
    for s in order:
        cards = by_section.get(s, [])
        if not cards:
            continue
        label = esc(labels.get(s, s.title()))
        blurb = esc(blurbs.get(s, ""))
        grid = "\n".join(cards)
        if s == "archive":
            sections_html.append(
                f"""    <section class="sec" id="{esc(s)}">
      <details class="archive">
        <summary>{label} <span class="count">{len(cards)}</span> · {blurb} {copy_btn(s, labels.get(s, s) + " section")}</summary>
        <div class="grid">
{grid}
        </div>
      </details>
    </section>"""
            )
        else:
            header = (
                f'<div class="sec-head"><h2 id="{esc(s)}">{label} '
                f'<span class="count">{len(cards)}</span>'
                f'{copy_btn(s, labels.get(s, s) + " section")}</h2>'
                f'<p class="sec-blurb">{blurb}</p></div>'
            )
            sections_html.append(
                f"""    <section class="sec">
      {header}
      <div class="grid">
{grid}
      </div>
    </section>"""
            )

    # Filter bar (all unique tags).
    all_tags: list[str] = []
    seen = set()
    for it in projects + kbs:
        for t in it.get("tags", []) or []:
            tl = str(t).lower()
            if tl not in seen:
                seen.add(tl)
                all_tags.append(str(t))
    all_tags.sort(key=str.lower)
    chips = '<button type="button" class="chip reset active" data-tag="">All</button>' + "".join(
        f'<button type="button" class="chip" data-tag="{esc(t.lower())}">{esc(t)}</button>'
        for t in all_tags
    )
    filter_html = f"""<div class="filter">
  <div class="wrap">
    <span class="lbl">Filter</span>
    {chips}
    <span class="filter-note" id="filter-note"></span>
  </div>
</div>"""

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(site.get('title', 'Projects'))}</title>
<meta name="description" content="{esc(site.get('tagline', ''))}">
<link rel="stylesheet" href="assets/style.css?v={css_ver}">
{PLAUSIBLE}
</head>
<body>
<header class="masthead">
  <div class="masthead__inner-wrap">
    <nav class="site-nav">
      <ul class="visible-links">
        <li class="masthead__item masthead__item--lg"><a href="{esc(site.get('home', '#'))}/">{esc(site.get('author', 'Alberto Barradas'))}</a></li>
        <li class="masthead__item"><a href="{esc(site.get('home', '#'))}/publications/">Publications</a></li>
        <li class="masthead__item"><a href="{esc(site.get('home', '#'))}/talks/">Talks</a></li>
        <li class="masthead__item"><a href="{esc(site.get('home', '#'))}/teaching/">Teaching</a></li>
        <li class="masthead__item"><a href="{esc(site.get('home', '#'))}/cv/">CV</a></li>
        <li class="masthead__item selected"><a href="/">Projects</a></li>
        <li class="masthead__item masthead__toggle"><button id="theme-toggle" class="theme-toggle" type="button" aria-label="Toggle light or dark theme" title="Toggle theme">{SVG_MOON}{SVG_SUN}</button></li>
      </ul>
    </nav>
  </div>
</header>
<div class="intro">
  <div class="wrap">
    <h1>Projects &amp; Docs</h1>
    <p class="lead">{esc(site.get('tagline', ''))}</p>
    <p class="counts">{proj_total} projects · {kb_total} knowledge bases</p>
  </div>
</div>
{filter_html}
<main class="wrap">
{chr(10).join(sections_html)}
  <div class="empty-state" id="empty-state">No projects match that tag.<br><button type="button" id="clear-filter">Clear filter</button></div>
</main>
<footer class="foot">
  <div class="wrap">
    <p>© {esc(site.get('author', ''))} · <a href="{esc(site.get('github', '#'))}" target="_blank" rel="noopener">github.com/abcsds</a></p>
  </div>
</footer>
<script src="assets/app.js?v={js_ver}"></script>
</body>
</html>
"""

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")

    for name in ("assets", "kbs"):
        s = src / name
        if s.is_dir():
            shutil.copytree(s, out / name, dirs_exist_ok=True)

    injected = 0
    kbs_out = out / "kbs"
    if kbs_out.is_dir():
        for f in kbs_out.rglob("*.html"):
            txt = f.read_text(encoding="utf-8", errors="ignore")
            new = inject_analytics(txt)
            if new != txt:
                f.chmod(0o644)  # copied from a read-only source (e.g. Nix store)
                f.write_text(new, encoding="utf-8")
                injected += 1

    cname = src / "CNAME"
    if cname.is_file():
        shutil.copy2(cname, out / "CNAME")

    print(f"built {total} items ({proj_total} projects, {kb_total} KBs), "
          f"{len(thumbs)} thumbs, analytics into {injected} KB pages -> {out}")


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("result")
    build(src, out)


if __name__ == "__main__":
    main()
