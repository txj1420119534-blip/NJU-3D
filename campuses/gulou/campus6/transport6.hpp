// Native-resolution integration over time. All output pixels receive a new
// primary ray each frame. No correspondence or warping of photographic plates.
// History is a cache of scene radiance, normal and depth for film grain-free
// integration; every edit flushes it.
#pragma once
namespace Negative6 {
// The optional evening camera supplies its own surface and light evaluation.
// Time integration, coverage, depth rejection and shutter stay identical.
#ifdef NJU_EVENING
using ActiveCamera=Eventide::Frame;
#elif defined(NJU_LANE6)
using ActiveCamera=RoadCamera;
#else
using ActiveCamera=Frame6;
#endif
struct NegativeTap{
    V value,normal;
    float depth;
};
#ifdef NJU_LANE6
#include "variance6.hpp"
#endif
struct Motion6{
    int w,h;
    vector<Pixel> raw;
    vector<History> light;
    vector<NegativeTap> previous,next;
    vector<V> hdr;
    vector<std::array<float,2>> velocity;
    vector<MotionTag> motion;
#ifdef NJU_LANE6
    Dwell6 dwell=Dwell6(w*h);
#endif
#ifdef NJU_IRIS6
    Iris6::Field field;
#endif
    float priorWind=.5f;
    Motion6(int w,int h):w(w),h(h),raw(w*h),light(w*h),next(w*h),
                            hdr(w*h),velocity(w*h),motion(w*h){}
    void develop(const ActiveCamera& camera,const Lens& before,int index,int phase,int passes,bool write){
        const auto& gate=camera.camera;
        // Scrambled R2 angular sequence. No shutter, wind or jitter reset
        // at storage chunk boundaries. All film time comes from the path.
        for(int pass=0;pass<passes;pass++){
            int j=(phase*passes+pass)%4096;
            float rx=fract(.5f+float(j+1)*.754877666f)-.5f;
            float ry=fract(.5f+float(j+1)*.569840296f)-.5f;
            float t=sqrtf(fract(.12f+float(j+1)*.324717957f));
            float pupil=sqrtf(fract(.217f+float(j+1)*.682327801f));
            float ax=cosf(2.39996f*j)*t,ay=sinf(2.39996f*j)*t;
            float px=pupil*cosf(1.381303f*j),py=pupil*sinf(1.381303f*j);
            camera.expose(rx,ry,ax,ay,px,py,raw,light,j,motion.data(),
                          previous.empty()?0:priorWind-breeze
#if defined(NJU_IRIS6) || defined(NJU_LANE6)
                          ,passes
#endif
                          );
#ifdef NJU_IRIS6
            if(gate.cut==25)field.measure(raw,w,h,camera.lens,camera.pupil,gate.focus);
#endif
            #pragma omp parallel for schedule(static)
            for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                int i=y*w+x;
                auto& src=raw[i];
                auto& r=light[i];
                V observation=r.rgb;
                float depth=r.depth;
                V normal=src.n;
                V delta=src.pos+motion[i].offset-before.eye;
                float travel=len(delta);
                float z=dot(delta,before.fwd);
                float scale=before.focal/max(.001f,z);
                float u=dot(delta,before.right)*scale+w*.5f-.5f-rx;
                float v=-dot(delta,before.up)*scale+h*.5f-.5f-ry;
                float dx=u-x,dy=v-y;
                float speed=sqrtf(dx*dx+dy*dy);
                if(!pass)velocity[i]={dx,dy};
                bool leaf=motion[i].organic;
                if(leaf&&x>0&&y>0&&x+1<w&&y+1<h){
                    // A coverage estimate only for subpixel leaf / turf
                    // fragments. Keep foreground windows and type untouched.
                    float width=depth/camera.lens.focal;
                    float mixArea=fade((width-.00097f)*323.f);
                    V mean=(light[i-1].rgb+light[i+1].rgb+light[i+w].rgb+light[i-w].rgb)*.25f;
                    float d=fabsf(luma6(mean)-luma6(observation));
                    float area=.087f+.327f*fade(d/(.081f+luma6(observation)));
                    observation=mix(observation,mean,area*mixArea);
                }
#ifdef NJU_IRIS6
                if(gate.cut==25)observation=field.reconstruct(light,w,h,x,y,observation);
#endif
#ifdef NJU_LANE6
                dwell.sample[i].put(luma6(observation),pass,passes);
#endif
                V color=observation;
                if(!previous.empty()&&z>0.f&&u>=0&&v>=0&&u<w-1&&v<h-1){
                    const int ix=int(u),iy=int(v);
                    float sx=u-ix,sy=v-iy;
                    float wgt=0;
                    V old{};
                    const float relative=dot(normal,unit(delta));
                    const float threshold=(.008f+(.0035f+.008f*(1-sq(relative)))*travel)*(leaf?1.63f:1.f);
                    // Test all four taps independently. Background is never
                    // accumulated on a foreground contour, even at a doorway.
                    for(int yy=0;yy<2;yy++)for(int xx=0;xx<2;xx++){
                        const auto& s=previous[(iy+yy)*w+ix+xx];
                        float dist=fabsf(s.depth-travel);
                        float agreement=dot(s.normal,normal);
                        if(dist>threshold||(agreement<(leaf?-.07f:.273f)&&travel<.99f*FAR06))continue;
                        float a=(xx?sx:1-sx)*(yy?sy:1-sy);
                        float weight=a*(1.f-.32f*sq(dist/threshold));
                        old=old+s.value*weight;
                        wgt+=weight;
                    }
                    if(wgt>(leaf?.080f:.128f)){
                        old=old*(1/wgt);
                        V low=observation,hi=observation;
                        for(int k:{-1,1,-w,w}){
                            int s=i+k;
                            if(s<0||s>=w*h||((k==1&&x+1==w)||(k==-1&&x==0)))continue;
                            V p=light[s].rgb;
                            low=mn6(low,p);
                            hi=mx6(hi,p);
                        }
                        V spread=(hi-low)*.247f+gray6(.014f+.043f*luma6(observation));
                        old=mc6(old,low-spread,hi+spread);
                        float change=fabsf(luma6(old)-luma6(observation));
                        float response=change/(.137f+luma6(old)+luma6(observation));
                        float accept=leaf?.904f*min(1.f,1.94f*wgt):.873f*min(1.f,1.38f*wgt);
                        float weight=accept/(1.f+(leaf?.316f:.564f)*response+.0086f*speed);
                        if(passes>1)weight*=.89f;
                        color=mix(observation,old,weight);
                    }
                }
                // Single-sample camera with exact geometric depth. Additional
                // passes use an independent position in the entrance pupil.
                if(pass)color=mix(next[i].value,color,1.f/(pass+1));
                if(!pass)next[i]={color,normal,depth};
                else next[i].value=color;
            }
        }
        if(write){
            // Symmetrical finite shutter in screen space from the actual
            // world velocity. Reject taps that belong to another surface.
            #pragma omp parallel for schedule(static)
            for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                int i=y*w+x;
                float dx=velocity[i][0],dy=velocity[i][1];
                float speed=sqrtf(dx*dx+dy*dy);
                V c=next[i].value;
                if(!OpenGate::physical&&speed>2.6f&&speed<256.f){
                    V sum=c*1.4f;
                    float weight=1.4f;
                    float s=min(.231f,6.75f/speed);
                    int samples=speed>9?4:2;
                    for(int j=-samples;j<=samples;j++){
                        if(!j)continue;
                        float a=j*s/samples;
                        int u=int(x+dx*a+.5f),v=int(y+dy*a+.5f);
                        if(u<0||u>=w||v<0||v>=h)continue;
                        auto& other=next[v*w+u];
                        if(fabsf(other.depth-next[i].depth)>.124f*next[i].depth+.025f)continue;
                        float e=1.f-.36f*sq(float(j)/samples);
                        sum=sum+other.value*e;weight+=e;
                    }
                    c=sum*(1.f/weight);
                }else if(speed<1.58f&&!motion[i].organic&&x>0&&y>0&&x+1<w&&y+1<h){
                    // Undo a small part of the bilinear footprint at rest.
                    V mean=(next[i-1].value+next[i+1].value+next[i+w].value+next[i-w].value)*.25f;
                    V gap=gray6(.018f+.12f*luma6(c));
                    c=mc6(c+(c-mean)*.121f,c-gap,c+gap);
                }
#ifdef NJU_LANE6
                if(passes>1)c=dwell.resolve(next,w,h,x,y,c);
#endif
                hdr[i]=c;
            }
            Stock6 stock;
            stock.stops=gate.stop;stock.temperature=gate.white;stock.saturation=gate.density;
            stock.grain=OpenGate::physical?.376f:.488f;
            output6(stock.print(hdr,w,h,index));
        }
        priorWind=breeze;
        next.swap(previous);
        if(next.empty())next.resize(w*h);
    }
};
}

void motion6(const vector<Gate6>& sequence,int first,int count,int w,int h,int warm){
    using namespace Negative6;
    if(warm<0||warm>128)throw std::runtime_error("Invalid history");
    const char* sample=std::getenv("NJU_PASSES");
    int passes=sample?std::stoi(sample):1;
    if(passes<1||passes>16)throw std::runtime_error("Invalid motion samples");
    int base=first;
    while(base>0&&sequence[base-1].cut==sequence[first].cut)--base;
    int start=max(first-warm,base);
    Motion6 film(w,h);
    fprintf(stderr,"Preroll %d, %d native passes\n",first-start,passes);
    for(int f=start;f<first+count;f++){
        const auto& g=sequence[f];
        const bool splice=(f==0||g.cut!=sequence[f-1].cut);
        if(splice){
            film.previous.clear();base=f;
        }
        // At a new clip settle the shutter at the first camera, without
        // changing its time or duplicating a single frame into the output.
#ifdef NJU_LANE6
        ActiveCamera lens(g,w,h,f,sequence);
#else
        ActiveCamera lens(g,w,h);
#endif
        if(splice&&warm){
            for(int j=2;j>0;j--)film.develop(lens,lens.lens,f,127-j,passes,false);
        }
        double a=stamp();
        Lens last(sequence[splice?f:f-1].pose,w);
        film.develop(lens,last,f,f-base,passes,f>=first);
        fprintf(stderr,"Frame %d cut %d %.3fs\n",f,g.cut,stamp()-a);
    }
}
