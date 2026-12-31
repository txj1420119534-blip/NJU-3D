// Complete segments for the ordinary outdoor walking profile, including
// stair flights. Reuse the exact triangle clip and spatial index. Only the
// allowable rise and the bottom of the standing body differ from strip.cpp.
#define main level_access_main
#include "strip.cpp"
#undef main

int main(int argc,char** argv){
    try{
        check(argc==3,"walking_strip mesh.bin layout.txt <poses >clearance");
        std::ios::sync_with_stdio(false);
        std::cin.tie(nullptr);
        Tree tree;
        int id,index,last=0,at=-1;
        P p{},a{};
        while(std::cin>>id){
            check((std::cin>>index>>p.x>>p.y>>p.z)&&id>0&&
                  std::isfinite(p.x+p.y+p.z),"point");
            if(id!=last){
                check(id==last+1&&index==0&&(!last||at>=1),"journey header");
            }else{
                check(index==at+1&&dot(p-a,p-a)<=.104002*.104002&&
                      std::abs(p.z-a.z)<=.22901,"ordinary stride");
                tree.rows.emplace_back(id,index,a,p);
                // 316 mm above the lower foot, as in web/walk.js. Keep
                // the 84 mm cap above the higher eye and 500 mm probe.
                tree.rows.back().box.lo.z=std::min(a.z,p.z)-eye+.316;
            }
            a=p;last=id;at=index;
        }
        check(std::cin.eof()&&at>=1,"incomplete route");
        tree.build();
        scan(tree,argv[1],argv[2]);
        std::cout<<std::setprecision(16);
        for(const auto& s:tree.rows){
            std::cout<<s.route<<' '<<s.step<<' '<<std::sqrt(s.best)<<' '
                     <<s.proto<<' '<<s.instance<<' '<<s.face<<'\n';
        }
        std::cout.flush();
        check(bool(std::cout),"output error");
    }catch(const std::exception& e){
        std::cerr<<e.what()<<'\n';
        return 1;
    }
    return 0;
}
