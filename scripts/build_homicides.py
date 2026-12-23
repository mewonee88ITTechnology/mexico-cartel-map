"""Build clean state-level intentional homicide dataset (2000-2026).
Sources:
- 2000-2014: SESNSP historical state series, mirrored by Mexico Evalua
  (mexicoevalua/incidenciaDelictiva/data/homicidios_estado.csv).
- 2015-2025: SESNSP state open data (metodologia 2015-2025), mirrored by
  lapanquecita/incidencia-delictiva/data/estatal.csv.
- 2026 (Jan-Nov): SESNSP RNID state open data (new methodology), mirrored by
  lapanquecita/incidencia-delictiva/data/estatal_n.csv.
- Population 2000-2026: CONAPO municipal projections aggregated by state,
  from lapanquecita/incidencia-delictiva/assets/poblacion.csv.
Intentional homicide = "Homicidio doloso" (cases / carpetas de investigacion).
2026 figure covers January-November and is annualised for rate comparisons.
"""
import json, os, sys
import pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
os.makedirs('data/processed', exist_ok=True)
YEARS = list(range(2000, 2027))
MONTHS = ['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']

# Canonical entities: INEGI code, short name, map name, population name, sesnsp name
STATES = [
 ('01','Aguascalientes','Aguascalientes','Aguascalientes','Aguascalientes'),
 ('02','Baja California','Baja California','Baja California','Baja California'),
 ('03','Baja California Sur','Baja California Sur','Baja California Sur','Baja California Sur'),
 ('04','Campeche','Campeche','Campeche','Campeche'),
 ('05','Coahuila','Coahuila','Coahuila','Coahuila de Zaragoza'),
 ('06','Colima','Colima','Colima','Colima'),
 ('07','Chiapas','Chiapas','Chiapas','Chiapas'),
 ('08','Chihuahua','Chihuahua','Chihuahua','Chihuahua'),
 ('09','Ciudad de México','Ciudad de México','Ciudad de México','Ciudad de México'),
 ('10','Durango','Durango','Durango','Durango'),
 ('11','Guanajuato','Guanajuato','Guanajuato','Guanajuato'),
 ('12','Guerrero','Guerrero','Guerrero','Guerrero'),
 ('13','Hidalgo','Hidalgo','Hidalgo','Hidalgo'),
 ('14','Jalisco','Jalisco','Jalisco','Jalisco'),
 ('15','Estado de México','Estado de México','Estado de México','México'),
 ('16','Michoacán','Michoacán','Michoacán','Michoacán de Ocampo'),
 ('17','Morelos','Morelos','Morelos','Morelos'),
 ('18','Nayarit','Nayarit','Nayarit','Nayarit'),
 ('19','Nuevo León','Nuevo León','Nuevo León','Nuevo León'),
 ('20','Oaxaca','Oaxaca','Oaxaca','Oaxaca'),
 ('21','Puebla','Puebla','Puebla','Puebla'),
 ('22','Querétaro','Querétaro','Querétaro','Querétaro'),
 ('23','Quintana Roo','Quintana Roo','Quintana Roo','Quintana Roo'),
 ('24','San Luis Potosí','San Luis Potosí','San Luis Potosí','San Luis Potosí'),
 ('25','Sinaloa','Sinaloa','Sinaloa','Sinaloa'),
 ('26','Sonora','Sonora','Sonora','Sonora'),
 ('27','Tabasco','Tabasco','Tabasco','Tabasco'),
 ('28','Tamaulipas','Tamaulipas','Tamaulipas','Tamaulipas'),
 ('29','Tlaxcala','Tlaxcala','Tlaxcala','Tlaxcala'),
 ('30','Veracruz','Veracruz','Veracruz','Veracruz de Ignacio de la Llave'),
 ('31','Yucatán','Yucatán','Yucatán','Yucatán'),
 ('32','Zacatecas','Zacatecas','Zacatecas','Zacatecas'),
]

# ---------- population ----------
popraw = pd.read_csv('data/raw/poblacion.csv')
pop = {}
for code, short, mp, popname, ses in STATES:
    row = popraw[popraw['Entidad'] == popname]
    assert len(row) > 0, popname
    pop[code] = {y: int(row[str(y)].sum()) for y in YEARS}

# ---------- 2000-2014 historical ----------
hist = pd.read_csv('data/raw/homicidios_estado.csv')
hist = hist[(hist['year'] >= 2000) & (hist['year'] <= 2014)]
hist_map = {name: code for code, short, mp, popname, name in STATES}
hist_map['Distrito Federal'] = '09'  # CDMX renamed in 2016
hist_map['Estado de México'] = '15'
homicides = {(code, y): None for code in pop for y in YEARS}
for _, r in hist.iterrows():
    code = hist_map[r['long_name']]
    homicides[(code, int(r['year']))] = int(r['averiguaciones'])

# ---------- 2015-2025 ----------
d = pd.read_csv('data/raw/estatal.csv', encoding='latin-1')
d['total'] = d[MONTHS].sum(axis=1)
d = d[(d['Tipo de delito'] == 'Homicidio') & (d['Subtipo de delito'] == 'Homicidio doloso')]
g = d.groupby(['Año', 'Entidad'])['total'].sum().reset_index()
ses_map = {ses: code for code, short, mp, popname, ses in STATES}
for _, r in g.iterrows():
    code = ses_map[r['Entidad']]
    homicides[(code, int(r['Año']))] = int(r['total'])

# ---------- 2026 Jan-Nov (new methodology) ----------
n = pd.read_csv('data/raw/estatal_n.csv', encoding='utf-8-sig')
n['total'] = n[MONTHS].sum(axis=1)
n = n[(n['Tipo de delito'] == 'Homicidio') & (n['Subtipo de delito'] == 'Homicidio doloso')]
g26 = n.groupby('Entidad')['total'].sum().reset_index()
homicides_2026_partial = {}
for _, r in g26.iterrows():
    code = ses_map[r['Entidad']]
    homicides_2026_partial[code] = int(r['total'])
    homicides[(code, 2026)] = int(r['total'])

# ---------- serialise ----------
# Use counts and rates; for 2026 rate = annualised (12/11) from Jan-Nov counts & 2026 pop
states_out = []
for code, short, mp, popname, ses in STATES:
    counts = [homicides[(code, y)] for y in YEARS]
    rates = []
    for y in YEARS:
        val = homicides[(code, y)] / pop[code][y] * 100000
        if y == 2026:
            val *= 12 / 11
        rates.append(round(val, 2))
    states_out.append({
        'code': code, 'name': short, 'counts': counts, 'rates': rates,
        'pop': [pop[code][y] for y in YEARS],
    })

national_counts = [sum(s['counts'][i] for s in states_out) for i in range(len(YEARS))]
national_pop = [sum(s['pop'][i] for s in states_out) for i in range(len(YEARS))]
national_rates = [round(national_counts[i] / national_pop[i] * 100000 * (12/11 if YEARS[i] == 2026 else 1), 2) for i in range(len(YEARS))]

# sanity checks
assert all(v is not None for v in homicides.values()), [k for k, v in homicides.items() if v is None]
assert len(states_out) == 32

out = {
    'years': YEARS,
    'months_2026': 11,
    'states': states_out,
    'national': {'counts': national_counts, 'rates': national_rates, 'pop': national_pop},
}
json.dump(out, open('data/processed/homicides.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# extra csv for transparency
rows = []
for s in states_out:
    for i, y in enumerate(YEARS):
        rows.append({'year': y, 'code': s['code'], 'state': s['name'], 'homicides': s['counts'][i], 'population': s['pop'][i], 'rate_per_100k': s['rates'][i], 'partial_year': y == 2026})
pd.DataFrame(rows).to_csv('data/processed/homicidios_estado_2000_2026.csv', index=False, encoding='utf-8-sig')

# print summary
print('National totals:')
for i, y in enumerate(YEARS):
    print(y, national_counts[i], national_rates[i], 'partial' if y == 2026 else '')
print('\n2025 top by rate:')
i25 = YEARS.index(2025)
for s in sorted(states_out, key=lambda s: -s['rates'][i25])[:10]:
    print(s['name'], s['counts'][i25], s['rates'][i25])
print('\n2025 top by count:')
for s in sorted(states_out, key=lambda s: -s['counts'][i25])[:10]:
    print(s['name'], s['counts'][i25], s['rates'][i25])
print('\n2026 top by rate (annualised):')
i26 = YEARS.index(2026)
for s in sorted(states_out, key=lambda s: -s['rates'][i26])[:10]:
    print(s['name'], s['counts'][i26], s['rates'][i26])
print('\n2024 top by rate:')
i24 = YEARS.index(2024)
for s in sorted(states_out, key=lambda s: -s['rates'][i24])[:8]:
    print(s['name'], s['counts'][i24], s['rates'][i24])
