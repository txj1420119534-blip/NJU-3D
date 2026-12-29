// Gulou VI, service grid for the browser's ground-floor walk mode.
// Ray probes use the full original campus rather than the reduced display mesh.
// The survey terrain *prototype* and corresponding material slot are passed by
// the assembler, which checks its untransformed placement before we run.
#include "../campus4/stage.hpp"
#include <utility>
#include <cstdlib>
#include <limits>
#include <array>
namespace Walk6 {
constexpr int16_t voidCell=std::numeric_limits<int16_t>::min();
constexpr V down{0,0,-1};
inline bool clear(V o,V d,float dist){
    RTCRay q{o.x,o.y,o.z,.001f,d.x,d.y,d.z,.5f,dist,~0u,0,0};
    rtcOccluded1(scene,&q);
    return q.tfar>=0;
}
inline bool isNosing(V p){
    // A ray landing on the small roundover of a step can see a steep
    // normal. Require two independently intersected level surfaces at
    // opposite sides of the hit, one normal riser apart. Do not change
    // the centre height or any of the head and shoulder tests.
    for(V d:{V{.039f,0,0},V{0,.039f,0}}){
        float low=.99f,high=-.99f;
        for(float u:{-1.f,1.f}){
            const auto hit=trace(p+d*u+V{0,0,.24f},down,.5f);
            if(hit.hit.geomID==RTC_INVALID_GEOMETRY_ID)return false;
            const V n={hit.hit.Ng_x,hit.hit.Ng_y,hit.hit.Ng_z};
            if(fabsf(n.z)<.91f*len(n)){low=.99f;break;}
            const float z=.24f-hit.ray.tfar;
            low=min(low,z);high=max(high,z);
        }
        if(high>=-.008f && high<.042f && high-low>=.065f && high-low<=.204f)return true;
    }
    return false;
}
inline int16_t footing(const Prototype& patch,int pond,V p){
    RTCRayHit ground;
    ground.ray={p.x,p.y,76,.004f,0,0,-1,.5f,150,~0u,0,0};
    ground.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(patch.scene,&ground);
    if(ground.hit.geomID==RTC_INVALID_GEOMETRY_ID ||
       int(patch.slots[ground.hit.primID])==pond)return voidCell;
    float base=76-ground.ray.tfar;
    // A single walking layer. Stay at the elevation of the roads, pads,
    // terrace and first floor. Furniture and inaccessible high ledges block
    // lateral movement, even if a ray could land on their upper surface.
    p.z=base+1.755f;
    auto hit=trace(p,down,1.81f);
    if(hit.hit.geomID==RTC_INVALID_GEOMETRY_ID)return voidCell;
    p.z-=hit.ray.tfar;
    V normal={hit.hit.Ng_x,hit.hit.Ng_y,hit.hit.Ng_z};
    if(p.z>base+1.54f)return voidCell;
    if(fabsf(normal.z)<.615f*len(normal) && !isNosing(p))return voidCell;
    if(!clear(p+V{0,0,.043f},V{0,0,1},1.81f))return voidCell;
    // Check the full diameter, deliberately from slightly different heights.
    for(float h:{.65f,1.426f}){
        if(!clear(p+V{-.212f,0,h},V{1,0,0},.424f))return voidCell;
        if(!clear(p+V{0,-.212f,h},V{0,1,0},.424f))return voidCell;
    }
    const long v=std::lround(p.z*200.f);
    if(v<-32000||v>32000)return voidCell;
    return int16_t(v);
}
void bake(const char* dst,int surface,int pond,int x,int y,int width,int height,int samples){
    const Prototype& patch=meshes.at(surface);
    vector<int16_t> map(size_t(width)*height,voidCell);
    double t=omp_get_wtime();
    #pragma omp parallel for schedule(dynamic,8)
    for(int j=0;j<height;j++){
        if(j%512==0)fprintf(stderr,"Walking row %d/%d, %.2fs\n",j,height,omp_get_wtime()-t);
        for(int i=0;i<width;i++){
            V p={x+float(i)/samples,y+float(j)/samples,0};
            map[j*width+i]=footing(patch,pond,p);
        }
    }
    auto count=std::count_if(map.begin(),map.end(),[](int16_t a){return a!=voidCell;});
    if(size_t(count)<map.size()/5)throw std::runtime_error("Footing count");
    std::ofstream f(dst,std::ios::binary);
    f.exceptions(std::ios::badbit|std::ios::failbit);
    int32_t extent[6]={x,y,width,height,samples,200};
    f.write((char*)extent,sizeof(extent));
    f.write((char*)map.data(),map.size()*2);
    fprintf(stderr,"%zu free samples of %zu\n",size_t(count),map.size());
}
}
int main(int argc,char** argv){
    if(argc!=10){
        fprintf(stderr,"walkmesh6 scene.geo out.bin terrainID pondID x0 y0 width height sample_rate\n");
        return 1;
    }
    if(std::ifstream(argv[2]))throw std::runtime_error("Keep earlier bake");
    load(argv[1]);
    using std::stoi;
    Walk6::bake(argv[2],stoi(argv[3]),stoi(argv[4]),stoi(argv[5]),stoi(argv[6]),stoi(argv[7]),stoi(argv[8]),stoi(argv[9]));
    rtcReleaseScene(scene);
    for(auto& mesh:meshes)rtcReleaseScene(mesh.scene);
    rtcReleaseDevice(dev);
    return 0;
}
