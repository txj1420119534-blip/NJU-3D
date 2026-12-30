// Measured apron variant. Translate one paint instance and the isolated
// ochre faces on the gate before tracing. Underlying paving is untouched.
#pragma once
namespace Stripe6{
constexpr const char* Tag="NJU-GULOU-PAINT-06-WY";
vector<bool> bands;
inline bool isPaint(const RTCRayHit& hit){
    u32 id=hit.hit.instID[0];
    return id==9721||(id==3526&&bands.at(hit.hit.primID));
}
void ochre(){
    auto &r=refs.at(3526);
    auto &surface=meshes.at(842);
    if(r.mesh!=842||fabsf(r.transform[10]-1.f)>1.e-6f||
            std::count_if(refs.begin(),refs.end(),[](const Instance &a){return a.mesh==842;})!=1)
        throw std::runtime_error("Check gate placement");
    auto g=rtcGetGeometry(surface.scene,0);
    auto pts=(V*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_VERTEX,0);
    auto tri=(const u32*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_INDEX,0);
    vector<int> kind(21700,0);
    bands.assign(surface.slots.size(),false);
    int n=0,changed=0;
    for(size_t i=0;i<surface.slots.size();i++){
        bool line=surface.slots[i]==939;
        for(int j=0;j<3;j++){
            auto v=pts[tri[i*3+j]];
            line=line&&fabsf(fabsf(v.x)-4.f)<.061f;
        }
        if(line){bands[i]=true;n++;}
        for(int j=0;j<3;j++)kind.at(tri[i*3+j])|=line?1:2;
    }
    for(size_t i=0;i<kind.size();i++){
        if(kind[i]==3)throw std::runtime_error("Shared geometry");
        if(kind[i]!=1)continue;
        pts[i].z-=.013f;
        changed++;
    }
    if(changed!=144||n!=72)throw std::runtime_error("Yellow line coverage");
    rtcUpdateGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0);
    rtcCommitGeometry(g);
    rtcCommitScene(surface.scene);
    rtcCommitGeometry(rtcGetGeometry(scene,3526));
    fprintf(stderr,"Yellow paint 144 vertices, 72 faces, local Z -13mm\n");
}
void set(){
    const char* request=std::getenv("NJU_PAINT6");
    if(!request||std::strcmp(request,Tag))
        throw std::runtime_error("Use the measured Hankou apron plan");
    constexpr int inst=9721,mesh=890,slot=1106;
    const float base[]={1,0,0,0,0,1,0,0,0,0,1,0};
    auto &obj=refs.at(inst);
    auto &m=meshes.at(mesh);
    if(obj.mesh!=mesh||m.slots.size()!=84||std::memcmp(base,obj.transform,sizeof(base))
       ||!std::all_of(m.slots.begin(),m.slots.end(),[](u32 id){return id==slot;}))
        throw std::runtime_error("Crossing not registered to the original surface");
    obj.transform[11]=-.030f;
    ochre();
    auto painted=rtcGetGeometry(scene,inst);
    if(!painted)throw std::runtime_error("Missing road paint");
    rtcSetGeometryTransform(painted,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,obj.transform);
    rtcCommitGeometry(painted);
    rtcCommitScene(scene);
    if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)throw std::runtime_error("Paint transform");
    // Confirm the new world height by intersecting each triangle and
    // continuing from its underside to the supporting gate apron.
    auto geo=rtcGetGeometry(m.scene,0);
    auto pts=(const V*)rtcGetGeometryBufferData(geo,RTC_BUFFER_TYPE_VERTEX,0);
    auto tri=(const u32*)rtcGetGeometryBufferData(geo,RTC_BUFFER_TYPE_INDEX,0);
    float lo=1.f,hi=0.f;
    int checks=0;
    for(size_t i=0;i<m.slots.size();i++){
        V c{};
        for(int j=0;j<3;j++)c=c+pts[tri[3*i+j]];
        c=c*(1.f/3.f);
        auto q=trace(c+V{0,0,.02f},V{0,0,-1},.06f);
        if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID||q.hit.instID[0]!=inst||fabsf(q.ray.tfar-.05f)>.00003f)
            throw std::runtime_error("Paint coverage or height changed");
        c.z+=obj.transform[11];
        q=trace(c,V{0,0,-1},.006f);
        if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID||q.hit.instID[0]!=3526||
           meshes.at(refs.at(3526).mesh).slots.at(q.hit.primID)!=943)
            throw std::runtime_error("No wet paving under the paint");
        lo=min(lo,q.ray.tfar);
        hi=max(hi,q.ray.tfar);
        checks++;
    }
    if(lo<.00090f||hi>.00375f)throw std::runtime_error("Unexpected stripe gap");
    fprintf(stderr,"%s instance %d Z -30mm faces %d centroid gaps %.6f %.6f mm\n",
            Tag,inst,checks,lo*1000,hi*1000);
}
}
