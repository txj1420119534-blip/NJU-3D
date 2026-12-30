// Offline catalogue links. Only resolve a key already present in this
// scene. Never interpolate a fragment into markup, a URL or a file path.
function catalogueDestination(hash,data){
  if(!hash)return {kind:'view',key:'All'};
  if(hash.length>120)return null;
  let m;
  if((m=/^#indoor\/([a-z]{1,16})$/.exec(hash))){
    return data.guide&&data.indoor?.some(c=>c.key===m[1])?{kind:'indoor',key:m[1]}:null;
  }
  if((m=/^#journey\/(\d{2})\/(\d{2})$/.exec(hash))){
    const a=+m[1],b=+m[2];
    return data.guide&&a!==b&&data.guide.stops[a]&&data.guide.stops[b]?
      {kind:'journey',a,b}:null;
  }
  if((m=/^#(walk|map)\/(\d{2})$/.exec(hash))){
    const mark=data.marks.find(p=>p.id===+m[2]);
    return mark?{kind:m[1],mark}:null;
  }
  if((m=/^#asset\/([a-z0-9_]+)(?:\/(iso|face|plan|cross|long))?$/.exec(hash))){
    const asset=data.studies.find(a=>a.key===m[1]);
    return asset?{kind:'asset',asset,plane:m[2]||'iso'}:null;
  }
  if((m=/^#shot\/(\d{2})$/.exec(hash))){
    const shot=data.chapters[+m[1]-1];
    return shot?{kind:'frame',frame:shot.first}:null;
  }
  if((m=/^#frame\/([1-9]\d{0,5})$/.exec(hash))){
    return +m[1]<=data.route.length?{kind:'frame',frame:+m[1]}:null;
  }
  if((m=/^#view\/([A-Za-z0-9_]+)$/.exec(hash))){
    return Object.hasOwn(data.cameras,m[1])?{kind:'view',key:m[1]}:null;
  }
  return null;
}


function openCatalogueDestination(dest){
  if(!dest){
    toast('找不到这个位置，可从“地点”选择校图编号');
    return;
  }
  if(lifts.job){toast('请到站后再定位');return;}
  if(study.active)study.leave();
  stop();closePanel();keys.clear();pointers.clear();stick=[0,0];
  $('stick').firstChild.style.transform='';
  canvas.focus({preventScroll:true});
  switch(dest.kind){
    case 'journey':guide.open(dest.a,dest.b);break;
    case 'indoor':guide.indoor.start(dest.key);break;
    case 'map':showMark(dest.mark);break;
    case 'walk':setCamera(dest.mark.walk);break;
    case 'view':setCamera(dest.key);break;
    case 'frame':setPosition(dest.frame);break;
    case 'asset':{
      // Returning from a linked standalone asset should reveal its site.
      const a=dest.asset;
      const mark=meta.marks.find(p=>p.id===a.id);
      if(mark)showMark(mark);
      else jumpAt(a.anchor[0],a.anchor[1],a.title,69,a.anchor[2]+2);
      study.open(a.key,dest.plane);
      break;
    }
  }
}
