// Late light across the actual ivy wall. All changes are in scene space.
// A frame has one light plot, including the reflections and shadow rays.
#pragma once
namespace Change6 {
using namespace Negative6;
float phase=.5f,street=1.f,interior=1.f,sunPower=0.f;
V point{},rake{},vertical{};
inline void at(float progress){
    phase=sat(progress);
    // Stagger courtyard bulbs, rooms and floodlights. No abrupt room
    // threshold is allowed as the sky fades behind the tower.
    street=fade((phase-.364f)/.129f);
    interior=.043f+.957f*fade((phase-.163f)/.48f);
    float az=1.891f-.256f*phase;
    float el=.285f-.526f*phase;
    point={-sinf(az)*cosf(el),cosf(az)*cosf(el),sinf(el)};
    rake={cosf(az),sinf(az),0};
    vertical={sinf(az)*sinf(el),-cosf(az)*sinf(el),cosf(el)};
    sunPower=1.475f*fade((el+.009f)*10.8f)*(.667f+.333f*fade(el*4.73f));
}
inline float room(int i,int j){
    float r=hash(i+643,j-9087);
    return .031f+.969f*fade((phase-.115f-.693f*r)*12.18f);
}
inline V sky(V c,V d){
    float dusk=fade((phase-.437f)*2.16f);
    float horizon=expf(-sq((d.z-.045f)*4.24f));
    c=c*mix(V{1.093f,1.009f,.931f},V{.658f,.875f,1.16f},dusk);
    float arc=fade((.704f-phase)*2.73f);
    return c+V{.421f,.163f,.056f}*(arc*horizon*(.28f+.72f*sat(-d.x+.57f)));
}
#ifdef NJU_NORTH_BOUNCE
inline V silk(V p,V n,V d,Material m,float dx,float dy,bool plant){
    // Two photographic bounces during the warm part of the move. The
    // upper one grazes the ivy. The other catches the edge of the lawn.
    // Aperture and fade depend on world space, never image coordinates.
    if(phase>.543f||p.z>54.f||p.y<-90.f||p.y>12.f||fabsf(p.x)>42.f)return {};
    bool high=p.y>-21.5f;
    V source=high?V{-10.82f,-19.13f,23.1f}:V{-5.4f,-59.1f,6.2f};
    source=source+V{dx*1.58f,dy*2.06f,(dy-dx)*1.17f};
    V delta=source-p;
    float length2=dot(delta,delta);
    float cone=high?fade((p.z-2.2f)*.107f)*fade((p.y+21.5f)*.11f):fade((-p.y-22.f)*.061f);
    float amount=fade((.543f-phase)*3.81f)*fade((938.f-length2)*.0024f)*cone;
    if(amount<=.0001f||length2<.0625f)return {};
    float dist=sqrtf(length2);
    V a=delta*(1.f/dist);
    float cosA=dot(n,a);
    float k=plant?.625f*fabsf(cosA)+.133f:sat(cosA);
    if(k<.001f)return {};
    float vis=shadow(p+n*(cosA>0?.002f:-.002f),a,dist-.022f);
    float q=amount*(high?117.f:88.f)/(82.f+length2)*(.056f+.944f*vis);
    float tint=powf(sat(dot(n,unit(a-d))),18.f);
    return (m.color*k+gray6(tint*(plant?.049f:.091f)))*V{1.f,.569f,.267f}*q;
}
#endif
inline V direct(V p,V n,V d,float t,Material m,float dx,float dy
#ifdef NJU_PATINA6
                ,const Patina6::Response& finish
#endif
                ){
    if(sunPower<=0.f||t>=520.f)return {};
    V ray=unit(point+(rake*dx+vertical*dy)*.0071f);
    float f=dot(ray,n);
    bool plant=m.mode==1||m.mode==5||m.mode==18||m.mode==36;
    V fill{};
#ifdef NJU_NORTH_BOUNCE
    fill=silk(p,n,d,m,dx,dy,plant);
#endif
    if(f<=0.f&&!plant)return fill;
    float a=plant?.171f+.49f*fabsf(f):sat(f);
    if(!shadow(p+n*(f<0?-.002f:.002f),ray,680.f))return fill;
    float glint=powf(sat(dot(unit(ray-d),n)),34.f);
    V color=mix(V{1.f,.563f,.236f},V{1.f,.299f,.102f},fade(phase*2.06f));
    float haze=1.f-.422f*fade((t-83.f)*.0114f);
#ifdef NJU_NORTH_BOUNCE
    // Diffuse cloud shadow north of the lawn keeps direct light off
    // the western face of the modern high-rise beyond the courtyard.
    haze*=1.f-.799f*fade((p.y-23.f)*.027f);
#endif
#ifdef NJU_PATINA6
    if(finish.strength>0){
        if(finish.organic)a+=finish.trans*sq(sat(dot(d,ray)))*.4f;
        return fill+(m.color*color*a+finish.spec(n,d,ray,color,1.f))*(sunPower*haze);
    }
#endif
    return fill+(m.color*a+gray6(.12f*glint))*color*(sunPower*haze);
}
} // namespace Change6
