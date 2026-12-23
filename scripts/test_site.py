"""Smoke-test the built atlas with Playwright (local Chrome/Edge, file:// URL)."""
import os, sys, time, json, glob
sys.stdout.reconfigure(encoding='utf-8')
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file:///' + os.path.join(ROOT, 'index.html').replace('\\', '/')
OUT = os.path.join(ROOT, 'shots')
os.makedirs(OUT, exist_ok=True)

CANDIDATES = [
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
]
exe = next((p for p in CANDIDATES if os.path.exists(p)), None)
print('browser:', exe)

with sync_playwright() as pw:
    args = ['--allow-file-access-from-files', '--disable-web-security'] if False else []
    browser = pw.chromium.launch(executable_path=exe, headless=True) if exe else pw.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={'width': 1440, 'height': 960}, device_scale_factor=1, locale='ru-RU')
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append('PAGEERROR: ' + str(e)))
    page.on('console', lambda m: errors.append('CONSOLE ' + m.type + ': ' + m.text) if m.type in ('error', 'warning') else None)
    page.goto(URL, wait_until='load')
    page.wait_for_timeout(900)
    print('title:', page.title())
    print('svg states:', page.locator('#states .state').count(), 'hotspots:', page.locator('#hotspotLayer .hotspot').count(),
          'pills:', page.locator('#cartelLayer .cartel-pill').count(), 'tourists:', page.locator('#touristLayer .tourist').count(),
          'labels:', page.locator('#labelLayer .map-label').count())
    print('errors after load:', errors)
    page.screenshot(path=os.path.join(OUT, 'desktop-full.png'), full_page=True)

    # --- atlas viewport
    atlas = page.locator('#atlas')
    atlas.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    page.screenshot(path=os.path.join(OUT, 'desktop-atlas.png'))
    print('kpi:', page.locator('#kpiBlock').inner_text().replace('\n', ' | ')[:300])
    print('labels:', page.locator('#labelLayer .map-label').all_text_contents())

    # --- find a free interior point of a state (not covered by a pill/hotspot/label)
    def state_point(code, skip=(70, 70, 330, 130)):
        return page.evaluate("""([code, skip]) => {
          const svg = document.querySelector('#map'); const r = svg.getBoundingClientRect();
          for (let gy = skip[1]; gy < r.height - skip[3]; gy += 9) {
            for (let gx = skip[0]; gx < r.width - skip[2]; gx += 9) {
              const el = document.elementFromPoint(r.left + gx, r.top + gy);
              const t = el && el.closest ? el.closest('[data-tip]') : null;
              if (t && t.getAttribute('data-tip') === 'state' && t.getAttribute('data-id') === code) return {x: r.left + gx, y: r.top + gy, tag: el.tagName};
            }
          }
          return null;
        }""", [code, list(skip)])

    # --- hover state (Jalisco) & tooltip
    pt = state_point('14')
    print('Jalisco point:', pt)
    page.mouse.move(pt['x'], pt['y'])
    page.wait_for_timeout(350)
    print('tooltip visible:', page.locator('#tooltip').is_visible(), '|', page.locator('#tooltip').inner_text().replace('\n', ' | ')[:260])
    print('hover class on real path:', page.locator('#states .state[data-id="14"]').get_attribute('class'))
    page.screenshot(path=os.path.join(OUT, 'desktop-hover.png'))

    # --- click state -> drawer
    page.mouse.click(pt['x'], pt['y'])
    page.wait_for_timeout(600)
    print('drawer open:', page.locator('#stateDrawer').get_attribute('class'), '|', page.locator('#drawerTitle').inner_text())
    page.screenshot(path=os.path.join(OUT, 'desktop-drawer.png'))
    print('drawer errs:', errors[-3:])
    page.keyboard.press('Escape')
    page.wait_for_timeout(500)

    # --- tiny state hit areas: find a point that hits an invisible .state-hit path and click it
    print('state-hit clones:', page.locator('#states .state-hit').count())
    hit = page.evaluate("""() => {
          const svg = document.querySelector('#map'); const r = svg.getBoundingClientRect();
          for (let gy = 20; gy < r.height - 40; gy += 3) {
            for (let gx = 20; gx < r.width - 20; gx += 3) {
              const el = document.elementFromPoint(r.left + gx, r.top + gy);
              if (el && el.classList && el.classList.contains('state-hit')) return {x: r.left + gx, y: r.top + gy, id: el.getAttribute('data-id')};
            }
          }
          return null;
        }""")
    print('state-hit point:', hit)
    if hit:
        page.mouse.click(hit['x'], hit['y'])
        page.wait_for_timeout(600)
        print('click on hit clone -> drawer:', page.locator('#drawerTitle').inner_text())
        page.keyboard.press('Escape')
        page.wait_for_timeout(500)

    # --- year 2010 via slider
    page.evaluate("document.querySelector('#yearSlider').value = 10; document.querySelector('#yearSlider').dispatchEvent(new Event('input', {bubbles:true}));")
    page.wait_for_timeout(700)
    print('year after slider:', page.locator('#tlYear').inner_text(), '|', page.locator('#tlCount').inner_text(), '|', page.locator('#narrTitle').inner_text())
    print('svg count 2010 hotspots:', page.locator('#hotspotLayer .hotspot').count(), 'pills:', page.locator('#cartelLayer .cartel-pill').count())
    page.screenshot(path=os.path.join(OUT, 'desktop-2010.png'))

    # --- metric switch
    page.locator('.ms-btn[data-metric="count"]').click()
    page.wait_for_timeout(400)
    print('metric status:', page.locator('#mapStatus').inner_text())
    page.screenshot(path=os.path.join(OUT, 'desktop-2010-count.png'))
    page.locator('.ms-btn[data-metric="rate"]').click()

    # --- cartel chip CJNG
    page.locator('#cartelChips .chip[data-id="CJNG"]').click()
    page.wait_for_timeout(500)
    print('after chip:', page.locator('#mapStatus').inner_text(), '| dim states:', page.locator('#states .state.is-dim').count(), '| pills:', page.locator('#cartelLayer .cartel-pill').count())
    page.screenshot(path=os.path.join(OUT, 'desktop-2010-cjng.png'))

    # --- back to 2026, clear, zoom
    page.evaluate("document.querySelector('#yearSlider').value = 26; document.querySelector('#yearSlider').dispatchEvent(new Event('input', {bubbles:true}));")
    page.wait_for_timeout(500)
    page.locator('#clearCartel').click()
    page.wait_for_timeout(300)
    page.locator('#zoomIn').click(); page.locator('#zoomIn').click()
    page.wait_for_timeout(500)
    print('zoomed viewBox:', page.locator('#map').get_attribute('viewBox'), 'state labels visible:', page.locator('#stateLabels .state-label').evaluate_all("els => els.filter(e => e.style.display !== 'none').length"))
    page.screenshot(path=os.path.join(OUT, 'desktop-zoom.png'))
    page.locator('#zoomReset').click()

    # --- play for 2 steps
    page.locator('#playBtn').click()
    page.wait_for_timeout(2300)
    print('playing year:', page.locator('#tlYear').inner_text(), 'btn class:', page.locator('#playBtn').get_attribute('class'))
    page.locator('#playBtn').click()
    page.wait_for_timeout(200)

    # --- method modal
    page.locator('.nav-method').click()
    page.wait_for_timeout(500)
    print('modal visible:', page.locator('#methodModal').is_visible(), 'len:', len(page.locator('#methodBody').inner_text()))
    page.screenshot(path=os.path.join(OUT, 'desktop-method.png'))
    page.keyboard.press('Escape')
    page.wait_for_timeout(300)

    # --- era card, cartel card, travel flow
    page.locator('#eraGrid .era-card').nth(4).locator('.era-btn').click()
    page.wait_for_timeout(1200)
    print('after era click year:', page.locator('#tlYear').inner_text())
    page.locator('#cartelGrid .cartel-card').nth(1).locator('.cc-btn').click()
    page.wait_for_timeout(1300)
    print('after cartel card: year', page.locator('#tlYear').inner_text(), 'status', page.locator('#mapStatus').inner_text())
    page.screenshot(path=os.path.join(OUT, 'desktop-cjng-card.png'))
    page.locator('#clearCartel').click()

    # travel tabs + card
    page.locator('#travel').scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    print('travel cards all:', page.locator('#travelGrid .tr-card').count())
    page.locator('.tt-tab[data-tfilter="avoid"]').click()
    page.wait_for_timeout(300)
    print('travel cards avoid:', page.locator('#travelGrid .tr-card').count(), page.locator('#travelGrid .tr-card h3').all_inner_texts())
    page.screenshot(path=os.path.join(OUT, 'desktop-travel.png'))
    page.locator('.tt-tab[data-tfilter="safe"]').click()
    page.locator('#travelGrid .tr-card').first.locator('.tr-btn').click()
    page.wait_for_timeout(1200)
    print('after travel card: year', page.locator('#tlYear').inner_text(), 'drawer:', page.locator('#drawerTitle').inner_text(), 'focus tour:', page.locator('#stateDrawer .d-tour.is-focus').count())
    page.screenshot(path=os.path.join(OUT, 'desktop-travel-drawer.png'))
    page.keyboard.press('Escape')
    page.wait_for_timeout(400)

    # horizontal overflow check
    print('overflow desktop:', page.evaluate("document.documentElement.scrollWidth - window.innerWidth"))
    print('ALL ERRORS:', errors)
    ctx.close()

    # ================= mobile =================
    mctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ru-RU')
    mp = mctx.new_page()
    merrors = []
    mp.on('pageerror', lambda e: merrors.append('PAGEERROR: ' + str(e)))
    mp.on('console', lambda m: merrors.append('CONSOLE ' + m.type + ': ' + m.text) if m.type == 'error' else None)
    mp.goto(URL, wait_until='load')
    mp.wait_for_timeout(800)
    mp.screenshot(path=os.path.join(OUT, 'mobile-full.png'), full_page=True)
    mp.evaluate("() => { const el = document.querySelector('#mapWrap'); const r = el.getBoundingClientRect(); window.scrollBy(0, r.top - 70); }")
    mp.wait_for_timeout(450)
    mp.screenshot(path=os.path.join(OUT, 'mobile-atlas.png'))
    print('mobile overflow:', mp.evaluate("document.documentElement.scrollWidth - window.innerWidth"))
    # tap a state
    mpt = mp.evaluate("""() => {
          const svg = document.querySelector('#map'); const r = svg.getBoundingClientRect();
          for (let gy = 12; gy < r.height - 12; gy += 4) {
            for (let gx = 8; gx < r.width - 8; gx += 4) {
              const el = document.elementFromPoint(r.left + gx, r.top + gy);
              const t = el && el.closest ? el.closest('[data-tip]') : null;
              if (t && t.getAttribute('data-tip') === 'state' && t.getAttribute('data-id') === '14') return {x: r.left + gx, y: r.top + gy};
            }
          }
          return null;
        }""")
    print('mobile Jalisco tap point:', mpt)
    if mpt: mp.touchscreen.tap(mpt['x'], mpt['y'])
    mp.wait_for_timeout(700)
    print('mobile drawer:', mp.locator('#stateDrawer').get_attribute('class'), mp.locator('#drawerTitle').inner_text())
    mp.screenshot(path=os.path.join(OUT, 'mobile-drawer.png'))
    mp.keyboard.press('Escape')
    mp.wait_for_timeout(400)
    mp.locator('#travel').scroll_into_view_if_needed(); mp.wait_for_timeout(300)
    mp.screenshot(path=os.path.join(OUT, 'mobile-travel.png'))
    print('mobile errors:', merrors)
    mctx.close()
    browser.close()
print('done')
