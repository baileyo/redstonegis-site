"""Basin map layers for redstonegis.com/coloradoriver (coloradoriver/data/map.json).

Rivers and lakes come straight from the USGS National Hydrography Dataset map service (NHD below):
  layer 4  Flowline - Small Scale   medium resolution (1:100,000), with NHDPlus names and mean flow
  layer 12 Waterbody - Large Scale  high resolution (1:24,000)
Other inputs, unpacked under one folder (first argument):
  wbd14/, wbd15/   https://prd-tnm.s3.amazonaws.com/StagedProducts/Hydrography/WBD/HU2/Shape/WBD_14_HU2_Shape.zip and WBD_15_...
  states-10m.json  U.S. states, from the npm package us-atlas@3 (Census Bureau)
  ne/              ne_10m_ocean, ne_10m_admin_1_states_provinces_lines and ne_10m_admin_0_boundary_lines_land (.geojson),
                   from https://github.com/nvkelso/natural-earth-vector/tree/master/geojson
NHD answers are kept in <folder>/nhd/; delete that folder to download them again.
Needs: pip install geopandas pyogrio

    python build_map.py <folder with the inputs> <repo>/coloradoriver/data

map.json holds metres in the page's own projection, CRS below, not longitude and latitude. story.js has the same definition.
"""
import hashlib, json, os, sys, time, urllib.parse, urllib.request, warnings
import geopandas as gpd, pandas as pd, shapely
from shapely.geometry import box, mapping, shape
from shapely.ops import linemerge, unary_union
warnings.filterwarnings('ignore')

src, out = sys.argv[1], sys.argv[2]
NHD = 'https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer'
# Albers Equal Area Conic with the standard parallels used for U.S. maps, centred on the basin so that north is up
CRS = '+proj=aea +lat_0=23 +lon_0=-111 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs'

def nhd(layer, where, fields, **extra):
    """Every feature of an NHD layer that matches, in CRS."""
    rows, page = [], 1000
    keep = f'{src}/nhd/{layer}-{hashlib.md5(repr((where, fields, extra)).encode()).hexdigest()[:10]}.json'
    if os.path.exists(keep): rows = json.load(open(keep))
    while not os.path.exists(keep):
        p = dict(where=where, outFields=fields, outSR=4326, f='geojson', orderByFields='OBJECTID', geometryPrecision=6,
                 resultOffset=len(rows), resultRecordCount=page, **extra)
        for wait in (3, 10, 30, None):
            try:
                with urllib.request.urlopen(f'{NHD}/{layer}/query?' + urllib.parse.urlencode(p), timeout=120) as r:
                    got = json.load(r)['features']
                break
            except Exception as e:
                if wait is None: raise
                print('  retrying:', e); time.sleep(wait)
        rows += got
        if len(got) < page:
            os.makedirs(f'{src}/nhd', exist_ok=True); json.dump(rows, open(keep, 'w'))
    print(f'NHD layer {layer}: {len(rows)} features')
    return gpd.GeoDataFrame.from_features(rows, crs=4326).to_crs(CRS)

# ---------- basins ----------
# Hydrologic region 15 also holds 1508 (Sonora), whose streams reach the Gulf of California on their own and never meet
# the Colorado, so it is left out.
hu = pd.concat([gpd.read_file(f'{src}/wbd{r}/Shape/WBDHU4.shp') for r in (14, 15)])
hu = hu[hu.huc4 != '1508'].to_crs(CRS).reset_index(drop=True)
hu['geometry'] = shapely.coverage_simplify(shapely.force_2d(hu.geometry.values), 300)
hu['basin'] = hu.huc4.str[:2].map({'14': 'upper', '15': 'lower'})
up, lo = (unary_union(hu[hu.basin == b].geometry.values).buffer(0) for b in ('upper', 'lower'))
def whole(g):   # without the pinholes that simplifying leaves
    return unary_union([shapely.Polygon(q.exterior, [h for h in q.interiors if shapely.Polygon(h).area > 5e6]) for q in getattr(g, 'geoms', [g]) if q.area > 5e6])
up, lo = whole(up), whole(lo)
divide = up.boundary.intersection(lo.boundary)
divide = linemerge([g for g in getattr(divide, 'geoms', [divide]) if g.length > 0 and 'Line' in g.geom_type])
basin = shapely.union(up, lo)

# ---------- rivers ----------
RIVERS = {  # name: line class (3 main stem, 2 large tributary, 1 other)
 'Colorado River': 3, 'Green River': 2, 'San Juan River': 2, 'Gila River': 2,
 'Yampa River': 1, 'White River': 1, 'Gunnison River': 1, 'Dolores River': 1, 'Little Colorado River': 1,
 'Little Snake River': 1, 'Blacks Fork': 1, 'New Fork River': 1, 'Animas River': 1, 'Price River': 1,
 'San Rafael River': 1, 'Duchesne River': 1, 'Escalante River': 1, 'Dirty Devil River': 1, 'Fremont River': 1,
 'Uncompahgre River': 1, 'San Miguel River': 1, 'Roaring Fork River': 1, 'Eagle River': 1, 'Paria River': 1,
 'Virgin River': 1, 'Muddy River': 1, 'Bill Williams River': 1, 'Salt River': 1, 'Verde River': 1,
 'San Pedro River': 1, 'Santa Cruz River': 1, 'San Francisco River': 1, 'Kanab Creek': 1, 'Puerco River': 1}
ONE_REGION = {'White River': '14', 'Muddy River': '15'}   # another river of the same name runs in the other region
MIN_CFS = 100   # other streams are drawn where their mean flow (QE_MA, cubic feet per second) is at least this
names = ','.join(f"'{n}'" for n in RIVERS)
fl = pd.concat([nhd(4, f"VPUID='{r}' AND (GNIS_NAME IN ({names}) OR (QE_MA>={MIN_CFS} AND FTYPE<>'CanalDitch' AND FTYPE<>'Pipeline'))",
                    'GNIS_NAME,FTYPE,VPUID,QE_MA,Divergence,LevelPathI') for r in ('14', '15')])
fl = fl[fl.intersects(basin.buffer(2000))]
fl['name'] = [n if n in RIVERS and ONE_REGION.get(n, v) == v else '' for n, v in zip(fl.GNIS_NAME, fl.VPUID)]
# reaches without a name, such as the old lakebed at the head of Lake Powell, take the name of the river they carry on
paths = fl[(fl.name != '') & (fl.Divergence != 2)].groupby('LevelPathI').name.agg(lambda n: n.value_counts().index[0])
blank = (fl.name == '') & (fl.GNIS_NAME.fillna('').str.strip() == '') & (fl.Divergence != 2)
fl.loc[blank, 'name'] = fl.loc[blank, 'LevelPathI'].map(paths).fillna('')
fl = fl[(fl.name != '') | ((fl.QE_MA >= MIN_CFS) & (fl.Divergence != 2))]
rivers = []
for name, g in fl.groupby('name'):
    line = unary_union(shapely.force_2d(g.geometry.values))
    line = linemerge(line) if line.geom_type != 'LineString' else line
    rivers.append(dict(name=name, cls=RIVERS.get(name, .5), geometry=shapely.simplify(line, 40 if RIVERS.get(name, 0) > 1 else 80)))
    print(f'  {name or "(other streams)":24s} {line.length/1609.344:7.0f} mi in {len(getattr(line, "geoms", [line]))} parts')
rivers = gpd.GeoDataFrame(rivers, crs=CRS)

# ---------- lakes ----------
MIN_LAKE = 2   # square kilometres
W, S, E_, N = gpd.GeoSeries([basin], crs=CRS).to_crs(4326).total_bounds
wb = nhd(12, f'AREASQKM>={MIN_LAKE} AND FTYPE IN (390,436)', 'GNIS_NAME,FTYPE,FCODE,AREASQKM,FDATE',
         geometry=f'{W},{S},{E_},{N}', geometryType='esriGeometryEnvelope', inSR=4326, spatialRel='esriSpatialRelIntersects')
wb = wb[wb.representative_point().within(basin.buffer(2000))]
# drop intermittent lakes, tailings, treatment, cooling and evaporation ponds
wb = wb[~wb.FCODE.isin([39001, 39005, 39006, 43604, 43605, 43606, 43607, 43608, 43609, 43618, 43619, 43623, 43624, 43625, 43626])]
wb['geometry'] = shapely.make_valid(shapely.force_2d(wb.geometry.values))
wb['name'] = wb.GNIS_NAME.fillna('').str.strip()
wb['key'] = [n or f'-{i}' for i, n in enumerate(wb.name)]
wb = wb.dissolve('key', aggfunc={'name': 'first', 'AREASQKM': 'sum', 'FCODE': 'first', 'FDATE': 'max'}).sort_values('AREASQKM', ascending=False)
print(wb.head(40).drop(columns='geometry').to_string())
wb['geometry'] = shapely.simplify(wb.geometry.values, 40)

# ---------- states, border and sea ----------
frame = box(*basin.bounds).buffer(1_500_000, join_style='mitre')
def lines(path):
    g = gpd.read_file(path).to_crs(4326).cx[-130:-88, 18:55].explode(index_parts=False)
    return shapely.segmentize(g.geometry.values, .2)     # so that parallels curve as they should
topo = json.load(open(f'{src}/states-10m.json')); k, t = topo['transform']['scale'], topo['transform']['translate']
used = {}   # arc: how many states use it
def count(a):
    for x in a:
        if isinstance(x, list): count(x)
        else: used[x if x >= 0 else ~x] = used.get(x if x >= 0 else ~x, 0) + 1
for s in topo['objects']['states']['geometries']: count(s['arcs'])
arcs = []
for i, a in enumerate(topo['arcs']):
    x = y = 0; pts = []
    for dx, dy in a: x += dx; y += dy; pts.append((x * k[0] + t[0], y * k[1] + t[1]))
    if used.get(i) == 2 and len(set(pts)) > 1: arcs.append(shapely.LineString(pts))
ne = f'{src}/ne/ne_10m_'
mex = gpd.read_file(ne + 'admin_1_states_provinces_lines.geojson'); mex = mex[mex.ADM0_NAME == 'Mexico'].cx[-118:-104, 26:33]
state = gpd.GeoSeries([*shapely.segmentize(arcs, .2), *mex.geometry], crs=4326).cx[-130:-88, 18:55].to_crs(CRS)
nation = gpd.GeoSeries(lines(ne + 'admin_0_boundary_lines_land.geojson'), crs=4326).to_crs(CRS)
sea = gpd.read_file(ne + 'ocean.geojson').clip(box(-130, 18, -88, 55)).explode(index_parts=False)
sea = gpd.GeoSeries(shapely.segmentize(sea.geometry.values, .5), crs=4326).to_crs(CRS)
ctx = lambda s, tol: shapely.simplify(unary_union(s.values), tol).intersection(frame)

def rnd(o):
    return round(o / 10) * 10 if isinstance(o, float) else [rnd(x) for x in o] if isinstance(o, (list, tuple)) else o
def fc(df, props):
    return {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {k: r[k] for k in props},
         'geometry': {'type': r.geometry.geom_type, 'coordinates': rnd(mapping(r.geometry)['coordinates'])}} for _, r in df.iterrows()]}
one = lambda kind, g: gpd.GeoDataFrame({'kind': kind}, geometry=g, crs=CRS)
hu['sqmi'] = (hu.areasqkm * 0.386102).round().astype(int)
d = {'crs': CRS, 'subbasins': fc(hu, ['huc4', 'name', 'basin', 'sqmi']),
     'basins': fc(gpd.GeoDataFrame({'basin': ['upper', 'lower']}, geometry=[up, lo], crs=CRS), ['basin']),
     'divide': fc(one(['divide'], [divide]), ['kind']),
     'rivers': fc(rivers, ['name', 'cls']), 'lakes': fc(wb, ['name']),
     'context': fc(one(['sea', 'state', 'nation'], [ctx(sea, 500), ctx(state, 150), ctx(nation, 150)]), ['kind'])}
os.makedirs(out, exist_ok=True)
json.dump(d, open(f'{out}/map.json', 'w'), separators=(',', ':'))
print({k: len(json.dumps(v)) // 1000 for k, v in d.items()})
print('sq mi upper, lower:', hu.groupby('basin').sqmi.sum().to_dict(), '| bytes', os.path.getsize(f'{out}/map.json'))
