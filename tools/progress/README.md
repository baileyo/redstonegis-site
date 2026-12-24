# Progress & methods pages (usa_lands/progress.html, usa_lands/states/*.html)

Built in a cloud session on 30 Nov 2026. Repo-only: `tools/` is in `.deployignore`.

1. Extract live figures from `usa_lands/index.html` (META, SDATA, About sections, Sources) into a work folder
   (the scripts expect `/home/claude/work/`): `meta.json`, `sdata.json`, `about_secs.json`, `sources_list.json`, `docs.txt`.
2. `python grid_extract.py usa_lands/glo_grid_vNN.txt` (needs numpy, shapely; reads `Y0` from the page).
   Timelines use SDATA record dates, not grid years.
3. `python build.py OUT site` writes `OUT/progress.html` and `OUT/states/<ab>.html`.

Per-state judgments (record totals, parcel share, stages, hours left) are in `data.py`; hours rates in `hours.py`;
Chicago bibliographies in `biblio.py` (SC, VT, OH) and `content2.py` (other state-land states, federal list).

## Refresh in one step

`pip install numpy shapely` then, from the repo root: `python tools/progress/refresh.py .`
It reads `usa_lands/index.html`, `usa_lands/territories.html` and their grid files, rebuilds `usa_lands/progress.html` and
`usa_lands/states/*.html` in place, and ends with `SUBSTANTIVE CHANGES: n file(s)` (dates ignored).
A daily scheduled task runs this and publishes only when n > 0. The per-state judgments in `data.py`
and the hand-written method text in `content.py` / `content2.py` are not refreshed by it.

## Progress over time (added 3 Dec 2026)
- `history.py REPO` rebuilds `history.json` from every day's last saved version of `usa_lands/index.html` (and `territories.html`) in git: records on the map and area coverage per state. Needs the full history (`git fetch --unshallow`). The early-November point (map uploaded by hand before the repo tracked it) is reconstructed as the first saved version less Texas and North Carolina.
- `refresh.py` calls `history.add_point()` each night: today's figures are appended only when they changed. The merged history is also embedded in `usa_lands/progress.html` (`<script id="progress-history">`), and the next run reads it from there, so the nightly task needs to commit only the pages.
- `docs_by_day.txt`: project notes per day per state (the bars). Transcribed by hand from the project's document list; extend it when notes are added.
- `tracker.py` draws the charts (progress.html and each state page) and holds the dated milestones and their sources.
- The merged history is written to `/home/claude/work/history.json` (outside the repo), so a nightly run changes only the pages; `history.json` here is the seed and is updated only by hand (`history.py .`).
- Parcel share (own drawn boundary, from data.py / parcels_federal.csv) is recorded per state from 3 Dec 2026 on, in the same embedded history; earlier shares were not kept.
- The charts open on the "Since the map (Nov)" view; "Whole project" goes back to 28 Jul 2026.
