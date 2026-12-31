// CPU transport for rapid motion renders. This is a separate rendering
// approximation of the editable Blender scene, not a Cycles frame sequence.
#pragma once
#include "light.hpp"
#include "streetlights.hpp"
#include "spray.hpp"
#include "scope/rebound.hpp"
#include "scope/specular.hpp"
#include "scope/linen.hpp"
#include "scope/lacquer.hpp"
#include "scope/street.hpp"
#include "scope/rain.hpp"
#include "scope/dew.hpp"
#include "scope/bronze.hpp"
#include "scope/shore.hpp"
#include "scope/coatings.hpp"
#include "scope/rills.hpp"

struct Sample {
    V colour;
    float depth;
    float reactive;
    V normal{};
};
inline V perpendicular(V n) {
    return unit(fabsf(n.z)<.82f?V{-n.y,n.x,0.f}:V{n.z,0.f,-n.x});
}
inline V srgb(u8 x,u8 y,u8 z){
    V c=V{float(x),float(y),float(z)}*(1.f/255.f);
    return c*c*(c*.306f+white*.68f)+c*.0139f;
}
inline float diffuseStone(V q,float footprint){
    return .827f+.16f*noise(q.x*1.06f,q.z*1.09f+q.y*.97f)
        +mix(.22f*noise(q.x*144.8f+q.y*161.f,q.z*157.4f),.11f,sat(footprint*35.f));
}
inline float plank(V q,float foot){
    float a=q.x+q.y*.376f,b=q.y+q.z*1.77f;
    return .734f+.246f*noise(a*1.5f,b*23.f)+.121f*noise(a*7.f,b*89.f)+
           mix(.132f*noise(a*4.f,b*380.f),.066f,sat(foot*45.f));
}
inline V tile(V p,float footprint,V n){
    float u=abs(n.x)>.71f?p.y:p.x;
    float v=abs(n.z)>.71f?p.y:p.z;
    float dx=min(fract(u/.91f),1-fract(u/.91f)),dy=min(fract(v/.605f),1-fract(v/.605f));
    float joint=min(dx*.91f,dy*.605f);
    float tone=.884f+noise(floorf(u/.91f)+.42f,floorf(v/.605f)+.18f)*.191f;
    tone*=1.f-.393f*sat((.008f-joint)/max(.0024f,footprint))*(1.f-sat(footprint*11.f));
    return white*tone;
}

struct Surface {
    V albedo,normal;
    float rough;
    V grain{};
    float oxide=0,foil=0,ribs=0;
};
struct Transport {
    Stage stage;
    patina::Library scans;
    patina::Runoff sediment;
    Daylight sun;
    StreetLights lanterns;
    bool photographic=false;
    void light(const Frame &f){
        sun.set(f);
        if(photographic)scope::set_light(sun);
        if(photographic&&scope::raining(f)){
            sun.dome=sun.dome*V{.813f,.927f,1.084f};
            sun.air=sun.air*V{.825f,.921f,1.073f};
            sun.depth*=.663f;
            sun.disc*=1.72f;
            sun.solar=sun.solar*V{.865f,.837f,.826f};
        }
        if(sun.twilight>.0f)lanterns.setup(stage);
    }
    Spray fountain;
    Global cache;
    float footprint=.001f;
    bool details=true;
    V wave(V p,float distance,bool canal)const{
        float time=sun.lens.time;
        float f=footprint*distance;
        V n={0,0,1};
        // Gravity waves keep the dispersion relation and amplitudes of the
        // Blender rig. The shorter ripples are band-limited normal detail.
        constexpr std::array<std::array<float,4>,8> waves={{
            {.0087f,3.84f,.861f,0.f},{.0041f,2.253f,1.924f,1.843f},{.0018f,1.459f,.913f,2.4f},
            {.0018f,.793f,.874f,.443f},{.00123f,.371f,1.76f,3.57f},{.00081f,.214f,.839f,1.32f},
            {.00041f,.137f,1.492f,-.9f},{.00028f,.089f,2.78f,1.529f}}};
        float whorl=noise(.42f*p.x+time*.228f,p.y*.264f)*5.f;
        float energy=.648f+.29f*noise(p.x*.21f,p.y*.29f+time*.041f);
        for(const auto &w:waves){
            float k=tau/w[1],theta=w[2];
            float x=cosf(theta),y=sinf(theta);
            float angle=k*(x*p.x+y*p.y)-sqrtf(9.80665f*k*tanhf(1.38f*k))*time+w[3];
            float weight=1.f-smooth(f*k*.343f);
            float slope=weight*w[0]*k*cosf(angle+(w[1]<1.f?whorl:0.f));
            if(canal)slope*=.468f;
            n.x-=slope*x*energy;n.y-=slope*y*energy;
        }
        return unit(n);
    }
    template<bool pigmentOnly=false> Surface finish(const Ray& hit,const Material& mat,V p,V n,float width)const{
        Surface out{mat.albedo,n,mat.rough};
        u32 seed=hit.instance;
        float u=abs(n.x)>.7f?p.y:p.x;
        float v=abs(n.z)>.7f?p.y:p.z;
        if(mat.texture>=0&&!hit.proto->uv.empty()){
            UV uv=hit.texcoord();
            auto &map=stage.textures[mat.texture];
            float cone=width/(mat.kind==Skyline?16000.f:2.56f);
            Texel a=map.at(uv.u,uv.v,cone);
            out.albedo=srgb(a.r,a.g,a.b)*(mat.kind==Skyline?white:mat.albedo);
            out.rough=max(.118f,a.rough/255.f);
            if(mat.scale>0&&width<.382f){
                // Principal-plane UV projection used by campus/surfaces.py.
                V t=abs(n.x)>.702f?V{0.f,n.x>0?1.f:-1.f,0.f}:V{1,0,0};
                V b=unit(cross(n,t));t=cross(b,n);
                float scale=mat.scale*(1-smooth(width*2.64f))/127.5f;
                out.normal=unit(n+(t*(a.x-127.5f)+b*(a.y-127.5f))*scale);
            }
            if(mat.kind==Meadow||mat.kind==Paver){
                float stain=.729f+.494f*noise(p.x*.133f,p.y*.107f);
                stain*=.807f+.326f*noise(p.x*.73f,p.y*.97f);
                out.albedo*=stain;
            }
        }
        if(mat.kind==Masonry||mat.kind==Aggregate){
            float tone=diffuseStone(p,width);
            if(mat.kind==Aggregate){
                float pits=noise(213*p.x+37*p.y,143*p.z);
                tone*=mix(.467f+.946f*pits,1.f,sat(width*33.f));
                float rx=noise(231*p.x,202*p.z);
                float ry=noise(231*p.x,202*p.z+63.77f);
                out.normal=unit(n+V{rx-.5f,0,ry-.5f}*.363f);
            }
            if(p.y<-416.f&&p.y>-437.f&&p.x>50.f&&p.x<91.f){
                float top=mat.kind==Aggregate||p.z>-2.89f?-2.024f:-2.89f;
                float drip=noise(p.x*5.9f+p.y*.741f,p.z*.44f);
                float hair=noise(p.x*18.61f+p.y*5.32f,p.z*.815f);
                float stain=smooth((drip*.61f+hair*.39f-.364f)*4.26f+(p.z-top)*1.873f);
                if(p.z<top&&mat.kind!=Aggregate){
                    if(photographic){
                        float fine=noise(50.f*p.x+7.22f*p.y,p.z*3.84f);
                        float wash=.593f+.47f*fine;
                        tone*=1.f-.382f*wash*stain;
                    }else tone*=1.f-.689f*stain;
                }
            }
            out.albedo*=tone;
        }
        if(mat.kind==Timber)out.albedo*=plank(p,width);
        if(mat.kind==Leaf){
            float d=rand01(seed*5421u);
            out.albedo=out.albedo*V{.821f+.342f*d,.882f+.25f*d,.74f+.422f*d};
            if(width<.062f){
                float a=noise(p.x*3.23f+p.y*1.81f,p.z*3.3f);
                out.albedo*=.809f+.38f*a;
            }
            out.rough=.664f;
        }
        if(mat.kind==Bark&&mat.texture<0)out.albedo*=.67f+.69f*noise(u*63.f,v*5.73f);
        if(mat.kind==Polished){
            float cloud=noise(1.2f*u+v*2.118f,2.383f*v);
            float a=noise(4.73f*u+cloud*.99f,9.52f*v-cloud*.824f);
            float mist=noise(u*17.3f+cloud*3.71f,v*14.56f-a*2.11f);
            float light=.925f+.11f*a+.087f*mist;
            if(abs(n.z)<.82f){
                float vein=abs(noise(u*2.8f+v*1.73f+cloud*.613f,a*.651f+v*3.1f)-.58f);
                light*=1.f-.241f*(1.f-smooth(vein*26.f));
                out.albedo=out.albedo*mix(white,V{.789f,.885f,.85f},1.f-smooth(vein*5.f));
            }
            out.albedo=out.albedo*tile(p,width,n)*light;
        }
        if(mat.kind==Brick){
            float z=v/.079f,t=u/.244f+.5f*floorf(z);
            float mortar=min(min(fract(z),1.f-fract(z))*.079f,min(fract(t),1.f-fract(t))*.244f);
            float grain=.862f+.276f*lattice(int(floorf(t)),int(floorf(z)));
            out.albedo=mix(mix(mat.albedo*grain,V{.357f,.306f,.252f},
                            .694f*sat((.009f-mortar)/max(.0032f,width))),
                            mat.albedo*.96f+V{.012f,.015f,.011f},smooth(width*12.3f));
        }
        if(mat.kind==Glaze||mat.kind==Sheet){
            float w=mat.kind==Glaze?.017f:.00262f;
            V twist{noise(u*.32f,v*.4f)-.5f,noise(.62f*u,v*.37f)-.5f,noise(u*.34f,v*.641f)-.5f};
            out.normal=unit(n+twist*w);
        }
        if(photographic){
            V anchor=hit.proto->motion&&mat.kind==Leaf&&width<.073f?hit.rest_point():p;
            if(hit.proto->paving&&mat.kind==Matte)
                scope::paving(p,n,width,out);
            else if(hit.proto->chalk||hit.proto->cycle)
                scope::street(hit,mat,p,n,width,out);
            else if(hit.proto->covers)
                scope::binding(hit,mat,n,width,out);
            else if(!scope::linen(hit,mat,n,width,out)&&!scope::blush(hit,mat,n,width,out))
                scope::micro(mat,anchor,n,width,out);
            if(hit.ornament())
                scope::chase(mat,p,n,width,out);
            if(hit.proto->lacquer)
                scope::lacquer(mat,p,n,width,out);
            if(sun.lens.dormant())scope::senescence(hit,mat,anchor,out);
            if(scans.enabled())patina::finish<pigmentOnly>(scans,hit,mat,anchor,n,width,sun.lens.indoor(),out);
            if(mat.kind==Aggregate&&sun.lens.washed()&&scans.enabled())
                sediment.weather(anchor,width,out);
        }
        return out;
    }
    V sky(V d,float blur=.0f)const{return sun.sky(stage,d,blur);}
    // Single specular reflection. Resolve glazing in the reflected ray
    // before evaluating the opaque surface hit behind it.
    V reflection(V source,V d,float blur,float width,float *distance=nullptr)const{
        Ray h;
        V p=source;
        float t=0.f,trans=1.f;
        for(int pass=0;pass<5;pass++){
            if(!stage.trace(h,p,d,1347.f,.00184f))
                return sky(d,blur)*trans;
            p+=d*h.distance();t+=h.distance();
            const Material& m=stage.material(h);
            if(m.kind==Sheet){trans*=.814f;continue;}
            if(distance)*distance=t;
            V n=h.normal();
            if(dot(n,d)>0)n=-n;
            V albedo=finish<true>(h,m,p,n,width+t*footprint*1.41f).albedo;
            V fill=sun.dome*(.718f+.282f*n.z);
            if(t<72.f&&p.z<26.6f&&abs(p.x)<95.f&&p.y>-28.f&&p.y<93.f)
                fill=cache.indirect(sun,p,n);
            V value=albedo*(fill+white*(m.emission*sun.electric));
            float lit=max(0.f,dot(n,sun.sun));
            if(lit>.031f&&!stage.occluded(p+n*.0034f,sun.sun,460.f)){
                if(photographic)lit*=scope::cover(sun,p);
                value+=sun.solar*albedo*lit;
            }
            if(m.kind==Glaze||m.kind==Pond)value=mix(value,sky(reflect(d,n),.24f),.339f);
            return sun.mist(value,p,d,t)*trans;
        }
        return sun.dome*trans*.42f;
    }
    float highlight(V n,V incident,float rough)const{
        V h=unit(sun.sun-incident);
        float alpha=sq(max(.114f,rough));
        float nh=max(dot(n,h),0.f);
        float k=sq(alpha);
        float den=1+nh*nh*(k-1);
        float gloss=k/max(.000001f,den*den);
        float vh=max(.0f,-dot(incident,n));
        return min(gloss*.204f/(.29f+.71f*vh),18.1f);
    }
    V evaluate(const Ray& h,const Material& mat,V p,V d,V n,V geometric,float len,V key,u32 seq)const{
        float width=footprint*len;
        Surface surface=finish(h,mat,p,n,width);
        using Role=patina::Role;
        bool coated=photographic&&scans.enabled();
        Role type=coated?(h.ornament()?Role::Bronze:scans.role(h)):Role::Keep;
        n=surface.normal;
        V alb=surface.albedo;
        float fg=sat(-dot(d,n));
        float slope=dot(n,key);
        float gslope=dot(geometric,key);
        V origin=p+geometric*.00291f;
        bool leaf=mat.kind==Leaf;
        if(leaf&&gslope<0)origin=p-geometric*.00291f;
        V ambient=cache.indirect(sun,p,n);
        if(photographic&&sun.lens.indoor()){
            if(scope::window(sun.lens))ambient*=.633f;
            else ambient=ambient*V{1.237f,1.147f,1.017f};
        }
        if(leaf)ambient=mix(ambient,sun.dome,.34f);
        bool petal=photographic&&leaf&&h.proto->petalUV&&h.texcoord().u>=-1.001f;
        if(petal){
            // The thin sheet has a much smaller offset than tree leaves.
            origin=p+geometric*(gslope<0?-.00041f:.00041f);
            ambient=ambient*V{1.282f,1.136f,1.043f}+sun.solar*.036f;
        }
        V direct{};
        if((slope>.001f&&gslope>.0f)||leaf){
            // A translucent sheet admits incident light from a wider
            // solid angle. Only broaden its visibility, retaining the
            // changing normal and specular lobe of each real petal.
            V shadow=key;
            if(petal){
                float phi=tau*rand01(seq+3921u);
                float r=.113f*sqrtf(rand01(seq+5183u));
                V x=perpendicular(key),y=cross(key,x);
                shadow=unit(key+(x*sinf(phi)+y*cosf(phi))*r);
            }
            V transmitted=scope::visibility(stage,origin,shadow,photographic&&
                        (sun.lens.indoor()||leaf||len<62.f),950.f);
            bool clear=luminance(transmitted)>.0001f;
            if(clear){
                float lambert=leaf?(slope>0?.21f+slope*.862f:.123f-.398f*slope):max(0.f,slope);
                if(petal)lambert=.123f+.689f*abs(slope);
                if(photographic)lambert*=scope::cover(sun,p);
                direct=sun.solar*lambert*transmitted;
            }
        }
        // Small-radius hemisphere visibility. Alternate with colour samples
        // accumulated by motion reprojection; no screen-space depth blur.
        if(details&&!leaf&&len<146.f&&(sun.lens.indoor()||(seq&1u)==0u)){
            float u=rand01(seq+9184),r=sqrtf(u),phi=tau*rand01(seq+541287);
            V tangent=perpendicular(geometric);
            V ray=geometric*sqrtf(1.f-u)+tangent*(r*cosf(phi))+cross(geometric,tangent)*(r*sinf(phi));
            if(photographic&&len<76.f&&mat.kind!=Glaze&&mat.metal<.44f)
                ambient=scope::bounce(*this,ambient,origin,ray,key,width);
            else if(stage.occluded(p+geometric*.003f,ray,sun.lens.indoor()?1.91f:2.23f))
                ambient*=sun.lens.indoor()?.706f:.672f;
        }
        if(sun.twilight>.0f&&!sun.lens.indoor()){
            ambient+=lanterns.cast(stage,origin,n)*sun.twilight;
        }
        V result=alb*(ambient+direct);
        if(mat.emission>0.f){
            result+=alb*(mat.emission*sun.electric*(sun.lens.indoor()?1.26f:1.f));
        }
        if(leaf){
            if(coated)return patina::scatter(h,surface,ambient,direct,key,d,width,scope::raining(sun.lens));
            if(photographic&&scope::raining(sun.lens)){
                V leafColour=scope::foliage(direct,ambient,alb,key,d,n,slope,surface.rough);
                V glint=direct*(.154f*highlight(n,d,.201f));
                return leafColour*.91f+glint+ambient*(.148f*sq(1.f-fg));
            }
            if(photographic)return scope::foliage(direct,ambient,alb,key,d,n,slope,surface.rough);
            return result;
        }
        if(photographic&&mat.kind==Aggregate)
            return scope::hammer(ambient,direct,scope::mineral(alb,p,width),key,d,n,scope::tabletNormal());
        if(coated&&(type==Role::Bronze||type==Role::Louvres||type==Role::Brushed))
            return patina::coat(*this,type,surface,mat,result,ambient,direct,origin,d,key,geometric,len,width,seq);
        if(photographic&&mat.kind==Gold&&len<74.f)
            return scope::gilding(*this,ambient,direct,alb,origin,d,n,geometric,surface.rough,width,seq,h.ornament());
        V reflected=reflect(d,n);
        float glint=power5(1.f-fg);
        float rough=surface.rough;
        if(photographic&&scope::damp(sun.lens)&&geometric.z>.78f&&len<152.f&&
                (mat.kind==Paver||mat.kind==Masonry||mat.kind==Aggregate||mat.kind==Polished||
                 (h.proto->paving&&mat.kind==Matte))){
            float amount=scope::dampness(p,width);
            float film=.024f+.862f*glint;
            bool rain=scope::raining(sun.lens);
            if(rain){
                float pool=smooth((amount-.227f)*2.71f);
                amount=.426f+.574f*pool;
                film=.081f+.912f*glint;
                // Rain can leak through foliage, but the deck below the
                // station canopy only picks up moisture carried in on feet.
                Ray roof;
                if(stage.trace(roof,origin,unit(-scope::rain::velocity),95.f)&&
                   stage.material(roof).kind!=Leaf)
                    amount*=.212f;
            }
            if(type==Role::Bitumen)amount=patina::wetRoad(amount,p,width);
            if(amount>.054f){
                float blur=.021f+(1.f-amount)*.155f;
                V normal=unit(mix(n,geometric,.157f+.604f*amount));
                if(rain){
                    normal=unit(mix(n,V{0,0,1},.372f+.576f*amount));
                    normal=scope::rain::ripple(p,normal,sun.lens.time,width,.346f*amount,&stage);
                    blur=.0061f+.082f*sq(1.f-amount);
                }
                if(type==Role::Bitumen){
                    // Shallow pools break up at the toe, allowing the actual road
                    // relief to interrupt the reflection along the waterline.
                    float bare=sq(1.f-amount);
                    float bed=noise(p.x*2.379f,p.y*2.81f);
                    V tilt{bed-.5f,noise(p.y*3.33f,p.x*2.62f)-.5f,0.f};
                    normal=unit(mix(normal,n,.293f*bare)+tilt*(.009f+.027f*bare));
                    blur+=.032f*bare;
                }
                V ray=unit(reflect(d,normal)+V{rand01(seq+1101)-.5f,rand01(seq+465)-.5f,
                                           rand01(seq+711)-.5f}*blur);
                V mirror=dot(ray,geometric)>0?reflection(origin,ray,blur,width):sun.dome;
                float shimmer=highlight(normal,d,.16f+blur);
                V water=mix(result*.715f,mirror,film)+direct*(shimmer*.119f);
                result=mix(result,water,amount);
            }
        }
        if(coated&&!h.proto->covers&&!h.proto->bindings&&(type==Role::Wood||type==Role::Lacquer||
            type==Role::Terrazzo||type==Role::Linoleum)&&len<64.f)
            return patina::coat(*this,type,surface,mat,result,ambient,direct,origin,d,key,geometric,len,width,seq);
        if(photographic&&h.proto->lacquer&&len<78.f&&scope::painted(mat))
            return scope::coat(*this,result,direct,origin,d,n,geometric,rough,width,glint,seq);
        if(photographic&&h.proto->covers){
            // Soft horizontal spill from the other side of the gallery.
            // The folded cloth and the recessed foil have different sheen.
            float sheen=.029f+.057f*glint+.134f*sat((.493f-rough)*4.81f);
            V side=unit(h.ref->basis.normal({1,0,0}));
            float facing=sat(dot(side,n));
            if(coated){
                float thread=(.019f+.051f*sq(1.f-fg))*(.43f+.57f*facing);
                // A broad reflected glint catches the rolled spines, with
                // no dependence on which dry cloth happened to be smoother.
                float stripe=sq(smooth(1.f-abs(reflected.z-.31f)*1.31f));
                float sideLight=.69f+.31f*facing;
                V foil=V{.977f,.681f,.232f}*(surface.foil*sideLight*(.38f+.943f*stripe));
                return result+ambient*(white*thread+foil);
            }
            return result+ambient*(sheen*(.51f+.49f*facing));
        }
        if(photographic&&h.proto->bindings){
            // Softbox sheen on the roll of a cloth book. Large sources
            // are already present in the indirect-light volume.
            if(mat.kind==Alloy||mat.kind==Gold)
                return result+ambient*V{.134f,.069f,.027f}+sun.dome*.21f;
            float satin=.042f+.207f*sq(1.f-fg);
            return result+ambient*(satin*(.27f+.73f*sat(n.z+.5f)));
        }
        if(mat.kind==Glaze){
            if(sun.twilight>.0f&&!sun.lens.indoor()&&h.instance<stage.refs.size())
                result+=lanterns.occupancy(h,p,geometric,len)*(1.96f*sun.twilight);
            V image=len<311.f?reflection(origin,reflected,.085f,width):sky(reflected,.183f);
            if(photographic){
                if(coated)return patina::finishGlass(alb,result,direct,image,ambient,glint,surface.oxide,
                            surface.rough,highlight(n,d,.138f+surface.rough));
                // Opaque proxies away from the central halls. Keep the darker
                // inner face and let reflections build at grazing angles.
                float edge=.265f+.657f*glint;
                V tint={.826f,.967f,1.013f};
                return mix(result*.534f+alb*.064f,image*tint,edge)
                     +direct*(.099f*highlight(n,d,.126f));
            }
            return mix(result*.53f+alb*(.097f+.062f*sun.sunset),image,.213f+.714f*glint)
                 +direct*(.047f*highlight(n,d,.154f));
        }
        if(mat.kind==Gold||mat.kind==Alloy||mat.metal>.26f){
            float metal=sat(mat.metal),strength=.081f+.63f*metal;
            bool nearMetal=photographic&&rough<.462f&&len<118.f;
            V shape=(mat.kind==Gold||(rough<.201f&&len<77.f)||nearMetal)
                ?reflection(origin,reflected,rough,width):sky(reflected,max(.32f,rough));
            V fresnel=mix(white,alb,metal);
            V extra=shape*strength+direct*highlight(n,d,rough)*(.08f+.66f*metal);
            result=result*(1.f-metal*.395f)+fresnel*extra;
            if(mat.kind==Gold){
                // Coloured conductor. Keep the changing reflection and
                // mask sky highlights on the shaded ceiling of a stroke.
                result=result*V{.955f,.941f,.413f}+alb*V{.116f,.094f,.055f};
                if(p.y<-414.f&&p.y>-437.f&&p.x>52.f&&p.x<94.f){
                    float rim=smooth((n.z+.38f)*1.91f);
                    result=result*mix(V{.62f,.397f,.201f},V{1.071f,1.04f,1.f},rim);
                }
            }
            if(photographic&&mat.kind==Gold)
                result=result*V{1.f,.938f,.843f}+direct*V{.143f,.091f,.021f}*highlight(n,d,.191f);
            return result;
        }
        if(mat.kind==Polished&&len<68.f){
            V image=reflection(origin,reflected,.142f,width);
            return mix(result,image,.078f+.411f*glint);
        }
        if(rough<.644f||mat.kind==Masonry||mat.kind==Paver||mat.kind==Aggregate){
            float reflection=(.033f+glint*.53f)*sq(1.f-.59f*rough);
            result+=direct*(.045f*highlight(n,d,max(.258f,rough)));
            result+=sun.dome*reflection;
        }
        return result;
    }
    Sample primary(V eye,V d,u32 seed)const{
        Sample s=surfaces(eye,d,seed);
        if(fountain.active){
            float opacity=0.f;
            s.colour=fountain.integrate(eye,d,s.depth,s.colour,opacity,rand01(seed+751u));
            s.reactive=max(s.reactive,min(.781f,opacity*2.26f));
            s.normal*=1.f-opacity;
        }
        return s;
    }
    Sample surfaces(V eye,V d,u32 seed)const{
        Ray h;
        V accumulated{},uptake=white,p=eye;
        float t=0,depth=infinity,reactive=0;
        float radius=sqrtf(rand01(seed+861u))*sun.disc;
        float phi=rand01(seed+1148u)*tau;
        V right=perpendicular(sun.sun);
        V key=unit(sun.sun+right*(radius*sin(phi))+cross(right,sun.sun)*(radius*cosf(phi)));
        int panes=0;
        for(int pass=0;pass<13;++pass){
            if(!stage.trace(h,p,d,infinity)){
                return {accumulated+uptake*sky(d),depth,reactive};
            }
            p+=d*h.distance();t+=h.distance();
            const Material& m=stage.material(h);
            V n=h.normal(),ng=h.plane();
            if(dot(n,d)>0)n=-n;
            if(dot(ng,d)>0)ng=-ng;
            if(pass==0)depth=t;
            if(h.proto->motion)reactive=max(reactive,.231f);
            if(h.instance>=stage.refs.size())reactive=.858f;
            if(m.kind==Pond&&ng.z>.4f){
                V normal=wave(p,t,p.x<46.f||p.z<-2.062f);
                if(scans.enabled())normal=patina::capillary(normal,p,t*footprint,sun.lens.time);
                float close=0.f;
                if(photographic&&scope::raining(sun.lens)){
                    close=1.f-smooth((t-8.f)/8.f);
                    normal=unit(mix(V{0,0,1},normal,.42f));
                    normal=scope::rain::ripple(p,normal,sun.lens.time,t*footprint,1.f,&stage);
                }
                if(close>0.f)normal=scope::shore::meniscus(stage,p,d,normal,close,t*footprint);
                if(fountain.active)normal=fountain.disturb(p,normal,sun.lens.time);
                float v=sat(-dot(d,normal));
                V r=reflect(d,normal);
                r.z=max(.014f,r.z);
                float limit=infinity,opacity=0;
                V origin=p+V{0,0,mix(.004f,.00046f,close)};
                V image=reflection(origin,unit(r),.029f,t*footprint,&limit);
                if(fountain.active)
                    image=fountain.integrate(origin,unit(r),limit,image,opacity,rand01(seed+10913u));
                float fresnel=photographic?.048f+.921f*power5(1-v):.104f+.863f*power5(1-v);
                if(scans.enabled())fresnel=patina::water(v);
                float spec=sq(max(0.f,dot(r,sun.sun)));
                V back=V{.014f,.053f,.051f}*(.636f+.493f*noise(.083f*p.x,.049f*p.y));
                back=back*(sun.dome*2.24f+white*.183f);
                if(photographic)back=back*V{1.18f,.911f,.92f};
                if(scans.enabled()){
                    float cloud=noise(.91f*p.x+sun.lens.time*.091f,.742f*p.y-sun.lens.time*.046f);
                    back=back*mix(V{.697f,.794f,.929f},V{1.211f,1.18f,.983f},cloud);
                }
                V shine=sun.solar;
                if(close>0.f){
                    // The cover above the water darkens the diffuse return
                    // and interrupts the specular streak. Do not cast this
                    // short shadow over the remote shoreline.
                    float shade=scope::shore::shelter(stage,p,key,limit);
                    shine*=mix(1.f,shade,close);
                    back*=mix(1.f,.729f+.271f*shade,close);
                    back=scope::shore::below(stage,p,d,normal,back,close);
                }
                V colour=mix(back,image*V{.867f,.954f,.98f},fresnel)+shine*(powf(spec,638.f)*2.621f);
                if(photographic){
                    float spark=7.44f*powf(spec,3783.f)*scope::cover(sun,p);
                    colour+=shine*spark;
                }
                return {accumulated+uptake*sun.mist(colour,p,d,t),depth,.481f};
            }
            if(m.kind==Sheet&&pass<12){
                float residue=0.f,blur=.056f;
                if(scans.enabled()&&!panes){
                    patina::Glazing window(h,p,n,t*footprint);
                    n=window.normal;residue=window.residue;blur=window.rough;
                }
                float fresnel=power5(1.f-sat(-dot(d,n)));
                if(!panes){
                    V reflected=reflect(d,n);
                    float strength=m.transmission>.88f?.065f:.184f;
                    V reflectionColour=reflection(p+ng*.003f,reflected,blur,footprint*t);
                    float r=strength+(.751f-strength)*fresnel;
                    if(scans.enabled()){
                        float clear=m.transmission>.88f?.053f:.117f;
                        r=patina::fresnel(-dot(n,d),clear)*.95f;
                        reflectionColour=reflectionColour*V{.91f,.984f,1.018f};
                        float loss=.038f*residue;
                        accumulated+=uptake*sun.dome*loss;
                        uptake*=1.f-loss;
                    }
                    accumulated+=uptake*reflectionColour*r;
                    uptake*=1-r;
                }
                if(panes%2==0){
                    float a=std::sqrt(m.transmission);
                    accumulated+=uptake*m.albedo*sun.dome*((1.f-a)*.753f);
                    V absorption={.979f,.99f,.997f};
                    if(scans.enabled()){
                        float opticalPath=1.f/sqrtf(.563f+.437f*sq(dot(n,d)));
                        V tint={.962f,.994f,.989f};
                        absorption=white+(tint-white)*opticalPath;
                    }
                    uptake=uptake*absorption*a;
                }
                ++panes;reactive=max(reactive,.153f);
                continue;
            }
            if(photographic&&scope::bead(h)){
                V dew=scope::dew(*this,h,p,d,n,key,t*footprint,seed);
                return {accumulated+uptake*sun.mist(dew,p,d,t),depth,.392f,n*.57f};
            }
            V c=evaluate(h,m,p,d,n,ng,t,key,seed);
            V weight=ng;
            if(m.kind==Leaf)weight*=.35f;
            else if(panes)weight*=.128f;
            else if(m.emission>0.f)weight={};
            return {accumulated+uptake*sun.mist(c,p,d,t),depth,reactive,weight};
        }
        return {accumulated,depth,reactive};
    }
};
