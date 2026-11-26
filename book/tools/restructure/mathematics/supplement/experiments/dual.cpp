// Forward-mode automatic differentiation with dual numbers, the idea behind Ceres Jets (mathematics chapter 18).
// Build and run: g++ -std=c++17 dual.cpp -o /tmp/dual && /tmp/dual
#include <cmath>
#include <cstdio>

struct Dual { double v, d; };                       // value and derivative
Dual operator+(Dual a, Dual b) { return {a.v + b.v, a.d + b.d}; }
Dual operator*(Dual a, Dual b) { return {a.v * b.v, a.d * b.v + a.v * b.d}; }   // product rule
Dual sin(Dual a) { return {std::sin(a.v), std::cos(a.v) * a.d}; }              // chain rule

template <typename T> T f(T x, T y) { return x * y + sin(x); }   // written once, generic in T

int main() {
  Dual dx = f(Dual{2, 1}, Dual{3, 0});              // seed dx/dx = 1
  Dual dy = f(Dual{2, 0}, Dual{3, 1});              // seed dy/dy = 1
  std::printf("f = %.4f  df/dx = %.4f  df/dy = %.4f\n", dx.v, dx.d, dy.d);
}
