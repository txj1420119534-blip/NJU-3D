// Wide-open bicycle insert. Keep the aperture of the original camera.
// The stratification happens *at ray launch*. Reconstruction uses linear
// radiance and axial depth before shutter, glare, response curve and grain.
// This header is only enabled for the separately compiled insert.
#pragma once
namespace Iris6 {
inline float radiusRatio(int x,int y,int j,int strata,float px,float py){
    // Uniform disk area, one independent hit in each annular stratum.
    // With two global radii per frame, coherent rings pulsed over the
    // blurred canopy. Keep the existing pupil angle but scramble area
    // across adjacent pixels. The low bits of the sun phase are unrelated.
    float tile=fract(23.614f*fract(.109375f*x+.0673828125f*y)+.31415927f);
    float u=fract(tile+.414213562f*float(j/strata));
    float area=(float(j%strata)+u)/float(strata);
    return sqrtf(area/max(1.e-8f,px*px+py*py));
}

struct Field{
    vector<float> radius;
    void measure(const vector<Pixel>& rays,int w,int h,const Lens& lens,float pupil,float focus){
        radius.resize(w*h);
        float scale=lens.focal*pupil,constant=scale/focus;
        #pragma omp parallel for schedule(static)
        for(int i=0;i<w*h;i++){
            float axis=dot(rays[i].pos-lens.eye,lens.fwd);
            // Signed radius of the circle of confusion in native pixels.
            radius[i]=constant-scale/max(.01f,axis);
        }
    }
    V reconstruct(const vector<History>& light,int w,int h,int x,int y,V sample)const{
        int i=y*w+x;
        float r=radius[i];
        // Only far-side highlights. Do not spread a visible handlebar,
        // spoke, saddle or basket wire into the out-of-focus foliage.
        if(r<=1.65f)return sample;
        const float kernel[5]={1.f,4.f,6.f,4.f,1.f};
        float sum=0;
        V total{};
        for(int v=max(-2,-y);v<=min(2,h-y-1);v++){
            int base=i+v*w;
            for(int u=max(-2,-x);u<=min(2,w-x-1);u++){
                int k=base+u;
                float a=kernel[v+2]*kernel[u+2]*fade((radius[k]-1.04f)*.717f);
                total=total+light[k].rgb*a;
                sum+=a;
            }
        }
        float accept=fade((r-1.65f)*.48f)*fade((sum-22.f)*.011f);
        return mix(sample,total*(1.f/max(sum,.01f)),.974f*accept);
    }
};
}
