// Offline Pukou pinhole camera. Embree CPU primary, shadow and reflection rays.
// Input contains only local triangle and metric instance data, no image sequence.
#include <embree4/rtcore.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#include <omp.h>

using namespace std;
struct V { float x,y,z; };
struct Face { uint32_t a,b,c; };
struct Inst { V loc; float yaw,s; };
struct View { V eye,target; float f; };
struct Material { V albedo; int style; };
static_assert(sizeof(V)==12&&sizeof(Face)==12&&sizeof(Inst)==20&&sizeof(View)==28);
inline V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
inline V operator-(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline V operator*(V a,float b){return {a.x*b,a.y*b,a.z*b};}
inline V operator*(V a,V b){return {a.x*b.x,a.y*b.y,a.z*b.z};}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline V unit(V a){return a*(1.f/sqrtf(max(1e-15f,dot(a,a))));}
inline float clip(float a){return max(0.f,min(a,1.f));}
inline float mix(float a,float b,float k){return a+(b-a)*k;}
inline V mix(V a,V b,float k){return a+(b-a)*k;}
inline float frac(float x){return x-floorf(x);}
inline float edge(float x,float a,float b){float k=clip((x-a)/(b-a));return k*k*(3-2*k);}

constexpr V up{0,0,1};
V sun=unit({.48f,-.86f,.79f});
enum Class { OPAQUE,GRASS,WALL,ALLOY,GLASS,WINDOW,WATER,LEAF,PAVERS,BEAM,ASPHALT,WOOD,CONCRETE,CURTAIN,CERAMIC,COURSES };

inline float lattice(int x,int y){
    uint32_t u=static_cast<uint32_t>(x)*1597334677u+static_cast<uint32_t>(y)*3812015801u;
    u=(u^(u>>16))*2246822519u;
    return float(u^(u>>15))*(1.f/4294967296.f);
}
inline float noise(float x,float y){
    int a=int(floorf(x)),b=int(floorf(y));
    float u=x-a,v=y-b;
    u=u*u*(3-2*u);v=v*v*(3-2*v);
    return mix(mix(lattice(a,b),lattice(a+1,b),u),mix(lattice(a,b+1),lattice(a+1,b+1),u),v);
}
// On vertical hedges the two-coordinate projection elongates noise
// in one direction. Use a continuous volume also on the end caps.
inline float foliage(V p,float scale){
    p=p*scale;
    int layer=int(floorf(p.z));
    float t=p.z-layer;
    t=t*t*(3-2*t);
    auto plane=[&](int i){
        uint32_t k=uint32_t(i)*741103597u;
        return noise(p.x+float(k&511u),p.y+float((k>>9)&511u));
    };
    return mix(plane(layer),plane(layer+1),t);
}
inline V sky(V d){
    V color=mix({.93f,.924f,.872f},{.305f,.605f,.852f},sqrtf(clip(d.z*1.73f)));
    float glow=clip(dot(sun,d));
    glow*=glow;glow*=glow;glow*=glow;
    float h=max(.145f,d.z+.183f),x=d.x/h,y=d.y/h;
    float strands=.59f*noise(1.47f*x,2.81f*y)+.24f*noise(3.1f*x,7.9f*y)+.17f*noise(8.8f*x,20.3f*y);
    float high=edge(strands,.57f,.82f)*.41f*edge(d.z,.06f,.28f);
    return mix(color,{.986f,.972f,.929f},high)+V{.16f,.136f,.11f}*glow;
}
// A PKE2 placement is a translation, yaw and a positive uniform scale.
// Keep one buffer and one acceleration structure per repeated component.
// Singletons share mesh zero. No change to the archive or rig format.
struct Mesh {
    vector<V> positions;
    vector<Face> faces;
    vector<uint16_t> index;
    void attach(RTCDevice device,RTCScene scene){
        if(faces.empty())return;
        // FLOAT3 shared buffers need four readable floats at the last vertex.
        size_t count=positions.size();
        positions.push_back({});
        RTCGeometry g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
        if(!g)throw runtime_error("triangle geometry");
        rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,positions.data(),0,12,count);
        rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,faces.data(),0,12,faces.size());
        rtcCommitGeometry(g);
        rtcAttachGeometryByID(scene,g,0);
        rtcReleaseGeometry(g);
    }
};
struct Placement {
    unsigned part;
    V shift;
    float c,s,scale;
    Placement(unsigned part,Inst t):part(part),shift(t.loc),c(cosf(t.yaw)*t.s),s(sinf(t.yaw)*t.s),scale(t.s){}
    V vectorToWorld(V a)const{return {c*a.x-s*a.y,s*a.x+c*a.y,scale*a.z};}
    V point(V a)const{return shift+vectorToWorld(a);}
    void attach(RTCDevice device,RTCScene scene,RTCScene partScene,unsigned id)const{
        const float affine[12]={c,-s,0,shift.x,s,c,0,shift.y,0,0,scale,shift.z};
        RTCGeometry g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_INSTANCE);
        if(!g)throw runtime_error("instance geometry");
        rtcSetGeometryInstancedScene(g,partScene);
        rtcSetGeometryTransform(g,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,affine);
        rtcCommitGeometry(g);
        rtcAttachGeometryByID(scene,g,id);
        rtcReleaseGeometry(g);
    }
};
// Optional PKL1 trailer. Each row is identical to three vec4 uniforms.
// Zero rows denote a room absent from this particular district build.
struct Room {
    array<float,12> q;
    bool valid() const {
        for(float v:q)if(!isfinite(v))return false;
        if(all_of(q.begin(),q.end(),[](float v){return v==0.f;}))return true;
        return q[2]<q[3]&&fabsf(q[4]*q[4]+q[5]*q[5]-1.f)<1e-5f&&
               q[6]<q[7]&&q[8]<q[9]&&q[11]>0.f;
    }
    bool contains(V p,bool meal,float &x,float &y) const {
        if(p.z<=q[2]||p.z>=q[3])return false;
        float u=q[4]*(p.x-q[0])+q[5]*(p.y-q[1]);
        float v=q[4]*(p.y-q[1])-q[5]*(p.x-q[0]);
        if(u<=q[6]||u>=q[7]||v<=q[8]||v>=q[9])return false;
        if(meal?(u<q[10]&&fabsf(v)>=q[11]):(u>q[10]&&u*u+v*v>=q[11]))return false;
        x=u;y=v;return true;
    }
};
static_assert(sizeof(Room)==12*sizeof(float));

struct Source {
    vector<Room> rooms;
    RTCDevice device{};
    RTCScene scene{};
    vector<Material> materials;
    vector<Mesh> meshes{1};
    vector<RTCScene> children;
    vector<Placement> placed{{0,{{},0,1}}};
    const Placement& instance(const RTCHit& hit) const{
        unsigned id=hit.instID[0];
        return placed[id==RTC_INVALID_GEOMETRY_ID?0:id];
    }
    uint16_t material(const RTCHit& hit) const{
        return meshes[instance(hit).part].index[hit.primID];
    }
    V normal(const RTCHit& hit) const{
        // Embree returns object-space Ng. Normalizing after this transform
        // is equivalent to the inverse transpose for our similarity maps.
        return unit(instance(hit).vectorToWorld({hit.Ng_x,hit.Ng_y,hit.Ng_z}));
    }
    vector<View> views;
    vector<float> roll;
    void orient(size_t i,V &right,V &vert) const {
        if(roll.empty())return;
        const float c=cosf(roll[i]),s=sinf(roll[i]);
        const V u=right*c+vert*s;
        vert=vert*c-right*s;right=u;
    }

    template<typename T> static vector<T> read(ifstream &f,size_t n) {
        if(n>50000000)throw runtime_error("oversized array");
        vector<T> result(n);
        f.read(reinterpret_cast<char*>(result.data()),n*sizeof(T));
        if(!f)throw runtime_error("truncated source");
        return result;
    }
    void poses(const string &path){
        ifstream f(path,ios::binary);
        auto h=read<uint32_t>(f,3);
        if(memcmp(h.data(),"PKV1",4)||!h[1]||h[1]>500000||h[2]>1)throw runtime_error("invalid camera header");
        views=read<View>(f,h[1]);
        for(auto &v:views){
            V d=v.target-v.eye;
            if(!isfinite(dot(d,d))||!(d.x*d.x+d.y*d.y>1e-12f)||!isfinite(v.f)||v.f<=0)
                throw runtime_error("invalid perspective camera");
        }
        roll=read<float>(f,h[2]*h[1]);
        for(float a:roll)if(!isfinite(a))throw runtime_error("invalid roll");
        if(f.peek()!=EOF)throw runtime_error("trailing camera data");
    }
    explicit Source(string path,int threads){
        ifstream f(path,ios::binary);
        if(!f)throw runtime_error("cannot open source");
        auto h=read<uint32_t>(f,4);
        // PKER adds an optional signed roll in radians for each survey view.
        const bool tilted=!memcmp(h.data(),"PKER",4);
        if((!tilted&&memcmp(h.data(),"PKE2",4))||!h[1]||h[1]>65536||h[3]>10000)throw runtime_error("invalid header");
        for(auto raw:read<array<unsigned char,4>>(f,h[1])){
            materials.push_back({V{float(raw[0]),float(raw[1]),float(raw[2])}*(1.f/255.f),raw[3]});
        }
        views=read<View>(f,h[2]);
        if(tilted){
            roll=read<float>(f,h[2]);
            for(float a:roll)if(!isfinite(a))throw runtime_error("invalid roll");
        }
        // Bound the actual storage, including placements, before allocating.
        // The old cap now applies to distinct faces; no instance is expanded.
        uint64_t nv=0,nt=0,ni=0,world=0;
        meshes.reserve(h[3]+1);
        for(unsigned j=0;j<h[3];j++){
            auto nh=read<uint32_t>(f,3);
            nv+=nh[0];nt+=nh[1];ni+=nh[2];
            if(!nh[0]||!nh[1]||!nh[2]||nv>48000000||nt>32000000||ni>500000)
                throw runtime_error("invalid mesh counts");
            world+=uint64_t(nh[1])*nh[2];
            auto v=read<V>(f,nh[0]);
            auto t=read<Face>(f,nh[1]);
            auto m=read<uint16_t>(f,nh[1]);
            auto instances=read<Inst>(f,nh[2]);
            for(V p:v)if(!isfinite(dot(p,p)))throw runtime_error("nonfinite point");
            for(auto q:t)if(max({q.a,q.b,q.c})>=v.size())throw runtime_error("vertex index");
            for(uint16_t id:m)if(id>=materials.size())throw runtime_error("material index");
            for(auto& q:instances)if(!(q.s>0.f)||!isfinite(q.s)||!isfinite(q.yaw)||!isfinite(dot(q.loc,q.loc)))
                throw runtime_error("invalid instance");
            if(instances.size()==1){
                Mesh& flat=meshes[0];
                Placement pose(0,instances.front());
                uint32_t base=flat.positions.size();
                for(V a:v)flat.positions.push_back(pose.point(a));
                for(auto q:t)flat.faces.push_back({q.a+base,q.b+base,q.c+base});
                flat.index.insert(flat.index.end(),m.begin(),m.end());
            }else{
                unsigned k=meshes.size();
                meshes.push_back({move(v),move(t),move(m)});
                for(auto q:instances)placed.emplace_back(k,q);
            }
        }
        if(f.peek()!=EOF){
            auto desc=read<uint32_t>(f,2);
            if(memcmp(desc.data(),"PKL1",4)||desc[1]!=7)
                throw runtime_error("invalid lighting header");
            rooms=read<Room>(f,desc[1]);
            for(const auto &room:rooms)if(!room.valid())throw runtime_error("invalid room");
            if(f.peek()!=EOF)throw runtime_error("trailing mesh data");
        }
        string config="threads="+to_string(threads);
        device=rtcNewDevice(config.c_str());
        if(!device)throw runtime_error("no Embree device");
        try{
            scene=rtcNewScene(device);
            if(!scene)throw runtime_error("no Embree scene");
            rtcSetSceneBuildQuality(scene,RTC_BUILD_QUALITY_MEDIUM);
            meshes.front().attach(device,scene);
            children.resize(meshes.size());
            for(unsigned k=1;k<meshes.size();k++){
                children[k]=rtcNewScene(device);
                if(!children[k])throw runtime_error("component scene");
                meshes[k].attach(device,children[k]);
                rtcCommitScene(children[k]);
            }
            for(unsigned j=1;j<placed.size();j++)
                placed[j].attach(device,scene,children[placed[j].part],j);
            rtcCommitScene(scene);
            if(rtcGetDeviceError(device)!=RTC_ERROR_NONE)throw runtime_error("BVH build error");
        }catch(...){release();throw;}
        cerr<<nv<<" source vertices, "<<nt<<" source faces, "<<placed.size()-1<<" instances, "
            <<world<<" triangles, "<<views.size()<<" poses\n";
    }
    void release(){
        if(scene)rtcReleaseScene(scene);
        for(auto g:children)if(g)rtcReleaseScene(g);
        if(device)rtcReleaseDevice(device);
    }
    ~Source(){release();}
    static inline RTCRay ray(V p,V d,float far){
        RTCRay r{};
        r.org_x=p.x;r.org_y=p.y;r.org_z=p.z;
        r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;
        r.tnear=.00167f;r.tfar=far;r.mask=~0u;
        return r;
    }
    inline bool blocked(V p,V d,float far) const {
        auto shadow=ray(p,d,far);
        rtcOccluded1(scene,&shadow);
        return shadow.tfar<0.f;
    }
    // Finite-radius visibility. Near blockers attenuate the skylight
    // more than distant occluders. The directions are in world space so
    // motion introduces no sampling jitter on a fixed surface.
    float localOcclusion(V p,V n,float extent) const {
        V tangent=unit(cross(fabsf(n.z)>.88f?V{.31f,.976f,0}:up,n));
        V right=cross(n,tangent);
        float shade=0;
        for(V q:{V{.88f,.18f,.444f},V{-.81f,-.28f,.518f},
                 V{-.13f,.78f,.613f},V{.097f,-.965f,.235f},V{.14f,.122f,.987f}}){
            V d=unit(tangent*q.x+right*q.y+n*q.z);
            RTCRayHit hit{};hit.ray=ray(p,d,extent);
            hit.hit.geomID=RTC_INVALID_GEOMETRY_ID;
            rtcIntersect1(scene,&hit);
            if(hit.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
                float r=clip(hit.ray.tfar/extent);
                shade+=(1.f-r)*(1.f-.52f*r);
            }
        }
        return shade*.2f;
    }
    V reflect(V p,V d) const {
        RTCRayHit t{};
        t.ray=ray(p,d,335);t.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene,&t);
        if(t.hit.geomID==RTC_INVALID_GEOMETRY_ID)return sky(d);
        V n=normal(t.hit);
        float lighting=.78f+.28f*fabsf(dot(n,sun));
        return materials[material(t.hit)].albedo*lighting;
    }

    // Return -1 outdoors, 0 at the refectory or 1..6 in a lobby.
    int roomAt(V p,float &x,float &y) const {
        for(size_t i=0;i<rooms.size();++i)
            if(rooms[i].contains(p,i==0,x,y))return int(i);
        return -1;
    }
    // Old PKE2 packages before PKL1 stored no room layout. Preserve
    // their original lighting when replaying archived footage.
    static int oldRoom(V p,float &x,float &y) {
        float dx=.99997467f*(p.x+618.182f)+.007117f*(p.y+147.461f);
        float dy=-.007117f*(p.x+618.182f)+.99997467f*(p.y+147.461f);
        bool dining=dx> -2.41f&&dx<26.04f&&fabsf(dy)<22.68f&&p.z>4.174f&&p.z<7.791f;
        bool res=false;
        float ux=0.f,uy=0.f;
        if(p.z>4.212f&&p.z<7.995f&&dx>-76.55f&&dx<4.43f){
            bool west=dx<-39.f;
            float xx=west?-69.16697f:(dy>0.f?-2.94765f:-2.93701f);
            float delta=west?4.88758f:4.23919f;
            ux=(dx-xx)*(west?1.f:-1.f);
            uy=west?min(fabsf(dy-128.2075f),fabsf(dy-84.54043f)):
                    dy>0.f?min(fabsf(dy-128.15202f),fabsf(dy-84.74356f)):
                            min(fabsf(dy+128.82865f),fabsf(dy+86.04647f));
            res=p.z>delta-.024f&&p.z<delta+3.092f&&ux>-7.36f&&uy<12.26f&&
                (ux<=.014f||ux*ux+uy*uy<21.33f);
        }
        if(dining){x=dx;y=dy;return 0;}
        if(res){x=ux;y=uy;return 1;}
        return -1;
    }
    V trace(V o,V d,float footprint,float t,int passes=0) const {
        RTCRayHit r{};r.ray=ray(o,d,11700);
        r.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene,&r);
        if(r.hit.geomID==RTC_INVALID_GEOMETRY_ID)return sky(d);
        V n=normal(r.hit);
        if(dot(n,d)>0)n=n*(-1);
        const float dist=r.ray.tfar;
        V p=o+d*dist;
        const V px=p+n*.002f;
        auto mat=materials[material(r.hit)];
        int m=mat.style;
        V albedo=mat.albedo;
        float u=p.x+.46f*p.z,v=p.y+.76f*p.z;
        float pix=dist*footprint;
        // Interior planes in survey/lecture_site.py. The chamfer around
        // the rear rows keeps both exterior arcades in outdoor light.
        float rx=-.7192801f*(p.x+38.850145f)-.6947202f*(p.y+237.515057f);
        float ry= .6947202f*(p.x+38.850145f)-.7192801f*(p.y+237.515057f);
        bool lecture=fabsf(rx)<8.928f&&ry>-9.51f&&ry<10.144f&&
            ry+fabsf(rx)<14.663f&&.5534f*fabsf(rx)-ry<11.91f&&p.z>-2.734f&&p.z<4.732f;
        // Working frame in survey/siyuan.py, including the small turn of
        // the sign pier. Keep the edge of the room inside its own walls.
        float bx=.99999713f*(p.x+136.2487f)-.00239581f*(p.y+8.56459f);
        float by=.00239581f*(p.x+136.2487f)+.99999713f*(p.y+8.56459f);
        bool reading=bx> -47.66f&&bx<-.54f&&by>30.26f&&by<61.94f&&p.z>4.43f&&p.z<8.59f;
        float localX=0.f,localY=0.f;
        int zone=rooms.empty()?oldRoom(p,localX,localY):roomAt(p,localX,localY);
        bool dining=zone==0,res=zone>0;
        // Four rotating arms of teaching block III. A diffuse daylight
        // estimate inside the reveal keeps the outdoor faces in sun.
        bool atrium=false,lantern=false;
        float ou=0,ov=0,oz=p.z+3.463394f;
        if(fabsf(p.x+147.77f)<16.f&&fabsf(p.y+210.699f)<25.1f&&oz>-.036f&&oz<9.504f){
            ou=.01736648f*(p.x+147.769843f)+.9998492f*(p.y+210.698993f);
            ov=.01736648f*(p.y+210.698993f)-.9998492f*(p.x+147.769843f);
            auto wing=[](float a,float b){
                return a>=3.596f&&a<10.841f&&b<3.537f&&b>min(.026f,a-7.334f);
            };
            lantern=fabsf(ou)+fabsf(ov)<3.742f&&oz>8.318f;
            atrium=oz<8.184f&&((fabsf(ou)<3.618f&&fabsf(ov)<3.618f)||
                    wing(ou,ov)||wing(-ou,-ov)||wing(ov,-ou)||wing(-ov,ou)||
                    (ou>10.726f&&ou<24.397f&&ov>.119f&&ov<3.472f)||
                    (ou< -10.666f&&ou> -21.23f&&ov<-.095f&&ov> -3.498f&&oz>4.31f));
        }
        bool indoor=res||dining||lecture||reading||atrium||(p.z<12&&p.z>-2.8f&&p.x>-16.7f&&p.x<33&&p.y>.27f&&p.y<82);
        float nl=clip(dot(n,sun));
        bool lit=!indoor&&nl>0&&!blocked(px,sun,265);
        float direct=lit?nl:0;
        if(!indoor&&nl>0&&m!=LEAF&&pix<.043f){
            // Additional rays span the apparent solar disk near branches,
            // colonnades and railings. Fade to a single ray at distance.
            V delta=unit(cross(sun,up))*.00371f;
            float spread=(!blocked(px,unit(sun+delta),265)?nl:0.f)
                        +(!blocked(px,unit(sun-delta),265)?nl:0.f);
            direct=mix(direct,(direct+spread)/3.f,1-edge(pix,.013f,.043f));
        }
        float hemi=.674f+.125f*n.z;
        if(m==GRASS&&pix<1.6f){
            float g=noise(u*.52f,v*.57f)-.5f;
            float h=noise(u*8.23f,v*8.03f)-.5f;
            float f=noise(36.31f*u,34.9f*v)-.5f;
            float soil=noise(.185f*u,.225f*v)*.42f+.83f*h;
            albedo=mix(albedo,V{.725f,.618f,.383f},edge(soil,.397f,.876f)*.58f);
            albedo=albedo*(1.f+.273f*g+.17f*h*(1-edge(pix,.03f,.35f))+.226f*f*(1-edge(pix,.01f,.081f)));
        }
        if(m==LEAF){
            float k=(foliage(p,3.38f)-.5f)*.372f;
            if(pix<.146f)k+=(foliage(p,12.64f)-.5f)*.43f*(1-edge(pix,.028f,.146f));
            if(pix<.056f)k+=(foliage(p,33.41f)-.5f)*.477f*(1-edge(pix,.012f,.056f));
            // Soft leaf transmission turns the sun-facing fringe yellow-green.
            albedo=albedo*(1+k);
            hemi=.712f+.11f*n.z;
            direct=.117f+.96f*direct;
            if(lit)albedo=albedo*V{1.06f,1.021f,.96f};
        }
        if(m==WALL&&pix<.18f)albedo=albedo*(.976f+.044f*noise(u*2.3f,v*2.4f));
        if((m==CERAMIC||m==COURSES)&&fabsf(n.z)<.56f){
            float a=dot(p,unit(cross(n,V{0.f,0.f,1.f}))),b=p.z;
            auto seam=[&](float t,float step){
                float z=fabsf(frac(t/step+.5f)-.5f)*step;
                float blur=max(.0008f,pix*.69f);
                float amount=1.f-edge(z,.0023f-blur,.0023f+blur);
                return mix(amount*.0023f/max(blur*.5f,.0023f),.0046f/step,edge(pix,.32f*step,step));
            };
            float w=m==COURSES?.215f:.063f,h=m==COURSES?.066f:.133f;
            float grout=max(seam(a,w),seam(b,h));
            float variation=lattice(int(floorf(a/w)),int(floorf(b/h)))-.5f;
            float dirt=noise(a*1.75f,b*.64f)-.5f;
            float stain=noise(a*.55f,b*.39f)-.5f;
            albedo=albedo*(.982f+.046f*variation*(1.f-edge(pix,.018f,.085f))+
                           .023f*dirt+.019f*stain-.34f*grout);
        }
        // Ground joints are already modelled on two forecourts. A second
        // shader grid there produced interference lines on the approach.
        bool foyer=(fabsf(p.x)<31.84f&&p.y> -32.76f&&p.y< -.02f);
        bool library=bx> -82.6f&&bx<18.68f&&by> -32.96f&&by<30.35f;
        bool jointed=foyer||library||
                     (p.x> -104.4f&&p.x< -25.1f&&fabsf(p.y+272)<27.f);
        bool art=p.x> -298.f&&p.x< -232.f&&fabsf(p.y+355.f)<21.f;
        bool sculpture=p.x> -7.31f&&p.x<12.31f&&p.y> -95.43f&&p.y< -65.94f;
        bool meadow=p.x> -417.f&&p.x< -283.8f&&p.y> -316.f&&p.y< -196.2f;
        bool shuang=p.x> -330.2f&&p.x< -271.5f&&p.y> -176.8f&&p.y< -122.5f;
        jointed=jointed||art||sculpture||meadow||shuang;
        if(m==PAVERS&&pix<.27f&&n.z>.66f){
            float wear=noise(u*.903f,v*.883f)-.5f;
            float grain=noise(u*26.96f,v*34.07f)-.5f;
            float close=1-edge(pix,.009f,.087f);
            albedo=albedo*(1.f+(foyer?.103f:.16f)*wear+(foyer?.086f:.17f)*grain*close);
            if(art){
                float moss=edge(noise(.62f*u,.91f*v)+.44f*grain,.76f,1.39f);
                albedo=mix(albedo,V{.369f,.407f,.223f},moss*.334f);
            }
        }
        if(m==PAVERS&&pix<.19f&&n.z>.66f&&!jointed){
            float g=min(abs(frac(p.x*1.2f)-.5f),abs(frac(p.y*1.2f)-.5f));
            float grout=(1-edge(g,.01f,.018f+pix*.66f))*(1-edge(pix,.011f,.18f));
            albedo=albedo*(1-grout*.165f+.042f*(noise(u*3.11f,v*4.13f)-.5f));
        }
        if((m==ASPHALT||m==CONCRETE)&&pix<1.61f){
            // The same world-space flecks and slab joints remain fixed as
            // the camera moves. Fade fine detail at its sampling limit.
            float a=noise(.38f*u,.61f*v)-.5f;
            float b=noise(3.19f*u,3.34f*v)-.5f;
            float c=noise(u*45.32f,v*42.57f)-.5f;
            float cut=min(abs(frac(u*.24f)-.5f),abs(frac(v*.23f)-.5f));
            float seam=(1-edge(cut,.002f,.005f+pix*.28f))*(1-edge(pix,.021f,.26f));
            float wear=(1-edge(cut,.015f,.084f))*(.39f+.57f*b);
            float stipple=(.26f*c)*(1-edge(pix,.009f,.076f));
            albedo=albedo*(1+.15f*a+.092f*b+stipple-(m==CONCRETE?.16f:0.f)*(seam+.42f*wear));
        }
        if(m==WOOD&&pix<.17f){
            float close=1-edge(pix,.017f,.19f);
            float grain=noise(1.16f*u,33.69f*(p.y+.61f*p.z))-.5f;
            albedo=albedo*(1+.206f*grain*close);
        }
        float warmth=1-edge(sun.z,.24f,.68f);
        V beam=mix({.532f,.493f,.411f},{.629f,.491f,.328f},warmth);
        V color=albedo*(V{.951f,.99f,1.06f}*hemi+beam*direct);
        if(indoor){
            float d0=p.y<16?abs(p.x-1)*.021f:abs(p.x-7)*.0116f;
            if(lecture)d0=.028f*fabsf(rx);
            float light=.765f+.093f*n.z+.137f*clip(1-d0)+.069f*cosf((lecture?ry:p.y)*.61f);
            color=albedo*V{1.14f,1.07f,1.001f}*light;
            if(reading){
                float skylight=edge(by,52.f,61.7f);
                float lanterns=.851f+.066f*n.z+.061f*skylight;
                color=albedo*V{1.031f,1.023f,1.006f}*lanterns;
            }
            if(dining){
                const float dx=localX,dy=localY;
                float pass=edge(dx,21.76f,23.37f);
                float unit=.895f+.068f*n.z+.039f*cosf(dx*1.74533f)*cosf(dy*1.74533f);
                color=albedo*mix(V{1.013f,1.005f,1.028f},V{1.228f,1.072f,.886f},pass)*unit;
                if(m==ALLOY&&p.z>4.91f&&p.z<5.314f)
                    color=color+V{.077f,.072f,.064f}*clip(n.z)*pass;
            }
            if(res){
                const float ux=localX,uy=localY;
                float panel=.033f*cosf(ux*1.958f-.99f)*cosf(uy*1.911f);
                float unit=.836f+.048f*n.z+.061f*edge(ux,-7.f,2.f)+panel;
                color=albedo*V{1.062f,1.041f,.993f}*unit;
            }
            if(atrium){
                float reach=max(fabsf(ou),fabsf(ov));
                float stair=edge(ou,9.5f,13.4f)*(1-edge(oz,2.3f,4.45f));
                float well=1-edge(fabsf(ou)+fabsf(ov),2.334f,6.791f);
                float window=edge(reach,6.f,9.6f)*(1-edge(reach,10.931f,12.614f));
                float upper=edge(oz,3.037f,5.201f);
                float intensity=.653f+.156f*upper+.037f*n.z+.156f*window
                               +(.312f-.104f*upper)*well-.314f*stair;
                color=albedo*mix(V{1.088f,1.021f,.949f},V{1.009f,1.011f,1.042f},well*.86f)
                      *intensity;
                // Polished terrazzo reflects the apertures at grazing
                // angles. The material remains opaque and fully solid.
                if(n.z>.985f&&m==WALL&&oz<4.354f){
                    float close=1-edge(pix,.006f,.046f);
                    float grain=noise(128.f*ou,142.f*ov)-.5f;
                    color=color*(.938f+.361f*grain*close);
                    float a=clip(1.f+dot(n,d));
                    if(pix<.05f&&a>.11f){
                        V mirror=reflect(px,d-n*(2*dot(d,n)));
                        color=mix(color,mirror,(.031f+.117f*a*a)*(1-edge(pix,.034f,.05f)));
                    }
                }
            }
            if(lecture){
                float rim=edge(fabsf(rx)+ry,7.67f,14.31f)*edge(ry,.44f,5.4f);
                color=color*(.907f+.337f*rim);
                if(m==WOOD)color=color*(.942f+.103f*n.z);
                if(m==WINDOW&&ry>0&&p.z<4.47f)color=mix(color,{.927f,.937f,.871f},.71f);
                // Old 1-22_d has patchy wear. Use deterministic, layered
                // variation on the matte grey deck, never on new flooring.
                if(p.z<-2.688f&&n.z>.99f&&albedo.x<.5f&&m==0){
                    float g=noise(rx*2.77f,ry*3.14f),k=noise(rx*10.2f,ry*12.3f);
                    float grain=noise(rx*42.3f,ry*55.7f)-.5f;
                    float wear=edge(.561f*g+.31f*k+.064f*grain,.383f,.463f);
                    color=color*V{1.06f,.919f,.912f}*(.645f+.28f*wear+.269f*grain);
                }
                if(p.z>4.3f&&n.z<-.9f&&m==WOOD){
                    float a=(rx+ry+1.611f)/3.6852f,b=(rx-ry-1.611f)/3.6852f;
                    float u=frac(a+.5f)-.5f,v=frac(b+.5f)-.5f;
                    color=color+V{.257f,.185f,.073f}*expf(-58.f*(u*u+v*v));
                }
            }
            if(m!=BEAM){
                float a=localOcclusion(px,n,2.335f);
                color=color*(1.f-.562f*a);
                if(m==WOOD){
                    V halfDir=unit(unit(V{.49f,-.25f,1.02f})-d);
                    color=color+V{.152f,.139f,.118f}*powf(clip(dot(n,halfDir)),18.f);
                }
            }
        }
        // Preserve the warm tubes, but keep saturated sign lights red.
        if(m==BEAM)color=mat.albedo.y<.5f?mat.albedo:V{1,.956f,.861f};
        if(m==CURTAIN&&passes<2){
            V through=trace(p+d*.008f,d,footprint,t,passes+1);
            V reflection=reflect(px,d-n*(2*dot(d,n)));
            float graz=1.f-clip(-dot(d,n));
            float fresnel=.209f+.63f*graz*graz*graz;
            V tint=through*V{.686f,.786f,.808f};
            color=mix(mix(tint,albedo,.173f),reflection,fresnel);
            if(atrium||lantern){
                V transmitted=through*V{.913f,.964f,.975f}*1.013f;
                if(lantern&&d.z>0)
                    transmitted=mix(transmitted,V{.973f,.988f,1.f},.63f);
                color=mix(transmitted,reflection,.072f+.438f*graz*graz*graz);
            }
        }
        if(m==WATER||m==GLASS||m==WINDOW||m==ALLOY){
            // The sheltered pool in the north-west residence district.
            // Keep local ripples and the grazing reflection without a
            // constant mirror under the hill camera. PKE2 uses sRGB.
            bool yun=m==WATER&&p.x< -675.f&&p.y>76.f&&p.y<149.f;
            if(m==WATER){
                float time=.44f*t;
                float wave=.41f*(noise(p.x*.83f+time,p.y*1.49f)-.5f)+.12f*sinf(3.14f*p.x+.32f*p.y+time);
                if(yun){
                    float shortWave=noise(2.37f*p.x-time,3.18f*p.y+.47f*time)-.5f;
                    n=unit(n+V{.067f*wave+.026f*shortWave,.043f*wave-.017f*shortWave,0});
                    color=color*(.902f+.137f*noise(.213f*p.x,.169f*p.y)+.09f*shortWave);
                }else n=unit(n+V{.19f*wave,.098f*wave,0});
            }
            V bounced=d-n*(2*dot(d,n));
            float weight=m==WATER?.625f:m==GLASS?.369f:m==WINDOW?.238f:.16f;
            if(pix<.42f||m==WATER){
                float b=clip(1.f+dot(d,n));
                V refl=reflect(px,bounced);
                // Schlick curve for water (IOR 1.33), limited for the
                // finite width of the ripples and the display transfer.
                float k=yun?.021f+.827f*b*b*b*b*b:clip(weight+.24f*b*b);
                color=mix(color,refl,k);
            }
            if(lit)color=color+V{1.f,.93f,.86f}*(.3f*powf(clip(dot(sun,bounced)),72.f));
        }
        // Distinguish an actual covered outdoor passage from a glass facade.
        // Four sky directions, local in position and invariant to camera motion.
        bool covered=(!reading&&bx> -65.f&&bx< -12.5f&&by> -.25f&&by<30.51f&&p.z<16.9f)
                 ||(p.x> -83.41f&&p.x< -70.20f&&fabsf(p.y+272.f)<22.66f&&p.z<7.56f)
                 ||(p.x> -262.12f&&p.x< -253.96f&&fabsf(p.y+353.869f)<11.68f&&p.z<5.31f)
                 ||(fabsf(p.x+241.f)<2.47f&&p.y> -340.03f&&p.y< -334.76f&&p.z<1.58f);
        if(covered&&!lit&&m!=BEAM&&pix<.24f){
            float skyOcclusion=0.f;
            for(V q:{V{.48f,.51f,.77f},V{-.46f,.58f,.75f},V{.43f,-.67f,.52f},V{-.37f,-.76f,.53f}}){
                skyOcclusion+=blocked(px,unit(q),27.f)?.092f:0.f;
            }
            float bounce=covered&&p.z<5.f?.119f:0.f;
            // Soft warm return from the paving beneath the portico.
            color=color*(1.f-skyOcclusion)+albedo*V{1.f,.932f,.864f}*bounce;
        }
        if(pix<.099f&&!indoor&&m!=LEAF&&m!=BEAM&&m!=WATER){
            float ao=localOcclusion(px,n,1.73f);
            float fade=1.f-edge(pix,.039f,.098f);
            float strength=.594f-.173f*direct;
            color=color*(1.f-strength*ao*fade);
        }
        float haze=1-expf(-.00064f*max(0.f,dist-25.f));
        if(o.z>80)haze*=.23f;
        V fog{.817f,.861f,.86f};
        // At aerial range a hard primary-ray edge would cut off the hills.
        // Preserve the street approach while fading the unmeasured horizon.
        float distant=edge(dist,2260.f,5750.f);
        if(o.z>80)haze+=distant*(1.f-haze)*.753f;
        color=mix(color,fog,haze);
        return dist<3910.f?color:mix(color,sky(d),edge(dist,3910.f,7350.f));
    }
};
inline uint8_t channel(float f){
    // Film shoulder in display RGB. The palette is already in sRGB.
    float q=1.105f*f-.044f;
    if(q>.82f)q=.82f+.183f*(1-expf(-5.8f*(q-.82f)));
    return static_cast<uint8_t>(clip(q)*255+.5f);
}
struct Cylinder {
    // Fraction of the frame height below the top, then fy/fx. A ratio
    // of zero is the original rectilinear lens. The rig supplies fx.
    float cy=.5f,ratio=0.f;
};
// A crop is an integer window on the original sensor. Its output must
// trace exactly the rays of the same pixels in a full image.
struct Window {
    int width=0,height=0,x=0,y=0;
    void check(int w,int h) const {
        if(w<8||w>8192||h<8||h>4096||width<w||width>32768||height<h||height>32768||
           x<0||y<0||x>width-w||y>height-h)
            throw runtime_error("window outside sensor");
    }
};
// One stratum in each row and each column. This helps nearly horizontal
// court markings without changing the dimensions of their geometry.
// The same sensor pixel sees the same pattern in every window and frame.
inline bool sampleCount(int n){return (n>=1&&n<=4)||n==8||n==16;}
inline array<float,2> strata(int n,int j,int x,int y){
    static constexpr int p2[]={0,1},p3[]={1,2,0},p4[]={1,3,0,2};
    static constexpr int p8[]={3,6,1,4,7,2,5,0};
    static constexpr int p16[]={1,10,5,14,3,8,15,4,11,0,13,6,9,2,7,12};
    int k=n==16?p16[j]:n==8?p8[j]:n==4?p4[j]:n==3?p3[j]:n==2?p2[j]:0;
    // Reflections disperse parallel patterns at shallow oblique edges.
    const unsigned turn=(unsigned(x)*316423u)^(unsigned(y)*160981u);
    if((turn>>2)&1u)k=n-1-k;
    if((turn>>5)&1u)j=n-1-j;
    return {(k+.5f)/n,(j+.5f)/n};
}
vector<unsigned char> frame(const Source&scene,size_t i,int width,int height,int spp,float t,
                            Cylinder lens,Window sensor,bool stratified){
    const View view=scene.views.at(i);
    V forward=unit(view.target-view.eye);
    V right=unit(cross(forward,up)),vert=unit(cross(right,forward));
    scene.orient(i,right,vert);
    float footprint=36.f/view.f/sensor.width;
    if(lens.ratio>0.f&&sensor.width*footprint>6.284f)
        throw runtime_error("cylindrical field exceeds a full revolution");
    vector<unsigned char> rgb(size_t(width)*height*3);
    const float ux[4]={.31f,.76f,.064f,.59f},uy[4]={.122f,.641f,.786f,.38f};
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<height;y++){
        for(int x=0;x<width;x++){
            V sum{};
            for(int j=0;j<spp;j++){
                float a,b;
                if(stratified||spp>4){
                    auto uv=strata(spp,j,x+sensor.x,y+sensor.y);
                    a=uv[0];b=uv[1];
                }else{
                    a=spp==1?.5f:ux[j];b=spp==1?.5f:uy[j];
                }
                float u=(x+sensor.x+a-.5f*sensor.width)*footprint;
                V d;
                if(lens.ratio>0.f){
                    float v=(lens.cy*sensor.height-(y+sensor.y)-b)*footprint/lens.ratio;
                    d=unit(forward*cosf(u)+right*sinf(u)+vert*v);
                }else d=unit(forward+right*u+vert*((.5f*sensor.height-(y+sensor.y)-b)*footprint));
                sum=sum+scene.trace(view.eye,d,footprint,t);
            }
            V color=sum*(1.f/spp);
            int o=(y*width+x)*3;
            rgb[o]=channel(color.x);rgb[o+1]=channel(color.y);rgb[o+2]=channel(color.z);
        }
    }
    return rgb;
}
// Geometric acceptance independent of the rendered colours. A point query uses
// real source triangles. Segment tests are reconciled with shot cuts in scan.py.
struct Closest {
    const Source& scene;
    int material{-1};
    static float edgeDistance2(V a,V b,V p){
        V e=b-a;
        V d=(p-a)-e*clip(dot(p-a,e)/max(1e-20f,dot(e,e)));
        return dot(d,d);
    }
    static float triangleDistance2(V a,V b,V c,V p){
        V n=cross(b-a,c-a);
        float d=dot(p-a,n);
        if(dot(n,n)>1e-19f && dot(cross(b-a,p-a),n)>=0.f&&dot(cross(c-b,p-b),n)>=0.f&&dot(cross(a-c,p-c),n)>=0.f)
            return d*d/dot(n,n);
        return min({edgeDistance2(a,b,p),edgeDistance2(b,c,p),edgeDistance2(c,a,p)});
    }
    static bool update(RTCPointQueryFunctionArguments *args){
        auto self=static_cast<Closest*>(args->userPtr);
        RTCPointQuery& q=*args->query;
        const auto& src=self->scene;
        auto ctx=args->context;
        const auto& pose=src.placed[ctx->instStackSize?ctx->instID[0]:0];
        const auto& geometry=src.meshes[pose.part];
        auto f=geometry.faces[args->primID];
        const auto& v=geometry.positions;
        // q and the shrinking radius are both world-space, including in
        // a child scene. Keep the same distance code for scaled instances.
        float distance=triangleDistance2(pose.point(v[f.a]),pose.point(v[f.b]),pose.point(v[f.c]),{q.x,q.y,q.z});
        if(distance>=q.radius*q.radius)return false;
        q.radius=sqrtf(distance);
        self->material=geometry.index[args->primID];
        return true;
    }
    float lookup(V eye,float radius=3.f){
        material=-1;
        RTCPointQuery q{};
        RTCPointQueryContext ctx{};
        rtcInitPointQueryContext(&ctx);
        q.x=eye.x;q.y=eye.y;q.z=eye.z;q.radius=radius;
        rtcPointQuery(scene.scene,&q,&ctx,update,this);
        return q.radius;
    }
    // profile.py supplies a dense path with the actual tangent in the aim
    // field. Measure support at both feet, not across the camera's gaze.
    void profile(){
        for(size_t i=0;i<scene.views.size();i++){
            const View camera=scene.views[i];
            const V eye=camera.eye;
            const V side=unit(cross(camera.target-eye,up));
            cout<<i;
            for(const float offset:{-.19f,0.f,.19f}){
                RTCRayHit q{};
                q.ray=Source::ray(eye+side*offset-up*.76f,up*(-1.f),2.3f);
                q.ray.tnear=.00001f;
                q.hit.geomID=RTC_INVALID_GEOMETRY_ID;
                rtcIntersect1(scene.scene,&q);
                if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)cout<<" -9 -1 0";
                else{
                    const V normal=scene.normal(q.hit);
                    cout<<" "<<q.ray.tfar-.9f<<" "<<scene.material(q.hit)<<" "<<normal.z;
                }
            }
            float closest=.70f,level=0.f;
            int mat=-1;
            for(int j=0;j<=10;j++){
                const float z=.50f+.12f*j;
                const float d=lookup(eye+up*(z-1.66f),closest);
                if(d<closest){closest=d;mat=material;level=z;}
            }
            cout<<" "<<closest<<" "<<mat<<" "<<level<<" "<<cast(eye,up,4.f)<<"\n";
        }
    }
    float cast(V eye,V direction,float maxDepth) const {
        RTCRayHit q{};
        q.ray=Source::ray(eye,direction,maxDepth);
        q.ray.tnear=0.00001f;
        q.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene.scene,&q);
        return q.hit.geomID==RTC_INVALID_GEOMETRY_ID?maxDepth:q.ray.tfar;
    }
    // Fixed perspective stations are independent stills. Send their
    // first-hit distances and material IDs to framing.py. Keep near
    // objects in the corners separate from an obscured main subject.
    void framing(){
        constexpr int width=33,height=19;
        for(size_t i=0;i<scene.views.size();i++){
            const View c=scene.views[i];
            V dir=unit(c.target-c.eye),side=unit(cross(dir,up)),vertical=unit(cross(side,dir));
            scene.orient(i,side,vertical);
            array<float,2*(1+height*width)> out{};
            out[0]=lookup(c.eye);
            out[1]=float(material);
            for(int j=0;j<height;j++)for(int k=0;k<width;k++){
                const V aim=unit(dir+side*((k/(width-1.f)-.5f)*36.f/c.f)+
                                 vertical*((.5f-j/(height-1.f))*20.25f/c.f));
                RTCRayHit hit{};
                hit.ray=Source::ray(c.eye,aim,11700.f);
                hit.ray.tnear=.00001f;
                hit.hit.geomID=RTC_INVALID_GEOMETRY_ID;
                rtcIntersect1(scene.scene,&hit);
                int at=2*(1+j*width+k);
                out[at]=hit.ray.tfar;
                out[at+1]=hit.hit.geomID==RTC_INVALID_GEOMETRY_ID?-1.f:float(scene.material(hit.hit));
            }
            cout.write(reinterpret_cast<const char*>(out.data()),sizeof(float)*out.size());
        }
        if(!cout)throw runtime_error("cannot write sensor measurements");
    }
    void scan(){
        constexpr int width=33,height=19;
        for(size_t i=0;i<scene.views.size();i++){
            View camera=scene.views[i];
            V eye=camera.eye;
            V dir=unit(camera.target-eye),side=unit(cross(dir,up)),vertical=unit(cross(side,dir));
            scene.orient(i,side,vertical);
            float nearest=lookup(eye);
            int count=0;
            for(int j=0;j<height;j++)for(int k=0;k<width;k++){
                V ray=unit(dir+side*((k/(width-1.f)-.5f)*36.f/camera.f)+vertical*((j/(height-1.f)-.5f)*20.25f/camera.f));
                if(cast(eye,ray,.8f)<.8f)count++;
            }
            float center=cast(eye,dir,2000);
            V delta=scene.views[i?i-1:i].eye-eye;
            float step=sqrtf(dot(delta,delta));
            bool crossed=step>1.e-4f&&cast(eye,unit(delta),step)<step;
            cout<<i<<" "<<nearest<<" "<<material<<" "<<center<<" "<<count/float(width*height)<<" "<<step<<" "<<crossed<<"\n";
        }
    }
};
int main(int argc,char **argv){
    try{
        const bool stratified=argc>=7&&!strcmp(argv[argc-1],"--strata");
        if(stratified)--argc;
        // Different windows on consecutive views, one geometry load.
        // The view index must match the single-frame mode, including
        // elapsed scene time for the moving water.
        if(argc==6&&!strcmp(argv[1],"--details")){
            int spp=stoi(argv[4]),threads=stoi(argv[5]);
            if(!sampleCount(spp)||threads<1||threads>32)throw runtime_error("range");
            omp_set_num_threads(threads);
            Source scene(argv[2],threads);
            scene.poses(argv[3]);
            struct Sample{int w,h;Window sensor;};
            vector<Sample> jobs(scene.views.size());
            for(auto& j:jobs){
                auto& s=j.sensor;
                if(!(cin>>j.w>>j.h>>s.width>>s.height>>s.x>>s.y))
                    throw runtime_error("missing sensor window");
                s.check(j.w,j.h);
            }
            string more;
            if(cin>>more)throw runtime_error("trailing window data");
            for(size_t i=0;i<jobs.size();++i){
                auto& j=jobs[i];
                auto img=frame(scene,i,j.w,j.h,spp,float(i)/24.f,Cylinder{},j.sensor,stratified);
                if(fwrite(img.data(),1,img.size(),stdout)!=img.size())
                    throw runtime_error("short output");
            }
            cerr<<"completed "<<jobs.size()<<" sensor windows\n";
            return 0;
        }
        if((argc==3||(argc==5&&!strcmp(argv[3],"--rig")))&&!strcmp(argv[1],"--profile")){
            Source source(argv[2],2);
            if(argc==5)source.poses(argv[4]);
            Closest{source}.profile();
            return 0;
        }
        if(argc==5&&!strcmp(argv[1],"--framing")&&!strcmp(argv[3],"--rig")){
            Source source(argv[2],2);
            source.poses(argv[4]);
            Closest{source}.framing();
            return 0;
        }
        if(argc==3&&!strcmp(argv[1],"--rooms")){
            Source source(argv[2],2);
            V p;
            while(cin>>p.x>>p.y>>p.z){
                float u=0,v=0;
                int zone=source.roomAt(p,u,v);
                cout<<zone<<" "<<u<<" "<<v<<"\n";
            }
            if(!cin.eof()||!cout)throw runtime_error("invalid lighting sample");
            return 0;
        }
        if((argc==3||(argc==5&&!strcmp(argv[3],"--rig")))&&!strcmp(argv[1],"--depth")){
            Source source(argv[2],1);
            if(argc==5)source.poses(argv[4]);
            Closest{source}.scan();
            return 0;
        }
        string rig;
        Cylinder lens;
        Window sensor;
        const bool crop=argc>=14&&!strcmp(argv[argc-5],"--window");
        if(crop){
            sensor={stoi(argv[argc-4]),stoi(argv[argc-3]),stoi(argv[argc-2]),stoi(argv[argc-1])};
            argc-=5;
        }
        if(argc>=12&&!strcmp(argv[argc-3],"--cylinder")){
            lens.cy=stof(argv[argc-2]);
            lens.ratio=stof(argv[argc-1]);
            if(!(lens.cy>=0.f&&lens.cy<=1.f&&lens.ratio>=.25f&&lens.ratio<=4.f))
                throw runtime_error("cylindrical centre or pixel ratio out of range");
            argc-=3;
        }
        if((argc==11||argc==14)&&!strcmp(argv[argc-2],"--rig")){
            rig=argv[argc-1];
            if(rig.empty())throw runtime_error("empty rig name");
            argc-=2;
        }
        if(argc!=9&&argc!=12)throw runtime_error("film SOURCE WIDTH HEIGHT SPP THREADS FIRST LAST FPS [SUN_X SUN_Y SUN_Z] [--rig CAMERAS] [--cylinder CY_OVER_HEIGHT FY_OVER_FX] [--window FULL_WIDTH FULL_HEIGHT LEFT TOP] [--strata]");
        if(argc==12){
            sun=unit({stof(argv[9]),stof(argv[10]),stof(argv[11])});
            if(!(sun.z>.069f))throw runtime_error("Use a daytime sun above four degrees");
            cerr<<"sun "<<sun.x<<" "<<sun.y<<" "<<sun.z<<"\n";
        }
        int width=stoi(argv[2]),height=stoi(argv[3]),spp=stoi(argv[4]),threads=stoi(argv[5]);
        int first=stoi(argv[6]),end=stoi(argv[7]);float fps=stof(argv[8]);
        if(width<8||width>8192||height<8||height>4096||!sampleCount(spp)||threads<1||threads>32||fps<1)throw runtime_error("range");
        if(!crop)sensor={width,height,0,0};
        sensor.check(width,height);
        omp_set_num_threads(threads);
        Source scene(argv[1],threads);
        if(!rig.empty()){
            scene.poses(rig);
            cerr<<"using "<<scene.views.size()<<" external poses\n";
        }
        if(first<0||end>int(scene.views.size())||first>=end)throw runtime_error("frames");
        auto start=chrono::steady_clock::now();
        for(int i=first;i<end;i++){
            auto img=frame(scene,i,width,height,spp,i/fps,lens,sensor,stratified);
            if(fwrite(img.data(),1,img.size(),stdout)!=img.size())throw runtime_error("short output");
            if((i-first)%24==0||i+1==end){
                double elapsed=chrono::duration<double>(chrono::steady_clock::now()-start).count();
                cerr<<"frame "<<i<<"/"<<(end-1)<<" elapsed "<<elapsed<<"s average "<<elapsed/(i-first+1)<<"s\n";
            }
        }
    }catch(const exception&e){cerr<<e.what()<<"\n";return 1;}
}
