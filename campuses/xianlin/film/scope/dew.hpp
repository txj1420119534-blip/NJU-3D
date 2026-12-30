// Hydrophobic droplets share their host's motion keys, mesh and material index.
// UV.x is shifted by -12 on the bead, and UV.y stores its local radius.
#pragma once
#include "sun.hpp"

namespace scope {
// Trace the entrance and exit in the deformed geometry. The ray can also
// strike the underlying leaf before reaching the second water interface.
// One internal bounce at most. Shade the actual backlit petal at the exit.
template<class Transport>
inline V dew(const Transport& t,const Ray& h,V p,V d,V n,V key,float width,u32 seed){
    float mu=sat(-dot(d,n));
    float fresnel=.02037f+.97963f*power5(1.f-mu);
    float radius=h.texcoord().v*length(h.ref->mat.row(0));
    constexpr float eta=1.f/1.333f;
    V q=unit(d*eta+n*(eta*mu-std::sqrt(1.f-eta*eta*(1.f-mu*mu))));
    V back=t.sun.dome*.263f;
    // The 1.84 mm bias used on distant reflections can jump through
    // the substrate here. Resolve near hits first in micrometre steps.
    auto underlying=[&](const Ray& ray,V point,V direction){
        V axis=ray.normal(),face=ray.plane();
        if(dot(axis,direction)>0.f)axis=-axis;
        if(dot(face,direction)>0.f)face=-face;
        V c=t.evaluate(ray,t.stage.material(ray),point,direction,axis,face,
                       width/t.footprint,key,seed);
        float caustic=smooth(2.57f*sat(dot(-n,key)+.41f));
        return c*(.746f+.547f*caustic);
    };
    auto outside=[&](V start,V v,float blur){
        Ray close;
        if(t.stage.trace(close,start,v,.042f,.000021f)&&!bead(close)&&
                t.stage.material(close).kind==Leaf){
            return underlying(close,start+v*close.distance(),v);
        }
        return t.reflection(start,v,blur,width);
    };
    V pos=p;
    for(int j=0;j<2;j++){
        Ray inner;
        if(!t.stage.trace(inner,pos,q,3.41f*radius,.000021f)){
            back=outside(pos+q*.000029f,q,.033f);
            break;
        }
        pos+=q*inner.distance();
        V other=inner.normal();
        if(!bead(inner)){
            back=underlying(inner,pos,q);
            break;
        }
        float angle=sat(dot(q,other));
        float k=1.f-(1.f-angle*angle)/(eta*eta);
        if(k>=0.f){
            V out=unit(q*(1.f/eta)+other*(sqrtf(k)-angle/eta));
            back=outside(pos+out*.000031f,out,.016f);
            break;
        }
        q=reflect(q,other);
    }
    V r=reflect(d,n);
    V sky=outside(p+n*.000032f,r,.029f);
    float gloss=powf(sat(dot(r,key)),144.f);
    V colour=mix(back*V{.93f,.977f,.991f},sky,fresnel);
    if(gloss>.002f&&!t.stage.occluded(p+n*.000128f,key,870.f)){
        colour+=t.sun.solar*(2.32f*gloss);
    }
    return colour;
}
} // namespace scope
