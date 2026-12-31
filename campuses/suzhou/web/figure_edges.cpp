// Measure first contacts of actual figure mesh edges against the full
// architectural scene. This is a diagnostic, not a solid boolean.
#define SUZHOU_INDEX_ONLY
#include "../atlas/pick.cpp"
#include <set>
#include <map>
#include <tuple>

struct Crossings{
    int count=0;
    V lo{1000,1000,1000},hi{-1000,-1000,-1000};
    void add(V p){
        count++;
        lo={std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z)};
        hi={std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z)};
    }
};
bool body(const std::string &key){
    return key.rfind("person_",0)==0||key.rfind("sitting_",0)==0||key.rfind("canteen_17_guest_",0)==0;
}
int main(int argc,char **argv){
    if(argc!=4&&argc!=5)return 2;
    threads=1;
    load(argv[1],argv[2]);
    const Index parts(argv[1],argv[2]);
    std::ifstream in(argv[1],std::ios::binary),ls(argv[3]);
    std::string key;
    int nm,np,style,color;float r;
    if(!(ls>>key>>nm>>np)||key!="SJ01")return 3;
    vector<std::string> mats;
    vector<std::pair<std::string,int>> objects{{"",0}};
    for(int i=0;i<nm;i++){
        ls>>key>>color>>r>>style;mats.push_back(key);
    }
    struct Part{std::string name;long offset;int n,f,c;};
    vector<Part> poses;
    for(int i=0;i<np;i++){
        long offset;int n,f,c,lod;
        if(!(ls>>key>>offset>>n>>f>>c>>lod))return 4;
        if(body(key))poses.push_back({key,offset,n,f,c});
        else for(int j=0;j<c;j++)objects.push_back({key,j});
    }
    int count=0;long rays=0;
    struct Trial{float u,v,turn;};
    std::map<std::pair<std::string,int>,vector<Trial>> tries;
    const bool fitting=argc==5;
    if(fitting){
        std::ifstream list(argv[4]);std::string name;int i;Trial t;
        while(list>>name>>i>>t.u>>t.v>>t.turn)tries[{name,i}].push_back(t);
        if(!list.eof()||tries.empty())return 6;
        std::cout<<"figure,id,u,v,turn,crossings,soles,hip\n";
    }else std::cout<<"figure,id,object,instance,body,surface,count,min_x,min_y,min_z,max_x,max_y,max_z\n";
    for(const auto &a:poses){
        in.seekg(a.offset);
        auto v=read<V>(in,a.n);auto faces=read<Face>(in,a.f);
        auto cm=read<uint32_t>(in,a.f);auto tr=read<Transform>(in,a.c);
        using Edge=std::tuple<uint32_t,uint32_t,uint32_t>;
        std::set<Edge> edges;
        for(int j=0;j<a.f;j++){
            const auto &f=faces[j];
            auto insert=[&](uint32_t u,uint32_t w){
                if(u!=w)edges.emplace(std::min(u,w),std::max(u,w),cm[j]);
            };
            insert(f.a,f.b);insert(f.b,f.c);insert(f.c,f.a);
            if(f.c!=f.d){insert(f.c,f.d);insert(f.d,f.a);}
        }
        for(int i=0;i<a.c;i++){
            auto &selected=tries[{a.name,i}];
            if(!fitting)selected.push_back({0,0,0});
            count++;
            for(const auto &test:selected){
                auto t=tr[i];
                t.x+=std::cos(t.a)*test.u-std::sin(t.a)*test.v;
                t.y+=std::sin(t.a)*test.u+std::cos(t.a)*test.v;
                t.a+=test.turn;
                const float c=std::cos(t.a)*t.s,s=std::sin(t.a)*t.s;
                auto at=[&](V p){return V{t.x+c*p.x-s*p.y,t.y+s*p.x+c*p.y,t.z+t.s*p.z};};
                const bool sitting=a.name.rfind("sitting_",0)==0;
                int unwanted=0;float error=0,hip=0;
                if(fitting){
                    auto diff=[&](V p,float depth){
                        Hit h;return hit(at(p),-UP,h,3,2)?std::abs(h.dist-depth*t.s):2.f;
                    };
                    for(const auto &p:v)if(std::abs(p.z)<.0001f)
                        error=std::max(error,diff({p.x,p.y,.588f},.588f));
                    if(sitting)for(float y:{-.062f,0.f,.062f})
                        hip=std::max(hip,diff({0.f,y,.566f},.066f));
                    if(error>.024f||hip>.017f)continue;
                }
                std::map<Edge,Crossings> counts;
                for(auto [j,k,m]:edges){
                    if(std::max(v[j].z,v[k].z)<.025f)continue;
                    V p=at(v[j]),q=at(v[k]),d=q-p;
                    const float length=std::sqrt(dot(d,d));
                    if(length<.00005f)continue;
                    d=d/length;
                    Hit h;
                    rays++;
                    // Compensate the film kernel's secondary-ray offset. Do
                    // not count contacts outside of the original edge.
                    if(hit(p-d*.002f,d,h,3,length+.0021f)&&h.dist>.0019f){
                        float u=clamp((h.dist-.002f)/length);
                        V local=mix(v[j],v[k],u);
                        if(local.z<.025f)continue;
                        if(fitting){
                            if(!(sitting&&local.z>.47f&&local.z<.516f&&local.x<.335f))++unwanted;
                            continue;
                        }
                        counts[{parts.find(h),m,h.mat}].add(local);
                    }
                }
                if(fitting){
                    std::cout<<a.name<<","<<i<<","<<test.u<<","<<test.v<<","<<test.turn
                             <<","<<unwanted<<","<<error<<","<<hip<<"\n";
                    continue;
                }
                for(auto &[k,b]:counts){
                    auto [id,m,hitmat]=k;
                    const auto &[owner,slot]=objects.at(id);
                    std::cout<<a.name<<","<<i<<","<<owner<<","<<slot<<","<<mats.at(m)<<","
                             <<mats.at(hitmat)<<","<<b.count<<","<<b.lo.x<<","<<b.lo.y<<","<<b.lo.z
                             <<","<<b.hi.x<<","<<b.hi.y<<","<<b.hi.z<<"\n";
                }
            }
        }
    }
    std::cerr<<"examined "<<count<<" figures "<<rays<<" edge rays\n";
    if(rtcGetDeviceError(device)!=RTC_ERROR_NONE)throw std::runtime_error("intersection failed");
    rtcReleaseScene(world);rtcReleaseDevice(device);
    return count==559?0:5;
}
