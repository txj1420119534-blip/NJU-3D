// Full-range display RGB, 16 bits per channel, little-endian.
#include "negative.hpp"

// Patch rows are four little-endian floats (AgX RGB, lighting time).
// The LUT exporter uses the same print emulsion as the actual renderer.
static void patches(){
    static_assert(sizeof(V)==3*sizeof(float));
    Frame f{};
    constexpr size_t block=2048;
    float input[block*4];
    V out[block];
    while(size_t n=fread(input,1,sizeof(input),stdin)){
        if(n%(4*sizeof(float)))throw std::runtime_error("Short calibration patch");
        size_t count=n/(4*sizeof(float));
        for(size_t i=0;i<count;i++){
            const float* p=input+4*i;
            f.day=p[3];
            out[i]=scope::Exposure::print({p[0],p[1],p[2]},f);
        }
        if(fwrite(out,sizeof(V),count,stdout)!=count)throw std::runtime_error("Cannot write chart");
    }
    if(ferror(stdin)||fflush(stdout))throw std::runtime_error("Patch I/O error");
}

int main(int argc,char** argv){
    try{
        if(argc==2&&std::string(argv[1])=="--chart"){patches();return 0;}
        bool optical=argc>1&&std::string(argv[1])=="--optical";
        if(optical){++argv;--argc;}
        bool adaptive=argc>1&&std::string(argv[1])=="--adaptive";
        if(adaptive){++argv;--argc;}
        const char* finishes=nullptr;
        if(argc>2&&std::string(argv[1])=="--materials"){
            finishes=argv[2];argv+=2;argc-=2;
        }
        bool linear=argc>1&&std::string(argv[1])=="--linear";
        if(linear){++argv;--argc;}
        if(argc!=13&&argc!=14)throw std::runtime_error("Arguments: [--optical] [--adaptive] [--materials BANK] [--linear] STAGE MAPS LOOK GI REEL W H BEGIN END STRIDE SPP TEMPORAL [PLUME]");
        Reel r;r.load(argv[5]);
        int w=std::stoi(argv[6]),h=std::stoi(argv[7]);
        int start=std::stoi(argv[8]),end=std::stoi(argv[9]),stride=std::stoi(argv[10]),spp=std::stoi(argv[11]);
        bool temporal=std::stoi(argv[12]);
        if(end<0)end=int(r.views.size());
        if(start<0||start>=end||end>int(r.views.size())||stride<=0||spp<1||spp>256)
            throw std::runtime_error("Invalid frame interval or sample count");
        scope::Exposure image;
        if(adaptive&&!temporal)
            throw std::runtime_error("Adaptive exposure requires temporal rendering");
        image.adaptive=adaptive;
        image.optical=optical;
        image.init(argv[3],w,h);
        if(linear){
            if(temporal)throw std::runtime_error("Use --linear for stills without display-space history");
            image.linear.resize(size_t(w)*h);
        }
        Transport t;
        t.stage.load(argv[1],argv[2]);
        if(finishes)t.scans.load(finishes,t.stage);
        if(finishes&&std::any_of(r.views.begin()+start,r.views.begin()+end,
                        [](const Frame& f){return f.washed();}))t.sediment.build(t.stage);
        if(argc==14)t.fountain.load(argv[13]);
        t.cache.prepare(t.stage,argv[4]);
        double begin=omp_get_wtime();
        for(int i=start;i<end;i+=stride){
            const Frame& f=r.views.at(i);
            if(!r.ids.empty())t.stage.move(r.ids,&r.poses[r.ids.size()*i],f.actors());
            double now=omp_get_wtime();
            bool first=temporal&&(!image.valid||image.back.cut()!=f.cut());
            image.renderFilm(t,r.views,i,first?max(12,spp):spp,temporal);
            if(fwrite(image.deep.data(),sizeof(uint16_t),image.deep.size(),stdout)!=image.deep.size())
                throw std::runtime_error("Cannot write RGB48");
            if(linear&&fwrite(image.linear.data(),sizeof(V),image.linear.size(),stdout)!=image.linear.size())
                throw std::runtime_error("Cannot write scene-linear RGB");
            if(fflush(stdout))throw std::runtime_error("Cannot flush frame");
            fprintf(stderr,"%d shot %d taa %d %.4fs total %.3fs\n",i,f.cut(),temporal&&!first,
                    omp_get_wtime()-now,omp_get_wtime()-begin);
        }
        return fflush(stdout)==0?0:1;
    }catch(const std::exception &e){
        fprintf(stderr,"Exposure stopped: %s\n",e.what());
        return 1;
    }
}
