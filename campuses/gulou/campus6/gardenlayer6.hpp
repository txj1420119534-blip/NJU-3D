// Immutable base scene, optional local plant relocations and accessory meshes.
#pragma once
#include "cinema6.hpp"
#include <filesystem>
#include <sstream>
namespace Summer6{
namespace fs=std::filesystem;
using namespace Negative6;

// A single view through the south lawn. Update only the in-memory Embree
// geometry, before camera rays or secondary shadow rays can access it.
// Face IDs, reference matrices and the independently fitted grade stay put.
inline void underlay(const fs::path& path){
    std::ifstream f(path,std::ios::binary);
    f.exceptions(std::ios::failbit|std::ios::badbit);
    // Mesh numbers and shutter buffers in the 06 assembly. The approved
    // 4th-round turf has two time samples, the paving and verges have one.
    struct Row{u32 instance,mesh,steps;};
    const Row jobs[]={{3527,843,1},{9704,873,2},{9725,894,1}};
    for(const auto& task:jobs){
        u32 header[4];
        f.read(reinterpret_cast<char*>(header),sizeof(header));
        const auto [i,k,n,count]=header;
        if(i!=task.instance||k!=task.mesh||refs.at(i).mesh!=k||!count||count>n)
            throw std::runtime_error("Wrong planting plan");
        const auto& m=meshes.at(k);
        auto g=rtcGetGeometry(m.scene,0);
        auto t=static_cast<const Finish6::Tri*>(rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_INDEX,0));
        if(!t)throw std::runtime_error("Planting surface");
        u32 hi=0;
        for(size_t j=0;j<m.slots.size();j++)hi=max(hi,max(t[j].a,max(t[j].b,t[j].c)));
        if(n!=hi+1)throw std::runtime_error("Wrong lawn mesh");
        vector<u32> ids(count);
        f.read(reinterpret_cast<char*>(ids.data()),sizeof(u32)*count);
        for(u32 j=0;j<count;j++)
            if(ids[j]>=n||(j&&ids[j]<=ids[j-1]))throw std::runtime_error("Bad lawn index");
        for(u32 step=0;step<task.steps;step++){
            auto v=static_cast<V*>(rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_VERTEX,step));
            if(!v)throw std::runtime_error("Missing shutter sample");
            for(u32 id:ids)v[id].z-=.125f;
            rtcUpdateGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,step);
        }
        rtcCommitGeometry(g);
        rtcCommitScene(m.scene);
        rtcCommitGeometry(rtcGetGeometry(scene,i));
        fprintf(stderr,"Summer footing %u, %u vertices, %u time samples\n",i,count,task.steps);
    }
    if(f.peek()!=EOF||rtcGetDeviceError(dev)!=RTC_ERROR_NONE)
        throw std::runtime_error("Garden update failed");
}

inline void plants(const fs::path& root,bool relocations=true){
    if(fs::exists(root/"bed.bin")){
        if(!relocations||!fs::exists(root/"summer.json"))throw std::runtime_error("Unexpected underlay");
        underlay(root/"bed.bin");
    }
    std::ifstream shifts(root/"trees.txt");
    int id;
    size_t changes=0;
    std::string row;
    while(std::getline(shifts,row)){
        if(row.empty())continue;
        std::istringstream read(row);
        if(!(read>>id)||id<0)throw std::runtime_error("Plant reference");
        auto& inst=refs.at(id);
        for(int a:{3,7,11})if(!(read>>inst.transform[a]))throw std::runtime_error("Plant depth");
        // A fifth column is a positive, uniform crown-to-root size factor.
        // Rotating or altering the aspect ratio would invalidate this shortcut.
        read>>std::ws;
        if(!read.eof()){
            float s;
            std::string junk;
            if(!relocations||!(read>>s)||!(s>=.36f&&s<=1.24f)||read>>junk)
                throw std::runtime_error("Plant size");
            for(int j=0;j<3;j++){
                for(int k=0;k<3;k++)inst.transform[j*4+k]*=s;
                inst.norm[j]=inst.norm[j]*(1.f/s);
            }
        }
        auto g=rtcGetGeometry(scene,id);
        rtcSetGeometryTransform(g,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,inst.transform);
        rtcCommitGeometry(g);
        changes++;
    }
    if(!shifts.eof()||((changes>0)!=relocations))throw std::runtime_error("Unexpected planting table");
    // The optional survey-house layer includes a complete replacement for
    // the envelope and the porch. Do not draw coincident original faces.
    if(fs::exists(root/"replace.txt")){
        std::ifstream omit(root/"replace.txt");
        unsigned a,b;
        std::string extra;
        if(relocations||!(omit>>a>>b)||a!=24||b!=25||omit>>extra||refs.size()<=b)
            throw std::runtime_error("Unexpected house mask");
        for(unsigned k:{a,b}){
            auto g=rtcGetGeometry(scene,k);
            if(!g)throw std::runtime_error("Missing base house");
            rtcDisableGeometry(g);
            rtcCommitGeometry(g);
        }
    }
    if(fs::exists(root/"arts.json")){
#ifdef NJU_ARTS6
        if(relocations||fs::exists(root/"replace.txt"))throw std::runtime_error("Conflicting doorway");
        unsigned ids[]={2366,2367,2368,2405},forms[]={364,365,366,403};
        for(int k=0;k<4;k++){
            if(refs.at(ids[k]).mesh!=forms[k])throw std::runtime_error("Arts instance");
            auto g=rtcGetGeometry(scene,ids[k]);
            if(!g)throw std::runtime_error("Missing arts door");
            rtcDisableGeometry(g);rtcCommitGeometry(g);
        }
#else
        throw std::runtime_error("Build film6 with -DNJU_ARTS6 for this door");
#endif
    }
    // Additional mesh stream has the same layout as the main Blender export.
    // Keep the original indices for every pre-existing mesh and material.
    std::ifstream geo(root/"survey.geo",std::ios::binary);
    geo.exceptions(std::ios::failbit|std::ios::badbit);
    auto pull=[&](void *p,size_t n){geo.read(static_cast<char*>(p),n);};
    auto count=[&](){u32 x;pull(&x,4);return x;};
    size_t old=meshes.size(),start=refs.size(),base=palette.size();
    u32 nb=count(),ni=count();
    if(!ni||!nb||nb>10000||ni>100000)throw std::runtime_error("Asset size");
    meshes.resize(old+nb);
    for(size_t k=old;k<meshes.size();k++){
        auto &m=meshes[k];
        u32 nv=count(),nf=count(),flex=count();
        if(!nv||!nf||flex||nv>4000000||nf>8000000)throw std::runtime_error("Summer mesh input");
        auto g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
        pull(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,nv),12*nv);
        pull(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,nf),12*nf);
        m.slots.resize(nf);pull(m.slots.data(),4*nf);
        for(auto& s:m.slots)s+=base;
        rtcCommitGeometry(g);
        m.scene=rtcNewScene(dev);
        rtcAttachGeometryByID(m.scene,g,0);
        rtcReleaseGeometry(g);rtcCommitScene(m.scene);
    }
    Finish6::library.resize(meshes.size());
    refs.resize(start+ni);pull(&refs[start],sizeof(Instance)*ni);
    for(size_t k=start;k<refs.size();k++){
        auto &a=refs[k];
        if(a.mesh>=nb)throw std::runtime_error("Summer form");
        a.mesh+=old;
        auto g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_INSTANCE);
        rtcSetGeometryInstancedScene(g,meshes[a.mesh].scene);
        rtcSetGeometryTransform(g,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,a.transform);
        rtcCommitGeometry(g);rtcAttachGeometryByID(scene,g,k);rtcReleaseGeometry(g);
    }
    u32 n=count();
    if(!n||n>65000)throw std::runtime_error("Palette");
    palette.resize(base+n);pull(palette.data()+base,n*sizeof(Material));
    for(const auto& m:meshes)if(*max_element(m.slots.begin(),m.slots.end())>=palette.size())
        throw std::runtime_error("Summer index");
    rtcCommitScene(scene);
    if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)throw std::runtime_error("Summer BVH");
    fprintf(stderr,"%zu trees shifted, %u forms in %u instances\n",changes,nb,ni);
}
} // namespace Summer6
