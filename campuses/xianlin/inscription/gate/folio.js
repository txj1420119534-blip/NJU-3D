const $ = id=>document.getElementById(id);
const canvas=document.querySelector('canvas'), embedded=!!$('blobSouth');
const keys={
 south:['South','xl_NanjingUniversity','南门 · 四块题名石'],
 front:['West','xl_WestNJU','西门 · 从校外看'],
 back:['West','xl_CentralUniversity','西门 · 从校内看，右起读']
};
const dot=(a,b)=>a.reduce((x,k,i)=>x+k*b[i],0);
const plus=(a,b,m=1)=>a.map((x,i)=>x+m*b[i]);
const mul=(a,m)=>a.map(x=>x*m);
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const R=Math.PI/180;
function direction(az,el){
 const s=Math.sin(az),c=Math.cos(az),a=Math.sin(el),b=Math.cos(el);
 return {i:[c,0,-s],j:[-s*a,b,-c*a],k:[s*b,a,c*b]};
}
function projection(b,center,width,height){
 const plane=(d,span)=>[...mul(d,2/span),-dot(d,center)*2/span];
 const rows=[plane(b.i,width),plane(b.j,height),plane(b.k,-76),[0,0,0,1]];
 return new Float32Array(rows.flatMap((_,j)=>rows.map(row=>row[j])));
}
// The two baked sets carry rotation around GLB Y only. Tangent handedness
// is provided by the original exporter even for the two solid colours.
const vertex=`#version 300 es
precision highp float;
layout(location=0)in vec3 aPos;
layout(location=1)in vec3 aNormal;
layout(location=2)in vec2 aUV;
layout(location=3)in vec4 aTangent;
uniform vec2 uTurn;
uniform vec3 uOrigin;
uniform mat4 uView,uShadow;
out vec3 N,T;
out float parity;
out vec2 uv;
out vec4 shad;
vec3 pose(vec3 p){
 return vec3(dot(p.xz,uTurn),p.y,dot(p.xz,vec2(-uTurn.y,uTurn.x)));
}
void main(){
 vec4 w=vec4(pose(aPos)+uOrigin,1.);
 N=pose(aNormal);T=pose(aTangent.xyz);
 parity=aTangent.w;uv=aUV;
 shad=uShadow*w;
 gl_Position=uView*w;
}`;
const fragment=`#version 300 es
precision highp float;
precision highp sampler2DShadow;
uniform sampler2DShadow uDepth;
uniform sampler2D uBase,uNormal,uMR;
uniform vec3 uL,uV;
uniform float uBias,uStrength;
uniform vec3 uTint;
uniform vec2 uRM;
in vec3 N,T;
in vec4 shad;
in vec2 uv;
in float parity;
out vec4 px;
const float PI=3.14159265;
float testShadow(float d){
 vec3 p=shad.xyz*.5+.5;
 if(any(greaterThan(abs(p.xy-.5),vec2(.498))))return 1.;
 p.z-=uBias*clamp(1./max(d,.07),1.,7.)+.000008;
 vec2 tile=1./vec2(textureSize(uDepth,0));
 float light=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)
   light+=texture(uDepth,p+vec3(vec2(i,j)*tile*1.157,0.));
 return light/9.;
}
vec3 studio(vec3 r,float k){
 // A continuous sky and warm cards for the metal, not an image backplate.
 vec3 bg=mix(vec3(.11,.079,.059),vec3(.91,.98,1.14),smoothstep(-.45,.95,r.y));
 float key=pow(max(dot(r,normalize(vec3(-.76,.22,.57))),0.),16./(.28+k));
 float strip=1.-smoothstep(.036,.12+.3*k,abs(r.y-.51));
 float rim=pow(max(dot(r,normalize(vec3(.75,.12,-.59))),0.),10./(.15+k));
 float bounce=1.-smoothstep(.025,.08,abs(r.y+.51));
 float panel=pow(max(dot(r,normalize(vec3(-.19,.018,.98))),0.),12./(.22+k));
 float returnCard=pow(max(dot(r,normalize(vec3(.26,.16,-.91))),0.),14./(.25+k));
 return bg+vec3(.94,.87,.79)*(panel+.93*returnCard)+vec3(3.9,3.37,2.99)*key+vec3(1.8,1.72,1.7)*strip+
        vec3(.44,.56,.68)*rim+vec3(.57,.45,.33)*bounce;
}
void main(){
 vec3 n0=normalize(N);
 vec3 tangent=normalize(T-n0*dot(n0,T));
 vec3 ns=texture(uNormal,uv).xyz*2.-1.;
 ns.xy*=uStrength;
 vec3 n=normalize(mat3(tangent,cross(n0,tangent)*parity,n0)*ns);
 if(!gl_FrontFacing){n=-n;n0=-n0;}
 vec3 alb=texture(uBase,uv).rgb*uTint;
 vec2 m=texture(uMR,uv).gb*uRM;
 float r=clamp(m.x,.13,.96),f=m.y;
 float nl=max(dot(n,uL),0.),nv=max(dot(n,uV),.002);
 vec3 h=normalize(uL+uV);
 float hv=max(dot(h,uV),0.),nh=max(0.,dot(n,h));
 vec3 f0=mix(vec3(.04),alb,f);
 vec3 F=f0+(1.-f0)*pow(1.-hv,5.);
 float a=r*r,q=nh*nh*(a*a-1.)+1.,d=a*a/max(.000001,PI*q*q);
 float ggx=.5/max(.001,nl*mix(nv,1.,a)+nv*mix(nl,1.,a));
 float shadow=testShadow(dot(n0,uL));
 vec3 diff=alb*(1.-f)*(1.-F);
 vec3 direct=nl*shadow*(diff/PI+F*d*ggx)*vec3(3.5,3.23,2.82);
 vec3 ambient=diff*mix(vec3(.24,.21,.18),vec3(.50,.55,.67),.5+.5*n.y);
 vec3 fr=f0+(max(vec3(1.-r),f0)-f0)*pow(1.-nv,5.);
 vec3 aoi=fr*studio(reflect(-uV,n),r)*(1.-.43*r)*(.67+.33*shadow);
 // A warm reflection in the metal, preserving the supplied base colour.
 vec3 c=(direct+ambient+aoi*mix(vec3(1.),vec3(1.11,.83,.715),f))*1.17;
 vec3 roll=c*(1.+c/6.4)/(1.+c);
 px=vec4(pow(max(roll,vec3(.0001)),vec3(1./2.2)),1.);
}`;
// Limited GLB loader, used only after the exact file digest matches.
function directory(data){
 const h=new DataView(data),u=i=>h.getUint32(i,true);
 if(u(0)!==0x46546c67||u(4)!==2||u(8)!==data.byteLength||u(16)!==0x4e4f534a)throw Error('文件头不符');
 const gltf=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,u(12))));
 const base=28+u(12);
 if(u(base-4)!==0x004e4942||u(base-8)+base!==data.byteLength)throw Error('模型数据不完整');
 const view=i=>{
  const b=gltf.bufferViews[i];
  if(b.buffer)throw Error('需要完整交换文件');
  return new Uint8Array(data,base+(b.byteOffset||0),b.byteLength)
 };
 return {gltf,view}
}
function optics(){
 const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,premultipliedAlpha:false});
 if(!gl)throw Error('请开启 WebGL 2，或在 Blender 导入 GLB。');
 const mapSize=Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE),2048);
 const use=(p,k)=>gl.getUniformLocation(p,k);
 function program(text){
  const p=gl.createProgram();
  for(const [typ,src] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,text]]){
   const sh=gl.createShader(typ);
   gl.shaderSource(sh,src);gl.compileShader(sh);
   if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));
   gl.attachShader(p,sh);gl.deleteShader(sh)
  }
  gl.linkProgram(p);
  if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
  return p
 }
 const lighting=program(fragment), depth=program('#version 300 es\nvoid main(){}');
 const tex=gl.TEXTURE_2D;
 const rawTexture=()=>{
  const t=gl.createTexture();
  gl.bindTexture(tex,t);
  gl.texParameteri(tex,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  return t
 };
 function image(data,rgb=false){
  const t=rawTexture();
  if(Array.isArray(data))gl.texImage2D(tex,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(data));
  else{
   gl.texImage2D(tex,0,rgb?gl.SRGB8_ALPHA8:gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,data);
   gl.generateMipmap(tex);gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
   const filter=gl.getExtension('EXT_texture_filter_anisotropic');
   if(filter)gl.texParameterf(tex,filter.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(8,gl.getParameter(filter.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  }
  return t
 }
 const white=image([255,255,255,255]),normal=image([128,128,255,255]);
 const sun=rawTexture();
 gl.texImage2D(tex,0,gl.DEPTH_COMPONENT24,mapSize,mapSize,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
 gl.texParameteri(tex,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
 gl.texParameteri(tex,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 gl.texParameteri(tex,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE);
 gl.texParameteri(tex,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL);
 const F=gl.createFramebuffer();
 gl.bindFramebuffer(gl.FRAMEBUFFER,F);
 gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,tex,sun,0);
 gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('光影缓冲分配失败');
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.enable(gl.DEPTH_TEST);
 gl.useProgram(lighting);
 ['uBase','uNormal','uMR','uDepth'].forEach((n,i)=>gl.uniform1i(use(lighting,n),i));
 const storage=new Map();
 async function upload(name,data){
  if(storage.has(name))return;
  const {gltf:g,view}=directory(data);
  const maps=new Map(),bucket=[];
  async function map(m,fallback,sRGB){
   if(!m)return fallback;
   const id=g.textures[m.index].source;
   if(!maps.has(id)){
    const im=g.images[id];
    const bmp=await createImageBitmap(new Blob([view(im.bufferView)],{type:im.mimeType}),
       {colorSpaceConversion:'none',premultiplyAlpha:'none'});
    maps.set(id,image(bmp,sRGB));bmp.close()
   }
   return maps.get(id)
  }
  for(const node of g.nodes){
   if(node.mesh===undefined)continue;
   const [,y,,w]=node.rotation;
   const rotation=[1-2*y*y,2*y*w];
   const object=g.meshes[node.mesh];
   for(const prim of object.primitives){
    const mat=g.materials[prim.material],p=mat.pbrMetallicRoughness;
    const base=await map(p.baseColorTexture,white,true);
    const tangent=await map(mat.normalTexture,normal,false);
    const rm=await map(p.metallicRoughnessTexture,white,false);
    const vao=gl.createVertexArray();
    gl.bindVertexArray(vao);
    function bind(target,a){
     gl.bindBuffer(target,gl.createBuffer());gl.bufferData(target,view(a.bufferView),gl.STATIC_DRAW);
    }
    ['POSITION','NORMAL','TEXCOORD_0','TANGENT'].forEach((attr,i)=>{
     const a=g.accessors[prim.attributes[attr]];
     bind(gl.ARRAY_BUFFER,a);gl.enableVertexAttribArray(i);
     gl.vertexAttribPointer(i,[3,3,2,4][i],a.componentType,false,g.bufferViews[a.bufferView].byteStride||0,a.byteOffset||0);
    });
    const a=g.accessors[prim.indices];
    bind(gl.ELEMENT_ARRAY_BUFFER,a);gl.bindVertexArray(null);
    bucket.push({name:node.name,pos:node.translation,rotation,vao,count:a.count,type:a.componentType,
       offset:a.byteOffset||0,maps:[base,tangent,rm,sun],tint:(p.baseColorFactor||[1,1,1]).slice(0,3),
       rm:[p.roughnessFactor??1,p.metallicFactor??1],scale:mat.normalTexture?.scale??0})
   }
  }
  if(maps.size!==15||bucket.reduce((n,x)=>n+x.count,0)!==META[name].tri*3)throw Error('贴图或面数不一致');
  storage.set(name,bucket)
 }
 function draw(rec,cam,light,c,width,height,shift,only){
  const pieces=storage.get(rec[0]),tags=META[rec[0]].rows;
  const viewMat=projection(cam,c,width,height);
  const span=Math.min(44,Math.max(Math.hypot(width,height)*1.29,.33));
  const lightMat=projection(light,c,span,span);
  for(const pass of [depth,lighting]){
   const shade=pass===lighting;
   gl.bindFramebuffer(gl.FRAMEBUFFER,shade?null:F);gl.useProgram(pass);
   gl.viewport(0,0,shade?canvas.width:mapSize,shade?canvas.height:mapSize);
   gl.clearColor(0,0,0,0);gl.clear(gl.DEPTH_BUFFER_BIT|(shade?gl.COLOR_BUFFER_BIT:0));
   gl.uniformMatrix4fv(use(pass,'uView'),false,shade?viewMat:lightMat);
   if(shade){
    gl.uniformMatrix4fv(use(pass,'uShadow'),false,lightMat);
    gl.uniform1f(use(pass,'uBias'),span/(mapSize*76)*.48);
    gl.uniform3fv(use(pass,'uV'),cam.k);gl.uniform3fv(use(pass,'uL'),light.k)
   }
   for(const x of pieces){
    if(only==='gold'&&x.name!==rec[1]||only==='base'&&tags[x.name])continue;
    gl.uniform2fv(use(pass,'uTurn'),x.rotation);
    gl.uniform3fv(use(pass,'uOrigin'),x.name===rec[1]?plus(x.pos,shift):x.pos);
    if(shade){
     gl.uniform2fv(use(pass,'uRM'),x.rm);gl.uniform3fv(use(pass,'uTint'),x.tint);
     gl.uniform1f(use(pass,'uStrength'),x.scale);
     x.maps.forEach((t,i)=>{gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(tex,t)})
    }
    gl.bindVertexArray(x.vao);
    gl.drawElements(gl.TRIANGLES,x.count,x.type,x.offset)
   }
   gl.bindVertexArray(null)
  }
  if(gl.getError()!==gl.NO_ERROR)throw Error('WebGL 绘图失败')
 }
 return {draw,upload}
}
// Choose the sight line in model space. Shift only the selected mesh in
// an exploded view. The original bytes are never modified.
let band='south',focus=0,mode='body',zoom=1,dy=0,pan=[0,0],engine=null,ask=0,queued=false,modelOK=false;
let last={w:0,h:0};
const loaded=new Map();
const row=()=>META[keys[band][0]].rows[keys[band][1]];
const deg=x=>Number($(x).value);
function setup(){
 const item=row();
 const az=(item.reverse?Math.PI:0);
 const cam=direction(az+deg('yaw')*R,dy+item.angle);
 const pos=focus>=0?item.letters[focus]:item;
 const move=mul(direction(az,item.angle).k,deg('lift')/1000);
 let w=pos.extent[0],h=pos.extent[1];
 let center=pos.target;
 if(focus===-2){
  [w,h,center]=band==='south'?[36.1,2.8,[0,1.2,.17]]:[12.74,8.99,[0,4.19,0]];
 }else if(focus===-1){
  h=Math.max(h*1.35,band==='south'?2.62:1.85)
 }else if(mode!=='base'){
  center=plus(center,move,.5)
 }
 if(focus>=0&&mode==='body'&&band==='south'){w=Math.max(w,2.24);h=2.24}
 const aspect=canvas.width/canvas.height;
 const width=Math.max(w,h*aspect)*(focus===-2?1.16:1.26)/zoom;
 center=plus(plus(center,cam.i,pan[0]),cam.j,pan[1]);
 return {center,cam,width,height:width/aspect,shift:move,light:direction(az+deg('light')*R,.55+item.angle*.5)}
}
function unit(v){return v>=1?+v.toFixed(3)+' m':Math.round(v*1000)+' mm'}
function draw(){
 if(!modelOK||!canvas.clientWidth||!canvas.clientHeight)return;
 const factor=Math.min(2,devicePixelRatio||1,2420/Math.max(canvas.clientWidth,canvas.clientHeight));
 const wi=Math.round(canvas.clientWidth*factor),he=Math.round(canvas.clientHeight*factor);
 if(wi!==canvas.width||he!==canvas.height){canvas.width=wi;canvas.height=he}
 const {cam,center,width,height,shift,light}=setup();
 last={w:width,h:height};
 engine.draw(keys[band],cam,light,center,width,height,shift,mode);
 const ppm=canvas.clientWidth/width;
 const nominal=Math.min(118,canvas.clientWidth*.23)/ppm;
 const power=10**Math.floor(Math.log10(nominal));
 const value=[5,2,1].find(v=>v*power<=nominal)*power;
 $('tick').style.width=value*ppm+'px';
 $('bartext').textContent=unit(value);
 document.querySelector('.scale').hidden=false;
 const key=keys[band][0];
 $('status').textContent=key+'.glb　'+META[key].tri.toLocaleString('zh-CN')+' 面　·　'+(deg('lift')&&mode!=='base'?'分解观察':'原位');
 canvas.dataset.band=band;canvas.dataset.focus=focus;canvas.dataset.mode=mode;
 canvas.dataset.revision=String((+canvas.dataset.revision||0)+1);
}
function details(){
 const it=row(), previous=document.activeElement?.dataset?.idx;
 $('subtitle').textContent=keys[band][2];
 $('title').textContent=it.text;
 const group=$('cards');
 group.replaceChildren();
 function button(k,label,prefix){
  const b=document.createElement('button');
  b.setAttribute('aria-pressed',String(k===focus));b.dataset.idx=k;
  b.onclick=()=>place(k);
  if(k<0)b.className='small';
  if(prefix){let n=document.createElement('span');n.textContent=prefix;b.append(n)}
  b.append(label);group.append(b)
 }
 button(-2,'全貌');button(-1,'整排');
 it.letters.forEach((x,i)=>button(i,x.label,String(i+1)));
 if(previous!==undefined)group.querySelector('[data-idx="'+previous+'"]')?.focus({preventScroll:true});
 const text=band==='south'?'四块石的倾角和水平间距按画面复原。字底沿斜面埋入石槽，侧面最容易看出刻口。':
   band==='front'?'沿用南门的校名轮廓。字距、大小、安装方向独立定位。':'从校内回望。面对门楣时，最右边是“國”，最左边是“學”。按钮按阅读顺序排列。';
 $('note').textContent=text;
 if(focus===-2)$('info').textContent=band==='south'?'四块斜面石与基座。两端墙面均保留。':'檐口、石梁、四座柱础和八根凹槽柱身。';
 else{
  const part=focus===-1?it:it.letters[focus];
  const [w,h,d]=part.extent;
  $('info').textContent=(focus===-1?'整排':'第 '+(focus+1)+' 字')+' · 宽 '+unit(w)+'，高 '+unit(h)+'，含埋入段厚 '+(d*1000).toFixed(1)+' mm。';
 }
 document.querySelectorAll('[data-band]').forEach(b=>{
  if(b.matches('button'))b.setAttribute('aria-pressed',String(b.dataset.band===band))
 });
 refresh()
}
function values(){
 for(const id of ['yaw','light','lift'])$('r'+id).textContent=deg(id)+(id==='lift'?' mm':'°');
 $('lift').disabled=mode==='base';
 if(mode==='base')$('rlift').textContent='仅石材';
 document.querySelectorAll('[data-mode]').forEach(b=>{
  if(b.matches('button'))b.setAttribute('aria-pressed',String(b.dataset.mode===mode))
 })
}
function refresh(){
 values();
 if(queued||!modelOK)return;queued=true;
 requestAnimationFrame(()=>{queued=false;try{draw()}catch(e){fail(e)}})
}
function place(i,reset=false){
 focus=i;pan=[0,0];zoom=1;dy=focus===-2?.08:0;
 $('yaw').value=focus===-2?-12:0;
 if(reset){mode='body';$('lift').value=0;$('light').value=-42}
 details()
}
function inform(line,msg,selected=false){
 modelOK=false;
 $('problem').hidden=true;
 $('message').hidden=false;$('msg').textContent=line;$('sub').textContent=msg;
 $('pick').hidden=!selected;$('status').textContent=selected?'仅读取当前设备上的文件':'载入中';
}
function fail(e){
 console.error(e);
 inform('无法打开此模型','可在 Blender 中导入同一 GLB，或在立体题名分册查看单独试片。',!embedded);
 $('status').textContent='尚未载入';
 $('problem').hidden=false;$('problem').textContent=e.message;
}
async function unpack(key){
 if(embedded){
  const dom=$('blob'+key),pieces=[];
  if(!window.DecompressionStream)throw Error('需要支持本地 gzip 解压的浏览器。');
  const code=dom.textContent;
  for(let i=0;i<code.length;i+=1<<20){
    const str=atob(code.slice(i,i+(1<<20))),raw=new Uint8Array(str.length);
    for(let j=0;j<raw.length;j++)raw[j]=str.charCodeAt(j);
    pieces.push(raw)
  }
  return new Response(new Blob(pieces).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
 }
 return chosen.get(key).arrayBuffer()
}
async function ensure(key){
 const raw=await unpack(key);
 if(!crypto.subtle)throw Error('请在本地直接打开网页，或改用支持安全上下文的浏览器。');
 const sig=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),c=>c.toString(16).padStart(2,'0')).join('');
 if(sig!==META[key].sha256||raw.byteLength!==META[key].bytes)throw Error('文件版本不符，请选择同一册的 '+key+'.glb。');
 if(!engine)engine=optics();
 await engine.upload(key,raw)
}
const chosen=new Map();
async function select(which,idx){
 const stamp=++ask;
 band=which;
 const [key]=keys[which];
 place(idx??(band==='south'?0:-1),true);
 inform(keys[which][2],'正在核对 '+key+'.glb 的文件、材质与三角面数。');
 try{
  if(!embedded&&!chosen.has(key)){
    inform('打开 '+key+'.glb','从本册选取 South.glb 和 West.glb。可同时选中两个，也可只选想看的一个。文件只在设备上读取。',true);
    document.querySelector('.scale').hidden=true;
    return
  }
  if(!loaded.has(key)){
   const promise=ensure(key).catch(e=>{loaded.delete(key);throw e});
   loaded.set(key,promise)
  }
  await loaded.get(key);
  if(stamp!==ask)return;
  $('message').hidden=true;modelOK=true;
  draw()
 }catch(e){if(stamp===ask)fail(e)}
}
$('load').hidden=embedded;
$('pick').onclick=$('load').onclick=()=>$('files').click();
$('files').onchange=e=>{
 let first,active=false;
 for(const file of e.target.files){
  const key=Object.keys(META).find(k=>META[k].bytes===file.size);
  if(!key)continue;
  chosen.set(key,file);
  if(!first)first=key;
  if(key===keys[band][0])active=true;
 }
 e.target.value='';
 if(!first){inform('请选取本册的 GLB','请选择 South.glb 或 West.glb。',true);return}
 select(active?band:first==='South'?'south':'front',active?focus:undefined)
};
document.querySelectorAll('button[data-band]').forEach(b=>b.onclick=()=>select(b.dataset.band));
document.querySelectorAll('button[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;refresh()});
for(const id of ['yaw','lift','light'])$(id).oninput=refresh;
$('credit').onclick=()=>document.querySelector('dialog').showModal();
$('home').onclick=()=>place(focus,true);
function scale(f){zoom=clamp(zoom*f,.39,24);refresh()}
function turn(x,y){
 $('yaw').value=clamp(deg('yaw')+x,-86,86);
 dy=clamp(dy+y,-1.12-row().angle,1.12-row().angle);
 refresh()
}
let fraction=0;
const fingers=new Map();
canvas.onpointerdown=e=>{
 fraction=0;canvas.setPointerCapture(e.pointerId);
 fingers.set(e.pointerId,[e.clientX,e.clientY])
};
canvas.onpointermove=e=>{
 const i=e.pointerId;if(!fingers.has(i)||!modelOK)return;
 const old=fingers.get(i),pos=[e.clientX,e.clientY];
 fingers.set(i,pos);
 const dx=pos[0]-old[0],dy=pos[1]-old[1];
 if(fingers.size===2){
  const j=[...fingers.keys()].find(k=>k!==i),b=fingers.get(j);
  const apart=p=>Math.max(8,Math.hypot(p[1]-b[1],p[0]-b[0]));
  scale(apart(pos)/apart(old));
  pan=plus(pan,[-.5*dx*last.w/canvas.clientWidth,.5*dy*last.h/canvas.clientHeight])
 }else if(e.shiftKey||e.buttons===2){
  pan=plus(pan,[-dx*last.w/canvas.clientWidth,dy*last.h/canvas.clientHeight]);refresh()
 }else{
  const motion=fraction-dx*.45;
  const whole=Math.round(motion);fraction=motion-whole;
  turn(whole,dy*.006)
 }
};
canvas.onpointercancel=canvas.onpointerup=canvas.onlostpointercapture=e=>fingers.delete(e.pointerId);
canvas.oncontextmenu=e=>e.preventDefault();
canvas.addEventListener('wheel',e=>{e.preventDefault();scale(Math.exp(-clamp(e.deltaY,-100,100)*.0025))},{passive:false});
canvas.onkeydown=e=>{
 switch(e.key){
  case 'ArrowRight':turn(5,0);break;case 'ArrowLeft':turn(-5,0);break;
  case 'ArrowUp':turn(0,.065);break;case 'ArrowDown':turn(0,-.065);break;
  case '0':place(focus,true);break;
  case '+':case '=':scale(1.2);break;case '-':scale(1/1.2);break;
  default:return
 }
 e.preventDefault()
};
$('minus').onclick=()=>scale(1/1.3);$('plus').onclick=()=>scale(1.3);
new ResizeObserver(refresh).observe($('stage'));
canvas.addEventListener('webglcontextlost',e=>{
 e.preventDefault();ask++;modelOK=false;engine=null;loaded.clear();
 inform('图形设备正在恢复','恢复后网页将重新载入模型。')
});
canvas.addEventListener('webglcontextrestored',()=>select(band,focus));
const route=location.hash.slice(1).split('.');
select(Object.hasOwn(keys,route[0])?route[0]:'south',/^[1-6]$/.test(route[1])?clamp(+route[1]-1,0,route[0]==='back'?5:3):undefined);
