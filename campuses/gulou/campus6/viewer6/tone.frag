#version 300 es
precision highp float;
in vec2 uv;
uniform highp sampler2D uScene,uDepth;
uniform vec4 uLens;
uniform vec3 uRight,uUp,uDir,uSun,uSunColour;
uniform vec2 uInverse;
uniform float uTime,uGain,uQuality;
layout(location=0) out vec4 colour;
float zLinear(float d){return -uLens.w/(uLens.z+1.-2.*d);}
float luma(vec3 a){return dot(a,vec3(.25,.646,.104));}
float hash(vec2 p){
  vec3 q=fract(vec3(p.xyx)*vec3(.1011,.182,.1421));
  q+=dot(q,q.yzx+17.5);
  return fract((q.x+q.z)*q.y);
}
float skyNoise(vec2 p){
  vec2 x=floor(p),q=fract(p);
  q=q*q*(3.-2.*q);
  return mix(mix(hash(x),hash(x+vec2(1,0)),q.x),
             mix(hash(x+vec2(0,1)),hash(x+vec2(1,1)),q.x),q.y);
}
vec3 sky(vec3 d){
  float k=pow(max(.0,d.z),.57);
  vec3 blue=mix(vec3(.921,.901,.846),vec3(.266,.559,.777),k);
  vec3 gold=mix(vec3(1.02,.72,.435),vec3(.246,.422,.645),k);
  vec3 c=mix(blue,gold,clamp(uTime-1.,0.,1.));
  float a=max(dot(uSun,d),0.);
  c+=uSunColour*(.15*pow(a,11.)+.21*pow(a,320.)+.83*pow(a,5450.));
  if(d.z>.01){
    vec2 x=vec2(1.68,2.03)*d.xy/(.14+d.z);
    float wind=.565*skyNoise(x)+.296*skyNoise(x*3.2)+.14*skyNoise(x*7.);
    c=mix(c,vec3(.994,.965,.912),.58*smoothstep(.555,.783,wind)*smoothstep(.02,.26,d.z));
  }
  return c;
}
void main(){
  vec2 p=2.*uv-1.;
  vec3 d=normalize(uDir+uRight*p.x/uLens.x+uUp*p.y/uLens.y);
  float z=texture(uDepth,uv).x;
  vec3 c;
  if(z>=1.){
    c=sky(d);
  }else{
    float r=zLinear(z);
    c=texture(uScene,uv).rgb;
    vec3 left=texture(uScene,uv-vec2(uInverse.x,0)).rgb;
    vec3 right=texture(uScene,uv+vec2(uInverse.x,0)).rgb;
    vec3 up=texture(uScene,uv+vec2(0,uInverse.y)).rgb;
    vec3 down=texture(uScene,uv-vec2(0,uInverse.y)).rgb;
    float ao=0.;
    if(uQuality>.5&&r<1100.){
      // Symmetric pairs reject the slope of the ground and the roof.
      float offset=hash(gl_FragCoord.xy)*1.570796;
      float sc=min(.42+.011*r,4.75);
      float reach=clamp( .63*sc*uLens.y/(r*uInverse.y),3.,17.);
      for(int j=0;j<5;j++){
        float theta=float(j)*1.911+offset;
        vec2 shift=uInverse*(.36+.15*float(j))*reach*vec2(cos(theta),sin(theta));
        float a=(r-zLinear(texture(uDepth,uv+shift).r))/sc;
        float b=(r-zLinear(texture(uDepth,uv-shift).r))/sc;
        float t=clamp(1.29*(clamp(a,-1.,1.)+clamp(b,-1.,1.))-.023,0.,1.);
        ao+=t*(1.-smoothstep(1.55,3.41,max(abs(a),abs(b))));
      }
    }
    vec3 mean=(left+right+up+down)*.25;
    float contrast=length(left-right)+length(up-down);
    c=mix(c,mean,clamp(.29*contrast,0.,.29));
    c*=1.-.038*ao;
    c=c*(1.185-.11*c)*uGain;
    c=mix(vec3(luma(c)),c,1.071);
    c=(c-.39)*1.092+.392;
    c+=vec3(.006,.016,.021)*(1.-smoothstep(.04,.32,luma(c)));
  }
  c*=1.-.066*dot(p,p);
  c+=(hash(gl_FragCoord.xy)-.5)/211.;
  colour=vec4(c,1.);
}
