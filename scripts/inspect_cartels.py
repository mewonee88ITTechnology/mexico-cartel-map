import json, sys
sys.stdout.reconfigure(encoding='utf-8')
c=json.load(open('data/processed/cartels.json',encoding='utf-8'))
h=json.load(open('data/processed/homicides.json',encoding='utf-8'))
names={s['code']:s['name'] for s in h['states']}
for y in ['2000','2006','2010','2014','2018','2024','2025','2026']:
    print('\n==',y)
    for code in sorted(names):
        arr=c['byYear'][y][code]
        strong=[f"{cid}:{l}" for cid,l in arr if l>=2]
        if strong: print(f"{code} {names[code]:<18} {' '.join(strong)}")
# presence counts per cartel by year
print('\nPresence state counts by year (any level):')
for m in c['meta']:
    cid=m['id']
    counts=[sum(1 for code in names if any(x[0]==cid for x in c['byYear'][str(y)][code])) for y in range(2000,2027)]
    strongc=[sum(1 for code in names if any(x[0]==cid and x[1]==3 for x in c['byYear'][str(y)][code])) for y in range(2000,2027)]
    print(f"{cid:<10} any2000={counts[0]:>2} 2006={counts[6]:>2} 2010={counts[10]:>2} 2018={counts[18]:>2} 2026={counts[26]:>2} | strong2026={strongc[26]}")
# Guanajuato counts
Y=h['years']
for nm in ['Guanajuato','Colima','Sinaloa','Chihuahua','Baja California','Morelos','Jalisco','Michoacán','Guerrero']:
    s=[x for x in h['states'] if x['name']==nm][0]
    print(nm, {y:s['counts'][Y.index(y)] for y in [2006,2010,2014,2018,2020,2023,2024,2025,2026]})
