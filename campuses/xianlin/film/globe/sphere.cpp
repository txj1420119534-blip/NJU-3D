// Render a complete sphere from one three-dimensional eye per stop.
// Longitude 0 is grid north, 90 degrees east. The seam faces grid south.
// No perspective reprojection, crop stretching or patching from photographs.
#include "../resolve.hpp"

struct Wrapped {
    const vector<Sample>& image;
    int w, pad;
    const Sample& operator[](int n) const {
        int span = w + 2*pad;
        int x = n % span - pad;
        return image[n/span*w + (x<0 ? x+w : x>=w ? x-w : x)];
    }
};

struct Sphere {
    int w, h, margin;
    float rad;
    Glare glare;
    Display look;
    vector<Sample> raw;
    vector<V> rays;
    vector<u8> pixels;

    Sphere(int width, const char* path): w(width), h(w/2), rad(tau/w) {
        if (w < 256 || w > 8192 || w%16)
            throw std::runtime_error("Choose a multiple of 16 in [256,8192]");
        int shrink = w>=6656 ? 4 : w>=4608 && !(h%3) ? 3 : 2;
        margin = shrink*24;
        // Extend the glare convolution across the meridian. The support of
        // three separable passes is 3*(1+2+4) cells in either direction.
        glare.shrink = shrink;
        glare.w = (w+2*margin)/shrink;
        glare.h = h/shrink;
        for(auto a:{&glare.core,&glare.temp,&glare.near,&glare.far})
            a->resize(glare.w*glare.h);
        look.load(path);
        raw.resize(w*h);
        rays.resize(w*h);
        pixels.resize(3*w*h);
        for(int y=0;y<h;y++) for(int x=0;x<w;x++)
            rays[y*w+x]=direction(x+.5f,y+.5f);
    }

    V direction(float x,float y) const {
        float lon=(x-w*.5f)*rad, lat=(h*.5f-y)*rad;
        float ring=cosf(lat);
        return {sinf(lon)*ring,cosf(lon)*ring,sinf(lat)};
    }
    // Unproject depths along the real rays, including at the south seam.
    // Correct longitude offsets for the decreasing physical area near poles.
    float contact(int x,int y) const {
        int i=y*w+x;
        const Sample& s=raw[i];
        if (s.depth>1000.f || dot(s.normal,s.normal)<.01f) return 1.f;
        float step=rad*s.depth, radius=min(max(.37f,.097f*s.depth),2.1f+.012f*s.depth);
        float reach=min(52.f,radius/max(.0001f,step));
        if(reach<1.4f) return 1.f;
        V p=rays[i]*s.depth;
        float inv=1.f/max(.08f,cosf((h*.5f-y-.5f)*rad));
        float f=tau*fract(.754877666f*x+.56984029f*y);
        float a=cosf(f), b=sinf(f), obscured=0;
        constexpr int count=24;
        for(int n=0;n<count;n++){
            float r=1.2f+sq((n+.55f)/count)*reach;
            int u=x+std::lrintf(a*r*inv), v=y+std::lrintf(b*r);
            float c=-.737368878f*a-.67549029f*b;
            b=.67549029f*a-.737368878f*b;
            a=c;
            if(v<0){v=-v-1;u+=w/2;}
            if(v>=h){v=2*h-v-1;u+=w/2;}
            int j=v*w+((u%w+w)%w);
            if(abs(raw[j].depth-s.depth)>radius) continue;
            V q=rays[j]*raw[j].depth-p;
            float d=max(length(q),.0001f);
            float blocked=max(0.f,(dot(s.normal,q)-.14f*step)/d-.023f);
            obscured+=blocked*sq(sat(1.f-d/radius));
        }
        return 1.f-min(.416f,obscured*(1.84f/count));
    }
    void render(Transport& t,const Frame& f,int spp){
        t.footprint=rad;
        t.sun.set(f);
        t.fountain.animate(f.show(),f.time);
        t.stage.breeze(f.time);
        #pragma omp parallel for schedule(dynamic,1)
        for(int y=0;y<h;y++) for(int x=0;x<w;x++){
            int i=y*w+x;
            V sum={}, normal={};
            float closest=infinity;
            // Jitter a low-discrepancy pattern within, never across, a cell.
            u32 seed=hash(1513313u*i+871223u);
            for(int k=0;k<spp;k++){
                float a=(k+.5f)/spp;
                float b=radical(k,2)+.5f/spp;
                if(spp>1){
                    a=fract(a+rand01(seed+3));
                    b=fract(b+rand01(seed+18));
                }
                auto s=t.primary(f.eye,direction(x+a,y+b),seed+k*5345331u);
                if(s.depth<closest){normal=s.normal;closest=s.depth;}
                sum+=clamp(s.colour,.0f,12.f);
            }
            raw[i]={sum*(t.sun.ev/spp),closest,0,normal};
        }
        float bright=mix(.743f,.184f,smooth(f.day-1.7f));
        float glow=.061f+.042f*sat(f.day-1.f)+.057f*sat(f.day-2.f);
        glare.build(Wrapped{raw,w,margin},w+2*margin,h,bright);
        float nearest=infinity;
        #pragma omp parallel for schedule(static) reduction(min:nearest)
        for(int y=0;y<h;y++) for(int x=0;x<w;x++){
            int i=y*w+x;
            nearest=min(nearest,raw[i].depth);
            V q=glare.add(raw[i].colour,x+margin,y,glow,bright);
            float noise=.5f+(rand01(u32(i)*317u)-.5f)*.87f;
            V rgb=clamp(look.apply(q)*(255.f*contact(x,y))+white*noise,0.f,255.f);
            pixels[3*i]=u8(rgb.x);
            pixels[3*i+1]=u8(rgb.y);
            pixels[3*i+2]=u8(rgb.z);
        }
        fprintf(stderr,"nearest %.4f nadir %.4f ",nearest,raw[(h-1)*w+w/2].depth);
    }
};

int main(int argc,char** argv){
    try{
        if(argc<10){
            fprintf(stderr,"Usage: sphere STAGE MAPS LOOK GI PLUME REEL WIDTH SPP INDEX...\n");
            return 2;
        }
        Reel reel;
        reel.load(argv[6]);
        int width=std::stoi(argv[7]), spp=std::stoi(argv[8]);
        if(spp<1 || spp>128)throw std::runtime_error("Unexpected sample count");
        Sphere screen(width,argv[3]);
        Transport t;
        t.stage.load(argv[1],argv[2]);
        t.cache.prepare(t.stage,argv[4]);
        t.fountain.load(argv[5]);
        for(int a=9;a<argc;a++){
            int i=std::stoi(argv[a]);
            const Frame& shot=reel.views.at(i);
            if(!reel.ids.empty())
                t.stage.move(reel.ids,&reel.poses[reel.ids.size()*i],shot.actors());
            double start=omp_get_wtime();
            screen.render(t,shot,spp);
            if(fwrite(screen.pixels.data(),1,screen.pixels.size(),stdout)!=screen.pixels.size())
                throw std::runtime_error("Cannot write image");
            fprintf(stderr,"index %d seconds %.3f\n",i,omp_get_wtime()-start);
        }
        return fflush(stdout)==0 ? 0 : 1;
    }catch(const std::exception& e){
        fprintf(stderr,"Sphere stopped: %s\n",e.what());
        return 1;
    }
}
