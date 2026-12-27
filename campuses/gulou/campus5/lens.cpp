// Gulou 05. CPU motion renderer for the evaluated Blender geometry.
// Atlas packing in optics.py. Linear RGB until the display transform.
#include "../campus4/stage.hpp"
const V sun=unit({-.54f,-.828f,.505f});
const V mist={.825f,.895f,.967f};
float seconds,footprint;
vector<V> dome;
struct Texel {uint8_t r,g,b,a,x,y,z,w;};
vector<Texel> tiles[2][9];
void atlas(const char* path){
    std::ifstream f(path,std::ios::binary);f.exceptions(std::ios::badbit|std::ios::failbit);
    dome.resize(2048*1024);f.read((char*)dome.data(),12*dome.size());
    for(auto &tex:tiles){
        int size=2048;
        for(auto &m:tex){m.resize(size*size);f.read((char*)m.data(),8*m.size());size/=2;}
    }
}
V sky(V d){
    float a=.5f-(atan2f(d.y,d.x)+.424f)*.15915494f+seconds*.00019f;
    float b=.5f-asinf(min(1.f,max(0.f,d.z)))*.31830989f;
    float u=2048*fract(a),v=1024*b;
    int x=min(2047,int(u)),y=min(1022,int(v)),x2=(x+1)&2047;
    auto row=[&](int y){return mix(dome[y*2048+x],dome[y*2048+x2],u-x);};
    V c=mix(row(y),row(y+1),v-y);
    return c*V{.84f,.96f,1.08f} + V{.88f,.56f,.33f}*powf(sat(dot(sun,d)),38);
}
Material mat(const RTCRayHit &q){
    return palette[meshes[refs[q.hit.instID[0]].mesh].slots[q.hit.primID]];
}
#include "irradiance.hpp"
V reflection(V p,V n,V d){
    V r=d-n*(2*dot(n,d));
    auto q=trace(p+n*.004f,r,115.f);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return r.z<-.01f?V{.16f,.135f,.104f}:sky(r);
    auto m=mat(q);
    return mix(m.color*(m.mode==8?3.f:.65f),mist,.0018f*q.ray.tfar);
}
Texel map(int id,float u,float v,float t){
    int level=min(8,max(0,int(log2f(max(1.f,t*footprint*940.f)))));
    int s=2048>>level;
    int x=int(fract(u)*s)&(s-1),y=int(fract(-v)*s)&(s-1);
    return tiles[id][level][y*s+x];
}
V surface(Material m,V p,V n,float t,V d,float lit){
    V c=m.color;
    float near=1-fade(t*.018f);
    float u=.98743f*p.x+.15805f*p.y,v=.98743f*p.y-.15805f*p.x;
    bool floor=fabsf(n.z)>.65;
    float a=floor?u:(fabsf(n.y)>fabsf(n.x)?u:v),b=floor?v:p.z;
    float ns=noise(1.77f*a,1.77f*b)-.5f;
    float grit=noise(36*a,36*b)-.5f;
    float wet=0;
    if(m.mode==11 || m.mode==12 || (m.mode==13 && floor)){
        bool vertical=m.mode==12;
        float size=vertical?.50f:.56f;
        auto tile=map(vertical,a*size,b*size,t);
        V base={sq(tile.r/255.f),sq(tile.g/255.f),sq(tile.b/255.f)};
        float damp=fade((noise(a*.39f,b*.39f)+.25f*ns-.35f)*2.8f);
        if(vertical){
            c=mix(c,base*1.53f,.62f)*(.97f+.052f*grit+.072f*ns);
        }else{
            c=mix(c,base,m.mode==13?.19f:.81f)*(1.0f-.33f*damp);
            wet=(.018f+damp*(m.mode==13?.20f:.295f))*(1-.71f*tile.a/255.f);
            n=unit(n+V{float(tile.x)-127,float(tile.y)-127,0}*((.0016f-.0014f*damp)*near));
        }
    }else if(m.mode==3&&!floor){
        float y=b*13,x=a*3.93f+floorf(y)*.5f;
        float j=max(fabsf(fract(y)-.5f)*2,1-(.5f-fabsf(fract(x)-.5f))*6);
        c=c*(.85f+hash(floorf(x),floorf(y))*.29f+.183f*ns+.19f*grit);
        c=mix(c,{.41,.39,.34},near*fade((j-.855f)*10)*.72f);
    }else if(m.mode==4||m.mode==9){
        float x=a*1.42f,y=b*2.3f;
        float edge=max(fabsf(fract(x)-.5f),fabsf(fract(y)-.5f));
        c=c*(.9f+.15f*ns+.17f*grit+.15f*hash(floorf(x),floorf(y))-.24f*near*fade((edge-.481f)*60));
    }else if(m.mode==5){
        float strip=noise(6.f*a,2.6f*b);
        c=c*(.58f+.57f*noise(.21f*a,.22f*b)+.36f*ns+.72f*grit+.28f*strip);
        c=mix(c,V{.23f,.17f,.062f},.37f*fade((strip+grit*.42f-.64f)*6));
    }else if(m.mode==7){
        c=c*(1.25f+.34f*noise(14*a,b*.54f)+.18f*sinf(a*190+ns*6)+.19f*grit);
    }else if(m.mode==10){
        c=c*(.92f+.21f*ns+.11f*sinf(a*48)+.086f*grit);
    }else if(m.mode==2){
        n=unit(n+V{ns,ns*.67f,noise(a*.77f,b*3.2f)-.5f}*.017f);
        float f=.24f+.56f*sq(1+dot(d,n));
        return mix(c*V{.50f,.61f,.67f},reflection(p,n,d),f);
    }else if(m.mode==14){
        float row=p.z/3.38f,col=a/2.2f;
        float window=floor?0:fade((.34f-fabsf(fract(row)-.5f))*16)*fade((.31f-fabsf(fract(col)-.5f))*16);
        c=mix(c,V{.143f,.20f,.26f}*(.57f+.73f*hash(int(col+500),int(row+500))),window);
    }else if(m.mode==17){
        float scar=noise(a*14+ns,b*1.5f);
        float peel=fade((scar+.21f*grit-.47f)*8);
        c=mix(c,V{.22f,.18f,.128f},peel*.52f)*(.50f+.67f*noise(a*31+scar,b*2.3f)+.38f*grit);
        c=c*(.76f+.29f*noise(a*1.7f,b*.69f));
    }else c=c*(1+.092f*ns+.07f*grit);
    float facing=sat(dot(n,sun));
    if(m.mode==1 || m.mode==18)facing=.29f+.67f*fabsf(dot(n,sun));
    V amb=indirect(p,n);
    V light=amb+keyLight*(lit*facing*cloud);
    float spec=0;
    if(m.mode==8)return c*V{4.7,3.6,2.62};
    if(m.mode==6 || m.mode==7 || m.mode==9 || m.mode==15 || wet>0){
        float h=sat(dot(unit(sun-d),n));
        spec=powf(h,38)*lit*((m.mode==6||m.mode==15)?.94f:.083f+wet);
    }
    if(v>-11.86f && v<10 && fabsf(u)<15 && p.z<5.8f){
        float warmth=fade((v+11.86f)*1.48f)*fade((10-v)*.5f);
        float lamp=1/(.84f+sq(fabsf(u)-1.4f)+sq(fabsf(v+5)-3)*.83f+sq(p.z-3.17f));
        // Interior exposure. Keep the side lights behind balusters and beams.
        if(t<24 && warmth>0 && lamp>.08f){
            V l={copysignf(1.4f,u),v<-5?-8.f:-2.f,3.17f};
            V o=p+n*.001f,r=l-o;
            float dist=len(r);r=unit(r);
            RTCRay rq{o.x,o.y,o.z,.001f,r.x,r.y,r.z,breeze,max(.002f,dist-.18f),~0u,0,0};
            rtcOccluded1(scene,&rq);
            lamp*=rq.tfar>0?.55f+sat(dot(n,r))*.53f:.28f;
        }
        light=light+V{1,.655f,.37f}*(warmth*(.247f+lamp*2.04f));
        if(m.mode==7)light=light*V{.67f,.79f,.84f};
    }
    if(m.mode==6&&p.y<-340)light=light+V{1,.87,.63}*.91f;
    if(m.mode==1)light=light*V{1.03f,1.01f,.91f};
    if(m.mode==15)light=light+V{1.72f,1.44f,.78f};
    if(m.mode==16)light=light+V{.6f,.41f,.34f};
    V shaded=c*light+V{1,.88,.73}*spec;
    if(wet>.045f && t<52){
        float f=wet*(.18f+.85f*sq(1+dot(n,d)))*fade((52-t)*.073f);
        shaded=mix(shaded,reflection(p,n,d),f);
    }
    return shaded;
}
Pixel sample(V eye,V d){
    auto q=trace(eye,d);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)return {{},{},sky(d),999};
    float t=q.ray.tfar;
    V p=eye+d*t;
    auto &r=refs[q.hit.instID[0]];
    V g={q.hit.Ng_x,q.hit.Ng_y,q.hit.Ng_z};
    V n=unit({dot(g,r.norm[0]),dot(g,r.norm[1]),dot(g,r.norm[2])});
    if(dot(n,d)>0)n=n*(-1);
    auto m=palette[meshes[r.mesh].slots[q.hit.primID]];
    float lit=0;
    if(dot(n,sun)>0 || m.mode==1){
        V o=p+n*(dot(n,sun)>0?.0011f:-.0011f);
        RTCRay rq{o.x,o.y,o.z,.001f,sun.x,sun.y,sun.z,breeze,108.f,~0u,0,0};
        rtcOccluded1(scene,&rq);
        lit=rq.tfar>0;
    }
    return {p,n,surface(m,p,n,t,d,lit),t};
}
unsigned char tone(float x){
    // Filmic shoulder, encoded approximately sRGB.
    x*=exposure*.808f;
    x=(x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f);
    return int(255*sqrtf(sat(x))+.5f);
}
struct Lens{
    V eye,right,fwd,up;
    float focal;
    Lens(Shot s,int w):eye(s.eye),focal(s.lens*w/36.f){
        float yaw=s.yaw*.017453293f,pitch=s.pitch*.017453293f;
        right={cosf(yaw),sinf(yaw),0};
        V flat{-right.y,right.x,0},axis{0,0,1};
        fwd=flat*cosf(pitch)+axis*sinf(pitch);
        up=axis*cosf(pitch)-flat*sinf(pitch);
    }
};
struct History{V rgb;float depth;};
#include "resolve.hpp"
vector<History> history;
void render(const vector<Shot>& seq,int frame,int w,int h,bool continuous,bool doubled){
    seconds=frame/24.f;
    cloud=.93f+.112f*sinf(seconds*.16f)+.071f*sinf(seconds*.36f);
    exposure=1+.23f*fade((seq[frame].eye.y+14)*.27f);
    breeze=.50f+.27f*sinf(seconds*2.26f)+.14f*sinf(seconds*.93f)+.072f*sinf(seconds*3.4f);
    Lens a(seq[frame],w),before(seq[max(0,frame-1)],w);
    footprint=1/a.focal;
    vector<Pixel> buf(w*h);
    vector<History> next(w*h);
    vector<uint8_t> rgb(w*h*3);
    // Low-discrepancy subpixel centres. Reproject only when the previous
    // frame is available, never reuse a frame across the proof contact sheet.
    float jx=doubled?((frame&1)?.25f:-.25f):continuous?fract((frame+1)*.75487767f)-.5f:0;
    float jy=doubled?(((frame+(frame>>1))&1)?.25f:-.25f):continuous?fract((frame+1)*.56984029f)-.5f:0;
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<h;y++){
        V row=a.fwd+a.up*((h*.5f-y-.5f-jy)*footprint);
        for(int x=0;x<w;x++){
            auto &p=buf[y*w+x];
            V dir=unit(row+a.right*((x+.5f+jx-w*.5f)*footprint));
            p=sample(a.eye,dir);
            if(p.dist>=999)p.pos=a.eye+dir*999;
        }
    }
    #pragma omp parallel for
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=y*w+x;
        auto &p=buf[i];
        V c=p.c;
        if(p.dist<900){
            float ao=0,weight=0;
            const int ring[][2]={{1,0},{-1,0},{0,-1},{0,1},{2,2},{-2,2},{-2,-2},{2,-2},
               {6,2},{-6,-2},{-2,6},{2,-6},{7,-8},{-7,8},{8,7},{-8,-7},{18,0},{-18,0},{0,18},{0,-18}};
            for(auto &pt:ring){
                int a=x+pt[0],b=y+pt[1];if(a<0||b<0||a>=w||b>=h)continue;
                auto &o=buf[b*w+a];weight+=1;
                if(o.dist>900||fabsf(p.dist-o.dist)>2)continue;
                V v=o.pos-p.pos;
                float r2=dot(v,v);
                ao+=sat(dot(v,p.n)/sqrtf(r2+1e-6f)-.044f)/(1+r2*1.5f);
            }
            c=c*max(.23f,1-ao*2.52f/max(1.f,weight));
            c=mix(c,mist,1-expf(-.00165f*p.dist));
        }
        next[i]={c,p.dist};
    }
    if(doubled)return resolve(next,buf,w,h,before,jx,jy);
    #pragma omp parallel for
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=y*w+x;
        V c=next[i].rgb;
        V delta=buf[i].pos-before.eye;
        float scale=before.focal/max(.0001f,dot(delta,before.fwd));
        float dx=dot(delta,before.right)*scale+(w*.5f-.5f-jx-x);
        float dy=-dot(delta,before.up)*scale+(h*.5f-.5f-jy-y);
        float speed=sqrtf(dx*dx+dy*dy);
        if(continuous&&!history.empty()){
            int xx=int(x+dx+jx+.5f),yy=int(y+dy+jy+.5f);
            if(xx>=0 && yy>=0 && xx<w && yy<h){
                const History &z=history[yy*w+xx];
                if(fabsf(z.depth-len(delta))<.011f*z.depth+.008f){
                    // Soft luminance gate to keep moving edges from trailing.
                    float diff=fabsf(z.rgb.y-c.y);
                    c=mix(c,z.rgb,.61f/(1+diff*3+speed*.034f));
                }
            }
        }
        // Short symmetric shutter along the 3D motion vector. Discard rays
        // from other depths, especially when crossing the main doorway.
        if(speed>3.6f){
            float s=min(.145f,6.f/speed);
            V total=c*2;float weight=2;
            for(int j:{-2,-1,1,2}){
                int xx=int(x+dx*(j*s*.5f)+.5f),yy=int(y+dy*(j*s*.5f)+.5f);
                if(xx<0||yy<0||xx>=w||yy>=h)continue;
                const Pixel &k=buf[yy*w+xx];
                if(fabsf(k.dist-buf[i].dist)>.045f*buf[i].dist)continue;
                total=total+k.c;weight+=1;
            }
            c=mix(c,total*(1/weight),.77f);
        }
        float corner=sq(float(x)/w-.5f)+sq(float(y-h/2)/w);
        c=c*(1-.59f*corner);
        rgb[3*i]=tone(c.x);rgb[3*i+1]=tone(c.y);rgb[3*i+2]=tone(c.z);
    }
    history.swap(next);
    // Local edge filter. Keep fine texture in flat regions, soften subpixel foliage.
    vector<uint8_t> aa=rgb;
    #pragma omp parallel for
    for(int y=1;y<h-1;y++)for(int x=1;x<w-1;x++){
        int i=(y*w+x)*3;
        auto luma=[&](int p){return (rgb[p]+2*rgb[p+1]+rgb[p+2])*.25f;};
        int v=w*3;
        float a=luma(i-v),b=luma(i+v),c=luma(i-3),d=luma(i+3),m=luma(i);
        float span=max(max(a,b),max(c,d))-min(min(a,b),min(c,d));
        float amount=.58f*fade((span+fabsf(m-(a+b+c+d)*.25f)-10)*.02f);
        float along=(fabsf(a-b)+8)/(fabsf(a-b)+fabsf(c-d)+16);
        for(int k=i;k<i+3;k++){
            float smooth=(rgb[k-3]+rgb[k+3])*along+(rgb[k-v]+rgb[k+v])*(1-along);
            aa[k]=uint8_t(rgb[k]*(1-amount)+.5f*amount*smooth+.5f);
        }
    }
    if(fwrite(aa.data(),1,aa.size(),stdout)!=aa.size())throw std::runtime_error("pipe failed");
}
int main(int argc,char** argv){
    if(argc<9||argc>10){fprintf(stderr,"lens scene.geo maps.bin poses.txt width height start stop step [2x] > raw.rgb (zero-based, stop excluded)\n");return 1;}
    int w=std::stoi(argv[4]),h=std::stoi(argv[5]),start=std::stoi(argv[6]),stop=std::stoi(argv[7]),step=std::stoi(argv[8]);
    bool doubled=argc==10;
    if(doubled&&(step!=1||std::string(argv[9])!="2x"||w%2||h%2))return 2;
    if(doubled){w/=2;h/=2;}
    double t0=omp_get_wtime();
    load(argv[1]);atlas(argv[2]);bake();
    vector<Shot> seq;std::ifstream f(argv[3]);Shot s;
    while(f>>s.eye.x>>s.eye.y>>s.eye.z>>s.yaw>>s.pitch>>s.lens)seq.push_back(s);
    if(step<1||start<0||stop>int(seq.size())||start>=stop||w<2||h<2)return 2;
    for(float t:{0.f,.5f,1.f}){
        breeze=t;
        if(step==1)check(seq);
        else {try{check(seq);}catch(std::exception &e){fprintf(stderr,"Proof only: %s\n",e.what());}}
    }
    fprintf(stderr,"Ready %.2f s\n",omp_get_wtime()-t0);
    for(int i=start;i<stop;i+=step){
        double t=omp_get_wtime();render(seq,i,w,h,step==1,doubled);
        if(step!=1||i%12==0)fprintf(stderr,"frame %d %.3fs  total %.1fs\n",i+1,omp_get_wtime()-t,omp_get_wtime()-t0);
    }
    rtcReleaseScene(scene);for(auto &m:meshes)rtcReleaseScene(m.scene);
    rtcReleaseDevice(dev);
    return 0;
}
