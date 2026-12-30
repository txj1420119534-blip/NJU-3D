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

// The edition colours vary by bay and the amount of light fading by
// volume. Place the blind tooling on the actual curved surface. The
// original gold position marks are ornaments, not a readable text source.
template<class Surface> inline void binding(const Ray& h,const Material& m,V n,float pixel,Surface& s){
    UV uv=h.texcoord();
    if(uv.u<0.f){
        // The edges of the pages stand one millimetre above the boards.
        V p=h.rest_point();
        float layers=noise(p.x*951.f,p.y*981.f);
        s.albedo=m.albedo*(.901f+.185f*layers);
        return;
    }
    u32 bay=hash(h.instance*5189u+1021u);
    u32 caseId=hash(bay+u32(uv.u)*351u);
    float age=rand01(bay),lot=rand01(bay+1008u);
    float bleach=rand01(caseId),wear=rand01(caseId+421u);
    float u=(fract(uv.u)-.01f)/.98f,v=fract(uv.v);
    float middle=abs(u-.5f);
    float front=1.f-smooth((middle-.401f)*10.11f);
    float side=smooth((middle-.259f)*4.11f);
    float close=1.f-smooth(pixel*71.f);
    float fine=1.f-smooth(pixel*371.f);
    // Variations along the row are much smaller than those between sets.
    // Preserve the blue-green and two red dye families in the source film.
    V base=m.albedo.x>.174f?
        mix(V{.366f,.047f,.096f},V{.61f,.171f,.097f},age):
        mix(V{.033f,.069f,.071f},V{.052f,.144f,.118f},age);
    base*=.823f+.206f*lot+.272f*bleach;
    V faded=mix(base,V{.727f,.489f,.303f},.049f*wear+.033f*side);
    float fold=sq(smooth((.065f-abs(middle-.342f))*15.26f));
    float collar=sq(smooth((.021f-abs(v-.182f))*46.f));
    float rib=sq(smooth((.019f-abs(v-.85f))*52.f));
    float warp=noise(47.f*u,313.71f*v)-.5f;
    float cotton=noise(4.89f*u+wear*16.7f,12.7f*v+bleach)-.5f;
    float grain=warp*fine;
    V cloth=faded*(.965f+.257f*grain+.18f*cotton-.219f*fold-.151f*collar-.073f*rib);
    // Double rules and a repeated diamond recessed in the lower band.
    // Linear distances are filtered at the estimated camera footprint.
    float edge=max(.0023f,min(.031f,3.1f*pixel));
    float margin=1.f-smooth((middle-.352f)*12.38f);
    float border=abs(v-.098f);
    float band=1.f-smooth((border-.029f+edge)/(2.f*edge));
    float frame=1.f-smooth((abs(border-.041f)-.0031f+edge)/(2.f*edge));
    float diamond=abs(fract(u*3.f)-.5f)+border*13.f;
    float shape=smooth((abs(diamond-.346f)-.102f)*9.48f);
    float stripe=band*(.519f+.481f*mix(.623f,shape,fine));
    float grainy=sat(.896f+.66f*grain+.44f*cotton);
    float foil=margin*max(.77f*frame,stripe);
    // A small foil fillet and three lozenges at the head of each spine.
    float height=abs(v-.839f);
    float radius=abs(fract((v-.839f)*15.f+.5f)-.5f);
    float stamp=1.f-smooth((radius+middle*2.47f-.297f)*6.8f);
    float stampFrame=1.f-smooth((abs(middle-.217f)-.024f)*26.f);
    float medallion=(1.f-smooth((height-.084f)*101.f))*max(stamp,.63f*stampFrame);
    foil=sat((foil+medallion)*grainy)*front*close;
    V gold=mix(V{.538f,.261f,.073f},V{.89f,.587f,.262f},.271f+.559f*bleach);
    cloth=mix(cloth,gold,foil);
    if(uv.v>1.5f){
        float card=margin*(1.f-smooth((abs(v-.211f)-.024f)*161.f));
        cloth=mix(cloth,V{.839f,.73f,.518f}*(.936f+.158f*grain),card);
    }
    s.albedo=cloth;
    V across=unit(h.ref->basis.normal({0,1,0}));
    V tip=n+across*(.094f*grain+.123f*fold*(u<.5f?-1.f:1.f));
    tip.z+=.181f*collar*(v>.182f?-1.f:1.f)+.17f*rib*(v>.85f?1.f:-1.f);
    s.normal=unit(mix(n,tip,close*front));
    s.rough=mix(.511f+.127f*wear,.27f+.071f*bleach,foil);
}
} // namespace scope
