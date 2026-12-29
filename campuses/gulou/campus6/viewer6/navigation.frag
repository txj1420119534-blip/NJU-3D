#version 300 es
// The software renderer uses a short lighting path while the mouse is down.
// Material detail and local shadows return at rest.
precision highp float;
precision highp sampler2DShadow;
uniform vec3 uEye,uSun,uSunColour,uAmbient;
uniform mat4 uWide;
uniform sampler2DShadow uA;
uniform float uTime,uMist;
uniform int uSelection;
in vec3 pos;
flat in vec4 swatch;
flat in vec4 attrib;
layout(location=0) out vec4 colour;
void main(){
    vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
    vec3 a=(uWide*vec4(pos+.38*n+uSun*.34,1.)).xyz;
    float brightness=max(abs(a.x),abs(a.y))<1.?texture(uA,.5+.5*a):1.;
    vec3 sky=uAmbient*(.605+.19*n.z);
    vec3 c=swatch.rgb*(sky+uSunColour*brightness*1.225*max(.0,dot(n,uSun)));
    int mat=int(swatch.w+.5);
    if(mat==8)c+=swatch.rgb*1.32;
    if(mat==19||mat==2||mat==27)c=mix(c,vec3(.135,.211,.274),.42);
    if(int(attrib.x+.5)==uSelection)c*=1.067;
    float air=1.-exp(-uMist*.00077*length(uEye-pos));
    c=mix(c,mix(vec3(.69,.75,.79),vec3(.92,.72,.49),.5*clamp(uTime-1.,0.,1.)),air);
    colour=vec4(sqrt(max(vec3(0.),c/(.91+c))),attrib.x/255.);
}
