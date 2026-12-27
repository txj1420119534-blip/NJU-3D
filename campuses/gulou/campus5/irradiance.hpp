// World-space diffuse cache. A visible hit receives the direct sun and
// scattered skylight, then contributes its albedo back to the probe.
// Upper and lower hemispheres are stored separately to keep the ground bounce.
constexpr int NX=46,NY=134,NZ=9;
struct Bounce{V upper,lower;};
vector<Bounce> field;
const V skyFill={.291f,.389f,.566f};
const V keyLight={1.91f,1.44f,.99f};
float cloud=1.f,exposure=1.f;
void bake(){
    field.resize(NX*NY*NZ);
    breeze=.5f;
    constexpr int NS=64;
    #pragma omp parallel for schedule(dynamic,64)
    for(int j=0;j<int(field.size());++j){
        V o={float(-81+3*(j%NX)),float(-371+3*(j/NX%NY)),-10.6f+2.65f*(j/(NX*NY))};
        V upper{},lower{};
        for(int k=0;k<NS;++k){
            float z=(k+.5f)*(2.f/NS)-1.f;
            float r=sqrtf(1-z*z);
            V d={cosf(k*2.399963f)*r,sinf(k*2.399963f)*r,z};
            auto q=trace(o,d,52);
            V emission=z>0?skyFill:V{.093,.081,.061};
            if(q.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
                auto m=mat(q);
                V h=o+d*q.ray.tfar;
                V g={q.hit.Ng_x,q.hit.Ng_y,q.hit.Ng_z};
                auto &t=refs[q.hit.instID[0]];
                V n=unit({dot(g,t.norm[0]),dot(g,t.norm[1]),dot(g,t.norm[2])});
                if(dot(n,d)>0)n=n*(-1);
                V off=h+n*.006f;
                RTCRay rq{off.x,off.y,off.z,.003f,sun.x,sun.y,sun.z,breeze,74.f,~0u,0,0};
                rtcOccluded1(scene,&rq);
                emission=m.color*(skyFill*(.48f+.27f*n.z)+keyLight*(rq.tfar>0?sat(dot(n,sun)):0.f));
                if(m.mode==1)emission=emission+V{.057,.089,.022};
                if(m.mode==8)emission=emission+V{1.85,1.21,.64};
            }
            auto &hem=z>0?upper:lower;
            hem=hem+emission*((.55f+.9f*fabsf(z))*2/NS);
        }
        field[j]={upper,lower};
    }
    fprintf(stderr,"Diffuse volume %zu probes x %d rays\n",field.size(),NS);
}
V indirect(V p,V n){
    V base=skyFill*(.73f+.32f*n.z)+V{.075f,.053f,.028f}*(1-n.z);
    float u=(p.x+81)/3,v=(p.y+371)/3,w=(p.z+10.6f)/2.65f;
    float f=fade(min(min(u,NX-1-u),min(min(v,NY-1-v),min(w,NZ-1-w)))*.65f);
    if(f<=0)return base;
    int x=int(u),y=int(v),z=int(w);
    int ix=(z*NY+y)*NX+x;
    auto at=[&](int i){
        auto &voxel=field[i];return mix(voxel.lower,voxel.upper,.5f+.45f*n.z);
    };
    auto level=[&](int i){
        return mix(mix(at(i),at(i+1),u-x),mix(at(i+NX),at(i+NX+1),u-x),v-y);
    };
    return mix(base,level(ix)*1.26f+V{.046,.039,.031},.72f*f);
}
