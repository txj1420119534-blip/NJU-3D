// Energy-preserving veiling glare around bright objects in a linear buffer.
// Two separable six-tap pairs. Radii scale with the width of the aperture.
#pragma once
#include "stage.hpp"

struct Glare {
    int w=0,h=0,shrink=3;
    vector<V> core,temp,near,far;
    void setup(int width,int height){
        shrink=max(2,width/460);
        w=(width+shrink-1)/shrink;
        h=(height+shrink-1)/shrink;
        for(auto ptr:{&core,&temp,&near,&far})ptr->resize(w*h);
    }
    void kernel(const vector<V>&src,vector<V>&out,int step) {
        for(int pass=0;pass<2;++pass){
            const auto&input=pass?temp:src;
            auto&result=pass?out:temp;
            #pragma omp parallel for schedule(static)
            for(int j=0;j<h;++j)for(int i=0;i<w;++i){
                V sum{};
                const float weights[4]={.3125f,.234375f,.09375f,.015625f};
                for(int d=-3;d<=3;++d){
                    int x=pass?i:std::clamp(i+step*d,0,w-1);
                    int y=pass?std::clamp(j+step*d,0,h-1):j;
                    sum+=input[y*w+x]*weights[abs(d)];
                }
                result[j*w+i]=sum;
            }
        }
    }
    template<class Image> void build(const Image& pixels,int width,int height,float threshold){
        #pragma omp parallel for schedule(static)
        for(int j=0;j<h;j++)for(int i=0;i<w;i++){
            V c{};
            for(int y=j*shrink;y<min(height,j*shrink+shrink);y++)
                for(int x=i*shrink;x<min(width,i*shrink+shrink);x++){
                    V p=pixels[y*width+x].colour;
                    float energy=luminance(p);
                    c+=p*(sat((energy-threshold)*1.114f));
                }
            core[j*w+i]=c/float(shrink*shrink);
        }
        kernel(core,near,1);
        kernel(near,far,2);
        kernel(far,core,4);
    }
    V mixfield(const vector<V>&src,int x,int y)const{
        float u=std::clamp((x+.5f)/shrink-.5f,0.f,w-1.001f);
        float v=std::clamp((y+.5f)/shrink-.5f,0.f,h-1.001f);
        int i=int(u),j=int(v);
        const V *p=&src[j*w+i];
        return mix(mix(p[0],p[1],u-i),mix(p[w],p[w+1],u-i),v-j);
    }
    V add(V colour,int x,int y,float amount,float threshold)const{
        V scatter=mixfield(near,x,y)*.41f+mixfield(far,x,y)*.34f+mixfield(core,x,y)*.25f;
        float hot=sat((luminance(colour)-threshold)*1.114f);
        return colour*(1.f-amount*hot)+scatter*amount;
    }
};
