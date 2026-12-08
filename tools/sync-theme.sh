#!/usr/bin/env bash
# Refresh the vendored albertobarradas.com theme (Jekyll AcademicPages, compiled).
# The gallery reuses the live site's own CSS, icons, favicons, avatar and author sidebar so
# the two sites look identical. Run this when the main site changes, then commit the diff.
set -euo pipefail

BASE="${THEME_BASE:-https://albertobarradas.com}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
A="$ROOT/assets"

mkdir -p "$A/css" "$A/webfonts" "$A/images" "$ROOT/theme"

fetch() { curl -fsSL --retry 2 -o "$2" "$BASE/$1"; }

fetch assets/css/main.css                       "$A/css/main.css"
fetch assets/css/fontawesome.css                "$A/css/fontawesome.css"
fetch assets/webfonts/fa-solid-900.woff2        "$A/webfonts/fa-solid-900.woff2"
fetch assets/webfonts/fa-brands-400.woff2       "$A/webfonts/fa-brands-400.woff2"
fetch images/favicon.svg                        "$A/images/favicon.svg"
fetch images/favicon-32x32.png                  "$A/images/favicon-32x32.png"
fetch images/apple-touch-icon-180x180.png       "$A/images/apple-touch-icon-180x180.png"
fetch images/profile.png                        "$A/images/profile.png"

# Only woff2 is vendored; drop the ttf fallbacks so the CSS has no dangling urls.
sed -i -E 's#,url\("\.\./webfonts/fa-(solid-900|brands-400)\.ttf"\) format\("truetype"\)##g' "$A/css/fontawesome.css"

# Author sidebar, verbatim from a rendered page (source: the main site's _config.yml author block).
curl -fsSL --retry 2 "$BASE/talks/" | python3 -c '
import re, sys
page = sys.stdin.read()
start = page.find("<div class=\"sidebar sticky\">")
end = page.find("<div class=\"archive\">", start)
if start < 0 or end < 0:
    sys.exit("sync-theme: sidebar markup not found on /talks/")
html = re.sub(r"<!--.*?-->", "", page[start:end], flags=re.S).strip()
html = re.sub(r"https?://[^\"]*/images/profile\.png", "assets/images/profile.png", html)
print(html)
' > "$ROOT/theme/sidebar.html"

echo "theme synced from $BASE"
