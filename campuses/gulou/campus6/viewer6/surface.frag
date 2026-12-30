#version 300 es
precision highp float;
precision highp sampler2DShadow;
#ifdef DEPTH
void main(){}
#else
uniform vec3 uEye,uSun,uSunColour,uAmbient;
uniform mat4 uWide,uDetail;
uniform sampler2DShadow uA,uB;
uniform float uLocal,uTime,uMist;
#ifdef PROJECTION
uniform mat4 uProjection;
uniform highp sampler2D uProjector;
uniform vec2 uSlides;
#endif
uniform int uSelection;
in vec3 pos;
flat in vec4 swatch;
flat in vec4 attrib;
layout(location=0) out vec4 colour;
float sat(float x){return clamp(x,0.,1.);}
float rand2(vec2 p){
  vec3 a=fract(p.xyx*vec3(.1031,.103,.0973));
  a+=dot(a,a.yzx+33.33);
  return fract((a.x+a.y)*a.z);
}
float cloud(vec2 p){
  vec2 x=floor(p),s=fract(p);
  s=s*s*(3.-2.*s);
  return mix(mix(rand2(x),rand2(x+vec2(1,0)),s.x),
             mix(rand2(x+vec2(0,1)),rand2(x+vec2(1,1)),s.x),s.y);
}
#ifdef PROJECTION
float lightVolume(vec3 eye,vec3 point){
  vec3 start=(uProjection*vec4(eye,1.)).xyz;
  vec3 ray=point-start;
  float enter=0.,leave=1.;
  for(int i=0;i<6;i++){
    int j=i/2;
    float signum=i%2==0?-1.:1.;
    float level=j==2?(i==4?1.:0.):.4775*start.z;
    float velocity=j==2?0.:.4775*ray.z;
    float l=level+signum*start[j];
    float v=velocity+signum*ray[j];
    if(abs(v)<1.e-6&&l<0.)return 0.;
    if(v>1.e-6)enter=max(enter,-l/v);
    if(v< -1.e-6)leave=min(leave,-l/v);
  }
  if(enter>=leave)return 0.;
  float focus=clamp(start.z+.5*(enter+leave)*ray.z,0.,1.);
  return (leave-enter)*.0026/(.046+focus*focus);
}
#endif
float shade(vec3 p,vec3 n,float cosine){
  float slope=1.-abs(cosine);
  vec3 a=(uWide*vec4(p+n*(.21+.35*slope)+uSun*.24,1.)).xyz;
  if(max(abs(a.x),abs(a.y))>1.)return 1.;
  float l=texture(uA,.5+.5*a);
  if(uLocal<.5)return l;
  vec3 b=(uDetail*vec4(p+n*(.035+.06*slope)+uSun*.033,1.)).xyz;
  float f=smoothstep(.79,.996,max(abs(b.x),abs(b.y)));
  if(f>.999)return l;
  vec3 c=.5+.5*b;
  vec2 d=vec2(.00037,.00017);
  float val=.25*(texture(uB,c+vec3(d,0))+texture(uB,c-vec3(d,0))
      +texture(uB,c+vec3(d.y,-d.x,0))+texture(uB,c+vec3(-d.y,d.x,0)));
  return mix(val,l,f);
}
void main(){
  vec3 view=uEye-pos;
  float r=length(view);
  view/=max(r,.001);
  vec3 dp=cross(dFdx(pos),dFdy(pos));
  vec3 n=dp*inversesqrt(max(dot(dp,dp),1.e-25));
  if(dot(n,view)<0.)n=-n;
  int material=int(swatch.w+.5),type=int(attrib.y+.5);
  vec3 base=swatch.rgb;
  bool green=material==1||material==18||(type==2&&material!=17&&material!=22);
  bool glass=material==19 || material==2 || material==27;
  bool lawn=material==5;
  bool dirt=material==13||material==11||material==10;
  bool brick=material==3||material==9||material==12||material==24;
  bool skyTown=type==5;
  float front=dot(n,uSun);
  float light=shade(pos,n,front);
  vec2 uv=abs(n.z)>.59?pos.xy:vec2(abs(n.x)>.707?pos.y:pos.x,pos.z);
  // The material is fixed in metres, even during the longest forward walk.
  float near=1.-smoothstep(49.,198.,r);
  float lift=(.29+.71*sat(.5*n.z+.5));
  float refl=pow(1.-sat(dot(view,n)),4.);
  if(green){
    float bloom=.52*cloud(pos.xy*2.8+pos.z*.95)+.48*cloud(uv*14.);
    float variation=cloud(pos.xz*1.12+pos.y*.817);
    base*=.7+.43*variation+.27*bloom;
    base*=mix(vec3(.83,.96,.95),vec3(1.16,.98,.74),attrib.w);
    if(type==2&&r<98.){
      // Open small gaps in the three-dimensional fitted crown only.
      if(bloom<.51*near&&variation<.65)discard;
      lift=.77+.15*n.z;
    }
    if(type==3){
      base*=.945+.185*cloud(uv*41.);
      lift=.606+.177*n.z;
    }
  }else if(material==17||material==22){
    vec2 bark=vec2(uv.x*7.,uv.y*1.65);
    float crack=cloud(bark)*.62+cloud(bark*3.9)*.38;
    base*=mix(.884,1.04,cloud(pos.xz*1.91));
    if(material==22){
      float peel=cloud(uv*1.76)+.44*cloud(uv*4.9)+.15*cloud(uv*16.);
      base=mix(base,base*vec3(.612,.536,.414),.84*smoothstep(.837,.847,peel));
    }
    base*=.697+.47*crack;
  }else if(lawn||dirt){
    float variation=.67*cloud(uv*.414)+.33*cloud(uv*1.784);
    base*=.805+.385*variation;
    if(near>.001)base*=1.+near*.23*(cloud(uv*35.)-.5);
    if(lawn)base*=vec3(.94,1.,.81);
  }else if(near>.001&&brick){
    float row=floor(uv.y*11.4);
    vec2 panel=vec2(uv.x*3.77+mod(row,2.)*.5,uv.y*11.4);
    vec2 edge=min(fract(panel),1.-fract(panel));
    float seam=1.-smoothstep(.01,.057,min(edge.x*2.,edge.y));
    float clarity=near*(1.-smoothstep(.18,.62,length(fwidth(panel))));
    base=mix(base,base*(.86+.28*rand2(floor(panel)))+.048*seam,clarity);
  }
  float k=green?.12+.88*sat(front):sat(front);
  vec3 sun=uSunColour*light;
  vec3 rgb=base*(uAmbient*(.38+lift*.42)+sun*(1.27*k));
  if(green){
    rgb+=base*vec3(1.22,.92,.49)*light*(.19+.44*sat(-front));
    rgb+=vec3(.082,.055,.02)*refl*light;
  }else if(material==45){
    float h=sat(reflect(-view,n).z*.87+.26);
    rgb=mix(vec3(.021,.029,.028),vec3(.169,.217,.243),h)+.038*refl;
  }else if(material==46){
    float u=dot(pos.xy-vec2(60.890148,-38.863121),vec2(.145076215,-.989420474));
    rgb=mix(vec3(.143,.019,.027),vec3(.037,.012,.092),smoothstep(-1.,1.,u))+.026*rgb;
  }else if(material==48||material==49){
    rgb=.654*base+.167*rgb;
  }else if(glass){
    float h=sat(reflect(-view,n).z*.87+.26);
    vec3 panes=mix(vec3(.042,.063,.055),vec3(.52,.694,.78),h);
    rgb=mix(rgb,panes,.25+.54*refl)+sun*pow(sat(dot(reflect(-view,n),uSun)),140.)*1.9;
  }else if(material==8){
    rgb+=base*1.46;
  }else if(material==13){
    float wet=smoothstep(.46,.75,cloud(uv*.184)+.11*cloud(uv*3.2));
    rgb+=vec3(.087,.14,.196)*wet*(.28+.88*refl)*(.518+.32*light);
  }else if(material==6||material==15||material==25){
    rgb+=vec3(.23,.217,.177)*refl+.53*sun*pow(sat(dot(reflect(-view,n),uSun)),47.);
  }
  if(skyTown){
    float gray=dot(rgb,vec3(.25,.65,.1));
    rgb=mix(rgb,vec3(gray),.35)*vec3(.87,.944,1.);
  }
#ifdef PROJECTION
  if(uSlides.x>0.){
    vec3 space=(uProjection*vec4(pos,1.)).xyz;
    float on=smoothstep(0.,1.,uSlides.x);
    if(type==4){
      vec2 at=vec2(space.x,-space.y)/.955+.5;
      float edge=1.-smoothstep(.495,.5,max(abs(at.x-.5),abs(at.y-.5)));
      vec2 a=clamp(at,.002,.998)*vec2(1.,.5);
      vec3 first=texture(uProjector,a).rgb;
      vec3 second=texture(uProjector,a+vec2(0.,.5)).rgb;
      vec3 printLight=mix(first*first,second*second,smoothstep(0.,1.,uSlides.y));
      rgb=mix(rgb,.036*rgb+1.11*edge*printLight*(1.-.54*dot(space.xy,space.xy)),on);
    }else if(type==7){
      rgb*=mix(vec3(1.),vec3(.503,.463,.488),on);
    }
    rgb+=vec3(1.,.84,.61)*(on*r*lightVolume(uEye,space));
  }
#endif
  float a=1.-exp(-uMist*max(0.,r-.54*max(0.,uEye.z-pos.z))*(skyTown?.00134:.00072));
  vec3 air=mix(vec3(.69,.75,.79),vec3(.92,.72,.49),.5*sat(uTime-1.));
  rgb=mix(rgb,air,a);
  if(int(attrib.x+.5)==uSelection)rgb=rgb*1.067+vec3(.067,.043,.02)*refl;
  // Square root encoding keeps the toe stable at 8 bits before grading.
  vec3 val=rgb/(.91+rgb);
  colour=vec4(sqrt(max(vec3(0.),val)),attrib.x/255.);
}
#endif
