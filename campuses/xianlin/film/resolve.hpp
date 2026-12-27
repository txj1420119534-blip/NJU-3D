// Subpixel accumulation in reprojected scene space. Disocclusion is tested
// with the previous camera's depth. Do not blend across edits or hide cuts.
#pragma once
#include "surface.hpp"
#include "lens.hpp"

struct Display {
    int size;
    vector<V> lattice;
    void load(const std::string& path){
        Reader file(path,"XLlook01");
        size=file.count(256);
        if(size<2)throw std::runtime_error("Invalid display transform");
        file.fill(lattice,size*size*size);
        file.finish();
    }
    float coordinate(float x)const{
        return min(std::log2(1.f+512.f*max(0.f,x))*((size-1)/16.f),size-1.0001f);
    }
    V apply(V colour)const{
        float r=coordinate(colour.x),g=coordinate(colour.y),b=coordinate(colour.z);
        int i=int(r),j=int(g),k=int(b);
        auto row=&lattice[(k*size+j)*size+i];
        float x=r-i,y=g-j,z=b-k;
        V lower=mix(mix(row[0],row[1],x),mix(row[size],row[size+1],x),y);
        row+=size*size;
        V upper=mix(mix(row[0],row[1],x),mix(row[size],row[size+1],x),y);
        return mix(lower,upper,z);
    }
};
inline V lo3(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
inline V hi3(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
inline float radical(int k,int base){
    float f=1.f/base,l=f,x=0;
    while(k){x+=l*(k%base);k/=base;l*=f;}
    return x;
}
struct History {V colour;float depth,confidence;};
struct Result {
    Display look;
    Glare glare;
    vector<Sample> raw;
    vector<History> prev,current;
    vector<u8> rgb;
    int w,h;
    bool valid=false;
    Frame back{};
    void setup(const std::string& path,int ww,int hh){
        w=ww;h=hh;
        if(w<24||h<24||w>8192||h>8192)throw std::runtime_error("Unexpected image size");
        raw.resize(w*h);current.resize(w*h);prev.resize(w*h);rgb.resize(w*h*3);
        look.load(path);
        glare.setup(w,h);
    }
    History resolve(int x,int y,const Frame& f,V d,float jitterX,float jitterY)const{
        int idx=y*w+x;
        const Sample& s=raw[idx];
        History out={s.colour,s.depth,1.f};
        V delta=f.eye-back.eye+d*s.depth;
        float u,v;
        if(!back.project(delta,float(w),u,v))return out;
        u+=w*.5f-.5f-jitterX;
        v+=h*.5f-.5f-jitterY;
        if(u<0||u>=w-1||v<0||v>=h-1)return out;
        int i=int(u),j=int(v);
        float fx=u-i,fy=v-j;
        float z=length(delta);
        float threshold=.018f+min(6.1f,z*(.00174f+1.707f/(w*f.focal)));
        V old{};float weight=0,confidence=0;
        for(int t=0;t<2;++t)for(int k=0;k<2;++k){
            const History& q=prev[(j+t)*w+i+k];
            float ok=(s.depth>15000.f&&q.depth>15000.f)?1.f:1.f-smooth((abs(q.depth-z)/threshold-.32f)*.69f);
            float a=ok*(t?fy:1-fy)*(k?fx:1-fx);
            old+=q.colour*a;confidence+=a*q.confidence;weight+=a;
        }
        if(weight<.061f)return out;
        old*=1.f/weight;
        confidence/=weight;
        V low=s.colour,high=s.colour;
        int left=max(0,x-1),right=min(w-1,x+1);
        for(int k=max(0,y-1);k<=min(h-1,y+1);k++){
            for(int l=left;l<=right;l++){
                const Sample& q=raw[k*w+l];
                low=lo3(low,q.colour);high=hi3(high,q.colour);
            }
        }
        V extend=(high-low)*.197f+white*.016f;
        old=lo3(hi3(old,low-extend),high+extend);
        float response=s.reactive;
        float lightDiff=abs(luminance(old-s.colour));
        float keep=min(.905f-.392f*response,confidence/(confidence+1.f));
        keep*=.834f+.166f*min(1.f,weight*1.281f);
        if(response>.2f)keep*=1.f-.494f*smooth(lightDiff*1.624f);
        out.colour=mix(s.colour,old,keep);
        out.confidence=min(15.f,1.f+confidence);
        return out;
    }
    // Contact light from neighbouring visible geometry. All offsets are
    // unprojected in metres. A nearby parallel wall has no self-occlusion
    // even at grazing angles. Use a rotating 18-tap spiral and a conservative
    // radial cap so a far object cannot cast a screen-space contact shadow.
    float contact(const Frame& f,int x,int y,int frame)const{
        const auto &s=raw[y*w+x];
        float z=s.depth;
        if(z>1060.f||dot(s.normal,s.normal)<.001f)return 1.f;
        float scale=1.f/(w*f.focal);
        float u=(x+.5f-w*.5f+f.shiftX*w)*scale;
        float v=(h*.5f-y-.5f+f.shiftY*w)*scale;
        V view=f.front+f.right*u+f.up*v;
        float centre=z/std::sqrt(dot(view,view));
        float pixel=scale*centre;
        float r0=min(max(.373f,centre*.097f),2.1f+centre*.012f);
        float radius=min(51.f,r0/pixel);
        if(radius<1.4f)return 1.f;
        float offset=fract(.754877666f*x+.56984029f*y+.156394f*(frame&7));
        float a=tau*offset;
        float dx=cosf(a),dy=sinf(a);
        float sum=0;
        const int count=18;
        float bias=.023f;
        for(int k=0;k<count;k++){
            float dist=1.2f+sq((k+.55f)/count)*radius;
            int ii=std::lrintf(dx*dist),jj=std::lrintf(dy*dist);
            float tx=-.737368878f*dx-.67549029f*dy;
            dy=.67549029f*dx-.737368878f*dy;
            dx=tx;
            int ix=x+ii,iy=y-jj;
            if(ix<0||ix>=w||iy<0||iy>=h)continue;
            float depth=raw[iy*w+ix].depth;
            if(abs(depth-z)>r0)continue;
            float du=ii*scale,dv=jj*scale;
            float after=depth/std::sqrt(1.f+sq(u+du)+sq(v+dv));
            V diff=view*(after-centre)+(f.right*du+f.up*dv)*after;
            float r=std::sqrt(max(.00001f,dot(diff,diff)));
            float amount=max(.0f,dot(s.normal,diff)/r-bias-.14f*pixel/r);
            sum+=amount*sq(sat(1.f-r/r0));
        }
        return 1.f-min(.416f,sum*(1.84f/count));
    }
    bool render(Transport& transport,const Frame& f,int index,int spp,bool temporal){
        bool accumulate=temporal&&valid&&back.cut()==f.cut();
        float pixel=1.f/w;
        float threshold=mix(.743f,.184f,smooth(f.day-1.7f));
        float flare=.061f+.042f*sat(f.day-1.f)+.057f*sat(f.day-2.f);
        float jitterX=0.f,jitterY=0.f;
        if(temporal){
            int k=index%32+1;
            jitterX=radical(k,2)-.499f;jitterY=radical(k,3)-.498f;
        }
        transport.footprint=pixel/f.focal;
        transport.sun.set(f);
        transport.fountain.animate(f.show(),f.time);
        transport.stage.breeze(f.time);
        int workers=omp_get_max_threads();
        #pragma omp parallel for schedule(dynamic,2) num_threads(workers)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=y*w+x;
            V total{},nearest{};
            float depth=infinity,reactive=0,weight=0;
            for(int pass=0;pass<spp;++pass){
                float u=x+.5f-w*.5f,v=y+.5f-h*.5f;
                float a=jitterX,b=jitterY;
                u32 seed=hash(u32(i)*955121u+u32(index)*72071u+pass*5521531u);
                if(spp>1){
                    a=(pass+.5f)/spp-.5f;
                    b=radical(pass,2)-.5f+.5f/spp;
                    // Rotate the two diagonal strata over time. Keeping
                    // identical positions causes railings to sparkle and
                    // whole families of fine window joints to disappear.
                    if(temporal&&spp==2){
                        float x0=radical(index%32+1,3)*.5f;
                        float y0=radical(index%32+1,5)*.5f;
                        a=(pass?-1.f:1.f)*x0;
                        b=(pass?-1.f:1.f)*(index%2?-y0:y0);
                    }else if(temporal){
                        a=fract(a+jitterX+.5f)-.5f;
                        b=fract(b+jitterY+.5f)-.5f;
                    }
                }
                V d=f.direction((u+a)*pixel,-(v+b)*pixel),eye=f.eye;
                if(f.aperture>0.f){
                    float r=f.aperture*sqrtf(rand01(seed+37u)),t=tau*rand01(seed+7164u);
                    V offset=(f.right*cosf(t)+f.up*sinf(t))*r;
                    d=unit(d*(f.focus/dot(d,f.front))-offset);
                    eye+=offset;
                }
                auto s=transport.primary(eye,d,seed);
                if(s.depth<depth)nearest=s.normal;
                depth=min(depth,s.depth);reactive=max(reactive,s.reactive);
                // Cap only isolated hot samples. Resolve linear radiance
                // for native multisampling, display values for history.
                total+=clamp(s.colour,.0f,12.f);
                weight+=1;
            }
            float radius=(sq(x+.5f-w*.5f)+sq(y+.5f-h*.5f))*pixel*pixel;
            float vignette=1.f-.205f*radius;
            V display=total*(transport.sun.ev*vignette/weight);
            raw[i]={display,depth,reactive,nearest};
        }
        if(spp==2){jitterX=jitterY=0.f;}
        glare.build(raw,w,h,threshold);
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;++y)for(int x=0;x<w;++x){
            auto &s=raw[y*w+x];
            s.colour=look.apply(glare.add(s.colour,x,y,flare,threshold));
            s.colour*=contact(f,x,y,temporal?index:0);
        }
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;++y)for(int x=0;x<w;++x){
            int i=y*w+x;
            if(!accumulate){current[i]={raw[i].colour,raw[i].depth,float(spp)};continue;}
            V d=f.direction((x+.5f-w*.5f+jitterX)*pixel,(h*.5f-y-.5f-jitterY)*pixel);
            current[i]=resolve(x,y,f,d,jitterX,jitterY);
        }
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;++y)for(int x=0;x<w;++x){
            int i=y*w+x;
            V c=current[i].colour;
            if(accumulate&&x&&x!=w-1&&y&&y!=h-1){
                V mean=(current[i+1].colour+current[i-1].colour+current[i+w].colour+current[i-w].colour)*.25f;
                c+=clamp((c-mean)*.217f,-.029f,.029f);
            }
            float jitter=rand01(u32(i)*79u+u32(index%8)*737u)-.5f;
            c=clamp(c*255.f+white*(.5f+jitter*.86f),0.f,255.f);
            rgb[3*i]=u8(c.x);rgb[3*i+1]=u8(c.y);rgb[3*i+2]=u8(c.z);
        }
        prev.swap(current);back=f;valid=true;
        return accumulate;
    }
};
