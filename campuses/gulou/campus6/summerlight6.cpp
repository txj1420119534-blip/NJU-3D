// Shadow survey at the independent W47 lawn pose. A handful of strips
// constrain direction, not solar time. No photographs are read or projected.
// Primary samples are held fixed across all 3-D light directions so that
// results can be compared directly, even when rays fall between leaves.
#define NJU_LAWN_LIBRARY
#include "meadow6.cpp"

namespace LawnSurvey {
using namespace Summer6;
struct Patch {
    const char* name;
    float x0,y0,x1,y1;
};
const Patch area[]={
    {"tree_west",34,10,268,103}, {"tree_east",745,15,933,151},
    {"high_light",287,220,339,385},{"high_dark",380,224,412,375},
    {"ivy_light",438,293,454,411}, {"ivy_shade",470,297,554,409},
    {"roof_left",230,403,391,442}, {"roof_right",711,402,777,446},
    {"willow",602,428,658,496},{"bush_west",149,508,273,593},
    {"left_lawn",39,617,324,647},{"right_lawn",793,617,939,643},
    {"right_edge",860,653,932,666},{"soil",15,672,171,713},
    {"far_path",491,628,603,636},{"stripe",440,645,657,656},
    {"near_path",395,675,712,709},{"door",506,496,533,542},
    {"edge_right",675,641,732,650},{"back_wall",331,456,388,473}
};
struct Point {
    V p,n;
    Material m;
    float distance;
    unsigned id;
};
constexpr int N=192;
constexpr int K=sizeof(area)/sizeof(area[0]);
const float offsets[]={-.192f,.192f};
void survey(const Gate6& gate,const std::string& file){
    Lens camera(gate.pose,960);
    illuminate(gate.pose,0);
    breeze=.5f;footprint=1.f/camera.focal;
    vector<vector<Point>> seen(K);
    for(int k=0;k<K;k++){
        const Patch& r=area[k];
        for(int j=0;j<N;j++){
            float x=r.x0+(r.x1-r.x0)*((j+.5)/N);
            float y=r.y0+(r.y1-r.y0)*fract(.5f+.618033989f*(j-(N-1)*.5f));
            V d=unit(camera.fwd+camera.up*((360.f-y)/camera.focal)+camera.right*((x-480.f)/camera.focal));
            auto q=trace(camera.eye,d,FAR06);
            if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)continue;
            seen[k].push_back({camera.eye+d*q.ray.tfar,worldNormal(q,d),mat(q),q.ray.tfar,q.hit.instID[0]});
        }
        auto &pts=seen[k];
        if(pts.size()<N/2)throw std::runtime_error("Sampling the sky");
        vector<float> depth;
        vector<u32> ids;
        for(auto &h:pts){depth.push_back(h.distance);ids.push_back(h.id);}
        sort(depth.begin(),depth.end());
        sort(ids.begin(),ids.end());
        int occur=0;
        u32 id=0;
        for(auto i=ids.begin(),j=i;i!=ids.end();i=j){
            j=upper_bound(i,ids.end(),*i);
            if(j-i>occur)occur=j-i,id=*i;
        }
        fprintf(stderr,"%-12s %4lu median %7.3f common %u (%d)\n",r.name,pts.size(),depth[pts.size()/2],id,occur);
    }
    std::ifstream input(file);
    float a,b;
    vector<std::pair<float,float>> suns;
    while(input>>a>>b){
        if(a<=40||a>=150||b<=5||b>=45)throw std::runtime_error("Lawn angles");
        suns.emplace_back(a,b);
    }
    if(!input.eof()||suns.empty())throw std::runtime_error("No angles");
    vector<float> lights(suns.size()*K),cosines(lights.size());
    #pragma omp parallel for schedule(dynamic)
    for(int i=0;i<(int)suns.size();i++){
        for(auto da:offsets){
            Weather e(suns[i].first+da,suns[i].second-da*.55f,1,1,1);
            for(int k=0;k<K;k++){
                float hits=0.f,power=0.f;
                for(const auto& h:seen[k]){
                    float v=keyVisibility(h.p,h.n,e.key,h.m);
                    hits+=v;
                    float u=dot(h.n,e.key);
                    power+=v*(leaves(h.m)?.837f*fabsf(u)+.074f:sat(u));
                }
                lights[i*K+k]+=hits*(.5f/seen[k].size());
                cosines[i*K+k]+=power*(.5f/seen[k].size());
            }
        }
    }
    printf("azimuth,elevation");
    for(auto &r:area)printf(",%s,%s_cos",r.name,r.name);
    puts("");
    for(size_t i=0;i<suns.size();i++){
        printf("%.4f,%.4f",suns[i].first,suns[i].second);
        for(int k=0;k<K;k++)printf(",%.6f,%.6f",lights[i*K+k],cosines[i*K+k]);
        puts("");
    }
}
}
int main(int argc,char**argv){
    if(argc!=5){
        fprintf(stderr,"summerlight6 stage layer lens.txt angles.txt >out.csv\n");return 1;
    }
    std::filesystem::path base(argv[1]);
    Gate6 gate;
    std::ifstream lens(argv[3]);
    if(!camera6(lens,gate))return 2;
    load((base/"survey.geo").c_str());
    Finish6::read((base/"film.bin").c_str());
    Summer6::plants(argv[2]);
    LawnSurvey::survey(gate,argv[4]);
    rtcReleaseScene(scene);
    rtcReleaseDevice(dev);
    return 0;
}
