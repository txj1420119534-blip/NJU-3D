// CPU previews from the same mesh.bin opened by the Blender compiler.
// Two trace masks let daylight enter the glazed public spine. No image warps.
#include <embree4/rtcore.h>
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <sstream>
#include <string>
#include <vector>
#include <omp.h>

using std::vector;
constexpr float PI=3.141592654f;
struct V{float x,y,z;};
inline V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
inline V operator-(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline V operator-(V a){return {-a.x,-a.y,-a.z};}
inline V operator*(V a,float b){return {a.x*b,a.y*b,a.z*b};}
inline V operator*(V a,V b){return {a.x*b.x,a.y*b.y,a.z*b.z};}
inline V operator/(V a,float b){return a*(1.f/b);}
inline V mix(V a,V b,float t){return a+(b-a)*t;}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline V unit(V a){return a/std::sqrt(std::max(1.e-15f,dot(a,a)));}
inline float clamp(float x){return std::min(1.f,std::max(0.f,x));}
inline float fract(float a){return a-std::floor(a);}
inline float smooth(float x){x=clamp(x);return x*x*(3.f-2.f*x);}
inline float blend(float a,float b,float t){return a+(b-a)*t;}
inline float smoothstep(float x,float a,float b){return smooth((x-a)/(b-a));}
inline unsigned mixhash(unsigned x){
    x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;
}
inline float h(unsigned x){return float(mixhash(x)>>8)*(1.f/16777216.f);}
inline float noise(float x,float y){
    const int i=int(std::floor(x)), j=int(std::floor(y));
    const float u=smooth(x-i),v=smooth(y-j);
    unsigned r=unsigned(i)*73856093u+unsigned(j)*19349663u;
    return blend(blend(h(r),h(r+73856093u),u),
                 blend(h(r+19349663u),h(r+73856093u+19349663u),u),v);
}
struct Seed {
    unsigned n;
    float rand(){n+=0x9e3779b9u;return h(n);}
    V normal(){float z=2*rand()-1,phi=2*PI*rand(),w=std::sqrt(std::max(0.f,1-z*z));return {w*std::cos(phi),w*std::sin(phi),z};}
};
struct Material {V color;float r;int type;bool dense=false,rounded=false;};
enum {PLAIN,STONE,BRICK,PAVING,PAINT,TIMBER,METAL,GLASS,CLEAR,WATER,ASPHALT,LAWN,LEAF,ROOF,TILE,LAMP,SPORT,TURF,SOIL,TERRAZZO,COATED,SCREEN,BAY};
struct Tri {uint32_t a,b,c;};
struct Face {uint32_t a,b,c,d;};
struct Transform {float x,y,z,a,s;};
struct Surface {vector<Tri> faces;vector<uint16_t> mats;};
// Group zero is the world. Other groups store one mesh in part coordinates.
// Only positive uniform scale and a rotation around Z occur in SJ01.
struct Group {
    Surface surfaces[2];
    vector<Transform> poses;
    vector<std::array<float,2>> rotation;
    uint32_t base[2]{};
};
struct Cam {V p,q;float lens,ortho;float dx=0,dy=0,roll=0;};
struct Hit {V n;float dist;unsigned mat,idx;bool outside;};
constexpr V UP={0,0,1};
static V sun=unit({1.f,-.21f,.82f});
static V tintSun={1.,.881f,.696f};
static float bright=1, hemi=1, exposure=1;
static vector<Material> material;
static vector<Group> groups(1);
static vector<uint32_t> primitiveID[2];
static vector<V> verts;
// Packed normals for the rounded, shared vertices of foliage and figures.
// Hard corners on architecture, railings, and the rock face stay flat.
struct Packed{int8_t x,y,z;};
static vector<Packed> soft;
static RTCScene world;
static RTCDevice device;
static int spp,threads,W,H;
static bool motion=false,studio=false;
static inline float raw(unsigned c){return std::pow(float(c&255)/255.f,2.2f);}
template<class T>
vector<T> read(std::ifstream &in,int count){
    vector<T> v(count);
    in.read(reinterpret_cast<char*>(v.data()),sizeof(T)*count);
    if(!in)throw std::runtime_error("bad buffer");
    return v;
}
void load(const char *bin,const char *layout){
    std::ifstream in(bin,std::ios::binary);
    std::ifstream ls(layout);
    std::string key;int nm,np;
    if(!(ls>>key>>nm>>np)||key!="SJ01")throw std::runtime_error("bad layout");
    for(int i=0;i<nm;++i){
        int color,kind;float r;ls>>key>>color>>r>>kind;
        if(key=="terrazzo")kind=TERRAZZO;
        if(key=="veilglass")kind=COATED;
        if(key=="perforated"||key=="silver_frit")kind=SCREEN;
        if(key=="taihu")kind=BAY;
        material.push_back({{raw(color>>16),raw(color>>8),raw(color)},r,kind,key=="silver_frit",
                            kind==LEAF||key.rfind("fig_",0)==0});
    }
    uint64_t expanded=0;
    uint32_t count[2]={};
    for(int i=0;i<np;++i){
        long offset;int n,f,c,lod;
        if(!(ls>>key>>offset>>n>>f>>c>>lod))throw std::runtime_error("missing scene object");
        in.seekg(offset);
        auto xyz=read<V>(in,n);auto faces=read<Face>(in,f);
        auto mat=read<uint32_t>(in,f);auto tr=read<Transform>(in,c);
        vector<V> leaf(n,V{});
        for(int j=0;j<f;++j){
            if(!material[mat[j]].rounded)continue;
            auto face=faces[j];
            V normal=unit(cross(xyz[face.b]-xyz[face.a],xyz[face.c]-xyz[face.a]));
            for(uint32_t k:{face.a,face.b,face.c})leaf[k]=leaf[k]+normal;
            if(face.c!=face.d)leaf[face.d]=leaf[face.d]+normal;
        }
        for(V &v:leaf)v=unit(v)*126.f;
#if defined(RTC_GEOMETRY_INSTANCE_ARRAY)
        const bool repeat=c>=2&&size_t(f)*c>=2048;
#else
        const bool repeat=false;
#endif
        if(repeat)groups.emplace_back();
        auto &group=repeat?groups.back():groups.front();
        if(repeat){
            group.poses.swap(tr);
            tr.push_back({0,0,0,0,1});
            for(int k=0;k<2;++k)group.base[k]=count[k];
        }
        expanded+=size_t(n)*c;
        for(auto &t:tr){
            uint32_t b=verts.size();
            float cr=std::cos(t.a)*t.s,sr=std::sin(t.a)*t.s;
            for(V p:xyz)verts.push_back({t.x+p.x*cr-p.y*sr,t.y+p.y*cr+p.x*sr,t.z+p.z*t.s});
            float u=cr/t.s,v=sr/t.s;
            for(V p:leaf)soft.push_back({int8_t(p.x*u-p.y*v),int8_t(p.x*v+p.y*u),int8_t(p.z)});
            for(int j=0;j<f;++j){
                auto face=faces[j];uint32_t m=mat[j];
                int k=material.at(m).type;
                int layer=k==CLEAR||k==COATED||k==SCREEN?1:0;
                auto &out=group.surfaces[layer];
                // Preserve the old per-material triangle randomisation.
                if(!repeat){
                    primitiveID[layer].push_back(count[layer]++);
                    if(face.d!=face.c)primitiveID[layer].push_back(count[layer]++);
                }
                out.faces.push_back({face.a+b,face.b+b,face.c+b});out.mats.push_back(m);
                if(face.d!=face.c){out.faces.push_back({face.a+b,face.c+b,face.d+b});out.mats.push_back(m);}
            }
        }
        if(repeat)for(int k=0;k<2;++k)count[k]+=group.surfaces[k].faces.size()*c;
    }
    // Embree may load a final float3 as four floats.
    verts.push_back({});
    device=rtcNewDevice(("threads="+std::to_string(threads)).c_str());
    if(!device)throw std::runtime_error("Embree unavailable");
    world=rtcNewScene(device);
    size_t resident=0,placed=0;
    // The masks on child triangles are needed even when the instance
    // contains a mixture of opaque stone, screens and transparent panes.
    for(size_t j=0;j<groups.size();++j){
        auto &group=groups[j];
        RTCScene scene=j?rtcNewScene(device):world;
        for(int i=0;i<2;++i){
            auto &s=group.surfaces[i];
            if(s.faces.empty())continue;
            resident+=s.faces.size();
            RTCGeometry g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
            rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,verts.data(),0,sizeof(V),verts.size()-1);
            rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,s.faces.data(),0,sizeof(Tri),s.faces.size());
            rtcSetGeometryMask(g,1u<<i);
            rtcCommitGeometry(g);rtcAttachGeometryByID(scene,g,i);rtcReleaseGeometry(g);
        }
        if(!j)continue;
#if defined(RTC_GEOMETRY_INSTANCE_ARRAY)
        rtcCommitScene(scene);
        RTCGeometry g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_INSTANCE_ARRAY);
        rtcSetGeometryInstancedScene(g,scene);
        auto *row=static_cast<float*>(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_TRANSFORM,
                        0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,12*sizeof(float),group.poses.size()));
        if(!row)throw std::runtime_error("Embree instance arrays unavailable");
        placed+=group.poses.size();
        for(auto &t:group.poses){
            if(!(t.s>0))throw std::runtime_error("invalid scale");
            float a=std::cos(t.a),b=std::sin(t.a);
            group.rotation.push_back({a,b});
            const float m[]={a*t.s,-b*t.s,0,t.x, b*t.s,a*t.s,0,t.y, 0,0,t.s,t.z};
            std::copy_n(m,12,row);row+=12;
        }
        rtcCommitGeometry(g);rtcAttachGeometryByID(world,g,j+1);
        rtcReleaseGeometry(g);rtcReleaseScene(scene);
#endif
    }
    rtcCommitScene(world);
    if(rtcGetDeviceError(device)!=RTC_ERROR_NONE)throw std::runtime_error("scene build failed");
    std::cerr<<"vertices "<<expanded<<", triangles "<<count[0]+count[1]<<"\n";
    std::cerr<<"stored "<<resident<<" triangles, "<<placed<<" instances in "<<groups.size()-1<<" arrays\n";
}
inline RTCRay ray(V o,V d,float t,unsigned mask){
    RTCRay r{};
    r.org_x=o.x;r.org_y=o.y;r.org_z=o.z;
    r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;
    r.tnear=.0017f;r.tfar=t;r.mask=mask;
    return r;
}
inline bool hit(V o,V d,Hit &h,unsigned mask=3,float lim=28600){
    RTCRayHit r{};r.ray=ray(o,d,lim,mask);r.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    r.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(world,&r);
    if(r.hit.geomID==RTC_INVALID_GEOMETRY_ID)return false;
    h.n=unit({r.hit.Ng_x,r.hit.Ng_y,r.hit.Ng_z});h.dist=r.ray.tfar;
    unsigned id=r.hit.instID[0];
    bool local=id!=RTC_INVALID_GEOMETRY_ID;
    const auto &group=groups[local?id-1:0];
    const auto &s=group.surfaces[r.hit.geomID];
    h.idx=r.hit.primID;h.mat=s.mats[h.idx];
    if(material[h.mat].rounded){
        const auto &f=s.faces[h.idx];
        auto unpack=[](uint32_t i){Packed p=soft[i];return V{float(p.x),float(p.y),float(p.z)};};
        V v=unpack(f.a)*(1-r.hit.u-r.hit.v)+unpack(f.b)*r.hit.u+unpack(f.c)*r.hit.v;
        h.n=unit(h.n*.085f+v*.0072f);
    }
    if(local){
#if defined(RTC_GEOMETRY_INSTANCE_ARRAY)
        auto i=r.hit.instPrimID[0];
        auto [a,b]=group.rotation[i];
        h.n={a*h.n.x-b*h.n.y,b*h.n.x+a*h.n.y,h.n.z};
        h.idx+=group.base[r.hit.geomID]+i*s.faces.size();
#endif
    }else h.idx=primitiveID[r.hit.geomID][h.idx];
    h.outside=dot(h.n,d)<=0;
    if(!h.outside)h.n=-h.n;
    return true;
}
inline bool blocked(V o,V d,float t){
    RTCRay r=ray(o,d,t,1);
    rtcOccluded1(world,&r);return r.tfar<0;
}
inline V sky(V d,bool cloud){
    float z=std::max(.0f,d.z);
    V s=mix({.97,.98,1.},{.135f,.373f,.70f},std::pow(z,.57f));
    if(cloud && z>.016f) {
        float x=d.x/(z+.065f), y=d.y/(z+.065f);
        float v=.63f*noise(x*.9f+61,y*.7f-3)+.26f*noise(x*2.9f,y*3.f+4)+.11f*noise(x*9.8f,y*9);
        s=mix(s,{1.08f,1.07f,1.04f},.73f*smoothstep(v,.53f,.82f)*smoothstep(z,.015f,.095f));
    }
    float sp=std::max(0.f,dot(d,sun));
    return s+tintSun*(.45f*std::pow(sp,10)+1.22f*std::pow(sp,128)+25.f*std::pow(sp,2450));
}
inline V albedo(const Material &m,V p,V n,unsigned face,float t){
    V c=m.color;
    float u=std::abs(n.z)>.8f?p.x:(n.y*p.x-n.x*p.y);
    float v=std::abs(n.z)>.8f?p.y:p.z;
    switch(m.type){
      case BRICK:case PAVING:case TILE:{
        float far=1-smoothstep(t,55.f,185.f);
        float w=m.type==BRICK?.53f:(m.type==PAVING?1.04f:.36f);
        float r=m.type==BRICK?.174f:(m.type==PAVING?.59f:.42f);
        int row=int(std::floor(v/r));
        float x=u/w+((m.type==BRICK && (row&1))?.5f:0.f);
        float tile=h(unsigned(int(std::floor(x)))*3324319u+unsigned(row)*44267u);
        float line=std::min(w*(.5f-std::abs(fract(x)-.5f)),r*(.5f-std::abs(fract(v/r)-.5f)));
        float variation=m.type==BRICK?.25f:.10f;
        float mortar=.28f*(1-smoothstep(line,.0015f,.009f));
        return c*(1+far*(variation*(tile-.49f)-mortar));
      }
      case TERRAZZO:{
        float edge=std::max(std::abs(fract(u/1.2f)-.5f),std::abs(fract(v/1.2f)-.5f));
        float seam=smoothstep(edge,.498f,.4998f)*(1-smoothstep(t,5.f,17.f));
        return c*(.982f+.036f*noise(u*6.f,v*6.f)-seam*.103f);
      }
      case STONE:case TIMBER:return c*(.96f+.08f*noise(u*5.f,v*14.f));
      case LEAF:{
        float fine=t<50.f?.39f*(noise(6.1f*u,8.9f*v)-.5f):0;
        return c*(.942f+.108f*h(face)+fine);
      }
      case LAWN:case TURF:case SOIL: {
        float x=p.x,y=p.y;
        float var=.27f*(noise(x*.083f,y*.083f)-.5f)+.21f*(noise(x*.46f,y*.47f)-.5f);
        if(t<90.f)var+=(.31f*(noise(x*5.7f,y*5.7f)-.49f)+.29f*(noise(x*21.f,y*28.f)-.47f))*(1-smoothstep(t,20,90));
        return c*(1+var);
      }
      case ASPHALT:return c*(.94f+.1f*noise(u*12,v*12));
      case ROOF:return c*(.925f+.09f*noise(u*4,v*4));
      default:return c;
    }
}
inline V reflect(V d,V n){return d-n*(2*dot(d,n));}
inline V fog(V c,V d,float t){
    float f=1-std::exp(-t*blend(.000049f,.000149f,smoothstep(t,2180.f,14600.f)));
    return mix(c,mix({.74f,.832f,.884f},{.57f,.72f,.91f},clamp(d.z)),f);
}
inline V reflected(V p,V d){
    Hit h;
    if(!hit(p,d,h,1,955))return sky(d,true);
    const Material &m=material[h.mat];
    float nd=std::max(0.f,dot(h.n,sun));
    V c=m.color*(.46f+.84f*nd*bright);
    if(m.type==GLASS)c=mix(c,sky(reflect(d,h.n),false),.25);
    return fog(c,d,h.dist);
}
V trace(V p,V d,Seed &rng){
    Hit hit0;V a{0,0,0},tr{1,1,1};float total=0;
    while(true){
        if(!hit(p,d,hit0,total>0?1:3))
            return a+tr*(studio ? V{1.55f,1.58f,1.61f} : sky(d,true));
        total+=hit0.dist;
        V n=hit0.n;auto &m=material[hit0.mat];V at=p+d*hit0.dist;
        const int kind=m.type;
        float ndo=clamp(-dot(n,d));
        float fr=std::pow(1.f-ndo,5);
        if(kind==BAY){
            // The wave field here is subpixel even in a telephoto view.
            // Convolve the unresolved reflection instead of sampling
            // isolated half-metre speculars several kilometres away.
            float wave=noise(.0016f*at.x,.0083f*at.y)*.74f+
                       noise(.0083f*at.x,.017f*at.y)*.26f;
            V c=m.color*(.67f+.48f*wave);
            V R=sky(reflect(d,n),false)*V{.359f,.673f,.776f};
            return a+tr*fog(mix(c,R,.114f+.236f*fr),d,total);
        }
        if(kind==SCREEN){
            // 37.15% radius, or 20.35% on the north return. Integrate the open area
            // when an individual slot becomes too small to sample stably.
            float u=fract((1.495f*at.x-.293f*at.y)/.038f)-.5f;
            float v=fract(at.z/.038f)-.5f;
            float radius=m.dense?.2035f:.3715f;
            float f=blend(smoothstep(std::sqrt(u*u+v*v),radius-.0225f,radius+.0225f),
                          m.dense?.8699f:.5664f,smoothstep(total,3.f,12.f));
            V R=sky(reflect(d,n),false);
            float direct=std::max(0.f,dot(n,sun));
            V color=m.color*(.46f+bright*.96f*direct);
            a=mix(color,R,.122f+.319f*fr)*f;
            tr=V{1,1,1}*(1-f);
            p=at+d*.004f;
            continue;
        }
        if(kind==CLEAR||kind==COATED){
            V R=reflected(at+n*.009f,reflect(d,n));
            float f=.075f+.58f*fr;
            if(kind==COATED&&hit0.outside){
                f=.689f+.21f*fr;
                R=R*V{.869f,.931f,.974f}+V{.037f,.05f,.057f};
            }
            a=R*f;tr=V{.91f,.952f,.975f}*(1-f);p=at+d*.005f;
            continue;
        }
        V A=albedo(m,at,n,hit0.idx,total);
        V origin=at+n*.0045f;
        V L=motion?sun:unit(sun+rng.normal()*.011f);
        float ndl=dot(n,L);
        if(kind==LEAF)ndl=.73f*std::abs(ndl)+.23f;
        float lit=ndl>0&&!blocked(origin,L,1420.f)?1.f:0.f;
        float ndsky=.68f+.32f*n.z;
        int num=motion?((kind==GLASS||kind==WATER||kind==METAL||total>250.f)?0:1):total<125.f?3:1;
        float ao=1.f;
        for(int j=0;j<num;++j){
            V dir=unit(n+rng.normal());
            if(blocked(origin,dir,motion?4.f:j==0?2.2f:(j==1?5.9f:13.f)))ao-=(motion?.51f:.71f)/num;
        }
        if(kind==LEAF)ao=.404f+.596f*ao;
        V amb=mix({.391f,.342f,.29f},{.409f,.507f,.635f},.55f+.45f*n.z);
        V c=A*(amb*(ndsky*ao*hemi)+tintSun*(1.28f*bright*lit*std::max(0.f,ndl)));
        // A horizontal polished slab receives one secondary ray. Keep the
        // microtexture in world space so moving cameras do not shimmer.
        if(kind==TERRAZZO && n.z>.999f && total<66.f){
            V normal=unit(n+V{.005f*(noise(at.x*6.f,at.y*6.f)-.5f),
                              .005f*(noise(at.y*6.f+41.f,at.x*6.f)-.5f),0.f});
            V R=reflected(origin,reflect(d,normal));
            float g=1.f-ndo;
            c=mix(c,R,(.074f+.42f*g*g*g)*(1.f-smoothstep(total,35.f,66.f)));
        }
        if(kind==GLASS||kind==WATER||kind==METAL){
            if(kind==WATER){
                float X=at.x,Y=at.y;
                float wave=m.r<.08f?.094f:1.f;
                n=unit(n+V{.094f*(noise(.7f*X,4.3f*Y)-.5f),.061f*(noise(5.7f*X,1.7f*Y)-.5f),.0f}*wave);
            }
            V R=reflected(origin,reflect(d,n));
            if(kind==GLASS){
                // Satin panes attenuate sharp images of objects across the road.
                if(m.r>.24f)R=mix(R,A,.69f*smoothstep(m.r,.24f,.371f)*(1.f-fr));
                c=mix(A*(.37f*ao+.1f),R*V{.65f,.795f,.94f},.201f+.47f*fr);
                c=c+R*(.04f*lit);
            }else if(kind==WATER){
                c=mix(c*.72f,R*V{.76f,.89f,.97f},.31f+.58f*std::sqrt(fr));
            }else{
                c=mix(c,R*A,.23f+.38f*fr);
            }
        }
        if(kind==LAMP)c=A*1.98f;
        float sp=std::max(0.f,dot(unit(L-d),n));
        c=c+tintSun*(lit*std::pow(sp,22.f/(.06f+m.r*m.r))*.16f*(1.05f-m.r));
        return a+tr*fog(c,d,total);
    }
}
inline unsigned char channel(float a){
    float x=std::max(0.f,a*exposure);
    // Linear toe preserves dark reveals. Soft shoulder for sunlit masonry.
    x=x*(1.23f+.12f*x)/(1.f+.80f*x+.12f*x*x);
    return (unsigned char)std::round(255*std::pow(clamp(x),1/2.21f));
}
void resolve(vector<uint8_t> &out){
    // Spatial resolve in display space. Similar neighbouring colours suppress
    // isolated one-ray noise; blend along (rather than across) thin edges.
    vector<uint8_t> src=out;
    auto read3=[&](int k)->V{return {float(src[k]),float(src[k+1]),float(src[k+2])};};
    #pragma omp parallel for num_threads(threads) schedule(static)
    for(int y=1;y<H-1;++y)for(int x=1;x<W-1;++x){
        int p=(x+y*W)*3;
        V center=read3(p),total=center*3;
        float coeff=3;
        float lo=255,hi=0;
        V neighbors[8];
        const int shift[]={3,-3,3*W,-3*W,3+3*W,-3-3*W,3-3*W,-3+3*W};
        for(int j=0;j<8;++j){
            V tone=read3(p+shift[j]),diff=tone-center;
            neighbors[j]=tone;
            float Y=dot(tone,{.24,.66,.10});
            lo=std::min(lo,Y);hi=std::max(hi,Y);
            float weight=1/(1+dot(diff,diff)/1450.f);
            if(j>=4)weight*=.71f;
            total=total+tone*weight;coeff+=weight;
        }
        total=total/coeff;
        if(hi-lo>30){
            V best={};float val=1e20f;
            for(int j=0;j<8;j+=2){
                V a=neighbors[j],b=neighbors[j+1];
                V df=a-b,m=(a+b)*.5f,d=m-center;
                float f=dot(df,df)+.67f*dot(d,d);
                if(f<val){best=m;val=f;}
            }
            total=mix(total,best,.214f);
        }
        out[p]=uint8_t(total.x+.5f);out[p+1]=uint8_t(total.y+.5f);out[p+2]=uint8_t(total.z+.5f);
    }
}
void frame(const Cam &cam, vector<uint8_t> &out){
    V f=unit(cam.q-cam.p);
    V right=std::abs(f.z)>.99999f?V{1,0,0}:unit(cross(f,UP));
    V up=unit(cross(right,f));
    if(studio){
        // Isolated inspection plates. Swing the key with each elevation
        // to keep the back and side walls readable under the same rig.
        sun=unit(UP*.83f-f*.81f-right*.51f+up*.061f);
        tintSun={1.f,.945f,.89f};
    }
    if(cam.roll!=0.f){
        right=right*std::cos(cam.roll)+up*std::sin(cam.roll);
        up=unit(cross(right,f));
    }
    float s=cam.ortho>0?cam.ortho:36.f/cam.lens;
    const int grid=std::max(1,int(std::sqrt(spp)));
    // Neighbouring rays repeatedly visit the same small patch of geometry.
    // Keep the sample sequence tied to the pixel, independent of work order.
    constexpr int width=48,height=12;
    #pragma omp parallel for num_threads(threads) collapse(2) schedule(dynamic,1)
    for(int y0=0;y0<H;y0+=height)for(int x0=0;x0<W;x0+=width)
    for(int y=y0;y<std::min(y0+height,H);++y)for(int x=x0;x<std::min(x0+width,W);++x){
        int i=x+W*y;
        Seed r{mixhash(10007u+unsigned(i))};
        V c={};
        for(int j=0;j<spp;++j){
            float ox=spp==1?.5f:((j%grid)+r.rand())/grid;
            float oy=spp==1?.5f:((j/grid)+r.rand())/grid;
            if(grid*grid!=spp){ox=fract(.5f+(j+.5f)*.754877666f);oy=fract(.5f+(j+.5f)*.56984029f);}
            if(spp==2){
                ox=.25f+.5f*j;
                oy=((x+y)&1)?.25f+.5f*j:.75f-.5f*j;
            }
            float u=(x+ox-W*(.5f+cam.dx))*s/W,v=(H*.5f+W*cam.dy-y-oy)*s/W;
            V a=right*u+up*v;
            c=c+(cam.ortho>0?trace(cam.p+a,f,r):trace(cam.p,unit(f+a),r));
        }
        c=c/float(spp);
        out[i*3]=channel(c.x);out[i*3+1]=channel(c.y);out[i*3+2]=channel(c.z);
    }
    if(motion)resolve(out);
}
// The 35 original frustum probes and 96 near-field probes remain unchanged.
// Independently sample the rendered 36 mm gate for nearby leaves across the
// screen and in the central third by width and height.
void inspect_camera(std::ostream &output,int count,const Cam &c){
    V d=unit(c.q-c.p),right=unit(cross(d,UP)),up=unit(cross(right,d));
    float range=20000,nearest=20000,down=20000,above=20000,centre=20000;
    Hit h;int mat=-1;
    for(int i=0;i<96;i++){
        float a=2*PI*.61803399f*i,z=1-2*(i+.5f)/96;
        float t=std::sqrt(1-z*z);
        V u={std::cos(a)*t,std::sin(a)*t,z};
        if(hit(c.p,u,h)&&h.dist<nearest){nearest=h.dist;mat=h.mat;}
    }
    for(int y=-2;y<=2;y++)for(int x=-3;x<=3;x++){
        V u=unit(d+(right*(x/3.f)+up*(y*9/32.f))*(17.6f/c.lens));
        if(hit(c.p,u,h,1))range=std::min(range,h.dist);
    }
    int leaves=0,focus=0;
    for(int y=-7;y<=7;y++)for(int x=-13;x<=13;x++){
        V u=unit(d+(right*(x/13.5f)+up*(y*9.f/120.f))*(18.f/c.lens));
        if(!hit(c.p,u,h,1,12.f))continue;
        range=std::min(range,h.dist);
        if(material[h.mat].type==LEAF){
            ++leaves;
            if(std::abs(x)<=4&&std::abs(y)<=2)++focus;
        }
    }
    if(hit(c.p,-UP,h))down=h.dist;
    if(hit(c.p,UP,h))above=h.dist;
    if(hit(c.p,d,h,1))centre=h.dist;
    output<<count<<","<<centre<<","<<range<<","<<nearest<<","<<down<<","<<above<<","<<mat
          <<","<<leaves/405.f<<","<<focus/45.f<<"\n";
}
int probes(char **argv){
    threads=1;
    load(argv[2],argv[3]);
    std::ifstream f(argv[4]);Cam c;int count=0;
    std::cout<<"frame,front,front_min,near,down,up,closest_material,leaves,focus_leaves\n";
    while(f>>c.p.x>>c.p.y>>c.p.z>>c.q.x>>c.q.y>>c.q.z>>c.lens>>c.ortho){
        inspect_camera(std::cout,++count,c);
    }
    rtcReleaseScene(world);rtcReleaseDevice(device);
    return 0;
}
int main(int argc,char **argv){
    if(argc==5 && std::string(argv[1])=="--inspect")return probes(argv);
    if(argc!=11 && argc!=12)return 2;
    if(argc==12){
        motion=std::string(argv[11])=="motion";
        studio=std::string(argv[11])=="studio";
        if(!motion&&!studio)return 2;
    }
    W=std::atoi(argv[4]);H=std::atoi(argv[5]);spp=std::atoi(argv[6]);threads=std::atoi(argv[7]);
    bright=std::atof(argv[8]);hemi=std::atof(argv[9]);exposure=std::atof(argv[10]);
    if(W<=0||H<=0||spp<=0||threads<=0)return 3;
    double start=omp_get_wtime();
    load(argv[1],argv[2]);
    std::cerr<<"load seconds "<<omp_get_wtime()-start<<"\n";
    vector<uint8_t> out(size_t(W)*H*3);
    std::ifstream f(argv[3]);Cam c;int count=0;
    while(f>>c.p.x>>c.p.y>>c.p.z>>c.q.x>>c.q.y>>c.q.z>>c.lens>>c.ortho){
        // Optional off-axis lens on a single camera, in sensor-width units.
        std::string rest;
        std::getline(f,rest);
        c.dx=c.dy=c.roll=0;
        std::istringstream fields(rest);
        if(fields>>c.dx){
            if(!(fields>>c.dy))return 5;
            fields>>c.roll; // Optional camera-local roll, radians.
        }
        frame(c,out);
        if(fwrite(out.data(),1,out.size(),stdout)!=out.size())return 4;
        ++count;
        if(count%24==0)std::cerr<<count<<" elapsed "<<omp_get_wtime()-start<<"\n";
    }
    std::cerr<<"complete "<<count<<" total seconds "<<omp_get_wtime()-start<<"\n";
    rtcReleaseScene(world);rtcReleaseDevice(device);
    return 0;
}
