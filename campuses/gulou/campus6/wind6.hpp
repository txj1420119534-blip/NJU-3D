// Evaluate the previous surface position on the same moving triangle.
// The projection already accounts for camera travel. Wind velocity needs
// the instance's linear transform, never its translation or normal matrix.
#pragma once
namespace Negative6 {
struct MotionTag {
    V offset;
    unsigned char organic;
#ifdef NJU_LANE6
    unsigned char component;
    float visibility;
    V key;
#endif
};
struct Flex {
    const V *lo=nullptr,*hi=nullptr;
    const Finish6::Tri* ids=nullptr;
};
static vector<Flex> moving;
void identify(const char* filename){
    if(!windMeshes)return;
    std::ifstream f(filename,std::ios::binary);
    f.exceptions(std::ios::failbit|std::ios::badbit);
    auto read=[&](){u32 n;f.read((char*)&n,4);return n;};
    if(read()!=meshes.size()||read()!=refs.size())throw std::runtime_error("Motion scene");
    moving.resize(meshes.size());
    int count=0;
    for(size_t i=0;i<meshes.size();i++){
        u32 nv=read(),nt=read(),flag=read();
        f.seekg(12ULL*nv+16ULL*nt,std::ios::cur);
        if(!flag)continue;
        RTCGeometry g=rtcGetGeometry(meshes[i].scene,0);
        auto& m=moving[i];
        m.lo=(const V*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_VERTEX,0);
        m.hi=(const V*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_VERTEX,1);
        m.ids=(const Finish6::Tri*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_INDEX,0);
        if(!m.lo||!m.hi||!m.ids)throw std::runtime_error("Motion vertices");
        count++;
    }
    if(count!=windMeshes)throw std::runtime_error("Wind prototype count");
    fprintf(stderr,"Tracked %d deformation fields\n",count);
}
inline V previousPoint(const RTCRayHit& q,float lag){
    if(moving.empty()||lag==0.f)return {};
    const auto& r=refs[q.hit.instID[0]];
    auto& m=moving[r.mesh];
    if(!m.lo)return {};
    auto t=m.ids[q.hit.primID];
    auto shift=[&](u32 i){return m.hi[i]-m.lo[i];};
    V u=shift(t.a)*(1-q.hit.u-q.hit.v)+shift(t.b)*q.hit.u+shift(t.c)*q.hit.v;
    const float *p=r.transform;
    auto row=[&](int i){return lag*(p[i]*u.x+p[i+1]*u.y+p[i+2]*u.z);};
    return {row(0),row(4),row(8)};
}
}
