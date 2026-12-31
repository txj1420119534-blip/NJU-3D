// First surface and optional opaque surface for every still in the gallery.
// Work on the shared SJ01 mesh. Preserve the renderer's primitive ordering for
// both small baked placements and large Embree instance arrays.
#define main film_main_unused
#include "../film/preview.cpp"
#undef main

static int layer(int m) {
    int k=material.at(m).type;
    return k==CLEAR||k==COATED||k==SCREEN;
}

struct Index {
    // 1-based placement numbers. Zero means the ray missed the site.
    vector<uint32_t> end[2],slot[2];
    explicit Index(const char *bin,const char *path){
        std::ifstream in(bin,std::ios::binary),ls(path);
        int nm,np,style,color;
        std::string word; float roughness;
        if(!(ls>>word>>nm>>np)||word!="SJ01")throw std::runtime_error("bad header");
        for(int i=0;i<nm;i++)ls>>word>>color>>roughness>>style;
        unsigned ordinal=0;
        uint32_t total[2]{};
        for(int i=0;i<np;i++){
            long offset;int n,f,c,lod;
            if(!(ls>>word>>offset>>n>>f>>c>>lod))throw std::runtime_error("missing part");
            in.seekg(offset+n*sizeof(V));
            const auto faces=read<Face>(in,f);
            const auto mats=read<uint32_t>(in,f);
            unsigned count[2]{};
            for(int j=0;j<f;j++)count[layer(mats[j])]+=1+(faces[j].c!=faces[j].d);
            for(int j=0;j<c;j++){
                ordinal++;
                for(int k=0;k<2;k++)if(count[k]){
                    total[k]+=count[k];
                    end[k].push_back(total[k]);
                    slot[k].push_back(ordinal);
                }
            }
        }
        for(int k=0;k<2;k++){
            uint64_t check=primitiveID[k].size();
            for(unsigned i=1;i<groups.size();i++)
                check+=groups[i].surfaces[k].faces.size()*groups[i].poses.size();
            if(check!=total[k])throw std::runtime_error("primitive count");
        }
        if(ordinal>65535)throw std::runtime_error("requires a wider label");
        std::cerr<<"placements "<<ordinal<<", opaque "<<total[0]<<", transmitting "<<total[1]<<"\n";
    }
    uint32_t find(const Hit &h)const{
        const int k=layer(h.mat);
        const auto &v=end[k];
        auto i=std::upper_bound(v.begin(),v.end(),h.idx)-v.begin();
        return slot[k].at(i);
    }
};

#ifndef SUZHOU_INDEX_ONLY
// Return the forward component of depth. No far plane is substituted for
// sky, cloud, indeterminate reflections or a ray missing all geometry.
struct Sample {uint32_t first;float z;uint32_t through;float back;};
static_assert(sizeof(Sample)==16);

int main(int argc,char **argv){
    if(argc!=4)return 2;
    threads=std::atoi(argv[3]);
    if(threads<1||threads>4)return 2;
    load(argv[1],argv[2]);
    const Index parts(argv[1],argv[2]);
    Cam c;
    std::ios::sync_with_stdio(false);
    unsigned count=0;
    // All gallery views have a horizontal 36 mm perspective gate.
    while(std::cin>>W>>H>>c.p.x>>c.p.y>>c.p.z>>c.q.x>>c.q.y>>c.q.z
          >>c.lens>>c.dx>>c.dy>>c.roll){
        if(!(W>=1&&W<=8192&&H>=1&&H<=8192&&c.lens>0))return 3;
        V f=unit(c.q-c.p);
        V r=std::abs(f.z)>.99999f?V{1,0,0}:unit(cross(f,UP)),u=unit(cross(r,f));
        r=r*std::cos(c.roll)+u*std::sin(c.roll);
        u=unit(cross(r,f));
        vector<Sample> data(size_t(W)*H);
        const float factor=36.f/c.lens/W;
        #pragma omp parallel for num_threads(threads) schedule(dynamic,6)
        for(int y=0;y<H;y++)for(int x=0;x<W;x++){
            V d=unit(f+r*((x+.5f-W*(.5f+c.dx))*factor)+u*((H*.5f+W*c.dy-y-.5f)*factor));
            Hit h;
            if(!hit(c.p,d,h))continue;
            const float a=dot(f,d);
            Sample &p=data[y*W+x];
            p.first=parts.find(h);
            p.z=h.dist*a;
            if(layer(h.mat)){
                if(hit(c.p,d,h,1)){
                    p.through=parts.find(h);p.back=h.dist*a;
                }
            }else{p.through=p.first;p.back=p.z;}
        }
        if(rtcGetDeviceError(device)!=RTC_ERROR_NONE)throw std::runtime_error("intersection failed");
        std::cout.write(reinterpret_cast<const char*>(data.data()),data.size()*sizeof(Sample));
        std::cout.flush();
        if(!std::cout)return 4;
        std::cerr<<++count<<" projections\n";
    }
    rtcReleaseScene(world);rtcReleaseDevice(device);
    return count&&std::cin.eof()?0:2;
}
#endif
