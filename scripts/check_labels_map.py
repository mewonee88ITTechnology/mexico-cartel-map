"""Verify map label de-duplication and CJNG priority in 2026 pills."""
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

    labels26 = page.eval_on_selector_all('#labelLayer text', 'els => els.map(e => e.textContent)')
    print('2026 labels:', labels26)
    pills26 = page.eval_on_selector_all('#cartelLayer .cartel-pill .pill-text', 'els => els.map(e => e.textContent)')
    from collections import Counter
    print('2026 pills:', dict(Counter(pills26)), 'total', len(pills26))
    # which states show CDS as the leading pill at 2026?
    cds_states = page.evaluate("""() => {
      const out = [];
      document.querySelectorAll('#cartelLayer .cartel-pill').forEach(g => {
        const t = g.querySelector('.pill-text');
        if (t && t.textContent === 'CDS') out.push(g.getAttribute('data-id'));
      });
      return out;
    }""")
    print('2026 states with CDS as leading pill:', cds_states)

    page.evaluate("() => { const el = document.querySelector('#atlas'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 76); }")
    page.wait_for_timeout(300)
    page.locator('.tl-bar[data-year="2005"]').click(); page.wait_for_timeout(450)
    print('2005 labels:', page.eval_on_selector_all('#labelLayer text', 'els => els.map(e => e.textContent)'))
    page.locator('#cartelChips .chip[data-id="CJNG"]').click(); page.wait_for_timeout(500)
    print('2005 CJNG-filter labels:', page.eval_on_selector_all('#labelLayer text', 'els => els.map(e => e.textContent)'))
    page.screenshot(path=os.path.join(OUT, 't-cjng-2005.png'))
    page.locator('#clearCartel').click(); page.wait_for_timeout(300)
    print('errors:', errs)
    ctx.close(); browser.close()
print('done')
