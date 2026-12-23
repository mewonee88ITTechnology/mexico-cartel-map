"""Screenshots + checks for the new summary / chronology blocks."""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file:///' + os.path.join(ROOT, 'index.html').replace('\\', '/')
OUT = os.path.join(ROOT, 'shots')
EXE = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

def goto_y(page, y):
    page.evaluate("(y) => window.scrollTo(0, y)", y)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=EXE, headless=True)
    ctx = browser.new_context(viewport={'width': 1440, 'height': 980}, locale='ru-RU')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    page.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(700)
    print('sum stats:', page.locator('.sum-stat').all_inner_texts())
    print('sum points:', page.locator('.sum-points li').count())
    print('sum point 4:', page.locator('.sum-points li').nth(3).inner_text().replace('\n', ' | '))
    print('sum point 5:', page.locator('.sum-points li').nth(4).inner_text().replace('\n', ' | '))
    print('sum rank rows:', page.locator('.sum-row').all_inner_texts())
    print('sum rank foot:', page.locator('.sum-rank-foot').inner_text())
    print('chron cards:', page.locator('.chron-card').count(), 'groups:', page.locator('.chron-era').count(), 'jump:', page.locator('.chron-jump-btn').all_inner_texts())

    top = page.evaluate("() => document.querySelector('#chronicle').getBoundingClientRect().top + window.scrollY")
    goto_y(page, top - 70); page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(OUT, 'c-summary.png'))
    goto_y(page, top + 560); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 'c-summary-2.png'))
    goto_y(page, top + 1180); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 'c-eras.png'))
    # chronology mid
    ce0 = page.evaluate("() => document.querySelector('#ce0').getBoundingClientRect().top + window.scrollY")
    goto_y(page, ce0 - 30); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 'c-chron-2000.png'))
    ce4 = page.evaluate("() => document.querySelector('#ce4').getBoundingClientRect().top + window.scrollY")
    goto_y(page, ce4 - 40); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 'c-chron-2024.png'))

    # click a chronology card -> year opens on map
    page.locator('.chron-card .ch-year[data-chron-year="2010"]').click()
    page.wait_for_timeout(1200)
    print('after chron click year:', page.locator('#tlYear').inner_text(), 'scrollY:', page.evaluate('window.scrollY'))
    # jump chip
    page.locator('#chronicle').scroll_into_view_if_needed(); page.wait_for_timeout(300)
    page.locator('.chron-jump-btn').nth(1).click(); page.wait_for_timeout(900)
    print('after jump ce1 top:', page.evaluate("() => Math.round(document.querySelector('#ce1').getBoundingClientRect().top)"), 'errs:', errs)
    ctx.close()

    mctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ru-RU')
    mp = mctx.new_page()
    merrs = []
    mp.on('pageerror', lambda e: merrs.append('PAGEERROR ' + str(e)))
    mp.on('console', lambda m: merrs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    mp.goto(URL, wait_until='load'); mp.wait_for_timeout(700)
    mtop = mp.evaluate("() => document.querySelector('#chronicle').getBoundingClientRect().top + window.scrollY")
    goto_y(mp, mtop - 60); mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(OUT, 'cm-summary.png'))
    goto_y(mp, mtop + 760); mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(OUT, 'cm-summary-2.png'))
    mce = mp.evaluate("() => document.querySelector('#ce0').getBoundingClientRect().top + window.scrollY")
    goto_y(mp, mce - 20); mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(OUT, 'cm-chron.png'))
    print('mobile overflow:', mp.evaluate('document.documentElement.scrollWidth - window.innerWidth'), 'errs:', merrs)
    mctx.close()
    browser.close()
print('done')
