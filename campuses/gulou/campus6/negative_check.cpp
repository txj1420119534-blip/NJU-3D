// Report actual in-scene ray contacts. Use the same world matrices,
// deformed vegetation time, lens and shot boundaries as film6.
#include "cinema6.hpp"
#include <iomanip>
#include <iostream>
static int id6(const RTCRayHit& q){
    return q.hit.geomID==RTC_INVALID_GEOMETRY_ID?-1:int(q.hit.instID[0]);
}
static int material6(const RTCRayHit& q){
    return id6(q)<0?-1:int(meshes[refs[q.hit.instID[0]].mesh].slots[q.hit.primID]);
}
static void inspect(const std::string& source,const std::string& path){
    std::ifstream f(source);
    if(!f)throw std::runtime_error("Camera path");
    std::ifstream prior(path);
    if(prior)throw std::runtime_error("Keep previous verification");
    vector<Gate6> seq;Gate6 g;
    while(camera6(f,g))seq.push_back(g);
    if(seq.empty())throw std::runtime_error("No exposures");
    std::ofstream file(path);
    file.exceptions(std::ios::badbit|std::ios::failbit);
    file<<"frame,cut,floor,floor_id,floor_material,clear,clear_id,centre,centre_id,centre_material,near_pixels,mask_pixels,glass_pixels,sky_pixels,front,front_id,path_id,body_id,body_left,body_right,ceiling\n";
    file<<std::fixed<<std::setprecision(6);
    int count=0;
    for(auto& v:seq){
        const Shot& s=v.pose;
        illuminate(s,v.clock);
        Lens camera(s,1440);
        auto floor=trace(s.eye,{0,0,-1},999);
        auto ceiling=trace(s.eye,{0,0,1},999);
        auto centre=trace(s.eye,camera.fwd,FAR06);
        int collide=-1,closeID=-1,head=-1,body=-1;
        float clear=3.25f;
        // Sixty-four approximately equal solid angles around the lens and
        // the six poles. Maximum distance is capped at 3.25 m.
        for(int i=-6;i<64;i++){
            V dir{};
            if(i<0){
                V axis[6]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
                dir=axis[i+6];
            }else{
                float z=(i+.5f)/32.f-1.f;
                float r=sqrtf(1-sq(z));
                dir={cosf(i*2.399963f)*r,sinf(i*2.399963f)*r,z};
            }
            auto q=trace(s.eye,dir,clear);
            if(id6(q)>=0){clear=q.ray.tfar;closeID=id6(q);}
        }
        V down={0,0,-1};
        float shoulders[2]={1.12f,1.12f};
        for(int j:{-1,1}){
            for(float drop:{-.12f,.13f,.62f,1.24f}){
                auto q=trace(s.eye+down*drop,camera.right*float(j),1.12f);
                int k=j>0;
                if(q.ray.tfar<shoulders[k])shoulders[k]=q.ray.tfar;
                if(q.ray.tfar<.229f)body=id6(q);
            }
        }
        if(count&&seq[count-1].cut==v.cut){
            V prev=seq[count-1].pose.eye;
            V delta=s.eye-prev;
            float travel=len(delta);
            if(travel>.00081f){
                for(float lateral:{0.f,-.207f,.207f}){
                    for(float drop:{0.f,-.083f,.137f,.62f,1.214f}){
                        V shift=camera.right*lateral+down*drop;
                        int k=id6(trace(prev+shift,unit(delta),travel+.00016f));
                        if(k>=0){
                            if(drop==0&&lateral==0)collide=k;
                            else body=k;
                        }
                    }
                }
            }
        }
        // Framing histogram in a regular 33x15 grid. Foreground leaves are
        // reported independently of obstructions near the physical camera.
        int near=0,mask=0,glass=0,sky=0;
        float first=FAR06;
        for(int y=-7;y<=7;++y)for(int x=-16;x<=16;++x){
            V d=unit(camera.fwd+camera.up*(y*40.5f/camera.focal)+camera.right*(x*43.f/camera.focal));
            auto q=trace(s.eye,d,FAR06);
            float distance=q.ray.tfar;
            if(id6(q)==-1){sky++;continue;}
            if(distance<first){first=distance;head=id6(q);}
            if(distance<.346f)near++;
            u32 mode=mat(q).mode;
            if(distance<min(10.f,v.focus*.52f)&&(mode==1||mode==17||mode==18||mode==22))mask++;
            if(mode==2||mode==19)glass++;
        }
        file<<count<<','<<v.cut<<','<<floor.ray.tfar<<','<<id6(floor)<<','<<material6(floor)<<','
            <<clear<<','<<closeID<<','<<centre.ray.tfar<<','<<id6(centre)<<','<<material6(centre)<<','
            <<near<<','<<mask<<','<<glass<<','<<sky<<','<<first<<','<<head<<','<<collide<<','<<body<<','
            <<shoulders[0]<<','<<shoulders[1]<<','<<ceiling.ray.tfar<<'\n';
        ++count;
    }
    file.close();
    fprintf(stderr,"Audited %d poses with 495 film gate samples per pose: %s\n",count,path.c_str());
}
int main(int argc,char** argv){
    if(argc!=2&&argc!=4)return 1;
    load(argv[1]);
    if(argc==4)inspect(argv[2],argv[3]);
    else{
        std::string source,path;
        fprintf(stderr,"Ready for local views\n");
        while(std::cin>>source){
            if(source=="done")break;
            if(!(std::cin>>path))break;
            try{inspect(source,path);}
            catch(const std::exception& e){fprintf(stderr,"Failed: %s\n",e.what());}
        }
    }
    rtcReleaseScene(scene);
    for(auto &m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
}
