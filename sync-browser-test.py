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
i=src.index('var BAK=BackupV1');end=src.index('</script>',i);pos=src.rfind('})();',i,end)
assert pos>i
hook=r"""
let fixture={},tick=0,calls=[],lost=false,race=false;
const root='projects/fixture/databases/(default)/documents/users/fixture-user/planner';
const cloneF=x=>JSON.parse(JSON.stringify(x)),response=(x,status=200)=>new Response(JSON.stringify(x),{status});
const fixtureWire=(name,fields)=>({name,fields,updateTime:new Date(1800000000000+(++tick)*1000).toISOString()});
function fixtureStart(rows){
 fixture=rows?cloneF(rows):{};tick=200;calls=[];lost=false;race=false;
 const user={uid:'fixture-user',getIdToken:async()=>'fixture-token'};
 Store.auth=null;Store.user=user;Store.authKnown=true;Store.generation++;Store.mode='db';Store.ready=true;Store.base='users/'+user.uid+'/planner';Store.project='fixture';M.uid=user.uid;lastError=null;
 localStorage.setItem('backup-owner-v1-Kousei',user.uid);render();
 queue=function(key,fn){jobs[key]=fn;paintStatus()};
 window.fetch=async(url,opt)=>{
  const u=new URL(url),name=decodeURIComponent(u.pathname.slice('/v1/'.length)),method=opt.method||'GET';
  if(opt.headers.Authorization!=='Bearer fixture-token')throw Error('wrong account');
  calls.push({name,method,body:opt.body?JSON.parse(opt.body):null});
  if(method==='GET'){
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
window.T={
 ready:()=>IDB.db&&Store.authKnown&&S.templates,
 start:fixtureStart,cloud:()=>cloneF(fixture),calls:()=>cloneF(calls),
 state:()=>JSON.parse(backupState()),rows:()=>S.works,
 seed:()=>vaultRestore({w:{id:'w-item',title:'fixture',kind:'single',schema:defaultTemplate(),basic:{x:'initial'},people:[],length:20,plot:{x:'alpha'},scenes:[],...Object.fromEntries([2,3,4,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,28,29,30,31,32].map(n=>['mig'+n,true]))},e:null},'w-item'),
 edit:async body=>{await vaultFlush();const w=S.works['w-item'];w.basic.x=body;w.plot.x=body;saveWorkSoon(w);await vaultFlush()},
 push:()=>pushWork('w-item'),sync:()=>syncRemote('w-item'),lose:()=>lost=true,race:()=>race=true,
 corruptHash:()=>{fixture[root+'/w-item'].fields.syncHash={stringValue:'invalid'}},
 owner:(state)=>{if(state==='checking'){Store.user=null;Store.authKnown=false}else if(state==='wrong'){Store.user={uid:'other'};Store.authKnown=true}else{Store.user={uid:'fixture-user'};Store.authKnown=true}render();return {locked:!!ownerLocked(),message:document.getElementById('app').textContent,login:!!document.querySelector('#app [data-act="open-settings"]')}},
 body:()=>JSON.parse(fixture[root+'/w-item'].fields.j.stringValue).plot.x,
 legacyLocal:async()=>{await vaultFlush();S.templates={single:{basic:[{id:'old',label:'old template'}]}};M.tpl={dirty:true,conflict:{remote:{single:{basic:[{id:'old',label:'remote template'}]}}}};S.works['w-old']={id:'w-old',kind:'serial',title:'retained old work',schema:defaultTemplate(),epOrder:['ep-1'],people:[]};S.episodes['w-old']={'ep-1':{id:'ep-1',plot:{x:'old episode'},scenes:[]}};M.works['w-old']={dirty:true};await vaultFlush()},
 legacyCloud:()=>{fixture[root+'/templates']=fixtureWire(root+'/templates',{j:{stringValue:JSON.stringify({data:{legacy:true}})}});fixture[root+'/w-legacy']=fixtureWire(root+'/w-legacy',{j:{stringValue:JSON.stringify({id:'w-legacy',kind:'serial'})}});fixture[root+'/w-legacy/eps/old']=fixtureWire(root+'/w-legacy/eps/old',{j:{stringValue:'{}'}})},
 listener:async()=>{const docs=Object.entries(fixture).filter(([name])=>name.slice(root.length+1).indexOf('/')<0).map(([name,v])=>({id:name.slice(root.length+1),data:()=>JSON.parse(v.fields.j.stringValue)}));Store.db={collection:()=>({onSnapshot:cb=>{cb({docs,docChanges:()=>docs.map(doc=>({doc})),fromCache:false,pending:false});return ()=>{}}})};Store.ready=false;subscribe();await remoteTail},
 showSettings:()=>{S.view='list';render();return settingsHTML()},
 remove:()=>deleteWorkEverywhere('w-item'),pushDelete:()=>pushDelete('w-item'),
 create:(kind)=>{S.view='list';openModal({type:'new',kind,title:'fixture '+kind,len:20,unit:kind==='novel'?'char':'min'});createWork();return {id:S.workId,kind:curWork().kind,tabs:[...document.querySelectorAll('.tabs .tab')].map(e=>e.dataset.v),fields:curWork().schema.basic.length}},
 restoreLegacy:()=>vaultRestore({w:{id:'w-old-test',kind:'serial',title:'old',schema:defaultTemplate(),people:[],epOrder:[]},e:{}},'w-old-test')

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
    load();ev('T.start(null)');ev('T.seed()');ev('T.push()')
    assert ev('T.body()')=='alpha' and not meta()['dirty'] and meta()['syncFP']
    ev("T.edit('beta')");ev('T.lose()')
    try:ev('T.push()')
    except Exception as e:assert 'response lost' in str(e),e
    else:raise AssertionError('lost response not simulated')
    assert meta()['dirty'] and meta()['syncPending'] and ev('T.body()')=='beta'
    ev("T.edit('gamma')");saved=ev('T.cloud()');load();ev('x=>T.start(x)',saved)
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
        assert result['kind']==kind and result['tabs']==['basic','people','plot','boxes'] and result['fields']>0,result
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
    signed=ev("T.owner('same')");assert not signed['locked'],signed
    assert not errors,errors
    print('PASS: actual app conditional commit, durable pending/restart, conflict copy, current types, no legacy requests, compatibility, delete and auth display')
    c.close();browser.close()
