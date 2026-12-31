// Measured positions on the three south facades, at true subpixel locations.
// Report first hits, the actual sun ray, the visible hemisphere and mirror ray.
#define main render_main
#include "study.cpp"
#undef main

static void probe(const Cam &cam,float x,float y,int row){
    V f=unit(cam.q-cam.p);
    V right=unit(cross(f,UP)),up=unit(cross(right,f));
    right=right*std::cos(cam.roll)+up*std::sin(cam.roll);
    up=unit(cross(right,f));
    V d=unit(f+(right*(x-960)+up*(540-y))*(36.f/cam.lens/1920.f));
    Hit surface{},second{};
    if(!hit(cam.p,d,surface,3,450.f))throw std::runtime_error("surface");
    V n=surface.n;
    V o=cam.p+d*surface.dist+n*.0045f;
    V mirror=reflect(d,n);
    bool visible=hit(o,mirror,second,1,955);
    float lit=dot(n,sun)>0&&!blocked(o,sun,1420.f);
    float fresnel=std::pow(1.f-clamp(-dot(n,d)),5);
    // Visible fraction in a cosine weighted hemisphere. First the local
    // recess, then a longer ray to include adjacent blocks and ground.
    Seed rng{mixhash(7919u+unsigned(row))};
    int open=0,far=0;
    for(int j=0;j<64;++j){
        V r=unit(n+rng.normal());
        open+=!blocked(o,r,2.2f);
        far+=!blocked(o,r,60.f);
    }
    V color{};
    for(int j=0;j<16;++j)color=color+trace(cam.p,d,rng);
    color=color/16.f;
    V refl=reflected(o,mirror);
    V channels={float(channel(color.x)),float(channel(color.y)),float(channel(color.z))};
    float result[]={float(surface.mat),float(surface.outside),surface.dist,
        n.x,n.y,n.z,lit,fresnel,float(open)/64.f,float(far)/64.f,
        visible?float(second.mat):-1.f,visible?second.dist:-1.f,
        dot(channels,{.299f,.587f,.114f}),dot(refl,{.2126f,.7152f,.0722f})};
    if(fwrite(result,sizeof(result),1,stdout)!=1)throw std::runtime_error("write");
}

int main(int argc,char **argv){
    if(argc!=7)return 2;
    bright=std::atof(argv[4]);hemi=std::atof(argv[5]);exposure=std::atof(argv[6]);
    threads=1;W=1920;H=1080;spp=1;
    load(argv[1],argv[2]);
    if(material.size()!=289)return 3;
    std::ifstream file(argv[3]);
    Cam c;
    vector<Cam> views;
    while(file>>c.p.x>>c.p.y>>c.p.z>>c.q.x>>c.q.y>>c.q.z
              >>c.lens>>c.ortho>>c.dx>>c.dy>>c.roll){
        if(c.ortho!=0||c.dx!=0||c.dy!=0||c.lens<=15.f||c.lens>=17.f)return 4;
        views.push_back(c);
    }
    if(views.size()!=2)return 5;
    int row=0,i;
    float x,y;
    while(std::cin>>i>>x>>y)probe(views.at(i),x,y,row++);
    rtcReleaseScene(world);
    rtcReleaseDevice(device);
    return row==244*42?0:6;
}
