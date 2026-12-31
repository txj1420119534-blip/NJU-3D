// Nonvisual counterpart of the desktop and touch checks. A minimal control
// tree handles selection. Trip, surface, guides and data are the real ones.
(function controls(){
  'use strict';
  const assert=require('node:assert/strict'),fs=require('node:fs');
  const {createHash}=require('node:crypto');
  const [specification,output]=process.argv.slice(1);
  const input=JSON.parse(fs.readFileSync(specification));
  Object.assign(meta,input.viewer);
  const {screened,review}=input;
  const none=()=>{};
  const drawing=()=>new Proxy({},{get:(o,k)=>k in o?o[k]:none});
  class Element{
    constructor(){this.firstChild={style:{}};this.style={};this.children=[];this.attrs={};}
    get value(){return this.current??this.children[0]?.value??'';}
    set value(n){this.current=String(n);}
    replaceChildren(...items){this.children=items;this.current=null;}
    setAttribute(k,v){this.attrs[k]=v;}
    add(el,i=this.children.length){this.children.splice(i,0,el);}
    append(...items){this.children.push(...items);}
    after(el){
      if(el.id)elements.set(el.id,el);
      if(el.children)for(const child of el.children)this.after(child);
    }
    cloneNode(){return new Element();}
    getContext(){return drawing();}
    focus(){}
  }
  const elements=new Map();
  const $=id=>{
    if(!elements.has(id))elements.set(id,new Element());
    return elements.get(id);
  };
  Object.assign($('routePreview'),{width:570,height:432});
  const document={createElement:()=>new Element()};
  class Option{
    constructor(title,id){this.textContent=title;this.value=String(id);}
  }
  const study={active:false,leave(){this.active=false;}};
  const keys=new Set(),pointers=new Map(),lifts={job:null,leaveScene:none,cars:[]};
  const renderer={soft:true},canvas=$('view'),baseMap={},mapBounds=[-940,630,-820,370];
  const number=id=>String(id).padStart(2,'0');
  let yaw=0,pitch=-.43,mode='orbit',selected=null,stick=[0,0],camera,notice='';
  const sync=()=>assert(camera.eye.every(Number.isFinite)&&[yaw,pitch].every(Number.isFinite));
  const stop=()=>guide.pause(),invalidate=none,setTitle=none,closePanel=none,toast=t=>notice=t;

  // The following classes close over this lexical scope in the test.
  /* INSERT_CLASSES */

  const guide=new LevelGuide(meta.guide,screened);
  const active=()=>guide.active&&guide.levelRun;
  assert(guide.levelChosen);
  guide.choose();
  assert.deepEqual([+guide.startLevel.value,+guide.endLevel.value],screened.default);
  assert(!guide.box.hidden&&$('walkEnds').hidden&&!$('routePreview').hidden);
  assert(!$('goWalk').disabled);
  const options=el=>el.children.map(o=>+o.value);
  assert.deepEqual(options(guide.startLevel),guide.unique);
  for(const a of guide.unique){
    guide.startLevel.value=a;guide.startLevel.onchange();
    const ends=screened.rows.filter(v=>v.a===a).map(v=>v.b);
    assert.deepEqual(options(guide.endLevel),ends);
    for(const b of ends){
      guide.endLevel.value=b;
      $('levelReverse').onclick();
      assert.deepEqual([+guide.startLevel.value,+guide.endLevel.value],[b,a]);
      $('levelReverse').onclick();
      assert.deepEqual([+guide.startLevel.value,+guide.endLevel.value],[a,b]);
    }
  }
  let refused=0;
  for(let a=1;a<=59;a++)for(let b=1;b<=59;b++){
    const ok=guide.checked.has(a*100+b);
    assert.equal(!!guide.verified(a,b),ok);
    if(ok)continue;
    followLevel('#level/'+number(a)+'/'+number(b));
    assert(!guide.active);refused++;
  }
  assert.equal(refused+guide.checked.size,59*59);
  const invalid=['#level/01/60','#level/00/01','#level/00/00','#level/8/07',
    '#level/01/03/43','#level/%32/07','#level/11/17?x=1','#level/09/03\n','#level/10/10'];
  for(const hash of invalid){followLevel(hash);assert(!guide.active);}
  const [a,b]=screened.default,key='#level/'+number(a)+'/'+number(b);
  for(const v of [[a,b+100],[a-1,b+100],[a+1,b-100],[String(a),b],[a,NaN],[a,Infinity]])
    assert(!guide.verified(...v));
  const partial=meta.marks.find(p=>!guide.unique.includes(p.id));
  if(partial){
    selected=partial;guide.choose();
    assert($('routeNote').textContent.includes('尚无'));
    assert($('goWalk').disabled&&$('levelReverse').disabled&&$('routePreview').hidden);
    assert(!guide.startLevel.value&&!guide.endLevel.value);
    guide.startLevel.value=a;guide.startLevel.onchange();
    assert(!$('goWalk').disabled&&!$('levelReverse').disabled);
    selected=null;
  }
  lifts.job={};
  guide.openLevel(a,b,true);assert(!guide.active);
  lifts.job=null;
  const originalFloor=surface.floor;
  let calls=0;
  surface.floor=function(...v){return ++calls===2?null:originalFloor.apply(this,v);};
  guide.openLevel(a,b);assert(!guide.active&&!surface.stepFree&&!guide.levelRun);
  surface.floor=originalFloor;
  study.active=true;
  followLevel(key);
  assert(active()&&!guide.running&&!study.active&&surface.stepFree);
  $('walkPlay').onclick();assert(guide.running);
  $('walkPlay').onclick();assert(!guide.running);
  $('walkEnd').onclick();assert(!guide.active&&!surface.stepFree);
  guide.startLevel.value=a;guide.destinations(b);
  $('goWalk').onclick();assert(active()&&guide.running);
  $('walkKind').value='';guide.preview();
  assert(guide.box.hidden&&$('goWalk').disabled&&!$('walkEnds').hidden);
  guide.open(8,9);assert(active());
  guide.release();guide.preview();assert(!$('goWalk').disabled);
  $('goWalk').onclick();assert(guide.active&&!guide.levelRun&&!surface.stepFree);
  guide.openLevel(a,b);assert(active()&&surface.stepFree);
  const indoor=meta.indoor.find(c=>!c.stairs&&c.building&&!c.events.length);
  assert(indoor);
  guide.indoor.start(indoor.key);assert(guide.indoor.active&&!guide.levelRun&&surface.stepFree);
  guide.openLevel(a,b);assert(active()&&!guide.indoor.active);
  guide.release();assert(!surface.stepFree);
  const snap=surface.snap,move=surface.move;
  surface.snap=()=>null;
  guide.openLevel(a,b);assert(!guide.active&&!surface.stepFree);
  surface.snap=snap;
  guide.openLevel(a,b,true);surface.move=p=>p;
  guide.advance(0);guide.advance(1200);surface.move=move;
  assert(!guide.active&&!surface.stepFree&&notice.includes('无法通过'));

  let count=0,strides=0;
  const results=[];
  for(const row of review.rows){
    const initial=!!(count%2);
    surface.stepFree=initial;
    followLevel('#level/'+number(row.a)+'/'+number(row.b));
    assert(active()&&surface.stepFree&&!guide.running);
    assert.deepEqual(guide.plan.ids,row.ids);
    assert.equal($('stepFree').attrs['aria-pressed'],'true');
    const trip=guide.trip,next=trip.next;
    const hash=createHash('sha256');
    let n=0,now=0;
    const sample=()=>hash.update((100*row.a+row.b)+' '+n+' '+trip.eye.join(' ')+'\n');
    sample();
    trip.next=function(){
      const ok=next.call(this);assert(ok&&surface.stepFree);
      n++;sample();
      return ok;
    };
    renderer.soft=count%3!==0;
    for(let j=0;j<count%4;j++)$('pace').onclick();
    $('walkPlay').onclick();
    while(guide.running){
      guide.advance(now);
      now+=renderer.soft?493:127;
      assert(now<4e6);
    }
    assert.equal(n,row.count);assert.equal(hash.digest('hex'),row.sha256);
    assert(trip.done&&!guide.active&&!guide.levelRun&&surface.stepFree===initial);
    assert.equal($('stepFree').attrs['aria-pressed'],String(initial));
    assert.equal(selected.id,row.b);
    assert(V.norm(V.sub(camera.eye,row.end))<.00001);
    strides+=n;count++;
    results.push([row.a,row.b,guide.multiple,renderer.soft,n]);
    if(count%20===0)console.log('checked control rows',count,strides);
  }
  assert(count===screened.rows.length&&count>0);
  const report={viewer:input.base,graph:review.graph,screened:input.proof,
    count,strides,refused,invalid:invalid.length,indoor:indoor.key,results};
  fs.writeFileSync(output,JSON.stringify(report,null,1)+'\n',{flag:'wx'});
  console.log('matches',count,'strides',strides,'refused',refused);
})();
