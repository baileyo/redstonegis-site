# Colorado River pages (redstonegis.com/coloradoriver)

One scrolling page, `coloradoriver/index.html` with `story.js`, reading the files in `coloradoriver/data/`.
Phase 1 covers the river, how much water there is, and storage. Phase 2 adds the law: who was promised what, a timeline,
use against shares, the ten-year flow at Lee Ferry, tribal rights and the 2027 and 2028 rules.
Phase 3 adds the canals, aqueducts and tunnels that move the water, and what they carry.

- `build_data.py <repo>/coloradoriver/data [raw folder]` downloads the flow and reservoir records and rewrites
  `flow.json`, `gages.json`, `storage.json` and the CSV downloads. Run it again to refresh the page; the numbers in the
  text are filled in from the same files. It stops if the gains above Lees Ferry do not add up to its natural flow.
- `build_law.py <repo>/coloradoriver/data [raw folder]` makes `law.json`, `use_by_state.csv` and `lee_ferry_ten_year.csv` from
  Reclamation's consumptive use workbooks. Run it after `build_data.py`, whose `flow.json` it reads. The workbook addresses carry a
  version number, so change them when Reclamation posts a new one. `events.json`, the timeline, is written by hand.
- `build_moving.py <repo>/coloradoriver/data <raw folder>` makes `moving.json`, `lower_canals.csv`, `upper_basin_exports.csv`,
  `tunnels.csv` and `colorado_tunnels_by_year.csv`. Run it after `build_map.py` and `build_law.py`. It follows the stream at each tunnel's intake down to the river and
  stops if any canal or tunnel is left loose. Reclamation's lower river accounts (`MWD`, `CAP`, `IID`, `CVWD`, `SNWA`) and the Utah
  and New Mexico tunnel volumes (`T_`) are typed in by hand: add a year to each, and move `YEARS` and `TEN`, when new reports come out.
- `build_map.py <inputs> <repo>/coloradoriver/data` makes `map.json`. Rivers and lakes are fetched from the USGS National
  Hydrography Dataset map service (hydro.nationalmap.gov); basins, state lines and sea come from the files listed at the
  top of the script. Only needed if the map itself changes.

The map is drawn with OpenLayers and proj4 in Albers Equal Area Conic (parallels 29.5 and 45.5, meridian -111, NAD83).
`map.json` is in those metres and carries the definition in `crs`; gages and reservoirs stay in longitude and latitude.

The server tells browsers to keep `.js` files for 30 days, so change `v` in `story.js?v=` in `index.html` whenever `story.js`
changes. The data files are checked for changes on every visit.

Update by hand when Reclamation publishes new ones: reservoir capacities (`RES`), the official natural flow workbook
(`NF_OFFICIAL`), and the operating rules quoted in the page text and on the charts,
including the status of the lower states' agreement and the lawsuits in the "rules" passage (as of December 2026).
