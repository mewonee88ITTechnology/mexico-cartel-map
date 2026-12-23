import urllib.request, os, sys
sys.stdout.reconfigure(encoding='utf-8')
files = {
 'homicidios_estado.csv': 'https://raw.githubusercontent.com/mexicoevalua/incidenciaDelictiva/master/data/homicidios_estado.csv',
 'statepop.csv': 'https://raw.githubusercontent.com/mexicoevalua/incidenciaDelictiva/master/data/statepop.csv',
 'state_names.csv': 'https://raw.githubusercontent.com/mexicoevalua/incidenciaDelictiva/master/data/state_names.csv',
 'mexicoevalua_README.md': 'https://raw.githubusercontent.com/mexicoevalua/incidenciaDelictiva/master/README.md',
 'descarga_de_datos.do': 'https://raw.githubusercontent.com/mexicoevalua/incidenciaDelictiva/master/descarga_de_datos.do',
}
for name, url in files.items():
    dst = os.path.join('data/raw', name)
    req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
    data = urllib.request.urlopen(req, timeout=60).read()
    open(dst, 'wb').write(data)
    print('ok', name, len(data))
