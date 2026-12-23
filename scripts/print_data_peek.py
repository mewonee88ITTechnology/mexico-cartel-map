import json, sys, re
sys.stdout.reconfigure(encoding='utf-8')
html = open('index.html', encoding='utf-8').read()
m = re.search(r'window\.ATLAS_DATA\s*=\s*(\{.*?\});\s*</script>', html, re.S)
D = json.loads(m.group(1))
print(list(D.keys()))
for y in (2008, 2010, 2018, 2025, 2026):
    i = y - 2000
    top = sorted(D['hotspots'], key=lambda h: -h['w'][i])[:6]
    print(y, [(h['name'], h['w'][i]) for h in top])
print('meta keys', list(D['meta'].keys()))
print('cartels', [c['id'] for c in D['cartels'] if c['to'] >= 2026])
for c in D['cartels']:
    print(c['id'], c['from'], c['to'], c.get('peakYear'), c.get('presence2026'), c.get('strong2026'))
