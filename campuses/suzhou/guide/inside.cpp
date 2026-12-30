// The full, static film scene except for the moving parts. Each door leaf
// and car has one local scene. Rotations in SJ01 are constant. Query the
// local geometry at the exact packed transform after each LiftBank update.
#define main film_main_unused
#include "../film/preview.cpp"
#undef main
#include <map>

struct Moving {
    RTCScene scene=nullptr;
    RTCBounds bb{};
    vector<uint32_t> materials;
    V origin{};
    float c,s;
    bool ready=false;

    void build(std::ifstream &in,long offset,int n,int f){
        in.seekg(offset);
        auto xyz=read<V>(in,n);
        auto faces=read<Face>(in,f);
        auto mat=read<uint32_t>(in,f);
        const auto t=read<Transform>(in,1)[0];
        origin={t.x,t.y,t.z};c=std::cos(t.a)*t.s;s=std::sin(t.a)*t.s;
        const float scale=std::hypot(c,s);
        scene=rtcNewScene(device);
        auto geom=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
        V *v=static_cast<V*>(rtcSetNewGeometryBuffer(geom,RTC_BUFFER_TYPE_VERTEX,
                              0,RTC_FORMAT_FLOAT3,sizeof(V),n));
        for(auto p:xyz)*v++={p.x*c-p.y*s,p.x*s+p.y*c,p.z*scale};
        auto nt=f+std::count_if(faces.begin(),faces.end(),[](Face e){return e.c!=e.d;});
        Tri *ids=static_cast<Tri*>(rtcSetNewGeometryBuffer(geom,RTC_BUFFER_TYPE_INDEX,
                                  0,RTC_FORMAT_UINT3,sizeof(Tri),nt));
        for(int j=0;j<f;++j){
            auto e=faces[j];
            *ids++={e.a,e.b,e.c};materials.push_back(mat[j]);
            if(e.c!=e.d){*ids++={e.a,e.c,e.d};materials.push_back(mat[j]);}
        }
        rtcCommitGeometry(geom);rtcAttachGeometry(scene,geom);rtcReleaseGeometry(geom);
        rtcCommitScene(scene);
        rtcGetSceneBounds(scene,&bb);
        if(rtcGetDeviceError(device)!=RTC_ERROR_NONE)throw std::runtime_error("local scene build failed");
    }
    void move(V xyz,float u,float v){
        if(std::hypot(c-u,s-v)>1.e-6f||(!ready&&dot(origin-xyz,origin-xyz)>1.e-8f))
            throw std::runtime_error("contact stream has unexpected placement");
        origin=xyz;ready=true;
    }
    bool near(V eye)const{
        V p=eye-origin;
        return p.x>=bb.lower_x-.401f&&p.x<=bb.upper_x+.401f&&
               p.y>=bb.lower_y-.401f&&p.y<=bb.upper_y+.401f&&
               p.z>=bb.lower_z-.501f&&p.z<=bb.upper_z+3.001f;
    }
    void test(V pos,V dir,float &lim,int &mat)const{
        RTCRayHit r{};r.ray=ray(pos-origin,dir,lim,3);
        r.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        r.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene,&r);
        if(r.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
            lim=r.ray.tfar;mat=materials.at(r.hit.primID);
        }
    }
};

int main(int argc,char **argv){
    if(argc!=4)return 2;
    threads=1;load(argv[1],argv[2]);
    std::map<std::string,Moving> moving;
    std::ifstream in(argv[1],std::ios::binary),spec(argv[3]);
    int count,n,f,instances,lod;
    std::string key;
    long offset;
    if(!(spec>>count)||count<1)return 3;
    while(spec>>key>>offset>>n>>f>>instances>>lod){
        if(instances!=1||moving.count(key))return 4;
        moving[key].build(in,offset,n,f);
    }
    if(!spec.eof()||int(moving.size())!=count)return 5;
    std::ios::sync_with_stdio(false);std::cin.tie(nullptr);
    V directions[12];
    for(int i=0;i<12;++i){
        float angle=i*PI/6;
        directions[i]={std::cos(angle),std::sin(angle),0};
    }
    vector<Moving*> nearby;
    auto check=[&](V p,V d,float &distance,int &mat){
        Hit h;
        if(hit(p,d,h,3,distance)){distance=h.dist;mat=h.mat;}
        for(auto part:nearby)part->test(p,d,distance,mat);
    };
    std::cout<<"a,b,step,x,y,z,clearance,side,above,floor,top,under\n";
    std::cout.precision(8);
    char command;
    int a,b,seq,changes=0,samples=0;
    V p;
    while(std::cin>>command){
        if(command=='D'){
            float u,v;
            if(!(std::cin>>key>>p.x>>p.y>>p.z>>u>>v))return 6;
            moving.at(key).move(p,u,v);changes++;continue;
        }
        if(command!='P'||!(std::cin>>a>>b>>seq>>p.x>>p.y>>p.z))return 7;
        nearby.clear();
        for(auto &entry:moving){
            auto &part=entry.second;
            if(!part.ready)return 8;
            if(part.near(p))nearby.push_back(&part);
        }
        int side=-1,top=-1,under=-1;
        float closest=.4f,above=.5f,down=3.f;
        for(float z:{.35f,.68f,1.02f,1.37f,1.63f})
            for(auto d:directions)check(p-UP*(1.63f-z),d,closest,side);
        check(p,UP,above,top);check(p,-UP,down,under);samples++;
        std::cout<<a<<","<<b<<","<<seq<<","<<p.x<<","<<p.y<<","<<p.z
                 <<","<<closest<<","<<side<<","<<above<<","<<down<<","<<top<<","<<under<<"\n";
    }
    for(auto &entry:moving)rtcReleaseScene(entry.second.scene);
    rtcReleaseScene(world);rtcReleaseDevice(device);
    std::cerr<<count<<" movers, "<<changes<<" transforms, "<<samples<<" samples\n";
    return !std::cin.eof()||samples==0||!std::cout?9:0;
}
