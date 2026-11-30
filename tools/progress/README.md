# Progress & methods pages (GLO/progress.html, GLO/states/*.html)

Built in a cloud session on 30 Nov 2026. Repo-only: `tools/` is in `.deployignore`.

1. Extract live figures from `GLO/index.html` (META, SDATA, About sections, Sources) into a work folder
   (the scripts expect `/home/claude/work/`): `meta.json`, `sdata.json`, `about_secs.json`, `sources_list.json`, `docs.txt`.
2. `python grid_extract.py GLO/glo_grid_vNN.txt` (needs numpy, shapely; reads `Y0` from the page).
   Timelines use SDATA record dates, not grid years.
3. `python build.py OUT site` writes `OUT/progress.html` and `OUT/states/<ab>.html`.

Per-state judgments (record totals, parcel share, stages, hours left) are in `data.py`; hours rates in `hours.py`;
Chicago bibliographies in `biblio.py` (SC, VT, OH) and `content2.py` (other state-land states, federal list).
