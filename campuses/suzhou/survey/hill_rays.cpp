// Compile with the checked return_coat study in the include path.
// Record the terms of the first exterior reflection separately from
// transmission. Invoke the same trace on the same normal and pixel seed.
#define main render_main
#include "study.cpp"
#undef main

static void component(int camera,const Cam &cam){
    V forward=unit(cam.q-cam.p);
    V right=unit(cross(forward,UP));
    V up=unit(cross(right,forward));
    right=right*std::cos(cam.roll)+up*std::sin(cam.roll);
    up=unit(cross(right,forward));
    float s=36.f/cam.lens;
    // Sample the folded roof, the bridge, and both new roof lights.
    for(int y=11;y<536;y+=11)for(int x=92;x<955;x+=11){
        float u=(x+.5f-480.f)*s/960.f,v=(270.f-y-.5f)*s/960.f;
        V d=unit(forward+right*u+up*v);
        Hit h;
        if(!hit(cam.p,d,h,3,64.f)||!h.outside)continue;
        const Material &m=material[h.mat];
        if(m.type!=COATED||m.lowerPane)continue;
        V p=cam.p+d*h.dist;
        V R=reflected(p+h.n*.009f,reflect(d,h.n));
        float fr=std::pow(1.f-clamp(-dot(h.n,d)),5);
        float f=.689f+.21f*fr;
        Seed seed{mixhash(10007u+unsigned(x+y*960))};
        V old=trace(cam.p,d,seed);
        V T=(old-R*m.color*f)/(1.f-f);
        float a[]={float(camera),float(x),float(y),p.x,p.y,p.z,h.n.x,h.n.y,h.n.z,
                   fr,R.x,R.y,R.z,T.x,T.y,T.z,old.x,old.y,old.z};
        if(fwrite(a,sizeof(a),1,stdout)!=1)throw std::runtime_error("output");
    }
}


int main(int argc,char **argv){
    if(argc!=7)return 2;
    bright=std::atof(argv[4]);
    hemi=std::atof(argv[5]);
    exposure=std::atof(argv[6]);
    threads=1;
    W=960;H=540;spp=1;
    load(argv[1],argv[2]);
    std::ifstream file(argv[3]);
    Cam c;
    int n=0;
    while(file>>c.p.x>>c.p.y>>c.p.z>>c.q.x>>c.q.y>>c.q.z
              >>c.lens>>c.ortho>>c.dx>>c.dy>>c.roll){
        if(c.ortho!=0||c.dx!=0||c.dy!=0||c.lens<11.f||c.lens>14.f)return 3;
        component(n++,c);
    }
    rtcReleaseScene(world);
    rtcReleaseDevice(device);
    return n==76 ? 0 : 4;
}
