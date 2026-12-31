// Angle-weighted normals and packed leaf UV coordinates at triangle hits.
// The only shared raster is the procedural vein field from the North BLEND.
#pragma once
#ifdef NJU_PATINA6
namespace Patina6 {inline void prepare();}
#endif
namespace Finish6{
struct Axis{int16_t x,y,z;};
struct Coord{int16_t u,v;};
struct Tri{u32 a,b,c;};
struct Detail{
    u32 kind;
    vector<Axis> norms;
    vector<Coord> coords;
    const Tri* triangle;
};
vector<Detail> library;
float tex[256*256];
static_assert(sizeof(Axis)==6&&sizeof(Coord)==4&&sizeof(Tri)==12);
void read(const char* path){
    std::ifstream f(path,std::ios::binary);
    f.exceptions(std::ios::failbit|std::ios::badbit);
    auto get=[&](void* p,size_t n){f.read((char*)p,n);};
    auto ui=[&](){u32 q;get(&q,4);return q;};
    if(ui()!=0x24660108||ui()!=meshes.size()||ui()!=refs.size())
        throw std::runtime_error("Missing or mismatched shading attributes");
    get(tex,sizeof(tex));
    library.resize(meshes.size());
    for(u32 i=0;i<library.size();++i){
        Detail& m=library[i];m.kind=ui();
        u32 nv=ui(),nt=ui();
        if(nt!=meshes[i].slots.size()||m.kind>6||nv>20000000u)
            throw std::runtime_error("Attribute order");
        if(!m.kind||m.kind==6)continue;
        m.norms.resize(nv);
        get(m.norms.data(),nv*sizeof(Axis));
        if(m.kind<=2){
            m.coords.resize(nv);get(m.coords.data(),nv*sizeof(Coord));
        }
        RTCGeometry g=rtcGetGeometry(meshes[i].scene,0);
        m.triangle=(const Tri*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_INDEX,0);
        if(!m.triangle)throw std::runtime_error("Missing index buffer");
        for(u32 k=0;k<nt;++k){
            Tri s=m.triangle[k];
            if(max(s.a,max(s.b,s.c))>=nv)throw std::runtime_error("Attribute bounds");
        }
    }
    if(f.peek()!=EOF)throw std::runtime_error("Trailing data");
    fprintf(stderr,"Vertex detail read from %s\n",path);
#ifdef NJU_PATINA6
    Patina6::prepare();
#endif
}
inline float leaf(float u,float v){
    u=sat(u)*254.999f;v=sat(v)*254.999f;
    int x=int(u),y=int(v);u-=x;v-=y;
    const float* r=tex+x+y*256;
    return (1-v)*(r[0]+u*(r[1]-r[0]))+v*(r[256]+u*(r[257]-r[256]));
}
inline void shade(const RTCRayHit& q,Material& m,V& n,V p,V d,float t){
    if(library.empty()||t>129.f)return;
    auto& inst=refs[q.hit.instID[0]];
    auto& s=library[inst.mesh];
    if(!s.kind||s.kind==6)return;
    if(s.kind==3 && m.mode!=17&&m.mode!=22&&m.mode!=1)return;
    Tri tri=s.triangle[q.hit.primID];
    float y=q.hit.u,z=q.hit.v,x=1-y-z;
    auto a=s.norms[tri.a],b=s.norms[tri.b],c=s.norms[tri.c];
    V g={a.x*x+b.x*y+c.x*z,a.y*x+b.y*y+c.y*z,a.z*x+b.z*y+c.z*z};
    V u=unit({dot(g,inst.norm[0]),dot(g,inst.norm[1]),dot(g,inst.norm[2])});
    if(dot(u,n)<0)u=u*(-1);
    float blend=s.kind<=2?.91f:s.kind==4?.94f:s.kind==5?.85f:.83f;
    float k=s.kind==5?fade((dot(u,n)-.845f)*12.f):fade((dot(u,n)-.414f)*3.4f);
    V dir=unit(mix(n,u,blend*k));
    if(dot(dir,d)<-.001f)n=dir;
#ifndef NJU_PATINA6
    if(s.kind>2||m.mode!=1)return;
    // Palmate veins on UVs pinned to the original folded fan. Taper to the
    // mean colour below the effective pixel footprint to inhibit flicker.
    auto e=s.coords[tri.a],f=s.coords[tri.b],h=s.coords[tri.c];
    if(e.u<0||f.u<0||h.u<0)return;
    float su=(e.u*x+f.u*y+h.u*z)/32767,sv=(e.v*x+f.v*y+h.v*z)/32767;
    float k1=fade((.00925f-t*footprint)*150.f);
    if(k1<=.0001f)return;
    float field=leaf(su,sv);
    float live=noise(p.x*17.f+p.z*51.f,p.y*47.f-p.z*16.f);
    float mottle=noise(p.x*53.f+p.z*233.f,p.y*292.f-p.z*71.f);
    float patch=(field-.394f)*1.42f+.346f*(live-.54f)+.207f*(mottle-.5f);
    float vein=fade((field-.432f)*3.2f);
    m.color=m.color*(1.f+patch*k1)+V{.164f,.135f,.041f}*(vein*k1);
    float du=leaf(su+.008f,sv)-leaf(su-.008f,sv);
    float dv=leaf(su,sv+.008f)-leaf(su,sv-.008f);
    V bump=V{du,du*.165f,-dv}*(.427f*k1);
    n=unit(n+bump);
    if(dot(n,d)>0)n=n*(-1);
#else
    (void)p;
#endif
}
}
#ifdef NJU_PATINA6
#include "patina6.hpp"
#endif
