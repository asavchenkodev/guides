// Percent-decoding of a URL query value, with a bounds bug (Section 4.5).
// Build: clang -g -O1 -fsanitize=fuzzer,address fuzz_decode.c -o fuzz_decode ; run: ./fuzz_decode -seed=1
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
static int hexval(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}
/* Decodes src[0..n) into out; returns decoded length or -1 on a malformed escape. */
__attribute__((noinline)) long url_decode(const char *src, size_t n, char *out) {
  size_t i = 0, o = 0;
  while (i < n) {
    if (src[i] == '%') {
      if (i + 1 >= n) return -1;            /* BUG: should be i + 2 >= n */
      int hi = hexval(src[i + 1]), lo = hexval(src[i + 2]);
      if (hi < 0 || lo < 0) return -1;
      out[o++] = (char)(hi * 16 + lo); i += 3;
    } else if (src[i] == '+') { out[o++] = ' '; i++; }
    else out[o++] = src[i++];
  }
  return (long)o;
}
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  char *in = malloc(size), *out = malloc(size + 1);   /* exact-size copy so ASan sees overreads */
  memcpy(in, data, size);
  volatile long n = url_decode(in, size, out);  /* keep the call: a dead result could be optimised away */
  (void)n;
  free(in); free(out);
  return 0;
}
