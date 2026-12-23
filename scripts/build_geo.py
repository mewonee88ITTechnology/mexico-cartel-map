"""Project and simplify Mexico state geometry + neighbour context into SVG paths."""
import json, math, sys
from shapely.geometry import shape, box, Polygon, MultiPolygon, mapping
from shapely.ops import unary_union
sys.stdout.reconfigure(encoding='utf-8')

W, H = 1000, 640
# Mexico bounds incl. islands
LON0, LON1, LAT0, LAT1 = -118.9, -86.4, 14.2, 32.9

def merc(lon, lat):
    x = math.radians(lon)
    y = math.log(math.tan(math.pi/4 + math.radians(max(-85, min(85, lat)))/2))
    return x, y

def inv_merc_scale():
    x0, y0 = merc(LON0, LAT0); x1, y1 = merc(LON1, LAT1)
    sx = (W - 2*34) / (x1 - x0)
    sy = (H - 2*30) / (y1 - y0)
    s = min(sx, sy)
    ox = (W - s*(x1-x0))/2 - s*x0
    oy = (H - s*(y1-y0))/2 + s*y1
    return s, ox, oy

S, OX, OY = inv_merc_scale()

def project(lon, lat):
    x, y = merc(lon, lat)
    px = S*x + OX
    py = OY - S*y
    return round(px, 1), round(py, 1)

def geoms(g):
    if g.geom_type == 'Polygon': return [g]
    if g.geom_type == 'MultiPolygon': return list(g.geoms)
    if g.geom_type == 'GeometryCollection': return [p for q in g.geoms for p in geoms(q)]
    return []

def ring_d(coords, closed=False):
    pts = [project(lon, lat) for lon, lat in coords]
    # drop consecutive duplicates
    out = []
    for p in pts:
        if not out or p != out[-1]: out.append(p)
    if len(out) < 3: return ''
    return 'M' + 'L'.join(f'{x},{y}' for x, y in out) + 'Z'

def geom_to_d(g, min_area=0.0):
    parts = []
    for poly in geoms(g):
        if poly.area < min_area: continue
        parts.append(ring_d(poly.exterior.coords))
        for hole in poly.interiors:
            parts.append(ring_d(hole.coords))
    return ''.join(parts)

# ---------- Mexico states ----------
mx = json.load(open('data/raw/mexico.json', encoding='utf-8'))
states = []
for f in mx['features']:
    geom = shape(f['geometry']).buffer(0)
    code = f['properties']['CVE_ENT']
    tol = 0.006 if code in ('09', '29', '17', '06', '01', '22') else 0.016
    simp = geom.simplify(tol, preserve_topology=True)
    # label point: largest polygon's representative point
    polys = sorted(geoms(geom), key=lambda p: -p.area)
    lp = polys[0].representative_point()
    # area-weighted centroid for fallback
    c = geom.centroid
    # bounds in projected coords
    minx, miny, maxx, maxy = simp.bounds
    p1 = project(minx, maxy); p2 = project(maxx, miny)
    states.append({
        'code': code,
        'name': f['properties']['NOM_ENT'],
        'd': geom_to_d(simp),
        'label': list(project(lp.x, lp.y)),
        'centroid': list(project(c.x, c.y)),
        'bbox': [p1[0], p1[1], p2[0], p2[1]],
        'area': round(100 * geom.area / sum(shape(ff['geometry']).area for ff in mx['features']), 2),
    })
states.sort(key=lambda s: s['code'])

# ---------- context countries ----------
ne = json.load(open('data/raw/ne_50m_countries.geojson', encoding='utf-8'))
clip = box(-122.5, 11.5, -82.0, 35.0)
neigh = []
for f in ne['features']:
    name = f['properties'].get('NAME') or f['properties'].get('name')
    if name == 'Mexico': continue
    g = shape(f['geometry']).buffer(0).intersection(clip)
    if g.is_empty: continue
    # only neighbours close to Mexico area (exclude far South America)
    b = g.bounds
    if b[2] < -90.5 and b[3] < 17: continue
    gs = g.simplify(0.035, preserve_topology=True)
    d = geom_to_d(gs, min_area=0.02)
    if d:
        neigh.append({'name': name, 'd': d})

# graticule lines
graticule = []
for lon in range(-120, -84, 5):
    pts = [project(lon, lat) for lat in range(13, 36)]
    graticule.append('M' + 'L'.join(f'{x},{y}' for x, y in pts))
for lat in range(15, 36, 5):
    pts = [project(lon, lat) for lon in range(-122, -82)]
    graticule.append('M' + 'L'.join(f'{x},{y}' for x, y in pts))

out = {'width': W, 'height': H, 'projection': 'Mercator', 'bounds': [LON0, LAT0, LON1, LAT1], 'states': states, 'neighbours': neigh, 'graticule': graticule}
json.dump(out, open('data/processed/geo.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('states', len(states), 'neighbours', len(neigh), 'geo.json bytes', len(open('data/processed/geo.json','rb').read()))
for s in states:
    print(s['code'], s['name'], 'label', s['label'], 'centroid', s['centroid'], 'bbox', s['bbox'], 'area%', s['area'])
