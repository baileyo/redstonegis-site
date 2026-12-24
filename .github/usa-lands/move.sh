#!/bin/bash
# Runs on the web server before every upload. The land maps moved from /GLO/ to /usa_lands/ in December 2026.
# Most of their files (map tiles, name index, water rights tiles) are only on the server, so the first run renames
# the whole folder there. After that it only makes sure old /GLO/ addresses still forward to the same page in /usa_lands/.
# If the first run's checks fail, the folder is put back and the upload stops.
set -eu
cd "${SITE_DIR:-$HOME/redstonegis.com}"
URL="${SITE_URL:-https://redstonegis.com}"
RULE='RedirectMatch 301 ^/GLO(/.*)?$ /usa_lands$1'
moved=no

if [ -e GLO/index.html ]; then
  if [ -e usa_lands ]; then
    echo "Both GLO/index.html and usa_lands/ are on the server. Not touching either; sort this out by hand."; exit 1
  fi
  mv GLO usa_lands
  moved=yes
  echo "Renamed GLO to usa_lands"
fi

mkdir -p GLO
[ "$(cat GLO/.htaccess 2>/dev/null || true)" = "$RULE" ] || echo "$RULE" > GLO/.htaccess
[ "$moved" = yes ] || exit 0

fetch() { curl -s -o /dev/null -m 30 --retry 4 --retry-delay 10 -w "$1" "$URL/$2" || true; }
page=$(fetch '%{http_code}' usa_lands/index.html)
state=$(fetch '%{http_code}' usa_lands/states/tx.html)
old=$(fetch '%{http_code} %{redirect_url}' 'GLO/states/tx.html?a=1')
echo "usa_lands/index.html: $page; usa_lands/states/tx.html: $state; GLO/states/tx.html?a=1: $old"
if [ "$page" = 200 ] && [ "$state" = 200 ] && [ "$old" = "301 $URL/usa_lands/states/tx.html?a=1" ]; then
  echo "Move checked"; exit 0
fi
rm GLO/.htaccess && rmdir GLO && mv usa_lands GLO
echo "The checks failed, so the folder is back at GLO and nothing was uploaded."
exit 1
