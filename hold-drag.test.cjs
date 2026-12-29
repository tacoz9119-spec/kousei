'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const start=html.indexOf('function installHoldDrag(');
assert(start>=0);const end=html.indexOf('\n}',start)+2;
const helper=html.slice(start,end);
function events(){
 let now=0,next=0,timers=new Map();
 const listeners=()=>{const map={};return {addEventListener(k,f,opt){(map[k]??=[]).push({f,opt})},removeEventListener(k,f){map[k]=(map[k]||[]).filter(x=>x.f!==f)},fire(k,attrs={}){const e={type:k,cancelable:true,detail:1,preventDefault(){this.defaultPrevented=true},stopPropagation(){this.stopped=true},stopImmediatePropagation(){this.stopped=true},...attrs};for(const {f} of map[k]||[]){if(e.stopped)break;f(e)}return e},listeners:map,contains:x=>x?.isConnected===true}};
 const doc=listeners(),win=listeners(),root=listeners();
 const tick=ms=>{now+=ms;for(const [k,v] of [...timers])if(v.at<=now&&timers.delete(k))v.f()};
 const ctx=vm.createContext({document:doc,window:win,setTimeout(f,ms){timers.set(++next,{f,at:now+ms});return next},clearTimeout:k=>timers.delete(k)});
 vm.runInContext(helper,ctx);
 const t=(x,y,id=1)=>({identifier:id,clientX:x,clientY:y});
 const touch=(kind,target,x=10,y=10,other={})=>{const p=t(x,y);return root.fire(kind,{target,touches:kind==='touchend'||kind==='touchcancel'?[]:[p],changedTouches:[p],...other})};
 const mouse=(kind,target,x=10,y=10,other={})=>(kind==='pointerdown'?root:doc).fire(kind,{target,pointerType:'mouse',pointerId:1,button:0,clientX:x,clientY:y,...other});
 return {doc,win,root,tick,ctx,touch,mouse};
}
function fixture(){
 const f=events(),item={isConnected:true,contains:t=>t===item},outside={isConnected:true},actions=[];
 f.ctx.installHoldDrag(f.root,t=>t===item?item:null,(i,x,y)=>actions.push(['lift',x,y]),(x,y)=>actions.push(['move',x,y]),(apply,p)=>actions.push(['drop',apply,!!p.moved,p.touch]));
 return {...f,item,outside,actions};
}
test('tap opens normally; origin outside a movable row never starts a hold',()=>{
 const f=fixture();f.mouse('pointerdown',f.item);f.tick(200);f.mouse('pointerup',f.item);assert.equal(f.root.fire('click',{target:f.item}).defaultPrevented,undefined);
 f.touch('touchstart',f.outside);f.tick(700);f.touch('touchend',f.outside);assert.deepEqual(f.actions,[]);
});
test('mouse: drag immediately without a hold; trailing click is suppressed, next click and keyboard click work',()=>{
 const f=fixture();f.mouse('pointerdown',f.item);
 assert(!f.mouse('pointermove',f.item,10,13).defaultPrevented);assert.equal(f.actions.length,0);
 assert(f.mouse('pointermove',f.item,10,14).defaultPrevented);
 assert(f.mouse('pointermove',f.item,10,60).defaultPrevented);f.mouse('pointerup',f.item,10,60);
 assert.deepEqual(f.actions,[['lift',10,10],['move',10,14],['move',10,60],['drop',true,true,false]]);
 assert(f.root.fire('click',{target:f.item}).defaultPrevented);
 f.mouse('pointerdown',f.item);f.mouse('pointerup',f.item);assert(!f.root.fire('click',{target:f.item}).defaultPrevented);
 assert(!f.root.fire('click',{target:f.item,detail:0}).defaultPrevented);
});
test('mouse: even after a stationary pause, no movement is an ordinary click',()=>{
 const f=fixture();f.mouse('pointerdown',f.item);f.tick(1000);assert(!f.mouse('pointerup',f.item).defaultPrevented);assert(!f.root.fire('click',{target:f.item}).defaultPrevented);assert.deepEqual(f.actions,[]);
});
test('touch: scrolling or swiping before the hold is not intercepted',()=>{
 const f=fixture();f.touch('touchstart',f.item);f.tick(120);assert(!f.touch('touchmove',f.item,30,10).defaultPrevented);f.tick(700);f.touch('touchend',f.item,30,10);assert.deepEqual(f.actions,[]);
 f.touch('touchstart',f.item);f.doc.fire('scroll');f.tick(700);assert.deepEqual(f.actions,[]);
});
test('touch: 400ms hold allows 12px tolerance; movement prevents native scrolling and drops once',()=>{
 const f=fixture();assert.equal(f.root.listeners.touchmove[0].opt.passive,false);
 f.touch('touchstart',f.item);f.tick(200);assert(!f.touch('touchmove',f.item,10,22).defaultPrevented);
 f.tick(199);assert.equal(f.actions.length,0);f.tick(1);assert(f.touch('touchmove',f.item,10,70).defaultPrevented);assert(f.touch('touchend',f.item,10,70).defaultPrevented);
 assert.deepEqual(f.actions,[['lift',10,10],['move',10,70],['drop',true,true,true]]);
});
test('stationary hold distinguished from an intentional movement; touch context menu suppressed during hold only',()=>{
 const f=fixture();f.mouse('pointerdown',f.item,10,10,{button:2});assert(!f.root.fire('contextmenu',{target:f.item,pointerType:'mouse'}).defaultPrevented);
 f.touch('touchstart',f.item);assert(f.root.fire('contextmenu',{target:f.item,pointerType:'touch'}).defaultPrevented);f.tick(400);f.touch('touchend',f.item);
 assert.deepEqual(f.actions,[['lift',10,10],['drop',true,false,true]]);
});
test('multi-touch, cancellation, Escape, blur, removed row and uncancelable native scroll never apply a drag',()=>{
 for(const mode of ['multi','cancel','escape','blur','removed','native']){
  const f=fixture();f.touch('touchstart',f.item);f.tick(400);f.touch('touchmove',f.item,10,50);
  if(mode==='multi')f.doc.fire('touchstart',{touches:[{},{}]});
  if(mode==='cancel')f.touch('touchcancel',f.item);
  if(mode==='escape')f.doc.fire('keydown',{key:'Escape'});
  if(mode==='blur')f.win.fire('blur');
  if(mode==='removed'){f.item.isConnected=false;f.touch('touchend',f.item)}
  if(mode==='native')f.touch('touchmove',f.item,10,80,{cancelable:false});
  assert.deepEqual(f.actions.at(-1),['drop',false,true,true],mode);
 }
 const f=fixture();f.touch('touchstart',f.item);f.item.isConnected=false;f.tick(700);assert.deepEqual(f.actions,[]);
});
function row(y){
 const cl=new Set();return {isConnected:true,tagName:'LI',offsetTop:y,offsetHeight:40,style:{},classList:{add:(...x)=>x.forEach(v=>cl.add(v)),remove:(...x)=>x.forEach(v=>cl.delete(v)),contains:x=>cl.has(x)},getBoundingClientRect:()=>({top:y,height:40,bottom:y+40}),querySelector:()=>({focus(){}})};
}
test('actual application adapter preserves click targets, drag lifecycle and reorder dispatch',()=>{
 const f=events(),{ctx,root,doc}=f;const calls=[];
 if(html.includes('installHoldDrag(rowsEl, target=>')){
  const a=html.indexOf('installHoldDrag(rowsEl, target=>'),b=html.indexOf('function memoAutoScroll()',a);
  const r=row(0);r.dataset={id:'a'};const main={closest:x=>x.includes('.rmain')?main:r};r.closest=()=>r;
  Object.assign(root,{scrollTop:0,querySelectorAll:()=>[r,row(40)],getBoundingClientRect:()=>({top:0})});
  Object.assign(ctx,{rowsEl:root,mdrag:null,sw:null,WIDE:{matches:false},S:{sel:'inbox'},requestAnimationFrame:()=>1,memoAutoScroll:()=>{},memoDragStep:()=>calls.push('move'),endMemoDrag:a=>{calls.push(a);ctx.mdrag=null}});
  doc.body={classList:{add(){}}};
  vm.runInContext(html.slice(a,b),ctx);f.mouse('pointerdown',main);assert.equal(ctx.mdrag,null);f.mouse('pointermove',main,10,70);assert.equal(ctx.mdrag.id,'a');f.mouse('pointerup',main,10,70);assert.deepEqual(calls,['move',true]);
  assert(!html.includes('class="mgrip"'));assert(!html.includes("el('button','mgrip')"));assert(html.includes('function reorderMemo('));
 }else if(html.includes('function holdRow(target)')){
  const a=html.indexOf('function holdRow(target)'),b=html.indexOf("document.addEventListener('pointerdown', function(e){",a);
  const p=row(0),r=row(0);p.dataset={pid:'person',rank:'2'};r.dataset={id:'scene',kind:'scene'};p.matches=s=>s==='.p-row';r.matches=()=>false;
  const person={closest:s=>s.includes('.p-row[data-hold-person]')?p:null},box={closest:s=>s==='.kx-r[data-id]'?r:null};
  const input={isConnected:true,closest:s=>s==='input,textarea'?input:s==='.kx-r[data-id]'?r:null,matches:s=>s==='input,textarea'||s==='input[type="text"],textarea',blur(){doc.activeElement=null;calls.push(['blur'])}};
  doc.activeElement=input;r.contains=t=>t===input||t===box;
  Object.assign(ctx,{drag:null,startDrag:()=>{ctx.drag.offY=0;calls.push(['lift',ctx.drag.kind])},findDrop:()=>calls.push(['move']),endDrag:a=>{calls.push(['drop',a]);ctx.drag=null},openRowMenu:(kind,id)=>calls.push(['menu',kind,id])});
  vm.runInContext(html.slice(a,b),ctx);
  // Kousei attaches the helper to document rather than a stable list.
  const down=target=>doc.fire('pointerdown',{target,pointerType:'mouse',pointerId:1,button:0,clientX:10,clientY:10});
  // The focused field continues selecting text, with no drag or blur.
  down(input);assert(!f.mouse('pointermove',input,10,70).defaultPrevented);f.mouse('pointerup',input,10,70);assert(!doc.fire('dragstart',{target:input}).defaultPrevented);assert.deepEqual(calls,[]);
  // An ordinary click on an unfocused field focuses normally and is not suppressed.
  doc.activeElement=null;down(input);doc.activeElement=input;f.mouse('pointerup',input);assert(!doc.fire('click',{target:input}).defaultPrevented);assert.deepEqual(calls,[]);
  // A drag starting on an unfocused input lifts its scene, not the input itself.
  doc.activeElement=null;down(input);doc.activeElement=input;assert(f.mouse('pointermove',input,10,70).defaultPrevented);assert.equal(ctx.drag.card,r);assert(doc.fire('dragstart',{target:input}).defaultPrevented);f.mouse('pointerup',input,10,70);
  assert.deepEqual(calls,[['blur'],['lift','scene'],['move'],['drop',true]]);calls.length=0;
  // Touch hold in the input is also a scene drag; a focused field is exempt.
  const touch={identifier:1,clientX:10,clientY:10},moved={identifier:1,clientX:10,clientY:70};
  doc.fire('touchstart',{target:input,touches:[touch],changedTouches:[touch]});f.tick(399);assert.deepEqual(calls,[]);f.tick(1);assert.equal(ctx.drag.card,r);
  assert(doc.fire('touchmove',{target:input,touches:[moved],changedTouches:[moved]}).defaultPrevented);doc.fire('touchend',{target:input,touches:[],changedTouches:[moved]});
  assert.deepEqual(calls,[['lift','scene'],['move'],['drop',true]]);calls.length=0;
  doc.activeElement=input;doc.fire('touchstart',{target:input,touches:[touch],changedTouches:[touch]});f.tick(400);doc.fire('touchend',{target:input,touches:[],changedTouches:[touch]});assert.deepEqual(calls,[]);doc.activeElement=null;
  doc.fire('pointerdown',{target:person,pointerType:'mouse',pointerId:1,button:0,clientX:10,clientY:10});f.mouse('pointermove',person,10,70);f.mouse('pointerup',person,10,70);
  assert.deepEqual(calls,[['lift','person'],['move'],['drop',true]]);
  const t={identifier:1,clientX:10,clientY:10};doc.fire('touchstart',{target:box,touches:[t],changedTouches:[t]});f.tick(400);doc.fire('touchend',{target:box,touches:[],changedTouches:[t]});
  assert.deepEqual(calls.slice(-3),[['lift','scene'],['drop',false],['menu','scene','scene']]);
  assert(!html.includes('class="grip pgrip"'));assert(html.includes('class="grip rgrip"'));assert(html.includes('roleRank(mv) !== roleRank(tg)'));
 }else{
  const lis=[row(0),row(40),row(80)],target={closest:s=>s==='button[data-i]'?target:s==='li'?lis[0]:null};root.children=lis;root.style={};root.classList={add(){},remove(){}};root.getBoundingClientRect=()=>({top:0});root.contains=()=>true;root.offsetHeight=120;
  Object.assign(ctx,{$:()=>root,getComputedStyle:()=>({overflowY:'visible',rowGap:'0'}),moveScene:(a,b)=>calls.push([a,b])});
  if(html.includes('function dragList(list,onMove)')){
   const a=html.indexOf('function dragList(list,onMove)'),b=html.indexOf('/* 章の並べ替え',a);
   vm.runInContext(html.slice(a,b),ctx);ctx.dragList(root,(a,b)=>calls.push([a,b]));
  }else{
   const a=html.indexOf('{\n  /* つかんだときの各行の位置',end),b=html.indexOf('/* 左パネル',a);
   vm.runInContext(html.slice(a,b),ctx);
  }
  f.mouse('pointerdown',target,10,20);f.mouse('pointermove',target,10,110);f.mouse('pointerup',target,10,110);
  assert.deepEqual(calls,[[0,3]]);
  assert(!html.includes('const GRIP=')&&!html.includes('class="grip" title="ドラッグして場面を並べ替える"'));
 }
});

test('new work materials preserve legacy entries and JSON image references, protect async upload ownership',async()=>{
 require('./backup-v1.js');
 const start=html.indexOf('function materialRefs(w)'),end=html.indexOf('/* ---------- 旧資料（非表示のまま保存）',start);
 const funcs=html.slice(start,end);
 const ext=n=>{const i=html.indexOf('function '+n+'(');return html.slice(i,html.indexOf('\n}',i)+2)};
 const legacy={id:'r-old',title:'旧資料',cat:'c-old',outline:[{id:'ol-old',text:'旧アウトライン'}]};
 const work={id:'w-test',kind:'novel',title:'作品',schema:{},refs:[legacy],people:[{id:'p-1',img:{id:'i-person',name:'顔'}}],scenes:[]};
 let owner='owner',writes=[],saved=0,renders=0,count=0,locked=false,switchOwner=false;
 const ctx=vm.createContext({URL,Date,BAK:globalThis.BackupV1,S:{view:'work',workId:'w-test',tab:'materials',refId:'r-new'},ownerLocked:()=>locked,syncWait:false,stateOwner:()=>owner,curWork:()=>work,shrinkImage:async f=>{if(switchOwner)owner='other';return f},IMGDB:{put:async(id,b)=>{writes.push([id,b]);return true}},imgURL:{},uid:()=>String(++count),checkpoint(){},saveWorkSoon(){saved++},render(){renders++},toast(){}});
 const e=html.match(/function esc\(s\)\{[^\n]+/)[0];
 const link=html.slice(html.indexOf('var URL_RE ='),html.indexOf('function refView(el)'));
 vm.runInContext(e+'\n'+link+'\n'+funcs+'\n'+ext('backupWork')+'\n'+ext('backupImages'),ctx);
 const r=ctx.createMaterial(work,'r-new',1);r.title='資料<&>';r.text='https://example.com';
 assert.equal(ctx.materialRefs(work).length,1);assert.equal(work.refs[1],legacy);
 assert.equal(ctx.materialRefs({}).length,0);assert.equal(ctx.createMaterial({refs:42},'r',1),null);
 assert.match(ctx.renderMaterials(work),/class="pn-h"><h2>資料<\/h2><span class="pn-c">1件<\/span><button type="button" class="kp-add"/);assert.match(ctx.renderMaterials(work),/資料&lt;&amp;&gt;/);assert.match(ctx.renderMaterials(work),/href="https:\/\/example.com" target="_blank"/);assert.doesNotMatch(ctx.renderMaterials(work),/旧資料/);
 const upload=(files,restore='')=>ctx.onMaterialFiles({target:{files,dataset:{work:'w-test',ref:'r-new',owner:'owner',restore}}});
 const files=[{name:'a.png',type:'image/png'},{name:'b.jpg',type:'image/jpeg'}];
 await upload(files);assert.equal(r.images.length,2);assert.equal(writes.length,2);assert.equal(saved,1);
 const id=r.images[0].id;await upload([files[0]],id);assert.equal(r.images.length,2);assert.equal(writes[2][0],id);assert.equal(saved,1);
 // Saved images are clickable previews, not permanent filename/action rows.
 const markup=ctx.renderMaterials(work);
 assert.match(markup,/class="material-image" data-act="material-img-open"/);
 assert.doesNotMatch(markup,/material-img-remove|material-img-restore|画像を外す/);
 ctx.mhead=name=>'<h2>'+name+'</h2>';
 ctx.openModal=m=>{ctx.S.modal=m};
 ctx.loadImgURL=async image=>image===id?'blob:local-preview':null;
 const trigger={isConnected:true};
 await ctx.openMaterialImage(r.id,id,trigger);
 let viewer=ctx.materialImageModalHTML(ctx.S.modal);
 assert.match(viewer,/<h2>a.png<\/h2><img src="blob:local-preview"/);
 assert.match(viewer,/画像を削除/);assert.doesNotMatch(viewer,/画像を選ぶ/);
 assert.equal(ctx.currentMaterialImage(r.id,id).r,r);
 assert.equal(ctx.currentMaterialImage(r.id,r.images[1].id),null);
 ctx.S.modal=null;
 await ctx.openMaterialImage(r.id,r.images[1].id,trigger);
 viewer=ctx.materialImageModalHTML(ctx.S.modal);
 assert.match(viewer,/この端末には画像がありません。/);assert.match(viewer,/画像を選ぶ/);assert.match(viewer,/画像を削除/);
 owner='other';assert.equal(ctx.currentMaterialImage(r.id,r.images[1].id),null);owner='owner';ctx.S.modal=null;

 const copy=ctx.backupWork(work),ids=[];ctx.backupImages(copy,ids);assert.deepEqual(ids,['i-person',r.images[0].id,r.images[1].id]);
 assert.deepEqual(JSON.parse(JSON.stringify(copy.refs[1])),legacy);assert.equal(copy.refs[0].images[0].name,'a.png');
 ctx.backupImages(copy,null,new Map(ids.map(v=>[v,v+'-new'])));assert.equal(copy.refs[0].images[0].id,id+'-new');assert.equal(r.images[0].id,id);
 switchOwner=true;await upload([files[1]]);assert.equal(r.images.length,2);assert.equal(writes.length,3);assert.equal(saved,1);
 locked=true;assert.equal(ctx.materialImageTarget('w-test','r-new','other'),null);
});

test('material editing delays only background sync locks and reads until editing ends; session cancellation remains enforced',async()=>{
 const src=html.slice(html.indexOf('let materialSyncWaiting=0;'),html.indexOf('function wire(v)'));
 const f=events(),{ctx,doc,win,tick}=f;
 const input={isConnected:true,readOnly:false,matches:s=>s==='.materials textarea[data-bind]'};
 const body={isConnected:true,matches:()=>false};
 const S={view:'work',tab:'materials'},s={valid:true},locks=[],reads=[],state=[];
 doc.activeElement=input;doc.visibilityState='visible';
 Object.assign(ctx,{S,AS:{valid:s=>{if(!s.valid)throw Error('session')},read:async(s,id)=>{reads.push(id);return {id}}},V:{lock:(fn,opt)=>{locks.push(opt);return fn()}},paintStatus:()=>state.push(true)});
 vm.runInContext(src,ctx);
 const turn=async(ms=0)=>{tick(ms);for(let i=0;i<10;i++)await Promise.resolve()};
 const p=ctx.syncVaultLock(s,()=>42,{allowSync:true});await turn();
 assert.equal(locks.length,0);
 doc.fire('focusout');doc.activeElement=input;await turn(40);assert.equal(locks.length,0);
 const q=ctx.readSyncAfterMaterial(s,'w-1');await turn();assert.equal(reads.length,0);
 doc.activeElement=body;doc.fire('focusout');await turn(40);
 assert.equal(await p,42);assert.equal((await q).id,'w-1');assert.equal(locks.length,1);assert.equal(locks[0].allowSync,true);
 doc.activeElement=input;const gone=ctx.syncVaultLock(s,()=>99);const rejected=assert.rejects(gone,/session/);
 s.valid=false;await turn(1000);await rejected;assert.equal(locks.length,1);
 s.valid=true;const hidden=ctx.syncVaultLock(s,()=>7);doc.visibilityState='hidden';doc.fire('visibilitychange');await turn(40);assert.equal(await hidden,7);
 doc.visibilityState='visible';S.tab='basic';assert.equal(await ctx.syncVaultLock(s,()=>8),8);
});
