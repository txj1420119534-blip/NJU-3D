// Warm cast bronze. Preserve the two patina colours on the beak and base.
// Physical lengths in metres, independent of the screen and the lens.
#pragma once
#include "../stage.hpp"
namespace scope {
template<class Surface> inline void chase(const Material& m,V p,V n,float width,Surface& s){
    if(m.metal<.52f)return;
    float close=1.f-smooth(width*74.f);
    if(close<=0.f)return;
    V q=p-V{-623.f,591.f,5.f};
    float x=q.x*.749f+q.y*.662f, y=q.z+.442f*q.y;
    float wash=noise(x*22.81f,q.z*24.12f+q.x*3.6f);
    float stain=noise(x*115.f,43.f*y+wash*.791f);
    float salt=noise(283.f*(x+y),417.f*q.z);
    float grain=1.f-smooth((width-.00028f)*467.f);
    float hammer=noise(x*311.f,417.f*y)-.5f;
    float tools=noise(q.y*373.f,q.z*317.f)-.5f;
    float oxide=1.f-smooth((wash+.312f*(stain-.5f)-.127f)*4.7f);
    float tooth=close*(.223f*hammer+.244f*tools)*grain;
    V base=m.albedo;
    if(m.kind==Gold){
        float flank=smooth((m.albedo.x-.31f)*5.4f);
        base=mix(V{.414f,.276f,.148f},V{.676f,.46f,.246f},flank);
    }
    float exposed=.87f+.169f*wash+.083f*(stain-.5f)+.104f*grain*(salt-.5f);
    base=mix(base*exposed,V{.071f,.124f,.098f},oxide*.771f);
    s.albedo=mix(s.albedo,base,close);
    float rough=.321f+.057f*(.54f-wash)+.079f*oxide+.207f*tooth;
    s.rough=mix(s.rough,std::clamp(rough,.237f,.448f),close);
    V raised=V{hammer,tools,salt-.5f}*(.078f*grain);
    s.normal=unit(n+raised*close);
}
}
