"""Targeted screenshots for visual review."""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file:///' + os.path.join(ROOT, 'index.html').replace('\\', '/')
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)
EXE = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

def scroll_atlas(page, offset=76):
    page.evaluate("(o) => { const el = document.querySelector('#atlas'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - o); }", offset)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=EXE, headless=True)
    # desktop
    ctx = browser.new_context(viewport={'width': 1440, 'height': 980}, locale='ru-RU')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(800)
    page.screenshot(path=os.path.join(OUT, 'd-hero.png'))
    scroll_atlas(page); page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(OUT, 'd-atlas-2026.png'))
    print('labels at 2026:', page.locator('#labelLayer .map-label').all_text_contents())
    page.locator('#zoomIn').click(); page.locator('#zoomIn').click(); page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(OUT, 'd-atlas-zoom.png'))
    print('state labels visible:', page.locator('#stateLabels .state-label').evaluate_all("els => els.filter(e => e.style.display !== 'none').length"))
    page.locator('#zoomReset').click(); page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#yearSlider').value = 10; document.querySelector('#yearSlider').dispatchEvent(new Event('input', {bubbles:true}));")
    page.wait_for_timeout(500); page.screenshot(path=os.path.join(OUT, 'd-atlas-2010.png'))
    page.evaluate("document.querySelector('#yearSlider').value = 0; document.querySelector('#yearSlider').dispatchEvent(new Event('input', {bubbles:true}));")
    page.wait_for_timeout(500); page.screenshot(path=os.path.join(OUT, 'd-atlas-2000.png'))
    page.evaluate("document.querySelector('#yearSlider').value = 26; document.querySelector('#yearSlider').dispatchEvent(new Event('input', {bubbles:true}));")
    page.locator('#cartelChips .chip[data-id="CDS"]').click(); page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(OUT, 'd-atlas-cds.png'))
    print('errors:', errs)
    ctx.close()

    # mobile
    mctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ru-RU')
    mp = mctx.new_page()
    merrs = []
    mp.on('pageerror', lambda e: merrs.append(str(e)))
    mp.on('console', lambda m: merrs.append(m.text) if m.type == 'error' else None)
    mp.goto(URL, wait_until='load'); mp.wait_for_timeout(800)
    mp.screenshot(path=os.path.join(OUT, 'm-hero.png'))
    scroll_atlas(mp, 66); mp.wait_for_timeout(500)
    mp.screenshot(path=os.path.join(OUT, 'm-atlas-top.png'))
    mp.evaluate("window.scrollBy(0, 420)"); mp.wait_for_timeout(300)
    mp.screenshot(path=os.path.join(OUT, 'm-atlas-2.png'))
    mp.evaluate("window.scrollBy(0, 500)"); mp.wait_for_timeout(300)
    mp.screenshot(path=os.path.join(OUT, 'm-atlas-3.png'))
    print('mobile errors:', merrs)
    mctx.close()
    browser.close()
print('done')
