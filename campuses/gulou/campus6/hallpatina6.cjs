// Material directions and colour targets for the North tower. These are
// working estimates. The 440 x 120 mm bond is already modelled in geometry.
// No second bond or lighting is printed on the base colour maps.
'use strict'
const {rgb8}=require('./gatebytes6.cjs')
const {field,rand}=require('./gatelacquer6.cjs')
const {abs,floor,sin,cos,max,min,sqrt,PI}=Math
const clamp=(x,a=0,b=1)=>min(b,max(a,x))
const smooth=(a,b,v)=>{const x=clamp((v-a)/(b-a));return x*x*(3-2*x)}
const lin=x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4
// sRGB tint, map family, roughness multiplier, metal fraction, topcoat.
const colors={
 brick:['666b6b','clay',.98],bed:['aba798','mortar',1],
 stone:['b6afa0','rock',.94],base:['817a70','rock',1],sill:['d0c7b5','rock',.91],
 step:['928e84','paver',.86],lime:['e1d2b7','mortar',.955],
 panel:['703220','timber',.86,0,.19],wood:['55291d','timber',.89,0,.17],
 rose:['772e1c','timber',.78,0,.34],oak:['764324','timber',.89,0,.19],
 ink:['362820','timber',.8,0,.22],teal:['2b624f','timber',.835,0,.15],
 brass:['dfa45b','alloy',.84,.885,.16],bronze:['ab7341','alloy',1,.77,.092],
 gilt:['f2be59','alloy',.78,.948,.16],
 glass:['bfd8d7','pane',.93,.01,.65],opal:['fff2d8','pane',1],
 ivory:['d7cbb6','paver',.48,0,.25],cream:['b7aa94','paver',.57,0,.21],
 jade:['3d554b','paver',.535,0,.21],
 ivy:['82933a','leaf',.92,0,.14],russet:['bc632e','leaf',.954,0,.083],stem:['55462f','timber',1],
}
const specs={
 clay:[.675,421,1],rock:[.966,1961,1],paver:[1.31,1931,1],
 mortar:[.876,2341,.5],timber:[.484,719,1],alloy:[.265,912,.5],pane:[1.542,720,.5],
 leaf:[1,1950,.5]
}
const styles=Object.fromEntries(Object.entries(colors).map(([key,[color,map,rough,metal=0,coat=0]])=>{
 const base=[0,1,2].map(k=>lin(parseInt(color.slice(k*2,k*2+2),16)/255))
 return [key,{key,color,map,rough,metal,coat,base,pitch:specs[map][0]}]
}))
function material(kind,width=512){
 const [pitch,seed,density]=specs[kind],n=width*density
 if(!Number.isInteger(n)||n<32||n>4096)throw Error('Invalid tile width')
 const wood=kind==='timber',metal=kind==='alloy',glass=kind==='pane',leaf=kind==='leaf'
 const random=rand(seed),size=n*n
 const height=new Float32Array(size),out=()=>new Uint8Array(size*3)
 const a=out(),o=out(),normal=out()
 const A=field(n,seed+1,4,4),B=field(n,seed+2,12,9),C=field(n,seed+3,42,38),
   D=field(n,seed+4,107,91),E=field(n,seed+5,min(355,n),min(370,n))
 const fib=field(n,seed+6,metal?8:wood?85:24,metal?173:wood?3:5)
 const fib2=field(n,seed+7,wood?231:118,wood?7:15),crazing=field(n,seed+8,9,4)
 const phase=2*PI,lines=leaf?require("./hallleaf6.cjs").veins(n):null
 for(let j=0,p=0;j<n;j++)for(let i=0;i<n;i++,p++){
   const u=(i+.5)/n,v=(j+.5)/n,q=3*p
   const m=A[p],b=B[p],c=C[p],d=D[p],e=E[p],f=fib[p],g=fib2[p],k=crazing[p]
   const grain=random()*2-1
   const coarse=.46*m+.24*b+.161*c+.09*d+.049*e
   const fine=.24*c+.36*d+.28*e+.12*grain
   const pits=smooth(.58,.79,-(.67*e+.33*d+.095*c+.1*grain))
   const speck=smooth(.535,.86,grain*.61+.17*e+.22*d)
   const water=smooth(.05,.77,.349*m+.34*f+.21*g+.126*b+.12*c+.07*d)
   const line=smooth(.036,.004,abs(k+.096*b+.041*c+.013*d+.008*e))*smooth(-.17,.47,b-.44*m)
   // Relief here is in millimetres. Occlusion isolates isolated cavities.
   let tone=220,h=0,r=.72,ao=1,r0=0,r1=0,r2=0,metallic=0
   if(wood){
     const vessel=.054*k+.022*b+.007*c+.0012*d
     const t=phase*(u*22+vessel*3+.124*m)
     const ring=sin(t)+.26*sin(t*4.0+.22*c)+.15*sin(t*11+.43*d)
     const trench=smooth(.55,.94,-g*.579-f*.37-d*.14)
     const scratch=smooth(.91,.997,-g+.115*e)*smooth(.1,.65,b)
     tone=220+7.1*ring+11.76*f+5.65*g+13*m+6*c+3*grain-26*trench+16*scratch
     r0=2.7*b;r1=3*m;r2=10*scratch+4*d
     h=.047*ring+.066*f+.031*g+.023*c+.014*grain-.186*trench-.135*scratch
     r=.431+.062*m-.04*k+.033*e+.12*trench+.22*scratch
     ao=1-.28*trench
   }else if(metal){
     const polish=smooth(.05,.63,b*.52+f*.26+.28*m+.079*c)
     const worn=smooth(.23,.647,-coarse+.224*fine+.097*grain+.217*g)
     const spot=smooth(.52,.91,g+c*.26)*smooth(-.29,.218,k)
     tone=224+8*m+6*fine+7*polish-48*worn-9*spot-26*pits
     r0=-36*worn;r1=8*worn;r2=24*worn
     h=.008*f+.006*grain+.004*c-.068*pits+.023*worn-.014*spot
     r=.397+.045*f+.038*e+.17*worn+.128*spot-.112*polish
     ao=1-.24*pits;metallic=.995-.39*worn
   }else if(glass){
     const haze=smooth(.11,.65,.32*g+.38*f+.28*m+.123*e)
     tone=234+2*b-16*haze+4*speck
     r=.096+.033*e+.081*haze+.086*speck
     h=.387*m+.124*k+.061*b+.023*c+.0035*e
     metallic=1
   }else if(leaf){
     // Botanical UV: a pointed central lobe, fan of secondary veins.
     const vein=lines.out[p],rib=lines.ridge[p]
     const autumn=smooth(.175,.55,coarse+.31*e+.064*g)
     tone=201+31*m+20*b+17*e+54*vein+11*rib-54*pits-27*water+9*grain
     r0=36*autumn+33*vein;r1=-28*autumn+13*vein;r2=-48*autumn+36*vein
     h=.19*m+.097*c+.026*d+.33*rib+.059*vein-.052*pits
     r=.518+.106*coarse+.049*e-.061*vein
     ao=1-.095*pits
   }else if(kind==='clay'){
     const salt=smooth(.195,.705,.434*m+.31*c+.21*grain+.18*d-.087*e)
     const scab=smooth(.48,.832,-.47*c-.15*b+.318*e+.19*grain)
     const fire=.39*b+.29*d-.18*f+.14*c
     tone=219+17*coarse+15*fine+7*grain+9*e+28*salt-28*water-29*scab-47*pits-52*line
     r0=17*fire+13*salt;r1=7*fire;r2=-16*fire-11*water
     h=.53*coarse+.184*c+.141*d+.09*e+.058*grain-.745*pits-.52*scab-.44*line+.109*salt
     r=.818+.055*fine+.043*grain+.085*salt-.171*water
     ao=1-.4*pits-.22*scab-.31*line
   }else{
     const granite=kind==='rock',step=kind==='paver'
     const vug=smooth(.403,.744,d*.26+e*.41+grain*.38+b*.09)
     const grit=smooth(.35,.767,c*.38-b*.092-d*.31+e*.33)
     const quartz=smooth(.27,.684,d*.417+c*.279+grain*.31)
     const rust=smooth(.294,.73,coarse+.15*f+.221*d+.21*grain)
     const stain=water*(step?.54:1)
     const texture=19*fine+9*grain+15*quartz-52*vug-13*grit
     tone=221+16*coarse+(granite?.96:step?.81:.55)*texture-27*stain-17*rust-29*line-39*pits
     r0=6*rust+4*quartz;r1=-10*rust;r2=-24*rust-8*stain
     h=(.462*coarse+.148*c+.088*d+.063*e+.035*grain-.372*pits-.22*vug-.271*line-.091*grit)*(step?.7:1)
     r=(step?.729:.866)+.054*coarse+.052*e-.131*stain-.101*quartz+.084*grit
     ao=1-.32*pits-.15*vug-.14*line
   }
   height[p]=h*.001
   a[q]=rgb8(tone+r0);a[q+1]=rgb8(tone+r1);a[q+2]=rgb8(tone+r2)
   o[q]=rgb8(255*ao);o[q+1]=rgb8(255*r);o[q+2]=rgb8(255*metallic)
 }
 const F=n*.5/(leaf?.134:pitch)
 for(let y=0,k=0;y<n;y++)for(let x=0;x<n;x++,k++){
   const dx=F*(height[x?k-1:k+n-1]-height[x+1<n?k+1:k-n+1])
   const dy=F*(height[y+1<n?k+n:k-(n-1)*n]-height[y?k-n:k+(n-1)*n])
   const d=127.5/sqrt(1+dx*dx+dy*dy)
   normal[3*k]=rgb8(127.5+dx*d);normal[3*k+1]=rgb8(127.5+dy*d);normal[3*k+2]=rgb8(127.5+d)
 }
 return {n,pitch,a,o,normal}
}
function atlas(width=512,notify=null){
 const maps={}
 for(const k of Object.keys(specs)){
   maps[k]=material(k,width)
   if(notify)notify(k,maps[k].n)
 }
 return maps
}
module.exports={colors,specs,styles,material,atlas,lin}
