// Trusted local Blender geometry. Core math and instance layout from Campus 03.
#pragma once
#include <embree4/rtcore.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <fstream>
#include <stdexcept>
#include <string>
#include <omp.h>
using std::vector;
using std::min;
using std::max;
using u32=uint32_t;
struct V{
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
    V operator*(float s)const{return {x*s,y*s,z*s};}
};
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
float len(V a){return sqrtf(dot(a,a));}
V unit(V a){return a*(1/max(1.e-18f,len(a)));}
float sat(float x){return min(1.f,max(0.f,x));}
V mix(V a,V b,float t){return a+(b-a)*t;}
float sq(float a){return a*a;}
float fract(float x){return x-floorf(x);}
float fade(float x){x=sat(x);return x*x*(3-2*x);}
float hash(int i,int j){
    u32 z=u32(i)*668265263u+u32(j)*374761393u;
    z=(z^(z>>13))*1274126177u;
    return float(z^(z>>16))*2.3283064e-10f;
}
float noise(float u,float v){
    int x=floorf(u),y=floorf(v);float tx=fade(u-x),ty=fade(v-y);
    return ((1-tx)*hash(x,y)+tx*hash(x+1,y))*(1-ty)+((1-tx)*hash(x,y+1)+tx*hash(x+1,y+1))*ty;
}
struct Prototype{RTCScene scene;vector<u32> slots;};
struct Instance{u32 mesh;float transform[12];V norm[3];};
struct Material{V color;u32 mode;};
struct Shot{V eye;float yaw,pitch,lens;};
struct Pixel{V pos,n,c;float dist;};
float breeze=.5f; int windMeshes=0;
static_assert(sizeof(Instance)==88 && sizeof(Material)==16);
RTCScene scene;
RTCDevice dev;
vector<Prototype> meshes;
vector<Instance> refs;
vector<Material> palette;
void load(const char* path){
    std::ifstream f(path,std::ios::binary);f.exceptions(std::ios::badbit|std::ios::failbit);
    auto read=[&](void* p,size_t n){f.read((char*)p,n);};
    auto count=[&](){u32 n;read(&n,4);return n;};
    dev=rtcNewDevice("threads=4");
    if(!dev)throw std::runtime_error("Cannot initialise Embree");
    scene=rtcNewScene(dev);
    meshes.resize(count());refs.resize(count());
    size_t n=0;
    for(auto &m:meshes){
        u32 nv=count(),nt=count(),flex=count();
        if(!nv||!nt)throw std::runtime_error("Empty mesh");
        n+=nt;
        RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
        if(flex){rtcSetGeometryTimeStepCount(g,2);windMeshes++;}
        V* base=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,nv);
        read(base,nv*12);
        if(flex){
            V* end=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,1,RTC_FORMAT_FLOAT3,12,nv);
            for(u32 k=0;k<nv;k++){
                V p=base[k];
                float amp=flex==1?sq(sat(p.z/8.f))*.117f:flex==3?sq(sat(p.z))*.031f:.018f;
                if(flex==2){const float weights[]={0,.39f,1,.39f,0};amp*=weights[k%5];}
                V delta=V{1.f+.30f*sinf(3*p.z+1.4f*p.y),.56f*sinf(p.x*1.91f+p.z),.13f*sinf(1.81f*p.y+4.1f*p.x)}*amp;
                end[k]=p+delta;base[k]=p-delta;
            }
        }
        read(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,nt),nt*12);
        m.slots.resize(nt);read(m.slots.data(),nt*4);
        rtcCommitGeometry(g);m.scene=rtcNewScene(dev);
        rtcAttachGeometry(m.scene,g);rtcReleaseGeometry(g);
        rtcCommitScene(m.scene);
    }
    read(refs.data(),sizeof(Instance)*refs.size());
    for(u32 i=0;i<refs.size();i++){
        auto &r=refs[i];
        RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_INSTANCE);
        rtcSetGeometryInstancedScene(g,meshes.at(r.mesh).scene);
        rtcSetGeometryTransform(g,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,r.transform);
        rtcCommitGeometry(g);rtcAttachGeometryByID(scene,g,i);rtcReleaseGeometry(g);
    }
    palette.resize(count());read(palette.data(),sizeof(Material)*palette.size());
    for(auto &m:meshes)if(*max_element(m.slots.begin(),m.slots.end())>=palette.size())throw std::runtime_error("Invalid material index");
    fprintf(stderr,"Wind meshes %d\n",windMeshes);
    rtcCommitScene(scene);
    if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)throw std::runtime_error("Acceleration structure error");
    fprintf(stderr,"Loaded %zu unique triangles %zu instances\n",n,refs.size());
}
RTCRayHit trace(V o,V dir,float limit=1300.f){
    RTCRayHit q;
    q.ray={o.x,o.y,o.z,.0008f,dir.x,dir.y,dir.z,breeze,limit,~0u,0,0};
    q.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene,&q);
    return q;
}
void check(const vector<Shot>& seq){
    int bad=0;
    float path=0,clear=20;size_t nearest=0;
    for(size_t i=0;i<seq.size();i++){
        V o=seq[i].eye;
        float d=20;
        if(i){
            V delta=o-seq[i-1].eye;
            float l=len(delta);path+=l;
            if(l>.0008f && trace(o,unit(delta)*-1,l).hit.geomID!=RTC_INVALID_GEOMETRY_ID)d=0;
        }
        for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){
            if(a==0&&b==0&&c==0)continue;
            auto q=trace(o,unit({float(a),float(b),float(c)}),2);
            d=min(d,q.ray.tfar);
        }
        if(d<clear){clear=d;nearest=i;}
        if(d<.21f){
            if(bad++<16)fprintf(stderr,"Near hit %zu at %.3f %.3f %.3f distance %.3f\n",i+1,o.x,o.y,o.z,d);
        }
    }
    fprintf(stderr,"frames %zu path %.3f m min sampled %.3f m at frame %zu warnings %d\n",seq.size(),path,clear,nearest+1,bad);
    if(bad)throw std::runtime_error("Move the camera before final rendering");
}
