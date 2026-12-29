// In the special-collections gallery, map each cloth case and spine to
// its own local coordinates. Cloth runs vertically and turns over the
// rounded edge. Cover colour comes from library/folios.py. No new text.
#pragma once
#include "../stage.hpp"
namespace scope {
template<class Surface> inline bool linen(const Ray& h,const Material& m,V n,float pixel,Surface& s){
    if(!h.proto->bindings||pixel>.018f)return false;
    const auto& ray=h.raw.hit;
    const auto& mesh=*h.proto;
    const auto& t=mesh.tri[ray.primID];
    u32 first=t.a&~7u;
    const V* box=mesh.rest+first;
    V span=box[6]-box[0];
    // Skip metal tabs, paper edges, labels and horizontal faces.
    if(span.z<.155f||span.y<.009f||abs(n.z)>.46f)return false;
    V p=mesh.rest[t.a]*(1.f-ray.u-ray.v)+mesh.rest[t.b]*ray.u+mesh.rest[t.c]*ray.v-box[0];
    float width=span.y;
    float u=p.y/width,v=p.z/span.z;
    V across=unit(h.ref->basis.normal({0,1,0}));
    float close=1.f-smooth(pixel*56.f);
    // Each repeated row has its own fading and shelf wear. Key it to
    // instance & position instead of the triangle or the sampling time.
    u32 key=hash(h.instance*1663u+u32(box[0].y*271.f));
    float batch=rand01(key),scuff=rand01(key+71u);
    float dye=noise(u*4.87f+batch,v*21.14f+scuff);
    float edge=smooth((abs(u-.5f)-.303f)*5.2f);
    float top=smooth((v-.71f)*3.4f);
    float wear=(edge*.47f+top)*(.071f+.17f*scuff)*(.276f+.835f*dye);
    V leather=m.albedo*mix(V{.56f,.59f,.75f},V{1.05f,1.06f,1.03f},batch);
    float thread=noise(1109.f*p.y,1283.f*p.z)-.5f;
    float threads=thread*(1.f-smooth(pixel*941.f));
    V cloth=leather*(.963f+.144f*(dye-.5f)+.366f*threads);
    cloth=mix(cloth,V{.344f,.206f,.117f},wear);
    float groove=sq(smooth((.088f-abs(abs(u-.5f)-.346f))*11.41f));
    float relief=sq(smooth((.023f-abs(v-.177f))*49.23f));
    cloth=cloth*(1.f-.253f*groove-.19f*relief);
    float front=1.f-smooth(abs(dot(across,n))*5.41f);
    V tip=n+across*((u-.5f)*(.33f+.63f*edge)+threads*.21f);
    tip.z+=.447f*relief*(v>.177f?-1.f:1.f);
    s.normal=unit(mix(n,tip,close*front));
    s.albedo=mix(m.albedo,cloth,close);
    s.rough=.44f+.146f*dye;
    return true;
}
} // namespace scope
