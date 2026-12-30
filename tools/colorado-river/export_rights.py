"""Cut the inputs for build_rights.py out of the water rights files on the PC. Reads only; standard library.

    python export_rights.py D:\\Water_Ownership <raw folder>
"""
import csv, gzip, os, sqlite3, sys
from pathlib import Path

root, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
COLS = 'state,source_dataset,feature_type,right_id,right_kind,right_type,status_class,status,water_source_type,source_name,priority_date,priority_year,filed_date,use,owner,flow_cfs,volume_af,acres,lon,lat'
db = sqlite3.connect((root / 'Combined' / 'Western_Water_Rights.gpkg').resolve().as_uri() + '?mode=ro&immutable=1', uri=True)
with gzip.open(out / 'rights.csv.gz', 'wt', encoding='utf-8', newline='') as f:
    w = csv.writer(f); w.writerow(COLS.split(',')); n = 0
    for r in db.execute(f"SELECT {COLS} FROM water_rights WHERE state IN ('WY','CO','UT','NM','AZ','NV','CA') AND lon BETWEEN -116.6 AND -105.4 AND lat BETWEEN 30.9 AND 43.8"):
        w.writerow(r); n += 1
print(n, 'rows from the combined file')
KEEP = ['WRNUM', 'STATUS', 'TYPE_OF_RIGHT', 'TYPE', 'PRIORITY', 'USES', 'CFS', 'ACFT', 'OWNER', 'SOURCE', 'lon', 'lat']
with open(root / 'Utah_Water_Ownership' / 'ut_points_of_diversion.csv', encoding='utf-8-sig', errors='replace') as src, gzip.open(out / 'ut_raw.csv.gz', 'wt', encoding='utf-8', newline='') as f:
    w = csv.writer(f); w.writerow(KEEP); n = 0
    for r in csv.DictReader(src):
        w.writerow([r[k] for k in KEEP]); n += 1
print(n, 'rows from Utah')
