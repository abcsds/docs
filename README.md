# docs.albertobarradas.com

A gallery hub for [Alberto Barradas](https://albertobarradas.com)'s public-facing projects
and scientific knowledge bases. Served via GitHub Pages at **docs.albertobarradas.com**.

Two kinds of content:

1. **Projects** — outbound cards that link to each project's own page / repo. Nothing is copied.
2. **Knowledge bases** — long-form scientific documentation (already-rendered static HTML),
   hosted here under `kbs/<slug>/`.

## How it works

`site.toml` is the hand-edited source of truth. `generate.py` reads it and emits `index.html`,
then copies `assets/`, `kbs/`, and `CNAME` into the output. The build is wrapped in a flake so
it is reproducible and CI-friendly.

**Look and feel** is the [albertobarradas.com](https://albertobarradas.com) theme (AcademicPages),
not a lookalike. The page is the theme's `archive` layout: masthead, author sidebar, `.archive`
column, `grid__item` cards and footer, styled by vendored copies of the live site's compiled
`assets/css/main.css`, `assets/css/fontawesome.css`, webfonts, favicons and avatar. The author
sidebar is copied verbatim from the live site into `theme/sidebar.html`; masthead and footer markup
in `generate.py` mirror the main site's `_includes/masthead.html` and `_includes/footer.html`.
`assets/css/docs.css` only adds what the theme lacks (card grid that survives filtering, tag filter,
permalink copy). `assets/app.js` reimplements the main site's `main.min.js` behaviour (greedy nav,
theme toggle, Follow button, fixed-footer spacing) without jQuery.
When the main site's theme or author profile changes, refresh the copies and commit the diff:

```sh
tools/sync-theme.sh
```

```sh
nix build              # -> ./result  (deployable static site)
# or, without nix:
python3 generate.py . result
xdg-open result/index.html
```

## Add a project

Append a block to `site.toml`:

```toml
[[project]]
section = "showcase"   # showcase | creative | science | archive
title   = "My Thing"
blurb   = "One sentence."
url     = "https://abcsds.github.io/MyThing/"   # where the card clicks through to
repo    = "abcsds/MyThing"                       # adds a "Code ↗" link
tags    = ["Rust", "TUI"]
```

## Add a knowledge base

1. Copy the already-rendered static folder into `kbs/<slug>/` (must contain `index.html`).
2. Add a block:

```toml
[[kb]]
section = "knowledge_bases"
title   = "My KB"
blurb   = "One sentence."
slug    = "my-kb"          # must match the kbs/ folder name
tags    = ["HRV"]
```

> KBs are public scientific documentation — review each for private/unpublished content and
> third-party copyrighted PDFs before adding. (Hosted PDFs of papers should be replaced with
> DOI links.)

## Deploy

`.github/workflows/deploy.yml` builds with `nix build` and publishes to GitHub Pages on push to
`main`/`master`. It also accepts a `repository_dispatch` of type `docs-refresh` so a source
project can trigger a rebuild when its docs update (phase 2).
