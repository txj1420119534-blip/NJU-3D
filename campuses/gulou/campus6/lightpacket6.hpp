// Photometric evaluation shared by the ordinary lens and the 8-ray lens.
// Include inside Eventide after the finite, spatially binned fixtures.
// A shadow ray remains attached to its own surface and its own light.
// Only the Embree traversal is shared.
struct KeyRay{
    V start,dir,flux;
    float length,cosine,normal;
};
struct Lobe{
    Material matl{};
    V point{},normal{},incoming{};
    float wet=0;
    int cell=-1;
    bool leaf=false,metal=false,indirect=false;
    V matte{},gloss{};
    void set(Material m,V p,V n,V d,float puddle,bool bounce){
        matl=m;point=p;normal=n;incoming=d;wet=puddle;
        cell=here(p);
        leaf=m.mode==1||m.mode==18;
        metal=m.mode==6||m.mode==15||m.mode==20||m.mode==26;
        indirect=bounce;
    }
    inline bool ray(int i,KeyRay& r)const{
        const auto &f=fixtures[i];
        V delta=f.pos-point;
        float l2=dot(delta,delta);
        if(l2>=f.radius*f.radius||l2<.006f)return false;
        float l=sqrtf(l2);
        V dir=delta*(1.f/l);
        bool outside=i<practicals;
        float nl=dot(dir,normal);
        float w=leaf?.61f*fabsf(nl)+.118f:sat(nl);
        if(w<=.002f)return false;
        float fall=fade((f.radius-l)*.43f);
        if(f.cone>=-1.f){
            float aim=-dot(f.axis,dir);
            float cut=f.cone<0.f?(outside?.216f:.19f)+(outside?.784f:.81f)*sat(aim):
                .012f+.988f*fade((aim-f.cone)/max(.01f,(1.f-f.cone)*.66f));
            fall*=cut;
        }
        float reach=fall/(.87f+l2);
        if(reach<.000075f)return false;
        float near=outside?.31f:.367f;
        r={point+normal*(nl>0?.003f:-.003f),dir,f.rgb*reach*(outside?1.18f:1.09f),max(.005f,l-near),nl,w};
        return true;
    }
    inline void add(const KeyRay& r,float open){
        matte=matte+r.flux*(r.normal*(.038f+.962f*open));
        if(indirect||open<=.0f||r.cosine<=0.f)return;
        float edge=sat(1.f+dot(normal,incoming));
        float h=sat(dot(unit(r.dir-incoming),normal));
        float fresnel=.06f+.94f*sq(sq(edge));
        float level=.134f*powf(h,27.f);
        if(wet>.01f)level+=wet*fresnel*(5.21f*powf(h,68)+29.f*powf(h,443.f));
        if(metal)level+=3.1f*powf(h,70.f);
        gloss=gloss+r.flux*level;
    }
    inline void traceOne(){
        if(cell<0)return;
        KeyRay r;
        for(int i:bins[cell])if(ray(i,r))add(r,shadow(r.start,r.dir,r.length));
    }
    inline V color()const{return matte*matl.color+gloss;}
};
inline V highlight(Material m,V p,V n,V eye,float wet,bool secondary){
    Lobe a;
    a.set(m,p,n,eye,wet,secondary);
    a.traceOne();
    return a.color();
}

// Delay only the last addition to the surface term. The projected colour
// and surface normal in Pixel are both retained for temporal integration.
struct DeferredLight {
    Lobe key;
    V ground{},lit{},reflected{};
    float glass=1;
    bool pending=false;
    void finish(Pixel& p)const{
        if(!pending)return;
        V total=lit+(ground+key.color());
        p.c=extinct(total,p.pos,key.incoming,p.dist)*glass+reflected;
    }
};
#ifdef NJU_DUSK_LIGHTS
inline void lamps8(DeferredLight* data,Pixel* out){
    unsigned todo=0;
    for(int k=0;k<8;k++)if(data[k].pending&&data[k].key.cell>=0)todo|=1u<<k;
    while(todo){
        int first=__builtin_ctz(todo);
        int c=data[first].key.cell;
        unsigned group=0;
        for(unsigned m=todo;m;m&=m-1){
            int j=__builtin_ctz(m);
            if(data[j].key.cell==c)group|=1u<<j;
        }
        todo&=~group;
        if(__builtin_popcount(group)<3){
            for(unsigned m=group;m;m&=m-1)data[__builtin_ctz(m)].key.traceOne();
            continue;
        }
        KeyRay keys[8];
        RTCRay8 packet{};
        RTCOccludedArguments args;
        rtcInitOccludedArguments(&args);
        args.flags=RTC_RAY_QUERY_FLAG_COHERENT;
        for(int id:bins[c]){
            alignas(32) int mask[8]={};
            unsigned live=0;
            for(unsigned m=group;m;m&=m-1){
                int j=__builtin_ctz(m);
                KeyRay& ray=keys[j];
                if(!data[j].key.ray(id,ray))continue;
                Fan6::set(packet,j,ray.start,ray.dir,.0015f,ray.length);
                mask[j]=-1;
                live|=1u<<j;
            }
            if(__builtin_popcount(live)>=3){
                rtcOccluded8(mask,scene,&packet,&args);
                for(unsigned m=live;m;m&=m-1){
                    int j=__builtin_ctz(m);
                    data[j].key.add(keys[j],packet.tfar[j]>=0.f?1.f:0.f);
                }
            }else{
                for(unsigned m=live;m;m&=m-1){
                    int j=__builtin_ctz(m);
                    const auto& ray=keys[j];
                    data[j].key.add(ray,shadow(ray.start,ray.dir,ray.length));
                }
            }
        }
    }
    for(int k=0;k<8;k++)data[k].finish(out[k]);
}
#endif
