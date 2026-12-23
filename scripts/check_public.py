"""Load the public tunnel URL in a real browser (bypassing the local VPN DNS that returns only AAAA)."""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'https://vocational-production-maintain-table.trycloudflare.com/'
IP = sys.argv[2] if len(sys.argv) > 2 else '104.16.230.132'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

args = []
if IP and IP != '-':
    args.append('--host-resolver-rules=MAP %s %s' % (URL.split('//')[1].split('/')[0], IP))

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=EXE, headless=True, args=args)
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900}, locale='ru-RU')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    page.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    resp = page.goto(URL, wait_until='load', timeout=60000)
    page.wait_for_timeout(1200)
    print('status:', resp.status, '| title:', page.title())
    print('states:', page.locator('#states .state').count(), '| hotspots:', page.locator('#hotspotLayer .hotspot').count(),
          '| pills:', page.locator('#cartelLayer .cartel-pill').count(), '| tourists:', page.locator('#touristLayer .tourist').count())
    print('kpi year:', page.locator('#tlYear').inner_text(), '| count:', page.locator('#tlCount').inner_text().replace('\n', ' '))
    page.locator('.tl-bar[data-year="2010"]').click(); page.wait_for_timeout(500)
    print('after bar click 2010:', page.locator('#tlYear').inner_text(), '|', page.locator('#tlCount').inner_text().replace('\n', ' '))
    print('chron cards:', page.locator('#chronList .chron-card').count(), '| summary stats:', page.locator('#summaryBlock .sum-stat strong').all_text_contents())
    page.screenshot(path=os.path.join(ROOT, 'shots', 'public-check.png'))
    print('errors:', errs)
    ctx.close(); browser.close()
print('done')
