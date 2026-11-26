// Design patterns in modern C++ for ch/software-architecture.html (section 7).
// Build and run:  g++ -std=c++20 -O1 -Wall -Wextra -Wpedantic -fsanitize=address,undefined patterns.cpp -o patterns && ./patterns
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <functional>
#include <map>
#include <memory>
#include <mutex>
#include <optional>
#include <stdexcept>
#include <string>
#include <variant>
#include <vector>

// ------------------------------------------------------------------ shared types
struct Frame { int camera; std::uint64_t seq; std::int64_t t_exposure_us; };
struct Detection { int cls; float score; };

// ------------------------------------------------------------------ 7.1 factory: choose the inference backend at start-up
class IDetector {
public:
    virtual ~IDetector() = default;
    virtual std::vector<Detection> detect(const Frame& f) = 0;
    virtual const char* name() const = 0;
};

class NpuDetector final : public IDetector {
public:
    explicit NpuDetector(std::string model) : model_(std::move(model)) {}
    std::vector<Detection> detect(const Frame&) override { return {{1, 0.91f}}; }
    const char* name() const override { return "npu"; }
private:
    std::string model_;
};

class CpuReferenceDetector final : public IDetector {   // bit-exact reference for SIL tests on a PC
public:
    std::vector<Detection> detect(const Frame&) override { return {{1, 0.90f}}; }
    const char* name() const override { return "cpu-reference"; }
};

using DetectorFactory = std::function<std::unique_ptr<IDetector>(const std::string& model)>;

class DetectorRegistry {
public:
    void add(std::string key, DetectorFactory f) { f_.emplace(std::move(key), std::move(f)); }
    std::unique_ptr<IDetector> create(const std::string& key, const std::string& model) const {
        auto it = f_.find(key);
        if (it == f_.end()) throw std::invalid_argument("unknown backend: " + key);
        return it->second(model);
    }
private:
    std::map<std::string, DetectorFactory> f_;
};

// ------------------------------------------------------------------ 7.2 observer with lifetime-safe subscriptions
template <class T>
class Signal {
public:
    using Slot = std::function<void(const T&)>;
    class Connection {                       // RAII: unsubscribes when destroyed
    public:
        Connection() = default;
        explicit Connection(std::shared_ptr<Slot> s) : slot_(std::move(s)) {}
        void disconnect() { slot_.reset(); }
    private:
        std::shared_ptr<Slot> slot_;         // the subscriber owns its slot
    };
    [[nodiscard]] Connection connect(Slot s) {
        auto sp = std::make_shared<Slot>(std::move(s));
        std::scoped_lock lk(m_);
        slots_.push_back(sp);                // the signal only holds weak references
        return Connection(sp);
    }
    void emit(const T& v) {
        std::vector<std::shared_ptr<Slot>> live;
        {
            std::scoped_lock lk(m_);
            std::erase_if(slots_, [](const auto& w) { return w.expired(); });
            for (auto& w : slots_) if (auto s = w.lock()) live.push_back(std::move(s));
        }
        for (auto& s : live) (*s)(v);        // call outside the lock: a slot may connect or emit again
    }
    std::size_t size() { std::scoped_lock lk(m_); return slots_.size(); }
private:
    std::mutex m_;
    std::vector<std::weak_ptr<Slot>> slots_;
};

// ------------------------------------------------------------------ 7.3 strategy, three ways
// (a) run-time strategy: an interface
struct IOverflowPolicy {
    virtual ~IOverflowPolicy() = default;
    virtual void push(std::deque<Frame>& q, std::size_t cap, Frame f) = 0;
};
struct DropOldest final : IOverflowPolicy {
    void push(std::deque<Frame>& q, std::size_t cap, Frame f) override {
        if (q.size() == cap) q.pop_front();
        q.push_back(f);
    }
};
// (b) compile-time strategy: a template parameter, no virtual call, can be inlined
struct DropNewestPolicy {
    static void push(std::deque<Frame>& q, std::size_t cap, Frame f) { if (q.size() < cap) q.push_back(f); }
};
template <class Policy>
class FrameQueue {
public:
    explicit FrameQueue(std::size_t cap) : cap_(cap) {}
    void push(Frame f) { Policy::push(q_, cap_, f); }
    std::size_t size() const { return q_.size(); }
    std::uint64_t front_seq() const { return q_.front().seq; }
private:
    std::size_t cap_;
    std::deque<Frame> q_;
};
// (c) a callable: the lightest form when the strategy is one function
using ExposureStrategy = std::function<double(double mean_luma)>;

// ------------------------------------------------------------------ 7.4 state: camera channel as std::variant
namespace cam {
struct Off {};
struct Starting { int attempt; };
struct Streaming { std::uint64_t last_seq; };
struct Degraded { const char* reason; int missed; };
struct Failed { const char* reason; };
using State = std::variant<Off, Starting, Streaming, Degraded, Failed>;

struct PowerOn {};
struct LinkLocked {};
struct FrameOk { std::uint64_t seq; };
struct Timeout {};
using Event = std::variant<PowerOn, LinkLocked, FrameOk, Timeout>;

template <class... F> struct overloaded : F... { using F::operator()...; };

constexpr int kMaxStartAttempts = 3;
constexpr int kMissedToFail = 15;            // 0.5 s at 30 fps

// One function holds the whole transition table; unhandled pairs keep the state.
State on(const State& s, const Event& e) {
    return std::visit(overloaded{
        [](const Off&, const PowerOn&) -> State { return Starting{1}; },
        [](const Starting&, const LinkLocked&) -> State { return Streaming{0}; },
        [](const Starting& st, const Timeout&) -> State {
            return st.attempt < kMaxStartAttempts ? State{Starting{st.attempt + 1}} : State{Failed{"link never locked"}}; },
        [](const Streaming&, const FrameOk& f) -> State { return Streaming{f.seq}; },
        [](const Streaming&, const Timeout&) -> State { return Degraded{"frame timeout", 1}; },
        [](const Degraded&, const FrameOk& f) -> State { return Streaming{f.seq}; },
        [](const Degraded& d, const Timeout&) -> State {
            return d.missed + 1 >= kMissedToFail ? State{Failed{d.reason}} : State{Degraded{d.reason, d.missed + 1}}; },
        [](const auto& st, const auto&) -> State { return st; },
    }, s, e);
}
const char* name(const State& s) {
    return std::visit(overloaded{
        [](const Off&) { return "Off"; }, [](const Starting&) { return "Starting"; },
        [](const Streaming&) { return "Streaming"; }, [](const Degraded&) { return "Degraded"; },
        [](const Failed&) { return "Failed"; }}, s);
}
}  // namespace cam

// ------------------------------------------------------------------ 7.5 singleton versus an injected dependency
class SystemClock {                                        // the classic singleton
public:
    static SystemClock& instance() { static SystemClock c; return c; }   // thread-safe since C++11
    std::int64_t now_us() const {
        using namespace std::chrono;
        return duration_cast<microseconds>(steady_clock::now().time_since_epoch()).count();
    }
private:
    SystemClock() = default;
};

// Hidden dependency: the signature does not say it reads a clock, and a test cannot control the time.
bool is_stale_hidden(const Frame& f, std::int64_t max_age_us) {
    return SystemClock::instance().now_us() - f.t_exposure_us > max_age_us;
}

// Injected dependency: the clock is a parameter (an interface or, here, a callable).
using Clock = std::function<std::int64_t()>;
class StalenessMonitor {
public:
    StalenessMonitor(Clock clock, std::int64_t max_age_us) : clock_(std::move(clock)), max_age_(max_age_us) {}
    bool is_stale(const Frame& f) const { return clock_() - f.t_exposure_us > max_age_; }
private:
    Clock clock_;
    std::int64_t max_age_;
};

// ------------------------------------------------------------------ main: run each pattern once
int main() {
    std::puts("== factory");
    DetectorRegistry reg;
    reg.add("npu", [](const std::string& m) { return std::make_unique<NpuDetector>(m); });
    reg.add("cpu-reference", [](const std::string&) { return std::make_unique<CpuReferenceDetector>(); });
    for (const char* key : {"npu", "cpu-reference", "gpu"}) {
        try {
            auto d = reg.create(key, "parking_v7.bin");
            std::printf("created %s, first score %.2f\n", d->name(), d->detect({0, 1, 0})[0].score);
        } catch (const std::exception& e) {
            std::printf("error: %s\n", e.what());
        }
    }

    std::puts("== observer");
    Signal<Frame> frames;
    int hmi_count = 0, rec_count = 0;
    auto hmi = frames.connect([&](const Frame&) { ++hmi_count; });
    {
        auto recorder = frames.connect([&](const Frame&) { ++rec_count; });
        frames.emit({0, 1, 0});
        std::printf("subscribers %zu, hmi %d, recorder %d\n", frames.size(), hmi_count, rec_count);
    }   // recorder's Connection destroyed here: no dangling callback
    frames.emit({0, 2, 0});
    std::printf("after recorder left: subscribers %zu, hmi %d, recorder %d\n", frames.size(), hmi_count, rec_count);

    std::puts("== strategy");
    std::deque<Frame> q;
    DropOldest oldest;
    for (std::uint64_t s = 1; s <= 5; ++s) oldest.push(q, 2, {0, s, 0});
    std::printf("run-time DropOldest, cap 2, after 5 frames: holds %llu..%llu\n",
                (unsigned long long)q.front().seq, (unsigned long long)q.back().seq);
    FrameQueue<DropNewestPolicy> fq(2);
    for (std::uint64_t s = 1; s <= 5; ++s) fq.push({0, s, 0});
    std::printf("compile-time DropNewest, cap 2: size %zu, oldest held %llu\n", fq.size(),
                (unsigned long long)fq.front_seq());
    ExposureStrategy day = [](double luma) { return 10.0 * 118.0 / luma; };
    std::printf("callable exposure strategy: luma 59 -> %.1f ms\n", day(59.0));

    std::puts("== state");
    using namespace cam;
    State s = Off{};
    const Event script[] = {PowerOn{}, Timeout{}, LinkLocked{}, FrameOk{1}, FrameOk{2}, Timeout{}, FrameOk{4}, Timeout{}};
    for (const Event& e : script) {
        State n = on(s, e);
        std::printf("%-9s -> %s\n", name(s), name(n));
        s = n;
    }
    for (int i = 0; i < kMissedToFail; ++i) s = on(s, Timeout{});
    std::printf("after %d more timeouts: %s (%s)\n", kMissedToFail, name(s), std::get<Failed>(s).reason);

    std::puts("== singleton versus injection");
    std::int64_t fake_now = 1'000'000;
    StalenessMonitor mon([&] { return fake_now; }, 100'000);
    Frame f{0, 7, 950'000};
    std::printf("age 50 ms: stale=%d\n", mon.is_stale(f));
    fake_now = 1'200'000;
    std::printf("age 250 ms: stale=%d\n", mon.is_stale(f));
    std::printf("hidden singleton on a real clock: stale=%d (cannot be steered by a test)\n", is_stale_hidden(f, 100'000));
    return 0;
}
