'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),{webcrypto}=require('node:crypto');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const i=html.indexOf('g.BackupV1='),a=html.lastIndexOf('(function(g){',i),b=html.indexOf('})(globalThis);',i);
const m=html.indexOf('g.AtomicSyncV1='),ma=html.lastIndexOf('(function(g){',m),mb=html.indexOf('})(globalThis);',m);
const src=html.slice(a,b+'})(globalThis);'.length)+'\n'+html.slice(ma,mb+'})(globalThis);'.length);
const coll=process.env.SYNC_COLLECTION||'docs';
function fixture(){
 let seq=0,active=true,cloud=new Map(),calls=[],race=null,lost=false;
 const name='projects/fixture/databases/(default)/documents/users/fixture/'+coll+'/item',stamp=()=>new Date(1800000000000+(++seq)*1000).toISOString();
 const wire=(name,fields)=>({name,fields,updateTime:stamp()});
 const sv=s=>({stringValue:s});
 const response=(x,status=200)=>new Response(JSON.stringify(x),{status});
 const fetch=async(url,opt)=>{
  const u=new URL(url),resource=decodeURIComponent(u.pathname.slice('/v1/'.length));calls.push({url,method:opt.method,body:opt.body&&JSON.parse(opt.body)});
  assert.equal(opt.headers.Authorization,'Bearer mock');
  if(opt.method==='GET'){
   if(resource.endsWith('/parts')||resource.endsWith('/eps'))return response({documents:[...cloud.values()].filter(x=>x.name.startsWith(resource+'/'))});
   return cloud.has(resource)?response(cloud.get(resource)):response({},404);
  }
  assert.equal(opt.method,'POST');assert.equal(resource,'projects/fixture/databases/(default)/documents:commit');
  if(race){race();race=null}
  const w=JSON.parse(opt.body).writes;
  for(const x of w){const id=x.update?.name||x.delete,p=x.currentDocument,actual=cloud.get(id);assert.ok(id.startsWith(name));assert.ok(p);if(p.exists===false?!!actual:actual?.updateTime!==p.updateTime)return response({error:{status:'FAILED_PRECONDITION'}},400)}
  for(const x of w){if(x.delete)cloud.delete(x.delete);else cloud.set(x.update.name,wire(x.update.name,x.update.fields))}
  if(lost){lost=false;throw Error('response lost')}
  return response({});
 };
 const ctx=vm.createContext({TextEncoder,TextDecoder,Uint8Array,ArrayBuffer,crypto:webcrypto,URL,Response,AbortController,setTimeout,clearTimeout,fetch});
 vm.runInContext(src,ctx);const AS=ctx.AtomicSyncV1,s={project:'fixture',collection:coll,user:{uid:'fixture',getIdToken:async()=>'mock'},valid:()=>active};
 const seed=(content='old')=>{cloud.set(name,wire(name,{title:sv('fixture'),parts:{integerValue:'1'},updatedAt:{integerValue:'1'}}));cloud.set(name+'/parts/0',wire(name+'/parts/0',{text:sv(content)}))};
 return {AS,s,cloud,calls,name,seed,race:cb=>race=cb,lost:()=>lost=true,logout:()=>active=false}
}
test('new, changed, shortened and unchanged split data use one conditional commit',async()=>{
 const f=fixture(),{AS,s,calls}=f;let t=await AS.target({parts:2,updatedAt:1},AS.parts('abcdef',3));
 assert.equal(await AS.read(s,'item','parts'),null);assert.equal(await AS.commit(s,'item','parts',null,t),true);
 let r=await AS.read(s,'item','parts');assert.equal(r.fp,t.fp);assert.equal(AS.readParts(r),'abcdef');
 t=await AS.target({parts:2,updatedAt:2},AS.parts('abcxyz',3));assert.ok(await AS.commit(s,'item','parts',r,t));
 let w=calls.filter(x=>x.method==='POST').at(-1).body.writes;assert.equal(w.length,2);assert.ok(w[0].update.name.endsWith('/parts/1'));
 r=await AS.read(s,'item','parts');t=await AS.target({parts:1,updatedAt:3},AS.parts('abc',3));assert.ok(await AS.commit(s,'item','parts',r,t));w=calls.filter(x=>x.method==='POST').at(-1).body.writes;assert.equal(w.length,2);assert.ok(w[0].delete.endsWith('/parts/1'));assert.equal(AS.readParts(await AS.read(s,'item','parts')),'abc');
});
test('a concurrent parent update rejects the whole commit, no child is modified',async()=>{
 const f=fixture(),{AS,s,cloud,name}=f;f.seed();const r=await AS.read(s,'item','parts'),t=await AS.target({parts:1,updatedAt:2},AS.parts('new',10));
 f.race(()=>{const old=cloud.get(name);cloud.set(name,{...old,updateTime:'other'})});assert.equal(await AS.commit(s,'item','parts',r,t),false);assert.equal(cloud.get(name+'/parts/0').fields.text.stringValue,'old');
});
test('lost response is reconciled by operation ID and exact fingerprint; same revision is not enough',async()=>{
 const f=fixture(),{AS,s}=f;f.seed();const before=await AS.read(s,'item','parts'),t=await AS.target({parts:1,updatedAt:1},AS.parts('new',10));
 f.lost();await assert.rejects(AS.commit(s,'item','parts',before,t),/response lost/);const r=await AS.read(s,'item','parts');
 assert.ok(AS.confirmed(r,{syncPending:{op:t.parent.syncOp,fp:t.fp}}));assert.equal(AS.baseMatches(r,{remoteAt:1,syncFP:before.fp}),false);assert.equal(AS.baseMatches(r,{remoteAt:1}),false);
});
test('invalid/incomplete child data cannot be used as a successful version',async()=>{
 const f=fixture(),{AS,s,cloud,name}=f;const t=await AS.target({parts:1,updatedAt:1},AS.parts('first',8));await AS.commit(s,'item','parts',null,t);
 cloud.delete(name+'/parts/0');await assert.rejects(AS.read(s,'item','parts'),/一致/);
});
test('a session change before commit prevents all writes',async()=>{
 const f=fixture(),{AS,s,calls}=f;f.seed();const before=await AS.read(s,'item','parts'),t=await AS.target({parts:1,updatedAt:2},AS.parts('after',10));f.logout();await assert.rejects(AS.commit(s,'item','parts',before,t),/アカウント/);assert.equal(calls.filter(x=>x.method==='POST').length,0);
});

// Isolated execution of the actual Kousei receiver, retry queue and status functions.
function receiveFixture(){
 const between=(a,b)=>{const i=html.indexOf(a),j=html.indexOf(b,i);assert.ok(i>=0&&j>i,[a,b]);return html.slice(i,j)};
 const calls=[],timers=new Map(),works={'w-absent':{kind:'single'},'w-unsent':{kind:'single'},'w-old':{kind:'serial'}};
 const M={uid:'fixture',works:{'w-absent':{base:0,syncFP:'confirmed'},'w-unsent':{base:0,dirty:true},'w-old':{base:10}},deleted:{}},S={works};
 const bad=new Set(['w-first']),user={uid:'fixture'},listeners=[];
 let timer=0;const Store={user,mode:'db',ready:false,authKnown:true,generation:1,project:'fixture',base:'users/fixture/planner',auth:null,unsub:null,
  db:{collection:()=>({onSnapshot:(cb,err)=>{listeners.push({cb,err});return ()=>{}}})}};
 const storage=new Map();let now=1800000000000;
 const context=vm.createContext({document:{activeElement:null,visibilityState:'visible'},Store,M,S,ownerConflict:()=>false,console,Promise,Date:{now:()=>++now},localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},localError:false,editPending:false,savingCount:0,syncWait:false,
  V:{busy:false,lock:fn=>fn()},BAK:{runLocked:{busy:false}},offline:()=>false,isOffline:()=>false,sleep:()=>Promise.resolve(),RETRY_DELAY:20000,
  supportedWork:w=>!!w&&w.kind==='single',paintStatus(){},renderKeep(){},vaultFlush:async()=>{},ensureLocal:async()=>true,
  AS:{valid:s=>{if(!s.valid())throw Error('invalid session')},read:async(s,id)=>{calls.push(id);if(bad.has(id))throw Error('receive failed');return id==='w-absent'?null:{id}}},
  applyWork:async(id,r)=>{if(r){works[id]={kind:'single'};M.works[id]={base:1}}else{delete works[id];delete M.works[id]}},
  setTimeout:fn=>{timers.set(++timer,fn);return timer},clearTimeout:id=>timers.delete(id),queue:()=>{},PUSH_DELAY:5400,wm:id=>M.works[id]
 });
 vm.runInContext(between('var timers = {}, jobs = {}, inflight = 0, lastError = null;','function flushAll()')+between('function cloudSession(){','function wire(v)')+
 between('async function syncRemote(','/* 通信が戻ったら、')+between('function statusInfo(){','function syncMarkHTML(')+'queue=function(){};subscribe();',context);
 const run=code=>vm.runInContext(code,context),status=()=>run('statusInfo().text'),snap=(ids,changes=ids,meta={})=>{
  const d=id=>({id,data:()=>({kind:id==='w-legacy'?'serial':'single'})});
  return {docs:ids.map(d),docChanges:()=>changes.map(id=>({doc:d(id)})),fromCache:false,pending:false,...meta};
 };
 const notify=(...args)=>listeners.at(-1).cb(snap(...args));
 const retry=async()=>{for(const [key,fn] of [...timers]){timers.delete(key);await fn()}await run('remoteTail')};
 return {run,status,Store,M,S,calls,bad,notify,retry,listeners,snap};
}
test('Kousei first receive continues after failure, checks absent fingerprint, skips legacy and retries autonomously',async()=>{
 const f=receiveFixture();delete f.M.works['w-unsent'];delete f.S.works['w-unsent'];
 await f.notify([],[],{fromCache:true});assert.deepEqual(f.calls,[]);assert.equal(f.status(),'最新の版を確認中…');
 const q=f.notify(['w-first','w-later','templates','w-legacy']);assert.equal(f.status(),'同期中…');await q;
 assert.deepEqual(f.calls,['w-first','w-later','w-absent']);assert.ok(f.S.works['w-later']);assert.ok(!f.S.works['w-absent']);assert.ok(f.S.works['w-old']);assert.equal(f.Store.ready,false);
 assert.equal(f.status(),'同期に失敗（再試行します）');f.bad.clear();await f.retry();assert.equal(f.calls.at(-1),'w-first');assert.equal(f.Store.ready,true);assert.equal(f.status(),'同期済み');
});
test('Kousei established listener retries one bad ID without abandoning subsequent notifications',async()=>{
 const f=receiveFixture();f.bad.clear();delete f.M.works['w-unsent'];delete f.S.works['w-unsent'];await f.notify(['w-first','w-later']);
 f.bad.add('w-first');const q=f.notify(['w-first','w-later','w-new'],['w-first','w-new']);assert.equal(f.status(),'同期中…');await q;
 assert.ok(f.S.works['w-new']);assert.equal(f.status(),'同期に失敗（再試行します）');f.bad.clear();await f.retry();
 assert.equal(f.calls.at(-1),'w-first');assert.equal(f.status(),'同期済み');
});
test('Kousei untrusted snapshots never delete local unsent works, listener failure restarts, stale notifications are ignored',async()=>{
 const f=receiveFixture();f.bad.clear();await f.notify(['w-later']);assert.ok(f.S.works['w-unsent']);assert.equal(f.status(),'端末に保存済み・同期待ち');
 await f.notify(['w-later','w-new'],['w-new'],{pending:true});assert.ok(!f.S.works['w-new']);assert.equal(f.status(),'最新の版を確認中…');
 await f.notify(['w-later','w-new'],[]);assert.ok(f.S.works['w-new']);const old=f.listeners.at(-1);
 old.err(Error('listener failed'));assert.equal(f.status(),'同期に失敗（再試行します）');await f.retry();assert.equal(f.listeners.length,2);
 await old.cb(f.snap(['w-stale']));assert.ok(!f.S.works['w-stale']);assert.equal(f.status(),'最新の版を確認中…');
 await f.notify(['w-later','w-new'],[]);assert.equal(f.Store.ready,true);assert.ok(f.S.works['w-unsent']);assert.equal(f.status(),'端末に保存済み・同期待ち');
});

test('Kousei last confirmation requires full server reconciliation, no pending writes and no errors; survives restart for the correct owner/project only',async()=>{
 const f=receiveFixture(),stamp=()=>f.run('lastSyncConfirmed()');
 assert.equal(stamp(),0);assert.equal(f.run('pendingSyncCount()'),1);
 f.M.works['w-old'].dirty=true;f.M.deleted['w-deleted']={};assert.equal(f.run('pendingSyncCount()'),2);
 delete f.M.deleted['w-deleted'];delete f.M.works['w-unsent'];delete f.S.works['w-unsent'];
 await f.notify([],[],{fromCache:true});assert.equal(stamp(),0);
 await f.notify(['w-first','w-later']);assert.equal(stamp(),0);assert.equal(f.run('syncReceiveText()'),'1件');
 f.bad.clear();await f.retry();const first=stamp();assert.ok(first>0);assert.equal(f.run('pendingSyncCount()'),0);
 f.run('lastSyncRecord=null');assert.equal(stamp(),first);
 const user=f.Store.user;f.Store.user={uid:'other'};assert.equal(stamp(),0);assert.equal(f.run('syncPendingText()'),'—');f.Store.user=user;
 f.Store.project='other';assert.equal(stamp(),0);f.Store.project='fixture';assert.equal(stamp(),first);
 f.M.works['w-first'].dirty=true;await f.notify(['w-first','w-later'],[]);assert.equal(stamp(),first);
 delete f.M.works['w-first'].dirty;
 f.run('localError=true');await f.notify(['w-first','w-later'],[]);assert.equal(stamp(),first);f.run('localError=false');
 f.run('editPending=true');await f.notify(['w-first','w-later'],[]);assert.equal(stamp(),first);f.run('editPending=false');
 await f.notify(['w-first','w-later'],[],{pending:true});assert.equal(stamp(),first);
 await f.notify(['w-first','w-later'],[]);assert.ok(stamp()>first);
 const confirmed=stamp();f.listeners.at(-1).err(Error('listener unavailable'));assert.equal(stamp(),confirmed);assert.match(f.run('syncReceiveText()'),/接続エラー/);
});
