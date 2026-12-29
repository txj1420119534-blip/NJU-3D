// Camera-space integration grid for single scattering. Samples live in
// world space. Each cell stores a prefix of optical depth and the part
// actually reached by the sun, including trees and window frames.
#pragma once
#include "sun.hpp"

namespace scope {
struct Air {
    static constexpr int steps=32;
    int cols=0,rows=0,stride=1;
    float reach=0.f;
    struct Lane {V prefix[steps+1];};
    vector<Lane> cells;
    static float phase(float c,float g){
        float h=1.f+g*g-2.f*g*c;
        return (1.f-g*g)/(h*sqrtf(max(.0001f,h)));
    }
    template<class Engine> void trace(const Engine& t,int width,int height){
        const Daylight& day=t.sun;
        const Frame& f=day.lens;
        stride=std::clamp(width/224,5,10);
        cols=(width+stride-1)/stride+1;
        rows=(height+stride-1)/stride+1;
        cells.resize(cols*rows);
        reach=f.indoor()?54.f:227.f;
        const float sigma=(f.indoor()?.00079f:.00064f)*f.haze;
        #pragma omp parallel for schedule(dynamic,2)
        for(int j=0;j<rows;j++)for(int i=0;i<cols;i++){
            V d=f.direction((i*stride-width*.5f)/width,(height*.5f-j*stride)/width);
            Lane& cell=cells[j*cols+i];
            V sum={};
            cell.prefix[0]=sum;
            float base=0.f;
            for(int k=1;k<=steps;k++){
                float end=reach*sq(float(k)/steps);
                float dist=base+(end-base)*(.16f+.68f*rand01((j*cols+i)*37891u+61037u*k));
                V p=f.eye+d*dist;
                float density=sigma*std::exp(-max(.0f,p.z+3.f)/62.f);
                float path=(end-base)*density;
                float reachSun=0;
                if(day.twilight<.99f&&path>.000005f){
                    reachSun=luminance(visibility(t.stage,p,day.sun,f.indoor(),603.f));
                }
                sum+=V{path,path*reachSun,0};
                cell.prefix[k]=sum;
                base=end;
            }
        }
    }
    V light(V colour,const Daylight& sun,int x,int y,V d,float depth)const{
        float u=(x+.5f)/stride,v=(y+.5f)/stride;
        float s=sqrtf(sat(depth/reach))*steps;
        int k=min(steps-1,int(s));
        int i=int(u),j=int(v);
        const auto* row=cells.data()+j*cols+i;
        auto pick=[&](int dx,int dy){
            const auto& p=row[dx+dy*cols].prefix;
            return mix(p[k],p[k+1],s-k);
        };
        V mass=mix(mix(pick(0,0),pick(1,0),u-i),mix(pick(0,1),pick(1,1),u-i),v-j);
        float c=dot(sun.sun,d);
        float through=std::exp(-mass.x);
        float lit=mass.y/max(mass.x,.00001f);
        float lobe=.152f*phase(c,.534f)+.028f*phase(c,.817f);
        V wash=sun.dome*.72f+sun.solar*(lobe*lit*(1.f-sun.twilight));
        return mix(wash,colour,through);
    }
};
} // namespace scope
