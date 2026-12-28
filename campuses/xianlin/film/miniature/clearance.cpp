// Project evaluated GLB triangles to a walking surface. The second pass
// rejects every grid cell where geometry intersects a standing body.
// All arrays are owned by the caller. Coordinates here are east/north/up.
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace {
struct V {
    float x, y, z;
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
};
float dot(V a, V b) {return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a, V b) {
    return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}
struct Plane {
    V axis;
    float lo, hi;
    void build(V direction, V a, V b, V c, float half) {
        axis=direction;
        float u=dot(a,axis), v=dot(b,axis), w=dot(c,axis);
        // The box extends from +0.30 m to +2.02 m above the support.
        float r=half*(std::abs(axis.x)+std::abs(axis.y))+.86f*std::abs(axis.z);
        lo=std::min({u,v,w})-r;
        hi=std::max({u,v,w})+r;
    }
    bool separates(V centre) const {
        float value=dot(centre,axis);
        return value<lo || value>hi;
    }
};
}

extern "C" void clearance(int w,int h,float x0,float y0,float step,
                          float* surface,std::uint8_t* flags,
                          const V* t,int count,int mode,float lo,float hi) {
    // Modes 0/1/2 are ground, bridge, water. Mode 3 tests obstacles.
    float half=mode==3?step*.5f+.195f:0.f;
    for(int i=0;i<count;i++,t+=3){
        V a=t[0], b=t[1], c=t[2];
        float z0=std::min({a.z,b.z,c.z}),z1=std::max({a.z,b.z,c.z});
        if(z1<lo||z0>hi)continue;
        int x1=std::max(0,int(std::ceil((std::min({a.x,b.x,c.x})-half-x0)/step)));
        int x2=std::min(w-1,int(std::floor((std::max({a.x,b.x,c.x})+half-x0)/step)));
        int y1=std::max(0,int(std::ceil((std::min({a.y,b.y,c.y})-half-y0)/step)));
        int y2=std::min(h-1,int(std::floor((std::max({a.y,b.y,c.y})+half-y0)/step)));
        if (x2<x1||y2<y1) continue;
        V u=b-a,v=c-a,n=cross(u,v);
        if (mode<3) {
            if (std::abs(n.z)<.000001f)continue;
            // Only nearly level surfaces can add support over a waterway.
            if(mode==1&&n.x*n.x+n.y*n.y>.23f*.23f*n.z*n.z)continue;
            float inv=1.f/n.z;
            for(int r=y1;r<=y2;r++)for(int s=x1;s<=x2;s++){
                float dx=x0+step*s-a.x,dy=y0+step*r-a.y;
                float l=(dx*v.y-dy*v.x)*inv,k=(dy*u.x-dx*u.y)*inv;
                if(l<-.00002f||k<-.00002f||l+k>1.00002f)continue;
                int j=r*w+s;
                float z=a.z+u.z*l+v.z*k;
                if(z<lo||z>hi)continue;
                if(mode==2){
                    flags[j]|=2;
                }else{
                    if(mode==1){
                        if(!(flags[j]&1))surface[j]=z;
                        flags[j]|=1;
                    }
                    surface[j]=std::max(surface[j],z);
                }
            }
            continue;
        }

        // Separating axis theorem. X and Y are covered by the loop
        // rectangle, Z by the quick reject below. The remaining ten
        // candidate axes are shared by all cells under this triangle.
        Plane planes[10];
        int k=0;
        planes[k++].build(n,a,b,c,half);
        for(V e:{u,v,b-c})for(V d:{V{1,0,0},V{0,1,0},V{0,0,1}})
            planes[k++].build(cross(e,d),a,b,c,half);
        for(int r=y1;r<=y2;r++)for(int s=x1;s<=x2;s++){
            int j=r*w+s;
            if((flags[j]&4)||z0>surface[j]+2.02f||z1<surface[j]+.30f)continue;
            V centre={x0+step*s,y0+step*r,surface[j]+1.16f};
            bool hit=true;
            for(const auto& p:planes)if(p.separates(centre)){hit=false;break;}
            if(hit)flags[j]|=4;
        }
    }
}
