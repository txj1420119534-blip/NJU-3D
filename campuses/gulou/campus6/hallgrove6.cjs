// A small 3D lighting rig outside the camera frustum. Tree locations are
// for the simulated sky and shadows only. They are not a planting survey.
'use strict'
const {X,Y,Z,seeded,sgn,tau,coord}=require('./hallmesh6.cjs')
const {add,dot,scale,cross,unit,sub}=require('./gatecast6.cjs')
const {sky:shadowMap}=require('./ashlarlight6.cjs')
const {prepare}=require('./hallcast6.cjs')
const {sin,cos,sqrt,abs,PI,max,min}=Math
function grove(options={}){
 const {seed=58228,leaves=38}=options
 const r=seeded(seed),u=r.range
 const p=[],idx=[],c=[]
 function tri(A,B,C,h,double=false){
   const j=p.length/3
   p.push(...A,...B,...C);idx.push(j,j+1,j+2);c.push(h)
   if(double){idx.push(j+1,j,j+2);c.push(h)}
 }
 function branch(a,b,h,t){
   const N=unit(sub(b,a)),U=unit(cross(N,abs(N[2])<.94?Z:Y)),V=cross(N,U)
   for(let k=0;k<5;k++){
     const D=i=>add(scale(U,cos(tau*i/5)),scale(V,sin(tau*i/5)))
     const q=D(k),s=D(k+1)
     const A=add(a,scale(q,h)),B=add(a,scale(s,h)),C=add(b,scale(q,t)),D1=add(b,scale(s,t))
     tri(A,B,D1,-1);tri(A,D1,C,-1)
   }
 }
 function clump(O,v){
   const b=u(.56,.98),a=u(.59,1.18)
   for(let j=0;j<leaves;j++){
     const t=u(0,tau),rho=sqrt(r()),height=u(-1,1)*sqrt(1-rho*rho)
     const base=add(O,[rho*cos(t)*a,height*b,rho*sin(t)*.85])
     const dir=u(0,tau),L=unit([cos(dir),u(-1.8,1.8),sin(dir)])
     const T=unit(cross(L,[.1,1,u(-1,1)]))
     const size=u(.083,.315),q=scale(L,size),w=scale(T,size*u(.42,.85))
     const tip=add(base,q),tail=sub(base,scale(q,.69)),shade=u(.27,1.23)*v
     tri(tail,add(base,w),tip,shade,true);tri(tail,tip,sub(base,w),shade,true)
   }
 }
 function tree(x,z,rise,s){
   const A=[x,-.21,z],B=[x+u(-.45,.45),rise,z+u(-.35,.35)]
   branch(A,B,.325*s,.229*s)
   for(let j=0;j<5;j++){
     const phi=tau*j/5+u(-.5,.5)
     const q=add(B,[2.09*s*cos(phi),u(1.01,2.37)*s,2.09*s*sin(phi)])
     branch(B,q,.17*s,.083*s)
     for(let k=0;k<3;k++){
       const a=phi+u(-1.39,1.39),length=u(1.22,2.84)*s
       const p=add(q,[length*cos(a),u(.67,1.96)*s,length*sin(a)])
       branch(q,p,.088*s,.035*s)
       for(let m=0;m<3;m++){
         const b=a+u(-1.73,1.73)
         const t=add(p,[cos(b)*1.32*s,u(-.472,1.113)*s,sin(b)*1.32*s])
         branch(p,t,.033*s,.008*s);clump(t,u(.58,1.4))
       }
       clump(p,u(.8,1.2))
     }
   }
 }
 const stations=options.stations||[[-11,10,4.04,1.24],[-4.3,14.8,3.68,1.13],
   [3.37,13.4,3.74,1.14],[11.46,10.1,3.91,1.23],[18,8.6,3.73,1.12]]
 for(const args of stations)tree(...args)
 return {p:new Float32Array(p),i:new Uint32Array(idx),value:new Float32Array(c)}
}
function attach(data,settings={}){
 const mesh=grove(settings),rays=prepare([mesh]),dist=new Float64Array(3)
 const filtered=settings.blur===false?null:require('./hallenv6.cjs').probe(mesh,settings.resolution||1280)
 function probe(p,R){
   const id=rays.ray(p,R,dist,62)
   if(id>=0){
     const t=mesh.value[id]
     return t<0?[.062,.052,.036]:[.148*t+.024,.194*t+.029,.062*t+.017]
   }
   if(R[1]<-.037){
     const t=p[1]/max(.001,-R[1]),x=p[0]+R[0]*t,z=p[2]+R[2]*t
     const v=sin(.937*x+cos(.711*z))*.032+.012*sin(x*4.1+z)
     return z<6.29?[.218+v,.187+v,.163+v]:[.158+v,.197+v,.089+v]
   }
   const k=min(1,max(0,R[1]*2.3))
   const cloud=sin(R[0]*12+sin(R[2]*7))+cos(R[1]*19-.67*cos(11*R[0]))*.67
   const haze=max(.008,cloud*.13)
   return [(1.28-.787*k+haze),(1.31-.522*k+haze),(1.34-.229*k+haze)]
 }
 let last,shadow
 function shade(p,S){
   if(p[2]<-3.9)return 1
   if(!shadow){
     const yaw=Math.atan2(S[0],S[2])*180/PI,pitch=Math.asin(S[1])*180/PI
     const light=shadowMap([mesh],{yaw,pitch,bounds:{center:[0,6,9],size:[55,21,26],range:64}},settings.shadow||2048)
     last=light.S
     const V=unit(cross(Y,last)),U=unit(cross(last,V)),ring=[]
     for(let i=0;i<13;i++){
       const a=2.4*i,r=.076*sqrt(i/12)
       ring.push(add(scale(V,cos(a)*r),scale(U,sin(a)*r)))
     }
     shadow=P=>{
       let sum=0
       for(const d of ring)sum+=light.test(add(P,d),last,-2)
       return sum/ring.length
     }
   }
   return .055+.945*shadow(p)
 }
 data.probe=(p,R,r=.12)=>filtered?filtered.read(p,R,r,probe(p,R)):probe(p,R)
 data.shade=shade
 data.grove={triangles:mesh.i.length/3,nodes:rays.nodes}
 data.newSky=()=>{shadow=null}
 return data
}
module.exports={grove,attach}
