// Count opaque, near-field samples on the viewer's own ray gate. Shared
// geometry includes the full assembled scene. The fixed pose tests do not
// take place in a moving lift. Material masks match the film renderer.
#define SUZHOU_INDEX_ONLY
#include "../atlas/pick.cpp"
#include <iomanip>

int main(int argc,char** argv){
    if(argc!=3)return 2;
    threads=1;
    load(argv[1],argv[2]);
    const Index parts(argv[1],argv[2]);
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::cout<<std::setprecision(8);
    V p; float a,b,aspect;
    int serial,n=0;
    while(std::cin>>serial>>p.x>>p.y>>p.z>>a>>b>>aspect){
        if(serial!=++n||!(aspect>0.f&&aspect<5.f)||!std::isfinite(a+b+p.x+p.y+p.z))return 3;
        const V d={std::sin(a)*std::cos(b),std::cos(a)*std::cos(b),std::sin(b)};
        const V right=unit(cross(d,UP)),up=unit(cross(right,d));
        const float w=18.f/21.5f*std::min(1.f,std::sqrt(aspect/.86f)),h=w/aspect;
        // 25 x 15 bin centres with a 9 x 5 central window. Range to the
        // first opaque hit is measured along each ray, capped at 50 metres.
        unsigned m=0,k=0,central=0,near=0,oblique=0,slot=0;
        float axis=50,visible=0;
        int mat=-1;
        for(int y=-7;y<=7;y++)for(int x=-12;x<=12;x++){
            Hit hitdata;
            V u=unit(d+right*(w*x/12.5f)+up*(h*y/7.5f));
            bool found=hit(p,u,hitdata,1,50.f);
            float t=found?hitdata.dist:50.f;
            bool close=t<1.5f;
            if(!x&&!y&&found){axis=t;slot=parts.find(hitdata);mat=hitdata.mat;}
            m+=t<.9f;
            k+=close;
            oblique+=t<2.f;
            if(abs(x)<=4&&abs(y)<=2){
                near+=t<.9f;
                central+=close;
                visible+=std::min(6.f,t);
            }
        }
        std::cout<<serial<<' '<<axis<<' '<<slot<<' '<<mat<<' '<<m<<' '<<k<<' '<<oblique
                 <<' '<<near<<' '<<central<<' '<<visible/45.f<<'\n';
    }
    rtcReleaseScene(world);rtcReleaseDevice(device);
    std::cerr<<"positions "<<n<<" rays "<<(375ll*n)<<"\n";
    return n>0&&std::cin.eof()&&std::cout?0:4;
}
