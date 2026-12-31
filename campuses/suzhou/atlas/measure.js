'use strict';
// Visible surfaces of the gallery cameras. One placement table covers the
// whole campus. Unpack just the current view when the reader opens the tool.
class SurfaceImage{
  constructor(frame,parts){
    this.frame=frame;
    this.rows=parts;
    const {width,height,basis}=frame;
    this.pixel=Math.hypot(...basis[2]);
    this.w=width;this.h=height;
  }
  async unpack(text){
    const bytes=Uint8Array.from(atob(text),v=>v.charCodeAt(0));
    if(bytes.length!==this.frame.bytes)throw Error('实渲与深度表不一致');
    const buffer=await new Response(new Blob([bytes]).stream()
      .pipeThrough(new DecompressionStream('deflate'))).arrayBuffer();
    const n=this.w*this.h,w=this.w;
    const more=this.frame.precision;
    if(more!==undefined&&(!more||more.codec!=='SZ01-depth/2'||more.divisions!==254||
        !Number.isInteger(more.exact)||more.exact<0||more.exact>n||
        !Number.isInteger(more.first_code)||more.first_code<1||more.first_code>65536||
        more.forward_bound_m!==.005||this.frame.secondary!==this.frame.raw_secondary))
      throw Error('无效的深度精度参数');
    if(buffer.byteLength!==(more?10*n+12*more.exact:8*n))throw Error('深度表长度异常');
    const raw=new Uint8Array(buffer);
    const maps=Array.from({length:4},()=>new Uint16Array(n));
    for(let k=0;k<4;k++){
      const offset=2*n*k,a=maps[k],base=maps[k&1];
      for(let i=0;i<n;i+=w){
        let value=0;
        for(let j=i;j<i+w;j++){
          value=(value+raw[offset+j]+(raw[offset+n+j]<<8))&65535;
          a[j]=k<2?value:value^base[j];
        }
      }
    }
    const exact=new Map();
    if(more){
      const [id,z,after,back]=maps,front=new Int8Array(buffer,8*n,n),rear=new Int8Array(buffer,9*n,n);
      const triples=new DataView(buffer,10*n);
      let previous=-1,restored=0;
      for(let j=0;j<more.exact;j++){
        const t=12*j,q=triples.getUint32(t,true);
        const a=triples.getFloat32(t+4,true),b=triples.getFloat32(t+8,true);
        if(q<=previous||q>=n||!id[q]||!after[q]||!z[q]||!back[q]||
           Math.abs(z[q]-back[q])>1||front[q]||rear[q]||
           !(a>=this.frame.base_m&&a<=this.frame.far_m&&b>=this.frame.base_m&&
             b<=this.frame.far_m&&a!==b))throw Error('异常的薄层交点');
        if(id[q]===after[q]&&z[q]===back[q])restored++;
        exact.set(q,[a,b]);
        previous=q;
      }
      let nf=0,nb=0;
      for(let i=0;i<n;i++){
        rear[i]^=front[i];
        const f=z[i]>=more.first_code,b=back[i]>=more.first_code;
        if(front[i]===-128||rear[i]===-128||(!f&&front[i])||(!b&&rear[i]))
          throw Error('深度余数越界');
        if((f||b)&&!exact.has(i)){nf+=+f;nb+=+b;}
      }
      if(nf!==more.front||nb!==more.back||restored!==more.restored)
        throw Error('深度表与校验记录不一致');
      this.residual=[front,rear];
    }
    this.exact=exact;
    this.layers=maps;
    return this;
  }
  different(q){
    const a=this.layers;
    return a[0][q]!==a[2][q]||a[1][q]!==a[3][q]||this.exact.has(q);
  }
  owner(placement){
    let a=0,b=this.rows.length;
    while(b-a>1){
      const mid=(a+b)>>1;
      if(this.rows[mid].first>placement)b=mid;else a=mid;
    }
    const p=this.rows[a],index=placement-p.first;
    if(index<0||index>=p.count)throw Error('网格实例缺失');
    const matches=p.owners.find(([end])=>end>index);
    return {row:p,index,owners:matches?matches[1]:[]};
  }
  sample(x,y,glass=false){
    const {w,h,frame,layers}=this;
    if(!Number.isInteger(x)||!Number.isInteger(y)||x<0||x>=w||y<0||y>=h)return null;
    const q=x+y*w,m=glass?2:0,placement=layers[m][q],code=layers[m+1][q];
    if(!placement||!code)return null;
    const pair=this.exact.get(q),more=frame.precision,face=glass?1:0;
    const divisions=more&&code>=more.first_code?more.divisions:1;
    const delta=more?this.residual[face][q]/divisions:0;
    const depth=pair?pair[face]:frame.base_m*Math.exp((code-1+delta)*frame.step);
    const [p,start,right,down]=frame.basis;
    const xyz=p.map((v,i)=>v+depth*(start[i]+right[i]*x+down[i]*y));
    // The original log-depth is within half a code step of the rounded
    // depth. Use the larger side of the interval along the full oblique ray.
    const quant=pair?0:Math.hypot(...xyz.map((c,i)=>c-p[i]))*Math.expm1(frame.step*.5/divisions+1e-12);
    return {x,y,placement,xyz,depth,quant,scale:this.pixel*depth,...this.owner(placement),
            layered:this.different(q)};
  }
}

function quantBound(a,b){
  return a.x===b.x&&a.y===b.y?0:a.quant+b.quant;
}
function upperLabel(m){
  // Always round a displayed upper bound outward.
  if(!m)return '0 mm';
  return m<.1?(Math.ceil(m*100000)/100)+' mm':(Math.ceil(m*1000)/1000)+' m';
}

class SurfaceDialog{
  constructor(data,visit){
    this.data=data;
    this.visit=visit;
    this.lookup=new Map(data.assets.map(v=>[v.key,v]));
    const $=k=>document.getElementById(k);
    this.$=$;this.box=$('probe');this.canvas=$('sampling');
    this.gates=new GateOverlay(this);
    this.pointers=new Map();
    this.canvas.addEventListener('pointerdown',e=>this.press(e));
    this.canvas.addEventListener('pointermove',e=>this.move(e));
    for(const kind of ['pointerup','pointercancel','lostpointercapture']){
      this.canvas.addEventListener(kind,e=>this.up(e));
    }
    this.canvas.onwheel=e=>{
      if(!this.view)return;
      e.preventDefault();
      this.zoom(Math.exp(-e.deltaY*(e.deltaMode===1?.036:.002)),this.pos(e));
    };
    this.canvas.onkeydown=e=>this.key(e);
    $('probePlus').onclick=()=>this.zoom(1.7);
    $('probeMinus').onclick=()=>this.zoom(1/1.7);
    $('probeFit').onclick=()=>this.center();
    $('probeClear').onclick=()=>{this.taps=[];this.select();};
    $('probeInk').onchange=()=>this.draw();
    $('probeGlass').onchange=()=>this.select();
    $('pixelForm').onsubmit=e=>{e.preventDefault();this.adjustPixel(0,0);};
    $('pixelA').onclick=()=>this.showPixel(0);
    $('pixelB').onclick=()=>this.showPixel(1);
    $('pixelZoom').onclick=()=>{
      const pos=this.taps[this.slot];
      if(!pos||!this.view)return;
      [this.u,this.v]=pos.map(v=>v+.5);
      this.mag=Math.min(16,Math.max(this.mag,4/this.baseScale));
      this.draw();
    };
    for(const [key,x,y] of [['Left',-1,0],['Up',0,-1],['Down',0,1],['Right',1,0]]){
      $('pixel'+key).onclick=()=>this.adjustPixel(x,y);
    }
    $('probeExit').onclick=()=>this.box.close();
    this.box.onclose=()=>{
      ++this.epoch;
      document.body.style.overflow='';
      this.view=null;this.image=null;this.mask=null;
      this.pointers.clear();
    };
    this.epoch=0;
    new ResizeObserver(()=>this.draw()).observe(this.canvas);
  }
  async open(p,image){
    const $=this.$;
    const k=p.camera,v=this.data.measures[k],id=++this.epoch;
    this.keyName=k;
    this.gates.reset(this.data.calibration?.[k]);
    this.view=null;this.image=image;this.taps=[];this.cursor=null;this.mask=null;
    this.slot=0;
    $('pixelEdit').hidden=true;
    $('pixelEdit').open=false;
    delete this.box.dataset.ready;
    this.pointers.clear();
    $('probeClear').disabled=true;
    $('probeGlass').checked=false;$('probeInk').checked=true;
    $('probeSpan').hidden=true;
    $('probeLimit').hidden=true;
    $('probeFile').hidden=true;
    $('probeNames').hidden=true;
    $('pickPoints').replaceChildren();
    $('probeNotice').textContent='正在准备构件和坐标…';
    $('probeName').textContent=p.title;
    $('probeView').href='Suzhou.html#view/'+k;
    this.canvas.width=1;
    this.box.showModal();
    this.canvas.focus({preventScroll:true});
    document.body.style.overflow='hidden';
    this.box.querySelector('.probeSide').scrollTop=0;
    try{
      if(!globalThis.DecompressionStream)throw Error('请使用支持解压数据流的新版浏览器');
      const [view]=await Promise.all([
        new SurfaceImage(v,this.data.surfaces).unpack($('depth-'+k).textContent),
        image.decode()
      ]);
      if(this.epoch!==id||!this.box.open)return;
      if(image.naturalWidth!==v.width||image.naturalHeight!==v.height)throw Error('照片尺寸与取点数据不一致');
      this.view=view;
      this.gates.ready();
      this.targets(v.visible);
      this.center();this.select();
      this.box.dataset.ready=k;
    }catch(e){
      if(this.epoch===id)$('probeNotice').textContent='未能打开取点数据。'+e.message;
    }
  }
  close(){
    if(this.box.open)this.box.close();
  }
  targets(labels){
    const $=this.$,root=$('probeTargets');
    root.replaceChildren();
    // Anchor the shortcut to a measured interior pixel, never a bounding
    // box or a survey mark which may be behind a tree or another roof.
    const preferred=['library','nanyong','pu','ren','teaching','auditorium','east_sport',
                     'west_sport','office','innovation','research_3','forum'];
    const rank=k=>preferred.includes(k)?preferred.indexOf(k):99;
    const choose=labels.filter(t=>t.radius>=3).sort((a,b)=>rank(a.key)-rank(b.key)).slice(0,12);
    for(const t of choose){
      const a=this.lookup.get(t.key);
      if(!a)continue;
      const button=document.createElement('button');
      button.dataset.key=t.key;
      button.textContent=a.title;
      button.onclick=()=>{
        this.$('probeGlass').checked=false;
        this.u=t.x+.5;this.v=t.y+.5;
        this.pick(t.x,t.y);
      };
      root.append(button);
    }
    $('probeNames').hidden=!root.childElementCount;
  }
  center(){
    if(!this.view)return;
    this.mag=1;this.u=this.view.w/2;this.v=this.view.h/2;
    this.draw();
  }
  pos(e){
    const r=this.canvas.getBoundingClientRect();
    return [e.clientX-r.left,e.clientY-r.top];
  }
  toGate([x,y]){
    return [(x-this.cx)/this.factor+this.u,(y-this.cy)/this.factor+this.v];
  }
  toStage(x,y){
    return [this.cx+(x+.5-this.u)*this.factor,this.cy+(y+.5-this.v)*this.factor];
  }
  zoom(f,to=[this.cx,this.cy],from=to){
    if(!this.view)return;
    const [x,y]=this.toGate(from);
    this.mag=Math.min(16,Math.max(1,f*this.mag));
    const k=this.baseScale*this.mag;
    this.u=x-(to[0]-this.cx)/k;
    this.v=y-(to[1]-this.cy)/k;
    this.draw();
  }
  press(e){
    if(!this.view||e.button!==0)return;
    const p=this.pos(e);
    this.canvas.setPointerCapture(e.pointerId);
    this.pointers.set(e.pointerId,p);
    this.cursor=null;
    this.tap=this.pointers.size===1?p:null;
  }
  pair(){
    const [[a,b],[c,d]]=[...this.pointers.values()];
    return [[(a+c)/2,(b+d)/2],Math.max(8,Math.hypot(a-c,b-d))];
  }
  move(e){
    const pts=this.pointers;
    if(!this.view||!pts.has(e.pointerId))return;
    const p=this.pos(e),q=pts.get(e.pointerId);
    if(this.tap&&Math.hypot(this.tap[0]-p[0],this.tap[1]-p[1])>5)this.tap=null;
    if(pts.size===1){
      pts.set(e.pointerId,p);
      this.zoom(1,p,q);
    }else{
      const [a,b]=this.pair();
      pts.set(e.pointerId,p);
      const [c,d]=this.pair();
      this.zoom(d/b,c,a);
    }
  }
  up(e){
    if(!this.pointers.delete(e.pointerId))return;
    if(this.view&&e.type==='pointerup'&&this.tap){
      const [x,y]=this.toGate(this.pos(e));
      if(this.gates.active)this.gates.hit(x,y);
      else this.pick(Math.floor(x),Math.floor(y));
    }
    this.tap=null;
  }
  key(e){
    if(!this.view)return;
    const plus=['=','+','-'].includes(e.key);
    const dir={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(!plus&&!dir&&e.key!=='Enter'&&e.key!=='0')return;
    e.preventDefault();e.stopPropagation();
    if(this.gates.active){
      if(plus)this.zoom(e.key==='-'?1/1.7:1.7);
      else if(e.key==='0')this.center();
      else if(e.key==='Enter')this.gates.focus();
      else this.gates.step(dir[0]||dir[1]);
      return;
    }
    const [w,h]=[this.view.w,this.view.h];
    if(!this.cursor)this.cursor=[Math.floor(this.u),Math.floor(this.v)];
    if(plus)this.zoom(e.key==='-'?1/1.7:1.7,this.toStage(...this.cursor));
    else if(e.key==='0'){this.cursor=null;this.center();}
    else if(e.key==='Enter')this.pick(...this.cursor);
    else{
      const step=e.shiftKey?10:1;
      this.cursor=this.cursor.map((v,i)=>Math.min((i?h:w)-1,Math.max(0,v+step*dir[i])));
      const [x,y]=this.toStage(...this.cursor);
      if(x<24||y<24||x>this.cx*2-24||y>this.cy*2-24){
        [this.u,this.v]=this.cursor.map(v=>v+.5);
      }
      this.draw();
    }
  }
  pick(x,y){
    if(!this.view)return;
    if(!this.view.sample(x,y,this.$('probeGlass').checked)){
      this.$('probeNotice').textContent='此处没有可取的表面。试试相邻的建筑或地面。';
      return;
    }
    if(this.taps.length===2)this.taps=[];
    this.taps.push([x,y]);
    this.slot=this.taps.length-1;
    this.select();
  }
  showPixel(index){
    const $=this.$,v=this.view;
    if(!v)return;
    this.slot=this.taps.length?index:0;
    const pos=this.taps[this.slot];
    $('pixelEdit').hidden=false;
    $('pixelA').setAttribute('aria-pressed',String(!this.slot));
    $('pixelB').setAttribute('aria-pressed',String(!!this.slot));
    $('pixelB').disabled=!this.taps.length;
    $('pixelZoom').disabled=!pos;
    $('pixelX').value=pos?pos[0]:'';
    $('pixelY').value=pos?pos[1]:'';
    $('pixelRange').textContent='左上角为 (0, 0)，列 0–'+(v.w-1)+'，行 0–'+(v.h-1)+'。';
    $('pixelNote').textContent=pos?'方向键按钮每次移动并重取 1 个像素。':'输入列、行或点击画面取点。';
    delete $('pixelNote').dataset.error;
  }
  adjustPixel(dx,dy){
    if(!this.view||this.gates.active)return;
    const $=this.$,note=$('pixelNote');
    const reject=message=>{
      note.dataset.error='true';
      note.textContent=message+'，已保留原记录。';
    };
    const input=[$('pixelX').value.trim(),$('pixelY').value.trim()];
    if(input.some(v=>!/^\d{1,6}$/.test(v)))return reject('请输入非负整数');
    const x=Number(input[0])+dx,y=Number(input[1])+dy;
    if(x<0||x>=this.view.w||y<0||y>=this.view.h)return reject('超出原图范围');
    const pick=this.view.sample(x,y,$('probeGlass').checked);
    if(!pick)return reject('此像素没有可取的表面');
    this.taps[this.slot]=[x,y];
    this.cursor=null;
    const [a,b]=this.toStage(x,y);
    if(a<10||b<10||a>2*this.cx-10||b>2*this.cy-10){this.u=x+.5;this.v=y+.5;}
    this.select();
    note.textContent=(this.slot?'B':'A')+' ('+x+', '+y+')　'+pick.row.label;
  }
  select(){
    const $=this.$;
    if(!this.view)return;
    const alt=$('probeGlass').checked;
    const chosen=this.taps.map(([x,y])=>this.view.sample(x,y,alt));
    const [a,b]=chosen;
    $('probeNotice').textContent=['点击画面，识别建筑或构件','已选 A 点，再选 B 点量距','已量取两点，再点开始新测量'][this.taps.length];
    if(chosen.some(p=>!p))$('probeNotice').textContent='跳过透明层后有点位落在天空。可恢复首个表面。';
    $('probeClear').disabled=!chosen.length;
    this.showPixel(this.slot);
    $('probeSpan').hidden=!(a&&b);
    $('probeLimit').hidden=!(a&&b);
    if(a&&b){
      const diff=b.xyz.map((v,i)=>v-a.xyz[i]);
      const digits=this.decimals(Math.max(a.scale,b.scale));
      $('probePlan').textContent=Math.hypot(diff[0],diff[1]).toFixed(digits)+' m';
      $('probeTotal').textContent=Math.hypot(...diff).toFixed(digits)+' m';
      $('probeDelta').textContent=(diff[2]>0?'+':'')+diff[2].toFixed(digits)+' m';
      $('probeLimit').textContent='仅深度压缩引起的距离变化 ≤ '+upperLabel(quantBound(a,b));
    }
    const target=$('pickPoints');
    target.replaceChildren();
    this.record(chosen,alt);
    chosen.forEach((p,i)=>target.append(this.pointRow(p,i)));
    this.mask=null;
    if(chosen.length)this.highlight(chosen,alt);
    this.draw();
  }
  record(chosen,alt){
    const link=this.$('probeFile');
    link.hidden=!chosen.length||chosen.some(p=>!p);
    link.removeAttribute('href');
    if(link.hidden)return;
    const r=this.view.frame;
    const doc={
      schema:'SZ01-surface-points/1',camera:this.keyName,
      mesh_sha256:this.data.model,scene_sha256:this.data.scene,lookup_sha256:r.sha256,
      size:[r.width,r.height],through:alt,
      quantisation:{method:r.precision?.codec||'SZ01-log-depth/1',points_m:chosen.map(p=>p.quant)},
      reference:'模型米制坐标 X 东、Y 北、Z 上。首个像素中心为 (0,0)，向右和向下递增。估算模型，保留数值供复算，非实测精度。',
      points:chosen.map((p,i)=>({
        mark:i?'B':'A',pixel:[p.x,p.y],key:p.row.key,label:p.row.label,source_index:p.index,
        asset_id:p.row.asset_id,
        placement:p.placement,assets:p.owners,xyz_m:p.xyz,forward_m:p.depth,
        pixel_m:p.scale,layered:p.layered
      }))
    };
    if(chosen.length===2){
      const [a,b]=chosen,d=b.xyz.map((v,i)=>v-a.xyz[i]);
      doc.delta={xyz_m:d,distance_m:Math.hypot(...d),horizontal_m:Math.hypot(d[0],d[1])};
      doc.quantisation.distance_m=quantBound(a,b);
    }
    link.download='Suzhou-'+this.keyName+'-'+chosen.map(p=>p.x+'x'+p.y).join('-')+'.json';
    link.href='data:application/json;charset=utf-8,'+
      encodeURIComponent(JSON.stringify(doc,null,2)+'\n');
  }
  decimals(scale){return scale>=.5?0:scale>=.05?1:2;}
  pointRow(p,index){
    const root=document.createElement('div');
    const item=(tag,text)=>{
      const el=document.createElement(tag);el.textContent=text;root.append(el);return el;
    };
    const id=index?'B':'A';
    item('strong',id+'　'+(p?p.row.label:'当前层没有交点'));
    if(!p)return root;
    root.dataset.at=p.placement;
    const digits=this.decimals(p.scale);
    const measure=p.xyz.map((v,j)=>'XYZ'[j]+' '+v.toFixed(digits)).join('　');
    item('p',measure);
    const mm=p.scale<.1;
    item('small','像素对应约 '+(mm?1000*p.scale:p.scale).toFixed(mm?1:2)+
         (mm?' mm':' m')+(p.layered?' · 经过透明层':''));
    item('small','深度压缩位移 ≤ '+upperLabel(p.quant));
    item('small','原图像素 ('+p.x+', '+p.y+')');
    item('code',p.row.asset_id+'　'+(p.index+1)+' / '+p.row.count);
    for(const key of p.owners){
      const a=this.lookup.get(key);
      if(!a)continue;
      item('button','查看'+a.title+' →').onclick=()=>{
        this.close();this.visit(key);
      };
    }
    return root;
  }
  highlight(chosen,alt){
    const {w,h,layers}=this.view;
    const c=document.createElement('canvas');
    c.width=w;c.height=h;
    const g=c.getContext('2d'),im=g.createImageData(w,h),data=im.data;
    const ids=layers[alt?2:0],A=chosen[0]?.placement,B=chosen[1]?.placement;
    for(let j=0;j<w*h;j++){
      if(ids[j]===A||ids[j]===B){
        const red=ids[j]===A;
        data[4*j]=red?182:0;data[4*j+1]=red?20:138;
        data[4*j+2]=red?60:108;data[4*j+3]=88;
      }
    }
    g.putImageData(im,0,0);
    this.mask=c;
  }
  draw(){
    if(!this.view||!this.box.open)return;
    const $=this.$,stage=this.canvas;
    const w=stage.clientWidth,h=stage.clientHeight;
    if(!w||!h)return;
    const d=Math.min(window.devicePixelRatio||1,2);
    const W=Math.round(w*d),H=Math.round(h*d);
    if(stage.width!==W||stage.height!==H){stage.width=W;stage.height=H;}
    const g=stage.getContext('2d');
    const img=this.image,X=this.view.w,Y=this.view.h;
    this.baseScale=Math.min(w/X,h/Y);
    const k=this.factor=this.baseScale*this.mag;
    this.cx=w/2;this.cy=h/2;
    const limit=(span,screen,v)=>{
      const half=Math.min(span/2,screen/k/2);
      return Math.min(span-half,Math.max(half,v));
    };
    this.u=limit(X,w,this.u);this.v=limit(Y,h,this.v);
    const ox=w/2-this.u*k,oy=h/2-this.v*k;
    $('probePlus').disabled=this.mag>=16;
    $('probeMinus').disabled=$('probeFit').disabled=this.mag<=1;
    g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,w,h);
    g.imageSmoothingEnabled=k<2;
    g.drawImage(img,ox,oy,X*k,Y*k);
    if(this.gates.active){
      this.gates.paint(g,ox,oy,k);
      return;
    }
    if(this.mask&&$('probeInk').checked){
      g.imageSmoothingEnabled=false;
      g.drawImage(this.mask,ox,oy,X*k,Y*k);
    }
    const points=this.taps.map(p=>this.toStage(...p));
    if(points.length===2){
      g.beginPath();g.moveTo(...points[0]);g.lineTo(...points[1]);
      g.lineWidth=4;g.strokeStyle='white';g.stroke();
      g.lineWidth=2;g.strokeStyle='#1a3a34';g.stroke();
    }
    for(const [i,[x,y]] of points.entries()){
      const ink=i?'#026554':'#872342';
      g.beginPath();g.arc(x,y,5,0,Math.PI*2);
      g.fillStyle=ink;g.fill();g.lineWidth=2;g.strokeStyle='white';g.stroke();
      const sign=y<40?1:-1;
      g.lineWidth=2;g.beginPath();g.moveTo(x,y+6*sign);g.lineTo(x,y+16*sign);g.stroke();
      g.beginPath();g.arc(x,y+26*sign,12,0,Math.PI*2);g.fill();g.stroke();
      g.textAlign='center';g.textBaseline='middle';g.font='bold 14px sans-serif';
      g.fillStyle='white';g.fillText(i?'B':'A',x,y+26*sign+1);
    }
    if(this.cursor){
      const [x,y]=this.toStage(...this.cursor);
      g.beginPath();g.moveTo(x-12,y);g.lineTo(x+12,y);g.moveTo(x,y-12);g.lineTo(x,y+12);
      g.lineWidth=4;g.strokeStyle='white';g.stroke();
      g.lineWidth=2;g.strokeStyle='#233837';g.stroke();
    }
  }
}

if(typeof module!=='undefined'&&module.exports){
  module.exports={SurfaceImage,quantBound,upperLabel};
}
