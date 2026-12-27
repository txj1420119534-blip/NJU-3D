// Test the route against the same triangles, actors and wind as the film.
// One line per frame, including a frustum grid and a small 3D camera volume.
#include "light.hpp"

int main(int argc,char **argv){
    try{
        if(argc!=4){
            fprintf(stderr,"Usage: sweep STAGE MAPS REEL\n");return 2;
        }
        Stage stage;stage.load(argv[1],argv[2]);
        Reel reel;reel.load(argv[3]);
        printf("frame,cut,centre_m,view_min_m,clearance_m,down_m,up_m,segment_m,view_mesh,close_mesh,below_mesh,segment_mesh,centre_mesh\n");
        for(size_t k=0;k<reel.views.size();++k){
            const auto&f=reel.views[k];
            if(!reel.ids.empty())stage.move(reel.ids,&reel.poses[reel.ids.size()*k],f.actors());
            stage.wind=.5f+.274f*sinf(1.36f*f.time)+.116f*sinf(2.07f*f.time+.345f)+.1f*sinf(.476f*f.time);
            Ray hit;
            auto distance=[&](V dir,float limit,int& id){
                if(!stage.trace(hit,f.eye,dir,limit,.00025f))return limit;
                id=int(hit.ref->mesh);
                return hit.distance();
            };
            int cm=-1,vm=-1,under=-1,top=-1,seg=-1,m=-1,front=-1;
            float centre=distance(f.direction(.0f,.0f),infinity,front);
            float frustum=centre;
            vm=front;
            for(int j=-2;j<=2;++j)for(int i=-3;i<=3;++i){
                float v=distance(f.direction(i*.166f,.1401f*j),frustum,m);
                if(v<frustum){frustum=v;vm=m;}
            }
            float clearance=min(3.f,frustum);
            if(clearance<3.f)cm=vm;
            for(int j=0;j<64;j++){
                float z=-1.f+(j+.5f)/32.f,r=sqrtf(1.f-z*z);
                V d={r*cosf(j*2.39996323f),r*sinf(j*2.39996323f),z};
                float v=distance(d,clearance,m);
                if(v<clearance){clearance=v;cm=m;}
            }
            float down=distance({0,0,-1},infinity,under);
            float up=distance({0,0,1},infinity,top);
            float through=-1;
            if(k+1<reel.views.size()&&reel.views[k+1].cut()==f.cut()){
                V delta=reel.views[k+1].eye-f.eye;
                float len=length(delta);
                if(len>.0005f&&stage.trace(hit,f.eye,delta/len,len,.00021f)){
                    through=hit.distance();seg=int(hit.ref->mesh);
                }
            }
            printf("%zu,%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.6f,%d,%d,%d,%d,%d\n",k+1,
                   f.cut(),centre,frustum,clearance,down,up,through,vm,cm,under,seg,front);
        }
        return fflush(stdout)==0?0:1;
    }catch(const std::exception &e){
        fprintf(stderr,"Sweep error: %s\n",e.what());
        return 1;
    }
}
