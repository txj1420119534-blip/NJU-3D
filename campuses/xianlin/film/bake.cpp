#include "light.hpp"
int main(int argc,char **argv){
    try{
        if(argc!=4){fprintf(stderr,"Usage: bake STAGE MAPS NEW_GI\n");return 2;}
        if(std::ifstream(argv[3]).good())throw std::runtime_error("Select a new light cache");
        Stage stage;
        stage.load(argv[1],argv[2]);
        Global cache;
        cache.prepare(stage,argv[3],true);
        return 0;
    }catch(const std::exception &e){
        fprintf(stderr,"Irradiance error: %s\n",e.what());return 1;
    }
}
