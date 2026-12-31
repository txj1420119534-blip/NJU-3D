// Diffuse transport near the subject. One cosine-weighted ray reuses the
// hemisphere sample that would otherwise only test for a blocked sky.
#pragma once
#include "sun.hpp"
namespace scope {
// Project two bands of moving broken cloud onto the scene along the key.
// Use the central sun direction across the penumbra so the cover does not
// flicker as shadow samples jitter. Time is in seconds and distances in m.
inline float cover(const Daylight& day,V p){
    if(day.twilight>.96f)return 1.f;
    float h=(1154.f-p.z)/max(.106f,day.sun.z);
    V at=p+day.sun*h;
    float u=(at.x-4.75f*day.lens.time)*.0056f;
    float v=(at.y-1.85f*day.lens.time)*.0065f;
    float a=noise(u,v),b=noise(1.78f*u+.9f*v,1.83f*v-.73f*u);
    float depth=smooth((.74f*a+.26f*b-.439f)*3.212f);
    return 1.f-(1.f-day.twilight)*.371f*depth;
}
template<class Scene> inline V bounce(const Scene& t,V ambient,V p,V ray,V key,float width){
    const Daylight& day=t.sun;
    const bool interior=day.lens.indoor();
    float reach=interior?8.8f:14.2f;
    Ray q;
    if(!t.stage.trace(q,p,ray,reach,.00158f))return ambient;
    const Material& m=t.stage.material(q);
    if(m.kind==Sheet||m.kind==Pond)return ambient;
    float dist=q.distance();
    V pos=p+ray*dist;
    V n=q.plane();
    if(dot(n,ray)>.0f)n=-n;
    auto s=t.template finish<true>(q,m,pos,n,width+.008f*dist);
    V lambert=clamp(s.albedo,.015f,.845f);
    float tilt=max(0.f,dot(n,key));
    V incident=day.dome*(.491f+.301f*n.z);
    if(tilt>.002f&&day.twilight<.927f){
        V pass=visibility(t.stage,pos+n*.0026f,key,interior,608.f);
        if(luminance(pass)>.0001f)incident+=day.solar*pass*(tilt*cover(day,pos));
    }
    V irradiance=lambert*(incident+white*(m.emission*day.electric));
    float weight=.331f-.109f*smooth((dist-1.6f)/reach);
    float limit=.083f+.89f*luminance(ambient);
    float lum=luminance(irradiance);
    // Preserve the hue of bright neighbours when limiting the contribution
    // of a single hit on a small lamp.
    irradiance*=min(1.f,limit/max(1.e-6f,lum));
    return mix(ambient,irradiance,weight);
}

template<class Surface> inline void micro(const Material& m,V p,V n,float width,Surface& out){
    float u=abs(n.x)>.7f?p.y:p.x,v=abs(n.z)>.7f?p.y:p.z;
    if(m.kind==Aggregate||m.kind==Masonry){
        float sediment=noise(3.16f*u-v*.21f,v*3.12f);
        float stain=noise(18.51f*u+sediment*1.41f,v*8.89f);
        out.albedo=out.albedo*mix(V{.781f,.774f,.755f},V{1.058f,1.093f,1.104f},.53f*sediment+.47f*stain);
    }
    if(m.kind==Aggregate&&width<.055f){
        // Hand-tooled grey granite. Let the actual pits cast shadows.
        // A finer fleck with no repeated UV tile travels over the cuts.
        float grit=noise(282.f*u+41.f*v,292.f*v);
        float quartz=smooth((grit-.63f)*4.9f);
        float rise=noise(17.f*u+4.f*v,26.f*v);
        float live=1.f-smooth(width*171.f);
        out.albedo=mix(out.albedo,m.albedo,.32f)*
            (.962f+.21f*rise+.22f*(quartz-.23f)*live);
        out.normal=unit(mix(out.normal,n,.32f));
    }
    if(m.kind==Gold&&width<.056f){
        float a=noise(5.12f*u,2.9f*v),b=noise(2.67f*u,3.92f*v);
        float f=noise(31.f*u+a,21.f*v),g=noise(11.f*u,32.f*v+b);
        float hair=noise(u*77.f+v*28.f,v*291.f+f);
        float w=(1.f-smooth(width*18.1f));
        V ripple=V{a-.5f,b-.5f,f-.5f}*.082f+V{f-.5f,g-.5f,a-.5f}*.027f;
        ripple.z+=.026f*(hair-.5f)*(1.f-smooth(width*315.f));
        out.normal=unit(n+ripple*w);
        out.rough=std::clamp(out.rough+.097f*(g-.35f)*w,.174f,.565f);
        out.albedo*=1.f-.153f*w*sq(1.f-f);
    }
    if(m.kind==Leaf&&width<.073f){
        // Distinguish the red and pink petals of the lake garden from green lamina.
        bool flower=m.albedo.x>1.22f*m.albedo.y&&m.albedo.z>.07f;
        float close=1.f-smooth(width*13.7f);
        float vein=noise(p.x*31.f+p.y*25.f,p.z*52.f-p.y*28.f);
        float cell=noise(285.f*p.x+337.f*p.y+vein*1.8f,p.z*96.f+33.f*p.x);
        float rib=close*(cell-.5f)*(1.f-smooth(width*137.f));
        out.albedo*=1.f+close*(vein-.5f)*.214f+.29f*rib;
        out.normal=unit(n+V{rib,close*(vein-.5f),-rib}*(flower?.059f:.145f));
        out.rough=flower?.454f:.596f;
        if(flower)out.albedo=mix(out.albedo,m.albedo,.763f);
    }
}

// Move the pigment with the individual blade. The transverse parameter
// runs from -1 to +1. A fine dark vein and the paler ridges either side
// of it fade under the pixel cone. Tip colour comes from the original
// palette. The root tends to ivory, with yellow light from the stamens.
template<class Surface> inline bool blush(const Ray& h,const Material& m,V n,float width,Surface& s){
    if(!h.proto->petalUV)return false;
    UV param=h.texcoord();
    if(param.u< -2.5f){
        // Lotus leaf venation. u is radius, v is measured in intervals
        // between the main ribs. Shorter veins fork towards the margin.
        float u=sat(-param.u-3.f),v=param.v;
        float side=abs(v-roundf(v));
        float dist=side*(.007f+.072f*u);
        float size=.000454f+.000861f*sq(1.f-u);
        float reach=max(.0003f,width*.772f);
        float main=smooth((size-dist+reach)/(2.f*reach))*min(1.f,size/reach);
        float tissue=noise(v*3.7f,u*13.1f);
        float cell=noise(v*23.f,u*34.1f);
        float row=18.1f*u-side*(1.89f+2.1f*u)+.218f*tissue;
        float branch=abs(row-roundf(row))*.0115f;
        float secondary=smooth((.00019f-branch+reach)/(2.f*reach))*min(1.f,.00033f/reach);
        float w=1.f-smooth(width*94.f);
        float rim=smooth((u-.874f)*9.f);
        float tip=smooth((u-.986f)*73.f);
        float faded=noise(7.1f*v,u*4.47f);
        V wax=mix(V{.827f,.918f,1.286f},V{1.156f,1.f,.931f},rim*faded);
        V veined=mix(s.albedo*wax,V{.146f,.246f,.089f},.16f);
        veined*=1.f+.232f*(tissue-.5f)+.189f*w*(cell-.5f);
        float streak=main*.561f+secondary*.372f*w;
        s.albedo=mix(veined,V{.33f,.457f,.14f},streak+.208f*tip);
        s.normal=unit(n+V{cell-.5f,.5f-tissue,0.f}*(.043f*w));
        s.rough=.387f+.218f*tissue;
        return true;
    }
    if(param.u>=-1.001f&&param.u<-.06f){
        // In Viola the dark lines radiate from the throat. Close to the
        // centre the petals turn almost black before the yellow eye.
        float u=sat((param.u+1.f)/.875f);
        float v=param.v;
        float magnify=1.f-smooth(width*132.f);
        float distance=sqrtf(sq(u)+sq(.41f*v));
        float span=atan2f(v*.618f,.124f+u);
        float paper=noise(11.f*u,3.f*v+.314f*span);
        float radial=.5f+.5f*cosf(span*27.7f+1.741f*paper);
        float line=radial*radial*radial*(1.f-smooth((distance-.21f)*2.9f))*magnify;
        float blot=smooth((distance-.191f+.109f*(.5f-paper))*5.3f);
        float rim=smooth((distance-.816f)*5.6f);
        V colour=m.albedo*V{1.144f,1.253f,.817f}*(.87f+.284f*paper);
        colour=mix(colour,V{.017f,.005f,.048f},sat(.774f*(1.f-blot)+.819f*line));
        s.albedo=mix(colour,V{.383f,.341f,.776f},.232f*rim);
        s.normal=unit(n+V{paper-.5f,.5f-radial,.314f*line}*(.041f*magnify));
        s.rough=.613f;
        return true;
    }
    if(param.u<-.001f)return false;
    float u=sat(param.u),v=param.v;
    float edge=abs(v);
    float seed=rand01(h.instance*76831u);
    float junction=noise(4.32f*v+seed,3.1f*u);
    float along=v*(.82f+.199f*sinf(3.42f*u));
    float line=along+.12f*v*(junction-.5f);
    float vein=noise(39.f*line+seed,2.7f*u);
    float fibril=noise(99.f*line,5.f*u);
    float fine=1.f-smooth(width*1154.f);
    float detail=1.f-smooth(width*354.f);
    float blush=smooth((u-.16f)*1.16f);
    float tip=sq(sq(u))+.288f*edge*edge;
    float rib=.396f*(vein-.5f)*detail+.097f*(fibril-.5f)*fine;
    float streak=smooth((vein-.74f)*5.2f)*detail;
    V base=mix(V{.871f,.642f,.192f},V{1.f,.904f,.836f},smooth(u*3.8f));
    V pink=mix(base,V{.998f,.561f,.605f},blush);
    float t=sat(.113f*blush+.808f*tip+blush*(.347f*rib+.177f*streak));
    s.albedo=mix(pink,m.albedo,t)*(.688f+.312f*smooth(u*1.68f)+.212f*rib+.134f*(junction-.5f));
    V tangent=unit(cross(n,abs(n.z)>.977f?V{0,1,0}:V{0,0,1}));
    s.normal=unit(n+tangent*(rib*.132f));
    s.rough=.399f+.136f*vein;
    return true;
}
} // namespace scope
