// Browser and Node share these functions. Input is the fixed Hankou asset
// embedded in the published evidence page. Never evaluate the input page.
'use strict'
const {inflate,checksum}=require('./gateoffline6.cjs')
const {retouch}=require('./gatelacquer6.cjs')
const {separate}=require('./gatecoat6.cjs')
const {roadside}=require('./gateroad6.cjs')
const {kit}=require('./gatepack6.cjs')
const records={
  Source:[4243040,'9fbbc5c02bc1b5ebb803a9a04a63adc4eaea5fde3f6fe42a44b55c2f7a78d79e'],
  Enamel:[42095884,'a6ce177244254d70a6ed101245a15efbd757362f620ee2477e65a5a32342416b'],
  Mineral:[56311068,'3146d41b583bed5ba2401e80f0b98aa3949560f0fa11b399e3c85e9d05af8a0b'],
  Roadside:[61648776,'e4162ac671a49a17b576d48851a22b5eeed2ba656838d121168a5dbeab69dd0d'],
  PBR:[109111788,'bec42ba35740bfafc16e5433797799e015ea9d1d09461f3646ec30477b699301']
}
function base64(s){
  if(typeof Uint8Array.fromBase64==='function')return Uint8Array.fromBase64(s)
  const binary=atob(s),out=new Uint8Array(binary.length)
  for(let i=0;i<binary.length;i++)out[i]=binary.charCodeAt(i)
  return out
}
function assemble(kind,payload,notify=()=>{}){
  if(!Object.prototype.hasOwnProperty.call(records,kind)||payload.length!==1823120)throw Error('版本或数据长度异常')
  notify(2,'读取校门模型')
  let value=inflate(base64(payload),records.Source[0])
  if(checksum(value)!==records.Source[1])throw Error('源模型校验未通过')
  if(kind!=='Source'){
    notify(10,'生成金字、红漆和地面漆')
    value=retouch(value,1024,(_,maps)=>{if(!maps.length)throw Error('缺少材质')})
    if(kind!=='Enamel'){
      notify(48,'生成抹灰、警示环和轮胎材质')
      value=separate(value)
      if(kind==='Roadside'){
        notify(73,'组装路桩和伸缩门底座')
        value=roadside(value).glb
      }else if(kind==='PBR'){
        value=kit(value,i=>notify(62+i*3,'整理贴图 '+Math.min(i+1,8)+' / 8')).bytes
      }
    }
  }
  notify(90,'核对文件完整性')
  const [length,expected]=records[kind],sha256=checksum(value)
  if(value.length!==length||sha256!==expected)throw Error('文件校验未通过。请使用较新的 Chromium 浏览器或仓库里的 Node 命令。')
  const ext=kind==='PBR'?'.zip':'.glb'
  const file='Gulou-Hankou-'+kind+ext
  notify(100,'文件已就绪')
  return {value,file,sha256}
}
module.exports={records,assemble}
