import json, glob, os, sys
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
sys.stdout.reconfigure(encoding='utf-8')
states = json.load(open('data/raw/mexico.json', encoding='utf-8'))
sp = [(f['properties']['NOM_ENT'], shape(f['geometry'])) for f in states['features']]
for fn in sorted(glob.glob('data/raw/cartel_maps/*.geojson')):
    j = json.load(open(fn, encoding='utf-8'))
    geoms = [shape(f['geometry']).buffer(0) for f in j['features'] if f.get('geometry')]
    u = unary_union(geoms)
    print('\n##', os.path.basename(fn), 'polys', len(geoms), 'bounds', [round(x,2) for x in u.bounds])
    overlaps = []
    for name, sg in sp:
        inter = u.intersection(sg)
        if not inter.is_empty:
            a = inter.area
            frac = a / sg.area
            if frac > 0.005:
                overlaps.append((name, round(frac*100,1), round(inter.centroid.x,2), round(inter.centroid.y,2)))
    for x in sorted(overlaps, key=lambda z: -z[1]): print('  ', x)
