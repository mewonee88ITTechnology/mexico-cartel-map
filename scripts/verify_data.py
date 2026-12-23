import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')

H = json.load(open('data/processed/homicides.json', encoding='utf-8'))
C = json.load(open('data/processed/cartels.json', encoding='utf-8'))
N = json.load(open('data/curated/narrative.json', encoding='utf-8'))
HOT = json.load(open('data/curated/hotspots.json', encoding='utf-8'))
TOU = json.load(open('data/curated/tourists.json', encoding='utf-8'))
years = H['years']; states = H['states']
print('years', years[0], years[-1], len(years), 'states', len(states))
# 1. sums
bad = []
for i, y in enumerate(years):
    s = sum(st['counts'][i] for st in states)
    if abs(s - H['national']['counts'][i]) > 0.01:
        bad.append((y, s, H['national']['counts'][i]))
print('sum mismatches:', bad[:5])
# 2. rate vs count/pop (2026 annualised)
worst = 0; worst_info = None
for i, y in enumerate(years):
    k = 12 / 11 if y == 2026 else 1
    for st in states:
        pop = st['pop'][i]
        r = st['counts'][i] * k / pop * 1e5
        d = abs(r - st['rates'][i])
        if d > worst: worst, worst_info = d, (y, st['name'], st['rates'][i], round(r, 2), st['counts'][i], pop)
    nr = H['national']['counts'][i] * k / H['national']['pop'][i] * 1e5
    if abs(nr - H['national']['rates'][i]) > 0.02: print('national rate mismatch', y, nr, H['national']['rates'][i])
print('worst state rate diff:', worst_info)
# 3. cartels sanity
meta = {m['id']: m for m in C['meta']}
codes = {s['code'] for s in states}
issues = []
for ys, d in C['byYear'].items():
    y = int(ys)
    for code, ents in d.items():
        if code not in codes: issues.append(('code', ys, code))
        for cid, lvl in ents:
            if cid not in meta: issues.append(('id', ys, cid))
            elif not (meta[cid]['from'] <= y <= meta[cid]['to']): issues.append(('range', ys, cid, y))
            elif lvl not in (1, 2, 3): issues.append(('lvl', ys, cid, lvl))
print('cartel issues:', issues[:8], 'total', len(issues))
print('cartels in 2026:', sorted({cid for ents in C['byYear']['2026'].values() for cid, _ in ents}))
print('cartels in 2010:', sorted({cid for ents in C['byYear']['2010'].values() for cid, _ in ents}))
# 4. hotspots
ws = [w for h in HOT['items'] for _, w in h['profile']]
print('hotspot raw profile range', min(ws), max(ws), 'items', len(HOT['items']))
print('hotspot state codes valid:', all(h['state'] in codes for h in HOT['items']))
print('tourist state codes valid:', all(t['state'] in codes for t in TOU['items']), 'types', sorted({t['type'] for t in TOU['items']}))
# 5. narrative years keys
missing = [y for y in years if str(y) not in N['years']]
print('narrative years missing:', missing, 'eras:', [(e['from'], e['to']) for e in N['eras']])
for y in years:
    n = N['years'][str(y)]
    if len(n['events']) != 3 or not n['title'] or not n['text']: print('narrative incomplete', y)
# 6. key arithmetic
n = H['national']
def yi(y): return years.index(y)
pe = n['counts'][yi(2019)]
print('drop peak->2025', round((n['counts'][yi(2025)] - pe) / pe * 100, 2))
print('2025 vs 2024', round((n['counts'][yi(2025)] - n['counts'][yi(2024)]) / n['counts'][yi(2024)] * 100, 2))
print('2025 vs 2000', round((n['counts'][yi(2025)] - n['counts'][yi(2000)]) / n['counts'][yi(2000)] * 100, 2))
print('INEGI gap', 29488 - 24348, round((29488 - 24348) / 24348 * 100, 2))
print('2026 annualised count', round(n['counts'][yi(2026)] * 12 / 11))
# 7. grep for 21,2 and other figure mentions
import glob
for f in glob.glob('src/*') + glob.glob('data/curated/*.json') + ['scripts/build_cartels.py', 'scripts/build_site.py']:
    try: txt = open(f, encoding='utf-8').read()
    except Exception: continue
    for m in re.finditer(r'21[.,]2', txt):
        print('21,2 in', f, '...', txt[max(0, m.start() - 60): m.end() + 30].replace('\n', ' '))
