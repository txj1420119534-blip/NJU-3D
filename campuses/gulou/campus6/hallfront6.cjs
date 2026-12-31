// Measured floor chain from study/dimensions.py. Positions, fanlight,
// window and profile studies follow study/walls.py and campus4/north.py.
// Local coordinates: east, height, projection towards south (m).
'use strict'
const {X,Y,Z,sgn,tau,seeded,plan,audit,yz}=require('./hallmesh6.cjs')
const {sin,cos,PI,min,max}=Math
const F1=1.065,TOWER=10.02,Y0=11.7,RUN=2.89
function ashlar(g,key,x,y,z,w,h,d,pitch,shift=0,r=.0032){
  const cnt=Math.ceil(w/pitch),step=w/cnt,left=x-w*.5,right=x+w*.5
  for(let i=-1;i<=cnt;i++){
    const a=max(left,left+(i+shift)*step),b=min(right,left+(i+shift+1)*step)
    if(b-a<.014)continue
    g.box(key,(a+b)/2,y,z,b-a-.0028,h-.0015,d,r)
  }
}
function wall(g){
 const {zone,box,wash}=g,rand=seeded(1921),u=rand.range
 zone('Bond')
 // Staggered 440 x 120 mm module as in study/textures.py. Joints are
 // recessed backing solids, with small variations in the projecting faces.
 function strip(x0,x1,y0,y1,front){
   const h=y1-y0,w=x1-x0,d=.5+front-.009
   box('bed',(x0+x1)/2,(y0+y1)/2,front-.009-d/2,w,h,d)
   for(let j=Math.floor(y0/.12);j<Math.ceil(y1/.12);j++){
     const bot=max(y0,j*.12),top=min(y1,(j+1)*.12)
     if(top-bot<.017)continue
     const start=((j%2)*.5+.137+.028*sin(j*2.67))*.44
     for(let m=Math.floor((x0-start)/.44);m<(x1-start)/.44;m++){
       const left=max(x0,start+.44*m),right=min(x1,start+.44*(m+1))
       if(right-left<.032)continue
       const value=u(.81,1.14),b=u(-.045,.048)
       wash([value+b,value,value-b*.88],u(-4,4),u(-3,3))
       box('brick',(left+right)/2,(bot+top)/2,front-.021+u(-.0022,.0022),
         right-left-u(.008,.011),top-bot-u(.007,.010),.043,u(.0017,.0037))
     }
   }
   wash()
 }
 for(const d of sgn){
   const a=(x0,x1,y0,y1,z)=>d>0?strip(x0,x1,y0,y1,z):strip(-x1,-x0,y0,y1,z)
   a(2.73,3.59,0,6.27,0)
   a(3.59,5.01,0,6.27,.085)
   box('sill',d*3.59,3.135,.013,.061,6.27,.159,.003)
   for(const [h,w,t] of [[.269,1.728,.538],[.797,1.621,.518],[1.137,1.656,.16]])
     ashlar(g,'stone',d*4.262,h,.143,w,t,.306,.97,.5)
   // The lateral reveals cast shadows into the entrance elevation.
   box('brick',d*4.774,3.135,-1.393,.47,6.27,1.812)

 }
 strip(-2.73,2.73,4.19,6.27,.1175)
 box('bed',0,F1*.5,-.25,5.46,F1,.5)
 zone('Frieze')
 for(const [h,w,d,t] of [[4.269,5.67,.65,.16],[4.43,5.76,.82,.174],[4.573,5.89,.98,.112]])
   ashlar(g,'sill',0,h,d/2-.13,w,t,d,1.3,.5)
 box('stone',0,4.327,.547,5.638,.044,.073,.004)
 for(let j=-24;j<=24;j++)box('sill',j*.114,4.311,.618,.068,.072,.155,.003)
 box('base',0,6.18,.107,5.666,.116,.485,.009)
 box('sill',0,6.068,.149,5.734,.082,.413,.008)
}
function piers(g){
 const {zone,box,rod,wash}=g,rand=seeded(200231)
 zone('Portico')
 for(const s of sgn){
   box('stone',s*1.857,1.519,.085,.907,.897,.19,.006)
   box('sill',s*1.857,1.987,.101,.918,.055,.231,.004)
 }
 for(const s of sgn)for(const x of [s*1.235,s*2.488]){
   for(let i=1;i<=6;i++)box('base',x,1.735+i*.281,.411,.335,.005,.012)
   for(const [h,w,d,t] of [[1.13,.564,.61,.159],[1.346,.487,.537,.273],[1.56,.505,.569,.161],
     [1.686,.448,.482,.093],[2.747,.338,.391,2.033],[3.76,.375,.421,.085],
     [3.867,.438,.507,.137],[3.967,.491,.54,.071],[4.089,.527,.574,.184]]){
     wash(rand.range(.942,1.07),rand(),rand())
     box('stone',x,h,.211,w,t,d,min(.006,t*.05))
   }
   wash()
   for(const dx of [-.107,0,.107])box('sill',x+dx,2.739,.408,.034,1.924,.026,.0045)
   for(const [h,w,z,t] of [[1.261,.484,.48,.019],[1.439,.484,.48,.019],[1.62,.509,.50,.023],
      [3.98,.491,.485,.019],[4.15,.53,.499,.016]])box('sill',x,h,z,w,t,.023,.0028)
   for(const sign of sgn){
     box('sill',x+sign*.18,1.35,.48,.016,.18,.023,.003)
     box('base',x+sign*.054,2.74,.407,.017,1.89,.006,.001)
     for(let i=0;i<3;i++)box('sill',x+sign*(.099+i*.047),3.867,.467,.023,.094,.019,.003)
   }
   for(let i=0;i<8;i++){
     const a=tau*i/8
     rod('stone',[x,3.867,.469],[x+.054*cos(a),3.867+.054*sin(a),.468],.009,.01485,7)
   }
   rod('sill',[x,3.867,.469],[x,3.867,.493],.024,.017,12)
 }
}
function treads(g){
 const {box,zone,rod,wash}=g
 zone('Threshold')
 const landing=RUN-7*.265,rand=seeded(71)
 box('base',0,F1/2-.025,landing/2,6.32,F1-.05,landing)
 for(let j=0;j<3;j++)ashlar(g,'step',0,F1-.024,(j+.5)*landing/3,6.32,.052,landing/3-.001,1.16,j%2*.5,.002)
 for(let j=0;j<7;j++){
   const top=(j+1)*F1/7,z=RUN-(j+.5)*.265
   box('base',0,top*.5-.02,z,6.32,top-.04,.264)
   let a=-3.16
   for(let k=-3;k<=4;k++){
     const b=k===4?3.16:(k+(j%2?.25:-.25))*.875
     wash(rand.range(.95,1.055),rand(),rand())
     box('step',(a+b)/2,top-.021,z+.001,b-a-.004,.044,.278,.004)
     box('stone',(a+b)/2,top-.097,z+.119,b-a-.004,.109,.033,.002)
     a=b
   }
   wash()
   for(const s of sgn)box('stone',s*3.043,top+.109,z,.238,.223,.265,.004)
 }
 // campus4/north_hall.py drum ends and stone cappings.
 for(const s of sgn){
   const x=s*3.046
   box('base',x,.556,1.316,.302,1.12,2.114,.008)
   box('stone',x,1.135,1.316,.354,.089,2.135,.005)
   box('sill',x,1.185,1.316,.384,.032,2.156,.005)
   box('stone',x,.28,2.51,.334,.558,.748,.011)
   box('sill',x,.553,2.51,.362,.065,.767,.005)
   for(const [r,h,mat] of [[.344,.155,'stone'],[.313,.172,'sill'],[.294,.181,'stone'],[.093,.186,'sill']])
     rod(mat,[x-h,.873,2.501],[x+h,.873,2.501],r,r,48)
   for(const d of sgn)for(let i=0;i<12;i++){
     const p=r=>[x+d*.18,.873+sin(tau*i/12)*r,2.501-cos(tau*i/12)*r]
     rod('sill',p(.115),p(.252),.011,.0199,7)
   }
 }
 box('bed',0,-.079,2,20,.098,10)
 for(let j=0;j<11;j++)ashlar(g,'step',0,-.021,-.06+j*.579,13,.044,.576,.936,j%2*.5,.002)
}
function fanlight(g){
 const {box,face,beam,rod,zone}=g
 zone('Transom')
 const crown=(q,r,z)=>[r*sin(q),3.246+.944*r*cos(q),z]
 const a=j=>PI*j/48
 for(const s of sgn){
   box('wood',s*.995,(3.245+F1)/2,-.095,.135,3.245-F1,.24,.005)
   box('oak',s*.999,2.126,-.381,.143,2.13,.264,.004)
   box('rose',s*1.059,2.627,-.422,.086,3.123,.17,.005)
   box('rose',s*2.659,2.613,-.341,.148,3.105,.331,.007)
   for(let i=0;i<24;i++){
     const u=crown(s*a(i),.991,-.113),v=crown(s*a(i+1),.991,-.113)
     const top=w=>[w[0],4.19,-.113]
     face('wood',[u,v,top(v),top(u)],Z)
   }
   box('wood',s*.997,3.718,-.125,.026,.944,.102,.002)
 }
 box('wood',0,3.247,-.072,2.093,.137,.193,.004)
 box('wood',0,4.142,-.072,5.46,.111,.172,.009)
 box('oak',0,3.252,-.40,2.088,.141,.361,.005)
 box('oak',0,4.181,-.40,5.608,.103,.361,.005)
 for(let i=-24;i<24;i++){
   const p=(r,z,j=i)=>crown(a(j),r,z)
   for(const r of [.949,.488]){
     beam('wood',p(r,-.14),p(r,-.14,i+1),.048,.11,.004)
   }
   for(const [r,mat] of [[.945,'oak'],[.491,'oak'],[.167,'gilt']]){
     const R=mat==='oak'?.012:.008
     rod(mat,p(r,-.077),p(r,-.077,i+1),R,R,6,false)
   }
   face('glass',[[0,3.246,-.214],p(.983,-.214),p(.983,-.214,i+1)],Z)
   face('wood',[[0,3.246,-.069],p(.191,-.069),p(.191,-.069,i+1)],Z)
 }
 for(let i=-18;i<=18;i+=6)beam('wood',crown(a(i),.168,-.152),crown(a(i),.988,-.152),.035,.078,.003)
 for(const s of sgn)sash(g,s*1.856,F1,4.19,1.56)
}
function sash(g,x,low,high,w){
 const h=high-low
 const box=(m,u,z,y,w,t,d,r=.002)=>g.box(m,x+u,z+low,y,w,t,d,r)
 for(const d of sgn){
   box('wood',d*(w-.067)/2,h/2,-.139,.067,h,.170)
   box('wood',0,h/2+d*(h-.071)/2,-.139,w-.134,.071,.17)
   box('panel',d*(w-.051)/2,h/2,-.056,.031,h-.021,.045)
   box('wood',d*(w-.143)/2,h/2,-.084,.019,h-.132,.085)
 }
 for(let k=0;k<2;k++){
   const z=-.166+.057*k,y=(.25+.5*k)*h
   const u=w/2-.082,v=h/4-.034
   g.face('glass',[[-u,-v],[u,-v],[u,v],[-u,v]].map(([a,b])=>[a+x,y+b+low,z-.027]),Z)
   for(const d of sgn){
     box('wood',d*(w-.201)*.5,y,z,.039,h/2-.078,.052)
     box('wood',0,y+d*(h/4-.068),z,w-.238,.062,.057)
   }
   for(let j=1;j<3;j++){
     box('wood',(w-.24)*(j/3-.5),y,z,.018,h/2-.152,.046)
     box('wood',0,y+(h/2-.16)*(j/3-.5),z-.004,w-.22,.021,.04)
   }
 }
 box('wood',0,h/2,-.102,w-.152,.099,.112,.004)
 box('panel',0,h/2+.039,-.05,w-.154,.024,.027)
 box('wood',0,.053,-.087,w-.128,.076,.131)
}
function leaf(g,s,angle){
 // Hinge and closed width from campus/north.py. Hinge open inward.
 g.zone(s>0?'Door_W':'Door_E')
 const c=cos(s*angle*PI/180),a=sin(s*angle*PI/180)
 const U=[c,0,-a],V=[a,0,c]
 const p=(x,y,z)=>[-s*.919+(x+s*.453)*c+z*a,F1+.024+y,-.357-(x+s*.453)*a+z*c]
 const box=(mat,x,y,z,w,h,d,r=.002)=>g.solid(mat,p(x,y,z),[w/2,h/2,d/2],[U,Y,V],r,true)
 g.face('glass',[p(-.357,.924,0),p(.357,.924,0),p(.357,2.046,0),p(-.357,2.046,0)],V,U)
 for(const d of sgn){
   box('rose',d*.401,1.048,0,.104,2.096,.094,.005)
   box('rose',d*.339,1.464,0,.041,1.22,.107)
   box('rose',0,1.474+d*.585,0,.775,.044,.123,.003)
   box('oak',0,1.474+d*.555,0,.737,.016,.105)
   box('bronze',s*.366,1.036,d*.051,.126,.295,.021,.004)
   g.rod('brass',p(s*.366,.931,d*.099),p(s*.366,1.142,d*.099),.015,.015,16)
   for(const h of [.93,1.142]){
     g.rod('brass',p(s*.366,h,d*.054),p(s*.366,h,d*.11),.019,.019,16)
     for(const side of sgn)g.rod('brass',p(s*.366+side*.044,h,d*.061),p(s*.366+side*.044,h,d*.066),.006,.004,8)
   }
   box('panel',0,.422,d*.045,.593,.454,.018)
   for(const h of [.161,.684]){
     box('rose',0,h,d*.047,.688,.051,.05)
     box('oak',0,h+.033,d*.049,.632,.013,.034)
   }
   for(const u of [-.321,.321])box('rose',u,.422,d*.045,.058,.519,.054)
 }
 box('rose',0,.438,0,.72,.869,.084)
 box('rose',0,2.068,0,.709,.06,.088)
 box('bronze',0,.054,0,.895,.078,.101)
 for(const h of [.241,1.035,1.874])g.rod('bronze',p(-s*.45,h-.07,0),p(-s*.45,h+.07,0),.024,.024,12)
 for(let j=-2;j<=2;j++)box('rose',j*.145,1.478,-.001,.021,1.109,.055)
 for(const m of [-.57735,.57735])for(let j=-9;j<=9;j++){
   const z=1.478+.16743*j,u=(.919-z)/m,v=(2.037-z)/m
   const A=max(-.339,min(u,v)),B=min(.339,max(u,v))
   if(B>A)g.rod('rose',p(A,m*A+z,0),p(B,m*B+z,0),.017,.017,8)
 }
}
function wings(g){
 const {box,zone,face}=g,f=-2.205
 zone('Wing')
 const bays=[6.68,9.06,11.44,13.82]
 // Study-03 first-floor returns. Low detail on the two receding bays.
 for(const d of sgn){
   const side=(l,r,a,b)=>{
     for(let j=Math.floor(a/.12);j<Math.ceil(b/.12);j++){
       const u=max(j*.12,a),v=min(b,j*.12+.12)
       if(v-u<.015)continue
       box('bed',d*(l+r)/2,(u+v)/2,f-.254,r-l,v-u,.496)
       for(let i=0;i<48;i++){
         const x=.44*(i+(j%2)*.5),L=max(l,x),R=min(r,x+.44)
         if(R-L<.035)continue
         const q=.986+.145*sin(i*17.8491+j*1.149)
         g.wash(q,x,j/17)
         // South face of each brick. Main entrance gets the full bevel.
         const left=d>0?L:-R,right=d>0?R:-L
         face('brick',[[left+.004,u+.004,f],[right-.004,u+.004,f],
           [right-.004,v-.004,f],[left+.004,v-.004,f]],Z)
       }
       g.wash()
     }
   }
   side(5.01,14.856,1.24,1.78)
   side(5.01,14.856,4.45,7.47)
   let prev=5.01
   for(const x of bays){
     side(prev,x-.62,1.78,4.45)
     prev=x+.62
     const j=d*x
     box('ink',j,3.13,f-.447,1.24,2.68,.023)
     face('glass',[[j-.56,1.85,f-.17],[j+.56,1.85,f-.17],[j+.56,4.38,f-.17],[j-.56,4.38,f-.17]],Z)
     for(const sign of sgn){
       box('wood',j+sign*.581,3.115,f-.093,.079,2.67,.17)
       box('wood',j,3.115+sign*1.299,f-.093,1.158,.072,.17)
       box('wood',j+sign*.177,3.115,f-.123,.024,2.517,.051)
     }
     for(let i=1;i<6;i++)box('wood',j,1.85+i*.419,f-.122,1.148,i===3?.103:.023,.069)
     box('sill',j,1.728,f-.035,1.443,.102,.404,.006)
     box('stone',j,1.646,f+.003,1.379,.065,.295)
   }
   side(prev,14.856,1.78,4.45)
   for(const [y,z,h,m] of [[.28,.186,.56,'base'],[.80,.14,.49,'stone'],[1.09,.22,.106,'sill'],[1.195,.156,.105,'stone'],[4.579,.108,.13,'stone'],[5.954,.162,.138,'stone']])
     box(m,d*9.933,y,f+z*.5-.028,9.846,h,z+.056)
 }
 box('brick',0,6.846,-.259,10.02,1.16,.51)
 box('step',0,-.056,1,34,.093,8)
}
function assemble(opt={}){
 const g=plan()
 wall(g);piers(g);treads(g);fanlight(g)
 if(opt.wings!==false)wings(g)
 for(const s of sgn)leaf(g,s,opt.angle??85)
 if(opt.room!==false)require('./hallroom6.cjs').room(g)
 if(opt.foliage!==false)require('./halltendril6.cjs').ivy(g,opt)
 const parts=g.finish(),stats=audit(parts)
 return {parts,stats}
}
module.exports={F1,TOWER,Y0,RUN,ashlar,wall,piers,treads,fanlight,sash,leaf,assemble}
