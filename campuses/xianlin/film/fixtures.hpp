// Bake the linked Blender rectangle banks once per scene. A low-order
// directional field keeps the soft task lights stable along a camera move.
// Shared implementation for the two interiors and the day and twilight lamps.
#pragma once
#include "stage.hpp"

struct LightField {
    struct Part {
        V power,direction;
        V sample(V n)const{
            float radiance=luminance(power);
            return power*(.286f+.923f*max(.0f,dot(direction,n)/max(1.e-5f,radiance)));
        }
    };
    struct Pair {
        Part warm,late;
        V sample(V n,float dusk)const{return warm.sample(n)+late.sample(n)*dusk;}
    };
    V from,spacing;
    int W,H,L,size;
    LightField(int w,int h,int l,V p,V dd)
        :from(p),spacing(dd),W(w),H(h),L(l),size(w*h*l){}
    vector<Pair> grid;
    static V direct(const Stage &stage,V p,V point,const Luminaire& lamp,V normal,float area){
        V s=point-p;
        float d2=dot(s,s);
        float r=sqrtf(max(.001f,d2));
        V ray=s/r;
        float cosine=dot(normal,ray);
        if(cosine<.021f||r>24.8f)return {};
        float fall=sq(1.f-smooth((r-14.f)/10.f));
        float scale=lamp.watts*.00665f*cosine*fall/(d2+1.07f+.096f*area);
        if(scale<.0016f)return {};
        // An opaque shelf or a concrete floor separates the rooms. Allow
        // clear interior partitions to transmit some energy either way.
        for(int j=0;j<5&&r>.05f;j++){
            Ray q;
            if(!stage.trace(q,p,ray,r-.042f,.007f))break;
            const Material& m=stage.material(q);
            if(m.kind==Sheet)scale*=.891f;
            else if(m.kind==Emitter)scale*=.977f;
            else return {};
            p+=ray*q.distance();r-=q.distance();
        }
        return lamp.tint*min(1.867f,scale);
    }
    void bake(const Stage& stage){
        double start=omp_get_wtime();
        grid.assign(size,{});
        vector<Luminaire> active;
        for(auto& lamp:stage.lights){
            V q=lamp.p-from;
            if(q.x<-26||q.y<-26||q.x>W*spacing.x+26||q.y>H*spacing.y+26)continue;
            active.push_back(lamp);
        }
        #pragma omp parallel for schedule(dynamic,24)
        for(int index=0;index<size;index++){
            int i=index%W,j=(index/W)%H,k=index/(W*H);
            V p=from+spacing*V{float(i),float(j),float(k)};
            Pair value{};
            for(const auto &lamp:active){
                V v=lamp.p-p;
                float r2=dot(v,v);
                if(r2>26.f*26.f)continue;
                V n=cross(lamp.x,lamp.y);
                if(dot(n,v)<=.015f)continue;
                float q=length(n),area=4.f*q;
                n=n/q;
                Part &item=lamp.night>.5f?value.late:value.warm;
                int total=r2<100.f?9:4;
                float norm=1.f/total;
                for(int a=0;a<total;a++){
                    V sample=lamp.p+lamp.x*((a+.5f)*2*norm-1.f)
                                  +lamp.y*(fract(.5f+a*.61803399f)*2-1);
                    V power=direct(stage,p,sample,lamp,n,area)*norm;
                    item.power+=power;
                    item.direction+=unit(sample-p)*luminance(power);
                }
            }
            grid[index]=value;
        }
        fprintf(stderr,"Task and dusk lighting: %zu actual area lamps, %.2fs\n",active.size(),omp_get_wtime()-start);
    }
    V sample(V point,V n,float dusk)const{
        if(grid.empty())return {};
        V p=point+n*.256f-from;
        float u=p.x/spacing.x,v=p.y/spacing.y,t=p.z/spacing.z;
        if(u<0||u>=W-1||v<0||v>=H-1||t<0||t>=L-1)return {};
        int x=int(u),y=int(v),z=int(t);
        float dx=u-x,dy=v-y,dz=t-z;
        const Pair *source=&grid[(z*H+y)*W+x];
        V value{};
        for(int k=0;k<2;k++)for(int j=0;j<2;j++)for(int i=0;i<2;i++)
            value+=source[(k*H+j)*W+i].sample(n,dusk)*((i?dx:1-dx)*(j?dy:1-dy)*(k?dz:1-dz));
        // Film calibration. Compress local extremes near the source itself.
        return value/(.964f+.679f*luminance(value));
    }
};
