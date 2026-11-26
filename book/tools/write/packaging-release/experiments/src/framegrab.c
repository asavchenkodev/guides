/* framegrab: tiny stand-in for the chapter's running example.
   Compresses a raw frame file with zlib and can resolve an upload host. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <netdb.h>
#include <zlib.h>
#ifndef FG_VERSION
#define FG_VERSION "0.0.0-dev"
#endif
int main(int argc, char **argv) {
    if (argc > 1 && !strcmp(argv[1], "--version")) {
        printf("framegrab %s (zlib %s)\n", FG_VERSION, zlibVersion());
        return 0;
    }
    if (argc > 2 && !strcmp(argv[1], "--resolve")) {
        struct addrinfo *res = NULL;
        int rc = getaddrinfo(argv[2], "443", NULL, &res);
        printf("getaddrinfo(%s) -> %s\n", argv[2], rc ? gai_strerror(rc) : "ok");
        if (res) freeaddrinfo(res);
        return rc != 0;
    }
    if (argc < 3) { fprintf(stderr, "usage: framegrab IN OUT | --version | --resolve HOST\n"); return 2; }
    FILE *f = fopen(argv[1], "rb"); if (!f) { perror(argv[1]); return 1; }
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    unsigned char *in = malloc(n); if (fread(in, 1, n, f) != (size_t)n) return 1; fclose(f);
    uLongf m = compressBound(n); unsigned char *out = malloc(m);
    if (compress2(out, &m, in, n, 6) != Z_OK) return 1;
    FILE *g = fopen(argv[2], "wb"); fwrite(out, 1, m, g); fclose(g);
    printf("%ld -> %lu bytes\n", n, (unsigned long)m);
    return 0;
}
