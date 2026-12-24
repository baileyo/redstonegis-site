# usa_lands/water.html build

Run on the PC that holds `D:\Water_Ownership` (same method as the parcels page):

1. `Combined\build_combined.py` – one GeoPackage of every state's water-right points (`Western_Water_Rights.gpkg`).
2. `Web\scripts\build_web.py json` – `water_coarse.json` (rights per 0.1° cell, kind, in force or not, priority year)
   and `water_years.json` (rights per priority year, state and kind). These two are committed in `usa_lands/`.
3. `build_web.py tiles`, then `build_web.py manifest` – `water_tiles/*.pmtiles` (layer `rights`, zoom 10–13) and
   `water_tiles/manifest.json`, about 500 MB. **Uploaded by hand** to `redstonegis.com/usa_lands/water_tiles/`,
   like the parcel tiles in `usa_lands/tiles/`; they are not kept in this repo.
