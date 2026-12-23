import pandas as pd, sys
sys.stdout.reconfigure(encoding='utf-8')
MAP = {'Coahuila de Zaragoza':'Coahuila','México':'Estado de México','Michoacán de Ocampo':'Michoacán','Veracruz de Ignacio de la Llave':'Veracruz'}
MONTHS = ['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
# pop
p = pd.read_csv('data/raw/poblacion.csv')
pop = p.groupby('Entidad')[[str(y) for y in range(1997,2027)]].sum().reset_index()
# hist
h = pd.read_csv('data/raw/homicidios_estado.csv')
h = h[h.year>=2000][['long_name','year','averiguaciones']].copy()
# 2015-2025
d = pd.read_csv('data/raw/estatal.csv', encoding='latin-1')
d['total'] = d[MONTHS].sum(axis=1)
d['tipo'] = d['Subtipo de delito']+'|'+d['Modalidad']
g = d[d['Tipo de delito']=='Homicidio'].groupby(['Año','Entidad','Subtipo de delito'])['total'].sum().reset_index()
print(g[g['Año']==2025].groupby('Subtipo de delito')['total'].sum())
# 2026
n = pd.read_csv('data/raw/estatal_n.csv', encoding='utf-8-sig')
n['total'] = n[MONTHS].sum(axis=1)
g26 = n[n['Tipo de delito']=='Homicidio'].groupby(['Entidad','Subtipo de delito'])['total'].sum().reset_index()
print(g26.groupby('Subtipo de delito')['total'].sum())
print('femicide 2026', n[n['Tipo de delito']=='Feminicidio']['total'].sum(), 'femicide 2025', d[(d['Año']==2025)&(d['Tipo de delito']=='Feminicidio')]['total'].sum())
# rates 2025 full
def popfor(ent, year):
    row = pop[pop['Entidad']==ent]
    return int(row[str(year)].iloc[0])
rows=[]
hd = g[(g['Año']==2025)&(g['Subtipo de delito']=='Homicidio doloso')]
for _,r in hd.iterrows():
    ent=MAP.get(r['Entidad'],r['Entidad']); rows.append((ent, r['total'], popfor(ent,2025), r['total']/popfor(ent,2025)*1e5))
print('\n2025 rates:')
for x in sorted(rows,key=lambda x:-x[3]): print(f'{x[0]:22s} {x[1]:5d} pop {x[2]:9d} rate {x[3]:6.1f}')
# 2026 annualized
hd = g26[g26['Subtipo de delito']=='Homicidio doloso']
rows=[]
for _,r in hd.iterrows():
    ent=MAP.get(r['Entidad'],r['Entidad']); rows.append((ent, r['total'], popfor(ent,2026), r['total']/popfor(ent,2026)*1e5*12/11))
print('\n2026 Jan-Nov annualized rates:')
for x in sorted(rows,key=lambda x:-x[3]): print(f'{x[0]:22s} {x[1]:5d} pop {x[2]:9d} rate {x[3]:6.1f}')
