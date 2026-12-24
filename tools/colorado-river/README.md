# Colorado River pages (redstonegis.com/coloradoriver)

One scrolling page, `coloradoriver/index.html` with `story.js`, reading the files in `coloradoriver/data/`.
Phase 1 covers the river, how much water there is, and storage.

- `build_data.py <repo>/coloradoriver/data [raw folder]` downloads the flow and reservoir records and rewrites
  `flow.json`, `gages.json`, `storage.json` and the CSV downloads. Run it again to refresh the page; the numbers in the
  text are filled in from the same files. It stops if the gains above Lees Ferry do not add up to its natural flow.
- `build_map.py <inputs> <repo>/coloradoriver/data` makes `map.json` (basin, subbasins, rivers, lakes) from USGS files.
  The inputs are listed at the top of the script. Only needed if the map itself changes.

Update by hand when Reclamation publishes new ones: reservoir capacities (`RES`), the official natural flow workbook
(`NF_OFFICIAL`), and the operating rules quoted in the page text and on the charts.
