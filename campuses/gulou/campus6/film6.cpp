// Offline Gulou camera. All motion and depth come from world-space rays.
#include "cinema6.hpp"
#include "gardenlayer6.hpp"
#include <filesystem>
using namespace Negative6;

void output6(const vector<uint8_t>& a){
    if(fwrite(a.data(),1,a.size(),stdout)!=a.size())throw std::runtime_error("Video stream");
    if(fflush(stdout))throw std::runtime_error("Flush stream");
}
double stamp(){return omp_get_wtime();}

void plate6(const Gate6& gate,int w,int h,int n){
    // Phyllotactic pupil and independent phase of sun disc. Avoid any
    // distortion of the camera around its focal point as the stop changes.
    vector<Pixel> buf(w*h);
    vector<History> light(w*h);
    vector<V> hdr(w*h);
    Frame6 camera(gate,w,h);
    for(int i=0;i<n;i++){
        float dx=n==1?0:(i+.5f)/n-.5f;
        float dy=n==1?0:fract(.5f+(i-(n-1)*.5f)*.61803399f)-.5f;
        float r=n==1?0:sqrtf(fract((i+.5f)*.75487766f));
        float p=n==1?0:sqrtf(fract((i+.5f)*.56984029f));
        float a=i*2.3999632f,b=i*3.8550768f;
        camera.expose(dx,dy,r*cosf(a),r*sinf(a),p*cosf(b),p*sinf(b),buf,light);
        #pragma omp parallel for
        for(int j=0;j<w*h;j++){
            V c=light[j].rgb;
#ifdef NJU_SEPARATE6
            Separations6::expose(j,c);
#endif
            hdr[j]=hdr[j]+c*(1.f/max(1.f,max6(c)*.0866f));
        }
        if(i==0||i+1==n||(i+1)%16==0)
            fprintf(stderr,"  %d/%d centre %.3f\n",i+1,n,light[w*(h/2)+w/2].depth);
    }
    for(auto& c:hdr)c=c*(1.f/n);
    Stock6 emulsion;
    emulsion.stops=gate.stop;emulsion.temperature=gate.white;
    emulsion.saturation=gate.density;emulsion.grain=.61f;
    output6(emulsion.print(hdr,w,h,17));
}

#ifndef NEGATIVE6_PLATES
#include "transport6.hpp"
#endif

int main(int argc,char** argv){
    if(argc<9||argc>13){
        fprintf(stderr,"film6 scene.geo maps.bin cameras width height passes field lights [first count [handle [garden]]]\n");
        return 1;
    }
    const int w=std::stoi(argv[4]),h=std::stoi(argv[5]),spp=std::stoi(argv[6]);
    if(w<32||h<32||w>12288||h>12288||spp<0)return 2;
    std::ifstream in(argv[3]);
    vector<Gate6> sequence;
    Gate6 g;
    while(camera6(in,g))sequence.push_back(g);
    const int first=argc>9?std::stoi(argv[9]):0;
    const int count=argc>10?std::stoi(argv[10]):int(sequence.size())-first;
    if(first<0||count<1||first+count>int(sequence.size()))return 3;
    double start=stamp();
    load(argv[1]);atlas(argv[2]);skylight(argv[7]);lights(argv[8]);
#ifdef NJU_STRIPE6
    Stripe6::set();
#endif
    Finish6::read((std::filesystem::path(argv[1]).parent_path()/"film.bin").c_str());
#ifndef NEGATIVE6_PLATES
    if(!spp)Negative6::identify(argv[1]);
#endif
    if(argc==13){
        Summer6::plants(argv[12],false);
#ifndef NEGATIVE6_PLATES
        // The new meshes are static. Their IDs must have empty deformation
        // records rather than aliasing the wind fields of the base scene.
        if(!Negative6::moving.empty())Negative6::moving.resize(meshes.size());
#endif
    }
    fprintf(stderr,"Load %.3fs. Aperture %dx%d\n",stamp()-start,w,h);
    if(spp){
        for(int f=first;f<first+count;f++){
            const auto& v=sequence.at(f);
            double before=stamp();
            fprintf(stderr,"Plate %d, %.1f mm %.2f m f/%.2f\n",f,v.pose.lens,v.focus,v.aperture);
#ifdef NJU_SEPARATE6
            Separations6::enter(f,w*h,spp);
#endif
            plate6(v,w,h,spp);
#ifdef NJU_SEPARATE6
            Separations6::flush(w,h,spp);
#endif
            fprintf(stderr,"Plate %d: %.3fs\n",f,stamp()-before);
        }
    }
#ifndef NEGATIVE6_PLATES
    else{
        motion6(sequence,first,count,w,h,argc>11?std::stoi(argv[11]):8);
    }
#else
    else return 4;
#endif
    rtcReleaseScene(scene);
    for(auto &m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
    fprintf(stderr,"Elapsed %.3fs\n",stamp()-start);
    return 0;
}
