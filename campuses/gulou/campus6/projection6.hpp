// Slide light in the auditorium. The physical screen instance and its two
// world basis vectors define registration. The beam is clipped by the first
// visible point on each camera ray and the opaque edges of the aperture.
#pragma once
namespace Negative6 {
namespace Projection6 {
struct Tray{
    int index=-1,w=0,h=0,first=0,change=0,stop=0;
    V centre{},right{},up{},lamp{};
    float width=0,height=0;
    vector<V> images[2];
    Tray(){
        const char* file=std::getenv("NJU_PROJECTION");
        if(!file||!*file)return;
        static_assert(sizeof(int)==4&&sizeof(V)==12);
        std::ifstream fd(file,std::ios::binary);
        fd.exceptions(std::ios::failbit|std::ios::badbit);
        char header[8];fd.read(header,8);
        if(std::string(header,8)!="SLIDES06")throw std::runtime_error("Slide tray");
        auto read=[&](auto& item){fd.read(reinterpret_cast<char*>(&item),sizeof(item));};
        read(index);read(w);read(h);read(first);read(change);read(stop);
        read(centre);read(right);read(up);read(lamp);read(width);read(height);
        if(index<0||size_t(index)>=refs.size()||w<2||w>4096||h<2||h>4096||
            width<=0.f||height<=0.f||change<=first||change>=stop)
            throw std::runtime_error("Slide data");
        for(auto& a:images){
            a.resize(w*h);
            fd.read(reinterpret_cast<char*>(a.data()),sizeof(V)*a.size());
        }
        fprintf(stderr,"Projector %dx%d. Screen %d. Frames [%d,%d)\n",w,h,index,first,stop);
    }
    V slide(float u,float v,int j)const{
        u=sat(u)*(w-1);v=sat(v)*(h-1);
        int x=min(w-2,int(u)),y=min(h-2,int(v));
        const V* p=&images[j][w*y+x];
        return mix(mix(p[0],p[1],u-x),mix(p[w],p[w+1],u-x),v-y);
    }
};
inline const Tray& tray(){static const Tray x;return x;}

struct Beam{
    const Tray& a;
    float on=0.f,dissolve=0.f,dist=1.f,run=0.f,lift=0.f;
    V along{};
    Beam(float seconds):a(tray()){
        float frame=seconds*24.f;
        if(a.index<0||frame<a.first||frame>=a.stop)return;
        on=fade((frame-a.first-21)*.02631579f);
        if(on==0)return;
        dissolve=fade((frame-a.change-28)*.03571429f);
        V span=a.centre-a.lamp;
        along=unit(span-a.right*dot(span,a.right)-a.up*dot(span,a.up));
        dist=dot(span,along);
        if(dist<.15f)throw std::runtime_error("Projector axis");
        run=dot(span,a.right)/dist;
        lift=dot(span,a.up)/dist;
    }
    inline V onScreen(V c,V p,V n)const{
        V q=p-a.centre;
        float u=dot(q,a.right)/a.width,v=dot(q,a.up)/a.height;
        // Leave a 2.25% safe border. The top roller shades the optical
        // field above v=0.4858. Reframe the slide, without stretching it.
        float edge=fade((.4775f-max(fabsf(u),fabsf(v)))*244);
        float gain=edge*(1.f-.511f*(u*u+v*v));
        V ray=a.lamp-p;
        float l=len(ray);
        ray=ray*(1.f/l);
        if(gain>.001f)gain*=shadow(p+n*.003f,ray,l-.108f);
        V first=a.slide(u/.955f+.5f,.5f-v/.955f,0);
        V next=a.slide(u/.955f+.5f,.5f-v/.955f,1);
        V colour=mix(first,next,dissolve)*gain;
        return mix(c,c*.05f+colour,on);
    }
    // Projector, fixed to the 3.90 m tier of the gallery in this edit.
    // All distances are measured from the front of its objective. Use
    // a small analytic prop here, with a matching editable rig in Blender.
    bool housing(V o,V d,float& length,V& normal,V& radiance)const{
        V p=o-a.lamp;
        const V ax[3]={along*-1.f,a.right,a.up};
        float eye[3]={dot(p,ax[0]),dot(p,ax[1]),dot(p,ax[2])};
        float ray[3]={dot(d,ax[0]),dot(d,ax[1]),dot(d,ax[2])};
        if(eye[0]>=-.02f||ray[0]<.02f)return false;
        float face=-eye[0]/ray[0];
        if(face>length)return false;
        float u=eye[1]+face*ray[1],v=eye[2]+face*ray[2];
        if(fabsf(u)>.68f||v>.66f||v< -2.3f)return false;
        const float r2=u*u+v*v;
        if(r2<.069f*.069f){
            float intensity=r2<.052f*.052f ? 4.1f+.9f*fade(1.f-r2*370.f):.027f;
            normal=along;length=face;
            radiance=V{1.f,.895f,.697f}*intensity;
            return true;
        }
        bool hit=false;
        auto box=[&](float x,float y,float z,float rx,float ry,float rz){
            float offset[3]={x,y,z},rad[3]={rx,ry,rz};
            float lo=0,hi=length;
            V n{};
            for(int k=0;k<3;k++){
                float c=offset[k]-eye[k];
                if(fabsf(ray[k])<.000001f){if(fabsf(c)>rad[k])return;continue;}
                float mid=c/ray[k],half=fabsf(rad[k]/ray[k]);
                if(mid-half>lo){lo=mid-half;n=ax[k]*(ray[k]>0?-1.f:1.f);}
                hi=min(hi,mid+half);
                if(hi<=lo)return;
            }
            length=lo;normal=n;hit=true;
            radiance=V{.013f,.014f,.015f}*(1.f+dot(a.up,n)*.626f);
        };
        box(.278f,0,.012f,.224f,.269f,.126f);
        box(.152f,0,-.132f,.134f,.231f,.018f);
        box(.152f,0,-.918f,.043f,.048f,.768f);
        box(.085f,0,-1.698f,.150f,.235f,.012f);
        // Face of the insulated ring behind the lens.
        box(.028f,0,0,.026f,.06f,.06f);
        return hit;
    }
    // Analytically integrate a dilute, single-scattering cone. This is a
    // short, finite beam between a lens and a rectangle in real space.
    inline V scatter(V o,V d,float length)const{
        const V p=o-a.lamp;
        float x=dot(p,along),r=dot(d,along),lo=0,hi=length;
        auto clip=[&](float v,float rate){
            if(fabsf(rate)<.000001f)return v>=0.f;
            float t=-v/rate;
            if(rate>0)lo=max(lo,t);else hi=min(hi,t);
            return hi>lo;
        };
        if(!clip(x-.061f,r)||!clip(dist-x,-r))return {};
        auto pair=[&](V axis,float offset,float side){
            float radius=side*.5f/dist;
            float a=dot(p,axis)-x*offset,b=dot(d,axis)-r*offset;
            return clip(x*radius+.03f+a,r*radius+b)&&clip(x*radius+.03f-a,r*radius-b);
        };
        if(!pair(a.right,run,a.width*.955f)||!pair(a.up,lift,a.height*.955f))return {};
        float near=max(1.3f,x+r*lo),far=max(1.3f,x+r*hi);
        float gain=(hi-lo)*min(8.f,dist*dist/(near*far));
        float phase=.96f+2.43f*sq(sat(-r));
        return V{1.f,.931f,.796f}*(min(.217f,gain*.000814f*phase)*on);
    }
};
}
}
