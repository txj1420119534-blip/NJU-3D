// Ambient occlusion from the actual opaque depth at the current eye.
// No material, landing, mirror, picking or mesh buffers are rewritten.
const contactSource=`#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
uniform sampler2D depthMap;
uniform vec4 projection; // sx, sy, lens shift x and y
uniform vec2 clipZ;       // 1/far, 1/near - 1/far
out vec4 result;
float eyeDepth(ivec2 p){
  return 1./(clipZ.x+(1.-texelFetch(depthMap,p,0).r)*clipZ.y);
}
float stepSize(float z){return z*projection.x*2./float(textureSize(depthMap,0).x);}
`;
const contactGather=contactSource+`
vec3 position(ivec2 p,vec2 pixel){
  vec2 uv=(vec2(p)+.5)*pixel;
  return vec3((uv-1.-projection.zw)*projection.xy,1.)*eyeDepth(p);
}
vec3 slope(ivec2 p,ivec2 axis,vec3 c,vec2 pixel){
  vec3 a=c-position(p-axis,pixel),b=position(p+axis,pixel)-c;
  return abs(a.z)<abs(b.z)?a:b;
}
void main(){
  ivec2 wh=textureSize(depthMap,0),p=ivec2(gl_FragCoord.xy);
  result=vec4(0.);
  if(any(lessThan(p,ivec2(1)))||any(greaterThanEqual(p,wh-1)))return;
  vec2 pixel=2./vec2(wh);
  vec3 c=position(p,pixel);
  if(c.z>=48.)return;
  vec3 x=slope(p,ivec2(1,0),c,pixel),y=slope(p,ivec2(0,1),c,pixel);
  vec3 n=cross(y,x);
  float nn=dot(n,n);
  if(nn<1.e-23)return;
  n*=inversesqrt(nn);
  if(dot(n,c)>0.)n=-n;
  float pitch=stepSize(c.z);
  float span=min(70.,.86/pitch);
  float bias=.0025+.18*pitch;
  // Interleaved, deterministic rotations. Keep a denser set of samples
  // close to the pixel to resolve the feet of chairs and fine mullions.
  float seed=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
  float a=6.283185*seed;
  vec2 v=vec2(cos(a),sin(a));
  float sum=0.;
  for(int j=0;j<16;j++){
    float r=(float(j)+.5)/16.;
    ivec2 q=p+ivec2(round(v*(1.+span*r*(.18+.82*r))));
    v=mat2(-.73736888,.67549029,-.67549029,-.73736888)*v;
    if(any(lessThan(q,ivec2(0)))||any(greaterThanEqual(q,wh)))continue;
    vec3 d=position(q,pixel)-c;
    float rr=dot(d,d);
    float elevation=max(0.,(dot(n,d)-bias)*inversesqrt(max(1.e-8,rr))-.045);
    float w=max(0.,1.-rr/(.86*.86));
    sum+=elevation*w*w;
  }
  result.r=min(.59,sum*.118)*(1.-smoothstep(26.,48.,c.z));
}`;

const contactApply=contactSource+`
uniform sampler2D sceneMap,occlusionMap;
void main(){
  ivec2 wh=textureSize(depthMap,0),p=ivec2(gl_FragCoord.xy);
  vec3 rgb=texelFetch(sceneMap,p,0).rgb;
  float z=eyeDepth(p);
  if(z>=48.){result=vec4(rgb,1.);return;}
  // Do not spread the shadow of a near jamb onto a distant wall.
  float sum=0.,w=0.,threshold=1./(.009+4.*stepSize(z));
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
    ivec2 q=clamp(p+ivec2(i,j),ivec2(0),wh-1);
    float error=abs(eyeDepth(q)-z)*threshold;
    float f=1./((1.+.65*float(i*i+j*j))*(1.+error*error));
    sum+=texelFetch(occlusionMap,q,0).r*f;w+=f;
  }
  result=vec4(rgb*(1.-sum/w),1.);
}`;

class ContactPass{
  constructor(gl,samples){
    this.gl=gl;
    this.active=true;
    this.samples=samples;
    this.applied=false;
    this.textures=[];this.targets=[];this.buffers=[];
    this.width=this.height=0;
  }
  dispose(){
    const gl=this.gl;
    for(const t of this.targets)gl.deleteFramebuffer(t);
    for(const t of this.textures)gl.deleteTexture(t);
    for(const t of this.buffers)gl.deleteRenderbuffer(t);
    this.textures=[];this.targets=[];this.buffers=[];
    this.width=this.height=0;
  }
  target(){
    const gl=this.gl,f=gl.createFramebuffer();
    if(!f)throw Error('framebuffer');
    gl.bindFramebuffer(gl.FRAMEBUFFER,f);
    this.targets.push(f);return f;
  }
  attach(format,w,h,slot,multi=false){
    const gl=this.gl;
    if(multi){
      const b=gl.createRenderbuffer();
      if(!b)throw Error('renderbuffer');
      this.buffers.push(b);
      gl.bindRenderbuffer(gl.RENDERBUFFER,b);
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER,this.samples,format,w,h);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER,slot,gl.RENDERBUFFER,b);
      gl.bindRenderbuffer(gl.RENDERBUFFER,null);
      return;
    }
    const tex=gl.createTexture();
    if(!tex)throw Error('texture');
    this.textures.push(tex);
    const t=gl.TEXTURE_2D;
    gl.bindTexture(t,tex);
    gl.texStorage2D(t,1,format,w,h);
    gl.texParameteri(t,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
    gl.texParameteri(t,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
    gl.texParameteri(t,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(t,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,slot,t,tex,0);
    gl.bindTexture(t,null);
    return tex;
  }
  check(){
    const gl=this.gl;
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)
      throw Error('unsupported render target');
  }
  resize(w,h){
    this.dispose();
    const gl=this.gl;
    const cap=gl.getParameter(gl.MAX_TEXTURE_SIZE);
    if(w>cap||h>cap)throw Error('texture dimensions');
    if(this.samples>1){
      const ms=gl.getParameter(gl.MAX_RENDERBUFFER_SIZE);
      if(w>ms||h>ms||this.samples>4)throw Error('render target size');
      for(const fmt of [gl.RGBA8,gl.DEPTH_COMPONENT24]){
        const supported=gl.getInternalformatParameter(gl.RENDERBUFFER,fmt,gl.SAMPLES);
        if(!supported.includes(this.samples))throw Error('sample count');
      }
    }
    if(!this.gather){
      this.gather=shaderPipeline(gl,skyVert,contactGather);
      this.compose=shaderPipeline(gl,skyVert,contactApply);
    }
    const colour=gl.COLOR_ATTACHMENT0;
    this.image=this.target();
    this.rgb=this.attach(gl.RGBA8,w,h,colour);
    this.depth=this.attach(gl.DEPTH_COMPONENT24,w,h,gl.DEPTH_ATTACHMENT);
    this.check();
    if(this.samples>1){
      this.multi=this.target();
      this.attach(gl.RGBA8,w,h,colour,true);
      this.attach(gl.DEPTH_COMPONENT24,w,h,gl.DEPTH_ATTACHMENT,true);
      this.check();
    }
    this.result=this.target();
    this.occlusion=this.attach(gl.R8,w,h,colour);
    this.check();
    this.width=w;this.height=h;
  }
  begin(w,h){
    const gl=this.gl;
    try{
      if(w!==this.width||h!==this.height)this.resize(w,h);
      gl.bindFramebuffer(gl.FRAMEBUFFER,this.samples>1?this.multi:this.image);
      return true;
    }catch(err){
      this.active=false;this.failed=String(err);
      this.dispose();gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      return false;
    }
  }
  finish(view){
    const gl=this.gl,w=this.width,h=this.height;
    if(this.samples>1){
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER,this.multi);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,this.image);
      gl.blitFramebuffer(0,0,w,h,0,0,w,h,gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT,gl.NEAREST);
    }
    gl.bindVertexArray(null);
    gl.disable(gl.DEPTH_TEST);
    const plane=(target,program,maps)=>{
      gl.bindFramebuffer(gl.FRAMEBUFFER,target);
      const u=program.loc;
      gl.useProgram(program.program);
      gl.uniform4f(u.projection,view.sx,view.sy,view.ox,view.oy);
      gl.uniform2f(u.clipZ,1/view.far,1/view.near-1/view.far);
      maps.forEach(([name,t],j)=>{
        gl.activeTexture(gl.TEXTURE0+j);
        gl.bindTexture(gl.TEXTURE_2D,t);
        gl.uniform1i(u[name],j);
      });
      gl.drawArrays(gl.TRIANGLES,0,3);
    };
    plane(this.result,this.gather,[['depthMap',this.depth]]);
    plane(null,this.compose,[['depthMap',this.depth],['sceneMap',this.rgb],
                             ['occlusionMap',this.occlusion]]);
    for(let j=2;j>=0;j--){
      gl.activeTexture(gl.TEXTURE0+j);
      gl.bindTexture(gl.TEXTURE_2D,null);
    }
    gl.enable(gl.DEPTH_TEST);
    this.applied=true;
  }
}
