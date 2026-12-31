// +Z is up. The camera and unit frame are the same as in the editable assembly.
const V={
  add:(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],
  sub:(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],
  mul:(a,t)=>[a[0]*t,a[1]*t,a[2]*t],
  dot:(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],
  cross:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],
  norm:(a)=>Math.hypot(a[0],a[1],a[2]),
  unit:(a)=>V.mul(a,1/(V.norm(a)||1)),
};
const UP=[0,0,1],SUN=V.unit([.91,-.34,.89]);
const clamp=(x,lo,hi)=>Math.min(hi,Math.max(lo,x));

function frameBasis(camera,aspect){
  const e=camera.eye,f=V.unit(V.sub(camera.target,e)),sky=Math.abs(f[2])>.999999?[0,1,0]:UP;
  let r=V.unit(V.cross(f,sky)),u=V.unit(V.cross(r,f));
  if(camera.roll){
    r=V.add(V.mul(r,Math.cos(camera.roll)),V.mul(u,Math.sin(camera.roll)));
    u=V.unit(V.cross(r,f));
  }
  const lens=camera.lens||28,ortho=camera.ortho||0;
  const portrait=!camera.offset&&!ortho&&e[2]<46?Math.min(1,Math.sqrt(aspect/.86)):1;
  // Retain the full measured crop of an architectural photograph when
  // the viewport is wider. Shifts are expressed in sensor-width units.
  const fit=camera.gate&&camera.offset?Math.max(1,aspect*camera.gate[1]/camera.gate[0]):1;
  const sx=ortho?ortho/2:(18/lens)*portrait*fit,sy=sx/aspect;
  const ox=2*(camera.offset?.[0]||0)/fit,oy=-2*aspect*(camera.offset?.[1]||0)/fit;
  const h=ortho?1:0;
  // Ground paint may stand only millimetres proud of its supporting slab.
  // Keep a tight clip interval above the tallest point of the campus.
  const near=ortho?.15:Math.max(.078,(e[2]-74)*.66),far=28600;
  const d=ortho?2/(far-near):(far+near)/(far-near);
  const b=ortho?-(far+near)/(far-near):-(2*far*near)/(far-near);
  const mat=new Float32Array(16);
  for(let i=0;i<4;i++){
    const a=i<3?r[i]:-V.dot(r,e);
    const q=i<3?u[i]:-V.dot(u,e);
    const z=i<3?f[i]:-V.dot(f,e);
    mat.set([a/sx+z*ox,q/sy+z*oy,d*z+(i===3?b:0),(1-h)*z+(i===3?h:0)],i*4);
  }
  return {e,f,r,u,sx,sy,ox,oy,mat,ortho,near,far};
}

function shaderPipeline(gl,vert,frag){
  const program=gl.createProgram();
  for(const [kind,text] of [[gl.VERTEX_SHADER,vert],[gl.FRAGMENT_SHADER,frag]]){
    const s=gl.createShader(kind);gl.shaderSource(s,text);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);gl.deleteShader(s);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(program));
  const loc={};
  for(let j=0;j<gl.getProgramParameter(program,gl.ACTIVE_UNIFORMS);j++){
    const name=gl.getActiveUniform(program,j).name;
    loc[name]=gl.getUniformLocation(program,name);
  }
  return {program,loc};
}

const layout=`#version 300 es
layout(location=0) in vec3 p;
layout(location=1) in vec4 color;
layout(location=2) in vec3 at;
layout(location=3) in vec2 rot;
uniform mat4 vp;
vec3 world(){
  return at+vec3(rot.x*p.x-rot.y*p.y,rot.y*p.x+rot.x*p.y,length(rot)*p.z);
}
`;
const vert=layout+`
out vec3 point;
flat out vec4 tint;
void main(){
  point=world();tint=color;
  gl_Position=vp*vec4(point,1.0);
}`;

const perforations=`
float screenAlpha(vec3 p,bool dense){
  vec2 uv=vec2(dot(p.xy,vec2(1.495,-.293)),p.z)/.038;
  vec2 footprint=fwidth(uv);
  float r=length(fract(uv)-.5),w=max(.014,length(footprint)*.39);
  float radius=dense?.2035:.3715;
  float cov=smoothstep(radius-w,radius+w,r);
  return mix(cov,dense?.8699:.5664,smoothstep(.17,.91,max(footprint.x,footprint.y)));
}`;

const frag=`#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 point;
flat in vec4 tint;
uniform mat4 light;
uniform sampler2DShadow shadow;
uniform bool useShadow;
${perforations}
${mirrorShader}
uniform vec3 eye,sun;
out vec4 outColor;

float hash(vec2 a){
  vec3 p=fract(a.xyx*vec3(.1031,.1030,.0973));
  p+=dot(p,p.yzx+33.33);
  return fract((p.x+p.y)*p.z);
}
float wind(vec2 a){
  vec2 u=floor(a),q=fract(a);
  q=q*q*(3.-2.*q);
  return mix(mix(hash(u),hash(u+vec2(1,0)),q.x),mix(hash(u+vec2(0,1)),hash(u+1.),q.x),q.y);
}
float shade(vec3 p,float ndl){
  vec3 q=(light*vec4(p,1.)).xyz*.5+.5;
  vec2 uv=q.xy;
  float edge=smoothstep(.0,.092,min(min(uv.x,uv.y),min(1.-uv.x,1.-uv.y)));
  if(edge<.002||q.z<0.||q.z>1.)return 1.;
  float sampleDepth=q.z-.000019-.000061*(1.-ndl);
  return mix(1.,texture(shadow,vec3(q.xy,sampleDepth)),edge);
}
void main(){
  vec3 dx=dFdx(point),dy=dFdy(point);
  vec3 n=normalize(cross(dx,dy));
  // A subpixel edge can reach a software rasterizer with NaN depth.
  // Such a fragment has no valid comparison against a nearer opaque wall.
  if(isnan(gl_FragCoord.z)||isinf(gl_FragCoord.z))discard;
  if(any(isnan(n))||any(isinf(n)))n=vec3(0.,0.,1.);
  if(mirrorPass)n=-n;
  vec3 dist=eye-point;
  float len=length(dist);
  vec3 v=normalize(dist);
  float fres=pow(clamp(1.-dot(n,v),0.,1.),4.);
  int k=int(tint.a*255.+.5);
  if(mirrorPass && point.z<=waterHeight+.003)discard;
  vec3 base=tint.rgb;
  vec2 st=abs(n.z)>.72?point.xy:vec2(n.y*point.x-n.x*point.y,point.z);
  float grain=1.;
  if(len<157.&&(k==2||k==3||k==14)){
    vec2 tile=k==2?vec2(.53,.174):(k==3?vec2(1.04,.59):vec2(.36,.42));
    vec2 a=st/tile;
    if(k==2)a.x+=.5*mod(floor(a.y),2.);
    vec2 p=abs(fract(a)-.5);
    float border=min((.5-p.x)*tile.x,(.5-p.y)*tile.y);
    float thickness=.004+.35*max(length(dx),length(dy));
    float joint=.22*(1.-smoothstep(.001,.006+thickness,border))*.007/thickness;
    grain+=((hash(floor(a))-.5)*(k==2?.175:.078)-joint)*(1.-smoothstep(29.,147.,len));
  }
  if(k==11||k==17||k==18){
    grain+=.13*(wind(point.xy*.08)-.5)+.16*(wind(point.xy*.68)-.5);
    if(len<80.)grain+=.17*(wind(point.xy*7.3)-.5);
  }
  if(k==10&&len<45.)grain+=.094*(hash(floor(st*43.))-.5);
  float nd=dot(n,sun);
  if(k==12)nd=.19+.62*abs(nd);
  float sky=.775+.225*n.z;
  float direct=nd<=0.?0.:nd*(useShadow?shade(point,max(nd,0.)):1.);
  vec3 c=base*(vec3(.645,.691,.77)*sky+vec3(.57,.505,.39)*direct)*grain;
  vec3 ref=reflect(-v,n);
  vec3 dome=mix(vec3(.32,.395,.425),vec3(.749,.862,.95),smoothstep(-.26,.47,ref.z));
  float alpha=1.;
  if(k==21||k==23){
    c=mix(c,dome,.105+.312*fres);
    alpha=screenAlpha(point,k==23);
  }else if(k==20){
    c=mix(c,dome,.568+.29*fres);
    alpha=(gl_FrontFacing != mirrorPass) ? .643+.24*fres : .21+.48*fres;
  }else if(k==7||k==8){
    c=mix(c,dome,.19+.495*fres);
    if(k==8)alpha=.21+.48*fres;
  }else if(k==6){
    c=mix(c,base*dome*(.79+.39*fres),.23);
  }else if(k==9){
    float ripple=wind(vec2(point.x*.97,point.y*4.9));
    c=mix(base,dome,.142+.44*fres+.223*(ripple-.5));
    c+=vec3(.053,.085,.119);
    c=waterColour(point,eye,c);
  }else if(k==22){
    float wave=wind(vec2(point.x*.0016,point.y*.0083));
    c=mix(base*(.81+.27*wave),vec3(.52,.748,.81),.23+.18*fres);
  }else if(k==15)c=base*1.15;
  else if(k==19&&n.z>.999)c=terrazzoColour(point,eye,c);
  float haze=1.-exp(-len*mix(.000067,.000149,smoothstep(2430.,14600.,len)));
  outColor=vec4(mix(c,vec3(.843,.884,.915),haze),alpha);
}`;

// Smaller fragment program for software implementations. The same meshes,
// colours, camera, floor and obstacle tests are used in both shader paths.
const lightFrag=`#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 point;
flat in vec4 tint;
uniform vec3 eye,sun;
uniform mat4 light;
uniform sampler2DShadow shadow;
uniform bool useShadow;
${perforations}
${mirrorShader}
out vec4 outColor;
void main(){
  vec3 n=normalize(cross(dFdx(point),dFdy(point)));
  if(isnan(gl_FragCoord.z)||isinf(gl_FragCoord.z))discard;
  if(any(isnan(n))||any(isinf(n)))n=vec3(0.,0.,1.);
  int k=int(tint.a*255.+.5);
  if(mirrorPass && point.z<=waterHeight+.003)discard;
  if(mirrorPass)n=-n;
  float d=dot(n,sun);
  float a=1.;
  if(k==12)d=.19+.62*abs(d);
  if(useShadow&&d>0.){
    vec3 p=(light*vec4(point,1.)).xyz*.5+.5;
    p.z-=.00009;
    if(min(p.x,p.y)>.01&&max(p.x,p.y)<.99)d*=texture(shadow,p);
  }
  vec3 c=tint.rgb*(vec3(.59,.65,.72)*(.8+.2*n.z)+vec3(.615,.56,.475)*max(0.,d));
  float t=length(eye-point);
  if(k==21||k==23){
    c=mix(c,vec3(.543,.703,.797),.096);
    a=screenAlpha(point,k==23);
  }else if(k==20){
    c=mix(c,vec3(.543,.703,.797),.65);
    a=gl_FrontFacing!=mirrorPass?.681:.248;
  }else if(k==7||k==8){
    c=mix(c,vec3(.58,.724,.813),.26);
    if(k==8)a=.27;
  }
  if(k==9)c=waterColour(point,eye,mix(tint.rgb,vec3(.51,.767,.923),.295));
  if(k==22)c=mix(tint.rgb,vec3(.52,.748,.81),.33);
  if(k==15)c=tint.rgb;
  if(k==19&&n.z>.999)c=terrazzoColour(point,eye,c);
  outColor=vec4(mix(c,vec3(.87,.899,.919),1.-exp(-t*.000109)),a);
}`;

const skyVert=`#version 300 es
out vec2 st;
void main(){
  st=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2))*2.-1.;
  gl_Position=vec4(st,1.,1.);
}`;
const skyFrag=`#version 300 es
precision highp float;
in vec2 st;
uniform vec3 fw,rg,up,sun;
out vec4 outColor;
void main(){
  vec3 d=normalize(fw+rg*st.x+up*st.y);
  float s=pow(max(0.,dot(sun,d)),40.);
  float k=pow(max(.0,d.z),.54);
  outColor=vec4(mix(vec3(.925,.943,.939),vec3(.342,.602,.829),k)+vec3(.17,.155,.142)*s,1.);
}`;

function bindPart(gl,p,raw,subdivide=false){
  const vao=gl.createVertexArray();gl.bindVertexArray(vao);
  const vbo=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,vbo);
  gl.bufferData(gl.ARRAY_BUFFER,new Uint8Array(raw,p.offset,p.n*16),p.indicator?gl.DYNAMIC_DRAW:gl.STATIC_DRAW);
  const indexType=p.idx===2?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT;
  const ids=p.idx===2?new Uint16Array(raw,p.offset+p.n*16,p.bytes/2):
                       new Uint32Array(raw,p.offset+p.n*16,p.bytes/4);
  const ibo=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ibo);
  gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,16,0);
  gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,4,gl.UNSIGNED_BYTE,true,16,12);
  const poses=new Float32Array(raw,p.poses,p.instances*5);
  const transforms=new Float32Array(p.instances*5);
  const spheres=new Float32Array(p.instances*4);
  const [lo,hi]=p.bounds,center=V.mul(V.add(hi,lo),.5),radius=V.norm(V.sub(hi,lo))*.5;
  for(let i=0;i<p.instances;i++){
    const k=i*5;
    const x=poses[k],y=poses[k+1],z=poses[k+2],a=poses[k+3],s=poses[k+4];
    const u=s*Math.cos(a),v=s*Math.sin(a);
    transforms.set([x,y,z,u,v],k);
    spheres.set([x+center[0]*u-center[1]*v,y+center[1]*u+center[0]*v,z+s*center[2],s*radius],4*i);
  }
  const vertices=new Float32Array(raw,p.offset,p.n*4);
  const sectors=subdivide&&streetSectors(p,ids,vertices,transforms);
  if(sectors){
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,ids.byteLength+sectors.ordered.byteLength,gl.STATIC_DRAW);
    gl.bufferSubData(gl.ELEMENT_ARRAY_BUFFER,0,ids);
    gl.bufferSubData(gl.ELEMENT_ARRAY_BUFFER,ids.byteLength,sectors.ordered);
    sectors.ordered=null;
  }else gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,ids,gl.STATIC_DRAW);
  const mbo=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,mbo);
  gl.bufferData(gl.ARRAY_BUFFER,transforms,
                p.instances>1||p.key.startsWith('lift_')?gl.DYNAMIC_DRAW:gl.STATIC_DRAW);
  gl.enableVertexAttribArray(2);gl.vertexAttribPointer(2,3,gl.FLOAT,false,20,0);
  gl.enableVertexAttribArray(3);gl.vertexAttribPointer(3,2,gl.FLOAT,false,20,12);
  gl.vertexAttribDivisor(2,1);gl.vertexAttribDivisor(3,1);
  gl.bindVertexArray(null);
  const tree=p.key.startsWith('leaf_');
  const figure=/^(person_|sitting_|canteen_17_guest_)\d+$/.test(p.key);
  const detail=p.key.startsWith('shrub_')||p.key==='reed'||p.key==='ridge_grass';
  const prop=p.group.startsWith('07_')&&!tree&&!detail;
  return {p,vao,vbo,ibo,mbo,indexType,transforms,spheres,ids,tree,detail,prop,figure,
          buf:new Float32Array(transforms.length),vertices,sectors};
}

function drawLevel(approx){
  return approx<.032?0:approx<.123?1:approx<.39?2:approx<1.1?3:approx<2.8?4:5;
}

function selectMesh(g,camera,view,pixels,shadow,soft=false,cover=null){
  const {p,spheres,transforms,tree,detail,prop,figure}=g;
  g.number=0;
  let n=0,closest=1e9;
  const {r,u,e,f,sx,sy,ortho,ox,oy}=view;
  const hx=sx*(1+Math.abs(ox)),hy=sy*(1+Math.abs(oy));
  const srx=ortho?1:Math.sqrt(1+hx*hx),sry=ortho?1:Math.sqrt(1+hy*hy);
  // The dynamic raster scale can change while a key is held. Keep complete
  // silhouettes and their distance thresholds steady at a given viewpoint.
  const metric=2*sx/((tree||figure)?(view.displayWidth||pixels):pixels);
  for(let i=0;i<p.instances;i++){
    const q=i*4;
    const x=spheres[q]-e[0],y=spheres[q+1]-e[1],z=spheres[q+2]-e[2],radius=spheres[q+3];
    const t=x*f[0]+y*f[1]+z*f[2];
    if(t+radius<view.near||t-radius>view.far)continue;
    const span=ortho?1:Math.max(0,t);
    if(Math.abs(x*r[0]+y*r[1]+z*r[2])>span*hx+radius*srx)continue;
    if(Math.abs(x*u[0]+y*u[1]+z*u[2])>span*hy+radius*sry)continue;
    let approx=metric*(ortho?1:Math.max(.05,t-radius));
    if(shadow)approx*=1.7;
    if(soft&&!tree&&!figure)approx*=2.13;
    if(tree){
      const specimen=p.key.includes('lspec');
      const cutoff=specimen?.114:p.key.includes('grove')?.17:.132;
      const tier=approx>cutoff*(soft?(specimen?.73:.52):1)?(approx>(soft?.29:.53)?2:1):0;
      // Draw the far crown even if the individual tree spans just a pixel.
      // In aggregate these form a hillside in the portrait overview.
      if(tier!==p.proxy)continue;
    }else if(figure){
      // Tiny faces belong to connected calves, sleeves and shoes. Discard
      // only a whole distant person rather than cutting holes in that mesh.
      if(approx>.127)continue;
    }else if((detail&&approx>.147)||(prop&&approx>.21))continue;
    // Keep the original distance band, even if the closest copy is
    // hidden. Dropping it must not simplify a still-visible copy.
    closest=Math.min(closest,approx);
    if(p.instances>1){
      if(cover&&cover.hidden(spheres[q],spheres[q+1],spheres[q+2],radius,radius,radius))continue;
      for(let a=0;a<5;a++)g.buf[5*n+a]=transforms[5*i+a];
    }
    n++;
  }
  if(n===0)return false;
  let level=drawLevel(closest);
  if(tree||prop||detail)level=Math.min(level,1);
  if(p.key==='housing_skyline'&&view.e[0]<780&&view.e[0]>-1010&&view.e[1]>-910&&view.e[1]<460)
    level=soft?5:4;
  if(p.group==='12_context'&&(view.ortho||view.e[2]>400))level=soft?5:4;
  if(soft&&p.group==='09_roads'&&(view.ortho||view.e[2]>260))level=Math.max(level,4);
  if(figure)level=0;
  g.level=level;g.number=n;
  return true;
}

class Renderer{
  constructor(canvas,raw,meta){
    const probe=document.createElement('canvas').getContext('webgl2');
    if(!probe)throw new Error('需要支持 WebGL 2 的浏览器。');
    const device=probe.getExtension('WEBGL_debug_renderer_info');
    // Local feature choice only. The device string is never stored or sent.
    this.soft=!!device&&/swiftshader|llvmpipe|software/i.test(probe.getParameter(device.UNMASKED_RENDERER_WEBGL));
    probe.getExtension('WEBGL_lose_context')?.loseContext();
    const gl=canvas.getContext('webgl2',{antialias:!this.soft,alpha:false,powerPreference:'high-performance'});
    if(!gl)throw new Error('此设备没有可用的 WebGL 2。请使用支持硬件加速的浏览器。');
    this.gl=gl;this.canvas=canvas;
    this.contact=new ContactPass(gl,gl.getParameter(gl.SAMPLES));
    // A software canvas stays single-sampled during motion. Only opt in
    // to multi-sample offscreen rendering for detailed, stationary views.
    this.detailAA=this.soft&&[gl.RGBA8,gl.DEPTH_COMPONENT24].every(fmt=>
      gl.getInternalformatParameter(gl.RENDERBUFFER,fmt,gl.SAMPLES)?.includes(4));
    this.styles=[];this.setStyle(!this.soft);this.sky=shaderPipeline(gl,skyVert,skyFrag);
    this.depth=shaderPipeline(gl,layout+'void main(){gl_Position=vp*vec4(world(),1.);}',
                             '#version 300 es\nprecision mediump float;void main(){}');
    this.batch=this.soft&&gl.getExtension('WEBGL_multi_draw');
    this.groups=meta.parts.map(p=>bindPart(gl,p,raw,this.soft));
    this.occlusion=this.soft;
    this.receivers=this.soft?mirrorSurfaces(this.groups):null;
    this.shadowSize=Math.min(this.soft?768:2048,gl.getParameter(gl.MAX_TEXTURE_SIZE));
    this.texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.texture);
    gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,this.shadowSize,this.shadowSize);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL);
    this.fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,this.fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,this.texture,0);
    gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw new Error('阴影缓冲不可用');
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
    gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
    this.shadows=!this.soft;
    this.mirror=new PlanarMirror(gl,meta.reflectors||[],this.soft,meta.floors||[]);
  }
  setStyle(detailed){
    const id=detailed?1:0;
    if(!this.styles[id])this.styles[id]=shaderPipeline(this.gl,vert,detailed?frag:lightFrag);
    this.main=this.styles[id];
    this.detailed=detailed;
    if(this.detailAA){
      const samples=detailed?4:0;
      if(this.contact.samples!==samples){
        this.contact.dispose();
        this.contact.samples=samples;
      }
    }
  }
  coverage(cam,view,pixels,clip=-Infinity){
    if(!this.occlusion||view.ortho||view.e[2]>64)return null;
    const mask=new Cover(view,clip);
    const planes=streetFrustum(view.mat);
    mask.planes=planes;
    for(const g of this.groups){
      if(g.p.instances!==1||!selectMesh(g,cam,view,pixels,false,this.soft))continue;
      if(!coverWhole(g,mask,planes))mask.add(g);
    }
    return mask;
  }
  objects(cam,view,pixels,shadow,cover=null){
    const gl=this.gl,visible=[];
    const sectors=this.soft&&!view.ortho&&!shadow&&pixels<.9*view.displayWidth;
    const planes=sectors&&(cover?.planes||streetFrustum(view.mat));
    let triangles=0;
    for(const g of this.groups){
      if(!selectMesh(g,cam,view,pixels,shadow,this.soft,cover))continue;
      if(cover&&g.p.instances===1&&coverWhole(g,cover,cover.planes))continue;
      visible.push(g);
      if(g.recolour){
        const spans=g.p.indicator.spans,lo=spans[0][1]*16,end=spans[spans.length-1][2]*16;
        gl.bindBuffer(gl.ARRAY_BUFFER,g.vbo);
        gl.bufferSubData(gl.ARRAY_BUFFER,lo,new Uint8Array(g.vertices.buffer,g.vertices.byteOffset+lo,end-lo));
        g.recolour=false;
      }
      if(g.p.instances>1){
        gl.bindBuffer(gl.ARRAY_BUFFER,g.mbo);
        gl.bufferSubData(gl.ARRAY_BUFFER,0,g.buf,0,g.number*5);
      }else if(g.moved){
        gl.bindBuffer(gl.ARRAY_BUFFER,g.mbo);
        gl.bufferSubData(gl.ARRAY_BUFFER,0,g.transforms);
        g.moved=false;
      }
    }
    const draw=(g,j)=>{
      const [offset,levels]=g.p.slices[j];
      const count=levels[g.level];
      if(!count)return;
      gl.bindVertexArray(g.vao);
      if(!j&&planes&&g.sectors&&streetRanges(g,planes,view,pixels,cover)){
        const s=g.sectors;
        if(!s.n)return;
        if(this.batch)this.batch.multiDrawElementsInstancedWEBGL(
          gl.TRIANGLES,s.counts,0,g.indexType,s.offsets,0,s.singles,0,s.n);
        else for(let k=0;k<s.n;k++)gl.drawElementsInstanced(gl.TRIANGLES,s.counts[k],g.indexType,s.offsets[k],1);
        triangles+=s.total/3;
        return;
      }
      gl.drawElementsInstanced(gl.TRIANGLES,count,g.indexType,offset,g.number);
      triangles+=g.number*count/3;
    };
    for(const g of visible)draw(g,0);
    if(!shadow){
      gl.enable(gl.BLEND);gl.depthMask(false);
      for(const g of visible)draw(g,1);
      gl.depthMask(true);gl.disable(gl.BLEND);
    }
    gl.bindVertexArray(null);
    return triangles;
  }
  setShadow(camera,view){
    const gl=this.gl;
    let focus=camera.target,span=115;
    if(camera.ortho)span=Math.max(135,camera.ortho*1.37);
    else if(view.e[2]<30&&Math.abs(view.f[2])<.8){
      focus=V.add(view.e,V.mul(view.f,23));span=116;
    }else{
      const d=V.norm(V.sub(view.e,camera.target));
      span=clamp(d*(49/camera.lens),124,3450);
    }
    if(this.cache&&Math.abs(this.cache.span-span)<span*.14&&V.norm(V.sub(this.cache.focus,focus))<span*.105)return;
    const sunCamera={eye:V.add(focus,V.mul(SUN,3900)),target:focus,ortho:span};
    const basis=frameBasis(sunCamera,1);
    gl.bindFramebuffer(gl.FRAMEBUFFER,this.fb);gl.viewport(0,0,this.shadowSize,this.shadowSize);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.7,2.8);
    gl.useProgram(this.depth.program);gl.uniformMatrix4fv(this.depth.loc.vp,false,basis.mat);
    this.objects(sunCamera,basis,this.shadowSize,true);
    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    this.cache={focus,span,mat:basis.mat};
  }
  draw(camera,low=false,job=null){
    const gl=this.gl,canvas=this.canvas;
    const w=canvas.clientWidth,h=canvas.clientHeight;
    const budget=this.soft?578000:2190000;
    const base=Math.min(window.devicePixelRatio||1,1.59,Math.sqrt(budget/(w*h)));
    const ratio=base*(low?(this.soft?.57:.70):1);
    const width=Math.max(2,Math.round(w*ratio)),height=Math.max(2,Math.round(h*ratio));
    if(canvas.width!==width||canvas.height!==height){
      canvas.width=width;canvas.height=height;this.landing=null;
    }
    const view=frameBasis(camera,width/height);
    view.displayWidth=Math.max(2,Math.round(w*base));
    const contact=this.contact;
    view.contacts=contact.active&&!low&&!view.ortho&&view.e[2]<75;
    if(this.shadows)this.setShadow(camera,view);
    const mirror=this.mirror;
    const plane=mirror.choose(view);
    this.retained=false;
    if(job&&!job.passenger&&this.soft&&!this.shadows&&!view.ortho){
      if(this.landing?.job!==job)this.landing=new LandingImage(job,this.groups);
      if(this.landing.same(this,camera,view,width,height,plane)){
        this.retained=true;
        return view;
      }
    }else this.landing=null;
    const cover=this.coverage(camera,view,width);
    mirror.last=null;
    if(plane&&(!cover||!this.receivers||hasMirrorReceiver(this.receivers,cover,plane,cover.planes))
       &&mirror.begin(gl,width,height)){
      const {z,kind}=plane;
      const v=reflectedBasis(view,z);
      const mask=this.coverage(camera,v,mirror.width,z);
      const n=this.pass(camera,v,mirror.width,mirror.height,z,true,mask);
      mirror.last={z,kind,triangles:n,width:mirror.width,height:mirror.height};
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    }
    contact.applied=false;
    const gathered=view.contacts&&contact.begin(width,height);
    this.last=this.pass(camera,view,width,height,mirror.last?.z,false,cover);
    if(gathered)contact.finish(view);
    return view;
  }
  pass(camera,view,width,height,z,mirrorPass,cover){
    const gl=this.gl;
    gl.viewport(0,0,width,height);
    gl.clearColor(.82,.88,.91,1.);gl.clear(gl.DEPTH_BUFFER_BIT|gl.COLOR_BUFFER_BIT);
    const s=this.sky.loc;
    gl.useProgram(this.sky.program);
    const forward=V.sub(view.f,V.add(V.mul(view.r,view.sx*view.ox),V.mul(view.u,view.sy*view.oy)));
    gl.uniform3fv(s.fw,forward);gl.uniform3fv(s.rg,V.mul(view.r,view.sx));
    gl.uniform3fv(s.up,V.mul(view.u,view.sy));gl.uniform3fv(s.sun,SUN);
    gl.drawArrays(gl.TRIANGLES,0,3);
    const m=this.main.loc;
    gl.useProgram(this.main.program);
    gl.uniformMatrix4fv(m.vp,false,view.mat);
    gl.uniformMatrix4fv(m.light,false,this.cache?.mat||view.mat);
    gl.uniform3fv(m.eye,view.e);gl.uniform3fv(m.sun,SUN);
    gl.uniform1i(m.useShadow,this.shadows?1:0);
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.texture);gl.uniform1i(m.shadow,0);
    const active=!mirrorPass&&z!==undefined;
    gl.uniform1i(m.mirrorPass,mirrorPass?1:0);
    gl.uniform1i(m.receiver,active?this.mirror.last.kind:0);
    gl.uniform1f(m.waterHeight,z??0);
    gl.uniform2f(m.viewport,width,height);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D,active?this.mirror.texture:null);
    gl.uniform1i(m.mirrorTexture,1);
    gl.activeTexture(gl.TEXTURE0);
    return this.objects(camera,view,width,false,cover);
  }
}
