// Shared between backlit stills and the moving road camera.
#pragma once
namespace Mist6 {
constexpr float reach=86.f;
struct Path {
    float lost=0.f,direct=0.f;
    Path operator+(Path b) const {return {lost+b.lost,direct+b.direct};}
    Path operator*(float v) const {return {lost*v,direct*v};}
};
inline Path blend(Path a,Path b,float u){return a*(1.f-u)+b*u;}
struct Air {
    vector<Path> tab;
    int cols,rows,n;
    float px,py;
    explicit Air(const Frame6& film,float density,int cells,int count){
        const auto& lens=film.lens;
        n=count;cols=cells+1;
        rows=1+max(8,int(.5f+cells*(float(film.h)/film.w)));
        px=float(cols-1)/film.w;py=float(rows-1)/film.h;
        tab.resize(size_t(rows)*cols*(n+1));
        if(density==0)return;
        float before=omp_get_wtime();
        V U=unit(V{sun.y,-sun.x,0.f});
        V S={-U.y*sun.z,U.x*sun.z,U.y*sun.x-U.x*sun.y};
        // Each table stores 1 - T and a running integral of visible direct
        // illumination. Stratify the path and the sun disc with a distinct
        // phase per cell. Integrate in metres, not projected depth.
        #pragma omp parallel for schedule(dynamic,2)
        for(int y=0;y<rows;y++)for(int x=0;x<cols;x++){
            V d=unit(lens.fwd+lens.right*((x/px-film.w*.5f)/lens.focal)
                             +lens.up*((film.h*.5f-y/py)/lens.focal));
            Path *column=&tab[(y*cols+x)*(n+1)];
            float t=1.f,amount=0.f;
            float shift=hash(3+x*31,-400+y*23);
            float angle=hash(x-38,y+461);
            float start=0.f;
            for(int j=0;j<n;j++){
                const float stop=reach*sq((j+1.f)/n);
                const float u=fract(shift+j*.6180339887f);
                const float a=6.2831853f*fract(angle+j*.7548776662f);
                const float r=.00463f*sqrtf(fract(shift+j*.56984029f));
                V ray=unit(sun+U*(r*cosf(a))+S*(r*sinf(a)));
                float distance=start+(stop-start)*u;
                V p=lens.eye+d*distance;
                // Local height and sparse variation in world space. Fade the
                // near integral smoothly before the distant city atmosphere.
                float h=max(0.f,p.z-lens.eye.z+1.25f);
                float w=(.83f+.32f*noise(.065f*p.x,.065f*p.y+.044f*p.z))
                         *expf(-.112f*h)*fade((reach-distance)*.051f);
                float portion=t*(1.f-expf(-density*w*(stop-start)));
                float visible=shadow(p,ray,437.f);
                if(visible>0 && film.rider.layer && film.rider.blocks(p,ray))visible=0;
                if(visible>0 && film.airLayer.layer && film.airLayer.blocks(p,ray,38.f))visible=0;
                amount+=portion*visible;
                t-=portion;
                column[j+1]={1.f-t,amount};
                start=stop;
            }
        }
        double total=0,direct=0;
        for(int i=0;i<rows*cols;i++){
            auto v=tab[i*(n+1)+n];
            total+=v.lost;direct+=v.direct;
        }
        fprintf(stderr,"Volume %dx%dx%d, extinction %.4f, key %.4f, %.2fs\n",
                cols,rows,n,total/(rows*cols),direct/(rows*cols),omp_get_wtime()-before);
    }
    inline Path at(float x,float y,float distance) const {
        float u=max(0.f,x*px),v=max(0.f,y*py),f=n*sqrtf(sat(distance/reach));
        int i=min(int(u),cols-2),j=min(int(v),rows-2),k=min(int(f),n-1);
        auto probe=[&](int dx,int dy){
            const auto *pair=&tab[((j+dy)*cols+i+dx)*(n+1)+k];
            return blend(pair[0],pair[1],f-k);
        };
        return blend(blend(probe(0,0),probe(1,0),u-i),
                     blend(probe(0,1),probe(1,1),u-i),v-j);
    }
    inline V scatter(V surface,V d,Path p) const {
        // Henyey-Greenstein phase normalized to a unit spherical average.
        // The unshadowed term models diffuse skylight. Treat the visible
        // solar disk separately. The normalization uses pi from the existing
        // diffuse surface light and 4*pi from the scattering integral.
        constexpr float g=.595f;
        float a=1.f+g*g-2.f*g*dot(d,sun);
        float phase=(1.f-g*g)/(a*sqrtf(a));
        V skyTerm=skyFill*(.48f*p.lost);
        V beam=keyLight*V{1.12f,.95f,.785f}*(.25f*cloud*phase*p.direct);
        return surface*(1.f-p.lost)+(skyTerm+beam)*.945f;
    }
};
}
