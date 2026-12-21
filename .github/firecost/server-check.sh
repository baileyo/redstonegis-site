#!/bin/bash
# Runs on the web server. Mode "inspect" only reads.
mode="$1"; cd "$HOME/redstonegis.com" || exit 1
echo "== rule files (site root and one level down), newest first"
ls -la --time-style=long-iso .htaccess 2>/dev/null
find . -maxdepth 3 -name '.htaccess' -printf '%TY-%Tm-%Td %TH:%TM  %s bytes  %p\n' | sort -r
echo "== rule file above the site folder, if any"
ls -la --time-style=long-iso "$HOME/.htaccess" 2>/dev/null || echo none
echo "== lines that mention data, or deny or rewrite"
for f in "$HOME/.htaccess" $(find . -maxdepth 3 -name '.htaccess'); do
  [ -f "$f" ] || continue
  echo "-- $f"; grep -n -i -E 'data|deny|denied|forbidden|RedirectMatch|RewriteRule|RewriteCond|\[F' "$f" | cut -c1-200
done
echo "== folders named data and their permissions"
find . -maxdepth 3 -type d -name data -printf '%m %u:%g %TY-%Tm-%Td  %p\n'
ls -ld --time-style=long-iso . FireCost GWF 2>/dev/null
