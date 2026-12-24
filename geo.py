"""Step 3: cut the UK, Ireland, Isle of Man and Channel Islands out of Natural Earth (world-atlas 10m TopoJSON)
and write a small GeoJSON for the page's map.  python geo.py <countries-10m.json> <out uk.geojson>"""
import sys, json

src, out = sys.argv[1], sys.argv[2]
topo = json.load(open(src, encoding='utf-8'))
sx, sy = topo['transform']['scale']
tx, ty = topo['transform']['translate']
arcs = []
for arc in topo['arcs']:
    x = y = 0
    pts = []
    for dx, dy in arc:
        x += dx; y += dy
        pts.append((round(x * sx + tx, 3), round(y * sy + ty, 3)))
    arcs.append(pts)


def ring(idx):
    pts = []
    for i in idx:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        pts.extend(a if not pts else a[1:])
    return pts


KEEP = {'United Kingdom', 'Ireland', 'Isle of Man', 'Jersey', 'Guernsey'}
feats = []
for g in topo['objects']['countries']['geometries']:
    name = g.get('properties', {}).get('name')
    if name not in KEEP:
        continue
    if g['type'] == 'Polygon':
        polys = [g['arcs']]
    else:
        polys = g['arcs']
    coords = []
    for poly in polys:
        rings = [ring(r) for r in poly]
        # drop specks: rings with fewer than 4 distinct points
        rings = [r for r in rings if len(set(r)) >= 4]
        if rings:
            coords.append(rings)
    feats.append({'type': 'Feature', 'properties': {'name': name}, 'geometry': {'type': 'MultiPolygon', 'coordinates': coords}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(out, 'w'), separators=(',', ':'))
print('kept', [f['properties']['name'] for f in feats])
