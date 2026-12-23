import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8')
import build_site as b
for name, lon, lat in [('US', -101.2, 31.35), ('GT', -90.55, 15.35), ('BZ', -88.55, 17.25), ('CU', -84.9, 22.2), ('CU2', -85.2, 22.4), ('US2', -104, 30.2)]:
    print(name, b.project(lon, lat))
print('scale', b.S, 'ox', b.OX, 'oy', b.OY)
