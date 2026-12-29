// North Building southwest datestone. Raking light and weathering only.
// The cut-outs, counters, moulding, return and fluting are the actual mesh.
// Coordinates below refer to study/walls.py and the local building grid.
#pragma once
namespace Mason6 {
inline float solid(float x,float y,float z){
    int i=int(floorf(x)),j=int(floorf(y)),k=int(floorf(z));
    float u=fade(x-i),v=fade(y-j),w=fade(z-k);
    auto plane=[&](int h){
        int a=i+h*649,b=j-h*811;
        return (1-v)*((1-u)*hash(a,b)+u*hash(a+1,b))+
            v*((1-u)*hash(a,b+1)+u*hash(a+1,b+1));
    };
    return (1-w)*plane(k)+w*plane(k+1);
}
inline bool nearStone(V r,float t){
    return t<6.28f&&r.z<1.329f&&r.x< -30.69f&&r.x> -32.561f&&r.y< -9.28f&&r.y> -9.956f;
}
inline V weather(V p,V r,V n,float t,V input){
    float u=r.x+31.6745f,v=r.z-.809f;
    float w=-(r.y+9.495f);
    float edge=fade(3.15f*(.885f-fabsf(u)))*fade(5.f*(.464f-fabsf(v)))*
               fade((w+.19f)*6.8f)*fade((.44f-w)*7.2f);
    float scale=fade((6.28f-t)*.38f)*edge;
    // Turbulent deformation of the mineral clusters in local metres. Very
    // fine mica is band-limited to the lens footprint, not the display.
    float flow=solid(19.37f*u+v*6.91f,31.73f*v-2.39f*u,25.f*w);
    float sand=solid(78.6f*u-26.1f*w,84.5f*v+w*57,74*w);
    float x=u+.052f*w+.006f*flow+.0014f*sand;
    float y=v+.114f*w+.004f*flow+.0012f*(sand-.5f);
    float fleck=solid(284*x-45*y,244*y+41*x,213*w-86*x);
    float chip=solid(377*x+107*y,395*y-198*x,312*w+137*y);
    float quartz=solid(136*x-17*y,117*y+24*x,129*w);
    float grade=noise(19.4f*x+5*y,8.43f*y);
    float pore=fade(7.4f*(.412f-.52f*fleck-.32f*chip-.16f*quartz));
    float frost=fade(5.4f*(.61f*chip+.39f*quartz-.637f));
    float pepper=fade((.319f-fleck)*9.5f);
    float shine=fade(1.43f-491.f*footprint*t);
    float mica=shine*(noise(x*741.f+12.f*y,639.f*y-x*101.f)-.5f);
    float grain=1.f+.123f*(flow-.51f)+.126f*(sand-.48f)+.155f*(fleck-.48f)+
                .149f*(chip-.48f)+.171f*mica+.105f*frost-.092f*pepper-.198f*pore;
    // Rain streaks below the cylindrical cap, and grime that gathers by
    // the dressed lip. Darken undersides and the actual carved returns.
    float drip=noise(u*18.6f+flow*.17f,3.4f*v);
    float falloff=fade((v+.193f)*2.61f);
    float stain=fade((drip+.421f*sand-.867f)*4.4f)*falloff;
    float border=std::min(.303f-fabsf(u+.274f),.134f-fabsf(v));
    float joint=fade((.009f-fabsf(border))/.009f);
    float wash=1.f-.221f*stain-.233f*joint-.128f*(1.f-grade);
    float fr=.15805f*n.x-.98743f*n.y;
    float cut=fade((w-.195f)*91.f)*fade((.21f-fabsf(v))*16.f);
    float tool=(.59f+.41f*sat(fr+n.z*.76f+dot(n,V{.401f,.065f,0})));
    // Short grazing ray: the narrow right-hand flutes occlude each other
    // even under the shadow of the projecting coping. It also picks up the
    // cut sidewalls of the serifs and the two internal counters.
    float cavity=1.f;
    if(cut>.018f||fabsf(v-.198f)<.076f){
        V side=unit(V{-.792f,-.443f,.477f});
        float exposed=dot(side,n)>0?shadow(p+n*.0008f,side,.094f):0.f;
        cavity=.815f+.185f*exposed;
    }
    V colour={1.013f-.08f*stain,.976f-.045f*stain,.901f-.047f*stain};
    V stone=input*colour*(grain*wash*cavity*(1+cut*(tool-1.f)));
    return mix(input,stone,scale);
}
}
