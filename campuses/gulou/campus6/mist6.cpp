// Gulou VI. Additional stills with backlit, ground-hugging aerosol.
// The sun vector, surface shading, cameras and geometry are shared with
// film6. Integrate direct visibility along the frustum up to each hit.
// This does not alter or filter frames in the film master.
#include "cinema6.hpp"
#include <filesystem>
using namespace Negative6;

#include "air6.hpp"

namespace Mist6 {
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
