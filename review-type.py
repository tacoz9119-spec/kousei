"""Verify only the toolbar CSS, geometry and directly affected controls."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
def fixture(app):
    f=Path(app)/'sync-browser-test.py'
    scope={'__file__':str(f.resolve()),'__name__':'__fixture__'}
    sys.argv=[str(f),app.lower()]
    exec(compile(f.read_text().split('with sync_playwright() as p:',1)[0],str(f),'exec'),scope)
    return scope
EXPECTED='-apple-system,BlinkMacSystemFont,Hiragino Sans,Hiragino Kaku Gothic ProN,Yu Gothic,system-ui,sans-serif'
def norm(s):return s.replace('"','').replace("'",'').replace(' ','').lower()
def style(page,sel,px=None,weight=None):
    v=page.locator(sel).first.evaluate("""e=>{const s=getComputedStyle(e);return {font:s.fontFamily,size:s.fontSize,weight:s.fontWeight}}""")
    assert norm(v['font'])==norm(EXPECTED),(sel,v)
    if px is not None:assert v['size']==f'{px}px',(sel,v)
    if weight is not None:assert v['weight']==str(weight),(sel,v)
    return v
def geometry(page,sel,height):
    r=page.locator(sel).evaluate("""e=>{const r=e.getBoundingClientRect();return [r.height,e.scrollWidth-e.clientWidth]}""")
    assert r[0]==height and r[1]<=1,(sel,r)
def menu(page):
    page.get_by_role('button',name='設定',exact=True).click()
    page.get_by_role('menu',name='設定',exact=True).wait_for(state='visible')
    page.keyboard.press('Escape')
def coords(page):
    return page.evaluate("""()=>Array.from(document.querySelectorAll('.tabs-row .tab'),e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})""")
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True)
    for app in ['Tebikae','kousei']:
        env=fixture(app);base=env['base']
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
            # Main/body typography is intentionally unaffected.
            assert 'Noto Sans JP' in page.locator('body').evaluate('e=>getComputedStyle(e).fontFamily')
            if app=='Tebikae':
                geometry(page,'#top',55)
                style(page,'#top');style(page,'#bSet');style(page,'#mhead');style(page,'#bBack')
                if w>=760:
                    style(page,'#q',14)
                    page.locator('#q').fill('fixture');page.locator('#q').fill('')
                else:
                    page.locator('#bSearch').click();page.locator('#qn').wait_for(state='visible')
                    style(page,'#qn')
                    page.locator('#bSearchEnd').click()
                menu(page)
            else:
                page.evaluate('T.seed()');page.evaluate('T.prepareSettings()')
                geometry(page,'#topbar',55)
                style(page,'.list-top .seg button',14,700)
                style(page,'.list-top .new-link',14)
                menu(page)
                page.locator('[data-act="open-work"][data-id="w-item"]').click()
                height=55 if w>=1050 else 71;geometry(page,'#topbar',height)
                style(page,'#hdr-title',18,400);style(page,'.work-status .meta',12)
                style(page,'.tabs-row [aria-current="page"]',14,700)
                style(page,'.tabs-row .tab:not([aria-current])',14,400)
                initial=coords(page)
                for tab in ['people','plot','boxes','materials','basic']:
                    page.locator(f'.tabs-row [data-v="{tab}"]').click()
                    geometry(page,'#topbar',height)
                    assert coords(page)==initial,(app,w,initial,coords(page))
                    style(page,'.tabs-row [aria-current="page"]',14,700)
                assert 'Noto Sans JP' in page.locator('#b-title').evaluate('e=>getComputedStyle(e).fontFamily')
            assert not errors,(app,w,errors)
            print('PASS',app,w,'system toolbar font, retained body font, unchanged toolbar layout',flush=True)
            c.close()
        env['server'].shutdown();env['server'].server_close()
    browser.close()
