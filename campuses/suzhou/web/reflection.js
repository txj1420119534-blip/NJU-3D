// At most one clipped pass for nearby water or a polished floor. Reuse
// the actual mesh, light and camera across the selected horizontal plane.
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

function floorBelow(view,floors){
  const [x,y,h]=view.e;
  for(const [z,tri] of floors){   // descending height, including the zero plane
    if(h-z<.063)continue;
    if(h-z>5.3)break;
    for(const [a,b,c,d,e,f] of tri){
      if((c-a)*(y-b)-(d-b)*(x-a)<-.00001)continue;
      if((e-c)*(y-d)-(f-d)*(x-c)<-.00001)continue;
      if((a-e)*(y-f)-(b-f)*(x-e)>=-.00001)return z;
    }
  }
  return null;
}

class PlanarMirror{
  constructor(gl,planes,soft,floors){
    this.planes=planes;
    this.floors=floors;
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
    const floor=floorBelow(view,this.floors);
    if(floor!==null)return {z:floor,kind:19};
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
    return plane===null?null:{z:plane,kind:9};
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
uniform bool mirrorPass;
uniform int receiver;
uniform vec2 viewport;
uniform float waterHeight;
vec3 waterColour(vec3 point,vec3 eye,vec3 c){
  if(receiver!=9 || abs(point.z-waterHeight)>.012)return c;
  vec2 uv=gl_FragCoord.xy/viewport;
  float bend=waterHeight>0.? .00071:.0039;
  uv+=vec2(sin(point.y*15.+point.x*3.),cos(point.x*9.3+point.y*7.4))*bend;
  vec3 world=texture(mirrorTexture,uv).rgb;
  float cosTheta=clamp(normalize(eye-point).z,0.,1.);
  float f=.27+.62*pow(1.-cosTheta,2.);
  return mix(c,world*vec3(.87,.935,.98),f);
}
vec3 terrazzoColour(vec3 point,vec3 eye,vec3 c){
  if(receiver!=19 || abs(point.z-waterHeight)>.004)return c;
  vec2 uv=gl_FragCoord.xy/viewport;
  vec2 du=1.25/vec2(textureSize(mirrorTexture,0));
  vec3 world=texture(mirrorTexture,uv).rgb*.4;
  world+=.15*(texture(mirrorTexture,uv+du).rgb+texture(mirrorTexture,uv-du).rgb
              +texture(mirrorTexture,uv+vec2(du.x,-du.y)).rgb
              +texture(mirrorTexture,uv+vec2(-du.x,du.y)).rgb);
  float g=1.-clamp(normalize(eye-point).z,0.,1.);
  return mix(c,world,.079+.44*g*g*g);
}`;
