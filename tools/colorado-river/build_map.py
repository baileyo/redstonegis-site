"""Basin map layers for redstonegis.com/coloradoriver (coloradoriver/data/map.json).

Inputs, unpacked under one folder (first argument), all from https://prd-tnm.s3.amazonaws.com/StagedProducts/:
  wbd14/, wbd15/        Hydrography/WBD/HU2/Shape/WBD_14_HU2_Shape.zip and WBD_15_HU2_Shape.zip
  streaml010g*/         Small-scale/data/Hydrography/streaml010g.gdb_nt00891.tar.gz   (1:1,000,000 streams)
  wtrbdyp010g*/         Small-scale/data/Hydrography/wtrbdyp010g.gdb_nt00892.tar.gz   (1:1,000,000 water bodies)
Needs: pip install geopandas pyogrio

    python build_map.py <folder with the inputs> <repo>/coloradoriver/data
"""
import glob, json, os, sys, warnings
import geopandas as gpd, pandas as pd, pyogrio, shapely
from shapely.geometry import mapping
from shapely.ops import linemerge, unary_union
warnings.filterwarnings('ignore')

src, out = sys.argv[1], sys.argv[2]
ALBERS = 5070

# Subbasins. Hydrologic region 15 also holds 1508 (Sonora), whose streams reach the Gulf of California
# on their own and never meet the Colorado, so it is left out.
hu = pd.concat([gpd.read_file(f'{src}/wbd{r}/Shape/WBDHU4.shp') for r in (14, 15)])
hu = hu[hu.huc4 != '1508'].to_crs(ALBERS).reset_index(drop=True)
hu['geometry'] = shapely.coverage_simplify(shapely.force_2d(hu.geometry.values), 700)
hu['basin'] = hu.huc4.str[:2].map({'14': 'upper', '15': 'lower'})
up, lo = (unary_union(hu[hu.basin == b].geometry.values).buffer(0) for b in ('upper', 'lower'))
divide = up.boundary.intersection(lo.boundary)
divide = linemerge([g for g in getattr(divide, 'geoms', [divide]) if g.length > 0 and 'Line' in g.geom_type])

RIVERS = {  # name: line class (3 main stem, 2 large tributary, 1 other)
 'Colorado River': 3, 'Green River': 2, 'San Juan River': 2, 'Gila River': 2,
 'Yampa River': 1, 'White River': 1, 'Gunnison River': 1, 'Dolores River': 1, 'Little Colorado River': 1,
 'Little Snake River': 1, 'Blacks Fork': 1, 'New Fork River': 1, 'Animas River': 1, 'Price River': 1,
 'San Rafael River': 1, 'Duchesne River': 1, 'Escalante River': 1, 'Dirty Devil River': 1, 'Fremont River': 1,
 'Uncompahgre River': 1, 'San Miguel River': 1, 'Roaring Fork River': 1, 'Eagle River': 1, 'Paria River': 1,
 'Virgin River': 1, 'Muddy River': 1, 'Bill Williams River': 1, 'Salt River': 1, 'Verde River': 1,
 'San Pedro River': 1, 'Santa Cruz River': 1, 'San Francisco River': 1, 'Kanab Creek': 1, 'Puerco River': 1}
st = pyogrio.read_dataframe(glob.glob(f'{src}/streaml010g*/*.gdb')[0], bbox=(-116.5, 31, -105.5, 43.6),
                            where="Region IN (14,15) AND Feature<>'Canal' AND Name IN (%s)" % ','.join(f"'{n}'" for n in RIVERS))
st = st.to_crs(ALBERS)
rivers = []
for name, g in st.groupby('Name'):
    line = unary_union(shapely.force_2d(g.geometry.values))
    line = linemerge(line) if line.geom_type != 'LineString' else line
    parts = list(getattr(line, 'geoms', [line]))
    # another White River runs in Arizona: for shared names keep only the connected system holding most of the length
    grp = gpd.GeoSeries([unary_union([p.buffer(1500) for p in parts])], crs=ALBERS).explode(index_parts=False)
    best = max(grp, key=lambda a: sum(p.length for p in parts if a.contains(p)))
    keep = [p for p in parts if best.contains(p)] if name in ('White River', 'Muddy River') else parts
    rivers.append(dict(name=name, cls=RIVERS[name], geometry=shapely.simplify(shapely.MultiLineString(keep), 250)))
    print(f'{name:24s} {sum(p.length for p in keep)/1609:7.0f} mi of {line.length/1609:.0f}')
rivers = gpd.GeoDataFrame(rivers, crs=ALBERS)

LAKES = ['Lake Mead', 'Lake Powell', 'Flaming Gorge Reservoir', 'Lake Mohave', 'Lake Havasu', 'Strawberry Reservoir',
 'Navajo Reservoir', 'Theodore Roosevelt Lake', 'Blue Mesa Reservoir', 'San Carlos Reservoir', 'Fontenelle Reservoir',
 'Lake Granby', 'Lake Pleasant', 'McPhee Reservoir', 'Dillon Reservoir', 'Green Mountain Reservoir', 'Ruedi Reservoir']
wb = pyogrio.read_dataframe(glob.glob(f'{src}/wtrbdyp010g*/*.gdb')[0], bbox=(-116.5, 31, -105.5, 43.6),
                            where='Region IN (14,15) AND Area_sq_mi>0.5').to_crs(ALBERS)
print('lakes missing from source by name:', [n for n in LAKES if n not in set(wb.Name)])
wb = wb[wb.Name.isin(LAKES)].dissolve('Name').reset_index()
wb['geometry'] = shapely.simplify(shapely.force_2d(wb.geometry.values), 120)

def rnd(o):
    return round(o, 4) if isinstance(o, float) else [rnd(x) for x in o] if isinstance(o, (list, tuple)) else o
def fc(df, props):
    df = df.to_crs(4326)
    return {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {k: r[k] for k in props},
         'geometry': {'type': r.geometry.geom_type, 'coordinates': rnd(mapping(r.geometry)['coordinates'])}} for _, r in df.iterrows()]}
hu['sqmi'] = (hu.areasqkm * 0.386102).round().astype(int)
whole = gpd.GeoDataFrame({'basin': ['upper', 'lower']}, geometry=[up, lo], crs=ALBERS)
d = {'subbasins': fc(hu, ['huc4', 'name', 'basin', 'sqmi']), 'basins': fc(whole, ['basin']),
     'divide': fc(gpd.GeoDataFrame({'k': [1]}, geometry=[divide], crs=ALBERS), ['k']),
     'rivers': fc(rivers, ['name', 'cls']), 'lakes': fc(wb.rename(columns={'Name': 'name'}), ['name'])}
os.makedirs(out, exist_ok=True)
json.dump(d, open(f'{out}/map.json', 'w'), separators=(',', ':'))
print('sq mi upper, lower:', hu.groupby('basin').sqmi.sum().to_dict(), '| bytes', os.path.getsize(f'{out}/map.json'))
