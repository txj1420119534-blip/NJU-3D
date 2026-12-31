'use strict';
// Survey observations are on the *source crop*, measured continuously from
// its upper left. Never round one to a selectable surface. A predicted mark
// may be behind an occluder and surface picking must still hit that occluder.
class GateOverlay{
  constructor(viewer){
    this.v=viewer;
    const $=viewer.$;
    this.$=$;
    this.active=false;
    $('photoMode').onclick=()=>this.show(true);
    $('pickMode').onclick=()=>this.show(false);
    $('gatePrev').onclick=()=>this.step(-1);
    $('gateNext').onclick=()=>this.step(1);
    $('gateZoom').onclick=()=>this.focus();
    for(const id of ['onlyCheck','onlyClear'])$(id).onchange=()=>this.choose(this.index);
  }
  reset(meta){
    const $=this.$;
    this.data=meta;
    this.active=false;
    this.group=null;
    // center() paints immediately when switching from point picking.
    this.rows=[];
    this.current=null;
    this.detail=null;
    this.at=0;
    $('gateMode').hidden=true;
    $('probeClear').hidden=false;
    $('measureSide').hidden=false;
    $('surveySide').hidden=true;
    $('pickMode').setAttribute('aria-pressed','true');
    $('photoMode').setAttribute('aria-pressed','false');
    $('onlyCheck').checked=$('onlyClear').checked=false;
    $('gateTabs').replaceChildren();
    this.v.canvas.setAttribute('aria-label','点选模型。方向键移动准星，回车取点，加减键缩放。');
  }
  ready(){
    if(!this.data)return;
    const $=this.$,d=this.data;
    $('gateMode').hidden=false;
    for(const [i,group] of d.studies.entries()){
      const button=document.createElement('button');
      button.textContent=group.name;
      button.onclick=()=>this.choose(i);
      $('gateTabs').append(button);
    }
    $('gateTabs').hidden=d.studies.length<2;
    const theta=(d.roll_rad*180/Math.PI).toFixed(2);
    const shift=(n,a,b)=>Math.abs(n)<.00005?'':(n>0?a:b)+'移 '+Math.abs(100*n).toFixed(2)+'%';
    const text=[shift(d.offset[0],'右','左'),shift(d.offset[1],'下','上')].filter(Boolean);
    $('gateLens').textContent=d.code+'　'+d.width+' × '+d.height+' px　'+d.focal_mm.toFixed(2)+
      ' mm 等效焦距。主点'+(text.length?text.join('、')+'，按图幅宽度计。':'居中。')+'横滚 '+theta+'°。';
    const relation={
      'F78.0':'F78.0、F78.6、F79.2 来自同一段航拍。此帧参与定位及几何估计。近侧屋顶会挡住一部分读点。',
      'F78.6':'本帧用 21 点定位。初次留出 45 点，其中 34 点在折板上。此段航拍也用于推定建筑，留出只限本帧定位。',
      'F79.2':'与 F78.0 同段。共同估计折板位置，檐角与近侧屋面会影响可见点数。',
      'F81.8':'穿越机画面按原宽度的 75% 读点。三帧共同约束砖墙，初次留出仅针对这次拟合。',
      'A17':'高厅的檐廊和折窗为二维对照。另测的水平边线只约束行高，未作为平面角点计入。',
      'G14':'沿用同一张照片的 14 个旧读点，在镜池新机位重投影。旧读点与标定有关，均不计入留出。倒影另测。',
      'G08':'连桥和北门取自同一张照片，各自求解机位。近处文正楼屋顶偏高，前景遮挡另行核对。',
      'A16R':'原图 A16 右幅，横向从 532 起。竹院的位置对应方案仍有推定。',
      'A16L':'原图 A16 左幅，保留左侧 527 像素。池岸景石、树位和前景折屏有推定。',
      'A13':'金属屏西端的四条横向检核线偏右约 9 像素。斜视帧 V127 的偏差方向相反。',
      'V127':'取校方影片约 127 秒的一帧。山墙组按初次拟合分列，金属屏两处留出点在下一轮坡道拟合时复用。'
    };
    $('gateRelated').textContent=relation[d.code]||'';
    $('gateRelated').hidden=!relation[d.code];
    $('gateSource').href=d.url;
    $('gateSource').textContent=d.source+' ↗';
  }
  show(active){
    if(!this.data||!this.v.view||active===this.active)return;
    const $=this.$;
    this.active=active;
    $('probeClear').hidden=active;
    $('measureSide').hidden=active;
    $('surveySide').hidden=!active;
    $('pickMode').setAttribute('aria-pressed',String(!active));
    $('photoMode').setAttribute('aria-pressed',String(active));
    this.v.canvas.setAttribute('aria-label',active?'选择实景观测点。方向键切换，回车放大，数字零查看全图。':
      '点选模型。方向键移动准星，回车取点，加减键缩放。');
    this.v.cursor=null;
    if(active){
      this.back=[this.v.mag,this.v.u,this.v.v];
      this.v.center();
      this.choose(0);
    }else{
      [this.v.mag,this.v.u,this.v.v]=this.back;
      this.v.draw();
    }
    this.v.box.querySelector('.probeSide').scrollTop=0;
  }
  choose(i){
    const $=this.$;
    this.index=i;
    this.group=this.data.studies[i];
    for(const [j,b] of [...$('gateTabs').children].entries())b.setAttribute('aria-pressed',String(i===j));
    const set=this.group;
    const before=this.current;
    this.rows=set.rows.filter(p=>(!$('onlyCheck').checked||!p.fit)&&
                                 (!$('onlyClear').checked||!p.sight.blocked));
    const pref=this.rows.find(p=>!p.fit&&!p.sight.blocked);
    this.at=Math.max(0,this.rows.indexOf(this.rows.includes(before)?before:pref));
    const stats=$('gateStats');
    stats.replaceChildren();
    const heading=document.createElement('h3');
    heading.textContent=set.name+' · 无遮挡点均方根误差';
    stats.append(heading);
    const reused=set.rows.some(p=>this.reused(p));
    for(const [text,s] of [[set.role==='reread'?'同图复核':'拟合',set.fit],[reused?'后续复用':'留出',set.other]]){
      const line=document.createElement('div');
      const value=document.createElement('strong');
      value.textContent=s.visible_rms_px===null?'无可见点':s.visible_rms_px.toFixed(2)+' px';
      line.append(text+'　'+(s.count-s.blocked)+' / '+s.count+' 点',value);
      stats.append(line);
    }
    this.select(true);
  }
  reused(p){
    return this.data.code==='V127'&&p.part==='mountain_screen'&&!p.fit&&
      (p.feature==='upper'||p.feature==='lower');
  }
  caveat(p){
    if(this.reused(p))return '本组初次留出，坡道拟合时复用。';
    if(p.identity?.distance_to_hint_m>.20)
      return '取用的网格点距初估位置 '+p.identity.distance_to_hint_m.toFixed(2)+' m，构件对应有疑。';
    if(p.identity?.vertices.length===2)return '取同一柱身两端的中点。';
    if(this.data.code==='A16L'&&p.feature==='corner_flashing')
      return '实景中灌木遮住部分墙脚，读数为估计。';
    if(this.data.code==='V127'&&p.feature==='cheek24')
      return '此处为高廊折角，远处栏板和檐线难以分辨。';
    return '';
  }
  select(follow){
    const $=this.$,p=this.current=this.rows[this.at],v=this.v;
    const choices=$('gateCorners');
    this.detail=null;
    choices.replaceChildren();
    choices.hidden=!p?.alternatives;
    $('gatePos').textContent=p?(this.at+1)+' / '+this.rows.length:'0 / 0';
    $('gateNext').disabled=$('gatePrev').disabled=this.rows.length<2;
    $('gateZoom').hidden=!p;
    if(!p){
      $('gateTarget').textContent='没有符合筛选条件的点';
      $('gateError').textContent='';
      $('gateSight').textContent='可取消筛选，查看本组的其他观测。';
    }else{
      const sight=p.sight;
      $('gateTarget').textContent=p.label;
      const role=this.group.role==='reread'?'同图复核':p.fit?'拟合点':this.reused(p)?'复用点':'留出点';
      $('gateError').textContent=role+'　'+p.error_px.toFixed(2)+' px';
      $('gateSight').textContent=(sight.blocked?'前景遮挡 · '+sight.label+'，在目标前 '+sight.foreground_m.toFixed(2)+' m。':
        '模型视线通达。')+'目标距相机 '+sight.distance_m.toFixed(2)+' m。'+this.caveat(p);
      if(p.alternatives){
        choices.textContent='点选另一处构造看投影。共用原读点，单列对照，不计入统计。';
        const buttons=document.createElement('div'),status=document.createElement('p');
        choices.append(buttons,status);
        for(const alt of p.alternatives){
          const item=document.createElement('button');
          item.textContent=alt.label+' '+alt.error_px.toFixed(2)+' px';
          item.setAttribute('aria-pressed','false');
          item.onclick=()=>{
            this.detail=alt===this.detail?null:alt;
            for(const b of buttons.children)b.setAttribute('aria-pressed',String(!!this.detail&&b===item));
            status.textContent=this.detail?'蓝色十字为'+alt.label+'。'+
              (alt.sight.blocked?'前景遮挡 · '+alt.sight.label+'。':'模型视线通达。'):'';
            this.focus();
          };
          buttons.append(item);
        }
      }
      if(follow&&v.mag>1)[v.u,v.v]=this.middle();
    }
    v.draw();
  }
  middle(){
    const p=this.current;
    if(this.detail)return p.mark.map((z,i)=>{
      const points=[z,p.px[i],this.detail.px[i]];
      return (Math.min(...points)+Math.max(...points))*.5;
    });
    return p.mark.map((z,i)=>(p.px[i]+z)/2);
  }
  focus(){
    if(!this.current)return;
    const v=this.v;
    const span=Math.max(25,this.current.error_px*2.3,(this.detail?.error_px||0)*2.3);
    v.mag=Math.min(16,6/v.baseScale,
      Math.max(1,Math.min(v.cx,v.cy)*1.15/(span*v.baseScale)));
    [v.u,v.v]=this.middle();
    v.draw();
  }
  step(n){
    if(!this.rows.length)return;
    this.at=(this.at+n+this.rows.length)%this.rows.length;
    this.select(true);
  }
  hit(x,y){
    let found=-1,near=22/this.v.factor;
    for(const [i,p] of this.rows.entries()){
      for(const [a,b] of [p.mark,p.px]){
        const delta=Math.hypot(x-a,y-b);
        if(delta<near){found=i;near=delta;}
      }
    }
    if(found>=0){
      this.at=found;
      this.select(false);
    }
  }
  paint(g,ox,oy,k){
    g.save();
    const pin=(p,chosen)=>{
      const [x,y]=p.mark,[u,v]=p.px;
      const a=ox+k*x,b=oy+k*y,c=ox+k*u,d=oy+k*v;
      const blocked=p.sight.blocked;
      g.globalAlpha=chosen?1:blocked?.67:.91;
      g.beginPath();g.moveTo(a,b);g.lineTo(c,d);
      g.lineWidth=chosen?4:2.5;g.strokeStyle='#fcfcf7';g.stroke();
      g.lineWidth=chosen?2:1;g.strokeStyle='#273833';g.stroke();
      // Hollow ring on the photo, solid diamond on the projection.
      const r=chosen?8:4.5;
      g.beginPath();g.arc(a,b,r,0,Math.PI*2);
      g.strokeStyle='white';g.lineWidth=4;g.stroke();
      g.strokeStyle=blocked?'#5b6065':'#982047';g.lineWidth=2;g.stroke();
      const h=chosen?5:3;
      g.beginPath();g.moveTo(c,d-h);g.lineTo(c+h,d);g.lineTo(c,d+h);g.lineTo(c-h,d);g.closePath();
      g.fillStyle=blocked?'#545a5d':'#006754';g.fill();
      g.strokeStyle='white';g.lineWidth=1;g.stroke();
      if(blocked){
        g.beginPath();g.moveTo(a-r*.78,b+r*.78);g.lineTo(a+r*.78,b-r*.78);
        g.lineWidth=2;g.strokeStyle='#383d42';g.stroke();
      }
      if(chosen){
        const t=Math.max(11,Math.min(2*this.v.cy-11,b+(b<48?27:-27)));
        const x1=Math.max(12,Math.min(2*this.v.cx-12,a));
        if(b<-15||b>2*this.v.cy+15||a<-15||a>2*this.v.cx+15)return;
        g.beginPath();g.arc(x1,t,11,0,2*Math.PI);
        g.fillStyle='#233934';g.fill();
        g.lineWidth=1.6;g.strokeStyle='white';g.stroke();
        g.textAlign='center';g.textBaseline='middle';g.font='bold 12px sans-serif';
        g.fillStyle='white';g.fillText(String(this.at+1),x1,t+.5);
      }
    };
    for(const p of this.rows)if(p!==this.current)pin(p,false);
    if(this.current)pin(this.current,true);
    if(this.current&&this.detail){
      const [a,b]=this.detail.px,x=ox+k*a,y=oy+k*b;
      g.globalAlpha=1;
      g.beginPath();g.moveTo(x-8,y);g.lineTo(x+8,y);g.moveTo(x,y-8);g.lineTo(x,y+8);
      g.lineWidth=5;g.strokeStyle='white';g.stroke();
      g.lineWidth=2.5;g.strokeStyle='#005499';g.stroke();
    }
    g.restore();
  }
}
