// Exercise the film sampler with a generated bank. This test does not
// require the full geometry, a render, or a copy of the original scans.
#include "../film/light.hpp"
#include "../film/scope/texture.hpp"
#include <cmath>

namespace {
using namespace patina;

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
        verify(argv[1]);
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr, "%s\n", e.what());
        return 1;
    }
}
