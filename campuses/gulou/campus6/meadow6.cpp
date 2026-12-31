// Summer lawn, a small separate reconstruction experiment at W47.
// Trace a finite solar disc, sky rays, one diffuse bounce and glass.
// Does not read the daylight probe cache, plate images or movie composites.
#include "gardenlayer6.hpp"
#include "wardrobe6.hpp"
namespace Summer6{
constexpr float PI=3.141592654f;
struct Weather{
    V key,right,up,sunTint,skyTint;
    float haze;
    bool varnish=false;
    Weather(float a,float b,float power,float ambient,float fog){
        float az=a*PI/180.f+.158716f;
        float el=b*PI/180.f;
        key={-sinf(az)*cosf(el),cosf(az)*cosf(el),sinf(el)};
        right={cosf(az),sinf(az),0};
        up={sinf(az)*sinf(el),-cosf(az)*sinf(el),cosf(el)};
        sunTint=V{1.f,.894f,.767f}*power;
        skyTint=V{.538f,.717f,1.f}*ambient;
        haze=fog;
    }
    V domeColour(V d)const{
        float a=1.f-sat(dot(d,key)),h=sat(d.z);
        // A clear blue eastern sky. Prefer a high, nearly level belt
        // of saturation above the horizon, fading towards the solar disc.
        V blue=varnish?V{.122f,.331f,1.323f}:V{.138f,.391f,1.215f};
        V m=mix(V{1.289f,1.934f,2.935f},blue,fade(sqrtf(h)*1.265f));
        float tint=powf(1.f-h,6.f);
        m=m+V{.224f,.143f,.098f}*tint;
        m=m+V{.564f,.546f,.391f}*powf(sat(.37f+.797f*dot(d,key)),3.f);
        V l=V{1.f,.794f,.581f}*(.17f/(.21f+8.f*a)+.0072f/(.00027f+a));
        float shift=noise(d.x*4.73f+d.z*1.4f,d.y*2.5f);
        return m*(.89f+.039f*shift)+l;
    }
    V air(V c,V dir,float t)const{
        float x=t*(.00013f+.00063f*fade((t-86.f)*.00186f));
        x+=5.18f*fade((t-915.f)*.0013f);
        float toward=powf(sat(dot(key,dir)),3.f);
        V scatter=mix(V{.37f,.669f,1.69f},V{1.11f,.883f,.688f},toward);
        return mix(c,scatter,1.f-expf(-x*haze));
    }
};
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline V hemi(V n,float q,float s){
    V x=fabsf(n.z)<.97f?unit(V{n.y,-n.x,0}):unit(V{0,n.z,-n.y});
    V y=cross(n,x);
    return n*sqrtf(1.f-q)+(x*cosf(s)+y*sinf(s))*sqrtf(q);
}
inline void dye(Material& m,V p,float t,V n){
    V a=m.color;
    const int k=m.mode;
    if(k==1){
        // Map yellow ochres back to green. Keep variation in living leaves,
        // fades in the older parts of the vine and the dark twig interiors.
        float y=.297f*a.x+.61f*a.y+.093f*a.z;
        float h=.11f+.76f*noise(p.x*.83f+p.y*.91f,p.z*1.3f)+.23f*noise(p.z*3.9f,p.x*4.8f+p.y*4.f);
        float v=.022f+.92f*min(.29f,y);
        m.color=mix(V{.166f,.594f,.101f},V{.664f,1.004f,.103f},h)*v;
    }else if(k==37){
        float shoot=noise(1.17f*p.x+2.43f*p.y,p.z*1.49f);
        m.color=a*(.61f+.87f*shoot);
    }else if(k==5){
        float pat=.356f*noise(p.x*1.9f,p.y*2.37f)+.644f*noise(p.x*.63f,p.y*.855f);
        float grain=noise(47.3f*p.x,48.9f*p.y);
        m.color=V{.092f,.181f,.029f}*(.476f+.72f*pat+.26f*grain);
    }else if(k==35||k==36||k==11){
        float pat=noise(1.774f*p.x,1.313f*p.y);
        float fine=noise(44.8f*p.x+1.17f*p.y,37.65f*p.y);
        float dirt=noise(9.372f*p.x+2.735f*p.z,p.y*11.32f);
        float grime=.892f+.096f*pat+.068f*fine+.051f*dirt;
        V v=uvw(p);
        if(k==35){
            float edge=fabsf(v.x+.263f-.005f*(v.y+63.f));
            grime*=1.f-.117f*fade((edge-1.71f)*3.f);
            float loss=fade((edge-1.815f)*6.366f)*fade((.207f-dirt)*6.74f);
            grime*=1.f-.51f*loss;
        }
        m.color=(k==11?V{.39f,.373f,.319f}:k==35?V{.321f,.311f,.291f}:a)*grime;
    }else if(k==10||k==9||k==3||k==12||k==21||k==22||k==17){
        float u=fabsf(n.y)>fabsf(n.x)?p.x:p.y;
        float v=fabsf(n.z)>.72f?p.x+p.y:p.z;
        float pat=noise(u*.846f,v*1.734f);
        float fine=noise(u*5.65f,v*7.03f);
        m.color=a*(.677f+.35f*pat+.243f*fine);
    }else if(k==0&&t<37.f){
        float pat=noise(26.58f*p.x+p.y*31.23f,p.z*31.63f);
        m.color=a*(.926f+pat*.137f);
    }else if(k>=41&&k<=44)Dress6::linen(m,p,t);
}
inline bool leaves(const Material& m){return m.mode==1||m.mode==18;}
inline float keyVisibility(V p,V n,V wi,Material m){
    bool ok=leaves(m);
    float nu=dot(wi,n);
    if(!ok&&nu<=0.f)return 0;
    V off=p+n*(nu>0?.0013f:-.0013f);
    return shadow(off,wi,532.f);
}
inline V sunTerm(V p,V n,V wi,const Material& m,V albedo){
    float v=dot(wi,n);
    float c=leaves(m)?.84f*fabsf(v)+.06f:sat(v);
    if(c<.0004f)return {};
    return albedo*(c*keyVisibility(p,n,wi,m));
}
inline V secondary(V start,V d,V wi,const Weather& e,bool spec){
    auto q=trace(start,d,spec?476.f:29.f);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID){
        if(spec)return d.z<0.f?e.skyTint*.113f:e.domeColour(d);
        return e.skyTint*(.37f+.83f*sat(.49f+d.z*.70f));
    }
    Material matl=mat(q);
    V p=start+d*q.ray.tfar;
    V n=worldNormal(q,d);
    dye(matl,p,q.ray.tfar,n);
    V c=sunTerm(p,n,wi,matl,matl.color)*e.sunTint+matl.color*e.skyTint*(.31f+.21f*n.z);
    if(leaves(matl))c=c+e.skyTint*V{.049f,.097f,.022f};
    return spec?e.air(c,d,q.ray.tfar):crop6(c,.0f,.573f);
}
// Rough gloss on folded enamel. Trace the reflected ray so that the
// ridges and adjacent leaves can interrupt it like any other sky path.
inline V lacquer(const Weather& e,V wi,V d,V p,V n,V geom,V alb,float u,float phi,
                 float visible,float facing,float edge,float hot){
    V gloss=d-n*(2.f*dot(n,d));
    V rough=unit(gloss+hemi(n,u,phi)*.237f);
    V scene=secondary(p+geom*.003f,dot(rough,geom)>.0f?rough:gloss,wi,e,true);
    float fr=.048f+.952f*powf(edge,5.f);
    V paint=alb*V{.472f,.151f,.099f};
    float a=.341f;
    float D=sq(a)/max(.0002f,sq(1.f+sq(hot)*(sq(a)-1.f)));
    float G=sat(facing)/(sat(facing)*.824f+.176f);
    float key=visible*D*G/(4.f*((1.f-edge)*.824f+.176f));
    return (scene+e.sunTint*key)*(V{fr,fr,fr}+paint);
}
struct Hit{
    V energy{};
    V bounce{};
    V n{};
    V albedo{};
    float z=FAR06;
};
inline Hit capture(const Weather& e,V o,V d,V wi,float hemiR,float hemiA){
    auto q=trace(o,d,FAR06);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return {e.domeColour(d)};
    float t=q.ray.tfar;
    V p=o+d*t;
    V geom=worldNormal(q,d);
    auto m=mat(q);V n=geom;
    Finish6::shade(q,m,n,p,d,t);
    dye(m,p,t,n);
#ifdef NJU_PATINA6
    auto brdf=Patina6::patina(q,m,n,p,d,t);
#endif
    int k=m.mode;
    bool organic=leaves(m);
    float edge=sat(1.f+dot(n,d));
    V alb=m.color;
    float facing=dot(n,wi);
    float direct=keyVisibility(p,geom,wi,m);
    float nu=sat(facing);
    float hot=sat(dot(n,unit(wi-d)));
    V sky=e.skyTint*(.071f+.044f*n.z);
    float nearby=(t<44.f&&k!=1&&k!=5&&k!=18&&k<41)?
        Dress6::contact(p,geom,hemiA,hemiR):1.f;
    sky=sky*nearby;
    V shine{};
    if(organic){
        nu=.837f*fabsf(facing)+.074f;
        if(facing<0)alb=alb*V{1.13f,1.19f,.71f};
        shine=V{.762f,.863f,.584f}*(.118f*powf(hot,24.f)*direct);
        if(e.varnish){
            // Late-summer leaf pigments, strongest on the sunny face.
            alb=alb*mix(V{1.09f,1.012f,.865f},V{1.283f,.936f,.747f},direct);
            shine=shine*.74f;
        }
    }else if(k==26||k==6||k==15){
        shine=V{1.f,.631f,.312f}*(.278f*powf(hot,37.f)*direct);
    }else if(k==10){
        shine=V{.153f,.212f,.345f}*(.023f+.279f*sq(edge))+
              V{1,.924f,.816f}*(.26f*powf(hot,54.f)*direct);
    }else if(k==35)shine=e.sunTint*(direct*.094f*powf(hot,17.f));
    else if(k>=41&&k<=44)shine=Dress6::glancing(k,e.sunTint,e.skyTint,direct,nu,hot,edge);
#ifdef NJU_PATINA6
    shine=shine*.422f+brdf.spec(n,d,wi,e.sunTint,direct);
#endif
    if(e.varnish){
        if(k==26){
            // A faded red base under the clear coat. Keep the roof and the
            // star in the same sunlight, even on the two shadowed points.
            alb=alb*V{1.24f,1.203f,1.239f};
            shine=lacquer(e,wi,d,p,n,geom,alb,hemiR,hemiA,direct,facing,edge,hot);
        }
        if(k==10){
            // Retain highlight detail along the tile ribs. The old clay
            // absorbs more blue than the clean glass next to the roof.
            alb=alb*V{.92f,.792f,.508f};
            shine=shine*V{.896f,.811f,.646f};
        }
        if(k==35)alb=alb*V{.911f,.877f,.832f};
        if(k==5||k==18)alb=alb*V{1.435f,1.141f,.965f};
        if(k==0&&alb.x>.5f&&alb.y>.42f&&alb.z>.38f)
            shine=shine+e.sunTint*(direct*(.038f+.41f*powf(hot,12.f)));
    }
    V total=alb*(sky+e.sunTint*(direct*nu))+shine;
    float diffuse=.93f;
    if(k==2||k==19||k==27){
        V reflected=secondary(p+geom*.0035f,d-n*(2*dot(n,d)),wi,e,true);
        float f=sat(.075f+.831f*powf(edge,4.3f));
        float f0=k==27?.227f:.098f;
        if(e.varnish){
            f0+=.062f*direct;
            // The narrow sash windows beneath deep eaves see less sky.
            // Use a short upper-hemisphere ray to estimate exposure.
            V local=uvw(p);
            if(t<120.f&&fabsf(local.x)<5.3f&&local.y<-10.f&&local.y>-12.f&&p.z>9.f){
                V q=unit(hemi(n,hemiR,hemiA)+V{0,0,.894f});
                float open=shadow(p+geom*.003f,q,2.82f);
                reflected=reflected*V{.45f,.436f,.346f}*(.59f+.86f*open);
                alb=alb*.67f;
            }
        }
        total=reflected*(f0+f*.67f)+alb*(.087f+.086f*nu*direct);
        diffuse=.081f;
    }else if(k==8){total=total+alb*.063f;}
    // Use cosine-weighted sky visibility and one diffuse bounce. Surface
    // colour is multiplied only after evaluating the incoming radiance.
    V ray=hemi(n,hemiR,hemiA);
    V bounce=ray.z<-.38f?e.skyTint*.155f:e.skyTint*.461f;
    if(t<206.f)bounce=secondary(p+geom*(dot(ray,geom)>0?.0024f:-.0024f),ray,wi,e,false);
    else bounce=e.skyTint*(.574f+.271f*n.z);
    if(k==18||k==5){
        // Transmission between neighbouring grass blades. A dense
        // tuft remains green in open shade even with an occluded sky.
        bounce=bounce*.73f+e.skyTint*V{.393f,.635f,.327f};
    }else if(organic)bounce=bounce*.576f+e.skyTint*.169f;
    else if(k==35||k==36)bounce=bounce*.93f+e.skyTint*.056f;
    else if(k==37)bounce=bounce*.229f;
    else if(t<37.f&&(k==0||(k>=41&&k<=44)))bounce=bounce+e.skyTint*.112f;
    bounce=bounce*nearby;
    float transmission=1.f-sat(e.air({},d,t).z*.954f);
    return {e.air(total,d,t),bounce*(diffuse*transmission),n,alb,t};
}

void expose(const Gate6& gate,int w,int h,int count,int index,Weather env,
            int x0=0,int y0=0,int x1=0,int y1=0){
    if(!x1&&!y1){x1=w;y1=h;}
    if(x0<0||x1>w||x0>=x1||y0<0||y1>h||y0>=y1)throw std::runtime_error("Crop");
    Lens camera(gate.pose,w);
    illuminate(gate.pose,0);
    breeze=.5f;footprint=1.f/camera.focal;
    vector<V> hdr(w*h),bounce(w*h),albedo(w*h),n(w*h);
    vector<float> depth(w*h,FAR06);
    float pupil=gate.pose.lens*.0005f/max(gate.aperture,.4f);
    for(int sample=0;sample<count;sample++){
        float ox=count==1?0.f:(sample+.5f)/count-.5f;
        float oy=count==1?0.f:fract(.5f+(sample-.5f*(count-1))*.618033989f)-.5f;
        float r=sqrtf(fract((sample+.5f)*.56984029f));
        float a=sample*2.399963f;
        float radius=.00466f*sqrtf(fract((sample+.5f)*.80551817f));
        float azi=sample*3.87423f;
        V wi=unit(env.key+env.right*(radius*cosf(azi))+env.up*(radius*sinf(azi)));
        V shift=(camera.right*cosf(a)+camera.up*sinf(a))*(pupil*r);
        V origin=camera.eye+shift;
        V f=camera.fwd-shift*(1.f/gate.focus);
        #pragma omp parallel for schedule(dynamic,2)
        for(int y=y0;y<y1;y++){
            V row=f+camera.up*((.5f*h-y-.5f-oy)/camera.focal);
            for(int x=x0;x<x1;x++){
                int j=w*y+x;
                V d=unit(row+camera.right*((x+.5f+ox-.5f*w)/camera.focal));
                float u=fract(hash(x+1857,y-47)+sample*.75487766f);
                float v=fract(hash(x-2366,y+3573)+sample*.56984029f);
                auto point=capture(env,origin,d,wi,u,2.f*PI*v);
                float inv=1.f/count;
                hdr[j]=hdr[j]+point.energy*inv;
                // Separate indirect light from geometry. Only use the
                // filter when all samples agree on the material and depth.
                bounce[j]=bounce[j]+point.bounce*inv;
                albedo[j]=albedo[j]+point.albedo*inv;
                int middle=(count-1)/2;
                if(sample==middle){depth[j]=point.z;n[j]=point.n;}
            }
        }
        if(!sample||sample+1==count||(sample+1)%4==0)
            fprintf(stderr,"Summer %d  %d/%d at %.3f s\n",index,sample+1,count,omp_get_wtime());
    }
    #pragma omp parallel for
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int j=w*y+x;
        if(depth[j]>=FAR06)continue;
        float scale=1.f;
        V gather=bounce[j];
        for(int r=-2;r<=2;r++)for(int s=-2;s<=2;s++){
            if(!(r||s)||x+s<0||x+s>=w||y+r<0||y+r>=h)continue;
            int at=j+w*r+s;
            if(fabsf(depth[j]-depth[at])>depth[j]*.018f+.007f)continue;
            float c=dot(n[j],n[at]);
            float wgt=(.36f+.64f*sat(c))*expf(-.307f*(r*r+s*s)-12.f*len(albedo[at]-albedo[j]));
            gather=gather+bounce[at]*wgt;
            scale+=wgt;
        }
        hdr[j]=hdr[j]+albedo[j]*(gather*(1.f/scale));
    }
    Stock6 film;
    film.stops=gate.stop;film.saturation=gate.density;film.temperature=gate.white;
    film.diffusion=.93f;film.grain=.29f;film.vignette=.335f;
    auto rgb=film.print(hdr,w,h,index);
    if(fwrite(rgb.data(),1,rgb.size(),stdout)!=rgb.size()||fflush(stdout))
        throw std::runtime_error("Summer camera stream");
}
}
#ifndef NJU_LAWN_LIBRARY
int main(int argc,char**argv){
    if(argc!=7&&argc!=11){
        fprintf(stderr,"meadow6 stage accessory path.txt width height samples [left top right bottom]\n");return 1;
    }
    namespace fs=std::filesystem;
    fs::path base(argv[1]);
    int w=std::stoi(argv[4]),h=std::stoi(argv[5]),n=std::stoi(argv[6]);
    if(w<64||h<48||w>5120||h>4096||n<1||n>256)return 2;
    std::ifstream path(argv[3]);
    if(!path)return 3;
    load((base/"survey.geo").c_str());
    Finish6::read((base/"film.bin").c_str());
    size_t baseMesh=meshes.size();
    Summer6::plants(argv[2]);
    Dress6::prepare(baseMesh);
    int rect[4]={0,0,w,h};
    if(argc==11)for(int j=0;j<4;j++)rect[j]=std::stoi(argv[7+j]);
    Gate6 gate;int i=0;
    while(camera6(path,gate)){
        std::string line;if(!std::getline(path,line))return 4;
        std::istringstream values(line);float a,b,k,f,t;
        if(!(values>>a>>b>>k>>f>>t))return 5;
        Summer6::Weather light(a,b,k,f,t);
        std::string version,unused;
        if(values>>version){
            if(version!="varnish"||values>>unused)throw std::runtime_error("Weather finish");
            light.varnish=true;
            fprintf(stderr,"Sky and lacquer reflections enabled\n");
        }
        Summer6::expose(gate,w,h,n,i++,light,rect[0],rect[1],rect[2],rect[3]);
    }
    rtcReleaseScene(scene);rtcReleaseDevice(dev);
    return i==0?6:0;
}
#endif
