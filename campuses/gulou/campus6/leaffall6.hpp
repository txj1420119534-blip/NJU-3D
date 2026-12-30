// A second world-space acceleration structure for falling platanus leaves.
// The same aperture rays test both scenes. Surface colour, motion and shadows
// are resolved from a triangle hit, independent of raster size.
#pragma once
#include "timegate6.hpp"
#include <map>
#include <string>
namespace Negative6 {
namespace Flight {
struct Index{unsigned a,b,c;};
struct Key{
    int id;
    V o,x,y,z;
    float size;
    V dye;
    V point(V p) const{return o+(x*p.x+y*p.y+z*p.z)*size;}
};
struct File{
    vector<V> shape;
    vector<Index> triangles;
    std::map<int,vector<Key>> byTime;
    inline static void point(std::istream& f,V& p){f>>p.x>>p.y>>p.z;}
    File(){
        const auto name=std::getenv("NJU_LEAVES");
        if(name==nullptr||!*name)return;
        std::ifstream f(name);
        f.exceptions(std::ios::failbit|std::ios::badbit);
        std::string tag;unsigned nv,nt,n;
        f>>tag>>nv>>nt>>n;
        if(tag!="GULOU06"||nv<3||nv>2000||!nt||nt>4000||!n||n>1000000)
            throw std::runtime_error("Flight record");
        shape.resize(nv);triangles.resize(nt);
        for(auto& p:shape)point(f,p);
        for(auto& t:triangles){
            f>>t.a>>t.b>>t.c;
            if(t.a>=nv||t.b>=nv||t.c>=nv)throw std::runtime_error("Leaf topology");
        }
        for(unsigned j=0;j<n;j++){
            int frame;
            Key k;
            f>>frame>>k.id;
            point(f,k.o);point(f,k.x);point(f,k.y);point(f,k.z);
            f>>k.size;point(f,k.dye);
            if(k.size<.001f||k.size>.45f||frame<0)throw std::runtime_error("Leaf radius or frame");
            auto& keys=byTime[frame];
            if(!keys.empty()&&keys.back().id>=k.id)throw std::runtime_error("Leaf order");
            keys.push_back(k);
        }
        fprintf(stderr,"Autumn leaves: %u keys. Frames %d..%d\n",n,byTime.begin()->first,byTime.rbegin()->first);
    }
};
struct Air{
    RTCScene layer=nullptr;
    vector<V> shifts,pigment;
    Index *corners=nullptr;
    int nt=0;
    Air(const Air&)=delete;
    void operator=(const Air&)=delete;
    explicit Air(float time){
        static const File file;
        int f=int(time*24+.5f);
        auto now=file.byTime.find(f);
        if(now==file.byTime.end())return;
        auto prev=file.byTime.find(f-1);
        auto& frame=now->second;
        unsigned nv=file.shape.size();
        nt=int(file.triangles.size());
        unsigned n=nv*frame.size();
        layer=rtcNewScene(dev);
        rtcSetSceneBuildQuality(layer,RTC_BUILD_QUALITY_LOW);
        RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
#ifdef NJU_LANE6
        rtcSetGeometryTimeStepCount(g,3);
        auto open=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,sizeof(V),n);
        auto close=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,2,RTC_FORMAT_FLOAT3,sizeof(V),n);
        auto next=file.byTime.find(f+1);
#endif
        auto points=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,OpenGate::physical?1:0,RTC_FORMAT_FLOAT3,
                                                     sizeof(V),n);
        corners=(Index*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,
                                                    sizeof(Index),nt*frame.size());
        shifts.resize(n);
        unsigned v=0,s=0;
        for(auto& k:frame){
            const Key *before=&k;
            if(prev!=file.byTime.end()){
                for(auto& a:prev->second)if(a.id==k.id){before=&a;break;}
            }
#ifdef NJU_LANE6
            const Key* after=&k;
            if(next!=file.byTime.end())for(const auto& a:next->second)if(a.id==k.id){after=&a;break;}
#endif
            for(auto t:file.triangles)corners[s++]={v+t.a,v+t.b,v+t.c};
            pigment.push_back(k.dye);
            for(V p:file.shape){
                points[v]=k.point(p);
                shifts[v]=OpenGate::saved(before->point(p),points[v]);
#ifdef NJU_LANE6
                open[v]=mix(points[v],before->point(p),OpenGate::half);
                close[v]=mix(points[v],after->point(p),OpenGate::half);
#endif
                v++;
            }
        }
        rtcCommitGeometry(g);
        rtcAttachGeometryByID(layer,g,0);
        rtcReleaseGeometry(g);
        rtcCommitScene(layer);
        if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)throw std::runtime_error("Flight acceleration");
    }
    ~Air(){if(layer)rtcReleaseScene(layer);}
    inline bool blocks(V p,V d,float dist)const{
        RTCRay rq{p.x,p.y,p.z,.00125f,d.x,d.y,d.z,OpenGate::sample(),dist,~0u,0,0};
        rtcOccluded1(layer,&rq);
        return rq.tfar<0;
    }
    inline bool test(V o,V d,float limit,RTCRayHit& q)const{
        q.ray={o.x,o.y,o.z,.001f,d.x,d.y,d.z,OpenGate::sample(),limit,~0u,0,0};
        q.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(layer,&q);
        return q.hit.geomID!=RTC_INVALID_GEOMETRY_ID;
    }
    inline Material leaf(const RTCHit& hit,MotionTag* motion,V point={})const{
        const auto id=hit.primID;
        Index t=corners[id];
        if(motion){
            motion->offset=OpenGate::motion(shifts[t.a]*(1-hit.u-hit.v)+shifts[t.b]*hit.u+shifts[t.c]*hit.v,point);
            motion->organic=1;
        }
        V c=pigment[id/nt];
        float mid=sat(1-hit.u-hit.v);
        float veins=fade((.132f-min(hit.u,hit.v))*12.f);
        float fleck=hash(int(id),int(id%nt));
        float value=.72f+.136f*mid+.191f*veins+.199f*fleck;
        if(id%nt>=unsigned(nt)-2)value*=.35f;
        return {c*value,1};
    }
};
}
}
