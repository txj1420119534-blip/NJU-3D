// Groups of adjacent rays. Scene geometry, time, jitter, stop and visibility
// intervals are identical to the scalar camera. Retain scalar paths at edges,
// for glass, secondary reflections and for the small separate leaf scene.
#pragma once
namespace Negative6 {
struct Fan6 {
    V origin[8],dir[8];
    float ax[8],ay[8];
    RTCRayHit8 first{};
    RTCRay8 occ{};
    alignas(32) int mask[8]={};
    static inline void set(RTCRay8& r,int k,V o,V d,float near,float far){
        r.org_x[k]=o.x;r.org_y[k]=o.y;r.org_z[k]=o.z;
        r.dir_x[k]=d.x;r.dir_y[k]=d.y;r.dir_z[k]=d.z;
        r.tnear[k]=near;r.tfar[k]=far;r.time[k]=breeze;
        r.mask[k]=~0u;
    }
    inline void probe(){
        alignas(32) const int active[8]={-1,-1,-1,-1,-1,-1,-1,-1};
        for(int k=0;k<8;k++){
            set(first.ray,k,origin[k],dir[k],.0008f,FAR06);
            first.hit.geomID[k]=RTC_INVALID_GEOMETRY_ID;
        }
        RTCIntersectArguments args;
        rtcInitIntersectArguments(&args);
        args.flags=RTC_RAY_QUERY_FLAG_COHERENT;
        rtcIntersect8(active,scene,&first,&args);
    }
    inline RTCRayHit at(int k){
        return rtcGetRayHitFromRayHitN(reinterpret_cast<RTCRayHitN*>(&first),8,k);
    }
    // Only opaque first surfaces can share a shadow query.
    inline void sunlight(){
        bool any=false;
        for(int k=0;k<8;k++){
            auto q=at(k);
            if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID)continue;
            int mode=mat(q).mode;
            if(mode==19)continue;
            V n=worldNormal(q,dir[k]);
            float incidence=dot(n,sun);
            if(incidence<=0&&mode!=1&&mode!=18)continue;
            float t=q.ray.tfar;
            V p=origin[k]+dir[k]*t;
            V start=p+n*(incidence>0?.00149f:-.00149f);
            V ray=unit(sun+V{.0071f*ax[k],.0071f*ay[k],.0031f*(ax[k]+ay[k])});
            set(occ,k,start,ray,.0015f,t<143?246.f:545.f);
            mask[k]=-1;any=true;
        }
        if(any){
            RTCOccludedArguments args;
            rtcInitOccludedArguments(&args);
            args.flags=RTC_RAY_QUERY_FLAG_COHERENT;
            rtcOccluded8(mask,scene,&occ,&args);
        }
    }
    inline float visible(int k)const{
        return mask[k]?(occ.tfar[k]>=0.f?1.f:0.f):-1.f;
    }
};
}
