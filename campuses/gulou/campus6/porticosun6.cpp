// Directional-light survey. Keep the inspected camera and building in place.
// No exposure or albedo estimate. See porticosun6.py for site and frame IDs.
#include "cinema6.hpp"
#include <fstream>
struct RaySample {
    V origin,normal;
    int band;
};
int main(int argc,char** argv){
    if(argc!=4){fprintf(stderr,"porticosun6 survey.geo instances.txt camera.txt\n");return 2;}
    load(argv[1]);
    std::ifstream f(argv[2]),track(argv[3]);
    Gate6 shot;
    if(!f||!track||!camera6(track,shot))return 3;
    std::vector<bool> keep(refs.size(),false);
    int k=-1;
    while(f>>k)keep.at(k)=true;
    for(unsigned i=0;i<refs.size();i++)if(!keep[i]){
        auto g=rtcGetGeometry(scene,i);
        if(!g)throw std::runtime_error("Unknown instance");
        rtcDisableGeometry(g);rtcCommitGeometry(g);
    }
    rtcCommitScene(scene);
    if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)return 4;
    const int w=256,h=108;
    Lens a(shot.pose,w);
    std::vector<RaySample> hits;
    int total[6]={};
    for(int y=0;y<h;++y)for(int x=0;x<w;++x){
        V d=unit(a.fwd+a.up*((h*.5f-y-.5f)/a.focal)+a.right*((x+.5f-w*.5f)/a.focal));
        auto q=trace(a.eye,d);
        if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)continue;
        V n=worldNormal(q,d);
        auto surface=a.eye+d*q.ray.tfar;
        if(q.ray.tfar>8.8||surface.z<.73f)continue;
        // Outer ivy, flanking columns and the apron at the base.
        int band=x<54?0:x<101?1:x<156?2:x<202?3:4;
        if(y>=93)band=5;
        hits.push_back({surface+n*.00175f,n,band});
        total[band]++;
    }
    for(int n:total)if(!n)return 5;
    printf("azimuth,elevation,ivy_w,pier_w,portal,pier_e,ivy_e,steps\n");
    for(int elev=12;elev<=39;elev+=3)for(int az=-72;az<=-9;az+=3){
        float h0=elev*.01745329252f,a0=az*.01745329252f;
        V sun{cosf(h0)*sinf(a0),-cosf(h0)*cosf(a0),sinf(h0)};
        int count[6]={};
        for(auto& p:hits){
            if(dot(sun,p.normal)<.05f)continue;
            auto q=trace(p.origin,sun,71.0f);
            if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)count[p.band]++;
        }
        printf("%d,%d",az,elev);
        for(int j=0;j<6;j++)printf(",%.5f",double(count[j])/total[j]);
        printf("\n");
    }
    return 0;
}
