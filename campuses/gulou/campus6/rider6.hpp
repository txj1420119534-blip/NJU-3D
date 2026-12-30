// One articulated cyclist in world coordinates. Shares the primary ray,
// shutter vectors and sun-visibility test with buildings and falling leaves.
#pragma once
#include "timegate6.hpp"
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
#ifdef NJU_PORTRAIT
    // Optional portrait-lighting pass for the fine panel mesh from
    // fabrication6.py. Share normals at sewn edges, never across joints.
    vector<V> silk;
    static bool contour(u32 joint){
#ifdef NJU_LANE6
        // The polished frame, hubs and hoops enter the foreground.
        // Leave the alternating side plates of the chain hard edged.
        return joint<21;
#else
        return joint>=6&&joint<21;
#endif
    }
    void fit(const V* v){
        silk.assign(file.shape.size(),V{});
        auto corner=[&](u32 i,u32 j,u32 k,V normal){
            V a=unit(v[j]-v[i]),b=unit(v[k]-v[i]);
            float theta=acosf(max(-1.f,min(1.f,dot(a,b))));
            silk[i]=silk[i]+normal*theta;
        };
        for(auto t:file.index){
            if(!contour(file.bone[t.a]))continue;
            V a=v[t.b]-v[t.a],b=v[t.c]-v[t.a];
            V n=unit({a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x});
            corner(t.a,t.b,t.c,n);corner(t.b,t.c,t.a,n);corner(t.c,t.a,t.b,n);
        }
        for(auto& n:silk)n=unit(n);
    }
    V portrait(const RTCHit& hit,V geometric,V direction,Material& fabric)const{
        auto t=file.index[hit.primID];
        u32 joint=file.bone[t.a];
        if(!contour(joint))return geometric;
        V face=unit({hit.Ng_x,hit.Ng_y,hit.Ng_z});
        auto corner=[&](u32 vertex){
            V n=silk[vertex];
            return dot(n,face)>(joint<6?.83f:.782f)?n:face;
        };
        float u=hit.u,v=hit.v,a=1.f-u-v;
        V n=unit(corner(t.a)*a+corner(t.b)*u+corner(t.c)*v);
        if(dot(n,geometric)<0.f)n=n*-1.f;
        if(dot(n,direction)>-.001f)n=geometric;
        if(joint>=6&&joint!=8){
            V q=file.shape[t.a]*a+file.shape[t.b]*u+file.shape[t.c]*v;
            // Subtle two-scale fleck on the fabric, in joint space.
            float dye=.917f+.105f*noise((q.x+q.y)*148.f,q.z*119.f)
                             +.061f*noise(q.x*48.f,(q.y+q.z)*67.f);
            fabric.color=fabric.color*dye;
        }
        return n;
    }
#endif
    V center;
    float radius2;
#ifdef NJU_LANE6
    // A white bounce board travelling beside the camera. Its large
    // footprint gives the coat a broad key with a narrow, cooler rim.
    // Compute the wrap in linear light on the actual material, with a
    // visibility ray to the centre and a weaker diffuse edge response.
    V bounce(const RTCHit& h,const Lens& lens,V n,V d,V start,Material m,V original,int cut)const{
        u32 bone=file.bone[file.index[h.primID].a];
        bool hard=bone<6||bone>=21,head=bone==8;
        V axis=unit(lens.eye-center);
        V board=unit(axis*.81f-lens.right*.783f+V{0,0,.564f});
        V edge=unit(lens.right*.826f-axis*.45f+V{0,0,.427f});
        float a=sat(.166f+.834f*dot(n,board));
        float b=sat(.057f+.943f*dot(n,edge));
        if(a>.15f&&blocks(start,board))a*=.37f;
        if(b>.06f&&blocks(start,edge))b*=.31f;
        float y=luma6(m.color),graze=sat(1.f+dot(n,d));
        float weight=cut==1?.815f:cut==2?1.247f:cut==3?.973f:.65f;
        V panel=m.color*(V{1.f,.943f,.831f}*(.154f*a)+V{.736f,.879f,1.f}*(.129f*b));
        // Broad highlights in lacquer and aluminium. Use a sheen lobe
        // instead for the woven backpack and the cuff of the jacket.
        if(hard){
            float metal=fade((y-.036f)*9.14f);
            float highlight=powf(sat(dot(n,unit(board-d))),47.f)*a+
                            powf(sat(dot(n,unit(edge-d))),65.f)*b;
            float f=(.026f+.217f*metal)*highlight+(.012f+.023f*metal)*sq(graze)*b;
            panel=panel+V{.857f,.941f,1.f}*f;
        }else{
            panel=panel+V{1.f,.874f,.678f}*(b*sq(graze)*(head?.031f:.073f));
            if(head)panel=panel+V{1.f,.912f,.835f}*(.014f*a*powf(sat(dot(n,unit(board-d))),18.f));
        }
        return original+panel*weight;
    }
    // Contact approximation only for upward-facing road in the
    // footprint of the tyres. Follow the same sub-frame time as the ray.
    V hub[2],stepNext[2],stepLast[2],forward,side;
    float contact(V p,V n)const{
        if(n.z<.694f||fabsf(center.z-p.z-.89f)>.10f||
           fabsf(center.x-p.x)>1.36f||fabsf(center.y-p.y)>1.36f)return 1.f;
        float f=(2.f*OpenGate::sample()-1.f)*OpenGate::half;
        float visibility=1.f;
        for(int a=0;a<2;a++){
            V r=p-hub[a]-(f<0?stepLast[a]:stepNext[a])*f;
            float x=dot(r,forward),y=dot(r,side);
            float broad=sq(3.77f*x)+sq(7.1f*y);
            if(broad>=9.f)continue;
            float close=sq(12.1f*x)+sq(31.1f*y);
            visibility*=1-.52f*expf(-close)-.195f*expf(-broad);
        }
        return visibility;
    }
#endif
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
#ifdef NJU_LANE6
        rtcSetGeometryTimeStepCount(g,5);
        auto after=frame+1<file.stop?now+file.count:prev;
        V origin=now[0].point({});
        forward=now[0].point({1,0,0})-origin;
        side=now[0].point({0,1,0})-origin;
        for(int k=0;k<2;k++){
            V local={k==0?-.535f:.535f,0.f,.331f};
            hub[k]=now[0].point(local);
            stepLast[k]=hub[k]-prev[0].point(local);
            stepNext[k]=after==prev?stepLast[k]:after[0].point(local)-hub[k];
        }
        for(unsigned step:{0u,1u,3u,4u}){
            vector<Pose> at(file.count);
            for(unsigned j=0;j<file.count;j++){
                at[j]=OpenGate::phase(now+j,prev+j,after+j,step);
            }
            auto pts=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,step,
                                                RTC_FORMAT_FLOAT3,sizeof(V),file.shape.size());
            for(unsigned i=0;i<file.shape.size();i++)pts[i]=at[file.bone[i]].point(file.shape[i]);
        }
#endif
        auto p=(V*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,OpenGate::physical?2:0,RTC_FORMAT_FLOAT3,
                                          sizeof(V),file.shape.size());
        rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,
                                   file.index.data(),0,sizeof(Tri),file.index.size());
        shift.resize(file.shape.size());
        center=now[0].point({0,0,.89f});
        radius2=0;
        for(unsigned i=0;i<shift.size();i++){
            u32 j=file.bone[i];
            p[i]=now[j].point(file.shape[i]);
            shift[i]=OpenGate::saved(prev[j].point(file.shape[i]),p[i]);
            V r=p[i]-center;
            radius2=max(radius2,dot(r,r));
        }
        radius2+=.05f;
#ifdef NJU_LANE6
        radius2=sq(sqrtf(radius2)+.112f);
#endif
#ifdef NJU_PORTRAIT
        fit(p);
#endif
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
        RTCRay q{o.x,o.y,o.z,.00077f,d.x,d.y,d.z,OpenGate::sample(),52.f,~0u,0,0};
        rtcOccluded1(layer,&q);
        return q.tfar<0;
    }
    inline bool test(V o,V d,float limit,RTCRayHit& q)const{
        if(!nearby(o,d,limit))return false;
        q.ray={o.x,o.y,o.z,.001f,d.x,d.y,d.z,OpenGate::sample(),limit,~0u,0,0};
        q.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(layer,&q);
        return q.hit.geomID!=RTC_INVALID_GEOMETRY_ID;
    }
    inline Material shade(const RTCHit& h,MotionTag* m,V point={})const{
        auto t=file.index[h.primID];
        if(m)m->offset=OpenGate::motion(shift[t.a]*(1-h.u-h.v)+shift[t.b]*h.u+shift[t.c]*h.v,point);
        return {file.dye[h.primID],0};
    }
};
}
