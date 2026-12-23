import json, sys
sys.stdout.reconfigure(encoding='utf-8')
h = json.load(open('data/curated/hotspots.json', encoding='utf-8'))
print(h['note'])
for x in h['items'][:6]:
    print(x['id'], x['profile'])
vals = [v for x in h['items'] for _, v in x['profile']]
print('min', min(vals), 'max', max(vals))
