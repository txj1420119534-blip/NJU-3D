// One full-gate exposure from the fitted W47 summer lens. Keep the
// campus light registry on its original mesh/paint indices. The extra
// instances have materials but no window or light-emitter assignments.
#define NJU_LAWN_LIBRARY
#include "meadow6.cpp"
#include "afterglow6.hpp"
#define NJU_DUSK_LAWN
#include "eventide6.cpp"

int main(int argc,char**argv){
    if(argc!=12){
        fprintf(stderr,"vesper6 stage atlas probes light summer lens width spp hour wetness glazing\n");
        return 1;
    }
    namespace fs=std::filesystem;
    fs::path base(argv[1]),lights(argv[4]);
    int w=std::stoi(argv[7]),n=std::stoi(argv[8]);
    Eventide::hour=std::stof(argv[9]);Eventide::wetness=std::stof(argv[10]);
    if(w<64||w%4||w>5120||n<1||n>128||Eventide::hour<-.75f||Eventide::hour>2
       ||Eventide::wetness<0||Eventide::wetness>1)return 2;
    std::ifstream in(argv[6]);Gate6 gate;std::string extra;
    if(!camera6(in,gate)||in>>extra)return 3;
    load((base/"survey.geo").c_str());atlas(argv[2]);skylight(argv[3]);
    Eventide::location((base/"front.light").c_str(),(lights/"lamps.txt").c_str());
    LateGarden::rig(Eventide::practicals);
    Finish6::read((base/"film.bin").c_str());
    Eventide::survey((lights/"panes.bin").c_str());
    LateGarden::install(argv[11]);
    size_t meshes_before=meshes.size(),refs_before=refs.size(),slots_before=palette.size();
    Summer6::plants(argv[5]);
    if(refs_before>=refs.size()||slots_before>=palette.size()||meshes_before>=meshes.size())
        throw std::runtime_error("No W47 underlay or garden");
    Dress6::prepare(meshes_before);
    Eventide::glass.resize(refs.size());
    Eventide::fitting.resize(palette.size(),0);
    Eventide::expose(gate,w,w*3/4,n,0);
    rtcReleaseScene(scene);
    for(auto& m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
    return 0;
}
