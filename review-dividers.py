"""One focused check of divider geometry and the two shared glyphs."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
f=Path('kousei/sync-browser-test.py')
env={'__file__':str(f.resolve()),'__name__':'__fixture__'}
sys.argv=[str(f),'kousei']
exec(compile(f.read_text().split('with sync_playwright() as p:',1)[0],str(f),'exec'),env)
base=env['base']
def bbox(page,sel):
    return page.locator(sel).bounding_box()
def height(page,n):
    b=bbox(page,'#topbar')
    assert b['height']==n,b
    assert page.locator('#topbar').evaluate('e=>e.scrollWidth-e.clientWidth')<=1
def coords(page):
    return page.locator('.tabs-row .tab').evaluate_all('els=>els.map(e=>{const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height]})')
expected=[
    ['M9 14 4 9l5-5','M4 9h10.5a5.5 5.5 0 0 1 0 11H11'],
    ['m15 14 5-5-5-5','M20 9H9.5a5.5 5.5 0 0 0 0 11H13']
]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True)
    for w,h,touch in [(1133,744,True),(1440,900,False),(402,874,True)]:
        c=browser.new_context(viewport={'width':w,'height':h},has_touch=touch,service_workers='block')
        if touch:c.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});Object.defineProperty(navigator,'maxTouchPoints',{get:()=>5});")
        c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and 'firebase' not in r.request.url else r.abort())
        page=c.new_page();page.set_default_timeout(6000);errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=env['instrumented']))
        page.goto(base+'/index.html',wait_until='domcontentloaded')
        page.wait_for_function('window.T && T.ready()',timeout=20000)
        page.evaluate('T.start(null)');page.evaluate('T.seed()');page.evaluate('T.prepareSettings()')
        height(page,55)
        distances=page.evaluate("""()=>{const d=document.querySelector('.list-top .toolbar-divider').getBoundingClientRect(),a=document.querySelector('.list-top .seg button:last-child'),r=document.createRange();r.selectNodeContents(a);const t=r.getBoundingClientRect(),svg=document.querySelector('.new-link svg'),v=svg.getBoundingClientRect(),p=svg.querySelector('path').getBBox(),scale=v.width/16;return {left:d.left-t.right,right:v.left+(p.x-1)*scale-d.right,h:d.height}}""")
        assert distances['h']==20 and 12<=distances['left']<=20 and 12<=distances['right']<=20 and abs(distances['left']-distances['right'])<=4,(w,distances)
        page.locator('[data-act="open-work"][data-id="w-item"]').click()
        height(page,55 if w>=1050 else 71)
        div=page.locator('.tabs-row').evaluate("""e=>{const s=getComputedStyle(e,'::after');return {display:s.display,w:s.width,h:s.height,right:s.right,content:s.content,background:s.backgroundColor}}""")
        if w>=1050:
            assert div['display']!='none' and div['w']=='1px' and div['h']=='20px' and div['right']=='-5px' and div['content']=='""',div
            r=bbox(page,'.tabs-row');u=bbox(page,'#btn-undo')
            assert r['x']+r['width']+5<u['x'],(w,r,u)
        else:assert div['display']=='none',div
        assert bbox(page,'.work-top .hd-icons .toolbar-divider')['height']==20
        for i,key in enumerate(['undo','redo']):
            svg=page.locator('#btn-'+key+' svg')
            assert svg.evaluate('e=>Array.from(e.querySelectorAll("path"),p=>p.getAttribute("d"))')==expected[i]
            b=svg.bounding_box();assert b['width']==16 and b['height']==16,b
            assert page.locator('#btn-'+key).get_attribute('data-act')==key
        initial=coords(page)
        for v in ['people','boxes','materials','basic']:
            page.locator(f'.tabs-row [data-v="{v}"]').click()
            assert coords(page)==initial
            height(page,55 if w>=1050 else 71)
        page.locator('#bMan').click();page.get_by_role('menuitem',name='PDFで書き出す').wait_for(state='visible');page.keyboard.press('Escape')
        assert not errors,errors
        print('PASS',w,'list visual gap',distances,'work divider',div['display'],'shared 16px undo/redo',flush=True)
        c.close()
    browser.close()
env['server'].shutdown();env['server'].server_close()
