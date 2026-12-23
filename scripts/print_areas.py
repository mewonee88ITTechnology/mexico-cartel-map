import json, sys
sys.stdout.reconfigure(encoding='utf-8')
g=json.load(open('data/processed/geo.json',encoding='utf-8'))
for s in sorted(g['states'], key=lambda s:-s['area']):
    print(f"{s['code']} {s['name']:<20} area {s['area']:>5} label {s['label']} bbox {s['bbox']}")
print('neighbours:', [(n['name'], len(n['d'])) for n in g['neighbours']])
