// One articulated cyclist in world coordinates. Shares the primary ray,
// shutter vectors and sun-visibility test with buildings and falling leaves.
#pragma once
namespace Negative6::Riding6 {
using Tri=Flight::Index;
struct Pose{
    float q[3][4];
    inline V point(V v)const{
        auto axis=[&](int i){
            return q[i][0]*v.x+q[i][1]*v.y+q[i][2]*v.z+q[i][3];
        };
        return {axis(0),axis(1),axis(2)};
    }
};
struct File{
    vector<V> shape,dye;
    vector<u32> bone;
    vector<Tri> index;
    vector<Pose> poses;
    u32 start=0,stop=0,count=0;
    File(){
        const char* path=std::getenv("NJU_RIDER");
        if(!path||!path[0])return;
        static_assert(sizeof(Pose)==48&&sizeof(Tri)==12&&sizeof(V)==12);
        std::ifstream f(path,std::ios::binary);
        f.exceptions(std::ios::failbit|std::ios::badbit);
        char magic[8];u32 header[5];
        f.read(magic,8);
        f.read((char*)header,20);
        auto [nv,nt,nb,nf,first]=header;
        if(std::string(magic,8)!="RIDE0601"||nv<3||nv>1000000||!nt||nt>2000000||
           !nb||nb>128||nf<2||nf>3600||first>100000)
            throw std::runtime_error("Bicycle header");
        start=first+1;stop=first+nf;count=nb;
        auto get=[&](auto& a,size_t n){
            a.resize(n);
            f.read((char*)a.data(),n*sizeof(a[0]));
        };
        get(shape,nv);get(bone,nv);get(index,nt);get(dye,nt);get(poses,nf*nb);
        for(u32 i:bone)if(i>=nb)throw std::runtime_error("Bicycle joint");
        for(auto t:index)if(t.a>=nv||t.b>=nv||t.c>=nv)throw std::runtime_error("Bicycle mesh");
        fprintf(stderr,"Bicycle %u joints, %u triangles, %u..%u\n",nb,nt,start,stop-1);
    }
};
struct Pass{
    const File& file;
    RTCScene layer=nullptr;
    vector<V> shift;
    V center;
    float radius2;
    Pass(const Pass&)=delete;
    void operator=(const Pass&)=delete;
    static const File& load(){static const File f;return f;}
    explicit Pass(float time):file(load()){
        u32 frame=u32(time*24+.5f);
        if(frame<file.start||frame>=file.stop)return;
        auto prev=&file.poses[(frame-file.start)*file.count],now=prev+file.count;
        layer=rtcNewScene(dev);
        rtcSetSceneBuildQuality(layer,RTC_BUILD_QUALITY_LOW);
        RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
        auto p=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,
                                          sizeof(V),file.shape.size());
        rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,
                                   file.index.data(),0,sizeof(Tri),file.index.size());
        shift.resize(file.shape.size());
        center=now[0].point({0,0,.89f});
        radius2=0;
        for(unsigned i=0;i<shift.size();i++){
            u32 j=file.bone[i];
            p[i]=now[j].point(file.shape[i]);
            shift[i]=prev[j].point(file.shape[i])-p[i];
            V r=p[i]-center;
            radius2=max(radius2,dot(r,r));
        }
        radius2+=.05f;
        rtcCommitGeometry(g);
        rtcAttachGeometryByID(layer,g,0);
        rtcReleaseGeometry(g);
        rtcCommitScene(layer);
        if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)throw std::runtime_error("Bicycle scene");
    }
    ~Pass(){if(layer)rtcReleaseScene(layer);}
    inline bool nearby(V o,V d,float limit)const{
        V r=center-o;
        V side=r-d*max(0.f,min(dot(r,d),limit));
        return dot(side,side)<=radius2;
    }
    inline bool blocks(V o,V d)const{
        if(!nearby(o,d,52.f))return false;
        RTCRay q{o.x,o.y,o.z,.00077f,d.x,d.y,d.z,0,52.f,~0u,0,0};
        rtcOccluded1(layer,&q);
        return q.tfar<0;
    }
    inline bool test(V o,V d,float limit,RTCRayHit& q)const{
        if(!nearby(o,d,limit))return false;
        q.ray={o.x,o.y,o.z,.001f,d.x,d.y,d.z,0,limit,~0u,0,0};
        q.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(layer,&q);
        return q.hit.geomID!=RTC_INVALID_GEOMETRY_ID;
    }
    inline Material shade(const RTCHit& h,MotionTag* m)const{
        auto t=file.index[h.primID];
        if(m)m->offset=shift[t.a]*(1-h.u-h.v)+shift[t.b]*h.u+shift[t.c]*h.v;
        return {file.dye[h.primID],0};
    }
};
}
