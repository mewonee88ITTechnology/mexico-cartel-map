"""Focused checks: clickable timeline bars, cartel ordering/CJNG visibility."""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file:///' + os.path.join(ROOT, 'index.html').replace('\\', '/')
OUT = os.path.join(ROOT, 'shots')
EXE = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=EXE, headless=True)
    ctx = browser.new_context(viewport={'width': 1440, 'height': 980}, locale='ru-RU')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    page.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(700)

    # --- timeline bars
    def state():
        return (page.locator('#tlYear').inner_text(), page.locator('#tlCount').inner_text().replace('\n', ' '),
                page.locator('#yearSlider').input_value(), page.locator('.tl-bar.is-active').get_attribute('data-year'),
                page.locator('.tl-bar[aria-current="true"]').get_attribute('data-year'))
    print('initial:', state())
    page.evaluate("() => { const el = document.querySelector('#atlas'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 76); }")
    page.wait_for_timeout(400)
    page.locator('.tl-bar[data-year="2014"]').click()
    page.wait_for_timeout(450)
    print('after click 2014:', state(), '| kpi:', page.locator('#kpiBlock .kpi-tile').first.inner_text().replace('\n', ' ')[:60])
    page.locator('.tl-bar[data-year="2005"]').click()
    page.wait_for_timeout(450)
    print('after click 2005:', state(), '| hotspots:', page.locator('#hotspotLayer .hotspot').count())
    # click on the bar's bottom empty area too (button is full height)
    box = page.locator('.tl-bar[data-year="2022"]').bounding_box()
    page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] - 3)
    page.wait_for_timeout(400)
    print('after click near baseline 2022:', state())
    # keyboard: focus a bar and press Enter
    page.locator('.tl-bar[data-year="2000"]').focus(); page.keyboard.press('Enter')
    page.wait_for_timeout(400)
    print('after Enter on 2000:', state())
    # while playing, a bar click stops playback and sets the year
    page.locator('#playBtn').click(); page.wait_for_timeout(300)
    page.locator('.tl-bar[data-year="2018"]').click(); page.wait_for_timeout(500)
    print('click during play -> 2018:', state(), '| play btn:', page.locator('#playBtn').get_attribute('class'))
    page.screenshot(path=os.path.join(OUT, 't-timeline-2018.png'))

    # --- cartels
    page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(200)
    print('chips:', page.locator('#cartelChips .chip').all_inner_texts()[:5], '... total', page.locator('#cartelChips .chip').count())
    heads = page.locator('#cartelGrid .cartel-card h3').all_inner_texts()
    print('cards:', len(heads), heads[:4])
    cj = page.locator('#cartelGrid .cartel-card[data-cartel="CJNG"]')
    print('CJNG card class:', cj.get_attribute('class'), '| badge:', cj.locator('.cc-lead').inner_text(), '| status:', cj.locator('.cc-status').inner_text())
    # click CJNG chip at 2026
    page.locator('#cartelChips .chip[data-id="CJNG"]').click(); page.wait_for_timeout(500)
    print('CJNG filter 2026:', page.locator('#mapStatus').inner_text(), '| pills:', page.locator('#cartelLayer .cartel-pill').count(), '| focus states:', page.locator('#states .state.is-focus').count(), '| dim:', page.locator('#states .state.is-dim').count())
    page.locator('#clearCartel').click(); page.wait_for_timeout(200)
    # click CJNG chip at 2005 -> should toast "not marked" and show no pills
    page.locator('.tl-bar[data-year="2005"]').click(); page.wait_for_timeout(400)
    page.locator('#cartelChips .chip[data-id="CJNG"]').click(); page.wait_for_timeout(500)
    print('CJNG filter 2005 status:', page.locator('#mapStatus').inner_text(), '| toast:', page.locator('#toast').inner_text(), '| pill count:', page.locator('#cartelLayer .cartel-pill').count())
    page.screenshot(path=os.path.join(OUT, 't-cjng-2005.png'))
    page.locator('#clearCartel').click(); page.wait_for_timeout(200)
    page.locator('.tl-bar[data-year="2026"]').click(); page.wait_for_timeout(400)
    # CJNG card button: scroll to cartels, click "Показать на карте"
    el_top = page.evaluate("() => document.querySelector('#cartels').getBoundingClientRect().top + window.scrollY")
    page.evaluate("(y) => window.scrollTo(0, y)", el_top - 70); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 't-cartels-lead.png'))
    cj.locator('.cc-btn').click(); page.wait_for_timeout(1300)
    print('after CJNG card button: year', page.locator('#tlYear').inner_text(), '| status', page.locator('#mapStatus').inner_text(), '| toast', page.locator('#toast').inner_text())
    print('errors:', errs)
    ctx.close()
    browser.close()
print('done')
