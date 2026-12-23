import urllib.request, sys, os, re, html
sys.stdout.reconfigure(encoding='utf-8')

urls = {
 '2026_delitos': 'https://sspcgob-my.sharepoint.com/:u:/r/personal/cni_sspc_gob_mx/_layouts/15/onedrive.aspx?id=%2Fpersonal%2Fcni%5Fsspc%5Fgob%5Fmx%2FDocuments%2FID%2FDatos%20nov26%2D12%2D25%2FDA%2FRNID%2DDelitos%5FEstatal%2D2026%2Dnov2026%2Ezip&parent=%2Fpersonal%2Fcni%5Fsspc%5Fgob%5Fmx%2FDocuments%2FID%2FDatos%20nov26%2D12%2D25%2FDA&share=cQqe998SddkLSpOHhgErKffoEgUDq3RaVgwO80PWBRWotVyh9Q',
 '2015_delitos': 'https://sspcgob-my.sharepoint.com/:u:/g/personal/cni_sspc_gob_mx/IQB2R_oqafFBTbdF00KSq8bbAWlvhyHJ2bkZM_Ik-VfC48Q?e=Od8lWy',
 '1997_delitos': 'https://sspcgob-my.sharepoint.com/:u:/g/personal/cni_sspc_gob_mx/EVqzqp90BRRMkVmknJvCWRcBZCL2ME6-Q3Ypthcur0KBXA?e=lUwErQ',
}
for name, u in urls.items():
    for suffix in ['', '&download=1']:
        if suffix and '?' not in u: u2 = u + '?download=1'
        else: u2 = u + suffix
        try:
            req = urllib.request.Request(u2, method='HEAD', headers={'User-Agent':'Mozilla/5.0'})
            r = urllib.request.urlopen(req, timeout=20)
            print(name, repr(suffix), r.status, r.geturl()[:170], dict((k,v) for k,v in r.headers.items() if k.lower() in ('content-type','content-length','content-disposition','location')))
        except Exception as e:
            print(name, repr(suffix), 'ERR', type(e).__name__, str(e)[:150])
