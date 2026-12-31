// Rebuild a plane tree sleeve and its transfer maps on an empty path.
'use strict'
const fs=require('node:fs'),path=require('node:path')
const {createHash}=require('node:crypto')
const {skin}=require('./planebark6.cjs')
const {build,open,packageKit,checkKit}=require('./planeasset6.cjs')
const {proof}=require('./planephoto6.cjs')
const {plan,mesh,audit}=require('./planetree6.cjs')
function census(){
  const controls=[]
  for(let seed=0;seed<8;seed++){
    const data=plan(seed),a=audit(data,mesh(data,1)),b=audit(data,mesh(data,7))
    controls.push({seed,rise:data.rise,patches:data.patches.length,control:a,studio:b})
  }
  return controls
}
function issue(dir,w=2048,mode='photos',tree=0){
  if(!dir||fs.existsSync(dir)||![256,512,1024,2048].includes(w)||
     !['photos','model','kit','both'].includes(mode)||!Number.isInteger(tree)||tree<0||tree>7||
     (mode==='photos'&&(w!==2048||tree)))throw Error('node planeport6.cjs NEW_DIR [2048] [photos|both|model|kit] [0..7]')
  const controls=census(),files={}
  const report={controls,files,width:w,height:w*1.5,seed:60922,tree}
  fs.mkdirSync(dir)
  const emit=(name,bytes)=>{
    fs.writeFileSync(path.join(dir,name),bytes,{flag:'wx'})
    files[name]={sha256:createHash('sha256').update(bytes).digest('hex'),bytes:bytes.length}
    console.log(name,files[name])
  }
  const s=skin(w,w*1.5,report.seed)
  if(mode!=='kit'){
    const {glb,stats}=build(s,tree,7),checked=open(glb)
    for(const channel of ['a','n','o'])if(!s[channel].every((v,k)=>v===checked.model.coat[0][channel][k]))
      throw Error('Embedded map drift')
    report.geometry=stats
    emit('Platanus.glb',glb)
    if(mode==='photos'){
      report.stills={}
      for(const [name,label] of [['Platanus-Grove.jpg','board'],['Platanus-Bole.jpg','hero']]){
        const {bytes,hits,shots,options}=proof(checked,label,console.log)
        emit(name,bytes);report.stills[name]={hits,shots,options}
      }
    }
  }
  if(mode!=='model'){
    const {bytes,manifest}=packageKit(s,tree)
    report.kit=checkKit(bytes,s)
    report.range=manifest.heightRange
    emit('Platanus.zip',bytes)
  }
  if(mode==='photos'){
    const {macro,protect,reframed,closeup,options,shot,detailKit,verifyDetail}=require('./planemicro6.cjs')
    const tile=macro(),bounds=protect(reframed(tile))
    const {bytes,hits}=closeup(tile)
    report.stills['Platanus-Lime.jpg']={options,shot,hits,bounds}
    emit('Platanus-Lime.jpg',bytes)
    const insert=detailKit(tile)
    verifyDetail(insert,tile)
    emit('Platanus-Lime.zip',insert)
  }
  fs.writeFileSync(path.join(dir,'Platanus.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'})
  return report
}
if(require.main===module)issue(process.argv[2],Number(process.argv[3]||2048),process.argv[4],Number(process.argv[5]||0))
module.exports={issue,census}
