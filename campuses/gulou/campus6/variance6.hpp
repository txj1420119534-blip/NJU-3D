// Spatial integration of poorly converged shutter samples. Included inside
// Negative6 only by the lens used for the 4K ride. History and sharp
// geometry stay unchanged. Work on untonemapped, ungrained scene radiance.
#pragma once
struct Dwell6 {
    struct Stat {
        float mean,s2;
        inline void put(float y,int pass,int count){
            if(!pass){mean=y;s2=0;return;}
            float a=y-mean;
            mean+=a/(pass+1);
            s2+=a*(y-mean);
            if(pass+1==count)s2=max(0.f,s2)/(pass*count);
        }
    };
    vector<Stat> sample;
    explicit Dwell6(int n):sample(n){}
    V resolve(const vector<NegativeTap>& scene,int w,int h,int x,int y,V center)const{
        if(x<2||y<2||x+2>=w||y+2>=h)return center;
        int i=y*w+x;
        // Estimate variance of the mean over the physical shutter and pupil,
        // independently of prior-frame reprojection. A small neighbour term
        // also covers a spoke that fell between all four samples at i.
        const Stat& p=sample[i];
        float s=p.s2+.034f*(sample[i-1].s2+sample[i+1].s2+sample[i-w].s2+sample[i+w].s2);
        float relative=s/sq(.024f+p.mean);
        if(relative<.00045f)return center;
        float wet=.934f*fade((relative-.00045f)*225.f);
        V total=center;
        float sum=1.f;
        // The bilateral range follows uncertainty. Limit the support of a
        // single outlier so a bright window cannot stain the dark mullion.
        float top=sq(.012f+.345f*p.mean);
        float base=min(top,1.53f*s)+sq(.0015f+.011f*p.mean);
        int k=relative>.0042f&&w>=1920?2:1;
        for(int v=-k;v<=k;v++)for(int u=-k;u<=k;u++){
            if(!(u||v))continue;
            int j=i+v*w+u;
            V c=scene[j].value;
            V diff=center-c;
            float d=.754f*sq(luma6(diff))+.082f*dot(diff,diff);
            float scale=base+min(top,1.06f*sample[j].s2);
            float a=sq(scale/(scale+.472f*d))/(1.f+.415f*(u*u+v*v));
            sum+=a;
            total=total+c*a;
        }
        return mix(center,total*(1.f/sum),wet);
    }
};
