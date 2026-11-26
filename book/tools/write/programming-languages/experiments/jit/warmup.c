/* Baseline: the same loop compiled ahead of time (gcc -O2). */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>
static long long kernel(const int *lat, int n, int threshold) {
    long long slow = 0, sum = 0;
    for (int i = 0; i < n; i++) { int v = lat[i]; sum += v; if (v > threshold) slow += (v * 31LL) % 7 + 1; }
    return slow * 1000003LL + sum;
}
int main(void) {
    int n = 1000000; int *lat = malloc(n * sizeof *lat); uint64_t s = 7;
    for (int i = 0; i < n; i++) { s = s * 6364136223846793005ULL + 1442695040888963407ULL; lat[i] = (int)((s >> 33) % 400); }
    volatile long long chk = 0; struct timespec a, b;
    for (int it = 1; it <= 40; it++) {
        clock_gettime(CLOCK_MONOTONIC, &a); chk += kernel(lat, n, 300); clock_gettime(CLOCK_MONOTONIC, &b);
        printf("%d %.3f\n", it, (b.tv_sec - a.tv_sec) * 1e3 + (b.tv_nsec - a.tv_nsec) / 1e6);
    }
    return 0;
}
