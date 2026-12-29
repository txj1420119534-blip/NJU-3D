// One extra, clipped pass for nearby reflective water. Reuse the same mesh,
// light and camera with the z coordinate reflected about the water plane.
function reflectedBasis(view,z){
  const flip=p=>[p[0],p[1],-p[2]];
  const mat=view.mat.slice();
  for(let j=0;j<4;j++){
    mat[12+j]+=2*z*mat[8+j];
    mat[8+j]*=-1;
  }
  return {...view,mat,e:[view.e[0],view.e[1],2*z-view.e[2]],
          f:flip(view.f),u:flip(view.u),r:flip(view.r)};
}

class WaterMirror{
  constructor(gl,planes,soft){
    this.planes=planes;
    this.width=0;this.height=0;this.soft=soft;
    this.enabled=true;
    this.texture=gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D,this.texture);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    this.depth=gl.createRenderbuffer();
    this.fb=gl.createFramebuffer();
    this.last=null;
  }
  choose(view){
    if(!this.enabled||view.ortho||view.e[2]>47||view.f[2]>.78)return null;
    let best=Infinity,plane=null;
    for(const [z,outline] of this.planes){
      if(view.e[2]<z+.063)continue;
      const max=z>0?64:94;
      for(const [x,y] of outline){
        const u=x-view.e[0],v=y-view.e[1];
        if(Math.abs(u)>max||Math.abs(v)>max)continue;
        const d=[u,v,z-view.e[2]],t=V.dot(d,view.f);
        if(t<-.75||t>max)continue;
        if(Math.abs(V.dot(view.r,d))>t*view.sx*(1+Math.abs(view.ox))+5)continue;
        if(Math.abs(V.dot(view.u,d))>t*view.sy*(1+Math.abs(view.oy))+6)continue;
        const dsq=V.dot(d,d);
        if(dsq<best){best=dsq;plane=z;}
      }
    }
    return plane;
  }
  begin(gl,w,h){
    // Fixed pixel budget. A scale change while walking must not continually
    // reallocate the colour and depth surfaces.
    const factor=Math.min(1,(this.soft?480:1280)/Math.max(w,h));
    w=Math.max(1,Math.round(w*factor));h=Math.max(1,Math.round(h*factor));
    gl.bindFramebuffer(gl.FRAMEBUFFER,this.fb);
    if(this.width!==w||this.height!==h){
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D,this.texture);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,this.texture,0);
      gl.bindRenderbuffer(gl.RENDERBUFFER,this.depth);
      gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,this.depth);
      gl.bindRenderbuffer(gl.RENDERBUFFER,null);
      if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE){
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        this.enabled=false;
        return false;
      }
      this.width=w;this.height=h;
    }
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D,null);
    return true;
  }
}

const mirrorShader=`
uniform sampler2D mirrorTexture;
uniform bool mirrorPass,reflectWater;
uniform vec2 viewport;
uniform float waterHeight;
vec3 waterColour(vec3 point,vec3 eye,vec3 c){
  if(!reflectWater || abs(point.z-waterHeight)>.012)return c;
  vec2 uv=gl_FragCoord.xy/viewport;
  float bend=waterHeight>0.? .00071:.0039;
  uv+=vec2(sin(point.y*15.+point.x*3.),cos(point.x*9.3+point.y*7.4))*bend;
  vec3 world=texture(mirrorTexture,uv).rgb;
  float cosTheta=clamp(normalize(eye-point).z,0.,1.);
  float f=.27+.62*pow(1.-cosTheta,2.);
  return mix(c,world*vec3(.87,.935,.98),f);
}`;
