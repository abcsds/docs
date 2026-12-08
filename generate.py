#!/usr/bin/env python3
"""Build the docs.albertobarradas.com gallery from site.toml.

Usage: generate.py [SRCDIR] [OUTDIR]
  SRCDIR defaults to the directory containing this script.
  OUTDIR defaults to "./result".

Reads SRCDIR/site.toml, emits OUTDIR/index.html, and copies SRCDIR/assets,
SRCDIR/kbs and SRCDIR/CNAME into OUTDIR. Pure stdlib (works in a Nix sandbox).

Look and feel: the page is an AcademicPages `archive` page, exactly as on albertobarradas.com:
masthead, author sidebar, `.archive` column, `grid__item` cards and footer use the main site's
markup and its compiled theme CSS (vendored by tools/sync-theme.sh; the sidebar is copied
verbatim into theme/sidebar.html). assets/css/docs.css only adds what the theme lacks.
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

# Masthead links, in the order of albertobarradas.com's _data/navigation.yml; "Projects" is this site.
MAIN_NAV = [("Publications", "/publications/"), ("Talks", "/talks/"),
            ("Teaching", "/teaching/"), ("CV", "/cv/")]
LANGS = ["es", "de", "eo"]


def esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def permalink(anchor: str, label: str) -> str:
    """The theme's permalink icon (archive-single.html); app.js copies the URL on click."""
    return (f'<a class="docs-permalink" href="#{esc(anchor)}" rel="permalink" title="Copy link to {esc(label)}">'
            f'<i class="fa fa-link" aria-hidden="true"></i>'
            f'<span class="visually-hidden">Permalink to {esc(label)}</span></a>')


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


def data_tags(tags: list) -> str:
    return " ".join(str(t).lower() for t in (tags or []))


def grid_item(anchor: str, title: str, href: str, blurb: str, tags: list, slug: str,
              thumbs: dict, external: bool, links: str) -> str:
    """One card: the theme's grid layout of archive-single.html (teaser, title, excerpt)."""
    ext = ' target="_blank" rel="noopener"' if external else ""
    if slug in thumbs:
        teaser = f'<img src="assets/thumbs/{esc(thumbs[slug])}" alt="" loading="lazy">'
    else:
        teaser = f'<span class="docs-monogram" aria-hidden="true">{esc(monogram(title))}</span>'
    return f"""      <div class="grid__item" id="{esc(anchor)}" data-tags="{esc(data_tags(tags))}">
        <article class="archive__item" itemscope itemtype="http://schema.org/CreativeWork">
          <div class="archive__item-teaser"><a href="{esc(href)}"{ext} tabindex="-1" aria-hidden="true">{teaser}</a></div>
          <h2 class="archive__item-title" itemprop="headline"><a href="{esc(href)}"{ext}>{esc(title)}</a> {permalink(anchor, title)}</h2>
          <p class="archive__item-excerpt" itemprop="description">{esc(blurb)}</p>
          {links}
        </article>
      </div>"""


def project_card(p: dict, thumbs: dict) -> str:
    slug = repo_slug(p)
    repo = p.get("repo")
    links = (f'<p class="archive__item-excerpt"><a href="https://github.com/{esc(repo)}" '
             f'target="_blank" rel="noopener">Code</a></p>') if repo else ""
    return grid_item("p-" + slug, p["title"], p.get("url", "#"), p.get("blurb", ""), p.get("tags"),
                     slug, thumbs, True, links)


def kb_card(k: dict, thumbs: dict) -> str:
    slug = k["slug"]
    return grid_item("kb-" + slug, k["title"], f"kbs/{slug}/", k.get("blurb", ""), k.get("tags"),
                     slug, thumbs, False, "")


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def masthead(home: str, title: str) -> str:
    """albertobarradas.com's _includes/masthead.html, rendered for this site (Projects selected)."""
    items = "\n".join(
        f'          <li class="masthead__menu-item"> <a href="{esc(home + path)}">{label}</a></li>'
        for label, path in MAIN_NAV
    )
    langs = "\n".join(
        f'                <a style="padding: 0.3em 1em; font-weight: normal;" href="{esc(home)}/{code}/">{code.upper()}</a>'
        for code in LANGS
    )
    return f"""<div class="masthead">
  <div class="masthead__inner-wrap">
    <div class="masthead__menu">
      <nav id="site-nav" class="greedy-nav">
        <button><span class="navicon"></span></button>
        <ul class="visible-links">
          <li class="masthead__menu-item masthead__menu-item--lg persist"> <a href="{esc(home)}/">{esc(title)}</a></li>
{items}
          <li class="masthead__menu-item selected"> <a href="/">Projects</a></li>
          <li id="theme-toggle" class="masthead__menu-item persist">
            <a role="button" tabindex="0" aria-labelledby="theme-icon"><i id="theme-icon" class="fa-solid fa-sun" aria-hidden="true" title="toggle theme"></i></a>
          </li>
          <li class="masthead__menu-item persist tail" id="lang-switcher">
            <details style="display: inline-block; position: relative;">
              <summary style="cursor: pointer; list-style: none; display: inline-flex; align-items: center; gap: 0.25em; font-weight: normal;">
                EN<span aria-hidden="true">&#9662;</span>
              </summary>
              <div style="position: absolute; right: 0; top: 100%; margin-top: 0.3em; padding: 0.3em 0; display: flex; flex-direction: column; white-space: nowrap; background: var(--global-bg-color); border: 1px solid var(--global-border-color); z-index: 30;">
{langs}
              </div>
            </details>
          </li>
          <style>
            #lang-switcher summary::-webkit-details-marker {{ display: none; }}
            #lang-switcher summary::marker {{ content: ""; }}
          </style>
        </ul>
        <ul class="hidden-links hidden"></ul>
      </nav>
    </div>
  </div>
</div>"""


def footer(home: str, name: str, github: str, today: datetime.date) -> str:
    """albertobarradas.com's _includes/footer.html, verbatim apart from the build date."""
    return f"""<div class="page__footer">
  <footer>
    <div class="page__footer-follow">
      <ul class="social-icons">
        <li><strong>Follow:</strong></li>
        <li><a href="{esc(github)}"><i class="fab fa-github" aria-hidden="true"></i> GitHub</a></li>
        <li><a href="{esc(home)}/feed.xml"><i class="fa fa-fw fa-rss-square" aria-hidden="true"></i> Feed</a></li>
      </ul>
    </div>
    <div class="page__footer-copyright">
      &copy; {today.year} {esc(name)}, Powered by <a href="https://jekyllrb.com" rel="nofollow">Jekyll</a> &amp; <a href="https://github.com/academicpages/academicpages.github.io">AcademicPages</a>, a fork of <a href="https://mademistakes.com/work/minimal-mistakes-jekyll-theme/" rel="nofollow">Minimal Mistakes</a>.<br />
      Site last updated {today.isoformat()}, <a href="{esc(home)}/sitemap/" style="text-transform: uppercase;">Sitemap</a>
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
    home = str(site.get("home", "https://albertobarradas.com")).rstrip("/")
    author = site.get("author", "Alberto Barradas")

    sidebar_file = src / "theme" / "sidebar.html"
    if not sidebar_file.is_file():
        sys.exit("generate.py: theme/sidebar.html missing — run tools/sync-theme.sh")
    sidebar = sidebar_file.read_text(encoding="utf-8").strip()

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
        label = labels.get(s, s.title())
        heading = f'<h2 id="{esc(s)}">{esc(label)} {permalink(s, label)}</h2>'
        body = f"""<p>{esc(blurbs.get(s, ''))}</p>
    <div class="docs-grid">
{chr(10).join(cards)}
    </div>"""
        if s == "archive":
            sections_html.append(f"""  <details class="docs-section docs-archive">
    <summary>{heading}</summary>
    <hr />
    {body}
  </details>""")
        else:
            sections_html.append(f"""  <section class="docs-section">
    {heading}
    <hr />
    {body}
  </section>""")

    # Tag filter, drawn with the theme's taxonomy tags (.page__taxonomy-item).
    all_tags: list[str] = []
    seen = set()
    for it in projects + kbs:
        for t in it.get("tags", []) or []:
            tl = str(t).lower()
            if tl not in seen:
                seen.add(tl)
                all_tags.append(str(t))
    all_tags.sort(key=str.lower)
    chips = '<button type="button" class="page__taxonomy-item docs-tag" data-tag="" aria-pressed="true">All</button>' + "".join(
        f'<button type="button" class="page__taxonomy-item docs-tag" data-tag="{esc(t.lower())}" aria-pressed="false">{esc(t)}</button>'
        for t in all_tags
    )

    today = datetime.datetime.now(datetime.timezone.utc).date()

    page = f"""<!doctype html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<title>{esc(site.get('title', 'Projects'))}</title>
<meta name="description" content="{esc(site.get('tagline', ''))}">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<script>
  document.documentElement.className = document.documentElement.className.replace(/\\bno-js\\b/g, '') + ' js ';
  try {{
    var t = localStorage.getItem('theme');
    if (t === 'dark' || (t !== 'light' && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches))
      document.documentElement.setAttribute('data-theme', 'dark');
  }} catch (e) {{}}
</script>
<link rel="stylesheet" href="assets/css/main.css?v={_ver('assets/css/main.css')}">
<link rel="preload" href="https://cdn.jsdelivr.net/gh/jpswalsh/academicons@1/css/academicons.min.css" as="style" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/jpswalsh/academicons@1/css/academicons.min.css"></noscript>
<link rel="stylesheet" href="assets/css/fontawesome.css?v={_ver('assets/css/fontawesome.css')}">
<link rel="stylesheet" href="assets/css/docs.css?v={_ver('assets/css/docs.css')}">
<link rel="apple-touch-icon" sizes="180x180" href="assets/images/apple-touch-icon-180x180.png">
<link rel="icon" type="image/svg+xml" href="assets/images/favicon.svg">
<link rel="icon" type="image/png" href="assets/images/favicon-32x32.png" sizes="32x32">
{PLAUSIBLE}
</head>
<body>
{masthead(home, author)}

<div id="main" role="main">
{sidebar}
<div class="archive">
  <h1 class="page__title">Projects &amp; Docs</h1>
  <p class="page__meta">{plural(proj_total, 'project', 'projects')} · {plural(kb_total, 'knowledge base', 'knowledge bases')}</p>
  <p>{esc(site.get('tagline', ''))}</p>
  <p class="page__taxonomy docs-filter"><strong>Tags:</strong> {chips} <span class="docs-filter-note" id="filter-note" aria-live="polite"></span></p>
{chr(10).join(sections_html)}
  <p class="docs-empty" id="empty-state">No projects match that tag. <button type="button" class="btn btn--inverse" id="clear-filter">Clear filter</button></p>
</div>
</div>

{footer(home, author, site.get('github', 'https://github.com/abcsds'), today)}
<script src="assets/app.js?v={_ver('assets/app.js')}"></script>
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
