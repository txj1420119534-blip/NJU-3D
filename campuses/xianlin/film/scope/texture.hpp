// Optional, calibrated surface scans. See ../../finishes/layers.py.
// World distances in metres. All map arithmetic is in linear light.
#pragma once
#include "../stage.hpp"

namespace patina {
enum class Role: u8 {
    Keep, Tablet, Gate, Stone, Lime, Plinth, Terracotta, Wood, Lacquer, Fabric,
    Hide, Paper, Covers, Pane, Glass, Brushed, Gold, Bronze, Ground, Terrazzo,
    Leaves, Lake, Bitumen, Brickwork, Linoleum, Facade, Louvres, Count
};
enum Scan { Linen, Leather, Walnut, Grit, Plate, Weather, Plaster, Oxide, BrickFace, Worn, BrushedCement, Tarmac, Chips, Count };

// Red, green and blue are ratios to the mean colour of the undyed sample.
// The remaining channels are signed deviations from the mean. Height
// controls where wear collects; it never changes the survey surface.
struct Grain {
    V ratio;
    float x,y,pore,rough,cavity;
    Grain blend(Grain b,float f)const{
        return {mix(ratio,b.ratio,f),mix(x,b.x,f),mix(y,b.y,f),mix(pore,b.pore,f),
                mix(rough,b.rough,f),mix(cavity,b.cavity,f)};
    }
    V dye(float amount,float colour=.36f)const{
        V a=mix(white*luminance(ratio),ratio,colour);
        return clamp(white+(a-white)*amount,.153f,2.47f);
    }
};

struct Tile {
    Mipmap image;
    float sx,sy,level,finish,open;
    void load(Reader &r){
        float x=r.take<float>(),y=r.take<float>();
        level=r.take<float>();finish=r.take<float>();open=r.take<float>();
        if(!(x>.01f&&x<50.f&&y>.01f&&y<50.f&&level>=0&&level<=1&&
             finish>=0&&finish<=1&&open>=0&&open<=1))
            throw std::runtime_error("Invalid finish scale or mean");
        sx=1.f/x;sy=1.f/y;
        image.load(r);
    }
    Grain decode(Texel p)const{
        return {V{float(p.r),float(p.g),float(p.b)}*(1.f/64.f),
                (p.x-128.f)/127.5f,(p.y-128.f)/127.5f,
                p.z/255.f-level,p.rough/255.f-finish,p.pad/255.f-open};
    }
    Grain filter(int l,float u,float v)const{
        int w=image.size>>l,mask=w-1;
        float x=fract(u)*w-.5f,y=fract(-v)*w-.5f;
        int i=int(floorf(x)),j=int(floorf(y));
        const Texel *a=image.levels[l].data(),*b=a+((j+1)&mask)*w;
        a+=(j&mask)*w;
        int left=i&mask,right=(i+1)&mask;
        return decode(a[left]).blend(decode(a[right]),x-i).blend(
               decode(b[left]).blend(decode(b[right]),x-i),y-j);
    }
    Grain at(float u,float v,float size)const{
        float texels=max(1.f,size*image.size);
        int l=std::ilogb(texels);
        int last=int(image.levels.size())-1;
        if(l>=last)return decode(image.levels.back()[0]);
        Grain fine=filter(l,u,v);
        if(l==0&&texels<=1.f)return fine;
        return fine.blend(filter(l+1,u,v),smooth(texels/float(1<<l)-1.f));
    }
    // An oblique footprint needs a longer filter along the projected ray.
    // A pair of taps splits that axis without blurring the perpendicular one.
    Grain sample(float u,float v,float width,float stretch=1.f,float du=0,float dv=0)const{
        u*=sx;v*=sy;
        float span=width*max(sx,sy);
        if(stretch<=1.68f||span*image.size*stretch<1.f)
            return at(u,v,span*sqrtf(stretch));
        float step=.244f*stretch*width;
        float a=du*sx*step,b=dv*sy*step;
        span*=max(1.f,stretch*.465f);
        return at(u-a,v-b,span).blend(at(u+a,v+b,span),.5f);
    }
};

constexpr V ex{1,0,0},ey{0,1,0},ez{0,0,1};
inline V canonical(V a){
    float mx=abs(a.x)>abs(a.y)?a.x:a.y;
    return (abs(a.z)>abs(mx)?a.z:mx)<0.f?-a:a;
}
inline V delta(const Matrix& m,V d){
    return {dot(d,m.row(0)),dot(d,m.row(1)),dot(d,m.row(2))};
}
struct Axes {
    V a,b;
    float u,v;
    // Use the undeformed position for foliage. The projection has the same
    // orientation from both sides of a thin face.
    void project(V p,V n){
        a=abs(n.x)>abs(n.y)&&abs(n.x)>abs(n.z)?ey:ex;
        b=abs(n.z)>max(abs(n.x),abs(n.y))?ey:ez;
        u=dot(p,a);v=dot(p,b);
    }
    V slopes(Grain g,V n)const{
        V s=a*g.x+b*g.y;
        return s-n*dot(n,s);
    }
};

// For an evaluated rectangular quad, recover the *four* physical edges,
// not the triangulation diagonal. Reject trapezoids, two different materials,
// smooth surfaces and unmatched triangles. Works on an instanced rectangle
// with a non-uniform scale. No per-triangle seed is used on a shared face.
struct Panel {
    Axes st;
    float w=0,h=0;
    float toA()const{return min(st.u,w-st.u);}
    float toB()const{return min(st.v,h-st.v);}
    float inset()const{return min(toA(),toB());}
    explicit operator bool()const{return w>0;}
    void find(const Ray &ray,V p){
        u32 id=ray.raw.hit.primID&~1u;
        const auto& mesh=*ray.proto;
        if(id+1>=mesh.slots.size()||mesh.slots[id]!=mesh.slots[id+1]||
           (ray.slot&0x80000000u)||mesh.motion)return;
        Triangle q=mesh.tri[id],r=mesh.tri[id+1];
        auto has=[](Triangle t,u32 i){return t.a==i||t.b==i||t.c==i;};
        auto odd=[has](Triangle t,Triangle other){
            return !has(other,t.a)?t.a:(!has(other,t.b)?t.b:t.c);
        };
        u32 k=odd(q,r),l=odd(r,q);
        if(has(r,k)||has(q,l))return;
        u32 m=q.a==k?q.b:q.a,s=q.c==k?q.b:q.c;
        if(!has(r,m)||!has(r,s))return;
        const V* xyz=mesh.rest;
        const auto& world=ray.ref->mat;
        V a=delta(world,xyz[m]-xyz[k]),b=delta(world,xyz[s]-xyz[k]);
        float x=length(a),y=length(b);
        if(min(x,y)<.005f||abs(dot(a,b))>.006f*x*y)return;
        V gap=delta(world,(xyz[l]-xyz[m])-(xyz[s]-xyz[k]));
        if(dot(gap,gap)>sq(.00011f+.0003f*min(x,y)))return;
        if(y>x){std::swap(a,b);std::swap(x,y);}
        V u=canonical(a/x),v=canonical(b/y);
        V point=p-world.point(xyz[k]);
        st={u,v,std::clamp(dot(point,u)+(dot(a,u)<0?x:0.f),0.f,x),
                std::clamp(dot(point,v)+(dot(b,v)<0?y:0.f),0.f,y)};
        w=x;h=y;
    }
    V lip(float r,float width)const{
        if(!w||inset()>r+width)return {};
        float k=r/(r+width*.83f);
        float a=smooth(1.f-toA()/(r+width*.54f));
        float b=smooth(1.f-toB()/(r+width*.54f));
        return st.a*(st.u<w*.5f?-a*k:a*k)+st.b*(st.v<h*.5f?-b*k:b*k);
    }
};

struct Library {
    vector<Role> labels;
    std::array<Tile,Count> tiles;
    bool enabled()const{return !labels.empty();}
    Role role(const Ray& h)const{return enabled()?labels[h.slot&0x7fffffffu]:Role::Keep;}
    const Tile& operator[](Scan i)const{return tiles[i];}
    void load(const std::string& path,const Stage& stage){
        static_assert(sizeof(Material)==40 && sizeof(Role)==1);
        Reader r(path,"XLfin003");
        size_t n=r.count(8192);
        if(!n||n!=stage.palette.size())throw std::runtime_error("Finish slot count differs");
        for(const Material& actual:stage.palette){
            auto expected=r.take<Material>();
            if(memcmp(&actual,&expected,40))
                throw std::runtime_error("Wrong stage for this material bank. Use the matching macro stage.");
        }
        r.fill(labels,n);
        for(auto label:labels)if(label>=Role::Count)throw std::runtime_error("Unknown finish");
        if(r.count(128)!=Count)throw std::runtime_error("Incorrect finish scan count");
        for(auto& t:tiles)t.load(r);
        r.finish();
        fprintf(stderr,"Metric finishes: %zu slots, %zu scans at %d\n",n,tiles.size(),tiles[0].image.size);
    }
};
} // namespace patina
