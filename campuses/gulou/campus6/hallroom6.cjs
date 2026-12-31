// Selected interior stations visible through the North portal. Transfer
// source centres from campus4/north_hall.py, court/north_lobby.py.
'use strict'
const {sgn,X,Y,Z,yz,blend,tau}=require('./hallmesh6.cjs')
const {add,scale}=require('./gatecast6.cjs')
const {sin,cos,PI}=Math
const F1=1.065
function room(g){
 const {zone,box,beam,rod}=g
 const b=(mat,x,n,h,w,d,t,r=0)=>box(mat,x,h,-11.7-n,w,t,d,r)
 zone('Paving')
 b('stone',0,-11.447,F1-.048,5.478,.515,.096,.004)
 b('bed',0,-5,F1-.039,8.7,13.4,.068)
 for(const s of sgn)for(let j=0;j<4;j++)b('bronze',s*.59,-11.62+j*.073,F1+.001,1.168,.015,.003)
 const diamond=(key,x,n,z,w)=>{
   const c=.7071067811865475
   g.solid(key,yz(x,n,z),[w/2,.0006,w/2],[[c,0,-c],Y,[c,0,c]])
 }
 for(let u=-10;u<10;u++)for(let j=0;j<20;j++){
    const x=(u+.5)*.435,n=-11.2+(j+.5)*.44,t=Math.min(u+10,9-u,j,19-j)
    const col=t===1?'jade':(u+j)%3?'ivory':'cream'
    b(col,x,n,F1-.014,.432,.437,.028)
    if(t>1&&(u+j)%2===0)diamond('jade',x,n,F1+.00025,.113)
    if(t===1){diamond('rose',x,n,F1+.00035,.182);diamond('ivory',x,n,F1+.00145,.078)}
 }
 b('cream',0,-.442,F1-.017,9,3.91,.034)
 zone('Lobby')
 for(const s of sgn){
   b('lime',s*4.53,-6.82,2.906,.36,8.795,3.682)
   b('oak',s*4.332,-6.82,F1+.552,.042,8.794,1.104)
   b('jade',s*4.316,-6.82,F1+.097,.076,8.789,.183)
   b('rose',s*4.316,-6.82,F1+1.134,.076,8.789,.074)
   b('lime',s*3.287,-2.415,2.9,2.14,.241,3.67)
   for(const n of [-8.944,-4.397]){
     const x=s*2.39
     b('rose',x,n,2.69,.381,.38,2.844,.006)
     b('ink',x,n,2.729,.387,.387,2.065,.003)
     b('jade',x,n,1.141,.482,.482,.152,.003)
     b('stone',x,n,1.245,.414,.414,.089,.003)
     for(const z of [1.69,3.77])b('gilt',x,n,z,.394,.394,.013)
     for(const off of [-.153,.153])b('teal',x+off,n-.194,2.729,.008,.008,1.953)
   }
   const x=s*2.39,n=-4.714
   b('ink',x,n+.093,3.159,.207,.12,.931)
   b('opal',x,n,3.159,.165,.121,.89)
   for(const d of sgn)b('wood',x+d*.088,n-.055,3.159,.018,.024,.901)
   for(const dz of [-.445,-.012,.445])b('wood',x,n,3.159+dz,.203,.164,.023)
   // Left and right four + sixteen return flights.
   const middle=s*3.482
   for(let j=0;j<4;j++){
     const u=s*(1.47+(j+.5)*.286),h=(j+1)*.175
     b('lime',u,-3.364,F1+(h-.047)/2,.286,1.648,h-.047)
     b('step',u-s*.01,-3.364,F1+h-.0235,.306,1.657,.047)
   }
   b('stone',middle,-3.364,F1+.35,1.736,1.648,.70)
   for(let j=0;j<16;j++){
     const v=-4.188-.286*(j+.5),h=(j+5)*.175
     b('lime',middle,v,F1+(h-.048)/2,1.736,.286,h-.048)
     b('step',middle,v+.011,F1+h-.024,1.736,.308,.048)
   }
   const points=[yz(s*1.515,-4.122,1.24),yz(s*2.679,-4.122,1.765),yz(s*2.679,-8.777,4.565)]
   for(const [x,y,z] of points)box('rose',x,y+.49,z,.118,1.015,.118,.004)
   for(let k=0;k<2;k++){
     const p=points[k],q=points[k+1],u=k?X:Z
     for(const h of [.075,.478,.938])beam('rose',add(p,scale(Y,h)),add(q,scale(Y,h)),h>.9?.079:.046,.053,0,u)
     for(let j=1;j<(k?26:7);j++){
       const [x,y,z]=blend(p,q,j/(k?26:7));box('rose',x,y+.5,z,.022,.86,.022)
     }
   }
   // Glazed corridor door on the opposite wall.
   b('lime',s*2.883,1.53,2.732,3.67,.204,3.334)
   b('wood',s*1.047,1.53,2.535,.151,.29,2.94)
   b('panel',s*.518,1.535,1.732,1.011,.091,1.334)
   b('opal',s*.516,1.56,3.074,.948,.027,1.444)
   for(let j=-1;j<=1;j++)b('rose',s*.514+j*.249,1.468,3.074,.022,.049,1.44)
   for(let j=0;j<5;j++)b('wood',s*.512,1.461,2.39+j*.347,1.017,.048,.031)
 }
 b('wood',0,1.53,3.947,2.29,.222,.133)
 b('lime',0,1.53,4.157,2.094,.204,.316)
 b('wood',0,1.469,2.515,.086,.181,2.901)
 b('lime',0,-4.96,4.369,9.1,13.8,.172)
 zone('Coffers')
 for(let j=0;j<5;j++){
   b('wood',(j-2)*1.035,-6.68,4.256,.079,4.20,.194)
   b('wood',0,-6.68+(j-2)*1.035,4.253,4.193,.081,.192)
 }
 for(let j=0;j<4;j++)for(let i=0;i<4;i++){
   const x=(j-1.5)*1.035,n=-6.68+(i-1.5)*1.035
   b('teal',x,n,4.253,.968,.968,.062)
   for(const d of sgn){
     b('gilt',x+d*.451,n,4.219,.013,.913,.01)
     b('gilt',x,n+d*.451,4.219,.913,.013,.01)
   }
   for(const [m,r,y] of [['gilt',.3436,4.214],['wood',.329,4.21]])
     rod(m,yz(x,n,y),yz(x,n,y+.014),r,r,24)
   for(let k=0;k<12;k++){
     const a=k*tau/12
     rod('gilt',yz(x+.141*cos(a),n+.141*sin(a),4.207),
        yz(x+.27*cos(a+.18),n+.27*sin(a+.18),4.207),.018,.008,5,false)
   }
 }
 for(const y of [-8.944,-4.397]){
    b('ink',0,y,4.204,4.692,.401,.244)
    b('gilt',0,y,4.076,4.42,.011,.015)
 }
 b('opal',0,-.422,4.221,2.16,2.408,.043)
 b('ink',0,-2.491,4.171,4.491,.189,.248)
 b('wood',0,-2.59,3.722,2.305,.139,.711,.007)
 for(const s of sgn){
   b('gilt',s*1.105,-2.664,3.722,.014,.012,.646)
   b('gilt',0,-2.664,3.722+s*.319,2.206,.012,.014)
   b('rose',s*1.146,-2.598,3.722,.061,.167,.725)
 }
 plaque(g)
}
// Four small, hand-drawn stroke sets for reading at the end of the hall.
// Conventional right to left reading. Do not treat as rubbing or typeface.
function plaque(g){
 const words=[
  ['7,9 16,17','5,37 17,45','6,86 17,61','34,14 32,59 28,79 18,93',
   '34,15 91,12','67,15 61,27','48,28 48,60 82,59 83,27 47,28','48,44 82,42',
   '66,60 66,89 58,84','47,70 40,83','78,68 91,83'],
  ['19,10 20,54 78,53 79,10 18,11','48,12 48,54','20,32 79,31',
   '12,67 7,82','31,64 30,79 34,88 68,87 74,78','45,62 58,73','78,63 94,77'],
  ['48,6 51,10 51,87 48,91 36,85','9,35 35,33 31,50 22,65 7,78',
   '56,37 64,53 79,69 94,77','84,23 66,40 61,41'],
  ['25,5 17,19 5,28','25,7 44,22','16,29 16,77 8,84','27,19 30,25',
   '16,31 39,29 39,54 16,55','17,43 39,42','15,80 32,73','24,62 40,81',
   '61,6 54,26 45,40','57,25 91,24 83,42','68,31 65,53 59,72 45,89',
   '67,48 76,72 93,88']
 ]
 for(let j=0;j<4;j++){
   const x=(j-1.5)*.465
   for(const seg of words[j]){
     const pts=seg.split(' ').map(a=>{
       const [u,v]=a.split(',').map(Number)
       return yz(x+(u-50)*.00386,-2.674,3.722+(50-v)*.00414)
     })
     for(let i=1;i<pts.length;i++)g.beam('gilt',pts[i-1],pts[i],.022,.009)
   }
 }
}
module.exports={room,plaque}
