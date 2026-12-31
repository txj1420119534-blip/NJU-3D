// Complete DOM-event traversal of the study menu. Capture one additional
// Playwright selection on each building in both movement profiles.
// No fixed camera assignment or direct invocation of BuildingStudy.enter().
'use strict';
const targets=[
  ['nanyong',33,9,'ReportWing','Foyer'],
  ['tianshu',7,3,'GardenBridge','TianshuHall'],
  ['wenzheng',3,2,'WenzhengHall','二层长廊西端'],
  ['library',20,8,'LibraryLight','stacks/8'],
  ['canteen_17',5,2,'MealHall','MealUpper']
];

function traverse({key,free,focus}){
  const name=p=>p.ref||(p.lift?p.lift+'/'+p.storey:p.title);
  const change=(el,s)=>{
    el.value=String(s);
    if(el.value!==String(s))throw Error('Absent option '+s);
    el.dispatchEvent(new Event('change',{bubbles:true}));
  };
  const select=()=>{
    $('inspectAsset').click();
    if(!study.active)throw Error('failed to open study');
    if(study.asset.key!==key)change($('assetSelect'),key);
    if(study.view!=='plan')document.querySelector('[data-cut=plan]').click();
    if(!study.active||study.view!=='plan'||study.asset.key!==key||study.tilted)
      throw Error('wrong plan '+key);
    return study.asset;
  };
  const asset=select();
  if(surface.stepFree!==free)throw Error('profile');
  const index=[],found=[],available=[];
  for(const b of study.buttons){
    if(b.b.textContent==='屋顶')continue;
    b.b.click();
    const floor=b.b.textContent;
    const seen=Array.from($('studyLand').options).slice(1).map(o=>o.text);
    if(seen.length!==study.landings.length)throw Error('options');
    available.push({floor,seen,z:study.depth+asset.anchor[2]});
    for(const [i,p] of study.landings.entries()){
      const id=name(p);
      if(found.includes(id))throw Error('ambiguous '+id);
      found.push(id);
      index.push({floor,id,p,i,label:seen[i]});
    }
  }
  if(asset.landings.length!==index.length)throw Error(key+' hidden stops');
  const rows=[];
  const prep=t=>{
    const {floor,id,p,i}=t;
    const btn=study.buttons.find(b=>b.b.textContent===floor);
    btn.b.click();
    const menu=$('studyLand');
    if(menu.hidden||study.landings[i]!==p||name(p)!==id||menu.options[i+1].text!==t.label)
      throw Error('wrong stop '+id);
    return menu;
  };
  for(const [j,t] of index.entries()){
    if(j)select();
    const {floor,id,p,i,label}=t;
    const menu=prep(t);
    const option=menu.options[i+1].value;
    change(menu,option);
    const [x,y,z]=camera.eye;
    const src=surface.floor(x,y,z-EYE,.012,.012);
    if(study.active||mode!=='walk'||surface.stepFree!==free||!src||
       camera.eye[0]!==p.xyz[0]||camera.eye[1]!==p.xyz[1]||Math.abs(z-src.z-1.63)>.0001||
       p.target.some((v,h)=>v!==camera.target[h])||surface.blocked(x,y,src.z)||
       !($('title').textContent.includes(p.title))||lifts.job||renderer.gl.getError())
      throw Error('arrival '+id+' '+JSON.stringify([camera.eye,p.xyz,src]));
    // Each step starts at the same selected eye. Check a short outward
    // movement AND the return. A direction towards a wall can be blocked.
    const choices=[];
    for(let n=0;n<8;n++){
      const angle=n*Math.PI/4;
      const dx=.24*Math.cos(angle),dy=.24*Math.sin(angle);
      const a=surface.move(camera.eye,dx,dy);
      const b=surface.move(a,-dx,-dy);
      const hit=Math.hypot(x+dx-a[0],y+dy-a[1]);
      const back=Math.hypot(x-b[0],y-b[1],z-b[2]);
      choices.push({step:a,back:b,pass:hit<.0001&&back<.0001});
    }
    rows.push({id,floor,label,option,xyz:p.xyz,eye:camera.eye,target:camera.target,
               seat:src.key,height:src.z,adjust:src.z-p.xyz[2],choices,
               title:$('title').textContent,exits:choices.filter(v=>v.pass).length});
  }
  select();
  const t=index.find(t=>t.id===focus);
  if(!t)throw Error('no resting view '+focus);
  prep(t);
  return {free,key,focus,available,rows};
}

module.exports=async({page,mobile,log,sample,check})=>{
  const press=selector=>mobile?page.tap(selector):page.click(selector);
  log.landings=[];
  for(const free of [false,true]){
    if(free){
      await press('#help');await press('#stepFree');await press('#close');
    }
    for(const [key,n,levels,ordinary,wide] of targets){
      const focus=free?wide:ordinary;
      const group=await page.evaluate(traverse,{key,free,focus});
      log.landings.push(group);
      check(group.rows.length===n&&group.available.length===levels,key+' floors');
      const row=group.rows.find(t=>t.id===focus);
      const pick=await page.selectOption('#studyLand',row.option);
      check(pick[0]===row.option,key+' option');
      const capture=key+(free?'_wide':'_default');
      const shot=await sample(capture);
      group.capture=capture;
      check(shot.mode==='walk'&&shot.title===row.title&&
            shot.eye.every((v,i)=>v===row.eye[i]),key+' eye');
      console.log(key,free,n,'largest correction',Math.max(...group.rows.map(v=>Math.abs(v.adjust))),
                  'trapped',group.rows.filter(v=>!v.exits).map(v=>v.id));
    }
  }
  check(log.landings.every(g=>g.rows.every(v=>v.exits)),'trapped stops');
};
