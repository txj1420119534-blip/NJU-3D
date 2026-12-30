// East Building, late afternoon. Reflect the real court, including its
// tree shadows, on the outside of the glass. Trace through the glazing
// to the two-colour ink, the thin transfer or to the existing vestibule.
// The two plane-parallel boundaries are treated as one thin optical plate.
#pragma once
namespace Arts6 {
inline float u(V p){
    return .145076215f*(p.x-60.890148f)-.989420474f*(p.y+38.863121f);
}
inline V yard(V p,V n,V d){
    V r=d-n*(2.f*dot(n,d));
    V o=p+n*.00142f;
    auto q=trace(o,r,428.f);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return r.z>0?sky(r):V{.245f,.204f,.174f};
    float t=q.ray.tfar;
    V hit=o+r*t,b=worldNormal(q,r);
    auto m=mat(q);
    float light=dot(b,sun)>0.f?shadow(hit+b*.00143f,sun,153.f):0.f;
    float beam=sat(dot(b,sun))*light;
    V ambient=V{.237f,.267f,.294f}*(.32f+.66f*sat(b.z+.4f));
    V color=m.color*(ambient+V{1.84f,1.614f,1.329f}*beam);
    if(m.mode==8)color=m.color*2.294f;
    if(m.mode==1||m.mode==18)color=color+m.color*.387f;
    return mix(color,V{.423f,.461f,.492f},.214f*fade((t-37.f)*.0056f));
}
inline void path(RTCRayHit& q,V eye,V d,float& offset,float& through,V& reflection){
    V p=eye+d*q.ray.tfar,n=worldNormal(q,d);
    float x=u(p),z=p.z+1.97465444f;
    float twist=.0043f*(noise(4.27f*x,3.29f*z)-.5f)+.0042f*(x>0.f?1.f:-1.f);
    float slope=.0028f*(noise(3.87f*x,2.06f*z)-.5f);
    V v=unit(n+V{.145076f*twist,-.989421f*twist,slope});
    float edge=sat(1+dot(n,d));
    for(int k=0;k<4&&q.hit.geomID!=RTC_INVALID_GEOMETRY_ID&&mat(q).mode==45;k++){
        offset+=q.ray.tfar+.00062f;
        q=trace(eye+d*offset,d,FAR06);
    }
    int mode=q.hit.geomID!=RTC_INVALID_GEOMETRY_ID?mat(q).mode:0;
    bool transfer=mode==46||mode==48||mode==49;
    float f=(transfer?.095f:.303f)+.41f*sq(edge);
    const V dirs[]={{0,0,0},{.00023f,-.00159f,.00062f},{-.00021f,.00148f,.00104f},
                    {-.00006f,.00044f,-.00162f}};
    V view{};
    for(auto delta:dirs)view=view+yard(p,unit(v+delta),d);
    float dirt=noise(x*38.f,z*27.f)*fade((.33f-z)*4.52f);
    reflection=view*V{.972f,1.f,1.019f}*(.25f*f)+V{.027f,.025f,.021f}*dirt;
    through=transfer?.847f:.046f;
}
inline V print(Material m,V p,V n,V d,V c,float t){
    if(m.mode==46){
        float x=u(p),z=p.z+1.97465444f;
        float shift=fade((x+1.f)*.5f);
        float grain=noise(59.f*x+41.f*z,63.f*z-17.f*x);
        V ink=mix(V{.189f,.027f,.038f},V{.044f,.013f,.126f},shift);
        return ink*(.688f+.069f*grain+.067f*(z-1.78f))+c*.073f;
    }
    if(m.mode==48||m.mode==49)return m.color*(m.mode==48?.661f:.81f)+c*.17f;
    if(m.mode==47){
        V r=reflection(p,n,d);
        float rough = noise(42.f*u(p),731.f*p.z);
        return c*.606f+r*(.389f+.045f*rough*fade(1.f-36.f*footprint*t));
    }
    return c;
}
}
