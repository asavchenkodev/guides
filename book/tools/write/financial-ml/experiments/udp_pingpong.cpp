// Kernel UDP stack cost on loopback: one-way = RTT/2 between two pinned threads (Section 9.3).
// Build: g++ -O2 -std=c++20 -pthread udp_pingpong.cpp -o /tmp/udp && /tmp/udp
// Loopback skips the NIC and the wire, so this is the software (syscall + stack + wakeup) part only.
#include <arpa/inet.h>
#include <netinet/in.h>
#include <pthread.h>
#include <sys/socket.h>
#include <unistd.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <thread>
#include <vector>
using clk = std::chrono::steady_clock;
static void pin(int c) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(c, &s); pthread_setaffinity_np(pthread_self(), sizeof s, &s); }
static int sock(int port) { int f = socket(AF_INET, SOCK_DGRAM, 0); sockaddr_in a{}; a.sin_family = AF_INET; a.sin_port = htons(port);
  a.sin_addr.s_addr = htonl(INADDR_LOOPBACK); bind(f, (sockaddr*)&a, sizeof a); return f; }
static sockaddr_in to(int port) { sockaddr_in a{}; a.sin_family = AF_INET; a.sin_port = htons(port); a.sin_addr.s_addr = htonl(INADDR_LOOPBACK); return a; }
static void run(bool spin, int iters) {
  int fa = sock(40001), fb = sock(40002); sockaddr_in ta = to(40001), tb = to(40002); char buf[64] = {};
  int flag = spin ? MSG_DONTWAIT : 0;
  std::thread echo([&] { pin(2); char b[64]; for (int i = 0; i < iters; i++) { while (recv(fb, b, 64, flag) < 0) {} sendto(fb, b, 64, 0, (sockaddr*)&ta, sizeof ta); } });
  pin(1); std::vector<double> v; v.reserve(iters);
  for (int i = 0; i < iters; i++) { auto t0 = clk::now(); sendto(fa, buf, 64, 0, (sockaddr*)&tb, sizeof tb);
    while (recv(fa, buf, 64, flag) < 0) {} v.push_back(std::chrono::duration<double, std::nano>(clk::now() - t0).count() / 2); }
  echo.join(); close(fa); close(fb); std::sort(v.begin(), v.end());
  auto q = [&](double f) { return v[std::min(v.size() - 1, size_t(f * v.size()))]; };
  printf("UDP loopback 64 B, %-26s one-way p50=%6.0f p99=%7.0f p99.9=%8.0f ns\n", spin ? "busy-poll (MSG_DONTWAIT)" : "blocking recv (sleep/wake)", q(.5), q(.99), q(.999));
}
int main() { run(false, 50000); run(true, 50000); }
