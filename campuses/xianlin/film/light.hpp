// Sky-disc alignment from the input equirectangular panoramas. Overlapping
// irradiance volumes store a diffuse bounce, visibility and the response to
// nearby emissive surfaces. Direct and mirror rays always use live geometry.
#pragma once
#include "stage.hpp"
#include "fixtures.hpp"

struct Frame {
    V eye,front,right,up;
    float focal,shiftX,shiftY,ev,time,day,bearing,elevation,haze,focus,aperture;
    u32 flags;
    u32 cut()const{return flags&65535u;}
    bool indoor()const{return flags&65536u;}
    unsigned skyModel()const{return (flags>>22)&3u;}
    bool dormant()const{return flags&16777216u;}
    bool washed()const{return flags&33554432u;}
    bool show()const{return flags&262144u;}
    bool actors()const{return flags&131072u;}
    V direction(float u,float v)const{
        return unit(front*focal+right*(u+shiftX)+up*(v+shiftY));
    }
    bool project(V diff,float invWidth,float &x,float &y)const{
        float z=dot(diff,front);
        if(z<=.0003f)return false;
        x=(focal*dot(diff,right)/z-shiftX)*invWidth;
        y=(shiftY-focal*dot(diff,up)/z)*invWidth;
        return true;
    }
};
static_assert(sizeof(Frame)==96);
struct Reel {
    vector<Frame> views;
    vector<u32> ids;
    vector<Matrix> poses;
    void load(const std::string &path){
        Reader file(path,"XLreel01");
        u32 n=file.count(100000),m=file.count(5000);
        if(!n||size_t(n)*m>18000000u)throw std::runtime_error("Invalid reel");
        file.fill(views,n);file.fill(ids,m);
        file.fill(poses,size_t(n)*m);file.finish();
    }
};
struct Daylight {
    V sun,solar,air,dome;
    float gain,depth,disc,electric,sunset,ev,twilight;
    int k;float w;
    Frame lens;
    void set(const Frame& frame){
        lens=frame;
        k=frame.day>=1.f;w=sat(frame.day-k);
        float a=sat(frame.day),b=sat(frame.day-1.f);
        sun=spherical(frame.bearing,frame.elevation);
        solar=mix(mix(V{1.58f,1.47f,1.30f},V{1.58f,1.23f,.823f},a),V{.651f,.332f,.165f},b);
        dome=mix(mix(V{.348f,.402f,.502f},V{.336f,.366f,.416f},a),V{.168f,.181f,.25f},b);
        air=mix(mix(V{.61f,.738f,.809f},V{.641f,.607f,.537f},a),V{.484f,.431f,.436f},b);
        gain=mix(mix(.921f,.837f,a),.254f,b);
        twilight=sat(frame.day-2.f);
        air=mix(air,V{.096f,.151f,.27f},twilight);
        dome=mix(dome,V{.021f,.039f,.089f},twilight);
        solar=mix(solar,V{.043f,.064f,.109f},twilight);
        gain=mix(gain,.128f,twilight);
        depth=(3780.f-515.f*a-568.f*b+5.28f*max(0.f,frame.eye.z))/max(.025f,frame.haze);
        disc=mix(.0091f,.0136f,a);
        electric=.55f+1.07f*b+.23f*twilight;
        sunset=b;
        ev=std::exp2(frame.ev+.053f*b);
    }
    // Analytic exterior daylight for comparing finishes in different weather.
    // The drawn horizon and the light seen in rough reflections use the same
    // hemispherical distribution. RGB values are appearance estimates.
    V daylightSky(V d,float blur)const{
        if(lens.skyModel()==2u){
            // Standard overcast gradation L(z)/L(0) = (1+2 cos z)/3.
            const float zenith=1.f+2.f*sat(d.z);
            return mix(air*zenith,dome,blur);
        }
        // Clear-sky relative radiance. Separate a circumsolar lobe and
        // account for the projected solar disc only once in the sky.
        const float h=sat(d.z),c=std::clamp(dot(d,sun),-1.f,1.f);
        const float grad=1.f-std::exp(-.32f/max(.001f,h));
        const float spectrum=.91f+10.f*std::exp(-3.f*acosf(c))+.45f*c*c;
        V hue=mix(air,V{.044f,.25f,.836f},1.f-std::exp(-h*8.46f));
        V background=hue*(grad*spectrum);
        float ca=1.f-c+.5f*blur*blur;
        float disk=sat((.000014f-ca)*181000.f);
        return mix(background,dome,blur)+solar*(disk*38.f+.00117f/(.00032f+ca));
    }
    V sky(const Stage &s,V d,float blur=0.f)const{
        if(d.z<.001f)return mix(air,V{.089f,.109f,.115f},smooth(-d.z*4.f));
        if(lens.skyModel())return daylightSky(d,blur);
        V c=s.skies[k].at(d,lens.bearing);
        if(w>.0001f)c=mix(c,s.skies[k+1].at(d,lens.bearing),w);
        c=c*mix(white,V{.242f,.482f,1.f},twilight);
        float ca=1.f-max(dot(sun,d),0.f)+.5f*blur*blur;
        float disk=sat((.000014f-ca)*181000.f)*(1.f-smooth(1.31f*twilight));
        V shine=solar*(disk*38.f+.0033f/(.000391f+ca));
        float near=smooth(max(0.f,d.z-.008f)*9.f);
        V source=mix(c*gain,dome,blur);
        V colour=mix(air,source+shine,near);
        if(twilight>.27f){
            // Preserve the HDR sky in the upper hemisphere. Extend the
            // horizon blend past the dark sun strip at the edge of the map.
            float height=max(0.f,d.z-.003f);
            float warm=.173f+.641f*power5(sat(dot(sun,d)));
            V horizon=mix(air,V{.355f,.158f,.101f},warm);
            V high=mix(dome,V{.043f,.074f,.158f},smooth((.61f-height)*2.f));
            V gradient=mix(horizon,high,1.f-std::exp(-5.86f*height));
            // Soft, advected layers remain attached to sky directions across
            // different cameras. Avoid aliasing near the horizon or in reflections.
            float spread=smooth(height*21.f)*(1.f-smooth(blur*7.f));
            if(spread>0.f){
                float scale=1.f/(height+.069f);
                float x=d.x*scale+.00098f*lens.time;
                float y=d.y*scale-.00055f*lens.time;
                float a=noise(x*.59f,y*.45f);
                float b=noise(x*1.87f+29.f,y*1.56f-114.f);
                float c=noise(x*4.28f,y*3.1f+a);
                float stratus=smooth(3.41f*(.57f*a+.29f*b+.14f*c-.442f));
                V cloud=mix(V{.123f,.114f,.195f},V{.301f,.169f,.146f},warm);
                gradient=mix(gradient,cloud,spread*stratus*.46f);
            }
            float t=smooth(height*3.86f);
            V late=mix(gradient,source,.14f*near+.5f*t)+shine*near;
            float blend=smooth((twilight-.27f)*1.413f)*smooth(height*48.f);
            colour=mix(colour,late,blend);
        }
        return colour;
    }
    V mist(V c,V p,V d,float distance)const{
        // An exponential column that thins both at camera altitude and on
        // upward paths. Do not wash out details near the camera.
        float f=max(0.f,distance-21.f)/depth;
        f*=(1.f/(1.f+.0012f*max(0.f,p.z)));
        float t=1.f-std::exp(-f*std::sqrt(max(f,.00001f))*1.46f);
        float glow=power5(max(0.f,dot(d,sun)));
        return mix(c,air+solar*(glow*.254f),t);
    }
};

struct Irradiance {
    V l0,lx,ly,lz;
    float enclosure;
    V sample(V n)const{
        V f=l0+lx*n.x+ly*n.y+lz*n.z;
        return clamp(f,.013f,.96f);
    }
};
struct Volume {
    int w,h,l;
    V origin,scale;
    int rays;
    vector<Irradiance> data;
    Volume(int x,int y,int z,V p,V dd,int n)
        :w(x),h(y),l(z),origin(p),scale(dd),rays(n){}
    // A deterministic spherical sequence keeps the indirect lighting still
    // between shots and free from frame-to-frame sampling noise.
    void bake(const Stage &stage,bool fine){
        double t0=omp_get_wtime();
        data.resize(w*h*l);
        V solar=unit({-.51f,-.68f,.611f});
        #pragma omp parallel for schedule(dynamic,32)
        for(int idx=0;idx<w*h*l;++idx){
            int x=idx%w, y=(idx/w)%h, z=idx/(w*h);
            V pos=origin+scale*V{float(x),float(y),float(z)};
            float phase=tau*rand01(idx);
            V l0{},lx{},ly{},lz{};
            int hits=0;
            for(int k=0;k<rays;++k){
                float zz=(float(k)+.5f)*2.f/rays-1.f;
                float rr=sqrtf(1-zz*zz);
                float phi=float(k)*2.39996323f+phase;
                V d={sinf(phi)*rr,cosf(phi)*rr,zz};
                V p=pos;
                Ray h;
                V value={.362f,.439f,.564f};
                if(d.z<0.f)value=V{.144f,.151f,.137f};
                float tint=1;
                for(int pass=0;pass<6;++pass){
                    if(!stage.trace(h,p,d,fine?51.f:105.f))break;
                    const Material& mat=stage.material(h);
                    p+=d*h.distance();
                    if(mat.kind==Sheet){tint*=.926f;continue;}
                    if(h.distance()<34.f)hits++;
                    V n=h.normal();
                    if(dot(n,d)>0)n=-n;
                    float sun=max(0.f,dot(n,solar));
                    if(sun>0&&stage.occluded(p+n*.005f,solar,145.f))sun=0;
                    V c=mat.texture>=0?V{.208f,.228f,.163f}:clamp(mat.albedo,.018f,.863f);
                    if(mat.kind==Leaf)c={.081f,.141f,.036f};
                    if(mat.kind==Glaze)c={.103f,.162f,.188f};
                    value=c*(V{.263f,.301f,.341f}+V{1.35f,1.14f,.872f}*sun);
                    if(mat.emission>0)value+=c*min(mat.emission,2.1f);
                    break;
                }
                value*=tint;
                l0+=value;
                lx+=value*d.x;
                ly+=value*d.y;
                lz+=value*d.z;
            }
            float norm=1.f/rays;
            data[idx]={l0*norm,lx*(1.41f*norm),ly*(1.41f*norm),lz*(1.41f*norm),hits*norm};
        }
        fprintf(stderr,"Baked %d x %d x %d probes, %d rays per cell, %.2fs\n",w,h,l,rays,omp_get_wtime()-t0);
    }
    bool fetch(V p,V normal,V& result,float &density)const{
        if(data.empty())return false;
        V a=p-origin;
        float u=a.x/scale.x,v=a.y/scale.y,t=a.z/scale.z;
        if(u<0||v<0||t<0||u>=w-1||v>=h-1||t>=l-1)return false;
        int x=int(u),y=int(v),z=int(t);
        float dx=u-x,dy=v-y,dz=t-z;
        const auto *source=&data[(z*h+y)*w+x];
        V color{};float occ=0;
        for(int k=0;k<2;k++)for(int j=0;j<2;j++)for(int i=0;i<2;i++){
            float a=(k?dz:1-dz)*(j?dy:1-dy)*(i?dx:1-dx);
            auto &q=source[(k*h+j)*w+i];
            color+=q.sample(normal)*a;
            occ+=q.enclosure*a;
        }
        result=color;density=occ;
        return true;
    }
};
struct Global {
    LightField lamps{119,103,30,{-91,-32,-1.515f},{1.325f,1.325f,.944f}};
    LightField task{65,81,15,{-134,-179,2.68f},{.91f,.91f,.649f}};
    Volume campus{52,61,16,{-140,-189,-3.75f},{1.37f,1.31f,1.346f},62};
    Volume coarse{96,129,14,{-909,-537,-8},{16,15,8},28};
    Volume room{76,66,21,{-94,-38,-3.87f},{2.25f,2.25f,1.66f},66};
    void prepare(Stage& stage,const std::string &path,bool force=false){
        if(!force&&std::ifstream(path).good()){
            Reader input(path,"XLgi0003");
            for(Volume *v:{&coarse,&room,&campus}){
                u32 n=input.count();
                if(n!=u32(v->w*v->h*v->l))throw std::runtime_error("Stale lighting cache");
                input.fill(v->data,n);
            }
            for(auto* lights:{&lamps,&task})input.fill(lights->grid,lights->size);
            input.finish();
            return;
        }
        std::ofstream out(path,std::ios::binary);
        out.exceptions(std::ios::badbit|std::ios::failbit);
        out.write("XLgi0003",8);
        for(Volume *v:{&coarse,&room,&campus}){
            v->bake(stage,v!=&coarse);
            u32 n=v->data.size();
            out.write((char*)&n,4);out.write((char*)v->data.data(),n*sizeof(Irradiance));
        }
        for(auto* lights:{&lamps,&task}){
            lights->bake(stage);
            out.write((char*)lights->grid.data(),lights->size*sizeof(LightField::Pair));
        }
    }
    V indirect(const Daylight &day,V p,V n)const{
        V fallback=day.dome*mix(.35f,1.f,sat(.56f+.52f*n.z));
        V diffuse;float density=0;
        bool inner=room.fetch(p+n*.468f,n,diffuse,density);
        bool lecture=!inner&&campus.fetch(p+n*.31f,n,diffuse,density);
        if(lecture)inner=true;
        if(!inner&&!coarse.fetch(p+n*2.82f,n,diffuse,density))return fallback;
        V colour=diffuse*day.dome*V{2.86f,2.5f,2.04f};
        if(inner){
            float indoors=smooth((density-.65f)*3.22f);
            float deck=fract((p.z+.18f)/4.5f);
            float bounce=.062f+.027f*deck+.019f*max(0.f,n.z);
            V fill=V{1.f,.94f,.851f}*(indoors*bounce*(.72f+day.sunset*.33f));
            float local=1.f-.328f*indoors;
            V irradiance=(lecture?task:lamps).sample(p,n,day.sunset*day.sunset*.81f);
            // A dusk boost to the existing interior area lights, before tone mapping.
            float late=day.lens.indoor()?0.f:day.twilight;
            V reading=mix(white,V{2.9f,2.25f,1.636f},late);
            V result=mix(fallback,colour,.917f)*local+fill+irradiance*reading*1.172f;
            if(lecture)result=result*mix(white,V{1.f,.958f,.889f},indoors);
            return result;
        }
        return mix(fallback,colour,.718f);
    }
};
