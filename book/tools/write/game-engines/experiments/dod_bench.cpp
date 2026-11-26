// Data-oriented design measurements for game-engines Section 4.
// Build: g++ -O2 -std=c++20 dod_bench.cpp -o /tmp/ge-build/dod_bench && /tmp/ge-build/dod_bench
// (1) Move N entities: OOP (heap objects, virtual Update, shuffled), AoS fat struct, AoS hot struct, SoA.
// (2) Bullet churn: spawn/despawn with new/delete versus a pool with a free list.
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <memory>
#include <numeric>
#include <random>
#include <vector>

using clk = std::chrono::steady_clock;
static double ms(clk::time_point a, clk::time_point b) { return std::chrono::duration<double, std::milli>(b - a).count(); }

struct Entity {                       // classic game object: hot data mixed with cold data
    virtual ~Entity() = default;
    virtual void Update(float dt) = 0;
};
struct Particle : Entity {
    float x = 0, y = 0, z = 0, vx = 1, vy = 2, vz = 3;   // 24 B hot
    char name[32]{}; float color[4]{}; int flags = 0;    // cold
    void* owner = nullptr; double spawnTime = 0; float health = 100, armor = 0;
    void Update(float dt) override { x += vx * dt; y += vy * dt; z += vz * dt; }
};
struct Fat {                          // same fields, contiguous, no vtable
    float x, y, z, vx, vy, vz; char name[32]; float color[4]; int flags;
    void* owner; double spawnTime; float health, armor;
};
struct Hot { float x, y, z, vx, vy, vz; };

volatile float sink;

int main() {
    const int N = 2'000'000, REPS = 20; const float dt = 1.f / 60;
    std::mt19937 rng(42);
    printf("sizeof(Particle)=%zu sizeof(Fat)=%zu sizeof(Hot)=%zu N=%d\n", sizeof(Particle), sizeof(Fat), sizeof(Hot), N);

    // OOP: allocate, then interleave other allocations and shuffle pointer order (an aged heap)
    std::vector<std::unique_ptr<Entity>> objs; objs.reserve(N);
    std::vector<std::unique_ptr<char[]>> noise; noise.reserve(N);
    for (int i = 0; i < N; ++i) { objs.emplace_back(new Particle); noise.emplace_back(new char[16 + rng() % 200]); }
    std::shuffle(objs.begin(), objs.end(), rng);
    std::vector<Fat> fat(N); for (auto& f : fat) f = Fat{0, 0, 0, 1, 2, 3, {}, {}, 0, nullptr, 0, 100, 0};
    std::vector<Hot> hot(N, Hot{0, 0, 0, 1, 2, 3});
    std::vector<float> X(N), Y(N), Z(N), VX(N, 1), VY(N, 2), VZ(N, 3);

    auto best = [&](auto fn) { double b = 1e9; for (int r = 0; r < REPS; ++r) { auto a = clk::now(); fn(); b = std::min(b, ms(a, clk::now())); } return b; };
    double tOop = best([&] { for (auto& e : objs) e->Update(dt); });
    double tFat = best([&] { for (auto& p : fat) { p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; } });
    double tHot = best([&] { for (auto& p : hot) { p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; } });
    double tSoa = best([&] { for (int i = 0; i < N; ++i) { X[i] += VX[i] * dt; Y[i] += VY[i] * dt; Z[i] += VZ[i] * dt; } });
    sink = X[7] + hot[7].x + fat[7].x;
    printf("move %d entities (best of %d):\n", N, REPS);
    printf("  OOP heap+virtual, shuffled : %7.2f ms  %5.2f ns/entity\n", tOop, tOop * 1e6 / N);
    printf("  AoS fat struct (%3zu B)     : %7.2f ms  %5.2f ns/entity\n", sizeof(Fat), tFat, tFat * 1e6 / N);
    printf("  AoS hot struct (%3zu B)     : %7.2f ms  %5.2f ns/entity\n", sizeof(Hot), tHot, tHot * 1e6 / N);
    printf("  SoA float arrays           : %7.2f ms  %5.2f ns/entity\n", tSoa, tSoa * 1e6 / N);

    // Bullet churn: 2000 live bullets, each frame 300 die and 300 spawn, 10000 frames
    struct Bullet { float x, y, vx, vy, life; int owner; char pad[40]; };
    const int LIVE = 2000, CHURN = 300, FRAMES = 10000;
    {
        std::vector<Bullet*> live; live.reserve(LIVE);
        for (int i = 0; i < LIVE; ++i) live.push_back(new Bullet{});
        std::mt19937 r2(1);
        auto a = clk::now();
        for (int f = 0; f < FRAMES; ++f)
            for (int k = 0; k < CHURN; ++k) { size_t j = r2() % live.size(); delete live[j]; live[j] = new Bullet{}; }
        double t = ms(a, clk::now());
        printf("churn new/delete : %.2f ms for %d spawn+despawn (%.1f ns each)\n", t, FRAMES * CHURN, t * 1e6 / (FRAMES * CHURN));
        for (auto* b : live) delete b;
    }
    {
        std::vector<Bullet> slots(LIVE); std::vector<int> freeList; freeList.reserve(LIVE);
        std::vector<int> live(LIVE); std::iota(live.begin(), live.end(), 0);
        std::mt19937 r2(1);
        auto a = clk::now();
        for (int f = 0; f < FRAMES; ++f)
            for (int k = 0; k < CHURN; ++k) {
                size_t j = r2() % live.size(); freeList.push_back(live[j]);            // despawn: slot back to free list
                int s = freeList.back(); freeList.pop_back(); slots[s] = Bullet{}; live[j] = s;   // spawn: reuse a slot
            }
        double t = ms(a, clk::now());
        printf("churn pool       : %.2f ms for %d spawn+despawn (%.1f ns each)\n", t, FRAMES * CHURN, t * 1e6 / (FRAMES * CHURN));
        sink = slots[3].x;
    }
}
