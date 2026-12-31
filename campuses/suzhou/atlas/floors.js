'use strict';
// A small offline floor reader. Plan ink, metre totals and measured heights
// come from the same assembly, even without starting WebGL.
class FloorReader{
  constructor(data,onChange){
    this.items=data.indoor;
    this.courts=data.courts;
    this.paths=data.paths;
    this.sections=new IndoorSections(data.cutmap);
    this.change=onChange;
    this.index=this.items.findIndex(p=>p.key==='courts');
    this.stage=0;
    this.zoom=1;
    const $=id=>document.getElementById(id);
    this.$=$;
    this.canvas=$('levelPlan');
    const picker=$('itineraryChoice');
    this.courtButtons=this.courts.map((spot,i)=>{
      const button=document.createElement('button');
      button.textContent=(i+1)+'　'+spot.label;
      button.onclick=()=>{
        $('legPosition').value=1000*spot.at/this.at.at(-1);
        this.draw();
      };
      $('courtStops').append(button);
      return button;
    });
    for(const spec of this.items)picker.append(new Option(spec.title,spec.key));
    picker.onchange=()=>{
      this.choose(picker.value);
      this.show();this.change();
    };
    $('stageBack').onclick=()=>this.shift(-1);
    $('stageForward').onclick=()=>this.shift(1);
    $('legPosition').oninput=()=>this.draw();
    $('stairPosition').oninput=()=>this.follow(+$('stairPosition').value/10000);
    this.reflow=new ResizeObserver(()=>{
      if(this.item.stairs&&this.legs&&$('stairChart').clientWidth)this.draw();
    });
    this.reflow.observe($('stairChart'));
    $('levelPlus').onclick=()=>this.magnify(1.75);
    $('levelMinus').onclick=()=>this.magnify(1/1.75);
    $('levelReset').onclick=()=>{this.zoom=1;this.draw();};
    this.canvas.addEventListener('click',e=>this.locate(e));
  }
  get item(){return this.items[this.index];}
  get levels(){return this.paths[this.item.key].sections;}
  get address(){return 'inside/'+this.item.key+'/'+(this.stage+1);}
  choose(key,n=1){
    const index=this.items.findIndex(t=>t.key===key);
    if(index<0)return false;
    this.index=index;
    const count=this.levels?.length??(this.item.events.length+1);
    this.stage=Number.isInteger(n)&&n>=1&&n<=count?n-1:0;
    return true;
  }
  link(button,key,enter){
    const match={nanyong:'courts',library:'reading',canteen_17:'canteen',
      tianshu:'folds',wenzheng:'return'}[key];
    button.hidden=!this.items.some(t=>t.key===match);
    if(button.hidden)return;
    button.textContent='查看跨层行程 →';
    button.onclick=()=>{this.choose(match);enter();};
  }
  show(){
    const $=this.$,t=this.item;
    $('itineraryChoice').value=t.key;
    const climbing=!!t.stairs;
    const mode=climbing?'楼梯行程':'无台阶行程';
    const tail=climbing?'楼梯换层 '+(this.levels.length-1)+' 次':
               this.levels?'同层步行':'乘梯 '+t.events.length+' 次';
    $('levelKicker').textContent=mode+'　/　'+Math.round(t.metres).toLocaleString('zh-CN')+' 米　·　'+tail;
    $('stageHeading').textContent=climbing?'楼梯与平层步行':this.levels?'同层步行':'乘梯与平层步行';
    $('stageLegend').textContent=climbing?'金色为楼梯切换底图处。上下楼按就近层分段。':
                                 this.levels?'':'金色为乘梯位置。';
    $('stairProfile').hidden=!climbing;
    if(climbing){
      const slices=this.sections.doc.buildings[t.building];
      this.flights=slices.filter(s=>this.levels.some(l=>l.label===s.label));
      const z0=this.flights[0].z,z1=this.flights.at(-1).z;
      this.rise=z=>.87-.74*(z-z0)/(z1-z0);
      $('stairScale').replaceChildren();
      for(const floor of this.flights){
        const name=document.createElement('span');
        name.style.top=100*this.rise(floor.z)+'%';
        name.textContent=floor.label;
        $('stairScale').append(name);
      }
      $('stairLength').textContent='全程 '+t.metres.toFixed(1)+' m';
    }
    $('levelHeading').textContent=t.title;
    $('indoorDescription').textContent=t.description;
    $('walkInside').href='Suzhou.html#indoor/'+t.key;
    $('cutInside').href='Suzhou.html#asset/'+this.sections.key(t)+'/plan';
    // Keep every tested foot position on a winding stair. Adjacent
    // segments share the first point on the new floor's side of mid-rise.
    const track=this.paths[t.key].trace;
    this.legs=this.levels?this.levels.map(({first,last})=>
      track.slice(first,last+1).map(p=>p.slice(1,3))):IndoorSections.legs(t);
    const list=$('stages');
    list.replaceChildren();
    this.buttons=this.legs.map((line,i)=>{
      const b=document.createElement('button');
      b.className='stage';
      const n=document.createElement('span');
      n.textContent=String(i+1).padStart(2,'0');
      const name=document.createElement('strong');
      const incoming=t.events[i-1];
      const label=this.levels?.[i].label??this.sections.nearest(t,incoming?incoming.z:t.start).label;
      const direction=i&&climbing?(t.levels[i]>t.levels[i-1]?'上行至 ':'下行至 '):'';
      name.textContent=incoming?incoming.label+'  →  '+label:
                       direction?direction+label:'从 '+label+' 出发';
      const dist=document.createElement('small');
      const [a,v]=this.span(i);
      dist.textContent=(v-a).toFixed(1)+' m';
      b.append(n,name,dist);
      b.onclick=()=>{this.setStage(i);this.change();};
      list.append(b);
      return b;
    });
    this.setStage(this.stage);
  }
  span(i){
    const t=this.item;
    if(this.levels){
      const {first,last}=this.levels[i],track=this.paths[t.key].trace;
      return [track[first][0],track[last][0]];
    }
    return [i===0?0:t.events[i-1].at,i<t.events.length?t.events[i].at:t.metres];
  }
  shift(n){
    const limit=this.legs.length;
    this.setStage((this.stage+n+limit)%limit);
    this.change();
  }
  setStage(index){
    const $=this.$,t=this.item;
    this.stage=index;
    this.zoom=1;
    const row=this.legs[index];
    this.at=[0];
    for(let j=1;j<row.length;j++){
      const p=row[j-1],q=row[j];
      this.at.push(this.at.at(-1)+Math.hypot(q[0]-p[0],q[1]-p[1]));
    }
    const [start,end]=this.span(index);
    if(Math.abs(this.at.at(-1)-(end-start))>.001)throw Error('室内分段与实测不符');
    const next=t.events[index];
    const action=next?'走向'+next.label+'电梯':'走到终点';
    $('stageTitle').textContent='第 '+(index+1)+' 段　'+action;
    $('partDistance').textContent=(end-start).toFixed(1)+' m';
    $('legPosition').value=0;
    $('courtNav').hidden=t.key!=='courts'||index!==0;
    this.buttons.forEach((b,i)=>{
      if(i===index)b.setAttribute('aria-current','step');
      else b.removeAttribute('aria-current');
    });
    const list=$('stages'),b=this.buttons[index];
    const d=b.getBoundingClientRect(),v=list.getBoundingClientRect();
    if(d.bottom>v.bottom||d.top<v.top)list.scrollTop+=d.top-v.top-8;
    this.draw();
  }
  follow(fraction){
    const track=this.paths[this.item.key].trace;
    const at=track.at(-1)[0]*fraction;
    const leg=this.levels.findLastIndex(s=>track[s.first][0]<=at);
    if(leg!==this.stage){
      this.setStage(leg);
      this.change();
    }
    const [a,b]=this.span(leg);
    this.$('legPosition').value=1000*(at-a)/(b-a);
    this.draw();
  }
  profile(distance,z){
    const $=this.$,t=this.item,path=this.paths[t.key].trace;
    const total=path.at(-1)[0],fraction=distance/total;
    const [a,b]=this.span(this.stage);
    const delta=this.height(Math.min(b,distance+.37))-this.height(Math.max(a,distance-.37));
    const motion=delta>.07?'上楼':delta<-.07?'下楼':'平层';
    $('stageTitle').textContent='第 '+(this.stage+1)+' 段　'+motion;
    const next=t.levels[this.stage+1];
    $('stairReadout').textContent=distance.toFixed(1)+' m　·　'+(next?'下一层面 '+next+'F':'末段');
    $('stairPosition').value=10000*fraction;
    $('stairPosition').setAttribute('aria-valuetext',distance.toFixed(1)+' 米，标高 '+
                                   z.toFixed(2)+' 米，'+motion);
    const graph=$('stairPlot'),ctx=graph.getContext('2d');
    const width=graph.clientWidth,height=graph.clientHeight;
    if(!width||!height)return;
    const ratio=Math.min(3,window.devicePixelRatio||1);
    graph.width=Math.round(width*ratio);graph.height=Math.round(height*ratio);
    ctx.scale(ratio,ratio);
    const u=s=>8+(width-16)*s/total,v=z=>height*this.rise(z);
    ctx.fillStyle='#f1e7e5';
    ctx.fillRect(u(a),0,u(b)-u(a),height);
    for(const floor of this.flights){
      ctx.fillStyle='#c2cecb';
      ctx.fillRect(0,v(floor.z),width,1);
    }
    ctx.lineWidth=2.5;ctx.lineJoin='round';ctx.strokeStyle='#0b6c60';
    ctx.beginPath();
    for(const p of path)ctx.lineTo(u(p[0]),v(p[3]));
    ctx.stroke();
    ctx.strokeStyle='#87324c';
    ctx.save();ctx.beginPath();ctx.rect(0,0,u(distance),height);ctx.clip();
    ctx.beginPath();
    for(const p of path)ctx.lineTo(u(p[0]),v(p[3]));
    ctx.stroke();ctx.restore();
    const dot=(s,h,r,ink)=>{
      ctx.beginPath();ctx.arc(u(s),v(h),r,0,2*Math.PI);
      ctx.fillStyle=ink;ctx.fill();ctx.strokeStyle='#fff';ctx.lineWidth=1.5;ctx.stroke();
    };
    for(const {first} of this.levels.slice(1))dot(path[first][0],path[first][3],4,'#b17828');
    ctx.fillStyle='#87324c';ctx.fillRect(u(distance)-.6,0,1.2,height);
    dot(distance,z,6,'#821839');
  }
  point(s){
    const line=this.legs[this.stage];
    const i=Math.max(1,this.at.findIndex(q=>q>=s-.000001));
    const k=Math.max(0,Math.min(1,(s-this.at[i-1])/(this.at[i]-this.at[i-1]||1)));
    return line[i-1].map((v,j)=>v+(line[i][j]-v)*k);
  }
  height(distance){
    const t=this.item;
    const m=this.paths[t.key];
    const [a,b]=this.span(this.stage);
    if(this.levels){
      const {first,last}=this.levels[this.stage];
      if(distance<=a)return m.trace[first][3];
      if(distance>=b)return m.trace[last][3];
    }
    // A ride has zero plan length. Resolve the height on the requested
    // side of the lift without interpolating from one floor to another.
    if(!this.levels&&distance-a<.0005)return this.stage?m.stops[this.stage-1].end:m.trace[0][3];
    if(!this.levels&&b-distance<.0005)return this.stage<m.stops.length?m.stops[this.stage].start:m.trace.at(-1)[3];
    const later=m.trace.findIndex(p=>p[0]>=distance);
    const l=m.trace[later-1],r=m.trace[later];
    if(!l||!r)return m.trace.at(-1)[3];
    if(Math.abs(r[3]-l[3])>1&&this.stage&&l[0]<a+.001)return r[3];
    return l[3]+(r[3]-l[3])*(distance-l[0])/(r[0]-l[0]||1);
  }
  locate(event){
    // Snap the marker to the nearest *tested segment*, never across a wall.
    const c=this.canvas,rect=c.getBoundingClientRect();
    const scale=Math.min(rect.width/c.width,rect.height/c.height);
    const X=(event.clientX-rect.left-rect.width/2)/scale+c.width/2;
    const Y=(event.clientY-rect.top-rect.height/2)/scale+c.height/2;
    if(this.markers){
      for(const [i,[x,y]] of this.markers.entries()){
        if(Math.hypot(X-x,Y-y)<Math.max(24,9/scale)){
          this.courtButtons[i].click();
          return;
        }
      }
    }
    const {u,v}=this.view;
    const line=this.legs[this.stage];
    let best=Infinity,progress=0;
    for(let i=1;i<line.length;i++){
      const x=u(line[i-1][0]),y=v(line[i-1][1]),dx=u(line[i][0])-x,dy=v(line[i][1])-y;
      const f=Math.min(1,Math.max(0,((X-x)*dx+(Y-y)*dy)/(dx*dx+dy*dy||1)));
      const d=Math.hypot(X-x-f*dx,Y-y-f*dy);
      if(d<best){
        best=d;progress=this.at[i-1]+f*(this.at[i]-this.at[i-1]);
      }
    }
    if(best>30/scale)return;
    this.$('legPosition').value=1000*progress/this.at.at(-1);
    this.draw();
  }
  magnify(factor){
    this.zoom=Math.max(1,Math.min(12,this.zoom*factor));
    if(this.zoom<1.001)this.zoom=1;
    this.draw();
  }
  draw(){
    const $=this.$,t=this.item,line=this.legs[this.stage],c=this.canvas.getContext('2d');
    const W=this.canvas.width,H=this.canvas.height;
    const s=+$('legPosition').value*.001*this.at.at(-1);
    const [x,y]=this.point(s);
    const distance=s+this.span(this.stage)[0];
    const z=this.height(distance);
    if(t.stairs)this.profile(distance,z);
    const layer=this.levels?this.sections.doc.buildings[t.building]
      .find(q=>q.label===this.levels[this.stage].label):this.sections.nearest(t,z);
    this.canvas.dataset.slice=layer.label;
    $('floorBadge').textContent=layer.label+' · 层面 '+layer.z.toFixed(2)+' m';
    $('levelOutput').textContent='本段 '+s.toFixed(1)+' m　·　标高 '+z.toFixed(2)+' m';
    $('levelPlus').disabled=this.zoom>=12;
    $('levelMinus').disabled=$('levelReset').disabled=this.zoom===1;
    const xs=line.map(p=>p[0]),ys=line.map(p=>p[1]);
    const left=Math.min(...xs),right=Math.max(...xs),bottom=Math.min(...ys),top=Math.max(...ys);
    const k=this.zoom*Math.min((W-200)/Math.max(14,right-left),(H-260)/Math.max(10,top-bottom));
    const ox=this.zoom>1?x:(left+right)/2,oy=this.zoom>1?y:(top+bottom)/2;
    const u=q=>W/2+(q-ox)*k,v=q=>H/2-21-(q-oy)*k;
    this.view={u,v};
    c.save();
    c.fillStyle='#e9efe7';c.fillRect(0,0,W,H);
    const grid=[.5,1,2,5,10,20,50,100].find(n=>n*k>=55)||100;
    c.strokeStyle='#dbe3dc';c.lineWidth=1.5;c.beginPath();
    for(let j=-16;j<=16;j++){
      const X=u(grid*(j+Math.round(ox/grid))),Y=v(grid*(j+Math.round(oy/grid)));
      c.moveTo(X,0);c.lineTo(X,H);c.moveTo(0,Y);c.lineTo(W,Y);
    }
    c.stroke();
    this.sections.draw(c,layer,u,v,k,'#849897');
    c.lineCap=c.lineJoin='round';
    const path=(points,width,ink)=>{
      c.beginPath();for(const [a,b] of points)c.lineTo(u(a),v(b));
      c.strokeStyle=ink;c.lineWidth=width;c.stroke();
    };
    path(line,16,'#fff');path(line,9,'#0b6c60');
    const prior=line.filter((_,i)=>this.at[i]<s);prior.push([x,y]);
    path(prior,9,'#87324c');
    const dot=(p,color,r)=>{
      c.beginPath();c.arc(u(p[0]),v(p[1]),r,0,2*Math.PI);
      c.fillStyle=color;c.fill();c.strokeStyle='white';c.lineWidth=4;c.stroke();
    };
    dot(line[0],this.stage?'#b17828':'#204f47',15);
    dot(line.at(-1),this.stage<this.legs.length-1?'#b17828':'#7e253d',15);
    this.markers=null;
    if(!$('courtNav').hidden){
      let index=0;
      for(let i=1;i<this.courts.length;i++){
        if(Math.abs(s-this.courts[i].at)<Math.abs(s-this.courts[index].at))index=i;
      }
      const info=this.courts[index];
      $('courtLink').href='Suzhou.html#view/'+info.camera;
      $('courtLink').textContent='看'+info.label+' ↗';
      const delta=info.at-s,away=Math.abs(delta);
      const where=away<.1?'到达观景点':
        (delta>0?'沿线再走 ':'已走过 ')+away.toFixed(1)+' m';
      $('courtAbout').textContent=info.label+' · '+where+'　'+info.note;
      this.markers=this.courts.map((spot,i)=>{
        const on=index===i;
        this.courtButtons[i].setAttribute('aria-pressed',String(on));
        const [x,y]=spot.center;
        const X=u(x),Y=v(y);
        // Margin references point back to the courtyard control, which
        // may be in a planting bed some way off the walking line.
        const [dx,dy]={
          west_north:[-64,-28],west_mid:[-86,-34],west_south:[-76,-31],
          east_north:[-21,-59],ridge_light:[41,50],east_mid:[55,-28],east_south:[-42,51]
        }[spot.key];
        const a=X+dx,b=Y+dy;
        if(a>=24&&a<W-24&&b>30&&b<H-36){
          c.save();c.beginPath();c.moveTo(X,Y);c.lineTo(a,b);
          c.strokeStyle='#fff';c.lineWidth=6;c.stroke();c.strokeStyle='#626e63';c.lineWidth=2;c.stroke();
          c.beginPath();c.arc(a,b,21,0,2*Math.PI);
          c.fillStyle=on?'#84203e':'#fffcf3';c.fill();
          c.strokeStyle=on?'#fff':'#3f5d55';c.lineWidth=2;c.stroke();
          c.fillStyle=on?'#fff':'#24433d';c.textAlign='center';c.textBaseline='middle';
          c.font='600 28px sans-serif';c.fillText(String(i+1),a,b+1);c.restore();
        }
        return [a,b];
      });
    }
    dot([x,y],'#821839',18);
    const bar=[.2,.5,1,2,5,10,20,50,100,200].findLast(n=>n*k<210)||.1;
    c.fillStyle='#fffefaed';c.fillRect(21,H-92,Math.max(140,bar*k+42),70);
    c.fillStyle='#31453c';c.fillRect(42,H-45,bar*k,4);
    c.fillRect(42,H-54,3,12);c.fillRect(42+bar*k-3,H-54,3,12);
    c.font='500 26px sans-serif';c.fillText(bar+' m',42,H-60);
    c.restore();
  }
}
