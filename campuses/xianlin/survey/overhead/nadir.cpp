// Nadir colour plate and centre-sampled profiles of the evaluated campus.
// The parallel camera is fixed in grid coordinates. +X east, +Y north.
#include "../../film/resolve.hpp"

namespace {
constexpr float level=384.f;
constexpr int16_t nodata=-32768;
constexpr V down{0.f,0.f,-1.f};
struct Pixel {
    int16_t surface,structure,first,building;
};
static_assert(sizeof(Pixel)==8);
int16_t cm(float distance){
    float z=level-distance;
    return (z> -327.f && z<327.f) ? int16_t(std::lrintf(z*100.f)) : nodata;
}

// Keep a second acceleration structure. The film's trace and shadows retain
// everything, including leaves, translucent panes, small details and bridges.
struct Roofs {
    RTCScene view=nullptr;
    Stage& base;
    Roofs(Stage& stage,const char* mask):base(stage){
        vector<u8> select(base.pool.size());
        std::ifstream f(mask,std::ios::binary);
        f.read(reinterpret_cast<char*>(select.data()),select.size());
        if(!f || f.peek()!=EOF || select.size()>=32767)
            throw std::runtime_error("Prototype selection mismatch");
        view=rtcNewScene(base.dev);
        rtcSetSceneFlags(view,RTC_SCENE_FLAG_ROBUST);
        int instances=0;
        for(u32 i=0;i<base.refs.size();i++){
            const auto& item=base.refs[i];
            if(select.at(item.mesh)){
                base.place(view,i,item);
                ++instances;
            }
        }
        rtcCommitScene(view);
        base.check("Creating structure view");
        fprintf(stderr,"Included %d structural instances.\n",instances);
    }
    ~Roofs(){if(view)rtcReleaseScene(view);}
    Pixel hit(V p)const{
        Pixel r{nodata,nodata,0,0};
        Ray q;
        if(base.trace(q,p,down)){
            r.surface=cm(q.distance());
            r.first=int16_t(q.ref->mesh+1);
        }
        RTCRayHit h{};
        h.ray={p.x,p.y,p.z,0.f,0,0,-1,base.wind,infinity,~0u,0,0};
        h.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(view,&h);
        if(h.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
            r.structure=cm(h.ray.tfar);
            r.building=int16_t(base.refs[h.hit.instID[0]].mesh+1);
        }
        return r;
    }
};

void send(const void* p,size_t n){
    if(fwrite(p,1,n,stdout)!=n)throw std::runtime_error("Interrupted raster stream");
}
}

// Width and height are pixel counts, left and north are pixel *edges*. A strip
// can be replayed independently on the same grid. The seed uses absolute row.
int main(int argc,char** argv){
    try{
        if(argc!=15){
            fprintf(stderr,"nadir stage maps look fill groups w h left north step samples row0 end strip\n");
            return 2;
        }
        int w=std::stoi(argv[6]),h=std::stoi(argv[7]);
        double left=std::stod(argv[8]),top=std::stod(argv[9]),step=std::stod(argv[10]);
        int spp=std::stoi(argv[11]),start=std::stoi(argv[12]),stop=std::stoi(argv[13]),rows=std::stoi(argv[14]);
        if(min(w,h)<1 || max(w,h)>32768 || rows<1 || rows>512 || spp<0 || spp>32 ||
           start<0 || start>=stop || stop>h || !(step>=.0625 && step<=10.))
            throw std::runtime_error("Invalid raster extent or samples");
        Display look;
        look.load(argv[3]);
        Transport t;
        t.stage.load(argv[1],argv[2]);
        // Embree selects its triangle traversal on first scene build.
        // Reuse the static buffers, replacing only the spatial index so that
        // exact diagonal hits on the regular ground lattice are watertight.
        rtcReleaseScene(t.stage.scene);
        t.stage.scene=rtcNewScene(t.stage.dev);
        rtcSetSceneFlags(t.stage.scene,RTC_SCENE_FLAG_ROBUST);
        for(auto& proto:t.stage.pool){
            RTCScene mesh=rtcNewScene(t.stage.dev);
            rtcSetSceneFlags(mesh,RTC_SCENE_FLAG_ROBUST);
            rtcAttachGeometryByID(mesh,rtcGetGeometry(proto.scene,0),0);
            rtcCommitScene(mesh);
            rtcReleaseScene(proto.scene);
            proto.scene=mesh;
        }
        for(u32 i=0;i<t.stage.refs.size();i++)
            t.stage.place(t.stage.scene,i,t.stage.refs[i]);
        rtcCommitScene(t.stage.scene);
        t.stage.check("Preparing vertical intersections");
        if(spp)t.cache.prepare(t.stage,argv[4]);
        Roofs buildings(t.stage,argv[5]);
        // Southwest light inferred at Eryuan, held fixed across strips. No
        // transient traffic or parade, no fountain. The DSM sees the same time.
        Frame shot{};
        shot.eye={0,0,level};
        shot.front=down;shot.right={1,0,0};shot.up={0,1,0};
        shot.bearing=211.675821f*(pi/180.f);
        shot.elevation=42.718f*(pi/180.f);
        shot.time=0;shot.haze=.12f;shot.ev=.14f;
        t.sun.set(shot);
        t.stage.breeze(shot.time);
        t.footprint=float(step)/(level-.5f*85.f);
        vector<u8> rgb(size_t(w)*rows*3);
        vector<Pixel> probes(size_t(w)*rows);
        double begin=omp_get_wtime();
        for(int a=start;a<stop;a+=rows){
            int count=min(rows,stop-a);
            #pragma omp parallel for schedule(dynamic,1)
            for(int r=0;r<count;r++){
                int y=a+r;
                for(int x=0;x<w;x++){
                    int i=x+r*w;
                    auto origin=[=](float u,float v){
                        return V{float(left+(x+double(u))*step),float(top-(y+double(v))*step),level};
                    };
                    probes[i]=buildings.hit(origin(.5f,.5f));
                    if(!spp)continue;
                    V sum{};
                    u32 seed=hash(871223u+1513313u*(u32(y)*w+x));
                    for(int k=0;k<spp;k++){
                        float u=.5f,v=.5f;
                        if(spp>1){
                            u=fract((k+.5f)/spp+rand01(seed+3));
                            v=fract(radical(k,2)+.5f/spp+rand01(seed+18));
                        }
                        Sample s=t.primary(origin(u,v),down,seed+5345331u*k);
                        sum+=clamp(s.colour,0.f,12.f);
                    }
                    V shade=look.apply(sum*(t.sun.ev/spp));
                    V colour=clamp(shade*255.f+white*rand01(seed+151u),0.f,255.f);
                    rgb[i*3]=u8(colour.x);
                    rgb[i*3+1]=u8(colour.y);
                    rgb[i*3+2]=u8(colour.z);
                }
            }
            size_t n=size_t(w)*count;
            if(spp)send(rgb.data(),n*3);
            send(probes.data(),n*sizeof(Pixel));
            if(fflush(stdout))return 1;
            fprintf(stderr,"Rows %d to %d of %d in %.3f s\n",a,a+count,h,omp_get_wtime()-begin);
        }
    }catch(const std::exception& e){
        fprintf(stderr,"Nadir render stopped: %s\n",e.what());
        return 1;
    }
}
