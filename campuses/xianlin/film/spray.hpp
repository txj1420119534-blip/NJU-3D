// Lizhao. Voxelise ballistic packets on demand in a sparse, nozzle-aligned
// volume. Direct camera rays and rays reflected from the lake integrate
// the same single-scattered radiance, clipped by the first solid surface.
#pragma once
#include "stage.hpp"

struct Spray {
    // Cells 4 cm wide. Store only touched bricks; at the volume boundary
    // guards below prevent splats or gathered coordinates going out of range.
    static constexpr int nx=256,ny=1088,nz=256;
    static constexpr float pitch=25.f;
    static constexpr V lower{-4.f,-1.26f,-.068f};
    struct Brick { float value[512]; };
    vector<int> lookup;
    vector<Brick> tiles;
    struct Contact { V p;float radius; };
    vector<Contact> splash;
    vector<V> rgb,data,lanterns;
    int n=0,count=0,strands=0,steps=0;
    V origin{};
    float co=0,si=0,period=0;
    bool active=false;
    V rotate(V p)const{return {co*p.x+si*p.y,-si*p.x+co*p.y,p.z};}
    V local(V p)const{return rotate(p-origin);}
    void load(const std::string& path){
        Reader r(path,"XLmist01");
        n=r.count(1024);count=r.count(256);strands=r.count(64);steps=r.count(256);
        if(n<2||count!=42||strands<2||steps<4||size_t(n)*count*strands*steps>35000000u)
            throw std::runtime_error("Invalid plume trajectory table");
        origin=r.take<V>();co=r.take<float>();si=r.take<float>();period=r.take<float>();
        if(period<.1f||abs(sq(co)+sq(si)-1.f)>.00001f)throw std::runtime_error("Bad lake reference");
        r.fill(rgb,n*count);
        r.fill(data,n*count*strands*steps);
        r.finish();
        tiles.reserve(2500);
        lookup.resize(nx*ny*nz/512);
        splash.resize(count);
        lanterns.resize(ny);
    }
    static int cell(int x,int y,int z){return ((z&7)<<6)+((y&7)<<3)+(x&7);}
    static int tile(int x,int y,int z){return (((z>>3)*(ny/8)+(y>>3))*(nx/8))+(x>>3);}
    void deposit(V p,float r,float density){
        // Truncated compact kernel. A small core preserves the white water
        // beneath the broader optically thin falling spray.
        V a=(p-lower)*pitch;
        float b=r*pitch,s=1.f/(b*b);
        int x0=max(0,int(ceilf(a.x-b))),x1=min(nx-1,int(a.x+b));
        int y0=max(0,int(ceilf(a.y-b))),y1=min(ny-1,int(a.y+b));
        int z0=max(0,int(ceilf(a.z-b))),z1=min(nz-1,int(a.z+b));
        for(int z=z0;z<=z1;++z)for(int y=y0;y<=y1;++y){
            float m=1.f-(sq(z-a.z)+sq(y-a.y))*s;
            if(m<=0)continue;
            for(int x=x0;x<=x1;++x){
                float q=m-sq(x-a.x)*s;
                if(q<=0.f)continue;
                int &id=lookup[tile(x,y,z)];
                if(!id){tiles.emplace_back();id=int(tiles.size());}
                tiles[id-1].value[cell(x,y,z)]+=density*q*q;
            }
        }
    }
    void animate(bool show,float seconds){
        active=show;
        if(!show)return;
        if(!n)throw std::runtime_error("Show requested without plume.py cache");
        float t=fract(seconds/period)*n;
        int a=int(t)%n,b=(a+1)%n;float u=fract(t);
        std::fill(lookup.begin(),lookup.end(),0);
        tiles.clear();
        int stride=count*strands*steps;
        auto point=[&](int i){return mix(data[i+a*stride],data[i+b*stride],u);};
        auto colour=[&](int i){return mix(rgb[a*count+i],rgb[b*count+i],u);};
        for(int i=0;i<ny;++i){
            float v=sat((i/pitch+lower.y)/39.f)*(count-1);
            int j=int(v);
            V led=mix(colour(j),colour(min(j+1,count-1)),fract(v));
            lanterns[i]=mix(led,V{.617f,.042f,1.f},.527f);
        }
        for(int i=0;i<count;++i)for(int k=0;k<strands;++k){
            int id=(i*strands+k)*steps;
            V prev=point(id);
            u32 seed=175289u*i+23647u*k;
            for(int j=1;j<steps;++j){
                V p=point(id+j);
                float d=length(p-prev),frac=float(j)/(steps-1);
                float r=(.059f+.094f*sq(frac))*(k?.921f:1.f);
                // Approximate constant flux between emission and the crest.
                // A pulse moving down the line fragments on descent.
                int m=max(1,int(ceilf(d/.033f)));
                float flicker=noise(frac*41.f-7.f*seconds,float(seed%53u));
                float density=(k?.137f:1.04f)*(.71f+.46f*flicker)*
                              (.0127f+d)*sq(.061f/r)/(.034f*m);
                float torn=mix(1.f,.061f+3.5f*sq(flicker),smooth(1.84f*frac-.44f));
                for(int v=0;v<m;++v){
                    deposit(mix(prev,p,(v+.5f)/m),r,density*torn);
                }
                if((j%4)==2)deposit(p,r*2.65f,.035f*density*torn);
                if((j&3)==0&&k<4){
                    // Entrained mist fans out after the apex.
                    V swirl={.048f+.14f*sinf(.7f*p.z+seconds*1.04f+i*.36f),
                             .14f*sinf(.7f*p.y-seconds*.78f+frac*2.3f),-.141f};
                    deposit(p+swirl,.224f+.254f*frac,.081f*density);
                }
                if(frac>.285f){
                    // Off-axis droplets travel with a delayed pressure packet.
                    float w=fract(seconds*1.375f+rand01(seed+j));
                    V dp={rand01(seed+j*379)-.365f,rand01(seed+j*267)-.55f,.284f-w*.84f};
                    deposit(p+dp*(.73f*frac*w),.055f,.371f*sat(3.75f*w*(1.f-w)));
                }
                prev=p;
            }
            V foot={prev.x,prev.y,.043f};
            deposit(foot,.231f,.085f);
            if(!k){
                splash[i]={prev,.165f+.087f*sinf(seconds*tau*.625f+i)};
                deposit(foot+V{.076f,0,.036f},.489f,.023f);
                deposit(point(id),.317f,.072f);
                deposit(point(id)+V{0,0,.055f},.507f,.018f);
            }
        }
    }
    // Normal perturbation in expanding circles about the impact points.
    // Only the few neighbouring outlets can affect a given patch of water.
    V disturb(V p,V normal,float time)const{
        V q=local(p);
        if(q.y< -3.8f||q.y>43.8f||abs(q.x)>6.84f||abs(q.z)>.16f)return normal;
        int k=int(q.y*(count-1)/39.f+.5f);
        for(int j=max(0,k-4);j<=min(count-1,k+4);++j){
            V d=q-splash[j].p;d.z=0;
            float r=length(d);
            if(r>2.076f)continue;
            float f=sq(1.f-r/2.076f);
            float a=cosf(24.8f*r-11.9f*time+j)*.112f*f/max(.079f,r);
            a+=sinf(49.13f*r-17.1f*time)*.073f*f/max(.071f,r);
            normal.x+=(d.x*co-d.y*si)*a;
            normal.y+=(d.x*si+d.y*co)*a;
        }
        return unit(normal);
    }
    static float inverse(float d){return abs(d)<.0000001f?1.e7f:1.f/d;}
    // Delta to next empty brick boundary (cell centres at integer coordinates).
    static float advance(int i,float p,float d){
        return ((i&~7)+(d>0?8.f:0.f)-p)*d;
    }
    V integrate(V p,V d,float stop,V behind,float& opacity,float jitter)const{
        V x=(local(p)-lower)*pitch+V{.5f,.5f,.5f};
        V dir=rotate(d),inv={inverse(dir.x),inverse(dir.y),inverse(dir.z)};
        V a=-x*inv,b=(V{nx,ny,nz}-x)*inv;
        float t=max(0.f,max(min(a.x,b.x),max(min(a.y,b.y),min(a.z,b.z))))+.001f;
        float end=min(stop*pitch,min(max(a.x,b.x),min(max(a.y,b.y),max(a.z,b.z))));
        if(t>=end)return behind;
        V radiance{};
        float transmission=1.f;
        t+=.834f*jitter;
        while(t<end&&transmission>.0075f){
            V pt=x+dir*t;
            int ix=int(pt.x),iy=int(pt.y),iz=int(pt.z);
            if(unsigned(ix)>=nx||unsigned(iy)>=ny||unsigned(iz)>=nz)break;
            int id=lookup[tile(ix,iy,iz)];
            if(!id){
                t+=max(.03125f,min(advance(ix,pt.x,inv.x),
                       min(advance(iy,pt.y,inv.y),advance(iz,pt.z,inv.z)))+.0012f);
                continue;
            }
            float sigma=tiles[id-1].value[cell(ix,iy,iz)];
            if(sigma>.0003f){
                float at=1.f-std::exp(-.945f*sigma);
                // Broad fall-off and warm reflection from the illuminated
                // base. Dense droplets show a nearly white specular core.
                float z=pt.z/pitch;
                V col=mix(lanterns[iy],V{.889f,.817f,1.f},.163f*sat(sigma*.672f));
                float glow=.191f+.642f/(.77f+z*.638f);
                radiance+=col*(at*transmission*glow);
                transmission*=1.f-at;
            }
            t+=.864f;
        }
        opacity=1.f-transmission;
        return behind*transmission+radiance;
    }
};
