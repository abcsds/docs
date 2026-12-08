#!/usr/bin/env python3
"""Build the docs.albertobarradas.com gallery from site.toml.

Usage: generate.py [SRCDIR] [OUTDIR]
  SRCDIR defaults to the directory containing this script.
  OUTDIR defaults to "./result".

Reads SRCDIR/site.toml, emits OUTDIR/index.html, and copies SRCDIR/assets,
SRCDIR/kbs and SRCDIR/CNAME into OUTDIR. Pure stdlib (works in a Nix sandbox).

Look and feel: the page reuses the compiled AcademicPages theme of albertobarradas.com
(assets/css/main.css, vendored by tools/sync-theme.sh) so masthead, colours, type and
footer match the main site. Only the gallery grid lives in assets/css/docs.css.
"""
from __future__ import annotations

import datetime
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

# Masthead links, in the order of albertobarradas.com's _data/navigation.yml, followed by this site.
MAIN_NAV = [("Publications", "/publications/"), ("Talks", "/talks/"),
            ("Teaching", "/teaching/"), ("CV", "/cv/")]
LANGS = [("ES", "/es/"), ("DE", "/de/"), ("EO", "/eo/")]

LINK_ICON = '<i class="fa-solid fa-link" aria-hidden="true"></i>'
EXT_ICON = '<i class="fa-solid fa-arrow-up-right-from-square docs-ext" aria-hidden="true"></i>'


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def copy_btn(anchor: str, label: str, cls: str = "") -> str:
    classes = f"docs-copy {cls}".strip()
    return (f'<button class="{classes}" type="button" data-anchor="{esc(anchor)}" '
            f'aria-label="Copy link to {esc(label)}" title="Copy link">{LINK_ICON}</button>')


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
        f'<button type="button" class="docs-tag" data-tag="{esc(str(t).lower())}">{esc(t)}</button>'
        for t in (tags or [])
    )


def data_tags(tags: list) -> str:
    return " ".join(str(t).lower() for t in (tags or []))


def teaser(slug: str, title: str, href: str, thumbs: dict, external: bool) -> str:
    """Theme-style `.archive__item-teaser`: screenshot, or a monogram tile when there is none."""
    if slug in thumbs:
        inner = (f'<img src="assets/thumbs/{esc(thumbs[slug])}" alt="{esc(title)} preview" '
                 f'loading="lazy">')
    else:
        inner = f'<div class="docs-mono" aria-hidden="true">{esc(monogram(title))}</div>'
    ext = ' target="_blank" rel="noopener"' if external else ""
    return (f'<div class="archive__item-teaser"><a href="{esc(href)}"{ext} '
            f'tabindex="-1" aria-hidden="true">{inner}</a></div>')


def project_card(p: dict, thumbs: dict) -> str:
    slug = repo_slug(p)
    url = p.get("url", "#")
    repo = p.get("repo")
    code = (f'<a href="https://github.com/{esc(repo)}" target="_blank" rel="noopener">'
            f'Code {EXT_ICON}</a>') if repo else ""
    note = f'<p class="docs-note">{esc(p["note"])}</p>' if p.get("note") else ""
    featured = " docs-card--featured" if p.get("featured") else ""
    return f"""        <article class="archive__item docs-card{featured}" id="p-{esc(slug)}" data-tags="{esc(data_tags(p.get('tags')))}">
          {teaser(slug, p['title'], url, thumbs, True)}
          {copy_btn('p-' + slug, p['title'], 'docs-copy--card')}
          <h3 class="archive__item-title"><a href="{esc(url)}" target="_blank" rel="noopener">{esc(p['title'])}</a></h3>
          <p class="archive__item-excerpt">{esc(p.get('blurb', ''))}</p>
          {note}
          <p class="docs-tags">{tag_chips(p.get('tags'))}</p>
          <p class="docs-links">{code}</p>
        </article>"""


def kb_card(k: dict, thumbs: dict) -> str:
    slug = k["slug"]
    href = f"kbs/{slug}/"
    kind = esc(k.get("kind", "Knowledge base"))
    return f"""        <article class="archive__item docs-card" id="kb-{esc(slug)}" data-tags="{esc(data_tags(k.get('tags')))}">
          {teaser(slug, k['title'], href, thumbs, False)}
          {copy_btn('kb-' + slug, k['title'], 'docs-copy--card')}
          <p class="docs-kind">{kind}</p>
          <h3 class="archive__item-title"><a href="{esc(href)}">{esc(k['title'])}</a></h3>
          <p class="archive__item-excerpt">{esc(k.get('blurb', ''))}</p>
          <p class="docs-tags">{tag_chips(k.get('tags'))}</p>
          <p class="docs-links"><a href="{esc(href)}">Read</a></p>
        </article>"""


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def masthead(site: dict) -> str:
    """Same markup as albertobarradas.com's _includes/masthead.html (greedy-nav + theme toggle + language switch)."""
    home = str(site.get("home", "https://albertobarradas.com")).rstrip("/")
    name = esc(site.get("author", "Alberto Barradas"))
    items = "\n".join(
        f'          <li class="masthead__menu-item"> <a href="{esc(home + path)}">{label}</a></li>'
        for label, path in MAIN_NAV
    )
    langs = "\n".join(
        f'            <a href="{esc(home + path)}" hreflang="{code.lower()}">{code}</a>'
        for code, path in LANGS
    )
    return f"""<div class="masthead">
  <div class="masthead__inner-wrap">
    <div class="masthead__menu">
      <nav id="site-nav" class="greedy-nav">
        <button type="button" aria-label="Show more links"><span class="navicon"></span></button>
        <ul class="visible-links">
          <li class="masthead__menu-item masthead__menu-item--lg persist"> <a href="{esc(home)}/">{name}</a></li>
{items}
          <li class="masthead__menu-item selected"> <a href="/">Projects</a></li>
          <li id="theme-toggle" class="masthead__menu-item persist">
            <a role="button" tabindex="0" aria-labelledby="theme-icon"><i id="theme-icon" class="fa-solid fa-sun" aria-hidden="true" title="toggle theme"></i></a>
          </li>
          <li class="masthead__menu-item persist tail" id="lang-switcher">
            <details>
              <summary>EN<span aria-hidden="true">&#9662;</span></summary>
              <div class="lang-menu">
{langs}
              </div>
            </details>
          </li>
        </ul>
        <ul class="hidden-links hidden"></ul>
      </nav>
    </div>
  </div>
</div>"""


def footer(site: dict, today: datetime.date) -> str:
    github = esc(site.get("github", "https://github.com/abcsds"))
    home = esc(str(site.get("home", "https://albertobarradas.com")).rstrip("/"))
    author = esc(site.get("author", "Alberto Barradas"))
    return f"""<div class="page__footer">
  <footer>
    <div class="page__footer-follow">
      <ul class="social-icons">
        <li><strong>Follow:</strong></li>
        <li><a href="{github}"><i class="fab fa-github" aria-hidden="true"></i> GitHub</a></li>
        <li><a href="{home}/feed.xml"><i class="fa fa-fw fa-rss-square" aria-hidden="true"></i> Feed</a></li>
      </ul>
    </div>
    <div class="page__footer-copyright">
      &copy; {today.year} {author}, theme by <a href="https://github.com/academicpages/academicpages.github.io">AcademicPages</a>, a fork of <a href="https://mademistakes.com/work/minimal-mistakes-jekyll-theme/" rel="nofollow">Minimal Mistakes</a>.<br />
      Site last updated {today.isoformat()}
    </div>
  </footer>
</div>"""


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
        copy = copy_btn(s, labels.get(s, s) + " section", "docs-copy--sec")
        if s == "archive":
            sections_html.append(
                f"""    <section class="docs-section" id="{esc(s)}-section">
      <details class="docs-archive">
        <summary><h2 id="{esc(s)}">{label} <small class="docs-count">{len(cards)}</small>{copy}</h2></summary>
        <p class="docs-section__blurb">{blurb}</p>
        <div class="docs-grid">
{grid}
        </div>
      </details>
    </section>"""
            )
        else:
            sections_html.append(
                f"""    <section class="docs-section">
      <h2 id="{esc(s)}">{label} <small class="docs-count">{len(cards)}</small>{copy}</h2>
      <hr />
      <p class="docs-section__blurb">{blurb}</p>
      <div class="docs-grid">
{grid}
      </div>
    </section>"""
            )

    # Filter bar (all unique tags), built from the theme's own `.btn` buttons.
    all_tags: list[str] = []
    seen = set()
    for it in projects + kbs:
        for t in it.get("tags", []) or []:
            tl = str(t).lower()
            if tl not in seen:
                seen.add(tl)
                all_tags.append(str(t))
    all_tags.sort(key=str.lower)
    chips = '<button type="button" class="btn docs-chip docs-chip--reset" data-tag="">All</button>' + "".join(
        f'<button type="button" class="btn btn--inverse docs-chip" data-tag="{esc(t.lower())}">{esc(t)}</button>'
        for t in all_tags
    )
    filter_html = f"""    <div class="docs-filter" role="group" aria-label="Filter by tag">
      <span class="docs-filter__label">Filter</span>
      {chips}
      <span class="docs-filter__note" id="filter-note" aria-live="polite"></span>
    </div>"""

    today = datetime.datetime.now(datetime.timezone.utc).date()
    css_main = _ver("assets/css/main.css")
    css_fa = _ver("assets/css/fontawesome.css")
    css_docs = _ver("assets/css/docs.css")
    js_ver = _ver("assets/app.js")

    page = f"""<!doctype html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(site.get('title', 'Projects'))}</title>
<meta name="description" content="{esc(site.get('tagline', ''))}">
<meta name="theme-color" content="#ffffff">
<script>
  document.documentElement.className = document.documentElement.className.replace(/\\bno-js\\b/g, '') + ' js ';
  (function () {{
    try {{
      var t = localStorage.getItem('theme');
      if (t === 'dark' || (t !== 'light' && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches))
        document.documentElement.setAttribute('data-theme', 'dark');
    }} catch (e) {{}}
  }})();
</script>
<link rel="stylesheet" href="assets/css/main.css?v={css_main}">
<link rel="stylesheet" href="assets/css/fontawesome.css?v={css_fa}">
<link rel="stylesheet" href="assets/css/docs.css?v={css_docs}">
<link rel="apple-touch-icon" sizes="180x180" href="assets/images/apple-touch-icon-180x180.png">
<link rel="icon" type="image/svg+xml" href="assets/images/favicon.svg">
<link rel="icon" type="image/png" href="assets/images/favicon-32x32.png" sizes="32x32">
{PLAUSIBLE}
</head>
<body>
{masthead(site)}

<div id="main" role="main">
  <div class="docs-page">
    <h1 class="page__title">Projects &amp; Docs</h1>
    <p class="wordwrap">{esc(site.get('tagline', ''))}</p>
    <p class="docs-meta">{plural(proj_total, 'project', 'projects')} · {plural(kb_total, 'knowledge base', 'knowledge bases')}</p>
{filter_html}
{chr(10).join(sections_html)}
    <div class="docs-empty" id="empty-state">No projects match that tag.<br><button type="button" class="btn btn--inverse" id="clear-filter">Clear filter</button></div>
  </div>
</div>

{footer(site, today)}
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
