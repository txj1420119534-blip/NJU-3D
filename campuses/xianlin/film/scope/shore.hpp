// Close-range rain photography on the lotus pond.
#pragma once
#include "sun.hpp"

namespace scope::shore {
// The capillary length of water is about 2.7 mm. Estimate the contact
// slope from a local tangent plane on the moving stalk. A narrow search
// on either side of the glint is enough at these camera angles. Leave
// the mesh and shoreline in place: this is a normal perturbation only.
inline V meniscus(const Stage& stage,V p,V d,V n,float close,float width){
    float gain=close*(1.f-smooth((width-.0017f)/.0036f));
    if(gain<=0.f)return n;
    V axis=unit(V{d.x,d.y,0});
    if(dot(axis,axis)<.5f)return n;
    V origin=p+V{0,0,.0011f};
    for(float sign:{1.f,-1.f}){
        V tangent=axis*sign;
        Ray s;
        if(stage.trace(s,origin,tangent,.014f,.000092f)&&s.proto->petalUV&&
                abs(s.texcoord().u+2.f)<.001f&&stage.material(s).kind==Leaf){
            V side=s.normal();
            if(abs(side.z)>.56f)continue;
            side.z=0.f;
            side=unit(side);
            if(dot(tangent,side)>0.f)side=-side;
            float a=-dot(tangent,side);
            float offset=s.distance();
            float slope=.139f*expf(-a*offset/.0027f);
            float weight=smooth(a*2.f)*(1.f-smooth((offset-.007f)/.007f));
            return unit(n-side*(gain*slope*weight));
        }
    }
    return n;
}

inline float shelter(const Stage &stage,V p,V key,float mirror){
    // Trace a finite solar disc. A contact in the mirror path also cuts
    // the unresolved sparkle: otherwise a stem clips at the water line.
    Ray ray;
    float transmission=1.f;
    if(stage.trace(ray,p+V{0,0,.00047f},key,2.65f,.00018f)&&stage.material(ray).kind!=Pond){
        float soft=smooth((ray.distance()-1.73f)/.92f);
        transmission=mix(stage.material(ray).kind==Leaf?.063f:.014f,1.f,soft);
    }
    return transmission*mix(.006f,1.f,smooth((mirror-.029f)/.355f));
}

inline V below(const Stage &stage,V p,V d,V n,V body,float close){
    // Snell refraction into turbid water. Keep the original surface
    // intersection and use the animated, fully submerged geometry.
    constexpr float eta=1.f/1.333f;
    float c=sat(-dot(d,n));
    V through=unit(d*eta+n*(eta*c-sqrtf(1.f-eta*eta*(1.f-c*c))));
    if(through.z>=0.f)return body;
    Ray ray;
    if(!stage.trace(ray,p-V{0,0,.00045f},through,.356f,.00016f)||!ray.proto->petalUV)
        return body;
    float metres=ray.distance();
    float k=close*expf(-metres*13.f)*(1.f-smooth((metres-.24f)/.116f));
    V stem=body*V{.431f,.302f,.136f};
    return mix(body,stem,k);
}
}
