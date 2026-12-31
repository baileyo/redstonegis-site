#!/usr/bin/env python3
"""Download Colorado Parks and Wildlife's Species Activity Mapping (SAM) layers.

    python cpw.py OUT      OUT gets <layer id>.geojson for every polygon and line layer, and layers.json
"""
import concurrent.futures, json, os, sys, time, urllib.parse, urllib.request

SERVICE = 'https://services5.arcgis.com/ttNGmDvKQA7oeDQ3/arcgis/rest/services/CPWSpeciesData/FeatureServer'


def get(path, **q):
    url = SERVICE + path + '?' + urllib.parse.urlencode(dict(f='json', **q) if 'f' not in q else q)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                d = json.load(r)
            if 'error' in d:
                raise RuntimeError(d['error'])
            return d
        except Exception as e:
            if attempt == 4:
                raise RuntimeError('%s: %s' % (url, e))
            time.sleep(3 * 2 ** attempt)


def layer(lid):
    """every feature of a layer in longitude and latitude, and its description"""
    info = get('/%d' % lid)
    oid = info['objectIdField']
    want = get('/%d/query' % lid, where='1=1', returnCountOnly='true')['count']
    features, page = [], min(info.get('maxRecordCount') or 1000, 1000)
    while len(features) < want:
        # very detailed polygons can be too much for one answer, so the page gets smaller when the service gives up
        try:
            d = get('/%d/query' % lid, where='1=1', outFields='*', outSR=4326, orderByFields=oid, resultOffset=len(features), resultRecordCount=page,
                    geometryPrecision=6, f='geojson')
        except RuntimeError:
            if page == 1:
                raise
            page = max(1, page // 5)
            continue
        if not d['features']:
            break
        features += d['features']
    if len(features) != want:
        raise RuntimeError('layer %d: %d of %d features' % (lid, len(features), want))
    return info, features


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    layers = [l for l in get('')['layers'] if l.get('type', 'Feature Layer') == 'Feature Layer']

    def one(l):
        info, features = layer(l['id'])
        with open(os.path.join(out, '%d.geojson' % l['id']), 'w', encoding='utf-8') as fh:
            json.dump({'type': 'FeatureCollection', 'features': features}, fh, separators=(',', ':'))
        edited = (info.get('editingInfo') or {}).get('dataLastEditDate') or (info.get('editingInfo') or {}).get('lastEditDate')
        return {'id': l['id'], 'name': info['name'], 'geometry': info['geometryType'], 'features': len(features),
                'edited': time.strftime('%Y-%m-%d', time.gmtime(edited / 1000)) if edited else None}

    # a few at a time, to go easy on the service
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        listed = list(pool.map(one, layers))
    if len(listed) < 200:
        raise SystemExit('Only %d layers in the service; it had 313 in December 2026. Nothing was built.' % len(listed))
    print('%d layers, %d shapes' % (len(listed), sum(l['features'] for l in listed)))
    with open(os.path.join(out, 'layers.json'), 'w', encoding='utf-8') as fh:
        json.dump({'service': SERVICE, 'fetched': time.strftime('%Y-%m-%d', time.gmtime()), 'layers': listed}, fh, indent=1)


if __name__ == '__main__':
    main()
