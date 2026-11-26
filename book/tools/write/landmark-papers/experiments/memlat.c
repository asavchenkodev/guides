// Drepper-style memory latency curve (Section 2.1, Figure 2.1).
// Pointer chase over a working set of N bytes: each 64-byte line holds the index of the next line.
// "random": lines visited in a random cyclic order (prefetcher cannot guess, every access pays full latency).
// "seq":    lines visited in address order (hardware prefetcher hides most of the latency).
// Build: gcc -O2 -o memlat memlat.c   Run: ./memlat > memlat_output.txt
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>

#define LINE 64
typedef struct node { struct node *next; char pad[LINE - sizeof(struct node *)]; } node;

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
static uint64_t rng = 88172645463325252ull;
static uint64_t xr(void) { rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17; return rng; }

static double chase(size_t bytes, int random) {
    size_t n = bytes / LINE;
    node *a = aligned_alloc(4096, n * sizeof(node));
    size_t *ord = malloc(n * sizeof(size_t));
    for (size_t i = 0; i < n; i++) ord[i] = i;
    if (random) for (size_t i = n - 1; i > 0; i--) { size_t j = xr() % (i + 1), t = ord[i]; ord[i] = ord[j]; ord[j] = t; }
    for (size_t i = 0; i < n; i++) a[ord[i]].next = &a[ord[(i + 1) % n]];
    size_t steps = 20000000;
    node *p = &a[ord[0]];
    for (size_t i = 0; i < n; i++) p = p->next;            // warm up
    double t0 = now();
    for (size_t i = 0; i < steps; i++) { p = p->next; __asm__ volatile("" : "+r"(p)); }
    double t1 = now();
    volatile node *sink = p; (void)sink;
    free(a); free(ord);
    return (t1 - t0) / steps * 1e9;
}

int main(void) {
    printf("# working_set_bytes  random_ns  sequential_ns\n");
    for (size_t kb = 4; kb <= 1024 * 1024; kb *= 2) {
        size_t b = kb * 1024;
        printf("%zu %.2f %.2f\n", b, chase(b, 1), chase(b, 0));
        fflush(stdout);
    }
    return 0;
}
