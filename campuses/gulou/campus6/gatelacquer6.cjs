// Han Kou Road, Gulou VI. Tile lengths and pigment anchors come from Bench.glb.
// The surface relief and optical constants below are art direction, not measurements.
'use strict'
const {readGate,writer,png,rgb8}=require('./gatebytes6.cjs')
const {rgb444}=require('./gate4446.cjs')
const recipes={
  gilt:{slot:931,length:.26,metal:.91,normal:1,ao:.48,aniso:.46},
  lacquer:{slot:930,length:.26,metal:0,normal:1,ao:.36,coat:.31,coatRough:.275},
  powder:{slot:93,length:.73,metal:.03,normal:1,ao:.65,coat:.14,coatRough:.36},
  stripe:{slot:1106,length:2.5,metal:0,normal:.76,ao:.9}
}
const sat=x=>Math.min(1,Math.max(0,x))
const fade=x=>x*x*(3-2*x)
const smooth=(a,b,x)=>fade(sat((x-a)/(b-a)))
function rand(seed) {
  let a=seed>>>0
  return () => {
    a^=a<<13; a^=a>>>17; a^=a<<5
    return (a>>>0)/4294967296
  }
}
// Periodic value noise at pixel centres. nx, ny count cycles per physical tile.
function field(n,seed,nx,ny=nx) {
  const random=rand(seed), grid=new Float32Array(nx*ny), out=new Float32Array(n*n)
  for(let i=0;i<grid.length;i++)grid[i]=random()*2-1
  const ix=new Int32Array(n),jx=new Int32Array(n),fx=new Float32Array(n)
  for(let x=0;x<n;x++){
    const u=(x+.5)*nx/n, i=Math.floor(u)
    ix[x]=i; jx[x]=(i+1)%nx; fx[x]=fade(u-i)
  }
  for(let y=0;y<n;y++){
    const v=(y+.5)*ny/n,j=Math.floor(v),k=j*nx,l=(j+1)%ny*nx,t=fade(v-j)
    for(let x=0;x<n;x++){
      const i=ix[x],h=jx[x],s=fx[x]
      const a=grid[k+i]+s*(grid[k+h]-grid[k+i]),b=grid[l+i]+s*(grid[l+h]-grid[l+i])
      out[y*n+x]=a+(b-a)*t
    }
  }
  return out
}
function roadSample(raw,x,y,n,c){
  const u=(x+.5)*512/n-.5,v=(y+.5)*512/n-.5
  const a=Math.floor(u),b=Math.floor(v),t=u-a,h=v-b
  const p=(a&511)*3,q=((a+1)&511)*3,lo=(b&511)*1536+c,hi=((b+1)&511)*1536+c
  return (1-h)*((1-t)*raw[lo+p]+t*raw[lo+q])+h*((1-t)*raw[hi+p]+t*raw[hi+q])
}
function makeTile(kind,n=1024,road=null) {
  if(![256,512,1024,2048].includes(n) || !Object.hasOwn(recipes,kind))throw Error('texture preset')
  const r=recipes[kind],seed=(r.slot*0x59d193)>>>0
  const layer=(k,x,y=x)=>field(n,(seed^Math.imul(k,0x9e3779b1))>>>0,x,y)
  const f=layer(1,6,7),w=layer(2,19,16),grain=layer(3,73),micro=layer(4,211)
  const fine=layer(5,461,493),streak=layer(6,68,4),spin=layer(7,13,417)
  const stripe=layer(8,5,773),fleck=layer(9,149),random=rand(seed^0x6387f1)
  const albedo=new Uint8Array(n*n*3), orm=new Uint8Array(n*n*3)
  const normal=new Uint8Array(n*n*3), heights=new Float32Array(n*n)
  for(let i=0;i<n*n;i++){
    const p=3*i, d=random()*2-1
    const cloud=.6*f[i]+.27*w[i]+.13*grain[i]
    const tooth=.46*micro[i]+.33*fine[i]+.21*d
    let h=0,tone=1,warm=0,ao=1,rough=1,metal=1
    if(kind==='gilt'){
      // Fine horizontal drawing marks under a larger burnish. Dull patches
      // lose metallic coverage rather than reflecting a dark yellow sky.
      const rub=.56*spin[i]+.31*stripe[i]+.13*fine[i]
      const veil=smooth(.32,.83,cloud+.26*streak[i]+.18*tooth)
      const line=smooth(.67,.98,spin[i]*.62+stripe[i]*.48+.1*d)
      const pit=smooth(.63,.92,.62*fleck[i]+.24*tooth+.32*w[i])
      h=19*cloud+6*w[i]+10.5*rub+1.9*tooth-16*line-27*pit
      tone=.955+.027*cloud+.032*rub-.095*veil-.1*line-.21*pit
      warm=.042*cloud+.145*veil+.11*pit
      rough=.315+.06*cloud+.067*rub+.13*veil+.17*line+.26*pit
      metal=1-.15*veil-.35*pit
      ao=1-.25*pit-.08*line
    }else if(kind==='lacquer'){
      // Orange peel and sparse dry inclusions. A dielectric topcoat covers
      // the red pigment. It has its own roughness lobe in glTF.
      const peel=.32*grain[i]+.45*micro[i]+.23*fine[i]
      const dust=smooth(.49,.92,.58*streak[i]+.26*f[i]+.3*tooth)
      const pore=smooth(.69,.95,.53*fine[i]+.42*micro[i]+.14*d)
      h=29*cloud+23*peel+2.8*tooth-32*pore
      tone=.934+.048*cloud+.019*peel-.11*dust-.17*pore
      warm=-.065*cloud-.12*dust
      rough=.395+.085*cloud+.063*peel+.105*dust+.31*pore
      ao=1-.27*pore
    }else if(kind==='powder'){
      const pit=smooth(.58,.87,tooth+.15*grain[i])
      const dust=smooth(.08,.81,cloud+.25*streak[i]+.18*tooth)
      h=51*cloud+40*tooth+11*grain[i]-55*pit
      tone=.9+.031*cloud+.06*tooth+.08*dust-.16*pit
      warm=.14*dust
      rough=.48+.068*cloud+.087*tooth+.11*dust+.18*pit
      ao=1-.35*pit
    }else{
      // Road paint over a coarse grain, with small areas of aggregate
      // exposed across the stripe. UVs retain the same metre scale as the road.
      const grit=.47*micro[i]+.24*grain[i]+.29*tooth
      const wear=smooth(.45,.8,.6*grit+.25*fine[i]+.25*d+.12*w[i]+.13*streak[i])
      const gap=smooth(.365,.79,.66*tooth+.22*fine[i]+.22*d+.08*fleck[i]+.105*f[i])
      h=240*grain[i]+255*grit+136*tooth-540*gap-190*wear
      tone=.931+.024*f[i]+.051*grit+.039*tooth-.207*wear-.23*gap
      if(road)tone+=.00194*(roadSample(road[0],i%n,(i/n)|0,n,0)-213)
      warm=.058*wear
      rough=.548+.085*cloud+.106*grit+.18*wear+.174*gap
      ao=1-.41*gap-.11*wear
    }
    heights[i]=h // micrometres
    albedo[p]=rgb8(255*tone);albedo[p+1]=rgb8(255*tone*(1-.36*warm))
    albedo[p+2]=rgb8(255*tone*(1-warm))
    orm[p]=rgb8(255*ao);orm[p+1]=rgb8(255*Math.max(.13,rough));orm[p+2]=rgb8(255*metal)
  }
  // glTF's v coordinate increases down the image. The existing tangent.w
  // already encodes the chart orientation. A positive height slopes away.
  const k=n*1e-6/(2*r.length)
  for(let y=0;y<n;y++){
    const up=((y+n-1)%n)*n,down=((y+1)%n)*n,row=y*n
    for(let x=0;x<n;x++){
      let dx=(heights[row+(x+n-1)%n]-heights[row+(x+1)%n])*k
      let dy=(heights[up+x]-heights[down+x])*k
      if(road){
        dx+=.57*(roadSample(road[1],x,y,n,0)/127.5-1)
        dy+=.57*(roadSample(road[1],x,y,n,1)/127.5-1)
      }
      const l=127.5/Math.sqrt(1+dx*dx+dy*dy),p=(row+x)*3
      normal[p]=rgb8(127.5+l*dx);normal[p+1]=rgb8(127.5+l*dy);normal[p+2]=rgb8(127.5+l)
    }
  }
  return [albedo,normal,orm]
}

function letterTint(g,out,prim,slot,ordinal) {
  const pos=g.attr(prim.attributes.POSITION), normal=g.attr(prim.attributes.NORMAL)
  const count=pos.length/3, tint=new Uint8Array(count*4),gilt=slot===931
  for(let i=0;i<count;i++){
    const k=3*i, v=i*4, ny=normal[k+1]
    // Original letter coordinates are in each character's own basis. Front
    // faces +Y. Keep the bevel continuous along each edge, with darker returns.
    const face=ny>.96,bevel=ny>.4
    const side=face?0:bevel? .18:ny<-.4?1:.73
    const p=pos[k]+ordinal*1.788, z=pos[k+2] // positive here means down
    const patina=.45+.26*Math.sin(p*8.3+z*3.7)+.18*Math.cos(z*13-p*2)+.22*z
    const q=1-(gilt? .12:.18)*side-(gilt? .06:.045)*patina
    tint[v]=rgb8(255*q);tint[v+1]=rgb8(255*(q-.043*side))
    tint[v+2]=rgb8(255*(q-(gilt? .115:.021)*side));tint[v+3]=255
  }
  const bufferView=out.add(tint,34962)
  prim.attributes.COLOR_0=g.m.accessors.push({bufferView,componentType:5121,normalized:true,
    count,type:'VEC4'})-1
}
function retouch(source,n=1024,onTile=null) {
  const g=readGate(source), out=writer(g), m=g.m
  if (m.images.length!==12 || m.materials.length!==24 || m.extensionsUsed)throw Error('expected the original Bench')
  m.asset.generator='NJU-3D | Gulou VI | Han Kou Rd. | Metal and lacquer'
  m.asset.extras.finishStudy={version:1,tilePixels:n,model:'Estimated, not surveyed.',
    source:'9fbbc5c02bc1b5ebb803a9a04a63adc4eaea5fde3f6fe42a44b55c2f7a78d79e',
    method:'Tileable micron-scale relief, dielectric coats, painted road and brushed lettering'}
  m.extensionsUsed=['KHR_materials_anisotropy','KHR_materials_clearcoat']
  const indices={}
  for(const [kind,r] of Object.entries(recipes)){
    const road=kind==='stripe'?[6,7].map(i=>rgb444(g.view(m.images[i].bufferView)).data):null
    const planes=makeTile(kind,n,road)
    const first=m.textures.length
    for(let c=0;c<3;c++){
      const name='G06_'+kind+'_'+['Albedo','Normal','ORM'][c]
      const bufferView=out.add(png(n,n,planes[c]))
      const source=m.images.push({name,mimeType:'image/png',bufferView})-1
      m.textures.push({name,sampler:0,source})
    }
    indices[kind]=first
    if(onTile)onTile(kind,planes)
  }
  const bySlot=new Map([[931,'gilt'],[930,'lacquer'],[93,'powder'],[1106,'stripe'],[939,'stripe']])
  for(const mat of m.materials){
    const slot=mat.extras.slot,kind=bySlot.get(slot)
    if(!kind)continue
    const r=recipes[kind],i=indices[kind],p=mat.pbrMetallicRoughness
    if(Math.abs(mat.extras.metresPerTile-r.length)>1e-6)throw Error('metres per tile')
    mat.extras.gulouSurface=kind
    p.baseColorTexture={index:i};p.metallicRoughnessTexture={index:i+2}
    mat.normalTexture={index:i+1,scale:r.normal}
    mat.occlusionTexture={index:i+2,strength:r.ao}
    p.metallicFactor=r.metal;p.roughnessFactor=1
    // Keep the original linear pigment, compensating for the new albedo map.
    p.baseColorFactor=mat.extras.originalPigment.map((x,c)=>
      c===3?1:Math.min(1,x*({gilt:1.16,lacquer:1.17,powder:1.22,stripe:1.13})[kind]))
    if(r.coat) mat.extensions={KHR_materials_clearcoat:{clearcoatFactor:r.coat,
      clearcoatRoughnessFactor:r.coatRough,clearcoatNormalTexture:{index:i+1,scale:.55}}}
    if(r.aniso) mat.extensions={KHR_materials_anisotropy:{
      anisotropyStrength:r.aniso,anisotropyRotation:Math.PI/2}}
  }
  let letters=0
  for(const mesh of m.meshes)for(const prim of mesh.primitives){
    const slot=m.materials[prim.material].extras.slot
    if(slot===930||slot===931)letterTint(g,out,prim,slot,letters++)
  }
  if(letters!==12)throw Error('letter set')
  return out.pack()
}
module.exports={recipes,makeTile,retouch,field,rand,roadSample}
