#!/usr/bin/env python3
"""Turn the lease-map-source files (mlrs_map.py on Aurelius1) into one PMTiles file per type, status and projection.

    python build.py PROJECTED OUT      PROJECTED is what project.py wrote; needs tippecanoe on the PATH

OUT gets <type>-<status>-<as_of>.pmtiles in Albers, <type>-<status>-z<zone>-<as_of>.pmtiles in each UTM zone, and index.json. The date is in the file name because the page reads small pieces of a file
while people are using it: a file must never change under a reader.
"""
import concurrent.futures, json, os, subprocess, sys

import project

SRC, OUT = sys.argv[1:3]
# closed cases are many times more numerous, so they stop one zoom level earlier; the map keeps enlarging the last level
MAXZOOM = {'open': 12, 'closed': 11}


def build(key, layer, zone):
    where = os.path.join(SRC, project.folder(zone))
    files = [os.path.join(where, f) for f in layer['files'] if os.path.exists(os.path.join(where, f))]
    if not files:
        return key, zone, None, 0  # no such cases there
    name = '%s-%s%s.pmtiles' % (key, 'z%d-' % zone if zone else '', layer['as_of'])
    path = os.path.join(OUT, name)
    # the zooms at which one state can fill the map; Alaska is the largest
    subprocess.run(['tippecanoe', '-q', '-f', '-P', '-o', path, '-l', 'cases', '-s', 'EPSG:3857', '-Z%d' % (1 if not zone else 3 if zone == 5 else 4), '-z%d' % MAXZOOM[key.rsplit('-', 1)[1]],
                    '--coalesce-densest-as-needed', '--extend-zooms-if-still-dropping', '--maximum-tile-bytes=700000', '-n', key,
                    '-A', 'BLM MLRS'] + files, check=True)
    size = os.path.getsize(path)
    print('%-24s %-6s %8.1f MB' % (key, project.folder(zone), size / 1e6), flush=True)
    return key, zone, name, size


def main():
    with open(os.path.join(SRC, 'index.json'), encoding='utf-8') as fh:
        index = json.load(fh)
    os.makedirs(OUT, exist_ok=True)
    jobs = {k: v for k, v in index['layers'].items() if v['files']}
    if sum(v['mapped'] for v in jobs.values()) < 500000:
        sys.exit('Too few shapes in the source, nothing built.')
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        # the largest first, so none is left to run alone at the end
        order = sorted(((k, v, z) for k, v in jobs.items() for z in [0] + list(project.ZONES)), key=lambda j: (j[2] > 0, -j[1]['mapped']))
        for key, zone, name, size in [f.result() for f in [pool.submit(build, *j) for j in order]]:
            if not zone:
                index['layers'][key].update(tiles=name, bytes=size, zones={})
            elif name:
                index['layers'][key]['zones'][zone] = name
    for v in index['layers'].values():
        del v['files']
    with open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(index, fh, separators=(',', ':'))


main()
