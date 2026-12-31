// Convert seven metric finish patterns into eight engine colourways.
// The three glTF map factors are built into each pixel. Geometry vertex colours
// are separate so that these maps remain tileable.
'use strict'
const {readGate,utf,concat,crc32,png,rgb8}=require('./gatebytes6.cjs')
const {readStoredPNG}=require('./gateshade6.cjs')
const slots=[20,19,7,5,25,24,13,18]
const labels=['gilt','red-lacquer','plaster','post','yellow-sleeve','tyre','yellow-paint','white-paint']
const shapes=['gilt','lacquer','mineral','powder','sleeve','rubber','stripe','stripe']
const filenames=['BaseColor_sRGB','NormalGL','NormalDX','UE_ORM','HDRP_Mask']
const linear=new Float64Array(256)
for(let i=0;i<256;i++)linear[i]=i/255<=.04045?i/3294.6:((i/255+.055)/1.055)**2.4
const encode=v=>rgb8((v<=.0031308?v*12.92:1.055*v**(1/2.4)-.055)*255)
function bundle(files){
  // PKZIP store, UTF-8, deterministic date 1980-01-01.
  const local=[],central=[],seen=new Set()
  let pos=0,indexSize=0
  const u16=x=>new Uint8Array([x,x>>>8])
  const u32=x=>new Uint8Array([x,x>>>8,x>>>16,x>>>24])
  for(const [name,payload] of files){
    const path=utf(name),size=payload.length,crc=crc32(payload)
    if(!/^[A-Za-z0-9_.\/-]+$/.test(name)||name.startsWith('/')||name.includes('..')||
       seen.has(name)||!path.length||path.length>65535||size>0xffffffff)throw Error('Bad entry')
    seen.add(name)
    const header=[u16(20),u16(0x800),u16(0),u16(0),u16(33),u32(crc),u32(size),u32(size),u16(path.length),u16(0)]
    const block=concat([u32(0x04034b50),...header,path])
    const entry=concat([u32(0x02014b50),u16(20),...header,u16(0),u16(0),u16(0),u32(0),u32(pos),path])
    local.push(block,payload);central.push(entry);pos+=block.length+size;indexSize+=entry.length
  }
  if(pos+indexSize>0xffffffff||files.length>65535)throw Error('Too large')
  return concat([...local,...central,u32(0x06054b50),u16(0),u16(0),u16(files.length),u16(files.length),
    u32(indexSize),u32(pos),u16(0)])
}
function unpack(g,index){
  const m=g.m,slot=slots[index],mat=m.materials[slot],p=mat.pbrMetallicRoughness
  if(mat.extras.gulouSurface!==shapes[index])throw Error('Unknown finish')
  const sample=t=>{
    const im=m.images[m.textures[t.index].source]
    if(im.mimeType!=='image/png')throw Error('Expected authored PNG')
    return readStoredPNG(g.view(im.bufferView))
  }
  const a=sample(p.baseColorTexture),n=sample(mat.normalTexture),r=sample(p.metallicRoughnessTexture)
  if(n.width!==r.width||a.width!==r.width||mat.occlusionTexture.index!==p.metallicRoughnessTexture.index)
    throw Error('Mismatch')
  return {a,n,r,slot,mat,p,side:a.width}
}
function planes(layer){
  const {a,n,r,mat,p,side}=layer,count=side*side
  const out=filenames.map((_,i)=>new Uint8Array(count*(i===4?4:3)))
  const [pigment,gl,dx,orm,mask]=out
  const table=p.baseColorFactor.slice(0,3).map(q=>Uint8Array.from(linear,v=>encode(v*q)))
  const scale=mat.normalTexture.scale??1,weight=mat.occlusionTexture.strength??1
  for(let i=0,j=0,k=0;i<count;i++,j+=3,k+=4){
    pigment[j]=table[0][a.data[j]];pigment[j+1]=table[1][a.data[j+1]];pigment[j+2]=table[2][a.data[j+2]]
    const x=(n.data[j]-127.5)*scale,y=(n.data[j+1]-127.5)*scale,z=n.data[j+2]-127.5
    const f=127.5/Math.max(.01,Math.sqrt(x*x+y*y+z*z))
    dx[j]=gl[j]=rgb8(127.5+x*f);gl[j+1]=rgb8(127.5+y*f)
    dx[j+1]=255-gl[j+1];dx[j+2]=gl[j+2]=rgb8(127.5+z*f)
    mask[k+1]=orm[j]=rgb8(255-(255-r.data[j])*weight)
    orm[j+1]=rgb8(r.data[j+1]*p.roughnessFactor)
    mask[k]=orm[j+2]=rgb8(r.data[j+2]*p.metallicFactor)
    mask[k+2]=255;mask[k+3]=255-orm[j+1]
  }
  return out
}
const note=[
  '南京大学鼓楼校区 · 汉口路校门 · 可平铺材质',
  '与 Mineral 和 Roadside 版配套。8 种颜色，7 组表面，含路面黄、白漆两种底色。现场参数为估算。',
  'BaseColor_sRGB 使用 sRGB。已在线性空间乘过底色系数，再编码为 sRGB。材质底色乘数设白色，模型带 COLOR_0 时再乘线性顶点色。',
  '其余为线性数据。NormalGL 用正绿轴，NormalDX 用反绿轴。二选一，切线空间强度 1，勿再翻转绿通道。',
  'UE_ORM 按 R 遮蔽、G 粗糙度、B 金属度接线。关闭 sRGB。',
  'HDRP_Mask 按 R 金属度、G 遮蔽、B 细节遮罩 1、A 光滑度接线。保留 Alpha，关闭 sRGB，使用完整 0 到 1 重映射。',
  '法线强度、遮蔽强度、粗糙度和金属度乘数已写入像素。勿重复应用。使用 UV0 和平铺采样。metresPerTile 为图案标称长度。',
  '各向异性和清漆为材质层参数。参见 manifest.json，角度为弧度。独立清漆法线可从原 GLB 读取。',
  '没有预烘焙方向光、阴影和环境反射。亮度取决于环境贴图、曝光和色彩管理。引擎中需检查切线和顶点色导入。',
  '贴图为本项目生成或基于 Poly Haven CC0 通用样本加工。来源见仓库 campuses/gulou/campus6/patina6.json。',
  'NJU-3D / Gulou 06 / Han Kou Road. Material estimates. No on-site reflectance measurements.',
  'https://github.com/txj1420119534-blip/NJU-3D  |  https://polyhaven.com/license',
  ''
].join('\n')
function kit(bytes,notify=()=>{}){
  const g=readGate(bytes)
  if(!g.m.asset.extras.finishStudy?.secondPass||g.m.images.length!==30)throw Error('Mineral or Roadside required')
  const files=[],layers=[]
  for(let i=0;i<slots.length;i++){
    notify(i,slots.length)
    const layer=unpack(g,i),maps=planes(layer),s=layer.side,root='G06_'+labels[i]
    const m=layer.mat,coat=m.extensions?.KHR_materials_clearcoat,an=m.extensions?.KHR_materials_anisotropy
    const paths={}
    for(let j=0;j<maps.length;j++){
      const label=filenames[j],file=root+'/'+root+'_'+label+'.png'
      files.push([file,png(s,s,maps[j],j===4?4:3)])
      paths[label]=file
    }
    layers.push({slot:layer.slot,material:m.name,surface:shapes[i],metresPerTile:m.extras.metresPerTile,
      pixels:s,uv:0,repeat:true,paths,
      multiplyVertexColor:g.m.meshes.some(q=>q.primitives.some(v=>v.material===layer.slot&&v.attributes.COLOR_0!=null)),
      anisotropy:an,coat:coat?{factor:coat.clearcoatFactor,roughness:coat.clearcoatRoughnessFactor,
        glbNormalIndex:coat.clearcoatNormalTexture.index,normalScaleInGLB:coat.clearcoatNormalTexture.scale}:undefined})
  }
  files.push(['manifest.json',utf(JSON.stringify({units:'metres',factorsInPixels:true,layers},null,2)+'\n')])
  files.push(['README.txt',utf(note)])
  notify(slots.length,slots.length)
  return {bytes:bundle(files),layers}
}
module.exports={slots,labels,filenames,bundle,unpack,planes,kit}
