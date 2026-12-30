// Fine sun shower. The incoming streaks and the spreading rings use the
// same impact clock. All drop positions are in the campus ENU frame.
#pragma once
#include "sun.hpp"

namespace scope {
inline bool raining(const Frame& f){return (f.flags&2097152u)!=0;}

namespace rain {
constexpr float spacing=.172f, period=.313f, speed=5.18f;
constexpr V wind={.124f,-.052f,0.f};
constexpr V velocity={wind.x*speed,wind.y*speed,-speed};

struct Event {
    V q;
    float crossing,weight;
    Event(int x,int y,int k){
        u32 s=hash(u32(x)*839429u+u32(y)*591231u+u32(k)*34932817u);
        q={spacing*(x+rand01(s)),spacing*(y+rand01(s+177u)),0.f};
        crossing=period*(k+rand01(s+3779u));
        weight=.38f+.62f*sq(rand01(s+29239u));
    }
    // q is the landing position on the z=0 plane. Solve the same
    // trajectory at other heights for paved walks and lake surfaces.
    V position(float t)const{return q+velocity*(t-crossing);}
};

inline V ripple(V p,V n,float time,float width,float strength,const Stage* stage=nullptr){
    if(width>.018f)return n;
    V anchor=p+wind*p.z;
    float t=time+p.z/speed;
    int x=int(floorf(anchor.x/spacing)),y=int(floorf(anchor.y/spacing));
    int clock=int(floorf(t/period));
    V tilt{};
    for(int j=y-1;j<=y+1;j++)for(int i=x-1;i<=x+1;i++){
        for(int k=clock-1;k<=clock;k++){
            Event drop(i,j,k);
            float age=t-drop.crossing;
            if(age<0.f||age>.29f)continue;
            V q=anchor-drop.q;
            float r2=sq(q.x)+sq(q.y);
            if(r2>sq(.153f)||r2<1.e-9f)continue;
            float radius=std::sqrt(r2);
            // Gravity-capillary packet. The outer crests carry
            // lower spatial frequencies than the inner troughs.
            float phase=radius-.382f*age;
            if(abs(phase)>.053f)continue;
            // Test the impact point, not the pixel under the ring. A crest
            // can cross under a leaf after a drop landed beside its edge.
            V hit={drop.q.x-p.z*wind.x,drop.q.y-p.z*wind.y,p.z+.006f};
            if(stage&&stage->occluded(hit,unit(-velocity),95.f))continue;
            float wave=phase*(281.f-1031.f*phase);
            float crest=cosf(wave)*sq(sat(1.f-sq(phase/.053f)));
            float damp=sq(1.f-age/.29f)*smooth(age*220.f);
            float slope=damp*drop.weight*crest*.134f/radius;
            tilt.x+=q.x*slope;tilt.y+=q.y*slope;
        }
    }
    return unit(n+tilt*(strength*(1.f-smooth(53.f*width))));
}

template<class Pixels> inline void streaks(const Stage& stage,const Daylight& day,const Frame& back,
                                            const Frame& next,Pixels& buffer,int w,int h){
    const Frame& f=day.lens;
    if(!raining(f))return;
    // Integrate the projected area of a refracting bead over 1/48 s.
    // Shutter and defocus both dilute its energy. Avoid camera-relative
    // particle grids that swim in a pan.
    const float reach=20.f;
    V first=f.eye,last=f.eye;
    for(int i:{-1,1})for(int j:{-1,1}){
        V d=f.front+(f.right*(i*.61f+f.shiftX)+f.up*(j*(.5f*h/w+.1f)+f.shiftY))/f.focal;
        V p=f.eye+d*reach;
        first={min(first.x,p.x),min(first.y,p.y),min(first.z,p.z)};
        last={max(last.x,p.x),max(last.y,p.y),max(last.z,p.z)};
    }
    // The shear of the space-time grid follows the same crosswind as ripple().
    int lx=int(floorf((first.x+first.z*wind.x)/spacing))-1;
    int hx=int(floorf((last.x+last.z*wind.x)/spacing))+1;
    int ly=int(floorf((first.y+last.z*wind.y)/spacing))-1;
    int hy=int(floorf((last.y+first.z*wind.y)/spacing))+1;
    int begin=int(floorf((f.time+first.z/speed)/period))-1;
    int end=int(floorf((f.time+last.z/speed)/period))+1;
    V up=unit(-velocity);
    auto project=[&](V p,const Frame& outer,float dt,float& x,float& y){
        p+=velocity*dt;
        float a,b;
        if(!f.project(p-f.eye,w,x,y)||!outer.project(p-outer.eye,w,a,b))return false;
        x=mix(x,a,.25f)+.5f*(w-1);
        y=mix(y,b,.25f)+.5f*(h-1);
        return true;
    };
    for(int k=begin;k<=end;k++)for(int i=lx;i<=hx;i++)for(int j=ly;j<=hy;j++){
        Event drop(i,j,k);
        V p=drop.position(f.time);
        V diff=p-f.eye;
        float z=dot(diff,f.front);
        if(z<.59f||z>reach)continue;
        float cx,cy;
        if(!f.project(diff,w,cx,cy)||abs(cx)>.5f*w+133.f||abs(cy)>.5f*h+133.f)continue;
        float x0,y0,x1,y1;
        if(!project(p,back,-1.f/96.f,x0,y0)||!project(p,next,1.f/96.f,x1,y1))continue;
        float distance=length(diff);
        if(distance>reach||stage.occluded(p,up,95.f))continue;
        float fade=smooth((reach-distance)*.18f)*smooth((z-.59f)*1.5f);
        float lens=w*f.focal;
        float coc=lens*f.aperture*abs(1.f/z-1.f/f.focus);
        float size=lens*(.00045f+.000842f*drop.weight)/z;
        float width=min(24.f,std::sqrt(.47f+sq(size)+sq(coc)));
        float dx=x1-x0,dy=y1-y0;
        float span=std::sqrt(dx*dx+dy*dy);
        float r=width*1.36f;
        float density=fade*pi*sq(size)/(pi*width*width+1.73f*span*width);
        if(density<.000096f)continue;
        float light=stage.occluded(p,day.sun,630.f)?.083f:1.f;
        float align=power5(sat(dot(diff/distance,day.sun)));
        V source=day.dome*1.62f+day.solar*((1.86f+align*2.66f)*light)+day.air*.48f;
        // A drop mainly refracts its surroundings. Only a fraction of the
        // forward solar lobe survives at oblique viewing angles. Integrate
        // the bright cusp across a small part of the changing drop profile.
        float flash=.263f+.514f*fract(drop.crossing*9.433f);
        float lit=.51f+.49f*align;
        source*=day.ev*lit*(.678f+1.307f*drop.weight);
        float inv=1.f/max(1.e-8f,dx*dx+dy*dy);
        for(int y=max(0,int(min(y0,y1)-r));y<=min(h-1,int(max(y0,y1)+r));y++){
            for(int x=max(0,int(min(x0,x1)-r));x<=min(w-1,int(max(x0,x1)+r));x++){
                float t=sat(((x-x0)*dx+(y-y0)*dy)*inv);
                float q=(sq(x-x0-t*dx)+sq(y-y0-t*dy))/sq(r);
                if(q>1.f)continue;
                auto& dst=buffer[y*w+x];
                float cut=dst.depth-distance-dot(diff,velocity)/distance*((t-.5f)/48.f);
                float elapsed=.447f+.553f*smooth(6.47f*t)*smooth(6.47f*(1.f-t));
                float glow=.617f+.71f*sq(sat(1.f-sq((t-flash)*3.71f)));
                float alpha=sat(1.46f*elapsed*glow*density*sq(1.f-q)*smooth((cut+.025f)*20.f));
                dst.colour=mix(dst.colour,source,alpha);
                dst.reactive=max(dst.reactive,sat(157.f*alpha));
            }
        }
    }
}
} // namespace rain
} // namespace scope
