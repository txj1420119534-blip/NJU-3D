// 松风水月榭. Only the lake room carries this finish. Distances are metres.
// Work in the frame of the timber bays, so the brushed grain follows the
// doors. The lacquer, limewash and grey tiles weather on different scales.
#pragma once
#include "../stage.hpp"
namespace scope {
inline bool painted(const Material& m){
    return (m.kind==Alloy&&m.metal<.31f)||
        (m.kind==Matte&&(m.albedo.x>1.7f*m.albedo.y||m.albedo.z>2.1f*m.albedo.y));
}
template<class Surface> inline void lacquer(const Material& m,V p,V n,float width,Surface& s){
    float near=1.f-smooth(16.4f*width);
    if(near<=0.f||m.kind==Gold)return;
    const V south{.304033f,-.952661f,0.f},east{.952661f,.304033f,0.f};
    V q=p-V{-641.f,573.f,-3.9f};
    bool post=abs(n.z)<.72f;
    float u=post&&abs(dot(n,east))>.82f?dot(q,south):dot(q,east);
    float v=post?q.z:dot(q,south);
    float tide=noise(4.75f*u+.71f*v,1.49f*v);
    float pore=noise(u*61.27f+tide,v*38.92f-tide)-.5f;
    float close=near*(1.f-smooth(width*83.1f));
    if(m.kind==Glaze){
        // The greener inner face shows through a restrained second image.
        float seam=noise(u*1.7f,v*2.63f)-.5f;
        s.normal=unit(s.normal+(east*seam+V{0.f,0.f,tide-.5f})*(.031f*near));
        s.albedo=s.albedo*mix(white,V{.63f,.813f,.912f},near);
    }else if(painted(m)){
        float brush=noise(u*41.8f+tide+.29f*pore,v*3.272f);
        float fleck=noise(u*242.3f+brush*.21f,v*42.91f)-.5f;
        float hair=close*fleck*(1.f-smooth(width*263.f));
        float age=.66f*tide+.34f*brush;
        float worn=smooth(3.85f*(age+.221f*pore-.63f))*close;
        V tint=m.albedo.z>m.albedo.x?V{.777f,.87f,1.192f}:V{.849f,.745f,.811f};
        V colour=s.albedo*tint*(.79f+.431f*age+.19f*hair);
        s.albedo=mix(s.albedo,mix(colour,V{.324f,.147f,.066f},worn*.16f),near);
        s.rough=mix(s.rough,.237f+.183f*age+.125f*worn,near);
        s.normal=unit(n+east*(.054f*close*(brush-.5f)+.011f*hair)+V{0,0,.036f*pore*near});
    }else if(m.kind==Matte||m.kind==Masonry){
        bool tile=m.kind==Matte&&luminance(m.albedo)<.161f;
        // Water tracks die off towards the eaves. Keep the broad variation
        // even when the fine mineral grains are smaller than a camera ray.
        float flow=noise(u*12.96f+.42f*tide,v*.61f);
        float base=post?smooth((2.34f-q.z+.392f*flow)*1.788f):0.f;
        float dirt=sq(.423f*tide+.577f*flow)*base;
        float live=pore*close;
        if(tile){
            s.rough=mix(s.rough,.377f+.172f*tide+.11f*live,near);
            s.albedo*=1.f+near*(tide-.5f)*.391f+.28f*live;
            s.normal=unit(n+V{live,.71f*live,tide-.5f}*(near*.106f));
        }else{
            V patina=V{.913f,.887f,.864f}+V{.111f,.151f,.201f}*tide;
            patina*=1.018f-.472f*dirt+.143f*live;
            s.albedo=s.albedo*mix(white,patina,near);
            s.normal=unit(s.normal+V{pore,-pore,flow-.5f}*(close*.092f));
        }
    }
}
// One ray through a weathered dielectric top coat. A dim eave shields
// the upper lights, while the lower panes can reflect the pond and stones.
template<class Transport> inline V coat(const Transport& t,V base,V direct,V origin,V d,V n,V ng,
                                       float slope,float width,float glint,u32 seed){
    V a=unit(abs(n.z)<.82f?V{-n.y,n.x,0.f}:V{n.z,0.f,-n.x}),b=cross(n,a);
    float k=.091f+.336f*sq(slope);
    float r=k*sqrtf(rand01(seed+2681u));
    float angle=tau*rand01(seed+4u);
    V h=unit(n+(a*cosf(angle)+b*sinf(angle))*r);
    V dir=reflect(d,h);
    V seen=dot(dir,ng)>.0f?t.reflection(origin,dir,k,width):base;
    float f=(.047f+.848f*glint)*(1.f-.36f*slope);
    return mix(base,seen,f)+direct*(.052f*t.highlight(n,d,.165f+.223f*slope));
}
} // namespace scope
