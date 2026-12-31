// Generate the optional close-range version. Check the packed mesh against
// the material-only gate, including actual vertex heights above the pavement.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {createHash}=require('node:crypto')
const {readGate}=require('./gatebytes6.cjs')
const {build,pinned}=require('./mineral6.cjs')
const {roadside,pavement}=require('./gateroad6.cjs')
const digest=b=>createHash('sha256').update(b).digest('hex')
const roadHash='e4162ac671a49a17b576d48851a22b5eeed2ba656838d121168a5dbeab69dd0d'
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
function verify(source,glb,records){
  const before=readGate(source),after=readGate(glb),m=after.m,a=before.m
  const floor=pavement(after),sha256=digest(glb)
  if(digest(source)!==pinned||sha256!==roadHash)throw Error('Unknown edition '+sha256)
  if(!same(a.nodes,m.nodes)||!same(a.scenes,m.scenes)||!same(a.materials,m.materials)||
     !same(a.textures,m.textures)||a.images.length!==m.images.length||
     !before.data.every((v,i)=>v===after.data[i]))throw Error('Previous binary or placement')
  const descriptor=(g,k)=>{
    const {bufferView,...meta}=g.m.accessors[k]
    return {meta,view:g.m.bufferViews[bufferView]}
  }
  const forImage=(q,g)=>({...q,bufferView:g.m.bufferViews[q.bufferView]})
  if(!m.images.every((q,i)=>same(forImage(q,after),forImage(a.images[i],before))))throw Error('Images')
  let kept=0,changed=0,vertices=0,mapped=0,maxNormalError=0,gap=0
  const positions=new Set(),counts={},hits=records.rollers.map(()=>new Set())
  if(records.posts.length!==10||records.rollers.length!==24)throw Error('Component inventory')
  for(let i=0;i<m.meshes.length;i++){
    const old=a.meshes[i].primitives.filter(p=>i||![5,24,25].includes(p.material))
    let k=0
    for(const p of m.meshes[i].primitives){
      if((p.mode??4)!==4)throw Error('Triangles required')
      const part=p.extras?.gulouDetail,attr=p.attributes
      const pos=after.attr(attr.POSITION),idx=after.attr(p.indices)
      const n=pos.length/3
      if(idx.length%3)throw Error('Index count')
      if(!positions.has(attr.POSITION)){vertices+=n;positions.add(attr.POSITION)}
      if(attr.TEXCOORD_0!=null)mapped+=idx.length/3
      if(!part){
        const q=old[k++]
        if(!q||q.material!==p.material||!same(Object.keys(attr),Object.keys(q.attributes))||
           !same(descriptor(before,q.indices),descriptor(after,p.indices)))throw Error('Unchanged indices')
        for(const name of Object.keys(attr))if(!same(descriptor(before,q.attributes[name]),descriptor(after,attr[name])))
          throw Error('Unchanged '+name)
        kept+=idx.length/3
      }else{
        if(i||part!=='hankou_road_hardware_06'||![5,9,23,24,25].includes(p.material))throw Error('Extra part')
        counts[p.material]=(counts[p.material]||0)+idx.length/3
        const norm=after.attr(attr.NORMAL),t=after.attr(attr.TANGENT),uv=after.attr(attr.TEXCOORD_0)
        const rgba=after.attr(attr.COLOR_0)
        if(norm.length!==3*n||t.length!==4*n||uv.length!==2*n||rgba.length!==4*n||
           !m.accessors[attr.COLOR_0].normalized||!m.materials[p.material].normalTexture)throw Error('Incomplete mapping')
        for(const v of [pos,norm,t,uv])if(!v.every(Number.isFinite))throw Error('Component value')
        for(let j=0;j<n;j++){
          const d=3*j,b=4*j
          const dn=Math.hypot(norm[d],norm[d+1],norm[d+2])
          const dt=Math.hypot(t[b],t[b+1],t[b+2])
          const nt=norm[d]*t[b]+norm[d+1]*t[b+1]+norm[d+2]*t[b+2]
          if(Math.abs(t[b+3])!==1)throw Error('Handedness')
          maxNormalError=Math.max(maxNormalError,Math.abs(dn-1),Math.abs(dt-1),Math.abs(nt))
          if(p.material!==24)continue
          const x=pos[d],y=pos[d+1],z=pos[d+2]
          const u=records.rollers.findIndex(q=>Math.abs(q.x-x)<1e-6&&Math.abs(q.y-q.r-y)<1e-6)
          if(u<0)continue
          const v=Math.round((z-records.rollers[u].z)*10000)
          if(![-170,-80,-45,45,80,170].includes(v))continue
          hits[u].add(v)
          gap=Math.max(gap,Math.abs(y-floor(x,z)))
        }
        changed+=idx.length/3
      }
      for(let j=0;j<idx.length;j+=3){
        const A=idx[j]*3,B=idx[j+1]*3,C=idx[j+2]*3
        if(Math.max(A,B,C)>=pos.length)throw Error('Out of range')
        const x=pos[B]-pos[A],y=pos[B+1]-pos[A+1],z=pos[B+2]-pos[A+2]
        const u=pos[C]-pos[A],v=pos[C+1]-pos[A+1],w=pos[C+2]-pos[A+2]
        if(!(Math.hypot(y*w-z*v,z*u-x*w,x*v-y*u)>1e-14))throw Error('Zero area')
      }
    }
    if(k!==old.length)throw Error('Lost primitive')
  }
  if(kept!==42256||changed!==83544||changed+kept!==records.triangles||vertices!==168912||
     mapped!==103396||maxNormalError>1e-6||gap>1e-6||hits.some(s=>s.size!==6)||
     records.clearance.cabinet<.00799||records.clearance.adjacent<.0089)throw Error('Detail verification')
  return {source:pinned,sha256,bytes:glb.length,triangles:kept+changed,vertices,mapped,kept,changed,
    counts,contactSamples:hits.length*6,maxPackedGap:gap,maxNormalError,records}
}
function make(){
  const {finish}=build(),{glb,records}=roadside(finish)
  return {finish,glb,report:verify(finish,glb,records)}
}
function main(args){
  if(args.length!==1||fs.existsSync(args[0]))throw Error('node roadside6.cjs NEW_OUTPUT_DIR')
  const out=path.resolve(args[0]),{glb,report}=make()
  fs.mkdirSync(out)
  fs.writeFileSync(path.join(out,'Gulou-Hankou-Roadside.glb'),glb,{flag:'wx'})
  fs.writeFileSync(path.join(out,'roadside.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'})
  console.log(report.sha256,report.bytes,'bytes')
}
if(require.main===module)main(process.argv.slice(2))
module.exports={roadHash,verify,make}
