// Orthographic inspection of a single registered asset. Pose buffers are
// private to this view. The full-resolution vertex and index buffers belong
// to the campus and are shared without changing walking or lift transforms.
const plateFrag=`#version 300 es
precision highp float;
in vec3 point;
flat in vec4 tint;
uniform vec4 plane;
uniform vec3 toward;
uniform float pixel;
uniform bool glass;
out vec4 colour;
void main(){
  vec3 n=normalize(cross(dFdx(point),dFdy(point)));
  float d=dot(plane,vec4(point,1.));
  float slope=length(vec2(dFdx(d),dFdy(d)));
  if(d>0.) discard;
  float sun=dot(n,normalize(vec3(-.47,-.53,.74)));
  float light=.74+.18*max(0.,sun)+.12*n.z+.069*abs(dot(n,toward));
  vec3 c=mix(tint.rgb,vec3(.87,.847,.789),.058)*light;
  float alpha=1.;
  int kind=int(tint.a*255.+.5);
  if(kind==7||kind==8||glass)c=mix(c,vec3(.42,.58,.65),.47);
  if(glass)alpha=kind==8?.19:.57;
  if(kind==15)c=vec3(.94,.834,.633);
  // Highlight an actual cut edge. Parallel faces are not intersections.
  if(slope>.001*pixel && -d<min(.185,1.3*slope)){
    c=mix(c,vec3(.57,.078,.157),.88);
    alpha=.98;
  }
  colour=vec4(c,alpha);
}`;

const inkFrag=`#version 300 es
precision highp float;
precision highp sampler2D;
in vec2 st;
uniform sampler2D paint,depthMap;
uniform vec2 texel;
uniform float span,pixel;
out vec4 colour;
void main(){
  vec2 uv=st*.5+.5;
  float z=texture(depthMap,uv).r;
  vec3 c=texture(paint,uv).rgb;
  vec2 d[4]=vec2[4](vec2(1,0),vec2(0,1),vec2(-1,0),vec2(0,-1));
  float outline=0.,shade=0.;
  for(int i=0;i<4;i++){
    vec2 off=d[i]*texel;
    float dz=(z-texture(depthMap,uv+off).r)*span;
    outline+=smoothstep(.67*pixel,3.5*pixel,abs(dz));
    float q=(z-texture(depthMap,uv+3.*off).r)*span;
    shade+=smoothstep(.4*pixel,5.*pixel,q);
  }
  if(z<.999999)c*=1.-.031*outline-.069*shade;
  else c*=1.-.021*outline-.016*shade;
  colour=vec4(c,1.);
}`;

// Keep height and width on a common scale even if the viewport is narrow.
function plateBasis(asset,orbit,frame,W,H){
  const {az,tilt,scale,pan}=orbit;
  const c=Math.cos(az),s=Math.sin(az),ct=Math.cos(tilt),st=Math.sin(tilt);
  const r=[c,s,0],u=[-s*st,c*st,ct],f=[-s*ct,c*ct,-st];
  const [a,b]=asset.bounds,center=V.mul(V.add(a,b),.5),dims=V.sub(b,a);
  const region=orbit.region;
  const scope=region?[region[2]-region[0],region[3]-region[1],dims[2]]:dims;
  if(region){
    center[0]=.5*(region[0]+region[2]);center[1]=.5*(region[1]+region[3]);
  }
  const extent=axis=>V.dot(axis.map(Math.abs),scope);
  const span=Math.max(2,V.norm(dims)*1.14);
  const pixel=Math.max(extent(r)/frame.width,extent(u)/frame.height)*1.105/scale;
  const cx=(frame.left+frame.right)*.5+pan[0],cy=(frame.top+frame.bottom)*.5+pan[1];
  const mat=new Float32Array(16);
  for(let j=0;j<4;++j){
    const x=j===3?-V.dot(center,r):r[j],y=j===3?-V.dot(center,u):u[j];
    const z=j===3?-V.dot(center,f):f[j];
    mat.set([x*2/(W*pixel)+(j===3?2*cx/W-1:0),
             y*2/(H*pixel)+(j===3?1-2*cy/H:0),2*z/span,j===3?1:0],4*j);
  }
  const screen=p=>{
    const q=V.sub(p,center);
    return [cx+V.dot(r,q)/pixel,cy-V.dot(u,q)/pixel];
  };
  const local=(x,y)=>V.add(center,V.add(V.mul(r,pixel*(x-cx)),V.mul(u,pixel*(cy-y))));
  return {r,u,f,mat,pixel,span,screen,local,center,cx,cy,frame};
}

class PlateRenderer{
  constructor(main){
    const gl=this.gl=main.gl;
    this.parts=new Map(main.groups.filter(g=>!g.p.proxy).map(g=>[g.p.key,g]));
    this.base=shaderPipeline(gl,vert,plateFrag);
    this.ink=shaderPipeline(gl,skyVert,inkFrag);
    this.items=[];
    this.width=0;
    this.soft=main.soft;
  }
  release(){
    const gl=this.gl;
    for(const item of this.items)gl.deleteVertexArray(item.vao);
    if(this.mbo)gl.deleteBuffer(this.mbo);
    this.items=[];this.mbo=null;
  }
  prepare(asset){
    this.release();
    const gl=this.gl;
    const poses=new Float32Array(asset.instances*5);
    const [x,y,z,angle]=asset.anchor,c=Math.cos(angle),s=Math.sin(angle);
    this.mbo=gl.createBuffer();
    let n=0,triangles=0;
    for(const [key,start,end] of asset.ranges){
      const g=this.parts.get(key);
      if(!g||start<0||start>=end||end>g.p.instances)throw Error('剖面部件范围有误 '+key);
      // Read immutable world poses from the packed model. Animated lift
      // doors may have changed their live draw buffers during a walk.
      const v=new Float32Array(g.vertices.buffer,g.p.poses,g.p.instances*5);
      const first=n;
      for(let j=start;j<end;j++){
        const k=5*j,dx=v[k]-x,dy=v[k+1]-y,a=v[k+3]-angle,t=v[k+4];
        poses.set([dx*c+dy*s,dy*c-dx*s,v[k+2]-z,t*Math.cos(a),t*Math.sin(a)],n*5);n++;
      }
      const vao=gl.createVertexArray();gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,g.ibo);
      gl.bindBuffer(gl.ARRAY_BUFFER,g.vbo);
      gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,16,0);
      gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,4,gl.UNSIGNED_BYTE,true,16,12);
      gl.bindBuffer(gl.ARRAY_BUFFER,this.mbo);
      gl.enableVertexAttribArray(2);gl.vertexAttribPointer(2,3,gl.FLOAT,false,20,first*20);
      gl.enableVertexAttribArray(3);gl.vertexAttribPointer(3,2,gl.FLOAT,false,20,first*20+12);
      gl.vertexAttribDivisor(2,1);gl.vertexAttribDivisor(3,1);
      this.items.push({vao,g,n:end-start});
      for(const [,sizes] of g.p.slices)triangles+=(end-start)*sizes[0]/3;
    }
    gl.bindVertexArray(null);
    if(n!==asset.instances||triangles!==asset.triangles)throw Error('剖切对象数量与清单不符');
    gl.bindBuffer(gl.ARRAY_BUFFER,this.mbo);gl.bufferData(gl.ARRAY_BUFFER,poses,gl.STATIC_DRAW);
    this.count={instances:n,triangles,parts:this.items.length};
  }
  releaseTarget(){
    if(!this.width)return;
    const gl=this.gl;
    gl.deleteFramebuffer(this.fb);gl.deleteTexture(this.depth);gl.deleteTexture(this.paint);
    this.width=0;
  }
  target(w,h){
    const gl=this.gl;
    if(w===this.width&&h===this.height)return;
    this.releaseTarget();
    this.fb=gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER,this.fb);
    const attach=(format,slot)=>{
      const texture=gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D,texture);
      gl.texStorage2D(gl.TEXTURE_2D,1,format,w,h);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,slot,gl.TEXTURE_2D,texture,0);
      return texture;
    };
    this.paint=attach(gl.RGBA8,gl.COLOR_ATTACHMENT0);
    this.depth=attach(gl.DEPTH_COMPONENT24,gl.DEPTH_ATTACHMENT);
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)
      throw Error('设备不支持剖面深度图');
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    this.width=w;this.height=h;
  }
  draw(basis,plane){
    const gl=this.gl,canvas=gl.canvas;
    const W=canvas.clientWidth,H=canvas.clientHeight;
    const ratio=Math.min(Math.max(devicePixelRatio||1,this.soft?1.25:1.55),
                         1.85,Math.sqrt((this.soft?1320000:3400000)/(W*H)));
    const w=Math.max(2,Math.round(W*ratio)),h=Math.max(2,Math.round(H*ratio));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    gl.activeTexture(gl.TEXTURE0);
    this.target(w,h);
    gl.bindFramebuffer(gl.FRAMEBUFFER,this.fb);
    gl.viewport(0,0,w,h);
    gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);
    gl.clearColor(.948,.939,.913,1.);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    const u=this.base.loc;
    gl.useProgram(this.base.program);
    gl.uniformMatrix4fv(u.vp,false,basis.mat);
    gl.uniform4fv(u.plane,plane);
    gl.uniform1f(u.pixel,basis.pixel/ratio);
    gl.uniform3fv(u.toward,basis.f);
    for(const layer of [0,1]){
      gl.uniform1i(u.glass,layer);
      if(layer){gl.enable(gl.BLEND);gl.depthMask(false);}
      for(const {vao,g,n} of this.items){
        const [offset,sizes]=g.p.slices[layer];
        if(!sizes[0])continue;
        gl.bindVertexArray(vao);
        gl.drawElementsInstanced(gl.TRIANGLES,sizes[0],g.indexType,offset,n);
      }
    }
    gl.bindVertexArray(null);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);
    gl.useProgram(this.ink.program);
    gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,this.depth);
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.paint);
    const v=this.ink.loc;
    gl.uniform1i(v.paint,0);gl.uniform1i(v.depthMap,1);
    gl.uniform2f(v.texel,1/w,1/h);gl.uniform1f(v.span,basis.span);
    gl.uniform1f(v.pixel,basis.pixel/ratio);
    // A zoomed plate must not show behind the scale, help or floor labels.
    const frame=basis.frame;
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.SCISSOR_TEST);
    gl.scissor(Math.round(frame.left*w/W),Math.round(h-frame.bottom*h/H),
               Math.round(frame.width*w/W),Math.round(frame.height*h/H));
    gl.drawArrays(gl.TRIANGLES,0,3);
    gl.disable(gl.SCISSOR_TEST);
    gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,null);
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,null);
    gl.depthMask(true);gl.enable(gl.DEPTH_TEST);
    if(gl.getError()!==gl.NO_ERROR)throw Error('未能绘制剖切图');
  }
}
