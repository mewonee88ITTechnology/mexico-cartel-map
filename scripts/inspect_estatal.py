import csv, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
for fn, enc in [('estatal.csv','latin-1'),('estatal_n.csv','utf-8-sig')]:
    f=open('data/raw/'+fn, encoding=enc)
    r=csv.DictReader(f)
    years=collections.Counter(); tipos=collections.Counter(); subtipos=collections.Counter(); ents=collections.Counter()
    for row in r:
        y=row['Año']; years[y]+=1
        if 'Homicidio' in row['Tipo de delito']:
            subtipos[(row['Subtipo de delito'], row['Modalidad'])]+=1
            ents[row['Entidad']]+=1
    print('\n', fn, 'years', sorted(years.keys()), 'counts tail', sorted(years.items())[-4:])
    print('homicide subtypes', subtipos.most_common(20))
    print('num ents', len(ents)); print(sorted(ents.keys()))
