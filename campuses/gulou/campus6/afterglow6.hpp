// North garden cinematography. Sky light and a warm bounce behind
// the figures. The six globes are read from the campus lighting plot.
#pragma once
namespace LateGarden{
using namespace Negative6;
std::vector<Fixture> globes;
struct Ribbon{V p,axis;float w,h;int nx=0,ny=0;};
std::vector<Ribbon> offices;
u32 towerId;
inline void install(const char* path){
    std::ifstream data(path);
    unsigned rows;
    if(!(data>>towerId>>rows)||!rows)throw std::runtime_error("Glass table");
    const auto& mesh=meshes.at(refs.at(towerId).mesh);
    offices.resize(mesh.slots.size());
    for(unsigned j=0;j<rows;j++){
        Ribbon r{};
        unsigned a,b;
        if(!(data>>a>>b>>r.p.x>>r.p.y>>r.p.z>>r.axis.x>>r.axis.y>>r.w>>r.h>>r.nx>>r.ny)
           ||a==b||r.w<=0||r.h<=0||r.nx<1||r.ny<1||fabsf(dot(r.axis,r.axis)-1.f)>.0001f)
            throw std::runtime_error("Glass dimensions");
        for(unsigned k:{a,b}){
            if(offices.at(k).nx||palette.at(mesh.slots.at(k)).mode!=2)
                throw std::runtime_error("Glass surface");
            offices[k]=r;
        }
    }
    std::string extra;
    if(data>>extra)throw std::runtime_error("Glass trailer");
    fprintf(stderr,"Measured %u glazing rectangles on the north horizon\n",rows);
}
inline V office(u32 tri,V p,V n,V d){
    const Ribbon& r=offices[tri];
    if(!r.nx||fabsf(n.z)>.28f||r.p.z>86.f)return {}; // mechanical penthouses
    // Independent per-room decisions. Curtain walls run over two
    // spandrel bands per office. At the front the glass is a strip
    // with three groups of physical glazing bars per level.
    V v=p-r.p;
    float x=(.5f+dot(v,r.axis)/r.w)*r.nx;
    float y=(.5f+v.z/r.h)*r.ny;
    bool high=r.ny>1;
    if(high)y*=.5f;
    int bay=int(floorf(x)),row=int(floorf(y));
    int i=int(floorf(r.p.x*3.19f))+bay/3+int(floorf(r.p.y*7.451f));
    int j=int(floorf(r.p.z*1.82f))+row;
    float q=hash(i+1851,j-173);
    if(q<(high?.728f:.708f))return {};
    // The bright ceiling recedes behind fixed mullions. Use the plane
    // normal, so wet-pavement reflections see the same occupied rooms.
    V into=d*(.66f/max(.19f,-dot(n,d)));
    float a=fract(x+.187f*dot(into,r.axis)),b=fract(y)+into.z*.167f;
    float cut=fade(min(a,1.f-a)*8.25f);
    float height=high?.617f:.938f;
    float edge=fade((height*.5f-fabsf(b-.493f))*21.f);
    float glow=fade((.063f-fabsf(b-(high?.675f:.744f)))*22.f);
    float blind=hash(j+31,i+bay*19);
    float pat=.873f+.083f*cosf(b*84.f)*fade((b-.25f)*4.16f);
    float strength=edge*(.126f+.314f*cut+.379f*glow)*pat*(.486f+q*.53f);
    // Let the much closer historic building carry the warm highlights.
    // Keep the occupied offices in the background and dim behind blinds.
    strength*=(.73f+.27f*blind)*(.257f+.276f*hash(j+736,i-332));
#ifdef NJU_NORTHLIGHT
    strength*=Change6::room(i,j);
#endif
    return mix(V{1.f,.566f,.351f},V{.641f,.799f,1.f},hash(j-49,i+112))*strength;
}
inline void rig(int count){
    for(int i=0;i<count;i++){
        const Fixture& f=fixtures.at(i);
        V p=uvw(f.pos);
        if(fabsf(p.x)<4.f&&p.y>-30.f&&p.y<-26.f&&p.z>1.7f&&p.z<2.5f)
            globes.push_back(f);
    }
    if(globes.size()!=6)throw std::runtime_error("Check the two W47 three-arm lamps");
}
inline V afterglow(V ray,V sky){
    float h=sat(ray.z);
    float sx=sat(-ray.x*1.43f+.53f);
    float low=expf(-sq((h-.158f)*4.83f));
    // Look north from the lawn. The western sky is on camera left.
    float t=1.f/(.044f+h);
    float a=ray.x*t,b=ray.y*t;
#ifdef NJU_NORTHLIGHT
    a-=.746f*Change6::phase;
    b+=.119f*Change6::phase;
#endif
    float clouds=.51f*noise(a*1.16f,b*3.77f)+.263f*noise(a*3.8f,b*6.9f)+
                 .149f*noise(a*9.4f,b*14.84f)+.078f*noise(a*24.86f,b*26.26f);
    float veil=fade((clouds-.244f)*1.88f);
    float rim=fade(1.f-5.21f*fabsf(clouds-.474f));
    float sunward=low*(.222f+.778f*sx);
    sky=sky*V{.804f,1.028f,1.105f}*(1.12f-.38f*veil);
#ifdef NJU_NORTHLIGHT
    sunward*=.071f+1.214f*fade((.811f-Change6::phase)*2.751f);
#endif
    return sky+V{.531f,.171f,.093f}*(sunward*(.374f+.42f*rim+.206f*veil));
}
inline V stone(V p,V d,V n,V warp,V c){
    // Integrate the soft edge of the nearby globes. A convex mixture
    // with the mirror direction preserves the trees and silhouettes.
    V incoming=d-warp*(2.f*dot(d,warp));
    V mirror=d-n*(2.f*dot(d,n));
    V a=unit(mirror*.882f+incoming*.118f);
    float dx=dot(a,V{.98743f,.15805f,0});
    V glint{};
    for(const auto& lamp:globes){
        V dist=lamp.pos-p;
        float len=sqrtf(dot(dist,dist));
        if(len<.4f)continue;
        V src=dist*(1.f/len);
        float off=dx-dot(src,V{.98743f,.15805f,0});
        float fall=sq(off*81.f)+sq((src.z-a.z)*11.f);
        if(fall>=8.3f||dot(src,a)<.72f)continue;
        float open=shadow(p+n*.002f,src,len-.31f);
        glint=glint+lamp.rgb*(.026f*expf(-fall)*open);
    }
    return c*(1.f/max(1.f,max6(c)*.518f))+glint;
}
// Single scattering within five metres of each globe. Importance sample
// the inverse-square falloff by the angle at the light. Clip the segment
// to the camera's actual first hit, then test the return leg for shadows.
inline V mist(V o,const Pixel& p,float xi){
#ifdef NJU_NORTHLIGHT
    if(p.dist<13.f||Change6::street<=0.f)return {};
#else
    if(p.dist<38.f)return {};
#endif
    V ray=unit(p.pos-o),sum{};
    for(const auto &f:globes){
        xi=fract(xi+.61803399f);
        V arm=f.pos-o;
        float t=dot(ray,arm);
        if(t-5.f>=p.dist||t<0.f)continue;
        V b=arm-ray*t;
        float r2=dot(b,b);
        if(r2>=25.f)continue;
        float a=sqrtf(r2+.021f);
        float limit=sqrtf(25.f-r2);
        float angle=atanf(limit/a);
        float sweep=angle+atanf(min(limit,p.dist-t)/a);
        if(sweep<=0)continue;
        float q=a*tanf(sweep*xi-angle);
        V m=b-ray*q;
        float d=sqrtf(dot(m,m));
        float open=d<=.3f?1.f:shadow(o+ray*(t+q),m*(1.f/d),d-.29f);
        if(!open)continue;
        float phase=(1.f-.1296f)*powf(max(.06f,1.1296f+.72f*q/max(.15f,d)),-1.5f);
        float fall=fade((5.f-d)*.27f);
        sum=sum+f.rgb*(.000492f*phase*fall*sweep/a);
    }
    return sum;
}
inline V rebound(V ground,Material m,V p,V n,V d,float t,float dx,float dy,float wet){
    if(t>96.f||p.z>33.f)return ground;
    V g=uvw(p);
    float h=fade((g.y+73.f)/6.f)*fade((-27.f-g.y)/11.f);
    bool plant=m.mode==1||m.mode==18||m.mode==5;
    if(h>0.f&&fabsf(g.x)<19.f&&p.z<12.f){
        // An amber reflector west of the footpath. Its source area is
        // sampled consistently through the exposure. Test actual visibility.
        V point=V{3.39f,-46.12f,.73f}+V{dx*1.12f,dy*1.16f,dx*1.51f};
        V delta=point-p;
        float l=sqrtf(dot(delta,delta));
        V dir=delta*(1.f/max(.01f,l));
        float cosA=dot(n,dir);
        float q=plant?fabsf(cosA)*.69f+.14f:sat(cosA);
        float mask=fade((g.x+6.9f)*.28f)*fade((13.f-g.x)*.19f);
        if(q>.001f&&mask>0&&l>.05f){
            float visible=shadow(p+n*(cosA<0?-.0025f:.0025f),dir,l-.024f);
            float light=(28.f/(52.f+l*l))*h*mask*(.071f+.929f*visible);
#ifdef NJU_NORTHLIGHT
            light*=.18f+.67f*Change6::street;
#endif
            float rim=powf(sat(1.f+dot(d,n)),2.4f);
            float shine=powf(sat(dot(n,unit(dir-d))),34.f);
            float level=wet*.83f*shine;
            if(m.mode>=41&&m.mode<=44)level+=.28f*rim+.123f*shine;
            if(plant)level+=.038f*rim+.101f*shine;
            ground=ground+(m.color*q+gray6(level))*V{1,.505f,.206f}*light;
        }
#ifndef NJU_NORTHLIGHT
        // Local AO is tied to the fitted shoes, not a texture on the path.
        if(!plant&&t<41.f&&n.z>.37f)
            ground=ground*Dress6::contact(p,n,atan2f(dy,dx),sat(.5f+.5f*dy));
#endif
        // Low sky reflected by the damp courtyard on the east side.
        // Resolve this separately from the two warm practical lamps.
        if(t<39.f&&g.x>-.9f&&p.z<1.67f){
            V dir=unit(V{.865f+.317f*dx,.18f+.22f*dy,.533f+.177f*dx});
            float q=dot(dir,n);
            float reach=fade((g.x+.9f)*.5f)*fade((9.35f-g.x)*.29f);
            if(q>0&&reach>0){
                float open=shadow(p+n*.002f,dir,6.f);
                float spec=powf(sat(dot(unit(dir-d),n)),12.f);
                ground=ground+(m.color*q+gray6(spec*.026f))*V{.073f,.105f,.143f}*(open*reach*h);
            }
        }
    }
    return ground;
}
} // namespace LateGarden
