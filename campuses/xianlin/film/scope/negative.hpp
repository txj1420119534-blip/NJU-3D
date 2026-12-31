// Short-film path. Resolve multiple shutter and aperture samples for a
// physical camera in scene space, then expose and print through Blender AgX.
#pragma once
#include "../resolve.hpp"
#include "air.hpp"
#include "iris.hpp"
#include "sensor.hpp"
#ifdef XL_STILL_OIDN
#include "silver.hpp"
#endif

namespace scope {
struct Exposure:Result {
    Air air;
    Iris iris;
    Sensor sensor;
    bool optical=false;
    vector<uint16_t> deep;
    bool adaptive=false;
    vector<float> dispersion;
    vector<uint16_t> budget;

    // Exposure counts depend only on a *previous* exposure. Stopping on
    // the current samples biases highlights towards black. Assign a full
    // shutter and independent spatial/aperture sequences even at 4 spp.
    void allocate(int cap,bool blend){
        dispersion.resize(w*h);
        budget.resize(w*h);
        if(!blend||cap<5){
            std::fill(budget.begin(),budget.end(),cap);
            return;
        }
        long long rays=0;
        #pragma omp parallel for reduction(+:rays) schedule(static)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int k=y*w+x;
            // A small dilation protects a moving highlight or leaf.
            float energy=dispersion[k],around=0.f;
            for(int j=max(0,y-1);j<=min(h-1,y+1);++j)
                for(int i=max(0,x-1);i<=min(w-1,x+1);++i)
                    around=max(around,dispersion[j*w+i]);
            float demand=.48f*energy+.52f*around;
            int low=max(4,(cap+2)/3);
            int mid=(cap+low+1)/2;
            int count=demand<.119f?low:demand<.243f?mid:cap;
            budget[k]=count;
            rays+=count;
        }
        fprintf(stderr,"Exposure %.3f / %d rays per pixel\n",rays/double(w*h),cap);
    }
    vector<V> linear; // Optional pre-display taps for single exposures.
    void init(const std::string& path,int ww,int hh){
        setup(path,ww,hh);iris.setup(w,h);deep.resize(w*h*3);
    }
    static V print(V c,const Frame& f){
        float value=luminance(c);
        float shade=1.f-smooth((value-.071f)*2.7f);
        float high=smooth((value-.581f)*2.69f);
        // Light silver toe, controlled saturation and a shallow highlight roll-off.
        // Protect skin tones and gilt. Ease the cyan of fluorescent shadows
        // and the strong yellow-green of rims against pale masonry.
        float green=smooth((c.y-c.z-.014f)*5.64f)*smooth((c.y-c.x+.036f)*8.724f);
        float indigo=smooth((c.z-c.y-.064f)*4.32f)*smooth((c.z-c.x-.024f)*5.f);
        float saturation=1.006f-.122f*high-.083f*shade-.167f*green-.114f*indigo;
        c=mix(white*value,c,saturation);
        c=c*mix(white,V{.968f,.976f,1.091f},green);
        float night=sat(f.day-2.f);
        V gain=mix(V{.983f,.963f,.904f},V{.952f,.97f,.975f},night);
        if(f.skyModel()==2u)gain={.974f,.984f,.994f};
        if(f.skyModel()==1u)gain={1.023f,.986f,1.018f};
        c=c*mix(white,gain,high);
        c=c*mix(white,V{.855f,.951f,1.004f},shade);
        c=c+V{.008f,.015f,.021f}*shade;
        c+=white*(.033f*(value-.49f)*smooth(3.8f*value)*(1.f-high));
        return c;
    }
    void renderFilm(Transport& t,const vector<Frame>& frames,int index,int spp,bool temporal){
        const Frame& f=frames[index];
        const Frame& previous=index&&frames[index-1].cut()==f.cut()?frames[index-1]:f;
        const Frame& next=index+1<int(frames.size())&&frames[index+1].cut()==f.cut()?frames[index+1]:f;
        bool blend=temporal&&valid&&back.cut()==f.cut();
        float pixel=1.f/w;
        float threshold=mix(.912f,.236f,smooth(f.day-1.65f));
        float amount=.079f+.042f*sat(f.day-1.f)+.021f*sat(f.day-2.f);
        t.photographic=true;
        t.footprint=pixel/f.focal;
        t.light(f);
        t.fountain.animate(f.show(),f.time);
        t.stage.breeze(f.time);
        air.trace(t,w,h);
        if(adaptive)allocate(spp,blend);
        if(optical)sensor.clear(w,h);
        // A row contributes only to itself and its two neighbours. Each
        // sweep writes disjoint rows. Barriers keep addition order fixed.
        const int stride=optical?3:1;
        for(int phase=0;phase<stride;++phase){
            #pragma omp parallel for schedule(dynamic,2)
            for(int y=phase;y<h;y+=stride)for(int x=0;x<w;x++){
                int i=y*w+x;
                V total{},norm{};
                Sensor::Pixel cell{};
                float z=infinity,reactive=0.f,radius=infinity,second=0.f;
                float u=(x+.5f-w*.5f)*pixel,v=(h*.5f-y-.5f)*pixel;
                u32 base=hash(u32(i)*7307u+u32(index)*952793u);
                float rx=rand01(base),ry=rand01(base+53),rot=rand01(base+3217);
                // Spatial strata slide independently per pixel. A fixed diagonal
                // grid would alias the thin vertical fins of Du Xia Library.
                const int count=adaptive?budget[i]:spp;
                for(int pass=0;pass<count;pass++){
                    u32 seed=hash(base+u32(pass)*84061u);
                    float a=fract(rx+(pass+.5f)/count)-.5f;
                    float b=fract(ry+radical(pass+1,2))-.5f;
                    float s=u+a*pixel,q=v+b*pixel;
                    V d=f.direction(s,q),eye=f.eye;
                    // A 180-degree shutter centred on this frame. Never interpolate
                    // across cuts. Actors and wind use the shutter midpoint.
                    float dt=.5f*((pass+rand01(seed+898u))/count-.5f);
                    const Frame& side=dt<0?previous:next;
                    eye=mix(eye,side.eye,abs(dt));
                    d=unit(mix(d,side.direction(s,q),abs(dt)));
                    if(f.aperture>0.f){
                        float radius=f.aperture*sqrtf(fract(radical(pass+1,3)+rand01(base+163u)));
                        float angle=tau*rot+2.39996323f*pass;
                        V offset=(f.right*cosf(angle)+f.up*sinf(angle))*radius;
                        d=unit(d*(f.focus/dot(d,f.front))-offset);eye+=offset;
                    }
                    Sample hit=t.primary(eye,d,seed);
                    radius=min(radius,Iris::circle(f,w,hit.depth*dot(d,f.front)));
                    if(hit.depth<z)norm=hit.normal;
                    z=min(z,hit.depth);
                    reactive=max(reactive,hit.reactive);
                    V signal=clamp(hit.colour,0.f,24.f);
                    if(optical)cell.expose(signal,a,-b); // image rows go down
                    total+=signal;
                    second+=sq(luminance(signal));
                }
                V central=f.direction(u,v);
                float falloff=1.f/(1.f+.614f*(sq(u)+sq(v)));
                iris.radius[i]=radius;
                float avg=luminance(total)/count;
                // A noisy estimate of relative standard error, with a soft black
                // floor. The error controls how much the reconstruction filter
                // may interpolate across the original sample.
                float variance=max(0.f,second/count-avg*avg);
                iris.error[i]=sqrtf(variance/max(1,count-1))/(avg+.021f);
                if(adaptive)dispersion[i]=iris.error[i]*sqrtf(float(count));
                V c{};
                if(optical){
                    V black=air.light(V{},t.sun,x,y,central,z);
                    V span=air.light(white,t.sun,x,y,central,z)-black;
                    sensor.develop(x,y,cell,black,span,t.sun.ev*falloff,count);
                }else c=air.light(total/float(count),t.sun,x,y,central,z)*(t.sun.ev*falloff);
                raw[i]={c,z,reactive,norm};
            }
        }
        if(optical){
            #pragma omp parallel for schedule(static)
            for(int i=0;i<w*h;++i)raw[i].colour=sensor.film[i].resolve();
        }
#ifdef XL_STILL_OIDN
        if(temporal)throw std::runtime_error("Use the print engine for motion work");
        Silver::apply(raw,iris,w,h);
#endif
        rain::streaks(t.stage,t.sun,previous,next,raw,w,h);
        glare.build(raw,w,h,threshold);
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            auto& s=raw[y*w+x];
            V c=glare.add(s.colour,x,y,amount,threshold);
            V edge=glare.mixfield(glare.near,x,y);
            float bright=max(.0f,luminance(edge)-.209f);
            // Warm light scattered back into the red-sensitive layer.
            c+=V{.024f,.0056f,.0013f}*(bright*(1.f-smooth(luminance(c)*.636f)));
            c*=1.f-.804f*(1.f-contact(f,x,y,temporal?index:0));
            if(!linear.empty())linear[y*w+x]=c;
            s.colour=print(look.apply(c),f);
        }
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=y*w+x;
            if(!blend){current[i]={raw[i].colour,raw[i].depth,float(spp)};continue;}
            V d=f.direction((x+.5f-w*.5f)*pixel,(h*.5f-y-.5f)*pixel);
            current[i]=resolve(x,y,f,d,0.f,0.f);
        }
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=y*w+x;
            V c=iris.develop(current,x,y);
            u32 seed=hash(u32(i)*8039u+u32(index)*61519u);
            float grain=(rand01(seed)+rand01(seed+58u)+rand01(seed+957u)-1.5f);
            float l=sat(luminance(c));
            c=c+white*(grain*(.00121f+.016f*l*(1.f-l)));
            c=clamp(c*65535.f+white*.5f,0.f,65535.f);
            deep[i*3]=uint16_t(c.x);deep[i*3+1]=uint16_t(c.y);deep[i*3+2]=uint16_t(c.z);
        }
        prev.swap(current);valid=true;back=f;
    }
};
} // namespace scope
