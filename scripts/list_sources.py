import urllib.request, re, html, sys
sys.stdout.reconfigure(encoding='utf-8')

u = 'https://www.gob.mx/sesnsp/acciones-y-programas/datos-abiertos-de-incidencia-delictiva'
req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
t = urllib.request.urlopen(req, timeout=30).read().decode('utf-8')
links = []
for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([\s\S]*?)</a>', t):
    href = html.unescape(m.group(1))
    txt = re.sub('<[^>]+>', ' ', m.group(2))
    txt = ' '.join(html.unescape(txt).split())
    if 'sharepoint' in href and ('Incidencia' in txt or '1997' in txt or '2015' in txt or '2014' in txt or '2011' in txt or 'Diccionario' in txt):
        links.append((txt, href))
for i, (txt, href) in enumerate(links):
    print(i, txt[:130])
    print('   ', href)
