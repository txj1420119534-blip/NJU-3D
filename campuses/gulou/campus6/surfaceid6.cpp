// Report measured use of material slots and geometric backing. No screen
// colour judgement here, just the objects a pinhole camera can actually see.
#include "cinema6.hpp"
#include <map>
#include <iostream>
struct Tally { unsigned hits=0,sheltered=0,horizontal=0; float span=0; };
int main(int argc,char** argv){
    if(argc!=3){std::cerr<<"surfaceid6 survey.geo poses.txt\n";return 1;}
    load(argv[1]);
    std::ifstream f(argv[2]);
    if(!f)throw std::runtime_error("Need camera file");
    Gate6 shot;unsigned frame=0;
    int w=384,h=162;
    std::cout<<"frame,mesh,slot,hits,cover,horizontal,max_side_m\n";
    while(camera6(f,shot)){
        Lens a(shot.pose,w);
        illuminate(shot.pose,shot.clock);
        std::map<std::pair<u32,u32>,Tally> score;
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            V d=unit(a.fwd+a.up*((h*.5f-y-.5f)/a.focal)+a.right*((x+.5f-w*.5f)/a.focal));
            auto q=trace(a.eye,d);
            V origin=a.eye;
            for(int i=0;i<5&&q.hit.geomID!=RTC_INVALID_GEOMETRY_ID&&mat(q).mode==19;i++){
                origin=origin+d*(q.ray.tfar+.002f);
                q=trace(origin,d);
            }
            if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)continue;
            auto mesh=refs[q.hit.instID[0]].mesh;
            auto& obj=meshes[mesh];
            u32 id=obj.slots[q.hit.primID];
            auto &count=score[{mesh,id}];
            count.hits++;
            V n=worldNormal(q,d),p=origin+d*q.ray.tfar;
            if(fabsf(n.z)>.73f)count.horizontal++;
            auto roof=trace(p+n*.012f,V{0,0,1},6.5f);
            if(roof.hit.geomID!=RTC_INVALID_GEOMETRY_ID)count.sheltered++;
            RTCGeometry g=rtcGetGeometry(obj.scene,0);
            auto r=((const Finish6::Tri*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_INDEX,0))[q.hit.primID];
            const V* v=(const V*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_VERTEX,0);
            float L=max(len(v[r.a]-v[r.b]),max(len(v[r.b]-v[r.c]),len(v[r.c]-v[r.a])));
            count.span=max(count.span,L);
        }
        for(auto& e:score){
            auto s=e.second;
            std::cout<<frame<<','<<e.first.first<<','<<e.first.second<<','<<s.hits<<','
                     <<s.sheltered<<','<<s.horizontal<<','<<s.span<<'\n';
        }
        std::cout.flush();frame++;
    }
    return frame?0:2;
}
