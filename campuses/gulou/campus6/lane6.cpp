// In-camera sampling for the 4K cyclist film, 24 fps.
// A sample time is shared by the camera ray, rider, leaves and shadows.
// Campus wind and the scattered-light grid are held at the frame centre.
#define NJU_LANE6
#define NJU_PORTRAIT
#include "cinema6.hpp"
#include <filesystem>
using namespace Negative6;
#include "air6.hpp"

namespace Negative6 {
#include "iris6.hpp"
struct RoadCamera:Frame6 {
    struct Rate{V eye,fwd,up,right;};
    Rate before,after;
    bool haze;
    Mist6::Air air;
    mutable Iris6::Field aperture;
    mutable vector<History> exposed;
    static float density(int clip){
        const float fog[]={.00057f,.00112f,.00325f,.00255f,.00205f,0.f,.00037f};
        if(clip<0||clip>6)throw std::runtime_error("Unrecognised road setup");
        return fog[clip];
    }
    Rate rate(const Lens& other,float sign)const{
        auto slope=[&](V a,V b){return (a*(1.f/other.focal)-b*(1.f/lens.focal))*sign;};
        return {(other.eye-lens.eye)*sign,(other.fwd-lens.fwd)*sign,
                slope(other.up,lens.up),slope(other.right,lens.right)};
    }
    RoadCamera(const Gate6& g,int w,int h,int i,const vector<Gate6>& seq):
        Frame6(g,w,h),haze(density(g.cut)>0.f),
        air(*this,density(g.cut),w>=1920?122:62,w>=1920?80:40){
        int a=i>0&&seq[i-1].cut==g.cut?i-1:i;
        int b=i+1<int(seq.size())&&seq[i+1].cut==g.cut?i+1:i;
        // The shutter never samples across an edit. Use the one-sided
        // velocity of this shot when the neighbouring shot is different.
        before=rate(Lens(seq[a==i?b:a].pose,w),a==i?1.f:-1.f);
        after=rate(Lens(seq[b==i?a:b].pose,w),b==i?-1.f:1.f);
    }
    // The projected solar disc is much wider than a texel at the
    // cyclist. Gather angular visibility only, never neighbouring paint
    // or texture. Keep the fingers, straps and wheel silhouettes separate.
    V penumbra(const vector<Pixel>& hits,const MotionTag* tags,int x,int y)const{
        const int i=y*w+x;
        const auto& r=tags[i];
        const auto& p=hits[i];
        if(!r.component||max6(r.key)<.017f)return p.c;
        float weight=.674f,light=r.visibility*weight;
        const float tol=.0045f+2.21f*p.dist/lens.focal;
        for(int v=max(-2,-y);v<=min(2,h-y-1);v++){
            for(int u=max(-2,-x);u<=min(2,w-x-1);u++){
                int j=i+v*w+u;
                if(tags[j].component!=r.component)continue;
                float similarity=dot(p.n,hits[j].n);
                if(similarity<.749f)continue;
                // Tangent-plane agreement rejects a disconnected piece
                // even when the colours or smoothing normals are similar.
                V gap=hits[j].pos-p.pos;
                float pane=dot(p.n,gap);
                float a=sat(1.f-sq(pane/tol))*sat(4.f*(similarity-.749f))/
                              (1.f+.25f*(u*u+v*v));
                weight+=a;
                light+=tags[j].visibility*a;
            }
        }
        return p.c+r.key*(light/weight-r.visibility);
    }
    void expose(float dx,float dy,float ax,float ay,float px,float py,vector<Pixel>& buf,
                vector<History>& light,int j,MotionTag* tag,float lag,int strata)const{
        if(w%8)throw std::runtime_error("Lane width must be divisible by eight");
        const int k=j%strata;
        const float inv=1.f/lens.focal;
        const float invZ=1.f/camera.focus;
        const float phase=float(j/strata);
        #pragma omp parallel for schedule(dynamic,2)
        for(int y=0;y<h;y++){
            float Y=h*.5f-y-.5f-dy;
            V row=lens.fwd+lens.up*(Y*inv);
            V lo=before.fwd+before.up*Y,hi=after.fwd+after.up*Y;
            for(int x=0;x<w;x+=8){
                Fan6 rays;
                float time[8];
                for(int i=0;i<8;i++){
                    int u=x+i;
                    float X=u+.5f+dx-w*.5f;
                    float random=hash(u*31-50,y*17+18);
                    float scramble=fract(random+phase*.45219431f+k*.738917f);
                    float t=(k+scramble)/strata;
                    time[i]=t;
                    float offset=(2.f*t-1.f)*OpenGate::half;
                    const Rate& r=offset>=0.f?after:before;
                    V ray=row+lens.right*(X*inv)
                          +((offset>=0.f?hi:lo)+r.right*X)*offset;
                    float spin=fract(.06711056f*u+.00583715f*y);
                    float angle=6.2831853f*fract(52.982f*spin+float(j%61)*.61803399f);
                    float c=cosf(angle),s=sinf(angle);
                    // Angular jitter and radial area are independent of
                    // shutter stratum. Rotate annuli within each exposure.
                    int permuted=(k+int(hash(u-411,y+39)*strata))%strata;
                    float ring=Iris6::radiusRatio(u,y,j-k+permuted,strata,px,py);
                    V p=(lens.right*(px*c-py*s)+lens.up*(py*c+px*s))*(pupil*ring);
                    rays.origin[i]=lens.eye+r.eye*offset+p;
                    rays.dir[i]=unit(ray-p*invZ);
                    rays.ax[i]=ax*c+ay*s;rays.ay[i]=-ax*s+ay*c;
                }
                rays.probe();
                rays.sunlight();
                for(int i=0;i<8;i++){
                    OpenGate::shutter=time[i];
                    auto q=rays.at(i);
                    int a=y*w+x+i;
                    buf[a]=sample(rays.origin[i],rays.dir[i],rays.ax[i],rays.ay[i],
                                  tag+a,lag,&q,rays.visible(i));
                }
            }
            OpenGate::shutter=.5f;
        }
        bool wide=pupil*lens.focal*invZ>1.65f;
        if(wide)exposed.resize(w*h);
        auto& base=wide?exposed:light;
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=w*y+x;
            const auto& hit=buf[i];
            float z=hit.dist;
            V c=hit.c;
            if(z<90.f)c=mix(c,ambient(buf,w,h,x,y,lens),.906f*fade((90.f-z)*.028f));
            if(tag[i].component){
                V target=penumbra(buf,tag,x,y);
                V gain=target-hit.c;
                float f=min(1.f,max(.24f,luma6(c)/max(.001f,luma6(hit.c))));
                c=mx6(c+gain*f,V{});
            }
            if(haze){
                float u=x+.5f+dx,v=y+.5f+dy;
                V d=unit(lens.fwd+lens.right*((u-w*.5f)*inv)+lens.up*((h*.5f-v)*inv));
                c=air.scatter(c,d,air.at(u,v,z));
            }
            base[i]={c,z};
        }
        if(wide){
            aperture.measure(buf,w,h,lens,pupil,camera.focus);
            #pragma omp parallel for schedule(static)
            for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                int i=w*y+x;
                light[i]={aperture.reconstruct(exposed,w,h,x,y,base[i].rgb),base[i].depth};
            }
        }
    }
};
}

void output6(const vector<uint8_t>& b){
    if(fwrite(b.data(),1,b.size(),stdout)!=b.size()||fflush(stdout))throw std::runtime_error("Frame write");
}
double stamp(){return omp_get_wtime();}
#include "transport6.hpp"

int main(int argc,char** argv){
    if(argc<10)return 1;
    const int w=std::stoi(argv[4]),h=std::stoi(argv[5]);
    if(w%128||w<256||w>4096||w*27!=64*h)return 2;
    std::ifstream src(argv[3]);
    vector<Gate6> seq;
    Gate6 gate;
    while(camera6(src,gate))seq.push_back(gate);
    if(seq.size()!=576)return 3;
    load(argv[1]);
#ifdef NJU_STRIPE6
    Stripe6::set();
#endif
    atlas(argv[2]);skylight(argv[6]);lights(argv[7]);
    Finish6::read((std::filesystem::path(argv[1]).parent_path()/"film.bin").c_str());
    identify(argv[1]);
    fprintf(stderr,"Loaded %dx%d, %zu poses. Exposure angle %.3f degrees.\n",w,h,seq.size(),OpenGate::half*720.f);
    if(std::string(argv[8])=="probe"){
        for(int i=9;i<argc;i++){
            int f=std::stoi(argv[i]);
            if(f<0||f>=int(seq.size()))return 4;
            motion6(seq,f,1,w,h,0);
        }
    }else{
        if(argc!=10)return 5;
        int first=std::stoi(argv[8]),count=std::stoi(argv[9]);
        if(first<0||count<1||first>int(seq.size())-count)return 6;
        motion6(seq,first,count,w,h,8);
    }
    rtcReleaseScene(scene);
    for(auto& mesh:meshes)rtcReleaseScene(mesh.scene);
    rtcReleaseDevice(dev);
    return 0;
}
