// Thin tissue: the colour of reflected skylight and the colour of light
// through a blade need different lobes. All variation follows the real UVs
// or the rest mesh through wind, depth of field and shutter integration.
#pragma once
#include "optics.hpp"

namespace patina {
template<class Surface> inline void blade(const Ray& h,V anchor,V n,float width,Surface& s){
    if(h.proto->petalUV){
        UV uv=h.texcoord();
        if(uv.u< -2.5f&&uv.u> -5.f){
            float radius=sat(-uv.u-3.f),angle=uv.v;
            float fine=fade(width,.0028f),field=fade(width,.032f);
            float side=angle-roundf(angle),dist=abs(side);
            float pitch=max(.015f,.077f*radius);
            float seed=rand01(h.instance*637u+127u);
            float tissue=noise(angle*3.71f+seed,radius*6.36f);
            float freckle=noise(angle*18.83f,radius*37.4f);
            float main=band(dist*pitch,.00046f+.00094f*sq(1.f-radius),width);
            float arc=radius*19.74f-dist*(3.47f+1.41f*radius)+.47f*tissue;
            float fork=band(abs(arc-roundf(arc))*.011f,.000237f,width)*field;
            // Reticulate capillaries join the secondaries without a bright
            // regular net. The mask is shared by reflected and transmitted light.
            float cell=angle*17.41f+arc*.48f+.67f*freckle;
            float net=band(abs(cell-roundf(cell))*.0056f,.000104f,width)*fine;
            float wax=smooth((tissue-.41f)*2.89f);
            float meal=.5f*noise(angle*9.1f+2.2f*seed,radius*11.8f)+.5f*freckle;
            float margin=smooth((radius-.86f)*7.6f);
            float mottled=smooth((.39f*freckle+.61f*tissue-.661f)*5.46f);
            float thin=smooth((radius-.991f)*119.f);
            float bloom=.173f+.351f*tissue+.144f*freckle;
            V pad=s.albedo*mix(V{.546f,.804f,1.318f},V{.849f,.989f,1.119f},tissue);
            pad=mix(pad,V{.079f,.174f,.092f},.279f+.19f*(1.f-radius));
            pad=pad*(.814f+.257f*tissue+.221f*fine*(freckle-.5f));
            pad=pad*mix(V{.94f,.983f,1.178f},V{1.117f,1.168f,.872f},meal);
            pad=mix(pad,V{.246f,.347f,.103f},main*.468f+fork*.412f+net*.19f);
            pad+=V{.012f,.023f,.027f}*(wax*(.16f+.84f*radius));
            pad=mix(pad,V{.394f,.286f,.073f},field*(.52f*mottled*margin+.169f*thin));
            s.albedo=mix(s.albedo*V{.797f,.886f,1.211f},pad,field);
            // Use the UV gradient on the actual triangle for the rib slopes.
            const auto& face=h.proto->tri[h.raw.hit.primID];
            const auto* u=h.proto->uv.data()+3*h.raw.hit.primID;
            auto rest=h.proto->rest;
            V a=rest[face.b]-rest[face.a],b=rest[face.c]-rest[face.a];
            float hand=(u[1].u-u[0].u)*(u[2].v-u[0].v)-(u[2].u-u[0].u)*(u[1].v-u[0].v);
            V tangent=delta(h.ref->mat,(a*(u[0].u-u[2].u)+b*(u[1].u-u[0].u))*(hand<0?-1.f:1.f));
            float ridge=(side>0?1.f:-1.f)*main*(1.f-main)*.617f;
            s.normal=deflect(n,s.normal,unit(tangent)*(field*ridge+.052f*(freckle-.5f)*fine));
            s.rough=.351f+.26f*bloom+.132f*margin*mottled-.116f*main-.092f*wax;
            s.ribs=sat(main+fork*.844f+net*.23f);
        }else if(uv.u>=-.001f){
            float u=sat(uv.u),v=uv.v;
            float hair=fade(width,.00088f),field=fade(width,.012f);
            float seed=rand01(h.instance*17231u+871u);
            float stripe=v*(.674f+.234f*sinf(2.19f*u))+.06f*noise(v*10.f,u*3.51f);
            float capillary=noise(stripe*166.7f+seed,u*4.26f);
            float blush=smooth((u-.769f)*4.73f);
            float rim=smooth((abs(v)-.71f)*3.86f);
            float blushLine=.53f*noise(19.71f*stripe,u*3.17f)+.47f*capillary;
            float mid=fade(width,.0046f);
            float vein=noise(29.61f*stripe+seed,2.61f*u);
            float pigment=mid*smooth((.69f*vein+.31f*capillary-.538f)*6.2f);
            float ink=mid*smooth((.611f*capillary+.389f*vein-.577f)*6.72f);
            float petal=smooth((u-.239f)*1.67f);
            float dye=sat(field*(.238f*blush+.13f*rim+.079f*hair*blushLine*blush)
                          +(.173f*pigment+.111f*ink)*petal);
            V base=mix(s.albedo,V{.768f,.069f,.228f},dye);
            base*=.956f+.088f*blushLine;
            s.albedo=base*mix(V{1.f,.962f,.889f},white,petal);
            V along=tangent(n,ez);
            float wrinkles=mid*.079f*(vein-.5f)+.074f*(capillary-.5f)*hair;
            s.normal=deflect(n,s.normal,cross(n,along)*wrinkles);
            s.ribs=pigment*.61f+ink*.39f;
            s.rough=.452f+.174f*blushLine+.09f*ink;
        }
    }else{
        float young=rand01(h.instance*373u+741u);
        float chlorophyll=noise(anchor.x*.96f+.41f*anchor.y,anchor.z*1.383f);
        float hue=.56f*chlorophyll+.44f*young;
        bool green=s.albedo.y>s.albedo.x*.953f&&s.albedo.z<s.albedo.y;
        if(green){
            V shade=mix(V{.632f,.735f,.83f},V{1.013f,1.024f,1.173f},hue);
            s.albedo=s.albedo*shade;
            s.rough=.427f+.143f*chlorophyll;
        }
    }
}
template<class Surface> inline V scatter(const Ray& h,const Surface& s,V ambient,V direct,
                                         V key,V d,float width,bool rain){
    V n=s.normal;
    bool sheet=h.proto->petalUV;
    UV uv=sheet?h.texcoord():UV{-2.f,0.f};
    bool pad=sheet&&uv.u< -2.5f&&uv.u> -5.f;
    bool flower=sheet&&uv.u>=-1.001f;
    float mu=sat(-dot(n,d)),slope=dot(n,key),back=sat(-slope);
    float forward=sq(sat(dot(key,d)));
    float edge=sq(1.f-mu);
    V octant=mix(white,V{1.18f,1.087f,.728f},back);
    V tint=pad?V{.869f,.965f,.901f}:V{.963f,1.015f,.914f};
    V base=s.albedo;
    float volume=pad?1.182f:.749f;
    if(flower){
        float tip=smooth((uv.u-.62f)*2.64f);
        float strength=.29f+.711f*tip;
        octant=mix(white,V{1.218f,.986f,1.093f},strength*back);
        tint=V{.993f,.963f,1.f};
        volume=1.51f;
        base+=V{.018f,.011f,.01f}*(.59f+.41f*tip);
    }
    V diffuse=base*(ambient*(flower?1.037f:.969f)+direct*tint*.983f);
    V through=base*octant;
    if(pad)through=through*V{1.068f,1.121f,.812f}*(1.f-.34f*s.ribs);
    if(flower)through=through*V{1.171f,.94f,1.028f}*(1.f-.26f*s.ribs);
    V transmitted=direct*through*(back*(.127f+volume*forward));
    // Small wax highlight and a broad, soft shoulder. The shaded underside
    // can return a little blue skylight even when the leaf is backlit.
    float lobe=powf(sat(dot(n,unit(key-d))),pad?52.f:flower?11.f:31.f);
    float rough=rain?.219f:s.rough;
    float wet=rain?.157f:pad?.095f:flower?.043f:.066f;
    float sheen=wet*(.73f+1.31f*(1.f-rough))*lobe;
    float veil=pad?.084f:flower?.051f:.021f;
    V frost=ambient*V{.86f,1.f,1.132f}*(veil*(.131f+.83f*edge));
    V sparkle=direct*(sheen+wet*edge*.099f)*sat(1.f+1.63f*slope);
    if(pad&&fade(width,.024f)>.02f){
        float dotKey=dot(key,n);
        sparkle+=direct*(.014f*max(.0f,dotKey)*Polish(n,ex,rough,.213f).direct(-d,key));
    }
    return diffuse+transmitted+frost+sparkle;
}

// Angle-dependent Fresnel reflectance for the air/water interface.
inline float water(float nv){
    constexpr float eta=1.333f;
    float c=sqrtf(1.f-(1.f-nv*nv)/(eta*eta));
    float s=(nv-eta*c)/(nv+eta*c),p=(eta*nv-c)/(eta*nv+c);
    return .5f*(s*s+p*p);
}
inline V capillary(V normal,V p,float width,float time){
    float w=fade(width,.038f);
    if(w<=0.f)return normal;
    float phase=.94f*noise(1.4f*p.x-.242f*time,1.17f*p.y);
    // Small gravity/capillary waves, omega^2 = gk + (sigma/rho) k^3.
    float x=.801f*p.x+.599f*p.y,y=-.599f*p.x+.801f*p.y;
    float ripple=.012f*cosf(149.f*x+4.33f*phase-41.23f*time);
    float fine=.0057f*cosf(272.f*y+2.6f*phase-64.34f*time)*fade(width,.021f);
    V d{.801f*ripple-.599f*fine,.599f*ripple+.801f*fine,0};
    return unit(normal+d*((.372f+.84f*phase)*w));
}
} // namespace patina
