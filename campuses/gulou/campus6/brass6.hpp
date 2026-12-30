// University History Museum (former library), Gulou. Architectural metres.
// brass6.py checks the object identities and this space before shooting.
#pragma once
#include "granite6.hpp"

namespace Door6 {
inline V local(V p){
    p=p-V{39.86753845f,-259.90432739f,-7.82259989f};
    return {.988607585f*p.x+.150515795f*p.y,-.150515795f*p.x+.988607585f*p.y,p.z};
}
inline V brass(Material m,V a,V p,V n,V d,float t,float lit,V c){
    // Low-frequency bow in the face of the pressed sheet. Keep the reflected
    // trees coherent as the camera tracks. Samples distributed along and
    // across the burnishing marks, no use of a screen-space image.
    const V tangent={.988607585f,.150515795f,0};
    float stain=noise(7.32f*a.x,11.f*a.z);
    float soil=noise(25.f*a.x+4.f*a.z,16.3f*a.z-8.7f*a.x);
    float fine=fade(1.37f-153.f*footprint*t);
    float brush=noise(7.f*a.x+1.66f*a.z,791.8f*a.z+stain*2.59f);
    float scars=noise(139.f*a.x-4.15f*a.z,174.f*a.z-19.4f*a.x);
    float x=(noise(a.x*3.88f,7.02f*a.z)-.5f)*.124f+.027f*(soil-.5f);
    float z=(noise(a.z*4.16f,4.7f*a.x)-.5f)*.091f+.008f*(brush-.5f);
    float patina=fade((.54f*soil+.68f*stain+.23f*scars-.895f)*3.75f);
    V smooth=unit(n+tangent*x+V{0,0,z});
    const float dirs[][2]={{0,0},{.08f,-.29f},{-.32f,.18f},{.34f,.29f},
        {-.18f,-.52f},{-.66f,-.15f},{.26f,.6f},{.71f,-.39f},{-.55f,.68f},
        {-.32f,-.79f},{.81f,.45f},{.44f,-.84f}};
    float rough=.033f+.018f*patina;
    V refl{};
    for(auto &v:dirs){
        V h=unit(smooth+tangent*(rough*v[0])+V{0,0,rough*1.61f*v[1]});
        refl=refl+reflection(p,h,d);
    }
    refl=refl*(1.f/12.f);
    float view=sat(dot(smooth,d)+1.f);
    V tint=mix(m.color*V{1.286f,1.517f,1.841f},V{.914f,.855f,.733f},sq(view)*.636f);
    V spec=tint*refl*(.828f-.373f*patina);
    float glint=lit*powf(sat(dot(unit(sun-d),smooth)),233.f);
    spec=spec+V{1,.818f,.43f}*(glint*3.83f);
    float grain=1+fine*(.106f*(scars-.5f)+.125f*(brush-.5f))+.089f*(soil-.5f);
    V metal=c*(.726f-.091f*patina)+spec;
    return metal*grain*V{1-.198f*patina,1-.075f*patina,1+.033f*patina};
}
inline float relief(V p,V n,float scale){
    // Local visibility of the carved mane, paw, snout, pierced bell, and
    // petals in diffuse shade. The bent directions are fixed on the sphere
    // so no rotating tangent seam appears across the nose of the lion.
    const V ring[]={{.348f,0,.938f},{-.431f,.394f,.813f},{.063f,-.724f,.687f},
        {.504f,.656f,.562f},{-.885f,-.157f,.438f},{.802f,-.511f,.312f},
        {-.255f,.949f,.187f},{-.46f,-.886f,.062f},{.938f,.343f,-.062f},
        {-.908f,.374f,-.187f},{.404f,-.859f,-.312f},{.269f,.858f,-.438f},
        {-.716f,-.415f,-.562f},{.709f,-.155f,-.687f},{-.336f,.477f,-.813f},
        {-.041f,-.346f,-.938f}};
    V start=p+n*.00078f;
    float v=0;
    for(V dir:ring){
        V r=unit(n+dir);
        v+=shadow(start,r,scale*(.47f+.93f*sat(dot(n,r))));
    }
    return v*.0625f;
}
inline V carving(Material m,V a,V p,V n,float t,V c){
    using Mason6::solid;
    float wash=solid(7.3f*a.x,5.62f*a.y,4.1f*a.z);
    float grit=solid(32.4f*a.x-6.4f*a.z,41.71f*a.y,38.27f*a.z+3.9f*a.x);
    float u=a.x+.093f*a.y+.018f*wash+.012f*grit;
    float z=a.z+.011f*wash-.009f*grit;
    float fine=fade(1.41f-265.f*footprint*t);
    float sand=solid(163*u,191*a.y,177*z);
    float pore=solid(311*u+22*z,303*a.y,285*z-41*u);
    float stain=fade((wash+.411f*grit-.95f)*4.726f);
    float wet=fade((.675f-a.z+grit*.103f)*4.f);
    float hole=fade((.337f-.61f*sand-.39f*pore)*13.f);
    float line=fade((.107f-fabsf(noise(9.1f*u,5.51f*z+7.77f*a.y)-.534f)) * 10.82f);
    float v=relief(p,n,.126f);
    float sky=sat(dot(n,V{-.423f,.611f,.669f})+.142f*(grit-.5f));
    float fissure=1.f-(1-v)*.754f;
    float texture=1.f+.167f*(grit-.5f)+fine*(.153f*(pore-.43f)+.18f*(sand-.5f)-.229f*hole)
                -.095f*line-.071f*wet;
    // The archive photograph and panorama both show pale, cool stone,
    // including much darker dirt at the base and in the undercut channels.
    V tone={1.057f-.154f*stain,1.132f-.135f*stain,1.352f-.227f*stain};
    V bounce=m.color*V{.183f,.211f,.254f}*(.37f+.91f*sky);
    V sub=c*tone+bounce;
    return sub*(fissure*texture*(.849f+.38f*sky));
}
inline V tide(Material m,V a,V p,V n,float t,float lit,V d,V c){
    float u=a.x,z=a.z;
    float nick=noise(u*30.4f+z*6.823f,z*39.19f);
    float runoff=noise(6.68f*u+.64f*nick,1.854f*z);
    float bark=noise(112.f*u-z*33.f,108.6f*z+28.3f*u);
    float broken=noise(u*13.47f+z*2.f+.74f*bark,15.36f*z+nick);
    float drip=noise(u*92.8f+1.31f*runoff,z*9.07f);
    // Simulated rising damp. Preserve the visible corner joints, and let
    // one mineral deposit run continuously across the old strip boundaries.
    float border=.428f+.289f*runoff+.137f*broken+.1f*nick+.111f*(bark-.39f)+.088f*(drip-.55f);
    float level=border-z;
    float wet=fade((.067f+level)*7.1f);
    float salt=fade((.059f-fabsf(level+.075f))*21.f);
    V dry={.523f,.493f,.449f},soak={.179f,.165f,.143f};
    m.color=mix(dry,soak,wet)*(.909f+.183f*nick+.182f*(bark-.51f)+.136f*salt);
    m.mode=24;
    V wall=publicSurface(m,p,n,t,d,lit);
    return mix(c,wall,fade((1.297f-z)*3.62f));
}
inline V finish(unsigned id,Material m,V p,V n,float t,V d,float lit,V c){
    if(m.mode==31)return brass(m,local(p),p,n,d,t,lit,c);
    if(t>24.f)return c;
    if(id>=2461&&id<=2464)return carving(m,local(p),p,n,t,c);
    if(m.mode==33||m.mode==32||id==2426){
        V a=local(p);
        if(m.mode==32||(id==2426&&m.mode==2&&fabsf(a.x)<1.04f)){
            // Glazed dark leaves. The old blue borrowed-window material
            // was far too saturated in the shaded inner frame.
            V colour=reflection(p,n,d)*V{.154f,.159f,.134f};
            float angle=sat(dot(n,d)+1);
            return V{.019f,.016f,.012f}+colour*(.63f+1.17f*sq(angle));
        }
        if(m.mode==33||(id==2426&&m.mode==0&&fabsf(a.x)<1.075f&&a.z>.556f&&
                   a.z<3.889f&&a.y>10.76f&&a.y<11.787f&&m.color.x<.083f)){
            float x=a.x+.68f*a.y;
            float grain=noise(28.f*x,4.f*a.z);
            float run=noise(137.f*x+3.17f*grain,10.53f*a.z);
            float scar=noise(68.f*x+7.311f*a.z,110.5f*a.z);
            float loss=noise(12.41f*x-.9f*a.z,16.43f*a.z);
            float worn=fade((.97f-a.z)*2.44f)*fade((.46f*run+.61f*scar+.65f*loss-1.221f)*7.41f);
            V oak=(m.mode==33?c:mix(c,V{.054f,.019f,.011f},.67f));
            float angle=sat(dot(n,d)+1.f);
            float k=(.026f+.095f*sq(angle))*(.583f+.838f*grain);
            V glint=reflection(p,n,d)*V{.719f,.636f,.524f}*k;
            V leaf=oak*(1.f+.173f*(grain-.5f)+.177f*(run-.5f))+glint;
            return mix(leaf,V{.222f,.149f,.085f},worn*.593f);
        }
    }
    if(p.x>35.f&&p.x<43.f&&p.y>-249.2f&&p.y<-245.9f&&p.z<-6.22f){
        V a=local(p);
        if(a.z>=.311f&&a.z<1.288f&&fabsf(a.x)>1.08f&&fabsf(a.x)<2.751f&&
            a.y>11.316f&&a.y<11.402f&&(m.mode==24||id==2460||id==2459||id==2426))
            return tide(m,a,p,n,t,lit,d,c);
        if(fabsf(a.z-.296f)<.026f&&fabsf(a.y-12.147f)<.714f&&fabsf(fabsf(a.x)-2.235f)<.655f)
            return c*(.361f+.639f*relief(p,n,.344f));
    }
    return c;
}
}
