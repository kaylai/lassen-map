#!/usr/bin/env python3
"""Rebuild the offline tile pack and offline-manifest.json.

Run from the repo root after changing stops, routes, or images:

    python3 tools/make_offline_pack.py

Reads every coordinate out of index.html (stop lat/lon fields and the
route/trail [lat,lon] arrays), downloads any missing USGS Topo tiles
(region-wide z8-13, z14-15 within ~2 km / 1 km of stops and routes,
z16 within 600 m of stops), and rewrites offline-manifest.json.
Already-downloaded tiles are kept, so reruns are fast.
"""
import json, math, os, re, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

BBOX = (40.26, 41.08, -121.70, -121.02)  # south, north, west, east
TILE_URL = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}'

html = open('index.html').read()
stops = [(float(a), float(b)) for a, b in re.findall(r'lat:\s*(-?[\d.]+),\s*lon:\s*(-?[\d.]+)', html)]
path_pts = [(float(a), float(b)) for a, b in re.findall(r'\[(-?\d+\.\d+),(-?\d+\.\d+)\]', html)]
print(f'{len(stops)} stops, {len(path_pts)} route/trail points')

def tile_at(lat, lon, z):
    n = 2 ** z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return x, y

def tiles_in_buffer(points, z, km):
    dlat = km / 111.0
    out = set()
    for lat, lon in points:
        dlon = km / (111.0 * math.cos(math.radians(lat)))
        x0, y0 = tile_at(lat + dlat, lon - dlon, z)
        x1, y1 = tile_at(lat - dlat, lon + dlon, z)
        out |= {(z, x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    return out

tiles = set()
for z in range(8, 14):
    x0, y0 = tile_at(BBOX[1], BBOX[2], z)
    x1, y1 = tile_at(BBOX[0], BBOX[3], z)
    tiles |= {(z, x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
tiles |= tiles_in_buffer(stops + path_pts, 14, 2.0)
tiles |= tiles_in_buffer(stops + path_pts, 15, 1.0)
tiles |= tiles_in_buffer(stops, 16, 0.6)
print(f'{len(tiles)} tiles in pack')

fails = []
def get(t):
    z, x, y = t
    path = f'tiles/{z}/{y}/{x}.png'
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(3):
        try:
            req = urllib.request.Request(TILE_URL.format(z=z, y=y, x=x),
                                         headers={'User-Agent': 'lassen-field-map-offline-pack'})
            data = urllib.request.urlopen(req, timeout=30).read()
            with open(path, 'wb') as f:
                f.write(data)
            return
        except Exception as e:
            if attempt == 2:
                fails.append((t, str(e)))
            else:
                time.sleep(1 + attempt)

with ThreadPoolExecutor(max_workers=12) as ex:
    list(ex.map(get, sorted(tiles)))
print(f'download done, {len(fails)} failures')
for f in fails[:10]:
    print('FAIL', f)

files = []
for base, _, names in os.walk('tiles'):
    files += [os.path.join(base, n) for n in names if n.endswith('.png')]
for n in sorted(os.listdir('images')):
    if n.lower().endswith(('.jpg', '.jpeg', '.png')):
        files.append('images/' + n)
files.append('Lassen_field-trip-guide_USGS_2017.pdf')
json.dump(sorted(files), open('offline-manifest.json', 'w'))
print(f'offline-manifest.json: {len(files)} files')
