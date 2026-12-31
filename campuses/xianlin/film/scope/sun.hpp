// Optional photography for the short. Keep the normal traversal on its
// original illumination. All functions below operate in linear light.
#pragma once
#include "../light.hpp"

namespace scope {
inline bool damp(const Frame& f){return (f.flags&524288u)!=0;}

inline bool window(const Frame& f){return (f.flags&1048576u)!=0;}

// A daylight negative needs a cooler fill than the reflected key. Keep
// changes continuous through sunset and return the lamps to tungsten at dusk.
inline void set_light(Daylight& d){
    const float low=1.f-smooth((d.lens.elevation*180/pi-7.f)/26.f);
    const float blue=d.twilight;
    const float sky=1.f-blue;
    d.solar=d.solar*mix(V{1.26f,1.225f,1.205f},V{1.808f,1.443f,1.167f},low*sky);
    d.dome=d.dome*mix(V{.631f,.722f,.832f},V{.586f,.878f,.998f},blue);
    d.gain*=mix(.8f,1.02f,blue);
    d.air=d.air*mix(V{.82f,.878f,.96f},V{.663f,.784f,1.04f},blue);
    d.disc=mix(.00593f,.0102f,low);
    d.depth*=.93f;
    if(d.lens.skyModel()==1u){
        // At low solar altitudes, put more of the exposure into
        // scattered sky light. Do not clip the faces in direct light.
        const float grazing=1.f-smooth((d.lens.elevation*180/pi-9.f)/19.f);
        d.air=mix(V{.255f,.501f,.889f},V{.203f,.415f,.887f},grazing);
        V key=mix(V{1.387f,1.192f,1.317f},V{.918f,.839f,.916f},grazing);
        d.solar=d.solar*key;
        d.dome=mix(V{.323f,.34f,.433f},V{.973f,1.025f,1.191f},grazing);
        d.depth*=1.44f;
    }else if(d.lens.skyModel()==2u){
        d.air={1.31f,1.43f,1.742f};
        d.solar={.22f,.199f,.216f};
        d.dome={.917f,.902f,.953f};
        d.disc=.116f;
    }
    if(d.lens.indoor()){
        // Two different practical-light setups. In the foyer the main
        // source is high sunshine through the mullions. Inside the stacks
        // the illuminated book fronts depend on warmer local fill.
        if(window(d.lens)){
            d.solar=d.solar*V{1.397f,1.294f,1.243f};
            d.dome=d.dome*V{.832f,.945f,1.f};
            d.electric*=.184f;
            d.disc=.00482f;
        }else{
            d.electric*=1.139f;
            d.dome=d.dome*V{1.216f,1.014f,.946f};
        }
    }
    d.electric*=.982f+blue*.245f;
}

// Winter vegetation proof. Keep shadowing and UV grain. The meadow and
// short grass share the broad colour field. Higher shrubs retain green.
// Foliage is anchored to the resting mesh, including its reflection.
template<class Surface> inline void senescence(const Ray& h,const Material& m,V p,Surface& s){
    if(m.kind==Meadow||(m.kind==Leaf&&h.proto->motion==2&&!h.proto->petalUV)){
        float clump=noise(p.x*.863f,p.y*.654f);
        float ground=.44f*clump+.36f*noise(.42f*p.x,.29f*p.y)+.2f*noise(p.x*5.34f,p.y*3.27f);
        float frost=smooth((ground-.173f)*1.96f);
        float luma=luminance(s.albedo);
        V straw=mix(V{.402f,.511f,.079f},V{.956f,.911f,.251f},frost);
        float tint=.64f+.29f*smooth(ground);
        s.albedo=mix(s.albedo,straw*min(1.f,.497f+.956f*sqrtf(luma)),tint);
        s.rough=mix(s.rough,.821f,tint);
    }else if(m.kind==Leaf&&h.proto->motion==1){
        float age=rand01(h.instance*881u);
        float dapple=noise(.576f*p.x+.391f*p.y,p.z*.862f);
        float loss=smooth((.53f*dapple+.47f*age-.365f)*2.03f);
        V hue=mix(V{.59f,.625f,.91f},V{1.547f,.534f,.749f},loss);
        s.albedo=clamp(mix(s.albedo,white*luminance(s.albedo),.47f)*hue,0.f,.99f);
    }
}

inline bool bead(const Ray& h){return h.proto->petalUV&&h.texcoord().u<-10.f;}

// Evaluate the sunlight on the far side of shallow glazing. The floor
// source can be metres behind the outer wall, including double panes.
// A leaf is a partial occluder. A solid frame or opaque wall still stops light.
inline V visibility(const Stage& stage,V p,V toward,bool transmission,float length){
    if(!transmission)return stage.occluded(p,toward,length)?V{}:white;
    V light=white;
    Ray q;
    for(int i=0;i<10&&length>.002f;i++){
        if(!stage.trace(q,p,toward,length,.00133f))return light;
        const Material& m=stage.material(q);
        if(m.kind==Sheet){
            float c=abs(dot(q.plane(),toward));
            float f=.041f+.959f*power5(1.f-sat(c));
            light=light*V{.982f,.998f,.993f}*(sqrtf(sat(m.transmission))*(1.f-f));
        }else if(bead(q)){
            // Ignore caustic redistribution on this shadow ray, but let
            // the key through the bead instead of absorbing it as a leaf.
            float mu=sat(abs(dot(q.normal(),toward)));
            light*=.97963f*(1.f-power5(1.f-mu));
        }else if(m.kind==Leaf){
            // Transmission through the neighbour of a backlit petal
            // follows the pigment at the occluding surface.
            if(q.proto->petalUV&&q.texcoord().u>=-.001f)
                light=light*mix(V{.476f,.219f,.283f},V{.39f,.121f,.203f},sat(q.texcoord().u));
            else light=light*V{.157f,.24f,.087f};
        }else return {};
        if(luminance(light)<.005f)return {};
        p+=toward*q.distance();
        length-=q.distance();
    }
    return length<.002f?light:V{};
}
inline V foliage(V direct,V ambient,V alb,V key,V d,V n,float slope,float rough){
    // Thin lamina. A root-to-tip change in pigment is already in the mesh.
    // Preserve the outline against the sun without lighting the whole tree.
    float back=max(0.f,-slope);
    float alignment=sq(sat(dot(key,d)));
    float edge=sq(1.f-sat(-dot(n,d)));
    float forward=back*(.28f+.84f*sq(alignment));
    V green=mix(V{.907f,1.01f,.79f},V{1.546f,1.451f,.701f},back);
    bool flower=alb.x>1.22f*alb.y&&alb.z>.07f;
    if(flower)green=mix(V{1.f,.951f,1.f},V{1.69f,1.22f,1.493f},back);
    V pigment=alb*green;
    V scatter=pigment*direct*(.942f+forward);
    float spec=powf(sat(dot(n,unit(key-d))),18.f+24.f*(1.f-rough));
    return ambient*(alb*.948f+white*(.027f*edge))+scatter+direct*(spec*.085f+edge*.011f);
}

inline float dampness(V p,float width){
    const float u=p.x+.382f*p.y,v=p.y-.382f*p.x;
    float wash=noise(u*.56f,v*.44f);
    float detail=noise(u*2.6f-wash,v*2.82f+wash);
    float sand=noise(19.f*u,22.f*v);
    return smooth((wash*.64f+.27f*detail+.09f*mix(sand,.5f,sat(width*12.f))-.33f)*3.06f);
}
} // namespace scope
