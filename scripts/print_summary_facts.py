import json, sys
sys.stdout.reconfigure(encoding='utf-8')
H = json.load(open('data/processed/homicides.json', encoding='utf-8'))
states = H['states']; years = H['years']
def yi(y): return years.index(y)

def top_share(year, n):
    i = yi(year)
    rows = sorted(states, key=lambda s: -s['counts'][i])
    tot = H['national']['counts'][i]
    top = sum(s['counts'][i] for s in rows[:n])
    return round(top / tot * 100, 1), [(s['name'], s['counts'][i]) for s in rows[:n]]

for y in (2018, 2019, 2024, 2025, 2026):
    print(y, 'top5 share', top_share(y, 5)[0], 'top10 share', top_share(y, 10)[0])
    print('   top5', top_share(y, 5)[1])

# rate ratio leaders each year
for y in (2000, 2007, 2010, 2011, 2018, 2019, 2024, 2025, 2026):
    i = yi(y)
    by_rate = sorted(states, key=lambda s: -s['rates'][i])
    hi = by_rate[0]; lo = [s for s in by_rate if s['rates'][i] > 0][-1]
    print(y, 'max rate', hi['name'], hi['rates'][i], '| min', lo['name'], lo['rates'][i], '| ratio', round(hi['rates'][i] / lo['rates'][i], 1) if lo['rates'][i] else None)
    zeros = [s['name'] for s in by_rate if s['rates'][i] == 0]
    if zeros: print('   zero-rate states:', zeros)

print('national rates', list(zip(years, [round(r, 2) for r in H['national']['rates']])))
print('states nl', [s['name'] for s in states])
# counts for jalisco etc 2026
i = yi(2026)
for s in sorted(states, key=lambda s: -s['counts'][i])[:8]:
    print('2026', s['name'], s['counts'][i], s['rates'][i])
# state of mexico & cdmx share of national count 2025
i = yi(2025)
for nm in ['México', 'Ciudad de México', 'Guanajuato', 'Jalisco', 'Michoacán de Ocampo', 'Nuevo León', 'Puebla', 'Veracruz de Ignacio de la Llave', 'Quintana Roo', 'Yucatán', 'Baja California Sur']:
    for s in states:
        if s['name'] == nm:
            print('2025', nm, s['counts'][i], s['rates'][i])
