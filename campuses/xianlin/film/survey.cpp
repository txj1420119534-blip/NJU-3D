// Cast arbitrary finite rays into the static scene. Used to seat pedestrians
// on the evaluated pavements, and for validating corridor clearance in bulk.
#include "stage.hpp"

int main(int argc,char **argv){
    try{
        if(argc!=3){
            fprintf(stderr,"Usage: survey STAGE MAPS < x_y_z_dx_dy_dz_limit.txt\n");
            return 2;
        }
        Stage stage; stage.load(argv[1],argv[2]);
        struct Probe{V point,dir; float extent;};
        vector<Probe> requests;
        for(;;){
            Probe v;
            int read=scanf("%f %f %f %f %f %f %f",&v.point.x,&v.point.y,&v.point.z,
                       &v.dir.x,&v.dir.y,&v.dir.z,&v.extent);
            if(read==EOF)break;
            if(read!=7||length(v.dir)<1.e-7f||v.extent<=.0003f||v.extent>infinity)
                throw std::runtime_error("Malformed probe");
            v.dir=unit(v.dir);
            if(requests.size()>=10000000)throw std::runtime_error("Probe count");
            requests.push_back(v);
        }
        struct Sample{float dist; int id; V n;};
        vector<Sample> result(requests.size());
        #pragma omp parallel for schedule(dynamic,256)
        for(size_t i=0;i<requests.size();++i){
            auto v=requests[i];
            Ray ray;
            if(stage.trace(ray,v.point,v.dir,v.extent,.00013f)){
                result[i]={ray.distance(),int(ray.ref->mesh),ray.plane()};
            }else result[i]={-1,-1,{}};
        }
        for(auto a:result){
            printf("%.7f %d %.5f %.5f %.5f\n",a.dist,a.id,a.n.x,a.n.y,a.n.z);
        }
        return fflush(stdout)==0?0:1;
    }catch(const std::exception &e){
        fprintf(stderr,"Survey error: %s\n",e.what());
        return 1;
    }
}
