// Compare the raw irradiance and depth of each camera ray at the same time.
#include "cinema6.hpp"
#include <filesystem>
#include <type_traits>
using namespace Negative6;
#include <ctime>
int main(int argc,char** argv){
    if(argc!=7){fprintf(stderr,"lensbench6 scene.geo maps.bin poses field lights width\n");return 1;}
    load(argv[1]);atlas(argv[2]);skylight(argv[4]);lights(argv[5]);
    Finish6::read((std::filesystem::path(argv[1]).parent_path()/"film.bin").c_str());
    Negative6::identify(argv[1]);
    std::ifstream in(argv[3]);Gate6 g;
    int w=std::stoi(argv[6]),h=w*27/64;
    if(!in||w<64||w>4096)return 2;
    unsigned long count=0;
    vector<Pixel> buf(w*h);
    vector<History> light(w*h);
    vector<MotionTag> motion(w*h);
    vector<V> data(w*h);
    vector<float> z(w*h);
    fprintf(stderr,"cut route time_cpu time_wall mae large z_bad\n");
    while(camera6(in,g)){
        ++count;
        Frame6 cam(g,w,h);
        auto run=[&](auto mode){
            double t=double(clock())/CLOCKS_PER_SEC,s=omp_get_wtime();
            cam.expose<decltype(mode)::value>(-.32,.173,-.457,.286,.537,-.206,buf,light,31,motion.data(),-.022f);
            t=double(clock())/CLOCKS_PER_SEC-t;s=omp_get_wtime()-s;
            double mae=0;int outliers=0,dep=0;
            for(int i=0;i<w*h;i++){
                if(!mode){data[i]=light[i].rgb;z[i]=buf[i].dist;}
                float diff=len(data[i]-light[i].rgb);
                mae+=diff;
                dep+=fabsf(z[i]-buf[i].dist)>.01f;
                outliers+=diff>.025f;
            }
            fprintf(stderr,"Test %d %d %.4f %.4f %.8f %d %d\n",g.cut,int(mode),t,s,mae/(w*h),outliers,dep);
        };
        run(std::integral_constant<int,0>{});
        run(std::integral_constant<int,1>{});
        run(std::integral_constant<int,2>{});
    }
    rtcReleaseScene(scene);
    for(auto &m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
    return count?0:3;
}
