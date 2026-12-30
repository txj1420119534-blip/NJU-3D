// Reuse the film reader and its full Embree instance scene. The browser's
// local walk ignores purely decorative objects. Check the actual model here.
#define main film_main_unused
#include "../film/preview.cpp"
#undef main

int main(int argc,char **argv){
    if(argc!=3)return 2;
    threads=1;
    load(argv[1],argv[2]);
    std::ios::sync_with_stdio(false);std::cin.tie(nullptr);
    int a,b,sequence;
    V eye;
    V directions[12];
    for(int i=0;i<12;++i){
        float angle=i*PI/6;
        directions[i]={std::cos(angle),std::sin(angle),0};
    }
    std::cout<<"a,b,step,x,y,z,clearance,side,above,floor,top,under\n";
    std::cout.precision(8);
    while(std::cin>>a>>b>>sequence>>eye.x>>eye.y>>eye.z){
        Hit h;int side=-1,top=-1,under=-1;
        float closest=.4f,above=.5f,down=3.f;
        for(float z:{.35f,.68f,1.02f,1.37f,1.63f}){
            V v=eye-UP*(1.63f-z);
            for(auto d:directions){
                if(hit(v,d,h,3,closest)){
                    closest=h.dist;
                    side=h.mat;
                }
            }
        }
        if(hit(eye,UP,h,3,above)){above=h.dist;top=h.mat;}
        if(hit(eye,-UP,h,3,down)){down=h.dist;under=h.mat;}
        std::cout<<a<<","<<b<<","<<sequence<<","<<eye.x<<","<<eye.y<<","<<eye.z
                 <<","<<closest<<","<<side<<","<<above<<","<<down<<","<<top<<","<<under<<"\n";
    }
    rtcReleaseScene(world);rtcReleaseDevice(device);
    if(!std::cin.eof())return 3;
    return 0;
}
