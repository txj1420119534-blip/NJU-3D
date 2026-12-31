'use strict';
// Both files are computed from the same physical camera. The split is a
// clipping boundary in image coordinates, never an image scale or an opacity.
class PairViewer{
  constructor(pictures,visit){
    const $=this.get=id=>document.getElementById(id);
    this.box=$('compare');
    this.stage=$('pairStage');
    this.frame=$('pairFrame');
    this.slider=$('pairPercent');
    this.rows=pictures.map((item,index)=>({item,index})).filter(r=>r.item.earlier);
    if(!this.rows.length)return;
    this.pos=0;
    this.token=0;
    this.native=false;
    this.drag=null;
    this.slider.oninput=()=>this.ratio(this.slider.valueAsNumber);
    $('pairBefore').onclick=()=>this.ratio(100);
    $('pairAfter').onclick=()=>this.ratio(0);
    $('pairHalf').onclick=()=>this.ratio(50);
    $('pairNext').onclick=()=>this.change(1);
    $('pairBack').onclick=()=>this.change(-1);
    $('pairSize').onclick=()=>this.scale(!this.native);
    $('pairExit').onclick=()=>this.box.close();
    $('pairOpen').onclick=()=>{
      const {index}=this.rows[this.pos];
      this.box.close();
      visit(index);
      $('pictureZoom').focus({preventScroll:true});
    };
    this.box.addEventListener('keydown',e=>{
      if(e.altKey||e.metaKey||e.ctrlKey||e.isComposing||e.target===this.slider)return;
      if(['ArrowLeft','ArrowRight'].includes(e.key)){
        this.change(e.key==='ArrowLeft'?-1:1);
        e.preventDefault();
      }
    });
    this.box.addEventListener('close',()=>{
      if(this.box.open)return;
      this.token++;
      this.drag=null;
      document.body.style.overflow=this.overflow;
      this.frame.hidden=true;
      for(const id of ['pairOld','pairNew'])$(id).removeAttribute('src');
    });
    this.frame.onpointerdown=e=>{
      if(!e.isPrimary||e.button!==0||this.drag!==null||
         (this.native&&e.target!==$('pairDivider')))return;
      this.drag=e.pointerId;
      this.frame.setPointerCapture(e.pointerId);
      this.at(e);
    };
    this.frame.onpointermove=e=>this.at(e);
    this.frame.onpointerup=e=>{this.at(e);this.end(e);};
    this.frame.onlostpointercapture=this.frame.onpointercancel=e=>this.end(e);
    this.resize=new ResizeObserver(()=>this.size());
    this.resize.observe(this.stage);
  }
  at(e){
    if(this.drag!==e.pointerId)return;
    const rect=this.frame.getBoundingClientRect();
    this.ratio(100*(e.clientX-rect.left)/rect.width);
  }
  end(e){if(this.drag===e.pointerId)this.drag=null;}
  ratio(v){
    const pct=Math.max(0,Math.min(100,Math.round(v)));
    this.slider.value=pct;
    this.slider.setAttribute('aria-valuetext','旧版 '+pct+'%，现版 '+(100-pct)+'%');
    this.frame.style.setProperty('--prior',pct+'%');
    this.get('pairDivider').hidden=pct===0||pct===100;
    for(const [name,n] of [['Before',100],['After',0],['Half',50]]){
      this.get('pair'+name).setAttribute('aria-pressed',String(pct===n));
    }
  }
  size(){
    if(!this.box.open||this.frame.hidden)return;
    const {width,height}=this.rows[this.pos].item.earlier;
    const factor=this.native?1:Math.min(this.stage.clientWidth/width,this.stage.clientHeight/height);
    this.frame.style.width=width*factor+'px';
    this.frame.style.height=height*factor+'px';
  }
  scale(native){
    this.native=native;
    this.stage.classList.toggle('native',native);
    this.get('pairSize').setAttribute('aria-pressed',String(native));
    this.get('pairSize').textContent=native?'适屏':'原大';
    this.size();
    this.stage.scrollLeft=native?this.frame.offsetWidth*this.slider.valueAsNumber/100-
                                    this.stage.clientWidth/2:0;
    this.stage.scrollTop=native?(this.frame.offsetHeight-this.stage.clientHeight)/2:0;
  }
  open(index){
    if(!this.rows.length||this.box.open)return;
    const chosen=this.rows.findIndex(r=>r.index===index);
    this.overflow=document.body.style.overflow;
    document.body.style.overflow='hidden';
    this.box.showModal();
    this.load(chosen>=0?chosen:this.pos);
  }
  change(by){this.load((this.pos+by+this.rows.length)%this.rows.length);}
  async load(pos){
    const token=++this.token;
    this.pos=pos;
    this.drag=null;
    const $=this.get;
    const {item}=this.rows[pos];
    const {width,height,note,src}=item.earlier;
    this.frame.hidden=true;
    $('pairSize').disabled=true;
    $('pairMeta').textContent='同机位 · '+String(pos+1).padStart(2,'0')+' / '+this.rows.length+
                               '　'+width+' × '+height;
    $('pairName').textContent=item.title;
    $('pairNote').textContent=note;
    this.ratio(50);
    this.scale(false);
    const status=$('pairLoading');
    status.hidden=false;
    status.textContent='读取两版实渲…';
    const old=$('pairOld'),now=$('pairNew');
    old.alt='旧版 · '+item.title;
    now.alt='现版 · '+item.title;
    old.src=src;
    now.src=item.src;
    try{
      await Promise.all([old.decode(),now.decode()]);
      if(token!==this.token||!this.box.open)return;
      if([old,now].some(im=>im.naturalWidth!==width||im.naturalHeight!==height))
        throw Error('different camera gate');
      status.hidden=true;
      this.frame.hidden=false;
      $('pairSize').disabled=false;
      this.size();
    }catch(_){
      if(token===this.token&&this.box.open)status.textContent='两版图像缺失或尺寸不同，请检查解压文件。';
    }
  }
}
