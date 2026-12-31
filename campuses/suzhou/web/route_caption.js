// The route selector always carries the full name. On a compact display
// the active label and only the active label can use a shorter caption.
const shortRouteNames=new Map([
  ['topwalk','南雍楼 · 五层至花园'],
  ['highhall','天枢楼 · 折窗阅览厅']
]);
function writeWalkTitle(title){
  const tag=$('title');
  const line=meta.indoor?.find(t=>t.title===title||
    (t.title===tag.title&&tag.textContent===title&&shortRouteNames.get(t.key)===title));
  if(line){
    tag.title=line.title;
    tag.dataset.walkLabel=line.key;
    tag.textContent=(window.innerWidth<=426&&shortRouteNames.get(line.key))||line.title;
  }else{
    if(tag.dataset.walkLabel){
      if(meta.indoor?.find(t=>t.key===tag.dataset.walkLabel)?.title===tag.title)tag.title='';
      delete tag.dataset.walkLabel;
    }
    tag.textContent=title;
  }
}
window.addEventListener('resize',()=>{
  const tag=$('title'),key=tag.dataset.walkLabel;
  if(!key)return;
  const full=meta.indoor.find(t=>t.key===key).title;
  if(tag.title===full&&(tag.textContent===full||tag.textContent===shortRouteNames.get(key)))
    writeWalkTitle(full);
});
