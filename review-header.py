"""One focused check, covering only both adjusted Kousei headers."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
f=Path('kousei/sync-browser-test.py')
env={'__file__':str(f.resolve()),'__name__':'__fixture__'}
sys.argv=[str(f),'kousei']
exec(compile(f.read_text().split('with sync_playwright() as p:',1)[0],str(f),'exec'),env)
base=env['base']
assert "id:'w-item',title:'fixture'" in env['instrumented']
src=env['instrumented'].replace("id:'w-item',title:'fixture'","id:'w-item',title:'テスト用ストーリー名'",1)
def geometry(page,sel):
    return page.locator(sel).evaluate("""e=>{const b=e.getBoundingClientRect(),s=getComputedStyle(e);return {x:b.x,y:b.y,w:b.width,h:b.height,r:b.right,pad:s.paddingLeft,gap:s.gap,color:s.color,size:s.fontSize,weight:s.fontWeight,overflow:e.scrollWidth-e.clientWidth}}""")
def coords(page,sel):
    return page.locator(sel).evaluate_all("""els=>els.map(e=>{const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height]})""")
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True)
    for w,h,touch in [(1133,744,True),(1440,900,False),(402,874,True)]:
        c=browser.new_context(viewport={'width':w,'height':h},has_touch=touch,service_workers='block',color_scheme='light')
        if touch:c.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});Object.defineProperty(navigator,'maxTouchPoints',{get:()=>5});")
        c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and 'firebase' not in r.request.url else r.abort())
        page=c.new_page();page.set_default_timeout(6000);errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=src))
        page.goto(base+'/index.html',wait_until='domcontentloaded')
        page.wait_for_function('window.T && T.ready()',timeout=20000)
        page.evaluate('T.start(null)');page.evaluate('T.seed()');page.evaluate('T.prepareSettings()')
        initial=coords(page,'.list-top .seg button')
        assert [b[2] for b in initial]==[66,52,52],(w,initial)
        assert geometry(page,'#topbar')['h']==55
        assert geometry(page,'#topbar')['overflow']<=1
        assert geometry(page,'.topbar .list-w')['pad']=='16px'
        assert geometry(page,'.new-link')['gap']=='4px'
        gear=geometry(page,'.list-top [data-act="open-settings"]');sync=geometry(page,'.list-top #syncMark')
        assert abs(sync['x']-gear['r']-.25)<=.5,(w,gear,sync)
        for i in [1,2,0]:
            page.locator('.list-top .seg button').nth(i).click()
            assert coords(page,'.list-top .seg button')==initial
        page.locator('.list-top [data-act="new-work"]').click()
        page.locator('#modal-root [data-act="close-modal"]').wait_for(state='visible')
        page.locator('#modal-root [data-act="close-modal"]').click()
        page.locator('.list-top [data-act="open-settings"]').click()
        page.get_by_role('menu',name='設定',exact=True).wait_for(state='visible')
        page.keyboard.press('Escape')
        page.locator('[data-act="open-work"][data-id="w-item"]').click()
        top=geometry(page,'#topbar');assert top['h']==(55 if w>=1050 else 71),(w,top)
        assert top['overflow']<=1,top
        assert geometry(page,'.work-wrap')['pad']=='16px'
        heading=geometry(page,'.work-heading');back=geometry(page,'.work-top .back');title=geometry(page,'#hdr-title')
        assert heading['gap']==('24px' if w>=1050 else '16px'),heading
        assert back['color']=='rgb(92, 102, 104)' and back['size']=='14px' and back['weight']=='400',back
        assert title['color']!=back['color'] and title['size']=='18px' and title['weight']=='400',title
        assert geometry(page,'.work-top .back svg')['w']==16
        assert abs(title['x']-back['r']-(24 if w>=1050 else 16))<=.5,(w,back,title)
        assert title['w']>0 and title['r']<=heading['r']+.5,(w,heading,title)
        # The right edge is shared by both screen headers.
        assert abs(geometry(page,'.work-status #syncMark')['r']-sync['r'])<=.5
        tabs=coords(page,'.tabs-row .tab')
        for key in ['people','boxes','basic']:
            page.locator(f'.tabs-row [data-v="{key}"]').click()
            assert coords(page,'.tabs-row .tab')==tabs
            assert geometry(page,'#topbar')['h']==top['h']
        page.locator('[data-act="go-list"]').click()
        assert coords(page,'.list-top .seg button')==initial
        assert not errors,errors
        print('PASS',w,'list 55 / detail',top['h'],'tabs 66/52/52, correct gear gap, muted return link, title separation',flush=True)
        c.close()
    browser.close()
env['server'].shutdown();env['server'].server_close()
