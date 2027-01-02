#!/bin/bash
# Runs on the web server before every upload: puts the login on public_lands/leasing/colorado/, pages and data alike.
# The accounts come in on stdin as "name:hash" lines (hashes from "openssl passwd -6"). They are kept outside the web folder, never in the repo.
# With no accounts the folder is closed to everyone, so nothing there can be seen before a password is set.
set -eu
DIR="${SITE_DIR:-$HOME/redstonegis.com}/public_lands/leasing/colorado"
USERS="${USERS_FILE:-$HOME/.redstonegis_colorado_users}"
mkdir -p "$DIR"
cat > "$USERS.new"
if [ -s "$USERS.new" ]; then
  chmod 644 "$USERS.new" && mv "$USERS.new" "$USERS"
  rule="AuthType Basic
AuthName \"Colorado Lease and Wildlife Review\"
AuthUserFile \"$USERS\"
Require valid-user"
  echo "Login on, $(wc -l < "$USERS") account(s)"
else
  rm -f "$USERS.new"
  rule="Require all denied"
  echo "No accounts are set, so the Colorado pages are closed"
fi
cat > "$DIR/.htaccess.new" <<EOF
# Written by .github/leasing-colorado/login.sh on every deploy
$rule
Options -Indexes
<IfModule mod_headers.c>
  Header always set Cache-Control "private, no-cache"
  Header always set X-Robots-Tag "noindex, nofollow"
</IfModule>
<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE application/json
</IfModule>
EOF
chmod 644 "$DIR/.htaccess.new" && mv "$DIR/.htaccess.new" "$DIR/.htaccess"
