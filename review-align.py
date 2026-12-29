"""One focused check of the approved toolbar design including populated boxes."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
f=Path('kousei/sync-browser-test.py')
env={'__file__':str(f.resolve()),'__name__':'__fixture__'}
sys.argv=[str(f),'kousei']
exec(compile(f.read_text().split('with sync_playwright() as p:',1)[0],str(f),'exec'),env)
base=env['base']

def coords(page):
    return page.evaluate("""()=>{const bar=document.querySelector('#topbar');const rect=e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]};return {bar:rect(bar),tabs:[...bar.querySelectorAll('.tabs-row .tab')].map(rect),heading:rect(bar.querySelector('.work-heading')),tools:rect(bar.querySelector('.hd-icons')),status:rect(bar.querySelector('.work-status')),cloud:rect(bar.querySelector('#syncMark')),divider:getComputedStyle(bar.querySelector('.hd-icons'),'::before').display,overflow:bar.scrollWidth-bar.clientWidth}}""")
def right(r):return r[0]+r[2]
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
        # List: filter + new grouped left, gear + cloud on the far right.
        rects=page.evaluate("""()=>{const b=document.querySelector('#topbar'),r=e=>{let x=e.getBoundingClientRect();return [x.left,x.top,x.width,x.height]};return {bar:r(b),filter:r(b.querySelector('.seg')),add:r(b.querySelector('.new-link')),gear:r(b.querySelector('[data-act="open-settings"]')),cloud:r(b.querySelector('#syncMark')),weight:getComputedStyle(b.querySelector('[aria-pressed="true"]')).fontWeight,overflow:b.scrollWidth-b.clientWidth}}""")
        assert rects['bar'][3]==55 and rects['overflow']<=1 and int(rects['weight'])>=700,rects
        assert right(rects['filter'])<=rects['add'][0] and right(rects['add'])<=rects['gear'][0] and right(rects['gear'])<=rects['cloud'][0] and right(rects['cloud'])<=w,rects
        assert rects['add'][0]<w*0.65,rects
        page.locator('[data-act="list-filter"][data-v="novel"]').click()
        assert page.locator('[data-act="list-filter"][data-v="novel"]').get_attribute('aria-pressed')=='true'
        page.locator('[data-act="list-filter"][data-v="all"]').click()
        page.locator('.list-top [data-act="new-work"]').click()
        page.locator('#modal-root [data-act="close-modal"]').first.click()
        page.get_by_role('button',name='設定',exact=True).click()
        page.get_by_role('menu',name='設定',exact=True).wait_for(state='visible')
        page.keyboard.press('Escape')
        page.locator('[data-act="open-work"][data-id="w-item"]').click()
        # Actual title and length updates must still reach header.
        page.locator('#b-title').fill('ライター・ストーリー：長い題名の確認')
        page.locator('#b-len').fill('55');page.locator('#b-len').press('Tab')
        assert '55' in page.locator('.work-status .meta').text_content()
        assert '（' not in page.locator('.work-status .meta').text_content()
        assert page.locator('#hdr-title').evaluate("e=>getComputedStyle(e).fontWeight")=='400'
        assert page.locator('#hdr-title').bounding_box()['width']>=24
        initial=coords(page)
        assert initial['bar'][3]==(55 if w>=1050 else 71) and initial['overflow']<=1,initial
        assert (initial['divider']!='none')==(w>=1050),initial
        assert right(initial['tools'])<=initial['status'][0]+1 and right(initial['cloud'])<=w+1,initial
        if w>=1050:
            assert right(initial['heading'])<=initial['tabs'][0][0] and right(initial['tabs'][-1])<=initial['tools'][0]+1,initial
            assert initial['tabs'][0][0]<w*0.5,initial
        def stable():
            m=coords(page)
            assert m==initial,(initial,m)
            assert page.locator('.tabs-row [aria-current="page"]').evaluate("e=>getComputedStyle(e).fontWeight")=='700'
            assert not page.locator('[data-act="copy-boxes"],.tab-info,.tab-tools').count()
        for tab in ['people','plot','boxes','materials','basic','boxes']:
            page.locator(f'.tabs-row [data-v="{tab}"]').click()
            assert page.locator(f'.tabs-row [data-v="{tab}"]').get_attribute('aria-current')=='page'
            stable()
        page.locator('[data-act="add-scene"]').first.click()
        page.locator('.kx-h .kx-m').first.wait_for(state='visible')
        assert page.locator('.kx-h .kx-m').first.inner_text()=='1場面'
        page.evaluate('document.activeElement.blur();window.scrollTo(0,0)')
        page.locator('.tabs-row [data-v="materials"]').click();stable()
        page.locator('.tabs-row [data-v="boxes"]').click();stable()
        assert page.locator('.kx-h .kx-m').first.inner_text()=='1場面'
        page.locator('.kx-r:not(.kx-gh)').first.click(button='right')
        page.locator('[data-act="copy-scene"]').wait_for(state='visible')
        page.locator('.kx-h .kx-m').first.click(button='right')
        page.locator('[data-act="copy-grp"]').wait_for(state='visible')
        assert not errors,errors
        print('PASS',w,'list 55', 'work',initial['bar'][3], 'stationary tabs',initial['tabs'],'status', initial['status'],flush=True)
        c.close()
    browser.close()
env['server'].shutdown();env['server'].server_close()
