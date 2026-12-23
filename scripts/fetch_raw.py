import urllib.request, os, sys
sys.stdout.reconfigure(encoding='utf-8')
os.makedirs('data/raw', exist_ok=True)
files = {
 'estatal.csv': 'https://raw.githubusercontent.com/lapanquecita/incidencia-delictiva/main/data/estatal.csv',
 'estatal_n.csv': 'https://raw.githubusercontent.com/lapanquecita/incidencia-delictiva/main/data/estatal_n.csv',
 'poblacion.csv': 'https://raw.githubusercontent.com/lapanquecita/incidencia-delictiva/main/assets/poblacion.csv',
 'mexico.json': 'https://raw.githubusercontent.com/lapanquecita/incidencia-delictiva/main/assets/mexico.json',
 'README_lapanquecita.md': 'https://raw.githubusercontent.com/lapanquecita/incidencia-delictiva/main/README.md',
 'cartels.json': 'https://raw.githubusercontent.com/nandotres/cartelMap/main/public/cartels.json',
 'cartelMap_README.md': 'https://raw.githubusercontent.com/nandotres/cartelMap/main/README.md',
}
for name, url in files.items():
    dst = os.path.join('data/raw', name)
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        print('exists', name, os.path.getsize(dst)); continue
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=60).read()
        open(dst, 'wb').write(data)
        print('ok', name, len(data))
    except Exception as e:
        print('ERR', name, e)
