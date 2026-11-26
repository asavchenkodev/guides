// Bundle adjustment of ba_problem.txt (written by ba_scipy.py) with Ceres Solver 2.2, for mathematics chapter 19.
// Build: g++ -O2 -std=c++17 ba_ceres.cpp -o /tmp/ba_ceres $(pkg-config --cflags eigen3) -lceres -lglog -lgflags
// Run:   /tmp/ba_ceres ba_problem.txt
// Camera c: X_cam = R(q_c) X_world + t_c, q in Ceres order (w, x, y, z) on a QuaternionManifold.
#include <ceres/ceres.h>
#include <ceres/rotation.h>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <vector>

constexpr double F = 800, CX = 640, CY = 400;

struct Reprojection {
  Reprojection(double u, double v) : u(u), v(v) {}
  template <typename T>
  bool operator()(const T* q, const T* t, const T* X, T* r) const {
    T p[3];
    ceres::UnitQuaternionRotatePoint(q, X, p);
    p[0] += t[0]; p[1] += t[1]; p[2] += t[2];
    r[0] = F * p[0] / p[2] + CX - u;
    r[1] = F * p[1] / p[2] + CY - v;
    return true;
  }
  static ceres::CostFunction* Create(double u, double v) {
    // 2 residuals; parameter blocks of size 4 (quaternion), 3 (translation), 3 (point)
    return new ceres::AutoDiffCostFunction<Reprojection, 2, 4, 3, 3>(new Reprojection(u, v));
  }
  double u, v;
};

struct Obs { int c, j; double u, v; int outlier; };

static void aa_to_q(const double* aa, double* q) { ceres::AngleAxisToQuaternion(aa, q); }

int main(int argc, char** argv) {
  std::ifstream in(argc > 1 ? argv[1] : "ba_problem.txt");
  int nc, np, no; in >> nc >> np >> no;
  std::vector<double> q0(4 * nc), t0(3 * nc), qt(4 * nc), tt(3 * nc), X0(3 * np), Xt(3 * np);
  for (int c = 0; c < nc; ++c) {
    double a[3], b[3];
    in >> a[0] >> a[1] >> a[2] >> t0[3 * c] >> t0[3 * c + 1] >> t0[3 * c + 2];
    in >> b[0] >> b[1] >> b[2] >> tt[3 * c] >> tt[3 * c + 1] >> tt[3 * c + 2];
    aa_to_q(a, &q0[4 * c]); aa_to_q(b, &qt[4 * c]);
  }
  for (int j = 0; j < np; ++j) in >> X0[3 * j] >> X0[3 * j + 1] >> X0[3 * j + 2] >> Xt[3 * j] >> Xt[3 * j + 1] >> Xt[3 * j + 2];
  std::vector<Obs> obs(no);
  for (auto& o : obs) in >> o.c >> o.j >> o.u >> o.v >> o.outlier;

  const char* names[] = {"squared loss", "Huber(1 px)", "Cauchy(1 px)"};
  for (int robust = 0; robust < 3; ++robust) {
    for (auto solver : {ceres::DENSE_QR, ceres::DENSE_SCHUR, ceres::SPARSE_SCHUR}) {
      if (robust < 2 && solver != ceres::SPARSE_SCHUR) continue;
      std::vector<double> q = q0, t = t0, X = X0;
      ceres::Problem problem;
      for (const auto& o : obs)
        problem.AddResidualBlock(Reprojection::Create(o.u, o.v), robust == 0 ? nullptr : robust == 1 ? (ceres::LossFunction*)new ceres::HuberLoss(1.0) : new ceres::CauchyLoss(1.0),
                                 &q[4 * o.c], &t[3 * o.c], &X[3 * o.j]);
      for (int c = 0; c < nc; ++c) problem.SetManifold(&q[4 * c], new ceres::QuaternionManifold);
      problem.SetParameterBlockConstant(&q[0]);                       // gauge: camera 0 fixed
      problem.SetParameterBlockConstant(&t[0]);
      problem.SetManifold(&t[3], new ceres::SubsetManifold(3, {0}));  // gauge: scale via camera 1's x
      ceres::Solver::Options opt;
      opt.linear_solver_type = solver;
      opt.max_num_iterations = 100;
      ceres::Solver::Summary sum;
      ceres::Solve(opt, &problem, &sum);

      double se = 0, pe = 0, rmax = 0; int ni = 0;
      for (const auto& o : obs) {
        if (o.outlier) continue;
        double r[2];
        Reprojection(o.u, o.v)(&q[4 * o.c], &t[3 * o.c], &X[3 * o.j], r);
        se += r[0] * r[0] + r[1] * r[1]; ++ni;
      }
      int bad = 0;
      for (int j = 0; j < np; ++j) {
        double d = 0;
        for (int k = 0; k < 3; ++k) d += std::pow(X[3 * j + k] - Xt[3 * j + k], 2);
        pe += d; bad += d > 1.0;
      }
      for (int c = 0; c < nc; ++c) {
        double d = std::abs(q[4 * c] * qt[4 * c] + q[4 * c + 1] * qt[4 * c + 1] + q[4 * c + 2] * qt[4 * c + 2] + q[4 * c + 3] * qt[4 * c + 3]);
        rmax = std::max(rmax, 2 * std::acos(std::min(1.0, d)) * 180 / M_PI);
      }
      std::printf("%s, %s: %s\n  iterations %d, time %.3f s (linear solver %.3f s), inlier RMS %.3f px, point RMS error %.1f cm, points off by > 1 m: %d, max rot err %.3f deg\n",
                  names[robust], ceres::LinearSolverTypeToString(solver), sum.BriefReport().c_str(),
                  (int)sum.iterations.size() - 1, sum.total_time_in_seconds, sum.linear_solver_time_in_seconds,
                  std::sqrt(se / ni), std::sqrt(pe / np) * 100, bad, rmax);
      if (robust == 2 && solver == ceres::SPARSE_SCHUR) std::printf("\n%s\n", sum.FullReport().c_str());
    }
  }
}
