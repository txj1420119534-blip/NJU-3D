// Specular response of Xianlin's anodized fins, glazing, paint and castings.
// The sampled environment and the analytic sun are integrated separately.
#pragma once
#include "finishes.hpp"

namespace patina {
inline V tangent(V n,V along){
    V t=along-n*dot(along,n);
    if(dot(t,t)<.0001f)t=cross(n,abs(n.z)<.8f?ez:ey);
    return unit(t);
}
inline float fresnel(float nv,float f0){return f0+(1.f-f0)*power5(1.f-sat(nv));}

struct Polish {
    V a,b,n;
    float ax,ay;
    Polish(V normal,V grain,float rough,float anisotropy){
        n=normal;
        a=tangent(n,grain);b=cross(n,a);
        float alpha=sq(std::clamp(rough,.106f,.91f));
        float shape=sqrtf(1.f-.87f*anisotropy);
        ax=alpha*shape;ay=alpha/shape;
    }
    float lambda(V v)const{
        return sqrtf(sq(ax*dot(v,a))+sq(ay*dot(v,b))+sq(dot(v,n)));
    }
    // GGX visible normal sampling, after Heitz (2018).
    V visible(V v,u32 seed)const{
        V view=unit(V{ax*dot(a,v),ay*dot(b,v),max(.01f,dot(n,v))});
        V x=view.z<.99999f?unit(cross(ez,view)):ex,y=cross(view,x);
        float r=sqrtf(rand01(seed+83571)),angle=tau*rand01(seed+53762);
        float u=r*cosf(angle),t=r*sinf(angle);
        t=mix(sqrtf(max(0.f,1.f-u*u)),t,.5f*(1.f+view.z));
        V half=x*u+y*t+view*sqrtf(max(0.f,1.f-u*u-t*t));
        return unit(a*(ax*half.x)+b*(ay*half.y)+n*max(0.f,half.z));
    }
    // Incoming sun already includes N.L and the Lambertian 1/pi.
    // Include height-correlated Smith masking. Only bound unresolved peaks
    // in this low-sample pass, never the exposure of the whole frame.
    float direct(V v,V l)const{
        float nl=dot(l,n),nv=dot(v,n);
        if(nl<=0||nv<=0)return 0;
        V h=unit(v+l);
        float denom=sq(dot(a,h)/ax)+sq(dot(b,h)/ay)+sq(dot(n,h));
        float d=1.f/(ax*ay*sq(denom));
        float g=.5f/max(.0001f,nl*lambda(v)+nv*lambda(l));
        return d*g/(1.f+d*g*.043f);
    }
    template<class Transport> V mirror(const Transport& scene,V p,V incident,V ng,V ambient,
                                      float width,float rough,u32 seed)const{
        V ray=reflect(incident,visible(-incident,seed));
        float cosL=dot(n,ray);
        if(cosL<.0001f||dot(ray,ng)<.0001f)return ambient*.28f;
        float nv=max(.004f,-dot(n,incident));
        float mask=cosL*(lambda(incident)+nv)/(cosL*lambda(incident)+nv*lambda(ray));
        V image=scene.reflection(p,ray,rough,width);
        return image*sat(mask);
    }
};

// Reflections on the same pane bend towards the same centre, including
// when a dolly crosses the mesh diagonal. The bow is a slope, not a
// displacement of the frame. Millimetre-scale edge dust varies up the pane.
struct Glazing {
    V normal;
    float residue,rough;
    Glazing(const Ray& h,V p,V n,float width){
        Panel pane;pane.find(h,p);
        Axes st;
        if(pane)st=pane.st;
        else st.project(p,n);
        float edge=0.f;
        float u=st.u,v=st.v;
        float s=dot(p,st.a)-u,t=dot(p,st.b)-v;
        float offset=noise(s*3.724f+dot(p,n)*.417f,t*3.13f);
        V slope{};
        if(pane){
            float x=unorm(u/pane.w),y=unorm(v/pane.h);
            float bow=.0057f+.0107f*offset;
            slope=(st.a*((1.f-y*y)*x*pane.h/pane.w)+st.b*((1.f-x*x)*y))*bow;
            edge=smooth(1.f-pane.inset()/.078f);
        }
        float x=p.x*.83f+p.y*.591f;
        float run=streak(x,p.z);
        float wipe=noise(4.127f*u+offset*7.f,v*6.53f);
        float wash=noise(x*1.67f,p.z*.752f+offset);
        float patch=fade(width,.317f);
        slope+=st.a*((wash-.5f)*.0041f)+st.b*((wipe-.5f)*.0023f*patch);
        normal=deflect(n,n,slope*fade(width,.648f));
        residue=sat(.55f*edge+.24f*sq(wipe)+.258f*run)*patch;
        rough=.014f+.046f*residue+.023f*offset;
    }
};

inline float panelTone(const Panel& panel,V p,V n){
    if(!panel)return noise(dot(p,n)*7.12f,p.z*.36f);
    V origin=p-panel.st.a*panel.st.u-panel.st.b*panel.st.v;
    return noise(origin.x*7.699f+origin.z*2.73f,origin.y*6.84f+origin.z*4.16f);
}
template<class Surface> inline void metal(const Library& scans,Role role,const Ray& hit,
                    V p,V n,float width,const Panel& plate,Surface& out){
    bool crane=hit.ornament();
    bool brass=crane||role==Role::Bronze;
    Axes st;
    if(plate)st=plate.st;
    else st.project(p,n);
    float w=fade(width,brass?.062f:.427f);
    float macro=noise(p.x*.35f+.763f*p.y,p.z*.411f);
    float dirt=streak(p.x*.526f+p.y*.847f,p.z);
    float spot=noise(st.u*11.63f,st.v*13.81f);
    float edge=plate?band(plate.inset(),.007f,width):0.f;
    out.grain=st.a;
    if(brass){
        // Relative oxide concentration derived from the irregular surface
        // of a scan. Its red iron colour is deliberately removed. Copper
        // darkens to umber first and only turns green in retained moisture.
        V q=crane?p-V{-623.f,591.f,5.f}:p;
        float u=q.x*.837f+q.y*.527f+.37f*q.z,v=q.z+.43f*q.y-.271f*q.x;
        float pit=noise(317.f*u+12.f*v,296.3f*v);
        Grain g=scans[Oxide].sample(3.63f*u,3.63f*v,width*3.63f);
        float pool=.43f*spot+.57f*noise(u*34.63f,v*17.227f);
        float fleck=fade(width,.0047f)*(pit-.5f);
        float retention=.085f*(1.f-n.z)+.064f*(.5f-dirt)-.19f*edge;
        float patina=.571f*pool+.311f*(1.f-luminance(g.ratio))+retention-.164f*g.pore;
        float olive=smooth((patina-.391f)*3.04f)*w;
        float salt=smooth((patina-.578f)*5.71f)*w;
        V age=out.albedo*g.dye(.363f,.097f)*V{.928f,.813f,.699f};
        age=mix(age,V{.093f,.065f,.032f},olive*.653f);
        age=mix(age,V{.039f,.106f,.086f},salt*.792f);
        out.albedo=mix(out.albedo,age*(.916f+.121f*spot+.14f*fleck),w);
        out.rough=mix(out.rough,.361f+.137f*olive+.65f*g.rough-.046f*edge,w);
        out.oxide=sat(olive*.63f+salt*.29f);
        out.normal=deflect(n,out.normal,(st.slopes(g,n)*.584f+st.b*(fleck*.083f))*w);
    }else if(role==Role::Gold){
        float close=fade(width,.007f);
        Grain g=scans[Oxide].sample(st.u*2.79f,st.v*2.79f,width*2.79f);
        float scar=smooth((.56f*spot+.47f*dirt-.531f-.31f*g.cavity)*4.326f);
        out.albedo=out.albedo*mix(white,V{1.f,.963f,.934f}*g.dye(.181f,.12f),w);
        out.albedo*=1.f-.15f*w*scar;
        out.rough+=w*(.058f*scar+.61f*g.rough);
        out.normal=deflect(n,out.normal,st.slopes(g,n)*(.399f*close));
    }else{
        // Material grain runs down each extrusion, even on the curved facade.
        float u=st.u+dot(p,st.a)*.031f,v=st.v;
        float rake=noise(u*1.32f,v*223.f+.341f*spot)-.5f;
        float hair=noise(u*4.692f,v*1507.f)-.5f;
        rake=rake*fade(width,.011f)+.62f*hair*fade(width,.0023f);
        float batch=panelTone(plate,p,n);
        // A measured plate supplies broad surface marks under the brushing.
        // Remove its original blue paint. Do not tile its sheet edges.
        Grain scuff=scans[Plate].sample(.716f*u+batch,.81f*v+macro*.057f,width);
        float abrasion=std::clamp(luminance(scuff.ratio)-1.f,-.44f,.41f);
        float rain=smooth((dirt-.446f)*3.83f);
        float gain=.91f+.108f*macro+.111f*batch-.093f*rain+.287f*rake;
        V grain=mix(V{.864f,.932f,1.f},white,sat(.47f*macro+.48f*batch));
        out.albedo=out.albedo*mix(white,grain*(gain+.183f*abrasion+.093f*edge),w);
        float satin=.267f+.041f*batch+.064f*rain+.181f*rake-.066f*edge+.588f*scuff.rough;
        out.rough=mix(out.rough,satin,w);
        V tilt=st.b*((macro-.5f)*.019f+rake*.041f)+st.slopes(scuff,n)*.108f;
        out.normal=deflect(n,out.normal,(tilt+plate.lip(.0034f,width)*.89f)*w);
    }
}

// Dielectric varnish and conductor film use the same visible-normal
// integrator, with separate base reflectance and absorption.
template<class Transport,class Surface> inline V coat(const Transport& t,Role type,const Surface &s,
                     const Material& m,V diffuse,V ambient,V direct,V p,V d,V key,V ng,
                     float distance,float width,u32 seed){
    V n=s.normal;
    bool alloy=type==Role::Brushed||type==Role::Louvres;
    bool bronze=type==Role::Bronze;
    bool floor=type==Role::Terrazzo||type==Role::Linoleum;
    float f=power5(1.f-sat(-dot(n,d)));
    float conductor=bronze?.833f*(1.f-s.oxide):alloy?sat(.183f+.887f*m.metal):0.f;
    float rough=s.rough;
    Polish ggx(n,s.grain,rough,alloy?.764f:bronze?.063f:floor?.12f:.31f);
    V f0=mix(white*(floor?.041f:.048f),s.albedo,conductor);
    V edge=mix(f0,white,f);
    V shape;
    if(distance<(alloy?166.f:bronze?96.f:26.f)){
        shape=ggx.mirror(t,p,d,ng,ambient,width,rough,seed);
    }else shape=t.sky(reflect(d,n),max(rough,.36f));
    float exposure=.42f+.58f*sat(.5f+.76f*n.z);
    shape=mix(shape,ambient*exposure,.113f+.17f*rough);
    // Preserve a diffuse substrate under oxide, wood varnish and powder coat.
    float front=1.f-(alloy?.573f:.81f)*conductor;
    V base=diffuse*(white-edge*.685f)*front;
    V sun=mix(f0,white,power5(1.f-sat(dot(key,unit(key-d)))));
    V reflected=edge*shape+direct*sun*ggx.direct(-d,key);
    if(bronze)base+=s.albedo*ambient*.291f;
    if(alloy)base+=s.albedo*ambient*(type==Role::Louvres?.194f:.114f);
    return base+reflected;
}
} // namespace patina
