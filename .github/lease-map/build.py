#!/usr/bin/env python3
"""Turn the lease-map-source files (mlrs_map.py on Aurelius1), once albers.py has put them in Albers, into one PMTiles file per type and status.

    python build.py ALBERS OUT      ALBERS is what albers.py wrote; needs tippecanoe on the PATH

OUT gets <type>-<status>-<as_of>.pmtiles and index.json. The date is in the file name because the page reads small pieces of a file
while people are using it: a file must never change under a reader.
"""
import concurrent.futures, json, os, subprocess, sys

SRC, OUT = sys.argv[1:3]
# closed cases are many times more numerous, so they stop one zoom level earlier; the map keeps enlarging the last level
MAXZOOM = {'open': 12, 'closed': 11}


def build(key, layer):
    name = '%s-%s.pmtiles' % (key, layer['as_of'])
    path = os.path.join(OUT, name)
    subprocess.run(['tippecanoe', '-q', '-f', '-P', '-o', path, '-l', 'cases', '-s', 'EPSG:3857', '-Z1', '-z%d' % MAXZOOM[key.rsplit('-', 1)[1]],
                    '--coalesce-densest-as-needed', '--extend-zooms-if-still-dropping', '--maximum-tile-bytes=700000', '-n', key,
                    '-A', 'BLM MLRS'] + [os.path.join(SRC, f) for f in layer['files']], check=True)
    size = os.path.getsize(path)
    print('%-24s %9s cases %8.1f MB' % (key, f"{layer['mapped']:,}", size / 1e6), flush=True)
    return key, name, size


def main():
    with open(os.path.join(SRC, 'index.json'), encoding='utf-8') as fh:
        index = json.load(fh)
    os.makedirs(OUT, exist_ok=True)
    jobs = {k: v for k, v in index['layers'].items() if v['files']}
    if sum(v['mapped'] for v in jobs.values()) < 500000:
        sys.exit('Too few shapes in the source, nothing built.')
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for key, name, size in [f.result() for f in [pool.submit(build, k, v) for k, v in jobs.items()]]:
            index['layers'][key].update(tiles=name, bytes=size)
    for v in index['layers'].values():
        del v['files']
    with open(os.path.join(OUT, 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(index, fh, separators=(',', ':'))


main()
