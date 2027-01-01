// Optional floating point and antialiased first-surface coverage output
// for selected *still* frames. No extra ray, filter or shutter phase.
#pragma once
#if !defined(NJU_PATINA6) || !defined(NEGATIVE6_PLATES)
#error "Use dedicated still camera, with the registered surface bank"
#endif
namespace Separations6 {
constexpr unsigned slots=17;
using Counts=std::array<unsigned char,slots>;
static_assert(sizeof(Counts)==17);
static_assert(int(Patina6::Kind::blade)==15);
inline std::vector<Counts> samples;
inline std::vector<V> linear;
inline void enter(int index,int pixels,int passes){
    const char* wanted=std::getenv("NJU_PRINT6");
    if(wanted&&index==std::stoi(wanted)){
        if(passes<1||passes>255)throw std::runtime_error("Invalid mask sample count");
        samples.resize(pixels);
        linear.resize(pixels);
    }
}
inline void hit(int i,const RTCRayHit& q){
    if(samples.empty())return;
    unsigned side=slots-1;
    if(q.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
        auto mesh=refs[q.hit.instID[0]].mesh;
        auto slot=meshes[mesh].slots[q.hit.primID];
        side=unsigned(Patina6::slots[slot].kind);
    }
    samples[i][side]++;
}
inline void expose(int i,V rgb){
    if(!linear.empty())linear[i]=linear[i]+rgb;
}
inline void flush(int w,int h,int n){
    if(samples.empty())return;
    // Interleaved float32 RGB in scene space, before highlight trimming
    // or display rendering. Explicit components, independent of V packing.
    const unsigned order=1;
    if(sizeof(float)!=4||*reinterpret_cast<const unsigned char*>(&order)!=1)
        throw std::runtime_error("Need little-endian float32");
    std::vector<float> row(3*w);
    for(int y=0;y<h;y++){
        for(int x=0;x<w;x++){
            V a=linear[y*w+x]*(1.f/n);
            row[3*x]=a.x;row[3*x+1]=a.y;row[3*x+2]=a.z;
        }
        if(fwrite(row.data(),sizeof(float),row.size(),stdout)!=row.size())
            throw std::runtime_error("Short floating image");
    }
    if(fwrite(samples.data(),sizeof(Counts),samples.size(),stdout)!=samples.size()||fflush(stdout))
        throw std::runtime_error("Short matte stream");
    fprintf(stderr,"Separation6 %d x %d RGB32F plus %u coverages, %d passes\n",w,h,slots,n);
    std::vector<Counts>().swap(samples);
    std::vector<V>().swap(linear);
}
}
