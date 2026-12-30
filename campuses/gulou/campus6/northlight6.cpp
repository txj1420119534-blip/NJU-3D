// One advancing camera, a fitted planting plan and a changing light plot.
// A separate build keeps the W47 still and the Rain film independent.
#define NJU_LAWN_LIBRARY
#define NJU_DUSK_LAWN
#define NJU_NORTHLIGHT
#include "meadow6.cpp"
#include "decline6.hpp"
#include "afterglow6.hpp"
#include "eventide6.cpp"

namespace NorthLight {
using namespace Negative6;
vector<Fixture> inventory;
void set(const Gate6& gate){
    // Last three columns before the cut carry progress, wetness, and
    // an offset to the atmospheric light level. No raster is an input.
    Change6::at(gate.haze);
    Eventide::hour=gate.fill-.706f+2.064f*fade(1.033f*gate.haze);
    Eventide::wetness=gate.hard;
    for(size_t j=0;j<fixtures.size();j++){
        float gain=int(j)<Eventide::practicals?Change6::street:Change6::interior;
        fixtures[j].rgb=inventory[j].rgb*gain;
    }
    LateGarden::globes.clear();
    LateGarden::rig(Eventide::practicals);
}
void emptyPath(size_t old,size_t first){
    // Suppress the eight posed figures, also from secondary and shadow rays.
    // Keep all instance IDs for reprojection and for the glazing index.
    for(unsigned k=1;k<=8;k++){
        if(refs.at(first+k).mesh!=old+k)throw std::runtime_error("Unexpected walker index");
        auto obj=rtcGetGeometry(scene,first+k);
        if(!obj)throw std::runtime_error("Walkway instance");
        rtcDisableGeometry(obj);
        rtcCommitGeometry(obj);
    }
    rtcCommitScene(scene);
    if(rtcGetDeviceError(dev)!=RTC_ERROR_NONE)throw std::runtime_error("Visitor visibility");
}
void survey(const vector<Gate6>& path,int w,int h){
    // Use the loaded lens and the planted, wind-aware mesh. The target is
    // the centre of the enamel on the actual southern star, in world space.
    printf("frame,bubble,front,ground,star,slot,distance\n");
    int frame=0;
    for(auto& g:path){
        illuminate(g.pose,g.clock);
        Lens c(g.pose,w);
        float near=60.f,clearance=60.f;
        for(int i=0;i<96;i++){
            float z=1.f-(2.f*i+1.f)/96.f;
            float r=sqrtf(max(0.f,1.f-z*z));
            V d={r*cosf(2.39996323f*i),r*sinf(2.39996323f*i),z};
            clearance=min(clearance,trace(c.eye,d,60.f).ray.tfar);
        }
        for(int y=0;y<=18;y++)for(int x=0;x<=30;x++){
            V d=unit(c.fwd+c.right*((x/30.f-.5f)*w/c.focal)+c.up*((y/18.f-.5f)*h/c.focal));
            near=min(near,trace(c.eye,d,60.f).ray.tfar);
        }
        float ground=trace(c.eye,V{0,0,-1},60.f).ray.tfar;
        auto centre=trace(c.eye,unit(V{1.51f,-9.50f,27.99f}-c.eye),140.f);
        int id=-1,slot=-1;
        if(centre.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
            id=int(centre.hit.instID[0]);
            slot=int(meshes[refs[id].mesh].slots[centre.hit.primID]);
        }
        printf("%d,%.6f,%.6f,%.6f,%d,%d,%.6f\n",frame++,clearance,near,ground,id,slot,centre.ray.tfar);
    }
}
void tracePath(const vector<Gate6>& path,int w,int h,int count,bool proof,const vector<int>& sample){
    Motion6 film(w,h);
    int n=proof?int(sample.size()):int(path.size());
    for(int j=0;j<n;j++){
        const int f=proof?sample[j]:j;
        auto& g=path.at(f);
        double a=stamp();
        set(g);
        Eventide::Frame frame(g,w,h);
        if(f==0||proof)film.previous.clear();
        if(f==0&&!proof)
            for(int i=2;i>0;i--)film.develop(frame,frame.lens,f,127-i,count,false);
        Lens last(path.at(f==0||proof?f:f-1).pose,w);
        film.develop(frame,last,f,f,count,true);
        fprintf(stderr,"Frame %d cut %d %.3fs  %.4f %.4f %.4f %.4f\n",
                f,g.cut,stamp()-a,Eventide::hour,Change6::sunPower,Change6::street,Change6::interior);
    }
}
}

int main(int argc,char**argv){
    namespace fs=std::filesystem;
    if(argc<12){
        fprintf(stderr,"northlight6 stage atlas probes light garden poses glaze width height passes mode [frames]\n");
        return 1;
    }
    fs::path base(argv[1]),lights(argv[4]);
    int w=std::stoi(argv[8]),h=std::stoi(argv[9]),n=std::stoi(argv[10]);
    std::string mode=argv[11];
    bool proof=mode=="proof";
    if(!proof&&mode!="roll"&&mode!="survey")return 2;
    if(w<320||w%8||w>3840||h<160||h%2||h>3840||n<1||n>16)return 3;
    std::ifstream file(argv[6]);
    vector<Gate6> path;
    vector<int> indices;
    Gate6 gate;
    while(camera6(file,gate)){
        if(gate.cut||gate.haze>1||gate.fill>.75f||gate.hard>1||gate.aperture<1.f||
           (!path.empty()&&(gate.clock<=path.back().clock||gate.haze<path.back().haze)))
            throw std::runtime_error("Unordered or out-of-range camera settings");
        path.push_back(gate);
    }
    if(path.size()<2||path.size()>960||path.front().haze>.0001f||path.back().haze<.9999f)return 4;
    for(int i=12;i<argc;++i)indices.push_back(std::stoi(argv[i]));
    if(proof==indices.empty())return 5;
    load((base/"survey.geo").c_str());atlas(argv[2]);skylight(argv[3]);
    Eventide::location((base/"front.light").c_str(),(lights/"lamps.txt").c_str());
    NorthLight::inventory=fixtures;
    Finish6::read((base/"film.bin").c_str());
    Eventide::survey((lights/"panes.bin").c_str());
    LateGarden::install(argv[7]);
    Negative6::identify((base/"survey.geo").c_str());
    size_t old=meshes.size(),first=refs.size();
    Summer6::plants(argv[5]);
    NorthLight::emptyPath(old,first);
    Negative6::moving.resize(meshes.size());
    Eventide::glass.resize(refs.size());
    Eventide::fitting.resize(palette.size(),0);
    if(mode=="survey")NorthLight::survey(path,w,h);
    else NorthLight::tracePath(path,w,h,n,proof,indices);
    rtcReleaseScene(scene);
    for(auto& m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
    return 0;
}
