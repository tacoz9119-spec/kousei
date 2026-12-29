"""Focused layout and navigation check against isolated fixtures, using installed Chrome."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

def fixture(app):
    f=Path(app)/'sync-browser-test.py'
    scope={'__file__':str(f.resolve()),'__name__':'__fixture__'}
    sys.argv=[str(f),app.lower()]
    exec(compile(f.read_text().split('with sync_playwright() as p:',1)[0],str(f),'exec'),scope)
    return scope

def geometry(page,selector,expected=None,maximum=None):
    m=page.locator(selector).evaluate("""b=>{const r=b.getBoundingClientRect();return {height:r.height,overflow:b.scrollWidth-b.clientWidth,top:r.top,width:r.width}}""")
    assert m['overflow']<=1,(selector,m)
    if expected is not None: assert abs(m['height']-expected)<1,(selector,m)
    if maximum is not None: assert m['height']<=maximum,(selector,m)
    return m

def bounds(page,selectors):
    return page.evaluate("""sels=>sels.map(sel=>{const e=document.querySelector(sel);if(!e)throw Error(sel);const r=e.getBoundingClientRect();return {sel,left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height}})""",selectors)

def in_view(rects,w):
    for r in rects:
        assert r['width']>0 and r['height']>0 and r['left']>=-1 and r['right']<=w+1,r

def settings(page):
    page.get_by_role('button',name='設定',exact=True).click()
    page.get_by_role('menu',name='設定',exact=True).wait_for(state='visible',timeout=5000)
    page.keyboard.press('Escape')
    page.get_by_role('menu',name='設定',exact=True).wait_for(state='hidden',timeout=5000)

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
            if app=='Tebikae':
                bar=geometry(page,'#top',55)
                assert page.locator('#top .brand').count()==0
                search='#bSearch' if w<760 else '#top .search'
                r=bounds(page,[search,'#bSet','#syncMark'])
                in_view(r,w);assert r[0]['right']<=r[1]['left'] and r[1]['left']>w*0.65,r
                if touch:assert r[1]['height']>=44,r
                if w<760:
                    page.locator('#bSearch').click();page.locator('#qn').wait_for(state='visible')
                    page.locator('#bSearchEnd').click();page.locator('#qn').wait_for(state='hidden')
                else:
                    page.locator('#q').fill('fixture');page.locator('#q').fill('')
                    assert page.locator('#main').evaluate("el=>getComputedStyle(el).paddingTop")=='10px'
                settings(page)
                print('PASS',app,w,bar,flush=True)
            else:
                page.evaluate('T.seed()')
                page.evaluate('T.prepareSettings()')
                bar=geometry(page,'#topbar',55)
                assert page.locator('#topbar .brand').count()==0
                r=bounds(page,['.list-top .seg','.list-top .new-link','.list-top [data-act="open-settings"]','#syncMark'])
                in_view(r,w)
                assert all(a['right']<=b['left']+1 for a,b in zip(r,r[1:])),r
                if touch:assert r[2]['height']>=44,r
                settings(page)
                page.locator('[data-act="list-filter"][data-v="novel"]').click()
                assert page.locator('[data-act="list-filter"][data-v="novel"]').get_attribute('aria-pressed')=='true'
                page.locator('[data-act="list-filter"][data-v="all"]').click()
                page.locator('.list-top [data-act="new-work"]').click()
                page.locator('#modal-root [data-act="close-modal"]').first.wait_for(state='visible')
                page.locator('#modal-root [data-act="close-modal"]').first.click()
                page.locator('[data-act="open-work"][data-id="w-item"]').click()
                heights=[]
                for tab in ['basic','people','plot','boxes','materials']:
                    page.locator(f'.tabs-row [data-act="tab"][data-v="{tab}"]').click()
                    assert page.locator(f'.tabs-row [data-v="{tab}"]').get_attribute('aria-current')=='page'
                    m=geometry(page,'#topbar',expected=55 if w>=1050 else None,maximum=80)
                    heights.append(m['height'])
                    r=bounds(page,['.work-heading','.tabs-row','.hd-icons'])
                    in_view(r,w)
                    if w>=1050:assert r[0]['right']<=r[1]['left']+1 and r[1]['right']<=r[2]['left']+1,r
                    else:assert r[0]['right']<=r[2]['left']+1 and r[1]['top']>=r[0]['bottom']-1,r
                    page.locator('#hdr-title').evaluate("e=>e.textContent='長い作品の題名'.repeat(20)")
                    title=bounds(page,['#hdr-title'])[0]
                    assert title['width']>=24,title
                    geometry(page,'#topbar',expected=m['height'])
                assert max(heights)-min(heights)<1,heights
                page.locator('[data-act="go-list"]').click()
                geometry(page,'#topbar',55)
                print('PASS',app,w,'list',bar,'work heights',heights,flush=True)
            assert not errors,(app,w,errors)
            c.close()
        env['server'].shutdown();env['server'].server_close()
    browser.close()
