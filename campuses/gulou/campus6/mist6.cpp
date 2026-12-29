// Gulou VI. Additional stills with backlit, ground-hugging aerosol.
// The sun vector, surface shading, cameras and geometry are shared with
// film6. Integrate direct visibility along the frustum up to each hit.
// This does not alter or filter frames in the film master.
#include "cinema6.hpp"
#include <filesystem>
using namespace Negative6;

namespace Mist6 {
constexpr float reach=86.f;
struct Path {
    float lost=0.f,direct=0.f;
    Path operator+(Path b) const {return {lost+b.lost,direct+b.direct};}
    Path operator*(float v) const {return {lost*v,direct*v};}
};
inline Path blend(Path a,Path b,float u){return a*(1.f-u)+b*u;}
struct Air {
    vector<Path> tab;
    int cols,rows,n;
    float px,py;
    explicit Air(const Frame6& film,float density,int cells,int count){
        const auto& lens=film.lens;
        n=count;cols=cells+1;
        rows=1+max(8,int(.5f+cells*(float(film.h)/film.w)));
        px=float(cols-1)/film.w;py=float(rows-1)/film.h;
        tab.resize(size_t(rows)*cols*(n+1));
        if(density==0)return;
        float before=omp_get_wtime();
        V U=unit(V{sun.y,-sun.x,0.f});
        V S={-U.y*sun.z,U.x*sun.z,U.y*sun.x-U.x*sun.y};
        // Each table stores 1 - T and a running integral of visible direct
        // illumination. Stratify the path and the sun disc with a distinct
        // phase per cell. Integrate in metres, not projected depth.
        #pragma omp parallel for schedule(dynamic,2)
        for(int y=0;y<rows;y++)for(int x=0;x<cols;x++){
            V d=unit(lens.fwd+lens.right*((x/px-film.w*.5f)/lens.focal)
                             +lens.up*((film.h*.5f-y/py)/lens.focal));
            Path *column=&tab[(y*cols+x)*(n+1)];
            float t=1.f,amount=0.f;
            float shift=hash(3+x*31,-400+y*23);
            float angle=hash(x-38,y+461);
            float start=0.f;
            for(int j=0;j<n;j++){
                const float stop=reach*sq((j+1.f)/n);
                const float u=fract(shift+j*.6180339887f);
                const float a=6.2831853f*fract(angle+j*.7548776662f);
                const float r=.00463f*sqrtf(fract(shift+j*.56984029f));
                V ray=unit(sun+U*(r*cosf(a))+S*(r*sinf(a)));
                float distance=start+(stop-start)*u;
                V p=lens.eye+d*distance;
                // Local height and sparse variation in world space. Fade the
                // near integral smoothly before the distant city atmosphere.
                float h=max(0.f,p.z-lens.eye.z+1.25f);
                float w=(.83f+.32f*noise(.065f*p.x,.065f*p.y+.044f*p.z))
                         *expf(-.112f*h)*fade((reach-distance)*.051f);
                float portion=t*(1.f-expf(-density*w*(stop-start)));
                float visible=shadow(p,ray,437.f);
                if(visible>0 && film.rider.layer && film.rider.blocks(p,ray))visible=0;
                if(visible>0 && film.airLayer.layer && film.airLayer.blocks(p,ray,38.f))visible=0;
                amount+=portion*visible;
                t-=portion;
                column[j+1]={1.f-t,amount};
                start=stop;
            }
        }
        double total=0,direct=0;
        for(int i=0;i<rows*cols;i++){
            auto v=tab[i*(n+1)+n];
            total+=v.lost;direct+=v.direct;
        }
        fprintf(stderr,"Volume %dx%dx%d, extinction %.4f, key %.4f, %.2fs\n",
                cols,rows,n,total/(rows*cols),direct/(rows*cols),omp_get_wtime()-before);
    }
    inline Path at(float x,float y,float distance) const {
        float u=max(0.f,x*px),v=max(0.f,y*py),f=n*sqrtf(sat(distance/reach));
        int i=min(int(u),cols-2),j=min(int(v),rows-2),k=min(int(f),n-1);
        auto probe=[&](int dx,int dy){
            const auto *pair=&tab[((j+dy)*cols+i+dx)*(n+1)+k];
            return blend(pair[0],pair[1],f-k);
        };
        return blend(blend(probe(0,0),probe(1,0),u-i),
                     blend(probe(0,1),probe(1,1),u-i),v-j);
    }
    inline V scatter(V surface,V d,Path p) const {
        // Henyey-Greenstein phase normalized to a unit spherical average.
        // The unshadowed term models diffuse skylight. Treat the visible
        // solar disk separately. The normalization uses pi from the existing
        // diffuse surface light and 4*pi from the scattering integral.
        constexpr float g=.595f;
        float a=1.f+g*g-2.f*g*dot(d,sun);
        float phase=(1.f-g*g)/(a*sqrtf(a));
        V skyTerm=skyFill*(.48f*p.lost);
        V beam=keyLight*V{1.12f,.95f,.785f}*(.25f*cloud*phase*p.direct);
        return surface*(1.f-p.lost)+(skyTerm+beam)*.945f;
    }
};
void expose(const Gate6& gate,int w,int h,int passes,float density,int columns,int layers,bool pair){
    Frame6 cam(gate,w,h);
    Air air(cam,density,columns,layers);
    vector<Pixel> buf(w*h);
    vector<History> lit(w*h);
    vector<V> hdr(w*h),plain;
    if(pair)plain.resize(w*h);
    auto protect=[](V c){return c*(1.f/max(1.f,max6(c)*.0866f));};
    for(int i=0;i<passes;i++){
        float dx=passes==1?0:(i+.5f)/passes-.5f;
        float dy=passes==1?0:fract(.5f+(i-(passes-1)*.5f)*.61803399f)-.5f;
        float r=passes==1?0:sqrtf(fract((i+.5f)*.75487766f));
        float p=passes==1?0:sqrtf(fract((i+.5f)*.56984029f));
        float a=i*2.3999632f,b=i*3.8550768f;
        cam.expose(dx,dy,r*cosf(a),r*sinf(a),p*cosf(b),p*sinf(b),buf,lit);
        const auto& lens=cam.lens;
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;y++){
            V row=lens.fwd+lens.up*((h*.5f-y-.5f-dy)/lens.focal);
            for(int x=0;x<w;x++){
                int j=y*w+x;
                auto t=lit[j];
                float u=x+.5f+dx;
                V d=unit(row+lens.right*((u-w*.5f)/lens.focal));
                V c=air.scatter(t.rgb,d,air.at(u,y+.5f+dy,t.depth));
                hdr[j]=hdr[j]+protect(c);
                if(pair)plain[j]=plain[j]+protect(t.rgb);
            }
        }
        if(i==0||(i+1)%4==0||i+1==passes)fprintf(stderr,"  %d/%d centre %.3f\n",
            i+1,passes,lit[w*(h/2)+w/2].depth);
    }
    Stock6 stock;
    stock.stops=gate.stop;stock.temperature=gate.white;
    stock.saturation=gate.density;stock.grain=.61f;
    auto print=[&](vector<V>& img){
        for(auto& c:img)c=c*(1.f/passes);
        auto bytes=stock.print(img,w,h,17);
        if(fwrite(bytes.data(),1,bytes.size(),stdout)!=bytes.size()||fflush(stdout))
            throw std::runtime_error("Still stream");
    };
    if(pair)print(plain);
    print(hdr);
}
}
int main(int argc,char** argv){
    if(argc!=15){
        fprintf(stderr,"mist6 scene.geo maps.bin cameras width height passes field lights first count density columns layers pair(0/1)\n");
        return 1;
    }
    int w=std::stoi(argv[4]),h=std::stoi(argv[5]),spp=std::stoi(argv[6]);
    int start=std::stoi(argv[9]),count=std::stoi(argv[10]);
    float air=std::stof(argv[11]);
    int cells=std::stoi(argv[12]),layers=std::stoi(argv[13]),pair=std::stoi(argv[14]);
    if(min(w,h)<32||max(w,h)>8192||h>w||spp<1||spp>256||air<0||air>.08f||
         cells<8||cells>640||layers<8||layers>300||pair<0||pair>1)return 2;
    std::ifstream src(argv[3]);
    Gate6 gate;
    vector<Gate6> views;
    while(camera6(src,gate))views.push_back(gate);
    if(start<0||count<1||count>int(views.size())-start)return 3;
    load(argv[1]);atlas(argv[2]);skylight(argv[7]);lights(argv[8]);
    Finish6::read((std::filesystem::path(argv[1]).parent_path()/"film.bin").c_str());
    for(int i=start;i<start+count;i++){
        double then=omp_get_wtime();
        fprintf(stderr,"Exposure %d at %.3fs, aperture %.2f\n",i,views[i].clock,views[i].aperture);
        Mist6::expose(views[i],w,h,spp,air,cells,layers,pair);
        fprintf(stderr,"Finished %d: %.2fs\n",i,omp_get_wtime()-then);
    }
}
