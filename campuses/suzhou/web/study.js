// The study is a separate, orthographic camera. Leaving it restores the
// original campus camera, minimap, step-free setting and lift state.
class BuildingStudy{
  constructor(){
    this.active=false;
    this.frame=$('studyFrame');
    this.select=$('assetSelect');
    this.slider=$('cutDepth');
    this.tabs=[...document.querySelectorAll('[data-cut]')];
    this.drag=new Map();
    this.quick=$('studyQuick');
    this.painter=null;
    this.landing=$('studyLand');
    this.landing.onchange=()=>this.enter(this.landings[+this.landing.value]);
    this.pins=$('studyPins');
    this.prism=$('studyPrism');
    this.prism.onclick=()=>this.oblique(!this.tilted);
    const labels=['校图建筑与场地','附属构筑物','单栋'];
    const options=labels.map(t=>{
      const group=document.createElement('optgroup');group.label=t;this.select.add(group);return group;
    });
    for(const a of meta.studies){
      const title=(a.id?number(a.id)+'  ':'')+a.title;
      options[a.unit?2:a.id?0:1].append(new Option(title,a.key));
    }
    this.select.onchange=()=>this.choose(this.select.value);
    this.tabs.forEach(b=>b.onclick=()=>this.mode(b.dataset.cut));
    this.slider.oninput=()=>this.change(+this.slider.value);
    $('inspectAsset').onclick=()=>this.open();
    $('exitStudy').onclick=()=>this.leave();
    $('studyFit').onclick=()=>this.fit();
    $('studyOut').onclick=()=>this.zoom(.73);
    $('studyIn').onclick=()=>this.zoom(1/.73);
    $('studyWalk').onclick=()=>this.walk();
    this.gestures();
  }
  open(linkedKey=null,plane='iso'){
    if(lifts.job){toast('电梯到站后可打开剖切');return;}
    this.previous=document.activeElement;
    closePanel();stop();keys.clear();stick=[0,0];pointers.clear();
    try{
      if(!this.painter)this.painter=new PlateRenderer(renderer);
      this.active=true;canvas.tabIndex=-1;
      $('ui').hidden=true;$('study').hidden=false;
      this.frame.focus({preventScroll:true});
      if(linkedKey){
        this.view=plane;
        this.choose(linkedKey);
        return;
      }
      const ref=selected&&meta.studies.find(p=>p.key===selected.study);
      if(this.asset&&(!ref||this.asset===ref)){
        this.painter.prepare(this.asset);
        this.walkLabel();
        invalidate(false);
      }else this.choose(ref?.key||'nanyong');
      if(ref&&selected.relation!=='primary'){
        const title=selected.relation==='nearby'?'属整校地景，邻近分栋为':'所在的分栋为';
        this.hint(selected.name+title+ref.title);
      }
    }catch(e){this.fail(e);}
  }
  fail(error){
    console.error(error);
    if(this.active)this.leave();
    toast('无法显示剖面，请检查 WebGL 2 支持与显存。');
  }
  leave(){
    this.active=false;this.drag.clear();canvas.tabIndex=0;
    clearTimeout(this.warning);$('studyWarning').hidden=true;
    this.painter.release();
    this.painter.releaseTarget();
    const gl=renderer.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindVertexArray(null);
    gl.disable(gl.SCISSOR_TEST);
    gl.depthMask(true);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);
    $('study').hidden=true;$('ui').hidden=false;
    if(this.previous?.isConnected)this.previous.focus({preventScroll:true});
    invalidate(false);
  }
  walkMark(){
    const a=this.asset;
    if(selected&&selected.study===a.key)return selected;
    return meta.marks.find(x=>x.id===a.id);
  }
  walkLabel(){
    const mark=this.walkMark();
    $('studyWalk').textContent=mark?number(mark.id)+' 步行':'查看原位';
    $('studyWalk').title=mark?'进入'+mark.name+'的步行起点':'在整校中查看该建筑';
  }
  walk(){
    const a=this.asset,mark=this.walkMark();this.leave();
    if(mark)setCamera(mark.walk);
    else jumpAt(a.anchor[0],a.anchor[1],a.title,69,a.anchor[2]+2);
    canvas.focus({preventScroll:true});
  }
  probe(point){
    const [x,y,z]=point.xyz;
    const site=surface.floor(x,y,z,.22,.18);
    if(!site||surface.blocked(x,y,site.z))return null;
    const eye=[x,y,site.z+EYE];
    if(point.lift){
      const q=lifts.nearby(eye);
      if(!q?.outside||q.car.spec.key!==point.lift||
         q.car.spec.labels[q.floor]!==point.storey)return null;
    }
    return {eye,site};
  }
  hint(text){
    $('studyWarning').textContent=text;
    $('studyWarning').hidden=false;
    clearTimeout(this.warning);
    this.warning=setTimeout(()=>$('studyWarning').hidden=true,4100);
  }
  enter(point){
    if(!point)return;
    this.landing.selectedIndex=0;
    const ok=this.probe(point);
    if(!ok){
      this.hint('此处净空不足，请选另一处步行点');
      return;
    }
    this.leave();guide?.release();lifts.leaveScene();
    const src=point.ref?meta.cameras[point.ref]:null;
    camera={eye:ok.eye,target:[...point.target],lens:src?.lens||21};
    selected=null;mode='walk';orient();
    const name=point.title.startsWith(this.asset.title)?point.title:this.asset.title+' · '+point.title;
    setTitle(name+(point.lift?' '+point.storey+' 层电梯厅':''));
    canvas.focus({preventScroll:true});invalidate(false);
  }
  stops(){
    $('studyWarning').hidden=true;
    this.pins.replaceChildren();this.landing.replaceChildren();
    this.landings=this.view==='plan'&&!this.tilted?(this.asset.landings||[]).filter(k=>
      Math.abs(k.local[2]+1.43-this.depth)<.23):[];
    this.landing.hidden=!this.landings.length;
    this.pinButtons=[];
    if(this.landing.hidden)return;
    const start=new Option('步行点 · '+this.landings.length+' 处','');
    this.landing.add(start);start.disabled=true;start.selected=true;
    this.landings.forEach((v,i)=>{
      const txt=v.title+(v.lift?' · '+v.storey+' 层电梯厅':'');
      this.landing.add(new Option(txt,i));
      const pin=document.createElement('button');
      pin.type='button';pin.title=txt;pin.setAttribute('aria-label','步行 · '+txt);
      if(v.lift)pin.className='lift';
      pin.innerHTML='<svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" '+
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+(v.lift?
        '<path d="M6 16V3m-4 4 4-4 4 4m4-3v13m-4-4 4 4 4-4"/>':
        '<path d="M1.5 10Q10 -2.5 18.5 10Q10 22.5 1.5 10Z"/><circle cx="10" cy="10" r="2.6"/>')+'</svg>';
      pin.onclick=()=>this.enter(v);
      this.pins.append(pin);this.pinButtons.push(pin);
    });
  }
  positionPins(frame){
    const occupied=[this.landing.getBoundingClientRect(),this.prism.getBoundingClientRect()];
    const buttons=this.pinButtons||[];
    const scale=frame.width<500?17:15;
    for(let i=0;i<buttons.length;i++){
      const b=buttons[i],p=this.landings[i];
      const [x,y]=this.basis.screen(p.local);
      const hidden=x<frame.left+scale||y<frame.top+scale||
        x>frame.right-scale||y>frame.bottom-scale||
        occupied.some(t=>x>=t.left-scale&&x<=t.right+scale&&y>=t.top-scale&&y<=t.bottom+scale);
      b.hidden=hidden;
      if(!hidden){
        b.style.left=(x-frame.left)+'px';b.style.top=(y-frame.top)+'px';
        occupied.push({left:x-scale,right:x+scale,top:y-scale,bottom:y+scale});
      }
    }
  }
  choose(key){
    const a=meta.studies.find(p=>p.key===key);
    if(!a)throw Error('无对应的单体');
    this.asset=a;this.select.value=key;
    this.painter.prepare(a);
    this.walkLabel();
    this.mode(this.view||'iso');
  }
  fit(region=null){
    this.region=region;
    this.pan=[0,0];this.scale=1;invalidate(false);
  }
  oblique(active){
    this.tilted=active;
    this.prism.setAttribute('aria-pressed',String(active));
    this.prism.textContent=active?'还原剖面':'立体剖切';
    this.az=this.index===0?-Math.PI/2:0;
    this.tilt=this.index===2?Math.PI/2:0;
    if(active){
      this.az+=this.index===0?.46:.57;
      this.tilt=this.index===2?.83:.42;
    }
    this.stops();
    this.fit();
  }
  zoom(factor,x,y){
    if(x===undefined||y===undefined){
      const box=this.frame.getBoundingClientRect();
      x=(box.left+box.right)/2;y=(box.top+box.bottom)/2;
    }
    const next=clamp(this.scale*factor,.57,32);
    const p=this.basis;
    if(p&&p.asset===this.asset&&p.view===this.view){
      const ctr=[p.cx-this.pan[0],p.cy-this.pan[1]];
      this.pan=this.pan.map((v,i)=>v+([x,y][i]-ctr[i]-v)*(1-next/this.scale));
    }
    this.scale=next;invalidate(false);
  }
  mode(view){
    this.view=view;
    this.tilted=false;this.prism.setAttribute('aria-pressed','false');
    this.prism.textContent='立体剖切';
    this.stops();this.quick.classList.remove('many');
    this.tabs.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.cut===view)));
    this.quick.replaceChildren();this.buttons=[];
    const {bounds:[lo,hi],forward,levels}=this.asset;
    const isPlan=view==='plan',isCross=view==='cross',isLong=view==='long';
    this.index=isPlan?2:isCross?1:isLong?0:-1;
    this.az=isLong?-Math.PI/2:isPlan||isCross?0:.64;
    this.tilt=isPlan?Math.PI/2:view==='iso'?.59:0;
    const front=Math.atan2(forward[0],-forward[1]);
    const option=(name,n,action)=>{
      const b=document.createElement('button');b.textContent=name;
      b.onclick=action||(()=>this.change(n,name));
      this.quick.append(b);this.buttons.push({b,n});
    };
    $('sliceSlider').hidden=this.index<0;
    this.prism.hidden=this.index<0;
    if(this.index<0){
      const elevation=view==='face';
      const names=elevation?['正面','右侧','背面','左侧']:['东南','东北','西北','西南'];
      names.forEach((t,j)=>option(t,j,()=>{
        this.quadrant=j;
        this.az=(elevation?front:.64)+j*Math.PI/2;
        this.buttons.forEach((v,i)=>v.b.setAttribute('aria-pressed',String(j===i)));
        this.fit();
      }));
      this.plane=[0,0,0,-1];
      this.buttons[0].b.click();
    }else{
      const i=this.index;
      $('sliceLabel').textContent=['局部 X','局部 Y','标高 Z'][i];
      this.slider.min=Math.floor(lo[i]*20)/20;
      this.slider.max=Math.ceil(hi[i]*20)/20;
      let depth=(hi[i]+lo[i])*.5;
      if(levels&&(isPlan||this.asset.key==='nanyong')){
        if(isPlan){
          for(const [name,z] of this.asset.below||[])option(name,z+1.43);
          levels.forEach((z,i)=>option((i+1)+' 层',z+1.43));
          option('屋顶',+this.slider.max);
          depth=levels[0]+1.43;
        }else if(isCross){
          for(const [label,n] of [['北门',-9.3],['北桥',-40.94],['中院',-85],['南桥',-112.1],['报告厅',-135.7]])
            option(label,n);
          depth=-85;
        }else{
          for(const [label,n] of [['西院',-40],['山脊',.15],['光廊',6.2],['东院',28]])
            option(label,n);
          depth=.15;
        }
      }else{
        const span=hi[i]-lo[i];
        [1,2,3].forEach(n=>option(Math.round(n*25)+'%',lo[i]+span*n/4));
        option('完整',isPlan?+this.slider.max:+this.slider.min);
      }
      this.change(depth);
      this.quick.classList.toggle('many',this.buttons.length>=8);
    }
    this.fit();
  }
  change(n,name){
    const i=this.index;
    const v=clamp(n,+this.slider.min,+this.slider.max);
    this.depth=v;
    this.slider.value=v;
    this.plane=[0,0,0,0];this.plane[i]=i===2?1:-1;
    this.plane[3]=-this.plane[i]*v;
    const actual=i===2?v+this.asset.anchor[2]:v;
    if(name){
      const zone=i===2&&!this.tilted&&this.asset.windows?.[name];
      if(zone||this.region)this.fit(zone||null);
    }
    $('cutMetres').textContent=(actual>0?'+':'')+actual.toFixed(2)+' m';
    this.buttons.forEach(t=>t.b.setAttribute('aria-pressed',String(Math.abs(v-t.n)<.026)));
    this.stops();
    invalidate(false);
  }
  gestures(){
    const area=this.frame;
    area.oncontextmenu=e=>e.preventDefault();
    area.onwheel=e=>{
      e.preventDefault();
      this.zoom(Math.exp(clamp(-e.deltaY*.00134,-.49,.49)),e.clientX,e.clientY);
    };
    area.ondblclick=e=>{if(e.target===area)this.fit();};
    area.onpointerdown=e=>{
      if(e.target!==area)return;
      area.setPointerCapture(e.pointerId);
      this.drag.set(e.pointerId,[e.clientX,e.clientY]);
    };
    area.onpointermove=e=>{
      const old=this.drag.get(e.pointerId);if(!old)return;
      const p=[e.clientX,e.clientY];
      this.drag.set(e.pointerId,p);
      if(this.drag.size===2){
        const q=[...this.drag].find(([id])=>id!==e.pointerId)[1];
        const gap=u=>Math.max(9,Math.hypot(u[0]-q[0],u[1]-q[1]));
        this.zoom(gap(p)/gap(old),(q[0]+p[0])*.5,(q[1]+p[1])*.5);
      }else if(this.drag.size===1){
        if((this.view==='iso'||this.tilted)&&!e.shiftKey&&!(e.buttons&2)){
          this.az+=(p[0]-old[0])*.0081;
          this.tilt=clamp(this.tilt+(p[1]-old[1])*.0077,-.78,1.55);
          if(!this.tilted)for(const t of this.buttons)t.b.setAttribute('aria-pressed','false');
        }else this.pan=this.pan.map((v,i)=>v+p[i]-old[i]);
        invalidate(false);
      }
    };
    area.onpointercancel=area.onpointerup=area.onlostpointercapture=e=>this.drag.delete(e.pointerId);
  }
  key(e){
    if(e.ctrlKey||e.metaKey||e.altKey)return;
    if(e.code==='Escape'||(e.code==='KeyC'&&e.target.tagName!=='SELECT')){
      if(!e.repeat)this.leave();
      e.preventDefault();return;
    }
    if(['SELECT','INPUT'].includes(e.target.tagName))return;
    if(e.code==='Home')this.fit();
    else if(e.code==='Equal'||e.code==='Minus')this.zoom(e.code==='Equal'?1.23:.813);
    else if(e.code.startsWith('Arrow')){
      const delta={ArrowUp:[0,-36],ArrowDown:[0,36],ArrowLeft:[-36,0],ArrowRight:[36,0]}[e.code];
      this.pan=this.pan.map((v,i)=>v+delta[i]);invalidate(false);
    }else return;
    e.preventDefault();
  }
  diagram(frame,basis){
    const overlay=$('measure'),w=overlay.clientWidth,h=overlay.clientHeight;
    const density=Math.min(2,devicePixelRatio||1);
    overlay.width=Math.round(w*density);overlay.height=Math.round(h*density);
    const c=overlay.getContext('2d');
    c.scale(density,density);
    const {screen,pixel}=basis;
    const [a,b]=this.asset.bounds;
    const maxPixels=w<660?62:99;
    const step=Math.pow(10,Math.floor(Math.log10(pixel*maxPixels)));
    const m=[1,2,5].reverse().map(f=>f*step).find(t=>t/pixel<=maxPixels)||step;
    const bar=$('studyScale');
    bar.style.width=(m/pixel)+'px';
    bar.textContent=Number(m.toPrecision(2))+' m';
    c.save();
    c.beginPath();c.rect(frame.left,frame.top,frame.width,frame.height);c.clip();
    for(const x of [frame.left+8,frame.right-8]){
      for(const y of [frame.top+14,frame.bottom-14]){
        c.beginPath();c.moveTo(x-5,y);c.lineTo(x+5,y);c.moveTo(x,y-5);c.lineTo(x,y+5);
        c.strokeStyle='#716c615c';c.lineWidth=1;c.stroke();
      }
    }
    const font=(w<600?11:13)+'px "Noto Sans CJK SC",sans-serif';
    c.textAlign='center';c.textBaseline='middle';c.font='500 '+font;
    const labels=[];
    const label=(text,x,y)=>{
      const tw=c.measureText(text).width*.5+6;
      if(x-tw<frame.left||x+tw>frame.right||y<frame.top+10||y>frame.bottom-10)return;
      if(labels.some(t=>Math.abs(t.y-y)<21&&Math.abs(t.x-x)<t.w+tw+3))return;
      labels.push({x,y,w:tw});
      c.fillStyle='#fffefaef';c.beginPath();c.roundRect(x-tw,y-10,tw*2,20,4);c.fill();
      c.fillStyle='#732136';c.fillText(text,x,y);
    };
    if(this.tilted){c.restore();return;}
    if(this.view==='plan'){
      if(this.asset.courts&&this.depth>0&&this.depth<=9.51){
        for(const [t,x,y] of this.asset.courts)label(t,...screen([x,y,0]));
      }
      // Grid north in the building's local plan. Labels X and Y below
      // always refer to these local axes, not to geographic east and north.
      const yaw=this.asset.anchor[3];
      c.save();c.translate(frame.right-27,frame.top+50);
      c.rotate(yaw);c.beginPath();c.moveTo(0,-16);c.lineTo(-6,9);c.lineTo(0,6);c.lineTo(6,9);c.closePath();
      c.fillStyle='#772638';c.fill();c.restore();
      label('北',frame.right-27,frame.top+24);
    }else if(this.index>=0){
      const levels=this.asset.levels?[...this.asset.levels,this.asset.ridgeTop??b[2],
        ...(this.asset.below||[]).map(q=>q[1])]:[a[2],b[2]];
      const edge=this.index===0?[0,b[1],0]:[a[0],0,0];
      const anchor=Math.min(frame.right-40,Math.max(frame.left+35,screen(edge)[0]-27));
      for(const z of levels){
        const y=screen([0,0,z])[1];
        if(y<frame.top+5||y>frame.bottom-5)continue;
        c.beginPath();c.moveTo(anchor+26,y);c.lineTo(frame.right-8,y);
        c.setLineDash([6,5]);c.strokeStyle='#69233150';c.lineWidth=.75;c.stroke();c.setLineDash([]);
        label((z+this.asset.anchor[2]).toFixed(2),anchor,y);
      }
    }
    c.restore();
  }
  draw(){
    const a=this.asset;
    const info={iso:'拖动旋转 · 滚轮或双指缩放',plan:'俯视 · 格网北见箭头',
        cross:'沿局部 +Y 看 · 右侧为 +X',long:'沿局部 +X 看 · 右侧为 −Y',
        face:'立面方向按单体展示轴'}[this.view];
    $('studyNote').textContent=this.tilted?'拖动旋转 · 保留剖切位置':info;
    const frame=this.frame.getBoundingClientRect();
    if(frame.width<2||frame.height<2)return;
    this.basis=plateBasis(a,this,frame,canvas.clientWidth,canvas.clientHeight);
    this.basis.asset=a;this.basis.view=this.view;
    this.painter.draw(this.basis,this.plane);
    this.diagram(frame,this.basis);
    this.positionPins(frame);
  }
}
