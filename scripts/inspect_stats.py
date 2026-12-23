import json, sys
sys.stdout.reconfigure(encoding='utf-8')
h=json.load(open('data/processed/homicides.json',encoding='utf-8'))
Y=h['years']; S=h['states']
for y in [2000,2006,2007,2008,2009,2010,2011,2012,2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025,2026]:
    i=Y.index(y)
    top=sorted(S,key=lambda s:-s['rates'][i])[:5]
    print(y,'nat',h['national']['counts'][i],h['national']['rates'][i],'|',' ; '.join(f"{s['name']} {s['rates'][i]}" for s in top))
print()
for s in S:
    m=max(s['rates']); y=Y[s['rates'].index(m)]
    print(s['name'], 'peak', m, y, '2025', s['rates'][25], 'rank25', sorted(S,key=lambda z:-z['rates'][25]).index(s)+1, 'rank26', sorted(S,key=lambda z:-z['rates'][26]).index(s)+1)
