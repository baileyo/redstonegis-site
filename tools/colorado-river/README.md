# Colorado River pages (redstonegis.com/coloradoriver)

Two pages read the files in `coloradoriver/data/`: the scrolling story, `coloradoriver/index.html` with `story.js`, and the
explorer, `explore.html` with `explore.js`, which has every layer on one map with a search, a year slider and downloads.
Phase 1 covers the river, how much water there is, and storage. Phase 2 adds the law: who was promised what, a timeline,
use against shares, the ten-year flow at Lee Ferry, tribal rights and the 2027 and 2028 rules.
The section on first rights shows the basin's water rights by date on a year slider, and a few large old ones by name.
Phase 3 adds the canals, aqueducts and tunnels that move the water, and what they carry.
Section 7 adds who uses the water: a flow chart from each state to each use and on to the largest named users, and a list of them.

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
- `build_users.py <repo>/coloradoriver/data <raw folder>` makes `users.json`, `use_by_kind.csv` and `lower_basin_users.csv`. Run it after
  `build_law.py` and `build_moving.py`. It reads each Lower Basin user from Reclamation's yearly Colorado River Accounting and Water Use
  Reports (PDF), so it needs `pdftotext` from poppler-utils, and it stops if a state's users do not add up to the state's total in the
  report. Move `YEARS` on when a new report comes out; if Reclamation changes how it names a user, fix the pattern in `LOW`.
- `export_rights.py <D:\Water_Ownership> <raw folder>` cuts the inputs for `build_rights.py` out of the combined western water rights file
  and Utah's own download. Run it on the PC that holds them; it only reads them. The copies made in December 2026 are in
  `D:\Water_Ownership\Colorado_River\rights_extract`. New Mexico's map files have no priority dates, so its dates are a separate input,
  `nm_priority_dates.csv`, read in December 2026 from the State Engineer's page for each right.
- `build_rights.py <repo>/coloradoriver/data <raw folder>` makes `rights.bin`, `rights.json` and `rights_by_year.csv`, and the explorer's
  `explore.json`, `explore_points.bin` and `explore_text.bin` (gzip: the page unpacks them). Run it after
  `build_map.py`. The rules for what counts as confirmed, claimed or left out are at the top of the script. The named rights,
  the tribal rights and the words about each canal are typed in by hand in `named.json`, from the decree and Colorado's records.
- `build_map.py <inputs> <repo>/coloradoriver/data` makes `map.json`. Rivers and lakes are fetched from the USGS National
  Hydrography Dataset map service (hydro.nationalmap.gov); basins, state lines and sea come from the files listed at the
  top of the script. Only needed if the map itself changes.

The map is drawn with OpenLayers and proj4 in Albers Equal Area Conic (parallels 29.5 and 45.5, meridian -111, NAD83).
`map.json` is in those metres and carries the definition in `crs`; gages and reservoirs stay in longitude and latitude.

The server tells browsers to keep `.js` files for 30 days, so change `v` in `story.js?v=` in `index.html` whenever `story.js`
changes, and in `explore.html` for `explore.js`. The data files are checked for changes on every visit.

Update by hand when Reclamation publishes new ones: reservoir capacities (`RES`), the official natural flow workbook
(`NF_OFFICIAL`), and the operating rules quoted in the page text and on the charts,
including the status of the lower states' agreement and the lawsuits in the "rules" passage (as of December 2026).
