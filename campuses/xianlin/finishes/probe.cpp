// Exercise the film sampler with a generated bank. This test does not
// require the full geometry, a render, or a copy of the original scans.
#include "../film/light.hpp"
#include "../film/scope/finishes.hpp"
#include "../film/scope/rills.hpp"
#include "../film/scope/sensor.hpp"
#include <cmath>

namespace {
using namespace patina;

// Interleaved cloth and gold on one bound volume, in the layout from
// bindery.cover. Exercise a reflected, rotated and rescaled edition too.
void books() {
    float largest=0;
    int edges=0;
    for (float width : {.018f,.032f,.057f}) {
        for(float sx : {1.f, -1.62f}) {
            V points[84]{};
            V *rim=points+19;
            rim[0]={-.204f,0,0};
            rim[18]={-.204f,width,0};
            for (int j=1;j<=17;++j) {
                float angle=float(j-9)*.19634954f;
                rim[j]={.008f*cosf(angle),width*.5f*(1+sinf(angle)),0};
            }
            for(int j=0;j<19;++j)rim[j+19]=rim[j]+ez*.182f;
            Triangle triangles[160]{};
            Prototype shape;
            shape.rest=points;
            shape.tri=triangles;
            Matrix t={{0,-.937f,0,144,sx,0,0,-275,0,0,1.32f,8}};
            Instance copy;
            copy.set(0,t);
            Ray h{};
            h.ref=&copy;h.proto=&shape;
            float last=-.204f*abs(sx);
            for (u32 j=0;j<18;++j) {
                u32 k=38+2*j;
                triangles[k]={19+j,20+j,39+j};
                V side=delta(t,rim[j+1]-rim[j]),normal=unit(cross(side,ez));
                h.raw.hit.primID=k;
                h.raw.hit.u=0;h.raw.hit.v=0;
                CoverUV a=jacket(h,normal);
                h.raw.hit.u=1;
                CoverUV b=jacket(h,normal);
                h.raw.hit.u=0;h.raw.hit.v=1;
                CoverUV c=jacket(h,normal);
                float expected=last+length(side);
                for(float e : {a.u-last,b.u-expected,c.u-b.u,c.v-b.v-.182f*1.32f,
                               dot(a.across,unit(side))-1.f,dot(a.up,ez)-1.f}) {
                    if(!std::isfinite(e)||abs(e)>1e-6f)throw std::runtime_error("Book cloth seam or scale");
                    largest=max(largest,abs(e));
                }
                last=expected;
                ++edges;
            }
        }
    }
    printf("Bindings: %d intervals. Maximum error %.8g\n",edges,double(largest));
}


// Use an asymmetric, invented channel. No campus or glyph file needed.
void masonry() {
    Runoff trial;
    float x = Runoff::pitch * .5f;
    V a{x-.25f,.017f,1.2f}, b{x+.073f,.017f,1.2f}, c{x,.017f,1.6f};
    trial.mark(a,b,c);
    trial.mark(c,b,a); // opposite winding gives the same silhouette
    trial.mark(a,b,b); // zero area
    trial.mark({x,.15f,1.15f},{x+.36f,.15f,1.12f},{x,.15f,1.6f}); // behind the stone
    if (trial.fields[2].empty()) throw std::runtime_error("Missing drainage field");
    for(int i : {0,1,3}) if(!trial.fields[i].empty())
        throw std::runtime_error("Runoff crossed a stone boundary");
    Runoff::flow(trial.fields[2],2);
    float lip=trial.sample(2,x,1.17f);
    if (!(lip>0.f && trial.sample(2,x,.15f)<lip) ||
        trial.sample(2,x,1.3f)!=0.f || trial.sample(2,x,1.66f)!=0.f ||
        trial.sample(2,x+.27f,1.07f)!=0.f || trial.sample(1,-x,1.17f)!=0.f)
        throw std::runtime_error("Check runoff direction, falloff or insert occlusion");
    printf("Runoff: one tablet, lower lip %.4f, other fields empty.\n",double(lip));
}

void check_sky_models() {
    for(unsigned id : {1u,2u}) {
        Frame f{};
        f.flags = (id<<22) | (1u<<24) | (1u<<25) | 511u;
        f.elevation=.53f;
        if (!f.dormant() || !f.washed() || f.indoor() || f.cut()!=511u || f.skyModel()!=id)
            throw std::runtime_error("Camera flags overlap");
        Daylight light;
        light.set(f);
        scope::set_light(light);
        for (V d : {ex,ez,light.sun}) {
            float l=luminance(light.daylightSky(d,0.f));
            if (!(l>0 && std::isfinite(l)))throw std::runtime_error("Invalid sky sample");
        }
        if (id==2u && abs(luminance(light.daylightSky(ez,0.f)) /
                         luminance(light.daylightSky(ex,0.f))-3.f)>.0001f)
            throw std::runtime_error("Overcast zenith to horizon ratio");
    }
    printf("Daylight: clear and overcast, finite disc and 3:1 overcast gradient.\n");
}

// A sinusoidal target below and above Nyquist. The green plane is flat.
// Verify edge normalisation and reconstruction under varying sample counts.
void sensor_response() {
    constexpr int w=288, h=17;
    constexpr double low=.125, high=.75;
    constexpr double turn=6.283185307179586;
    vector<V> reference(w*h);
    for(int jobs : {1,4}){
        scope::Sensor sensor;
        sensor.clear(w,h);
        for(int offset=0;offset<3;++offset){
            #pragma omp parallel for schedule(dynamic,2) num_threads(jobs)
            for(int y=offset;y<h;y+=3)for(int x=0;x<w;++x){
                scope::Sensor::Pixel cell{};
                int count=(y&1)?128:64;
                for(int i=0;i<count;++i){
                    float dx=(i+.5f)/count-.5f;
                    V signal={float(1+cos(turn*low*(x+dx))),.7f,float(1+cos(turn*high*(x+dx)))};
                    cell.expose(signal,dx,0.f);
                }
                sensor.develop(x,y,cell,V{},white,1.f,count);
            }
        }
        double red=0.,blue=0.;
        for(int y=0;y<h;++y)for(int x=0;x<w;++x){
            auto v=sensor.film[y*w+x].resolve();
            auto& stored=reference[y*w+x];
            if (jobs==1) stored=v;
            if (abs(v.y-.7f)>.00001f || memcmp(&stored,&v,sizeof(V)))
                throw std::runtime_error("Sensor shifted gain or changed with thread count");
            if(x>=16 && x<w-16){
                red+=2.*(v.x-1.f)*cos(turn*low*x)/(h*(w-32));
                blue+=2.*(v.z-1.f)*cos(turn*high*x)/(h*(w-32));
            }
        }
        auto response=[](double frequency) {
            double x=.5*turn*frequency;
            return std::pow(sin(x)/x,3);
        };
        if (abs(red-response(low))>.0006 || abs(blue-response(high))>.0006)
            throw std::runtime_error("Unexpected quadratic sensor response");
        printf("Sensor: %d threads, low %.6f, high %.6f\n",jobs,red,blue);
    }
}

void verify(const char *path) {
    Stage scene;
    Reader stream(path, "XLfin003");
    stream.fill(scene.palette, stream.count(8192));
    Library bank;
    bank.load(path, scene);

    // Alter a single field, even if every slot in a small scene is identical.
    bool rejected = false;
    scene.palette.at(0).rough += 0.125f;
    try {
        Library other;
        other.load(path, scene);
    } catch (const std::runtime_error &e) {
        rejected = std::string(e.what()).find("Wrong stage") != std::string::npos;
    }
    if (!rejected) throw std::runtime_error("An unrelated material table was accepted");

    size_t checked = 0;
    float worst = 0;
    auto compare = [&](Grain a, Grain b) {
        static_assert(sizeof(Grain) == 8 * sizeof(float));
        float before[8], after[8];
        memcpy(before, &a, sizeof a);
        memcpy(after, &b, sizeof b);
        for (int k=0; k<8; ++k) {
            float error = std::abs(before[k] - after[k]);
            if (!std::isfinite(error) || error > .0001f)
                throw std::runtime_error("Inconsistent surface sample");
            worst = max(worst, error);
            ++checked;
        }
    };
    int edge = bank.tiles.front().image.size;
    for (const Tile &tile : bank.tiles) {
        int levels = int(tile.image.levels.size());
        if (tile.image.size != edge || (1 << (levels-1)) != edge)
            throw std::runtime_error("Incomplete mip pyramid");
        for (int i=0; i<levels; ++i) {
            for (int n=-127; n<=127; ++n) {
                float x = n/128.f;
                compare(tile.filter(i,x,.25f), tile.filter(i,x+1.f,-.75f));
                compare(tile.at(x,.25f,1.f/float(edge>>i)), tile.filter(i,x,.25f));
                float pixel = 1.f/float(edge>>i);
                compare(tile.sample(x*3.f,x*-.712f,pixel,6,.5f,.866f),
                        tile.sample(x*3.f,x*-.712f,pixel,6,-.5f,-.866f));
            }
        }
    }
    printf("Mismatched slot rejected. %zu wrap, mip and footprint checks. "
           "Maximum error %.8g\n", checked, double(worst));
}
} // namespace

int main(int argc, char **argv) {
    try {
        if (argc != 2) throw std::runtime_error("Supply one finish.xl");
        books();
        masonry();
        check_sky_models();
        sensor_response();
        verify(argv[1]);
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr, "%s\n", e.what());
        return 1;
    }
}
