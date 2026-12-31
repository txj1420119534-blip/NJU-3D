// Low shoots on the two sides of the North entrance. Angular knots and
// petiole proportions from lamina6.py. Density and length follow north6.py.
// This LOD uses a folded rim, with extra vertices around the main sinuses.
'use strict'
const {add,scale,sub,dot,unit,cross}=require('./gatecast6.cjs')
const {coord,sgn,seeded,tau,X,Y,Z}=require('./hallmesh6.cjs')
const {cos,sin,PI,min,max,abs}=Math
const knots=[[0,.334],[.262,.474],[.526,.627],[.786,.714],[1.052,.731],[1.294,.714],
 [1.55,.747],[1.718,.839],[1.904,.967],[2.023,1.078],[2.15,.911],[2.258,.783],
 [2.361,.711],[2.461,.743],[2.679,.832],[2.876,.968],[3.025,1.110],[PI,1.247]]
function outline(a){
 const j=knots.findIndex(p=>p[0]>=a)
 if(j<1)return j===0?.334:1.247
 const [x,b]=knots[j-1],[y,c]=knots[j]
 const f=(a-x)/(y-x),left=knots[max(0,j-2)][1],right=knots[min(j+1,knots.length-1)][1]
 const p=j===10?-.129:j>1?(c-left)*.5:.14,q=j===9?.102:j+1<knots.length?(right-b)*.5:.18
 return b+f*p+f*f*(3*(c-b)-2*p-q)+f*f*f*(p+q-2*(c-b))
}
const contour=[0,.48,.95,1.45,1.814,2.023,2.258,2.378,2.72,3.015,PI]
const angles=[...contour,...contour.slice(1,-1).reverse().map(t=>tau-t)]
function blade(g,center,size,angle,col,r,near=false){
 const yaw=r.range(-.79,.92),pitch=r.range(-.49,.59)
 const N=unit([sin(yaw),sin(pitch),cos(yaw)*cos(pitch)])
 const h=unit(cross(Y,N)),v=cross(N,h)
 const U=add(scale(h,-cos(angle)),scale(v,-sin(angle))),V=cross(N,U)
 const phase=r.range(0,tau),rise=r.range(.109,.215),fold=r.range(-.126,.126),crimp=r.range(.065,.135)
 const pet=add(center,scale(N,rise*size)),hub=[.5,.808]
 const tone=r.range(.48,1.014),c=[tone*r.range(.79,1.16),tone*r.range(.85,1.22),tone*r.range(.64,1.01)]
 if(near){
   const points=[pet],normals=[N],uv=[hub],colors=[c],tri=[]
   const rnd=seeded(1826+Math.floor(abs(center[1])*10830))
   const rim=[]
   const half=18
   for(let j=0;j<half*2;j++){
     const s=PI*j/half,amp=j%half<2?0:rnd.range(.017,.044)
     rim.push([s,0],[s+PI*.787/half,amp])
   }
   const m=rim.length
   for(const t of [.51,.917,1]){
     const off=points.length
     for(let j=0;j<m;j++){
       const [a,tooth]=rim[j],r=t*outline(a>PI?tau-a:a)*(1+.037*sin(5.18*a+phase)+.021*sin(10*a-phase))+tooth*t**9
       const x=r*sin(a),y=-r*cos(a)
       const q=rise*(1-t**1.42)+.061*x*y+crimp*t**1.65*(.66*sin(6*a+phase)+.24*cos(10*a-phase))+
          fold*y*y-.117*abs(x)+.041*sin(3*a+phase)*t*(1-t)
       points.push(add(coord(center,U,x*size,V,y*size),scale(N,q*size)))
       const ripple=.13*cos(6*a+phase)*t
       normals.push(unit(coord(N,U,.51*x-ripple*cos(a),V,.19*y-ripple*sin(a))))
       uv.push([.5+x/2.5,.808-y/1.85])
       const tip=.96+.146*t-.032*t*sin(3*a+phase)
       colors.push([c[0]*tip,c[1]*tip,c[2]*(1.03-.14*t)])
       const left=off+j,right=off+(j+1)%m
       if(off===1)tri.push(0,left,right)
       else tri.push(left-m,left,right,left-m,right,right-m)
     }
   }
   g.grid(col,points,normals,U,uv,colors,tri)
   return pet
 }
 const ring=[],uv=[],ns=[]
 for(const a of angles){
   const radius=outline(a>PI?tau-a:a)*(1+.041*sin(5.18*a+phase)+.024*sin(10*a-phase))
   const x=radius*sin(a),y=-radius*cos(a)
   const q=fold*y*y+.049*x*y+crimp*sin(6*a+phase)-.17*abs(x)
   ring.push(add(coord(center,U,x*size,V,y*size),scale(N,q*size)))
   uv.push([.5+x/2.5,.808-y/1.85])
   ns.push(unit(coord(N,U,.41*x,V,.22*y)))
 }
 for(let j=0;j<ring.length;j++){
   const k=(j+1)%ring.length
   g.face(col,[pet,ring[j],ring[k]],N,U,[hub,uv[j],uv[k]],[c,c,c],[N,ns[j],ns[k]])
 }
 return pet
}
function ivy(g,opt){
 const r=seeded(1950),u=r.range,n=opt.stems??24
 for(const s of sgn){
   g.zone(s<0?'Ivy_W':'Ivy_E')
   for(let j=0;j<n;j++){
     let x=s*u(3.019,5),y=u(4.2,6.18),z=abs(x)>3.59?.09:.004
     const length=u(1.16,min(5.01,y-.66)),depth=u(.227,.469),drift=s*u(-.551,.527)
     const count=Math.round(length/u(.079,.123)),phase=u(0,tau),color=r()
     let p=[x,y,z]
     for(let i=0;i<count;i++){
       const t=(i+1)/count
       x+=drift/count+.045*sin(i*.459+phase)+u(-.026,.026)
       y-=length/count*(.92+.156*r())
       if(abs(x)<2.925||abs(x)>5.05||y<.667)break
       const h=y<1.27?.317:abs(x)>3.59?.099:.016
       const q=[x,y,max(h,z+depth*min(1,t*4)+.072*sin(i*.79+phase))]
       const rr=.007*(1.02-.72*t)
       g.rod('stem',p,q,rr,rr*.912,4,false)
       if(i>0&&r()<.787){
         const dir=i%2?-1:1
         for(const sign of r()<.391?[dir,-dir]:[dir]){
           const a=sign*u(.51,1.413)+.376*cos(phase+i*.61),size=u(.071,.127)*(1.12-.38*t)
           const pet=[x+sin(a)*size*1.25,y-cos(a)*size*.99,q[2]+size*u(.37,1.17)]
           const material=color>.91||r()<.046?'russet':'ivy'
           const stop=blade(g,pet,size,a,material,r,opt.detail!==false&&pet[1]<2.951&&abs(pet[0])<3.727&&size>.082)
           g.rod('stem',q,stop,.0021,.0014,4,false)
         }
       }
       p=q
     }
   }
 }
}
module.exports={outline,blade,ivy}
