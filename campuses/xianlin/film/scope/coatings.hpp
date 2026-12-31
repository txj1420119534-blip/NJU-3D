// Dispatch solely by palette role, real geometry flags and distance.
#pragma once
#include "lamina.hpp"

namespace patina {
template<bool pigmentOnly,class Surface> inline void finish(const Library& scans,const Ray& h,const Material& m,
                                           V p,V n,float width,bool interior,Surface& s){
    Role type=scans.role(h);
    if(h.ornament())type=Role::Bronze;
    if(h.proto->covers){
        book(scans,h,n,width,s);
    }else if(type==Role::Leaves){
        blade(h,p,n,width,s);
    }else if(type!=Role::Keep&&type!=Role::Lake&&width<.46f){
        V ray={h.raw.ray.dir_x,h.raw.ray.dir_y,h.raw.ray.dir_z};
        float stretch=1.f/max(.137f,abs(dot(ray,n)));
        Panel panel;
        switch(type){
        case Role::Gold:case Role::Bronze:case Role::Brushed:case Role::Louvres:
            if(!h.ornament())panel.find(h,p);
            metal(scans,type,h,p,n,width,panel,s);
            break;
        case Role::Tablet:case Role::Gate:
            gate(scans,type,m,p,n,width,s);
            break;
        case Role::Wood:case Role::Lacquer:
            if(h.proto->bindings)break;
            panel.find(h,p);
            s.grain=panel?panel.st.a:ez;
            wood(scans,type,panel,p,n,width,s);
            break;
        case Role::Stone:case Role::Lime:case Role::Plinth:case Role::Terracotta:
        case Role::Brickwork:case Role::Facade:case Role::Ground:case Role::Terrazzo:case Role::Linoleum:
            panel.find(h,p);
            if(type==Role::Brickwork)s.albedo=m.albedo;
            stone(scans,type,p,n,panel,width,s);
            if(interior){
                // The artwork backing and white-painted interior have
                // no outdoor runoff. Preserve the upstream wall colour.
                if(type==Role::Lime){
                    s.albedo=mix(m.albedo,s.albedo,.168f);
                    s.normal=unit(mix(n,s.normal,.31f));
                    s.rough=mix(m.rough,s.rough,.34f);
                }else if(type==Role::Stone&&!h.proto->paving&&m.texture<0)
                    s.albedo=mix(m.albedo,s.albedo,.562f);
            }
            break;
        case Role::Bitumen:{
            Grain g=scans[Tarmac].sample(p.x,p.y,width,stretch,ray.x,ray.y);
            float close=fade(width,.039f);
            V tone=g.dye(.879f);
            s.normal=deflect(n,s.normal,V{g.x,g.y,0.f}*(.537f*close));
            s.rough+=close*(g.rough-.181f*g.pore);
            s.albedo=s.albedo*mix(white,tone*(1.f+.34f*g.cavity),close);
            break;
        }
        case Role::Pane:case Role::Glass:{
            // Reflection and diffuse bounce read albedo only.
            if constexpr(pigmentOnly)break;
            Glazing window(h,p,n,width);
            s.normal=window.normal;
            s.rough=window.rough;
            s.oxide=window.residue;
            break;
        }
        case Role::Hide:case Role::Covers:case Role::Paper:case Role::Fabric:
            if(!h.proto->bindings)fibre(scans,type,p,n,width,s);
            break;
        default:break;
        }
    }
    if constexpr(!pigmentOnly)s.rough=std::clamp(s.rough,.012f,.967f);
    s.albedo=clamp(s.albedo,0.f,.99f);
}

inline float wetRoad(float amount,V p,float width){
    float bank=noise(.77f*p.x,.854f*p.y);
    float frost=noise(6.81f*p.x+bank,7.65f*p.y);
    float beads=noise(121.51f*p.x,119.74f*p.y);
    float pool=smooth(.093f+1.73f*amount-.36f*(1.f-bank));
    float pits=frost*.307f+bank*.532f+.161f*mix(.5f,beads,fade(width,.012f));
    return sat(pool*(.483f+.647f*pits)+.276f*amount+.082f*(pits-.52f));
}
inline V finishGlass(V base,V diffuse,V direct,V image,V ambient,float fresnel,
                      float residue,float rough,float sun){
    V fog=ambient*V{.817f,.776f,.692f};
    V glass=diffuse*.414f+base*.068f;
    float reflection=(.238f+.714f*fresnel)*(1.f-.23f*residue);
    V clear=mix(glass,image*V{.81f,.927f,.977f},reflection);
    return mix(clear,fog,.128f*residue)+direct*(sun*(.127f-.38f*rough));
}
} // namespace patina
