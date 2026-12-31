// Rest-space finishes for the articulated road shot. This function takes
// only a barycentric hit and the mesh in the joint's original coordinates.
#pragma once
namespace Negative6 {
struct Tailoring {
    float warp=0, weft=0, nap=0, rub=0, dirt=0;
    bool textile=false,metal=false,painted=false,helmet=false;
    Patina6::Response brdf;

    Tailoring(const Riding6::Pass& rider,const RTCHit& h,Material& m,float t){
        const auto& file=rider.file;
        auto tri=file.index[h.primID];
        u32 joint=file.bone[tri.a];
        V p=file.shape[tri.a]*(1-h.u-h.v)+file.shape[tri.b]*h.u+file.shape[tri.c]*h.v;
        float y=luma6(m.color),w=t*footprint;
        float fine=1-Patina6::smooth(.0006f,.0033f,w);
        float close=1-Patina6::smooth(.0021f,.012f,w);
        float x=p.x+p.y*.744f,b=p.z+p.y*.47f-p.x*.38f;
        float cut=noise(x*45.3f,b*16.7f);
        float salt=noise(x*219.1f+17*b,b*237.4f);
        float chip=noise(x*309.1f-21*b,b*157.4f);
        float spot=fade((salt+.27f*chip-.93f)*10)*fine;
        float wave=.6f*noise(p.x*17+p.z*6,p.y*23+p.z*6)+.4f*cut;
        if(joint<6||joint>20){
            painted=joint==0&&max(m.color.x,m.color.z)>m.color.y*1.24f;
            metal=!painted&&(y>.117f||joint>=21);
            rub=!painted&&!metal;
            if(rub){
                float dust=fade((.367f*cut+.64f*salt+.17f*chip-.647f)*9.f)*close;
                m.color=m.color*(.796f+.264f*wave+.18f*salt)+
                    V{.087f,.066f,.044f}*(dust*.26f+spot*.38f);
                brdf.rough=.747f+.127f*(salt-.55f);
                brdf.strength=.59f;
            }else if(metal){
                float scratch=fade((noise(x*81.1f+39*b,b*823.7f)-.752f)*7)*fine;
                float oil=joint>=21?.69f:.097f;
                m.color=m.color*(.939f+.215f*(cut-.42f)+.162f*scratch-.23f*oil);
                brdf.rough=.249f+.165f*cut+.114f*scratch;
                brdf.f0=.38f;
                brdf.strength=.72f;
            }else{
                m.color=m.color*(.972f+.117f*(wave-.47f)+.092f*salt*fine);
                m.color=mix(m.color,V{.209f,.214f,.186f},spot*.26f);
                brdf.rough=.265f+.142f*wave;
                brdf.strength=1.33f;
            }
            return;
        }
        if(joint==8||joint==14||joint==20){
            helmet=joint==8&&y>.493f;
            brdf.rough=helmet?.335f:.592f;
            brdf.strength=helmet?1.23f:.336f;
            return;
        }
        textile=true;
        float coarse=noise(x*24.8f-2.11f*b,b*29.72f);
        float seam=.93f*wave+.22f*coarse;
        float twist=noise(17*x,29*b)*2.28f;
        // Cut twill at oblique angles to the two primary axes. The
        // finest warp should disappear at less than two samples/period.
        float near=1-Patina6::smooth(.00029f,.00109f,w);
        warp=sinf((x*2672.f+b*1496.f)+twist);
        weft=sinf((b*2325.f-x*1475.f)+.77f*twist);
        nap=.397f*(salt+chip-1.f)*fine+
             .122f*(warp*weft+.387f*weft)*near+.214f*(seam-.52f);
        dirt=joint==13||joint==19?fade((.43f*wave+.63f*salt-.57f)*6)*close:0.f;
        m.color=m.color*(.956f+nap-.23f*dirt);
        brdf.rough=.839f-.087f*cut;
        brdf.strength=.49f;
    }
    V exposed(V n,V d,Material m,V input,float lit,const Lens& lens)const{
        V c=input+brdf.spec(n,d,sun,keyLight*cloud,lit);
        float graze=sq(sat(1.f+dot(n,d)));
        if(textile){
            float fibre=(.014f+.136f*graze)*(.92f+.85f*nap);
            float rim=.11f+.76f*lit+.31f*sat(dot(lens.right,n));
            c=c+(m.color+V{.44f,.389f,.331f})*(rim*fibre);
        }
        if(helmet||metal||painted){
            // Small sky/ground split in the curved rim and lacquer.
            V ray=d-n*(2.f*dot(n,d));
            V sky=mix(V{.043f,.037f,.031f},V{.528f,.636f,.753f},
                      fade((ray.z+.16f)*3.18f));
            float fresnel=metal?.139f+.18f*graze:.023f+.154f*graze;
            c=mix(c,sky*(.38f+.62f*lit),fresnel);
        }
        return c;
    }
};
}
