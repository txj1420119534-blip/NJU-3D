// A second pass over the audited enamel plate. Keep the wheel treads separate
// from the post coating and the yellow sleeves separate from the pavement.
// No site coordinates are changed. All lengths are in metres.
'use strict'
const {readGate,writer,png,rgb8}=require('./gatebytes6.cjs')
const {field,rand,roadSample}=require('./gatelacquer6.cjs')
const {rgb444}=require('./gate4446.cjs')

function smooth(a,b,v){
  const x=Math.max(0,Math.min(1,(v-a)/(b-a)))
  return x*x*(3-2*x)
}
function channels(n,length,base,orm,height,amount=1){
  const normal=new Uint8Array(n*n*3),k=amount*n*1e-6/(2*length)
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const i=y*n+x,p=3*i
    const a=(height[y*n+(x+n-1)%n]-height[y*n+(x+1)%n])*k
    const b=(height[(y+n-1)%n*n+x]-height[(y+1)%n*n+x])*k
    const f=127.5/Math.sqrt(1+a*a+b*b)
    normal[p]=rgb8(127.5+f*a);normal[p+1]=rgb8(127.5+f*b);normal[p+2]=rgb8(127.5+f)
  }
  return [base,normal,orm]
}
function renderCoat(source,n){
  // A 1 m seamless sample. Preserve the concrete's broad rain streaks from
  // the earlier grey_plaster plate. Rebuild its grain in physical relief.
  const base=new Uint8Array(n*n*3),orm=new Uint8Array(n*n*3),height=new Float32Array(n*n)
  const wash=field(n,0x64b54811,24,5),trowel=field(n,0x791beb1d,48,71)
  const coarse=field(n,0x823821a2,127,151),sand=field(n,0xcda34a18,350,364)
  const pore=field(n,0xf97edf21,245),dust=field(n,0x698f02ae,617)
  const random=rand(0x6a2977fe)
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const i=y*n+x,j=i*3,d=random()*2-1
    const tone=roadSample(source,x,y,n,0),micro=.59*sand[i]+.21*d+.2*dust[i]
    const hole=smooth(.57,.825,.66*pore[i]+.24*coarse[i]+.11*trowel[i]+.22*micro)
    const pit=smooth(.48,.92,.62*dust[i]+.3*d+.16*sand[i])
    const rain=smooth(.23,.91,.65*wash[i]+.2*Math.min(1,(217-tone)/18)+.22*trowel[i])
    const grit=.56*micro+.33*coarse[i]+.11*trowel[i]
    const c=tone+19*grit+3*d-5*rain-37*hole-16*pit
    base[j]=rgb8(c);base[j+1]=rgb8(c-.8*coarse[i]);base[j+2]=rgb8(c-2.8*coarse[i]-2*rain)
    height[i]=130*trowel[i]+78*coarse[i]+103*micro+32*dust[i]+9*d-470*hole-140*pit
    orm[j]=rgb8(250+6*grit-83*hole-38*pit)
    orm[j+1]=rgb8(191+17*grit+9*trowel[i]-11*rain+34*hole+13*pit)
    orm[j+2]=255
  }
  return channels(n,1,base,orm,height)
}
function smallParts(wheel){
  const n=512,base=new Uint8Array(n*n*3),orm=new Uint8Array(n*n*3),height=new Float32Array(n*n)
  const oil=field(n,0x72013156,11),chips=field(n,0xa9625ef1,111),fibre=field(n,0x12f39270,42,94)
  const grain=field(n,0x9a68d954,227),rng=rand(wheel?0xb31de991:0x534d4754)
  for(let i=0;i<n*n;i++){
    const j=i*3,d=rng()*2-1,g=.55*grain[i]+.45*d
    if(wheel){
      const chalk=smooth(.16,.83,.58*oil[i]+.24*chips[i]+.3*g)
      const pore=smooth(.55,.95,.67*chips[i]+.25*g+.18*fibre[i])
      const tone=205+36*chalk+14*g+11*fibre[i]-58*pore
      base[j]=rgb8(tone+9*chalk);base[j+1]=rgb8(tone+2*chalk);base[j+2]=rgb8(tone-11*chalk)
      height[i]=79*chips[i]+23*fibre[i]+32*g-123*pore
      orm[j]=rgb8(255-72*pore);orm[j+1]=rgb8(187+15*oil[i]+22*g+24*chalk)
    }else{
      const nick=smooth(.56,.97,.56*g+.44*chips[i]+.27*oil[i])
      const tone=237+10*g+6*oil[i]+5*fibre[i]-66*nick
      base[j]=rgb8(tone);base[j+1]=rgb8(tone-10*nick);base[j+2]=rgb8(tone-38*nick)
      height[i]=12*fibre[i]+10*g+19*chips[i]-98*nick
      orm[j]=rgb8(255-42*nick);orm[j+1]=rgb8(100+12*oil[i]+19*g+26*nick)
    }
    orm[j+2]=255
  }
  return channels(n,wheel? .365:.15625,base,orm,height)
}
function insertImages(m,out,planes,n,kind,replace=false){
  const first=replace?3:m.textures.length
  for(let j=0;j<3;j++){
    const name='G06_'+kind+'_'+['Albedo','Normal','ORM'][j]
    const bufferView=out.add(png(n,n,planes[j]))
    if(replace){
      const t=m.textures[first+j],im=m.images[t.source]
      if(t.source!==first+j||!im.name.startsWith('G06_render_'))throw Error('wrong plaster')
      // Keep every original byte. Move only the three image descriptors to
      // their new offsets so there are no orphan textures or accessors.
      m.bufferViews[im.bufferView]=m.bufferViews.pop()
      im.name=name;t.name=name;im.mimeType='image/png'
    }else{
      const source=m.images.push({name,bufferView,mimeType:'image/png'})-1
      m.textures.push({name,sampler:0,source})
    }
  }
  return first
}
function extraMaterial(m,out,wheel){
  const tag=wheel?'rubber':'sleeve',i=insertImages(m,out,smallParts(wheel),512,tag)
  const p={metallicFactor:0,roughnessFactor:1,baseColorFactor:wheel?[.035,.031,.029,1]:[.94,.605,.088,1],
    baseColorTexture:{index:i},metallicRoughnessTexture:{index:i+2}}
  const data={name:'gulou_mat_hankou_'+tag+'_06',doubleSided:true,pbrMetallicRoughness:p,
    normalTexture:{index:i+1,scale:wheel? .9:.76},occlusionTexture:{index:i+2,strength:.66},
    extras:{gulouSurface:tag,fromSlot:wheel?93:939,metresPerTile:wheel? .365:.15625}}
  if(!wheel)data.extensions={KHR_materials_clearcoat:{
    clearcoatFactor:.32,clearcoatRoughnessFactor:.235,clearcoatNormalTexture:{index:i+1,scale:.36}}}
  return m.materials.push(data)-1
}
// Split contiguous index ranges without duplicating positions or changing draw
// order, even when the two original index ranges are interleaved (west / east).
function partition(g,out,prim,material,factor,wheel){
  const {m,attr}=g,ids=attr(prim.indices),pos=attr(prim.attributes.POSITION)
  const uv=attr(prim.attributes.TEXCOORD_0),s=new Float32Array(uv.length)
  for(let i=0;i<uv.length;i++)s[i]=uv[i]*factor
  const view=out.add(new Uint8Array(s.buffer),34962)
  const tex=m.accessors.push({bufferView:view,componentType:5126,type:'VEC2',count:s.length/2})-1
  const old=m.accessors[prim.indices],pieces=[]
  if(old.componentType!==5123||old.type!=='SCALAR'||old.byteOffset)throw Error('index format')
  let start=0,prev=null,moved=0
  const emit=stop=>{
    const accessor={...old,byteOffset:2*start,count:stop-start}
    const part={...prim,attributes:{...prim.attributes}}
    if(start===0)m.accessors[prim.indices]=accessor
    else part.indices=m.accessors.push(accessor)-1
    if(prev){part.material=material;part.attributes.TEXCOORD_0=tex;moved+=(stop-start)/3}
    pieces.push(part);start=stop
  }
  for(let i=0;i<ids.length;i+=3){
    let count=0
    for(let j=0;j<3;j++){
      const k=3*ids[i+j]
      if(wheel?pos[k+2]<0:pos[k+1]>.4)count++
    }
    if(count!==0&&count!==3)throw Error('triangle crosses split')
    if(i&&prev!==!!count)emit(i)
    prev=!!count
  }
  emit(ids.length)
  if(moved!==(wheel?864:720))throw Error('site part count')
  return pieces
}
function separate(bytes,n=1024){
  const g=readGate(bytes),m=g.m,out=writer(g)
  if(m.images.length!==24||m.materials.length!==24||![1024,2048].includes(n))throw Error('enamel input')
  const albedo=rgb444(g.view(m.images[3].bufferView)).data
  insertImages(m,out,renderCoat(albedo,n),n,'mineral',true)
  const wall=m.materials[7]
  if(wall.extras.slot!==933||wall.extras.metresPerTile!==1)throw Error('plaster anchor')
  wall.normalTexture.scale=.96;wall.extras.gulouSurface='mineral'
  wall.occlusionTexture.strength=.79;wall.pbrMetallicRoughness.roughnessFactor=1
  const wheel=extraMaterial(m,out,true),sleeve=extraMaterial(m,out,false)
  m.meshes[0].primitives=m.meshes[0].primitives.flatMap(p=>
    p.material===5?partition(g,out,p,wheel,2,true):
    p.material===13?partition(g,out,p,sleeve,16,false):[p])
  m.asset.extras.finishStudy.secondPass={wallPixels:n,sleeve:720,tyre:864,
    reference:'Estimated PBR response. Sleeve coating does not simulate true retroreflection.'}
  return out.pack()
}
module.exports={renderCoat,smallParts,separate}
