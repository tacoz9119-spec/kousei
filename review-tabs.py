"""Only test tab coordinates and the retained scene/act operations."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

f=Path('kousei/sync-browser-test.py')
env={'__file__':str(f.resolve()),'__name__':'__fixture__'}
sys.argv=[str(f),'kousei']
exec(compile(f.read_text().split('with sync_playwright() as p:',1)[0],str(f),'exec'),env)
base=env['base']
def coords(page):
    return page.evaluate("""()=>{const bar=document.querySelector('#topbar'),b=bar.getBoundingClientRect();const rect=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]};return {bar:rect(bar),tabs:[...bar.querySelectorAll('.tabs-row .tab')].map(rect),tools:rect(bar.querySelector('.hd-icons')),divider:getComputedStyle(bar.querySelector('.hd-icons'),'::before').display,overflow:bar.scrollWidth-bar.clientWidth}}""")

with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True)
    for w,h,touch in [(1133,744,True),(1440,900,False),(402,874,True)]:
        c=browser.new_context(viewport={'width':w,'height':h},has_touch=touch,service_workers='block')
        if touch:c.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});Object.defineProperty(navigator,'maxTouchPoints',{get:()=>5});")
        c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and 'firebase' not in r.request.url else r.abort())
        page=c.new_page();errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=env['instrumented']))
        page.goto(base+'/index.html',wait_until='domcontentloaded')
        page.wait_for_function('window.T && T.ready()',timeout=20000)
        page.evaluate('T.start(null)')
        page.evaluate('T.seed()');page.evaluate('T.prepareSettings()')
        page.locator('[data-act="open-work"][data-id="w-item"]').click()
        initial=coords(page)
        assert initial['bar'][3]==(55 if w>=1050 else 71) and initial['overflow']<=1,initial
        assert (initial['divider']!='none')==(w>=1050),initial
        def stable():
            m=coords(page)
            assert m==initial,(initial,m)
            assert not page.locator('[data-act="copy-boxes"],.tab-info,.tab-tools').count()
            for x,y,ww,hh in m['tabs']:
                assert x>=0 and x+ww<=w and ww>0 and hh>0,m
        for tab in ['people','plot','boxes','materials','basic','boxes']:
            page.locator(f'.tabs-row [data-v="{tab}"]').click()
            assert page.locator(f'.tabs-row [data-v="{tab}"]').get_attribute('aria-current')=='page'
            stable()
        # Real scene, not an empty boxes fixture: the original conditional controls
        # used to change the whole grid width when this scene existed.
        page.locator('[data-act="add-scene"]').first.click()
        page.locator('.kx-h .kx-m').first.wait_for(state='visible')
        assert page.locator('.kx-h .kx-m').first.inner_text()=='1場面'
        page.evaluate('document.activeElement.blur();window.scrollTo(0,0)')
        page.locator('.tabs-row [data-v="materials"]').click();stable()
        page.locator('.tabs-row [data-v="boxes"]').click();stable()
        assert page.locator('.kx-h .kx-m').first.inner_text()=='1場面'
        # Existing context menu remains available for the individual scene and act.
        page.locator('.kx-r:not(.kx-gh)').first.click(button='right')
        page.locator('[data-act="copy-scene"]').wait_for(state='visible')
        page.locator('.kx-h .kx-m').first.click(button='right')
        page.locator('[data-act="copy-grp"]').wait_for(state='visible')
        assert not errors,errors
        print('PASS',w,'bar',initial['bar'][3],'five exact tab coordinates',initial['tabs'],'with scene and act actions',flush=True)
        c.close()
    browser.close()
env['server'].shutdown();env['server'].server_close()
