#!/usr/bin/env bash
# Refresh the vendored albertobarradas.com theme (Jekyll AcademicPages, compiled).
# The gallery reuses the live site's own CSS, icons and favicons so masthead, colours and
# footer stay identical. Run this when the main site's theme changes, then commit the diff.
set -euo pipefail

BASE="${THEME_BASE:-https://albertobarradas.com}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
A="$ROOT/assets"

mkdir -p "$A/css" "$A/webfonts" "$A/images"

fetch() { curl -fsSL --retry 2 -o "$2" "$BASE/$1"; }

fetch assets/css/main.css                       "$A/css/main.css"
fetch assets/css/fontawesome.css                "$A/css/fontawesome.css"
fetch assets/webfonts/fa-solid-900.woff2        "$A/webfonts/fa-solid-900.woff2"
fetch assets/webfonts/fa-brands-400.woff2       "$A/webfonts/fa-brands-400.woff2"
fetch images/favicon.svg                        "$A/images/favicon.svg"
fetch images/favicon-32x32.png                  "$A/images/favicon-32x32.png"
fetch images/apple-touch-icon-180x180.png       "$A/images/apple-touch-icon-180x180.png"

# Only woff2 is vendored; drop the ttf fallbacks so the CSS has no dangling urls.
sed -i -E 's#,url\("\.\./webfonts/fa-(solid-900|brands-400)\.ttf"\) format\("truetype"\)##g' "$A/css/fontawesome.css"

echo "theme synced from $BASE"
