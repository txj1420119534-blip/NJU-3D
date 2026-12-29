// Close-range paint and bush-hammered stone. The underlying tablet, bevels
// and hand lettering retain their survey coordinates and actual relief.
#pragma once
#include "sun.hpp"

namespace scope {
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
                        V origin,V incident,V n,V ng,float slope,float width,u32 seq){
    const V tangent=unit(abs(n.z)<.82f?V{-n.y,n.x,0.f}:V{n.z,0.f,-n.x});
    const V bitangent=cross(n,tangent);
    float r=std::clamp(slope*.82f,.143f,.429f);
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
    V base=mix(pigment,V{.997f,.696f,.073f},.379f*flake);
    V f0=mix(base,white,.56f*grazing);
    V film=mix(surroundings,veil,.136f+.37f*r);
    float sheen=t.highlight(n,incident,r);
    V metal=f0*(film*.783f+direct*(.638f*sheen));
    V diffuse=base*(ambient*.57f+direct*.272f);
    V coat=direct*(.062f*t.highlight(n,incident,.188f));
    return diffuse+metal+coat;
}
} // namespace scope
