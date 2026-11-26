/* linkemu: a tiny user-space "netem" for the networking chapter.
 * The container kernel has no sch_netem, so this program bridges two veth ends with
 * AF_PACKET sockets and imposes one-way delay, a bottleneck rate with a tail-drop buffer,
 * and random loss, separately per direction.
 *   linkemu IF_A IF_B delay_ms rate_mbit buf_bytes loss_ab loss_ba
 * Build: gcc -O2 -o /tmp/linkemu linkemu.c
 */
#include <arpa/inet.h>
#include <linux/if_packet.h>
#include <net/ethernet.h>
#include <net/if.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

#define QN 8192
typedef struct { double rel; int len; unsigned char d[1600]; } Pkt;
typedef struct {
    int in, out; double loss, txfree; Pkt *q; int head, tail;
    long rx, drop_loss, drop_buf, sent;
} Dir;

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
static int opensock(const char *ifn) {
    int s = socket(AF_PACKET, SOCK_RAW, htons(ETH_P_ALL));
    if (s < 0) { perror("socket"); exit(1); }
    struct sockaddr_ll a = {0};
    a.sll_family = AF_PACKET; a.sll_protocol = htons(ETH_P_ALL); a.sll_ifindex = if_nametoindex(ifn);
    if (bind(s, (struct sockaddr *)&a, sizeof a) < 0) { perror("bind"); exit(1); }
    int one = 1; setsockopt(s, SOL_PACKET, PACKET_IGNORE_OUTGOING, &one, sizeof one);
    return s;
}

int main(int argc, char **argv) {
    if (argc < 8) { fprintf(stderr, "usage: %s IF_A IF_B delay_ms rate_mbit buf_bytes loss_ab loss_ba\n", argv[0]); return 2; }
    double delay = atof(argv[3]) / 1000.0, rate = atof(argv[4]) * 1e6 / 8.0, buf = atof(argv[5]);
    int a = opensock(argv[1]), b = opensock(argv[2]);
    Dir d[2] = {{a, b, atof(argv[6]), 0}, {b, a, atof(argv[7]), 0}};
    for (int i = 0; i < 2; i++) d[i].q = calloc(QN, sizeof(Pkt));
    srand48(42);
    setvbuf(stdout, NULL, _IOLBF, 0);
    double last_report = now();
    for (;;) {
        double t = now(), next = t + 0.05;
        for (int i = 0; i < 2; i++) {                 /* release packets whose time has come */
            Dir *x = &d[i];
            while (x->head != x->tail && x->q[x->head].rel <= t) {
                send(x->out, x->q[x->head].d, x->q[x->head].len, 0); x->sent++;
                x->head = (x->head + 1) % QN;
            }
            if (x->head != x->tail && x->q[x->head].rel < next) next = x->q[x->head].rel;
        }
        int ms = (int)((next - t) * 1000.0);
        struct pollfd p[2] = {{a, POLLIN, 0}, {b, POLLIN, 0}};
        poll(p, 2, ms < 0 ? 0 : ms);
        t = now();
        for (int i = 0; i < 2; i++) {
            if (!(p[i].revents & POLLIN)) continue;
            Dir *x = &d[i];
            for (;;) {
                unsigned char tmp[1600];
                int n = recv(x->in, tmp, sizeof tmp, MSG_DONTWAIT);
                if (n <= 0) break;
                x->rx++;
                if (drand48() < x->loss) { x->drop_loss++; continue; }
                double backlog = (x->txfree > t ? x->txfree - t : 0) * rate;  /* bytes waiting for the wire */
                if (backlog + n > buf || (x->tail + 1) % QN == x->head) { x->drop_buf++; continue; }
                double start = x->txfree > t ? x->txfree : t;
                x->txfree = start + n / rate;
                Pkt *k = &x->q[x->tail]; k->rel = x->txfree + delay; k->len = n; memcpy(k->d, tmp, n);
                x->tail = (x->tail + 1) % QN;
            }
        }
        if (t - last_report > 1.0) {
            last_report = t;
            printf("ab rx=%ld loss=%ld bufdrop=%ld | ba rx=%ld loss=%ld bufdrop=%ld\n",
                   d[0].rx, d[0].drop_loss, d[0].drop_buf, d[1].rx, d[1].drop_loss, d[1].drop_buf);
        }
    }
}
