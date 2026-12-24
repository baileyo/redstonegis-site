# redstonegis.com

Source for redstonegis.com. Every push to `main` uploads changed files to DreamHost
(`.github/workflows/deploy.yml`). Nothing on the server is ever deleted by a deploy.

Paths listed in `.deployignore` are never touched by the deploy.

The GLO map's tiles (`usa_lands/d/`) and name index (`usa_lands/n/`) are about 300 MB, so only the files
changed since the first hand upload are committed here (the Texas update of November 2026).
Everything else in those folders lives only on the server and stays there.

Required repo secrets: `DEPLOY_KEY` (private SSH key), `DEPLOY_HOST`, `DEPLOY_USER`.

The "All maps" menu on every GLO page comes from `usa_lands/nav.js`. To add a page, add it to the
`MENU` list there, and give the new page the two lines described at the top of that file.

The land maps were at `/GLO/` until December 2026. Old `/GLO/` addresses forward to the same page in `/usa_lands/`;
`.github/usa-lands/move.sh` keeps that rule in place. Upload files by hand to `usa_lands/`, never to `GLO/`.
