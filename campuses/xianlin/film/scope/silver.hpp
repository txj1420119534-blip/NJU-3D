// Optional still-camera reconstruction. The filter fits scene radiance,
// before bloom, contact, display LUT and the independent grain pass.
#pragma once
#include <oidn.h>
#include <omp.h>
#include <memory>
#include <type_traits>

namespace scope {
struct Silver {
    static void check(OIDNDevice device) {
        const char* message=nullptr;
        if(oidnGetDeviceError(device,&message)!=OIDN_ERROR_NONE)
            throw std::runtime_error(message ? message : "Open Image Denoise call failed");
    }
    static void apply(vector<Sample>& src,const Iris& lens,int w,int h){
        static_assert(std::is_standard_layout_v<Sample> && sizeof(V)==3*sizeof(float));
        using Device=std::unique_ptr<std::remove_pointer_t<OIDNDevice>,decltype(&oidnReleaseDevice)>;
        using Filter=std::unique_ptr<std::remove_pointer_t<OIDNFilter>,decltype(&oidnReleaseFilter)>;
        Device cpu(oidnNewDevice(OIDN_DEVICE_TYPE_CPU),oidnReleaseDevice);
        if(!cpu)check(nullptr);
        if(!cpu)throw std::runtime_error("No supported CPU device");
        OIDNDevice d=cpu.get();
        oidnSetDeviceInt(d,"numThreads",omp_get_max_threads());
        oidnSetDeviceBool(d,"setAffinity",false);
        oidnCommitDevice(d);check(d);
        if(oidnGetDeviceInt(d,"versionMajor")!=2)throw std::runtime_error("Expect Open Image Denoise v2");
        check(d);
        fprintf(stderr,"Denoising exposed linear light (OIDN %d CPU, %dx%d)\n",oidnGetDeviceInt(d,"version"),w,h);

        // The first hit is misleading through glass and in bokeh. Use just
        // the multi-sample radiance, without that pixel's frontmost normal.
        vector<V> clear(w*h);
        Filter filter(oidnNewFilter(d,"RT"),oidnReleaseFilter);
        check(d);
        if(!filter)throw std::runtime_error("Missing RT denoiser");
        auto f=filter.get();
        oidnSetSharedFilterImage(f,"color",src.data(),OIDN_FORMAT_FLOAT3,w,h,
                                 offsetof(Sample,colour),sizeof(Sample),sizeof(Sample)*w);
        oidnSetSharedFilterImage(f,"output",clear.data(),OIDN_FORMAT_FLOAT3,w,h,0,0,0);
        oidnSetFilterBool(f,"hdr",true);
        oidnSetFilterInt(f,"maxMemoryMB",516);
        oidnCommitFilter(f);check(d);
        oidnExecuteFilter(f);check(d);

        // Keep sharp, low-variance material detail. In defocus allow the
        // network to average out bright aperture speckle. Protect silhouettes
        // where the foreground and background disagree on distance.
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            int i=y*w+x;
            float z=src[i].depth;
            float edge=0.f;
            if(z>0.f && z<1.e6f) {
                float tol=.0014f*max(1.f,z);
                for(int j:{x?i-1:i,x+1<w?i+1:i,y?i-w:i,y+1<h?i+w:i})
                    edge=max(edge,smooth((abs(z-src[j].depth)-tol)/(tol*8.f)));
            }
            float b=smooth((lens.radius[i]-.6f)*.275f);
            float err=smooth((lens.error[i]-.013f)*6.15f);
            float amount=mix((.206f+.647f*err)*(1.f-edge*.25f),.935f,b);
            V raw=src[i].colour;
            src[i].colour=mix(raw,clear[i],amount);
        }
    }
};
} // namespace scope
