"""Focused isolated toolbar, menu and PDF/history entry tests."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
f=Path('kousei/sync-browser-test.py')
env={'__file__':str(f.resolve()),'__name__':'__fixture__'}
sys.argv=[str(f),'kousei']
exec(compile(f.read_text().split('with sync_playwright() as p:',1)[0],str(f),'exec'),env)
base=env['base']
# The fixture intercepts Firestore fetches. Local PDF font requests must use real fetch.
env['instrumented']=env['instrumented'].replace("window.fetch=async(url,opt)=>{","const originalFetch=window.fetch.bind(window);window.fetch=async(url,opt)=>{if(url==='kp-font.ttf')return originalFetch(url,opt);",1)
assert "if(url==='kp-font.ttf')return originalFetch" in env['instrumented']
env['instrumented']=env['instrumented'].replace('window.T={',"""window.T={
 probePdf:()=>{ const realSave=S.dl.save; S.dl.save=async o=>{window.pdfResult={name:o.filename,header:await o.data.slice(0,5).text(),size:o.data.size};return realSave(o)} },""",1).replace("}catch(err){\n    m.busy = false; m.err = 'PDFを作成できませんでした。","}catch(err){window.pdfException=String(err.stack||err);\n    m.busy = false; m.err = 'PDFを作成できませんでした。",1)
assert 'window.pdfException=String(err.stack||err)' in env['instrumented']
assert '作品内を検索' not in env['src'] and 'searchEntries' not in env['src']
def coords(page):
    return page.evaluate("""()=>Array.from(document.querySelectorAll('.tabs-row .tab'),e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]})""")
with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome',headless=True)
    for w,h,touch in [(402,874,True)]:
        c=browser.new_context(viewport={'width':w,'height':h},has_touch=touch,service_workers='block',accept_downloads=True)
        if touch:c.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true});Object.defineProperty(navigator,'maxTouchPoints',{get:()=>5});")
        # Keep the fixture fully local. Existing local PDF dependencies are allowed.
        c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and 'firebase' not in r.request.url else r.abort())
        page=c.new_page();page.set_default_timeout(6000);errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=env['instrumented']))
        page.goto(base+'/index.html',wait_until='domcontentloaded')
        page.wait_for_function('window.T && T.ready()',timeout=20000)
        page.evaluate('T.start(null)');page.evaluate('T.seed()');page.evaluate('T.prepareSettings()')
        page.locator('[data-act="open-work"][data-id="w-item"]').click()
        bar=page.locator('#topbar');anchor=page.locator('#bMan');menu=page.locator('#workDocumentMenu')
        initial=coords(page)
        assert [x[2] for x in initial]==[52,52,66,66,52],(w,initial)
        assert bar.evaluate('e=>e.getBoundingClientRect().height')==(55 if w>=1050 else 71),(w,bar.bounding_box())
        assert page.locator('.work-wrap').evaluate('e=>getComputedStyle(e).paddingLeft')=='16px'
        assert page.locator('.work-heading').evaluate('e=>getComputedStyle(e).gap')=='16px'
        assert page.locator('.tabs-row').evaluate("e=>getComputedStyle(e,'::before').content")=='none'
        assert bar.evaluate('e=>e.scrollWidth-e.clientWidth')<=1
        assert page.locator('.work-top .hd-icons button').count()==3
        assert not page.locator('#topbar [data-act="pdf"],#topbar [data-act="open-hist"],[data-act="open-search"]').count()
        for tab in ['people','plot','boxes','materials','basic']:
            page.locator(f'.tabs-row [data-v="{tab}"]').click()
            assert coords(page)==initial,(w,tab,initial,coords(page))
        def open_menu():
            if touch: anchor.tap()
            else: anchor.click()
            menu.wait_for(state='visible')
            assert anchor.get_attribute('aria-expanded')=='true'
            b=menu.bounding_box();a=anchor.bounding_box()
            assert abs(b['y']-(a['y']+a['height']+4))<=1,(w,a,b)
            assert b['x']>=8 and b['x']+b['width']<=w-7,(w,b)
            assert menu.get_by_role('menuitem').all_text_contents()==['PDFで書き出す','以前の版']
        open_menu()
        if not touch:
            page.keyboard.press('Escape')
            assert menu.is_hidden() and anchor.get_attribute('aria-expanded')=='false'
            anchor.press('Enter')
            assert page.evaluate("document.activeElement.textContent.trim()")=='PDFで書き出す'
            page.keyboard.press('ArrowDown')
            assert page.evaluate("document.activeElement.textContent.trim()")=='以前の版'
            page.keyboard.press('Escape')
            open_menu()
        menu.get_by_role('menuitem',name='PDFで書き出す').click()
        page.get_by_role('heading',name='PDFで書き出す',exact=True).wait_for(state='visible')
        assert menu.is_hidden() and page.locator('[data-act="pdf-toggle"]').count()==4
        if w==402:
            # Verify the genuine generated bytes at the native share/download boundary.
            downloads=[]
            page.on('download',lambda d:downloads.append(d))
            page.evaluate("T.probePdf();Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>false})")
            page.locator('[data-act="pdf-make"]').click()
            page.wait_for_function("window.pdfResult || window.pdfException || document.querySelector('#modal-root .err-text')",timeout=12000)
            result=page.evaluate("({pdf:window.pdfResult,exception:window.pdfException,error:document.querySelector('#modal-root .err-text')?.textContent})")
            assert result.get('pdf') and result['pdf']['name'].endswith('.pdf') and result['pdf']['header']=='%PDF-' and result['pdf']['size']>1000,result
            page.locator('#m-title').wait_for(state='hidden')
            page.wait_for_timeout(200)
            if downloads:
                assert Path(downloads[0].path()).read_bytes().startswith(b'%PDF-')
            print('PDF bytes',result['pdf']['size'],'browser download events',len(downloads),flush=True)
        else:
            page.locator('#modal-root [data-act="close-modal"]').click()
        open_menu()
        menu.get_by_role('menuitem',name='以前の版').click()
        page.locator('dialog.history-v2-dialog[open]').get_by_role('heading',name='以前の版',exact=True).wait_for(state='visible')
        assert menu.is_hidden()
        page.locator('dialog.history-v2-dialog[open]').get_by_role('button',name='閉じる').click()
        assert not errors,errors
        print('PASS',w,'toolbar and tabs, PDF and history menu'+(', PDF generation' if w==402 else ''),flush=True)
        c.close()
    browser.close()
env['server'].shutdown();env['server'].server_close()

