#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { char *path; long errors; } Entry;
static Entry table[1024];                       /* open addressing, fixed size */

static Entry *lookup(const char *p) {
    unsigned long h = 5381;
    for (const char *c = p; *c; c++) h = h * 33 + (unsigned char)*c;
    for (unsigned i = h % 1024;; i = (i + 1) % 1024)
        if (!table[i].path || strcmp(table[i].path, p) == 0) return &table[i];
}

static int by_errors(const void *a, const void *b) {
    const Entry *x = a, *y = b;
    if (x->errors != y->errors) return y->errors > x->errors ? 1 : -1;
    return strcmp(x->path, y->path);
}

int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "r");
    if (!f) { perror(argv[1]); return 1; }
    char *line = NULL; size_t cap = 0;
    while (getline(&line, &cap, f) != -1) {
        char *save, *ts = strtok_r(line, " ", &save), *method = strtok_r(NULL, " ", &save);
        char *path = strtok_r(NULL, " ", &save), *status = strtok_r(NULL, " ", &save);
        (void)ts; (void)method;
        if (!status || atoi(status) < 500) continue;
        Entry *e = lookup(path);
        if (!e->path) e->path = strdup(path);  /* who frees this? nobody: process exit */
        e->errors++;
    }
    free(line); fclose(f);
    Entry used[1024]; int n = 0;
    for (int i = 0; i < 1024; i++) if (table[i].path) used[n++] = table[i];
    qsort(used, n, sizeof used[0], by_errors);
    for (int i = 0; i < n && i < 3; i++) printf("%s %ld\n", used[i].path, used[i].errors);
    return 0;
}
