// Numbers quoted in the algorithms chapter (sections 1, 2, 3, 6).
// Build: g++ -O2 -std=c++20 -march=x86-64-v2 bench.cpp -o /tmp/bench && /tmp/bench
// The container is a shared cloud VM: absolute times vary by +-20 %, ratios are what the text uses.
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <list>
#include <map>
#include <numeric>
#include <random>
#include <unordered_map>
#include <vector>

using clk = std::chrono::steady_clock;
static double ms(clk::time_point a, clk::time_point b) { return std::chrono::duration<double, std::milli>(b - a).count(); }
static volatile long long sink;

template <class F> double best_of(int reps, F f) {
    double best = 1e30;
    for (int r = 0; r < reps; ++r) { auto a = clk::now(); f(); auto b = clk::now(); best = std::min(best, ms(a, b)); }
    return best;
}

int main() {
    std::mt19937_64 rng(42);
    const int N = 1 << 20;   // 1 048 576

    // 1. Traversal: vector vs list (allocated in order) vs list (nodes shuffled in memory)
    {
        std::vector<int> v(N); std::iota(v.begin(), v.end(), 0);
        std::list<int> l(v.begin(), v.end());
        std::list<int> ls(v.begin(), v.end());
        // shuffle node order by splicing: produce a list whose successive nodes are far apart in memory
        std::vector<std::list<int>::iterator> its; for (auto it = ls.begin(); it != ls.end(); ++it) its.push_back(it);
        std::shuffle(its.begin(), its.end(), rng);
        std::list<int> lsh; for (auto it : its) lsh.splice(lsh.end(), ls, it);
        double tv = best_of(5, [&] { long long s = 0; for (int x : v) s += x; sink = s; });
        double tl = best_of(5, [&] { long long s = 0; for (int x : l) s += x; sink = s; });
        double tsh = best_of(5, [&] { long long s = 0; for (int x : lsh) s += x; sink = s; });
        std::printf("traverse 1M ints: vector %.2f ms (%.2f ns/elem), list in-order %.2f ms (%.2f ns/elem), list shuffled %.2f ms (%.2f ns/elem)\n",
                    tv, tv * 1e6 / N, tl, tl * 1e6 / N, tsh, tsh * 1e6 / N);
    }
    // 2. Row-major vs column-major traversal of a 4096 x 4096 int matrix
    {
        const int M = 4096; std::vector<int> m((size_t)M * M, 1);
        double tr = best_of(3, [&] { long long s = 0; for (int i = 0; i < M; ++i) for (int j = 0; j < M; ++j) s += m[(size_t)i * M + j]; sink = s; });
        double tc = best_of(3, [&] { long long s = 0; for (int j = 0; j < M; ++j) for (int i = 0; i < M; ++i) s += m[(size_t)i * M + j]; sink = s; });
        std::printf("4096x4096 sum: row-major %.1f ms, column-major %.1f ms, ratio %.1fx\n", tr, tc, tc / tr);
    }
    // 3. vector growth: reallocations and element moves for 1M push_backs
    {
        std::vector<int> v; size_t cap = v.capacity(), reallocs = 0, moved = 0;
        for (int i = 0; i < N; ++i) { if (v.size() == v.capacity()) { moved += v.size(); ++reallocs; } v.push_back(i); }
        (void)cap;
        std::printf("push_back 1M: %zu reallocations, %zu element moves (%.2f per push), final capacity %zu\n", reallocs, moved, (double)moved / N, v.capacity());
    }
    // 4. Linear vs binary search on small sorted arrays (crossover)
    {
        for (int n : {8, 16, 32, 64, 128, 256, 1024}) {
            std::vector<int> a(n); std::iota(a.begin(), a.end(), 0);
            std::vector<int> q(1 << 20); for (auto& x : q) x = rng() % n;
            double tlin = best_of(5, [&] { long long s = 0; for (int x : q) { int i = 0; while (a[i] < x) ++i; s += i; } sink = s; });
            double tbin = best_of(5, [&] { long long s = 0; for (int x : q) s += std::lower_bound(a.begin(), a.end(), x) - a.begin(); sink = s; });
            std::printf("n=%5d  linear %.2f ns/query  binary %.2f ns/query\n", n, tlin * 1e6 / q.size(), tbin * 1e6 / q.size());
        }
    }
    // 5. Lookup in 1M keys: std::map, std::unordered_map, sorted vector + lower_bound
    {
        std::vector<uint64_t> keys(N); for (auto& k : keys) k = rng();
        std::map<uint64_t, int> mp; std::unordered_map<uint64_t, int> um; um.reserve(N);
        for (int i = 0; i < N; ++i) { mp[keys[i]] = i; um[keys[i]] = i; }
        std::vector<uint64_t> sv = keys; std::sort(sv.begin(), sv.end());
        std::vector<uint64_t> q(1 << 20); for (auto& x : q) x = keys[rng() % N];
        double tm = best_of(3, [&] { long long s = 0; for (auto x : q) s += mp.find(x)->second; sink = s; });
        double tu = best_of(3, [&] { long long s = 0; for (auto x : q) s += um.find(x)->second; sink = s; });
        double ts = best_of(3, [&] { long long s = 0; for (auto x : q) s += std::lower_bound(sv.begin(), sv.end(), x) - sv.begin(); sink = s; });
        std::printf("1M random lookups in 1M keys: map %.0f ns, unordered_map %.0f ns, sorted vector %.0f ns per lookup; um buckets %zu load %.2f\n",
                    tm * 1e6 / q.size(), tu * 1e6 / q.size(), ts * 1e6 / q.size(), um.bucket_count(), um.load_factor());
        // small: 1000 keys
        std::vector<uint64_t> k2(keys.begin(), keys.begin() + 1000);
        std::map<uint64_t, int> mp2; std::unordered_map<uint64_t, int> um2; for (int i = 0; i < 1000; ++i) { mp2[k2[i]] = i; um2[k2[i]] = i; }
        std::vector<uint64_t> sv2 = k2; std::sort(sv2.begin(), sv2.end());
        for (auto& x : q) x = k2[rng() % 1000];
        tm = best_of(3, [&] { long long s = 0; for (auto x : q) s += mp2.find(x)->second; sink = s; });
        tu = best_of(3, [&] { long long s = 0; for (auto x : q) s += um2.find(x)->second; sink = s; });
        ts = best_of(3, [&] { long long s = 0; for (auto x : q) s += std::lower_bound(sv2.begin(), sv2.end(), x) - sv2.begin(); sink = s; });
        std::printf("lookups in 1000 keys: map %.1f ns, unordered_map %.1f ns, sorted vector %.1f ns\n", tm * 1e6 / q.size(), tu * 1e6 / q.size(), ts * 1e6 / q.size());
    }
    // 6. Sorting 1M random ints
    {
        std::vector<int> base(N); for (auto& x : base) x = (int)(rng() & 0x7fffffff);
        auto run = [&](const char* name, auto f) {
            double t = best_of(3, [&] { auto v = base; f(v); sink = v[N / 2]; });
            double tc = best_of(3, [&] { auto v = base; sink = v[N / 2]; });
            std::printf("%-28s %.1f ms\n", name, t - tc);
        };
        run("std::sort", [](auto& v) { std::sort(v.begin(), v.end()); });
        run("std::stable_sort", [](auto& v) { std::stable_sort(v.begin(), v.end()); });
        run("heap sort (make+sort_heap)", [](auto& v) { std::make_heap(v.begin(), v.end()); std::sort_heap(v.begin(), v.end()); });
        run("qsort", [](auto& v) { std::qsort(v.data(), v.size(), sizeof(int), [](const void* a, const void* b) { int x = *(const int*)a, y = *(const int*)b; return (x > y) - (x < y); }); });
        run("partial_sort top 100", [](auto& v) { std::partial_sort(v.begin(), v.begin() + 100, v.end()); });
        run("nth_element (median)", [](auto& v) { std::nth_element(v.begin(), v.begin() + v.size() / 2, v.end()); });
        // already-sorted input
        std::vector<int> sorted = base; std::sort(sorted.begin(), sorted.end());
        double t = best_of(3, [&] { auto v = sorted; std::sort(v.begin(), v.end()); sink = v[0]; });
        double tc = best_of(3, [&] { auto v = sorted; sink = v[0]; });
        std::printf("std::sort on sorted input %.1f ms\n", t - tc);
    }
}
