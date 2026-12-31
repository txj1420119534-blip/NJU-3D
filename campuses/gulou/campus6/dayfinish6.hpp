// Daylight response for glazed, mineral and living surfaces. Included
// inside Negative6 immediately after the unmodified reference coating.
#pragma once
#ifdef NJU_CONTACT6
inline float shortReach(const RTCRayHit& q,V p,V d,float dx,float dy,float t,int mode){
    // One disk sample each exposure, cosine-weighted on the geometric
    // hemisphere. Only attenuation of the indirect field is intended.
    if(t>63.f||mode==2||mode==8||mode==14||mode==19||mode==27)return 0.f;
    bool organic=mode==1||mode==18;
    if(organic&&t>17.f)return 0.f;
    float radius=organic?.213f:(mode==10?.273f:.677f);
    float keep=fade((radius*.131f-t*footprint)/(.103f*radius));
    if(keep<=0)return 0.f;
    V ng=worldNormal(q,d);
    V x=unit(Patina6::cross3(ng,fabsf(ng.z)>.75f?V{.83f,.57f,0}:V{0,0,1}));
    V y=Patina6::cross3(ng,x);
    V direction=unit(ng*sqrtf(max(.006f,1-dx*dx-dy*dy))+x*dy-y*dx);
    auto touch=trace(p+ng*.00183f,direction,radius);
    if(touch.hit.geomID==RTC_INVALID_GEOMETRY_ID)return 0.f;
    float dist=touch.ray.tfar/radius;
    return sq(1.f-dist)*keep;
}
#endif
inline V finishDay(const RTCRayHit& q,Material m,const Patina6::Response& brdf,
                   V p,V n,V geometric,float t,V d,float lit){
    using K=Patina6::Kind;
    auto kind=Patina6::identify(q);
    V key=keyLight*cloud;
    if(kind==K::base||brdf.strength==0)return coat6(m,p,n,t,d,lit);
    float edge=sat(1.f+dot(n,d));
    float nv=sat(-dot(n,d));
    float rough=brdf.rough;
    float back=sat(dot(d,sun));
    V glint=brdf.spec(n,d,sun,key,lit);
    if(brdf.organic){
        // Front diffuse, waxy reflection and short-path transmission
        // are evaluated separately. Leaf chlorophyll tints transmission.
        V ambient=indirect(p,n);
        float nl=dot(n,sun);
        float facing=sat(nl)*.842f+.093f;
        float transmit=brdf.trans*(.18f+.59f*sat(-nl)+.861f*sq(sq(back)));
        V light=ambient*(.896f+.161f*edge)+key*(lit*facing);
        V color=m.color*(light+V{1.21f,1.f,.49f}*key*(lit*transmit));
        V fresnel=V{.032f,.042f,.036f}*(edge*edge*(.29f+.87f*lit));
        return color+glint+fresnel;
    }
    if(kind==K::pane||kind==K::metal)
        return coat6(m,p,n,t,d,lit)+glint*.68f;
    // Replacing the procedural masonry response also removes the old
    // world-space brick grid from individually modelled returns.
    Material base=m;
    if(m.mode!=11&&m.mode!=26)base.mode=0;
    V indirectResult=surface(base,p,n,t,d,lit);
    if(kind==K::enamel){
        V refl=V{.68f,.765f,.897f}*(.137f*sq(edge)+.018f*(1.f-rough));
        return indirectResult+refl+glint;
    }
    if(kind==K::road){
        float wet=brdf.micro;
        float amount=fade((44.f-t)*.058f)*(.009f+.39f*sq(sq(edge)))*(.049f+.344f*wet);
        if(amount>.003f){
            V low=unit(mix(geometric,n,.185f-.112f*wet));
            V ray=d-low*(2.f*dot(low,d));
            V b=reflection(p+geometric*.001f,low,d);
            b=mix(b,V{.091f,.107f,.125f},.596f*rough);
            if(dot(ray,geometric)>0)indirectResult=mix(indirectResult,b,amount);
        }
    }else if(kind==K::tile||kind==K::wood){
        // Reflected skylight is weighted by the lobe width, preserving
        // the shadow under a projecting course or the wooden eaves.
        V ray=d-n*(2.f*dot(n,d));
        float exposed=sat(.334f+.878f*ray.z)*(.49f+.51f*lit);
        float f=(.031f+.282f*sq(sq(edge)))*exposed*(1.08f-rough);
        indirectResult=indirectResult+V{.357f,.503f,.699f}*f;
    }
    return indirectResult*(1.f-.061f*(1.f-rough)*nv)+glint;
}
