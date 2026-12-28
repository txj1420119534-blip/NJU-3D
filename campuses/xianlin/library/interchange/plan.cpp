// Orthographic sections through the released glTF. No drafting proxies.
// XY and Z inputs are metres expressed in the floor drawing axes.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
#include <limits>

namespace {
struct Point { double x, y, z; };
struct Sample {
    float z;
    int16_t winding;
    uint16_t ink;
};
struct Drawing {
    int width, height;
    double left, top, scale, floor, plane;
    std::vector<Sample> buffer;

    Point point(const float *v) const {
        return {(v[0]-left)*scale-.5, (top-v[1])*scale-.5, v[2]-floor};
    }
    // Half-open edge convention makes shared diagonals count exactly once.
    static bool accepts(double a,double b) {
        return a>0 || (a==0 && b>0);
    }
    void paint(Point p, Point q, Point r, int ink) {
        if (std::max({p.z,q.z,r.z})<-.41) return;
        double a=q.x-p.x, b=q.y-p.y, c=r.x-p.x, d=r.y-p.y;
        double det=a*d-b*c;
        if (std::abs(det)<1.e-10) return;
        int sign=det<0 ? 1 : -1;
        if (det<0) {
            std::swap(q,r);
            std::swap(a,c);
            std::swap(b,d);
            det=-det;
        }
        int l=std::max(0, int(std::ceil(std::min({p.x,q.x,r.x}))));
        int h=std::min(width-1, int(std::floor(std::max({p.x,q.x,r.x}))));
        int j=std::max(0, int(std::ceil(std::min({p.y,q.y,r.y}))));
        int k=std::min(height-1, int(std::floor(std::max({p.y,q.y,r.y}))));
        if (l>h || j>k) return;
        const bool u0=accepts(-c,-d),v0=accepts(a,b),w0=accepts(c-a,d-b);
        const double dz1=(q.z-p.z)/det, dz2=(r.z-p.z)/det;
        // Y points down on the sheet. Count the signed crossings of a
        // ray continuing upward from the section plane, not all projected
        // polygons. Air between the storeys cancels at the next slab.
        for(int iy=j;iy<=k;++iy) {
            const double y=iy-p.y;
            auto *line=buffer.data()+std::size_t(iy)*width;
            for(int ix=l;ix<=h;++ix) {
                const double x=ix-p.x;
                const double u=d*x-c*y,v=a*y-b*x,w=(c-a)*(iy-q.y)-(d-b)*(ix-q.x);
                if (u<0 || v<0 || w<0 || (u==0&&!u0) || (v==0&&!v0) || (w==0&&!w0)) continue;
                const double z=p.z+dz1*u+dz2*v;
                Sample& t=line[ix];
                if (z>plane) {
                    t.winding+=sign;
                } else if (z>=t.z) {
                    t.z=float(z);
                    t.ink=uint16_t(ink);
                }
            }
        }
    }
    static float at(const Sample& p, double plane) {
        return p.winding ? float(plane) : std::max(0.f,p.z);
    }
    void render(const uint8_t *colours, uint8_t *out, int64_t *stats) const {
        const int step=std::max(1,int(std::round(.13*scale)));
        const int blur=std::max(1,int(std::round(.30*scale)));
        const int light=std::max(1,int(std::round(.63*scale)));
        auto depth=[&](int x,int y) {
            return at(buffer[std::clamp(y,0,height-1)*width+std::clamp(x,0,width-1)],plane);
        };
        for(int y=0;y<height;y++) for(int x=0;x<width;x++) {
            const std::size_t i=std::size_t(y)*width+x;
            auto& t=buffer[i];
            auto *result=out+i*3;
            if(t.winding) {
                stats[t.winding<0?1:0]++;
                result[0]=28;result[1]=65;result[2]=61;
                continue;
            }
            if(t.ink==0) {
                stats[2]++;
                result[0]=252; result[1]=251; result[2]=245;
                continue;
            }
            stats[3]++;
            float z=std::max(0.f,t.z);
            auto delta=[&](int a,int b) {return std::clamp((depth(x+a,y+b)-z)*3.f,0.f,1.f);};
            const float contact=delta(1,0)+delta(-1,0)+delta(0,1)+delta(0,-1);
            const float recess=delta(step,0)+delta(-step,0)+delta(0,step)+delta(0,-step);
            const float shade=.06f*delta(-blur,-blur)+.08f*delta(-step,-step)+.035f*delta(-light,-light);
            const auto* k=colours+t.ink*3;
            const float tone=std::clamp(.99f-contact*.14f-recess*.042f-shade,.46f,1.f);
            for(int n=0;n<3;++n) result[n]=uint8_t(tone*k[n]+.5f);
        }
    }
};
}
extern "C" void *make_plan(int w,int h,double left,double top,double scale,double floor,double plane) {
    if (w<=0 || h<=0 || w>12000 || h>12000 || !(plane>0. && plane<4.5)) return nullptr;
    return new Drawing{w,h,left,top,scale,floor,plane,
        std::vector<Sample>(std::size_t(w)*h,Sample{-.41f,0,0})};
}
extern "C" void release_plan(void *ptr) { delete static_cast<Drawing*>(ptr); }
extern "C" void paint_plan(void *ptr, int n, const float *tri, int ink) {
    auto& d=*static_cast<Drawing*>(ptr);
    for(int i=0;i<n;++i,tri+=9) d.paint(d.point(tri),d.point(tri+3),d.point(tri+6),ink);
}
extern "C" void finish_plan(void *ptr,const uint8_t *colours,uint8_t *out,int64_t *stats) {
    static_cast<Drawing*>(ptr)->render(colours,out,stats);
}
