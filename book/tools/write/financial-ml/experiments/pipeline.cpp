// Software tick-to-trade pipeline on synthetic ITCH-5.0-style messages (Sections 9.7, 10.2, 10.4).
// Stages: parse (big-endian binary) -> book update (L3 -> L2) -> strategy (imbalance) -> risk checks -> encode order.
// Build: g++ -O2 -std=c++20 -march=native -pthread pipeline.cpp -o /tmp/pipeline && /tmp/pipeline
// Absolute numbers are from a shared cloud VM (4 vCPU); ratios transfer, absolutes do not.
#include <x86intrin.h>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <list>
#include <map>
#include <random>
#include <string>
#include <thread>
#include <vector>
#include <pthread.h>

static inline uint64_t tsc() { _mm_lfence(); uint64_t t = __rdtsc(); _mm_lfence(); return t; }
static double g_ns_per_tick = 1.0;
static void calibrate() {
  auto t0 = std::chrono::steady_clock::now(); uint64_t c0 = tsc();
  while (std::chrono::steady_clock::now() - t0 < std::chrono::milliseconds(200)) {}
  uint64_t c1 = tsc(); auto t1 = std::chrono::steady_clock::now();
  g_ns_per_tick = std::chrono::duration<double, std::nano>(t1 - t0).count() / double(c1 - c0);
}
static void pin(int cpu) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(cpu, &s); pthread_setaffinity_np(pthread_self(), sizeof s, &s); }

// ---------- wire format (subset of ITCH 5.0: same sizes and field order, big-endian) ----------
static inline void put16(uint8_t* p, uint16_t v) { p[0] = v >> 8; p[1] = v; }
static inline void put32(uint8_t* p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = v >> (24 - 8 * i); }
static inline void put48(uint8_t* p, uint64_t v) { for (int i = 0; i < 6; i++) p[i] = v >> (40 - 8 * i); }
static inline void put64(uint8_t* p, uint64_t v) { for (int i = 0; i < 8; i++) p[i] = v >> (56 - 8 * i); }
static inline uint32_t get32(const uint8_t* p) { uint32_t v; memcpy(&v, p, 4); return __builtin_bswap32(v); }
static inline uint64_t get64(const uint8_t* p) { uint64_t v; memcpy(&v, p, 8); return __builtin_bswap64(v); }
static inline uint64_t get48(const uint8_t* p) { uint64_t v = 0; memcpy(reinterpret_cast<uint8_t*>(&v) + 2, p, 6); return __builtin_bswap64(v); }
// 'A' add order 36 B, 'E' order executed 31 B, 'D' order delete 19 B
struct Msg { uint8_t len; uint8_t b[36]; };

struct Parsed { char type; uint64_t ts, ref; char side; uint32_t shares, price; };
static inline Parsed parse(const uint8_t* m) {
  Parsed p{}; p.type = char(m[0]); p.ts = get48(m + 5); p.ref = get64(m + 11);
  if (p.type == 'A') { p.side = char(m[19]); p.shares = get32(m + 20); p.price = get32(m + 32); }
  else if (p.type == 'E') { p.shares = get32(m + 19); }
  return p;
}

// ---------- synthetic market: random-walk mid, adds near the touch, mostly cancels ----------
static std::vector<Msg> make_stream(size_t n, uint32_t seed) {
  std::mt19937_64 rng(seed); std::uniform_real_distribution<double> U(0, 1);
  std::map<uint32_t, std::vector<uint64_t>> bids, asks;   // price -> live order refs (generator only)
  struct O { uint32_t px, q; char side; bool live; size_t li; };
  std::vector<O> ord(1); std::vector<Msg> out; out.reserve(n); std::vector<uint64_t> live;
  uint32_t mid = 1'000'000;  // $100.0000 in 1e-4 units; tick = 100
  uint64_t ts = 34'200'000'000'000ULL;  // 09:30 in ns since midnight
  auto add = [&](char side, uint32_t px, uint32_t q) {
    uint64_t ref = ord.size(); ord.push_back({px, q, side, true, live.size()}); live.push_back(ref);
    (side == 'B' ? bids : asks)[px].push_back(ref);
    Msg m{36, {}}; m.b[0] = 'A'; put16(m.b + 1, 1); put48(m.b + 5, ts); put64(m.b + 11, ref);
    m.b[19] = side; put32(m.b + 20, q); memcpy(m.b + 24, "SYNTH   ", 8); put32(m.b + 32, px); out.push_back(m);
  };
  auto remove_ref = [&](uint64_t ref) {
    auto& book = ord[ref].side == 'B' ? bids : asks; auto it = book.find(ord[ref].px);
    auto& v = it->second; v.erase(std::find(v.begin(), v.end(), ref)); if (v.empty()) book.erase(it); ord[ref].live = false;
    size_t li = ord[ref].li; live[li] = live.back(); ord[live[li]].li = li; live.pop_back();
  };
  for (int i = 0; i < 400; i++) add(i & 1 ? 'B' : 'S', i & 1 ? mid - 100 * (1 + i % 10) : mid + 100 * (1 + i % 10), 100 * (1 + i % 5));
  while (out.size() < n) {
    ts += 200 + uint64_t(U(rng) * 2000);
    double u = U(rng);
    uint32_t bb = bids.empty() ? mid - 100 : bids.rbegin()->first, ba = asks.empty() ? mid + 100 : asks.begin()->first;
    if (u < 0.47) {                                        // add near touch
      char side = U(rng) < 0.5 ? 'B' : 'S'; int k = int(-std::log(1 - U(rng)) * 2.0);
      uint32_t px = side == 'B' ? bb - 100 * k : ba + 100 * k;
      if (ba - bb > 100 && U(rng) < 0.6) px = side == 'B' ? bb + 100 : ba - 100;   // improve a wide spread
      if (side == 'B' && px >= ba) px = ba - 100; if (side == 'S' && px <= bb) px = bb + 100;
      add(side, px, 100 * (1 + int(U(rng) * 5)));
    } else if (u < 0.92) {                                 // delete a random live order
      if (live.size() < 200) continue;
      uint64_t ref = live[size_t(U(rng) * live.size())];
      Msg m{19, {}}; m.b[0] = 'D'; put16(m.b + 1, 1); put48(m.b + 5, ts); put64(m.b + 11, ref); out.push_back(m); remove_ref(ref);
    } else {                                               // execution against the front order at the touch
      auto& book = U(rng) < 0.5 ? bids : asks; if (book.empty()) continue;
      auto& lvl = (&book == &bids) ? book.rbegin()->second : book.begin()->second;
      uint64_t ref = lvl.front(); uint32_t q = std::min<uint32_t>(ord[ref].q, 100);
      Msg m{31, {}}; m.b[0] = 'E'; put16(m.b + 1, 1); put48(m.b + 5, ts); put64(m.b + 11, ref); put32(m.b + 19, q); put64(m.b + 23, ts);
      out.push_back(m); ord[ref].q -= q; if (ord[ref].q == 0) remove_ref(ref);
    }
  }
  return out;
}

// ---------- book A: flat arrays indexed by price tick, orders in a vector indexed by ref ----------
struct FlatBook {
  static constexpr int N = 8192; static constexpr uint32_t BASE = 1'000'000 - 100 * (N / 2);
  struct Ord { uint32_t px, q; char side; };
  std::vector<Ord> ord; std::vector<int64_t> bq = std::vector<int64_t>(N), aq = std::vector<int64_t>(N);
  int best_b = -1, best_a = N;
  FlatBook(size_t refs) : ord(refs + 1) {}
  static int idx(uint32_t px) { return int((px - BASE) / 100); }
  void add(uint64_t ref, char s, uint32_t px, uint32_t q) {
    ord[ref] = {px, q, s}; int i = idx(px);
    if (s == 'B') { bq[i] += q; if (i > best_b) best_b = i; } else { aq[i] += q; if (i < best_a) best_a = i; }
  }
  void reduce(uint64_t ref, uint32_t q) {
    Ord& o = ord[ref]; int i = idx(o.px); o.q -= q;
    if (o.side == 'B') { bq[i] -= q; while (best_b >= 0 && bq[best_b] == 0) --best_b; }
    else { aq[i] -= q; while (best_a < N && aq[best_a] == 0) ++best_a; }
  }
  void del(uint64_t ref) { reduce(ref, ord[ref].q); }
  int64_t bid_q() const { return best_b >= 0 ? bq[best_b] : 0; } int64_t ask_q() const { return best_a < N ? aq[best_a] : 0; }
  uint32_t bid_px() const { return BASE + 100 * best_b; } uint32_t ask_px() const { return BASE + 100 * best_a; }
};
// ---------- book B: the "textbook" version: std::map of levels holding std::list of orders, unordered refs via map ----------
struct MapBook {
  struct Ord { uint64_t ref; uint32_t q; };
  struct Lvl { int64_t total = 0; std::list<Ord> q; };
  std::map<uint32_t, Lvl, std::greater<uint32_t>> bids; std::map<uint32_t, Lvl> asks;
  struct Loc { char side; uint32_t px; std::list<Ord>::iterator it; };
  std::map<uint64_t, Loc> where;
  void add(uint64_t ref, char s, uint32_t px, uint32_t q) {
    auto& L = s == 'B' ? bids[px] : asks[px]; L.q.push_back({ref, q}); L.total += q; where[ref] = {s, px, std::prev(L.q.end())};
  }
  void reduce(uint64_t ref, uint32_t q) {
    auto w = where.find(ref); Loc& L = w->second; L.it->q -= q;
    Lvl& lv = L.side == 'B' ? bids.find(L.px)->second : asks.find(L.px)->second; lv.total -= q;
    if (L.it->q == 0) {
      lv.q.erase(L.it);
      if (lv.q.empty()) { if (L.side == 'B') bids.erase(L.px); else asks.erase(L.px); }
      where.erase(w);
    }
  }
  void del(uint64_t ref) { reduce(ref, where.find(ref)->second.it->q); }
  int64_t bid_q() const { return bids.empty() ? 0 : bids.begin()->second.total; } int64_t ask_q() const { return asks.empty() ? 0 : asks.begin()->second.total; }
  uint32_t bid_px() const { return bids.empty() ? 0 : bids.begin()->first; } uint32_t ask_px() const { return asks.empty() ? 0 : asks.begin()->first; }
};

// ---------- strategy + risk + encode ----------
struct Risk {
  int64_t pos = 0, max_pos = 5000; uint32_t max_qty = 1000, collar = 500;  // collar: 5 ticks from reference
  uint64_t window_start = 0; int sent = 0, max_per_window = 50; uint64_t window_ns = 1'000'000;  // 50 orders per ms
  bool check(char side, uint32_t qty, uint32_t px, uint32_t ref_px, uint64_t now) {
    if (qty == 0 || qty > max_qty) return false;
    if ((px > ref_px ? px - ref_px : ref_px - px) > collar) return false;
    int64_t np = pos + (side == 'B' ? int64_t(qty) : -int64_t(qty)); if (np > max_pos || np < -max_pos) return false;
    if (now - window_start > window_ns) { window_start = now; sent = 0; } if (sent >= max_per_window) return false;
    ++sent; pos = np; return true;
  }
};
struct OrderOut { uint8_t b[48]; };
static inline void encode(OrderOut& o, uint32_t token, char side, uint32_t qty, uint32_t px) {
  o.b[0] = 'O'; put32(o.b + 1, token); o.b[5] = side; put32(o.b + 6, qty); memcpy(o.b + 10, "SYNTH   ", 8);
  put32(o.b + 18, px); o.b[22] = '0'; memset(o.b + 23, 0, 25);  // TIF IOC etc.: padding in this sketch
}

template <class Book>
struct Engine {
  Book book; Risk risk; OrderOut out{}; uint32_t token = 0; std::vector<std::string>* log = nullptr; uint64_t sink = 0, signals = 0, spread_sum = 0;
  explicit Engine(size_t refs) : book(refs) {}
  Engine() = default;
  // returns 1 if an order was sent
  inline int on_msg(const uint8_t* m) {
    Parsed p = parse(m);
    if (p.type == 'A') book.add(p.ref, p.side, p.price, p.shares);
    else if (p.type == 'E') book.reduce(p.ref, p.shares);
    else if (p.type == 'D') book.del(p.ref);
    int64_t bq = book.bid_q(), aq = book.ask_q(); if (bq == 0 || aq == 0) return 0;
    double imb = double(bq - aq) / double(bq + aq);
    char side = imb > 0.33 ? 'B' : imb < -0.33 ? 'S' : 0; if (!side) return 0; ++signals; spread_sum += book.ask_px() - book.bid_px();
    uint32_t px = side == 'B' ? book.ask_px() : book.bid_px();
    if (!risk.check(side, 100, px, (book.bid_px() + book.ask_px()) / 2, p.ts)) return 0;
    encode(out, ++token, side, 100, px); sink += out.b[9];
    if (log) { char buf[128]; snprintf(buf, sizeof buf, "order %u %c %u @ %u imb=%.3f", token, side, 100u, px, imb); log->emplace_back(buf); }
    if (std::abs(risk.pos) >= 4000) risk.pos = 0;  // pretend we flattened
    return 1;
  }
};

static void pct(const char* name, std::vector<uint64_t>& v) {
  if (v.empty()) { printf("%-44s n=0\n", name); return; }
  std::sort(v.begin(), v.end()); auto q = [&](double f) { return v[std::min(v.size() - 1, size_t(f * v.size()))] * g_ns_per_tick; };
  printf("%-44s n=%-8zu p50=%6.0f p90=%6.0f p99=%6.0f p99.9=%7.0f max=%8.0f ns\n", name, v.size(), q(.5), q(.9), q(.99), q(.999), v.back() * g_ns_per_tick);
}

template <class E>
static void run(const char* name, E& e, const std::vector<Msg>& s, bool per_msg) {
  std::vector<uint64_t> all, orders; all.reserve(s.size()); uint64_t t0 = tsc(); int n_orders = 0;
  for (auto& m : s) {
    uint64_t a = per_msg ? tsc() : 0; int sent = e.on_msg(m.b);
    if (per_msg) { uint64_t d = tsc() - a; all.push_back(d); if (sent) orders.push_back(d); }
    n_orders += sent;
  }
  double tot = (tsc() - t0) * g_ns_per_tick;
  if (!per_msg) printf("%-44s %.1f ns/message average over %zu messages (%d orders, %lu signals, avg spread %.1f ticks)\n", name, tot / s.size(), s.size(), n_orders, (unsigned long)e.signals, e.signals ? e.spread_sum / 100.0 / e.signals : 0.0);
  else { pct((std::string(name) + " every message").c_str(), all); pct((std::string(name) + " messages that sent an order").c_str(), orders); }
}

// ---------- SPSC ring vs mutex queue: one-way hop between pinned threads ----------
template <class T, size_t N> struct Spsc {
  alignas(64) std::atomic<size_t> head{0}; alignas(64) std::atomic<size_t> tail{0}; alignas(64) T buf[N];
  bool push(const T& v) { size_t h = head.load(std::memory_order_relaxed); if (h - tail.load(std::memory_order_acquire) == N) return false;
    buf[h & (N - 1)] = v; head.store(h + 1, std::memory_order_release); return true; }
  bool pop(T& v) { size_t t = tail.load(std::memory_order_relaxed); if (head.load(std::memory_order_acquire) == t) return false;
    v = buf[t & (N - 1)]; tail.store(t + 1, std::memory_order_release); return true; }
};
static void spsc_pingpong(int iters) {
  static Spsc<uint64_t, 1024> q1, q2; std::atomic<bool> go{false};
  std::thread th([&] { pin(2); go = true; uint64_t v; for (int i = 0; i < iters; i++) { while (!q1.pop(v)) {} while (!q2.push(v)) {} } });
  pin(1); while (!go) {}
  std::vector<uint64_t> rtt; rtt.reserve(iters);
  for (int i = 0; i < iters; i++) { uint64_t a = tsc(), v; q1.push(a); while (!q2.pop(v)) {} rtt.push_back((tsc() - a) / 2); }
  th.join(); pct("SPSC ring, busy-poll, one-way hop (RTT/2)", rtt);
}
#include <condition_variable>
#include <deque>
#include <mutex>
struct MQ { std::mutex m; std::condition_variable cv; std::deque<uint64_t> d;
  void push(uint64_t v) { { std::lock_guard<std::mutex> g(m); d.push_back(v); } cv.notify_one(); }
  uint64_t pop() { std::unique_lock<std::mutex> g(m); cv.wait(g, [&] { return !d.empty(); }); uint64_t v = d.front(); d.pop_front(); return v; } };
static void mutex_pingpong(int iters) {
  static MQ q1, q2; std::thread th([&] { pin(2); for (int i = 0; i < iters; i++) q2.push(q1.pop()); });
  pin(1); std::vector<uint64_t> rtt; rtt.reserve(iters);
  for (int i = 0; i < iters; i++) { uint64_t a = tsc(); q1.push(a); q2.pop(); rtt.push_back((tsc() - a) / 2); }
  th.join(); pct("mutex+condvar queue, sleeping, one-way hop", rtt);
}

int main(int argc, char** argv) {
  pin(1); calibrate(); printf("TSC: %.4f ns/tick\n", g_ns_per_tick);
  { std::vector<uint64_t> v; for (int i = 0; i < 200000; i++) { uint64_t a = tsc(); v.push_back(tsc() - a); } pct("rdtsc+lfence pair (timer overhead)", v); }
  { std::vector<uint64_t> v; timespec ts; for (int i = 0; i < 200000; i++) { uint64_t a = tsc(); clock_gettime(CLOCK_REALTIME, &ts); v.push_back(tsc() - a); } pct("clock_gettime(CLOCK_REALTIME) (vDSO)", v); }
  const size_t N = argc > 1 ? size_t(atol(argv[1])) : 2000000; auto s = make_stream(N, 42);
  size_t nA = 0, nE = 0, nD = 0, bytes = 0; for (auto& m : s) { nA += m.b[0] == 'A'; nE += m.b[0] == 'E'; nD += m.b[0] == 'D'; bytes += m.len; }
  printf("stream: %zu messages (%zu add, %zu exec, %zu delete), %.1f MB\n", s.size(), nA, nE, nD, bytes / 1e6);
  { uint64_t t0 = tsc(); uint64_t x = 0; for (auto& m : s) { Parsed p = parse(m.b); x += p.ref + p.price; } double t = (tsc() - t0) * g_ns_per_tick;
    printf("%-44s %.1f ns/message (checksum %lu)\n", "parse only", t / s.size(), (unsigned long)(x & 0xff)); }
  { auto e = new Engine<FlatBook>(nA + 1); run("flat-array book, full pipeline", *e, s, false); }
  { auto e = new Engine<MapBook>(); run("std::map + std::list book, full pipeline", *e, s, false); }
  { auto e = new Engine<FlatBook>(nA + 1); run("flat-array book", *e, s, true); }
  { auto e = new Engine<MapBook>(); run("map book", *e, s, true); }
  { auto e = new Engine<FlatBook>(nA + 1); std::vector<std::string> lg; e->log = &lg; run("flat book + snprintf/string log on hot path", *e, s, true); }
  spsc_pingpong(200000); mutex_pingpong(50000);
}
