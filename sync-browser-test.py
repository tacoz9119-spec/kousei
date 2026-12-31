import json
"""Exercise the actual application functions with IndexedDB and an isolated
Firestore REST fixture. No real Firebase, personal data or login."""
import os,sys,re,http.server,socketserver,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=sys.argv[1]
COLL='planner'
ROOT=Path(__file__).resolve().parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=socketserver.TCPServer(('127.0.0.1',0),lambda *a,**k:Quiet(*a,directory=str(ROOT),**k))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_address[1]}'
src=(ROOT/'index.html').read_text()
# Read the canonical app version; do not hard-code a release number in this regression.
version_matches=re.findall(r"\b(?:VERSION|BAK_VER)\s*=\s*['\"](\d+\.\d+\.\d+)['\"]",src)
assert len(version_matches)==1,version_matches
version_label='Version '+version_matches[0]
# Accelerate only the simulated receive retry timer.
assert 'RETRY_DELAY = 20000' in src
src=src.replace('RETRY_DELAY = 20000','RETRY_DELAY = 300')
i=src.index('var BAK=BackupV1');end=src.index('</script>',i);pos=src.rfind('})();',i,end)
assert pos>i
hook=r"""
let fixture={},tick=0,calls=[],lost=false,race=false,badRead=new Set(),gate=null,listeners=[],fixtureUser=null;
const root='projects/fixture/databases/(default)/documents/users/fixture-user/planner';
const cloneF=x=>JSON.parse(JSON.stringify(x)),response=(x,status=200)=>new Response(JSON.stringify(x),{status});
const fixtureWire=(name,fields)=>({name,fields,updateTime:new Date(1800000000000+(++tick)*1000).toISOString()});
function fixtureStart(rows){
 fixture=rows?cloneF(rows):{};tick=200;calls=[];lost=false;race=false;
 const user=fixtureUser={uid:'fixture-user',getIdToken:async()=>'fixture-token'};
 Store.auth=null;Store.user=user;Store.authKnown=true;Store.generation++;Store.mode='db';Store.ready=true;Store.base='users/'+user.uid+'/planner';Store.project='fixture';M.uid=user.uid;lastError=null;
 localStorage.setItem('backup-owner-v1-Kousei',user.uid);render();
 queue=function(key,fn){jobs[key]=fn;paintStatus()};
 window.fetch=async(url,opt)=>{
  const u=new URL(url),name=decodeURIComponent(u.pathname.slice('/v1/'.length)),method=opt.method||'GET';
  if(opt.headers.Authorization!=='Bearer fixture-token')throw Error('wrong account');
  calls.push({name,method,body:opt.body?JSON.parse(opt.body):null});
  if(method==='GET'){
   if(badRead.has(name))return response({error:{status:'UNAVAILABLE'}},503);
   if(gate&&gate.name===name)await gate.promise;
   if(!name.startsWith(root+'/'))throw Error('wrong collection');
   if(name.endsWith('/eps'))return response({documents:Object.values(fixture).filter(v=>v.name.startsWith(name+'/'))});
   return fixture[name]?response(fixture[name]):response({},404)
  }
  if(method!=='POST')throw Error('unexpected method');
  const writes=JSON.parse(opt.body).writes;
  if(race){race=false;const p=root+'/w-item',old=fixture[p],v=JSON.parse(old.fields.j.stringValue);v.title='Remote title';fixture[p]={...old,updateTime:'2026-12-26T00:00:00.123456Z',fields:{...old.fields,j:{stringValue:JSON.stringify(v)}}}}
  for(const w of writes){const id=w.update?.name||w.delete,pre=w.currentDocument,c=fixture[id];if(!id.startsWith(root+'/'))throw Error('wrong write collection');if(pre.exists===false?!!c:c?.updateTime!==pre.updateTime)return response({error:{status:'FAILED_PRECONDITION'}},400)}
  for(const w of writes){if(w.delete)delete fixture[w.delete];else fixture[w.update.name]=fixtureWire(w.update.name,w.update.fields)}
  if(lost){lost=false;throw Error('response lost')}
  return response({});
 };
}
function makeSnapshot(ids,changes=ids,meta={}){
 const d=id=>({id,data:()=>fixture[root+'/'+id]?JSON.parse(fixture[root+'/'+id].fields.j.stringValue):{kind:'single'}});
 return {docs:ids.map(d),docChanges:()=>changes.map(id=>({doc:d(id)})),fromCache:false,pending:false,...meta};
}
function cloudWork(id,body){
 return {id,title:id,kind:'single',schema:defaultTemplate(),basic:{x:body},people:[],length:20,plot:{x:body},scenes:[],...Object.fromEntries([2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,28,29,30,31,32].map(n=>['mig'+n,true]))};
}
let materialMockBlob=null,materialMockUrl=null,materialStored=false;
let sceneSpacingOriginal=null;
window.T={
 sceneSpacingFixture:enabled=>{
  const w=curWork();
  if(!enabled){w.plot=sceneSpacingOriginal.plot;w.scenes=sceneSpacingOriginal.scenes;w.people=sceneSpacingOriginal.people;w.refs=sceneSpacingOriginal.refs;sceneSpacingOriginal=null;render();return}
  sceneSpacingOriginal={plot:w.plot,scenes:w.scenes,people:w.people,refs:w.refs};
  w.plot={...w.plot,a1:'一行',a1b:'一行',a1c:'一行',pp1:'一行',a2a:'一行',mp:'一行'};
  const ids=w.schema.card.map(f=>f.id),scene=(id,seg,value)=>({id,seg,values:{[ids[0]]:'場面',[ids[1]]:value}});
  w.scenes=[scene('spacing1','a1','一行'),scene('spacing2','a1','一行'),scene('spacing3','a1','一行'),scene('spacing4','a1','一行\n二行\n三行'),scene('spacing5','pp1','一行'),scene('spacing6','a2a','一行'),scene('spacing7','mp','一行'),scene('spacing8','mp','一行\n二行')];
  w.people=[{id:'spacingP1',name:'人物1',role:'main',values:{}},{id:'spacingP2',name:'人物2',role:'',values:{}}];
  w.refs=[{id:'spacingR1',kind:'material-v1',title:'資料1',text:'資料の説明',images:[]},{id:'spacingR2',kind:'material-v1',title:'資料2',text:'',images:[]}];
  render()
 },
 materialOrderFixture:()=>{
  const w=curWork();
  w.refs=[{id:'r-mat-a',kind:'material-v1',title:'資料A',text:'本文A',images:[{id:'img-a',name:'a.png'}],updated:1},
    {id:'r-legacy',title:'旧資料',text:'残す',cat:'old'},
    {id:'r-mat-b',kind:'material-v1',title:'資料B',text:'本文B',images:[],updated:2},
    {id:'r-mat-c',kind:'material-v1',title:'資料C',text:'本文C',images:[],updated:3}];
  S.refId=null;saveWorkSoon(w);histReset();render();
 },
 personOptionalFixture:()=>{const w=curWork(),p=w.people.find(q=>q.id===S.personId);delete p.goalsShown;delete p.arcShown;render()},
 personOptionalState:()=>{const w=curWork(),p=w.people.find(q=>q.id===S.personId);return {id:p.id,goals:personGoalFields(w).map(f=>personFieldValue(w,p,f)),arc:(w.schema.arc||[]).map(f=>getPath(p,['arc',f.id])),goalVisible:personGoalsVisible(w,p),arcVisible:personArcVisible(p),backup:backupWork(w).people.find(q=>q.id===p.id)}},
 personOptionalPdf:()=>{const w=curWork(),p=w.people.find(q=>q.id===S.personId),rows=[],dummy=new Proxy({CW:175,ML:10,C:{muted:''},getY:()=>30,lh:()=>5,head:t=>rows.push(t),cells:a=>rows.push(...a.map(x=>x[0])),row:l=>rows.push(l)},{get:(o,k)=>k in o?o[k]:()=>{}});pdfPeople(dummy,{...w,people:[p]},{});return rows},
 personPhotoLayoutFixture:mode=>{const p=curWork().people.find(p=>p.id===S.personId),id='fixture-'+mode+'-portrait';
  if(mode==='none'){delete p.img}else{
   if(mode==='present'){const tile=document.createElement('canvas');tile.width=12;tile.height=16;tile.getContext('2d').fillRect(0,0,12,16);imgURL[id]=tile.toDataURL('image/png')}
   p.img={id,name:'portrait.png'}
  }
  render()
 },
 materialPhotoFixture:async ([bytes,fixtureUrl,allowFallback])=>{
  const r=materialRef(curWork(),S.refId),id='i-preview-fixture',blob=new Blob([new Uint8Array(bytes)],{type:'image/png'});
  materialStored=await IMGDB.put(id,blob);
  const url=URL.createObjectURL(blob);
  const decoded=await new Promise(resolve=>{
   const image=new Image(),timer=setTimeout(()=>resolve(false),1500);
   image.onload=()=>{clearTimeout(timer);resolve(image.naturalWidth>0)};
   image.onerror=()=>{clearTimeout(timer);resolve(false)};
   image.src=url;
  });
  URL.revokeObjectURL(url);
  let mode='real';
  if(!materialStored||!decoded){
   if(!allowFallback)throw Error('fixture image preflight failed: storage='+materialStored+' blob decode='+decoded);
   if(decoded){const get=IMGDB.get.bind(IMGDB);materialMockBlob=blob;IMGDB.get=key=>key===id?Promise.resolve(materialMockBlob):get(key);mode='read fixture'}
   else {const load=loadImgURL;materialMockUrl=fixtureUrl;loadImgURL=key=>key===id?Promise.resolve(materialMockUrl):load(key);mode='URL fixture'}
  }
  r.images=[{id,name:'fixture.png'}];render();
  return {storage:materialStored,blobDecoded:decoded,mode}
 },
 materialMissing:async()=>{const r=materialRef(curWork(),S.refId),id=r.images[0].id;materialMockBlob=null;materialMockUrl=null;if(materialStored)await IMGDB.del(id);if(imgURL[id])URL.revokeObjectURL(imgURL[id]);delete imgURL[id];render()},
 confirmFixture:()=>askConfirm('この作品を削除','テスト用の確認','削除する',true,()=>{}),
 detailFixture:(n,err)=>{const p=pendingSyncCount,e=lastError;try{pendingSyncCount=()=>n;lastError=err?Error("fixture"):null;paintStatus();return Object.fromEntries(["pending","receive"].map(k=>[k,getComputedStyle(document.getElementById("sync-"+k).parentElement).display!=="none"]))}finally{pendingSyncCount=p;lastError=e;paintStatus()}},
 ready:()=>IDB.db&&Store.authKnown&&S.templates,
 materialWaiting:()=>materialSyncWaiting,checkLatest:()=>checkLatest(),
 start:fixtureStart,
 historyOwner:()=>V.owner(),mirror:()=>legacyOwner(),dropMirror:()=>localStorage.removeItem(OWNER_MIRROR),setMirror:id=>localStorage.setItem(OWNER_MIRROR,id),
 historyRows:()=>V.rows(),historySave:name=>V.save(histRow(snapOf('w-item'),'fixed'),{required:true,name}),
 historyTrash:async()=>{const snap=snapOf('w-item');snap.w.id='w-history-fixture';return V.stageDelete(histRow(snap,'removed'),snap,true)},
 legacyOnly:async()=>{delete M.uid;await vaultFlush()},
 cloud:()=>cloneF(fixture),calls:()=>cloneF(calls),
 flush:()=>vaultFlush(),
 cloudSeed:async(id,body)=>{const s=cloudSession(),old=await AS.read(s,id,null),w=cloudWork(id,body);
  w.rev=Math.max(Date.now(),(old?unwire(old.parent).rev||0:0)+1);w.dev='fixture';
  const t=await AS.target(wire(w));if(!await AS.commit(s,id,null,old,t))throw Error('fixture commit failed');
 },
 cloudDelete:id=>{delete fixture[root+'/'+id]},
 openReceive:()=>{Store.db={collection:()=>({onSnapshot:(cb,err)=>{listeners.push({cb,err});return ()=>{}}})};subscribe()},
 resetReceive:()=>subscribe(),
 notify:(ids,changes,meta)=>listeners.at(-1).cb(makeSnapshot(ids,changes,meta)),
 begin:(ids,changes,meta)=>{listeners.at(-1).cb(makeSnapshot(ids,changes,meta));return T.status()},
 failedListener:()=>listeners.at(-1).err(Error('listener unavailable')),
 listenCount:()=>listeners.length,
 staleNotify:ids=>listeners.at(-2).cb(makeSnapshot(ids,ids,{})),
 readFail:(id,on)=>{const n=root+'/'+id;if(on)badRead.add(n);else badRead.delete(n)},
 hold:id=>{let release;const promise=new Promise(r=>release=r);gate={name:root+'/'+id,promise,release}},
 release:()=>{if(gate){gate.release();gate=null}},
 status:()=>({text:statusInfo().text,ready:Store.ready,pending:remotePending,working:remoteWorking,errors:receiveErrors(),listener:!!lastError,last:lastSyncConfirmed(),unsent:pendingSyncCount()}),
 openSettings:()=>{Store.configured=true;S.view='list';openModal({type:'settings'})},closeSettings:()=>closeModal(),manual:()=>syncNow(),runJob:id=>run('w:'+id),reloadStamp:()=>{lastSyncRecord=null;return lastSyncConfirmed()},
 offline:state=>Object.defineProperty(navigator,'onLine',{configurable:true,value:!state}),
 trash:()=>V.trash(),
 editId:async(id,body)=>{await vaultFlush();const w=S.works[id];w.basic.x=body;w.plot.x=body;saveWorkSoon(w);await vaultFlush()},

 state:()=>JSON.parse(backupState()),rows:()=>S.works,
 seed:()=>vaultRestore({w:{id:'w-item',title:'fixture',kind:'single',schema:defaultTemplate(),basic:{x:'initial'},people:[],length:20,plot:{x:'alpha'},scenes:[],...Object.fromEntries([2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,28,29,30,31,32].map(n=>['mig'+n,true]))},e:null},'w-item'),
 edit:async body=>{await vaultFlush();const w=S.works['w-item'];w.basic.x=body;w.plot.x=body;saveWorkSoon(w);await vaultFlush()},
 push:()=>pushWork('w-item'),sync:()=>syncRemote('w-item'),lose:()=>lost=true,race:()=>race=true,
 corruptHash:()=>{fixture[root+'/w-item'].fields.syncHash={stringValue:'invalid'}},
 owner:(state)=>{if(state==='checking'){Store.user=null;Store.authKnown=false}else if(state==='wrong'){Store.user={uid:'other'};Store.authKnown=true}else{Store.user=fixtureUser;Store.authKnown=true}render();return {locked:!!ownerLocked(),message:document.getElementById('app').textContent,login:!!document.querySelector('#app [data-act="open-settings"]')}},
 body:()=>JSON.parse(fixture[root+'/w-item'].fields.j.stringValue).plot.x,
 legacyLocal:async()=>{await vaultFlush();S.templates={single:{basic:[{id:'old',label:'old template'}]}};M.tpl={dirty:true,conflict:{remote:{single:{basic:[{id:'old',label:'remote template'}]}}}};S.works['w-old']={id:'w-old',kind:'serial',title:'retained old work',schema:defaultTemplate(),epOrder:['ep-1'],people:[]};S.episodes['w-old']={'ep-1':{id:'ep-1',plot:{x:'old episode'},scenes:[]}};M.works['w-old']={dirty:true};await vaultFlush()},
 legacyCloud:()=>{fixture[root+'/templates']=fixtureWire(root+'/templates',{j:{stringValue:JSON.stringify({data:{legacy:true}})}});fixture[root+'/w-legacy']=fixtureWire(root+'/w-legacy',{j:{stringValue:JSON.stringify({id:'w-legacy',kind:'serial'})}});fixture[root+'/w-legacy/eps/old']=fixtureWire(root+'/w-legacy/eps/old',{j:{stringValue:'{}'}})},
 listener:async()=>{const docs=Object.entries(fixture).filter(([name])=>name.slice(root.length+1).indexOf('/')<0).map(([name,v])=>({id:name.slice(root.length+1),data:()=>JSON.parse(v.fields.j.stringValue)}));Store.db={collection:()=>({onSnapshot:cb=>{cb({docs,docChanges:()=>docs.map(doc=>({doc})),fromCache:false,pending:false});return ()=>{}}})};Store.ready=false;subscribe();await remoteTail},
 showSettings:()=>{S.view='list';render();return settingsHTML()},prepareSettings:()=>{Store.configured=true;S.view='list';render()},
 remove:()=>deleteWorkEverywhere('w-item'),pushDelete:()=>pushDelete('w-item'),
 menuDividerFixture:()=>{
  const inspect=(sel)=>{const g=document.querySelector(sel);return Array.from(g.children,e=>[getComputedStyle(e).borderTopWidth,getComputedStyle(e).borderBottomWidth,getComputedStyle(e,'::before').content])};
  try{openModal({type:'new',kind:'novel',title:'fixture',len:20,unit:'char'});const kinds=inspect('.kind-list');closeModal();
    openModal({type:'pdf',sel:{basic:true,people:true,plot:true,boxes:true},busy:false,err:''});const pdf=inspect('.pick-list'),heading=getComputedStyle(document.querySelector('.pgroup:has(>.pick-list)>h3')).borderBottomWidth;
    return {kinds,pdf,heading};
  }finally{closeModal()}
 },
 create:(kind)=>{S.view='list';openModal({type:'new',kind,title:'fixture '+kind,len:20,unit:kind==='novel'?'char':'min'});createWork();return {id:S.workId,kind:curWork().kind,tabs:[...document.querySelectorAll('.tabs .tab')].map(e=>e.dataset.v),fields:curWork().schema.basic.length}},
 restoreLegacy:()=>vaultRestore({w:{id:'w-old-test',kind:'serial',title:'old',schema:defaultTemplate(),people:[],epOrder:[]},e:{}},'w-old-test'),
 failRescue:async()=>{
  await vaultFlush();
  const raw=JSON.parse(savedState);raw.works['w-item'].title='another tab';await IDB.put('state',JSON.stringify(raw));
  const w=S.works['w-item'];w.title='未保存の作品';w.basic.x='未保存の設定';w.plot.x='未保存のプロット';
  w.people=[{id:'p-one',name:'人物',img:{id:'image-fixture',name:'写真'},values:{}}];
  saveWorkSoon(w);await persistLocalNow();return localError;
 },
 rawState:()=>IDB.get('state'),rescue:()=>rescueLocal(),
 importRescue:raw=>importBackup(new File([raw],'rescue.json',{type:'application/json'})),

};
"""
# idbAll() seeds the CAS map; use only after operation ends, not for concurrency injection.
instrumented=src[:pos]+hook+src[pos:]
with sync_playwright() as p:
    browser=getattr(p,os.environ.get('TEST_BROWSER','chromium')).launch(headless=True,**({'executable_path':os.environ['LOCAL_CHROMIUM']} if os.environ.get('LOCAL_CHROMIUM') else {}))
    c=browser.new_context(service_workers='block',accept_downloads=True)
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and not re.search(r'firebase(?:-config)?\.js',r.request.url) else r.abort())
    page=c.new_page(); errors=[]
    page.on('pageerror',lambda e:(errors.append(str(e)),print('PAGE ERROR:',e,flush=True)));page.on('dialog',lambda d:d.accept())
    page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=instrumented))
    def ev(expr,arg=None):return page.evaluate(expr,arg)
    def load():
        page.goto(base+'/index.html',wait_until='domcontentloaded')
        page.wait_for_function('window.T && T.ready()',timeout=20000)
    def row(id='w-item'):return ev('T.rows()')[id]
    def meta(id='w-item'):return ev('T.state()')['meta']['works'][id]
    def check_work_spacing():
        # Actual DOM geometry on the existing isolated app, at phone/tablet/Mac widths.
        # Temporarily disable just the spacing stylesheet to measure the old geometry.
        def tab(key):page.locator('[data-act="tab"][data-v="'+key+'"]').click()
        def css(sel,prop):return page.locator(sel).first.evaluate("(e,p)=>getComputedStyle(e)[p]",prop)
        def heading(sel):
            return page.locator(sel).first.evaluate("""e=>{
                const r=e.getBoundingClientRect(),p=e.closest('main').getBoundingClientRect();
                return {height:r.height,bottom:r.bottom-p.top}
            }""")
        tab('basic')
        basic=heading('.kb-title')
        assert abs(basic['height']-43)<1,basic
        assert css('.kb-meta>.kf>.kl','marginBottom')=='6px'
        assert css('.kb-meta>.kf','paddingTop')=='8px'
        assert css('.kb-core','gap')=='12px'
        assert css('.kb .ks','marginTop')=='24px'
        assert css('.kb .ks-h','paddingTop')=='0px'
        tab('plot')
        plot=heading('.kpv-act>.pn-h')
        assert abs(plot['bottom']-basic['bottom'])<1,(basic,plot)
        assert css('.kpv-sub','marginTop')=='12px'
        assert css('.kpv-pp','marginTop')=='12px'
        assert css('.kpv-act+.kpv-act','marginTop')=='24px'
        assert css('.kpv-act+.kpv-act>.pn-h','paddingTop')=='0px'
        assert css('.kpv-pp .kpv-pta','marginTop')=='6px'
        tab('boxes')
        box=heading('.kx-act>.kx-h')
        assert abs(box['bottom']-basic['bottom'])<1,(basic,box)
        assert css('.kx-act+.kx-act','marginTop')=='24px'
        assert css('.kx-act+.kx-act>.kx-h','paddingTop')=='0px'
        assert css('.kx-pp','marginTop')=='12px'
        assert css('.kx .kx-r','minHeight')=='0px'
        # Actual distance from first rule to text field, including row padding.
        leading=page.locator('.kx-act').first.evaluate("""e=>{
          const h=e.querySelector('.kx-h').getBoundingClientRect(),f=e.querySelector('.kx-r textarea').getBoundingClientRect();
          return f.top-h.bottom
        }""")
        assert abs(leading-12)<1,(leading,box)
        # Compare rendered text positions, not just computed minimum heights.
        # Exercise real populated rows, an empty row, and multiline point rows.
        ev('T.sceneSpacingFixture(true)')
        tab('plot')
        plot_metrics=ev("""()=>{
          const r=e=>e.getBoundingClientRect(),a=[...document.querySelectorAll('.kpv-act:first-child .kpv-sub textarea')].map(r),
          point=document.querySelector('.kpv-pp'),label=r(point.querySelector('.kpv-pl')),text=r(point.querySelector('textarea'));
          return {pitch:a[1].top-a[0].top,gap:r(point).top-a[2].bottom,point:r(point).height,labelGap:text.top-label.bottom,tail:r(point).bottom-text.bottom,next:r(document.querySelectorAll('.kpv-act')[1].querySelector('.pn-h')).top-text.bottom}
        }""")
        tab('boxes')
        box_metrics=ev("""()=>{
          const r=e=>e.getBoundingClientRect(),rows=[...document.querySelectorAll('.kx-g[data-seg="a1"] .kx-r')],
          fields=rows.map(x=>r(x.querySelector('.kx-c textarea'))),point=document.querySelector('.kx-pp'),pr=point.querySelector('.kx-r'),
          label=r(point.querySelector('.kx-ph')),text=r(pr.querySelector('.kx-c textarea')),
          mp=[...document.querySelectorAll('.kx-pp[data-seg="mp"] .kx-r')],ghost=document.querySelector('.kx-gh');
          return {pitch:fields[1].top-fields[0].top,pitch2:fields[2].top-fields[1].top,gap:r(point).top-fields[3].bottom,
            point:r(point).height,labelGap:text.top-label.bottom,tail:r(point).bottom-text.bottom,next:r(document.querySelectorAll('.kx-act')[1].querySelector('.kx-h')).top-text.bottom,mpTail:r(document.querySelector('.kx-pp[data-seg=mp]')).bottom-r(mp[1].querySelector('.kx-c textarea')).bottom,normal:rows.slice(0,3).map(x=>r(x).height),
            multi:r(rows[3]).height,multiText:fields[3].height,pointRow:r(pr).height,ghost:r(ghost).height,
            mpRows:mp.map(x=>r(x).height),mpText:r(mp[1].querySelector('.kx-c textarea')).height,
            borderBox:getComputedStyle(rows[0]).boxSizing}
        }""")
        touch=ev("matchMedia('(pointer:coarse)').matches")
        target=42
        assert abs(plot_metrics['pitch']-42)<1,plot_metrics
        assert abs(box_metrics['pitch']-target)<1 and abs(box_metrics['pitch2']-target)<1,(plot_metrics,box_metrics)
        assert abs(box_metrics['gap']-plot_metrics['gap'])<1.5,(plot_metrics,box_metrics)
        assert abs(box_metrics['labelGap']-plot_metrics['labelGap'])<1,(plot_metrics,box_metrics)
        assert abs(box_metrics['point']-plot_metrics['point'])<1,(plot_metrics,box_metrics)
        assert all(abs(n-target)<1 for n in box_metrics['normal']) and abs(box_metrics['ghost']-36)<1,box_metrics
        assert box_metrics['borderBox']=='border-box' and box_metrics['multiText']>70 and box_metrics['multi']>=box_metrics['multiText'],box_metrics
        assert box_metrics['mpRows'][1]>=box_metrics['mpText'] and box_metrics['mpRows'][1]>box_metrics['mpRows'][0],box_metrics
        assert all(abs(m['tail'])<1 and abs(m['next']-24)<1 for m in (plot_metrics,box_metrics)),(plot_metrics,box_metrics)
        assert abs(box_metrics['mpTail'])<1,box_metrics
        print('PASS: actual plot/box spacing at '+str(ev('innerWidth'))+'px: '+str({'plot':plot_metrics,'box':box_metrics}),flush=True)
        for key,sel in [('people','.kp-w>.pn-h'),('materials','.materials>.pn-h')]:
            tab(key)
            a=heading(sel)
            assert abs(a['bottom']-basic['bottom'])<1,(key,a,basic)
            row='.kp-list .kp-item' if key=='people' else '.materials .material-open'
            metrics=page.locator(row).evaluate_all("""es=>es.map(e=>{const r=e.getBoundingClientRect();return [r.top,r.height]})""")
            target=44 if touch else 36
            assert len(metrics)==2 and all(abs(r[1]-target)<1 for r in metrics) and abs(metrics[1][0]-metrics[0][0]-target)<1,(key,metrics)
        ev('T.sceneSpacingFixture(false)')
        if not page.locator('.material-open').count():
            assert css('.materials>.pn-h','marginBottom')=='0px' 
        assert ev('document.documentElement.scrollWidth<=innerWidth+1')
        tab('basic')
        print('PASS: common first-line alignment and internal spacing across work pages at '+str(ev('innerWidth'))+'px',flush=True)
    def check_material_order(touch):
        page.locator('[data-act=tab][data-v=materials]').click()
        ev('T.materialOrderFixture()')
        rows=page.locator('.material-open')
        ids=lambda:rows.evaluate_all("es=>es.map(e=>e.dataset.id)")
        a,b,cid='r-mat-a','r-mat-b','r-mat-c'
        initial=[a,b,cid]
        assert ids()==initial
        original=ev('T.rows()')['w-item']['refs']
        by_id={r['id']:r for r in original}
        assert rows.first.get_attribute('aria-keyshortcuts')=='ArrowUp ArrowDown'
        def verify(order):
            assert ids()==order and not page.locator('.material-detail,.drag-lift,.drag-ph').count()
            current=ev('T.rows()')['w-item']['refs']
            assert current[1]==by_id['r-legacy'] and {r['id']:r for r in current}==by_id,current
        start=rows.first.bounding_box();end=rows.last.bounding_box()
        x=start['x']+start['width']/2;y=start['y']+start['height']/2;target=end['y']+end['height']*.8
        if touch:
            # Dispatch hold/motion through the actual touch listeners (works in both engines).
            def event(kind,px,py):
                ev("""([kind,x,y])=>{const el=document.querySelector('.material-row.drag-lift .material-open')||document.querySelector('.material-open');
                  const t={identifier:1,clientX:x,clientY:y,target:el},e=new Event(kind,{bubbles:true,cancelable:true});
                  Object.defineProperties(e,{touches:{value:kind==='touchend'||kind==='touchcancel'?[]:[t]},changedTouches:{value:[t]}});
                  el.dispatchEvent(e)}""",[kind,px,py])
            event('touchstart',x,y);event('touchmove',x,y+20);page.wait_for_timeout(450)
            assert not page.locator('.drag-lift').count()
            event('touchend',x,y+20);verify(initial)
            event('touchstart',x,y);page.locator('.material-row.drag-lift').wait_for()
            event('touchcancel',x,y);verify(initial)
            event('touchstart',x,y);page.locator('.material-row.drag-lift').wait_for()
            event('touchmove',x,target);event('touchend',x,target)
        else:
            page.mouse.move(x,y);page.mouse.down();page.mouse.move(x,target);page.locator('.material-row.drag-lift').wait_for();page.mouse.up()
        verify([b,cid,a])
        page.locator('#btn-undo').click();verify(initial)
        page.locator('#btn-redo').click();verify([b,cid,a])
        rows.last.focus();page.keyboard.press('ArrowUp');verify([b,a,cid])
        # Save through the existing local persistence path; order is part of refs.
        ev('T.flush()')
        durable=json.loads(ev('T.rawState()'))['works']['w-item']['refs']
        assert [r['id'] for r in durable]==[b,'r-legacy',a,cid]
        assert {r['id']:r for r in durable}==by_id,durable
        # A normal short tap/click still opens the chosen document.
        if touch: rows.first.tap()
        else: rows.first.click()
        assert page.locator('.material-title').input_value()=='資料B'
        page.locator('[data-act=material-close]').click();verify([b,a,cid])
        print('PASS: material order, touch/mouse drag, undo/redo, keyboard, persistence and ordinary navigation',flush=True)
    def check_person_photo_layout(w, photo_width):
        page.locator('[data-act="tab"][data-v="people"]').click()
        page.locator('[data-act="add-person"]').click()
        # The application schedules the new name field's focus after rendering.
        # Wait for that interaction to finish before testing another field.
        page.wait_for_function("document.activeElement?.id==='p-name'")
        fields=page.locator('.kp-top > .kp-short > .kp-s')
        short=page.locator('.kp-top > .kp-short')
        summary=page.locator('.kp-summary textarea')
        photo=page.locator('.kp-photo')
        summary_row=page.locator('.kp-top + .kp-summary')
        following=page.locator('.kp-summary + .kp-r').first
        def person_widths():
            assert fields.locator('.kl').all_text_contents()==['身分・職業','年齢','性別']
            a,b,d=[x.bounding_box() for x in fields.all()]
            assert a['width']>b['width'] and a['width']>d['width'] and a['x']<b['x']<d['x'],(w,a,b,d)
            return [a,b,d]
        initial_fields=person_widths()
        initial=short.bounding_box()
        initial_summary=summary.bounding_box()
        # Long naturally wrapped prose must occupy exactly the same area with or without a photo.
        prose='長い人物の概要を記入しても写真の有無によって折り返し位置は変わりません。'*5
        summary.fill(prose)
        assert summary.input_value()==prose,(w,'before photo fixture')
        initial_prose=summary.bounding_box()
        initial_top=page.locator('.kp-top').bounding_box()['height']
        for mode in ['missing','present']:
            ev('T.personPhotoLayoutFixture('+json.dumps(mode)+')')
            if mode=='missing':
                page.locator('.kp-photo.miss').wait_for(state='attached')
            else:
                page.wait_for_function("()=>{const i=document.querySelector('.kp-photo img');return i&&i.complete&&i.naturalWidth>0}")
            current=person_widths()
            row=short.bounding_box()
            sb=summary.bounding_box()
            assert summary.input_value()==prose
            assert abs(sb['width']-initial_prose['width'])<1 and abs(sb['height']-initial_prose['height'])<1,(w,mode,sb,initial_prose)
            assert abs(page.locator('.kp-top').bounding_box()['height']-initial_top)<1
            assert abs(row['height']-initial['height'])<1,(w,mode,initial,row)
            assert all(abs(b['height']-a['height'])<1 for a,b in zip(initial_fields,current)),(w,mode,initial_fields,current)
            if photo_width is None:
                assert not photo.is_visible() and abs(sb['width']-initial_summary['width'])<1,(w,mode,sb,initial_summary)
            else:
                pb=photo.bounding_box()
                assert abs(pb['width']-photo_width)<1 and abs(pb['height']-photo_width*4/3)<1,(w,mode,pb)
                assert summary_row.bounding_box()['y']+1>=pb['y']+pb['height'],(w,mode,pb)
                assert abs(sb['x']-initial_summary['x'])<1 and abs(sb['width']-initial_summary['width'])<1,(w,mode,sb,initial_summary)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        # Long text is writable, expands downward and never enters the image area.
        value='人物の概要を入力します。\n'*8+'末尾'
        summary.fill(value)
        assert summary.input_value()==value
        sb=summary.bounding_box()
        assert sb['height']>initial_summary['height']*2,(w,sb,initial_summary)
        assert abs(short.bounding_box()['height']-initial['height'])<1
        if photo_width is not None:
            pb=photo.bounding_box()
            assert summary_row.bounding_box()['y']+1>=pb['y']+pb['height'] and following.bounding_box()['y']+1>=sb['y']+sb['height']
        # Removing the displayed fixture restores the original full-width layout.
        ev("T.personPhotoLayoutFixture('none')")
        assert not photo.count() and abs(summary.bounding_box()['width']-initial_summary['width'])<1
        assert abs(short.bounding_box()['height']-initial['height'])<1
        assert summary.input_value()==value
        print(f'PASS: person short-row height, image sizes, full-width summary and unchanged wrapping at {w}px',flush=True)
    def check_person_optional(w):
        goals=page.locator('section.kp-option:has(h2[id^="goals-h-"])')
        arc=page.locator('section.kp-option:has(h2[id^="arc-h-"])')
        addg=page.locator('[data-act="add-goals"]')
        adda=page.locator('[data-act="add-arc"]')
        def role(r):
            sel='[data-act="set-role"][data-v="'+r+'"]'
            page.locator(sel).click()
            page.wait_for_function("(sel)=>document.activeElement===document.querySelector(sel)",arg=sel)
        def add_section(action,section):
            action.click()
            field=section.locator('textarea').first
            fid=field.get_attribute('id')
            page.wait_for_function("(id)=>document.activeElement===document.getElementById(id)",arg=fid)
        def state():return ev('T.personOptionalState()')
        assert addg.is_visible() and adda.is_visible() and goals.count()==arc.count()==0
        assert page.locator('.kp-summary textarea').get_attribute('placeholder') in [None,'']
        assert page.locator('.kp-relv').inner_text()=='' and page.locator('#p-alias').get_attribute('placeholder')=='（カンマ区切り）'
        assert all(x.get_attribute('placeholder') in [None,''] for x in page.locator('.kp-top .kp-short textarea').all())
        role('main');assert goals.is_visible() and adda.is_visible() and not addg.count()
        role('major');assert addg.is_visible() and adda.is_visible()
        add_section(addg,goals);add_section(adda,arc)
        assert goals.locator('.kl').all_text_contents()==['目的','障害']
        assert arc.locator('.kl').all_text_contents()==['始まりの状態','変化のきっかけ','終わりの状態']
        assert page.locator('.ka-ar').count()==0
        vals=['目的の記録','障害の記録','開始','転機','終幕']
        for i,field in enumerate(goals.locator('textarea').all()+arc.locator('textarea').all()):
            assert field.get_attribute('rows')=='1' and field.get_attribute('placeholder') in [None,'']
            field.fill(vals[i])
            assert field.input_value()==vals[i],(w,i,field.input_value())
        # Capture all coordinates from a single DOM frame. WebKit may scroll
        # after the last textarea is filled, so separate viewport-relative
        # bounding_box calls can otherwise report different scroll offsets.
        for section in [goals,arc]:
            geometry=section.evaluate("""el=>{
              const row=el.querySelector('.kp-option-row');
              return {viewport:innerWidth,direction:getComputedStyle(row).flexDirection,
                cells:[...row.children].map(c=>{const r=c.getBoundingClientRect();
                  return {x:r.x,y:r.y,left:getComputedStyle(c).borderLeftWidth}})};
            }""")
            a,b=geometry['cells'][:2]
            if w==390:
                assert geometry['direction']=='column' and b['y']>a['y'],geometry
            else:
                assert geometry['direction']=='row' and abs(b['y']-a['y'])<1 and b['x']>a['x'] and b['left']=='1px',geometry
        rhythm=goals.evaluate("""e=>{
            const sheet=document.getElementById('app-spacing-style').sheet, next=e.nextElementSibling;
            const gap=(sec,prev)=>sec.querySelector('.pn-h h2').getBoundingClientRect().top-
                Math.max(...[...prev.querySelectorAll('textarea,.kp-relv,input')].filter(x=>x.getBoundingClientRect().width>2).map(x=>x.getBoundingClientRect().bottom));
            const snapshot=()=>({g:gap(e,e.previousElementSibling),a:gap(next,e),
                margin:getComputedStyle(next).marginTop,headingPad:getComputedStyle(e.querySelector('.pn-h')).paddingTop,
                labelGap:getComputedStyle(e.querySelector('.kl')).marginBottom});
            const after=snapshot();sheet.disabled=true;
            const before=snapshot();sheet.disabled=false;
            return {before,after};
        }""")
        assert rhythm['after']['margin']=='24px' and rhythm['after']['headingPad']=='0px' and rhythm['after']['labelGap']=='6px',rhythm
        assert abs(rhythm['after']['g']-rhythm['after']['a'])<=2,rhythm
        assert rhythm['after']['g']<rhythm['before']['g'] and rhythm['after']['a']<rhythm['before']['a'],rhythm
        print(f'PASS: person section gaps reduced and aligned at {w}px: {rhythm}',flush=True)
        before=state();assert before['goals']==vals[:2] and before['arc']==vals[2:],before
        assert '目的・障害' in ev('T.personOptionalPdf()') and 'アーク' in ev('T.personOptionalPdf()')
        goals.locator('[data-act="remove-goals"]').click()
        arc.locator('[data-act="remove-arc"]').click()
        assert addg.is_visible() and adda.is_visible() and not goals.count() and not arc.count()
        hidden=state();assert hidden['goals']==before['goals'] and hidden['arc']==before['arc'] and hidden['backup']['goalsShown'] is False and hidden['backup']['arcShown'] is False
        assert '目的・障害' not in ev('T.personOptionalPdf()') and 'アーク' not in ev('T.personOptionalPdf()')
        ev('T.flush()')
        saved=json.loads(ev('T.rawState()'))['works']['w-item']['people']
        assert next(x for x in saved if x['id']==hidden['id'])['values']==hidden['backup']['values']
        assert next(x for x in saved if x['id']==hidden['id'])['arc']==hidden['backup']['arc']
        role('');assert addg.is_visible() and adda.is_visible()
        add_section(addg,goals);add_section(adda,arc)
        assert [x.input_value() for x in goals.locator('textarea').all()+arc.locator('textarea').all()]==vals
        # A previously saved person without the new flags must show their existing values even if no role is assigned.
        ev('T.personOptionalFixture()')
        assert goals.is_visible() and arc.is_visible() and state()['goals']==vals[:2] and state()['arc']==vals[2:]
        # An empty labelled relationship field still enters edit mode on click.
        rel=page.locator('.kp-relv');rel.click()
        assert page.locator('.kp-relw textarea').evaluate("e=>document.activeElement===e")
        # The basic world's two states use ordinary columns instead of arrows; semantic plot hints are retained.
        page.locator('[data-act="tab"][data-v="basic"]').click()
        assert page.locator('.ks-states .ks-tc').count()==2 and page.locator('.ka-ar').count()==0
        assert page.locator('#b-venue').get_attribute('placeholder') in [None,'']
        assert page.locator('#b-title').get_attribute('placeholder')=='（作品名）'
        page.locator('[data-act="tab"][data-v="people"]').click()
        assert page.locator('.kp-d .kp-option').count()==2
        print(f'PASS: optional sections, hidden data, backup, PDF visibility, blank fields and ordinary world layout at {w}px',flush=True)
    load();ev('T.start(null)');ev('T.seed()');ev('T.push()')
    assert ev('T.body()')=='alpha' and not meta()['dirty'] and meta()['syncFP']
    # Check production choice dialogs rather than matching CSS text.
    lines=ev('T.menuDividerFixture()')
    assert len(lines['kinds'])>=2 and len(lines['pdf'])==4 and lines['heading']=='0px',lines
    assert all(r==['0px','0px','none'] for name in ('kinds','pdf') for r in lines[name]),lines
    ev("T.edit('beta')");ev('T.lose()')
    try:ev('T.push()')
    except Exception as e:assert 'response lost' in str(e),e
    else:raise AssertionError('lost response not simulated')
    assert meta()['dirty'] and meta()['syncPending'] and ev('T.body()')=='beta'
    ev("T.edit('gamma')");saved=ev('T.cloud()')
    ev("T.historySave('以前の固定版')");trash=ev('T.historyTrash()')
    ev('T.dropMirror()');assert ev('T.mirror()') is None and ev('T.historyOwner()')=='fixture-user'
    assert any(r['name']=='以前の固定版' and r['owner']=='fixture-user' for r in ev('T.historyRows()') if r.get('name'))
    assert any(t['key']==trash['key'] and t['owner']=='fixture-user' for t in ev('T.trash()'))
    ev("T.historySave('所有者記録消失後の固定版')")
    assert any(r.get('name')=='所有者記録消失後の固定版' and r['owner']=='fixture-user' for r in ev('T.historyRows()'))
    load();assert ev('T.mirror()')=='fixture-user' and ev('T.historyOwner()')=='fixture-user'
    assert ev("T.owner('wrong')")['locked']
    try:ev('T.historyRows()')
    except Exception as e:assert '所有者' in str(e),e
    else:raise AssertionError('locked history was accessible')
    ev('x=>T.start(x)',saved)
    ev('T.push()');assert meta()['dirty'] and ev('T.body()')=='beta' and 'syncPending' not in meta()
    ev('T.push()');assert ev('T.body()')=='gamma' and not meta()['dirty']
    ev("T.edit('local edit')");ev('T.race()')
    try:ev('T.push()')
    except Exception as e:assert '再確認' in str(e),e
    else:raise AssertionError('expected write conflict')
    ev('T.push()');assert row()['title']=='Remote title' and row()['basic']['x']=='gamma'
    st=ev('T.state()');copies=[w for w in st['works'].values() if w['basic'].get('x')=='local edit' and '競合版' in w['title']]
    assert len(copies)==1 and copies[0]['plot']['x']=='local edit'
    ev('T.legacyLocal()');saved=ev('T.cloud()');load();ev('x=>T.start(x)',saved)
    st=ev('T.state()');assert 'tpl' not in st['meta'] and st['templates']['single']['basic'][0]['label']=='old template'
    assert any(t['single']['basic'][0]['label']=='remote template' for t in st['backupTemplateArchives'])
    assert st['episodes']['w-old']['ep-1']['plot']['x']=='old episode'
    ev('T.legacyCloud()');old=ev('T.cloud()')
    ev('T.listener()');assert ev('T.state()')['meta']['works']['w-old']['dirty']
    assert ev('T.cloud()')==old and 'w-legacy' not in ev('T.rows()')
    assert not any('/templates' in c['name'] or '/eps' in c['name'] for c in ev('T.calls()'))
    for kind in ('single','novel'):
        result=ev('k=>T.create(k)',kind)
        assert result['kind']==kind and result['tabs']==['basic','people','plot','boxes','materials'] and result['fields']>0,result
    assert 'ひな形の競合' not in ev('T.showSettings()') and 'ひな形の退避版' not in ev('T.showSettings()')
    before=ev('T.state()')
    try:ev('T.restoreLegacy()')
    except Exception as e:assert '連続脚本' in str(e),e
    else:raise AssertionError('legacy serial restore accepted')
    assert ev('T.state()')==before
    ev('T.remove()');ev('T.pushDelete()')
    assert 'w-item' not in ev('T.rows()') and not any(k.endswith('/w-item') for k in ev('T.cloud()'))
    assert all(ev('T.cloud()')[k]==v for k,v in old.items() if '/templates' in k or '/w-legacy' in k)
    assert all('/eps' not in c['name'] and '/templates' not in c['name'] for c in ev('T.calls()'))
    assert all(all('/eps' not in (w.get('delete') or w['update']['name']) and '/templates' not in (w.get('delete') or w['update']['name']) for w in c['body']['writes']) for c in ev('T.calls()') if c['method']=='POST')
    checking=ev("T.owner('checking')");assert checking['locked'] and '読み込み中…' in checking['message'] and not checking['login'],checking
    wrong=ev("T.owner('wrong')");assert wrong['locked'] and wrong['login'] and '元のアカウント' in wrong['message'],wrong
    assert page.locator('.wu-owner-gate button[data-act="open-settings"]').is_visible()
    assert page.locator('.wu-owner-gate button[data-act="open-settings"]').evaluate("e=>getComputedStyle(e).borderTopWidth")=='0px'
    signed=ev("T.owner('same')");assert not signed['locked'],signed
    # Reuse the signed-in fixture to inspect the common confirmation; never delete data.
    ev('T.confirmFixture()')
    confirm_ui=page.locator('.wu-delete-confirm')
    assert confirm_ui.is_visible()
    saved_viewport=page.viewport_size
    for width in [1024,375]:
        page.set_viewport_size({'width':width,'height':768})
        bounds=confirm_ui.bounding_box()
        assert abs(bounds['width']-min(360,width-32))<=1,(width,bounds)
        assert confirm_ui.evaluate("e=>getComputedStyle(e).padding")=='20px'
        close=confirm_ui.get_by_role('button',name='閉じる',exact=True)
        assert close.is_visible() and close.evaluate("e=>getComputedStyle(e).borderTopWidth")=='0px'
        assert confirm_ui.get_by_role('button',name='削除する',exact=True).evaluate("e=>getComputedStyle(e).borderTopWidth")=='0px'
    close.click()
    assert not confirm_ui.is_visible()
    page.set_viewport_size(saved_viewport)
    print('PASS: common delete confirmation and owner gate presentation',flush=True)
    assert not errors,errors
    print('PASS: actual app conditional commit, durable pending/restart, conflict copy, current types, no legacy requests, compatibility, delete and auth display')
    c.close()
    c=browser.new_context(service_workers='block',accept_downloads=True)
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and not re.search(r'firebase(?:-config)?\.js',r.request.url) else r.abort())
    page=c.new_page();errors=[]
    page.on('pageerror',lambda e:(errors.append(str(e)),print('PAGE ERROR:',e,flush=True)));page.on('dialog',lambda d:d.accept())
    page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=instrumented))
    load();ev('T.start(null)');ev('T.flush()');ev('T.openReceive()')
    assert ev('T.status().text')=='最新の版を確認中…' and ev('T.status().last')==0,ev('T.status()')
    ev("T.cloudSeed('w-first','first body')");ev("T.cloudSeed('w-second','second body')");ev('T.legacyCloud()')
    ev("T.readFail('w-first',true)");ev("T.hold('w-second')")
    ev("T.notify([],[],{fromCache:true})")
    assert not ev('T.status().ready')
    initial=ev("T.begin(['w-first','w-second','templates','w-legacy'],['w-first','w-second'],{})")
    assert initial['pending']==1 and initial['text']=='同期中…',initial
    page.wait_for_function("T.status().working && T.status().errors.includes('remote:w-first')")
    assert ev("T.status().text")!='同期済み'
    ev("T.release()")
    page.wait_for_function("T.status().pending===0 && !T.status().working")
    assert row('w-second')['basic']['x']=='second body' and 'w-first' not in ev('T.rows()')
    assert not ev('T.status().ready') and ev('T.status().errors')==['remote:w-first'] and ev('T.status().last')==0,ev('T.status()')
    ev("T.readFail('w-first',false)")
    page.wait_for_function("T.status().text==='同期済み'",timeout=10000)
    assert row('w-first')['basic']['x']=='first body' and ev('T.status().ready')
    # The visible details distinguish authoritative confirmation from pending or failed work.
    stamp=ev('T.status().last');assert stamp>0 and ev('T.reloadStamp()')==stamp
    # Actual toolbar and nested menu, using the production click path.
    ev('T.prepareSettings()')
    # Kousei is the representative for the approved A palette; other apps retain their current palette.
    colors=ev("()=>{const r=document.documentElement,old=r.getAttribute('data-theme');try{return ['light','dark'].map(theme=>{r.setAttribute('data-theme',theme);const hair=getComputedStyle(r).getPropertyValue('--hair').trim();const pane=[].map((sel)=>{const e=document.querySelector(sel);const p=sel==='#cmts'?'::before':null;const c=getComputedStyle(e,p);return p?c.backgroundColor:c.borderRightColor});const toolbar=null;return {hair,pane,toolbar:toolbar?getComputedStyle(document.querySelector(toolbar)).backgroundColor:null}})}finally{if(old===null)r.removeAttribute('data-theme');else r.setAttribute('data-theme',old)}}")
    assert colors==[{'hair': '#E1E1E1', 'pane': [], 'toolbar': None}, {'hair': '#2C3335', 'pane': [], 'toolbar': None}],colors
    gear=page.get_by_role('button',name='メニュー',exact=True)
    assert gear.locator('svg').evaluate("e=>getComputedStyle(e).width")=='16px'
    gear.click()
    menu=page.get_by_role('menu',name='メニュー',exact=True)
    menu.wait_for(state='visible')
    assert not page.locator('.common-settings:visible').count()
    assert round(menu.bounding_box()['width'])==276,menu.bounding_box()
    assert abs(menu.bounding_box()['y']-(gear.bounding_box()['y']+gear.bounding_box()['height']+4))<=1
    assert menu.locator('.wsm-label').all_text_contents()==['作品一覧', 'PDFで書き出す', '以前の版', '配色', 'バックアップ', 'データ管理', '同期', 'ヘルプ']
    assert menu.locator('.wsm-item:disabled .wsm-label').all_text_contents()==['作品一覧', 'PDFで書き出す', '以前の版']
    assert menu.locator('.wsm-separator:visible').count()>0
    assert menu.locator('.wsm-separator:visible').evaluate_all("""es=>{const p=document.createElement('span');p.style.color='var(--wu-hair)';document.body.append(p);const color=getComputedStyle(p).color;p.remove();return es.every(e=>{const c=getComputedStyle(e);return c.height==='1px'&&c.backgroundColor===color})}""")
    assert menu.locator('.wsm-version').inner_text()==version_label
    assert menu.locator('.wsm-version').evaluate("e=>e===e.parentElement.lastElementChild&&!e.matches('button,[tabindex]')")
    # Pointer-opened settings never draws a focus rectangle; keyboard navigation still does.
    assert menu.locator('.wsm-item').first.evaluate("e=>getComputedStyle(e).outlineStyle")=='none'
    assert menu.get_attribute('data-keyboard') is None
    page.keyboard.press('ArrowDown')
    assert menu.locator('.wsm-item:focus').evaluate("e=>[getComputedStyle(e).outlineStyle,getComputedStyle(e).outlineWidth]")==['solid','2px']
    menu.get_by_role('menuitem',name='バックアップ',exact=True).hover()
    assert menu.get_attribute('data-keyboard') is None
    assert menu.locator('.wsm-item:focus').evaluate("e=>getComputedStyle(e).outlineStyle")=='none'
    menu.get_by_role('menuitem',name='配色',exact=True).click()
    sub=page.get_by_role('menu',name='配色',exact=True)
    assert round(sub.bounding_box()['width'])==round(menu.bounding_box()['width'])==276,sub.bounding_box()
    assert sub.locator('.wsm-label').evaluate_all("es=>es.every(e=>{const r=document.createRange();r.selectNodeContents(e);const a=[...r.getClientRects()];return a.length>0&&Math.max(...a.map(x=>x.top))-Math.min(...a.map(x=>x.top))<1&&e.scrollWidth<=e.clientWidth+1})")
    assert sub.get_by_role('menuitemradio',name='端末に合わせる',exact=True).is_visible()
    assert sub.get_by_role('menuitemradio',name='端末に合わせる',exact=True).get_attribute('aria-checked')=='true'
    page.keyboard.press('Escape')
    assert not sub.is_visible() and menu.is_visible()
    menu.get_by_role('menuitem',name='バックアップ',exact=True).click()
    sub=page.get_by_role('menu',name='バックアップ',exact=True)
    assert sub.get_by_role('menuitem',name='バックアップを保存',exact=True).is_visible()
    assert sub.get_by_role('menuitem',name='バックアップから読み込む',exact=True).is_visible()
    assert round(sub.bounding_box()['width'])==276,sub.bounding_box()
    label=sub.get_by_role('menuitem',name='バックアップから読み込む',exact=True).locator('.wsm-label')
    assert label.evaluate("e=>{const r=document.createRange();r.selectNodeContents(e);const a=[...r.getClientRects()];return a.length>0&&Math.max(...a.map(x=>x.top))-Math.min(...a.map(x=>x.top))<1&&e.scrollWidth<=e.clientWidth+1}")
    assert sub.get_attribute('data-keyboard') is None
    page.keyboard.press('Escape')
    menu.get_by_role('menuitem',name='データ管理',exact=True).click()
    sub=page.get_by_role('menu',name='データ管理',exact=True)
    assert round(sub.bounding_box()['width'])==round(menu.bounding_box()['width'])==276,sub.bounding_box()
    assert sub.locator('.wsm-label').evaluate_all("es=>es.every(e=>{const r=document.createRange();r.selectNodeContents(e);const a=[...r.getClientRects()];return a.length>0&&Math.max(...a.map(x=>x.top))-Math.min(...a.map(x=>x.top))<1&&e.scrollWidth<=e.clientWidth+1})")
    assert sub.get_by_role('menuitem',name='ゴミ箱',exact=True).is_visible()
    assert sub.get_by_role('menuitem',name='端末データを緊急退避',exact=True).is_visible()
    assert sub.get_by_role('menuitem',name='画像データを書き出す',exact=True).count()==0
    assert sub.get_by_role('menuitem',name='画像データを読み込む',exact=True).count()==0
    page.keyboard.press('Escape')
    menu.get_by_role('menuitem',name='ヘルプ',exact=True).click()
    help_table=page.locator('.common-help-table')
    help_table.wait_for(state='visible')
    assert 'メニューの「バックアップ」からJSON形式' in help_table.inner_text()
    assert re.search(r'Version \d+\.\d+\.\d+',help_table.locator('..').inner_text()) is None
    assert 'PDFの書体：' not in help_table.locator('..').inner_text() and not page.locator('.common-help-license:visible').count()
    help_style=help_table.evaluate("t=>{const p=t.parentElement,a=getComputedStyle(p),h=getComputedStyle(p.querySelector('h2')),first=getComputedStyle(t.querySelector('th')),last=getComputedStyle(t.querySelector('tr:last-child td'));return {width:Math.round(p.getBoundingClientRect().width),padding:a.padding,gap:a.gap,title:h.fontSize,weight:h.fontWeight,line:first.borderBottomWidth,color:first.borderBottomColor,last:last.borderBottomWidth,cellPadding:first.paddingTop}}")
    assert help_style=={'width':960,'padding':'20px','gap':'12px','title':'18px','weight':'400','line':'1px','color':help_style['color'],'last':'0px','cellPadding':'9px'} and help_style['color'] in ('rgb(225, 225, 225)','rgb(44, 51, 53)'),help_style
    assert not menu.is_visible()
    size=page.viewport_size
    # Tablet landscape, tablet portrait, and phone: adapt to available width,
    # keep the label column compact, and ensure the last row can be reached.
    for vw,vh,expected in [(1024,768,960),(768,1024,736),(375,667,343)]:
        page.set_viewport_size({'width':vw,'height':vh})
        result=help_table.evaluate("t=>{const p=t.parentElement,b=p.getBoundingClientRect(),th=t.querySelector('th'),td=t.querySelector('td');p.scrollTop=p.scrollHeight;const lr=t.querySelector('tr:last-child').getBoundingClientRect();const result={width:Math.round(b.width),left:b.left,right:b.right,top:b.top,bottom:b.bottom,th:th.getBoundingClientRect().width,td:td.getBoundingClientRect().width,tableFits:t.scrollWidth<=t.clientWidth+1,reachable:lr.bottom<=Math.min(b.bottom,innerHeight)+1&&lr.top>=b.top-1};p.scrollTop=0;return result}")
        assert abs(result['width']-expected)<=1 and result['left']>=0 and result['right']<=vw+1 and result['top']>=0 and result['bottom']<=vh+1 and 75<result['th']<=193 and result['td']>140 and result['tableFits'] and result['reachable'],result
    page.get_by_role('button',name='閉じる',exact=True).click()
    assert menu.is_visible() and not help_table.is_visible()
    # On a phone the same-width submenu replaces the root and can return.
    assert round(menu.bounding_box()['width'])==276,menu.bounding_box()
    for name in ['配色','バックアップ','データ管理']:
        menu.get_by_role('menuitem',name=name,exact=True).click()
        sub=page.get_by_role('menu',name=name,exact=True)
        assert sub.is_visible() and not menu.is_visible()
        b=sub.bounding_box()
        assert round(b['width'])==276 and b['x']>=0 and b['x']+b['width']<=375 and b['y']>=0 and b['y']+b['height']<=667,b
        sub.get_by_role('menuitem',name='戻る',exact=True).click()
        assert menu.is_visible() and not sub.is_visible()
    page.set_viewport_size(size)
    menu.wait_for(state="hidden")
    gear.click()
    assert menu.is_visible()
    menu.get_by_role('menuitem',name='同期',exact=True).click()
    panel=page.locator('.common-settings:visible')
    panel.wait_for(state='visible')
    assert page.get_by_role('heading',name='同期',exact=True).is_visible()
    assert not menu.is_visible()
    assert not page.get_by_role('heading',name='バックアップ',exact=True).is_visible()
    assert round(panel.bounding_box()['width'])==420,panel.bounding_box()
    page.set_viewport_size({'width':375,'height':800})
    bounds=panel.bounding_box()
    assert bounds and bounds['x']>=0 and bounds['x']+bounds['width']<=375 and 300<bounds['width']<420,bounds
    page.set_viewport_size(size)
    page.get_by_role('button',name='閉じる',exact=True).click()
    assert menu.is_visible() and not panel.is_visible()
    menu.get_by_role('menuitem',name='同期',exact=True).click()
    panel.wait_for(state='visible')
    box=panel.locator('.cm-box:visible').first
    assert box.evaluate("e=>getComputedStyle(e).borderLeftWidth")=='0px'
    assert box.evaluate("e=>getComputedStyle(e).borderRightWidth")=='0px'
    assert page.locator('#sync-last').is_visible() and re.match(r'\d{4}/\d{2}/\d{2} \d{2}:\d{2}',page.locator('#sync-last').inner_text())
    assert not page.locator('#sync-pending').is_visible() and not page.locator('#sync-receive').is_visible()
    assert ev('T.detailFixture(1,false)')=={'pending':True,'receive':False}
    assert ev('T.detailFixture(0,true)')=={'pending':False,'receive':True}
    assert ev('T.detailFixture(0,false)')=={'pending':False,'receive':False}
    scope_text=page.locator('#modal-root').inner_text()
    assert '同期対象：作品・画像の参照情報' in scope_text and '端末のみ：画像ファイル・履歴・ゴミ箱' in scope_text
    n=ev('T.listenCount()');posts=sum(x['method']=='POST' for x in ev('T.calls()'))
    page.locator('#sync-now').click();page.wait_for_function(f'T.listenCount()>{n}')
    assert ev('T.status().last')==stamp and not ev('T.status().ready')
    ev('T.manual()');assert ev('T.listenCount()')==n+1
    ev("T.notify(['w-first','w-second'],[],{fromCache:true})")
    assert ev('T.status().last')==stamp
    ev("T.notify(['w-first','w-second','templates','w-legacy'],[],{})")
    assert ev('T.status().text')=='同期済み' and ev('T.status().last')>stamp
    assert sum(x['method']=='POST' for x in ev('T.calls()'))==posts
    stamp=ev('T.status().last')
    ev('T.offline(true)');ev('T.manual()');assert ev('T.listenCount()')==n+1 and ev('T.status().last')==stamp;ev('T.offline(false)')
    ev("T.owner('wrong')");ev('T.manual()');assert ev('T.status().last')==0 and ev('T.listenCount()')==n+1
    ev("T.owner('same')");assert ev('T.status().last')==stamp
    ev('T.closeSettings()')
    ev("T.editId('w-first','first local')");assert ev('T.status().last')==stamp and ev('T.status().unsent')==1
    ev("T.runJob('w-first')");assert ev('T.status().text')=='同期済み' and ev('T.status().last')>stamp and ev('T.status().unsent')==0
    stamp=ev('T.status().last')
    # A failure after initial readiness must also leave the following update intact.
    ev("T.cloudSeed('w-first','first updated')");ev("T.cloudSeed('w-second','second updated')")
    ev("T.readFail('w-first',true)");ev("T.notify(['w-first','w-second','templates','w-legacy'],['w-first','w-second'],{})")
    assert row('w-second')['basic']['x']=='second updated' and row('w-first')['basic']['x']=='first local'
    assert ev('T.status().last')==stamp
    assert ev('T.status().text')=='同期に失敗（再試行します）',ev('T.status()')
    ev("T.readFail('w-first',false)");page.wait_for_function("T.status().text==='同期済み'",timeout=10000)
    assert row('w-first')['basic']['x']=='first updated'
    # Initial full reconciliation checks absence again via REST, but never trusts a cache.
    ev("T.cloudDelete('w-first')");ev('T.resetReceive()');ev("T.notify(['w-second','templates','w-legacy'],[],{fromCache:true})")
    assert 'w-first' in ev('T.rows()')
    ev("T.notify(['w-second','templates','w-legacy'],[],{pending:true})");assert 'w-first' in ev('T.rows()')
    ev("T.notify(['w-second','templates','w-legacy'],[],{})")
    assert 'w-first' not in ev('T.rows()')
    assert any(x['doc']=='w-first' and x['body']['w']['basic']['x']=='first updated' for x in ev('T.trash()'))
    ev("T.cloudSeed('w-first','recreated')");ev("T.notify(['w-first','w-second'],['w-first'],{})")
    ev('T.resetReceive()');ev("T.notify(['w-second'],[],{})")
    assert row('w-first')['basic']['x']=='recreated'
    # A concurrent deletion preserves the pending edit as a new conflict work.
    ev("T.editId('w-first','unsent edit')");ev("T.cloudDelete('w-first')");ev('T.resetReceive()');ev("T.notify(['w-second'],[],{})")
    assert 'w-first' not in ev('T.rows()')
    assert any(w['basic'].get('x')=='unsent edit' and '競合版' in w['title'] for w in ev('T.rows()').values())
    # Re-subscribe after terminal listener error, then ignore the prior callback.
    n=ev('T.listenCount()');ev('T.failedListener()')
    assert ev('T.status().text')=='同期に失敗（再試行します）'
    page.wait_for_function(f'T.listenCount()>{n}',timeout=10000)
    ev("T.staleNotify(['w-stale'])");assert not any(x['name'].endswith('/w-stale') for x in ev('T.calls()'))
    ev("T.notify(['w-second','templates','w-legacy'],[],{})");assert ev('T.status().ready')
    assert 'w-legacy' not in ev('T.rows()') and not any('/templates' in x['name'] or '/w-legacy' in x['name'] or '/eps/' in x['name'] for x in ev('T.calls()'))
    assert not errors,errors
    print('PASS: reliable first and subsequent receives, retry without notification, protected deletion and conflict, stale listener, no legacy requests')
    c.close()
    c=browser.new_context(service_workers='block',accept_downloads=True)
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and not re.search(r'firebase(?:-config)?\.js',r.request.url) else r.abort())
    page=c.new_page();errors=[];dialogs=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
    page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=instrumented))
    load();ev('T.start(null)');ev('T.seed()')
    assert not page.locator('#rescueNotice').is_visible()
    ev('T.showSettings()')
    page.get_by_role('button',name='メニュー',exact=True).click()
    page.get_by_role('menuitem',name='データ管理',exact=True).click()
    assert page.get_by_role('menuitem',name='端末データを緊急退避',exact=True).is_visible()
    page.keyboard.press('Escape');page.keyboard.press('Escape')
    assert ev('T.failRescue()') is True
    calls_pre=ev('T.calls()');ev('T.manual()');assert ev('T.calls()')==calls_pre and ev('T.status().last')==0
    assert page.locator('#rescueNotice').is_visible()
    old=ev('T.state()');durable=ev('T.rawState()');calls=ev('T.calls()')
    ev("T.owner('wrong')");ev('T.rescue()')
    assert not dialogs and not page.locator('#rescueNotice').is_visible()
    ev("T.owner('same')")
    with page.expect_download(timeout=15000) as dl:page.locator('#rescueNow').click()
    assert dl.value.suggested_filename.startswith('Kousei-編集中データ退避-') and dl.value.suggested_filename.endswith('.json')
    raw=Path(dl.value.path()).read_text();data=json.loads(raw)
    assert data['app']=='Kousei' and data['emergency'] is True
    rescued=next(x for x in data['works'] if x['id']=='w-item')
    assert rescued['title']=='未保存の作品' and rescued['basic']['x']=='未保存の設定' and rescued['plot']['x']=='未保存のプロット'
    assert rescued['people'][0]['img']=={'id':'image-fixture','name':'写真'} and '画像ファイル（参照情報のみ保持）' in dialogs[-1]
    assert ev('T.state()')==old and ev('T.rawState()')==durable and ev('T.calls()')==calls
    assert ev('T.status().text')=='端末に保存できません' and not errors,errors
    c.close()
    c=browser.new_context(service_workers='block',accept_downloads=True)
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and not re.search(r'firebase(?:-config)?\.js',r.request.url) else r.abort())
    page=c.new_page();errors=[];dialogs=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
    page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=instrumented))
    load();ev('T.start(null)');ev('T.seed()')
    ev('raw=>T.importRescue(raw)',raw)
    page.wait_for_function("Object.values(T.rows()).some(w=>w.title.includes('未保存の作品'))")
    assert row()['basic']['x']=='initial'
    restored=next(x for x in ev('T.rows()').values() if x['id']!='w-item' and '未保存の作品' in x['title'])
    assert restored['plot']['x']=='未保存のプロット' and restored['basic']['x']=='未保存の設定'
    assert restored['people'][0]['img']['name']=='写真' and restored['people'][0]['img']['id']!='image-fixture'
    assert not errors,errors
    print('PASS: emergency JSON after state CAS failure, safe image references, additive recovery and owner lock')
    c.close()
    # Compatibility with the old mirror-only state, then reject contradictory owners.
    c=browser.new_context(service_workers='block',accept_downloads=True)
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and not re.search(r'firebase(?:-config)?\.js',r.request.url) else r.abort())
    page=c.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
    page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=instrumented))
    load();ev('T.start(null)');ev('T.seed()');ev('T.legacyOnly()')
    assert not ev('T.state()')['meta'].get('uid') and ev('T.mirror()')=='fixture-user'
    load();assert ev('T.state()')['meta']['uid']=='fixture-user' and json.loads(ev('T.rawState()'))['meta']['uid']=='fixture-user'
    durable=ev('T.rawState()')
    ev("T.setMirror('other')");load()
    assert '所有者情報が一致しません' in page.locator('#app').inner_text()
    assert not page.locator('#app [data-act="open-settings"]').count()
    assert ev('T.rawState()')==durable and row()['title']=='fixture'
    try:ev('T.trash()')
    except Exception as e:assert '所有者' in str(e),e
    else:raise AssertionError('contradictory owner accessed trash')
    assert not errors,errors
    print('PASS: persistent owner shared by history/trash, missing mirror, legacy migration, conflicting owner lock and preservation')
    c.close()
    # Verify real computed input text sizes in touch device emulation. iPhone Safari
    # itself is not emulated exactly; the 16px anti-zoom rule is verified here.
    for w,h,expected in [(390,844,'16px'),(1024,768,'16px')]:
        c=browser.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=True,device_scale_factor=2,service_workers='block')
        # Permit only blob URLs created by this isolated page, as well as its HTTP origin.
        c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('blob:'+base+'/') or (r.request.url.startswith(base+'/') and not re.search(r'firebase(?:-config)?\.js',r.request.url)) else r.abort())
        page=c.new_page()
        page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=instrumented))
        load()
        assert ev("()=>matchMedia('(pointer:coarse)').matches")
        ev('T.start(null)');ev('T.seed()')
        ev('T.prepareSettings()')
        assert page.locator('.wl-open').first.bounding_box()['height']>=44
        if w>=700: assert abs(page.locator('.wl-row').first.bounding_box()['height']-44)<1
        list_pos=page.locator('#bSet').bounding_box()
        page.locator('button[data-act="open-work"][data-id="w-item"]').click()
        work_pos=page.locator('#bSet').bounding_box()
        assert page.locator('.work-heading').evaluate("e=>getComputedStyle(e).columnGap")=='8px'
        assert all(abs(list_pos[k]-work_pos[k])<=1 for k in ('x','y','width','height')),(w,list_pos,work_pos)
        page.locator('#bSet').click()
        menu=page.get_by_role('menu',name='メニュー',exact=True)
        assert menu.locator('.wsm-label').all_text_contents()==['作品一覧', 'PDFで書き出す', '以前の版', '配色', 'バックアップ', 'データ管理', '同期', 'ヘルプ']
        assert not menu.locator('.wsm-item:disabled').count()
        menu.get_by_role('menuitem',name='作品一覧',exact=True).click()
        assert page.locator('button[data-act="open-work"][data-id="w-item"]').is_visible()
        page.locator('button[data-act="open-work"][data-id="w-item"]').click()
        check_work_spacing()
        assert page.locator('#b-venue').evaluate("e=>getComputedStyle(e).fontSize")==expected
        assert page.locator('#b-len').evaluate("e=>getComputedStyle(e).fontSize")==expected
        assert page.locator('.kb-meta > .kf > .kl').all_text_contents()==['ジャンル','長さ','掲載先・応募先']
        g,l,v=[x.bounding_box() for x in page.locator('.kb-meta > .kf').all()]
        assert abs(g['y']-l['y'])<1,(w,g,l)
        if w==390:
            assert v['y']>g['y'] and abs(v['x']-g['x'])<1 and abs(v['width']-g['width']-l['width'])<1,(w,g,l,v)
        else:
            assert abs(g['y']-v['y'])<1 and v['width']>g['width']>l['width'],(w,g,l,v)
        widths=page.locator('#b-len').evaluate("""e=>{
            const old=e.value, size=()=>e.getBoundingClientRect().width, update=v=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));return size()};
            const before=size(), long=update('2000000'), after=update(old);
            return [before,long,after,e.value];
        }""")
        assert widths[1]>widths[0]+10 and abs(widths[2]-widths[0])<1 and widths[3]=='20',(w,widths)
        assert page.locator('.work-top .wtitle').evaluate("e=>[getComputedStyle(e).fontSize,getComputedStyle(e).fontWeight]")==['18px','300']
        assert page.locator('#b-venue').evaluate("e=>getComputedStyle(e).fontWeight")=='300'
        assert page.locator('#b-title').evaluate("e=>[getComputedStyle(e).fontSize,getComputedStyle(e).fontWeight]")==['18px','400']
        page.locator('[data-act="tab"][data-v="plot"]').click()
        assert page.locator('#pl-a1').get_attribute('rows')=='1'
        assert page.locator('#pl-a1').get_attribute('placeholder').startswith('（セットアップ：')
        assert page.locator('#pl-pp1').get_attribute('placeholder').startswith('（')
        assert page.locator('#pl-a1').evaluate("e=>[getComputedStyle(e).fontSize,getComputedStyle(e).fontWeight]")==['16px','300']
        assert page.locator('.kpv-act .pn-h h2').first.evaluate("e=>[getComputedStyle(e).fontSize,getComputedStyle(e).fontWeight]")==['16px','400']
        assert page.locator('.kpv-act .kpv-r').first.evaluate("e=>getComputedStyle(e).fontSize")=='14px'
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        # Check actual layout, not just the presence of the count text.
        for tab,sel,label,count in [('people','.kp-w > .pn-h','人物','0人'),
                                    ('materials','.materials > .pn-h','資料','0件')]:
            page.locator('[data-act="tab"][data-v="'+tab+'"]').click()
            head=page.locator(sel)
            assert head.locator('h2').inner_text()==label
            assert head.locator('.pn-c').inner_text()==count
            pos=head.evaluate("""e=>{
                const h=e.getBoundingClientRect(), a=e.querySelector('h2').getBoundingClientRect(),
                    b=e.querySelector('.pn-c').getBoundingClientRect(),
                    c=e.querySelector('.kp-add').getBoundingClientRect(), s=getComputedStyle(e);
                return {gap:b.left-a.right, expected:parseFloat(s.columnGap),
                        right:h.right-c.right, padding:parseFloat(s.paddingRight),
                        free:c.left-b.right};
            }""")
            assert abs(pos['gap']-8)<1 and abs(pos['expected']-8)<1,(w,tab,pos)
            assert abs(pos['right']-pos['padding'])<1 and pos['free']>=10,(w,tab,pos)
        print(f'PASS: people and materials heading/count positions at {w}px',flush=True)
        if w==1024:
            # The real editing nodes must survive background sync in tablet WebKit
            # and Chromium. No live account, no attempt to emulate the native keyboard.
            ev('T.push()')
            page.locator('[data-act="tab"][data-v="materials"]').click()
            assert page.locator('.materials .pn-h h2').inner_text()=='資料'
            assert page.locator('.materials .pn-c').inner_text()=='0件'
            page.locator('[data-act="material-add"]').click()
            assert page.locator('.material-detail').count()==1 and not page.locator('.material-open,.materials > .pn-h').count()
            assert page.locator('.material-heading [data-act=material-img-add]').get_attribute('aria-label')=='画像を追加'
            assert page.locator('.material-heading [data-act=material-menu]').count()==1 and not page.locator('.material-detail .kp-nav .material-nav-actions').count()
            assert not page.locator('.material-actions,[data-act=material-delete]').count()
            title=page.locator('.materials .material-title')
            body=page.locator('.materials textarea.ref-ta')
            assert page.locator('.material-editor').evaluate("e=>getComputedStyle(e).rowGap")=='12px'
            assert page.locator('.material-detail .kp-nav').evaluate("e=>getComputedStyle(e).marginBottom")=='8px' 
            page.wait_for_function("document.activeElement===document.querySelector('.materials .material-title')")
            title.fill('資料タイトル')
            ev("()=>{window.originalMaterialTitle=document.activeElement;window.materialPush=T.push()}")
            page.wait_for_function('T.materialWaiting()>0')
            ev('T.flush()')
            saved=ev('T.rawState()')
            assert json.loads(saved)['works']['w-item']['refs'][0]['title']=='資料タイトル'
            assert ev('document.activeElement===window.originalMaterialTitle && !document.body.inert')
            body.fill('参照 https://example.com')
            page.wait_for_timeout(100)
            assert ev("document.activeElement===document.querySelector('.materials textarea.ref-ta') && !document.body.inert && T.materialWaiting()>0")
            assert body.input_value()=='参照 https://example.com'
            body.evaluate('e=>e.blur()')
            ev('()=>window.materialPush')
            cloud=next(v for k,v in ev('T.cloud()').items() if k.endswith('/w-item'))
            assert json.loads(cloud['fields']['j']['stringValue'])['refs'][0]['text']=='参照 https://example.com'
            body.focus()
            ev("()=>{window.originalMaterialBody=document.activeElement;window.materialCheck=T.checkLatest()}")
            page.wait_for_function('T.materialWaiting()>0')
            assert ev('document.activeElement===window.originalMaterialBody && !document.activeElement.readOnly && !document.body.inert')
            body.evaluate('e=>e.blur()')
            ev('()=>window.materialCheck')
            assert ev('!document.body.inert && T.materialWaiting()===0')
            print('PASS: tablet material focus, local persistence, send and foreground sync after blur',flush=True)
            # Actual image preview and the missing-image viewer (isolated fixture).
            import base64
            png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAACAAAAAYCAIAAAAUMWhjAAAAJ0lEQVR4nGOMWnCJgZaAiaamj1owasGoBaMWjFowasGoBaMWUA0AADdnAfzV++BxAAAAAElFTkSuQmCC')
            # Independently check the unchanged storage/blob pipeline. If the
            # headless WebKit fixture cannot load Blob data, still verify the
            # actual changed UI against an isolated, loaded image URL; report
            # the storage/decode result explicitly without changing app code.
            fixture_url=base+'/__material_fixture.png'
            page.route(fixture_url,lambda route:route.fulfill(status=200,content_type='image/png',body=png))
            result=ev('args=>T.materialPhotoFixture(args)',[list(png),fixture_url,os.environ.get('TEST_BROWSER','chromium')=='webkit'])
            print('Material image fixture preflight:',result,flush=True)
            preview=page.locator('.materials .material-image')
            preview.locator('img').wait_for()
            page.wait_for_function("document.querySelector('.materials .material-image img')?.naturalWidth>0")
            assert preview.inner_text()=='' and not page.locator('.materials [data-act="material-img-remove"]').count()
            preview.click()
            viewer=page.locator('.material-image-viewer')
            assert viewer.locator('h2').inner_text()=='fixture.png'
            assert viewer.locator('img').count()==1 and viewer.get_by_text('画像を削除',exact=True).count()==1
            viewer.get_by_role('button',name='閉じる').click()
            assert not viewer.count()
            ev('T.materialMissing()')
            preview.get_by_text('fixture.png — この端末には画像がありません',exact=True).wait_for()
            preview.click()
            viewer.get_by_text('画像を選ぶ',exact=True).wait_for()
            assert viewer.get_by_text('画像を削除',exact=True).count()==1
            viewer.get_by_role('button',name='閉じる').click()
            print('PASS: material image-only preview and click-to-open viewer, missing-image actions',flush=True)
            page.locator('[data-act=material-close]').click()
            assert page.locator('.materials > .pn-h .pn-c').inner_text()=='1件'
            assert not page.locator('.material-detail,.material-editor').count()
            row=page.locator('.material-open')
            assert row.bounding_box()['height']>=44
            assert row.locator('b').inner_text()=='資料タイトル'
            assert row.locator('.material-image-count').inner_text()=='1'
            assert row.locator('.material-preview').inner_text()=='参照 https://example.com'
            # C: title, excerpt and count share one baseline; the excerpt is limited to one line.
            assert row.evaluate("e=>getComputedStyle(e).display")== 'grid'
            assert row.locator('.material-preview').evaluate("e=>[getComputedStyle(e).whiteSpace,getComputedStyle(e).fontSize]")==['nowrap','16px']
            assert row.locator('b').evaluate("e=>[getComputedStyle(e).fontSize,getComputedStyle(e).fontWeight]")== ['16px','400']
            row.click()
            assert not page.locator('.material-open').count()
            assert title.input_value()=='資料タイトル' and body.input_value()=='参照 https://example.com'
            assert title.evaluate("e=>[getComputedStyle(e).fontSize,getComputedStyle(e).fontWeight]")==['18px','400']
            more=page.locator('[data-act=material-menu]')
            more.click()
            assert page.get_by_role('menuitem',name='この資料を削除').count()==1
            page.keyboard.press('Escape')
            assert not page.locator('.material-menu-popup').count()
            more.click()
            page.once('dialog',lambda d:d.accept())
            # The touch fixture uses a separate context; accepts the explicit delete confirmation.
            page.get_by_role('menuitem',name='この資料を削除').click()
            assert page.locator('.materials > .pn-h .pn-c').inner_text()=='0件'
            assert not page.locator('.material-detail,.material-menu-popup').count()
            print('PASS: material list/detail navigation, retained content, image count and delete menu',flush=True)
            check_material_order(True)

        # Person detail: actual image, missing image, and no-image geometry.
        check_person_photo_layout(w, None if w==390 else 120)
        if w==390:check_person_optional(w)
        c.close()
    print('PASS: phone and tablet touch input font sizes',flush=True)
    # Desktop pointer and narrower Mac window, using independent mock data.
    c=browser.new_context(viewport={'width':1440,'height':900},service_workers='block')
    c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and not re.search(r'firebase(?:-config)?\.js',r.request.url) else r.abort())
    page=c.new_page()
    page.route(base+'/index.html',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=instrumented))
    load();ev('T.start(null)');ev('T.seed()');ev('T.prepareSettings()')
    assert abs(page.locator('.wl-row').first.bounding_box()['height']-36)<1
    page.locator('button[data-act="open-work"][data-id="w-item"]').click()
    check_work_spacing()
    check_material_order(False)
    check_person_photo_layout(1440,120)
    check_person_optional(1440)
    page.set_viewport_size({'width':820,'height':820})
    page.locator('[data-act="person-back"]').click()
    check_person_photo_layout(820,108)
    c.close()
    browser.close()
