// Optional material pass for the existing Embree cameras. Compile with
// -include <bake>/surface.hpp -lz. A normal build retains the prior finish.
#pragma once
#include <zlib.h>
namespace Patina6 {
using Finish6::Tri;
struct Map8 { unsigned char r,g,b,x,y,rough,ao,rim; };
struct Field {
    V rgb, xyR;
    float ao, rim;
};
struct Tile { const Map8* start[8]; int side; };
static_assert(sizeof(Map8)==8);
struct Blade {
    V u,v;
    u32 root,count;
};
struct Support {
    const V* base=nullptr;
    const Tri* indices=nullptr;
    vector<u32> owner;
    vector<Blade> blades;
    void islands(const Finish6::Detail& lib,size_t faces){
        // Tower close-ups have five concentric rings. A triangle index or
        // its first corner changes within one leaf. Label connected UV
        // islands once and fit one chart per island in rest space.
        vector<u32> parent(lib.coords.size());
        for(u32 k=0;k<parent.size();k++)parent[k]=k;
        auto root=[&](u32 i){
            while(i!=parent[i]){
                parent[i]=parent[parent[i]];i=parent[i];
            }
            return i;
        };
        for(size_t f=0;f<faces;f++){
            auto t=indices[f];
            if(min(lib.coords[t.a].u,min(lib.coords[t.b].u,lib.coords[t.c].u))<0)continue;
            u32 a=root(t.a),b=root(t.b),c=root(t.c);
            u32 top=min(a,min(b,c));
            parent[a]=parent[b]=parent[c]=top;
        }
        struct Fit { V u{},v{},mean{}; float x=0,y=0,xx=0,yy=0,xy=0,w=0; };
        vector<Fit> fit;
        owner.resize(parent.size(),~0u);
        for(u32 i=0;i<owner.size();i++){
            auto uv=lib.coords[i];if(uv.u<0)continue;
            u32 j=root(i);
            if(owner[j]==~0u){
                owner[j]=fit.size();
                fit.emplace_back();
                blades.push_back({{},{},j,0});
            }
            owner[i]=owner[j];
            auto& a=fit[owner[i]];
            float x=uv.u/32767.f-.5f,y=uv.v/32767.f-.5f;
            V p=base[i]-base[j];
            a.x+=x;a.y+=y;a.xx+=x*x;a.xy+=x*y;a.yy+=y*y;a.w++;
            a.u=a.u+p*x;a.v=a.v+p*y;a.mean=a.mean+p;
        }
        for(u32 i=0;i<fit.size();i++){
            auto& a=fit[i];
            blades[i].count=u32(a.w);
            a.xx-=a.x*a.x/a.w;a.yy-=a.y*a.y/a.w;a.xy-=a.x*a.y/a.w;
            a.u=a.u-a.mean*(a.x/a.w);a.v=a.v-a.mean*(a.y/a.w);
            float det=a.xx*a.yy-a.xy*a.xy;
            if(det<1e-7f)throw std::runtime_error("Degenerate UV island");
            blades[i].u=(a.u*a.yy-a.v*a.xy)*(1/det);
            blades[i].v=(a.v*a.xx-a.u*a.xy)*(1/det);
        }
        for(size_t f=0;f<faces;f++){
            auto t=indices[f];
            if(owner[t.a]!=owner[t.b]||owner[t.a]!=owner[t.c])
                throw std::runtime_error("Different finishes on a single triangle");
        }
    }
};
struct Library {
    vector<Map8> data;
    Tile atlas[14];
    vector<Support> anchor;
    void load(){
        const char *name=getenv("NJU_SURFACE6");
        if(!name||!name[0])throw std::runtime_error("Set NJU_SURFACE6 to the matching surface.bin");
        std::ifstream f(name,std::ios::binary);
        f.exceptions(std::ios::badbit|std::ios::failbit);
        data.resize(bytes/sizeof(Map8));
        f.read((char*)data.data(),bytes);
        if(f.peek()!=EOF||crc32(0,(const Bytef*)data.data(),bytes)!=crc)
            throw std::runtime_error("Different or damaged surface maps");
        size_t at=0;
        for(int i=0;i<14;i++){
            int w=i<6?1024:512;
            atlas[i].side=w;
            for(int l=0;l<8;l++,w/=2){
                atlas[i].start[l]=data.data()+at;
                at+=size_t(w)*w;
            }
        }
        if(at!=data.size())throw std::runtime_error("Atlas layout");
        anchor.resize(meshes.size());
        unsigned fans=0,leaves=0;
        for(u32 k=0;k<Finish6::library.size();k++){
            const auto& lib=Finish6::library[k];
            RTCGeometry g=rtcGetGeometry(meshes[k].scene,0);
            auto &a=anchor[k];
            a.base=(const V*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_VERTEX,0);
            a.indices=(const Tri*)rtcGetGeometryBufferData(g,RTC_BUFFER_TYPE_INDEX,0);
            if(!a.base||!a.indices)throw std::runtime_error("Missing reference positions");
            if(lib.coords.empty())continue;
            a.islands(lib,meshes[k].slots.size());
            leaves+=a.blades.size();
            // Position derivatives below use the authored mesh. Wind bends
            // the surface; the UV chart follows the ray's triangle indices.
            fans++;
        }
        fprintf(stderr,"Surface6 %s, %u B, %u UV meshes, %u islands\n",fingerprint,bytes,fans,leaves);
    }
};
inline Library library;
inline V cross3(V a,V b){
    return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}
inline V tone(float x){return {x,x,x};}
inline float grey(V c){return .2126f*c.x+.7152f*c.y+.0722f*c.z;}
inline float smooth(float a,float b,float x){return fade((x-a)/(b-a));}
inline Field unpack(const Map8& x){
    return {{float(x.r),float(x.g),float(x.b)},
            {float(x.x),float(x.y),float(x.rough)},float(x.ao),float(x.rim)};
}
inline Field blend(Field a,Field b,float k){
    return {mix(a.rgb,b.rgb,k),mix(a.xyR,b.xyR,k),a.ao+(b.ao-a.ao)*k,a.rim+(b.rim-a.rim)*k};
}
inline Field lookup(const Tile& tab,int l,float u,float v){
    int s=tab.side>>l;
    float a=u*s-.5f,b=v*s-.5f;
    int i=int(floorf(a)),j=int(floorf(b));
    a-=i;b-=j;
    const Map8 *p=tab.start[l];
    int i0=i&(s-1),i1=(i+1)&(s-1),j0=(j&(s-1))*s,j1=((j+1)&(s-1))*s;
    auto x=blend(unpack(p[j0+i0]),unpack(p[j0+i1]),a);
    auto y=blend(unpack(p[j1+i0]),unpack(p[j1+i1]),a);
    return blend(x,y,b);
}
inline Field sample(int kind,float u,float v,float diameter){
    auto &tab=library.atlas[kind];
    float lod=min(7.f,log2f(max(1.f,tab.side*diameter)));
    int l=int(lod);
    Field t=lookup(tab,l,u,v);
    if(lod>l)t=blend(t,lookup(tab,min(l+1,7),u,v),lod-l);
    return {t.rgb*(1/255.f),t.xyR*(1/255.f),t.ao/255.f,t.rim/255.f};
}
inline V perturbed(V n,V ray,V dn){
    V c=unit(n+dn-n*dot(n,dn));
    return unit(mix(n,c,fade(-dot(c,ray)*19.f)));
}
inline V delta(V a,const Instance& inst){
    const float *t=inst.transform;
    return {a.x*t[0]+a.y*t[1]+a.z*t[2],a.x*t[4]+a.y*t[5]+a.z*t[6],
            a.x*t[8]+a.y*t[9]+a.z*t[10]};
}
struct Response {
    float rough=.74f, strength=0, f0=.042f, trans=0, micro=1;
    V pigment{1,1,1};
    bool organic=false;
    // A bounded GGX lobe. The sky still uses the scene's measured
    // irradiance field. Normals are in metres, colours are scene linear.
    V spec(V n,V d,V wi,V color,float lit) const {
        float nl=sat(dot(n,wi)),nv=max(.025f,-dot(n,d));
        if(strength==0||nl<=.001f||lit<=0)return {};
        V h=unit(wi-d);
        float nh=sat(dot(n,h)),vh=sat(-dot(d,h));
        float a2=sq(sq(rough));
        float D=a2/max(.00001f,sq(1.f+(a2-1.f)*nh*nh));
        float vis=.5f/max(.0005f,nl*sqrtf(nv*nv*(1-a2)+a2)+nv*sqrtf(nl*nl*(1-a2)+a2));
        float F=f0+(1-f0)*sq(sq(1-vh))*(1-vh);
        float v=D*F*vis*nl*lit*strength;
        return color*(v/(1+.77f*v));
    }
};
inline bool fan(const RTCRayHit& q,V& n,Material& m,V d,float w,Response& r){
    auto& inst=refs[q.hit.instID[0]];
    const auto& lib=Finish6::library[inst.mesh];
    if(lib.coords.empty())return false;
    const Tri tri=lib.triangle[q.hit.primID];
    auto a=lib.coords[tri.a],b=lib.coords[tri.b],c=lib.coords[tri.c];
    if(a.u<0||b.u<0||c.u<0)return false;
    const auto& support=library.anchor[inst.mesh];
    const auto& blade=support.blades[support.owner[tri.a]];
    u32 center=blade.root;
    float id=hash(center,inst.mesh+7919*q.hit.instID[0]);
    float salt=hash(center+113,inst.mesh+q.hit.instID[0]);
    float tip=hash(center,inst.mesh+73);
    r.trans=.34f+.21f*tip;
    r.strength=.67f;
    r.organic=true;
    r.rough=.43f+.1f*salt;
    m.color=m.color*V{.865f+.28f*salt,.884f+.216f*tip,.86f+.254f*id}*(.965f+.115f*(id-.5f));
    if(w>.017f)return true;
    float u1=(b.u-a.u)/32767.f,v1=(b.v-a.v)/32767.f;
    float u2=(c.u-a.u)/32767.f,v2=(c.v-a.v)/32767.f;
    float u=a.u/32767.f+u1*q.hit.u+u2*q.hit.v;
    float v=a.v/32767.f+v1*q.hit.u+v2*q.hit.v;
    V x=delta(blade.u,inst),y=delta(blade.v,inst);
    float span=max(.035f,min(.36f,sqrtf(len(cross3(x,y)))));
    float px=w/span;
    float k=1-smooth(.015f,.13f,px);
    if(k<=0)return true;
    float j=noise(6*u+14*id,4*v+19*tip);
    // The early fans start at a basal notch. On the two low shoots
    // the raised veins originate at local (0,-.058), and a newly made
    // ring mesh shares the petiole at the centre. Align the networks
    // without moving the geometry, tearing its chart or clipping a tip.
    float U=u,Vv=v;
    if(blade.count>100||lib.kind==2){
        float dx=2.4f*u-1.2f,dy=1.558f-2.4f*v;
        float ry=-.484f+dy*(dy>=0?1.409f:.53f)+.195f*dx*dx;
        Vv=max(.009f,min(.991f,(1.5f-ry)/2.4f));
        U=.5f+(u-.5f)*1.071f;
    }
    float stem=smooth(.013f,.146f,sqrtf(sq(U-.5f)+sq(Vv-1.984f/2.4f)));
    int set=min(7,int(id*8));
    auto f=sample(6+set,U+stem*(.011f*(j-.5f)+(U-.5f)*.044f*(tip-.5f)),
                  Vv+stem*(.006f*(salt-.5f)+.009f*(j-.5f)),px);
    V bx=unit(x-n*dot(x,n));
    V by=unit(cross3(n,bx));
    if(dot(by,y)<0)by=by*(-1);
    float micro=1-smooth(.004f,.037f,px);
    float cell=noise(52*u+14*salt,71*v+41*tip)-.5f;
    float trace=noise(177*u+17*tip,193*v+17*salt)-.5f;
    float rib=f.rgb.x,grain=(f.rgb.y-.5f)*1.26f+.29f*(j-.5f)+micro*(.19f*cell+.147f*trace);
    float age=sat(.22f+.75f*(m.color.x-m.color.y)*4+.44f*salt);
    float dry=sat(f.rgb.z*.27f*age+f.rim*.75f+.37f*age*fade(3*(j+.139f*cell-.52f)));
    V base=m.color*V{1.f+.92f*grain,1.f+.605f*grain,1.f+.48f*grain};
    base=mix(base,V{.326f,.141f,.028f},dry*.77f);
    base=mix(base,V{.053f,.019f,.006f},f.ao*(.46f+.45f*age));
    base=mix(base,base*1.26f+V{.179f,.148f,.049f},sat(rib*(.87f+.36f*tip)));
    m.color=mix(m.color,base,k);
    r.rough=max(.306f,min(.861f,r.rough+k*(f.xyR.z-.46f+.15f*dry)));
    r.trans*=1.f-.37f*rib-.25f*dry;
    V grad=bx*(f.xyR.x-.50196f+.031f*micro*cell)+by*(f.xyR.y-.50196f+.047f*micro*trace);
    n=perturbed(n,d,grad*(1.61f*k));
    return true;
}

inline void prepare(){
    if(palette.size()<std::size(slots)||meshes.size()<std::size(shelter))
        throw std::runtime_error("Missing finish palette");
    for(unsigned i=0;i<std::size(slots);i++){
        const auto& w=slots[i];
        if(unsigned(w.mode)!=palette[i].mode||len(palette[i].color-V{w.r,w.g,w.b})>.0001f)
            throw std::runtime_error("Different survey palette: rebuild finishlist6");
    }
    library.load();
}
struct Chart {
    const V east={.98743f,.15805f,0};
    const V north={-.15805f,.98743f,0};
    const V up={0,0,1};
    V u,v;
    float a,b;
    Chart(V p,V n,bool upper){
        u=upper||fabsf(dot(n,north))>fabsf(dot(n,east))?east:north;
        v=upper?north:up;
        a=dot(p,u);b=dot(p,v);
    }
    V relief(const Field& f)const{
        return u*(f.xyR.x*2-1.00392f)+v*(f.xyR.y*2-1.00392f);
    }
};
inline V dyed(const Field& f,float colour,float strength){
    V tint=f.rgb*3.f;
    float value=min(2.2f,max(.21f,grey(tint)));
    return mix(tone(1),mix(tone(value),tint,colour),strength);
}
inline Kind identify(const RTCRayHit& q){
    u32 i=meshes[refs[q.hit.instID[0]].mesh].slots[q.hit.primID];
    return i<std::size(slots)?slots[i].kind:Kind::base;
}
inline Response patina(const RTCRayHit& q,Material& m,V& n,V p,V d,float t){
    Response result{};
    Kind k=identify(q);
    if(k==Kind::base||t>179.f)return result;
    float w=max(.00004f,t*footprint)*min(2.4f,1/sqrtf(max(.01f,-dot(n,d))));
    if(k==Kind::blade && fan(q,n,m,d,w,result))return result;
    const float reveal=1-smooth(.012f,.128f,w);
    if(k==Kind::foliage||k==Kind::blade||k==Kind::grass){
        // The tree prototypes are instanced and deform between two samples.
        // Use a stable rest-space point instead of world-locked leaf texture.
        const auto& inst=refs[q.hit.instID[0]];
        V point=p;
        if(inst.mesh<library.anchor.size()&&library.anchor[inst.mesh].base){
            auto& a=library.anchor[inst.mesh];auto tri=a.indices[q.hit.primID];
            point=a.base[tri.a]*(1-q.hit.u-q.hit.v)+a.base[tri.b]*q.hit.u+a.base[tri.c]*q.hit.v;
        }
        float hue=noise(point.x*1.73f+point.z*3.67f,point.y*2.63f+point.z*1.93f)-.5f;
        float deep=noise(point.x*9+point.y*37,point.z*25-point.x*3);
        float golden=fade((hue+.71f*deep-.485f)*3.f)*reveal;
        m.color=m.color*V{.913f+.485f*golden+.14f*hue,.94f+.103f*hue,.93f+.17f*hue};
        result.organic=(m.mode==1||m.mode==18);
        result.rough=.505f+.155f*hue;
        result.trans=.471f*(1-.17f*golden);
        result.strength=.69f;
        return result;
    }
    if(reveal==0)return result;
    Chart c(p,n,fabsf(n.z)>.59f);
    float x=c.a,y=c.b;
    float humid=noise(x*.43f+1.31f,y*.38f-.74f);
    float run=noise(x*6.97f+humid*.458f,y*.57f+.634f*humid);
    float patch=noise(x*2.35f-9.16f,y*3.38f+8.7f);
    float small=noise(x*24.73f+3.1f,y*34.28f+4.7f)-.5f;
    float close=smooth(.022f,.0011f,w);
    float speck=noise(x*153.4f+y*13.f,y*122.11f-x*34.f)-.5f;
    float groove=fade((run*.611f+patch*.334f+humid*.28f-.688f)*4.3f);
    // Equalise scan colour by its mean linear reflectance, then apply it
    // to the original authored pigment and its local weathering colours.
    V albedo=m.color,dn={},pigment=albedo;
    u32 mesh=refs[q.hit.instID[0]].mesh;
    u32 slot=meshes[mesh].slots[q.hit.primID];
    bool inside=mesh<std::size(shelter)&&shelter[mesh];
    bool dressed=treatment[slot]==2;
    float rough=.73f,strength=.71f,ao=1;
    auto get=[&](int type,float X,float Y,float mult=1.f){
        float f=mult/sizes[type];return sample(type,X*f,Y*f,w*f);
    };
    if(k==Kind::road||k==Kind::stripe){
        float s=noise(x*.617f-2.41f,y*.315f);
        float wear=fade((noise(x*1.04f+4.7f,y*.137f)+.42f*run-.632f)*3.56f);
        // Two randomly displaced branches maintain aggregate size. A soft
        // irregular mask selects between them without a repeating seam.
        float bc=fade((s-.37f)*3.65f);
        Field f=get(1,x+.047f*humid,y-.352f);
        if(bc>.002f)f=blend(f,get(1,x+.861f,y-.537f+.087f*patch),bc);
        float oil=fade((.71f*humid+.37f*s+.15f*run-.613f)*3.93f);
        float pore=noise(x*74.4f,y*87.3f);
        float stone=smooth(.13f,.56f,f.rgb.x+f.rgb.y-.47f);
        if(k==Kind::stripe){
            float lost=fade((.346f-.63f*pore-.26f*patch-.147f*small)*12.f)*close;
            albedo=albedo*dyed(f,.08f,.26f)*(.99f-.19f*wear+.14f*small*close);
            albedo=mix(albedo,V{.097f,.091f,.081f},.77f*lost);
            rough=.49f+.32f*wear;
            dn=c.relief(f)*.222f;
        }else{
            albedo=albedo*dyed(f,.045f,.93f)*(.946f+.17f*wear-.234f*oil
                       +.115f*small*close+.359f*speck*close+.131f*run);
            albedo=albedo+V{.043f,.041f,.037f}*(stone*close*(.43f+.57f*wear));
            dn=c.relief(f)*(.756f-.39f*oil)+c.u*(.048f*small)+c.v*(.034f*speck*close);
            rough=.917f-.196f*wear-.412f*oil+.251f*(f.xyR.z-.915f);
            strength=.86f+.6f*oil;
            result.micro=oil;
            ao=.66f+.34f*f.ao;
        }
    }else if(k==Kind::masonry||k==Kind::fired){
        // The broad walls get grey fired-brick courses. For individually
        // laid faces use only aggregate and lime streaks at joint scale.
        bool bond=k==Kind::masonry&&fabsf(n.z)<.4f;
        if(!bond&&m.mode==3&&fabsf(n.z)<.35f&&mesh<library.anchor.size()){
            // The West Building uses the same stock on individual bricks
            // and large backing faces. Only a large face needs a bond.
            const auto& support=library.anchor[mesh];
            Tri tri=support.indices[q.hit.primID];
            const V* v=support.base;
            float length=max(len(v[tri.a]-v[tri.b]),
                max(len(v[tri.a]-v[tri.c]),len(v[tri.b]-v[tri.c])));
            bond=length>1.18f;
        }
        auto f=bond?get(0,x+.016f*humid,y+.0067f*(patch-.5f)):get(4,x,y);
        auto bloom=get(5,x+2.15f,y-.32f,.62f);
        albedo=albedo*dyed(f,.37f,bond?.98f:.625f)*dyed(bloom,.39f,.31f);
        float salt=smooth(.42f,.66f,bloom.rgb.y+.145f*humid+.08f*run);
        float red=.91f+.13f*patch+.11f*small*close;
        albedo=albedo*V{red+.04f,red,red-.018f}*(1-.274f*groove+.122f*speck*close);
        albedo=mix(albedo,V{.505f,.462f,.37f},salt*.125f);
        dn=c.relief(f)*(bond?.69f:.31f)+c.relief(bloom)*.33f;
        rough=.79f+.275f*(f.xyR.z-.77f)-.17f*groove;
        ao=bond?.51f+.49f*f.ao:.75f+.25f*f.ao;
        if(inside&&!bond){
            albedo=mix(pigment,albedo,.53f);
            ao=.76f+.24f*ao;
        }
    }else if(k==Kind::bark){
        V local=p;
        const auto& inst=refs[q.hit.instID[0]];
        local=local-V{inst.transform[3],inst.transform[7],inst.transform[11]};
        // Blend orthogonal projections by squared face direction. The
        // same physical dimensions are used on a fork and on the trunk.
        float lon=dot(local,c.east),lat=dot(local,c.north);
        float a=hash(q.hit.instID[0],211)*3;
        float height=local.z+a+.038f*noise(lon*3,lat*3);
        auto e=get(2,lon+a,height),s=get(2,lat-a,height-.258f);
        float b=sq(dot(n,c.east))/max(.0001f,1-n.z*n.z);
        auto f=blend(e,s,sat(b));
        float peeling=noise(4.67f*lon+2.92f*height,4.67f*lat+1.47f*height);
        float islands=noise(14.2f*lon-3.5f*height+peeling,10.7f*lat+8.68f*height);
        float cut=.65f*peeling+.368f*islands+.18f*(f.rgb.x-.35f);
        float old=fade((cut-.57f)*24);
        float seam=1-fade(fabsf(cut-.585f)*37);
        float moss=fade((islands*.49f+peeling*.83f-.912f)*9);
        V bark=albedo;
        if(m.mode==22){
            bark=mix(bark,bark*V{.55f,.571f,.474f},old*.64f);
            bark=mix(bark,V{.369f,.356f,.269f},.33f*fade((.37f-cut)*19));
            bark=mix(bark,V{.144f,.167f,.068f},.41f*moss);
        }
        albedo=bark*dyed(f,.36f,m.mode==22?.492f:.664f)*(.936f-.159f*seam+.14f*small);
        dn=(c.east*((e.xyR.x-.5f)*(1-sat(b)))+c.north*((s.xyR.x-.5f)*sat(b))
                +c.up*(f.xyR.y-.5f))*(m.mode==22?.837f:1.15f);
        ao=.62f+.38f*f.ao;rough=.863f-.27f*(1-old)+.384f*(f.xyR.z-.87f);
    }else if(k==Kind::wood){
        if(fabsf(n.z)>.59f){std::swap(c.u,c.v);std::swap(x,y);}
        float runout=.014f*noise(x*9,y*.84f)+.005f*noise(12.3f*x,4.27f*y);
        auto f=get(3,x+runout,y+.16f*humid);
        float pore=fade((.264f-f.rgb.y)*8.f);
        float varnish=fade((.15f+humid+.29f*patch-.42f)*1.91f);
        albedo=albedo*dyed(f,.32f,.769f)*(.955f-.193f*groove+.17f*run-.043f*pore);
        albedo=mix(albedo,V{.241f,.134f,.073f},.11f*fade((run-.67f)*5)*pore);
        dn=c.relief(f)*1.54f+c.u*(.018f*small);
        rough=.581f-.249f*varnish+.131f*pore+.13f*(f.xyR.z-.88f);
        strength=1.092f;ao=.57f+.43f*f.ao;
        if(inside){albedo=mix(pigment,albedo,.586f);ao=.644f+.356f*ao;}
    }else if(k==Kind::tile||k==Kind::enamel||k==Kind::metal){
        auto f=get(5,x+.2f*humid,y,1.08f);
        float stain=fade((f.rgb.x+.14f*humid+.17f*small-.491f)*5);
        dn=c.relief(f)*.433f+c.u*(.057f*small)+c.v*(.036f*speck*close);
        if(k==Kind::tile){
            // The tile barrels, lap and round end caps are actual mesh.
            // Kiln tint runs down the roof pitch. No new tiled pattern.
            float firing=noise(x*5.49f+.039f*small,y*1.91f);
            float film=fade((.65f*run+.246f*stain+.35f*humid-.747f)*6.4f);
            albedo=albedo*dyed(f,.46f,.409f)*(.759f+.27f*firing-.175f*groove+.175f*patch);
            albedo=mix(albedo,V{.071f,.078f,.046f},.38f*film);
            rough=.396f+.278f*(1-firing)+.129f*groove+.22f*(f.xyR.z-.75f);
            strength=1.259f;
        }else if(k==Kind::enamel){
            float oxidation=.6f*stain+.4f*groove;
            albedo=albedo*dyed(f,.14f,.172f)*(.977f-.129f*oxidation);
            albedo=mix(albedo,V{.28f,.033f,.014f},.113f*oxidation);
            rough=.275f+.152f*oxidation;strength=1.29f;dn=dn*.391f;
        }else{
            rough=.34f+.27f*groove+.17f*stain;
            albedo=albedo*dyed(f,.166f,.218f)*(1-.125f*groove);
            result.f0=.187f;
            strength=.664f;dn=dn*.751f;
        }
    }else if(k==Kind::pane){
        // Long smooth surface irregularity of old panes, a narrow band
        // of atmospheric dirt and small streaks, never an opaque decal.
        float film=.16f+.41f*groove;
        float bend=noise(x*2.17f,y*.726f)-.5f;
        dn=c.u*(bend*.013f)+c.v*((patch-.5f)*.009f);
        albedo=albedo*(1.f-.17f*film)+V{.014f,.013f,.009f}*film;
        strength=.23f;rough=.22f+.158f*film;
    }else{
        bool lime=k==Kind::lime;
        auto f=get(lime?5:4,x,y);
        auto g=get(5,x-.79f,y+1.04f,.493f);
        float aged=fade((.43f*run+.51f*g.rgb.x+.316f*patch-.531f)*4);
        float glint=smooth(.48f,.704f,f.rgb.y+.26f*speck);
        albedo=albedo*dyed(f,.243f,lime?.623f:.693f)*dyed(g,.313f,.32f);
        albedo=albedo*(1.f-.224f*groove-.124f*aged+.157f*small*close+.22f*speck*close);
        albedo=albedo+V{.041f,.037f,.032f}*(glint*close);
        dn=c.relief(f)*(lime?.92f:.407f)+c.relief(g)*.385f;
        rough=.64f+.235f*(f.xyR.z-.73f)+.133f*run-.135f*glint;
        strength=.857f;ao=lime?.81f+.19f*f.ao:.836f+.164f*f.ao;
        if(inside||dressed){
            float scale=inside&&dressed?.174f:inside?.292f:.314f;
            albedo=mix(pigment,albedo,scale);
            dn=dn*scale;
            ao=1.f-(1.f-ao)*scale;
            rough=.336f*rough+.664f*.591f;
        }
        if(treatment[slot]==1&&lime){
            albedo=mix(pigment,albedo,.645f)*V{.828f,.852f,.899f};
            dn=dn*.71f;
        }
    }
    n=perturbed(n,d,dn*reveal);
    result.rough=max(.213f,min(.952f,rough));
    result.strength=strength*reveal;
    m.color=mix(pigment,albedo*ao,reveal);
    return result;
}
} // namespace Patina6
