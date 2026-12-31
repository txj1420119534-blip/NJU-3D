// Direct glass and the next visible surface in its reflected hemisphere.
// Probe the unmodified daylight renderer. Local image coordinates sample
// the viewing rays, with no input from photographs in this program.
#define main render_main
#include "study.cpp"
#undef main

static void record(int i,const Cam &cam){
    V forward=unit(cam.q-cam.p),right=unit(cross(forward,UP));
    V up=unit(cross(right,forward));
    right=right*std::cos(cam.roll)+up*std::sin(cam.roll);
    up=unit(cross(right,forward));
    float s=36.f/cam.lens;
    for(int y=4;y<490;y+=5)for(int x=545;x<955;x+=5){
        float u=(x+.5f-480.f)*s/960.f,v=(270.f-y-.5f)*s/960.f;
        V d=unit(forward+right*u+up*v);
        Hit h;
        if(!hit(cam.p,d,h,3,96.f)||!h.outside)continue;
        const Material &m=material[h.mat];
        if(m.roof<0||m.roof>2)continue;
        if(m.type!=COATED)throw std::runtime_error("panel material");
        V p=cam.p+d*h.dist;
        V rd=reflect(d,h.n),o=p+h.n*.009f;
        Hit first,upper;
        bool obj=hit(o,rd,first,1,955);
        bool again=hit(o,rd,upper,3,955);
        bool gl=again&&upper.outside&&material[upper.mat].roof==2&&m.roof==0;
        V second{};
        float angle=0.f;
        if(gl){
            V at=o+rd*upper.dist+upper.n*.009f;
            second=reflected(at,reflect(rd,upper.n),2);
            angle=std::pow(1.f-clamp(-dot(upper.n,rd)),5);
        }
        float fr=std::pow(1.f-clamp(-dot(h.n,d)),5);
        float f=.689f+.21f*fr;
        V R=reflected(o,rd,m.roof);
        V c=R*m.color*f;
        Seed seed{mixhash(10007u+unsigned(x+y*960))};
        V old=trace(cam.p,d,seed);
        V trans=old-c;
        float side=gl ? angle : -1.f;
        float row[]={float(i),float(x),float(y),float(h.mat),
            obj?float(first.mat):-1.f,again?float(upper.mat):-1.f,
            fr,side,rd.z,c.x,c.y,c.z,trans.x,trans.y,trans.z,
            second.x,second.y,second.z,old.x,old.y,old.z};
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
