// Resurfacing the Xianlin stage. Each coating belongs to a world-space
// support, a rest surface, an actual wood panel or a particular binding.
// The optional bank is never consulted by the travelling renderer.
#pragma once
#include "texture.hpp"
#include "specular.hpp"

namespace patina {
inline float band(float distance,float radius,float width){
    float f=max(.000001f,width);
    return smooth(.5f+.5f*(radius-distance)/f)*min(1.f,radius/f);
}
inline float fade(float width,float period){
    return 1.f-smooth((width/period-.16f)*1.63f);
}
inline V deflect(V n,V normal,V slope){
    V v=unit(normal+(slope-n*dot(n,slope)));
    return dot(n,v)<.6f?unit(n+v):v;
}
inline float streak(float a,float b){
    return .61f*noise(a*6.24f,b*.73f)+.26f*noise(a*22.3f,b*1.13f)+
           .13f*noise(a*81.2f,b*2.91f);
}

// Binding coordinates carry the volume number and the gilding mask.
// bindery.cover clamps both endpoints of each paperboard to one U,
// so the stamp stops at the hinge. A fabric weave cannot use that U:
// it would stretch a single column of texels down the whole board.
struct CoverUV {
    float u,v;
    V across,up;
};

inline CoverUV jacket(const Ray& hit,V n) {
    const auto& ray=hit.raw.hit;
    const auto& mesh=*hit.proto;
    // The stage reader checks each block of 160 triangles and 84 points.
    // Four 19-vertex rings and one inset box. Use the straight-sided
    // ring just above the bevel. The fore-edge has a separate mapping.
    const V* spine=mesh.rest+(ray.primID/160u)*84u+19;
    const auto tri=mesh.tri[ray.primID];
    const auto& m=hit.ref->mat;
    auto world=[&](V a){return delta(m,a);};
    V p=mesh.rest[tri.a]*(1.f-ray.u-ray.v)+mesh.rest[tri.b]*ray.u+mesh.rest[tri.c]*ray.v;
    V x=unit(world(ex)),y=unit(world(ey)),up=unit(world(ez));
    V q=world(p-spine[1]);
    unsigned f=ray.primID%160u,edge=(f/2)%19u;
    if(f>=114)return {dot(q,x),dot(q,y),x,y};
    if(edge==18)return {dot(q,y),dot(q,up),y,up};

    // Integrate the actual polygonal spine from the left hinge, preserving
    // arc length on the curved surface and at both joins to the boards.
    float run=0.f;
    for(unsigned j=1;j<edge;j++)run+=length(world(spine[j+1]-spine[j]));
    V a=world(spine[edge+1]-spine[edge]);
    V tangent=unit(a);
    if(edge==0)run=-length(a);
    float s=run+dot(world(p-spine[edge]),tangent);
    V across=cross(up,n);
    if(dot(across,tangent)<0.f)across=-across;
    return {s,dot(q,up),unit(across),up};
}

template<class Surface> inline void book(const Library& scans,const Ray& hit,V n,float width,Surface& out){
    const UV uv=hit.texcoord();
    if(uv.u<0.f){
        V p=hit.rest_point();
        float fibre=noise(149.f*p.x,152.f*p.y);
        float deckle=noise(1427.f*p.y,p.x*27.4f);
        out.albedo=out.albedo*V{.973f,.918f,.815f}*
            (.92f+.142f*fibre+.21f*(deckle-.5f)*fade(width,.0017f));
        out.rough=.724f;
        return;
    }
    float u=(fract(uv.u)-.01f)/.98f,v=fract(uv.v);
    float rim=abs(u-.5f);
    u32 bay=hash(hit.instance*5173u+327u),volume=hash(bay+u32(uv.u)*657u);
    float lot=rand01(bay),seed=rand01(volume),age=rand01(volume+17);
    auto scan=lot<.24f?Leather:Linen;
    CoverUV st=jacket(hit,n);
    V x=st.across,up=st.up;
    // A tighter weave than the coarse upholstery source. Reduce the
    // fibre footprint and widen the pixel filter in the same ratio.
    float pitch=scan==Leather?1.34f:1.94f;
    V ray{hit.raw.ray.dir_x,hit.raw.ray.dir_y,hit.raw.ray.dir_z};
    float stretch=1.f/max(.138f,abs(dot(n,ray)));
    Grain cloth=scans[scan].sample(seed*.32f+pitch*st.u,pitch*st.v+age*.26f,width*pitch,
                                   stretch,dot(ray,x),dot(ray,up));
    float w=fade(width,.018f);
    float gold=smooth(out.foil*2.41f);
    float grain=cloth.pore*.45f+cloth.cavity*.35f;
    float burnish=smooth((rim-.36f)*10.f);
    float dust=noise(3.82f*u+age,seed+3.12f*v);
    float hand=noise(8.92f*u+lot,34.63f*v+seed);
    float shoulder=smooth((v-.78f)*4.6f);
    float wear=smooth((.53f*hand+.47f*dust+grain-.58f)*4.63f)*w;
    float use=(.62f*burnish+.49f*shoulder+.36f*sq(1.f-v));
    V albedo=out.albedo;
    // Ageing happens to a complete edition, with occasional rebound copies.
    float tint=rand01(bay+103u);
    V dye=mix(V{.766f,.817f,.881f},V{1.062f,.986f,.958f},tint);
    if(seed>.927f)dye=dye*V{.798f,.961f,1.142f};
    float sunning=sq(age)*smooth((v+.13f*dust-.31f)*1.34f);
    dye=dye*mix(white,V{1.186f,1.23f,1.173f},sunning);
    float shadow=1.f-.263f*sq(smooth((rim-.32f)*6.7f))-.13f*sq(1.f-v);
    float hide=scan==Leather?1.f:0.f;
    V faded=mix(albedo*dye*(.792f+.205f*age+.159f*dust),V{.494f,.329f,.211f},
                (.096f+.133f*age)*use*wear);
    float yarn=.146f*(noise(731.f*st.u+age,282.f*st.v+seed)-.5f)*fade(width,.0023f);
    V clothDye=cloth.dye(.844f,.271f)*(.999f+.291f*grain+yarn);
    albedo=mix(faded*clothDye,albedo*mix(white,clothDye,.37f),gold);
    float head=band(abs(v-.961f),.0042f,width/.28f);
    float tail=band(abs(v-.036f),.0036f,width/.28f);
    float scored=(head+tail)*smooth(.45f+lot)*w;
    out.albedo=albedo*(shadow*(1.f-.26f*scored));
    V bump=(x*cloth.x+up*cloth.y)*(.396f-.237f*gold);
    bump+=x*((u-.5f)*(.13f+.18f*burnish));
    bump+=up*(.1f*scored*(v<.5f?-1.f:1.f));
    out.normal=deflect(n,out.normal,bump*w);
    out.rough=mix(.649f+.094f*age-.193f*hide-.11f*use,.317f,gold)+.62f*cloth.rough;
}

// The gate is a set of inclined bush-hammered slabs with flush, sawn
// cheeks and a separate run of smooth concrete. Do not reuse a wall's
// vertical UVs on the tilted fronts or add a second row of hammer pits.
template<class Surface> inline void gate(const Library& m,Role type,const Material& mat,
                                         V p,V n,float width,Surface& out){
    V q=scope::tabletAxes(p);
    V along{scope::tx,scope::ty,0.f};
    V vertical=unit(cross(scope::tabletNormal(),along));
    bool face=type==Role::Tablet;
    Axes st{along,face?vertical:ez,q.x,q.z*(face?1.03354f:1.f)};
    if(abs(dot(n,along))>.74f||abs(n.z)>.8f)st.project(p,n);
    float u=st.u,v=st.v;
    float weight=fade(width,.127f);
    float fine=fade(width,.007f);
    // Both pieces are stone. The tie holes in cast concrete belong on
    // formwork left exposed elsewhere on campus, never on this sawn slab.
    Grain cut=m[Grit].sample(u+.119f,v-.09f,width);
    Grain dirt=m[Weather].sample(u*.84f+.72f,v*.91f,width*.91f);
    float body=.31f*noise(1.37f*u,v*1.79f)+.43f*noise(5.92f*u+v*.76f,v*4.96f)
                +.26f*luminance(dirt.ratio);
    float span=abs(fract(q.x/6.52794f)-.5f)*6.52794f;
    float distance=(face||span<1.346f?2.4066f:1.53882f)-q.z;
    float base=smooth((.37f-q.z+.22f*(body-.62f))*4.4f);
    float run=streak(u,v);
    float bleed=noise(38.7f*u+v*.43f,.67f*v+body);
    float thread=noise(91.f*u+.67f*bleed,v*5.32f);
    float gate=.61f*run+.26f*bleed+.13f*thread;
    float flood=smooth((gate+.12f*(body-.61f)-.493f)*5.87f);
    float mottling=noise(u*26.21f+v,v*19.79f+bleed*.737f);
    // A sheltered joint bleeds more gradually than an exposed one.
    // Avoid a continuous hard band directly below the coping.
    float joint=noise(u*.964f,body*.16f);
    float skirt=.049f+(.133f+.282f*joint)*sq(flood)+.124f*sq(run);
    float head=smooth(1.256f-(distance+.104f*(mottling-.5f))/skirt);
    // Old wash drains in narrow rivulets. Their edges fray and their
    // intensity decays as they leave the damp stone at the coping.
    float rinse=sat(.736f+.294f*mottling-.731f*distance+.139f*(thread-.5f));
    float soak=(face?.196f:.571f)*(.143f+.857f*flood)*head*rinse*(.71f+.51f*joint);
    float bloom=smooth((.44f-body-.4f*dirt.pore)*6.78f);
    float pit=sat(-cut.cavity-.47f*cut.pore);
    V baseDye=face?mix(mat.albedo,V{.143f,.171f,.195f},.77f):
                 mix(mat.albedo,V{.162f,.231f,.263f},.86f);
    float strength=face?.984f:.872f;
    V pixels=cut.dye(strength,.36f)*dirt.dye(face?.27f:.309f,.18f);
    V stone=baseDye*pixels*(.867f+.213f*body-.387f*pit);
    stone=mix(stone,stone*V{.304f,.351f,.37f},soak);
    stone=mix(stone,V{.059f,.074f,.047f},sat(.589f*base*(.63f+run)));
    float fleck=(.24f*base+.225f*head+.048f)*bloom;
    stone=mix(stone,V{.463f,.462f,.437f},fleck);
    if(face){
        float lip=1.f-smooth(abs(distance)*35.f);
        float shard=smooth((cut.pore+cut.cavity-.133f)*4.7f);
        stone+=V{.141f,.152f,.18f}*(shard*(.58f+.42f*lip)*fine);
    }
    out.albedo=mix(out.albedo,stone,weight);
    float rough=(face?.769f:.58f)+cut.rough+.18f*pit-.112f*soak;
    out.rough=mix(out.rough,rough,weight);
    V baseNormal=n;
    out.normal=deflect(n,baseNormal,st.slopes(cut,n)*(weight*(face?.58f:.313f)));
}

// A shaded lime wall carries cooler, slightly chalky patches, but the
// ochre stays in the rain runs. Retain real block boundaries. Brickwork
// here is only used for walls with no individual brick geometry.
template<class Surface> inline void stone(const Library& m,Role type,V p,V n,
                                          const Panel& panel,float width,Surface& out){
    Axes st;st.project(p,n);
    bool plaster=type==Role::Lime,wall=type==Role::Facade;
    bool brick=type==Role::Brickwork&&abs(n.z)<.43f;
    bool washed=type==Role::Plinth||type==Role::Ground;
    bool tile=type==Role::Terrazzo||type==Role::Linoleum;
    float u=st.u,v=st.v;
    float close=fade(width,.182f);
    float hue=noise(.27f*u,.28f*v),cloud=noise(.721f*u+.217f*v,1.026f*v);
    float k=streak(u,v);
    float runoff=smooth((k*.74f+cloud*.26f-.575f)*5.2f);
    float damp=washed?.279f:plaster?.257f:.13f;
    Scan scan=plaster?Plaster:brick?BrickFace:Grit;
    if(type==Role::Plinth)scan=BrushedCement;
    if(type==Role::Ground)scan=Worn;
    if(type==Role::Terrazzo)scan=Chips;
    float frequency=type==Role::Terrazzo?1.f/.839f:1.f;
    Grain g=m[scan].sample(u*frequency,v*frequency,width*frequency);
    // A second, differently oriented weathering pass breaks large repeats.
    float a=u*.823f+v*.311f,b=v*.823f-u*.311f;
    Grain rain=m[Weather].sample(a,b,width*.88f);
    float relief=.34f*rain.pore+.23f*rain.cavity;
    float coat=plaster?.86f:brick?.81f:wall?.65f:tile?.26f:.61f;
    float height=plaster?.473f:brick?.86f:wall?.26f:tile?.061f:.384f;
    if(type==Role::Terrazzo)coat=.511f;
    if(type==Role::Ground)coat=.427f;
    V pattern=g.dye(coat,.35f)*rain.dye(damp,.53f);
    float dry=.86f+.135f*hue+.14f*cloud+.237f*g.cavity+.142f*g.pore+relief*damp;
    if(wall){
        // Approximate the light grey cladding of Duxia with fine stone.
        // Sparse bedding and a washed return turn across the real sill.
        float bed=noise(1.453f*u,v*8.945f+.847f*cloud);
        float stripe=noise(5.9f*u,v*.975f);
        dry*=.889f+.145f*bed+.133f*stripe;
        pattern=pattern*V{1.258f,1.167f,1.103f};
    }
    // Unlike a tiled stone facade, real cut blocks have legible contact
    // shadows. This is the measured edge of the mesh, never a grid overlay.
    float edge=panel?band(panel.inset(),wall?.018f:.005f,width):0.f;
    float edgeWash=panel?smooth(1.f-panel.inset()/.123f):0.f;
    dry*=1.f-damp*runoff*(.43f+.67f*edgeWash);
    if(type==Role::Terracotta)dry*=.919f+.173f*noise(u*4.12f,v*.56f);
    if(type==Role::Linoleum){
        float wax=.5f*cloud+.29f*hue+.21f*luminance(rain.ratio);
        dry=.82f+.196f*wax+.077f*g.cavity;
    }
    if(tile){
        float polish=type==Role::Linoleum?.332f:.207f;
        out.rough=mix(out.rough,polish+.137f*(cloud-.49f)+.079f*rain.pore,.83f);
    }else{
        out.rough=mix(out.rough,plaster?.814f:wall?.51f:brick?.714f:.662f,.62f)
                   +g.rough*.741f+.084f*(.5f-hue)-.116f*runoff;
    }
    V tint=mix(white,V{.764f,.81f,.856f},runoff*damp);
    out.albedo=out.albedo*mix(white,pattern*tint*dry,close)*(1.f-.33f*edge);
    if(plaster)out.albedo=out.albedo*V{.977f,.99f,1.022f};
    if(washed&&abs(n.z)<.51f){
        float stain=smooth((.413f+cloud*.265f-(p.z+3.96f))*2.37f);
        out.albedo=out.albedo*mix(white,V{.576f,.67f,.58f},stain*close);
    }
    V bump=st.slopes(g,n)*height+panel.lip(.0038f,width)*.437f;
    out.normal=deflect(n,out.normal,bump*close);
}

template<class Surface> inline void wood(const Library& m,Role type,const Panel& board,V p,V n,
                                         float width,Surface& out){
    const bool paint=type==Role::Lacquer;
    Axes st;
    if(board){
        st=board.st;
        float line=dot(p,st.b)-st.v;
        float batch=noise(line*19.73f,dot(p,st.a)-st.u);
        st.v+=.869f*batch;st.u+=2.11f*batch;
    }else{
        st.project(p,n);
        if(abs(n.z)<.38f){std::swap(st.u,st.v);std::swap(st.a,st.b);}
    }
    float u=st.u,v=st.v;
    float sap=noise(.762f*u,5.45f*v);
    float track=noise(.83f*u+sap,v*39.f+1.641f*sap);
    float w=fade(width,.093f);
    float cut=fade(width,.007f);
    float sway=.047f*(sap-.5f)+.0061f*(track-.5f);
    Grain g=m[Walnut].sample(u,v+sway,width);
    float dust=smooth((n.z-.68f)*3.51f)*noise(1.23f*u,.92f*v);
    float edge=board?band(board.inset(),.0031f,width):0.f;
    float flecks=smooth((.65f*track+.35f*sap-.563f)*5.13f);
    float wear=edge*(.352f+.65f*flecks);
    float dye=.834f+.155f*sap+.067f*track+.068f*cut*g.cavity;
    V grain=g.dye(paint?.614f:1.821f,.54f);
    if(!paint)grain=grain*V{1.11f,.989f,.827f};
    float weather=(paint?.109f:.133f)*wear;
    V wood=mix(out.albedo*grain*dye,V{.417f,.208f,.083f},weather);
    wood+=V{.019f,.016f,.014f}*dust;
    out.albedo=mix(out.albedo,wood,w);
    float r=(paint?.328f:.373f)+.836f*g.rough+.137f*(sap-.5f)+.17f*dust-.09f*wear;
    out.rough=mix(out.rough,r,w);
    V bump=st.slopes(g,n)*(paint?.584f:1.451f)+st.b*(.026f*(track-.5f));
    out.normal=deflect(n,out.normal,(bump+board.lip(.0024f,width)*.821f)*w);
}

template<class Surface> inline void fibre(const Library& scans,Role type,V p,V n,float width,Surface& out){
    if(width>.041f)return;
    Axes st;st.project(p,n);
    const bool hide=type==Role::Hide;
    Grain g=scans[hide?Leather:Linen].sample(st.u,st.v,width);
    float w=fade(width,.068f);
    float nap=noise(3.2f*st.u,6.11f*st.v);
    float twill=hide?0.f:noise(97.6f*st.u+nap,22.7f*st.v)-.5f;
    V dye=g.dye(hide?.737f:1.47f,.23f)*(.893f+.183f*nap+.213f*g.cavity+twill*.239f);
    out.albedo=out.albedo*mix(white,dye,w);
    out.rough=mix(out.rough,(hide?.438f:.756f)+.61f*g.rough,w);
    out.normal=deflect(n,out.normal,st.slopes(g,n)*(.569f*w));
}
} // namespace patina
