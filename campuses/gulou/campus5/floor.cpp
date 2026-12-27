// Vertical ray for every actual XY, including footfall sway and both flights.
#include "../campus4/stage.hpp"
int main(int argc,char** argv){
    if(argc!=3)return 1;
    load(argv[1]);
    std::ifstream f(argv[2]);Shot s;
    while(f>>s.eye.x>>s.eye.y>>s.eye.z>>s.yaw>>s.pitch>>s.lens){
        V o=s.eye;o.z-=.25f;
        auto q=trace(o,{0,0,-1},3.2f);
        if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return 2;
        printf("%.6f\n",o.z-q.ray.tfar);
    }
    rtcReleaseScene(scene);for(auto &m:meshes)rtcReleaseScene(m.scene);rtcReleaseDevice(dev);
}
