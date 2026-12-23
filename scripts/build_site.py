"""Assemble the self-contained atlas: embed processed + curated data, CSS and JS into index.html."""
import json, math, sys, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.stdout.reconfigure(encoding='utf-8')

YEARS = list(range(2000, 2027))

# --- projection identical to build_geo.py ---
W, H = 1000, 640
LON0, LON1, LAT0, LAT1 = -118.9, -86.4, 14.2, 32.9

def merc(lon, lat):
    x = math.radians(lon)
    y = math.log(math.tan(math.pi / 4 + math.radians(max(-85, min(85, lat))) / 2))
    return x, y

def _scale():
    x0, y0 = merc(LON0, LAT0); x1, y1 = merc(LON1, LAT1)
    sx = (W - 2 * 34) / (x1 - x0); sy = (H - 2 * 30) / (y1 - y0)
    s = min(sx, sy)
    ox = (W - s * (x1 - x0)) / 2 - s * x0
    oy = (H - s * (y1 - y0)) / 2 + s * y1
    return s, ox, oy

S, OX, OY = _scale()

def project(lon, lat):
    x, y = merc(lon, lat)
    return [round(S * x + OX, 1), round(OY - S * y, 1)]

def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)

geo = load('data/processed/geo.json')
hom = load('data/processed/homicides.json')
cart = load('data/processed/cartels.json')
hot = load('data/curated/hotspots.json')
tour = load('data/curated/tourists.json')
narr = load('data/curated/narrative.json')

# --- Russian state names ---
RU_NAMES = {
    '01': 'Агуаскальентес', '02': 'Нижняя Калифорния', '03': 'Южная Нижняя Калифорния', '04': 'Кампече',
    '05': 'Коауила', '06': 'Колима', '07': 'Чьяпас', '08': 'Чиуауа', '09': 'Мехико (CDMX)',
    '10': 'Дуранго', '11': 'Гуанахуато', '12': 'Герреро', '13': 'Идальго', '14': 'Халиско',
    '15': 'Штат Мехико', '16': 'Мичоакан', '17': 'Морелос', '18': 'Наярит', '19': 'Нуэво-Леон',
    '20': 'Оахака', '21': 'Пуэбла', '22': 'Керетаро', '23': 'Кинтана-Роо', '24': 'Сан-Луис-Потоси',
    '25': 'Синалоа', '26': 'Сонора', '27': 'Табаско', '28': 'Тамаулипас', '29': 'Тласкала',
    '30': 'Веракрус', '31': 'Юкатан', '32': 'Сакатекас',
}

# --- merge geo + homicides ---
hom_by = {s['code']: s for s in hom['states']}
states = []
for g in geo['states']:
    h = hom_by[g['code']]
    states.append({
        'code': g['code'], 'name': h['name'], 'ru': RU_NAMES[g['code']], 'd': g['d'],
        'label': g['label'], 'centroid': g['centroid'], 'bbox': g['bbox'], 'area': g['area'],
        'counts': h['counts'], 'rates': h['rates'], 'pop': h['pop'],
    })
states.sort(key=lambda s: s['code'])

# --- hotspot interpolation ---
def interp(profile, year):
    pts = sorted(profile)
    if year <= pts[0][0]: return pts[0][1]
    if year >= pts[-1][0]: return pts[-1][1]
    for (y0, v0), (y1, v1) in zip(pts, pts[1:]):
        if y0 <= year <= y1:
            t = (year - y0) / (y1 - y0)
            return v0 + (v1 - v0) * t
    return pts[-1][1]

hotspots = []
for h in hot['items']:
    xy = project(h['lon'], h['lat'])
    w = [round(interp(h['profile'], y) * 100, 1) for y in YEARS]  # profiles are 0–1 → index 0–100
    hotspots.append({
        'id': h['id'], 'name': h['name'], 'state': h['state'], 'x': xy[0], 'y': xy[1],
        'w': w, 'note': h['note'], 'peak': max(range(len(w)), key=lambda i: w[i]),
    })

tourists = []
for t in tour['items']:
    xy = project(t['lon'], t['lat'])
    tourists.append({**t, 'x': xy[0], 'y': xy[1]})

# --- cartel presence series ---
cart_ids = [m['id'] for m in cart['meta']]
state_codes = [s['code'] for s in states]
presence, strong, score = {}, {}, {}
for cid in cart_ids:
    p, st, sc = [], [], []
    for y in YEARS:
        yd = cart['byYear'][str(y)]
        p.append(sum(1 for c in state_codes if any(x[0] == cid for x in yd[c])))
        st.append(sum(1 for c in state_codes if any(x[0] == cid and x[1] == 3 for x in yd[c])))
        sc.append(sum(l for c in state_codes for x in yd[c] if x[0] == cid for l in [x[1]]))
    presence[cid] = p; strong[cid] = st; score[cid] = sc
    m = cart['meta'][cart_ids.index(cid)]
    m['peakYear'] = YEARS[max(range(len(sc)), key=lambda i: sc[i])]
    m['presence2026'] = p[-1]
    m['strong2026'] = st[-1]

data = {
    'meta': {
        'built': '2026-12-22', 'years': YEARS, 'months2026': 11,
        'hotspotNote': hot['note'], 'touristNote': tour['note'], 'touristTypes': tour['types'],
    },
    'geo': {
        'width': geo['width'], 'height': geo['height'], 'neighbours': geo['neighbours'],
        'graticule': geo['graticule'], 'bounds': geo['bounds'],
        'countryLabels': [
            {'text': 'СОЕДИНЁННЫЕ ШТАТЫ', 'x': project(-101.2, 31.35)[0], 'y': project(-101.2, 31.35)[1], 'size': 15},
            {'text': 'ГВАТЕМАЛА', 'x': project(-90.55, 15.35)[0], 'y': project(-90.55, 15.35)[1], 'size': 9},
            {'text': 'БЕЛИЗ', 'x': project(-88.55, 17.25)[0], 'y': project(-88.55, 17.25)[1], 'size': 8},
            {'text': 'КУБА', 'x': 996, 'y': project(-85.2, 22.2)[1], 'size': 9, 'anchor': 'end'},
        ],
    },
    'states': states,
    'national': hom['national'],
    'cartels': {
        'meta': cart['meta'], 'byYear': cart['byYear'],
        'presence': presence, 'strong': strong, 'score': score,
    },
    'hotspots': hotspots,
    'tourists': tourists,
    'narrative': {'eras': narr['eras'], 'years': narr['years'], 'methodology': narr['methodology'], 'sources': narr['sources']},
}

if __name__ == '__main__':
    src = os.path.join(ROOT, 'src')
    tpl = open(os.path.join(src, 'template.html'), encoding='utf-8').read()
    css = open(os.path.join(src, 'styles.css'), encoding='utf-8').read()
    js = open(os.path.join(src, 'app.js'), encoding='utf-8').read()
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    # make inline script safe
    payload = payload.replace('</', '<\\/')
    html = tpl.replace('/*__CSS__*/', css).replace('/*__JS__*/', js).replace('/*__DATA__*/', 'window.ATLAS_DATA=' + payload + ';')
    out = os.path.join(ROOT, 'index.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('built', out, 'bytes', os.path.getsize(out))
    print('states', len(states), 'hotspots', len(hotspots), 'tourists', len(tourists), 'cartels', len(cart_ids))
    for m in cart['meta']:
        print(f"  {m['id']:<10} peak {m['peakYear']} presence2026 {m['presence2026']:>2} strong2026 {m['strong2026']}")
    # quick sanity
    for h in hotspots[:3]:
        print(h['id'], h['x'], h['y'], h['w'][:5], h['w'][-3:])
