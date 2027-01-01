'use strict';
const el=id=>document.getElementById(id);
const PI=Math.PI,rad=PI/180,clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const plus=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),scale=(a,k)=>a.map(v=>v*k);
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],unit=a=>scale(a,1/Math.hypot(...a));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function product(a,b){
 const c=new Float32Array(16);
 for(let j=0;j<4;j++)for(let i=0;i<4;i++)for(let k=0;k<4;k++)c[i+4*j]+=a[i+4*k]*b[k+4*j];
 return c;
}
function across(f){
 // Keep projected east as the horizontal axis when looking nearly
 // straight down. Even then the reconstructed rays need an orthogonal frame.
 return Math.abs(f[2])>.99999?unit(sub([1,0,0],scale(f,f[0]))):unit(cross(f,[0,0,1]));
}
function view(eye,direction){
 const f=unit(direction),r=across(f),u=cross(r,f);
 return [r[0],u[0],-f[0],0,r[1],u[1],-f[1],0,r[2],u[2],-f[2],0,-dot(r,eye),-dot(u,eye),dot(f,eye),1];
}
function projection(aspect,f,near,far,span=0){
 if(span)return [2/span,0,0,0,0,2*aspect/span,0,0,0,0,-2/(far-near),0,0,0,-(far+near)/(far-near),1];
 const k=f/18;
 return [k,0,0,0,0,k*aspect,0,0,0,0,(far+near)/(near-far),-1,0,0,2*far*near/(near-far),0];
}
// Use the actual top of a horizontal water prism. Project a reflected
// world, preserving x, y and w on that plane. Move the near clipping
// plane just above it, so the underside of the ground cannot fill the
// mirror. The far corners bound the largest dz per unit view depth.
function reflectedClip(clip,level,forward,verticalHalfTan){
 const m=product(clip,[1,0,0,0,0,1,0,0,0,0,-1,0,0,0,2*level,1]);
 const dz=-forward[2]+verticalHalfTan*Math.hypot(forward[0],forward[1]);
 const k=1.993/Math.max(.063,dz);
 for(let j=0;j<16;j+=4)m[j+2]=-m[j+3];
 m[10]+=k;m[14]-=k*(level+.008);
 return m;
}
// Clip the actual shoreline in homogeneous coordinates before dividing
// by depth. The camera may look across the water from inside its bounds.
function waterCoverage(rings,z,clip){
 let area=0;
 for(const ring of rings){
  let poly=ring.map(([x,y])=>[0,1,2,3].map(i=>x*clip[i]+y*clip[i+4]+z*clip[i+8]+clip[i+12]));
  for(const j of [2,0,1])for(const sign of [1,-1]){
   if(!poly.length)break;
   const out=[];
   let prev=poly[poly.length-1],u=prev[3]+sign*prev[j];
   for(const pt of poly){
    const v=pt[3]+sign*pt[j];
    if((v<0)!==(u<0)){
     const t=u/(u-v);
     out.push(prev.map((x,i)=>x+t*(pt[i]-x)));
    }
    if(v>=0)out.push(pt);
    prev=pt;u=v;
   }
   poly=out;
  }
  if(poly.length<3)continue;
  let a=poly[poly.length-1],sum=0;
  for(const b of poly){
   sum+=(a[0]*b[1]-a[1]*b[0])/(a[3]*b[3]);
   a=b;
  }
  area+=Math.abs(sum)/8;
 }
 return clamp(area,0,1);
}
function mirrorWeight(water,eye,clip){
 const [x,y,z]=water.origin,[w,d,h]=water.span,level=z+h;
 const above=eye[2]-level;
 if(above<=.04||above>52)return 0;
 const dist=Math.hypot(clamp(eye[0],x,x+w)-eye[0],clamp(eye[1],y,y+d)-eye[1]);
 if(dist>=109)return 0;
 // Reject invisible planes before queuing any additional geometry.
 for(const j of [0,1,2])for(const side of [-1,1]){
  const a=i=>clip[i+3]+side*clip[i+j];
  if(a(0)*(x+(a(0)>0?w:0))+a(4)*(y+(a(4)>0?d:0))+a(8)*level+a(12)<0)return 0;
 }
 const fraction=waterCoverage(water.rings,level,clip);
 return clamp((109-dist)/34,0,1)*clamp((52-above)/25,0,1)*clamp((above-.04)/.19,0,1)
        *clamp((fraction-.0017)/.017,0,1);
}
function inside(pt,ring){
 let hit=false,x=pt[0],y=pt[1];
 for(let i=0,j=ring.length-1;i<ring.length;j=i++){
  const [u,v]=ring[j],[a,b]=ring[i];
  if((v>y)!=(b>y)&&x<(a-u)*(y-v)/(b-v)+u)hit=!hit;
 }
 return hit;
}
// Restore the original bytes in place. Keep only the current field as
// scratch storage, including for a scene containing millions of corners.
function unpackMesh(scene,buffer,offset){
 if(scene.meshCodec===undefined)return;
 if(scene.meshCodec!=='delta-columns-le-v1')throw new Error('场景编码不受支持');
 let last=0;
 function field(at,n,cols,word){
  const len=n*cols*word;
  if(!(word===2||word===4)||!Number.isSafeInteger(len)||n<=0||at<last||at%word||offset+at+len>buffer.byteLength)
   throw new Error('场景网格数据不完整');
  const src=new Uint8Array(buffer,offset+at,len).slice();
  const dst=word===2?new Uint16Array(buffer,offset+at,n*cols):new Uint32Array(buffer,offset+at,n*cols);
  for(let c=0;c<cols;c++){
   let v=0,k=c*word*n;
   for(let j=c;j<n*cols;j+=cols,k++){
    let d=src[k]|(src[k+n]<<8);
    if(word===4)d|=(src[k+2*n]<<16)|(src[k+3*n]<<24);
    dst[j]=v+d;
    v=dst[j];
   }
  }
  last=at+len;
 }
 for(const m of scene.mesh){
  field(m.v,m.nv,4,2);
  field(m.i,m.ni+(m.nlo||0)+(m.nwide||0),1,m.word);
 }
}
async function decode(){
 const encoded=el('data').textContent.trim();el('data').remove();
 let bytes;
 if(Uint8Array.fromBase64)bytes=Uint8Array.fromBase64(encoded);
 else{
  const raw=atob(encoded);bytes=new Uint8Array(raw.length);
  for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
 }
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
 const buffer=await new Response(stream).arrayBuffer();
 const length=new DataView(buffer).getUint32(0,true);
 const scene=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,length)));
 const offset=(length+7)&~3;
 unpackMesh(scene,buffer,offset);
 return [scene,buffer,offset];
}
const vertex=`#version 300 es
precision highp float;
layout(location=0) in uvec4 point;
layout(location=1) in vec4 shift;
layout(location=2) in vec2 yaw;
uniform vec3 origin,span,anchor;
uniform mat4 clip;
out highp vec3 P;
flat out uint id;
void main(){
 vec3 q=(origin+vec3(point.xyz)*(1./65535.)*span)*shift.w;
 P=vec3(q.x*yaw.x-q.y*yaw.y,q.x*yaw.y+q.y*yaw.x,q.z)+shift.xyz;
 id=point.w;
 // Millimetre offsets can be lost when z and w independently cancel
 // a large campus translation. Subtract the eye before projection.
 // Keep world P for lighting, shadows, and reflection lookup.
 gl_Position=clip*vec4(P-anchor,1.);
}`;
const fragment=`#version 300 es
precision highp float;
precision highp int;
precision highp sampler2DShadow;
#ifdef SOFT_COVERAGE
uniform highp sampler2D surface;
uniform highp vec3 forward,across,above;
uniform highp vec4 sensor;
uniform highp float clipOffset;
#else
in highp vec3 P;
flat in uint id;
#endif
out vec4 outColor;
uniform vec3 eye,sun;
uniform highp usampler2D palette;
uniform mat4 light;
uniform sampler2DShadow shadowMap;
uniform highp sampler2D mirrorMap;
uniform highp vec4 rooms[21];
uniform highp vec4 mirror; // elevation, strength, inverse viewport
float random2(vec2 q){return fract(52.982*fract(dot(q,vec2(.06711056,.00583715))));}
void main(){
#ifdef SOFT_COVERAGE
 vec4 record=texelFetch(surface,ivec2(gl_FragCoord.xy),0);
 float inv=record.z;
 if(inv<=0.)discard;
 vec2 uv=(gl_FragCoord.xy-.5*vec2(textureSize(surface,0)))*sensor.xy;
 vec3 ray=forward+uv.x*across+uv.y*above;
 vec3 P=eye+ray/inv;
 uint id=uint(record.w+.5);
 vec3 N=normalize(across*record.x+above*record.y+forward*(inv-dot(record.xy,uv)));
 // Restore the same window depth for the transparent pass.
 if(sensor.z>0.)gl_FragDepth=sensor.w*(1.-sensor.z*inv);
 else gl_FragDepth=(ray.z+clipOffset*inv)/sensor.w;
#else
 vec3 N=normalize(cross(dFdx(P),dFdy(P)));
#endif
 vec3 V=eye-P;float dist=length(V);V=normalize(V);
 if(dot(N,V)<0.)N=-N;
 int stride=textureSize(palette,0).x;
 uvec4 mat=texelFetch(palette,ivec2(int(id)%stride,int(id)/stride),0);vec3 col=vec3(mat.rgb)/255.;
 int style=int(mat.a);
 vec3 L=(light*vec4(P+N*.055,1.)).xyz*.5+.5;
 float sunlit=1.;
 if(min(L.x,L.y)>0.&&max(L.x,L.y)<1.)
  sunlit=texture(shadowMap,L-vec3(0.,0.,.000141));
 float direct=max(0.,dot(N,sun))*sunlit;
 float ambient=.699+.125*N.z;
 if(style==7){ambient=.768+.087*N.z;direct=.75*direct+.134;}
 col*=ambient*vec3(.95,.99,1.054)+direct*vec3(.465,.431,.365);
 bool indoors=P.x> -16.75&&P.x<33.&&P.y>.15&&P.y<82.2&&P.z<12.&&P.z>-2.6;
 indoors=indoors||(abs(P.x+160.)<10.42&&abs(P.y+217.)<10.49&&P.z>-3.46&&P.z<6.23);
 if(indoors)col=vec3(mat.rgb)/255.*(.918+.112*N.z)*vec3(1.06,1.,.94);
 // Three vec4s per room in the same order as film/export.py.
 for(int i=0;i<7;i++){
  vec4 frame=rooms[3*i];
  if(P.z<=frame.z||P.z>=frame.w)continue;
  vec4 box=rooms[3*i+1],gate=rooms[3*i+2];
  vec2 d=P.xy-frame.xy;
  vec2 p=vec2(dot(d,box.xy),dot(d,vec2(-box.y,box.x)));
  if(p.x<=box.z||p.x>=box.w||p.y<=gate.x||p.y>=gate.y)continue;
  if(i==0){
   if(p.x<gate.z&&abs(p.y)>=gate.w)continue;
   col=vec3(mat.rgb)/255.*(.924+.08*N.z)*mix(vec3(1.02,1.01,1.),vec3(1.117,1.062,.95),smoothstep(21.76,23.37,p.x));
  }else{
   if(p.x>gate.z&&dot(p,p)>=gate.w)continue;
   col=vec3(mat.rgb)/255.*(.923+.085*N.z)*vec3(1.044,1.029,.99);
  }
  break;
 }
 if(style==4||style==5||style==6||style==3||style==13){
  vec3 refl=reflect(-V,N);
  vec3 sky=mix(vec3(.258,.434,.476),vec3(.78,.879,.922),clamp(refl.z*.62+.47,0.,1.));
  float edge=clamp(1.-abs(dot(V,N)),0.,1.);
  float k=(style==6?.42:style==4?.251:style==5?.173:.13)+.166*pow(edge,4.);
  if(style==6&&P.x< -675.&&P.y>76.&&P.y<149.)k=.021+.827*pow(edge,5.);
  if(style==6&&mirror.y>0.&&abs(P.z-mirror.x)<.002&&N.z>.96){
   vec2 uv=gl_FragCoord.xy*mirror.zw;
   float ripple=sin(P.y*6.24+P.x*.72)+.51*sin(P.x*4.03-P.y*2.3);
   float ripple2=sin(P.y*15.2-P.x*2.31)+.48*cos(P.x*11.21+P.y*7.6);
   vec2 shift=vec2(.00163*ripple2,.0049*ripple+.0031*ripple2);
   vec4 sampleColor=textureLod(mirrorMap,uv+shift,0.);
   float amount=mirror.y*sampleColor.a;
   sky=mix(sky,sampleColor.rgb,amount);
   col*=1.+.029*ripple2*amount;
  }
  col=mix(col,sky,k);
  col+=.204*pow(max(0.,dot(refl,sun)),34.)*sunlit;
 }
 if(style==9)col=mat.g<128u?vec3(mat.rgb)/255.:vec3(1.,.926,.786);
 if((style==14||style==15)&&abs(N.z)<.56){
  vec2 course=style==15?vec2(.215,.066):vec2(.063,.133);
  vec2 tc=vec2(dot(P.xy,normalize(vec2(N.y,-N.x))),P.z)/course;
  vec2 df=max(fwidth(tc),vec2(.001));
  vec2 joints=abs(fract(tc+.5)-.5), width=vec2(.0023)/course;
  vec2 coverage=1.-smoothstep(width-.5*df,width+.5*df,joints);
  coverage=mix(coverage*min(3.*width/df,vec2(1.)),width*2.,smoothstep(vec2(.1),vec2(.54),df));
  col*=.98-.21*max(coverage.x,coverage.y);
 }
 if(style==11&&dist<53.)col*=1.+.083*(random2(floor(vec2(P.x*1.6,P.z*46.+P.y*31.)))-.5);
 if(style==12||style==10){
  vec2 slab=abs(fract(P.xy*vec2(.24,.23))-.5);
  float band=1.-smoothstep(.002,.011,min(slab.x,slab.y));
  col*=1.+.083*(random2(floor(P.xy*3.6))-.5)-.118*band*(1.-smoothstep(25.,68.,dist));
 }
 if(style==1||style==7)col*=1.+.092*(random2(floor(P.xy*4.+P.z*2.))-.5);
 bool tiled=(P.x> -298.&&P.x< -232.&&abs(P.y+355.)<21.)||
            (abs(P.x)<31.84&&P.y> -32.76&&P.y< -.02)||
            (P.x> -220.&&P.x< -117.&&P.y> -42.&&P.y<54.)||
            (P.x> -104.4&&P.x< -25.1&&abs(P.y+272.)<27.);
 if(style==8&&dist<54.&&abs(N.z)>.86&&!tiled){
  vec2 grid=abs(fract(P.xy*.92)-.5);
  col*=1.-.127*(1.-smoothstep(.004,.018,min(grid.x,grid.y)))*(1.-smoothstep(25.,54.,dist));
 }
 float haze=(1.-exp(-.00071*dist))*(eye.z>90.?.22:1.);
 haze+=.49*smoothstep(2100.,4050.,dist)*(1.-haze);
 col=mix(col,vec3(.846,.88,.873),haze);
 outColor=vec4(col,style==13?.40+.48*pow(1.-abs(dot(V,N)),4.):1.);
}`;
const skymesh=`#version 300 es
out vec2 uv;
void main(){
 vec2 a=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 uv=a;gl_Position=vec4(a*2.-1.,.99999,1.);
}`;
const skyfrag=`#version 300 es
precision mediump float;
in vec2 uv;
out vec4 outColor;
void main(){outColor=vec4(mix(vec3(.94,.925,.855),vec3(.43,.699,.88),smoothstep(.26,1.2,uv.y)),1.);}
`;
function lensFor(camera,ratio){
 if(ratio>=1)return camera.lens;
 if(camera.eye[2]>240)return camera.lens*.84;
 return camera.lens*(1+.46*(1-ratio));
}
// The printed width, camera target and zoom remain properties of the model.
// Fit its measured extremities around the actual buttons at the current size.
function sheetPadding(canvas,scene,aspect){
 const id=scene.elevation;
 if(!id)return 1;
 const [left,right,base,roof]=scene.sheets[id],span=scene.cameras[id].ortho;
 const w=canvas.clientWidth,h=canvas.clientHeight,gap=9;
 const top=Math.max(document.querySelector('header').getBoundingClientRect().bottom,
                    el('destination').getBoundingClientRect().bottom);
 const bottom=document.querySelector('nav').getBoundingClientRect().top;
 const actions=el('actions').getBoundingClientRect();
 const mx=w/span,my=aspect*h/span;
 const room=n=>Math.max(.105*h,n-gap);
 // A tall screen can show small towers at a naturally larger scale.
 const halfWidth=aspect<.96?.432*w:.5*w-gap;
 let k=Math.max(aspect<.96?.47:1.025,Math.max(left,right)*mx/Math.max(1,halfWidth),
                base*my/room(bottom-.5*h),roof*my/room(.5*h-top));
 if(.5*h+base*my/k>actions.top-gap)
  k=Math.max(k,right*mx/Math.max(1,actions.left-.5*w-gap));
 return k;
}

// Planes match the pixel-space projection, including the vertical
// fallback in view(). Coordinates passed to outside() are eye relative.
// Inflate the box by 24 mm for float32 attributes and arithmetic.
function sight(camera,ratio,reflected){
 const f=unit(camera.direction);
 const s=across(f),v=cross(s,f);
 const a=18/lensFor(camera,ratio),b=a/ratio;
 const near=reflected?0:.094+Math.max(0,camera.eye[2]-57)*.31;
 const planes=[f.concat(-near)];
 for(const d of [-1,1]){
  planes.push(plus(scale(f,a),scale(s,d)).concat(0));
  planes.push(plus(scale(f,b),scale(v,d)).concat(0));
 }
 if(!reflected)planes.push(scale(f,-1).concat(11700));
 let test=null;
 function outside(x,y,z,u,v,w,cs=1,sn=0){
  for(let j=0;j<planes.length;j++){
   const p=planes[j],h=p[0],k=p[1],l=p[2];
   if(h*x+k*y+l*z+p[3]+.024+Math.abs(h*cs+k*sn)*u+Math.abs(k*cs-h*sn)*v+Math.abs(l)*w<0)return true;
  }
  return !!test&&test(x,y,z,u,v,w,cs,sn);
 }
 return {outside,f,s,v,a,b,near,setTest:q=>test=q};
}

function viewRange(m,transit){
 return Math.min(m.views===3?(transit?34:184):Infinity,
   m.group==='room109'&&m.name!=='room109_lining'?31:Infinity,
   m.name==='hall_interior'||m.name==='hall_finish'?52:Infinity);
}

function renderer(canvas,scene,buffer,offset){
 const gl=canvas.getContext('webgl2',{alpha:false,antialias:true,powerPreference:'high-performance',preserveDrawingBuffer:false});
 if(!gl)throw Error('需要支持 WebGL 2 的浏览器和显卡');
 const program=(vs,fs)=>{
  const p=gl.createProgram();
  for(const [source,type] of [[vs,gl.VERTEX_SHADER],[fs,gl.FRAGMENT_SHADER]]){
   const shader=gl.createShader(type);gl.shaderSource(shader,source);gl.compileShader(shader);
   if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
   gl.attachShader(p,shader);
  }
  gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
  const q={program:p};
  for(const name of ['origin','span','clip','anchor','eye','sun','palette','light','shadowMap','mirror','mirrorMap'])
   q[name]=gl.getUniformLocation(p,name);
  return q;
 };
 const lit=program(vertex,fragment),sky=program(skymesh,skyfrag),sh=program(vertex,'#version 300 es\nprecision highp float;void main(){}');
 const items=[];
 function upload(target,data,usage=gl.STATIC_DRAW){
  const b=gl.createBuffer();gl.bindBuffer(target,b);gl.bufferData(target,data,usage);return b;
 }
 for(const m of scene.mesh){
  const vao=gl.createVertexArray();gl.bindVertexArray(vao);
  upload(gl.ARRAY_BUFFER,new Uint16Array(buffer,offset+m.v,m.nv*4));
  gl.vertexAttribIPointer(0,4,gl.UNSIGNED_SHORT,8,0);gl.enableVertexAttribArray(0);
  const length=m.ni+(m.nlo||0)+(m.nwide||0);
  upload(gl.ELEMENT_ARRAY_BUFFER,m.word===2?new Uint16Array(buffer,offset+m.i,length):new Uint32Array(buffer,offset+m.i,length));
  const original=new Float32Array(buffer,offset+m.inst,6*m.n);
  const inst=upload(gl.ARRAY_BUFFER,original,gl.DYNAMIC_DRAW);
  gl.vertexAttribPointer(1,4,gl.FLOAT,false,24,0);gl.vertexAttribDivisor(1,1);gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(2,2,gl.FLOAT,false,24,16);gl.vertexAttribDivisor(2,1);gl.enableVertexAttribArray(2);
  const center=plus(m.origin,scale(m.span,.5));
  const copies=m.plant||m.n>1||original[0]!==0||original[1]!==0||original[2]!==0||
               original[3]!==1||original[4]!==1||original[5]!==0;
  const chunks=spans(m,buffer,offset,original);
  items.push({...m,vao,inst,original,center,chunks,copies,
    radius:Math.hypot(...m.span)*.51,tmp:new Float32Array(original.length)});
 }
 gl.bindVertexArray(null);
 scene.daytime=1;
 gl.useProgram(lit.program);
 // One integer texel per material avoids consuming fragment uniform
 // vectors. Keep the exact 8-bit colour channels and the raw style index.
 const palette=gl.createTexture();
 gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,palette);
 const columns=Math.min(scene.materials.length,gl.getParameter(gl.MAX_TEXTURE_SIZE));
 const rows=Math.ceil(scene.materials.length/columns),texels=new Uint8Array(4*columns*rows);
 texels.set(scene.materials.flat());
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8UI,columns,rows,0,
   gl.RGBA_INTEGER,gl.UNSIGNED_BYTE,texels);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
 gl.uniform4fv(gl.getUniformLocation(lit.program,"rooms[0]"),new Float32Array(scene.rooms.flat()));
 gl.uniform1i(lit.palette,1);
 gl.activeTexture(gl.TEXTURE0);
 gl.uniform1i(lit.shadowMap,0);
 gl.uniform1i(lit.mirrorMap,2);
 gl.enable(gl.DEPTH_TEST);
 const rasterizer=coverage(buffer,offset);
 let surfaceProgram=null;
 const mirrorUniform=new Float32Array(4);
 let sunPosition=null,sunClip=null;
 function saveCoverage(g,camera,reflected){
  if(!surfaceProgram){
   const src=fragment.replace('#version 300 es','#version 300 es\n#define SOFT_COVERAGE');
   const q=program(skymesh,src);
   for(const key of ['forward','across','above','sensor','surface','clipOffset'])
    q[key]=gl.getUniformLocation(q.program,key);
   q.texture=gl.createTexture();
   gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,q.texture);
   for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.NEAREST],[gl.TEXTURE_MAG_FILTER,gl.NEAREST],
       [gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);
   gl.useProgram(q.program);
   gl.uniform1i(q.shadowMap,0);gl.uniform1i(q.palette,1);gl.uniform1i(q.mirrorMap,2);gl.uniform1i(q.surface,3);
   gl.uniform4fv(gl.getUniformLocation(q.program,'rooms[0]'),new Float32Array(scene.rooms.flat()));
   surfaceProgram=q;
  }
  const q=surfaceProgram;
  gl.bindVertexArray(null);
  gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,q.texture);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,g.w,g.h,0,gl.RGBA,gl.FLOAT,g.data);
  gl.useProgram(q.program);gl.uniform3fv(q.eye,g.eye);
  gl.uniform3fv(q.sun,sunPosition);gl.uniformMatrix4fv(q.light,false,sunClip);
  gl.uniform3fv(q.forward,g.f);gl.uniform3fv(q.across,g.right);gl.uniform3fv(q.above,g.up);
  const plane=camera.plane;
  gl.uniform4f(q.sensor,1/g.sx,1/g.sy,reflected?-1:g.near,reflected?plane[1]:11700/(11700-g.near));
  gl.uniform1f(q.clipOffset,reflected?g.eye[2]-plane[0]:0);
  gl.uniform4fv(q.mirror,mirrorUniform);
  gl.drawArrays(gl.TRIANGLES,0,3);
  gl.useProgram(lit.program);
  canvas.dataset[reflected?'reflectedWrites':'screenWrites']=String(g.covered);
 }
 const layers={};
 for(const [key,ids] of Object.entries(scene.elevations)){
  if(!ids.length||!scene.cameras[key].ortho)throw Error('缺少立面数据 '+key);
  layers[key]=new Set(ids.map(i=>items[i]));
 }
 function batch(p,eye,shadow,transit,camera=null,reflected=false,prepare=null){
  const probe=canvas.dataset.probe;
  let drawn=0,draws=0,selected=0;
  const ratio=canvas.width/canvas.height;
  const cone=camera&&!camera.span&&!shadow?sight(camera,ratio,reflected):null;
  let covering=software&&!!cone;
  if(covering)rasterizer.start(cone,camera,reflected?size:Math.round(canvas.width*grid),reflected?size:Math.round(canvas.height*grid));
  function finishCoverage(){
   if(!covering)return;
   covering=false;cone.setTest(null);
   const g=rasterizer.result();
   if(prepare)prepare(g);
   saveCoverage(g,camera,reflected);
  }
  const scaleByLens=camera&&!camera.span?Math.max(.7,lensFor(camera,ratio)/25):1;
  const cut=(reflected?58:software?127:285)*(transit ? .45 : 1)*scaleByLens;
  const wideCut=(reflected?156:software?291:690)*(transit ? .43 : 1)*scaleByLens;
  // Detail selection is shared by a collection of copies. Keep its
  // generous distance sphere independent of actual draw rejection. A
  // partly hidden nearby tree must not coarsen a visible one behind it.
  function choosesDetail(x,y,z,r){
   if(!cone)return true;
   const depth=x*cone.f[0]+y*cone.f[1]+z*cone.f[2];
   if(depth+1.2*r<0)return false;
   const u=Math.abs(x*cone.s[0]+y*cone.s[1]+z*cone.s[2]);
   const v=Math.abs(x*cone.v[0]+y*cone.v[1]+z*cone.v[2]);
   return u<=cone.a*depth+r*(1.12+cone.a)&&v<=cone.b*depth+r*(1.12+cone.b);
  }
  function draw(m,count,reduced=false,wide=false){
   const indices=wide?m.nwide:reduced?m.nlo:m.ni;
   if(!indices)return;
   if(!covering){
    gl.bindVertexArray(m.vao);
    gl.uniform3fv(p.origin,m.origin);gl.uniform3fv(p.span,m.span);
   }
   if(m.glazing){gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);}
   const start=wide?m.ni+(m.nlo||0):reduced?m.ni:0;
   const previous=draws;
   const ranges=cone&&m.chunks?.[start],format=m.word===2?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT;
   function emit(i,n){
    if(covering)rasterizer.submit(m,i,n,count);
    else gl.drawElementsInstanced(gl.TRIANGLES,n,format,i*m.word,count);
    drawn+=n*count/3;draws++;
   }
   if(ranges){
    let first=-1,last=0;
    for(const q of ranges){
     if(cone.outside(q.x-eye[0],q.y-eye[1],q.z-eye[2],q.a,q.b,q.c))continue;
     if(first>=0&&q.start-last<=3*192){last=q.end;continue;}
     if(first>=0)emit(first,last-first);
     first=q.start;last=q.end;
    }
    if(first>=0)emit(first,last-first);
   }else emit(start,indices);
   if(probe&&draws!==previous&&m.name.startsWith(probe))selected+=count;
   if(m.glazing){gl.depthMask(true);gl.disable(gl.BLEND);}
  }
  // Sort only transparent batches, never the opaque campus.
  const sheets=items.filter(m=>m.glazing).sort((a,b)=>
    Math.hypot(...sub(b.center,eye))-Math.hypot(...sub(a.center,eye)));
  for(const m of items.filter(m=>!m.glazing).concat(shadow?[]:sheets)){
   if(m.glazing&&covering)finishCoverage();
   if(scene.sheet){
    if(!layers[scene.sheet].has(m))continue;
    // Restore the full instance buffer even if a street view culled
    // most copies. Use the same whole components for sun and camera.
    gl.bindBuffer(gl.ARRAY_BUFFER,m.inst);gl.bufferSubData(gl.ARRAY_BUFFER,0,m.original);
    draw(m,m.n);continue;
   }
   if(m.group==='works'&&!scene.works)continue;
   if(!scene.outside&&((m.group==='city'&&!m.name.startsWith('city_hills'))||
                       m.group==='copse'||m.group==='southScreen'))continue;
   if(software&&shadow&&(m.views===3||['city','copse','walkers','bikes','lighting','land'].includes(m.group)))continue;
   if(software&&m.views===3&&(shadow||eye[2]>52))continue;
   if(software&&transit&&m.views===2&&eye[2]>26)continue;
   let count=m.n;
   const d=sub(m.center,eye);
   const near=Math.hypot(...d)-m.radius;
   const u=m.span[0]*.5,v=m.span[1]*.5,w=m.span[2]*.5;
   // The shared source mesh is near local (0,0). Its scene copies
   // can be hundreds of metres away. Cull those inside the loop.
   const copies=m.copies;
   const range=viewRange(m,transit);
   if(reflected&&(m.name.endsWith('_water')||m.group==='city'||m.group==='copse'))continue;
   if(!copies&&((reflected&&near>322)||(cone&&cone.outside(d[0],d[1],d[2],u,v,w))||near>range))continue;
   if(m.group==='city'){
    if(shadow&&near>900)continue;
    if(software&&!m.name.startsWith('city_hills')&&near>(eye[2]>95?2560:1350))continue;
    if(software&&m.name.startsWith('city_roadside')&&near>1100)continue;
    if(software&&eye[2]<95&&m.name.startsWith('city_streets')&&near>710)continue;
    if(software&&m.name.startsWith('city_roadside')&&near>(eye[2]>95?945:435))continue;
    if(software&&transit&&!m.name.startsWith('city_hills')&&near>670)continue;
   }
   if(transit&&m.views===1&&eye[2]>30)continue;
   if(transit&&m.name.startsWith('land_marks_')&&near>80)continue;
   if(m.name.startsWith('land_')&&near>(transit?490:1120)&&eye[2]<55)continue;
   if(m.group==='city'&&m.name.startsWith('city_hills')&&shadow)continue;
   // Vertical viewing distance is immaterial in an orthographic view.
   const extent=camera?.span||near;
   let reduced=m.nlo!==undefined&&(shadow||extent>cut);
   let wide=m.nwide!==undefined&&((shadow&&software)||(!shadow&&extent>wideCut));
   if(copies){
    reduced=m.nlo!==undefined;
    wide=m.nwide!==undefined&&(!shadow||software);
    let a=m.original,placed=0;
    for(let i=0;i<a.length;i+=6){
     const x=a[i]-eye[0],y=a[i+1]-eye[1],z=a[i+2]-eye[2],dist=x*x+y*y+z*z;
     const size=a[i+3],cs=a[i+4],sn=a[i+5];
     const dx=x+size*(cs*m.center[0]-sn*m.center[1]),dy=y+size*(sn*m.center[0]+cs*m.center[1]),dz=z+size*m.center[2];
     const hidden=cone&&cone.outside(dx,dy,dz,u*size,v*size,w*size,cs,sn);
     if(hidden&&!((reduced&&dist<cut*cut)||(wide&&dist<wideCut*wideCut)))continue;
     if(reflected&&dist>(322+Math.max(3,(m.radius+Math.hypot(...m.center))*size))**2)continue;
     if(range!==Infinity&&dx*dx+dy*dy+dz*dz>(range+m.radius*size)**2)continue;
     if(!shadow&&eye[2]<60&&dist>(transit?390000:720000))continue;
     if(m.group==='grove'||m.plant){
      const r=transit?(eye[2]>30?0:reflected?14:28):(m.plant||82)*(reflected?.446:1);
      if(shadow&&!m.far)continue;
      if(!shadow&&(m.far?dist<r*r:dist>=r*r))continue;
     }else if(m.views===2&&dist>(transit?12100:84100))continue;
     if(hidden&&!choosesDetail(x,y,z,Math.max(3,(m.radius+Math.hypot(...m.center))*size)))continue;
     const measure=camera?.span?camera.span**2:dist;
     if(!shadow&&measure<cut*cut)reduced=false;
     if(!shadow&&measure<wideCut*wideCut)wide=false;
     if(hidden)continue;
     m.tmp.set(a.subarray(i,i+6),placed*6);placed++;
    }
    if(!placed)continue;
    if(!covering||m.glazing){gl.bindBuffer(gl.ARRAY_BUFFER,m.inst);gl.bufferSubData(gl.ARRAY_BUFFER,0,m.tmp,0,placed*6);}
    count=placed;
   }
   draw(m,count,reduced,wide);
  }
  finishCoverage();
  const kind=shadow?'shadow':reflected?'reflected':'drawn';
  canvas.dataset[kind+'Faces']=String(drawn);
  canvas.dataset[kind+'Draws']=String(draws);
  if(probe)canvas.dataset[kind+'Probe']=String(selected);
  gl.bindVertexArray(null);
 }
 const debug=gl.getExtension('WEBGL_debug_renderer_info');
 const software=debug&&/swiftshader|llvmpipe|software/i.test(gl.getParameter(debug.UNMASKED_RENDERER_WEBGL));
 const shadowSize=Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE),software?768:innerWidth<720?1024:2048);
 const depth=gl.createTexture();gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,depth);
 gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,shadowSize,shadowSize);
 for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],
     [gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],
     [gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL]])gl.texParameteri(gl.TEXTURE_2D,k,v);
 const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
 gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,depth,0);
 gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('WebGL 阴影缓冲不可用');
 // Fixed small buffer, reused when looking at either Yun or Ming Lake.
 // A separate texture keeps the attached colour out of the active samplers.
 const pools=items.filter(m=>['yunLake_water','minghu_water'].includes(m.name));
 for(const pool of pools){
  const [x,y]=pool.origin,[w,d]=pool.span;
  pool.rings=scene.water.filter(r=>r.length&&r.every(([u,v])=>
    u>=x-.05&&v>=y-.05&&u<=x+w+.05&&v<=y+d+.05));
 }
 const size=software?416:832;
 function texture(width){
  const t=gl.createTexture();
  gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,t);
  gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,width,width);
  for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],
      [gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);
  return t;
 }
 const mirrorTexture=texture(size),blank=texture(1);
 const mirrorFB=gl.createFramebuffer(),mirrorDepth=gl.createRenderbuffer();
 gl.bindFramebuffer(gl.FRAMEBUFFER,mirrorFB);
 gl.bindRenderbuffer(gl.RENDERBUFFER,mirrorDepth);
 gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,size,size);
 gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,mirrorDepth);
 gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,mirrorTexture,0);
 const available=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindRenderbuffer(gl.RENDERBUFFER,null);
 // Test water against opaque depth, not against the screen footprint
 // alone. Glass is drawn afterwards and can still reveal a reflection.
 const waterStyles=scene.materials.map(mat=>mat[3]===6);
 function seesWater(g){
  const d=g.data;
  for(let i=2,n=4*g.w*g.h;i<n;i+=4)if(d[i]&&waterStyles[d[i+1]])return true;
  return false;
 }
 function reflect(camera,clip,w,h,transit,surface){
  gl.useProgram(lit.program);
  mirrorUniform.fill(0);gl.uniform4fv(lit.mirror,mirrorUniform);
  canvas.dataset.reflectedFaces='0';canvas.dataset.reflectedDraws='0';
  canvas.dataset.reflectedPool='';
  canvas.dataset.screenWrites=canvas.dataset.reflectedWrites='0';
  if(!available||scene.sheet||camera.span)return;
  const eye=camera.eye;
  for(const pond of pools){
   const weight=mirrorWeight(pond,eye,clip);
   if(!weight)continue;
   if(surface&&!seesWater(surface))return;
   const level=pond.origin[2]+pond.span[2];
   const m=reflectedClip(clip,level,camera.direction,18*h/(lensFor(camera,w/h)*w));
   const reflectedEye=[eye[0],eye[1],2*level-eye[2]];
   const direction=[camera.direction[0],camera.direction[1],-camera.direction[2]];
   gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,blank);
   gl.bindFramebuffer(gl.FRAMEBUFFER,mirrorFB);
   gl.viewport(0,0,size,size);gl.clearColor(0.,0.,0.,0.);
   gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.uniform3f(lit.anchor,0,0,0);
   gl.uniform3fv(lit.eye,reflectedEye);gl.uniformMatrix4fv(lit.clip,false,m);
   const plane=[level+.008,2*Math.max(.063,-camera.direction[2]+18*h/(lensFor(camera,w/h)*w)*Math.hypot(...camera.direction.slice(0,2)))/1.993];
   batch(lit,reflectedEye,false,transit,{...camera,eye:reflectedEye,direction,plane},true);
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);
   gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,mirrorTexture);
   mirrorUniform.set([level,weight,1/w,1/h]);gl.uniform4fv(lit.mirror,mirrorUniform);
   canvas.dataset.reflectedPool=pond.group;
   break;
  }
 }
 scene.outside=true;
 let shadowState=null,dayState=null,stageState=null,maskState=null;
 function bake(){
 const sun=scene.suns[scene.daytime].working;
 const sheet=scene.sheet&&scene.cameras[scene.sheet];
 const center=sheet?sheet.target:[-311,-40,0],radius=sheet?sheet.ortho*1.22:1650;
 const light=product(projection(1,1,1,2*radius,sheet?radius*1.58:1380),
   view(plus(center,scale(sun,radius)),scale(sun,-1)));
 gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
 gl.viewport(0,0,shadowSize,shadowSize);gl.clear(gl.DEPTH_BUFFER_BIT);
 gl.useProgram(sh.program);gl.uniformMatrix4fv(sh.clip,false,light);
 gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.36,2);batch(sh,[-55,-101,0],true,false);gl.disable(gl.POLYGON_OFFSET_FILL);
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);
 gl.useProgram(lit.program);gl.uniformMatrix4fv(lit.light,false,light);
 gl.uniform3fv(lit.sun,sun);sunPosition=sun;sunClip=light;
 shadowState=scene.outside;dayState=scene.daytime;stageState=scene.works;maskState=scene.sheet;
 }
 // Never queue an unbounded stream of frames on an overloaded GPU. Keep
 // input and camera motion live, and submit the most recent pose when ready.
 let pending=null;
 function complete(){
  if(pending){
   const state=gl.clientWaitSync(pending,0,0);
   if(state===gl.TIMEOUT_EXPIRED)return false;
   if(state===gl.WAIT_FAILED)throw Error('GPU fence failure');
   gl.deleteSync(pending);pending=null;
  }
  return true;
 }
 // Resolve the opaque and transparent passes together. The sample grid
 // uses 2x per axis at rest and 1.5x in transit. The screen size is unchanged.
 let sampleTarget=null,grid=1;
 function beginGrid(w,h){
  if(!sampleTarget){
   const q=program(skymesh,`#version 300 es
precision highp float;
uniform sampler2D colorGrid;
in vec2 uv;
out vec4 outColor;
void main(){outColor=texture(colorGrid,uv);}`);
   gl.useProgram(q.program);
   gl.uniform1i(gl.getUniformLocation(q.program,"colorGrid"),3);
   q.buffer=gl.createFramebuffer();q.depth=gl.createRenderbuffer();q.tex=gl.createTexture();
   gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,q.tex);
   for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],
      [gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);
   sampleTarget=q;
  }
  const q=sampleTarget;
  gl.bindFramebuffer(gl.FRAMEBUFFER,q.buffer);
  if(q.w===w&&q.h===h)return;
  gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,q.tex);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,q.tex,0);
  gl.bindRenderbuffer(gl.RENDERBUFFER,q.depth);
  gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,q.depth);
  gl.bindRenderbuffer(gl.RENDERBUFFER,null);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error("无法创建采样缓冲");
  q.w=w;q.h=h;
 }
 function resolveGrid(w,h){
  const q=sampleTarget;
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  gl.viewport(0,0,w,h);
  gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,q.tex);
  gl.bindVertexArray(null);gl.disable(gl.DEPTH_TEST);
  gl.useProgram(q.program);gl.drawArrays(gl.TRIANGLES,0,3);gl.enable(gl.DEPTH_TEST);
 }
 function paint(camera,transit){
  if(!complete())return false;
  if(scene.outside!==shadowState||scene.daytime!==dayState||scene.works!==stageState||scene.sheet!==maskState)bake();
  const ratio=Math.min(devicePixelRatio,1.6,(software?(transit?440:800):(transit?790:1600))/Math.max(canvas.clientWidth,canvas.clientHeight));
  const w=Math.round(canvas.clientWidth*ratio),h=Math.round(canvas.clientHeight*ratio);
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
  const far=11700,near=.094+Math.max(0,camera.eye[2]-57)*.31;
  const padding=sheetPadding(canvas,scene,w/h);
  camera.padding=padding;
  const proj=projection(w/h,lensFor(camera,w/h),near,far,camera.span*padding);
  const clip=product(proj,view(camera.eye,camera.direction));
  grid=software&&!scene.sheet&&!camera.span?(transit?1.5:2):1;
  canvas.dataset.sampleScale=String(grid);
  const width=Math.round(grid*w),height=Math.round(grid*h);
  function prepare(surface){
   reflect(camera,clip,width,height,transit,surface);
   if(grid>1)beginGrid(width,height);
   gl.viewport(0,0,width,height);gl.clear(gl.DEPTH_BUFFER_BIT|gl.COLOR_BUFFER_BIT);
   if(scene.sheet){
    gl.clearColor(.751,.809,.817,1.);gl.clear(gl.COLOR_BUFFER_BIT);
   }else{
    gl.disable(gl.DEPTH_TEST);gl.useProgram(sky.program);gl.drawArrays(gl.TRIANGLES,0,3);gl.enable(gl.DEPTH_TEST);
   }
   gl.useProgram(lit.program);
   gl.uniform3fv(lit.eye,camera.eye);
   gl.uniform3fv(lit.anchor,camera.eye);
   gl.uniformMatrix4fv(lit.clip,false,product(proj,view([0,0,0],camera.direction)));
  }
  if(grid===1)prepare(null);
  batch(lit,camera.eye,false,transit,camera,false,grid>1?prepare:null);
  if(grid>1)resolveGrid(w,h);
  canvas.dataset.elevation=scene.sheet||'';
  pending=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);gl.flush();
  return true;
 }
 paint.complete=complete;
 return paint;
}

function grounds(scene,buffer,offset){
 const q=scene.grid;
 const heights=new Int16Array(buffer,offset+q.offset,q.width*q.height);
 const obstacles=scene.barriers.map(([id,x,y,w,d,z,h,a])=>({id,x,y,r:w*.5,t:d*.5,z,h,c:Math.cos(a),s:Math.sin(a)}));
 for(const m of scene.mesh)if(m.group==='grove'&&m.far){
  const t=new Float32Array(buffer,offset+m.inst,6*m.n);
  for(let i=0;i<t.length;i+=6)obstacles.push({id:'tree',x:t[i],y:t[i+1],z:t[i+2],r:.19,t:.19,c:1,s:0,h:3.2});
 }
 // Index the complete, rotated and padded footprint. Restricting to
 // the cell of the centre misses long walls when crossing a cell edge.
 const cells=new Map(),cell=n=>Math.floor(n/12),bin=(i,j)=>i*4096+j;
 for(const a of obstacles){
  const dx=(a.r+.21)*Math.abs(a.c)+(a.t+.21)*Math.abs(a.s)+1e-6;
  const dy=(a.r+.21)*Math.abs(a.s)+(a.t+.21)*Math.abs(a.c)+1e-6;
  for(let i=cell(a.x-dx);i<=cell(a.x+dx);i++)
   for(let j=cell(a.y-dy);j<=cell(a.y+dy);j++){
    const k=bin(i,j);
    if(!cells.has(k))cells.set(k,[]);
    cells.get(k).push(a);
   }
 }
 const lake=scene.metadata.xinghu;
 const ming=scene.metadata.minghu;
 const grades=ming?new Int16Array(buffer,offset+ming.grade[1],
     ming.grade[0]*(1+Math.ceil(ming.bounds[3]-ming.bounds[1]))):null;
 function onDeck(x,y){
  return ming&&ming.deck.some(([u,v,r])=>(x-u)**2+(y-v)**2<=r*r);
 }
 function onTrail(x,y,line,w){
  for(let i=1;i<line.length;i++){
   const [a,b]=line[i-1],u=line[i][0]-a,v=line[i][1]-b;
   const t=clamp(((x-a)*u+(y-b)*v)/(u*u+v*v),0,1);
   if((x-a-u*t)**2+(y-b-v*t)**2<=w*w)return true;
  }
  return false;
 }
 function garden(x,y){
  if(onDeck(x,y))return ming.z;
  if(inside([x,y],ming.apron)){
   const t=clamp((y+330)/10.6,0,1);
   return ming.z+.489*t*t*(3-2*t);
  }
  const [x0,y0,x1,y1]=ming.bounds;
  if(x<x0||x>=x1||y<y0||y>y1)return;
  const width=ming.grade[0],a=x-x0,b=y-y0,i=Math.floor(a),j=Math.floor(b);
  const dx=a-i,dy=b-j,k=i+j*width;
  const z=((1-dx)*((1-dy)*grades[k]+dy*grades[k+width])+
     dx*((1-dy)*grades[k+1]+dy*grades[k+width+1]))/1000;
  return z+((onTrail(x,y,ming.track,ming.width*.5)||onTrail(x,y,ming.back,.751)) ? .046 : 0);
 }
 function nearLake(x,y){return lake&&x> -650&&x< -480&&y> -430&&y< -311;}
 function lakeFloor(x,y){
  const [ox,oy,oz,t]=lake.frame,c=Math.cos(t),s=Math.sin(t);
  const u=c*(x-ox)+s*(y-oy),v=c*(y-oy)-s*(x-ox);
  const [a,b,back,z,d,r,f]=lake.deck;
  const [start,end,path,width,level]=lake.track;
  if(u>=start&&u<=end){
   const g=clamp((u+20.671)/10.742,0,1),center=path-4.51*g*g*(3-2*g);
   const [left,right]=lake.slope||[-26.117,5.77];
   const [slope,run]=lake.crossfall||[0,1];
   if(Math.abs(v-center)<width)return oz+level+(z+3*r-level)*clamp((u-left)/(right-left),0,1)+
      slope*(v-center)*clamp(1-(u-left)/run,0,1);
  }
  if(u>=a&&u<=b&&v<=back){
   const g=(u-a)/(b-a),w=v-((1-g)*lake.toe[0][1]+g*lake.toe[1][1]-.923*g*(1-g));
   if(w>=0){
    let h=z;
    for(let i=0;i<3;i++)h+=r*clamp(.5+(w-f-i*d)/.152,0,1);
    return oz+h;
   }
  }
  for(const [p,h] of lake.plates)if(inside([u,v],p))return h+oz;
 }
 function bank(x,y){
  for(const [a,b,c,d,e,f,g,h,i] of lake.slopes||[]){
   if(x<Math.min(a,d,g)||x>Math.max(a,d,g)||y<Math.min(b,e,h)||y>Math.max(b,e,h))continue;
   const det=(d-a)*(h-b)-(e-b)*(g-a);
   if(det<=1e-7)continue;
   const u=((x-a)*(h-b)-(y-b)*(g-a))/det,v=((y-b)*(d-a)-(x-a)*(e-b))/det;
   if(u>=-1e-6&&v>=-1e-6&&u+v<=1.000001)return c+u*(f-c)+v*(i-c);
  }
 }
 // Western streets. Use the same cell diagonal on the two relief inserts
 // as on the main terrain. Only paths, slabs and nosings supersede it.
 const {hill,orchard,twin,westmarket}=scene.metadata;
 function fill(x,y,g){
  if(!g)return 0;
  const u=(x-g.x)/g.step,v=(y-g.y)/g.step;
  if(u<0||u>=g.w-1||v<0||v>=g.h-1)return 0;
  const i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,k=i+j*g.w;
  return (g.dz[k]*(1-Math.max(a,b))+g.dz[k+1]*Math.max(a-b,0)+
    g.dz[k+g.w]*Math.max(b-a,0)+g.dz[k+g.w+1]*Math.min(a,b))*.001;
 }
 function triangle(x,y,a,b,c){
  const u=b[0]-a[0],v=b[1]-a[1],p=c[0]-a[0],q=c[1]-a[1],det=u*q-v*p;
  if(Math.abs(det)<1e-8)return;
  const s=((x-a[0])*q-(y-a[1])*p)/det,t=(u*(y-a[1])-v*(x-a[0]))/det;
  if(s>=-1e-6&&t>=-1e-6&&s+t<=1.000001)return a[2]*(1-s-t)+b[2]*s+c[2]*t;
 }
 // Index the stair treads, sloping fan, cheeks and western fork.
 // Matching triangles are shared with the sampled camera paths.
 function triangles(rows){
  const map=new Map();
  for(const t of rows||[]){
   const face=[t.slice(0,3),t.slice(3,6),t.slice(6,9)];
   const xx=[t[0],t[3],t[6]],yy=[t[1],t[4],t[7]];
   for(let i=cell(Math.min(...xx));i<=cell(Math.max(...xx));i++)
    for(let j=cell(Math.min(...yy));j<=cell(Math.max(...yy));j++){
     const k=bin(i,j);
     if(!map.has(k))map.set(k,[]);
     map.get(k).push(face);
    }
  }
  return map;
 }
 const woodCells=triangles(scene.metadata.wood_steps);
 const yardCells=triangles(scene.metadata.supply_yard);
 const turnCells=triangles(scene.metadata.yu_floor);
 const avenueCells=triangles(scene.metadata.avenue_road);
 const avenuePaths=triangles(scene.metadata.avenue_paths);
 function surface(map,x,y){
  const faces=map.get(bin(cell(x),cell(y)));
  if(!faces)return;
  let z=-Infinity;
  for(const [a,b,c] of faces){
   const top=triangle(x,y,a,b,c);
   if(top!==undefined&&top>z)z=top;
  }
  if(z>-Infinity)return z;
 }
 // Precompute sloped deck panels once, including the narrow bends between flights.
 const panels=[];
 for(const [rows] of hill?.ridge?.decks||[]){
  let last;
  for(const [x,y,z,dx,dy] of rows){
   const pair=[[x-dx,y-dy,z],[x+dx,y+dy,z]];
   if(last){
    const quad=[...last,pair[1],pair[0]],xx=quad.map(p=>p[0]),yy=quad.map(p=>p[1]);
    panels.push([Math.min(...xx)-1e-5,Math.max(...xx)+1e-5,
                 Math.min(...yy)-1e-5,Math.max(...yy)+1e-5,quad]);
   }
   last=pair;
  }
 }
 // Smooth the camera across a nosing, never through an entire landing.
 function riser(v,d,n){
  const before=clamp(Math.floor((v+.079)/d),0,n);
  return before+(before===n?0:clamp(.5+(v-d*before)/.158,0,1));
 }
 function trail(x,y){
  const north=x>-284;
  if(north&&(x>=-249||y<=-196||y>=-156))return;
  if(!north&&(x<=-316||x>=-286||y<=-226||y>=-194))return;
  for(const [ox,oy,z,angle,rise,depths,w] of north?hill.ridge.steps:hill.steps){
   const c=Math.cos(angle),s=Math.sin(angle);
   const t=(x-ox)*s+(y-oy)*c,side=(x-ox)*c-(y-oy)*s;
   if(Math.abs(side)>w+.006||t<-.085)continue;
   let h=z,d=0;
   for(const depth of depths){
    h+=rise*clamp(.5+(t-d)/.158,0,1);d+=depth;
   }
   if(t<=d+.004)return h;
  }
  if(north){
   for(const [l,r,b,t,[a,c,d,e]] of panels){
    if(x<l||x>r||y<b||y>t)continue;
    const top=triangle(x,y,a,c,d)??triangle(x,y,a,d,e);
    if(top!==undefined)return top;
   }
   return;
  }
  const [ox,oy,theta]=hill.center,c=Math.cos(theta),s=Math.sin(theta);
  const u=(x-ox)*c+(y-oy)*s,v=(y-oy)*c-(x-ox)*s;
  if(inside([u,v],hill.rails))return hill.deck;
  if(Math.hypot(x-hill.landing[0],y-hill.landing[1])<1.241)return hill.steps[2][2];
  const edge=hill.perimeter;
  for(let k=0;k<edge.length;k++){
   const h=triangle(x,y,hill.join,edge[k],edge[(k+1)%edge.length]);
   if(h!==undefined)return h;
  }
  let closest=Infinity,value;
  for(const [w,line] of hill.walks){
   for(let k=1;k<line.length;k++){
    const [a,b,h]=line[k-1],[p,q,g]=line[k],dx=p-a,dy=q-b;
    const t=clamp(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0,1);
    const d=(x-a-t*dx)**2+(y-b-t*dy)**2;
    if(d<closest&&d<(w*.5+.04)**2){closest=d;value=h+(g-h)*t;}
   }
  }
  return value;
 }
 function market(x,y,previous){
  const {origin:[ox,oy,z],angle,low,main,inner,pad,deck,turns,east}=twin;
  const [first,second]=east;
  if(Math.abs(x-first[0])<first[4]*.5&&twin.shop_y-1.716<y&&y<first[1]+5.928){
   const dy=first[1]-y;
   if(dy<-.079)return first[2]+(z-first[2])*clamp(-dy/3.892,0,1);
   if(y>=second[1]+.079)return first[2]+riser(dy,first[5],first[3])*first[6];
   if(Math.abs(x-second[0])<second[4]*.5)
    return second[2]+riser(second[1]-y,second[5],second[3])*second[6];
  }
  const c=Math.cos(angle),s=Math.sin(angle),u=(x-ox)*c+(y-oy)*s,v=(y-oy)*c-(x-ox)*s,a=Math.abs(u);
  const up=(d,f)=>f[2]+riser(d,f[5],f[3])*f[6];
  const [cx,cy]=twin.corner;
  if(v>=-.079&&v<=twin.tail+.079&&Math.abs(u-low[0])<=low[4]*.5)return up(v,low);
  if(v>=twin.tail&&v<main[1]-.079&&inside([u,v],twin.approach))return pad;
  if(v>=main[1]-.079&&v<twin.high_y+.079&&a<=main[4]*.5)return up(v-main[1],main);
  if(v>=twin.high_y&&v<inner[1]-.079&&a<=main[4]*.5)return deck;
  // The route under the return and the stairs above it share XY.
  // Continue on the occupied floor. A free jump with no prior level
  // defaults to the upper surface at an intersection.
  const garden=twin.garden;
  if(garden&&v>=inner[1]-.079&&v<garden.far&&u>=-5.246&&u<=5.016){
   const rear=v>twin.turn_y+twin.return_width;
   const side=a>=1.673&&a<=3.075;
   if(rear||(side&&(v<twin.turn_y||previous<deck+.91))){
    const r=Math.hypot(u-garden.x,v-garden.y);
    return deck+(r>garden.inner&&r<garden.outer?garden.lift:0);
   }
  }
  if(a>3.8&&v>=3.6&&v<=twin.foyer){
   const dist=(v-cy-a+cx)*Math.SQRT1_2,span=(v-cy+a-cx)*Math.SQRT1_2;
   if(span>=0&&span<twin.width)return up(dist,main);
  }
  if(v>=inner[1]-.079&&v<=twin.turn_y+.217&&a<inner[4]*.5)return up(v-inner[1],inner);
  if(v>=twin.turn_y&&v<=twin.turn_y+twin.return_width&&a<6){
   return twin.mid+riser(a-twin.turn_x,turns[1],turns[0])*turns[2];
  }
  if(v>=twin.foyer+.27&&v<twin.turn_y&&a>3.708&&a<5.2)return twin.upper;
  if(inside([u,v],twin.approach))return pad;
 }
 function western(x,y,h,previous){
  if(orchard&&x>orchard.portal_x-13.22&&x<orchard.portal_x+2.3){
   for(const [id,[cy,z]] of Object.entries(orchard.connecting_halls)){
    const [t,rise,width]=orchard.flights[id],n=orchard.risers;
    const d=orchard.portal_x+t*n-x;
    if(d>-.079&&Math.abs(y-cy)<(d>t*(n-1)?orchard.door:width)*.5)
     return z-rise*(n-riser(d,t,n));
   }
  }
  if(westmarket&&x>-370&&x<-340&&y>-150&&y<-126){
   const w=westmarket,c=Math.cos(w.angle),s=Math.sin(w.angle);
   const dx=x-w.x,dy=y-w.y,end=(w.risers-1)*w.step;
   const u=dx*c+dy*s,v=dy*c-dx*s;
   if(u>=-.079&&u<=end+.079&&Math.abs(v)<=w.width*.5)
    return w.ground+w.rise*riser(end-u,w.step,w.risers);
   if(inside([x,y],w.deck))return w.floor;
  }
  if(twin&&x>-329&&x<-280&&y>-161&&y<-117){
   const top=market(x,y,previous);
   if(top!==undefined)return top;
  }
  if(hill&&x>-331&&x<-241&&y>-250&&y<-151){
   const top=trail(x,y);
   if(top!==undefined)return top;
   return h+Math.max(fill(x,y,hill.ground),fill(x,y,hill.shoulder));
  }
  return h;
 }
 const lixing=scene.metadata.lixing;
 function hallDeck(x,y){
  const [ox,oy,angle]=lixing.origin,c=Math.cos(angle),s=Math.sin(angle);
  const u=(x-ox)*c+(y-oy)*s,v=(y-oy)*c-(x-ox)*s;
  const [base,left,right,foot,run,rise,end,toe,going,up,first,tread,lift,upper,
         x0,y0,dx,dy,dz,y1,last,limit]=lixing.stairs;
  const [east,lawn,low,elbow,ramp]=lixing.lawn;
  const [side,west,westFoot,inner,vestibule,brink]=lixing.stops;
  const [bay,pier,width]=lixing.bays;
  if(v<low||v>inner||u<west||u>width)return;
  if(u<=x0&&v<=y1&&v>=westFoot)
   return base+last*riser(x0-dx-u,dx,3)-dz*riser(Math.min(y0-v,(u-x0)*dy/dx),dy,1);
  const head=foot+8*run,other=toe+8*going;
  if(u<x0-3*dx)return;
  if(v<y0+.079&&u>x0){
   if(u>(v>=y0-9*dy?east:lawn))return;
   if(u>ramp&&u<limit)return base-dz*10*clamp((y0-v)/(10*dy),0,1);
   return base-dz*riser(Math.min(y0-v,(u-x0)*dy/dx),dy,10);
  }
  if(u>east&&v<other)return;
  if(u>brink&&v<0)return;
  if(u>=left&&u<=right&&v>=foot-.079&&v<head+.079)
   return base+rise*riser(v-foot,run,9);
  if(u>=side&&u<=end&&v>=toe-.079&&v<other+.079)
   return base+up*riser(v-toe,going,9);
  if(v>=0&&u>brink)return upper;
  if(v<(u<=right?head:other))return base;
  const a=base+9*rise,b=base+9*up;
  const front=q=>a+(upper-a)*clamp((q-head)/(first-head),0,1);
  const flank=q=>b+(upper-b)*clamp((q-other)/(-other),0,1);
  if(u<=right){
   const flight=u>=bay+pier-.048&&u<=bay*2+.048&&v<=vestibule+.02;
   return front(v)+(flight?lift*riser(v-first,tread,3):0);
  }
  if(u>=side||v>=0)return flank(v);
  // Interpolate the two actual triangles, with the same split as loft().
  const lo=v>first?first:other,hi=v>first?0:first;
  const t=(v-lo)/(hi-lo),k=(u-right)/(side-right);
  return t>k?front(v)+k*(flank(hi)-front(hi)):
             flank(v)+(1-k)*(front(lo)-flank(lo));
 }
 const eighth=scene.metadata.eighth;
 function refectory(x,y,h,previous){
  const [ox,oy]=eighth.origin,u=y-oy,v=ox-x;
  const [steps,step,rise,toe,half]=eighth.entry;
  const [count,tread,lift,start,span,last,rear]=eighth.flight;
  const [end,n,jump,wall,bound]=eighth.turn;
  const [left,right,foot,lip]=eighth.ramp;
  const smooth=(t,a,b)=>clamp((t-a)/(b-a),0,1);
  const stepsAt=(v,s,d,k,rise)=>{
   let dh=0;
   for(let j=0;j<k;j++)dh+=rise*smooth(v,s+j*d-.074,s+j*d+.074);
   return dh;
  };
  const w=Math.abs(u);
  if(u>=left&&u<=right&&v>=foot&&v<=lip)return eighth.grade+(eighth.porch-eighth.grade)*smooth(v,foot,lip);
  if(v<0&&u> -8.324&&u<8.227){
   // The ends of the four nosings are splayed toward the side walls.
   let h=eighth.grade;
   for(let j=0;j<steps;j++){
    const side=half+.986-j*.243;
    const p=toe+j*step+Math.max(0,w-side)*(u<0?1.305:1.158)/((u<0?8.319:8.201)-side);
    h+=rise*smooth(v,p-.074,p+.074);
   }
   if(v>toe-.53)return h;
  }
  if(v>=0&&v<25.121&&w<8.33){
   const top=eighth.porch+count*lift;
   if(w<span/2&&v<rear)return eighth.porch+stepsAt(v,start-.019,tread,count,lift);
   // Two floor levels share the same (x, y). Keep the level of the
   // walker through the lower passage, including when exiting backwards.
   if(previous>top-.46&&w>=span/2&&w<bound&&v>wall&&v<rear)
    return top+stepsAt(last-v,0,(last-end)/n,n,jump);
   return eighth.porch;
  }
  if(v>31.91&&v<41.854&&u> -6.05&&u<6.41)return eighth.service+.003;
  return h;
 }
 const student=scene.metadata.student_walk;
 const studentCos=student&&Math.cos(student.angle),studentSin=student&&Math.sin(student.angle);
 function studentFloor(x,y){
  const c=studentCos,s=studentSin;
  for(const [,,,a,b,level,n,rise] of student.ports){
   const dx=x-a,dy=y-b;
   if(Math.abs(dy)>6.03||Math.abs(dx)>1.05)continue;
   const u=c*dx+s*dy,back=s*dx-c*dy;
   if(Math.abs(u)>.5*student.width||back<-.072||back>student.foot-5.752)continue;
   let h=level;
   for(let k=0;k<n;k++)h-=rise*clamp(.5+(k*student.step-back)/.144,0,1);
   return h;
  }
  for(const [a,b,dx,dy,top,rise,width,stations] of student.hill||[]){
   const u=(x-a)*dx+(y-b)*dy,side=(y-b)*dx-(x-a)*dy;
   if(Math.abs(side)>width||u<-.072||u>stations[stations.length-1]+.072)continue;
   let h=top;
   for(const t of stations)h-=rise*clamp(.5+(u-t)/.144,0,1);
   return h;
  }
  for(const [x1,y1,x2,y2,faces] of student.aprons){
   if(x<x1-.006||x>x2+.006||y<y1-.006||y>y2+.006)continue;
   for(const [a,b,c] of faces){
    const h=triangle(x,y,a,b,c);
    if(h!==undefined)return h;
   }
  }
 }
 const rotunda=scene.metadata.octagon;
 function atriumLevel(x,y,previous,passage=false){
  const {origin:[ox,oy,z,t],M,stairs,bridge,opening:[well,clip],
         entry:[gate,drop,base]}=rotunda;
  const c=Math.cos(t),s=Math.sin(t),u=(x-ox)*c+(y-oy)*s,v=(y-oy)*c-(x-ox)*s;
  const [south,north,mouth,start,joint,split,link,deck]=bridge;
  function arm(a,b){return a>=M&&a<=3*M&&b>=Math.min(0,a-2*M)&&b<=M;}
  const central=Math.abs(u)<=M&&Math.abs(v)<=M||arm(u,v)||arm(-v,u)||arm(-u,-v)||arm(v,-u);
  const covered=u>=south&&u<=-3*M&&v>=-M&&v<=0;
  const ramp=u>=south&&u<=gate&&v>=stairs[0][2]&&v<=stairs[0][3];
  if(!central&&!covered&&!ramp&&!(u>=3*M&&u<=north&&v>=0&&v<=M))return;
  const high=previous>z+stairs[2][8]-.612;
  if(passage)return !high||Math.max(Math.abs(u),Math.abs(v))>well||
                           Math.abs(u)+Math.abs(v)>well+clip;
  function step(i){
   const [,,,,,a,b,h,k]=stairs[i];
   return z+h+(k-h)*clamp((u-a)/(b-a),0,1);
  }
  if(u>=link&&v>split)return step(3);
  if(u>link&&v<=split)return step(2);
  if(high)return z+deck;
  if(u<-mouth)return u<=gate?step(0):z+drop*(u+mouth)/(gate+mouth);
  if(u>=joint)return step(u<link?1:2);
  return z+base*Math.max(0,(u-start)/(joint-start));
 }
 // Interpolate between the same transverse sections as survey/trail.py.
 // The stone and stair surfaces win over the underlying coarse contour grid.
 function hillPath(x,y,h,terrain){
  const {origin:[tx,ty,tz,az],slabs,banks}=scene.metadata.hill_paths;
  const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
  const key=v<0?'South':v>121?'North':'Bend';
  const bank=banks[key];
  if(u<bank[0][0]-.95||u>bank.at(-1)[0]+.95||Math.abs(bank[0][1]-v)>19)return h;
  // Along a turn the coordinate is the ratio of the two oriented areas.
  for(const rows of key==='South'?[slabs.South,slabs.Fork]:[slabs[key]]){
   for(let i=1;i<rows.length;i++){
    const a=rows[i-1],b=rows[i];
    if(a[0]>u+.95)break;
    if(b[0]<u-.95)continue;
    const left=(u-a[0])*a[4]-(v-a[1])*a[3],right=(b[0]-u)*b[4]-(b[1]-v)*b[3];
    if(left<-.000002||right<-.000002||left+right<1e-7)continue;
    const f=left/(left+right),at=j=>a[j]+f*(b[j]-a[j]);
    if(Math.hypot(u-at(0),v-at(1))<=Math.hypot(at(3),at(4))+.014)return tz+at(2);
   }
  }
  // The bank falls away from the step foot, not from its top face.
  for(let i=1;i<bank.length;i++){
   const a=bank[i-1],b=bank[i];
   if(u<a[0]||u>b[0])continue;
   const f=(u-a[0])/(b[0]-a[0]),at=j=>a[j]+f*(b[j]-a[j]);
   const out=Math.max(0,Math.abs(v-at(1))-at(3)+.052);
   const fill=tz+at(2)-.063-terrain,run=Math.max(1.16,1.44+1.785*fill);
   const fade=key==='North'&&u<70 ? Math.min(1,(u-bank[0][0])/.698) :
    clamp(Math.min(u-bank[0][0],bank.at(-1)[0]-u)/1.189,0,1);
   return Math.max(h,terrain-.024+fade*(fill+.024)*Math.max(0,1-out/run));
  }
  return h;
 }
 function height(x,y,previous){
  const u=clamp((x-q.x)/q.step,0,q.width-1.001),v=clamp((y-q.y)/q.step,0,q.height-1.001);
  const i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,k=j*q.width+i;
  let h=(a>=b?heights[k]*(1-a)+heights[k+1]*(a-b)+heights[k+q.width+1]*b:
    heights[k]*(1-b)+heights[k+q.width]*(b-a)+heights[k+q.width+1]*a)/(q.scale||100)+.073;
  const smooth=(t,a,b)=>clamp((t-a)/(b-a),0,1);
  const terrain=h-.073;
  const forest=surface(woodCells,x,y);
  if(forest!==undefined)return forest;
  const end=scene.metadata.end_path;
  if(end&&x> -759&&x< -647&&y>12&&y<105){
   const {origin:[ox,oy,c,d],flight:[half,toe,go,count,foot,rise],surface,paving}=end;
   const across=Math.abs((x-ox)*d-(y-oy)*c),along=(x-ox)*c+(y-oy)*d;
   if(across<=half&&along>=toe&&along<=0)
    return foot+Math.min(count,1+Math.floor((along-toe)/go))*rise;
   for(const [[l,b,r,t],rings] of surface){
    if(x>=l&&y>=b&&x<=r&&y<=t&&inside([x,y],rings[0])
       &&!rings.some((q,i)=>i&&inside([x,y],q)))return h-.073+paving;
   }
  }
  const yun=scene.metadata.yun;
  if(yun&&x< -548&&x> -794&&y>105&&y<319){
   const {step:[half,toe,head,foot,rise,top],open:[home,reach,back]}=yun;
   for(const [n,ox,oy,c,d] of yun.frame){
    const across=Math.abs((x-ox)*d-(y-oy)*c),along=(x-ox)*c+(y-oy)*d;
    if(across<=half&&along>=toe&&along<0)return along<head?foot+rise:top;
    if(n===home&&across<=reach+.1&&along>=0&&along<=back)return top;
   }
   for(const [dz,[l,b,r,t],rings] of yun.paving){
    if(x>=l&&y>=b&&x<=r&&y<=t&&inside([x,y],rings[0])
       &&!rings.some((q,i)=>i&&inside([x,y],q)))return h-.073+dz;
   }
  }
  // Former seventh canteen. Follow the polar flight before considering
  // either floor plate. At a landing the incoming level disambiguates
  // the lower passage and the upper balcony directly over it.
  const seven=scene.metadata.seven;
  if(seven&&x> -499&&x< -408&&y> -195&&y< -65){
   const {frame:[ox,oy,co,si],plates:[ground,deck],corner:[lip,toe,rise,go,width,end],
    arc:[cx,cy,inner,outer,wall,lo,turn,hi],levels:[foot,step,upper,rear],flight}=seven;
   const u=-(x-ox)*co-(y-oy)*si,v=-(x-ox)*si+(y-oy)*co;
   if(seven.terrace){
    const {points,index,bounds:[x0,y0,x1,y1]}=seven.terrace;
    if(x>=x0-.001&&x<=x1+.001&&y>=y0-.001&&y<=y1+.001){
     for(const [a,b,c] of index){
      const z=triangle(x,y,points[a],points[b],points[c]);
      if(z!==undefined)return z;
     }
    }
    if(seven.terrace.road&&inside([x,y],seven.terrace.road))return h-.073+seven.terrace.offset;
   }
   if(seven.courts){
    const {west,levels:[yard],entrances,finish}=seven.courts;
    if(inside([u,v],west))return yard;
    if(seven.courts.lane){
     const {lane,band:[from,to],bump:[mid,half,up,width],curve}=seven.courts;
     if(v>=from&&v<=to){
      const j=lane.findIndex(p=>p[1]>=v);
      const [l,a]=lane[j-1],[r,b]=lane[j];
      const dist=Math.abs(u-(l+(r-l)*smooth(v,a,b)));
      if(dist<3.36){
       let rise=0;
       const f=Math.abs((v-mid)/half);
       if(f<1&&dist<width){
        const k=curve.findIndex(row=>row[0]>f);
        const [lo,h0]=curve[k-1],[hi,h1]=curve[k];
        rise=up*(h0+smooth(f,lo,hi)*(h1-h0));
       }
       const asphalt=h+.025+rise;
       // A short lip of the pebble path overlaps the west side of Xishan Rd.
       if(scene.metadata.hill_paths&&x< -491)return Math.max(asphalt,hillPath(x,y,h,terrain));
       return asphalt;
      }
     }
    }
    if(entrances.some(r=>inside([u,v],r)))return yard+smooth(u,west[5][0],finish)*(h+.025-yard);
   }
   const angle=Math.atan2(u-cx,cy-v)*180/Math.PI,r=Math.hypot(u-cx,cy-v);
   const high=previous>upper-.39;
   if(angle>=lo-1e-6&&angle<=hi&&r>=inner&&r<=outer){
    let z=step;
    for(const [,a,b] of flight){
     if(angle<a-1e-6)break;
     z=b;
    }
    if(angle<turn||high)return z;
   }
   if(high){
    if(angle>=turn&&angle<=hi&&r<=inner&&r>wall-.154)return upper;
    if(inside([u,v],deck))return upper;
   }
   const t=Math.min(u,v);
   if(t<lip&&t>=toe&&u<=width&&v<=end){
    return foot+rise*(1+Math.min(2,Math.floor((t-toe)/go)));
   }
   if(inside([u,v],ground))return v>45.015?rear:step;
   if(seven.courts&&inside([u,v],seven.courts.public))return h+.019;
   if(u>=-12.2&&u<=49.5&&v<21.)return h+.019;
  }
  const climb=scene.metadata.seven_rise;
  if(climb&&x> -427&&x< -383&&y> -177&&y< -130){
   const {frame:[x0,y0,c,s],flight,upper,width,link:[pad,seam,end],origin,apron}=climb;
   const t=c*(x-x0)+s*(y-y0),r=c*(y-y0)-s*(x-x0);
   if(t>=0&&t<=end&&Math.abs(r)<width/2+.04){
    if(t>=pad)return upper+smooth(t,pad,seam)*(h+.016-upper);
    let z=origin;
    for(const [,a,b] of flight){
     if(a>t+.000001)break;
     z=b;
    }
    return z;
   }
   const [lo,hi,west,east]=climb.traverse;
   const run=r>0 ? east : west;
   if(t>=lo&&t<=hi&&Math.abs(r)<run)return upper+smooth(Math.abs(r),width/2,run)*(h+.021-upper);
   if(t<0&&Math.abs(r)<width/2+.04)return h+apron-.073;
  }
  const bath=scene.metadata.bath;
  if(bath&&x> -405&&x< -388&&y> -116&&y< -22){
   const {court:[east,south,north,pass,top],stairs,traces,width,road}=bath;
   if(x>=east&&x<=pass&&y>=south&&y<=north){
    for(const flight of Object.values(stairs)){
     for(const [a,b,lo,hi,z] of flight)if(x>=a&&x<=b&&y>=lo&&y<=hi)return z;
    }
    const [x0,x1,y0,y1,datum]=bath.landing;
    if(x<=x1&&y>=y0&&y<=y1)return datum+smooth(x,x0,x1)*(h+top-.073-datum);
    if(x<pass-width*.5)return h+top-.073;
   }
   for(let j=1;j<traces.length;j++){
    const [a,b]=traces[j-1],[c,d]=traces[j];
    const f=smooth(((x-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2),0,1);
    if(Math.hypot(x-a-(c-a)*f,y-b-(d-b)*f)<=width*.5)return h+road-.073;
   }
  }
  const vines=scene.metadata.vine_walk;
  if(vines&&vines.flight&&x>-580.17&&x<-577.1&&y>87.33&&y<97.42){
    const [centre,width,toe,run,rise,end]=vines.flight;
    if(Math.abs(x-centre)<width*.5&&y<=end){
      // Compare in site coordinates. Subtraction and division at the
      // exact upper edge can otherwise round below the third tread.
      if(y>=toe)return vines.apron+rise*(1+Number(y>=toe+run)
        +Number(y>=toe+2*run)+Number(y>=toe+3*run));
      return vines.apron;
    }
  }
  if(vines&&x>-572.75&&x<-550.5&&y>=52&&y<=111.689){
    if(inside([x,y],vines.border))return vines.floor+.009;
    if(x<-568.53){
      const mid=y<73.935 ? -570.906+.343*(y-52)/21.935 : -570.563+.862*(y-73.935)/37.753;
      if(Math.abs(x-mid)<1.68)return vines.apron;
    }
    if(x>=-568.537&&x<=-551.688&&y>=97.71&&y<110.749)return vines.apron-.008;
    if(x<-565.98&&((y>55.74&&y<58.76)||(y>92.87&&y<95.83)))return vines.apron+.006;
    if(x>-568.95&&y<110.5)return terrain;
  }
  const clinic=scene.metadata.clinic;
  if(clinic&&x<-600&&y>70&&y<114){
   const {paving:[left,end,road,apron,lo,hi],step:[toe,run,risers,sill,stoop,front,lip],
          slope:[west,east,start,tail],hall:[entry,core],north:[low,corner,high],link:[a,b,top]}=clinic;
   if(y>=front&&y<=lip&&x>=toe&&x<=core)
    return apron+(sill-apron)*Math.min(risers,1+Math.floor((x-toe)/run))/risers;
   if(x>=west&&x<=east&&y>=start&&y<=tail)return sill+(apron-sill)*(y-start)/(tail-start);
   if(x>=a&&x<=b&&y>=hi&&y<=top)return apron+(road-.01-apron)*(y-hi)/(top-hi);
   if(x>=left&&x<=(y<front?high:y<corner?entry:low)&&y>=lo&&y<=hi)
    return road+(apron-road)*smooth(x,left,end);
  }
  const street=scene.metadata.crosswalk;
  if(street&&Math.abs(x)<50&&y>=street.walk[0]&&y<=street.apron[3]){
   const {walk,apron,south,paving}=street;
   if(y<south+.113)return h+walk[2]-.073;
   if(y<apron[2])return h+paving-.073;
   if(x>=apron[0]&&x<=apron[1])return apron[4];
  }
  if(scene.metadata.porters&&Math.abs(x)<39&&y>=-438.5&&y<=-382.5){
   const {base:[ox,oy,z,deck],pad:[w,front,back],ramp:[pitch,radius,a,h0,b,h1]}=scene.metadata.porters;
   const u=Math.abs(x)-ox,v=y-oy;
   if(Math.abs(u)<=w&&v>=front&&v<=back)return z+deck;
   if(Math.abs(u+pitch)<=radius&&v>=a&&v<front)return z+Math.max(.095,h0+(v-a)*(h1-h0)/(b-a));
   if(y>=-405.5&&Math.abs(x)<=33.2)h=z+.095;
   else if(y<-391&&Math.abs(x)<=38)h=z+.071;
  }
  // Both low corners are taken from the actual road surface at build
  // time. Keep the same slight crossfall as the solid nosings.
  if(scene.metadata.notice_gallery&&x<-174&&x>-215&&y>-172&&y<-152){
   const {origin:[ox,oy,z,c,s,fall],limits:[lo,hi,edge,back],flights}=scene.metadata.notice_gallery;
   const west=-c*(x-ox)-s*(y-oy),south=s*(x-ox)-c*(y-oy),deck=z-fall*west;
   if(west>=lo&&west<=hi){
    if(south>=edge&&south<=back)return deck+.003;
    for(const [l,r,n,t,a,b] of flights){
     if(west>=l&&west<=r&&south>=edge-(n-1)*t&&south<edge){
      const drop=a+(b-a)*smooth(west,l,r);
      return deck+.005-drop*(1+Math.floor((edge-south)/t))/n;
     }
    }
    if(south<edge)return h+.024;
   }
  }
  if(scene.metadata.bend_steps&&x>-230&&x<-210&&y>-170&&y<-157){
   const [ox,oy,z,c,s,w,t,d,n,end]=scene.metadata.bend_steps;
   const a=(x-ox)*c+(y-oy)*s,b=(y-oy)*c-(x-ox)*s;
   if(a>=0&&a<=end&&Math.abs(b)<=w/2)return z+d*Math.min(n,1+Math.floor(a/t));
   if(a<0&&Math.abs(b)<w/2)return h+.024;
  }
  const flights=scene.metadata.flights;
  if(flights&&y>=flights[0][2]-.3&&y<.1){
   const [cx,width]=y<flights[1][2]-.2?flights[0]:flights[1];
   if(Math.abs(x-cx)<width/2){
    h=flights[0][5];
    for(const [,,b,t,n,z,end] of flights)h+=(end-z)*smooth(y,b-.5*t,b+(n-.5)*t);
   }
  }
  if(x>-16.8&&x<33&&y>=0&&y<82.6){
   h=0;
   if(y>=22.42&&y<59.59)h=-.12*clamp(Math.floor((y-22.42)/1.57),0,18);
   if(y>=57.19&&Math.abs(x-7.5)<3.6)h=-2.16+1.22*smooth(y,57.19,59.59);
   if(y>=59.59)h=-.94;
  }
  if(x>-30&&x<46&&y>0&&y<92){
   for(const [nx,ny,ux,uy,w,l,n,d,z,end] of scene.metadata.service_exits||[]){
    const t=(x-ux)*nx+(y-uy)*ny;
    if(Math.abs((x-ux)*ny-(y-uy)*nx)<w*.5&&t>=0&&t<=l+(n+.5)*d)
     h=z+(end-z)*smooth(t,l+(n+.5)*d,l+.5*d);
   }
  }
  let groveFloor=-Infinity;
  const rise=scene.metadata.hall_grove;
  if(rise&&x>=-128&&x<=134&&y>=-39&&y<=124){
   const onStrip=(path,width)=>{
    if(!path)return false;
    for(let i=1;i<path.length;i++){
     const [a,b]=path[i-1],[u,v]=path[i],dx=u-a,dy=v-b;
     const t=clamp(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0,1);
     if((x-a-dx*t)**2+(y-b-dy*t)**2<=width*width*.25)return true;
    }
    return false;
   };
   if(onStrip(rise.branch,rise.outer))groveFloor=terrain+rise.surface;
   if(onStrip(rise.rear,rise.width)||onStrip(rise.north,rise.northWidth)
       ||(rise.apron&&inside([x,y],rise.apron)))groveFloor=terrain+rise.cross;
  }
  const hall=scene.metadata.hall_walk;
  if(hall&&x>-40&&x<56&&y>=-12.57&&y<93){
   const {front,cross,back,span,gallery,sides,steps,inner,outer,stairs,bank,turf}=hall;
   if(x>=-17.28&&x<=31.57&&y>=front&&y<.01)return 0;
   if(x>=14.457&&x<=31.57&&y>=-12.566&&y<front)return 0;
   const [toeA,toeB,going,count,lift]=steps;
   const [width,run,n,level,...doors]=stairs;
   for(const [d,wall,axis,track] of sides){
    const v=d*(x-wall);
    if(v>=22)continue;
    if(y>=cross&&y<=back&&v>=-Math.abs(wall-axis)-span/2&&v<=gallery)return 0;
    if(y>=front&&y<0&&v>=(d>0?-1.86:-.05)&&v<=gallery)return 0;
    if(v>=0&&v<=gallery&&y>=0&&y<cross)
     return lift*clamp(.5+Math.min(y-toeA,toeB-y)/going,0,count);
    if(v>gallery&&v<=inner+.5*run&&doors.some(t=>Math.abs(y-t)<width*.5))
     return level*smooth(v,gallery+.5*run,gallery+(n+.5)*run);
    if(v<0)continue;
    for(let k=1;k<track.length;k++){
     const [a,b,z]=track[k-1],[u,t,w]=track[k];
     if(y<b||y>t)continue;
     const f=(y-b)/(t-b),centre=a+(u-a)*f,grade=z+(w-z)*f,half=(outer-inner)*.5;
     // The north strip overlaps the old side walk by 18 mm in height.
     // Sample the upper face in either direction at the entrance.
     if(Math.abs(v-centre)<=half)return Math.max(grade,groveFloor);
     if(y>=track[5][1]&&y<=track[8][1]){
      if(v<centre-half)return turf+(grade-turf)*smooth(v,0,gallery);
      if(v<=centre+half+bank)return grade+(turf-grade)*smooth(v,centre+half,centre+half+bank);
     }
    }
   }
  }
  const quad=scene.metadata.humanities;
  if(quad&&x>-115&&x< -23.5&&y>-124&&y< -61){
   const {origin:[tx,ty,az],court:[l,r,b,t],door:[dx,dy],levels:[yard,sill],
          edge:[first,east],stair:[run,rise,lip],ramp:[high,low,p,depth],
          heads:[left,right,step,entrance,recess],width}=quad;
   const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
   if(u>=l&&u<=r&&v>=b&&v<=t)return sill;
   if(u>=high&&u<=low&&Math.abs(v-p)<depth*.5)return sill+(yard-sill)*smooth(u,high,low);
   if(u>=left&&u<=right&&v>=step&&v<entrance)return sill;
   if(Math.abs(u-dx)<width*.5&&v>=entrance&&v<=b)return sill;
   if(Math.abs(v-dy)<width*.5&&u>=r&&u<=recess)return sill;
   if(Math.abs(u-dx)<=4.256&&v>=first-lip-run*.5&&v<=step)
    return yard+rise*clamp(.5+(v-first+lip)/run,0,3);
   if(Math.abs(v-dy)<=3.828&&u>=recess&&u<=east+lip+run*.5)
    return yard+rise*clamp(.5+(east-u+lip)/run,0,3);
   return terrain+.076;
  }
  const verge=scene.metadata.star_crossing;
  if(verge&&y> -100&&y< -16.56&&x> -20&&x<28){
   const [west,east,bottom,top]=verge.cross;
   if(x>=west&&x<=east&&y>=bottom&&y<=top)return terrain+verge.brick;
   if(y>top&&x>=-17.235&&x<=24.749)
    return flights[0][5]+.012*smooth(y,-17.1,-19);
   if(y>=bottom-verge.taper&&y<bottom&&inside([x,y],verge.wedge))
    return terrain+verge.west+.002+.044*(y-bottom+verge.taper)/(verge.taper+verge.end);
   if(y< -92&&inside([x,y],verge.walk))return terrain+verge.toe;
  }
  if(Number.isFinite(groveFloor))return groveFloor;
  if(x< -238&&x>-438&&y>-285&&y<-104)h=western(x,y,h,previous);
  if(eighth&&x> -459&&x< -408&&y> -33&&y< -13)h=refectory(x,y,h,previous);
  if(lixing&&x> -430&&x< -391&&y>46&&y<73){
   const z=hallDeck(x,y);
   if(z!==undefined)return z;
  }
  if(student&&x< -202&&x> -485&&y> -111&&y<135){
   const z=studentFloor(x,y);
   if(z!==undefined)return z;
  }
  const yard=scene.metadata.atelier;
  if(yard&&yard.salon){
   const [toe,north,step,rise,top]=yard.salon;
   if(x>toe-.45&&x<toe+2.257&&Math.abs(y-north)<1.702)
    h=top-3*rise*smooth(x,toe+2.5*step,toe-.5*step);
  }
  if(yard&&x>-298&&x<-225&&y>-376&&y< -334){
   const d=Math.abs(x-yard.x),s=Math.abs(y-yard.y),p=Math.abs(x-yard.x0);
   if(s<2.03&&d<yard.toe+.18)
    h=yard.z+.021+(yard.platform-.021)*smooth(yard.toe-d,-.5*yard.tread,2.5*yard.tread);
   else if(s<1.787&&x>-297.51&&x<-243.94)h=yard.z+.021;
   else if(Math.abs(y-yard.ramp)<yard.half+.045&&x>=yard.start&&x<=yard.end+1.691)
    h=yard.z+yard.deck+(yard.sill-yard.deck)*smooth(x,yard.start,yard.end);
   else if(p<3.311&&y>yard.foot-.5*yard.step&&y<yard.moon)
    h=yard.z+yard.deck*smooth(y,yard.foot-.5*yard.step,yard.foot+4.5*yard.step);
   else if(p<2.377&&y>=yard.moon&&y< -334.68)h=yard.z+yard.deck;
   else if(p<2.82&&y>-375&&y<yard.foot)h=yard.z+.003;
  }
  if(rotunda&&x>-165&&x<-131&&y>-234&&y<-184){
   const level=atriumLevel(x,y,previous);
   if(level!==undefined)return level;
  }
  if(scene.metadata.avenue_road&&x>-37&&x<35&&y>=-382.5&&y<=-192){
   h=surface(avenueCells,x,y)??h;
  }
  if(scene.metadata.yu_floor&&x>38&&x<123&&y>-328&&y<-277){
   h=surface(turnCells,x,y)??h;
  }
  if(scene.metadata.yu&&x>7&&x<113&&y>-287&&y<-202){
   const [tx,ty,tz,az,patches]=scene.metadata.yu;
   const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
   for(const [l,r,b,t,a,d,h0,h1] of patches){
    if(l<=u&&u<=r&&b<=v&&v<=t)h=tz+h0+(h1-h0)*clamp((u-a)/(d-a),0,1);
   }
   // Earlier turn previews carry the profile without the surface mesh.
   if(!scene.metadata.yu_floor&&scene.metadata.yu_turn){
    const [l,r,b,t,h0,h1]=scene.metadata.yu_turn;
    if(l<=u&&u<=r&&b<=v&&v<=t)h=h0+(h1-h0)*(v-b)/(t-b);
   }
  }
  if(scene.metadata.dining&&x>-655&&x<-550&&y>-191&&y<-99){
   h=surface(yardCells,x,y)??h;
   const [tx,ty,tz,az,patches]=scene.metadata.dining;
   const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
   for(const [l,r,b,t,a,d,h0,h1] of patches){
    if(l<=u&&u<=r&&b<=v&&v<=t)h=tz+h0+(h1-h0)*clamp((u-a)/(d-a),0,1);
   }
   for(const [axis,centre,width,toe,run,count,end,foot,top] of scene.metadata.supply||[]){
    const a=axis?v:u,b=axis?u:v;
    if(Math.abs(b-centre)>width*.5)continue;
    if(count){
     const t=(a-toe)/run+.5;
     if(t<0||(a-end)*run>0)continue;
     h=tz+foot+(top-foot)*Math.min(1,t/count);
    }else{
     if((a-toe)*(a-end)>0)continue;
     h=tz+foot+(top-foot)*(a-toe)/(end-toe);
    }
    break;
   }
  }
  if(scene.metadata.xiping&&x>-684&&x<-671&&y>-231&&y<-210){
   const [tx,ty,tz,az,base,end,[east,toe,w,t,r,n]]=scene.metadata.xiping;
   const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
   if(u>=east-w-.08&&u<=east+.05&&v>=end&&v<toe+2.33)h=tz+base+r*clamp(.5+(toe-v)/t,0,n);
  }
  if(scene.metadata.rear_lane&&x>-568&&x<-547&&y>-313&&y<14){
   const {origin:[tx,ty,tz,az],rows,flight:[,depth,go,w]}=scene.metadata.rear_lane;
   const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
   for(const [cx,cy,count,rise,foot] of rows){
    const a=u-cx;
    if(a<-.01||a>depth+go||Math.abs(v-cy)>w*.5)continue;
    h=tz+foot+rise*clamp(.5+(depth-a)/go,0,count);
    break;
   }
  }
  if(scene.metadata.residence&&x>-760&&x<-546&&y>-316&&y<61){
   const [tx,ty,tz,az,head,go,theta,back,apron,half,,,splay,entries]=scene.metadata.residence;
   const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
   const [west,east]=scene.metadata.residence[14]||[-44.15,-28.18];
   if(u>=west&&u<=east&&v>=-162.5&&v<=173.5)h=tz;
   for(const [,cx,cy,sign,n,rise,grade,edge,,top] of entries){
    const a=sign*(u-cx),b=Math.abs(v-cy);
    if(b>half||a<back||a>edge)continue;
    const distance=Math.hypot(a,b);
    if(a<=0)h=tz+top;
    else if(a>apron)h=tz+grade*(edge-a)/(edge-apron);
    else if(Math.atan2(b,a)<=theta)h=tz+top-rise*clamp(.5+(distance-head)/go,0,n);
    else h=tz+(distance<=splay?top:grade);
    break;
   }
  }
  if(scene.metadata.plaza&&x>-178&&x<-1&&y>-305&&y<-161){
   const [tx,ty,tz,az,patches]=scene.metadata.plaza;
   const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
   for(const [l,r,b,t,axis,a,d,h0,h1] of patches){
    if(l<=u&&u<=r&&b<=v&&v<=t)h=tz+h0+(h1-h0)*clamp(((axis?v:u)-a)/(d-a),0,1);
   }
   if(scene.metadata.teaching_bank){
    const [a,b,c,d,e,f,g,k,end,west,lift,lo,hi,l,r,grade]=scene.metadata.teaching_bank;
    if(u>=lo&&u<=hi&&-v>=l&&-v<=l+(r-l)*(u-lo)/(hi-lo))h=tz+grade;
    if(u>=a&&u<=end&&-v>=(u>=c?west:d)&&-v<=f){
     const z=g+(k-g)*clamp((u-a)/(b-a),0,1)*clamp((e+v)/(e-d),0,1);
     const toe=g+lift*clamp((-v-west)/(d-west),0,1);
     h=tz+z+(toe-z)*clamp((u-c)/(end-c),0,1);
    }
   }
  }
  if(scene.metadata.auditorium109&&x>-57&&x<-21&&y>-257&&y<-219){
   const {origin:[cx,cy,z,ang],limit:[side,back,extent],flight:[first,t,r,count],
     gallery,stage:[apron,deck]}=scene.metadata.auditorium109;
   const c=Math.cos(ang),s=Math.sin(ang),u=Math.abs(c*(x-cx)+s*(y-cy)),v=c*(y-cy)-s*(x-cx);
   if(u<=side+.007&&v<=back&&u+v<=extent+.012&&v>=-9.407){
    h=z;
    if(u>7.41&&v>=first-.5*t)h+=r*clamp(.5+(v-first)/t,0,count);
    else if((v>=gallery||(v>=4.684&&u+v>=12.094))&&previous>z+2)h+=count*r;
    else if(u<=4.188&&v<apron+.52)h+=.5*deck*clamp(.5+(apron+.352-v)/.352,0,2);
   }
  }
  if(scene.metadata.siyuan){
   const [tx,ty,tz,az,east,going,rise,steps,depth,left,[toe,knee,turn],foot,fin,entry]=scene.metadata.siyuan;
   const c=Math.cos(az),s=Math.sin(az),u=(x-tx)*c+(y-ty)*s,v=(y-ty)*c-(x-tx)*s;
   const side=toe+(knee-toe)*smooth(v,foot,turn)+(left-knee)*smooth(v,turn,fin);
   if(v<depth&&v>=-32.8&&u>=side&&u<=(v>=entry?0:-east)){
    h=tz+.012*smooth(v,entry-.28,entry+.14);
    for(const [start,,n] of steps)h+=rise*clamp((v-start)/going+.5,0,n);
   }
  }
  if(scene.metadata.track){
   const [tx,ty,tz,az,span,r,cx,cy,cz,ca,pitch,west=-54,east=54,south=-64,north=64,rim=r,join=north]=scene.metadata.track;
   const c=Math.cos(az*rad),s=Math.sin(az*rad),w=x-tx,t=y-ty;
   const u=c*w+s*t,v=c*t-s*w;
   if(u>=west&&u<=east&&((v>=south&&v<=(u<0?north:join))||
      Math.hypot(u,v-span)<=rim||Math.hypot(u,v+span)<=r))h=tz+.045;
   const a=Math.cos(ca*rad),b=Math.sin(ca*rad),i=x-cx,j=y-cy;
   if(Math.abs(a*i+b*j)<45.37&&Math.abs(a*j-b*i)<15.905)h=cz;
  }else if(x>-330&&x<-250&&y>135&&y<279)h=-.54;
  const banks=scene.metadata.banks;
  if(banks){
   if(banks.xishan&&x> -509&&x< -470&&y>119&&y<189){
    const {frame:[ox,oy,t],pad,levels:[m,z,slope,apron,width],way}=banks.xishan;
    const c=Math.cos(t),s=Math.sin(t),u=(x-ox)*c+(y-oy)*s,v=(y-oy)*c-(x-ox)*s;
    if(inside([u,v],pad))return z+slope*(v-m);
    if(v<=m)for(let j=1;j<way.length;j++){
     const [a,b]=way[j-1],[l,r]=way[j];
     if(b<=y&&y<=r&&Math.abs(a+(l-a)*(y-b)/(r-b)-x)<width*.5)return h+apron-.073;
    }
   }
   if(banks.nets&&x> -578&&x< -391&&y>263&&y<398){
    const {frame:[ox,oy,theta],slab:[w,e,n,l,r,a,b,p],apron:[[x0,,z0],[x1,,z1]]}=banks.nets;
    const c=Math.cos(theta),s=Math.sin(theta),u=(x-ox)*c+(y-oy)*s,v=(y-oy)*c-(x-ox)*s;
    if((u>=w&&u<=e&&v>=0&&v<=n)||(u>=l&&u<=r&&v>=a&&v<=b))return p;
    if(u>=w&&v>=b&&v<=0){
     if(u<=r)return p;
     const t=1-v/b;
     if(u<=x0+t*(x1-x0)){
      return p+(z1-p)*Math.min(t,(u-r)/(x1-r))+(z0-p)*Math.max(0,(u-r-t*(x1-r))/(x0-r));
     }
    }
   }
   if(banks.red&&x< -337&&y>302){
    const {frame:[ox,oy,t],edge:[m,k],front:[wide,foot,end,toe,run,rise,pad,wall],
           rear:[back,far,yard,right],lanes}=banks.red;
    const c=Math.cos(t),s=Math.sin(t),u=(x-ox)*c+(y-oy)*s,v=(y-oy)*c-(x-ox)*s;
    if(v>=m+k*u){
     if(Math.abs(u)<wide&&v>=foot&&v<=end){
      if(Math.abs(u)<=2.922){
       let level=pad;
       for(let i=0;i<3;i++)level+=rise*smooth(v,toe+i*run-.0815,toe+i*run+.0815);
       return level;
      }
      if(v<=wall)return pad;
     }
     if(Math.abs(u)<=lanes[1][1]&&v<foot)return pad;
     if(u>=lanes[0][0]-lanes[0][1]&&u<=right&&v>=back&&v<=far)return yard;
     if(v<back)for(const [x0,w0,z] of lanes)
      if(x0&&Math.abs(u-x0)<=w0)return z+(yard-z)*smooth(v,foot,back);
    }
   }
   if(banks.turn&&x> -364&&x< -352&&y>284&&y<287){
    const [a,b]=banks.turn;
    if(y>=a[0]&&y<=b[0]){
     const t=smooth(y,a[0],b[0]);
     const [,u,h,v,z]=a.map((x,i)=>x+t*(b[i]-x));
     if(x>=u&&x<=v)return h+(z-h)*(x-u)/(v-u);
    }
   }
   if(banks.promenade){
    const [left,right,start,end,width,a,b,z0,z1,p,q,r,s,shift,margins,taper]=banks.promenade;
    const bend=shift?shift*(smooth(y,p,q)-smooth(y,r,s)):0;
    const dx=x-left-(right-left)*smooth(y,start,end)+bend;
    let flare=0;
    if(margins){
     flare=margins[0][1];
     for(let i=1;i<margins.length;i++){
      const [y0,e0]=margins[i-1],[y1,e1]=margins[i];
      flare+=(e1-e0)*smooth(y,y0,y1);
     }
    }
    const inset=taper?taper[2]*smooth(y,taper[0],taper[1]):0;
    if(y>=start&&y<=end&&dx>=inset-flare&&dx<=width+flare)return z0+(z1-z0)*smooth(y,a,b);
    if(banks.sides&&dx<inset-flare&&x> -364)
     for(const [min,lo,hi,z] of banks.sides)if(x>=min&&y>=lo&&y<=hi)return z;
   }
   const press=banks.press;
   if(press&&x> -359&&x< -342&&y>=press.end[0]&&y<=press.end[1]){
    const d=press.toe[0]-press.toe[1]*y-x;
    for(const [a,b,start,u,v,low,high] of press.cells){
     if(y<a||y>b||d<start)continue;
     const t=(y-a)/(b-a);
     if(d<=u+(v-u)*t)return low+(high-low)*t;
    }
   }
   const [x0,wide,start,run,rise,steps,top]=banks.steps;
   if(Math.abs(x-x0)<wide*.5&&y>=start&&y<=start+steps*run+.12){
    let z=top;
    for(let i=1;i<=steps;i++)z-=rise*smooth(y,start+i*run-.0815,start+i*run+.0815);
    return z;
   }
   for(const [l,r,front,back] of banks.yard)
    if(x>=l&&x<=r&&y>=front&&y<=back)return banks.court;
   const [tx,ty,w,d,t]=banks.pad,c=Math.cos(t),s=Math.sin(t);
   const u=Math.abs((x-tx)*c+(y-ty)*s)-.5*w;
   const v=Math.abs((y-ty)*c-(x-tx)*s)-.5*d;
   if(u<=0&&v<=0)return banks.mat;
   if(u<=2.11&&v<=2.11)return h+.024;
  }
  if(scene.metadata.gym){
   const [gx,gy,z,wall,back,inside,depth,outside,,rise,first,d,n,ramp,width]=scene.metadata.gym;
   const u=x-gx,v=y-gy,a=Math.abs(u);
   if(a<inside&&v>=first-.2&&v<0){
    const b=Math.abs(u-ramp)<=width/2?first:first-d*.5;
    h=z+rise*smooth(v,b,b+n*d);
   }
   if((a<=wall&&v>=0&&v<back)||(a>=inside&&a<outside&&v>=-depth&&v<0))h=z+rise;
  }else if(Math.abs(x+394)<5.93&&y>205.94&&y<214){
   h=-.746+.122*smooth(y,205.94,206.91)+.45*smooth(y,206.91,208.26);
  }
  if(nearLake(x,y)){
   const plate=lakeFloor(x,y);
   if(plate!==undefined)return plate;
   const slope=bank(x,y);
   if(slope!==undefined)h=Math.max(h,slope);
  }
  if(ming&&x>=-158&&x< -11&&y>-389.9&&y< -382.5){
   const z=scene.metadata.porters?.base[2];
   if(z!==undefined)return z+(x>=-33.2 ? .095 : .083);
  }
  if(scene.metadata.avenue_paths&&x>=-21&&x< -16&&y>=-382.5&&y< -317){
   const level=surface(avenuePaths,x,y);
   if(level!==undefined)return level;
  }
  if(ming&&x>=-173&&x< -17&&y>=-384&&y< -317){
   const top=garden(x,y);
   if(top!==undefined)return top;
  }
  if(scene.metadata.star){
   const [u,v,z,rings,half=.058]=scene.metadata.star,r=Math.hypot(x-u,y-v);
   if(r<rings[0][0]+Math.max(.10,half)){
    h=z;
    let last=0;
    for(const [radius,level] of rings){
     h+=(level-last)*smooth(r,radius+half,radius-half);
     last=level;
    }
   }
  }
  if(scene.metadata.hill_paths&&x>-556&&x<-491&&y>-220&&y<29)return hillPath(x,y,h,terrain);
  return h;
 }
 function valid(x,y,previous){
  if(x<-798||x>213||y>455)return false;
  // In the public frontage stay within the two painted crossings and the
  // south footway. Retain the original opening for the avenue's first step.
  const street=scene.metadata.crosswalk;
  let outside=false;
  if(street&&Math.abs(x)<54&&y<street.apron[3]){
   const [south,north]=street.walk;
   const square=x>street.apron[0]+.24&&x<street.apron[1]-.24&&y>street.north-2.43;
   const bands=y>=north-.31&&street.crossings.some(u=>Math.abs(x-u)<1.71);
   const foot=Math.abs(x)<49.1&&y>south+.24&&y<north-.23;
   if(!(square||bands||foot))return false;
   outside=true;
  }
  if(y<-446&&!outside)return false;
  if(rotunda&&x>-155&&x<-141&&y>-218&&y<-203&&atriumLevel(x,y,previous,true)===false)return false;
  const westEntry=scene.metadata.xiping&&y< -419&&y> -446&&x> -663.5&&x< -644.19;
  const n=scene.metadata.north_opening;
  const northEntry=n&&x>=n[0]-.08&&x<n[0]+3.04&&Math.abs(y-n[1])<3.071;
  if(!inside([x,y],scene.boundary)&&!outside&&!westEntry&&!northEntry&&!(y< -380&&y>-447&&Math.abs(x)<54))return false;
  if((!onDeck(x,y)&&scene.water.some(ring=>inside([x,y],ring)))||Math.hypot(x+130,y-96)<12)return false;
  if(nearLake(x,y)&&inside([x,y],lake.basin)&&lakeFloor(x,y)===undefined)return false;
  const z=height(x,y,previous)+1.66;
  for(const a of cells.get(bin(cell(x),cell(y)))||[]){
   if(z<a.z||z>a.z+a.h+1.44)continue;
   const u=x-a.x,v=y-a.y;
   if(Math.abs(u*a.c+v*a.s)<a.r+.21&&Math.abs(-u*a.s+v*a.c)<a.t+.21)return false;
  }
  if(x> -13&&x<28&&(y>59.31&&y<59.86)&&Math.abs(x-7.5)>3.24)return false;
  return true;
 }
 return {height,valid};
}

// Fit an integral number of shortcuts. Each remains a normal button
// accessible by swiping, tabbing or turning a page. No cloned controls.
function shortcutBar(spots){
 const more=el('moreSpots'),buttons=Array.from(spots.children);
 let stride=0,visible=buttons.length;
 function indicator(){
  const last=spots.scrollLeft+spots.clientWidth>=spots.scrollWidth-1;
  const text=last?'回到首组地点':'下一组地点';
  more.title=text;more.setAttribute('aria-label',text);
  more.classList.toggle('last',last);
 }
 function show(b){
  if(!b||!stride)return;
  const i=buttons.indexOf(b),first=Math.round(spots.scrollLeft/stride);
  if(i<first||i>=first+visible)spots.scrollLeft=Math.floor(i/visible)*visible*stride;
  indicator();
 }
 function fit(){
  const first=stride?Math.round(spots.scrollLeft/stride):0;
  delete spots.dataset.paged;
  more.hidden=true;stride=0;
  if(spots.scrollWidth<=spots.clientWidth)return;
  more.hidden=false;
  const gap=parseFloat(getComputedStyle(spots).columnGap)||0;
  const total=spots.getBoundingClientRect().width+gap;
  const minimum=Math.max(...buttons.map(b=>{
   const css=getComputedStyle(b);
   return b.getBoundingClientRect().width-parseFloat(css.paddingLeft)-parseFloat(css.paddingRight)+10;
  }));
  visible=Math.max(1,Math.floor(total/(minimum+gap)));
  stride=total/visible;
  spots.style.setProperty('--slot',(stride-gap)+'px');
  spots.dataset.paged=String(visible);
  spots.scrollLeft=first*stride;
  show(spots.querySelector('.selected'));
  indicator();
 }
 more.onclick=()=>{
  if(spots.scrollLeft+spots.clientWidth>=spots.scrollWidth-1)spots.scrollLeft=0;
  else spots.scrollLeft=(Math.round(spots.scrollLeft/stride)+visible)*stride;
  indicator();
 };
 spots.addEventListener('scroll',indicator,{passive:true});
 spots.addEventListener('focusin',event=>show(event.target));
 window.addEventListener('resize',fit);
 document.fonts?.ready.then(fit);
 fit();
 return show;
}

function mapLayer(scene){
 const canvas=el('plan'),base=document.createElement('canvas');
 base.width=canvas.width;base.height=canvas.height;
 const ctx=base.getContext('2d'),draw=canvas.getContext('2d');
 const crop={art:[2.61,-281,-354],north:scene.metadata.north_opening ?
       [.914,-372,216] : [2.135,-390,68],gables:[1.605,-351,4]}[scene.metadata.variant];
 const detail=Boolean(crop),unit=detail?crop[0]:.482,ox=detail?260-crop[1]*unit:407,
       oy=detail?225+crop[2]*unit:222;
 function xy([x,y]){return [ox+x*unit,oy-y*unit];}
 function poly(points,color,width=0){
  ctx.beginPath();points.map(xy).forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
  if(width){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();}
  else{ctx.closePath();ctx.fillStyle=color;ctx.fill();}
 }
 poly(scene.boundary,'#d5e4ca');poly(scene.boundary,'#8aa592',1.8);
 for(const f of scene.water)poly(f,'#78b3b0');
 if(scene.metadata.xinghu)poly(scene.metadata.xinghu.basin,'#b1ad72');
 for(const lane of scene.lanes)poly(lane.points,'#fdf9ee',Math.max(1.8,unit*lane.width));
 for(const [id,x,y,w,d,z,h,a] of scene.barriers){
  ctx.save();ctx.translate(...xy([x,y]));ctx.rotate(-a);
  ctx.fillStyle=['hall','yuhui','teaching','star','siyuan','lixing','bagua'].includes(id)?'#568878':'#96aa94';
  ctx.fillRect(-w*.5*unit,-d*.5*unit,Math.max(w*unit,1),Math.max(d*unit,1));ctx.restore();
 }
 if(!detail){
  ctx.save();ctx.translate(...xy([-291,215]));ctx.strokeStyle='#b27765';ctx.lineWidth=5;
  ctx.beginPath();ctx.roundRect(-22,-44,44,88,21);ctx.stroke();ctx.restore();
  poly([[0,-394],[0,0]],'#ad5833',3);
 }
 ctx.fillStyle='#143d35';ctx.font='bold 20px system-ui';ctx.textAlign='center';ctx.fillText('N',475,34);
 ctx.beginPath();ctx.moveTo(475,43);ctx.lineTo(464,73);ctx.lineTo(475,63);ctx.lineTo(486,73);ctx.fill();
 return {render(camera){
  draw.clearRect(0,0,canvas.width,canvas.height);draw.drawImage(base,0,0);
  const mark=camera.eye[2]>(detail?24:340)?plus(camera.eye,scale(camera.direction,
   camera.eye[2]/Math.max(.12,-camera.direction[2]))):camera.eye;
  const [x,y]=xy(mark);
  draw.save();draw.translate(clamp(x,13,507),clamp(y,15,435));
  draw.rotate(Math.atan2(camera.direction[0],camera.direction[1]));
  draw.beginPath();draw.moveTo(-9,0);draw.lineTo(0,-26);draw.lineTo(9,0);draw.fillStyle='#ad5833';draw.fill();
  draw.beginPath();draw.arc(0,0,10,0,PI*2);draw.fillStyle='#9e4a2a';draw.strokeStyle='#fff8df';draw.lineWidth=4;
  draw.fill();draw.stroke();draw.restore();
  const [a,b,c]=camera.eye,m=Math.cos(1.35*rad),n=Math.sin(1.35*rad);
  el('coords').textContent='E '+(a*m-b*n).toFixed(1)+'  N '+(a*n+b*m).toFixed(1)+'  Z '+c.toFixed(1)+' m';
 },unproject(event){
  const r=canvas.getBoundingClientRect();
  return [((event.clientX-r.left)*canvas.width/r.width-ox)/unit,
          (oy-(event.clientY-r.top)*canvas.height/r.height)/unit];
 }};
}
// A route supplies an actual eye and sightline. Only ordinary orbit
// views (including the high camera at a map jump) need levelling.
function walkEntry(ground,eye,target,yaw,pitch,lens,along,fallback){
 let [x,y]=eye;
 if(!along&&eye[2]-ground.height(x,y)>14)[x,y]=target;
 const level=eye[2]-1.66;
 if(!ground.valid(x,y,level)||eye[2]>385){
  [x,y]=fallback;yaw=0;along=false;
 }
 const h=ground.height(x,y,level)+1.66;
 // Guide frames interpolate over the edges of the treads. Keep the
 // guide camera at rest. Ease out the sub-riser difference only
 // over actual displacement. Collision always uses the physical level.
 const carry=along&&Math.abs(eye[2]-h)<=.205?eye[2]-h:0;
 return {eye:[x,y,h+carry],yaw,carry,
         pitch:along?pitch:clamp(pitch,-.13,.21),lens:along?lens:23};
}
function settleEye(carry,travel){
 return Math.sign(carry)*Math.max(0,Math.abs(carry)-.171*travel);
}
async function main(){
 const started=performance.now();
 const [scene,buffer,offset]=await decode();
 const decoded=performance.now();
 const canvas=el('campus'),map=mapLayer(scene),ground=grounds(scene,buffer,offset);
 const paint=renderer(canvas,scene,buffer,offset);
 canvas.dataset.decodeMs=(decoded-started).toFixed(1);
 canvas.dataset.setupMs=(performance.now()-decoded).toFixed(1);
 let track=scene.track,trail=null;
 const body={eye:[],direction:[],lens:30,span:0},look={target:[],yaw:0,pitch:-.5,r:590};
 const courtyard=scene.metadata.variant==='art',slope=['north','gables'].includes(scene.metadata.variant);
 const home=courtyard?'Arts':slope?'LixingPorch':'Whole';
 let mode='orbit',current=home,playing=false,paused=false,playhead=0,dirty=true,settle=0;
 let last=performance.now();const keys=new Set(),pointers=new Map();
 el('attribution').textContent=scene.metadata.notice;
 el('trailCount').textContent=scene.walking.shots.length;
 if(courtyard){
  el('reset').textContent='东庭';el('reset').title='回到东庭 [R]';
  document.querySelector('header small').textContent='PUKOU   /   艺术院';
  document.querySelector('.maphead span').textContent='艺术院索引';
  el('outside').closest('label').hidden=true;
  el('query').placeholder='输入院落、门名或步行路线';
  const help=el('help');
  help.querySelector('h2').textContent='浦口艺术院 · 分区导览';
  const ps=help.querySelectorAll('p');
  ps[0].textContent='拖动画面环视。滚轮或两指缩放，右键拖动平移。点索引图定位，按 G 转换鸟瞰和步行，按 R 返回东庭。';
  ps[1].textContent='按空格从门楼出发，经红廊和西庭前往孔子路。再次按下暂停。步行时用 W A S D 或方向键移动。';
  ps[3].textContent='本分区以校方全景 2-15 和 2-04 的可见外形估建。室内、背面、柱联文字和坡度含推定。通行检查限于模型。';
  ps[4].hidden=true;
 }
 if(slope){
  el('reset').textContent='南廊';el('reset').title='回到力行馆南廊 [R]';
  document.querySelector('header small').textContent='PUKOU   /   北坡';
  document.querySelector('.maphead span').textContent='北坡分区';
  el('outside').closest('label').hidden=true;
  el('query').placeholder='找宿舍、力行馆或步行路线';
  const help=el('help');
  help.querySelector('h2').textContent='浦口北坡 · 分区导览';
  const ps=help.querySelectorAll('p');
  ps[0].textContent='拖动环视，滚轮或双指缩放，按 G 接管步行，按 R 返回力行馆南面的台地。';
  ps[1].textContent='按空格从草坪登阶，再按一次暂停。用 W A S D 或方向键步行，按住 C 慢行。';
  ps[3].textContent='本分区按校图和公开全景估建。立面、台阶、坡度及绿化都需现场核实。请沿路面行走，斜坡带不代表无障碍通行。';
  ps[4].hidden=true;
 }
 const choices=slope?[['LixingLower','草坪'],['LixingPorch','力行馆'],['LixingEntrance','门廊'],
             ['LixingCross','平台'],['EighthFront','原八食堂'],['EighthInner','内院'],['Gable8Main','八舍'],['GableTen','十舍']]:
            courtyard?[['ArtLane','门楼'],['ArtMoon','月洞门'],['Arts','红廊'],['ArtWest','西庭'],
            ['ArtSalon','沙龙'],['ArtKiln','陶艺'],['ArtRoof','鸟瞰']]:
            [['Stone','南一门'],['Cross','中央大道'],['Platform','大平台'],['Yuhui','玉辉楼'],
                ['Lake','明湖'],['Axis','南大之星'],['Hall','科学会堂'],['Library','图书馆'],['Sport','运动场'],['Dorm','公寓']];
 const spots=el('spots');
 for(const [key,name]of choices){
  const b=document.createElement('button');
  b.dataset.id=key;b.textContent=name;b.addEventListener('click',()=>go(key));spots.appendChild(b);
 }
 const revealSpot=shortcutBar(spots);
 for(const [key,value] of Object.entries(scene.cameras)){
  const q=document.createElement('option');q.value=key;q.textContent=value.title;el('all').append(q);
 }
 el('all').onchange=e=>{go(e.target.value);e.target.value='';e.target.blur();};
 const mobile=()=>innerWidth<600;
 function elevation(show){
  scene.sheet=show?null:scene.elevation;
  document.body.classList.toggle('elevation',Boolean(scene.elevation));
  const button=el('surroundings');
  button.hidden=!scene.elevation;
  button.textContent=show?'单看立面':'显示周围';
  button.setAttribute('aria-pressed',String(show));
 }
 el('surroundings').onclick=()=>{
  elevation(Boolean(scene.sheet));
  dirtyNow();canvas.focus({preventScroll:true});
 };
 function status(title,kind){
  const key=mode==='orbit'&&body.span&&scene.elevations[current]?current:null;
  if(key!==scene.elevation){scene.elevation=key;elevation(false);}
  scene.works=Boolean(current&&current===scene.metadata.works?.view);
  const layer=scene.metadata.works;
  el('phase').hidden=!layer||mode!=='orbit'||![layer.view,layer.comparison,'Platform'].includes(current);
  el('phase').textContent=scene.works?'同机位隐藏防护网':current===layer?.comparison?'同机位显示防护网':'查看施工阶段';
  el('place').textContent=title;
  el('viewtype').textContent=kind||(mode==='walk'?'步行 · 视高 1.66 m':'浦口校区    /    自由视角');
  el('hint').textContent=playing?'按空格暂停 · 拖动退出':mode==='walk'?'拖动环视 · W A S D 移动 · C 慢行 · Shift 加速':'拖动环视 · 右键平移 · 滚轮缩放';
  el('pad').hidden=mode!=='walk'||playing;el('mode').textContent=mode==='walk'?'鸟瞰':'步行';
  el('mode').setAttribute('aria-pressed',String(mode==='walk'));
  el('play').setAttribute('aria-pressed',String(playing));
  el('play').textContent=playing?'Ⅱ 暂停':paused?'▶ 继续':'▶ 漫游';
  for(const b of spots.children)b.classList.toggle('selected',!playing&&b.dataset.id===current);
  revealSpot(spots.querySelector('.selected'));
 }
 function dirtyNow(moving=false){
  dirty=true;
  if(moving)settle=performance.now()+315;
 }
 function direction(){
  body.direction=[Math.sin(look.yaw)*Math.cos(look.pitch),Math.cos(look.yaw)*Math.cos(look.pitch),Math.sin(look.pitch)];
  if(mode==='orbit')body.eye=sub(look.target,scale(body.direction,look.r));
  else look.target=plus(body.eye,scale(body.direction,look.r));
 }
 function orient(eye,target,lens,span=0){
  const d=sub(target,eye);
  look.r=Math.hypot(...d);
  look.yaw=Math.atan2(d[0],d[1]);look.pitch=Math.asin(clamp(d[2]/look.r,-1,1));
  look.target=[...target];body.eye=[...eye];body.direction=unit(d);body.lens=lens;body.span=span||0;
 }
 function exit(){
  if(!playing&&!paused)return;
  trail=null;
  playing=paused=false;
  mode='orbit';current='';status('自由视角');
 }
 function go(key){
  trail=null;playing=paused=false;mode='orbit';current=key;
  const v=scene.cameras[key];orient(v.eye,v.target,v.lens,v.ortho);
  const note=key===scene.metadata.works?.view?'施工阶段示意 · 范围待核':
    key===scene.metadata.works?.comparison?'对照视图 · 竣工状态未核':'';
  status(v.title,v.ortho?'格网正射    /    1 m':note);
  dirtyNow();canvas.focus({preventScroll:true});
 }
 el('phase').onclick=()=>{
  const layer=scene.metadata.works;
  if(layer)go(scene.works?layer.comparison:layer.view);
 };
 let entryOffset=0;
 function walk(){
  const along=Boolean(trail&&(playing||paused));
  exit();body.span=0;
  if(mode==='orbit'){
   const start=walkEntry(ground,body.eye,look.target,look.yaw,look.pitch,body.lens,along,
                         slope?scene.cameras.LixingLower.eye:courtyard?[-241,-375.2]:[2.3,-381.5]);
   body.eye=start.eye;body.lens=start.lens;entryOffset=start.carry;
   look.yaw=start.yaw;look.pitch=start.pitch;look.r=18;mode='walk';
  }else{
   mode='orbit';look.r=77;
   look.target=[body.eye[0],body.eye[1],body.eye[2]+.44];
   look.pitch=-.57;
  }
  current='';direction();status(mode==='walk'?'沿路步行':'自由视角');dirtyNow();canvas.focus({preventScroll:true});
 }
 function move(forward,right){
  const dx=forward*Math.sin(look.yaw)+right*Math.cos(look.yaw);
  const dy=forward*Math.cos(look.yaw)-right*Math.sin(look.yaw);
  if(mode==='walk'){
   let [x,y,z]=body.eye;const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.17));
   z-=entryOffset;
   for(let j=0;j<steps;j++){
    const ox=x,oy=y,a=x+dx/steps,b=y+dy/steps;
    const pass=(u,v)=>ground.valid(u,v,z-1.66)&&Math.abs(ground.height(u,v,z-1.66)+1.66-z)<.39;
    if(pass(a,b)){x=a;y=b;}
    else if(pass(a,y))x=a;
    else if(pass(x,b))y=b;
    z=ground.height(x,y,z-1.66)+1.66;
    entryOffset=settleEye(entryOffset,Math.hypot(x-ox,y-oy));
   }
   body.eye=[x,y,z+entryOffset];
  }else{
   look.target[0]=clamp(look.target[0]+dx,-842,258);
   look.target[1]=clamp(look.target[1]+dy,-500,462);
  }
  direction();dirtyNow(true);
 }
 function zoom(factor){
  exit();
  if(mode==='walk')move((1-factor)*3,0);
  else if(body.span)body.span=clamp(body.span*factor,1.5,2200);
  else{
   look.r=clamp(look.r*factor,1.3,1960);direction();
   if(body.eye[2]<ground.height(body.eye[0],body.eye[1])+.5){look.pitch=Math.min(look.pitch,-.07);direction();}
  }
  dirtyNow(true);
 }
 function play(){
  if(playing){playing=false;paused=true;status(el('place').textContent,'漫游已暂停');dirtyNow();return;}
  if(!paused&&(courtyard||slope)){
   track=scene.walking;trail=track.shots.find(s=>s.key===(slope?'LixingWalk':'ArtNorth'));
   playhead=trail.first/track.fps;
   playing=true;mode='orbit';current='';last=performance.now();pose(playhead);
   canvas.focus({preventScroll:true});dirtyNow(true);return;
  }
  if(!paused){track=scene.track;playhead=0;trail=null;}
  playing=true;paused=false;mode='orbit';current='';last=performance.now();status('出发');
  canvas.focus({preventScroll:true});dirtyNow();
 }
 function pose(t){
  const frame=t*track.fps,n=Math.floor(frame);
  if(trail&&n>=trail.first+trail.count){
   const title=trail.title,v=track.frames[trail.first+trail.count-1];
   orient(v.slice(0,3),v.slice(3,6),v[6]);
   walk();status(title,'步行到达    /    可自由环视');return;
  }
  if(n>=track.frames.length){go(home);return;}
  const shot=track.shots.find(s=>n>=s.first&&n<s.first+s.count);
  const a=track.frames[n],b=track.frames[Math.min(n+1,shot.first+shot.count-1)];
  const v=a.map((x,i)=>x+(b[i]-x)*(frame-n));
  orient(v.slice(0,3),v.slice(3,6),v[6]);
  const progress=trail?Math.round(trail.distance*(frame-trail.first)/trail.count):0;
  status(shot.title,trail?'步行   '+progress+' / '+Math.round(trail.distance)+' 米':
         '漫游    /    '+String(track.shots.indexOf(shot)+1).padStart(2,'0')+'  ·  '+track.shots.length);
  dirtyNow(true);
 }
 let inputTime=performance.now();
 function advance(now){
  if(now<=inputTime)return;
  // A delayed frame on a software GPU used to consume two seconds
  // of walking at once. In slow mode each update now takes at most
  // 17.6 cm, shorter than a single tread on the Yun Lake approaches.
  const dt=Math.min(mode==='walk'?.396:2,(now-inputTime)*.001);inputTime=now;
  if(!keys.size||playing)return;
  const speed=(keys.has('c')?.192:keys.has('shift')?2.4:1)*dt*(mode==='walk'?2.31:Math.max(6,look.r*.38));
  const f=Number(keys.has('w'))-Number(keys.has('s')),r=Number(keys.has('d'))-Number(keys.has('a'));
  const norm=Math.hypot(f,r);
  if(norm>0)move(f*speed/norm,r*speed/norm);
 }
 function press(k){advance(performance.now());keys.add(k);}
 function release(k){advance(performance.now());keys.delete(k);}
 const keyMap={arrowup:'w',arrowleft:'a',arrowdown:'s',arrowright:'d'};
 window.addEventListener('keydown',e=>{
  if(el('help').open||el('directory').open||e.ctrlKey||e.metaKey||e.target.tagName==='SELECT')return;
  if(e.key===' '&&e.target.tagName==='BUTTON')return;
  if(e.key==='/'){e.preventDefault();if(!e.repeat)el('guide').click();return;}
  const s=e.key.toLowerCase(),key=keyMap[s]||s;
  if(key===' '){e.preventDefault();if(!e.repeat)play();return;}
  if(['w','a','s','d','shift','c'].includes(key)){
   e.preventDefault();
   if(trail&&(playing||paused)){
    if(key!=='shift'&&key!=='c')walk();
   }else exit();
   press(key);
  }
  else if(key==='g'&&!e.repeat)walk();else if(key==='r')go(home);else if(key==='escape')exit();
 });
 window.addEventListener('keyup',e=>{const s=e.key.toLowerCase();release(keyMap[s]||s);});
 window.addEventListener('blur',()=>{keys.clear();pointers.clear();});
 for(const b of el('pad').children){
  b.onpointerdown=e=>{e.preventDefault();b.setPointerCapture(e.pointerId);press(b.dataset.key);};
  b.onlostpointercapture=()=>release(b.dataset.key);
 }
 canvas.addEventListener('contextmenu',e=>e.preventDefault());
 canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(clamp(e.deltaY*.00123,-.44,.44)));},{passive:false});
 canvas.onpointerdown=e=>{
  exit();canvas.setPointerCapture(e.pointerId);
  pointers.set(e.pointerId,[e.clientX,e.clientY,e.button]);
 };
 canvas.onpointermove=e=>{
  if(!pointers.has(e.pointerId))return;
  const old=pointers.get(e.pointerId),dx=e.clientX-old[0],dy=e.clientY-old[1];
  if(pointers.size===2){
   const other=[...pointers].find(([i])=>i!==e.pointerId)[1];
   const prev=Math.hypot(old[0]-other[0],old[1]-other[1]);
   const next=Math.hypot(e.clientX-other[0],e.clientY-other[1]);zoom(clamp(prev/Math.max(next,1),.72,1.3));
  }else if(body.span){
   // Each elevation looks horizontally at the facade. In this mode pan
   // in the image plane, including the zoom and the reserved margins.
   const right=unit(cross(body.direction,[0,0,1])),up=cross(right,body.direction);
   const span=body.span*(body.padding||1);
   const sx=span/canvas.clientWidth,sy=span*canvas.height/(canvas.width*canvas.clientHeight);
   look.target=plus(look.target,plus(scale(right,-dx*sx),scale(up,dy*sy)));
   direction();dirtyNow(true);
  }else if(old[2]===2||e.shiftKey){
   const factor=mode==='walk'?.02:look.r/canvas.clientWidth;
   move(dy*factor,-dx*factor);
  }else{
   look.yaw-=dx*.0052;
   look.pitch=clamp(look.pitch+dy*.0041,-1.526,mode==='walk'?1.36:.84);
   direction();dirtyNow(true);
  }
  pointers.set(e.pointerId,[e.clientX,e.clientY,old[2]]);
 };
 canvas.onlostpointercapture=e=>pointers.delete(e.pointerId);
 el('zoomIn').onclick=()=>zoom(.75);el('zoomOut').onclick=()=>zoom(1.33);
 el('play').onclick=play;el('mode').onclick=walk;el('reset').onclick=()=>go(home);
 el('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.();
 const sites=new Set(['star','lion','south2','ballpark','xinghu','minghu','hill','verge','woodway',
                       'gardenStone','meadow','yuying','kongzi','northGate']);
 const catalogue=Object.values(scene.assets).filter(a=>a.kind==='bld'||sites.has(a.key));
 const evidence={provisional:'位置暂定',historical:'历史地段',estimate:'据图估建'};
 const places={substation:'PalmStation',lixing:'LixingPorch',bagua:'EighthFront',westmarket:'TwinOuter',twin:'TwinSteps',yuying:'TwinBikes',
               lion:'StoneFront',lionVerge:'StoneRise',lionGarden:'StoneCorner',noticeGallery:'NoticeRow',noticeGarden:'NoticeLane',
               bendScreen:'BendFace',bendGrove:'BendEast',bendParking:'BendHigh',
               vineWalk:'VineFirst',vineCourt:'VineOpen',bath:'BathQueue',clinic:'ClinicEntry',scholar:'ScholarYard',porterEast:'SouthLedge',porterWest:'SouthPorch',
               northCourt:'PolyApproach',northWorks:'PolyYard',
               home12:'OrchardTwelve',home13:'OrchardRun',home14:'OrchardCourt',
               lobby13:'OrchardStep',lobby14:'OrchardDoor',hill:'HillsideSteps',verge:'HillsideCrest',
               woodway:'HillsideWoodTop',gardenStone:'GardenBronze',meadow:'MeadowAir',kongzi:'OrchardStreetWest',
               atelier:'Arts',porch:'ArtLane',kiln:'ArtKiln',salon:'ArtSalon',room109:'LectureSeats',octagon:'OctagonFoyer',hall:'Hall',teaching:'AvenueAir',siyuan:'LibraryEye',star:'Axis',yuhui:'Yuhui',south:'Stone',
               northGate:'BankNorthEntry',press:'BankPress',gym:'GymRoad',sportAnnex:'GymSquare',track:'OvalHigh',dining15:'Dining',home15:'Dorm15',home16:'Dorm16',home17:'Dorm17',home18:'Dorm18',
               home19:'Dorm19',home20:'DormEast',home21:'DormBack',home22:'Dorm22',home23:'Dorm',
               home24:'Dorm24',home25:'Dorm25',xiping:'Xiping',services:'XipingUtilities',south2:'SouthTwo',ballpark:'WestField',xinghu:'XinghuAir',minghu:'MinghuAir',music:'Music',century:'Temple'};
 for(let i=1;i<=11;i++)places['home'+String(i).padStart(2,'0')]='Gable'+i+'Main';
 function visit(asset){
  el('directory').close();
  if(places[asset.key]&&scene.cameras[places[asset.key]]){go(places[asset.key]);return;}
  exit();mode='orbit';current='';
  const [x,y]=asset.xy,h=ground.height(x,y);
  const walls=scene.barriers.filter(v=>v[0]===asset.key);
  const d=clamp(Math.max(61,...walls.map(w=>Math.hypot(w[3],w[4])*1.16)),61,230);
  orient([x+d*.37,y-d*.82,h+d*.63],[x,y,h+5],29);
  status(asset.title,evidence[asset.confidence]||'位置参考');dirtyNow();
 }
 function hike(path){
  el('directory').close();track=scene.walking;trail=path;
  playhead=path.first/track.fps;
  playing=true;paused=false;mode='orbit';current='';last=performance.now();
  pose(playhead);canvas.focus({preventScroll:true});dirtyNow(true);
 }
 function match(){
  const q=el('query').value.trim().toLowerCase().replace(/栋/g,'幢').replace(/\s+/g,'');
  const normal=s=>s.toLowerCase().replace(/[·\s]+/g,'');
  const groups=[['paths',scene.walking.shots,hike],['buildings',catalogue,visit]];
  for(const [id,source,run] of groups){
   const box=el(id);box.replaceChildren();
   for(const item of source){
    const title=normal(item.title);
    const keys=normal([item.key,item.ref||''].join(' '));
    if(q&&!(title.includes(q)||keys.includes(q)))continue;
    const b=document.createElement('button');
    const head=document.createElement('span'),note=document.createElement('span');
    head.textContent=item.title;
    b.dataset.key=item.key;
    note.textContent=id==='paths'?Math.round(item.distance)+' 米 · '+Math.round(item.duration)+' 秒':
      (evidence[item.confidence]||'估建')+'    '+item.ref;
    b.append(head,note);b.onclick=()=>run(item);box.appendChild(b);
   }
   box.hidden=!box.children.length;
  }
  el('matches').textContent=el('buildings').children.length?
    el('buildings').children.length+' 个地点    /    楼宇与标志物':
    el('paths').hidden?(slope?'试试「力行馆」或「宿舍」':courtyard?'试试「艺术楼」或「月洞门」':'未找到相符地点，试试「玉辉楼」或「19 幢」'):'';
 }
 el('guide').onclick=()=>{
  if(playing)play();
  keys.clear();el('query').value='';match();el('directory').showModal();el('query').focus();
 };
 const time=el('daylight');
 scene.suns.forEach((p,i)=>time.add(new Option(p.iso.slice(11,16)+'  ·  太阳高度 '+Math.round(p.altitude_deg)+'°',i)));
 time.value=String(scene.daytime);
 time.onchange=()=>{scene.daytime=Number(time.value);dirtyNow();};
 el('outside').onchange=e=>{scene.outside=e.target.checked;dirtyNow();};
 el('query').oninput=match;
 el('query').onkeydown=e=>{
  if(e.key==='Enter'&&!e.isComposing){
   const choices=el('directory').querySelectorAll('#paths button,#buildings button');
   if(choices.length)choices[0].click();
  }
 };
 el('about').onclick=()=>{if(playing)play();el('help').showModal();};
 el('fold').onclick=()=>{const compact=el('map').classList.toggle('folded');el('fold').textContent=compact?'+':'−';};
 el('plan').onclick=e=>{
  const [x,y]=map.unproject(e);exit();
  if(mode==='walk'&&ground.valid(x,y))body.eye=[x,y,ground.height(x,y)+1.66];
  else{
   mode='orbit';look.target=[x,y,ground.height(x,y)+4];look.r=151;look.pitch=-.762;look.yaw=0;body.span=0;body.lens=26;
  }
  current='';direction();status('地图定位');dirtyNow();
 };
 if(mobile()||innerHeight<440)el('fold').click();
 window.addEventListener('resize',()=>{
  if((mobile()||innerHeight<420)&&!el('map').classList.contains('folded'))el('fold').click();
  dirtyNow();
 });
 function loop(time){
  const dt=Math.min(.31,Math.max(0,time-last)/1000);last=time;
  if(playing){playhead+=dt;pose(playhead);}
  else advance(time);
  // Movement refreshes the deadline in move(). A held speed modifier
  // alone must not keep a stationary camera in the low-detail pass.
  if(settle&&time>=settle&&!pointers.size&&!playing){settle=0;dirty=true;}
  if(dirty){
   const done=paint(body,Boolean(settle));
   map.render(body);dirty=!done;
   canvas.dataset.pending='1';
  }else if(!settle&&canvas.dataset.pending==='1'&&paint.complete()){
   if(!canvas.dataset.firstMs)canvas.dataset.firstMs=(performance.now()-started).toFixed(1);
   canvas.dataset.camera=[...body.eye,...body.direction,body.lens].map(x=>x.toFixed(7)).join(',');
   canvas.dataset.pending='0';
  }
  requestAnimationFrame(loop);
 }
 go(home);loop(performance.now());el('loading').hidden=true;
}
if(typeof document==='undefined'&&typeof module!=='undefined')
 module.exports={grounds,unpackMesh,reflectedClip,mirrorWeight,waterCoverage,view,projection,product,walkEntry,settleEye,sight,lensFor};
else main().catch(e=>{console.error(e);el('loading').querySelector('strong').textContent='场景加载失败';el('loading').querySelector('em').textContent=e.message;});
