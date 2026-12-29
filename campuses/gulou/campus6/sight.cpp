// Independent, repeatable static proofs. Each row is a separate 3D exposure.
#include "sunlight.hpp"
int main(int argc,char** argv){
    if(argc<6||argc>9)return 1;
    int width=std::stoi(argv[4]),height=std::stoi(argv[5]);
    int samples=argc>=7?std::stoi(argv[6]):1;
    if(width<4||height<4||samples<1)return 2;
    load(argv[1]);atlas(argv[2]);
    skylight(argc>=8?argv[7]:"");
    if(argc>=9)lights(argv[8]);
    std::ifstream src(argv[3]);
    Shot view;
    int i=0;
    while(src>>view.eye.x>>view.eye.y>>view.eye.z>>view.yaw>>view.pitch>>view.lens){
        if(fabsf(view.lens)<1e-4f)throw std::runtime_error("Invalid projection");
        illuminate(view,0);
        Lens a(view,width);
        auto q=trace(view.eye,a.fwd,FAR06);
        auto z=trace(view.eye,{0,0,-1},FAR06);
        fprintf(stderr,"camera %d  floor %.3f  centre %.3f\n",++i,z.ray.tfar,q.ray.tfar);
        still(view,width,height,samples);
    }
    rtcReleaseScene(scene);
    for(auto &m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
    return i?0:1;
}
