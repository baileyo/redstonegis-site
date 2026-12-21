#!/bin/bash
# Runs on the web server. Mode "inspect" only reads.
# Mode "fix": a rule file meant for the scgis/jobs folder was also saved in the account's home folder, where it applies
# to every site and refuses any address with a data or includes folder. If every rule in it is also in scgis/jobs/.htaccess,
# set the home copy aside under a new name (nothing is deleted).
mode="$1"; H="$HOME/.htaccess"; J="$HOME/redstonegis.com/scgis/jobs/.htaccess"
probe() { for u in GWF/data/small.json FireCost/data/b0.json public_lands/leasing/data/ scgis/jobs/data/ scgis/jobs/includes/x analytics/data/; do
  printf '%s  %s\n' "$(curl -s -o /dev/null -w '%{http_code}' "https://redstonegis.com/$u")" "$u"; done; }
echo "== home rule file"; ls -la --time-style=long-iso "$H" 2>/dev/null && cat -A "$H" | cut -c1-200
echo "== scgis/jobs rule file"; cat "$J" | cut -c1-200
echo "== other sites in this account"; ls -d "$HOME"/*/ 2>/dev/null | sed "s#$HOME/##"
echo "== before"; probe
if [ "$mode" = fix ] && [ -f "$H" ]; then
  extra=$(grep -v '^[[:space:]]*#' "$H" | grep -v '^[[:space:]]*$' | grep -v -x -F -f "$J")
  if [ -n "$extra" ]; then echo "The home file has rules that scgis/jobs does not; leaving it alone:"; echo "$extra"; exit 2; fi
  mv "$H" "$HOME/.htaccess.set-aside-2026-12-21" && echo "set aside as .htaccess.set-aside-2026-12-21"
  sleep 2; echo "== after"; probe
fi
