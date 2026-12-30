// Xianlin · evaluated Blender meshes, two-level CPU ray traversal and instance motion.
// Local render cache produced by export.py and maps.py. Little-endian x86_64.
#pragma once
#include <embree4/rtcore.h>
#include <omp.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

using std::vector;
using std::max;
using std::min;
using std::abs;
using u32 = uint32_t;
using u8 = uint8_t;
constexpr float pi = 3.14159265359f, tau = 2*pi;
constexpr float infinity = 16200.f;

struct V {
    float x,y,z;
    V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
    V operator-()const{return {-x,-y,-z};}
    V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
    V operator*(float a)const{return {x*a,y*a,z*a};}
    V operator/(float a)const{return *this*(1.f/a);}
    V& operator+=(V a){return *this=*this+a;}
    V& operator*=(float s){return *this=*this*s;}
};
constexpr V white={1,1,1};
inline float sq(float a){return a*a;}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float length(V a){return std::sqrt(dot(a,a));}
inline V unit(V a){return a*(1.f/std::sqrt(max(1.e-26f,dot(a,a))));}
inline float sat(float a){return min(1.f,max(0.f,a));}
inline V clamp(V p,float lo,float hi){return {std::clamp(p.x,lo,hi),std::clamp(p.y,lo,hi),std::clamp(p.z,lo,hi)};}
inline float power5(float x){return sq(sq(x))*x;}
inline V mix(V a,V b,float f){return a+(b-a)*f;}
inline float mix(float a,float b,float f){return a+(b-a)*f;}
inline float luminance(V v){return .245f*v.x+.665f*v.y+.09f*v.z;}
inline float fract(float x){return x-floorf(x);}
inline float smooth(float x){x=sat(x);return sq(x)*(3.f-2.f*x);}
inline V reflect(V i,V n){return i-n*(2.f*dot(i,n));}
inline u32 hash(u32 u) {
    u ^= u>>16; u *= 0x7feb352du; u ^= u>>15; u *= 0x846ca68bu;
    return u^(u>>16);
}
inline float rand01(u32 u){return float(hash(u)>>8)*(1.f/16777216.f);}
inline float lattice(int i,int j){return rand01(u32(i)*237631u+u32(j)*3275347u);}
inline float noise(float x,float y){
    int i=(int)floorf(x),j=(int)floorf(y);
    float a=smooth(x-i),b=smooth(y-j);
    return mix(mix(lattice(i,j),lattice(i+1,j),a),mix(lattice(i,j+1),lattice(i+1,j+1),a),b);
}
inline float unorm(float x){return 2*sat(x)-1;}
inline V spherical(float yaw,float height){
    return {sinf(yaw)*cosf(height),cosf(yaw)*cosf(height),sinf(height)};
}
struct Reader {
    std::ifstream f;
    Reader(const std::string &path,const char* magic) {
        f.exceptions(std::ios::badbit|std::ios::failbit);
        f.open(path,std::ios::binary);
        char code[8]; read(code,8);
        if(memcmp(code,magic,8)) throw std::runtime_error("Bad local cache version: "+path);
    }
    void read(void *p,size_t n){if(n) f.read((char*)p,n);}
    template<typename T> T take(){T x;read(&x,sizeof(x));return x;}
    u32 count(u32 limit=10000000u){
        u32 n=take<u32>();
        if(n>limit) throw std::runtime_error("Invalid cache length");
        return n;
    }
    template<typename T> void fill(vector<T> &a,size_t n){a.resize(n);read(a.data(),sizeof(T)*n);}
    void finish(){if(f.peek()!=std::ifstream::traits_type::eof())throw std::runtime_error("Excess bytes in cache");}
};
struct Matrix {
    float a[12];
    V point(V p)const{
        return {a[0]*p.x+a[1]*p.y+a[2]*p.z+a[3],a[4]*p.x+a[5]*p.y+a[6]*p.z+a[7],a[8]*p.x+a[9]*p.y+a[10]*p.z+a[11]};
    }
    V row(int i)const{return {a[4*i],a[4*i+1],a[4*i+2]};}
    V centre()const{return {a[3],a[7],a[11]};}
};
struct Basis {
    V x,y,z;
    void set(const Matrix& m){
        V a=m.row(0),b=m.row(1),c=m.row(2);
        float det=dot(a,cross(b,c));
        if(abs(det)<1.e-13f)throw std::runtime_error("Singular instance");
        x=cross(b,c)/det;y=cross(c,a)/det;z=cross(a,b)/det;
    }
    V normal(V n)const{return {dot(x,n),dot(y,n),dot(z,n)};}
    V inverse(V p)const{return x*p.x+y*p.y+z*p.z;}
};
struct Instance {
    Matrix mat;
    Basis basis;
    u32 mesh;
    void set(u32 index,const Matrix& t){mat=t;basis.set(mat);mesh=index;}
};
enum Kind: int {Matte,Leaf,Glaze,Sheet,Pond,Gold,Bark,Masonry,Timber,Paver,
                Brick,Skyline,Emitter,Alloy,Curtain,Polished,Aggregate,Meadow,Cloth};
struct Material {
    V albedo;
    float rough,metal,transmission,emission,scale;
    Kind kind;
    int texture;
};
struct Luminaire {
    V p,x,y,tint;
    float watts,night;
};
static_assert(sizeof(Luminaire)==14*sizeof(float));
struct UV {float u,v;};
struct Texel {u8 r,g,b,x,y,z,rough,pad;};
struct Triangle {u32 a,b,c;};
struct Normal {
    int16_t x,y,z;
    V unpack()const{return {float(x),float(y),float(z)};}
};
struct Prototype {
    RTCScene scene=nullptr;
    Triangle *tri=nullptr;
    const V *rest=nullptr;
    vector<Normal> normal;
    vector<u32> slots;
    vector<UV> uv;
    u32 motion=0;
    bool petalUV=false,bindings=false,chalk=false,cycle=false,paving=false,lacquer=false,covers=false,chased=false;
};
struct Mipmap {
    vector<vector<Texel>> levels;
    int size=0;
    void load(Reader &r){
        size=r.count(4096);
        if(!size||(size&(size-1)))throw std::runtime_error("Not a power of two");
        for(int w=size;w;w>>=1){
            levels.emplace_back();
            r.fill(levels.back(),w*w);
        }
    }
    Texel at(float u,float v,float footprint)const{
        // Choose the level before sampling. Temporal jitter and the adjacent
        // pixel's cone suppress aliasing on distant paving and fine bark.
        int level=min(int(levels.size())-1,max(0,std::ilogb(max(1.f,footprint*size*1.126f))));
        int w=size>>level;
        int i=int(fract(u)*w)&(w-1),j=int(fract(-v)*w)&(w-1);
        return levels[level][j*w+i];
    }
};
struct Panorama {
    vector<V> image;
    float u,v;
    void load(Reader& r){
        u=r.take<float>();v=r.take<float>();r.fill(image,2048*1024);
    }
    V at(V d,float azimuth)const{
        float x=fract((atan2f(d.x,d.y)-azimuth)/tau+u)*2048.f;
        float y=std::clamp((.5f-asinf(std::clamp(d.z,-1.f,1.f))/pi)*1024.f,0.f,1022.f);
        int i=int(x),j=int(y),k=(i+1)&2047;
        auto p=&image[j*2048];
        return mix(mix(p[i],p[k],x-i),mix(p[i+2048],p[k+2048],x-i),y-j);
    }
};
static_assert(sizeof(V)==12&&sizeof(Matrix)==48&&sizeof(Material)==40&&sizeof(Texel)==8);

constexpr u32 craneTriangles=63540u;

struct Ray {
    RTCRayHit raw;
    u32 slot=0,instance=0;
    const Prototype* proto=nullptr;
    const Instance* ref=nullptr;
    float distance()const{return raw.ray.tfar;}
    V normal()const{
        auto &h=raw.hit;
        V n{h.Ng_x,h.Ng_y,h.Ng_z};
        if((slot&0x80000000u)&&proto->motion!=4){
            auto face=proto->tri[h.primID];
            auto &q=proto->normal;
            V a=q[face.a].unpack(),b=q[face.b].unpack(),c=q[face.c].unpack();
            V r=a*(1.f-h.u-h.v)+b*h.u+c*h.v;
            if(dot(r,r)>100.f) n=r;
        }
        return unit(ref->basis.normal(n));
    }
    V rest_point()const{
        const auto& h=raw.hit;
        const auto& tri=proto->tri[h.primID];
        const auto& p=proto->rest;
        return ref->mat.point(p[tri.a]*(1.f-h.u-h.v)+p[tri.b]*h.u+p[tri.c]*h.v);
    }
    // The relief is appended after the untouched pavilion. Keep this
    // material response off other fittings that share its bronze slot.
    bool ornament()const{
        return proto->chased&&raw.hit.primID>=proto->slots.size()-craneTriangles;
    }
    V plane()const{
        auto &h=raw.hit;
        return unit(ref->basis.normal({h.Ng_x,h.Ng_y,h.Ng_z}));
    }
    UV texcoord()const{
        auto &h=raw.hit;
        auto p=&proto->uv[3*h.primID]; float s=1.f-h.u-h.v;
        return {s*p[0].u+h.u*p[1].u+h.v*p[2].u,s*p[0].v+h.u*p[1].v+h.v*p[2].v};
    }
};

struct Stage {
    RTCDevice dev=nullptr;
    RTCScene scene=nullptr,actors=nullptr;
    vector<Prototype> pool;
    vector<Instance> refs,mobile;
    vector<RTCGeometry> moving;
    vector<Material> palette;
    vector<Luminaire> lights;
    vector<Mipmap> textures;
    Panorama skies[3];
    float wind=0.f;
    void breeze(float time){wind=fract(time/5.9f);}
    bool acting=false;
    size_t unique_count=0;
    ~Stage(){
        if(actors)rtcReleaseScene(actors);
        if(scene)rtcReleaseScene(scene);
        for(auto &m:pool)if(m.scene)rtcReleaseScene(m.scene);
        if(dev)rtcReleaseDevice(dev);
    }
    void check(const char* where)const{
        if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)throw std::runtime_error(where);
    }
    void geometry(Reader& in,Prototype& m){
        u32 nv=in.count(25000000),nt=in.count(40000000),flags=in.take<u32>();
        if(!nv||!nt)throw std::runtime_error("Empty Blender mesh");
        unique_count+=nt;
        m.motion=flags&255;
        // Wind type five has two equal pine meshes appended to a static
        // ground cover. Above bit 10 store their individual vertex count.
        u32 needles=m.motion==5?flags>>11:0u;
        if(m.motion==5){
            flags&=2047u;
            if(flags!=261u||needles<7u||2u*needles>=nv)
                throw std::runtime_error("Invalid pair of pine trees");
        }
        m.petalUV=flags&1024u;
        m.covers=flags&2097152u;
        if(m.covers&&(flags!=2097920u||nv%84u||nt!=nv/84u*160u))
            throw std::runtime_error("Check curved folio cases");
        m.chased=flags&4194304u;
        if(m.chased&&(flags!=(512u|4194304u)||nt<=craneTriangles))
            throw std::runtime_error("Expected a static pavilion with vertex normals");
        m.lacquer=flags&1048576u;
        if(m.lacquer&&((flags&1023u)!=768u))
            throw std::runtime_error("Expected a static lake room");
        m.bindings=flags&65536u;
        m.chalk=flags&131072u;
        m.cycle=flags&262144u;
        m.paving=flags&524288u;
        if((m.chalk||m.cycle)&&((m.chalk&&m.cycle)||m.motion||!(flags&512u)))
            throw std::runtime_error("Expected static streetscape with vertex normals");
        if(m.bindings&&(m.motion||nv%8||nt!=nv/8*12))
            throw std::runtime_error("Unexpected binding geometry");
        if(m.petalUV&&(!(flags&256u)||(m.motion!=2&&m.motion!=3)))
            throw std::runtime_error("Missing macro UVs");
        u32 windSeed=m.petalUV?((flags>>11)&31u):nv%17u;
        RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
        // The flag travels downwind from an anchored edge, including the
        // stars. All keys repeat over a wind interval. Tree motion falls to
        // zero at the roots, with a second oscillation at branch tips.
        int samples=m.motion==4?65:(m.motion?5:1);
        if(m.motion)rtcSetGeometryTimeStepCount(g,samples);
        V* base=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,nv);
        in.read(base,nv*12);
        m.rest=base;
        if(m.motion){
            float angle=28.09f*pi/180;
            V along{cosf(angle),sinf(angle),0},left{-along.y,along.x,0};
            float low=infinity,high=-infinity,top=-infinity;
            if(m.motion==4)for(u32 j=0;j<nv;++j){
                float x=dot(base[j],along);
                low=min(low,x);high=max(high,x);top=max(top,base[j].z);
            }
            for(int k=1;k<samples;++k){
                V* key=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,k,RTC_FORMAT_FLOAT3,12,nv);
                float phase=tau*(k%(samples-1))/(samples-1);
                for(u32 j=0;j<nv;++j){
                    V p=base[j],d{};
                    if(m.motion==5){
                        // Bending referenced to the foot of each trunk.
                        // All grounds and the original four pines stay put.
                        if(j>=nv-2u*needles){
                            u32 side=j>=nv-needles;
                            V local=p-base[nv-(2u-side)*needles];
                            float crown=sq(sat((local.z-.23f)/3.31f));
                            float gust=local.x*.49f+side*2.77f+.75f*local.z;
                            float sway=sinf(phase+gust)-sinf(gust);
                            float twitch=sinf(2.f*phase+3.17f*local.y)-sinf(3.17f*local.y);
                            d=V{.022f*sway,.009f*sway+.0041f*twitch,.006f*twitch}*crown;
                        }
                    }else if(m.motion==4){
                        float u=sat((dot(p,along)-low)/max(.0001f,high-low)),v=p.z-top;
                        for(int mode=0;mode<2;++mode){
                            float h=u*(mode?.063f:.134f);
                            float theta=mode?(15.f*u-2.9f*v-.31f):(9.1f*u+1.6f*v-.178f);
                            float da=theta-(mode?7:4)*phase;
                            d+=left*(h*(sinf(da)-sinf(theta)));
                            d.z+=.294f*h*(sinf(da+1.16f)-sinf(theta+1.16f));
                        }
                    }else{
                        float h=m.motion==1?sq(sat(p.z/8.f))*.153f:
                                m.motion==3?sq(sat(p.z/1.053f))*.029f:sq(sat(p.z/.88f))*.071f;
                        float seed=1.743f*windSeed+p.z*.251f;
                        float q=sinf(phase+seed)-sinf(seed);
                        float s=cosf(phase+.51f*seed)-cosf(.51f*seed);
                        float flutter=cosf(phase*2.f)-1.f;
                        d=V{(.71f+.25f*sinf(p.z*2.67f+p.y*1.7f))*q,
                             .41f*s+.19f*flutter*sinf(2.03f*p.x+p.z),
                             .119f*q*cosf(p.y*2.23f-3.f*p.x)}*h;
                    }
                    key[j]=p+d;
                }
            }
        }
        m.tri=(Triangle*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,nt);
        in.read(m.tri,nt*12);
        in.fill(m.slots,nt);
        if(flags&512)in.fill(m.normal,nv);
        if(flags&256)in.fill(m.uv,nt*3);
        rtcCommitGeometry(g);m.scene=rtcNewScene(dev);
        rtcAttachGeometry(m.scene,g);rtcReleaseGeometry(g);
        rtcCommitScene(m.scene);
    }
    RTCGeometry place(RTCScene target,u32 idx,const Instance& r){
        RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_INSTANCE);
        rtcSetGeometryInstancedScene(g,pool.at(r.mesh).scene);
        rtcSetGeometryTransform(g,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,r.mat.a);
        rtcCommitGeometry(g);
        rtcAttachGeometryByID(target,g,idx);rtcReleaseGeometry(g);
        return g; // Now owned by target.
    }
    void load(const std::string &path,const std::string &maps){
        double t=omp_get_wtime();
        std::string cfg="threads="+std::to_string(omp_get_max_threads());
        dev=rtcNewDevice(cfg.c_str());
        if(!dev)throw std::runtime_error("Embree device unavailable");
        Reader in(path,"XLstage2");
        pool.resize(in.count());refs.resize(in.count());
        for(auto &m:pool)geometry(in,m);
        vector<u32> indices;
        in.fill(indices,refs.size());
        scene=rtcNewScene(dev);
        for(u32 i=0;i<refs.size();i++){
            refs[i].set(indices[i],in.take<Matrix>());
            place(scene,i,refs[i]);
        }
        in.fill(palette,in.count(8192));
        in.fill(lights,in.count(16384));
        in.finish();
        for(const auto& m:pool){
            for(u32 v:m.slots)if((v&0x7fffffffu)>=palette.size())throw std::runtime_error("Missing material slot");
        }
        rtcCommitScene(scene);
        check("Building static stage");
        Reader atlas(maps,"XLmaps01");
        textures.resize(atlas.count(128));
        for(auto &r:textures)r.load(atlas);
        for(auto &r:skies)r.load(atlas);
        atlas.finish();
        for(auto &m:palette)if(m.texture>=int(textures.size()))throw std::runtime_error("Missing map");
        fprintf(stderr,"Embree loaded %zu triangles, %zu instances, %zu materials in %.2fs\n",
                unique_count,refs.size(),palette.size(),omp_get_wtime()-t);
    }
    void move(const vector<u32>& ids,const Matrix* path,bool visible){
        acting=visible&&!ids.empty();
        if(!acting)return;
        if(!actors){
            actors=rtcNewScene(dev);
            rtcSetSceneFlags(actors,RTC_SCENE_FLAG_DYNAMIC);
            rtcSetSceneBuildQuality(actors,RTC_BUILD_QUALITY_LOW);
            mobile.resize(ids.size());
            for(u32 i=0;i<ids.size();i++){
                mobile[i].set(ids[i],path[i]);
                moving.push_back(place(actors,i,mobile[i]));
            }
        }else for(u32 i=0;i<ids.size();i++){
            mobile[i].set(ids[i],path[i]);
            rtcSetGeometryTransform(moving[i],0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,path[i].a);
            rtcCommitGeometry(moving[i]);
        }
        rtcCommitScene(actors);
        check("Updating actors");
    }
    bool trace(Ray &q,V p,V d,float limit=infinity,float bias=.00063f)const{
        RTCRayHit &x=q.raw;
        x.ray={p.x,p.y,p.z,bias,d.x,d.y,d.z,wind,limit,~0u,0,0};
        x.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene,&x);
        bool hitActor=false;
        if(acting){
            // A coplanar hit must not switch the instance table at equal depth.
            RTCRayHit y=x;
            y.hit.geomID=RTC_INVALID_GEOMETRY_ID;
            rtcIntersect1(actors,&y);
            if(y.hit.geomID!=RTC_INVALID_GEOMETRY_ID&&y.ray.tfar<x.ray.tfar){
                x=y;
                hitActor=true;
            }
        }
        if(x.hit.geomID==RTC_INVALID_GEOMETRY_ID)return false;
        u32 id=x.hit.instID[0];
        const Instance& r=(hitActor?mobile:refs)[id];
        q.ref=&r;q.proto=&pool[r.mesh];q.instance=hitActor?id+refs.size():id;
        q.slot=q.proto->slots[x.hit.primID];
        return true;
    }
    bool occluded(V p,V d,float distance)const{
        RTCRay r={p.x,p.y,p.z,.00127f,d.x,d.y,d.z,wind,distance,~0u,0,0};
        rtcOccluded1(scene,&r);
        if(acting&&r.tfar>=0.f)rtcOccluded1(actors,&r);
        return r.tfar<0.f;
    }
    const Material& material(const Ray& h)const{return palette[h.slot&0x7fffffffu];}
};
