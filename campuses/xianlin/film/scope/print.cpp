// Full-range display RGB, 16 bits per channel, little-endian.
#include "negative.hpp"
int main(int argc,char** argv){
    try{
        if(argc!=13&&argc!=14)throw std::runtime_error("Arguments: STAGE MAPS LOOK GI REEL W H BEGIN END STRIDE SPP TEMPORAL [PLUME]");
        Reel r;r.load(argv[5]);
        int w=std::stoi(argv[6]),h=std::stoi(argv[7]);
        int start=std::stoi(argv[8]),end=std::stoi(argv[9]),stride=std::stoi(argv[10]),spp=std::stoi(argv[11]);
        bool temporal=std::stoi(argv[12]);
        if(end<0)end=int(r.views.size());
        if(start<0||start>=end||end>int(r.views.size())||stride<=0||spp<1||spp>256)
            throw std::runtime_error("Invalid frame interval or sample count");
        scope::Exposure image;
        image.init(argv[3],w,h);
        Transport t;
        t.stage.load(argv[1],argv[2]);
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
            fprintf(stderr,"%d shot %d taa %d %.4fs total %.3fs\n",i,f.cut(),temporal&&!first,
                    omp_get_wtime()-now,omp_get_wtime()-begin);
        }
        return fflush(stdout)==0?0:1;
    }catch(const std::exception &e){
        fprintf(stderr,"Exposure stopped: %s\n",e.what());
        return 1;
    }
}
