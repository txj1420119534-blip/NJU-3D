// Close-range paint and bush-hammered stone. The underlying tablet, bevels
// and hand lettering retain their survey coordinates and actual relief.
#pragma once
#include "sun.hpp"

namespace scope {
// SOUTH in campus/ground.py. The stone datum is tilted away from the
// avenue, and the whole wall is rotated 9.88 degrees in survey space.
constexpr float tx=.98516928f,ty=.17158522f;
inline V tabletNormal(){return unit(V{ty,-tx,.26115f});}
inline V tabletAxes(V p){
    float east=p.x-71.03f,north=p.y+429.55f,z=p.z+4.43f;
    return {tx*east+ty*north,tx*north-ty*east+1.61397f-.26115f*z,z};
}
inline bool inlay(V p){
    if(p.y< -433.4f||p.y> -427.7f)return false;
    V q=tabletAxes(p);
    float x=q.x/6.52794f;
    return abs(x)<1.71f&&abs(fract(x)-.5f)<.195f&&abs(q.y)<.074f&&q.z>0.f&&q.z<2.41f;
}

// A small mineral fraction collects at the lip and is drawn in short
// filaments below it. It crosses the dimples, following the cut edge
// rather than a projected camera texture.
inline V mineral(V pigment,V p,float width){
    if(width>.053f)return pigment;
    V q=tabletAxes(p);
    float u=q.x,v=q.z,top=2.4066f-v,base=v-.043f;
    float fine=1.f-smooth(158.f*width);
    float wake=noise(6.81f*u-.47f*v,v*3.71f);
    float fineVein=noise(u*69.f+wake,v*8.f+u*.387f);
    float rim=smooth(1.169f-min(top,base)/(.018f+.055f*wake+.072f*fineVein));
    float chip=noise(u*47.f,v*38.f+fineVein);
    float salt=rim*smooth((chip*.64f+fineVein*.36f-.33f)*3.31f);
    float trickle=smooth((.613f*fineVein+.387f*wake-.636f)*5.86f);
    float wash=smooth(1.4f-min(top*1.88f,base)/.26f);
    float mica=noise(u*341.f+v*93.f,v*385.f+chip);
    float core=1.f-smooth(width*18.f);
    V albedo=mix(pigment,pigment*V{.62f,.657f,.692f},wash*trickle*core);
    V speck=mix(V{.892f,.883f,.973f},V{1.164f,1.126f,1.103f},chip);
    albedo=albedo*mix(white,speck,core);
    albedo*=1.f+(.137f*(fineVein-.5f)+.117f*(wake-.5f))*core+.24f*(mica-.5f)*fine;
    return mix(albedo,V{.416f,.403f,.411f},.269f*salt*core);
}

inline V hammer(V ambient,V direct,V pigment,V key,V view,V n,V normal){
    // A little diffuse interreflection inside the divots, using the tablet
    // datum rather than a second jittered geometric normal. Violet-grey
    // granite responds differently to skylight and the warm raking light.
    float rake=sat(dot(normal,key));
    float flat=sat(dot(normal,n));
    float pocket=(1.f-flat)*.47f;
    float response=.92f-.219f*rake;
    V reflected=direct*V{.953f,.974f,1.089f}*response;
    V fill=ambient*V{1.21f,1.313f,1.423f}*(1.0f+.49f*pocket);
    float spec=power5(1.f-sat(-dot(view,n)));
    return pigment*(fill+reflected)+ambient*(.021f+.083f*spec+.065f*pocket);
}

// Sample the reflection of the existing campus with a compact GGX slope
// distribution. The sun is integrated separately. The small clear coat
// has a narrower, untinted highlight than the metallic flakes beneath.
template<class Engine> inline V gilding(const Engine& t,V ambient,V direct,V pigment,
                        V origin,V incident,V n,V ng,float slope,float width,u32 seq,bool cast){
    const V tangent=unit(abs(n.z)<.82f?V{-n.y,n.x,0.f}:V{n.z,0.f,-n.x});
    const V bitangent=cross(n,tangent);
    float r=std::clamp(slope*(inlay(origin)?1.233f:.82f),.143f,.429f);
    float u=rand01(seq+63121u)*.945f,a=tau*rand01(seq+489u);
    float l=r*r*sqrtf(u/(1.f-u));
    V h=unit(n+(tangent*cosf(a)+bitangent*sinf(a))*l);
    V dir=reflect(incident,h);
    V surroundings=dot(dir,ng)>0.f?t.reflection(origin,dir,.079f+r*.35f,width)
                                    :ambient*.34f;
    // Long-tail reflection, broadened beyond the sampled lobe. Use sky
    // irradiance at upward angles and a darker ground bounce underneath.
    V veil=mix(ambient*.64f,t.sun.dome*1.481f,smooth(.5f+.85f*dir.z));
    float grazing=power5(1.f-sat(-dot(n,incident)));
    float flake=smooth((luminance(pigment)-.14f)*1.76f);
    V base=cast?pigment:mix(pigment,V{.997f,.696f,.073f},.379f*flake);
    V f0=mix(base,white,.56f*grazing);
    V film=mix(surroundings,veil,.136f+.37f*r);
    if(inlay(origin)){
        // Gilding inside an incised channel. A large fraction of the
        // returned light comes from the yellow ground beneath fine flakes.
        // The upper lip is turned away from the sky. A smaller dielectric
        // coat survives grazing light without broad white streaks.
        float facing=sat(dot(n,tabletNormal()));
        float open=.41f+.59f*smooth((n.z+.39f)*1.384f);
        V bole=V{.823f,.319f,.038f};
        V ground=mix(bole,mix(pigment,V{.999f,.781f,.067f},.417f),sat(.347f+.69f*facing));
        float varnish=t.highlight(n,incident,.309f);
        float glint=t.highlight(n,incident,.393f);
        V diffuse=ground*(ambient*(.946f*open)+direct*(.48f+.102f*facing));
        V metal=f0*(film*.556f+direct*(.216f*glint/(1.f+.242f*glint)));
        V coat=direct*(.049f*varnish/(1.f+.124f*varnish));
        if(t.sun.lens.washed()&&t.scans.enabled()){
            // Light crosses the amber size twice. Preserve a cool glint
            // from the outer clear layer at grazing angles.
            float path=.939f+.061f*(1.f-facing);
            V stain=V{.163f,.162f,.909f}*path;
            diffuse=diffuse*(white-stain);
            metal=metal*mix(white,V{.628f,.639f,.109f},.976f*open);
        }
        return diffuse+metal*open+coat;
    }
    float sheen=t.highlight(n,incident,r);
    if(cast){
        // Raised metal has broader, lower glints than gold leaf.
        V metal=f0*(film*.84f+direct*(.528f*sheen/(1.f+.048f*sheen)));
        V diffuse=base*(ambient*.726f+direct*.302f);
        return diffuse+metal;
    }
    V metal=f0*(film*.783f+direct*(.638f*sheen));
    V diffuse=base*(ambient*.57f+direct*.272f);
    V coat=direct*(.062f*t.highlight(n,incident,.188f));
    return diffuse+metal+coat;
}
} // namespace scope
