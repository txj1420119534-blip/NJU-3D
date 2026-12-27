// CPU motion dailies. One primary per subpixel, hard key, procedural fill and
// screen-space contact shadows. Mesh data comes from a trusted local blend export.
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
        u32 nv=count(),nt=count();
        if(!nv||!nt)throw std::runtime_error("Empty mesh");
        n+=nt;
        RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
        read(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,nv),nv*12);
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
    rtcCommitScene(scene);
    if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)throw std::runtime_error("Acceleration structure error");
    fprintf(stderr,"Loaded %zu unique triangles %zu instances\n",n,refs.size());
}
RTCRayHit trace(V o,V dir,float limit=860.f){
    RTCRayHit q;
    q.ray={o.x,o.y,o.z,.0008f,dir.x,dir.y,dir.z,0,limit,~0u,0,0};
    q.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene,&q);
    return q;
}
const V sun=unit({.69f,-.81f,.795f});
const V mist={.81f,.847f,.905f};
V sky(V d){
    float h=max(0.f,d.z);
    float u=d.x/(h+.09f),v=d.y/(h+.09f);
    float clouds=fade(3*(.51f*noise(u,v)+.3f*noise(u*4,v*4)+.19f*noise(u*16,v*16)-.48f));
    V upper=mix({.20,.455,.76},{1.19,1.18,1.2},clouds);
    return mix({1.18,1.20,1.26},upper,fade(h*1.75f)) + V{1,.64,.35}*powf(sat(dot(sun,d)),14)*2;
}
V surface(Material m,V p,V n,float t,V d,float lit){
    V c=m.color;
    float near=1-fade(t*.02f);
    float u=.98743f*p.x+.15805f*p.y,v=.98743f*p.y-.15805f*p.x;
    bool floor=fabsf(n.z)>.65;
    float a=floor?u:(fabsf(n.y)>fabsf(n.x)?u:v),b=floor?v:p.z;
    float ns=noise(1.77f*a,1.77f*b)-.5f;
    float grit=noise(36*a,36*b)-.5f;
    if(m.mode==3&&!floor){
        float y=b*13,x=a*3.93f+floorf(y)*.5f;
        float j=max(fabsf(fract(y)-.5f)*2,1-(.5f-fabsf(fract(x)-.5f))*6);
        c=c*(.85f+hash(floorf(x),floorf(y))*.29f+.183f*ns+.19f*grit);
        c=mix(c,{.41,.39,.34},near*fade((j-.855f)*10)*.72f);
    }else if(m.mode==4||m.mode==9){
        float x=a*1.42f,y=b*2.3f;
        float edge=max(fabsf(fract(x)-.5f),fabsf(fract(y)-.5f));
        c=c*(.9f+.15f*ns+.17f*grit+.15f*hash(floorf(x),floorf(y))-.24f*near*fade((edge-.481f)*60));
    }else if(m.mode==5){
        c=c*(.67f+.4f*noise(.21f*a,.22f*b)+.34f*ns+.56f*grit);
    }else if(m.mode==7){
        c=c*(1.25f+.34f*noise(14*a,b*.54f)+.18f*sinf(a*190+ns*6)+.19f*grit);
    }else if(m.mode==10){
        c=c*(.92f+.21f*ns+.11f*sinf(a*48)+.086f*grit);
    }else if(m.mode==2){
        V r=d-n*(2*dot(n,d));
        float refl=.19f+.4f*sq(1+dot(d,n));
        return mix(c*1.18f,r.z>0?sky(r):V{.082,.124,.069},refl*(.43f+.57f*fade((r.z+.14f)*4)));
    }else c=c*(1+.092f*ns+.07f*grit);
    float facing=sat(dot(n,sun));
    if(m.mode==1)facing=.36f+.59f*fabsf(dot(n,sun));
    V amb=V{.36f,.446f,.573f}*(.72f+.3f*n.z);
    V light=amb+V{1.59,1.325,.98}*(lit*facing);
    float spec=0;
    if(m.mode==8) return c*3;
    if(m.mode==6 || m.mode==7 || m.mode==9){
        float h=sat(dot(unit(sun-d),n));
        spec=powf(h,38)*lit*(m.mode==6?.78f:.092f);
    }
    if(v>-11.86f && v<10 && fabsf(u)<15 && p.z<5.8f){
        float warmth=fade((v+11.86f)*1.48f)*fade((10-v)*.5f);
        float lamp=1/(.84f+sq(fabsf(u)-1.4f)+sq(fabsf(v+5)-3)*.83f+sq(p.z-3.17f));
        light=light+V{1,.68f,.39f}*(warmth*(.33f+lamp*2.5f));
    }
    if(m.mode==6&&p.y<-340)light=light+V{1,.87,.63}*.91f;
    if(m.mode==1)light=light*V{1.03f,1.01f,.91f};
    return c*light+V{1,.88,.73}*spec;
}
Pixel sample(V eye,V d){
    auto q=trace(eye,d);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return {{},{},sky(d),999};
    float t=q.ray.tfar;
    V p=eye+d*t;
    auto &r=refs[q.hit.instID[0]];
    V g={q.hit.Ng_x,q.hit.Ng_y,q.hit.Ng_z};
    V n=unit({dot(g,r.norm[0]),dot(g,r.norm[1]),dot(g,r.norm[2])});
    if(dot(n,d)>0)n=n*(-1);
    auto m=palette[meshes[r.mesh].slots[q.hit.primID]];
    float lit=0;
    if(dot(n,sun)>0 || m.mode==1){
        V o=p+n*(dot(n,sun)>0?.0011f:-.0011f);
        RTCRay rq{o.x,o.y,o.z,.001f,sun.x,sun.y,sun.z,0,88.f,~0u,0,0};
        rtcOccluded1(scene,&rq);
        lit=rq.tfar>0;
    }
    return {p,n,surface(m,p,n,t,d,lit),t};
}
unsigned char tone(float x){
    // Filmic shoulder, encoded approximately sRGB.
    x*=.72f;
    x=(x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f);
    return int(255*sqrtf(sat(x))+.5f);
}
void render(Shot shot,int w,int h){
    float yaw=shot.yaw*.017453293f,pitch=shot.pitch*.017453293f;
    V right{cosf(yaw),sinf(yaw),0},flat{-right.y,right.x,0},axis{0,0,1};
    V fwd=flat*cosf(pitch)+axis*sinf(pitch),up=axis*cosf(pitch)-flat*sinf(pitch);
    vector<Pixel> buf(w*h);
    vector<uint8_t> rgb(w*h*3);
    float scale=36.f/(shot.lens*w);
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<h;y++){
        V row=fwd+up*((h*.5f-y-.5f)*scale);
        for(int x=0;x<w;x++){
            buf[y*w+x]=sample(shot.eye,unit(row+right*((x+.5f-w*.5f)*scale)));
        }
    }
    #pragma omp parallel for
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=y*w+x;
        auto &p=buf[i];
        V c=p.c;
        if(p.dist<900){
            float ao=0,weight=0;
            const int ring[][2]={{1,0},{-1,0},{0,-1},{0,1},{2,2},{-2,2},{-2,-2},{2,-2},
               {6,2},{-6,-2},{-2,6},{2,-6},{7,-8},{-7,8},{8,7},{-8,-7},{18,0},{-18,0},{0,18},{0,-18}};
            for(auto &pt:ring){
                int a=x+pt[0],b=y+pt[1];if(a<0||b<0||a>=w||b>=h)continue;
                auto &o=buf[b*w+a];weight+=1;
                if(o.dist>900||fabsf(p.dist-o.dist)>2)continue;
                V v=o.pos-p.pos;
                float r2=dot(v,v);
                ao+=sat(dot(v,p.n)/sqrtf(r2+1e-6f)-.044f)/(1+r2*1.5f);
            }
            c=c*max(.23f,1-ao*2.52f/max(1.f,weight));
            c=mix(c,mist,1-expf(-.00125f*p.dist));
        }
        float fadeLens=1-.49f*(sq(float(x)/w-.5f)+sq(float(y-h/2)/w));
        c=c*fadeLens;
        rgb[3*i]=tone(c.x);rgb[3*i+1]=tone(c.y);rgb[3*i+2]=tone(c.z);
    }
    // Local edge filter. Keep fine texture in flat regions, soften subpixel foliage.
    vector<uint8_t> aa=rgb;
    #pragma omp parallel for
    for(int y=1;y<h-1;y++)for(int x=1;x<w-1;x++){
        int i=(y*w+x)*3;
        auto luma=[&](int p){return (rgb[p]+2*rgb[p+1]+rgb[p+2])*.25f;};
        int v=w*3;
        float a=luma(i-v),b=luma(i+v),c=luma(i-3),d=luma(i+3),m=luma(i);
        float span=max(max(a,b),max(c,d))-min(min(a,b),min(c,d));
        float amount=.47f*fade((span+fabsf(m-(a+b+c+d)*.25f)-10)*.02f);
        float along=(fabsf(a-b)+8)/(fabsf(a-b)+fabsf(c-d)+16);
        for(int k=i;k<i+3;k++){
            float smooth=(rgb[k-3]+rgb[k+3])*along+(rgb[k-v]+rgb[k+v])*(1-along);
            aa[k]=uint8_t(rgb[k]*(1-amount)+.5f*amount*smooth+.5f);
        }
    }
    if(fwrite(aa.data(),1,aa.size(),stdout)!=aa.size())throw std::runtime_error("pipe failed");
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
int main(int argc,char** argv){
    if(argc!=8){fprintf(stderr,"motion scene.geo poses.txt width height start stop step > raw.rgb (zero-based, stop excluded)\n");return 1;}
    int w=std::stoi(argv[3]),h=std::stoi(argv[4]),start=std::stoi(argv[5]),stop=std::stoi(argv[6]),step=std::stoi(argv[7]);
    double t0=omp_get_wtime();
    load(argv[1]);
    vector<Shot> seq;std::ifstream f(argv[2]);Shot s;
    while(f>>s.eye.x>>s.eye.y>>s.eye.z>>s.yaw>>s.pitch>>s.lens)seq.push_back(s);
    if(step<1||start<0||stop>int(seq.size())||start>=stop||w<2||h<2)return 2;
    if(step==1)check(seq);
    else {try{check(seq);}catch(std::exception &e){fprintf(stderr,"Proof only: %s\n",e.what());}}
    fprintf(stderr,"Ready %.2f s\n",omp_get_wtime()-t0);
    for(int i=start;i<stop;i+=step){
        double t=omp_get_wtime();render(seq[i],w,h);
        if(step!=1||i%12==0)fprintf(stderr,"frame %d %.3fs  total %.1fs\n",i+1,omp_get_wtime()-t,omp_get_wtime()-t0);
    }
    rtcReleaseScene(scene);for(auto &m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
    return 0;
}
