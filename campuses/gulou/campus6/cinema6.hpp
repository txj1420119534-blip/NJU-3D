// Gulou 06 | cinematic camera and light transport.
// Single entrance pupil for every exposure, focal distance in metres.
// The geometry is the evaluated campus frame, including the surrounding city.
#pragma once
#include "sunlight.hpp"
#ifdef NJU_STRIPE6
#include "stripe6.hpp"
#endif
#include "print6.hpp"
#include "vignette6.hpp"
#include "wind6.hpp"
#include "leaffall6.hpp"
#include "packet6.hpp"
#include "projection6.hpp"
#include "rider6.hpp"
#ifdef NJU_SEPARATE6
#include "separations6.hpp"
#endif
#if defined(NJU_LANE6) && defined(NJU_PATINA6)
#include "tailoring6.hpp"
#endif
#include "granite6.hpp"
#ifdef NJU_ARTS6
#include "artsglass6.hpp"
#endif
#ifdef NJU_BRASS6
#include "brass6.hpp"
#endif
#ifdef NJU_IRIS6
#include "iris6.hpp"
#endif

struct Gate6{
    Shot pose{};
    float focus=80.f,aperture=0.f,stop=0.f,white=0.f,density=1.f,clock=0.f;
    float haze=1.f,hard=1.f,fill=1.f;
    int cut=0;
};
bool camera6(std::istream& src,Gate6& g){
    std::string row;
    while(std::getline(src,row)){
        if(row.empty()||row[0]=='#')continue;
        std::istringstream in(row);g=Gate6{};
        auto& p=g.pose;
        if(!(in>>p.eye.x>>p.eye.y>>p.eye.z>>p.yaw>>p.pitch>>p.lens))
            throw std::runtime_error("Malformed view");
        in>>std::ws;
        if(!in.eof()&&!(in>>g.focus>>g.aperture>>g.stop>>g.white>>g.density>>
                         g.clock>>g.haze>>g.hard>>g.fill>>g.cut))
            throw std::runtime_error("Malformed photographic parameters");
        in>>std::ws;
        if(!in.eof()||p.lens<9||p.lens>310||g.focus<=.09||g.aperture<0||
                g.haze<0||g.hard<0||g.fill<0)throw std::runtime_error("Camera range");
        return true;
    }
    return false;
}

namespace Negative6 {
inline V uvw(V p){
    return {.98743f*p.x+.15805f*p.y,.98743f*p.y-.15805f*p.x,p.z};
}
inline V normal6(V p,V n,float d,float frequency,float amplitude){
    if(d>63)return n;
    V g={noise((p.x+p.y)*frequency,p.z*frequency)-.5f,
         noise((p.y+p.z)*frequency,p.x*frequency)-.5f,
         noise((p.z+p.x)*frequency,p.y*frequency)-.5f};
    return unit(n+g*(amplitude*fade((63.f-d)*.03125f)));
}
inline V backlight6(V d){
    float mu=sat(dot(d,sun));
    float sunward=sq(sq(mu));
    V cast=mix(V{.607f,.723f,.871f},V{1.154f,.842f,.556f},sunward);
    return cast*(1+.453f*powf(mu,35));
}
inline V skylight6(V d){
    V q=sky(d)*V{.84f,.912f,1.05f};
    float mu=1.f-dot(d,sun);
    float halo=.046f/(.024f+mu*1.865f)+.018f/(.0007f+38*mu);
    V a=q+V{1.f,.785f,.468f}*min(18.f,halo);
    return mix(a,backlight6(d),.85f*fade((.087f-d.z)*7.33f));
}
inline V coat6(Material m,V p,V n,float t,V d,float lit){
    V r=uvw(p);
    // Rough glazing, old grey stone, exposed ceramic ridge and shafts of ivy.
    float near=fade((76.f-t)*.020f);
    float h=sat(dot(unit(sun-d),n));
    float view=sat(1.f+dot(d,n));
    V c;
    if(m.mode==1||m.mode==18){
        float patch=noise(p.x*.901f+p.z,p.y*.714f);
        float edge=powf(sat(dot(d,sun)),4.f);
        float pigment=noise(63*p.x+8*p.z,57*p.y-42*p.z);
        // The blade transmits more in the amber band than the blue.
        V base=surface(m,p,n,t,d,lit);
        float trans=.217f+.751f*edge;
        c=base*(.785f+.284f*patch+.155f*near*(pigment-.55f));
        c=c+m.color*V{1.12f,.903f,.517f}*(.043f+trans*lit);
        c=c+V{.139f,.145f,.093f}*(lit*powf(h,31.f));
        return c;
    }
    if(m.mode==2){
        n=normal6(p,n,t,.635f,.031f);
        V r=d-n*(2*dot(n,d));
        auto q=trace(p+n*.005f,r,212);
        V refl;
        if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID){
            refl=r.z<-.015f?V{.142f,.105f,.067f}:skylight6(r);
        }else{
            auto b=mat(q);
            V norm=worldNormal(q,r);
            float facing=sat(dot(norm,sun));
            refl=b.color*V{.71f,.808f,.927f}*(.432f+.512f*facing+.137f*norm.z);
            if(b.mode==8)refl=b.color*2.637f;
            refl=mix(refl,backlight6(r),.245f*fade(q.ray.tfar*.005f));
        }
        float f=.132f+.45f*sq(view);
        return mix(m.color*V{.42f,.54f,.61f},refl,f)
                +V{1,.751f,.47f}*(2.65f*powf(h,495.f)*lit);
    }
    if(m.mode==10||m.mode==3||m.mode==9||m.mode==12||m.mode==21||m.mode==24){
        const bool upright=fabsf(n.z)<.48f;
        float u=upright?(fabsf(n.y)>fabsf(n.x)?r.x:r.y):r.x;
        float v=upright?p.z:r.y;
        float lime=noise(.575f*u,.287f*v);
        float wash=noise(4.71f*u,.82f*v);
        float pits=near>0?noise(41.7f*u,42.31f*v):.5f;
        n=normal6(p,n,t,31.41f,m.mode==10?.039f:.085f);
        float soot=fade((.716f*wash+.431f*lime+.211f*pits-.731f)*3.12f);
        float fleck=near*(pits-.451f);
        V tint={1-.17f*soot,1-.145f*soot,1-.128f*soot};
        m.color=m.color*tint*(.861f+.139f*lime+.255f*fleck);
        c=publicSurface(m,p,n,t,d,lit);
        float spec=powf(sat(dot(unit(sun-d),n)),m.mode==10?74.f:28.f);
        c=c+V{1,.872f,.736f}*(spec*lit*(m.mode==10?.22f:.055f)*(.741f+fleck));
        if(m.mode==10&&n.z>.306f)c=c+V{.061f,.088f,.135f}*sq(view);
        return c;
    }
    if(m.mode==14){
        // Keep the contextual towers behind the historic zone in a cooler
        // lower contrast air mass. No extra surface goes into the distance map.
        c=publicSurface(m,p,n,t,d,lit);
        return mix(c,gray6(luma6(c)),.39f)*V{.861f,.924f,.988f};
    }
    if(m.mode==27){
        // Blue curtain wall of the tower in the northeast. The stepped
        // silhouette is modelled, as are the opaque spandrels and mullions.
        float f=.43f+.19f*sq(view);
        V ray=d-n*(2.f*dot(n,d));
        V tint=mix(V{.168f,.237f,.304f},skylight6(ray),fade((ray.z+.09f)*6.1f));
        float patch=noise(r.x*.107f+r.y*.245f,.094f*p.z);
        return mix(m.color*V{.56f,.726f,.883f},tint*V{.524f,.714f,.962f},f)
               *(.876f+.249f*patch)+V{1,.865f,.729f}*(.091f*lit*sat(dot(n,sun)));
    }
    if(m.mode==22||m.mode==17){
        // Roughness and fissures run with the bark, not a camera-space edge.
        float k=fade((48.f-t)*.034f);
        float a=noise(p.x*12.71f+p.y*9.1f,p.z*5.89f-p.y*7.81f);
        float b=noise(p.x*5.18f-.18f*p.z,p.y*6.88f+p.z*1.86f);
        V normal=normal6(p,n,t,26.15f,.109f);
        float seam=noise(p.x*58+p.y*31+1.7f*a,p.z*16-p.y*37);
        float scar=fade((.69f*seam+.31f*a-.711f)*11.f);
        float soot=k*(1.f-.428f*fade((p.z+7.1f)*.31f));
        V colour=publicSurface(m,p,normal,t,d,lit);
        colour=colour*(.944f+.118f*b+k*(.18f*(a-.5f)-.268f*scar));
        return colour*V{1-.106f*soot,1-.081f*soot,1-.036f*soot};
    }
    c=publicSurface(m,p,n,t,d,lit);
    if(m.mode==5)c=c*V{.854f,.902f,.773f};
    if(m.mode==6||m.mode==15||m.mode==20||m.mode==26){
        float glint=powf(h,64.f)*lit*2.12f;
        c=c+V{1.f,.69f,.363f}*glint;
    }
    if(m.mode==0&&near>.01f){
        float patch=noise(1.42f*r.x+1.786f*p.z,1.263f*r.y+1.619f*p.z);
        c=c*(.963f+.084f*patch);
    }
    return c;
}

#ifdef NJU_PATINA6
#include "dayfinish6.hpp"
#endif
struct Frame6{
    const Gate6& camera;
    Lens lens;
    float pupil;
    int w,h;
    Flight::Air airLayer;
    Projection6::Beam beam;
    Riding6::Pass rider;
    Frame6(const Gate6& g,int width,int height):camera(g),lens(g.pose,width),
        pupil(g.aperture>0?g.pose.lens*.0005f/g.aperture:0.f),w(width),h(height),airLayer(g.clock),beam(g.clock),rider(g.clock){
        illuminate(g.pose,g.clock);
        cloud*=g.hard;
        footprint=1/lens.focal;
    }

    Pixel sample(V o,V d,float ax,float ay,MotionTag *motion=nullptr,float lag=0,
                 const RTCRayHit* primary=nullptr,float visibility=-1.f)const{
        auto q=primary?*primary:trace(o,d,FAR06);
        if(motion)*motion={};
        RTCRayHit person;
        bool occupied=rider.layer&&rider.test(o,d,q.ray.tfar,person);
        if(airLayer.layer){
            RTCRayHit a;
            if(airLayer.test(o,d,occupied?person.ray.tfar:q.ray.tfar,a)){
                float dist=a.ray.tfar;
                auto& hit=a.hit;
                V p=o+d*dist,n=unit({hit.Ng_x,hit.Ng_y,hit.Ng_z});
                if(dot(n,d)>0)n=n*-1.f;
                Material leaf=airLayer.leaf(hit,motion,p);
                V ray=unit(sun+V{.0071f*ax,.0071f*ay,.0031f*(ax+ay)});
                V start=p+n*(dot(n,ray)>0?.0016f:-.0016f);
                float lit=shadow(start,ray,237.f);
                if(rider.layer&&lit>0&&rider.blocks(start,ray))lit=0;
                V colour=coat6(leaf,p,n,dist,d,lit);
                return {p,n,colour,dist};
            }
        }
        if(occupied){
            float t=person.ray.tfar;
            auto& a=person.hit;
            V p=o+d*t,n=unit({a.Ng_x,a.Ng_y,a.Ng_z});
            if(dot(n,d)>0)n=n*-1.f;
            Material m=rider.shade(a,motion,p);
            V ray=unit(sun+V{.0071f*ax,.0071f*ay,.0031f*(ax+ay)});
            V start=p+n*.00078f;
            float lit=0;
            if(dot(n,ray)>0&&!rider.blocks(start,ray)&&(!airLayer.layer||!airLayer.blocks(start,ray,41.f)))
                lit=shadow(start,ray,246.f);
#ifdef NJU_PORTRAIT
            // The geometric normal above still governs occlusion.
            n=rider.portrait(a,n,d,m);
#endif
#if defined(NJU_LANE6) && defined(NJU_PATINA6)
            Tailoring fabric(rider,a,m,t);
            auto printSurface=[&](float visibility){
                return fabric.exposed(n,d,m,coat6(m,p,n,t,d,visibility),visibility,lens);
            };
            V colour=printSurface(lit);
#else
            V colour=coat6(m,p,n,t,d,lit);
#endif
#ifdef NJU_LANE6
            if(motion){
                motion->component=1+rider.file.bone[rider.file.index[a.primID].a];
                motion->visibility=lit;
#ifdef NJU_PATINA6
                motion->key=printSurface(1)-printSurface(0);
#else
                motion->key=coat6(m,p,n,t,d,1)-coat6(m,p,n,t,d,0);
#endif
            }
            colour=rider.bounce(a,lens,n,d,start,m,colour,camera.cut);
#endif
            return {p,n,colour,t};
        }
        float offset=0,through=1.f;
        V ref{};
#ifdef NJU_ARTS6
        if(q.hit.geomID!=RTC_INVALID_GEOMETRY_ID&&mat(q).mode==45){
            Arts6::path(q,o,d,offset,through,ref);
            visibility=-1.f;
        }
#endif
        for(int a=0;a<8 && q.hit.geomID!=RTC_INVALID_GEOMETRY_ID && mat(q).mode==19;a++){
            offset+=q.ray.tfar;
            V p=o+d*offset,n=worldNormal(q,d);
            float f=.026f+.247f*sq(sat(1+dot(n,d)));
            ref=ref+reflection(p,n,d)*(f*through);
            through*=.992f-f;
            offset+=.0012f;
            q=trace(o+d*offset,d,FAR06);
        }
        if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return {o+d*FAR06,{},skylight6(d)*through+ref,FAR06};
        float t=q.ray.tfar+offset;
        V p=o+d*t,n=worldNormal(q,d);
        Material m=mat(q);
        if(motion){
            motion->organic=m.mode==1||m.mode==5||m.mode==18;
            motion->offset=previousPoint(q,lag);
        }
        float lit=0;
        if(dot(n,sun)>.0f||m.mode==1||m.mode==18){
            V start=p+n*(dot(n,sun)>0?.00149f:-.00149f);
            V ray=unit(sun+V{.0071f*ax,.0071f*ay,.0031f*(ax+ay)});
            lit=visibility>=0.f?visibility:shadow(start,ray,t<143?246.f:545.f);
            if(airLayer.layer&&lit>0.f&&airLayer.blocks(start,ray,41.f))lit=0.f;
            if(rider.layer&&lit>0.f&&rider.blocks(start,ray))lit=0.f;
        }
        Finish6::shade(q,m,n,p,d,t);
#ifdef NJU_PATINA6
        V geometric=n;
        auto brdf=Patina6::patina(q,m,n,p,d,t);
        V c=finishDay(q,m,brdf,p,n,geometric,t,d,lit);
#ifdef NJU_CONTACT6
        float contact=shortReach(q,p,d,ax,ay,t,m.mode);
        if(contact>0){
            float skyShare=1.f-.78f*lit*sat(dot(n,sun));
            c=c*(1.f-(brdf.organic?.236f:.435f)*skyShare*contact);
        }
#endif
#else
        V c=coat6(m,p,n,t,d,lit);
#endif
#ifdef NJU_ARTS6
        c=Arts6::print(m,p,n,d,c,t);
#endif
#ifdef NJU_BRASS6
        c=Door6::finish(q.hit.instID[0],m,p,n,t,d,lit,c);
#endif
#ifdef NJU_LANE6
        if(rider.layer&&t<26.f)c=c*rider.contact(p,n);
#endif
        if(t<6.28f&&(m.mode==9||m.mode==0||m.mode==10)){
            V local=uvw(p);
            if(Mason6::nearStone(local,t))c=Mason6::weather(p,local,n,t,c);
        }
        if(t<46.f && m.mode!=1 && m.mode!=8 && !fixtures.empty() && camera.fill>0)
            c=c+interiorLight(m,p,n)*(camera.fill*fade((46.f-t)*.067f));
        if(beam.on>0){
            V front{},prop{};
            if(beam.housing(o,d,t,front,prop)){
                if(motion)*motion={};
                return {o+d*t,front,prop+beam.scatter(o,d,t),t};
            }
            if(int(q.hit.instID[0])==beam.a.index)c=beam.onScreen(c,p,n);
            c=c+beam.scatter(o,d,t);
        }
        c=c*through+ref;
        // Beer-Lambert extinction. Close faces remain clear. The integral
        // excludes the high-altitude portion of a downward-looking shot.
        float length=max(0.f,t-max(0.f,o.z-p.z)*.59f);
        float air=length*(.000118f+.000584f*fade((length-44.f)*.006f));
        air*=1.f-.67f*fade((o.z-64.f)*.0059f);
        if(m.mode==14)air+=.227f*fade((length-39.f)*.007f);
        if(m.mode==27)air*=.78f;
        air+=2.1f*fade((length-936.f)*.0011f);
        float factor=1.f-expf(-air*camera.haze);
        c=mix(c,backlight6(d)*.747f,factor);
        return {p,n,c,t};
    }
#ifdef NJU_SCALAR
    template<int lanes=0>
#else
    template<int lanes=2>
#endif
    void expose(float dx,float dy,float ax,float ay,float px,float py,
                vector<Pixel>& buf,vector<History>& light,int temporal=-1,
                MotionTag* motion=nullptr,float lag=0
#ifdef NJU_IRIS6
                ,int strata=1
#endif
                )const{
        V shift=lens.right*(px*pupil)+lens.up*(py*pupil);
        V origin=lens.eye+shift;
        float scale=1.f/lens.focal;
        #pragma omp parallel for schedule(dynamic,4)
        for(int y=0;y<h;++y){
            V row=lens.fwd+lens.up*((h*.5f-y-.5f-dy)*scale)-shift*(1.f/camera.focus);
            auto ray=[&](int x,V& o,V& d,float& u,float& v){
                V dir=row+lens.right*((x+.5f+dx-w*.5f)*scale);
                if(temporal<0){
                    o=origin;d=unit(dir);u=ax;v=ay;
                }else{
                    // Independent per-pixel solar and pupil phases.
                    float seed=fract(52.982f*fract(.06711056f*x+.00583715f*y));
                    float a=6.2831853f*fract(seed+float(temporal%61)*.61803399f);
                    float ca=cosf(a),sa=sinf(a);
                    V delta=lens.right*(pupil*(px*ca-py*sa))+lens.up*(pupil*(py*ca+px*sa));
#ifdef NJU_IRIS6
                    if(camera.cut==25)delta=delta*Iris6::radiusRatio(x,y,temporal,strata,px,py);
#endif
                    o=lens.eye+delta;
                    d=unit(dir+(shift-delta)*(1.f/camera.focus));
                    u=ax*ca+ay*sa;v=-ax*sa+ay*ca;
                }
            };
            int x=0;
            if constexpr(lanes>0)for(;x+8<=w;x+=8){
                Fan6 fan;
                for(int k=0;k<8;k++)ray(x+k,fan.origin[k],fan.dir[k],fan.ax[k],fan.ay[k]);
                fan.probe();
                if constexpr(lanes>1)fan.sunlight();
                for(int k=0;k<8;k++){
                    auto q=fan.at(k);
                    int i=y*w+x+k;
#ifdef NJU_SEPARATE6
                    Separations6::hit(i,q);
#endif
                    buf[i]=sample(fan.origin[k],fan.dir[k],fan.ax[k],fan.ay[k],
                                  motion?motion+i:nullptr,lag,&q,fan.visible(k));
                }
            }
            for(;x<w;++x){
                V o,d;float u,v;
                ray(x,o,d,u,v);
#ifdef NJU_SEPARATE6
                auto q=trace(o,d,FAR06);
                Separations6::hit(y*w+x,q);
                buf[y*w+x]=sample(o,d,u,v,motion?motion+y*w+x:nullptr,lag,&q);
#else
                buf[y*w+x]=sample(o,d,u,v,motion?motion+y*w+x:nullptr,lag);
#endif
            }
        }
        #pragma omp parallel for
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=y*w+x;
            const auto& p=buf[i];
            // Keep contact shadows in the nearest 90 m only. Restore haze
            // already accounted for by the ray above.
            V c=p.c;
            if(p.dist<90.f){
                V z=ambient(buf,w,h,x,y,lens);
                c=mix(c,z,.906f*fade((90.f-p.dist)*.028f));
            }
            light[i]={c,p.dist};
        }
    }
};
}
