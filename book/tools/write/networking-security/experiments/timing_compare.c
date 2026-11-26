/* Timing side channel of an early-exit comparison (Section 10.5).
 * Compare a 32-byte secret token with guesses whose first n bytes are right; report the median
 * time of the naive compare and of a constant-time compare for each n.
 * Build: gcc -O2 -o /tmp/tc timing_compare.c ; run: /tmp/tc > timing_compare_output.txt */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define L 32
#define REP 200000
static int __attribute__((noinline)) naive(const volatile uint8_t *a, const volatile uint8_t *b) {
    for (int i = 0; i < L; i++) if (a[i] != b[i]) return 0;
    return 1;
}
static int __attribute__((noinline)) ct(const volatile uint8_t *a, const volatile uint8_t *b) {
    uint8_t d = 0;
    for (int i = 0; i < L; i++) d |= a[i] ^ b[i];
    return d == 0;
}
static inline uint64_t ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec * 1000000000ull + t.tv_nsec; }
static int cmpu(const void *x, const void *y) { uint64_t a = *(uint64_t *)x, b = *(uint64_t *)y; return a < b ? -1 : a > b; }
static uint64_t med(int (*f)(const volatile uint8_t *, const volatile uint8_t *), uint8_t *s, uint8_t *g) {
    static uint64_t v[101];
    for (int k = 0; k < 101; k++) {           /* 101 batches of REP calls; median batch */
        uint64_t t = ns(); volatile int sink = 0;
        for (int r = 0; r < REP; r++) sink += f(s, g);
        v[k] = ns() - t;
    }
    qsort(v, 101, sizeof v[0], cmpu);
    return v[50];
}
int main(void) {
    uint8_t s[L], g[L];
    for (int i = 0; i < L; i++) s[i] = (uint8_t)(rand() | 1);
    printf("correct_prefix_bytes  naive_ns_per_compare  constant_time_ns_per_compare\n");
    for (int n = 0; n <= L; n += 4) {
        memcpy(g, s, L); if (n < L) g[n] ^= 0xff;
        printf("%2d  %6.2f  %6.2f\n", n, med(naive, s, g) / (double)REP, med(ct, s, g) / (double)REP);
    }
}
