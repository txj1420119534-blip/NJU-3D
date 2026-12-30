// Immutable base scene, optional local plant relocations and accessory meshes.
#pragma once
#include "cinema6.hpp"
#include <filesystem>
namespace Summer6{
namespace fs=std::filesystem;
using namespace Negative6;

inline void plants(const fs::path& root,bool relocations=true){
    std::ifstream shifts(root/"trees.txt");
    int id;
    size_t changes=0;
    while(shifts>>id){
        auto& inst=refs.at(id);
        for(int a:{3,7,11})if(!(shifts>>inst.transform[a]))throw std::runtime_error("Plant depth");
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
