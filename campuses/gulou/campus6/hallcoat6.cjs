// GGX direct lighting, short contact rays and secondary views through
// panes. Sky, bounce and lamp decay are approximations for this set.
'use strict'
const {dot,sub,add,unit,scale,cross}=require('./gatecast6.cjs')
const {lin,styles,atlas}=require('./hallpatina6.cjs')
const {world,camera}=require('./hallcast6.cjs')
const {seeded}=require('./hallmesh6.cjs')
const {abs,cos,sin,sqrt,max,min,floor,exp,PI}=Math
const clamp=(s,a=0,b=1)=>min(b,max(a,s))
const blend=(a,b,q)=>a+(b-a)*q
const smooth=(a,b,v)=>{const x=clamp((v-a)/(b-a));return x*x*(3-2*x)}
const mul=(a,b)=>[a[0]*b[0],a[1]*b[1],a[2]*b[2]]
const mix=(a,b,s)=>[blend(a[0],b[0],s),blend(a[1],b[1],s),blend(a[2],b[2],s)]
const lut=Float64Array.from({length:256},(_,i)=>lin(i/255))
const decode=v=>{const i=min(254,max(0,v|0));return blend(lut[i],lut[i+1],v-i)}
function sample(hit,maps,flat=false){
 const {N,T,B,c,P,uv,ref:f}=hit
 const key=f.key,leaf=f.map==='leaf',inside=P[2]<-.54
 if(flat)return {N,base:f.base,r:.68,metal:f.metal,ao:1,coat:0}
 const {a,o,normal:tex,n,pitch}=maps[f.map]
 const U=uv[0]/pitch,V=uv[1]/pitch
 const u=(U-floor(U)+1)*n-.5,v=(V-floor(V)+1)*n-.5
 const i=floor(u),j=floor(v),x=i%n,y=j%n
 const k=(y*n+x)*3,l=x===n-1?k-3*n+3:k+3,b=y===n-1?3*n*(1-n):3*n
 const fx=u-i,fy=v-j,A=(1-fx)*(1-fy),D=fx*fy,F=fx*(1-fy),G=(1-fx)*fy
 const value=(q,m)=>q[k+m]*A+q[l+m]*F+q[k+b+m]*G+q[l+b+m]*D
 const nx=value(tex,0)/127.5-1,ny=value(tex,1)/127.5-1,nz=value(tex,2)/127.5-1
 const normal=unit(add(scale(N,nz),add(scale(T,nx),scale(B,ny))))
 const base=[0,1,2].map(j=>decode(value(a,j))*1.402*f.base[j]*c[j])
 const metal=value(o,2)/255*f.metal,r=clamp(value(o,1)/255*f.rough,.055,.97)
 const ao=value(o,0)/255
 // Dust at the base of exposed piers and traces of runoff are in local
 // coordinates. Keep these light-dependent preview controls off the maps.
 if(!inside&&(f.map==='rock'||key==='brick')){
   const damp=1-.216*smooth(1.66,1.01,P[1]+.063*sin(18*P[0])+.033*cos(51*P[0]))
   base[0]*=damp;base[1]*=damp;base[2]*=damp*damp
 }
 return {N:normal,base,r,metal,ao,coat:f.coat}
}
function init(scene,width=512,maps=null){
 return {scene,bvh:world(scene.parts),maps:maps||atlas(width)}
}
function sky(v){
 const k=smooth(-.145,.469,v[1])
 if(v[1]<-.13)return [.207,.188,.149]
 return mix([.84,.824,.756],[.352,.603,.961],k)
}
function cosine(N,rnd){
 const r=sqrt(rnd()),phi=2*PI*rnd()
 const v=unit(cross(abs(N[1])<.9?[0,1,0]:[0,0,1],N)),w=cross(N,v)
 return add(scale(N,sqrt(1-r*r)),add(scale(v,r*cos(phi)),scale(w,r*sin(phi))))
}
function setup(data,st,opt){
 const {bvh,maps}=data
 const {aoRays=1,flat=false}=opt
 data.newSky?.()
 const yaw=st.yaw*PI/180,pitch=st.pitch*PI/180
 const S=[sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch)]
 const E=unit(cross([0,1,0],S)),H=cross(S,E)
 const tint=st.sun||[4.25,3.781,3.122],power=st.power??1,source=(st.source??.0047)
 const fill=st.fill||1,insideLight=st.room||1
 const sampleLight=rnd=>{
   if(!source)return S
   const r=source*sqrt(rnd()),a=rnd()*2*PI
   return unit(add(S,add(scale(E,r*cos(a)),scale(H,r*sin(a)))))
 }
 function radiance(hit,D,rnd,bounce=0,indirect=null,k=0){
   if(!hit)return sky(D)
   const {P,ref:f}=hit,V=scale(D,-1),shade=sample(hit,maps,flat)
   const {N,base,r,metal,ao,coat}=shade
   const O=add(P,scale(hit.N,.000058))
   const nv=clamp(dot(N,V),.032,1)
   const isGlass=f.key==='glass',leaf=f.map==='leaf'
   if(isGlass&&bounce<2){
     const R=unit(sub(D,scale(N,2*dot(D,N))))
     const W=add(P,scale(D,.00047))
     const front=bvh.first(O,R,37,false),back=bvh.first(W,D,36,false)
     const ref=front?radiance(front,R,rnd,bounce+1):data.probe?data.probe(P,R,r):sky(R)
     const through=back?radiance(back,D,rnd,bounce+1):[.116,.106,.084]
     const fresnel=clamp(.086+.87*(1-nv)**5,.06,.94)
     const haze=smooth(.079,.175,r)*.031
     return mix(scale(mul(through,[.756,.901,.898]),1-fresnel),ref,
       clamp(.161+fresnel+haze,.19,.95))
   }
   if(f.key==='opal')return scale([1.76,1.377,.912],insideLight)
   let occ=1
   if(aoRays&&bounce===0&&!indirect){
     let sum=0
     const hits=leaf?1:aoRays
     for(let i=0;i<hits;i++)sum+=bvh.ao(O,cosine(hit.N,rnd),leaf?.134:.472)
     occ=sum/hits
   }
   const z=P[2],deep=smooth(-.071,-1.82,z),up=clamp(.48+.52*N[1]),h=P[1]
   const room=deep*insideLight,side=min(abs(P[0]-2.39),abs(P[0]+2.39))
   const lamp=room*(.52/(1+side*side*3+(z+6.98)**2*4+(h-3.1)**2*4)+
     .24/(1+(z+9.0)**2*1.68+(h-3.7)**2))
   const warm=.154+.097*up,inner=[.25,.159,.083]
   const env=mix([.206,.161,.122],[.271,.371,.546],up)
   const beam=sampleLight(rnd)
   const nl=dot(N,beam),normalSun=dot(hit.N,beam),can=leaf||normalSun>.0001
   const origin=normalSun<0?sub(P,scale(hit.N,.000058)):O
   let sun=can&&(leaf||nl>0)&&!bvh.blocked(origin,beam,31)?power:0
   if(sun&&data.shade)sun*=data.shade(P,S)
   const H=unit(add(beam,V)),nh=clamp(dot(N,H)),hv=clamp(dot(H,V))
   const cosL=clamp(nl),j=(1-hv)**5,L=leaf?.81*cosL+.79*clamp(-nl)+.063:cosL
   const ggx=s=>{
     const b=s**4,k=(s+1)**2/8,t=nh*nh*(b-1)+1
     return b/(PI*t*t*4*(nv*(1-k)+k)*(cosL*(1-k)+k))
   }
   const G=ggx(r),topcoat=coat*ggx(.224)*(.04+.96*j)*cosL
   const spec=[.068,.097,.144]
   const glow=[1,.582,.258],result=[]
   // A warm plaque light in the stair hall. The beam and inscription
   // receive it on their south-facing sides, in the same local frame.
   const spot=z< -8.83&&z> -9.3&&h>3.29&&h<4.19&&abs(P[0])<1.17?
     (.885-.211*P[0]*P[0])*clamp(N[2])*(.851+.33*(h-3.72))*insideLight:0
   let mirror
   if(metal>.42&&!bounce){
     const R=unit(sub(D,scale(N,2*dot(D,N))))
     const object=bvh.first(O,R,16,false)
     const c=object?radiance(object,R,rnd,1):data.probe?data.probe(P,R,r):sky(R)
     const side=smooth(.058,.42,R[2]),lintel=exp(-((R[1]-.22)**2)*16)
     const width=smooth(-.67,.05,R[0])
     // Broad reflection of the open doorway on the brass grip.
     const source=f.key==='brass'||f.key==='bronze'?(.12+.52*side+.117*width+.71*lintel*side):0
     const bounce=[.442,.372,.286]
     mirror=mix(bounce,c,clamp(.911-r*.81))
     mirror=add(mirror,scale([.941,.832,.64],source))
   }
   for(let i=0;i<3;i++){
     const F0=blend(.042,base[i],metal),F=blend(F0,1,j)
     const albedo=base[i]*(1-metal)
     const direct=tint[i]*sun*(L*(1-F)*albedo/PI+F*G*cosL+topcoat)
     const envLight=(1-deep)*env[i]*fill+inner[i]*room*(.57+1.17*up)+glow[i]*lamp
     const bounceLight=envLight*albedo*(leaf?1.24:.951)*occ*ao
     const refl=mirror?mirror[i]*(F0+(1-F0)*(1-nv)**5)*(.992-.42*r):
       (F0+(.66-F0)*(1-nv)**5)*spec[i]*(1.77-.79*r)*(1-.47*deep)
     const ambient=bounceLight+refl*occ
     result[i]=direct+ambient+spot*[1,.803,.414][i]*base[i]*(f.key==='gilt'?.876:.219)
     if(indirect)indirect[k+i]+=ambient
   }
   return result
 }
 return {radiance,S}
}
function film(sum,w,h,samples,st,y0=0,height=h){
 const f=2**(st.ev||0)/samples,out=new Uint8Array(sum.length)
 for(let y=0,k=0;y<h;y++)for(let x=0;x<w;x++){
   const g=f*(1-(st.vignette??.135)*(((x+.5)/w-.5)**2+((y+.5+y0)/height-.5)**2)*2)
   for(let j=0;j<3;j++,k++){
     const v=max(0,sum[k]*g),t=v*(1.31*v+.18)/(v*(1.28*v+.74)+.176)
     const q=.003+min(.991,t<.76?t:.237*(1-exp(-4.22*(t-.76)))+.76)
     out[k]=Math.round(255*(q<=.0031308?q*12.92:1.055*q**(1/2.4)-.055))
   }
 }
 return out
}
function render(data,st,options={}){
 const {width:w=640,height:height=360,samples=1,aperture=0,pair=false,seed=4121}=options
 if(!Number.isInteger(samples)||samples<1||samples>256)throw Error('Sample count')
 const [begin,end]=options.rows||[0,height]
 if(!(begin>=0&&end<=height&&end>begin&&Number.isInteger(begin)&&Number.isInteger(end)))throw Error('Row window')
 const yBegin=max(begin-4,0),yEnd=min(end+4,height),h=yEnd-yBegin
 const lens=camera(st,w,height),trace=setup(data,st,options)
 const control=pair?setup(data,st,{...options,flat:true}):null
 const sum=new Float32Array(w*h*3),other=pair?new Float32Array(w*h*3):null
 const filter=require('./hallfilter6.cjs'),nr=options.aoRays??1
 const estimates=nr&&options.filter!==false?filter.cache(w,h,pair):null
 const counts={}
 const samplesAO=min(samples,options.aoSamples||2)
 for(let j=0;j<samples;j++){
   let x0=.5,y0=.5
   if(samples>1){
     x0=(j+.5)/samples
     let t=j,u=0,k=.5
     while(t){u+=(t%2)*k;t>>=1;k*=.5}
     y0=(u+.5/samples)%1
   }
   const rad=aperture?sqrt((j+.5)/samples)*st.lens*.0005/aperture:0
   const du=rad*cos(2.399963*j),dv=rad*sin(2.399963*j)
   for(let y=0,p=0;y<h;y++){
    const line=y+yBegin
    const salt=(Math.imul(line+1,2654435761)^Math.imul(j+3,16777619)^seed)>>>0
    const rand=seeded(salt),randomContact=seeded(salt+988)
    for(let x=0;x<w;x++){
     const [P,D]=lens(x+x0,line+y0,du,dv)
     const hit=data.bvh.first(P,D),name=hit?hit.ref.key:'sky'
     if(line>=begin&&line<end)counts[name]=(counts[name]||0)+1
     if(estimates&&j<samplesAO)filter.collect(estimates,p/3,hit,j,cosine,randomContact,data.bvh,nr)
     const n=pair?floor(rand()*4294967296):0
     const a=trace.radiance(hit,D,pair?seeded(n):rand,0,estimates?.a,p)
     if(pair){
       const b=control.radiance(hit,D,seeded(n),0,estimates?.b,p)
       for(let i=0;i<3;i++)other[p+i]+=b[i]
     }
     for(let i=0;i<3;i++)sum[p++]+=a[i]
    }
   }
   if(options.progress)options.progress(j+1,samples)
 }
 if(estimates){
   const shadow=filter.filter(estimates,w,h,st,samplesAO)
   for(let i=0;i<sum.length;i++){
     const x=shadow[floor(i/3)]*(options.aoStrength??1.04)
     sum[i]-=estimates.a[i]*x
     if(pair)other[i]-=estimates.b[i]*x
   }
 }
 const convert=q=>film(q,w,h,samples,st,yBegin,height).slice(3*w*(begin-yBegin),3*w*(end-yBegin))
 return {pixels:convert(sum),control:other?convert(other):null,counts}
}
module.exports={sample,setup,init,render,sky,film,cosine}
