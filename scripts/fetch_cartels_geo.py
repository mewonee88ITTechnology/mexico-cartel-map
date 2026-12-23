import urllib.request, os, sys, json, urllib.parse
sys.stdout.reconfigure(encoding='utf-8')
base = 'https://raw.githubusercontent.com/nandotres/cartelMap/main/public/cartel_maps/'
os.makedirs('data/raw/cartel_maps', exist_ok=True)
names = ['battlegrounds','cartel-de-jalisco-nueva-generacion','cartel-de-sinaloa','cartel-del-gulfo','cartel-del-noreste','la-familia-michoacana','la-linea','local-cartels','low-cartel-activity']
for n in names:
    url = base + urllib.parse.quote(n + '.geojson')
    req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    data = urllib.request.urlopen(req, timeout=60).read()
    open(f'data/raw/cartel_maps/{n}.geojson','wb').write(data)
    j = json.loads(data)
    print('\n', n, len(data), 'features', len(j.get('features',[])))
    for f in j.get('features',[])[:6]:
        print('  props:', str(f.get('properties'))[:300], '| geom', f['geometry']['type'] if f.get('geometry') else None)
