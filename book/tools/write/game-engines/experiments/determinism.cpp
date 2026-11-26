// Floating-point determinism measurements for game-engines Section 9.
// Build twice and compare:  sh determinism.sh
// (1) Summation order: the same 100000 floats summed forward, backward and in 4 interleaved lanes.
// (2) Contraction: a*b+c with and without FMA (-ffp-contract).
// (3) Chaos: 100 balls bouncing in a box with collisions; run twice, the second with one position
//     changed by 1 ulp; report after how many 60 Hz steps any position differs by more than 1 cm / 1 m.
#include <cmath>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>

static unsigned bits(float f) { unsigned u; std::memcpy(&u, &f, 4); return u; }

struct Ball { float x, y, vx, vy; };
static void step(std::vector<Ball>& b, float dt) {
    const float W = 20, r = 0.25f;
    for (auto& p : b) { p.vy -= 9.81f * dt; p.x += p.vx * dt; p.y += p.vy * dt;
        if (p.x < r) { p.x = r; p.vx = -p.vx; } if (p.x > W - r) { p.x = W - r; p.vx = -p.vx; }
        if (p.y < r) { p.y = r; p.vy = -p.vy; } if (p.y > W - r) { p.y = W - r; p.vy = -p.vy; } }
    for (size_t i = 0; i < b.size(); ++i) for (size_t j = i + 1; j < b.size(); ++j) {   // elastic equal-mass collisions
        float dx = b[j].x - b[i].x, dy = b[j].y - b[i].y, d2 = dx * dx + dy * dy;
        if (d2 < 4 * r * r && d2 > 1e-12f) { float d = std::sqrt(d2), nx = dx / d, ny = dy / d;
            float rel = (b[j].vx - b[i].vx) * nx + (b[j].vy - b[i].vy) * ny;
            if (rel < 0) { b[i].vx += rel * nx; b[i].vy += rel * ny; b[j].vx -= rel * nx; b[j].vy -= rel * ny; } }
    }
}

int main(int argc, char** argv) {
    std::mt19937 rng(3); std::uniform_real_distribution<float> U(-1000.f, 1000.f);
    std::vector<float> v(100000); for (auto& x : v) x = U(rng) * U(rng);
    unsigned h = 2166136261u; for (float x : v) h = (h ^ bits(x)) * 16777619u;   // FNV hash of the input bits
    printf("input hash %08x\n", h);
    float fw = 0, bw = 0, l[4] = {0, 0, 0, 0};
    for (size_t i = 0; i < v.size(); ++i) fw += v[i];
    for (size_t i = v.size(); i-- > 0;) bw += v[i];
    for (size_t i = 0; i < v.size(); ++i) l[i % 4] += v[i];
    float lanes = (l[0] + l[1]) + (l[2] + l[3]);
    printf("sum forward  %.9g (bits %08x)\nsum backward %.9g (bits %08x)\nsum 4 lanes  %.9g (bits %08x)\n",
           fw, bits(fw), bw, bits(bw), lanes, bits(lanes));

    volatile float a = 1.0f + 1e-7f * 3, b = 1.0f - 1e-7f * 5, c = -1.0f;
    float r = a * b + c;                          // may become fmaf(a,b,c) under -ffp-contract=fast
    printf("a*b+c = %.9g (bits %08x)  fmaf = %.9g\n", r, bits(r), std::fmaf(a, b, c));

    std::uniform_real_distribution<float> P(1, 19), V(-5, 5);
    std::vector<Ball> A(100); for (auto& p : A) p = {P(rng), P(rng), V(rng), V(rng)};
    std::vector<Ball> B = A; B[0].x = std::nextafter(B[0].x, 100.f);
    int first_cm = -1, first_m = -1;
    for (int s = 1; s <= 60 * 120; ++s) {
        step(A, 1.f / 60); step(B, 1.f / 60);
        float md = 0; for (size_t i = 0; i < A.size(); ++i) md = std::fmax(md, std::hypot(A[i].x - B[i].x, A[i].y - B[i].y));
        if (first_cm < 0 && md > 0.01f) first_cm = s;
        if (first_m < 0 && md > 1.0f) { first_m = s; break; }
    }
    printf("1-ulp perturbation: >1 cm after %d steps (%.1f s), >1 m after %d steps (%.1f s)\n",
           first_cm, first_cm / 60.0, first_m, first_m / 60.0);
}
