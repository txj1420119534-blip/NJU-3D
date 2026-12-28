// Light cast by the actual campus fixtures, including both avenue arms.
// A small spatial index limits the number of visibility rays per surface.
#pragma once
#include "stage.hpp"

struct StreetLights {
    struct Head {V centre,colour;float watts,reach,cap;};
    struct Bounds {
        V lo{infinity,infinity,infinity},hi{-infinity,-infinity,-infinity};
        void include(V p){
            lo={min(lo.x,p.x),min(lo.y,p.y),min(lo.z,p.z)};
            hi={max(hi.x,p.x),max(hi.y,p.y),max(hi.z,p.z)};
        }
        V centre()const{return (hi+lo)*.5f;}
        bool valid()const{return hi.x>=lo.x;}
    };
    bool ready=false;
    vector<vector<Head>> bins;
    vector<const V*> vertices;
    int left=0,bot=0,nx=0,ny=0;
    static int cell(float x){return int(floorf(x/18.f));}

    static vector<Head> prototype(const Stage&s, const Prototype&m){
        // The pole foot is at local zero. Ignore moving train and signal
        // meshes and luminaires modelled as part of an entire building.
        if(m.motion||m.slots.size()>4096)return {};
        RTCGeometry geo=rtcGetGeometry(m.scene,0);
        const V* vertices=static_cast<const V*>(rtcGetGeometryBufferData(geo,RTC_BUFFER_TYPE_VERTEX,0));
        Bounds all,neg,pos;
        for(size_t i=0;i<m.slots.size();i++){
            auto &mat=s.palette[m.slots[i]&0x7fffffffU];
            if(mat.kind!=Emitter)continue;
            auto t=m.tri[i];
            for(auto j:{t.a,t.b,t.c}){
                V v=vertices[j];all.include(v);
                (v.x<0.f?neg:pos).include(v);
            }
        }
        if(!all.valid()||all.lo.z<2.7f||all.hi.z>11.f||
           all.hi.z-all.lo.z>.9f||all.lo.y<-.46f||all.hi.y>.46f)return {};
        if(all.lo.x<-.64f&&all.hi.x>.64f&&all.lo.x>-2.5f&&all.hi.x<2.5f){
            vector<Head> row;
            for(auto &b:{neg,pos}){
                V p=b.centre();p.z=b.lo.z-.04f;
                row.push_back({p,{1.f,.786f,.575f},28.f,18.f,.10f});
            }
            return row;
        }
        if(all.lo.x<-.56f||all.hi.x>.56f)return {};
        return {{all.centre(),{1.f,.693f,.384f},8.9f,11.5f,.476f}};
    }

    void setup(const Stage& s){
        if(ready)return;
        vertices.resize(s.pool.size(),nullptr);
        for(size_t i=0;i<vertices.size();i++){
            const auto &m=s.pool[i];
            if(m.motion||m.slots.empty())continue;
            RTCGeometry g=rtcGetGeometry(m.scene,0);
            vertices[i]=static_cast<const V*>(rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_VERTEX,0));
        }
        vector<size_t> copies(s.pool.size());
        for(const auto &ref:s.refs)copies[ref.mesh]++;
        vector<vector<Head>> local(s.pool.size());
        for(size_t i=0;i<copies.size();i++)
            if(copies[i]>1)local[i]=prototype(s,s.pool[i]);
        vector<Head> heads;
        Bounds all;
        for(const auto &ref:s.refs)for(Head h:local[ref.mesh]){
            h.centre=ref.mat.point(h.centre);
            heads.push_back(h);all.include(h.centre);
        }
        if(!heads.empty()){
            left=cell(all.lo.x)-1;bot=cell(all.lo.y)-1;
            nx=cell(all.hi.x)-left+2;ny=cell(all.hi.y)-bot+2;
            if(nx<=0||ny<=0||size_t(nx)*ny>1000000u)
                throw std::runtime_error("Unexpected lighting extent");
            bins.resize(size_t(nx)*ny);
            for(auto &h:heads){
                int x=cell(h.centre.x)-left,y=cell(h.centre.y)-bot;
                for(int j=y-1;j<=y+1;j++)for(int i=x-1;i<=x+1;i++)bins[j*nx+i].push_back(h);
            }
        }
        ready=true;
        fprintf(stderr,"Outdoor lamps: %zu heads in %d x %d bins\n",heads.size(),nx,ny);
    }
    // Windows of distant unmodelled rooms. Use the real window pane rather
    // than a grid on the entire facade. Both triangles of a rectangular pane
    // share their longest edge. Stable in world coordinates as the camera moves.
    V occupancy(const Ray &h,V p,V n,float len)const{
        if(abs(n.z)>.09f||len<78.f||p.z<4.f||!ready)return {};
        auto &v=vertices[h.ref->mesh];
        if(!v)return {};
        Triangle f=h.proto->tri[h.raw.hit.primID];
        V a=h.ref->mat.point(v[f.a]),b=h.ref->mat.point(v[f.b]),c=h.ref->mat.point(v[f.c]);
        float ab=dot(b-a,b-a),bc=dot(c-b,c-b),ca=dot(a-c,a-c);
        V u=a,w=b;
        if(bc>ab&&bc>ca){u=b;w=c;}
        else if(ca>ab){u=c;w=a;}
        V r=w-u,m=(w+u)*.5f;
        float z=abs(r.z),size=sqrtf(r.x*r.x+r.y*r.y);
        if(z<.83f||z>3.74f||size<.46f||size>4.24f)return {};
        float across=(p.x-m.x)*(r.x/size)+(p.y-m.y)*(r.y/size);
        float t=across/size, level=(p.z-m.z)/z;
        // Adjacent bays share a coarse occupancy mask. Different panes
        // within a group can have different curtains and colour temperatures.
        u32 room=u32(int(floorf(m.x*.173f)))*151297u+u32(int(floorf(m.y*.173f)))*1593347u+
                 u32(int(floorf(m.z*.313f)))*1187137u;
        if(rand01(room+8464u)<.651f)return {};
        u32 id=u32(int(floorf(m.x*2.15f)))*157237u+u32(int(floorf(m.y*2.15f)))*1583347u+
                u32(int(floorf(m.z*2.15f)))*1827097u;
        if(rand01(id+801u)<.188f)return {};
        float shade=.54f+rand01(id+2831u)*.66f;
        float fade=smooth((len-78.f)/54.f);
        float open=smooth((.54f-abs(t))*5.f)*smooth((.6f-abs(level))*3.f);
        float bright=(.063f+.238f*rand01(room+62583u))*(1.f+.513f*level);
        V col=mix(V{.829f,.961f,1.f},V{1.f,.607f,.268f},sat(rand01(room+867u)*1.86f-.018f));
        return col*(fade*(.45f+.55f*open)*bright*shade);
    }
    V cast(const Stage &s,V p,V n)const{
        int i=cell(p.x)-left,j=cell(p.y)-bot;
        if(i<0||i>=nx||j<0||j>=ny)return {};
        V sum{};
        for(const auto &h:bins[j*nx+i]){
            V ray=h.centre-p;
            float r2=dot(ray,ray);
            if(ray.z<.021f||r2>=sq(h.reach)||r2<sq(h.cap))continue;
            float d=sqrtf(r2);V l=ray/d;
            float cosine=dot(l,n);
            if(cosine<=0.f)continue;
            float cone=h.reach>12.f?smooth((l.z-.394f)*2.45f):.24f+.76f*l.z;
            float cutoff=sq(1.f-sq(r2/sq(h.reach)));
            float light=h.watts*cone*cutoff*cosine/(r2+.7f);
            if(light>.002f&&!s.occluded(p,l,d-h.cap))
                sum+=h.colour*min(light,2.4f);
        }
        return sum;
    }
};
