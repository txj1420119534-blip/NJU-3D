// First clear or silver surface from the bridge. Reuse the test renderer
// for every colour term, direction, seed, intersection and material ID.
#define main render_main
#include "study.cpp"
#undef main

static void record(int i,const Cam &cam){
    V forward=unit(cam.q-cam.p),right=unit(cross(forward,UP));
    V up=unit(cross(right,forward));
    right=right*std::cos(cam.roll)+up*std::sin(cam.roll);
    up=unit(cross(right,forward));
    float s=36.f/cam.lens;
    for(int y=94;y<490;y+=5)for(int x=5;x<955;x+=5){
        float u=(x+.5f-480.f)*s/960.f,v=(270.f-y-.5f)*s/960.f;
        V d=unit(forward+right*u+up*v);
        Hit h;
        if(!hit(cam.p,d,h,3,64.f)||!h.outside)continue;
        const Material &m=material[h.mat];
        bool window=h.mat==287||h.mat==288;
        if(!window&&(m.roof!=0&&m.roof!=1))continue;
        if((window&&m.type!=CLEAR)||(!window&&m.type!=COATED))
            throw std::runtime_error("window material");
        V p=cam.p+d*h.dist;
        V rd=reflect(d,h.n),o=p+h.n*.009f;
        Hit secondary;
        bool obj=hit(o,rd,secondary,1,955);
        V R=reflected(o,rd);
        V B=window?R:reflected(o,rd,m.roof)*m.color;
        float fr=std::pow(1.f-clamp(-dot(h.n,d)),5);
        float f=window?.075f+.58f*fr:.689f+.21f*fr;
        V filter=V{.91f,.952f,.975f}*(1.f-f);
        if(!window)filter=filter*finish[m.roof].z;
        Seed seed{mixhash(10007u+unsigned(x+y*960))};
        V old=trace(cam.p,d,seed);
        V T={ (old.x-B.x*f)/filter.x,(old.y-B.y*f)/filter.y,(old.z-B.z*f)/filter.z };
        float row[]={float(i),float(x),float(y),float(h.mat),obj?float(secondary.mat):-1.f,
              p.x,p.y,p.z,h.n.x,h.n.y,h.n.z,fr,
              R.x,R.y,R.z,T.x,T.y,T.z,old.x,old.y,old.z};
        if(fwrite(row,sizeof(row),1,stdout)!=1)throw std::runtime_error("output");
    }
}

int main(int argc,char **argv){
    if(argc!=7)return 2;
    bright=std::atof(argv[4]);hemi=std::atof(argv[5]);exposure=std::atof(argv[6]);
    threads=1;W=960;H=540;spp=1;
    load(argv[1],argv[2]);
    if(material.size()!=289||material[281].roof!=0||material[282].roof!=1)return 3;
    std::ifstream file(argv[3]);
    Cam c;
    int i=0;
    while(file>>c.p.x>>c.p.y>>c.p.z>>c.q.x>>c.q.y>>c.q.z
              >>c.lens>>c.ortho>>c.dx>>c.dy>>c.roll){
        if(c.ortho!=0||c.dx!=0||c.dy!=0||c.lens<11.f||c.lens>14.f)return 4;
        record(i++,c);
    }
    rtcReleaseScene(world);
    rtcReleaseDevice(device);
    return i==76 ? 0 : 5;
}
