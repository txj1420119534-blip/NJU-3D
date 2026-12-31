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
    const bool red=m.albedo.x>.174f;
    // Use a common dye lot for each wooden bay and adjust it by volume.
    const float dusk=smooth(age);
    V base=red?mix(V{.527f,.095f,.202f},V{.709f,.248f,.248f},dusk):
               mix(V{.079f,.155f,.18f},V{.111f,.248f,.251f},dusk);
    base*=.754f+.217f*lot+.327f*bleach;
    const float ix=rand01(caseId+545u);
    const float selvedge=smooth((middle-.27f)*3.74f);
    const float top=smooth((v-.723f)*3.61f);
    const float ridge=abs(v-.598f);
    float scuff=noise(5.27f*u+ix,39.83f*v+lot);
    float fade=.013f+.095f*wear*wear+.084f*selvedge+.069f*top*scuff;
    V faded=mix(base,V{.692f,.498f,.404f},fade);
    float fold=sq(smooth((.065f-abs(middle-.342f))*15.26f));
    float collar=sq(smooth((.021f-abs(v-.182f))*46.f));
    float rib=sq(smooth((.019f-abs(v-.85f))*52.f));
    float warp=noise(51.5f*u+bleach,343.71f*v+ix)-.5f;
    float cotton=noise(5.79f*u+wear*16.7f,14.7f*v+bleach)-.5f;
    float grain=warp*fine;
    // Saturation drops along the ridges where the surface is worn.
    V cloth=faded*(.977f+.315f*grain+.208f*cotton-.228f*fold-.131f*collar-.059f*rib);
    float scar=smooth((.18f-ridge)*5.6f)*sq(.75f*scuff+.19f*grain);
    cloth=mix(cloth,V{.626f,.567f,.529f},.076f*scar*side);
    // Double rules and a repeated diamond recessed in the lower band.
    // Ray footprints soften subpixel tooling on both axes of the spine.
    const float edge=max(.00177f,min(.029f,2.84f*pixel));
    const float blur=min(.165f,edge*10.2f);
    auto rule=[](float dist,float wid,float scale){
        return 1.f-smooth((abs(dist)-wid+scale)/(2.f*scale));
    };
    float margin=1.f-smooth((middle-.366f)*10.4f);
    float drift=(ix-.5f)*.009f+(u-.5f)*.0013f*(2.f*bleach-1.f);
    float border=abs(v-.087f-drift);
    float band=rule(border,.027f,edge);
    float frame=rule(border-.043f,.0027f,edge);
    float diamond=abs(fract(3.f*u+.02f)-.5f)+border*13.f;
    float shape=smooth((abs(diamond-.353f)-.091f)*8.7f);
    float stripe=band*(.572f+.428f*mix(.623f,shape,fine));
    float grainy=sat(.879f+.69f*grain+.47f*cotton+.163f*(scuff-.53f));
    float foil=margin*max(.79f*frame,stripe);
    // Delicate, vertical tooling above the band. No assumed shelf titles.
    // Repeat fine lozenge outlines around a central rib and tiny florets.
    float offset=v-drift;
    float strip=rule(offset-.763f,.157f,edge);
    float running=rule(middle-.216f,.0138f,blur)*strip;
    float ribEdge=rule(offset-.937f,.0028f,edge)*rule(middle,.268f,blur);
    float pitch=(offset-.763f)*15.f;
    float line=abs(fract(pitch+.5f)-.5f);
    float mark=rule(middle*2.73f+line-.296f,.055f,edge*36.f);
    float rosette=rule(middle,.088f,blur)*rule(line,.073f,edge*16.f);
    float die=max(strip*max(.672f*mark,.808f*rosette),max(running,.763f*ribEdge));
    float slim=rule(offset-.304f,.033f,edge)*rule(middle-.099f,.026f,blur);
    float trace=rule(abs(offset-.304f)-.032f,.0021f,edge)*rule(middle,.135f,blur);
    float tooling=max(.71f*die,max(slim,trace)*.51f);
    float impression=tooling*(red?.76f:.91f)*(.57f+.39f*bleach);
    foil=sat((foil+impression)*grainy)*front*close;
    V gold=mix(V{.528f,.277f,.092f},V{.915f,.706f,.348f},.24f+.61f*bleach);
    cloth=mix(cloth,gold,foil);
    if(uv.v>1.5f){
        float lift=(ix-.5f)*.018f+(u-.5f)*.029f*(wear-.5f);
        float margin=rule(middle,.389f,blur);
        float label=v-.207f-lift;
        float card=margin*rule(label,.026f,edge);
        float ink=rule(label-.006f,.0024f,edge)*rule(middle,.298f,blur)*fine;
        float fleck=1.f-.117f*ink-.064f*wear+.172f*grain;
        cloth=mix(cloth,V{.823f,.762f,.677f}*fleck,card);
    }
    // Preserve the fractional stamping mask before a cloth, leather or
    // varnish layer changes the substrate reflectance.
    s.foil=foil;
    s.albedo=cloth;
    V across=unit(h.ref->basis.normal({0,1,0}));
    V tip=n+across*(.111f*grain+(.123f*fold+.071f*tooling)*(u<.5f?-1.f:1.f));
    tip.z+=.181f*collar*(v>.182f?-1.f:1.f)+.17f*rib*(v>.85f?1.f:-1.f);
    s.normal=unit(mix(n,tip,close*front));
    s.rough=mix(.511f+.127f*wear,.27f+.071f*bleach,foil);
}
} // namespace scope
