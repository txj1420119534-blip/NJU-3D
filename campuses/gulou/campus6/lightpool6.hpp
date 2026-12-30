// A wet foreground can see a tiny lamp through a very small fraction
// of the microfacet orientations. Reconstruct only this path. The dry
// image, edges, direct lights, clouds and reflected architecture stay put.
#pragma once
namespace LightPool6 {
using namespace Negative6;
struct Return {
    V energy{};
    unsigned receiver=0;
};
struct Film {
    int w,h;
    vector<Return> hits;
    vector<V> strip;
    Film(int width,int height):w(width),h(height),hits(size_t(w)*h),strip(hits.size()){}
    static bool connected(const Pixel& a,const Pixel& b){
        // Reciprocal tests on the surface to exclude the curb, a step, a
        // foreground shoe, or the other side of a stone wall.
        V d=a.pos-b.pos;
        float m=.012f+.011f*sqrtf(dot(d,d));
        return dot(a.n,b.n)>.949f&&fabsf(dot(a.n,d))<m&&fabsf(dot(b.n,d))<m;
    }
    template<bool vertical>
    V gather(const vector<Pixel>& p,int x,int y)const{
        int i=y*w+x;
        auto get=[&](int j){return vertical?strip[j]:hits[j].energy;};
        // The central sample keeps the weight of all links stopped at
        // a discontinuity. The same coefficient multiplies i-j and j-i.
        V a=get(i),f=a;
        constexpr float X[]={.157f,.122f,.088f,.042f,.015f,.005f};
        constexpr float Y[]={.138f,.119f,.087f,.052f,.029f,.014f};
        for(int dir:{-1,1}){
            int step=vertical?w*dir:dir;
            int n=vertical?(dir>0?h-1-y:y):(dir>0?w-1-x:x);
            int j=i;
            for(int k=0;k<min(6,n);k++){
                j+=step;
                if(hits[j].receiver!=hits[i].receiver||!connected(p[j-step],p[j]))break;
                if(connected(p[i],p[j]))f=f+(get(j)-a)*(vertical?Y[k]:X[k]);
            }
        }
        return f;
    }
    void scatter(vector<Pixel>& surface,int pass){
        double input=0,output=0;
        long long rays=0;
        #pragma omp parallel for schedule(static) reduction(+:input,rays)
        for(int i=0;i<w*h;i++){
            auto& hit=hits[i];
            if(!hit.receiver)continue;
            if(max6(hit.energy)>0){
                hit.energy=mn6(hit.energy,mx6(surface[i].c,V{}));
                input+=luma6(hit.energy);
                rays++;
            }
        }
        if(!rays)return;
        #pragma omp parallel for schedule(dynamic,8)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=y*w+x;
            if(hits[i].receiver)strip[i]=gather<false>(surface,x,y);
        }
        #pragma omp parallel for schedule(dynamic,8) reduction(+:output)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=y*w+x;
            if(!hits[i].receiver)continue;
            V spread=gather<true>(surface,x,y);
            output+=luma6(spread);
            surface[i].c=(surface[i].c-hits[i].energy)+spread;
        }
        const double error=fabs(output-input)/max(input,1.e-6);
        if(error>2.e-5)throw std::runtime_error("Wet highlight balance");
        if(pass>=0)
            fprintf(stderr,"Reflected lamps pass %d contacts %lld input %.8f output %.8f relative %.8g\n",
                    pass+1,rays,input,output,error);
    }
};
} // namespace LightPool6
