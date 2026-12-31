// Independent evening exposures of Gulou. A full new primary ray and
// wet-surface reflection at every sample. No daytime image is an input.
#include "cinema6.hpp"
#include <filesystem>
#include <limits>
#ifdef NJU_WET_SILVER
#include "lightpool6.hpp"
#endif
using namespace Negative6;
namespace Eventide {
struct Pane{V center,extent;};
struct Windows{
    vector<u32> id;
    vector<Pane> room;
};
vector<Windows> glass;
vector<int> fitting;
u32 posts,milk;
int practicals;
float hour=0.f,wetness=1.f,art=1.f;
constexpr float pi=3.141592654f;
const V dusk=unit({-.972f,-.271f,-.071f});
void survey(const char* file){
    std::ifstream f(file,std::ios::binary);
    f.exceptions(std::ios::badbit|std::ios::failbit);
    auto read=[&](void* q,size_t n){f.read((char*)q,n);};
    auto get=[&](){u32 k;read(&k,4);return k;};
    char tag[8];read(tag,8);
    if(std::memcmp(tag,"EVEN0601",8)||get()!=meshes.size()||get()!=refs.size()||get()!=palette.size())
        throw std::runtime_error("Lighting and scene counts disagree");
    u32 n=get();posts=get();milk=get();u32 blocks=get();
    fitting.resize(palette.size());glass.resize(refs.size());
    while(n--){
        u32 m=get();int k;read(&k,4);fitting.at(m)=k;
    }
    size_t rooms=0;
    while(blocks--){
        u32 idx=get(),hits=get(),length=get();
        Windows &w=glass.at(idx);
        if(w.id.empty())w.id.resize(meshes.at(refs.at(idx).mesh).slots.size(),0);
        vector<u32> ids(hits*2);read(ids.data(),8*hits);
        for(u32 j=0;j<hits;j++){
            u32 face=ids[j*2],part=ids[j*2+1];
            if(part>=length||w.id.at(face))throw std::runtime_error("Duplicate pane");
            w.id[face]=1+u32(w.room.size())+part;
        }
        size_t offset=w.room.size();
        w.room.resize(offset+length);read(&w.room[offset],sizeof(Pane)*length);
        rooms+=length;
    }
    if(f.peek()!=EOF)throw std::runtime_error("Unexpected pane data");
    fprintf(stderr,"Window units %zu, road lights mesh %u\n",rooms,posts);
}
// Outdoor lights run farther west than the indoor fixture index.
constexpr int nx=175,ny=190,nz=20;
vector<vector<int>> bins(nx*ny*nz);
int lane(float x,float origin){return int(floorf((x-origin)*.125f));}
int here(V p){
    int i=lane(p.x,-800),j=lane(p.y,-1100),k=lane(p.z,-45);
    return (unsigned(i)<nx&&unsigned(j)<ny&&unsigned(k)<nz)?(k*ny+j)*nx+i:-1;
}
void location(const char* inside,const char* exterior){
    lights(inside);
    vector<Fixture> audience=fixtures;
    fixtures.clear();
    std::ifstream src(exterior);
    Fixture f;
    while(src>>f.pos.x>>f.pos.y>>f.pos.z>>f.rgb.x>>f.rgb.y>>f.rgb.z
          >>f.radius>>f.axis.x>>f.axis.y>>f.axis.z>>f.cone)fixtures.push_back(f);
    if(!src.eof()||fixtures.empty())throw std::runtime_error("Lamp index");
    practicals=int(fixtures.size());
    fixtures.insert(fixtures.end(),audience.begin(),audience.end());
    for(int b=0;b<int(fixtures.size());b++){
        auto &q=fixtures[b];V p=q.pos;float r=q.radius;
        if(here(p)<0||r<0||r>45.f)throw std::runtime_error("Fixture beyond evening grid");
        for(int k=max(0,lane(p.z-r,-45));k<=min(nz-1,lane(p.z+r,-45));k++)
        for(int j=max(0,lane(p.y-r,-1100));j<=min(ny-1,lane(p.y+r,-1100));j++)
        for(int i=max(0,lane(p.x-r,-800));i<=min(nx-1,lane(p.x+r,-800));i++)
            bins[(k*ny+j)*nx+i].push_back(b);
    }
    fprintf(stderr,"Additional luminaires %d, all fixtures %zu\n",practicals,fixtures.size());
}
inline int code(const RTCRayHit &h){
    u32 mesh=refs[h.hit.instID[0]].mesh,slot=meshes[mesh].slots[h.hit.primID];
    if(slot==milk&&mesh==posts)return 4;
    return fitting[slot];
}
inline V zenith(V d){
    float z=sat(d.z);
    float sunset=sat(dot(d,dusk));
    float east=sat(-dot(d,dusk));
    float beam=sq(sq(sunset));
    V horizon=mix(V{.242f,.292f,.395f},V{1.216f,.383f,.162f},.96f*beam);
    horizon=horizon+V{.178f,.031f,.048f}*(east*east);
    float halfHeight=1.f/(1.f+5.44f*z+8.32f*z*z);
    V top=V{.012f,.049f,.119f}*(.89f+.23f*d.y);
    V sky=mix(top,horizon,halfHeight);
    if(z>.002f){
        // Two stratified layers intersected at constant altitudes.
        float t=1.f/(.064f+z);
        float a=d.x*t*1.32f+.495f,b=d.y*t*1.01f+.069f*d.x;
#ifdef NJU_NORTHLIGHT
        a-=.524f*Change6::phase;
        b+=.082f*Change6::phase;
#endif
        float puff=.53f*noise(a*2.4f,b*3.8f)+.275f*noise(a*6.f,b*8.3f)
                   +.132f*noise(a*12.7f,b*17.4f)+.063f*noise(a*35.7f,b*37.4f);
        float longwave=noise(a*.695f,b*.719f);
        float mass=fade((.736f*puff+.264f*longwave-.486f)*4.19f);
        float rim=fade(1.f-z*1.4f)*beam;
        float pearl=fade((puff-.378f)*9.f)*fade((.638f-puff)*10.f);
        V shadow=mix(V{.045f,.068f,.125f},V{.154f,.142f,.198f},halfHeight);
        V lining=V{1.014f,.398f,.156f}*(rim*(.187f+.404f*pearl));
        sky=mix(sky,shadow+lining,.876f*mass*fade((z-.017f)*9.f));
        sky=sky+V{1,.408f,.223f}*(sq(beam)*.191f*expf(-z*6.f));
    }
#ifdef NJU_DUSK_LAWN
    sky=LateGarden::afterglow(d,sky);
#ifdef NJU_NORTHLIGHT
    sky=Change6::sky(sky,d);
#endif
#endif
    return sky*exp2f(-1.2f*hour);
}
inline V air(V d){
    V color=mix(V{.129f,.182f,.285f},V{.393f,.201f,.172f},sq(sat(dot(d,dusk))));
    return color*exp2f(-.94f*hour);
}
inline V extinct(V c,V p,V d,float dist){
    // Integrate a thin pool of damp air under the trees. An aerial ray
    // traverses mostly cleaner air above it, even when it lands on the road.
    float a=max(0.f,p.z+6.f),b=max(0.f,p.z-dist*d.z+6.f);
    float span=fabsf(b-a)*.058f;
    float mean=span<.004f ? 1.f-.5f*span : (1.f-expf(-span))/span;
    float l=dist*(.00053f+.00264f*expf(-min(a,b)*.058f)*mean);
#ifdef NJU_DUSK_LAWN
    l*=.51f+.49f*fade((dist-108.f)*.006f);
#endif
    return mix(c,air(d),1.f-expf(-l));
}
inline V pane(const RTCRayHit& h,V p,V n,V d,int k){
    const int id=h.hit.instID[0];
    auto &w=glass[id];
    if(k!=3||w.id.empty()||!w.id[h.hit.primID]||fabsf(n.z)>.57f)return {};
    const Pane &tile=w.room[w.id[h.hit.primID]-1];
    V c=tile.center,span=tile.extent;
    float height=max(.16f,span.z),width=max(.17f,sqrtf(span.x*span.x+span.y*span.y));
    // Occupancy stays coherent across a row of sashes. Dim small rooms
    // across the road and exclude overhead glazing from the calculation.
    float gridX=.98743f*c.x+.15805f*c.y,gridY=-.15805f*c.x+.98743f*c.y;
    float x=fabsf(n.x)>.7071f?gridY:gridX;
    int bay=int(floorf((x+2.43f)/5.64f)),floor=int(floorf((c.z+.4f)/3.77f));
    int wing=int(floorf((fabsf(n.x)>.7071f?gridX:gridY)/6.8f));
    float chance=hash(bay+113*wing,floor-9382);
#ifdef NJU_NORTHLIGHT
    if(chance<.49f)return {};
#else
    if(chance<.476f+.079f*hour)return {};
#endif
    V across=unit({-n.y,n.x,0});
    float depth=-1.f/min(-.135f,dot(n,d));
    V arrival=p+d*(depth*(.38f+min(.55f,width*.22f)));
    V delta=arrival-c;
    float u=.5f+dot(delta,across)/width,v=.5f+delta.z/height;
    // Recess behind the glazed opening. Top ribbon and blind are seen
    // through the actual building's mouldings, foliage and metal frames.
    float shade=hash(bay+573*wing,floor+317);
    float side=fade(min(u,1.f-u)*2.7f),bands=fade(min(v,1.f-v)*4.08f);
    float strip=fade((.051f-fabsf(v-.795f))*55.f)*fade((.371f-fabsf(u-.5f))*21.f);
    float blinds=fade((v-.69f+.43f*shade)*23.f);
    float slat=.81f+.15f*cosf(22*pi*v);
    float dark=fade((.52f+v)*3.1f)*(.626f+.374f*side);
    float bright=(.189f+.511f*chance)*(.38f+.28f*bands+.33f*side+.837f*strip)*(.72f+.28f*dark);
    bright*=1.f-blinds*(1.f-slat)*.85f;
#ifdef NJU_NORTHLIGHT
    bright*=Change6::room(wing+bay*7,floor);
#endif
    float lamp=hash(9231+floor+wing,bay);
    V tint=mix(V{1.07f,.534f,.23f},V{.81f,.856f,1.f},fade((lamp-.655f)*4.6f));
    return tint*(bright*(.53f+.47f*fade((height-.1f)*.93f)));
}
inline V tower(V p,V n,int k,float t){
    if(fabsf(n.z)>.49f)return {};
    float z=p.z/(k==2?3.8f:3.38f);
    float side=fabsf(n.y)>fabsf(n.x)?p.x:p.y;
    float u=side/(k==2?1.954f:2.43f);
    int line=int(floorf(z)),bay=int(floorf(u*.442f)),wing=int(floorf((p.x+p.y)/138.f));
    float rnd=hash(line+wing*17,bay-819);
    if(rnd<.642f)return {};
    float width=fade((.425f-fabsf(fract(u)-.5f))*24.f);
    float band=fade((.281f-fabsf(fract(z)-.536f))*17.f);
    float strength=width*band*sat(2.f*(rnd-.47f))*(.538f+.162f*fade((270-t)*.008f));
#ifdef NJU_NORTHLIGHT
    strength*=Change6::room(wing+bay,line);
#endif
    return mix(V{1,.568f,.287f},V{.643f,.867f,1.f},hash(line,wing))*(strength*(k==2?.669f:.312f));
}
inline V luminous(const RTCRayHit &q,V p,V n,V d,float t,int k,Material m){
#ifdef NJU_NORTHLIGHT
    if(k==4){
        V off=V{.058f,.072f,.097f}*((.61f+.27f*n.z)*exp2f(-hour));
        return mix(off,V{8.23f,4.33f,1.61f},Change6::street);
    }
    if(k==1)return m.color*mix(V{.31f,.32f,.39f},V{5.37f,3.715f,2.211f},Change6::interior);
#else
    if(k==4)return V{8.23f,4.33f,1.61f};
    if(k==1)return m.color*V{5.37f,3.715f,2.211f};
#endif
    if(k==3)return pane(q,p,n,d,k);
#ifdef NJU_DUSK_LAWN
    if(k==2&&q.hit.instID[0]==LateGarden::towerId)
        return LateGarden::office(q.hit.primID,p,n,d);
#endif
    if(k==2||m.mode==14)return tower(p,n,k,t);
    return {};
}

inline V diffuse(Material m,V p,V n,V d,float t){
    if(m.mode==2||m.mode==27)return m.color*V{.037f,.064f,.105f};
    if(m.mode==8)m.mode=0;
    // The daylight irradiance cache is a proxy for local occlusion. Retain
    // its luminance and replace the direct daylight with twilight sources.
    V c=coat6(m,p,n,t,d,0);
    float r=sat(.56f+.43f*n.z);
    V tint=mix(V{.103f,.121f,.162f},V{.137f,.215f,.336f},r);
    float contrast=.81f+.28f*sat(-dot(n,dusk))+.23f*sat(dot(n,dusk));
    if(m.mode==1||m.mode==18)contrast*=.75f;
    return c*tint*(contrast*exp2f(-1.1f*hour));
}

#include "lightpacket6.hpp"
inline V flash(V p,V n,V d,float t,Material m,float dx,float dy){
    // Retain the warm reflected light of the western sky at the edge
    // of clouds. The radial direction is independent of camera angle.
    V west=unit({-.956f+.087f*dx,-.333f+.103f*dy,.153f+.121f*dx});
    float f=dot(west,n);
    bool foliage=m.mode==1||m.mode==18;
    float low=foliage?.236f+.364f*fabsf(f):sat(f);
    if(low<=0||t>=430.f)return {};
    if(!shadow(p+n*(f<0?-.0018f:.0018f),west,450.f))return {};
    V tint=V{.244f,.096f,.038f}*exp2f(-1.7f*hour);
#ifdef NJU_NORTHLIGHT
    tint=tint*(1.f-.778f*fade((Change6::phase-.49f)*2.5f));
#endif
    float spec=powf(sat(dot(unit(west-d),n)),17.f);
    return tint*(m.color*low+gray6(.244f*spec));
}
inline V reflection(V p,V n,V d
#ifdef NJU_WET_SILVER
                    ,bool* lamp=nullptr
#endif
                    ){
    V ray=d-n*(2*dot(n,d));
    V start=p+n*.003f;
    auto q=trace(start,ray,1370.f);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return zenith(ray);
    V r=worldNormal(q,ray);
    float t=q.ray.tfar;
    V at=start+ray*t;
    auto m=mat(q);
#ifdef NJU_DUSK_LAWN
    Summer6::dye(m,at,t,r);
#endif
    int c=code(q);
#ifdef NJU_WET_SILVER
    if(lamp)*lamp=(c==1||c==4);
#endif
    V k=luminous(q,at,r,ray,t,c,m);
    if(c!=1&&c!=4){
        k=k+diffuse(m,at,r,ray,t);
        if(t<65.f&&c!=2&&c!=3)k=k+highlight(m,at,r,ray,0,true);
    }
    return extinct(k,at,ray,t);
}
inline V rings(V p,float time,float dist){
    // Finite travelling rings left by isolated drops. Integrate only
    // slopes resolved at this angle. The phase is fixed to the stone.
    if(dist>32.f)return {};
    float x=p.x*1.72f+.105f,y=p.y*1.72f-.163f;
    int i=int(floorf(x)),j=int(floorf(y));
    float m=fract(time*.687f+hash(i+11044,j-422));
    if(m>.51f)return {};
    float u=x-i-.317f-.366f*hash(i,j),v=y-j-.317f-.366f*hash(i+466,j-551);
    float r=sqrtf(u*u+v*v+.000025f);
    float phase=158.f*(r-.56f*m);
    if(phase>5.f||phase<-17.f)return {};
    float weight=fade((32.f-dist)*.047f)*fade(m*43.f)*fade((.51f-m)*7.f);
    float w=.022f*weight*cosf(phase)*expf(-.028f*sq(phase+3.42f)-3.7f*m);
    return V{u,v,0}*(w/r);
}
inline Pixel photograph(V origin,V dir,float dx,float dy,float roughX,float roughY,
                        MotionTag* motion=nullptr,float lag=0.f,const RTCRayHit* primary=nullptr,
                        DeferredLight* pending=nullptr
#ifdef NJU_WET_SILVER
                        ,LightPool6::Return* ink=nullptr
#endif
                        ){
#ifdef NJU_WET_SILVER
    if(ink)*ink={};
#endif
    if(motion)*motion={};
    auto q=primary?*primary:trace(origin,dir,FAR06);
    float offset=0.f,through=1;
    V ref{};
    for(int layer=0;layer<6&&q.hit.geomID!=RTC_INVALID_GEOMETRY_ID&&mat(q).mode==19;layer++){
        offset+=q.ray.tfar;
        V p=origin+dir*offset,n=worldNormal(q,dir);
        float f=.036f+.495f*sq(sat(1+dot(n,dir)));
        ref=ref+Eventide::reflection(p,n,dir)*(f*through);
        through*=.981f-f;
        offset+=.002f;
        q=trace(origin+dir*offset,dir,FAR06);
    }
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)
        return {origin+dir*FAR06,{},zenith(dir)*through+ref,FAR06};
    int type=code(q);
    auto m=mat(q);
    float t=q.ray.tfar+offset;
    if(motion){
        motion->organic=m.mode==1||m.mode==5||m.mode==18;
        motion->offset=previousPoint(q,lag);
    }
    V p=origin+dir*t,n=worldNormal(q,dir);
    Finish6::shade(q,m,n,p,dir,t);
#ifdef NJU_DUSK_LAWN
    Summer6::dye(m,p,t,n);
#endif
#ifdef NJU_PATINA6
    V dryPlane=n;
    auto brdf=Patina6::patina(q,m,n,p,dir,t);
#endif
    V c=luminous(q,p,n,dir,t,type,m);
    if(type!=1&&type!=4){
        float graze=1.f+dot(n,dir);
        bool pane=m.mode==2||m.mode==27;
        if(pane){
            float fresnel=(m.mode==27?.291f:.115f)+.51f*sq(sat(graze));
            V reflected=Eventide::reflection(p,n,dir);
            c=mix(diffuse(m,p,n,dir,t)+c,reflected,fresnel);
        }else{
            V ground=diffuse(m,p,n,dir,t)+flash(p,n,dir,t,m,dx,dy);
#ifdef NJU_NORTHLIGHT
#ifdef NJU_PATINA6
            ground=ground+Change6::direct(p,n,dir,t,m,dx,dy,brdf);
#else
            ground=ground+Change6::direct(p,n,dir,t,m,dx,dy);
#endif
#endif
            float wet=0.f;
            bool matWet=m.mode==4||m.mode==11||m.mode==13||m.mode==21||m.mode==23;
#ifdef NJU_STRIPE6
            matWet=matWet||Stripe6::isPaint(q);
#endif
#ifdef NJU_DUSK_LAWN
            matWet=matWet||m.mode==35||m.mode==36;
#endif
            if(matWet&&n.z>.73f&&t<132.f){
                float u=p.x*.977f+.162f*p.y,v=p.y*.977f-.162f*p.x;
                float mottle=.573f*noise(.467f*u,.827f*v)+.284f*noise(.911f*u,1.453f*v)+.143f*noise(4.85f*u,5.324f*v);
                float puddle=fade((mottle-.426f)*7.4f);
                wet=wetness*(.319f+.681f*puddle)*fade((132.f-t)*.021f);
                float grit=.019f+.072f*sq(1.f-puddle);
                float ax=noise(21.1f*p.x+2.67f*p.y,12.55f*p.y)-.5f,ay=noise(11.3f*p.x,19.4f*p.y)-.5f;
                V warped=unit(n+V{(ax*.47f+roughX)*grit,(ay*.47f+roughY)*grit,0.f}
                                +rings(p,seconds,t)*wet);
#ifdef NJU_PATINA6
                // A continuous water film levels the smallest relief.
                warped=unit(warped+(dryPlane-n)*sat(wet*1.67f));
                wet*=1-.18f*brdf.rough*(1-puddle);
#endif
                float f=.039f+.778f*powf(sat(graze),3.37f);
                float alpha=wet*f;
#ifdef NJU_WET_SILVER
                bool mirrorLamp=false;
                V b=Eventide::reflection(p,warped,dir,&mirrorLamp);
                if(ink&&alpha>0.f){
                    ink->receiver=((1u+q.hit.instID[0])<<8)|unsigned(m.mode);
                    if(mirrorLamp&&max6(b)>.26f){
                        V peak=b*max(0.f,1.f-.137f/max6(b));
#ifdef NJU_DUSK_LAWN
                        if(m.mode==35)peak=peak*(1.f/max(1.f,max6(b)*.518f));
#endif
                        // Separate attenuation on the return leg, without
                        // collecting the in-scattering a second time.
                        V bright=extinct(peak,p,dir,t)-extinct(V{},p,dir,t);
                        ink->energy=mx6(bright,V{})*(through*alpha*.975f);
                    }
                }
#else
                V b=Eventide::reflection(p,warped,dir);
#endif
#ifdef NJU_DUSK_LAWN
                if(m.mode==35) b=LateGarden::stone(p,dir,n,warped,b);
#endif
                ground=mix(ground*(1.f-.286f*wet),b,alpha);
            }
#ifdef NJU_DUSK_LAWN
            ground=LateGarden::rebound(ground,m,p,n,dir,t,dx,dy,wet);
#endif
            if(t<565.f){
                if(pending){
                    pending->pending=true;
                    pending->key.set(m,p,n,dir,wet,false);
                    pending->ground=ground;
                    pending->lit=c;
                    pending->glass=through;
                    pending->reflected=ref;
                    return {p,n,{},t};
                }
                ground=ground+highlight(m,p,n,dir,wet,false);
            }
            c=c+ground;
        }
    }
    return {p,n,extinct(c,p,dir,t)*through+ref,t};
}

// Batch coherent primary rays only. Keep glass, visibility, ripples and
// light transport on the original path, including all secondary rays.
template<class MakeRay,class Store> inline void photographRow(int w,V origin,Pixel* output,
                                                             MakeRay ray,Store write){
    int x=0;
#ifdef NJU_DUSK_BATCH
    for(;x+8<=w;x+=8){
        Fan6 fan;
        for(int j=0;j<8;j++){
            fan.origin[j]=origin;
            fan.dir[j]=ray(x+j);
        }
        fan.probe();
#ifdef NJU_DUSK_LIGHTS
        DeferredLight lights[8];
#endif
        for(int j=0;j<8;j++){
            auto q=fan.at(j);
#ifdef NJU_DUSK_LIGHTS
            output[x+j]=write(x+j,fan.dir[j],&q,&lights[j]);
#else
            output[x+j]=write(x+j,fan.dir[j],&q,nullptr);
#endif
        }
#ifdef NJU_DUSK_LIGHTS
        lamps8(lights,output+x);
#endif
    }
#else
    (void)origin;
#endif
    for(;x<w;x++)output[x]=write(x,ray(x),nullptr,nullptr);
}

void expose(const Gate6 &g,int w,int h,int spp,int id){
    Lens cam(g.pose,w);
    const float radius=g.aperture>0?g.pose.lens*.0005f/g.aperture:0.f;
    illuminate(g.pose,g.clock);
    cloud=0;
    footprint=1/cam.focal;
    vector<V> hdr(size_t(w)*h);
    vector<Pixel> pixels(hdr.size());
#ifdef NJU_WET_SILVER
    LightPool6::Film wet(w,h);
#endif
    for(int i=0;i<spp;i++){
        float u=(i+.5f)/spp-.5f;
        float v=fract(.5f+(i-(spp-1)*.5f)*.61803399f)-.5f;
        float r=radius*sqrtf(fract((i+.5f)*.56984029f));
        float ax=r*cosf(2.3999632f*i),ay=r*sinf(2.3999632f*i);
        V shift=cam.right*ax+cam.up*ay;
        V layer=cam.fwd-shift*(1.f/g.focus);
        float gain=1.f/cam.focal;
        float rx=cosf(i*3.8550768f)*sqrtf(fract((i+.5f)*.745863f));
        float ry=sinf(i*3.8550768f)*sqrtf(fract((i+.5f)*.745863f));
        #pragma omp parallel for schedule(dynamic,3)
        for(int y=0;y<h;y++){
            V base=layer+cam.up*((h*.5f-y-.5f-v)*gain);
            auto ray=[&](int x){return unit(base+cam.right*((x+.5f+u-w*.5f)*gain));};
            photographRow(w,cam.eye+shift,pixels.data()+w*y,ray,[&](int x,V d,const RTCRayHit* hit,DeferredLight* lights){
                float a=2*pi*hash(x,y);
                float x1=rx*cosf(a)-ry*sinf(a),y1=rx*sinf(a)+ry*cosf(a);
                return photograph(cam.eye+shift,d,rx,ry,x1,y1,nullptr,0,hit,lights
#ifdef NJU_WET_SILVER
                                  ,&wet.hits[w*y+x]
#endif
                                  );
            });
        }
#ifdef NJU_WET_SILVER
        wet.scatter(pixels,i);
#endif
        #pragma omp parallel for
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int idx=y*w+x;
            Pixel &p=pixels[idx];
            V c=p.c;
            if(p.dist<72.f)c=mix(c,ambient(pixels,w,h,x,y,cam),.776f*fade((72.f-p.dist)*.025f));
#ifdef NJU_DUSK_LAWN
            c=c+LateGarden::mist(cam.eye+shift,p,fract((i+hash(x,y))/spp));
#endif
            hdr[idx]=hdr[idx]+c*(1.f/spp/max(1.f,max6(c)*.092f));
        }
        if(!i||i+1==spp||(i+1)%4==0)
            fprintf(stderr,"Exposure %d, pass %d/%d, depth %.3f\n",id,i+1,spp,pixels[w*(h/2)+w/2].dist);
    }
    Stock6 film;
    film.stops=g.stop;film.temperature=g.white;
    film.diffusion=1.78f;film.grain=.63f;film.vignette=.799f;film.saturation=g.density;
    auto image=film.print(hdr,w,h,id);
    if(fwrite(image.data(),1,image.size(),stdout)!=image.size()||fflush(stdout))throw std::runtime_error("Print");
}
}
#if !defined(NJU_DUSK_LAWN) || defined(NJU_NORTHLIGHT)
namespace Eventide{
struct Frame{
    const Gate6& camera;
    Lens lens;
    float pupil;
    int w,h;
#ifdef NJU_WET_SILVER
    mutable LightPool6::Film wet;
#endif
    Frame(const Gate6& g,int width,int height):camera(g),lens(g.pose,width),
            pupil(g.aperture>0?g.pose.lens*.0005f/g.aperture:0.f),w(width),h(height)
#ifdef NJU_WET_SILVER
            ,wet(w,h)
#endif
            {
        illuminate(g.pose,g.clock);
        footprint=1.f/lens.focal;
        cloud=0;
    }
    void expose(float dx,float dy,float ax,float ay,float px,float py,vector<Pixel>& raw,
                vector<History>& light,int phase,MotionTag* tag,float lag)const{
        (void)phase;
        V shift=(lens.right*px+lens.up*py)*pupil;
        V f=lens.fwd-shift*(1.f/camera.focus);
        V o=lens.eye+shift;
        #pragma omp parallel for schedule(dynamic,3)
        for(int y=0;y<h;y++){
            V row=f+lens.up*((h*.5f-y-.5f-dy)/lens.focal);
            auto ray=[&](int x){return unit(row+lens.right*((x+.5f+dx-w*.5f)/lens.focal));};
            photographRow(w,o,raw.data()+w*y,ray,[&](int x,V d,const RTCRayHit* hit,DeferredLight* lights){
                int j=w*y+x;
                float a=2*pi*hash(x,y),c=cosf(a),s=sinf(a);
                return photograph(o,d,ax,ay,ax*c-ay*s,ax*s+ay*c,&tag[j],lag,hit,lights
#ifdef NJU_WET_SILVER
                                  ,&wet.hits[j]
#endif
                                  );
            });
        }
#ifdef NJU_WET_SILVER
        wet.scatter(raw,-1);
#endif
        #pragma omp parallel for
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=w*y+x;
            auto& p=raw[i];
            V c=p.c;
            if(p.dist<72)c=mix(c,ambient(raw,w,h,x,y,lens),.776f*fade((72.f-p.dist)*.025f));
#ifdef NJU_NORTHLIGHT
            c=c+LateGarden::mist(o,p,fract(hash(x,y)+.61803399f*phase));
#endif
            light[i]={c*(1.f/max(1.f,max6(c)*.128f)),p.dist};
        }
    }
};
}
void output6(const vector<uint8_t>& bytes){
    if(fwrite(bytes.data(),1,bytes.size(),stdout)!=bytes.size()||fflush(stdout))
        throw std::runtime_error("Twilight print failed");
}
double stamp(){return omp_get_wtime();}
#define NJU_EVENING
#include "transport6.hpp"
#ifndef NJU_NORTHLIGHT
int main(int argc,char**argv){
    if(argc!=12&&argc!=14){
        fprintf(stderr,"eventide6 scene.geo atlas cameras width height samples probes interior.lights setup hour wetness [first count]\n");
        return 1;
    }
    using namespace Eventide;
    int w=std::stoi(argv[4]),h=std::stoi(argv[5]),n=std::stoi(argv[6]);
    hour=std::stof(argv[10]);wetness=std::stof(argv[11]);
    if(w<32||h<32||w>7680||h>4320||n<0||n>256||hour<-.75f||hour>2.f||wetness<0||wetness>1)return 2;
    std::ifstream in(argv[3]);Gate6 g;
    std::filesystem::path path=std::filesystem::path(argv[9]);
    load(argv[1]);atlas(argv[2]);skylight(argv[7]);
#ifdef NJU_STRIPE6
    Stripe6::set();
#endif
    location(argv[8],(path/"lamps.txt").c_str());
    Finish6::read((std::filesystem::path(argv[1]).parent_path()/"film.bin").c_str());
    survey((path/"panes.bin").c_str());
    vector<Gate6> sheet;
    while(camera6(in,g))sheet.push_back(g);
    int first=argc==14?std::stoi(argv[12]):0;
    int count=argc==14?std::stoi(argv[13]):int(sheet.size());
    if(first<0||count<=0||count>int(sheet.size())-first)return 3;
    if(!n){
        Negative6::identify(argv[1]);
        motion6(sheet,first,count,w,h,8);
    }else for(int i=first;i<first+count;i++)expose(sheet[i],w,h,n,i);
    rtcReleaseScene(scene);
    for(auto& m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
}
#endif
#endif
