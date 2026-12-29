// Photographic print for Gulou 06. Inputs are scene-linear transport results.
// Work at native pixel centres. No stock LUT, library frame or source photo.
#pragma once
#include <chrono>

inline float luma6(V v){return .237f*v.x+.680f*v.y+.083f*v.z;}
inline V crop6(V v,float a,float b){
    return {min(b,max(a,v.x)),min(b,max(a,v.y)),min(b,max(a,v.z))};
}
inline float max6(V v){return max(v.x,max(v.y,v.z));}
inline V mn6(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
inline V mx6(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
inline V mc6(V a,V b,V c){return mn6(mx6(a,b),c);}
inline V gray6(float v){return {v,v,v};}

// Lens scatter is a fraction of the exposed light. Integrate four progressively
// softer discs on a reduced grid rather than shifting the silhouette of a face.
struct Flare6{
    int width,height;
    vector<V> pool;
    V at(int i,int j)const{return pool[j*width+i];}
    V pick(float u,float v)const{
        u=max(0.f,min(width-1.01f,u));
        v=max(0.f,min(height-1.01f,v));
        int i=int(u),j=int(v);
        return mix(mix(at(i,j),at(i+1,j),u-i),mix(at(i,j+1),at(i+1,j+1),u-i),v-j);
    }
    void soften(int r){
        if(r==0)return;
        const float norm=1.f/(2*r+1);
        vector<V> b(pool.size());
        #pragma omp parallel for
        for(int y=0;y<height;y++){
            V sum=at(0,y)*float(r+1);
            for(int i=1;i<=r;i++)sum=sum+at(min(width-1,i),y);
            for(int x=0;x<width;x++){
                b[y*width+x]=sum*norm;
                sum=sum+at(min(width-1,x+r+1),y)-at(max(0,x-r),y);
            }
        }
        #pragma omp parallel for
        for(int x=0;x<width;x++){
            V sum=b[x]*float(r+1);
            for(int i=1;i<=r;i++)sum=sum+b[min(height-1,i)*width+x];
            for(int y=0;y<height;y++){
                pool[y*width+x]=sum*norm;
                sum=sum+b[min(height-1,y+r+1)*width+x]-b[max(0,y-r)*width+x];
            }
        }
    }
    void collect(const vector<V>& col,int w,int h,float power){
        width=(w+3)/4;height=(h+3)/4;
        pool.resize(width*height);
        #pragma omp parallel for
        for(int j=0;j<height;j++)for(int i=0;i<width;i++){
            V v{};
            for(int k=0;k<4;k++)for(int l=0;l<4;l++){
                V p=col[min(h-1,j*4+k)*w+min(w-1,i*4+l)]*power;
                float Y=luma6(p);
                float intensity=fade((Y-.371f)*1.81f)/(1.f+.067f*Y);
                v=v+p*intensity;
            }
            pool[j*width+i]=v*.0625f;
        }
        int r=max(1,int(width*.0055f));
        soften(r);soften(r);
        vector<V> halo=pool;
        soften(3*r);soften(4*r);
        for(int i=0;i<int(pool.size());++i)halo[i]=halo[i]*.41f+pool[i]*.34f;
        soften(9*r);soften(12*r);
        for(int i=0;i<int(pool.size());++i)pool[i]=halo[i]+pool[i]*.25f;
    }
};

struct Stock6{
    // Stops are per lens, interpolated in the camera path. Tungsten interiors
    // are balanced independently. Neutral grey maps to 0.46 at nominal light.
    float stops=0,temperature=0,saturation=1,diffusion=1,vignette=1,grain=1;
    static float curve(float x){
        x=max(0.f,x);
        // Extend the toe while letting bright stained glass retain hue.
        return (x*(2.19f*x+.143f)+.00041f)/(x*(2.24f*x+.745f)+.214f);
    }
    V develop(V val)const{
        V c=val*V{1.047f+.088f*temperature,.991f,.924f-.11f*temperature};
        float y=luma6(c);
        float light=fade((y-.09f)*1.04f);
        float high=fade((y-.43f)*.93f);
        float shade=1.f-fade(y*3.15f);
        c=c*V{1.f-.041f*shade+.035f*light,1.f+.024f*shade,.986f+.127f*shade-.02f*light};
        // Compress bright and very pure chroma before applying the shoulder.
        float rich=(max6(c)-min(c.x,min(c.y,c.z)))/(.001f+max6(c));
        float sat=1.008f-.104f*light-.088f*high-.127f*fade((rich-.53f)*2.92f);
        c=mix(gray6(luma6(c)),c,sat*saturation);
        c=crop6(c,0.f,32.f);
        V base={curve(c.x),curve(c.y),curve(c.z)};
        // Small luminance-preserving complement keeps ochre leaves and grey
        // roof tiles separate even against a very bright sky.
        V chroma=c*(curve(luma6(c))/(luma6(c)+.0003f));
        return crop6(mix(base,chroma,.14f-.087f*high),0.f,1.f);
    }
    static inline uint8_t encode(float v,float g){
        float x=sqrtf(max(0.f,v));
        return uint8_t(255.f*sat(.011f+.989f*x+g)+.5f);
    }
    vector<uint8_t> print(const vector<V>& col,int w,int h,int index)const{
        float scale=exp2f(stops);
        Flare6 halo;
        halo.collect(col,w,h,scale);
        vector<uint8_t> rgb(w*h*3);
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;++y)for(int x=0;x<w;++x){
            int i=y*w+x;
            float u=(x+.5f)/w-.5f,v=(y+.5f-.5f*h)/w;
            float r2=sq(u)+sq(v);
            float lens=1.f-vignette*r2*(.514f+.71f*r2);
            V scatter=halo.pick((x+.5f)*.25f-.5f,(y+.5f)*.25f-.5f);
            V c=col[i]*(scale*(1.f-.028f*diffusion));
            c=(c+scatter*V{.074f,.057f,.049f}*diffusion)*lens;
            V out=develop(c);
            float grain_signal=(hash(x+index*127,y-551)-hash(x-2357,y+index*239))*
                               (.0033f+.0062f*sat(out.y*(1-out.y)*4))*grain;
            rgb[3*i]=encode(out.x,grain_signal);rgb[3*i+1]=encode(out.y,grain_signal);
            rgb[3*i+2]=encode(out.z,grain_signal);
        }
        return rgb;
    }
};
