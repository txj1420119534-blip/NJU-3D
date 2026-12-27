// Xianlin CPU camera renderer. RGB24 to stdout for lossless frames or FFmpeg.
#include "resolve.hpp"

int main(int argc,char** argv){
    try{
        if(argc!=13&&argc!=14){
            fprintf(stderr,"Usage: motion STAGE MAPS LOOK GI REEL W H BEGIN END STRIDE SPP TEMPORAL [PLUME]\n");
            return 2;
        }
        Reel r;r.load(argv[5]);
        int w=std::stoi(argv[6]),h=std::stoi(argv[7]);
        int start=std::stoi(argv[8]),end=std::stoi(argv[9]),stride=std::stoi(argv[10]),spp=std::stoi(argv[11]);
        bool temporal=std::stoi(argv[12]);
        if(end<0)end=int(r.views.size());
        if(start<0||start>=end||end>int(r.views.size())||stride<=0||spp<1||spp>256)
            throw std::runtime_error("Invalid frame interval or sample count");
        Result output;
        output.setup(argv[3],w,h);
        Transport transport;
        transport.stage.load(argv[1],argv[2]);
        if(argc==14)transport.fountain.load(argv[13]);
        std::string gi=argv[4];
        if(gi!="-")transport.cache.prepare(transport.stage,gi);
        double begin=omp_get_wtime();
        for(int i=start;i<end;i+=stride){
            const Frame& view=r.views.at(i);
            if(!r.ids.empty())transport.stage.move(r.ids,&r.poses[r.ids.size()*i],view.actors());
            double t=omp_get_wtime();
            bool first=temporal&&(!output.valid||output.back.cut()!=view.cut());
            bool resolved=output.render(transport,view,i,first?max(5,spp):spp,temporal);
            if(fwrite(output.rgb.data(),1,output.rgb.size(),stdout)!=output.rgb.size())
                throw std::runtime_error("Cannot write rendered frame");
            fprintf(stderr,"%d shot %d taa %d %.4fs total %.3fs\n",i,view.cut(),resolved,
                    omp_get_wtime()-t,omp_get_wtime()-begin);
        }
        return fflush(stdout)==0?0:1;
    }catch(const std::exception &e){
        fprintf(stderr,"Motion render stopped: %s\n",e.what());
        return 1;
    }
}
