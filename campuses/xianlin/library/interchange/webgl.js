// A narrow GLB 2 reader for the already-verified Du Xia file. All transforms
// use glTF's right-handed Y-up frame. There are no network requests.
const add=(a,b)=>a.map((x,i)=>x+b[i]);
const diff=(a,b)=>a.map((x,i)=>x-b[i]);
const scale=(a,s)=>a.map(x=>x*s);
const len=a=>Math.hypot(...a);
const unit=a=>scale(a,1/len(a));
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a];
const limit=(a,l,h)=>Math.max(l,Math.min(a,h));
const toGL=([x,y,z])=>[x,z,-y];
const PI=Math.PI,D=PI/180,sky=[0,1,0],focus=[-11.2,10,-35.3];
const nextFrame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
const uniforms=(m)=>new Float32Array(m[0].flatMap((_,j)=>m.map(r=>r[j])));
const plane=(v,o,s=1)=>[...scale(v,s),-dot(v,o)*s];
function sunMap(dir){
 const front=scale(dir,-1),right=unit(cross(front,sky)),u=cross(right,front);
 return [plane(right,focus,1/103),plane(u,focus,1/103),plane(front,focus,1/130),[0,0,0,1]];
}
function lens(camera,aspect){
 const {eye,yaw,pitch,roll,offset}=camera;
 const f=[Math.cos(pitch)*Math.sin(yaw),Math.sin(pitch),-Math.cos(pitch)*Math.cos(yaw)];
 const x=unit(cross(f,sky)),y=cross(x,f);
 const right=add(scale(x,Math.cos(roll)),scale(y,Math.sin(roll))),up=cross(right,f);
 // In orbit the eye can be 380 m away. Protect fine coplanar trim
 // without moving the near plane past shelves at indoor camera stops.
 const near=camera.orbit?Math.max(.08,(camera.radius-95)*.025):.054,far=570;
 const hx=camera.zoom,hy=hx*aspect;
 const p=plane(f,eye),ox=-2*offset[0],oy=-2*offset[1]*aspect;
 const z=scale(p,(far+near)/(far-near));z[3]-=2*near*far/(far-near);
 const matrix=[add(plane(right,eye,hx),scale(p,ox)),add(plane(up,eye,hy),scale(p,oy)),z,p];
 return {near,far,eye,f,right,up,hx,hy,ox,oy,matrix};
}
function frustum(m){
 return [0,1,2].flatMap(i=>[1,-1].map(sign=>{
   const p=add(m[3],scale(m[i],sign));
   return scale(p,1/len(p.slice(0,3)));
 }));
}
function matrixProduct(a,b){
 const v=new Array(16);
 for(let col=0;col<4;col++)for(let row=0;row<4;row++)
  v[4*col+row]=a[row]*b[4*col]+a[4+row]*b[4*col+1]+a[8+row]*b[4*col+2]+a[12+row]*b[4*col+3];
 return v;
}
function transform(o){
 if(o.matrix)return o.matrix;
 const [x,y,z,w]=o.rotation||[0,0,0,1];
 const [u,v,s]=o.scale||[1,1,1];
 return [(1-2*y*y-2*z*z)*u,(2*x*y+2*z*w)*u,(2*x*z-2*y*w)*u,0,
         (2*x*y-2*z*w)*v,(1-2*x*x-2*z*z)*v,(2*y*z+2*x*w)*v,0,
         (2*x*z+2*y*w)*s,(2*y*z-2*x*w)*s,(1-2*x*x-2*y*y)*s,0,
         ...(o.translation||[0,0,0]),1];
}
function interval(m,min,max){
 const centre=scale(add(min,max),.5),half=scale(diff(max,min),.5);
 const c=[],e=[];
 for(let i=0;i<3;i++){
  const axis=[m[i],m[i+4],m[i+8]];
  c.push(dot(axis,centre)+m[12+i]);
  e.push(dot(axis.map(Math.abs),half));
 }
 return {m,c,r:len(e),low:c[1]-e[1]};
}
async function inspectBytes(file,report){
 if(file.size!==A.file_bytes)throw Error('文件大小与本图册不符，请选同一工程包的 DuXia.glb。');
 const bytes=await file.arrayBuffer();
 if(!globalThis.crypto?.subtle)throw Error('浏览器无法在本地检查文件，请使用新版 Chrome 或 Edge。');
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
 if(hash!==A.sha256)throw Error('校验值不符，请使用同一版工程包中的原始 GLB。');
 const d=new DataView(bytes),u=i=>d.getUint32(i,true);
 if(u(0)!==0x46546c67||u(4)!==2||u(8)!==bytes.byteLength)throw Error('GLB 版本不符。');
 const g=JSON.parse(new TextDecoder().decode(new Uint8Array(bytes,20,u(12))));
 const start=28+u(12);
 const view=i=>{
  const v=g.bufferViews[i];
  return new Uint8Array(bytes,start+(v.byteOffset||0),v.byteLength);
 };
 const byMesh=g.meshes.map(()=>[]);
 function visit(idx,parent){
  const o=g.nodes[idx],m=matrixProduct(parent,transform(o));
  if(o.mesh!=null)byMesh[o.mesh].push(m);
  for(const child of o.children||[])visit(child,m);
 }
 for(const root of g.scenes[g.scene].nodes)visit(root,transform({}));
 if(byMesh.reduce((s,v)=>s+v.length,0)!==A.instances||g.images.length!==A.images)
  throw Error('实例或材质数量与回读记录不符。');
 report('构件校验通过，正在准备三维视图');
 return {g,view,byMesh};
}

const vsRoom=String.raw`#version 300 es
precision highp float;
layout(location=0) in vec3 P;
layout(location=1) in vec3 N;
layout(location=2) in vec4 T;
layout(location=3) in vec2 UV;
layout(location=4) in mat4 World;
uniform mat4 project;
out vec3 p,n;
out vec4 t;
out vec2 uv;
void main(){
  vec4 world=World*vec4(P,1.);
  mat3 mm=mat3(World);
  p=world.xyz;
  n=normalize(transpose(inverse(mm))*N);
  t=vec4(normalize(mm*T.xyz),T.w*sign(determinant(mm)));
  uv=UV;
  gl_Position=project*world;
}`;
const fsDepth=String.raw`#version 300 es
precision highp float;
in vec3 p;
uniform float ceiling;
void main(){if(p.y>ceiling)discard;}`;
const shading=String.raw`
uniform highp sampler2DShadow depthAtlas;
uniform vec3 sun;
uniform mat4 sunClip;
uniform float cell;
uniform float ev;
uniform float evening;
float lightAt(vec3 x,vec3 n){
 vec3 q=(sunClip*vec4(x+n*.018,1.)).xyz*.5+.5;
 if(any(greaterThan(abs(q-.5),vec3(.498))))return 1.;
 q.z-=.000045+.0001*(1.-max(0.,dot(n,sun)));
 vec2 d=vec2(cell*.59,cell*.59);
 return .25*(texture(depthAtlas,q+vec3(d,0.))+texture(depthAtlas,q-vec3(d,0.))
           +texture(depthAtlas,q+vec3(d.x,-d.y,0.))+texture(depthAtlas,q+vec3(-d.x,d.y,0.)));
}
vec3 keyLight(){return mix(vec3(2.2,2.00,1.73),vec3(2.55,1.41,.72),evening);}
vec3 tonemap(vec3 c) {
 c=max(vec3(.0),c*exp2(ev));
 c=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
 return pow(c,vec3(1./2.2));
}
vec3 skyColor(vec3 v){
 float a=max(v.y,0.);
 vec3 b=mix(vec3(1.25,1.48,1.56),vec3(.31,.59,1.04),sqrt(a));
 vec3 c=mix(vec3(1.4,.78,.42),vec3(.165,.27,.59),sqrt(a));
 float hot=pow(clamp(dot(v,sun),0.,1.),120.);
 return mix(b,c,evening)+keyLight()*(.5*hot+3.*pow(hot,14.));
}
`;
const fsRoom=String.raw`#version 300 es
precision highp float;
in vec3 p,n;
in vec4 t;
in vec2 uv;
uniform vec3 eye,glow;
uniform vec4 base;
uniform vec3 rmScale;
uniform float ceiling;
uniform bool mapped;
uniform sampler2D rgbMap,mrMap,nMap;
out vec4 pixel;
`+shading+String.raw`
void main(){
 if(p.y>ceiling) discard;
 vec4 pigment=base;
 vec3 f=normalize(n);
 vec3 a=normalize(t.xyz-dot(t.xyz,f)*f);
 vec3 b=cross(f,a)*t.w;
 float rough=rmScale.x,metal=rmScale.y;
 if(mapped){
   pigment*=texture(rgbMap,uv);
   vec3 mixTex=texture(mrMap,uv).rgb;
   rough*=mixTex.g; metal*=mixTex.b;
   vec3 pert=texture(nMap,uv).rgb*2.-1.;
   pert.xy*=rmScale.z;
   f=normalize(mat3(a,b,f)*pert);
 }
 if(!gl_FrontFacing) f=-f;
 rough=clamp(rough,.075,1.);
 vec3 v=normalize(eye-p);
 float nv=clamp(dot(f,v),.002,1.),nl=clamp(dot(f,sun),0.,1.);
 vec3 h=normalize(v+sun);
 float nh=max(0.,dot(f,h)),vh=clamp(dot(v,h),0.,1.);
 vec3 spec=mix(vec3(.04),pigment.rgb,metal);
 vec3 refl=spec+(1.-spec)*pow(1.-vh,5.);
 float aa=rough*rough;aa*=aa;
 float den=nh*nh*(aa-1.)+1.;
 float D=aa/max(.0000001,3.14159*den*den);
 float k=(rough+1.)*(rough+1.)*.125;
 float G=(nv*(1.-k)+k)*(nl*(1.-k)+k);
 vec3 brdf=min(vec3(6.),D*refl/max(.001,4.*G));
 float shadow=nl>0.?lightAt(p,f):0.;
 vec3 rgb=keyLight()*nl*shadow*((1.-metal)*pigment.rgb*(1.-refl)+brdf);
 // A neutral studio fill stands in for bounced light from rooms and courtyard.
 vec3 fill=mix(vec3(.28,.235,.216),vec3(.50,.61,.75),f.y*.5+.5);
 fill=mix(fill,fill*vec3(1.,.76,.68)*.78,evening);
 vec3 reflected=reflect(-v,f);
 vec3 studio=mix(vec3(.19,.16,.13),skyColor(reflected),smoothstep(-.3,.45,reflected.y));
 vec3 fres=spec+(max(vec3(1.-rough),spec)-spec)*pow(1.-nv,5.);
 rgb+=(1.-metal)*pigment.rgb*fill+fres*mix(studio,fill,rough*.9)+glow;
 float alpha=pigment.a;
 if(alpha<.999){
   float edge=pow(1.-nv,4.);
   alpha=clamp(alpha+(1.-alpha)*(.028+edge*.49),0.,1.);
   rgb=mix(rgb,studio,.12+edge*.33);
 }
 pixel=vec4(tonemap(rgb),alpha);
}`;
const vsScreen=String.raw`#version 300 es
out vec2 uv;
void main(){
 uv=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
 gl_Position=vec4(uv*2.-1.,0.,1.);
}`;
const fsScreen=String.raw`#version 300 es
precision highp float;
in vec2 uv;
out vec4 pixel;
uniform highp sampler2D depth;
uniform sampler2D picture;
uniform vec2 clips,shift,zoom,stepUV;
uniform float smoothEdge;
uniform vec3 eye,forward,right,up;
`+shading+String.raw`
float dist(vec2 t){
 return clips.x*clips.y/(clips.y-texture(depth,t).r*(clips.y-clips.x));
}
void main(){
 float d=dist(uv);
 vec2 q=(uv*2.-1.-shift)/zoom;
 vec3 ray=forward+right*q.x+up*q.y;
 vec4 col=texture(picture,uv);
 vec3 rgb=col.rgb;
 if(d>.995*clips.y){
   vec3 reflected=skyColor(normalize(ray));
   if(ray.y<-.0001){
     float hit=(-.08-eye.y)/ray.y;
     vec3 st=eye+ray*hit;
     float lit=lightAt(st,vec3(0,1,0));
     vec3 land=(vec3(.36,.355,.295)*(.54+keyLight()*sun.y*lit));
     reflected=mix(land,reflected,smoothstep(170.,700.,hit));
   }
   rgb=tonemap(reflected)*(1.-col.a)+rgb;
 }else{
   // Small footprint luma filter on opaque edges. Avoid smearing sky
   // into the building where the underlying buffer is still transparent.
   vec2 x=vec2(stepUV.x,0.),y=vec2(0.,stepUV.y);
   vec4 around=.25*(texture(picture,uv-x)+texture(picture,uv+x)
                  +texture(picture,uv-y)+texture(picture,uv+y));
   float contrast=abs(dot(around.rgb-rgb,vec3(.213,.715,.072)));
   rgb=mix(rgb,around.rgb,smoothEdge*smoothstep(.023,.15,contrast)*step(.999,around.a));
   // Symmetric depth taps emphasise junctions without darkening flat ramps.
   float occ=0.;
   float rad=clamp(.105*zoom.x/d,stepUV.x*2.,stepUV.x*14.);
   for(int j=0;j<6;j++){
     float t=float(j)*2.4;
     vec2 v=vec2(cos(t),sin(t))*vec2(1.,stepUV.y/stepUV.x)*rad*(1.-.13*float(j));
     float p=d-dist(uv+v),n=d-dist(uv-v);
     float z=.008+.00038*d;
     float corner=max(0.,p+n-2.*z);
     occ+=smoothstep(.001,.11,corner)*(1.-smoothstep(.4,2.5,max(abs(p),abs(n))));
   }
   rgb*=1.-min(.32,occ*.066);
 }
 pixel=vec4(rgb*(1.015-.082*dot(uv-.5,uv-.5)),1.);
}`;

async function buildRenderer(canvas,source,quality,progress){
 const gl=canvas.getContext('webgl2',{antialias:false,alpha:false,preserveDrawingBuffer:false});
 if(!gl)throw Error('本机未开启 WebGL 2，可继续查看平面图或在 Blender 导入模型。');
 const {g,view,byMesh}=source;
 function compile(stage,body){
   const obj=gl.createShader(stage);gl.shaderSource(obj,body);gl.compileShader(obj);
   if(!gl.getShaderParameter(obj,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(obj));
   return obj;
 }
 function program(v,f){
   const p=gl.createProgram(),vs=compile(gl.VERTEX_SHADER,v),fs=compile(gl.FRAGMENT_SHADER,f);
   gl.attachShader(p,vs);gl.attachShader(p,fs);gl.linkProgram(p);
   if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
   gl.deleteShader(vs);gl.deleteShader(fs);
   const values={p};
   for(let k=0;k<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);k++){
     const key=gl.getActiveUniform(p,k).name;values[key]=gl.getUniformLocation(p,key);
   }
   return values;
 }
 const shade=program(vsRoom,fsRoom),shadow=program(vsRoom,fsDepth),post=program(vsScreen,fsScreen);
 function errorCheck(){
    if(gl.isContextLost())throw Error('图形设备中断，请刷新页面，改用轻量模式。');
    const err=gl.getError();
    if(err!==gl.NO_ERROR)throw Error('图形缓存异常（'+err+'）。请刷新并选择轻量模式。');
 }
 const maxEdge=quality===0?192:quality===1?512:1024;
 const atlasSize=quality===0?1024:quality===1?2048:3072;
 const full=gl.MAX_TEXTURE_SIZE;
 if(gl.getParameter(full)<atlasSize)throw Error('纹理分辨率超出本机上限，请选择轻量模式。');
 const anisotropic=quality?gl.getExtension('EXT_texture_filter_anisotropic'):null;
 const spread=anisotropic?Math.min(quality===1?2:4,gl.getParameter(anisotropic.MAX_TEXTURE_MAX_ANISOTROPY_EXT)):1;
 const bitmaps=new Map();
 const metallic=g.materials.map(m=>{
   const p=m.pbrMetallicRoughness,normal=m.normalTexture;
   const albedo=p.baseColorFactor||[1,1,1,1];
   const energy=m.extensions?.KHR_materials_emissive_strength?.emissiveStrength??1;
   const mr=[p.roughnessFactor??1,p.metallicFactor??1,normal?.scale??1];
   const textures=normal?[p.baseColorTexture,p.metallicRoughnessTexture,normal].map(a=>g.textures[a.index].source):null;
   if(textures)textures.forEach((k,i)=>bitmaps.set(k,i===0));
   return {albedo,mr,textures,double:!!m.doubleSided,glass:m.alphaMode==='BLEND',glow:scale(m.emissiveFactor||[0,0,0],energy)};
 });
 const tile=[];
 function sampleTex(t,n){
   gl.activeTexture(gl.TEXTURE0+n);gl.bindTexture(gl.TEXTURE_2D,t);
 }
 let count=0;
 gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
 gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
 for(const [key,color] of bitmaps){
   const encoded=view(g.images[key].bufferView);
   const header=new DataView(encoded.buffer,encoded.byteOffset,encoded.byteLength);
   const width=Math.min(header.getUint32(16),maxEdge),height=Math.min(header.getUint32(20),maxEdge);
   const image=await createImageBitmap(new Blob([encoded],{type:'image/png'}),{
     imageOrientation:'none',colorSpaceConversion:'none',premultiplyAlpha:'none',
     resizeWidth:width,resizeHeight:height,resizeQuality:'high'});
   const t=gl.createTexture();sampleTex(t,0);
   gl.texImage2D(gl.TEXTURE_2D,0,color?gl.SRGB8_ALPHA8:gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,image);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
   if(anisotropic)gl.texParameterf(gl.TEXTURE_2D,anisotropic.TEXTURE_MAX_ANISOTROPY_EXT,spread);
   gl.generateMipmap(gl.TEXTURE_2D);image.close();tile[key]=t;
   if(++count%12===0){progress('材质与法线　'+count+' / '+bitmaps.size);errorCheck();await nextFrame()}
 }
 function attribute(buffer,n,components,kind=gl.FLOAT,stride=0,offset=0,instance=false){
   gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
   gl.enableVertexAttribArray(n);
   gl.vertexAttribPointer(n,components,kind,false,stride,offset);
   if(instance)gl.vertexAttribDivisor(n,1);
 }
 const buffers=new Map();
 function uploaded(accessor,target=gl.ARRAY_BUFFER){
   const i=accessor.bufferView;
   if(!buffers.has(i)){
     const data=gl.createBuffer();gl.bindBuffer(target,data);
     gl.bufferData(target,view(i),gl.STATIC_DRAW);buffers.set(i,data);
   }
   return buffers.get(i);
 }
 const parts=[];
 const fields=[['POSITION',3],['NORMAL',3],['TANGENT',4],['TEXCOORD_0',2]];
 for(let k=0;k<g.meshes.length;k++){
   const poses=byMesh[k];
   const holder=gl.createBuffer();
   gl.bindBuffer(gl.ARRAY_BUFFER,holder);
   const data=new Float32Array(16*poses.length);
   poses.forEach((m,i)=>data.set(m,i*16));
   gl.bufferData(gl.ARRAY_BUFFER,data,gl.DYNAMIC_DRAW);
   const group={data,holder,poses,primitives:[],glassPrimitives:[]};
   const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
   for(const primitive of g.meshes[k].primitives){
     const vao=gl.createVertexArray();gl.bindVertexArray(vao);
     fields.forEach(([key,dimension],j)=>{
       const attr=g.accessors[primitive.attributes[key]];
       attribute(uploaded(attr),j,dimension,attr.componentType,g.bufferViews[attr.bufferView].byteStride||0,attr.byteOffset||0);
       if(!j)for(let d=0;d<3;d++){lo[d]=Math.min(lo[d],attr.min[d]);hi[d]=Math.max(hi[d],attr.max[d]);}
     });
     for(let j=0;j<4;j++)attribute(holder,j+4,4,gl.FLOAT,64,16*j,true);
     const idx=g.accessors[primitive.indices];
     gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,uploaded(idx,gl.ELEMENT_ARRAY_BUFFER));
     const mat=metallic[primitive.material];
     const record={vao,mat,count:idx.count,kind:idx.componentType,byte:idx.byteOffset||0};
     (mat.glass?group.glassPrimitives:group.primitives).push(record);
   }
   gl.bindVertexArray(null);
   group.items=poses.map(m=>interval(m,lo,hi));parts.push(group);
   if((k%24)===0){progress('布置室内外构件　'+Math.round(k/g.meshes.length*100)+'%');errorCheck();await nextFrame()}
 }
 buffers.clear();
 // Keep the uncompressed file out of the renderer closure after upload.
 source=null;
 function target(depth,compare=false){
   const tex=gl.createTexture();sampleTex(tex,0);
   for(const key of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,key,gl.CLAMP_TO_EDGE);
   for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])
     gl.texParameteri(gl.TEXTURE_2D,key,compare||!depth?gl.LINEAR:gl.NEAREST);
   if(compare)gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE);
   return tex;
 }
 function allocate(tex,w,h,z){
  sampleTex(tex,0);
  gl.texImage2D(gl.TEXTURE_2D,0,z?gl.DEPTH_COMPONENT24:gl.RGBA8,w,h,0,z?gl.DEPTH_COMPONENT:gl.RGBA,z?gl.UNSIGNED_INT:gl.UNSIGNED_BYTE,null);
 }
 function attach(frame,dep,color=null){
  gl.bindFramebuffer(gl.FRAMEBUFFER,frame);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,dep,0);
  if(color)gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,color,0);
  else{gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE)}
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('未能创建离屏缓存。');
 }
 const z=target(true),picture=target(false),occlusion=target(true,true);
 const depthFrame=gl.createFramebuffer(),frame=gl.createFramebuffer();
 allocate(occlusion,atlasSize,atlasSize,true);attach(depthFrame,occlusion);
 let w=0,h=0,signature='',calls=0,submitted=0;
 function subset(planes,top){
   for(const g of parts){
     let n=0;
     for(const v of g.items){
       if(v.low>top||planes.some(p=>dot(v.c,p)+p[3]<-v.r))continue;
       g.data.set(v.m,n++*16);
     }
     if(n&&g.items.length>1){
       gl.bindBuffer(gl.ARRAY_BUFFER,g.holder);
       gl.bufferSubData(gl.ARRAY_BUFFER,0,g.data,0,n*16);
     }
     g.active=n;
   }
 }
 function paint(zOnly,glass=false){
  for(const group of parts){
    if(!group.active)continue;
    for(const a of (glass?group.glassPrimitives:group.primitives)){
     const m=a.mat;
     if(m.double)gl.disable(gl.CULL_FACE);else gl.enable(gl.CULL_FACE);
     if(!zOnly){
       gl.uniform4fv(shade.base,m.albedo);
       gl.uniform3fv(shade.rmScale,m.mr);
       gl.uniform3fv(shade.glow,m.glow);
       gl.uniform1i(shade.mapped,m.textures?1:0);
       if(m.textures)for(let i=0;i<3;i++)sampleTex(tile[m.textures[i]],i);
     }
     gl.bindVertexArray(a.vao);
     gl.drawElementsInstanced(gl.TRIANGLES,a.count,a.kind,a.byte,group.active);
     if(!zOnly){calls++;submitted+=group.active*a.count/3}
    }
   }
   gl.bindVertexArray(null);
 }
 function globals(shader,eye,sun,atlas,light,ev){
   gl.useProgram(shader.p);
   gl.uniform3fv(shader.eye,eye);
   gl.uniform3fv(shader.sun,sun);
   gl.uniformMatrix4fv(shader.sunClip,false,uniforms(atlas));
   gl.uniform1f(shader.cell,1/atlasSize);
   gl.uniform1f(shader.ev,ev);
   gl.uniform1f(shader.evening,light);
   gl.uniform1i(shader.depthAtlas,3);sampleTex(occlusion,3);
 }
 errorCheck();
 return (camera,top,eve,exposure,dragging)=>{
   const sz=canvas.getBoundingClientRect();
   const budget=dragging?710:[940,1520,2390][quality];
   const idle=dragging?1:[1,1.5,2.2][quality];
   const ratio=Math.min(budget/Math.max(1,sz.width,sz.height),Math.max(idle,devicePixelRatio||1));
   const nw=Math.max(2,Math.round(ratio*sz.width)),nh=Math.max(2,Math.round(ratio*sz.height));
   if(nw!==w||nh!==h){
     canvas.width=w=nw;canvas.height=h=nh;
     allocate(z,w,h,true);allocate(picture,w,h,false);attach(frame,z,picture);
   }
   const cam=lens(camera,w/h);
   const sun=eve?unit([-.887,.31,.34]):unit([-.39,.783,.47]),atlas=sunMap(sun);
   const signatureNow=String(top)+'|'+eve;
   gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.disable(gl.BLEND);
   gl.cullFace(gl.BACK);
   if(signatureNow!==signature){
     gl.bindFramebuffer(gl.FRAMEBUFFER,depthFrame);
     gl.viewport(0,0,atlasSize,atlasSize);gl.clear(gl.DEPTH_BUFFER_BIT);
     gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.4,2.);
     subset(frustum(atlas),top);gl.useProgram(shadow.p);
     gl.uniformMatrix4fv(shadow.project,false,uniforms(atlas));gl.uniform1f(shadow.ceiling,top);
     paint(true);gl.disable(gl.POLYGON_OFFSET_FILL);signature=signatureNow;
   }
   gl.bindFramebuffer(gl.FRAMEBUFFER,frame);gl.viewport(0,0,w,h);
   gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   subset(frustum(cam.matrix),top);
   globals(shade,cam.eye,sun,atlas,eve,exposure);
   gl.uniformMatrix4fv(shade.project,false,uniforms(cam.matrix));
   gl.uniform1f(shade.ceiling,top);
   gl.uniform1i(shade.rgbMap,0);gl.uniform1i(shade.mrMap,1);gl.uniform1i(shade.nMap,2);
   // Avoid a feedback loop even if a solid primitive is first in draw order.
   for(let i=0;i<3;i++)sampleTex(tile[0],i);
   calls=0;submitted=0;
   paint(false);
   gl.enable(gl.BLEND);
   gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
   gl.depthMask(false);paint(false,true);
   gl.depthMask(true);gl.disable(gl.BLEND);gl.disable(gl.CULL_FACE);
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.disable(gl.DEPTH_TEST);
   globals(post,cam.eye,sun,atlas,eve,exposure);
   gl.uniform3fv(post.forward,cam.f);gl.uniform3fv(post.right,cam.right);gl.uniform3fv(post.up,cam.up);
   gl.uniform2f(post.clips,cam.near,cam.far);gl.uniform2f(post.stepUV,1/w,1/h);
   gl.uniform2f(post.zoom,cam.hx,cam.hy);gl.uniform2f(post.shift,cam.ox,cam.oy);
   gl.uniform1f(post.smoothEdge,ratio<1.2?.39:.16);
   gl.uniform1i(post.depth,0);gl.uniform1i(post.picture,1);
   sampleTex(z,0);sampleTex(picture,1);
   gl.drawArrays(gl.TRIANGLES,0,3);
   errorCheck();
   return {calls,submitted,w,h};
 };
}
