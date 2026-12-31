// Deposits on the four battered stone tablets. Project the *current* gold
// inserts onto their common inclined plane, then advect a stain downhill.
// No texture file, image-space coordinates, or lettering saved to disk.
#pragma once
#include "specular.hpp"

namespace patina {
struct Runoff {
    // Four separate 2.56 m supports, 3.33 mm texels. The relief stays in
    // the mesh. This field describes accumulated pigment, not displacement.
    static constexpr int side=768;
    static constexpr float density=side/2.56f;
    static constexpr float pitch=6.52794f;
    std::array<vector<u8>,4> fields;
    static int plate(float u){
        return int(floorf(u/pitch))+2;
    }
    static float along(int i,float u){
        return (u-(i-1.5f)*pitch)*density+side*.5f-.5f;
    }
    static float down(float z){
        return (2.44f-z)*1.03354f*density-.5f;
    }
    static float edge(V a,V b,V p){
        return (b.x-a.x)*(p.z-a.z)-(b.z-a.z)*(p.x-a.x);
    }
    // Rasterise actual triangle interiors, including holes in the lettering.
    void mark(V a,V b,V c){
        if(abs(a.y)>.074f||abs(b.y)>.074f||abs(c.y)>.074f||
           abs(a.x)>11.25f||abs(b.x)>11.25f||abs(c.x)>11.25f||
           a.z<0.f||a.z>2.41f||b.z<0.f||b.z>2.41f||c.z<0.f||c.z>2.41f)return;
        int i=plate(a.x);
        if(plate(b.x)!=i||plate(c.x)!=i)return;
        auto xy=[i](V q){return V{along(i,q.x),0,down(q.z)};};
        a=xy(a);b=xy(b);c=xy(c);
        float e=edge(a,b,c);
        if(abs(e)<.00001f)return;
        if(e<0.f)std::swap(b,c);
        auto& mask=fields[i];
        if(mask.empty())mask.resize(side*side);
        int top=max(0,int(ceilf(min({a.z,b.z,c.z}))));
        int base=min(side-1,int(max({a.z,b.z,c.z})));
        int left=max(0,int(ceilf(min({a.x,b.x,c.x}))));
        int right=min(side-1,int(max({a.x,b.x,c.x})));
        for(int y=top;y<=base;++y)for(int x=left;x<=right;++x){
            V p{float(x),0,float(y)};
            if(edge(a,b,p)>=0&&edge(b,c,p)>=0&&edge(c,a,p)>=0)mask[side*y+x]=1;
        }
    }
    // One downward pass. Elongated lower lips collect water, with a
    // short broad stain and a few much longer mineral filaments.
    static void flow(vector<u8>& mask,int i){
        std::array<float,side> catchment{},run{},wide{},carry{};
        std::array<u8,side> was{};
        for(int y=0;y<side;++y){
            for(int x=1;x+1<side;++x){
                const int k=y*side+x;
                const u8 here=mask[k];
                if(here){
                    catchment[x]=min(1.f,catchment[x]+.018f);
                    run[x]=wide[x]=.0f;
                }else if(was[x]){
                    float u=float(x)+i*side;
                    float grain=noise(u*.181f,y*.046f);
                    float seed=smooth((grain-.407f)*2.72f);
                    float charge=.17f+.83f*catchment[x];
                    run[x]=charge*(.057f+.943f*seed*seed);
                    wide[x]=charge*(.37f+.63f*grain);
                    catchment[x]=0.f;
                }else{
                    run[x]*=.9883f;
                    wide[x]*=.963f;
                }
                was[x]=here;
            }
            carry=run;
            for(int x=1;x+1<side;++x){
                int k=y*side+x;
                if(was[x]){mask[k]=0;continue;}
                // Capillary widening, < 1 cm at 25 cm below an outlet.
                run[x]=.97f*carry[x]+.015f*(carry[x-1]+carry[x+1]);
                float thin=run[x],broad=.5f*wide[x]+.25f*(wide[x-1]+wide[x+1]);
                mask[k]=u8(.5f+255.f*sat(.43f*broad+1.67f*thin));
            }
        }
    }
    void build(const Stage& stage){
        // The palette is shared by many static instances. Cull prototypes
        // first, avoiding a pass over every triangle of every instance.
        vector<u8> possible(stage.pool.size());
        for(size_t j=0;j<possible.size();++j)
            for(auto m:stage.pool[j].slots)
                if(stage.palette[m&0x7fffffffu].kind==Gold){possible[j]=1;break;}
        for(auto& inst:stage.refs){
            if(!possible[inst.mesh])continue;
            auto& s=stage.pool[inst.mesh];
            if(s.motion)continue;
            for(size_t j=0;j<s.slots.size();++j){
                if(stage.palette[s.slots[j]&0x7fffffffu].kind!=Gold)continue;
                auto f=s.tri[j];
                auto point=[&](u32 v){return scope::tabletAxes(inst.mat.point(s.rest[v]));};
                mark(point(f.a),point(f.b),point(f.c));
            }
        }
        int count=0;
        for(int i=0;i<4;++i)if(!fields[i].empty()){flow(fields[i],i);++count;}
        fprintf(stderr,"Stone runoff: %d occupied tablets\n",count);
    }
    float sample(int i,float u,float z)const{
        float x=along(i,u),y=down(z);
        if(x<0.f||x>=side-1||y<0.f||y>=side-1||fields[i].empty())return 0.f;
        int a=int(x),b=int(y);
        auto p=fields[i].data()+b*side+a;
        return mix(mix(p[0],p[1],x-a),mix(p[side],p[side+1],x-a),y-b)/255.f;
    }
    template<class Surface> void weather(V p,float width,Surface& out)const{
        if(width>=.069f)return;
        V q=scope::tabletAxes(p);
        if(abs(q.x)>11.25f||abs(q.y)>.025f||q.z<.043f||q.z>2.4066f)return;
        int i=plate(q.x);
        float u=q.x,z=q.z;
        float local=u-(i-1.5f)*pitch;
        if(abs(local)>1.24751f)return;
        float fiber=noise(u*62.f+3.5f*z,z*5.6f);
        float drift=noise(8.3f*u+2.1f*z,z*2.6f);
        float d=.0039f*(drift-.5f)+.0017f*(fiber-.5f);
        float slope=width*.44f;
        float leak=sample(i,u+d,z);
        if(width>1.f/density)leak=.5f*leak+.25f*(
            sample(i,u+d+slope,z+slope)+sample(i,u+d-slope,z-slope));
        float salt=noise(149.f*u+drift*1.43f,z*57.f+fiber);
        float mottled=.54f*noise(u*3.22f,z*2.9f)+.46f*noise(u*8.1f,z*8.3f);
        float lip=1.f-smooth((1.24751f-abs(local))/.066f);
        float coping=1.f-smooth((2.4066f-z)/(.033f+.184f*sq(drift)+.051f*fiber));
        float rising=1.f-smooth((z-.043f)/(.136f+.29f*sq(fiber)+.079f*drift));
        float tide=smooth((.58f*fiber+.42f*drift-.35f)*2.33f);
        float dry=smooth((.63f*drift+.37f*salt-.437f)*4.3f);
        float dark=sat(.71f*leak+1.037f*coping*tide+.731f*rising*tide+.381f*lip);
        float strength=1.f-smooth(width/.069f);
        V hue=V{1.241f,1.08f,.918f}*(.839f+.348f*mottled);
        V stone=out.albedo*mix(white,hue,strength);
        stone=stone*mix(white,V{.314f,.331f,.402f},dark*strength*(.749f+.38f*salt));
        float crust=(1.f-smooth((width/.019f-.16f)*1.63f))*(.14f*coping+.092f*rising+.078f*lip)*dry;
        out.albedo=mix(stone,V{.382f,.372f,.354f},crust);
        if(dot(out.normal,scope::tabletNormal())>.72f){
            float erosion=smooth((.65f*drift+.35f*mottled-.186f)*1.34f);
            out.normal=unit(mix(out.normal,scope::tabletNormal(),.38f*erosion*strength));
        }
    }
};
} // namespace patina
