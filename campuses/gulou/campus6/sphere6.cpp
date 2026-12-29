// Six co-located, rectilinear cameras. The live geometry is loaded once.
// The horizontal field of each face is exactly 90 degrees inside its apron.
// No vignetting or aperture offset: all six share a single optical centre.
#include "gardenlayer6.hpp"
#include <filesystem>

namespace Sphere6 {
using namespace Negative6;
constexpr float yaw[6]={0,-90,180,90,0,0};
constexpr float pitch[6]={0,0,0,0,90,-90};
constexpr char faces[]="NESWUD";

void frame(Gate6 g,int side,int margin,int spp,int i,int direction){
    int w=side+2*margin;
    g.pose.yaw=yaw[direction];
    g.pose.pitch=pitch[direction];
    g.pose.lens=18.f*side/w;
    g.aperture=0;
    Frame6 cam(g,w,w);
    if(fabsf(cam.lens.focal-side*.5f)>.001f)throw std::logic_error("Wrong image gate");
    vector<Pixel> buffer(w*w);
    vector<History> light(w*w);
    vector<V> hdr(w*w);
    for(int k=0;k<spp;k++){
        float x=(k+.5f)/spp-.5f;
        float y=fract(.5f+(k-.5f*(spp-1))*.618033989f)-.5f;
        float a=2.39996323f*k;
        float r=sqrtf(fract((k+.5f)*.75487766f));
        cam.expose(x,y,r*cosf(a),r*sinf(a),0,0,buffer,light);
        #pragma omp parallel for
        for(int j=0;j<w*w;j++){
            V v=light[j].rgb;
            hdr[j]=hdr[j]+v*(1.f/max(1.f,max6(v)*.0866f));
        }
    }
    #pragma omp parallel for
    for(int j=0;j<w*w;j++)hdr[j]=hdr[j]*(1.f/spp);
    Stock6 film;
    film.stops=g.stop;film.temperature=g.white;film.saturation=g.density;
    film.vignette=0;film.grain=.28f;film.diffusion=.74f;
    auto rgb=film.print(hdr,w,w,i*6+direction);
    if(fwrite(rgb.data(),1,rgb.size(),stdout)!=rgb.size()||fflush(stdout))
        throw std::runtime_error("Incomplete cube");
}
}
int main(int argc,char**argv){
    if(argc!=9&&argc!=10){
        fprintf(stderr,"sphere6 stage atlas cameras field side margin spp index [courtyard]\n");
        return 1;
    }
    namespace fs=std::filesystem;
    auto model=fs::path(argv[1]);
    int w=std::stoi(argv[5]),m=std::stoi(argv[6]),spp=std::stoi(argv[7]),first=std::stoi(argv[8]);
    if(w<128||w>3072||w%8||m<4||m>w/5||m%4||spp<1||spp>64||first<0)return 2;
    std::ifstream input(argv[3]);
    if(!input)return 3;
    load((model/"survey.geo").c_str());atlas(argv[2]);skylight(argv[4]);
    lights((model/"front.light").c_str());
    Finish6::read((model/"film.bin").c_str());
    if(argc==10)Summer6::plants(fs::path(argv[9]),false);
    Gate6 g;
    int count=0;
    while(camera6(input,g)){
        for(int side=0;side<6;side++){
            double t=omp_get_wtime();
            Sphere6::frame(g,w,m,spp,first+count,side);
            fprintf(stderr,"Node %d %c  %.3f s\n",first+count,Sphere6::faces[side],omp_get_wtime()-t);
        }
        count++;
    }
    rtcReleaseScene(scene);
    for(auto& ref:meshes)rtcReleaseScene(ref.scene);
    rtcReleaseDevice(dev);
    return count?0:4;
}
