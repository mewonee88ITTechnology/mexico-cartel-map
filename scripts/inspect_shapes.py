import json, sys
sys.stdout.reconfigure(encoding='utf-8')
def shape(o, depth=0, key=''):
    pad = '  ' * depth
    if isinstance(o, dict):
        print(f"{pad}{key}: dict({len(o)}) keys={list(o)[:14]}")
        if depth < 2:
            for k in list(o)[:6]:
                shape(o[k], depth + 1, k)
    elif isinstance(o, list):
        print(f"{pad}{key}: list({len(o)})")
        if o and depth < 3:
            shape(o[0], depth + 1, '[0]')
    else:
        s = repr(o)
        print(f"{pad}{key}: {s[:110]}")

for p in ['data/processed/homicides.json', 'data/processed/geo.json', 'data/processed/cartels.json',
          'data/curated/hotspots.json', 'data/curated/tourists.json', 'data/curated/narrative.json']:
    print('=====', p)
    d = json.load(open(p, encoding='utf-8'))
    shape(d)
