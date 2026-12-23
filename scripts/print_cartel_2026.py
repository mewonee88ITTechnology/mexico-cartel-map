import json, sys
sys.stdout.reconfigure(encoding='utf-8')
C = json.load(open('data/processed/cartels.json', encoding='utf-8'))
for yr in ('2025', '2026'):
    yd = C['byYear'][yr]
    print('===', yr)
    stats = {}
    for code, ents in yd.items():
        for cid, lvl in ents:
            stats.setdefault(cid, {1: [], 2: [], 3: []})[lvl].append(code)
    for cid in ['CDS', 'CJNG', 'CDG', 'ZETAS', 'CDN', 'CDJ', 'CAF', 'LFM', 'CU', 'CSRL', 'BLO', 'GU', 'ROJOS', 'TEMPLARIOS']:
        if cid in stats:
            s = stats[cid]
            print(f"{cid:10s} L3={len(s[3])} {','.join(s[3])} | L2={len(s[2])} {','.join(s[2])} | L1={len(s[1])} {','.join(s[1])}")
