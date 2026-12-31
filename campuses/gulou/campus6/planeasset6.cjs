// A bark study in local metres. The mesh stops at the first fork. It is
// intentionally an open sleeve that can be compared to the source rings.
'use strict'
const {writer,png,utf,unutf,align,concat,deflateStore,u32be,crc32}=require('./gatebytes6.cjs')
const {plan,mesh,audit,ringT,top,span,N}=require('./planetree6.cjs')
const {bundle}=require('./gatepack6.cjs')
const {min,max,round}=Math
function check(ok,msg){if(!ok)throw Error(msg)}
const pngMagic=new Uint8Array([137,80,78,71,13,10,26,10])
function shortPNG(w,h,data){
  check(data.length===2*w*h,'Height field')
  const chunk=(s,bytes)=>{
    const part=concat([utf(s),bytes])
    return concat([u32be(bytes.length),part,u32be(crc32(part))])
  }
  const row=w*2,raw=new Uint8Array((row+1)*h)
  for(let i=0;i<h;i++)raw.set(data.subarray(i*row,(i+1)*row),i*(row+1)+1)
  return concat([pngMagic,chunk('IHDR',concat([u32be(w),u32be(h),new Uint8Array([16,0,0,0,0])])),
    chunk('IDAT',deflateStore(raw)),chunk('IEND',new Uint8Array(0))])
}
function checkPNG(bytes,w,h,mode=3){
  // Read only our own no-filter, stored DEFLATE PNGs. mode 2 denotes
  // one unsigned 16 bit sample in network byte order.
  const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.length)
  check(pngMagic.every((b,i)=>bytes[i]===b)&&d.getUint32(16)===w&&d.getUint32(20)===h&&
    d.getUint16(24)===({2:0x1000,3:0x0802,4:0x0806})[mode]&&!(bytes[26]|bytes[27]|bytes[28]),'PNG layout')
  let p=8,src
  for(const name of ['IHDR','IDAT','IEND']){
    const len=d.getUint32(p),q=p+8+len
    check(q+4<=bytes.length&&unutf(bytes.subarray(p+4,p+8))===name&&
      d.getUint32(q)===crc32(bytes.subarray(p+4,q)),'PNG '+name)
    if(name==='IDAT')src=bytes.subarray(p+8,q)
    p=q+4
  }
  check(p===bytes.length&&src[0]===120&&src[1]===1,'PNG framing')
  const row=w*mode,data=new Uint8Array(row*h)
  let k=2,col=0,i=0,c0=1,c1=0,last
  do{
    last=src[k++]
    const len=src[k]+256*src[k+1],not=src[k+2]+256*src[k+3]
    check((last===0||last===1)&&len+not===65535&&k+len+8<=src.length,'Stored block')
    k+=4
    for(let end=k+len;k<end;k++){
      const b=src[k]
      c0=(c0+b)%65521;c1=(c1+c0)%65521
      if(!col)check(b===0,'PNG filter')
      else data[i++]=b
      if(++col>row)col=0
    }
  }while(!last)
  check(!col&&k+4===src.length&&i===data.length&&new DataView(src.buffer,src.byteOffset+k,4).getUint32(0)===c1*65536+c0,'Adler32')
  return data
}
const labels=['BaseColor_sRGB','UE_ORM','NormalGL','NormalDX','HDRP_Mask','Relief16']
function profile(s,data,subdiv){
  return {id:'G06_Platanus',width:s.w,height:s.h,tree:data.seed,surface:s.seed,subdiv,
    units:'metres',range:'local trunk only, open below ground and at fork',
    source:'campuses/gulou/campus6/platanus.py',ringHeights:ringT,top,span,N,
    uv:'U around bole [0,1] repeat, V down [0,1] clamp. V = (top - ringHeight) / span',
    decodeHeight:'Relief16, linear metres = R/65535 * 0.012 - 0.006, no displacement applied',
    placement:'X east, Y up, Z south. Plant origin at (0,0,0), no site transform.',
    basis:'Authored tangents. Bitangent = cross(N,T) points up. NormalGL green positive up.',
    evidence:'Existing parametric control rings. Colour, roughness, relief and chalk weathering are inferred.'}
}
function build(s,seed=0,subdiv=7){
  const data=plan(seed),part=mesh(data,subdiv),stats=audit(data,part)
  const {w,h}=s,extras={...profile(s,data,subdiv),nx:part.nx,rows:part.rows}
  check(w>8&&h>8&&w<=4096&&h<=6144,'Map dimensions')
  const mat={name:'G06_Platanus',pbrMetallicRoughness:{baseColorTexture:{index:0},
    metallicRoughnessTexture:{index:1},metallicFactor:0,roughnessFactor:1},
    normalTexture:{index:2},occlusionTexture:{index:1}}
  const name='G06_Platanus_'+seed+'_L'+subdiv
  const m={asset:{version:'2.0',generator:'NJU Gulou / planeasset6',extras},scene:0,scenes:[{nodes:[0]}],
    nodes:[{mesh:0,name}],meshes:[],accessors:[],buffers:[{}],bufferViews:[],materials:[mat],
    samplers:[{magFilter:9729,minFilter:9987,wrapS:10497,wrapT:33071}],textures:[],images:[]}
  const out=writer({m,data:new Uint8Array()})
  function add(a,width,position=false){
    const indices=width===1,buf=out.add(new Uint8Array(a.buffer,a.byteOffset,a.byteLength),indices?34963:34962)
    const attr={bufferView:buf,componentType:indices?5125:5126,count:a.length/width,type:indices?'SCALAR':'VEC'+width}
    if(position){
      const lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x)
      for(let j=0;j<a.length;j++){lo[j%3]=min(lo[j%3],a[j]);hi[j%3]=max(hi[j%3],a[j])}
      attr.min=lo;attr.max=hi
    }
    return m.accessors.push(attr)-1
  }
  const attributes={POSITION:add(part.p,3,true),NORMAL:add(part.n,3),TANGENT:add(part.t,4),TEXCOORD_0:add(part.uv,2)}
  m.meshes.push({name,primitives:[{attributes,indices:add(part.i,1),material:0}]})
  for(const [j,channel] of [s.a,s.o,s.n].entries()){
    m.images.push({mimeType:'image/png',bufferView:out.add(png(w,h,channel)),name:labels[j]})
    m.textures.push({sampler:0,source:j})
  }
  return {glb:out.pack(),stats,extras}
}
function open(bytes){
  const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.length)
  const u=k=>d.getUint32(k,true),len=u(12)
  check(u(0)===0x46546c67&&u(4)===2&&u(8)===bytes.length&&u(16)===0x4e4f534a&&
    len%4===0&&len<65000&&u(24+len)===0x004e4942&&28+len+u(20+len)===bytes.length,'GLB')
  const m=JSON.parse(unutf(bytes.subarray(20,20+len))),e=m.asset.extras,bin=bytes.subarray(28+len)
  check(m.buffers.length===1&&m.buffers[0].byteLength===bin.length&&e.id==='G06_Platanus'&&
    m.meshes.length===1&&m.nodes.length===1&&m.nodes[0].mesh===0&&m.materials.length===1,'Tree layout')
  let offset=0
  const buffers=m.bufferViews.map(v=>{
    check(v.buffer===0&&v.byteOffset===offset&&v.byteLength>0&&offset+v.byteLength<=bin.length,'GLB offsets')
    const b=bin.subarray(offset,offset+v.byteLength)
    offset+=align(v.byteLength);return b
  })
  check(offset===bin.length,'GLB padding')
  const primitive=m.meshes[0].primitives[0],a=primitive.attributes
  function read(index,width){
    const q=m.accessors[index],v=buffers[q.bufferView],T=width===1?Uint32Array:Float32Array
    check(!q.byteOffset&&v.length===q.count*width*4&&q.componentType===(width===1?5125:5126)&&
        q.type===(width===1?'SCALAR':'VEC'+width),'Mesh layout')
    return new T(v.buffer,v.byteOffset,v.length/4)
  }
  const part={p:read(a.POSITION,3),t:read(a.TANGENT,4),n:read(a.NORMAL,3),uv:read(a.TEXCOORD_0,2),
    i:read(primitive.indices,1),nx:e.nx,rows:e.rows}
  const ref=plan(e.tree),other=mesh(ref,e.subdiv),stats=audit(ref,part)
  for(const k of ['p','n','uv','t','i']){
    const v=other[k],test=part[k]
    check(v.length===test.length&&v.every((q,i)=>Math.abs(q-test[i])<=(k==='i'?0:.000002)),'Mesh drift '+k)
  }
  const {width:w,height:h}=e,mat=m.materials[0],p=mat.pbrMetallicRoughness
  check(w>8&&h>8&&w<=4096&&h<=6144&&p.metallicFactor===0&&p.roughnessFactor===1&&
    mat.occlusionTexture.index===p.metallicRoughnessTexture.index&&m.samplers[0].wrapS===10497&&
    m.samplers[0].wrapT===33071,'Material layout')
  function map(tex,index){
    const ref=m.textures[tex.index],im=m.images[ref.source]
    check(ref.sampler===0&&im.mimeType==='image/png'&&im.name===labels[index],'Material channel')
    return checkPNG(buffers[im.bufferView],w,h)
  }
  const s={w,h,seed:e.surface,wrap:true,a:map(p.baseColorTexture,0),o:map(mat.occlusionTexture,1),n:map(mat.normalTexture,2)}
  return {model:{parts:[part],coat:[s]},stats,extras:e}
}
function packageKit(s,seed=0){
  const {w,h}=s,info=profile(s,plan(seed),1),files=[]
  const step=.012/65535
  let low=Infinity,high=-Infinity
  const append=(i,b)=>files.push([labels[i]+'.png',b])
  for(const [i,c] of [s.a,s.o,s.n].entries())append(i,png(w,h,c))
  {
    const dx=s.n.slice()
    for(let i=1;i<dx.length;i+=3)dx[i]=255-dx[i]
    append(3,png(w,h,dx))
  }
  {
    const hdrp=new Uint8Array(4*w*h)
    for(let k=0,j=0;k<hdrp.length;k+=4,j+=3){
      hdrp[k]=s.o[j+2];hdrp[k+1]=s.o[j];hdrp[k+2]=255;hdrp[k+3]=255-s.o[j+1]
    }
    append(4,png(w,h,hdrp,4))
  }
  {
    const buf=new Uint8Array(w*h*2)
    for(let k=0;k<w*h;k++){
      const value=s.height[k],q=round((value+.006)/step)
      check(q>=0&&q<=65535,'Height range')
      buf[2*k]=q>>>8;buf[2*k+1]=q
      low=min(low,value);high=max(high,value)
    }
    append(5,shortPNG(w,h,buf))
  }
  const manifest={...info,heightRange:[low,high],treeControls:Array.from({length:8},(_,seed)=>{
    const a=plan(seed)
    return {seed,nodes:a.nodes,flakes:a.patches.length}
  })}
  files.push(['manifest.json',utf(JSON.stringify(manifest)+'\n')])
  files.push(['README.txt',utf([
    '南京大学鼓楼校区 · 法桐近景 · 路树下部树干',
    '局部坐标，米。配套 platanus.py 九圈截面。U 周向循环，V 沿高度向下。图像上端对应树冠方向。',
    'BaseColor_sRGB 按 sRGB。其余使用线性数据。NormalGL 使用 +Y，NormalDX 使用 -Y。二选一。',
    'UE_ORM 的 RGB 分别为环境遮蔽、粗糙度、金属度。HDRP_Mask 的 RGBA 分别为金属度、遮蔽、1、光滑度。',
    'Relief16 为无符号灰度。归一化后乘 0.012 再减 0.006 得米。全量法线已含这层起伏。',
    '如做真实置换，请分频处理法线，避免表面重复增强调制。原模型的枝、叶、根独立保留。',
    'manifest.json 记录贴图规格与 8 套局部控制点。nodes 坐标沿用 Blender，X 东 Y 北 Z 上。',
    '外观为程序推定，不能用作树木实测数据。引擎内的颜色空间和法线方向需复核。',''
  ].join('\n'))])
  return {bytes:bundle(files),manifest}
}
function checkKit(bytes,s){
  const d=new DataView(bytes.buffer,bytes.byteOffset,bytes.length),n=bytes.length
  const u=k=>d.getUint32(k,true),v=k=>d.getUint16(k,true)
  check(u(n-22)===0x06054b50&&v(n-12)===8&&u(n-10)+u(n-6)===n-22,'Kit footer')
  let k=u(n-6),p=0,error=0
  const w=s.w,h=s.h,names=labels.map(q=>q+'.png').concat('manifest.json','README.txt')
  for(let i=0;i<8;i++){
    check(u(k)===0x02014b50&&u(p)===0x04034b50&&u(k+42)===p&&v(k+10)===0&&v(p+8)===0,'Kit directory')
    const len=u(p+18),a=p+30+v(p+26),b=bytes.subarray(a,a+len)
    check(len===u(k+24)&&u(k+16)===u(p+14)&&u(k+16)===crc32(b)&&
      unutf(bytes.subarray(p+30,a))===names[i]&&unutf(bytes.subarray(k+46,k+46+v(k+28)))===names[i],'Kit checksums')
    if(i<6){
      const raw=checkPNG(b,w,h,[3,3,3,3,4,2][i])
      if(i<3){
        const orig=[s.a,s.o,s.n][i]
        check(raw.every((v,j)=>v===orig[j]),'Master pixels')
      }
      if(i===3)check(raw.every((v,j)=>v===(j%3===1?255-s.n[j]:s.n[j])),'DirectX pixels')
      if(i===4)for(let j=0,l=0;j<raw.length;j+=4,l+=3)
        check(!raw[j]&&raw[j+1]===s.o[l]&&raw[j+2]===255&&raw[j+3]===255-s.o[l+1],'HDRP pixels')
      if(i===5)for(let j=0;j<s.height.length;j++)
        error=max(error,Math.abs((raw[2*j]*256+raw[2*j+1])*.012/65535-.006-s.height[j]))
    }
    if(i===6)check(JSON.parse(unutf(b)).treeControls.length===8,'Controls')
    k+=46+v(k+28);p=a+len
  }
  check(k===n-22&&p===u(n-6)&&error<=.00601/65535,'Kit length or height')
  return {error,bytes:n,files:names}
}
module.exports={checkPNG,profile,build,open,packageKit,checkKit}
