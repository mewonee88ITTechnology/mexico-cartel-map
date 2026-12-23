import urllib.request, urllib.parse, re, sys, html
sys.stdout.reconfigure(encoding='utf-8')
q = sys.argv[1] if len(sys.argv) > 1 else 'El Mencho CJNG 2026'
u = 'https://news.google.com/rss/search?q=' + urllib.parse.quote(q) + '&hl=en-US&gl=US&ceid=US:en'
req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
t = urllib.request.urlopen(req, timeout=30).read().decode('utf-8')
for m in re.findall(r'<item>([\s\S]*?)</item>', t)[:15]:
    title = html.unescape((re.search(r'<title>([\s\S]*?)</title>', m) or [None,''])[1])
    link = (re.search(r'<link>([\s\S]*?)</link>', m) or [None,''])[1]
    date = (re.search(r'<pubDate>([\s\S]*?)</pubDate>', m) or [None,''])[1]
    print(date[:16], '|', title[:130])
    print('  ', link[:240])
