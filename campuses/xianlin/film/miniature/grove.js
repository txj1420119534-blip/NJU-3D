// Derive a near LOD from the crown proxy in form.crown. Decoding only
// applies to our own versioned glb.py layout, never to arbitrary GLBs.
// CPU data for the downloaded GLB remains byte-for-byte unchanged.
function nurseryRandom(value){
 return ()=>{value=(Math.imul(1664525,value)+1013904223)>>>0;return value/4294967296}
}

// A soft contact shadow around each stem. Store its relative level
// premultiplied by coverage so a tree on a hill cannot darken a viaduct.
function crownShadows(){
 const w=1792,h=2048,coverage=new Uint8Array(w*h*2);
 function plant(x,y,z,r){
   const a=x+1054.5,b=z+1423.5;
   const width=1.09*r+.83;
   const height=clamp((y+16)/116,0,1);
   for(let v=Math.max(0,Math.ceil(b-width));v<=Math.min(h-1,b+width);v++){
     for(let u=Math.max(0,Math.ceil(a-width));u<=Math.min(w-1,a+width);u++){
       const f=1.-((u-a)**2+(v-b)**2)/(width*width);
       if(f<=0)continue;
       const k=(u+v*w)*2;
       const shade=Math.round(f*f*245);
       if(shade>coverage[k]){
         coverage[k]=shade;coverage[k+1]=Math.round(height*shade)
       }
     }
   }
 }
 function bake(g){
   g.activeTexture(g.TEXTURE4);
   g.bindTexture(g.TEXTURE_2D,g.createTexture());
   g.texImage2D(g.TEXTURE_2D,0,g.RG8,w,h,0,g.RG,g.UNSIGNED_BYTE,coverage);
   for(const [key,value]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],
       [g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])
     g.texParameteri(g.TEXTURE_2D,key,value);
   g.activeTexture(g.TEXTURE0)
 }
 return {plant,bake}
}

// A branch tip with elliptical leaflets. Alpha and the illumination of each
// leaf are independent channels. Build it from scratch for the colour and
// the sun passes so the cutouts agree, including their distant mip levels.
function leaflet(g){
 const n=384,data=new Uint8Array(n*n*4);
 const random=nurseryRandom(9353);
 function mark(x,y,angle,w,h,light){
   const c=Math.cos(angle),s=Math.sin(angle);
   const u=Math.ceil(Math.abs(c*h)+Math.abs(s*w)),v=Math.ceil(Math.abs(s*h)+Math.abs(c*w));
   for(let j=Math.max(0,Math.floor(y-v));j<=Math.min(n-1,y+v);j++){
     for(let i=Math.max(0,Math.floor(x-u));i<=Math.min(n-1,x+u);i++){
       const a=((i-x)*c+(j-y)*s)/h,b=((j-y)*c-(i-x)*s)/w;
       if(a*a+b*b*(1+Math.abs(a)*.85)>1)continue;
       const k=4*(i+n*j);
       data[k]=255;
       data[k+1]=Math.min(255,Math.round(light*(1+.18*b+.107*a)))
     }
   }
 }
 for(let j=0;j<15;j++){
   const angle=2.399963*j,length=37+random()*106;
   const x=192+Math.cos(angle)*length,y=190+Math.sin(angle)*length;
   mark(.5*x+96,.5*y+95,angle,1.46,length*.503,64);
   for(let k=0;k<18;k++){
     const r=Math.sqrt(random()),a=2.399963*k+angle;
     mark(x+r*Math.cos(a)*45,y+r*Math.sin(a)*47,a+random()-.5,
         4.1+random()*4.7,9+random()*10,76+random()*116)
   }
 }
 // Independent noise in the other two channels. Use mip levels for
 // the small aggregate in paving and the larger mottling of a meadow.
 for(let i=0;i<n*n;i++){
   data[4*i+2]=random()*256;data[4*i+3]=random()*256
 }
 g.activeTexture(g.TEXTURE2);
 g.bindTexture(g.TEXTURE_2D,g.createTexture());
 g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,n,n,0,g.RGBA,g.UNSIGNED_BYTE,data);
 g.generateMipmap(g.TEXTURE_2D);
 for(const [key,value] of [[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],
    [g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])
   g.texParameteri(g.TEXTURE_2D,key,value);
 g.activeTexture(g.TEXTURE0)
}

// Coordinates are in crown radii laterally and total heights vertically.
// Each card carries its own stable orientation in 3D, including in a mirror
// view. No billboard is anchored to the camera.
function branchModel(type,variant,matrices,middle=false){
 const random=nurseryRandom(13832+variant+type.length*449);
 const pine=type==='spire',bush=type==='shrub';
 const vertices=[],colour=[],index=[],twig=[];
 function point(p,c,attr){
   vertices.push(...p);colour.push(...c,255);twig.push(...attr);return vertices.length/3-1
 }
 function shoot(a,b,r,s,n=4){
   const line=norm(sub(b,a)),ref=Math.abs(line[1])<.87?up:[1,0,0];
   const u=norm(cross(line,ref)),v=norm(cross(u,line));
   const i=vertices.length/3;
   for(let k=0;k<n;k++){
     const t=k*2*Math.PI/n,d=add(mul(u,Math.cos(t)),mul(v,Math.sin(t)));
     const shade=.78+random()*.41;
     for(const [p,scale]of [[a,r],[b,s]]){
       const base=[(22*shade)|0,(13*shade)|0,(7*shade)|0];
       point(add(p,mul(d,scale)),base,[0,0,0,3])
     }
     const x=i+2*k,y=i+2*((k+1)%n);
     index.push(x,y,y+1,x,y+1,x+1)
   }
 }
 function spray(o,w,h,n,shade){
   for(let k=0;k<n;k++){
     const rot=random()*6.28319,roll=(random()-.5)*2.36;
     const u=[Math.cos(rot)*w,0,Math.sin(rot)*w];
     const v=[-Math.sin(rot)*Math.sin(roll)*w,h*Math.cos(roll),Math.cos(rot)*Math.sin(roll)*w];
     const p=add(o,mul(norm(cross(u,v)),(random()-.5)*h*.85));
     const i=vertices.length/3;
     const b=clamp(shade*(.68+.48*random()),.16,1.08);
     for(const [x,y]of [[0,0],[1,0],[1,1],[0,1]]){
       point(add(add(p,mul(u,x*2-1)),mul(v,y*2-1)),[222,235,213],[x,y,b,4])
     }
     index.push(i,i+1,i+2,i,i+2,i+3)
   }
 }
 if(middle){
   // Preserve the branch-tip silhouette beyond the near tree band.
   // Cluster sprays along a spiral, retaining three-dimensional parallax
   // and their shadows. The landing point of each trunk stays fixed.
   shoot([0,-.006,0],[.036,pine?.92:.76,.039],.047,.014,5);
   const levels=pine?17:13;
   for(let j=0;j<levels;j++){
     const t=(j+random()*.7)/levels,y=pine?.2+t*.69:.37+t*.471;
     const a=2.399963*j+random()*.48;
     const r=pine?.62-.51*t:.36+.225*Math.sin(3.7*t+.1);
     const p=[Math.cos(a)*r,y,Math.sin(a)*r];
     const c=pine?.615-.38*t:.524+.14*random();
     spray(p,c,pine?.118:.168,4,.435+.61*t)
   }
   spray([0,.89,0],pine?.311:.443,.119,4,1)
 }else if(bush){
   for(let j=0;j<10;j++){
     const a=j*2.4;
     spray([Math.cos(a)*.44,.37+random()*.33,Math.sin(a)*.44],.8,.47,3,.62+.36*random())
   }
 }else{
   let p=[0,-.006,0];
   const spiral=random()*6.28;
   const height=pine?.967:.872,stages=9;
   for(let j=1;j<=stages;++j){
     const t=j/stages;
     const q=[Math.cos(spiral+3*t)*t*.089,t*height,Math.sin(spiral+t*4)*t*.082];
     shoot(p,q,.046*(1.092-t)+.008,.046*(1-t)+.008,9);p=q
   }
   const limbs=pine?76:31;
   for(let j=0;j<limbs;j++){
     const fraction=(j+random()*.65)/limbs;
     const y=pine?.179+.76*fraction:.346+fraction*.56;
     const a=spiral+2.399963*j+random()*.415;
     const len=(pine?.909-.781*fraction:.49+.41*Math.sin(3.88*fraction+.124))*(.76+random()*.31);
     const end=y+(random()-.5)*.063;
     const fork=[Math.cos(a+.23)*len*.47,y-(pine?.037:.096),Math.sin(a+.23)*len*.47];
     const root=[Math.cos(spiral+3*fork[1]/height)*.089*fork[1]/height,
         fork[1]-(pine?.001:.076),Math.sin(spiral+4*fork[1]/height)*.082*fork[1]/height];
     shoot(root,fork,pine?.012:.022,pine?.006:.011,4);
     const width=pine?.142+.12*(1-fraction):.235+.106*random();
     for(let k=-1;k<=1;k++){
       const ang=a+k*(.19+.509*random());
       const offset=len*(k===0?.87:.61+.33*random());
       const tip=[Math.cos(ang)*offset,end+random()*.072-.036,Math.sin(ang)*offset];
       if(k===0||!pine)shoot(fork,tip,.011,.003,3);
       spray(tip,width,pine?.062:.096+.042*random(),pine?2:3,.53+.481*fraction)
     }
     if(!pine)spray(fork,width,.109,2,.45+.45*fraction)
   }
   spray([0,.918,0],pine?.19:.353,.095,5,1)
 }
 const positions=new Float32Array(vertices);
 return {name:'Canopy',local:{min:[-1.65,-.05,-1.65],max:[1.65,1.15,1.65]},
    mid:[0,0,0],r:4000,family:2,ink:false,lamp:false,
    matrices:new Float32Array(matrices),instances:matrices.length/16,
    xyz:{data:positions,size:positions.length/3},color:{data:new Uint8Array(colour)},
    f:{data:new Uint16Array(index),type:5123,size:index.length},
    sprig:new Float32Array(twig),minimum:middle?68:0,reach:bush?28:middle?223:68}
}

function grove(g,parts){
 const contact=crownShadows();
 const nursery=new Map();
 let count=0;
 for(const part of parts){
   if(part.family!==2||part.instances!==1||!/_XL_(trees|bushes)_/.test(part.name))continue;
   if(part.matrices.some((n,i)=>n!==identity[i]))throw Error('植被批次需要世界坐标。');
   const vertex=new Float32Array(part.xyz.data.buffer,part.xyz.data.byteOffset,part.xyz.size*3);
   const colour=part.color.data,Index=part.f.type===5125?Uint32Array:Uint16Array;
   const idx=new Index(part.f.data.buffer,part.f.data.byteOffset,part.f.size);
   const sprig=part.sprig=new Float32Array(part.xyz.size*4);
   let v=0,f=0;
   while(v<part.xyz.size){
     const sides=Math.max(idx[f],idx[f+1],idx[f+2])-v;
     const layout={2:[7,10],5:[7,10],7:[30,42],8:[42,64]}[sides];
     if(!layout)throw Error('树冠布点顺序已变化。');
     const [size,faces]=layout,limit=v+size;
     if(limit>part.xyz.size||f+faces*3>idx.length)throw Error('树冠原型不完整。');
     const bush=sides===5,pine=sides===7;
     const origin=sides===2?v:bush?v+5:v+2*sides;
     const x=vertex[origin*3],z=vertex[origin*3+2],top=vertex[3*limit-2];
     let y=vertex[origin*3+1];
     if(sides>=7)y=vertex[3*v+1];
     if(sides===2)y-=(top-y)*.257/.743;
     const tall=top-y;
     let r=0;
     const tint=[0,0,0],start=sides<7?v:origin;
     const w=bush?2.5:2;
     for(let j=v;j<limit;j++){
       sprig[4*j]=x;sprig[4*j+1]=y;sprig[4*j+2]=z;sprig[4*j+3]=w;
       if(j<start)continue;
       const dx=vertex[j*3]-x,dz=vertex[j*3+2]-z;
       r=Math.max(r,dx*dx+dz*dz);
       for(let c=0;c<3;c++)tint[c]+=colour[j*4+c]
     }
     r=Math.sqrt(r);
     if(!(tall>0&&r>0))throw Error('植被尺寸异常。');
     for(let k=0;k<3;k++)tint[k]/=(limit-start)*255;
     contact.plant(x,y,z,r);
     const rot=Math.sin(x*471+z*87)*135;
     const c=r*Math.cos(rot),s=r*Math.sin(rot);
     const type=bush?'shrub':pine?'spire':'broad';
     const variant=Math.abs(Math.floor(rot))%(bush?2:pine?3:6);
     const key=type+variant;
     if(!nursery.has(key))nursery.set(key,{type,variant,data:[]});
     nursery.get(key).data.push(c,0,s,tint[0],0,tall,0,tint[1],-s,0,c,tint[2],x,y,z,1);
     count++;
     v=limit;f+=faces*3
   }
   if(f!==idx.length)throw Error('植被索引出现冗余。')
 }
 C.dataset.plants=count;contact.bake(g);
 for(const {type,variant,data} of nursery.values()){
   parts.push(branchModel(type,variant,data));
   if(type!=='shrub')parts.push(branchModel(type,variant,data,true))
 }
}
