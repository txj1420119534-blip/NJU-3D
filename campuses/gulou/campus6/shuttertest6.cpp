// Sample the same pose function and the same float vertices used in the
// moving Embree layer. Usage: NJU_RIDER=... ./shuttertest <pitch in mm>
#define NJU_LANE6
#define NJU_PORTRAIT
#include "cinema6.hpp"
using namespace Negative6;
using Riding6::Pose;

double rotationError(const Pose& m){
    double worst=0.;
    for(int a=0;a<3;a++)for(int b=0;b<=a;b++){
        double x=0.;
        for(int k=0;k<3;k++)x+=double(m.q[a][k])*m.q[b][k];
        worst=max(worst,std::abs(x-(a==b?1.:0.)));
    }
    return worst;
}

int main(int argc,char** argv){
    using namespace Riding6;
    const File f;
    if((argc!=2&&argc!=3)||f.count!=121||f.start!=540||f.stop!=870)return 2;
    const bool control=argc==3&&std::string(argv[2])=="--control";
    if(argc==3&&!control)return 2;
    float pitch=std::stof(argv[1])*.001f;
    if(!(pitch>.01259f&&pitch<.01261f))return 3;
    double worst=0;
    float frameGap=0,openGap=0,hub=0,sag=0;
    unsigned gaps=0,n=0;
    const V anchor[]={{-.535f,0,.331f},{.535f,0,.331f},{-.094f,0,.294f}};
    const V centre=control?anchor[0]:V{};
    for(unsigned j=1;j<=330;j++){
        auto now=f.poses.data()+j*f.count,prev=now-f.count;
        auto after=j==330?prev:now+f.count;
        V last{};
        for(unsigned step=0;step<5;step++){
            std::array<Pose,121> at{};
            for(unsigned k=0;k<121;k++){
                at[k]=OpenGate::phase(now+k,prev+k,after+k,step);
                worst=max(worst,rotationError(at[k]));
                n++;
            }
            // Between two steps Embree interpolates the vertex positions
            // linearly. By convexity these checks also bound the pin gap
            // on the complete interval, not only at the five samples.
            for(unsigned i=21;i<121;i++){
                V end=at[i].point({pitch,0,0});
                V next=at[i==120?21:i+1].point({});
                float gap=len(end-next)*1000.f;
                if(step==2)frameGap=max(frameGap,gap);
                openGap=max(openGap,gap);
                gaps++;
            }
            for(int j=0;j<3;j++){
                V q=at[1+j].point(control?anchor[j]:V{});
                hub=max(hub,len(q-at[0].point(anchor[j]))*1000.f);
            }
            V axle=at[1].point(centre);
            // Halfway between keys, estimate chord error at the
            // outside of the rear tyre in the hub's own frame.
            V spoke=at[1].point(centre+V{0,0,.331f})-axle;
            if(step)sag=max(sag,std::abs(.331f-len((spoke+last)*.5f))*1000.f);
            last=spoke;
        }
    }
    printf("{\"frames\":330,\"shutter\":136,\"poses\":%u,\"pins\":%u,"
           "\"centre_mm\":%.7f,\"open_mm\":%.7f,\"orthogonality\":%.9g,"
           "\"axle_mm\":%.7f,\"tyre_chord_mm\":%.7f}\n",
           n,gaps,frameGap,openGap,worst,hub,sag);
    if(worst>2.e-6||frameGap>.12f||openGap>.5f||hub>.1f||sag>.2f)return 1;
    return 0;
}
