// Optional smooth normals for the eight original adult-scale figures in
// the summer insert. Split cap rings come from tailor6.py. Build from the
// same Embree geometry buffers that will receive rays, once per prototype.
#pragma once
namespace Dress6{
using namespace Finish6;
struct Feet{V a,b;};
vector<Feet> soles;
inline V outer(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline void prepare(size_t first){
    int count=0;
    size_t triangles=0;
    for(size_t i=first;i<meshes.size();i++){
        const auto& mesh=meshes[i];
        if(mesh.slots.empty())throw std::runtime_error("Empty mesh");
        auto dressed=[](u32 j){return palette[j].mode>=41&&palette[j].mode<=44;};
        if(!dressed(mesh.slots[0]))continue;
        if(!std::all_of(mesh.slots.begin(),mesh.slots.end(),dressed))
            throw std::runtime_error("Costume slots");
        auto& detail=library.at(i);
        RTCGeometry g=rtcGetGeometry(mesh.scene,0);
        auto tri=(const Tri*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_INDEX,0);
        auto p=(const V*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_VERTEX,0);
        if(!tri||!p||detail.kind!=0)throw std::runtime_error("Clothes missing");
        detail.kind=4;
        detail.triangle=tri;
        u32 maxv=0;
        for(size_t k=0;k<mesh.slots.size();k++){
            Tri e=tri[k];maxv=max(maxv,max(e.a,max(e.b,e.c)));
        }
        vector<V> sum(maxv+1);
        V lo=p[0],hi=p[0];
        for(u32 j=0;j<=maxv;j++){
            lo={min(lo.x,p[j].x),min(lo.y,p[j].y),min(lo.z,p[j].z)};
            hi={max(hi.x,p[j].x),max(hi.y,p[j].y),max(hi.z,p[j].z)};
        }
        for(const auto &q:refs)if(q.mesh==i){
            auto m=q.transform;
            auto inside=[&](V v){
                return V{m[0]*v.x+m[1]*v.y+m[2]*v.z+m[3],
                         m[4]*v.x+m[5]*v.y+m[6]*v.z+m[7],
                         m[8]*v.x+m[9]*v.y+m[10]*v.z+m[11]};
            };
            V mid=inside((lo+hi)*.5f),half=(hi-lo)*.5f;
            float r=len({half.x,half.y,0});
            V ext={r+.384f,r+.384f,half.z+.166f};
            soles.push_back({mid-ext,{mid.x+ext.x,mid.y+ext.y,mid.z-half.z+.208f}});
        }
        auto angle=[&](u32 a,u32 b,u32 c){
            V x=p[b]-p[a],y=p[c]-p[a];
            V z=outer(x,y);
            float l=len(z);
            if(l>1.e-15f)sum[a]=sum[a]+z*(atan2f(l,dot(x,y))/l);
        };
        for(size_t k=0;k<mesh.slots.size();k++){
            Tri e=tri[k];angle(e.a,e.b,e.c);angle(e.b,e.c,e.a);angle(e.c,e.a,e.b);
        }
        auto code=[](float v){return int16_t(roundf(v*32765.f));};
        for(auto r:sum){
            V v=unit(r);detail.norms.push_back({code(v.x),code(v.y),code(v.z)});
        }
        count++;triangles+=mesh.slots.size();
    }
    if(count&&(count!=8||soles.size()!=8))throw std::runtime_error("Summer cast");
    if(count)fprintf(stderr,"Costumes %d, %zu triangles with angle weighted normals\n",count,triangles);
}
inline float contact(V p,V n,float angle,float phase){
    if(soles.empty()||n.z<.37f)return 1.f;
    for(auto& t:soles)if(p.x>=t.a.x&&p.x<t.b.x&&p.y>=t.a.y&&p.y<t.b.y&&p.z>=t.a.z&&p.z<t.b.z){
        // Additional short diffuse paths at actual foot contacts. Sample
        // pavement, soil, grass and shoes using their shared acceleration
        // structure. Keep sunlight separate from the local skylight term.
        V start=p+n*.0011f;
        float rays=0;
        for(int i=0;i<8;i++){
            float a=angle+i*2.39996323f;
            float u=(i+phase)*.125f;
            V d=unit(n+V{sqrtf(u)*cosf(a),sqrtf(u)*sinf(a),sqrtf(1-u)-1.f});
            rays+=shadow(start,d,.426f);
        }
        return .105f+.895f*rays*.125f;
    }
    return 1.f;
}
inline void linen(Material& m,V p,float t){
    float weave=noise(p.x*217.f+p.y*183.f,p.z*241.f);
    float fleck=noise(p.x*59.f-p.y*7.f,p.z*48.f);
    float scale=fade(1.81f-164.f*footprint*t);
    int k=m.mode;
    if(k==41||k==44)m.color=m.color*(.976f+.077f*(fleck-.34f)+.113f*scale*(weave-.47f));
    if(k==43)m.color=m.color*(.833f+.314f*fleck);
}
inline V glancing(int k,V light,V scatter,float direct,float nu,float hot,float edge){
    if(k==42){
        // Warm transmission on thin ears, nape and fingertips.
        return (light*sat(nu+.25f)*direct+scatter*.35f)*V{.041f,.011f,.003f};
    }
    if(k==43)return (light*(direct*.262f*powf(hot,29.f))+scatter*(.063f*sq(edge)))*V{.316f,.253f,.239f};
    if(k==41||k==44){
        float sheen=.132f*sq(edge);
        return (light*(direct*nu*(.012f+sheen))+scatter*(.010f+.21f*sheen))*V{.81f,.87f,1.f};
    }
    return {};
}
}
