// Gulou 06. Reuse the 05 mapped materials, HDR sky and camera projection.
// Keep every ray on the same distance convention, including distant monuments.
#pragma once
#define main prior_renderer_cli
#include "../campus5/lens.cpp"
#undef main
#include <array>
#include <cstring>
#include <cstdlib>
#include <sstream>

struct Fixture {
    V pos,rgb;
    float radius;
    V axis={};
    float cone=-2.f;
};
std::vector<Fixture> fixtures;
// Nearby luminaires only. The light volumes are bounded in metres, and a
// spatial bin contains exactly the lamps whose bounds touch it.
namespace Rooms {
constexpr int nx=132,ny=168,nz=14;
constexpr float step=8;
std::vector<std::vector<int>> bins;
int tile(float q,float base){return int(floorf((q-base)/step));}
int cell(int i,int j,int k){
    if((unsigned)i>=nx||(unsigned)j>=ny||(unsigned)k>=nz)return -1;
    return (k*ny+j)*nx+i;
}
int here(V p){return cell(tile(p.x,-528),tile(p.y,-1000),tile(p.z,-24));}
void index(int id){
    const Fixture &f=fixtures[id];
    V p=f.pos; float r=f.radius;
    for(int k=tile(p.z-r,-24);k<=tile(p.z+r,-24);++k)
    for(int j=tile(p.y-r,-1000);j<=tile(p.y+r,-1000);++j)
    for(int i=tile(p.x-r,-528);i<=tile(p.x+r,-528);++i){
        int idc=cell(i,j,k);
        if(idc>=0)bins[idc].push_back(id);
    }
}
}
void lights(const char *file){
    std::ifstream src(file);
    if(!src)throw std::runtime_error("No fixture list");
    fixtures.clear(); Rooms::bins.clear(); Rooms::bins.resize(Rooms::nx*Rooms::ny*Rooms::nz);
    std::string line;
    while(std::getline(src,line)){
        if(line.empty()||line.front()=='#')continue;
        std::istringstream row(line);Fixture f{};
        if(!(row>>f.pos.x>>f.pos.y>>f.pos.z>>f.rgb.x>>f.rgb.y>>f.rgb.z>>f.radius))
            throw std::runtime_error("Malformed light");
        row>>std::ws;
        if(!row.eof()&&!(row>>f.axis.x>>f.axis.y>>f.axis.z>>f.cone))throw std::runtime_error("Light direction");
        if(!(f.radius>0&&f.radius<42)||Rooms::here(f.pos)<0)throw std::runtime_error("Fixture bounds");
        fixtures.push_back(f);
        Rooms::index(int(fixtures.size()-1));
    }
    fprintf(stderr,"Fixtures %zu\n",fixtures.size());
}

// Cache the *world* probes, never a view. A cache is valid only for the
// geometry & map inputs that produced it, see film.sh.
void skylight(const std::string& path){
    if(path.empty()){bake();return;}
    std::ifstream src(path,std::ios::binary);
    if(src){
        field.resize(NX*NY*NZ);
        src.read(reinterpret_cast<char*>(field.data()),std::streamsize(field.size()*sizeof(Bounce)));
        if(!src||src.peek()!=EOF)throw std::runtime_error("Probe cache size mismatch");
    }else{
        bake();
        std::ofstream out(path,std::ios::binary);
        out.write(reinterpret_cast<const char*>(field.data()),std::streamsize(field.size()*sizeof(Bounce)));
        if(!out)throw std::runtime_error("Probe cache write error");
    }
}

float shadow(V o,V d,float t){
    RTCRay rq{o.x,o.y,o.z,.0015f,d.x,d.y,d.z,breeze,t,~0u,0,0};
    rtcOccluded1(scene,&rq);
    return rq.tfar>=0?1.f:0.f;
}

V interiorLight(Material m,V pos,V n){
    V total{};
    int cell=Rooms::here(pos);
    if(cell<0)return total;
    for(int i:Rooms::bins[cell]){
        const auto &f=fixtures[i];
        V r=f.pos-pos;
        float r2=dot(r,r);
        if(r2>sq(f.radius))continue;
        float l=sqrtf(max(.001f,r2));V dir=r*(1/l);
        float incidence=dot(n,dir);
        float intensity=(.051f+.949f*sat(incidence))*fade((f.radius-l)*.47f);
        if(f.cone>=-1.f){
            float aim=-dot(f.axis,dir);
            float gain=f.cone<0.f?.22f+.78f*sat(aim):.013f+.987f*fade((aim-f.cone)/max(.01f,(1-f.cone)*.66f));
            intensity*=gain;
        }
        if(intensity<=.0001f)continue;
        float view=incidence<0?0.f:shadow(pos+n*.004f,dir,max(.003f,l-.338f));
        total=total+f.rgb*((.117f+.883f*view)*intensity/(.97f+r2));
    }
    return total*m.color;
}

constexpr float FAR06=7600.f;
inline V worldNormal(const RTCRayHit& q,V dir){
    auto &inst=refs[q.hit.instID[0]];
    V g={q.hit.Ng_x,q.hit.Ng_y,q.hit.Ng_z};
    V n=unit({dot(g,inst.norm[0]),dot(g,inst.norm[1]),dot(g,inst.norm[2])});
    return dot(n,dir)>0?n*(-1):n;
}

// Additional surface responses, in linear light. All use the actual sun
// visibility and the same probe field as the earlier architecture palette.
V publicSurface(Material m,V p,V n,float t,V d,float direct){
    if(m.mode<20)return surface(m,p,n,t,d,direct);
    float a=.98743f*p.x+.15805f*p.y;
    float b=.98743f*p.y-.15805f*p.x;
    float h=sat(dot(unit(sun-d),n)),view=1.f+dot(n,d);
    V c=m.color;
    if(m.mode==20){
        float bloom=noise(7.f*a+2.13f*b,8.12f*p.z-4.6f*b);
        float rough=noise(22.f*b-1.7f*a,26.f*p.z+4.f*a);
        float oxide=fade(4.3f*(bloom+.23f*rough-.625f));
        m.color=mix(c,V{.11f,.175f,.14f},.32f*oxide);
        V l=surface(m,p,n,t,d,direct);
        float edge=.053f+.233f*sq(view);
        V gloss=V{.093f,.127f,.154f};
        if(t<56)gloss=mix(gloss,reflection(p,n,d),.674f);
        return l*1.14f+m.color*(.095f+.046f*rough)+gloss*edge+
               V{1,.911f,.77f}*(.315f*direct*powf(h,59.f));
    }
    if(m.mode==21){
        float seam=noise(a*5.3f+p.z,b*5.3f-p.z),grit=noise(a*58.f,b*58.f);
        return surface(m,p,n,t,d,direct)*(.92f+.089f*seam+.076f*grit)
              +V{1.f,.92f,.86f}*(.063f*powf(h,27.f)*direct);
    }
    if(m.mode==22){
        float grain=noise(a*6.57f-p.z,b*5.23f+p.z*4.731f);
        float scab=noise(a*15.f+b*7.f+p.z,p.z*12.f-b*24.f);
        float cast=fade((grain+.21f*scab-.56f)*9);
        m.color=m.color*((c.x>.48f?.83f:.686f)+.432f*cast+.115f*scab);
        return surface(m,p,n,t,d,direct);
    }
    if(m.mode==23){
        float damp=fade(2.16f*(noise(a*.317f,b*.285f)+noise(a*.77f,b*1.56f)*.16f-.39f));
        float tracks=.88f+.142f*noise(a*4.73f,b*.47f)+.137f*(noise(a*39.f,b*51.f)-.5f);
        // Narrow near-specular lobes in the damp tree shadow.
        V color=surface(m,p,n,t,d,direct)*(tracks*(1.13f-.292f*damp));
        if(damp>.015f && t<37.f){
            float amount=(.009f+.127f*sq(view))*damp*fade((37.f-t)*.096f);
            V normal=unit(n+V{noise(a*43,b*49)-.5f,noise(b*16,a*21)-.5f,0}*.039f);
            color=mix(color,reflection(p,normal,d),amount);
        }
        return color;
    }
    if(m.mode==24){
        // Fired square brick faces are already laid out in the mesh.
        return surface(m,p,n,t,d,direct)*(1.17f+.14f*noise(a*18,p.z*11))+c*.024f;
    }
    if(m.mode==25){
        V base=surface(m,p,n,t,d,direct);
        return t>98?base:mix(base,reflection(p,n,d),.104f+.38f*sq(view));
    }
    if(m.mode==26){
        return surface(m,p,n,t,d,direct)+c*V{.312f,.153f,.112f}
                          +V{1,.68f,.53f}*(.71f*direct*powf(h,33.f));
    }
    return surface(m,p,n,t,d,direct);
}

Pixel urbanRay(V eye,V dir,float ax,float ay){
    auto q=trace(eye,dir,FAR06);
    V reflected{};
    float offset=0,through=1.f;
    // Thin transparent glazing, e.g. the library portal, transmits straight
    // sight lines. Glass/water reflections use the same 3D geometry.
    for(int layer=0;layer<8 && q.hit.geomID!=RTC_INVALID_GEOMETRY_ID && mat(q).mode==19;++layer){
        offset+=q.ray.tfar;
        V pos=eye+dir*offset,n=worldNormal(q,dir);
        float a=.023f+.223f*sq(1+dot(n,dir));
        reflected=reflected+reflection(pos,n,dir)*(through*a);
        through*=.989f-a;
        offset+=.002f;
        q=trace(eye+dir*offset,dir,FAR06);
    }
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID){
        V c=sky(dir);
        if(dir.z<.02f)c=mix(c,mist*.945f,fade((.02f-dir.z)*15));
        return {eye+dir*FAR06,{},c*through+reflected,FAR06};
    }
    float t=q.ray.tfar+offset;
    V p=eye+dir*t;
    V n=worldNormal(q,dir);
    auto m=mat(q);
    float lit=0;
    if(dot(n,sun)>0||m.mode==1){
        V origin=p+n*(dot(n,sun)>0?.0014f:-.0014f);
        V ray=unit(sun+V{.0081f*ax,.0081f*ay,.0039f*(ax+ay)});
        lit=shadow(origin,ray,t<160?206.f:582.f);
    }
    V c=publicSurface(m,p,n,t,dir,lit);
    if(m.mode==1){
        // Transmitted sunlight filters through the canopy at grazing angles.
        float rim=powf(sat(dot(dir,sun)),5.f);
        float tint=1.f+.237f*(noise(p.x*1.6f+p.z,p.y*2.47f)-.5f);
        c=c*tint+m.color*V{1.08f,1.f,.55f}*((.09f+.48f*rim)*lit+.041f);
    }
    if(t<46.f && m.mode!=1 && m.mode!=8 && !fixtures.empty())
        c=c+interiorLight(m,p,n)*fade((46.f-t)*.067f);
    if(m.mode==14 && t>=58){
        float band=noise(.044f*p.x,.045f*p.y+.93f*p.z);
        c=c*(.958f+.097f*band);
    }
    return {p,n,c*through+reflected,t};
}

V ambient(const vector<Pixel>& buf,int w,int h,int x,int y,const Lens& a){
    auto &p=buf[y*w+x];
    V c=p.c;
    if(p.dist>=FAR06)return c;
    if(p.dist<175.f){
        const int disc[][2]={{1,0},{-1,0},{0,1},{0,-1},{2,2},{-2,2},{2,-2},{-2,-2},
            {6,2},{-6,-2},{-2,6},{2,-6},{7,-8},{-7,8},{8,7},{-8,-7},{18,0},{-18,0},{0,18},{0,-18}};
        float occ=0,weight=0;
        for(auto &d:disc){
            int u=x+d[0],v=y+d[1];
            if(u<0||v<0||u>=w||v>=h)continue;
            weight+=1;
            const Pixel &o=buf[v*w+u];
            if(fabsf(p.dist-o.dist)>2.4f)continue;
            V delta=o.pos-p.pos;
            float r2=dot(delta,delta);
            occ+=sat(dot(delta,p.n)/sqrtf(r2+1.e-6f)-.032f)/(1+r2*1.26f);
        }
        c=c*max(.28f,1-2.19f*occ/max(1.f,weight));
    }
    // Ground-level haze is less pronounced on down-looking views. No cutoff
    // at the far end of the campus or where the old ground plane terminated.
    float falloff=.00048f;
    float aerial=sat((a.eye.z-25.f)*.005f);
    float distance=max(0.f,p.dist-max(0.f,(a.eye.z-p.pos.z)*.61f));
    float phase=fade((distance-1050.f)/1800.f);
    float opacity=1-expf(-falloff*distance*(1-.21f*aerial)-phase*2.71f);
    return mix(c,mist*V{.855f,.905f,.957f},opacity);
}

void illuminate(const Shot& v,float time){
    seconds=time;
    cloud=1.f+.056f*sinf(seconds*.16f)+.035f*sinf(seconds*.36f);
    float a=fade((v.eye.y+15.f)*.3f)*fade((16.f-fabsf(v.eye.x))*.23f)*fade((7.f-v.eye.z)*.51f);
    exposure=1.067f+.178f*a;
    breeze=.50f+.27f*sinf(seconds*2.26f)+.14f*sinf(seconds*.93f)+.072f*sinf(seconds*3.4f);
}

void evaluate(const Lens& a,int w,int h,float jx,float jy,float ax,float ay,
              vector<Pixel>& buf,vector<History>& lit){
    // Negative lens is the horizontal width of an orthographic exposure.
    // The Blender metric camera and the target remain in the same space.
    const bool ortho=a.focal<0;
    float unitPixel=ortho?-36.f*a.focal/(w*w):1.f/a.focal;
    footprint=ortho?unitPixel/65.f:unitPixel;
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<h;++y){
        V row=(ortho?a.eye:a.fwd)+a.up*((h*.5f-y-.5f-jy)*unitPixel);
        for(int x=0;x<w;++x){
            V u=row+a.right*((x+.5f+jx-w*.5f)*unitPixel);
            buf[y*w+x]=ortho?urbanRay(u,a.fwd,ax,ay):urbanRay(a.eye,unit(u),ax,ay);
        }
    }
    #pragma omp parallel for
    for(int y=0;y<h;++y)for(int x=0;x<w;++x){
        int i=y*w+x;
        lit[i]={ambient(buf,w,h,x,y,a),buf[i].dist};
    }
}

void still(const Shot& shot,int w,int h,int passes){
    vector<V> color(w*h);
    vector<Pixel> buf(w*h);
    vector<History> lit(w*h);
    illuminate(shot,0);
    Lens a(shot,w);
    for(int i=0;i<passes;i++){
        float jx=passes==1?0:(i+.5f)/passes-.5f;
        float jy=passes==1?0:fract(.5f+(i-(passes-1)*.5f)*.61803399f)-.5f;
        float b=passes==1?0:sqrtf((i+.5f)/passes);
        evaluate(a,w,h,jx,jy,cosf(i*2.399963f)*b,sinf(i*2.399963f)*b,buf,lit);
        #pragma omp parallel for
        for(int p=0;p<w*h;p++){
            V c=lit[p].rgb;
            color[p]=color[p]+V{min(c.x,3.75f),min(c.y,3.75f),min(c.z,3.75f)};
        }
    }
    vector<uint8_t> rgb(w*h*3);
    #pragma omp parallel for
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=y*w+x;
        float vig=1-.398f*(sq((x+.5f)/w-.5f)+sq((y+.5f-.5f*h)/w));
        V c=color[i]*(vig/passes);
        rgb[i*3]=tone(c.x);rgb[i*3+1]=tone(c.y);rgb[i*3+2]=tone(c.z);
    }
    if(fwrite(rgb.data(),1,rgb.size(),stdout)!=rgb.size())throw std::runtime_error("Image stream failed");
}
