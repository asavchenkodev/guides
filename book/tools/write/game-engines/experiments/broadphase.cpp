// Broad-phase measurements for game-engines Section 5.3.
// Build: g++ -O2 -std=c++20 broadphase.cpp -o /tmp/ge-build/broadphase && /tmp/ge-build/broadphase
// N circles of radius R in a square world; count overlapping pairs with brute force, a uniform grid
// (spatial hash, cell = 2R) and sort-and-sweep on x. All three must find the same pairs.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <random>
#include <unordered_map>
#include <vector>
using clk = std::chrono::steady_clock;
static double ms(clk::time_point a, clk::time_point b) { return std::chrono::duration<double, std::milli>(b - a).count(); }
struct C { float x, y; };

int main() {
    const float R = 1.0f;
    for (int N : {1000, 10000, 50000}) {
        float W = std::sqrt(N * 40.0f);           // constant density: about 40 area units per circle
        std::mt19937 rng(7); std::uniform_real_distribution<float> U(0, W);
        std::vector<C> c(N); for (auto& p : c) p = {U(rng), U(rng)};
        auto hit = [&](int i, int j) { float dx = c[i].x - c[j].x, dy = c[i].y - c[j].y; return dx * dx + dy * dy < 4 * R * R; };

        long brute = 0, tests_b = 0; auto a = clk::now();
        for (int i = 0; i < N; ++i) for (int j = i + 1; j < N; ++j) { ++tests_b; brute += hit(i, j); }
        double tb = ms(a, clk::now());

        // uniform grid: cell size 2R, each circle inserted in one cell, query 3x3 neighbourhood
        long grid = 0, tests_g = 0; a = clk::now();
        const float cs = 2 * R; int G = int(std::ceil(W / cs)) + 1;
        std::vector<int> head(G * G, -1), next(N);
        for (int i = 0; i < N; ++i) { int gx = int(c[i].x / cs), gy = int(c[i].y / cs); int k = gy * G + gx; next[i] = head[k]; head[k] = i; }
        for (int i = 0; i < N; ++i) {
            int gx = int(c[i].x / cs), gy = int(c[i].y / cs);
            for (int oy = -1; oy <= 1; ++oy) for (int ox = -1; ox <= 1; ++ox) {
                int x = gx + ox, y = gy + oy; if (x < 0 || y < 0 || x >= G || y >= G) continue;
                for (int j = head[y * G + x]; j != -1; j = next[j]) if (j > i) { ++tests_g; grid += hit(i, j); }
            }
        }
        double tg = ms(a, clk::now());

        // sort and sweep on x
        long sas = 0, tests_s = 0; a = clk::now();
        std::vector<int> idx(N); for (int i = 0; i < N; ++i) idx[i] = i;
        std::sort(idx.begin(), idx.end(), [&](int p, int q) { return c[p].x < c[q].x; });
        for (int k = 0; k < N; ++k) for (int m = k + 1; m < N && c[idx[m]].x - c[idx[k]].x < 2 * R; ++m) { ++tests_s; sas += hit(idx[k], idx[m]); }
        double ts = ms(a, clk::now());
        printf("N=%6d pairs=%ld/%ld/%ld | brute %11ld tests %9.2f ms | grid %8ld tests %6.2f ms | sweep %8ld tests %6.2f ms\n",
               N, brute, grid, sas, tests_b, tb, tests_g, tg, tests_s, ts);
    }
}
