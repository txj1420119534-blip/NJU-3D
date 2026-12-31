// Compact quadratic B-spline reconstruction of the individual ray samples.
// Diffusion happens in linear light, before highlight rolloff, grain or OIDN.
#pragma once
#include "../stage.hpp"

namespace scope {
struct Photosite {
    V flux;
    float area;
    V resolve()const{return flux/max(area,1.e-8f);}
};

struct Sensor {
    int width=0,height=0;
    vector<Photosite> film;
    void clear(int w,int h){
        width=w;height=h;
        film.assign(size_t(w)*h,Photosite{});
    }
    struct Pixel {
        Photosite tap[3][3];
        // Repeated box convolution. The three weights sum to one and
        // their first moment equals the continuous sample position.
        static std::array<float,3> kernel(float d){
            return {.5f*sq(.5f-d),.75f-d*d,.5f*sq(.5f+d)};
        }
        void expose(V signal,float dx,float dy){
            auto wx=kernel(dx),wy=kernel(dy);
            for(int j=0;j<3;++j)for(int k=0;k<3;++k){
                float weight=wx[k]*wy[j];
                tap[j][k].flux+=signal*weight;
                tap[j][k].area+=weight;
            }
        }
    };
    // Apply the film's per-pixel affine aerial perspective before sharing.
    // Divide by that pixel's own ray count, including for adaptive captures.
    void develop(int x,int y,const Pixel& cell,V black,V span,float exposure,int count){
        float inv=1.f/count;
        for(int j=max(0,1-y);j<min(3,height-y+1);++j)
            for(int k=max(0,1-x);k<min(3,width-x+1);++k){
                auto& in=cell.tap[j][k];
                auto& out=film[size_t(y+j-1)*width+x+k-1];
                out.flux+=(black*in.area+span*in.flux)*(inv*exposure);
                out.area+=in.area*inv;
            }
    }
};
} // namespace scope
