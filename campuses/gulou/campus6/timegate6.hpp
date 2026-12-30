// Fractional on-set time for a physical 136-degree shutter at 24 fps.
// Non-moving ray transports continue to use a single centred geometry.
#pragma once
namespace Negative6::OpenGate {
#ifdef NJU_LANE6
constexpr bool physical=true;
constexpr float half=17.f/90.f;
inline thread_local float shutter=.5f;
inline float sample(){return shutter;}
inline V saved(V previous,V /*centre*/){return previous;}
inline V motion(V previous,V sample){return previous-sample;}

// Positions interpolate in metres. Rotations follow the shortest arc in
// SO(3), then apply to the original joint-space vertices. The input samples
// are less than a radian apart, even for the fast front wheel. Clamp small
// roundoff at the pole, avoiding a division by zero for constant poses.
template<class Pose> inline Pose between(const Pose& from,const Pose& to,float s){
    double rotation[3][3]{};
    for(int i=0;i<3;i++)for(int j=0;j<3;j++)
        for(int k=0;k<3;k++)rotation[i][j]+=double(to.q[i][k])*from.q[j][k];
    double u=rotation[2][1]-rotation[1][2],v=rotation[0][2]-rotation[2][0],w=rotation[1][0]-rotation[0][1];
    double mag=sqrt(u*u+v*v+w*w),tr=rotation[0][0]+rotation[1][1]+rotation[2][2]-1.;
    const double angle=atan2(mag,tr);
    if(angle>1.0)throw std::runtime_error("Shutter joint exceeds one radian per frame");
    double a=mag<1.e-12?.5*s:sin(angle*s)/mag;
    double b=mag<1.e-12?.125*s*s:(1.-cos(angle*s))/(mag*mag);
    Pose q=from;
    for(int j=0;j<3;j++){
        double x=from.q[0][j],y=from.q[1][j],z=from.q[2][j];
        double dx=v*z-w*y,dy=w*x-u*z,dz=u*y-v*x;
        q.q[0][j]=float(x+a*dx+b*(v*dz-w*dy));
        q.q[1][j]=float(y+a*dy+b*(w*dx-u*dz));
        q.q[2][j]=float(z+a*dz+b*(u*dy-v*dx));
        q.q[j][3]=from.q[j][3]+s*(to.q[j][3]-from.q[j][3]);
    }
    return q;
}
// The detector is centred on step 2 of 5. The last pose has no
// following key. Extrapolate its last velocity for half an exposure.
template<class Pose> inline Pose phase(const Pose* now,const Pose* prev,
                                      const Pose* after,unsigned step){
    if(step==2)return *now;
    float s=.5f*half*(float(step)-2.f);
    bool reverse=step<2||after==prev;
    return between(*now,reverse?*prev:*after,reverse?-s:s);
}
#else
constexpr bool physical=false;
inline float sample(){return 0.f;}
inline V saved(V previous,V centre){return previous-centre;}
inline V motion(V shift,V /*sample*/){return shift;}
#endif
}
