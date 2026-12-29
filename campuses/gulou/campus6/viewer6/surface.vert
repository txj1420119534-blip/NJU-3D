#version 300 es
precision highp float;
layout(location=0) in vec4 encoded;
layout(location=1) in vec4 east;
layout(location=2) in vec4 north;
layout(location=3) in vec4 altitude;
layout(location=4) in vec4 meta;
#ifdef DEPTH
uniform mat4 uLight;
#else
uniform highp sampler2D uPalette;
uniform vec3 uEye,uRight,uUp,uDir;
uniform vec4 uLens;
out vec3 pos;
flat out vec4 swatch;
flat out vec4 attrib;
#endif
void main(){
  vec4 a=vec4(encoded.xyz,1.);
  vec3 p=vec3(dot(east,a),dot(north,a),dot(altitude,a));
#ifdef DEPTH
  gl_Position=uLight*vec4(p,1.);
#else
  vec3 offset=p-uEye;
  float t=dot(offset,uDir);
  gl_Position=vec4(dot(offset,uRight)*uLens.x,dot(offset,uUp)*uLens.y,t*uLens.z+uLens.w,t);
  // Retain coplanar road strips against the less precise distant ground.
  gl_Position.z-=meta.z*t*1.4e-6;
  pos=p;
  swatch=texelFetch(uPalette,ivec2(int(encoded.w+.5),0),0);
  attrib=meta;
#endif
}
