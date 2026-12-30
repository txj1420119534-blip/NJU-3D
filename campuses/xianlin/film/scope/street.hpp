// Surface layers used by the optional close pass on Jinda Road.
// The chalk band is the original mesh fitted to each trunk. Keep world
// metres for the marks but use prototype height to locate its edges.
#pragma once
#include "../stage.hpp"

namespace scope {
// The avenue is already tessellated as individual bricks. Keep its
// original joints and shades. Add shallow relief within each face.
template<class Surface> inline void paving(V p,V n,float width,Surface& out){
    if(width>.041f||n.z<.84f)return;
    float m=1.f-smooth(22.f*width);
    float fine=1.f-smooth(214.f*width);
    float a=noise(p.x*8.2f,p.y*7.3f);
    float b=noise(p.x*49.3f+a,p.y*71.41f);
    float w=noise(p.x*236.f,p.y*222.f+b*.641f);
    float stone=noise(p.x*271.f+b*.51f,p.y*177.f);
    float fleck=smooth((stone*w-.434f)*6.9f);
    V grain=mix(V{.847f,.822f,.783f},V{1.135f,1.118f,1.154f},b);
    out.albedo=out.albedo*mix(white,grain,m)*(.898f+.201f*a);
    out.albedo=mix(out.albedo,V{.353f,.312f,.287f},fine*.247f*fleck);
    out.normal=unit(n+V{w-.5f,stone-.5f,.0f}*(.164f*fine)+V{a-.5f,b-.5f,.0f}*(.062f*m));
    out.rough=.617f+.182f*b;
}

template<class Surface> inline void street(const Ray& hit,const Material& mat,V p,V n,
                                           float width,Surface& out){
    float near=1.f-smooth(16.8f*width);
    if(near<=0.f)return;
    float fine=1.f-smooth(183.f*width);
    float seed=rand01(hit.instance*947u);
    V local=hit.ref->basis.inverse(p-hit.ref->mat.centre());
    if(hit.proto->chalk){
        float x=p.x*.782f+.641f*p.y,y=p.y*.782f-.641f*p.x;
        float a=noise(13.f*x,12.f*y+p.z*4.2f);
        float b=noise(51.f*x+6.43f*p.z,46.f*y+p.z*10.3f+a);
        float c=noise(114.f*x+5.4f*p.z+a,127.f*y+p.z*19.3f+b);
        float flake=noise(122.f*x-4.f*y,b+53.f*p.z+43.f*y);
        float body=.509f*a+.311f*b+.18f*c;
        float scar=smooth((body-.586f)*5.76f)*(.32f+.68f*flake);
        float line=1.032f-.05f*seed-.039f*a+.031f*(b-.5f)+.012f*(c-.5f);
        float stroke=smooth((line-local.z)/max(.0047f,width));
        float splash=smooth((.39f+body*.073f-local.z)*2.86f);
        float chalk=smooth((local.z-.061f-.047f*a)*11.f)*stroke*(1.f-.745f*scar);
        V lime=mat.albedo*mix(V{.798f,.737f,.658f},white,1.f-splash);
        lime*=.73f+.279f*body+.08f*(flake-.5f)*fine;
        V bark=V{.156f,.122f,.087f}*(.54f+.56f*a+.35f*c);
        out.albedo=mix(out.albedo,mix(bark,lime,chalk),near);
        V ripple={(a-.5f)*.28f+(c-.5f)*.33f,(b-.5f)*.46f,(flake-.5f)*.13f};
        out.normal=unit(n+ripple*near);
        return;
    }
    // Powder-coated steel and moulded tyre surfaces. Dust is concentrated
    // near the contact patch and kept off the raised shoulder of the seat.
    float u=local.x+.429f*local.y,v=local.z+local.y*.764f;
    float a=noise(u*41.3f+seed,v*57.8f);
    float b=noise(u*438.f+16.1f*seed,v*398.f+a);
    float dust=smooth((.57f-local.z)*2.2f)*(.54f+.37f*seed+.32f*a);
    if(mat.kind==Alloy){
        out.albedo=out.albedo*(.869f+.23f*seed+.158f*(a-.5f));
        out.rough=mix(mat.rough,mat.rough*.643f+.047f*seed+.108f*dust,near);
    }else if(mat.kind==Matte&&mat.albedo.y<.04f){
        bool lens=mat.albedo.x>.28f;
        float t=lens?.174f:(local.z>.67f?.376f:.537f);
        out.rough=mix(mat.rough,t+.076f*a+.056f*seed,near);
        out.albedo*=.945f+.374f*seed+.263f*(a-.5f)+.173f*(b-.5f)*fine;
        if(lens)out.albedo*=1.077f+.248f*a;
    }
    out.albedo=mix(out.albedo,V{.141f,.106f,.081f},dust*(.051f+.085f*b)*near);
    out.normal=unit(n+V{a-.5f,b-.5f,a-b}*(.014f*near+.047f*fine));
}
} // namespace scope
