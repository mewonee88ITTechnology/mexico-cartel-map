"""More targeted screenshots: cartels, travel, about, modal, drawer."""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file:///' + os.path.join(ROOT, 'index.html').replace('\\', '/')
OUT = os.path.join(ROOT, 'shots')
EXE = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

def top_of(page, sel):
    return page.evaluate("(s) => document.querySelector(s).getBoundingClientRect().top + window.scrollY", sel)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=EXE, headless=True)
    ctx = browser.new_context(viewport={'width': 1440, 'height': 980}, locale='ru-RU')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    page.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    page.goto(URL, wait_until='load'); page.wait_for_timeout(700)

    page.evaluate("(y) => window.scrollTo(0, y)", top_of(page, '#cartels') - 70); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 's-cartels.png'))
    page.evaluate("(y) => window.scrollTo(0, y)", top_of(page, '#travel') - 70); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 's-travel.png'))
    page.evaluate("(y) => window.scrollTo(0, y)", top_of(page, '#about') - 70); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 's-about.png'))
    page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)"); page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUT, 's-footer.png'))

    # modal
    page.locator('.nav-method').click(); page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(OUT, 's-modal.png'))
    page.locator('.modal-body').evaluate("el => el.scrollTop = el.scrollHeight"); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, 's-modal-2.png'))
    page.keyboard.press('Escape'); page.wait_for_timeout(300)

    # drawer via state search (Jalisco, zoomed out, 2025)
    page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(200)
    page.evaluate("""() => {
      const el = document.querySelector('#states .state[data-id="14"]');
      el.dispatchEvent(new MouseEvent('click', {bubbles: true}));
    }""")
    page.wait_for_timeout(700)
    page.screenshot(path=os.path.join(OUT, 's-drawer-top.png'))
    page.locator('.drawer-body').evaluate("el => el.scrollTop = 620"); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, 's-drawer-mid.png'))
    page.locator('.drawer-body').evaluate("el => el.scrollTop = el.scrollHeight"); page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(OUT, 's-drawer-bottom.png'))
    # zoom button from drawer
    page.locator('[data-zoom-state]').click(); page.wait_for_timeout(1100)
    print('after zoom button: drawer class', page.locator('#stateDrawer').get_attribute('class'), '| viewBox', page.locator('#map').get_attribute('viewBox'), '| toast', page.locator('#toast').inner_text())
    page.screenshot(path=os.path.join(OUT, 's-after-zoom-btn.png'))
    print('errs:', errs)
    ctx.close()

    mctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ru-RU')
    mp = mctx.new_page()
    merrs = []
    mp.on('pageerror', lambda e: merrs.append('PAGEERROR ' + str(e)))
    mp.on('console', lambda m: merrs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    mp.goto(URL, wait_until='load'); mp.wait_for_timeout(700)
    mp.evaluate("(y) => window.scrollTo(0, y)", top_of(mp, '#cartels') - 20); mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(OUT, 'sm-cartels.png'))
    mp.evaluate("(y) => window.scrollTo(0, y)", top_of(mp, '#travel') - 20); mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(OUT, 'sm-travel.png'))
    mp.evaluate("() => window.scrollTo(0, 0)"); mp.wait_for_timeout(200)
    mp.evaluate("""() => {
      const el = document.querySelector('#states .state[data-id="14"]');
      el.dispatchEvent(new MouseEvent('click', {bubbles: true}));
    }""")
    mp.wait_for_timeout(800)
    mp.screenshot(path=os.path.join(OUT, 'sm-drawer.png'))
    print('mobile drawer:', mp.locator('#drawerTitle').inner_text(), '| errs:', merrs)
    mctx.close()
    browser.close()
print('done')
